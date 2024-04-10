import pandas as pd
import os, sys

CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
PARENT_PATH = os.path.dirname(CURRENT_PATH)
sys.path.append(PARENT_PATH)

print('CURRENT_PATH:',CURRENT_PATH)
print('PARENT_PATH:',PARENT_PATH)

import labvantage as LabVantage
import stcanalytics as StcAnatlyics
import models as Model
try: # When run from this Module.
    import shared_methods as SM
except: # When run from Business Logic Module
    import test_scripts.shared_methods as SM

# WIP - Jonathan Ficke - Work in Progress
class TestScripts02:
    def __init__(self
        ,productid
        ,enoviaproductrevision
        ,sourcesite
        ,targetsite
        ,changerequestid
        ,catagoryid
        ,productvariant_typeofwork
        ,auto_batch_release # Must be either "Y" or "N"
        ,final_version_status_spec # Must be either "P" or "C"
        ,final_version_status_sampling_plan # Must be either "P" or "C"
        ,mdma_config
    ):
        print('Instantiating the Test Script Class 02 - Localization of a Raw Material, Intermediate, or Packaging Material from one site to another site.')

        self.attributes = locals() # Keep this method at very top, as it captures all local attributes defined at this point in the code.
        print(self.attributes)

        self.productid = productid
        self.enoviaproductrevision = enoviaproductrevision
        self.sourcesite = sourcesite
        self.targetsite = targetsite
        self.changerequestid = changerequestid
        self.catagoryid = catagoryid
        self.productvariant_typeofwork = productvariant_typeofwork
        self.auto_batch_release = auto_batch_release
        self.final_version_status_spec = final_version_status_spec
        self.final_version_status_sampling_plan = final_version_status_sampling_plan
        
        self.LV = LabVantage.Services(mdma_config=mdma_config)
        self.STC = StcAnatlyics.StcAnatlyics()
        self.indeterminate = 'Cannot Be Determined'

        # Create a temp diretory if it doesn't exist.  NOTE: This is where the test script output files will be stored.
        self.temp_directory  = f'{CURRENT_PATH}/temp'
        if not os.path.exists(self.temp_directory):
            os.makedirs(self.temp_directory)

        # Results Data Frame:
        df = pd.DataFrame()
        
        # Runs Steps
        df = self.inputs(df) # Inputs
        df = self.verify_spec(df)
        df = self.verify_samplingplan(df)
        df = self.verify_product_variant(df)

        M = Model.TestData()
        df = SM.evaluate_test(df, M, 'summarize')
        df.to_csv(f'{self.temp_directory}/uc002ts001.csv', index=False)

        print(df)



    # Records all the input into the test script results.
    def inputs(self,df):
        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        print('INSIDE', self.attributes)
        for key, value in self.attributes.items():
            if key != 'self' and value and key != 'mdma_config':
                print(key, value)
                M = Model.TestData()
                M.step = 'INPUT'
                M.description = key
                M.actual = value
                df = SM.evaluate_test(df, M, 'input')            
        return df

    def verify_spec(self, df):
        print('Verifying Spec Records')
        M = Model.TestData()
        M.scope = 'Spec Record'

        # Does the new spec exists?
        sql = f"""
            SELECT *
            FROM LV_SENSORY_PROD.spec
            WHERE specid LIKE '{self.productid}%{self.targetsite}'            
        """
        df1 = self.LV.query_oracle_to_df(sql)
        
        # Source Site Specs
        sql = f"""
            SELECT DISTINCT s.specid
            FROM LV_SENSORY_PROD.spec s
            JOIN lv_sensory_prod.s_spitem spi ON s.specid = spi.itemkeyid1
            WHERE s.specid LIKE '{self.productid}%{self.sourcesite}'
            AND s.versionstatus = 'C'          
        """
        df_source = self.LV.query_oracle_to_df(sql)
        M.step = 'SPEC a'
        M.description = 'Verify the new spec/s was/were created.'
        M.expected = str(df_source.shape[0])
        M.actual = str(df1.shape[0])
        df = SM.evaluate_test(df, M, 'match')

        for index, row in df1.iterrows():

            # Does the new spec have the right department in the Security Department?
            securitydepartment = row['securitydepartment']
            M.step = f'SPEC {index}b'
            M.description = 'New Spec ID has the correct security department.'
            M.expected = f'{self.targetsite}'
            M.actual = securitydepartment
            df = SM.evaluate_test(df, M, 'match')

            # Is the new spec in the correct version status?
            versionstatus = row['versionstatus']
            M.step = f'SPEC {index}c'
            M.description = 'New Spec ID in correct Version Status.'
            M.expected = f'{self.final_version_status_spec}'
            M.actual = versionstatus
            df = SM.evaluate_test(df, M, 'match')

            # Does the Spec have the correct Category?
            specid = row['specid']
            sql = f"""
                SELECT *
                FROM LV_SENSORY_PROD.categoryitem
                WHERE SDCID = 'SpecSDC'
                    AND KEYID1 = '{specid}'
                    AND CATEGORYID = '{self.catagoryid}'
            """
            df2 = self.LV.query_oracle_to_df(sql)
            record_count = df2.shape[0]

            M.step = f'SPEC {index}d'
            M.description = 'The spec has the correct Category ID'
            M.expected = str(self.catagoryid)
            if record_count == 0:
                M.actual = str(None)
            else:
                M.actual = df2.iloc[0]['categoryid']
            df = SM.evaluate_test(df, M, 'match')

            # Does the Spec have the correct Change Request ID in the Change Log?
            sql = f"""
                SELECT *
                FROM LV_SENSORY_PROD.changelog
                WHERE linksdcid = 'SpecSDC'
                AND LINKKEYID1 = '{specid}'
                ORDER BY changelogid desc
            """
            df3 = self.LV.query_oracle_to_df(sql)
            record_count = df3.shape[0]

            M.step = f'SPEC {index}e'
            M.description = 'New Spec ID has Change Request ID'
            M.expected = self.changerequestid
            if record_count == 0:
                M.actual = str(None)
            else:
                M.actual = df3.iloc[0]['changerequestid']
            df = SM.evaluate_test(df, M, 'match')

            # Is the Spec Checked In
            M.step = f'SPEC {index}f'
            M.description = 'New Spec is Checked In'
            M.expected = 'Checked In'
            if record_count == 0:
                M.actual = str(None)
            else:
                M.actual = df3.iloc[0]['changelogstatus']
            df = SM.evaluate_test(df, M, 'match')

        return df

    def verify_samplingplan(self, df):
        print('Verifying Sampling Plan Record')
        M = Model.TestData()
        M.scope = 'Sampling Plan Record'

        new_samplingplanid = f'{self.productid}_Common_{self.targetsite}'
        old_samplingplanid = f'{self.productid}_Common_{self.sourcesite}'

        # Get old sampling plan info:
        # Does the new sampling plan exists?
        sql = f"""
            SELECT *
            FROM LV_SENSORY_PROD.s_samplingplan
            WHERE s_samplingplanid LIKE '{old_samplingplanid}'
                AND versionstatus = 'C'            
        """
        df_sp_old = self.LV.query_oracle_to_df(sql)
        old_samplingplanversionid = df_sp_old.iloc[0]['s_samplingplanversionid']

        # Does the new sampling plan exists?
        sql = f"""
            SELECT *
            FROM LV_SENSORY_PROD.s_samplingplan
            WHERE s_samplingplanid LIKE '{new_samplingplanid}'            
        """
        df_sp_new = self.LV.query_oracle_to_df(sql)
        records = df_sp_new.shape[0]

        M.step = 'SP 1a'
        M.description = 'Verify the new Sampling Plan was created.'
        M.expected = '1'
        M.actual = str(records)
        df = SM.evaluate_test(df, M, 'match')

        # Does the new sampling plan have the right GCAS and Departement in the Sampling Plan ID formatted to the Standard?
        
        M.step = 'SP 1b'
        M.description = 'Sampling Plan ID conforms to standard.'
        M.expected = new_samplingplanid
        if records == 0:
            M.actual = str(None)
        else:
            M.actual = df_sp_new.iloc[0]['s_samplingplanid']
        df = SM.evaluate_test(df, M, 'match')

        # Does the new sampling plan have the right GCAS and Departement in the Description?
        M.step = 'SP 1c'
        M.description = 'Sampling Plan Description conforms to standard.'
        M.expected = f'{self.productid} Common {self.targetsite}'
        if records == 0:
            M.actual = str(None)
        else:
            M.actual = df_sp_new.iloc[0]['samplingplandesc']
        df = SM.evaluate_test(df, M, 'match')

        # Does the new Sampling Plan have the right Security Departement?
        M.step = 'SP 1d'
        M.description = 'Sampling Plan Security Department.'
        M.expected = f'{self.targetsite}'
        if records == 0:
            M.actual = str(None)
        else:
            M.actual = df_sp_new.iloc[0]['securitydepartment']
        df = SM.evaluate_test(df, M, 'match')

        # SPECITEM INFO
        new_specid = f'{self.productid}_Common_All_{self.targetsite}'
        old_specid = f'{self.productid}_Common_All_{self.sourcesite}'

        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_spitem
            WHERE s_samplingplanid = '{new_samplingplanid}'
        """
        df2 = self.LV.query_oracle_to_df(sql)
        records2 = df2.shape[0]

        if records2 == 0:
            specids = []
        else:
            specids = df2['itemkeyid1'].tolist()

        # Old Spec removed from New Sampling Plan
        M.step = 'SP 1e'
        M.description = 'Old Spec NOT on New Sampling Plan'
        M.expected = old_specid
        M.actual = str(specids)
        df = SM.evaluate_test(df, M, 'not in')

        # Does the new Sampling Plan Have the new Spec?
        M.step = 'SP 1f'
        M.description = 'New Spec on New Sampling Plan'
        M.expected = new_specid
        M.actual = str(specids)
        df = SM.evaluate_test(df, M, 'in')

        # SPECDETAILITEM INFO

        # NEW
        df2a = df2.loc[df2['itemkeyid1'] == new_specid]
        df2a.reset_index(drop=True, inplace=True)
        new_samplingplanitemno = df2a.iloc[0]['s_samplingplanitemno']

        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_spdetailitem
            WHERE s_samplingplanid = '{new_samplingplanid}'
            AND s_samplingplanitemno = '{new_samplingplanitemno}'
        """
        df3_new = self.LV.query_oracle_to_df(sql)
        records3_new = df3_new.shape[0]
        if records3_new == 0:
            new_samplingplandetailnos = []
        else:
            new_samplingplandetailnos = df3_new['s_samplingplandetailno'].tolist()

        # OLD
        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_spitem
            WHERE s_samplingplanid = '{old_samplingplanid}'
                AND s_samplingplanversionid = '{old_samplingplanversionid}'
                AND itemkeyid1 = '{old_specid}'
        """
        df2_old = self.LV.query_oracle_to_df(sql)
        old_samplingplanitemno = df2_old.iloc[0]['s_samplingplanitemno']

        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_spdetailitem
            WHERE s_samplingplanid = '{old_samplingplanid}'
            AND s_samplingplanitemno = '{old_samplingplanitemno}'
            AND s_samplingplanversionid = '{old_samplingplanversionid}'
        """
        df3_old = self.LV.query_oracle_to_df(sql)
        old_samplingplandetailnos = df3_old['s_samplingplandetailno'].tolist()

        # Do the Checkboxes on the New Sampling Plan Spec Match the Old Sampling Plan Spec
        M.step = 'SP 1g'
        M.description = 'Sampling Plan Checkboxes Match'
        M.expected = str(sorted(old_samplingplandetailnos))
        M.actual = str(sorted(new_samplingplandetailnos))
        df = SM.evaluate_test(df, M, 'match')

        # Is the Sampling Plan in the correct Version Status?
        M.step = 'SP 1h'
        M.description = 'Sampling Plan Version Status'
        M.expected = self.final_version_status_sampling_plan
        M.actual = df_sp_new.iloc[0]['versionstatus']
        df = SM.evaluate_test(df, M, 'match')

        # Does the Sampling Plan have the correct Category?
        sql = f"""
            SELECT *
            FROM LV_SENSORY_PROD.categoryitem
            WHERE SDCID = 'LV_SamplingPlan'
                AND KEYID1 = '{new_samplingplanid}'
                AND CATEGORYID = '{self.catagoryid}'
        """
        df4 = self.LV.query_oracle_to_df(sql)
        record_count = df4.shape[0]

        M.step = 'SP 1i'
        M.description = 'The Sampling Plan has the correct Category ID'
        M.expected = str(self.catagoryid)
        if record_count == 0:
            M.actual = str(None)
        else:
            M.actual = df4.iloc[0]['categoryid']
        df = SM.evaluate_test(df, M, 'match')


        # Does the Sampling Plan have the correct Change Request ID in the Change Log?
        sql = f"""
            SELECT *
            FROM LV_SENSORY_PROD.changelog
            WHERE linksdcid = 'LV_SamplingPlan'
            AND LINKKEYID1 = '{new_samplingplanid}'
            ORDER BY changelogid desc
        """
        df5 = self.LV.query_oracle_to_df(sql)
        record_count = df5.shape[0]

        M.step = 'SP 1j'
        M.description = 'New Sampling Plan ID has Change Request ID'
        M.expected = self.changerequestid
        if record_count == 0:
            M.actual = str(None)
        else:
            M.actual = df5.iloc[0]['changerequestid']
        df = SM.evaluate_test(df, M, 'match')

        # Is the Spec Checked In
        M.step = 'SP 1k'
        M.description = 'New Sampling Plan is Checked In'
        M.expected = 'Checked In'
        if record_count == 0:
            M.actual = str(None)
        else:
            M.actual = df5.iloc[0]['changelogstatus']
        df = SM.evaluate_test(df, M, 'match')

        return df

    def verify_product_variant(self, df):
        print('Verifying Product Variant Records')
        M = Model.TestData()
        M.scope = 'Product Variant Record'

        # GET SUPLIER CODES (VIA STC ANALTYICS ENOVIA DATA - BUSINESS USE DATA):
        sql = f"""
            SELECT DISTINCT
                CONCAT('00',mep.xVendorID) AS vendor_code
            FROM DIY.DSM.ManufacturerEquivalentPart_MEP mep
            LEFT JOIN DIY.DSM.PartQualificationReport_PQR pqr
                ON mep.MEP_SID = pqr.MEP_SID
            LEFT JOIN WMW.GBL_PLM.mfgresponsibility_l mfg 
                ON CONCAT(pqr.PlantTitle,'~',pqr.Plant_ID) = mfg.from_name
                AND pqr.Name = mfg.to_name
                AND pqr.Revision = mfg.to_revision
            WHERE mep.Parent_Name = '{self.productid}' and mep.Parent_Revision = '{self.enoviaproductrevision}'
                AND pqr.Plant_ID = '{self.targetsite}'
                AND mep.State = 'Release'
                AND pqr.State = 'Approved'
                AND mfg.pgisauthdtoview IN ('TRUE','YES')        
        """
        df1 = self.STC.query_df(sql)
        vendors = df1['vendor_code'].tolist()
        print('VENDORS:',vendors)
        n = 0
        for vendor in vendors:
            print('VENDOR:', vendor)
            n = n+1

            # Is there a Product Variant for each of the Supplier/s.
            sql = f"""
                SELECT pv.* 
                FROM LV_SENSORY_PROD.s_product p
                JOIN LV_SENSORY_PROD.s_prodvariant pv 
                    ON p.s_productid = pv.productid AND p.s_productversionid = pv.productversionid
                WHERE p.s_productid = '{self.productid}'
                    AND p.u_revisionnumber = '{self.enoviaproductrevision}'
                    AND pv.supplieraddressid = '{vendor}'
                    AND pv.productionsiteaddressid = '{self.targetsite}'
            """
            df_pv = self.LV.query_oracle_to_df(sql)
            record_count = df_pv.shape[0]

            M.step = f'PV {n}a-{vendor}'
            M.description = 'Product Veriant Record created for {vendor}'
            M.expected = vendor
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['supplieraddressid']
            else:
                M.actual = df_pv['supplieraddressid'].tolist()
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the GCAS and Department in the Description?
            M.step = f'PV {n}b-{vendor}'
            M.description = 'Product Variant Description formatted Correctly'
            M.expected = f'{self.productid} Common {self.targetsite}'
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['prodvariantdesc']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the Correct Sampling Plan Attached?
            M.step = f'PV {n}c-{vendor}'
            M.description = 'Product Variant has Correct Sampling Plan attached.'
            M.expected = f'{self.productid}_Common_{self.targetsite}'
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['samplingplanid']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the correct status for "Auto Batch Release"
            M.step = f'PV {n}d-{vendor}'
            M.description = 'Product Variant has correct Auto Batch Release.'
            M.expected = f'{self.auto_batch_release}'
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['u_autoreleaseflag']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the correct status for "Type Of Work"
            M.step = f'PV {n}e-{vendor}'
            M.description = 'Product Variant has correct Type of Work.'
            M.expected = f'{self.productvariant_typeofwork}'
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['u_typeofwork']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the "Current State" set to "Unqualified"?
            M.step = f'PV {n}f-{vendor}'
            M.description = 'Product Variant has Current State set to Unqualified.'
            M.expected = 'Unqualified'
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['currentstateid']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the "Rule" set to "ManuallyAdjusted"?
            M.step = f'PV {n}g-{vendor}'
            M.description = 'Product Variant has Rule set to ManuallyAdjusted.'
            M.expected = 'ManuallyAdjusted'
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['prodvariantruleid']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the correct Product Site?
            M.step = f'PV {n}h-{vendor}'
            M.description = 'Product Variant has correct Production Site.'
            M.expected = f'{self.targetsite}'
            if record_count == 0:
                M.actual = str(None)
            elif record_count == 1:
                M.actual = df_pv.iloc[0]['productionsiteaddressid']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the correct Category?
            if record_count == 0:
                s_prodvariantid = None
            else:
                s_prodvariantid = df_pv.iloc[0]['s_prodvariantid']
                sql = f"""
                    SELECT *
                    FROM LV_SENSORY_PROD.categoryitem
                    WHERE SDCID = 'LV_ProdVariant'
                        AND KEYID1 = '{s_prodvariantid}'
                        AND CATEGORYID = '{self.catagoryid}'
                """
                df_cat = self.LV.query_oracle_to_df(sql)
                record_count_cat = df_cat.shape[0]

            M.step = f'PV {n}i-{vendor}'
            M.description = 'The Product Variant has the correct Category ID'
            M.expected = str(self.catagoryid)
            if record_count == 0 or record_count_cat == 0:
                M.actual = str(None)
            else:
                M.actual = df_cat.iloc[0]['categoryid']
            df = SM.evaluate_test(df, M, 'match')

            # - Does the Product Variant have the correct Change Request ID in the Change Log?
            sql = f"""
                SELECT *
                FROM LV_SENSORY_PROD.changelog
                WHERE linksdcid = 'LV_ProdVariant'
                AND LINKKEYID1 = '{s_prodvariantid}'
                ORDER BY changelogid desc
            """
            df5 = self.LV.query_oracle_to_df(sql)
            record_count5 = df5.shape[0]

            M.step = f'PV {n}j-{vendor}'
            M.description = f'New Prouct Variant for Supplier {vendor} has Change Request ID'
            M.expected = self.changerequestid
            if record_count == 0 or record_count5 == 0:
                M.actual = str(None)
            else:
                M.actual = df5.iloc[0]['changerequestid']
            df = SM.evaluate_test(df, M, 'match')

            # Is the Spec Checked In
            M.step = f'PV {n}k-{vendor}'
            M.description = 'New Prouct Variant for Supplier {vendor} is Checked In'
            M.expected = 'Checked In'
            if record_count == 0 or record_count5 == 0:
                M.actual = str(None)
            else:
                M.actual = df5.iloc[0]['changelogstatus']
            df = SM.evaluate_test(df, M, 'match')

        return df

if __name__ == '__main__':
    import config as C
    MDMA_Config = C.MdmaConfig()
    
    UC = TestScripts02(
        productid='10045214',
        enoviaproductrevision='013',
        sourcesite='2667',
        targetsite='1707',
        changerequestid='CR-20230202-00001',
        catagoryid='MDMA Category Test',
        productvariant_typeofwork='Non-GxP',
        auto_batch_release='Y',
        final_version_status_spec='C',
        final_version_status_sampling_plan='C',
        mdma_config=MDMA_Config
    )

    