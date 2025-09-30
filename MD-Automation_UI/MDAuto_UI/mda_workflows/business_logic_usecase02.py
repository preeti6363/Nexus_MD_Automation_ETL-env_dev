# Localized a material to a new site.
import pandas as pd
import json
import sys
import time
# sys.path.append('services')

# import services.labvantage as LabVantage
try:
    import mda_workflows.services.models as M
except ImportError:
    import services.models as M


# import services.config as C
# import services.enovia as Enovia

class UseCase02LocalizeMaterial:
    def __init__(self
                 , productid
                 , enoviaproductrevision
                 , sourcesite
                 , source_site_nexus_version
                 , targetsite
                 , changerequestid
                 , catagoryid
                 , productvariant_typeofwork
                 , productvariant_autobatchapproval  # Must be either "Y" or "N"
                 , productvariant_distributionregion
                 # Must be in valid list, check database for changes: Asia, EMEA, Greater China, GLOBAL, AMA, Latin America, North America, Western Europe
                 , final_version_status_spec  # Must be either "P" or "C"
                 , final_version_status_sampling_plan  # Must be either "P" or "C"
                 # ,mdma_config
                 , labvantage
                 , enovia
                 , testrun=False
                 ):

        # Initialize Class Variables
        self.productid = productid
        self.productrevision = enoviaproductrevision

        self.sourcesite = sourcesite
        self.source_site_nexus_version = source_site_nexus_version

        self.targetsite = targetsite

        self.changerequestid = changerequestid
        if catagoryid and str(catagoryid).lower() in ('', 'nan'):
            catagoryid = None
        self.catagoryid = catagoryid

        if productvariant_typeofwork in ('', 'nan', 'None'):
            productvariant_typeofwork = ''
        self.productvariant_typeofwork = productvariant_typeofwork
        self.productvariant_distributionregion = productvariant_distributionregion

        self.auto_batch_release = 'Y' if productvariant_autobatchapproval else 'N'
        self.final_version_status_spec = final_version_status_spec
        self.final_version_status_sampling_plan = final_version_status_sampling_plan

        # self.mdma_config = mdma_config

        # Categories SDCIDs, are the SDCIDs that are checked / created for Category.
        self.category_sdcids = ['Product', 'LV_SamplingPlan', 'LV_ProdVariant', 'SpecSDC']

        # Log Variables for this class
        self.log = M.Log()
        self.log.environment = 'non-production'
        self.log.module_name = 'business_logic_usecase02.py'
        self.log.class_name = 'UseCase02LocalizeMaterial'

        # Create an instance of the LabVantage Services Class: NOTE: Remember to Close the connection when done.
        # self.LV = LabVantage.Services(mdma_config=mdma_config)
        self.LV = labvantage

        self.enovia = enovia

        # Create Category if it doesn't Exist
        sdcids = ['Product', 'LV_ProdVariant', 'LV_SamplingPlan', 'SpecSDC']
        try:
            if catagoryid:
                self.LV.create_categories_if_not_existing(catagoryid, sdcids, changerequestid, targetsite)
        except Exception as e:
            raise ValueError(f'Could not create category {catagoryid} for targetsite {targetsite}.')

        # Fetches the Valid Supplier Site IDs from Enovia.
        self.testrun = testrun
        self.enovia_target_site_supplierids = []
        # if not testrun:
        #     self.enovia_target_site_supplierids = self.get_envoia_supplierids_for_target_site(self.productid,
        #                                                                                       self.productrevision,
        #                                                                                       self.targetsite)

        print('Object Created')

    def get_envoia_supplierids_for_target_site(self, productid, enoviaproductrevision, site):
        E = self.enovia  # = Enovia.Enovia(self.mdma_config)
        supplierids = E.fetch_suppliers_for_site(productid, enoviaproductrevision, site)
        print('Successfully got supplier')
        return supplierids

    def run_businesslogic(self):

        log = self.log
        log.method_name = self.run_businesslogic.__name__

        # fetch suppliers
        if not self.testrun:
            try:
                self.enovia_target_site_supplierids = self.get_envoia_supplierids_for_target_site(
                    self.productid,
                    self.productrevision,
                    self.targetsite
                )
            except Exception as e:
                log.success = False
                log.message = f"Failed to fetch enovia supplier ids for targetside {self.targetsite}. Product {self.productid}.{self.productrevision}"
                return log

        # Verify Data is Valid before altering any of the data.
        sublog = self.run_prechecks()
        print('Verify Data is Valid before altering any of the data.')
        if not sublog.success: return sublog

        # # Update Spec
        sublog = self.update_spec()
        print('Update Spec')
        if not sublog.success: return sublog

        # Update Sampling Plan
        sublog = self.update_samplingplan()
        print('Update Sampling Plan')
        if not sublog.success: return sublog

        # Update Product Variant
        sublog = self.update_productvariant()
        print('Update Product Variant')
        if not sublog.success: return sublog

        # Return Log Message
        log.success = True
        print('Return Log Message')
        log.message = 'Completed Business Logic for Use Case 02 with no flagged errors.'
        return log

    def run_prechecks(self):
        log = self.log
        log.method_name = self.run_prechecks.__name__
        print('Running prechecks UC2')

        sublog = self.verify_inputs()
        print(sublog)
        if not sublog.success: return sublog

        sublog = self.verify_change_request(self.changerequestid)
        print(sublog)
        if not sublog.success: return sublog

        sublog = self.verify_productid(self.productid)
        print(sublog)
        if not sublog.success: return sublog

        sublog = self.verify_product_variants(self.productid, self.targetsite)
        print(sublog)
        if sublog.success:
            sublog.success = False
            return sublog

        sublog = self.verify_productrevision(self.productid, self.productrevision)
        print(sublog)
        if not sublog.success: return sublog

        sublog, samplingplanid, samplingplanversionid = self.verify_sampling_plan_for_source_site(self.productid,
                                                                                                  self.productrevision,
                                                                                                  self.sourcesite,
                                                                                                  self.source_site_nexus_version)
        print(sublog)
        if not sublog.success: return sublog

        sublog = self.verify_department(self.sourcesite)
        print(sublog)
        if not sublog.success: return sublog

        sublog = self.verify_department(self.targetsite)
        print(sublog)
        if not sublog.success: return sublog

        # Tests to ensure only one valid record exists for source site.
        if self.source_site_nexus_version:
            sublog, df = self.verify_spec_for_site(self.productid, self.sourcesite, specverstat=['C', 'P'], productversion=self.source_site_nexus_version)
        else:
            sublog, df = self.verify_spec_for_site(self.productid, self.sourcesite, self.productrevision, specverstat=['C', 'P'])
        print(sublog)
        if not sublog.success: return sublog

        # Tests to ensure no valid record exists for target site.
        sublog, df = self.verify_spec_for_site(self.productid, self.targetsite, self.productrevision)
        print(sublog)
        if sublog.success:
            sublog.success = False
            return sublog

        sublog = self.verify_sampling_plan_multi_spec(self.productid, self.sourcesite,
                                                      self.final_version_status_sampling_plan,
                                                      self.final_version_status_spec)
        print(sublog)
        if not sublog.success:
            return sublog

        sublog = self.verify_enovia_mepsep(self.productid, self.productrevision)
        print(sublog)
        if not sublog.success: return sublog

        sublog = self.verify_suppliers_are_in_labvantage(self.enovia_target_site_supplierids)
        print(sublog)
        if not sublog.success: return sublog

        # Return Log Message
        log.success = True
        log.message = 'Completed Pre Checks for Use Case 02 with no flagged errors.'
        return log

    def update_productvariant(self):
        log = self.log
        log.method_name = self.update_productvariant.__name__
        versionstatus = "'C'"
        if self.source_site_nexus_version:
            versionstatus = "'C', 'P'"
        # Fetch key data to be used in creating the product variant/s.
        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_product
            WHERE s_productid = '{self.productid}'
                AND versionstatus in ({versionstatus})
                AND u_revisionnumber = {self.productrevision}
        """
        df_product = self.LV.query_oracle_to_df(sql)

        # Define Variables for dataframe/s.

        currentstateid = 'Unqualified'
        productionsiteaddressid = self.targetsite
        productionsiteaddresstype = 'Organization'
        prodvariantdesc = f'{self.productid} Common {self.targetsite}'
        prodvarianttype = df_product.iloc[0]['sampletypeid']
        prodvariantruleid = 'ManuallyAdjusted'
        productid = self.productid
        productversionid = df_product.iloc[0]['s_productversionid']
        samplingplanid = f'{self.productid}_Common_{self.targetsite}'
        u_autoreleaseflag = self.auto_batch_release
        u_typeofwork = self.productvariant_typeofwork
        checkinsdiflag = 'Y'

        for supplierid in self.enovia_target_site_supplierids:
            supplieraddressid = f'00{supplierid}'

            # Create Product Variant for specific supplier.
            response = self.LV.create_product_variant_v2(
                currentstateid=currentstateid
                , productionsiteaddressid=productionsiteaddressid
                , productionsiteaddresstype=productionsiteaddresstype
                , prodvariantdesc=prodvariantdesc
                , prodvarianttype=prodvarianttype
                , prodvariantruleid=prodvariantruleid
                , samplingplanid=samplingplanid
                , supplieraddressid=supplieraddressid
                , productid=productid
                , productversionid=productversionid
                , u_autoreleaseflag=u_autoreleaseflag
                , u_typeofwork=u_typeofwork
                , checkinsdiflag=checkinsdiflag
            )
            new_prodvarientid = response.json()['output']['newkeyid1']

            # Check out product variant.
            response = self.LV.checkout_changelog(sdcid='LV_ProdVariant', keyid1=new_prodvarientid,
                                                  departmentid=self.targetsite)
            changelogid = response.json()['output']['changelogid']

            # Add info to Product Variant Change Log
            self.LV.edit_changelog(keyid1=changelogid, changerequestid=self.changerequestid,
                                   securitydepartment=self.targetsite)

            # Add a Category Item
            if self.catagoryid:
                response = self.LV.create_categoryitem(self.catagoryid, 'LV_ProdVariant', new_prodvarientid)
                if not response.ok:
                    log.success = False
                    log.message = response.text
                    return log

            # Check in Change Log for the Product Variant
            if self.final_version_status_sampling_plan == 'C':
                self.LV.checkin_changelog(changelogid)

        log.message = 'update_productvariant method completed.'
        log.success = True
        return log

    def update_samplingplan(self):
        print('UPDATING SAMPLING PLAN (update_samplingplan)')
        log = self.log
        log.method_name = self.update_samplingplan.__name__

        # IDENTIFY THE SAMPLING PLAN (from source site)
        sublog, samplingplanid, samplingplanversionid = self.verify_sampling_plan_for_source_site(
            productid=self.productid, productrevision=self.productrevision, site=self.sourcesite, source_site_nexus_version=self.source_site_nexus_version)
        print('SAMPLING PLAN ID:', samplingplanid, 'SAMPLINGPLAN VERSION', samplingplanversionid)

        # COPY THE SAMPLEING PLAN.
        new_samplingplanid = f'{self.productid}_Common_{self.targetsite}'

        response = self.LV.copy_sampling_plan_use_case_02(
            old_sampling_plan_id=samplingplanid,
            old_sampling_plan_version_id=samplingplanversionid,
            new_sampling_plan_id=new_samplingplanid,
            security_department=self.targetsite,
            description=f'{self.productid} Common {self.targetsite}'
        )
        if not response.ok:
            log.success = False
            log.message = response.text
            return log

        # CHECK OUT THE NEW SAMPLING PLAN:
        response = self.LV.checkout_changelog(sdcid='LV_SamplingPlan', keyid1=new_samplingplanid, keyid2='1',
                                              departmentid=self.targetsite, changerequestid=self.changerequestid)
        if not response.ok:
            log.success = False
            log.message = response.text
            return log
        changelogid = response.json()['output']['changelogid']

        # REMOVE SPEC/S FROM THE SAMPLING PLAN.  THEN ADD NEW SPECS.
        df = self.LV.get_sampling_plan_specs(s_samplingplanid=new_samplingplanid,
                                             s_samplingplanversionid='1')  # NOTE: versionid should always be 1, as we are created it for the first time.
        print('TROUBLE SHOOTING...')
        for index, row in df.iterrows():
            print('INDEX', index)
            old_spec_s_samplingplanitemno = row['s_samplingplanitemno']
            old_specid = str(row['itemkeyid1'])
            new_specid = old_specid.replace(f'_{self.sourcesite}', f'_{self.targetsite}')
            new_s_samplingplanversionid = str(row['s_samplingplanversionid'])

            print('INDEX', index, 'OLD SPEC', old_specid, 'NEW SPEC', new_specid)

            # Get Sampling Plan Spec Details, before deleteing the spec.  As these will be needed when adding the new spec.
            df_details = self.LV.get_sampling_plan_spec_details(
                s_samplingplanid=new_samplingplanid,
                s_samplingplanversionid=new_s_samplingplanversionid,
                specid=old_specid)
            samplingplan_spec_details = df_details['s_samplingplandetailno'].tolist()
            print('**** SAMPLING PLAN SPEC DETAILS LIST ****', samplingplan_spec_details)

            # DELETE OLD SPEC
            response = self.LV.delete_sampling_plan_detail_spec(
                s_samplingplanid=new_samplingplanid,
                s_samplingplanversionid=new_s_samplingplanversionid,
                s_samplingplanitemno=old_spec_s_samplingplanitemno)
            if not response.ok:
                log.success = False
                log.message = response.text
                return log

            new_spec_s_samplingplanitemno = old_spec_s_samplingplanitemno
            print('SAMPLING PLAN ITEM NUMBER', new_spec_s_samplingplanitemno)
            # time.sleep(1)
            response = self.LV.add_sampling_plan_detail_spec(
                s_samplingplanid=new_samplingplanid,
                s_samplingplanversionid=new_s_samplingplanversionid,
                s_samplingplanitemno=new_spec_s_samplingplanitemno,
                specid=new_specid,
                specversionid='C',
                checkinsdiflag='N')
            if not response.ok:
                log.success = False
                log.message = response.text
                return log

            # UPDATE NEWLY ADDED SPEC WITH THE DETAILS (CHECK BOXES)
            response = self.LV.set_sampling_plan_detail_spec_checkbox(
                s_samplingplanid=new_samplingplanid,
                s_samplingplanversionid=new_s_samplingplanversionid,
                specid=new_specid,
                s_samplingplandetailnos_list=samplingplan_spec_details)
            if not response.ok:
                log.success = False
                log.message = response.text
                return log

            # MOVE THE SPEC TO USER POSITION ON (ON THE TO OF THE LIST) # NOTE: Sometimes the useresquence shows up as null, and have to use EditSDIDetail to set it to 1.
            response = self.LV.set_sampling_plan_detail_spec_to_top(
                s_samplingplanid=new_samplingplanid,
                s_samplingplanversionid=new_s_samplingplanversionid,
                s_samplingplanitemno=new_spec_s_samplingplanitemno,
                specid=new_specid,
                usersequence=f'{index + 1}'
            )
            if not response.ok:
                log.success = False
                log.message = response.text
                return log

            # Add a Category Item
            if self.catagoryid:
                response = self.LV.create_categoryitem(self.catagoryid, 'LV_SamplingPlan', new_samplingplanid)
                if not response.ok:
                    log.success = False
                    log.message = response.text
                    return log

        # PROMOTE SAMPLING PLAN TO CURRENT (IF TRIGGERED BY INPUT)
        if self.final_version_status_sampling_plan == 'C':
            self.LV.set_sampling_plan_version_to_current(s_samplingplanid=new_samplingplanid,
                                                         s_samplingplanversionid=new_s_samplingplanversionid)

        # CHECK IN THE NEW SAMPLING PLAN:
        if self.final_version_status_sampling_plan == 'C':
            response = self.LV.checkin_changelog(changelogid)
        if not response.ok:
            log.success = False
            log.message = response.text
            return log

        log.message = 'Update Sampling Plan Method Completed.'
        log.success = True
        return log

    def update_spec(self):
        log = self.log
        log.method_name = self.update_spec.__name__

        # IDENTIFY the spec from the sourcesite (in C versionstatus) for the latest productid (must be in C versionstatus).
        if self.source_site_nexus_version:
            sublog, spec_df = self.verify_spec_for_site(self.productid, self.sourcesite, specverstat=['C', 'P'], productversion=self.source_site_nexus_version)
        else:
            sublog, spec_df = self.verify_spec_for_site(self.productid, self.sourcesite, productrevision=self.productrevision, specverstat=['C', 'P'])
        for index, row in spec_df.iterrows():
            specid = row['specid']
            specversionid = row['specversionid']

            print('SPECID:', specid, 'SPECVERSIONID:', specversionid)
            if not sublog.success: return sublog

            # COPY the spec & Edit it updating the specid, security department, and land the record in "C" versionstatus.
            sublog, new_specid = self.update_spec_copy(specid, specversionid, self.targetsite, self.productid,
                                                       self.targetsite, self.sourcesite)
            if not sublog.success: return sublog
            category_id = self.catagoryid or None
            sublog = self.update_spec_data(new_specid, '1', self.targetsite, category_id)
            if not sublog.success: return sublog

        log.message = 'Finsiehd Updating Spec/s'
        log.success = True
        return log

    def update_spec_copy(self, specid, specversionid, newsite, productid, new_site, old_site):
        # COPY the spec updating:
        # - the Specification (specid) with the targetsite
        # - the Security Department with the targetsite.
        # - Land the copied spec in "P" versionstatus
        log = self.log
        log.method_name = self.update_spec_copy.__name__

        # For new specid.
        new_specid = specid.replace(f'_{old_site}', f'_{new_site}')

        # Copy the spec.
        response = self.LV.copy_spec(old_specid=specid, old_specversionid=specversionid,
                                     new_specid=new_specid, new_securitydepartment=new_site)

        details = response.json()
        print(details)

        if response.ok:
            log.message = f'New spec created'
            log.success = True
            return log, new_specid
        else:
            log.message = f'{response.text}'
            log.success = False
            return log, new_specid

    def update_spec_data(self, specid, specversionid, site, categoryid):
        log = self.log
        log.method_name = self.update_spec_data.__name__

        # Check Out the record
        response = self.LV.checkout_changelog(
            sdcid='SpecSDC',
            keyid1=specid,
            keyid2=specversionid,
            departmentid=str(site),
            changerequestid=self.changerequestid)
        if not response.ok:
            log.success = False
            log.message = response.text
            return log

        changelogid = response.json()['output']['changelogid']

        # Add a Category Item
        if categoryid:
            response = self.LV.create_categoryitem(categoryid, 'SpecSDC', specid)
            if not response.ok:
                log.success = False
                log.message = response.text
                return log

        # Promote the spec record to C Version Status.
        if self.final_version_status_spec == 'C':
            response = self.LV.set_spec_version_to_current(specid=specid, specversionid=specversionid)
            if not response.ok:
                log.success = False
                log.message = response.text
                return log

        # Check in the record
        if self.final_version_status_spec == 'C':
            response = self.LV.checkin_changelog(changelogid)
        if not response.ok:
            log.success = False
            log.message = response.text
            return log

        log.success = True
        return log

    def verify_change_request(self, changerequestid):
        log = self.log
        log.method_name = self.verify_change_request.__name__

        df = self.LV.get_change_request(changerequestid=changerequestid)

        # Verify that exactly one record was returned that is either 'In Process' or 'Accepted' versionstatus.
        df = df[(df['changerequeststatus'] == 'In Progress') | (df['changerequeststatus'] == 'Accepted')]
        records = df.shape[0]

        # Passes if exactly one record is returned.
        log.message = f'{records} valid Change Record ID records found for changerequestid={changerequestid} in changerequeststatus of "In Process" or "Accepted"'
        if records == 1:
            log.success = True
            return log
        else:
            log.success = False
            return log

    def verify_department(self, departmentid):
        log = self.log
        log.method_name = self.verify_department.__name__

        # NOTE: I have been told that the devgroupflag controls if a site can promote from MDPS to PROD
        sql = """
            SELECT DEPARTMENTID 
            FROM LV_SENSORY_PROD.DEPARTMENT 
            WHERE DEPARTMENTID = '{departmentid}'
                AND DEVGROUPFLAG = 'Y'
                AND ACTIVEFLAG = 'Y' 
        """.format(departmentid=departmentid)

        df = self.LV.query_oracle_to_df(sql)
        records = df.shape[0]

        # Passes if exactly one record is returned.
        log.message = f'{records} valid department records found for departmentid={departmentid}, devgroupflag=Y, and activeflag=Y.'
        if records == 1:
            log.success = True
            return log
        else:
            log.success = False
            return log

    def verify_enovia_mepsep(self, productid, enoviaproductrevision):
        # Verify for the Product that there is at least one valid Enovia MEP/SEP in Release that has an Approved PQR for the site.
        log = self.log
        log.method_name = self.verify_enovia_mepsep.__name__

        supplierids = self.enovia_target_site_supplierids

        # Passes if at least exactly one supplierid.
        log.message = f'{len(supplierids)} valid Supplier IDs found in Enovia for GCAS={productid}.{enoviaproductrevision} with an Approved PQR in either the MEP or SEP'
        print('SUPPLIER COUNT', len(supplierids))
        if len(supplierids) > 0:
            log.success = True
            return log
        else:
            log.success = False
            return log

    def verify_inputs(self):
        log = self.log
        log.method_name = self.verify_inputs.__name__

        # Type of Work
        # if self.productvariant_typeofwork not in ['GxP', 'Non-GxP', 'Non-GxP with Approval']:
        #     log.message = f'productvariant_typeofwork of {self.productvariant_typeofwork} not in ["GxP","Non-GxP", "Non-GxP with Approval"]'
        #     log.success = False
        #     return log

        # Auto Batch Release
        # print(self.auto_batch_release)
        # self.auto_batch_release = self.auto_batch_release[0].upper()
        if self.auto_batch_release not in ["Y","N"]:
            log.message = f'auto_batch_release of {self.auto_batch_release} not in ["Y","N"]'
            log.success = False
            return log

        # Final Version Status of Spec
        if self.final_version_status_spec not in ['P', 'C']:
            log.message = f'final_version_status_spec of {self.final_version_status_spec} not in ["P","C"]'
            log.success = False
            return log

        # Final Version Status of Sampling Plan
        if self.final_version_status_sampling_plan not in ['P', 'C']:
            log.message = f'final_version_status_sampling_plan of {self.final_version_status_sampling_plan} not in ["P","C"]'
            log.success = False
            return log

        # Version status conflict check.
        if self.final_version_status_sampling_plan == 'C' and self.final_version_status_spec == 'P':
            log.message = f'Sampling Plan must be in "C" status before moving sampling plan into "C" status. Inputs were final_version_status_sampling_plan={self.final_version_status_sampling_plan}; final_version_status_spec={self.final_version_status_spec}'
            log.success = False
            return log

        log.success = True
        return log

    def verify_sampling_plan_for_source_site(self, productid, productrevision, site, source_site_nexus_version=None):
        log = self.log
        log.method_name = self.verify_sampling_plan_for_source_site.__name__
        # Verify for the source site that there is a product variant for the productid that references a valid sampling plan.  (e.g. not "No Samples")
        versionstatus = "'C'"
        if source_site_nexus_version:
            versionstatus = "'C', 'P'"
        sql = f"""
            SELECT DISTINCT pv.productid, pv.samplingplanid, pv.productionsiteaddressid, pv.samplingplanversionid
            FROM lv_sensory_prod.s_product p
            JOIN LV_SENSORY_PROD.s_prodvariant pv 
                ON p.s_productid = pv.productid 
                AND p.s_productversionid = pv.productversionid
            WHERE p.s_productid = '{productid}' 
                AND p.versionstatus in ({versionstatus}) 
                AND p.u_referencekey = '{productid}'
                AND pv.productionsiteaddressid = '{site}' 
                AND NOT pv.samplingplanid = 'No Samples'
        """
        if source_site_nexus_version:
            sql += f" AND p.s_productversionid = {source_site_nexus_version}"
        else:
            sql += f" AND p.u_revisionnumber = '{productrevision}'"
        df = self.LV.query_oracle_to_df(sql)
        if df.empty:
            log.success = False
            log.message = f'Could not find any products {productid}.{productrevision} for {site} with provided parameters.'
            return log, None, None

        records = df.shape[0]
        samplingplanid = df.iloc[0]['samplingplanid']
        samplingplanversionid = df.iloc[0]['samplingplanversionid']

        # If the Sampling Plan Version in the Product Variant is NULL, then Lab Vantage uses the Version of the Sampling Plan that is in the Current State.
        if samplingplanversionid == None:
            sql = f"""
                SELECT *
                FROM lv_sensory_prod.s_samplingplan
                WHERE s_samplingplanid = '{samplingplanid}'
                    AND versionstatus = 'C'
            """
            df = self.LV.query_oracle_to_df(sql)
            samplingplanversionid = df.iloc[0]['s_samplingplanversionid']

        log.message = f'{records} unique valid sampling plans were found for u_referencekey={productid}, u_revisionnumber={productrevision}.'
        if records == 1:
            log.success = True
            return log, samplingplanid, samplingplanversionid
        else:
            log.success = False
            return log, None, None

    def verify_suppliers_are_in_labvantage(self, supplierids):
        log = self.log
        log.method_name = self.verify_suppliers_are_in_labvantage.__name__
        # Verify that the valid suppliers from Enovia are in LabVantage

        for supplierid in supplierids:

            df = self.LV.get_addresses(f'00{supplierid}')
            records = df.shape[0]

            if records == 0:
                log.message = f'Enovia Supplier ID {supplierid}(00{supplierid}) was not found in LabVantage Address table'
                log.success = False
                return log

        log.message = f'Enovia Supplier IDs {supplierids} were found in LabVantage Address table'
        log.success = True
        return log

    def verify_productid(self, productid):
        log = self.log
        log.method_name = self.verify_productid.__name__

        sql = f"""
            SELECT * FROM lv_sensory_prod.s_product
            WHERE s_productid = '{productid}'
            AND versionstatus in ('C','P')
        """.format(productid=productid)

        df = self.LV.query_oracle_to_df(sql)
        records = df.shape[0]

        # Passes if at least one record is returned.
        log.message = '{n} valid product records found for productid={productid} and versionstatus in [C,P].'.format(
            n=records, productid=productid)
        if records > 0:
            log.success = True
            return log
        else:
            log.success = False
            return log

    def verify_productrevision(self, productid, productrevision):
        log = self.log
        log.method_name = self.verify_productrevision.__name__

        u_referencekey = f'{productid}'
        u_revisionnumber = f'{productrevision}'

        sql = f"""
            SELECT * FROM lv_sensory_prod.s_product
            WHERE s_productid = '{productid}'
            AND u_referencekey = '{u_referencekey}'
            AND u_revisionnumber = '{u_revisionnumber}'
            AND versionstatus in ('C','P')
        """

        df = self.LV.query_oracle_to_df(sql)
        records = df.shape[0]

        # Passes if at least one record is returned.
        log.message = f'{str(records)} valid product records found for productid={productid}, u_referencekey={u_referencekey}, u_revisionnumber={u_revisionnumber} and versionstatus in [C,P].'
        if records > 0:
            log.success = True
            return log
        else:
            log.success = False
            return log

    def verify_product_variants(self, productid, site):
        # Verify that if Product Variants exist for the site.  If Yes, True, if No, False.
        log = self.log
        log.method_name = self.verify_product_variants.__name__

        sql = f"""
            SELECT *
            FROM LV_SENSORY_PROD.s_prodvariant pv
            WHERE pv.samplingplanid like ('{productid}%{site}')
        """

        df = self.LV.query_oracle_to_df(sql)
        records = df.shape[0]

        # Passes if at least one record is returned.
        log.message = f'{str(records)} Product Variant Records with Sampling Reference found for Site={site}'

        if records > 0:
            log.success = True
            return log
        else:
            log.success = False
            return log

    def verify_sampling_plan_multi_spec(self, productid, site, sp_final_status, spec_final_status):
        # For multi spec sampling plans, final_version_status_spec and final_version_status_sampling plan must = 'P'.
        log = self.log
        log.method_name = self.verify_sampling_plan_multi_spec.__name__
        versionstatus = "'C'"
        if self.source_site_nexus_version:
            versionstatus = "'C', 'P'"
        # Query to find specs on sampling plan.
        sql = f"""
            SELECT DISTINCT spi.*
            FROM LV_SENSORY_PROD.s_product p
            JOIN LV_SENSORY_PROD.s_prodvariant pv ON p.s_productid = pv.productid AND p.s_productversionid = pv.productversionid
            JOIN LV_SENSORY_PROD.s_samplingplan sp ON pv.samplingplanid = sp.s_samplingplanid AND sp.versionstatus in ({versionstatus})
            JOIN LV_SENSORY_PROD.s_spitem spi ON sp.s_samplingplanid = spi.s_samplingplanid AND sp.s_samplingplanversionid = spi.s_samplingplanversionid
            WHERE p.s_productid = '{productid}'
                AND p.versionstatus in ({versionstatus})
                AND sp.securitydepartment = '{site}'
                AND spi.itemsdcid = 'SpecSDC'
        """
        df = self.LV.query_oracle_to_df(sql)
        records = df.shape[0]

        log.message = f"{records} Specs on Sampling Plan"
        if records == 0:
            log.success = False
            return log
        elif records == 1 or (records > 1 and sp_final_status == 'P' and spec_final_status == 'P'):
            log.success = True
            return log
        else:
            log.success = False
            log.message = 'Multi Spec, must final version status must be P for both sampling plan and spec. ' + log.message
            return log

    def verify_spec_for_site(self, productid, site, productrevision = None, prodverstat=None, spverstat=None, specverstat=None, productversion=None):
        if prodverstat is None:
            prodverstat = ['C', 'P']
        if spverstat is None:
            spverstat = ['C', ]
        if specverstat is None:
            specverstat = ['C', ]
        log = self.log
        log.method_name = self.verify_spec_for_site.__name__
        prodverstat = ','.join([f"'{value}'" for value in prodverstat])
        spverstat = ','.join([f"'{value}'" for value in spverstat])
        specverstat = ','.join([f"'{value}'" for value in specverstat])
        product_select_sql = f"""SELECT p.* 
                FROM lv_sensory_prod.s_product p
                WHERE p.s_productid = '{productid}'
                AND p.u_referencekey = '{productid}'
                AND p.versionstatus in ({prodverstat})
        """
        if productversion:
            product_select_sql += f" AND p.s_productversionid = {productversion}"
        if productrevision:
            product_select_sql += f" AND p.u_revisionnumber = '{productrevision}'"
        sql = f"""
            -- Product in version status "C" (or "P" if source revision key).
            WITH cteProduct AS (
                {product_select_sql}
            )
            -- All Product Variants for Product/Version
            ,cteProductVariant AS (
                SELECT pv.*
                FROM cteProduct p
                JOIN lv_sensory_prod.s_prodvariant pv ON p.s_productid = pv.productid AND p.s_productversionid = pv.productversionid
            )
            -- All Sampling Plans Based on Product Variants that are in "C" (or "P" if source revision key) versionstatus
            ,cteSamplingPlan AS (
                -- samplingplanid is NULL in Product Variant, then fetch the versionstatus="C" (or "P" if source revision key) sampling plan version.
                SELECT DISTINCT sp.*
                FROM lv_sensory_prod.s_samplingplan sp
                JOIN cteProductVariant pv ON pv.samplingplanid = sp.s_samplingplanid
                WHERE sp.versionstatus in ({spverstat})
                -- samplingplanid Version is specified in the Product Varient, then find the matching version.
                UNION ALL
                SELECT DISTINCT sp.*
                FROM lv_sensory_prod.s_samplingplan sp
                JOIN cteProductVariant pv ON pv.samplingplanid = sp.s_samplingplanid AND pv.samplingplanversionid = sp.s_samplingplanversionid
                WHERE sp.versionstatus in ({spverstat})
            )
            ,cteSpItem AS (
                SELECT spi.* 
                FROM lv_sensory_prod.s_spitem spi
                JOIN cteSamplingPlan sp ON spi.s_samplingplanid = sp.s_samplingplanid AND spi.s_samplingplanversionid = sp.s_samplingplanversionid  
            )
            --Spec are linked directly on the Sampling Plan vs the Workitem (Test Method)
            ,cteSpec AS (
                SELECT s.*
                FROM lv_sensory_prod.spec s
                JOIN cteSpItem spi ON itemsdcid = 'SpecSDC' AND spi.itemkeyid1 = s.specid
            )
            --SELECT * FROM cteProduct
            --SELECT * FROM cteProductVariant
            --SELECT * FROM cteSamplingPlan
            --SELECT * FROM cteSpItem
            SELECT * FROM cteSpec WHERE specid LIKE ('%{site}') AND versionstatus in ({specverstat})
        """

        df = self.LV.query_oracle_to_df(sql)
        records = df.shape[0]
        print('SPEC RECORDS:', records)

        # Passes if exactly one record is returned.
        log.message = f'{records} valid spec records found for productid={productid} site={site}.'
        if records > 0:
            log.success = True
            return log, df
        else:
            log.success = False
            return log, pd.DataFrame()


class MdmaTest:
    def __init__(self, mdma_config):
        self.LV = LabVantage.Services(mdma_config=mdma_config)
        self.enovia = Enovia.Enovia(mdma_config=mdma_config)
        print('Instanting the MDMA Test Class...')

    def test_identify_records_for_testing(self, productid):
        print('Identifing records for testing...')

        # Get the product and revision
        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_product
            WHERE s_productid = '{productid}'
                AND versionstatus = 'C'
        """
        df = self.LV.query_oracle_to_df(sql)
        u_referencekey = df.iloc[0]['u_referencekey']
        if '.' in u_referencekey:
            gcas, revision = u_referencekey.split('.')
            print(u_referencekey)
        else:
            gcas = u_referencekey
            revision = df.iloc[0]['u_revisionnumber']
        print(gcas, revision)

        # Fetch Enovia Valid sites for the material.
        df = self.enovia.fetch_sites_suppliers(gcas, revision)

        mepsep_sites = df['site'].tolist()

        # Find specs that have been created for product.
        sql = f"""
            SELECT *
            FROM lv_sensory_prod.spec
            WHERE specid like ('{productid}_Common%')
        """
        df = self.LV.query_oracle_to_df(sql)
        spec_sites = df['securitydepartment'].tolist()

        # Find sites that have been set up CMT in LabVantage
        lv_sites = self.LV.get_department_list()

        # Find sites that can be used for testing that don't have a spec set up yet.
        sites = list(set(mepsep_sites) - set(spec_sites))
        sites = list(set(sites).intersection(lv_sites))
        sites.sort()
        print('NEW SITES WITH SUPPLIERS:', sites)


if __name__ == '__main__':
    mdma_config = C.MdmaConfig()
    print('ENVIRONMENT', mdma_config.environment)

    if False:
        TEST = MdmaTest(mdma_config)
        TEST.test_identify_records_for_testing(
            '13045251')  # JF 6/8: XML Parsing failing on 10045991.  Need to investigate in the future.

    elif True:

        if mdma_config.environment == 'nx-s.pg.com':
            changerequestid = 'CR-20230202-00001'
        elif mdma_config.environment == 'nx-d.pg.com':
            changerequestid = 'CR-20210811-00001'
        elif mdma_config.environment == 'nx-t.pg.com':
            changerequestid = 'CR-20230321-00001'
        elif mdma_config.environment == 'nx-q.pg.com':
            changerequestid = 'CR-20230224-00001'

        UC = UseCase02LocalizeMaterial(
            productid='13045251'
            , enoviaproductrevision='012'
            , sourcesite='4811'  # '2667'
            , targetsite='0386'
            , changerequestid=changerequestid
            , catagoryid='MDMA Category Test'
            , productvariant_typeofwork='Non-GxP'
            , productvariant_autobatchapproval='N'  # Must be either "Y" or "N"
            , productvariant_distributionregion=''
            , final_version_status_spec='P'  # Must be either "P" or "C"
            , final_version_status_sampling_plan='P'  # Must be either "P" or "C"
            , mdma_config=mdma_config
        )
        LV = LabVantage.Services(mdma_config=mdma_config)

        log = UC.run_businesslogic()
        print(json.dumps(log.__dict__, indent=4))

        if log.success:
            import services.test_scripts.usecase002

            UC2TEST = services.test_scripts.usecase002.TestScripts02(
                productid=UC.productid
                , enoviaproductrevision=UC.productrevision
                , sourcesite=UC.sourcesite
                , targetsite=UC.targetsite
                , changerequestid=UC.changerequestid
                , catagoryid=UC.catagoryid
                , productvariant_typeofwork=UC.productvariant_typeofwork
                , auto_batch_release=UC.auto_batch_release
                , final_version_status_spec=UC.final_version_status_spec
                , final_version_status_sampling_plan=UC.final_version_status_sampling_plan
                , mdma_config=mdma_config
            )
