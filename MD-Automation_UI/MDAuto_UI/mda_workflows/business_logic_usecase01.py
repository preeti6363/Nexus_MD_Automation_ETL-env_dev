# Wires up a new FPP based on the sctructure of an existing FPP.
import pandas as pd
import json

# import .services.labvantage as LabVantage
# import .services.models as M
# import .services.config as C

try:
    from .services.labvantage import Services
    from .services.models import Log
    from .services.config import MdmaConfig
except ImportError:
    from services.labvantage import Services
    from services.models import Log
    from services.config import MdmaConfig

class UseCase01NewFppReplacesOldFpp:
    def __init__(self
        ,new_fpp_gcas = None
        ,new_fpp_revision = None
        ,is_new_fpp_in_controlled_release = None
        ,new_fpp_final_status = None
        ,old_fpp_gcas = None
        ,old_fpp_revision = None
        ,old_fpp_nexus_product_version = None
        ,is_old_fpp_in_controlled_release = None
        ,change_request_id = None
        ,change_request_department = None
        ,categoryid = None
        ,labvantage = None
        ):

        # Initialize Variables
        self.new_fpp_gcas = new_fpp_gcas
        self.old_fpp_gcas = old_fpp_gcas
        
        self.new_fpp_revision = new_fpp_revision
        self.old_fpp_revision = old_fpp_revision
        self.old_fpp_nexus_product_version = old_fpp_nexus_product_version

        self.new_fpp_final_status = new_fpp_final_status
        
        self.is_new_fpp_in_controlled_release = 'Y' if is_new_fpp_in_controlled_release else 'N'
        self.is_old_fpp_in_controlled_release = 'Y' if is_old_fpp_in_controlled_release else 'N'
        
        self.change_request_id = change_request_id
        self.change_request_department = change_request_department
        if categoryid and str(categoryid).lower() in ('', 'nan'):
            categoryid = None
        self.categoryid = categoryid 

        # Categories SDCIDs, are the SDCIDs that are checked / created for Category.
        self.category_sdcids = ['Product','LV_SamplingPlan','LV_ProdVariant']

        # Create an instance of the LabVantage Services Class: NOTE: Remember to Close the connection when done.
        self.LV = labvantage

        # Log Variables for this class
        self.log = Log()
        self.log.environment = self.LV.mdma_config.environment  # 'non-production'
        self.log.module_name = 'business_logic.py'
        self.log.class_name = 'UseCase01NewFppReplacesOldFpp'

       
    def copy_product_variant(self, old_prodvariantid, department, new_prodvariantdesc, new_s_productid, new_s_productversionid, u_autoprintlabelflag=None):
        # For Controlled Release Scenerio

        response = self.LV.copy_product_variant(
            old_prodvariantid,
            new_prodvariantdesc=new_prodvariantdesc,
            new_productid = new_s_productid,
            new_productversionid = new_s_productversionid,
            u_autoprintlabelflag=u_autoprintlabelflag
            )

        new_prodvarientid = response.json()['output']['newkeyid1']

        # Check out Product Variant
        response = self.LV.checkout_changelog(sdcid='LV_ProdVariant',keyid1=new_prodvarientid, departmentid=department, changerequestid=self.change_request_id)
        new_product_variant_changelogid = response.json()['output']['changelogid']

        # Edit Change Log to Add Security Department
        self.LV.edit_changelog(keyid1=new_product_variant_changelogid, securitydepartment=department)

        # STEP 2B: Add in PROCESS GROUPS to NEW PRODUCT VARIANT, so same as OLD PRODUT VARIANT.
        print('PRODUCT VARIANTS','old_prodvariantid',old_prodvariantid, 'new_prodvariantid',new_prodvarientid)

        # Get Old Process Groups
        processgroupitems_df = self.LV.get_processgroupitems(itemsdcid='LV_ProdVariant',itemkeyid1=old_prodvariantid)
        print('OLD PROCESS GROUP DATA FRAME')
        print(processgroupitems_df)
        if not processgroupitems_df.empty:
            # Create new Process Group Items. NOTE: Adds process groups to new product.
            new_processgroupitems_df = processgroupitems_df
            new_processgroupitems_df['itemkeyid1'] = new_prodvarientid
            self.LV.create_processgroupitems(new_processgroupitems_df)

        # STEP 2C: Add in CATEGORY to NEW PRODUCT VARIANT.
        if self.categoryid:
            self.LV.create_categoryitem(self.categoryid, 'LV_ProdVariant', new_prodvarientid)

        # STEP 2D: Remove CATEGORIES from NEW PRODUCT VARIANT.  NOTE: Should only include the Category that is in Scope.
        df = self.LV.get_categoryitem(keyid1=new_prodvarientid)
        df = df[df['categoryid'] != self.categoryid]
        print(df)
        self.LV.delete_categoryitems(df)

        # STEP 2Z: Check in Product Variant
        if self.new_fpp_final_status and self.new_fpp_final_status == 'C' or self.is_new_fpp_in_controlled_release == 'Y':
            self.LV.checkin_changelog(new_product_variant_changelogid)

    def copy_sampling_plans(self, old_samplingplanid_list, new_s_productid, versionstatus="'C', 'P'"):
        # For non-Controlled Release Scenerio

        # Create New Sampling Plan IDs
        for old_samplingplanid in old_samplingplanid_list:
            old_sampling_plan_df = self.LV.get_sampling_plans(s_samplingplanid=old_samplingplanid, versionstatus=versionstatus)
            
            # Ensure there is only one sampling plan returned for the site.
            if old_sampling_plan_df.shape[0] != 1:
                log = self.log
                log.success = False
                log.message = f'Did the fine a unique Sampling Records in Version Status ("C" or "P") for {old_samplingplanid}.'
                return log
            
            # Get the samplingplanversionid for the current state of the old sampling plan.
            old_s_samplingplanversionid = old_sampling_plan_df.iloc[0]['s_samplingplanversionid']
            old_securitydepartment = old_sampling_plan_df.iloc[0]['securitydepartment']
            
            # Create the new sampling plan id.
            new_samplingplanid = str(new_s_productid) + '_Common_' + str(old_securitydepartment)
            print(old_samplingplanid,old_s_samplingplanversionid,new_samplingplanid)
        
            # Copy Sampling Plan
            response = self.LV.copy_sampling_plan(old_samplingplanid, old_s_samplingplanversionid, new_samplingplanid, versionstatus='P')

            samplingplanid = response.json()['output']['newkeyid1']
            samplingplanversionid = response.json()['output']['newkeyid2']
            
            # Check Out Sampling Plan
            response = self.LV.checkout_changelog(
                sdcid='LV_SamplingPlan', 
                keyid1=samplingplanid, 
                keyid2=samplingplanversionid, 
                departmentid=str(old_securitydepartment), 
                changerequestid=self.change_request_id)
            
            samplingplan_changelogid = response.json()['output']['changelogid']

            # Add a Category Item
            if self.categoryid:
                self.LV.create_categoryitem(self.categoryid, 'LV_SamplingPlan', new_samplingplanid)

            # Update the Sampling Plan Change Log, linking the Change Request and Adding Security Department.
            self.LV.edit_changelog(keyid1=samplingplan_changelogid, changerequestid=self.change_request_id, securitydepartment=old_securitydepartment)

            # Promote the Sampling Plan to C Version Status
            if self.is_new_fpp_in_controlled_release == 'Y' or self.new_fpp_final_status == 'C':
                self.LV.set_sampling_plan_version_to_current(s_samplingplanid=samplingplanid, s_samplingplanversionid=samplingplanversionid)

                # Check in Change Log for the Sampling Plan
                self.LV.checkin_changelog(samplingplan_changelogid)

    def create_product_variants(self, old_product_variant_df, new_s_productid, new_s_productversionid):
        # For non-Controlled Release Scenerio
        new_product_variant_df = old_product_variant_df
        for index, row in old_product_variant_df.iterrows():
            site = row['productionsiteaddressid']
            new_product_variant_df.at[index,'productid'] = new_s_productid
            new_product_variant_df.at[index,'productversionid'] = new_s_productversionid
            new_product_variant_df.at[index,'samplingplanid'] = new_s_productid + '_Common_' + site
            new_product_variant_df.at[index,'prodvariantdesc'] = new_s_productid + '_Common_' + site

            print(index, row)
            response = self.LV.create_product_variant(new_product_variant_df.iloc[[index]], checkinsdiflag='Y')
            new_prodvarientid = response.json()['output']['newkeyid1']

            # Check out Change Log
            response = self.LV.checkout_changelog(sdcid='LV_ProdVariant', keyid1=new_prodvarientid, departmentid=site, changerequestid=self.change_request_id)
            prodvariant_changelogid = response.json()['output']['changelogid']
            
            # Add a Category Item
            if self.categoryid:
                self.LV.create_categoryitem(self.categoryid, 'LV_ProdVariant', new_prodvarientid)

            # Add info to Product Variant Change Log
            self.LV.edit_changelog(keyid1=prodvariant_changelogid, changerequestid=self.change_request_id, securitydepartment=row['productionsiteaddressid'])

            # Check in Change Log for the Product Variant
            if (self.new_fpp_final_status and self.new_fpp_final_status == 'C') or self.is_new_fpp_in_controlled_release == 'Y':
                self.LV.checkin_changelog(prodvariant_changelogid)

    def create_starting_records(self, new_fpp_gcas):
        # Simulates the enovia for the creation of a product record.
        def create_new_product(): 
            s_productid = str(new_fpp_gcas)
            u_revisionnumber = '001'
            s_productversionid = 1
            productdesc = s_productid + ' TEST'
            productclassification = 'Finished Product Part'
            sampletypeid = 'Finished'
            versionstatus = 'P'
            checkinsdiflag = "Y"
            productmodeflag = "F"

            cols = [
                's_productid',
                'u_revisionnumber',
                's_productversionid',
                'productdesc',
                'productclassification',            
                'sampletypeid',            
                'versionstatus',            
                'checkinsdiflag',            
                'productmodeflag',            
                ]

            data = [
                s_productid,
                u_revisionnumber,
                s_productversionid,
                productdesc,
                productclassification,            
                sampletypeid,            
                versionstatus,            
                checkinsdiflag,            
                productmodeflag,            
            ]
            
            df = pd.DataFrame([data],columns=cols)
            self.LV.create_products(df)

            return df
        create_new_product(new_fpp_gcas)
        
    def get_change_request_id(self,change_request_id):
        print('*** CHANGE REQUEST: Evaluating if there is a an "In Progress" change request that can be used that matches the discripition requested...')
        print(change_request_id)
        df = self.LV.get_change_request(changerequestid=change_request_id)
        print(df)
        
        # Use the change request found.
        if df.shape[0] == 1:
            change_request_id = df.iloc[0]['changerequestid']
            print('Change Request already exists.')
        
        # Error out, as more than one matching Change Request found.
        else:
            change_request_id = None
            print('Error: More than one matching Change Request found')
        
        return change_request_id

    def run_business_logic(self):
        
        # FETCH LV STARTING INFO
        new_product_df = self.LV.get_products(s_productid=self.new_fpp_gcas)
        old_product_df = self.LV.get_products(s_productid=self.old_fpp_gcas)

        # VERIFICATION CHECKS.
        # Are Inputs Valid?
        # Are both NEW and OLD FPP IN "Controlled Release" or NOT IN "Controlled Release"?
        log = self.verify_inputs()
        print(log)
        if log.message == 'FAILED':
            return log

        # Is New & Old FPP PRODUCT in LabVantage?
        sublog = self.verify_productid(self.new_fpp_gcas, self.new_fpp_revision)
        print(sublog)
        if not sublog.success: return sublog

        sublog = self.verify_productid(self.old_fpp_gcas, self.old_fpp_revision, prodversionid=self.old_fpp_nexus_product_version)
        print(sublog)
        if not sublog.success: return sublog

        # Is new FPP PRODUCT VARIANT in Lab Vantage?  
        # NOTE: Enovia should not be creating Product Variants for FPPs as Activated by default in Enovia is FALSE.

        # Is a Validate Change Request Department Provided?
        departments = self.LV.get_department_list()
        print(departments)
        print(self.change_request_department)
        if self.change_request_department not in departments:
            log.success = False
            log.message = f'FAILED: The change_request_department {self.change_request_department} is not an active department in the LabVantage Department Table'
            return log

        # CREATE CATEGORIES & CHANGE REQUESTS IF THEY DON'T EXIST
        # Change Request
        self.change_request_id = self.get_change_request_id(self.change_request_id)
        print(self.change_request_id)
        if self.change_request_id == None:
            log = self.log
            log.success = False
            log.message = f'Unable to locate the Change Request ID: {self.change_request_id}'
            log.method_name = 'run_business_logic'
            return log

        # Categories.
        if self.categoryid:
            self.LV.create_categories_if_not_existing(self.categoryid, self.category_sdcids, self.change_request_id, self.change_request_department)
        
        # IS OR IS NOT CONTROLLED RELEASE
        if self.is_new_fpp_in_controlled_release == 'N' and self.is_old_fpp_in_controlled_release == 'N':
            log = self.run_business_logic_for_non_controlled_release()
        elif self.is_new_fpp_in_controlled_release == 'Y' and self.is_old_fpp_in_controlled_release == 'Y':
            log = self.run_business_logic_for_controlled_release()
        else:
            log = self.log
            log.success = False
            log.message = 'Failed to determine if it was or was not in controlled release'
            log.method_name = 'run_business_logic'                  
        return log

    def run_business_logic_for_controlled_release(self):
        print('run_business_logic_for_controlled_release')        
        
        # STEP 1: FETCH RELEVANT INFORMATION:

        # Get the NEW FPP PRODUCT 
        new_s_productid=self.new_fpp_gcas
        new_product_df = self.LV.get_products(s_productid=new_s_productid, u_revisionnumber=self.new_fpp_revision)
        if new_product_df.shape[0] != 1:
            log = self.log
            log.success = False
            log.message = f'Did not find a unique product record during product search for NEW FPP RPODUCT {new_s_productid}.'
            return log
        new_s_productversionid = new_product_df.iloc[0]['s_productversionid']
    
        # Get the OLD FPP PRODUCT 
        old_s_productid = self.old_fpp_gcas
        old_product_df = self.LV.get_products(s_productid=old_s_productid, s_productversionid=self.old_fpp_nexus_product_version, u_revisionnumber=self.old_fpp_revision)
        if old_product_df.shape[0] != 1:
            log = self.log
            log.success = False
            log.message = f'Did not find a unique product record during product search for OLD FPP RPODUCT: {old_s_productid}.{self.old_fpp_revision}'
            return log
        old_s_productversionid = old_product_df.iloc[0]['s_productversionid']
        old_product_versionstatus = old_product_df.iloc[0]['versionstatus']

        # Get the OLD FPP PRODUCT VARIANTS 
        old_product_variant_df = self.LV.get_product_variants(productid=old_s_productid, productversionid=old_s_productversionid)
        if old_product_variant_df.empty:
            log = self.log
            log.success = False
            log.message = f'No product variant for Product {old_s_productid}.{old_s_productversionid}'
            log.method_name = 'run_business_logic_for_controlled_release'
            return log

        # Get the NEW FPP PRODUCT VARIANTS 
        new_product_variant_df = self.LV.get_product_variants(productid=new_s_productid, productversionid=new_s_productversionid)

        # STEP 2: Perform tests to ensure the records are set up as expected prior to creating Sampling Plans and Product Variants.

        # Test to ensure the the OLD PRODUCT is in VERSIONSTATUS C
        # if old_product_versionstatus != 'C':
        #     log = self.log
        #     log.success = False
        #     log.message = f'OLD PRODUCT is not in versionstatus of "C". {str(old_s_productid)}.{str(old_product_versionstatus)}'
        #     return log

        # Test to ensure there are no Product Variants for the New FPP.  Terminate if there are.
        if new_product_variant_df.shape[0] != 0:
            log = self.log
            log.success = False
            log.message = 'NEW FPPS Should not have any PRODUCT VARIANTS, as enovia should set ACTIVATED = FALSE, and therefore the Enovia LabVantage Integration should not create any PRODUCT VARIATNS against the new FPP.  There fore this automation terminated taking any action.'
            return log

        # Test to ensure that there is only one Product Variant for each site.
        if not old_product_variant_df['productionsiteaddressid'].is_unique:
            log = self.log
            log.success = False
            log.message = 'For the Old PRODUCT VARIANTS, multeple Product Variants found for a given site. There can be only one valid Product Variant per site for this automation to run.'
            return log

        # STEP 2A: COPY PRODUCT VARIANT FROM OLD FPP PRODUCT VARIANT.  NOTE: Uses the same Sampling Plan as Old Product Variant.

        old_prodvariantid = old_product_variant_df.iloc[0]['s_prodvariantid']
        department = old_product_variant_df.iloc[0]['productionsiteaddressid']
        new_prodvariantdesc = str(new_s_productid) + ' Common ' + str(department)
        u_autoprintlabelflag = old_product_variant_df.iloc[0].get('u_autoprintlabelflag')
        self.copy_product_variant(
            old_prodvariantid,
            department,
            new_prodvariantdesc,
            new_s_productid,
            new_s_productversionid,
            u_autoprintlabelflag=u_autoprintlabelflag
        )

        # STEP 3: UPDATE PRODUCT
        self.update_product(new_s_productid, new_s_productversionid, self.categoryid, self.change_request_id, self.change_request_department)
        
        # STEP 99: RETURN LOG MESSAGE IF SUCESSFUL.
        print('*** END BUSINESS LOGIC')
        log = self.log
        log.success = True
        log.message = 'Business logic for controlled release ran as expected.'
        log.method_name = 'run_business_logic_for_controlled_release'

        return log        

    def run_business_logic_for_non_controlled_release(self):
        # Create's Product Variant if it does not exists.
        # Copy's sampling plan.
        # Updates Product Variant with new sampling plan.
        print('run_business_logic_for_non_controlled_release')
        self.log.method_name = 'run_business_logic_for_non_controlled_release'

        # STEP 1: FETCH RELEVANT INFORMATION:

        # Get the NEW FPP PRODUCT 
        new_s_productid=self.new_fpp_gcas
        new_product_df = self.LV.get_products(s_productid=new_s_productid, u_revisionnumber=self.new_fpp_revision)
        if new_product_df.shape[0] != 1:
            log = self.log
            log.success = False
            log.message = f'Did not find a unique product record for {new_s_productid}.{self.new_fpp_revision}.'
            return log
        new_s_productversionid = new_product_df.iloc[0]['s_productversionid']
    
        # Get the OLD FPP PRODUCT 
        old_s_productid = self.old_fpp_gcas
        old_product_df = self.LV.get_products(s_productid=old_s_productid, s_productversionid=self.old_fpp_nexus_product_version, u_revisionnumber=self.old_fpp_revision)
        if old_product_df.shape[0] != 1:
            log = self.log
            log.success = False
            log.message = 'Did not find a unique product record during product search for OLD FPP RPODUCT.'
            return log
        old_s_productversionid = old_product_df.iloc[0]['s_productversionid']
        old_product_versionstatus = f"'{old_product_df.iloc[0]['versionstatus']}'"

        # Get the OLD FPP PRODUCT VARIANTS 
        old_product_variant_df = self.LV.get_product_variants(productid=old_s_productid, productversionid=old_s_productversionid, productionsiteaddressid=self.change_request_department)

        # Get the NEW FPP PRODUCT VARIANTS 
        new_product_variant_df = self.LV.get_product_variants(productid=new_s_productid, productversionid=new_s_productversionid, productionsiteaddressid=self.change_request_department)

        # STEP 2: Perform tests to ensure the records are set up as expected prior to creating Sampling Plans and Product Variants.

        # Test to ensure there are no Product Variants for the New FPP.  Terminate if there are.
        if new_product_variant_df.shape[0] != 0:
            log = self.log
            log.success = False
            log.message = 'NEW FPPS Should not have any PRODUCT VARIANTS, as enovia should set ACTIVATED = FALSE, and therefore the Enovia LabVantage Integration should not create any PRODUCT VARIATNS against the new FPP.  There fore this automation terminated taking any action.'
            return log

        # Test to ensure that there is only one Product Variant for each site.
        if not old_product_variant_df['productionsiteaddressid'].is_unique:
            log = self.log
            log.success = False
            log.message = 'For the Old PRODUCT VARIANTS, multeple Product Variants found for a given site. There can be only one valid Product Variant per site for this automation to run.'
            return log

        # STEP 3: CREATE NEW SAMPLING PLANS
        
        # Get list of Sampling Plans
        old_samplingplanid_list = old_product_variant_df['samplingplanid'].to_list()
        self.copy_sampling_plans(old_samplingplanid_list, new_s_productid, old_product_versionstatus)

        #  STEP 4: CREATE PRODCUCT VARIANTS.  Creates new Product Variants.
        self.create_product_variants(old_product_variant_df, new_s_productid, new_s_productversionid)

        # STEP 5: UPDATE PRODUCT
        self.update_product(new_s_productid, new_s_productversionid, self.categoryid, self.change_request_id, self.change_request_department)
        
        # STEP 99: RETURN LOG MESSAGE IF SUCESSFUL.
        log = self.log
        log.success = True
        log.message = 'Business logic for non controlled release ran as expected.'
        log.method_name = 'run_business_logic_for_non_controlled_release'
    
        return log

    def update_product(self, productid, productversionid, categoryid, changerequestid, departmentid):
        # NOTE:
        # Checks out Product
        # Adds Change Request to Product Change Log.
        # Adds new Category.
        # Removes Old Categories.
        # Upversions to 'C' Version Status if needed 

        print('*** START PRODUCT UPDATE')

        attributes = locals()

        log = self.log
        log.method_name = 'update_product'
        
        # Checks to ensure data is provided for each attribute.
        for attribute in attributes:
            if attribute == None:
                log.success = False
                log.message = 'Missing Data: productid='+str(productid)+' productversionid='+str(productversionid)+' changerequestid='+str(changerequestid) +' categoryid='+str(categoryid)
                return log

        # Check Out Product.
        response = self.LV.checkout_changelog(sdcid='Product', keyid1=productid, keyid2=productversionid, departmentid=departmentid, changerequestid=changerequestid)
        print(response)
        if not response or not response.ok:
            log.success = False
            log.message = f'ChangeLog already checked out for produtct {productid}.'
            return log     
        else:
            product_changelogid = response.json()['output']['changelogid']
            print('PRODUCT CHANGE LOG ID:',product_changelogid)

        # Add Change Request to Change log.
        r = self.LV.edit_changelog(keyid1=product_changelogid, changerequestid=changerequestid, securitydepartment=departmentid)
        print(r)
        if not r or not r.ok:
            log.success = False
            log.message = f'Cannot add ChangeRrequest {changerequestid} to the ChangeLog {product_changelogid}'
            print(log)
            return log  

        # Add a Category Item
        if categoryid and categoryid != 'No Category':
            print(f'Create category: {categoryid}')
            r = self.LV.create_categoryitem(categoryid, 'Product', productid)
            print(r)
            if not r or not r.ok:
                log.success = False
                log.message = f'Cannot add category {categoryid}'
                print(log)
                return log  
        
        # Set Product Version Status to Current
        if self.new_fpp_final_status and self.new_fpp_final_status == 'C':
            res = self.LV.set_product_version_to_current(productid, productversionid)
            print(res)
        else:
            res = self.LV.set_product_version_status(productid=self.new_fpp_gcas, versionstatus='P')
        if not res or not res.ok:
            log.success = False
            log.message = f'Cannot set product {productid} versionstatus to C. '
            print(log)
            return log

        else:
            print('Not changing changelog')
        if not r or not r.ok:
            log.success = False
            log.message = f'Cannot Checkin Changelog {product_changelogid}'
            print(log)
            return log  

        # log = self.log
        if log.success != False:
            log.success = True
            log.message = 'Business logic for product update ran as expected.'
            log.method_name = 'upate_product'

        # Check IN change log.
        if self.new_fpp_final_status == 'C':
            r = self.LV.checkin_changelog(product_changelogid)
            print(r)

        print('*** END PRODUCT UPDATE')

        return log
            
    def verify_inputs(self):
        log = self.log
        log.method_name = 'verify_inputs'
        
        if len(self.new_fpp_gcas) < 8:
            log.success = False
            log.message = '"new_fpp_gcas" must have a valid value. >> ' + str(self.new_fpp_gcas)
        elif len(self.old_fpp_gcas) < 8:
            log.success = False
            log.message = '"old_fpp_gcas" must have a valid value. >> ' + str(self.old_fpp_gcas)
        elif len(self.new_fpp_revision) != 3:
            log.success = False
            log.message = '"new_fpp_revision" must have have 3 characters.  e.g. "001" >> ' + str(self.new_fpp_revision)
        elif len(self.old_fpp_revision) != 3:
            log.success = False
            log.message = '"old_fpp_revision" must have have 3 characters.  e.g. "001" >> ' + str(self.old_fpp_revision)
        elif len(self.old_fpp_nexus_product_version) < 1:
            log.success = False
            log.message = '"old_fpp_nexus_product_version" is required. e.g. "1" >> ' + str(self.old_fpp_nexus_product_version)
        elif self.is_new_fpp_in_controlled_release not in ['Y','N']:
            log.success = False
            log.message = '"is_new_fpp_in_controlled_release" of "Y" or "N". >> ' + str(self.is_new_fpp_in_controlled_release)
        elif self.is_old_fpp_in_controlled_release not in ['Y','N']:
            log.success = False
            log.message = '"is_old_fpp_in_controlled_release" of "Y" or "N". >> ' + str(self.is_old_fpp_in_controlled_release)
        elif self.is_new_fpp_in_controlled_release != self.is_old_fpp_in_controlled_release:
            log.success = False
            log.message = 'This automation only supported when FPPs are both in Controlled Release or neither are in Controlled Release. >> ' + str(self.is_new_fpp_in_controlled_release) + str(self.is_old_fpp_in_controlled_release)
        elif self.change_request_id == None:
            log.success = False
            log.message = 'No Change Request ID provided'
        else:
            log.success = True
            log.message = 'Input Data Validated'     
        print(log)
        return log

    def verify_productid(self, productid, u_revisionnumber, prodversionid=None):
        log = self.log
        log.method_name = self.verify_productid.__name__

        sql = f"""
            SELECT * FROM lv_sensory_prod.s_product
            WHERE s_productid = '{productid}'
            AND u_revisionnumber = '{u_revisionnumber}'
            AND versionstatus in ('C','P')
            
        """
        if prodversionid:
            sql += f" AND S_PRODUCTVERSIONID = {prodversionid}"
        
        df = self.LV.query_oracle_to_df(sql)
        records = df.shape[0]

        # Passes if at least one record is returned.
        log.message = (
            '{n} valid product records found for '
            'productid={productid} and versionstatus in ("C","P") '
            'and u_revisionnumber={u_revisionnumber}.'
        ).format(n=records, productid=productid, u_revisionnumber=u_revisionnumber)
        if records > 0:
            log.success = True
            return log
        else:
            log.success = False
            return log
    
