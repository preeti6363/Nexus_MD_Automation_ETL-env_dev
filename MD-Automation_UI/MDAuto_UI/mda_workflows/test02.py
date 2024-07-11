# Final UC2 

import pandas as pd
import datetime
import random
import os, sys

CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
# PARENT_PATH = os.path.dirname(CURRENT_PATH)
# sys.path.append(PARENT_PATH)
import business_logic_usecase01 as BusinessLogic

# print('CURRENT_PATH:',CURRENT_PATH)
# print('PARENT_PATH:',PARENT_PATH)

import services.labvantage as LabVantage
import services.enovia as Enovia
from services.models import Log
from business_logic_usecase02 import UseCase02LocalizeMaterial
# import stcanalytics as StcAnatlyics
import services.models as Model


class TestScripts02(UseCase02LocalizeMaterial):
    def __init__(
        self
        , productid
        , enoviaproductrevision
        , sourcesite
        , targetsite
        , changerequestid
        , categoryid
        , productvariant_typeofwork
        , productvariant_autobatchapproval # Must be either "Y" or "N"
        , productvariant_distributionregion # Must be in valid list, check database for changes: Asia, EMEA, Greater China, GLOBAL, AMA, Latin America, North America, Western Europe
        , final_version_status_spec # Must be either "P" or "C"
        , final_version_status_sampling_plan # Must be either "P" or "C"
        , labvantage
        , enovia
        ):
        super().__init__(
            productid
            , enoviaproductrevision
            , sourcesite
            , targetsite
            , changerequestid
            , categoryid
            , productvariant_typeofwork
            , productvariant_autobatchapproval # Must be either "Y" or "N"
            , productvariant_distributionregion # Must be in valid list, check database for changes: Asia, EMEA, Greater China, GLOBAL, AMA, Latin America, Nort
            , final_version_status_spec # Must be either "P" or "C"
            , final_version_status_sampling_plan # Must be either "P" or "C"
            , labvantage
            , enovia
            , testrun=True
        )
        print('Instantiating the Test Script Class 02 - Localization of a Raw Material, Intermediate, or Packaging Material from one site to another site.')
        
        self.LV = labvantage
        self.enovia = enovia
        self.categoryid = categoryid
        self.new_specid = '0'
        self.eenovia_target_site_supplierids = ['15257622'] # [self.enovia_target_site_supplierids[0]]
        print(self.eenovia_target_site_supplierids)
    
        # Potentially separate object TestResults starts here
        self.temp_directory  = f'{CURRENT_PATH}/services/test_scripts/temp' 
        # os.makedirs(self.temp_directory, exist_ok=True)
        self.test_results = pd.DataFrame(columns=[
            'Time Stamp',
            'Test Step',
            'Test Description',
            'Expected Result',
            'Actual Result',
            'Test Status'
        ])
        self.logs = []
        

    def get_result(self, expected, actual):
        if expected == actual:
            return 'PASS'
        else:
            return 'FAIL'

    def prepare_testing_data(self):
        print('Creating testing data. This may take up to 2 minutes...')
        change_request_id = self.changerequestid
        inputs = {
            'new_fpp_gcas': self.productid,
            'new_fpp_revision':'001',                       
            'is_new_fpp_in_controlled_release':'N', 
            'old_fpp_gcas': '10275929', # '80683117',            
            'old_fpp_revision':'001',            
            'is_old_fpp_in_controlled_release':'N',
            'change_request_id':change_request_id,
            'catagoryid':'MDMA Category Test',
            'change_request_department': self.sourcesite,
        }
        test_case_id = 'CQA Test Automation Test Case 1.1.0 - '
        new_fpp_gcas = inputs['new_fpp_gcas']
        new_fpp_revision = inputs['new_fpp_revision']       
        is_new_fpp_in_controlled_release = inputs['is_old_fpp_in_controlled_release']
        old_fpp_gcas = inputs['old_fpp_gcas']
        old_fpp_revision = inputs['old_fpp_revision']       
        is_old_fpp_in_controlled_release = inputs['is_old_fpp_in_controlled_release']    
        change_request_id = inputs['change_request_id']
        change_request_department = inputs['change_request_department']
        categoryid = inputs['catagoryid']

        def create_new_product(enovia_revision_number, productversionid): 
            s_productid = new_fpp_gcas
            u_revisionnumber = enovia_revision_number
            s_productversionid = productversionid
            productdesc = test_case_id + self.productid
            productclassification = 'Finished Product Part'
            sampletypeid = 'Finished'
            versionstatus = 'C'
            checkinsdiflag = "Y"
            productmodeflag = "F"

            cols = ['s_productid','u_revisionnumber','s_productversionid','productdesc','productclassification','sampletypeid','versionstatus','checkinsdiflag','productmodeflag']

            data = [s_productid,u_revisionnumber,s_productversionid,productdesc,productclassification,sampletypeid,versionstatus,checkinsdiflag,productmodeflag,]
            
            df = pd.DataFrame([data],columns=cols)
            self.LV.create_products(df, referencekey=True)

        create_new_product(enovia_revision_number=new_fpp_revision, productversionid='1')
        BL = BusinessLogic.UseCase01NewFppReplacesOldFpp(
            new_fpp_gcas = new_fpp_gcas, 
            new_fpp_revision = new_fpp_revision, 
            is_new_fpp_in_controlled_release = is_new_fpp_in_controlled_release, 
            old_fpp_gcas = old_fpp_gcas, 
            old_fpp_revision = old_fpp_revision, 
            is_old_fpp_in_controlled_release = is_old_fpp_in_controlled_release,
            change_request_id=change_request_id,
            categoryid=categoryid,
            change_request_department=change_request_department,
            mdma_config=self.mdma_config
            )
        log = BL.run_business_logic()
        self.LV.set_product_version_to_current(s_productid=self.productid, s_productversionid='1')
        self.LV.set_sampling_plan_version_to_current(s_samplingplanid=f'{new_fpp_gcas}_Common_{self.sourcesite}', s_samplingplanversionid='1')
        print('Testing data created!')

    def test_oracle_conn(self):
        expected = 200
        actual = self.LV.rest_policy_connectivity_rest_test().json().get("code")
        self.logs.append(('0a', 
                     f'Connectivity test: Labvantage connection successfull.', 
                     expected == actual))
    
    def test_enovia_conn(self):
        expected = True
        actual = self.enovia.fetch_sites_suppliers('10090615', revision='008')
        self.logs.append(('0b', 
                     f'Connectivity test: Enovia connection successfull.', 
                     expected == bool(actual)))
        
    def test_fetch_suppliers(self):
        with open('./azure_functions/business_logic/services/test_scripts/enovia_sample_data.xml', 'r') as f: 
            expected =  ['10000645', '15165162', '15236637', '15282498', '15300586', '15345524', '15355136']
            actual = self.enovia.fetch_suppliers_for_site('10090615', '008', '2667', f)
            self.logs.append(('0c', 
                        f'Unit test: Suppliers filtered correctly.', 
                        expected == actual))
        
    
    def execute_test_case(self, func, case_id, description, expected_result=True):  
        import dataclasses  
        print('TEST CASE: ' + case_id)
        print(description) 
        checksum = False
        print(dataclasses.is_dataclass(func))
        try:
            test_case = func
            if dataclasses.is_dataclass(test_case):
                checksum = (test_case.success == expected_result)
            elif isinstance(test_case, pd.DataFrame):
                checksum = (not test_case.empty == expected_result)
            else:
                checksum = test_case
        except Exception as e:
            print(str(e))

        self.logs.append((case_id, description, checksum))

    def test_prechecks(self):
        '''This function consists of all functions in prechecks method of usecase2 class.'''
        self.execute_test_case(
            func=self.verify_change_request(self.changerequestid),
            case_id='1a',
            description=f'Prechecks: 1 valid Change Record ID found for changerequestid={self.changerequestid} in changerequeststatus of "In Process" or "Approved'
        )
        self.execute_test_case(
            func=self.verify_productid(self.productid),
            case_id='1b',
            description=f'Prechecks: At least 1 valid product records found for productid={self.productid} and versionstatus in (C, P).'
        )
        self.execute_test_case(
            func=self.verify_product_variants(self.productid, self.targetsite),
            case_id='1c',
            description=f'Prechecks: No Product Variant Records with Sampling Reference found for target site {self.targetsite}', 
            expected_result=False
        )
        self.execute_test_case(
            func=self.verify_productrevision(self.productid, self.productrevision),
            case_id='1d',
            description=f'Prechecks: At least 1 Product record with revisionnumber={self.productrevision} and referencekey={self.productid}', 
        )
        self.execute_test_case(
            func=self.verify_sampling_plan_for_source_site(self.productid, self.productrevision, self.sourcesite)[0],
            case_id='1e',
            description=f'Prechecks: Unique valid product variant for u_referencekey&productid={self.productid}, u_revisionnumber={self.productrevision} and productionsiteaddressid = {self.sourcesite} exists.'
        )        
        self.execute_test_case(
            func=self.verify_department(self.sourcesite),
            case_id='1f',
            description=f'Prechecks: Exactly 1 valid department records found for the sourcesite {self.sourcesite}.'
        )    
        self.execute_test_case(
            func=self.verify_department(self.targetsite),
            case_id='1g',
            description=f'Prechecks: Exactly 1 valid department records found for the targetsite {self.targetsite}.'            
        )
        self.execute_test_case(
            func=self.verify_spec_for_site(self.productid, self.productrevision, self.sourcesite)[0],
            case_id='1h',
            description=f'Prechecks: Exactly 1 valid department records found for the targetsite {self.targetsite}.'            
        )
        self.execute_test_case(
            func=self.verify_spec_for_site(self.productid, self.productrevision, self.targetsite)[0],
            case_id='1i',
            description=f'No valid spec record found for targetsite {self.targetsite}.',
            expected_result=False            
        )
        self.execute_test_case(
            func=self.verify_sampling_plan_multi_spec(self.productid, self.sourcesite, self.final_version_status_sampling_plan, self.final_version_status_spec),
            case_id='1j',
            description=f'Prechecks: At least 1 valid item in s_spitem with versionstatus=C, securitydepartment={self.sourcesite} and itemsdcid=SpecSDC for productid={self.productid}.',          
        )
        print('Using mock data instead of verify_enovia_mepsep for testing')
        self.execute_test_case(
            func=self.verify_suppliers_are_in_labvantage(self.eenovia_target_site_supplierids),
            case_id='1k',
            description=f'Prechecks: Mock supplier id {self.eenovia_target_site_supplierids} available in LV.',          
        )        


    def test_update_spec(self):
        '''This function consists of all functions in update_spec method of usecase2 class.'''
        print('STEP 2')
        self.new_specid = '0' # fallback spec, will be reused across many cases
        sublog, spec_df = self.verify_spec_for_site(self.productid, self.productrevision, self.sourcesite)
        
        for index, row in spec_df.iterrows():
            import random
            specid = row['specid'] 
            specversionid = row['specversionid']
            self.new_specid = specid.replace(self.sourcesite, self.targetsite) + str(random.randint(99, 999))
            print('SPECID:',specid, 'SPECVERSIONID:',specversionid)
            print('OLD SPEC ID: ', specid, 'SPECVERSIONID: ', specversionid)
            print('NEW SPEC ID: ' + self.new_specid)
            print('2a')

            # Copy Spec
            response = self.LV.copy_spec(old_specid=specid, old_specversionid=specversionid, 
                new_specid=self.new_specid, new_securitydepartment=self.targetsite)
            # Checkout Changelog
            response = self.LV.checkout_changelog(
                sdcid='SpecSDC', 
                keyid1=specid, 
                keyid2=specversionid, 
                departmentid=str(self.sourcesite), 
                changerequestid=self.changerequestid)
            self.changelogid = response.json()['output']['changelogid']
            # Set Spec Version
            if self.final_version_status_spec == 'C':
                response = self.LV.set_spec_version_to_current(specid=self.new_specid, specversionid=1)
            else:
                response = self.LV.set_spec_version_status(specid=self.new_specid, specversionid=1, 
                                                           versionstatus=self.final_version_status_spec)
            # Create category if needed
            if self.categoryid:
                response = self.LV.create_categoryitem(self.categoryid, 'SpecSDC', specid)
            # Checkin Changelog
            response = self.LV.checkin_changelog(self.changelogid)

            # Tests
            sql = f"""
                WITH oldSpec AS (
                    SELECT s.*
                    FROM lv_sensory_prod.spec s
                    WHERE s.specid = '{specid}' -- OLD SPEC
                    AND SPECVERSIONID = (
                        SELECT MAX(SPECVERSIONID) 
                        FROM ( 
                            SELECT s.*
                            FROM lv_sensory_prod.spec s
                            WHERE s.specid = '{specid}'
                        )
                    )
                )
                SELECT s.*
                FROM lv_sensory_prod.spec s
                WHERE s.specid LIKE '{self.new_specid}'
                AND VERSIONSTATUS = '{self.final_version_status_spec}'
                AND SPECDESC = ( SELECT SPECDESC FROM oldSpec )
                AND SECURITYDEPARTMENT = {self.targetsite}      
                """ 
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='2a',
                description=f'Update Specs (ALM4232.1-.2, .5): New Spec id {self.new_specid} created with description equal to {specid} and with status {self.final_version_status_spec}'
            )

            if self.catagoryid:
                sql = f"""
                    SELECT DISTINCT *
                    FROM LV_SENSORY_PROD.CATEGORYITEM
                    WHERE SDCID = 'SpecSDC'
                    AND KEYID1 = '{self.new_specid}'  
                    AND CATEGORYID = '{self.catagoryid}'     
                """
            else:
                sql = "SELECT 'Hello, World' AS message FROM DUAL"
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='2b',
                description=f'Update Specs (ALM4232.3): Verify category for spec exists if provided - {self.catagoryid}.'
            )               

            sql = f"""
                SELECT 
                    p.s_productid,
                    c.changelogid, c.changelogstatus, c.securitydepartment, 
                    c.checkedoutbydepartmentid , c.auditsequence, cr.changerequestid    
                FROM lv_sensory_prod.S_PRODUCT p
                JOIN lv_sensory_prod.CHANGELOG c ON p.S_PRODUCTID = c.LINKKEYID1 AND p.S_PRODUCTVERSIONID = c.LINKKEYID2
                JOIN lv_sensory_prod.changerequest cr
                    ON c.changerequestid = cr.changerequestid
                WHERE p.S_PRODUCTID = '{self.productid}'
                    AND c.LINKSDCID = 'Product'
            """
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='2c',
                description=f'Update Specs (ALM4232.4): Verify change request for spec exists.'
            ) 

            # checkin product changelog
            changelogid = self.LV.query_oracle_to_df(sql)['changelogid'][0]
            response = self.LV.checkin_changelog(changelogid)

    def test_update_samplingplan(self):
        '''This function consists of all functions in update_samplingplan method of usecase2 class.'''

        sublog, samplingplanid, samplingplanversionid = self.verify_sampling_plan_for_source_site(
            productid=self.productid, 
            productrevision=self.productrevision, 
            site=self.sourcesite)
        
        new_samplingplanid = f'{self.productid}_Common_{self.targetsite}'

        response = self.LV.copy_sampling_plan_use_case_02(
                old_sampling_plan_id=samplingplanid, 
                old_sampling_plan_version_id=samplingplanversionid,
                new_sampling_plan_id=new_samplingplanid,
                security_department=self.targetsite,
                description=f'{self.productid} Common {self.targetsite}'
            )
        response = self.LV.checkout_changelog(
            sdcid='LV_SamplingPlan', 
            keyid1=new_samplingplanid, 
            keyid2='1', 
            departmentid=self.targetsite, 
            changerequestid=self.changerequestid
            )
        self.changelogid = response.json()['output']['changelogid']   
        df = self.LV.get_sampling_plan_specs(s_samplingplanid=new_samplingplanid, s_samplingplanversionid='1') # NOTE: versionid should always be 1, as we are created it for the first time.
        
        for index, row in df.iterrows():
            old_spec_s_samplingplanitemno = row['s_samplingplanitemno']
            old_specid = str(row['itemkeyid1'])
            new_s_samplingplanversionid = str(row['s_samplingplanversionid'])

            df_details = self.LV.get_sampling_plan_spec_details(
                s_samplingplanid=new_samplingplanid, 
                s_samplingplanversionid=new_s_samplingplanversionid, 
                specid=old_specid)
            
            samplingplan_spec_details = df_details['s_samplingplandetailno'].tolist()

            response = self.LV.delete_sampling_plan_detail_spec(
                s_samplingplanid=new_samplingplanid, 
                s_samplingplanversionid=new_s_samplingplanversionid, 
                s_samplingplanitemno=old_spec_s_samplingplanitemno)
                       
            response = self.LV.add_sampling_plan_detail_spec(
                s_samplingplanid=new_samplingplanid, 
                s_samplingplanversionid=new_s_samplingplanversionid, 
                s_samplingplanitemno = old_spec_s_samplingplanitemno,
                specid=self.new_specid, 
                specversionid='C', 
                checkinsdiflag = 'N')
            
            df_details = self.LV.get_sampling_plan_spec_details(
                s_samplingplanid=new_samplingplanid, 
                s_samplingplanversionid=new_s_samplingplanversionid, 
                specid=old_specid)       
            
            samplingplan_spec_details = df_details['s_samplingplandetailno'].tolist()
            if samplingplan_spec_details:
                response = self.LV.set_sampling_plan_detail_spec_checkbox(
                    s_samplingplanid=new_samplingplanid, 
                    s_samplingplanversionid=new_s_samplingplanversionid, 
                    specid=self.new_specid, 
                    s_samplingplandetailnos_list=samplingplan_spec_details)

            response = self.LV.set_sampling_plan_detail_spec_to_top(
                s_samplingplanid=new_samplingplanid, 
                s_samplingplanversionid=new_s_samplingplanversionid, 
                s_samplingplanitemno = old_spec_s_samplingplanitemno,
                specid=self.new_specid,
                usersequence=f'{index+1}'
                )
            
            if self.categoryid:
                response = self.LV.create_categoryitem(self.categoryid, 'LV_SamplingPlan', new_samplingplanid)

            if self.final_version_status_sampling_plan == 'C':
                self.LV.set_sampling_plan_version_to_current(s_samplingplanid=new_samplingplanid, s_samplingplanversionid=new_s_samplingplanversionid)
            
            response = self.LV.checkin_changelog(self.changelogid)

            sql = f"""
                SELECT DISTINCT
                    *
                FROM 
                    LV_SENSORY_PROD.S_SAMPLINGPLAN
                WHERE
                    S_SAMPLINGPLANID = '{self.productid}_Common_{self.targetsite}' -- productid _Common_ targetsite
                AND
                    SECURITYDEPARTMENT = '{self.targetsite}'
                AND 
                    SAMPLINGPLANDESC LIKE '{self.productid}%Common%' || SECURITYDEPARTMENT
                AND 
                    VERSIONSTATUS = '{self.final_version_status_sampling_plan}'
            """
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='3a',
                description=f'Update Sampling Plan (ALM4233.1-.4, .8): Sampling plan copied to {self.productid}_Common_{self.targetsite} with version status  {self.final_version_status_sampling_plan}.'
            ) 
            sql = True
            if self.categoryid:
                sql = f"""
                SELECT *
                FROM LV_SENSORY_PROD.categoryitem
                WHERE SDCID = 'LV_SamplingPlan'
                    AND KEYID1 = '{self.productid}_Common_{self.targetsite}'
                    AND CATEGORYID = '{self.categoryid}'
                """
            else:
                sql = "SELECT 'Hello, World' AS message FROM DUAL"
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='3b',
                description=f'Update Sampling Plan (ALM4233.5): Category {str(self.categoryid)} associated with sampling plan {self.productid}_Common_{self.targetsite} (if it was provided, else none).'
            ) 
  
            sql = f"""
                SELECT 
                    p.* 
                FROM LV_SENSORY_PROD.S_SAMPLINGPLAN p
                JOIN lv_sensory_prod.CHANGELOG c ON p.S_SAMPLINGPLANID = c.LINKKEYID1
                JOIN lv_sensory_prod.changerequest cr
                    ON c.changerequestid = cr.changerequestid
                WHERE c.LINKSDCID = 'LV_SamplingPlan' 
                    AND p.S_SAMPLINGPLANID  = '{self.productid}_Common_{self.targetsite}'
            """
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='3c',
                description=f'Update Sampling Plan (ALM4234.6): Sampling Plan {self.productid}_Common_{self.targetsite} has a changelog.'
            ) 
        
            sql = f"""
            SELECT 
                p.* 
            FROM LV_SENSORY_PROD.S_SAMPLINGPLAN p
            JOIN lv_sensory_prod.CHANGELOG c ON p.S_SAMPLINGPLANID = c.LINKKEYID1
            JOIN lv_sensory_prod.changerequest cr
                ON c.changerequestid = cr.changerequestid
            WHERE c.LINKSDCID = 'LV_SamplingPlan' 
            AND p.S_SAMPLINGPLANID  LIKE 'MDA1_20230927120000_Common_1707'
            AND p.SECURITYDEPARTMENT <> '1707'
            """
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='3d',
                description=f'Update Sampling Plan (ALM4233.7): ALM4233',
                expected_result=False
            ) 
            
    def test_update_productvariant(self):  
        sublog = Log() 
        # Fetch key data to be used in creating the product variant/s.
        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_product
            WHERE s_productid = '{self.productid}'
                AND versionstatus = 'C'
        """
        df_product = self.LV.query_oracle_to_df(sql)   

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
        self.logs.append((f'4a', 
            f"Update Product Variant: Mocking Enovia Data for testing - suppliers: {self.eenovia_target_site_supplierids}", 
            not df_product.empty))
        
        for supplierid in self.eenovia_target_site_supplierids:
            supplieraddressid = f'00{supplierid}' 

            response = self.LV.create_product_variant_v2(
            currentstateid=currentstateid
            ,productionsiteaddressid=productionsiteaddressid
            ,productionsiteaddresstype=productionsiteaddresstype
            ,prodvariantdesc=prodvariantdesc
            ,prodvarianttype=prodvarianttype
            ,prodvariantruleid=prodvariantruleid
            ,samplingplanid=samplingplanid
            ,supplieraddressid=supplieraddressid
            ,productid=productid
            ,productversionid=productversionid
            ,u_autoreleaseflag=u_autoreleaseflag
            ,u_typeofwork=u_typeofwork
            ,checkinsdiflag=checkinsdiflag
            )
            new_prodvarientid = response.json()['output']['newkeyid1']
            self.new_prod_variant_id = new_prodvarientid
            print('NEW PROD VARIANT: ' + self.new_prod_variant_id)

            sql = f"""
                SELECT 
                    *
                FROM 
                    LV_SENSORY_PROD.S_PRODVARIANT
                WHERE
                    PRODVARIANTDESC = '{self.productid} Common {self.targetsite}' -- productid Common targetsite
                AND
                    SAMPLINGPLANID = '{self.productid}_Common_{self.targetsite}' -- productid_Common_targetsite
                AND
                    CURRENTSTATEID = 'Unqualified'
                AND
                    SAMPLINGPLANID != 'No Samples'
                AND
                    U_TYPEOFWORK = 'Non-GxP' -- typeofwork
                AND
                    PRODVARIANTRULEID = 'ManuallyAdjusted'
                AND
                    PRODUCTID = '{self.productid}' -- productid
                AND 
                    SUPPLIERADDRESSID = '0015257622' -- 00suppierid
                AND 
                    PRODUCTIONSITEADDRESSID = '1707' -- targetsite
                AND 
                    U_AUTORELEASEFLAG = 'N' -- productvariant_autobatchapproval  
            """  
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='4b',
                description=f'Update Product Variant (ALM4234.1-.5): Copy prodcariant for Sampling plan {self.productid}_Common_{self.targetsite} and product {self.productid}'
            ) 
  
            response = self.LV.checkout_changelog(sdcid='LV_ProdVariant', keyid1=new_prodvarientid, departmentid=self.targetsite, changerequestid=self.changerequestid)
            print('NEW CHANGELOG IS: ' + response.json()['output']['changelogid'])
            self.changlogid = response.json()['output']['changelogid']
  
            if self.catagoryid:
                response = self.LV.create_categoryitem(self.catagoryid, 'LV_ProdVariant', new_prodvarientid)

                sql = f"""
                    SELECT *
                    FROM LV_SENSORY_PROD.CATEGORYITEM
                    WHERE KEYID1 = '{self.new_prod_variant_id}'
                    AND SDCID = 'LV_ProdVariant'
                """  
            else:
                sql = "SELECT 'Hello, World' AS message FROM DUAL"
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='4c',
                description=f"Update Product Variant (ALM4234.6): Category (id: {str(self.catagoryid)}) added for PV."
            ) 

            self.LV.checkin_changelog(self.changlogid)
            sql = f"""
                SELECT DISTINCT * 
                FROM lv_sensory_prod.CHANGELOG
                WHERE LINKKEYID1 = '{self.new_prod_variant_id}'
                AND CHECKEDOUTBYDEPARTMENTID = '{self.targetsite}' -- TARGETSITE
            """  
            sql = f"""
                SELECT 
                    p.* 
                FROM LV_SENSORY_PROD.S_PRODVARIANT p
                JOIN lv_sensory_prod.CHANGELOG c 
                    ON p.S_PRODVARIANTID = c.LINKKEYID1
                JOIN lv_sensory_prod.changerequest cr
                    ON c.changerequestid = cr.changerequestid
                WHERE c.LINKSDCID = 'LV_ProdVariant' 
                    AND p.S_PRODVARIANTID = '{self.new_prod_variant_id}'
            """
            self.execute_test_case(
                func=self.LV.query_oracle_to_df(sql),
                case_id='4d',
                description=f"Update Product Variant (ALM4234.7): Changelog updated."
            ) 

    def runtest(self):
        try:
            self.test_enovia_conn()
            self.test_fetch_suppliers()
            self.test_oracle_conn()
            self.prepare_testing_data()
            self.test_prechecks()
            self.test_update_spec()
            self.test_update_samplingplan()
            self.test_update_productvariant()
        except Exception as e:
            print(f"Couldn't finish tests:\n {str(e)}")
        finally:           
            for step, test_desc, actual_value in self.logs:
                test_result_row = {
                    'Time Stamp': [datetime.datetime.now()],
                    'Test Step': [f'STEP {step}'],
                    'Test Description': [test_desc],
                    'Expected Result': [True],
                    'Actual Result': [actual_value],
                    'Test Status': [self.get_result(True, actual_value)]
                }
                self.test_results = pd.concat([self.test_results, pd.DataFrame(test_result_row)], ignore_index=True)

            # SUMMARY
            passes = self.test_results[self.test_results['Test Status'] == 'PASS'].shape[0]
            fails = self.test_results[self.test_results['Test Status'] == 'FAIL'].shape[0]
            summary_row = {
                'Time Stamp': [datetime.datetime.now()],
                'Test Step': ['SUMMARY'],
                'Test Description': ['Testing run summary.'],
                'Expected Result': [True],
                'Actual Result': [True],
                'Test Status': ['PASSES='+str(passes)+'; FAILS='+str(fails)]
            }
            self.test_results = pd.concat([self.test_results, pd.DataFrame(summary_row)], ignore_index=True)

            print(self.test_results)
            self.test_results.to_csv(f'{self.temp_directory}/uc002ts017.csv')

if __name__ == '__main__':
    import services.config as C
    MDMA_Config = C.MdmaConfig()
    LV = LabVantage.Services(MDMA_Config)
    fpm_token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJuYS5wZy5jb21cXGFzaXNuZXh1cy5pbSIsImlzcyI6InBnLmNvbS9henctbngtZmRtZGV2MDEiLCJhdWQiOiJmcG0tdXNlcnMiLCJIaVJBY2Nlc3MiOiJUcnVlIiwiQWRtaW5BY2Nlc3MiOiJUcnVlIiwibmJmIjoxNzE5MzkyNjQ0LCJleHAiOjE3MTk5OTc0NDQsImlhdCI6MTcxOTM5MjY0NH0.kvd5aONCpVRET4pPo8vLpXEM-oHV_flVxjXezOQHctY'
    E = Enovia.Enovia(MDMA_Config, fpm_token)

    TESTIDSUFFIX = datetime.datetime.today().strftime("%Y%m%d%H%M%S")
    UC = TestScripts02(
        productid = 'MDMAQA07', # 'MDA1_' + TESTIDSUFFIX, # '98725550', '99925428', '95482604', '10091950' 'MDMAQA06', #
        enoviaproductrevision = '001', # '003', '007', '005',
        sourcesite= '9023', #'B243', 
        targetsite= '1707', #'A410', #7724
        changerequestid = 'CR-20230202-00001',
        categoryid = 'MDMA Category Test',
        productvariant_typeofwork = 'Non-GxP',
        productvariant_autobatchapproval='N', # Must be either "Y" or "N"
        productvariant_distributionregion='',
        final_version_status_spec = 'C', # Must be either "P" or "C"
        final_version_status_sampling_plan = 'C', # Must be either "P" or "C"
        labvantage=LV,
        enovia=E
    )    

    UC.runtest()
