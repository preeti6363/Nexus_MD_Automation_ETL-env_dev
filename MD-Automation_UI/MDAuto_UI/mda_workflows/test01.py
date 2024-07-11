# This file holds all the business logic for creating a testing use cases.
# NOTE: This file should NEVER be run against MDPS, and only be run in test environments.
# C:\Cycle6\Nexus_MD_Automation_ETL\MD-Automation_UI\MDAuto_UI\mda_workflows\test.py

import datetime
import pandas as pd

import business_logic_usecase01 as BusinessLogic
import services.labvantage as LabVantage
import services.config as Config

# Automated Test Scrips Modules:
import sys, os

# CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
# PARENT_PATH = os.path.dirname(CURRENT_PATH)
# sys.path.append(PARENT_PATH)
#
# print('CURRENT_PATH:',CURRENT_PATH)
# print('PARENT_PATH:',PARENT_PATH)

import services.test_scripts.usecase001 as UC001

class UseCase001:
    def __init__(self):
        # USE CASE: Complete Master Data Setup of New FPP based on the Structure of an Existing FPP.
        self.mdma_config = Config.MdmaConfig()
        self.LV = LabVantage.Services(self.mdma_config)
        self.test_id = datetime.datetime.today().strftime("%Y%m%d%H%M%S")

    def test_case_1_1_0(self, case=1):
        # Test NON-Controlled State Scenerio.
        # 1) Setup Records
        # -- Create Old FPP Product Record
        # -- Create Old FPP Product Variant Record (And child Relationships)
        # -- Create Old FPP Sampling Plan Record (And child relationships)
        # -- Create New FPP Product Record
        # -- Create New FPP Product Variant Record
        # 2) Wire Up new FPP based on Structure of Old FPP.
        # 3) Assert everything was set up correctly.

        # INPUTS: Sandbox Example


        change_requests = {
            'sandbox': {'CQATEST006_DO_NOT_MIGRATE':'CR-20230202-00001'},
            'dev': {'CQATEST006_DO_NOT_MIGRATE':'CR-20230202-00001'},
            'test':{'MDMA-DO-NOT-MIGRATE':'CR-20230321-00001'},
            'qa':{'MDMA-DO-NOT-MIGRATE':'CR-20230224-00001'},
            'stress':{'MBC-DO NOT MIGRATE':'CR-20210811-00001'}
        }

        if self.mdma_config.environment == 'nx-s.pg.com': 
            change_request_id = change_requests['sandbox']['CQATEST006_DO_NOT_MIGRATE']
        if self.mdma_config.environment == 'nx-d.pg.com': 
            change_request_id = change_requests['dev']['CQATEST006_DO_NOT_MIGRATE']
        if self.mdma_config.environment == 'nx-t.pg.com': 
            change_request_id = change_requests['test']['MDMA-DO-NOT-MIGRATE']
        if self.mdma_config.environment == 'nx-q.pg.com': 
            change_request_id = change_requests['qa']['MDMA-DO-NOT-MIGRATE']
        if self.mdma_config.environment == 'nx-z.pg.com': 
            change_request_id = change_requests['stress']['MBC-DO NOT MIGRATE']

        # Single Site - Non Controlled Release
        if case == 1:
            inputs = {
                'new_fpp_gcas': 'MDA1_' + self.test_id,
                'new_fpp_revision':'001',                       
                'is_new_fpp_in_controlled_release':'N', 
                'new_fpp_final_status': 'C',
                'old_fpp_gcas':'10275929',            
                'old_fpp_revision':'001',            
                'is_old_fpp_in_controlled_release':'N',
                'change_request_id':change_request_id,
                'catagoryid': 'MDMA0609_Category',
                'change_request_department':'9023',
            }
        # Single Site - Controlled Release
        elif case == 2:
            # Sampling pLand ID: 90844618_Common_All_A410
            # Product Variant: PV-0043475
            inputs = {
                'new_fpp_gcas': 'MDA2_' + self.test_id,
                'new_fpp_revision':'001',                       
                'is_new_fpp_in_controlled_release':'Y', 
                'new_fpp_final_status': 'P',
                'old_fpp_gcas':'10275929',            
                'old_fpp_revision':'001',            
                'is_old_fpp_in_controlled_release':'Y',
                'change_request_id':change_request_id,
                'catagoryid': None,
                'change_request_department':'9023',
            }

        # Initialize Variables
        test_case_id = 'CQA Test Automation Test Case 1.1.0 - '

        new_fpp_gcas = inputs['new_fpp_gcas']
        new_fpp_revision = inputs['new_fpp_revision']       
        is_new_fpp_in_controlled_release = inputs['is_old_fpp_in_controlled_release']
        new_fpp_final_status = inputs['new_fpp_final_status']

        old_fpp_gcas = inputs['old_fpp_gcas']
        old_fpp_revision = inputs['old_fpp_revision']       
        is_old_fpp_in_controlled_release = inputs['is_old_fpp_in_controlled_release']
        
        change_request_id = inputs['change_request_id']
        change_request_department = inputs['change_request_department']
        categoryid = inputs['catagoryid']

        # CREATE NEW FPP PRODUCT RECORD METHOD
        def create_new_product(enovia_revision_number, productversionid): 
            s_productid = new_fpp_gcas
            u_revisionnumber = enovia_revision_number
            s_productversionid = productversionid
            productdesc = test_case_id + self.test_id
            productclassification = 'Finished Product Part'
            sampletypeid = 'Finished'
            versionstatus = 'P'
            checkinsdiflag = "Y"
            productmodeflag = "F"

            cols = ['s_productid','u_revisionnumber','s_productversionid','productdesc','productclassification','sampletypeid','versionstatus','checkinsdiflag','productmodeflag']

            data = [s_productid,u_revisionnumber,s_productversionid,productdesc,productclassification,sampletypeid,versionstatus,checkinsdiflag,productmodeflag,]
            
            df = pd.DataFrame([data],columns=cols)
            self.LV.create_products(df)
            # quit()

            return df

        # Call Create new Product Method
        create_new_product(enovia_revision_number=new_fpp_revision, productversionid='1')

        # Defect 5963 - Testing to ensure code the deal with multiple products in the P version status, and get's the right one
        # create_new_product(enovia_revision_number='999', productversionid='2')
 

        if True:
            input("Press Enter to continue...")
        # print('Usecase1 test data created. Executing tests...')

        # Run the Business Logic method to wire up a new FPP.
        BL = BusinessLogic.UseCase01NewFppReplacesOldFpp(
            new_fpp_gcas = new_fpp_gcas, 
            new_fpp_revision = new_fpp_revision, 
            is_new_fpp_in_controlled_release = is_new_fpp_in_controlled_release, 
            new_fpp_final_status = new_fpp_final_status,
            old_fpp_gcas = old_fpp_gcas, 
            old_fpp_revision = old_fpp_revision, 
            is_old_fpp_in_controlled_release = is_old_fpp_in_controlled_release,
            change_request_id=change_request_id,
            categoryid=categoryid,
            change_request_department=change_request_department,
            # mdma_config=self.mdma_config
            labvantage=self.LV
            )
        log = BL.run_business_logic()


        # BL.LV.conn.close()
        print(log.__dict__)

        if not log.success: print(log)

        # Run Automated Tests
        if case in [1,2] and log.success:
            TS = UC001.TestScripts01(
                new_fpp_gcas=new_fpp_gcas,
                new_fpp_revision=new_fpp_revision,
                is_new_fpp_in_controlled_release=is_new_fpp_in_controlled_release,
                new_fpp_final_status = new_fpp_final_status,
                old_fpp_gcas=old_fpp_gcas,
                old_fpp_revision=old_fpp_revision,
                is_old_fpp_in_controlled_release=is_old_fpp_in_controlled_release,
                change_request_id=change_request_id,
                change_request_department=change_request_department,
                categoryid=categoryid,
                mdma_config=self.mdma_config
            )
            print(TS.df)
            # TS.LV.conn.close()

if __name__ == '__main__':  
    import time
    UC1 = UseCase001()
    # UC1.test_case_1_1_0(1)
    start_time = time.time()
    log = UC1.test_case_1_1_0(2)
    end_time = time.time()

    # Calculate the elapsed time
    elapsed_time = end_time - start_time
    print(f"Elapsed time: {elapsed_time} seconds")
    # UC1.LV.conn.close()