import pandas as pd
import os, sys

CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
# PARENT_PATH = os.path.dirname(CURRENT_PATH)
# sys.path.append(PARENT_PATH)
# print('CURRENT_PATH:',CURRENT_PATH)
# print('PARENT_PATH:',PARENT_PATH)

try:
    import business_logic.services.labvantage as LabVantage
    import business_logic.services.models as Model
    import test_scripts.shared_methods as SM
except ImportError:
    import services.labvantage as LabVantage
    import services.models as Model
    import services.test_scripts.shared_methods as SM

# Non-Controlled Release Single or Multi Site Scenario
class TestScripts01:
    # Constructor: Also runs test logic.
    def __init__(self,
        new_fpp_gcas=None,
        new_fpp_revision=None,
        is_new_fpp_in_controlled_release=None,
        new_fpp_final_status=None,
        old_fpp_gcas=None,
        old_fpp_revision=None,
        is_old_fpp_in_controlled_release=None,
        change_request_id=None,
        change_request_department=None,
        categoryid=None,      
        mdma_config = None
    ):
        print('Instantiating the Test Script Class 01 - New FPP Non-Controlled Release single or multil-site')

        self.attributes = locals() # Keep this method at very top, as it captures all local attributes defined at this point in the code.
        print(self.attributes)

        # Create a temp diretory if it doesn't exist.  NOTE: This is where the test script output files will be stored.
        self.temp_directory  = f'{CURRENT_PATH}/temp'
        if not os.path.exists(self.temp_directory):
            os.makedirs(self.temp_directory)

        self.LV = LabVantage.Services(mdma_config=mdma_config)
        self.indeterminate = 'Cannot Be Determined'

        self.new_fpp_gcas=new_fpp_gcas
        self.new_fpp_revision=new_fpp_revision
        self.is_new_fpp_in_controlled_release=is_new_fpp_in_controlled_release
        self.new_fpp_final_status = new_fpp_final_status
        self.old_fpp_gcas=old_fpp_gcas
        self.old_fpp_revision=old_fpp_revision
        self.is_old_fpp_in_controlled_release=is_old_fpp_in_controlled_release
        self.change_request_id=change_request_id
        self.change_request_department=change_request_department
        self.categoryid=categoryid

        # Results Data Frame:
        df = pd.DataFrame()
        
        # List of sites in scope, based on sites found in the product variants of the old fpp.
        sites = self.get_sites()

        # Runs Steps
        df = self.inputs(df) # Inputs
        df = self.step0(df) # Connection
        df = self.step1(df) # Product
        df = self.step2(df) # Product Change Log
        df = self.step3(df) # Product Category
        for site in sites:
            if is_new_fpp_in_controlled_release == 'N':
                df = self.step4ncr(df, site) # Product Variant - Non-Controlled Release
            elif is_new_fpp_in_controlled_release == 'Y':
                df = self.step4ycr(df, site) # Product Variant - Controlled Release
            df = self.step5(df, site) # Product Variant Change Log
            df = self.step6(df, site) # Product Variant Category
            df = self.step7(df, site) # Category Change Logs

        M = Model.TestData()
        df = SM.evaluate_test(df, M, 'summarize')
        df.to_csv(f'{self.temp_directory}/uc001ts001.csv', index=False)

        self.df = df

    # Identifies the number of sites in scope by evaluating the product variants.
    def get_sites(self):
        sql = f"""
            select pv.*
            from lv_sensory_prod.s_product p
            join lv_sensory_prod.s_prodvariant pv on p.s_productid = pv.productid and p.s_productversionid = pv.productversionid
            where p.s_productid = '{self.old_fpp_gcas}' 
                and p.u_revisionnumber = '{self.old_fpp_revision}' 
                and versionstatus = 'C'
            """
        df1 = self.LV.query_oracle_to_df(sql)
        sites = df1['productionsiteaddressid'].to_list()
        return sites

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

    # STEP 0: Checks to ensure a connection was estalished to the Oracle Database.
    def step0(self,df):
        # Initialization
        M = Model.TestData()
        M.scope =  'Connection Information'

        M.step = 'STEP 0'
        M.description = 'Log into Oracle Server'
        M.expected = 'Engine(oracle+oracledb'
        M.actual = str(self.LV.conn)
        df = SM.evaluate_test(df, M, 'in')
        return df

    # STEP 1: Verify Product Updates
    def step1(self,df):
        # Initialization
        M = Model.TestData()
        M.scope =  self.new_fpp_gcas + ' version ' + self.new_fpp_revision
        sql = f"""
            SELECT *
            FROM lv_sensory_prod.S_PRODUCT
            WHERE S_PRODUCTID = '{self.new_fpp_gcas}'
                AND U_REVISIONNUMBER = '{self.new_fpp_revision}'
        """
        df1 = self.LV.query_oracle_to_df(sql)

        M.step = 'STEP 1a'
        M.description = 'Verify Product Updates: Exactly One Record Returned.'
        M.expected = '1'
        M.actual = str(df1.shape[0]) # Count the rows in the dataframe.
        df = SM.evaluate_test(df, M, 'match')

        M.step = 'STEP 1b'
        M.description = f"Verify Product Updates: Record is in {self.new_fpp_final_status or 'P'} Version Status."
        M.expected = self.new_fpp_final_status or 'P'
        if M.actual == '1':
            M.actual = df1.iloc[0]['versionstatus']
            df = SM.evaluate_test(df, M, 'match')
        else:
            M.actual = self.indeterminate
            df = SM.evaluate_test(df, M, 'match')
        return df

    # STEP 2: Verify Product Change Log Updates
    def step2(self,df):
        M = Model.TestData()
        
        # New Product
        sql = f"""
            SELECT p.s_productid,
                c.changelogid, c.changelogstatus, c.securitydepartment, c.checkedoutbydepartmentid , c.auditsequence, cr.changerequestid    
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.CHANGELOG c ON p.S_PRODUCTID = c.LINKKEYID1 AND p.S_PRODUCTVERSIONID = c.LINKKEYID2
            JOIN lv_sensory_prod.changerequest cr
                ON c.changerequestid = cr.changerequestid
            WHERE p.S_PRODUCTID = '{self.new_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.new_fpp_revision}'
                AND c.LINKSDCID = 'Product'
                -- AND c.AUDITSEQUENCE = (
                --     SELECT MAX(c2.AUDITSEQUENCE)
                --     FROM lv_sensory_prod.CHANGELOG c2
                --     WHERE p.S_PRODUCTID = c2.LINKKEYID1 AND p.S_PRODUCTVERSIONID = c2.LINKKEYID2
                -- )
        """
        df1 = self.LV.query_oracle_to_df(sql)

        # Old Product
        sql = f"""
            SELECT p.s_productid,
                c.changelogid, c.changelogstatus, c.securitydepartment, c.checkedoutbydepartmentid , c.auditsequence
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.CHANGELOG c ON p.S_PRODUCTID = c.LINKKEYID1 AND p.S_PRODUCTVERSIONID = c.LINKKEYID2
            WHERE p.S_PRODUCTID = '{self.old_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.old_fpp_revision}'
                AND p.VERSIONSTATUS = 'C'
                AND c.LINKSDCID = 'Product'
                AND c.AUDITSEQUENCE = (
                    SELECT MAX(c2.AUDITSEQUENCE)
                    FROM lv_sensory_prod.CHANGELOG c2
                    WHERE p.S_PRODUCTID = c2.LINKKEYID1 AND p.S_PRODUCTVERSIONID = c2.LINKKEYID2
                )
        """
        df2 = self.LV.query_oracle_to_df(sql)

        changelogid = df1.iloc[0]['changelogid']
        changerequest = df1.iloc[0]['changerequestid']
        changelogstatus = df1.iloc[0]['changelogstatus']
        securitydepartment = df1.iloc[0]['securitydepartment']
        M.scope = changelogid

        M.step = 'STEP 2a'
        M.description = 'Verify Product Change Log Updates: Correct Change Request'
        M.expected = self.change_request_id
        M.actual = changerequest
        df = SM.evaluate_test(df, M, 'match')
        
        M.step = 'STEP 2b'
        M.description = 'Verify Product Change Log Updates: Checked In'
        M.expected = 'Checked Out' if self.new_fpp_final_status == 'P' else 'Checked In'
        M.actual = changelogstatus
        df = SM.evaluate_test(df, M, 'match')

        M.step = 'STEP 2c'
        M.description = 'Verify Product Change Log Updates: Security Department Matches that of Old FPP'
        M.expected = self.change_request_department
        M.actual = securitydepartment
        df = SM.evaluate_test(df, M, 'match')

        M.step = 'STEP 2d'
        M.description = 'Verify Product Change Log Updates: Security Department Check Out'
        M.expected = self.change_request_department
        M.actual = securitydepartment
        df = SM.evaluate_test(df, M, 'match')

        return df

    # STEP 3: Verify Product Category Updates
    def step3(self,df):
        M = Model.TestData()

        sql = f"""
            SELECT * 
            FROM LV_SENSORY_PROD.categoryitem
            WHERE SDCID = 'Product'
                AND KEYID1 = '{self.new_fpp_gcas}'            
        """
        df1 = self.LV.query_oracle_to_df(sql)
        print(df1)
        M.step = 'STEP 3a'
        M.description = f"Verify Product Category: {'Exactly One Category Record' if self.categoryid else 'Zero Category Records'}"  
        M.expected = str(1) if self.categoryid else str(0)
        M.actual = str(df1.shape[0])
        df = SM.evaluate_test(df, M, 'match')

        M.step = 'STEP 3b'
        M.description = 'Verify Product Category: Correct Category'
        M.expected = self.categoryid
        M.actual = df1.iloc[0]['categoryid'] if self.categoryid else None
        df = SM.evaluate_test(df, M, 'match')

        return df

    # STEP 4: Verify Product Variant Updates
    def step4ncr(self,df, site):
        M = Model.TestData()

        # Queries Product Variant
        sql = f"""
            SELECT pv.*
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.S_PRODVARIANT pv 
                ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
            WHERE p.S_PRODUCTID = '{self.new_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.new_fpp_revision}'
                AND p.VERSIONSTATUS IN ('P','C')
                AND pv.productionsiteaddressid = '{site}'
        """
        df1 = self.LV.query_oracle_to_df(sql)
        samplingplanid = df1.iloc[0]['samplingplanid']
        samplingplanversionid = df1.iloc[0]['samplingplanversionid']
        productionsiteaddressid = df1.iloc[0]['productionsiteaddressid']

        # Queries Sampling Plan
        sql = f"""
            SELECT sp.*
            FROM lv_sensory_prod.S_SAMPLINGPLAN sp
            WHERE sp.S_SAMPLINGPLANID = '{self.new_fpp_gcas}_Common_{site}'
                AND sp.VERSIONSTATUS IN ('{'C' if self.is_old_fpp_in_controlled_release == 'Y' or self.new_fpp_final_status == 'C' else 'P'}')
        """
        df2 = self.LV.query_oracle_to_df(sql)
        s_samplingplanversionid = df2.iloc[0]['s_samplingplanid']

        M.step = 'STEP 4a (' + site + ')'
        M.description = 'Verify Product Variant Updates: Exactly One Catgegory Record'
        M.expected = str(1)
        M.actual = str(df1.shape[0])
        df = SM.evaluate_test(df, M, 'match')

        M.step = 'STEP 4b (' + site + ')'
        M.description = 'Verify Product Variant Updates: Correct Sampling Plan ID'
        M.expected = f'{self.new_fpp_gcas}_Common_{productionsiteaddressid}'
        M.actual = samplingplanid
        print('NOTE',samplingplanid)
        df = SM.evaluate_test(df, M, 'match')

        M.step = f'STEP 4c ({site})'
        M.description = 'Verify Product Variant Updates: Links to "Current" Sampling Plan'
        # NOTE: If the samplingplanid is null on the Product Variant, then it always uses the Sampling Plan that is in the Current versionstatus.
        if samplingplanversionid == None:
            M.expected = 'None'
            M.actual = str(samplingplanversionid)
        else:
            M.expected = s_samplingplanversionid
            M.actual = str(samplingplanversionid)
        df = SM.evaluate_test(df, M, 'match')

        return df

    # STEP 4: Verify Product Variant Updates
    def step4ycr(self,df, site):
        M = Model.TestData()

        # Queries Product Variant
        sql = f"""
            SELECT pv.*
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.S_PRODVARIANT pv 
                ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
            WHERE p.S_PRODUCTID = '{self.new_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.new_fpp_revision}'
                AND p.VERSIONSTATUS IN ('P','C')
                AND pv.productionsiteaddressid = '{site}'
        """
        df1 = self.LV.query_oracle_to_df(sql)
        pv_samplingplanid = df1.iloc[0]['samplingplanid']
        pv_samplingplanversionid = df1.iloc[0]['samplingplanversionid']

        # Queries Sampling Plan
        sql = f"""
            SELECT pv.*
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.S_PRODVARIANT pv 
                ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
            WHERE p.S_PRODUCTID = '{self.old_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.old_fpp_revision}'
                AND p.VERSIONSTATUS IN ('P','C')
                AND pv.productionsiteaddressid = '{site}'
        """
        df2 = self.LV.query_oracle_to_df(sql)
        print(df2)
        old_pv_samplingplanid = df2.iloc[0]['samplingplanid']

        # Query Sampling Plan current version if Product Variant calls out a specific version.
        sp_samplingplanversionid = None
        if pv_samplingplanversionid != None:
            print('TRACING SAMPLING PLAN VERSION')
            sql = f"""
                SELECT sp.*
                FROM lv_sensory_prod.S_PRODUCT p
                JOIN lv_sensory_prod.S_PRODVARIANT pv 
                    ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
                JOIN lv_sensory_prod.S_SAMPLINGPLAN sp
                    ON pv.SAMPLINGPLANID = sp.S_SAMPLINGPLANID AND pv.SAMPLINGPLANVERSIONID = sp.S_SAMPLINGPLANVERSIONID
                WHERE p.S_PRODUCTID = '{self.new_fpp_gcas}'
                    AND p.U_REVISIONNUMBER = '{self.new_fpp_revision}'
                    AND p.VERSIONSTATUS IN ('P','C')
                    AND pv.productionsiteaddressid = '{site}'
                    AND sp.VERSIONSTATUS = 'C'
            """
            df_sp = self.LV.query_oracle_to_df(sql)
            sp_samplingplanversionid = df_sp.iloc[0]['samplingplanversionid']

        # Queries Process Group Old
        sql = f"""
            SELECT 
                pgi.u_processgroupid, pgi.u_processgroupversionid
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.S_PRODVARIANT pv 
                ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
            JOIN lv_sensory_prod.u_processgroupitem pgi ON pv.s_prodvariantid = pgi.itemkeyid1
            WHERE p.S_PRODUCTID = '{self.old_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.old_fpp_revision }'
                AND p.VERSIONSTATUS IN ('P','C')
                AND pv.productionsiteaddressid = '{site}'        
        """        
        df_pg_old = self.LV.query_oracle_to_df(sql).sort_values(by='u_processgroupid')
        df_pg_old.reset_index(drop=True, inplace=True)
        
        # Queries Process Group New
        sql = f"""
            SELECT 
                pgi.u_processgroupid, pgi.u_processgroupversionid
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.S_PRODVARIANT pv 
                ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
            JOIN lv_sensory_prod.u_processgroupitem pgi ON pv.s_prodvariantid = pgi.itemkeyid1
            WHERE p.S_PRODUCTID = '{self.new_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.new_fpp_revision}'
                AND p.VERSIONSTATUS IN ('P','C')
                AND pv.productionsiteaddressid = '{site}'        
        """        
        df_pg_new = self.LV.query_oracle_to_df(sql).sort_values(by='u_processgroupid')
        df_pg_new.reset_index(drop=True, inplace=True)

        M.step = f'STEP 4a ({site})'
        M.description = 'Verify Product Variant Updates: Exactly One Catgegory Record'
        M.expected = str(1)
        M.actual = str(df1.shape[0])
        df = SM.evaluate_test(df, M, 'match')

        M.step = f'STEP 4b ({site})'
        M.description = 'Verify Product Variant Updates: Correct Sampling Plan ID'
        M.expected = old_pv_samplingplanid
        M.actual = pv_samplingplanid
        print('NOTE',pv_samplingplanid)
        df = SM.evaluate_test(df, M, 'match')

        M.step = f'STEP 4c ({site})'
        M.description = 'Verify Product Variant Updates: Links to "Current" Sampling Plan'
        # NOTE: If the samplingplanid is null on the Product Variant, then it always uses the Sampling Plan that is in the Current versionstatus.
        if pv_samplingplanversionid == None:
            M.expected = 'None'
            M.actual = str(pv_samplingplanversionid)
        else:
            M.expected = str(sp_samplingplanversionid)
            M.actual = str(pv_samplingplanversionid)
        df = SM.evaluate_test(df, M, 'match')

        M.step = f'STEP 4d ({site})'
        M.description = 'Verify Product Variant Updates: Process Groups Match'
        M.expected = str(df_pg_old)
        M.actual = str(df_pg_new)
        df = SM.evaluate_test(df, M, 'match')

        return df
       
    # STEP 5: Verify Product Variant Change Log Updates
    def step5(self,df, site):
        M = Model.TestData()
        
        # Product Variant Change Log
        sql = f"""
            SELECT p.s_productid, pv.s_prodvariantid, 
                c.changelogstatus, c.securitydepartment, c.checkedoutbydepartmentid , c.auditsequence, c.changelogid,
                cr.changerequestid
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.S_PRODVARIANT pv
                ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
            JOIN lv_sensory_prod.CHANGELOG c 
                ON pv.S_PRODVARIANTID = c.LINKKEYID1
            JOIN lv_sensory_prod.changerequest cr
                ON c.changerequestid = cr.changerequestid
            WHERE p.S_PRODUCTID = '{self.new_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.new_fpp_revision}'
                AND pv.productionsiteaddressid = '{site}'
                AND c.LINKSDCID = 'LV_ProdVariant'
                -- AND c.AUDITSEQUENCE = (
                --     SELECT MAX(c2.AUDITSEQUENCE)
                --     FROM lv_sensory_prod.CHANGELOG c2
                --     WHERE pv.S_PRODVARIANTID = c2.LINKKEYID1            
                -- )
            """
        df1 = self.LV.query_oracle_to_df(sql)

        # Old Product. NOTE: Prior to Release 8.8, Product Variants didn't have change logs.
        sql = f"""
            SELECT p.s_productid, pv.s_prodvariantid, pv.productionsiteaddressid
            FROM lv_sensory_prod.S_PRODUCT p
            JOIN lv_sensory_prod.S_PRODVARIANT pv
                ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
            WHERE p.S_PRODUCTID = '{self.old_fpp_gcas}'
                AND p.U_REVISIONNUMBER = '{self.old_fpp_revision}'
                AND pv.productionsiteaddressid = '{site}'
        """
        df2 = self.LV.query_oracle_to_df(sql)

        changelogid = df1.iloc[0]['changelogid']
        changerequest = df1.iloc[0]['changerequestid']
        changelogstatus = df1.iloc[0]['changelogstatus']
        securitydepartment = df1.iloc[0]['securitydepartment']
        M.scope = changelogid

        M.step = f'STEP 5a ({site})'
        M.description = 'Verify Product Variant Change Log Updates: Correct Change Request'
        M.expected = self.change_request_id
        M.actual = changerequest
        df = SM.evaluate_test(df, M, 'match')
        
        M.step = f'STEP 5b ({site})'
        M.description = 'Verify Product Variant Change Log Updates: Checked In'
        M.expected = M.expected = 'Checked Out' if self.new_fpp_final_status == 'P' and self.is_new_fpp_in_controlled_release == 'N' else 'Checked In' #'Checked In'
        M.actual = changelogstatus
        df = SM.evaluate_test(df, M, 'match')

        M.step = f'STEP 5c ({site})'
        M.description = 'Verify Product Variant Change Log Updates: Security Department Matches that of Old FPP'
        M.expected = self.change_request_department
        M.actual = securitydepartment
        df = SM.evaluate_test(df, M, 'match')

        M.step = f'STEP 5d ({site})'
        M.description = 'Verify Product Variant Change Log Updates: Security Department Check Out'
        M.expected = site
        M.actual = securitydepartment
        df = SM.evaluate_test(df, M, 'match')

        return df

    # STEP 6: Verify Product Variant Category Updates
    def step6(self,df, site):
        M = Model.TestData()

        sql = f"""
            SELECT *
            FROM LV_SENSORY_PROD.categoryitem
            WHERE SDCID = 'LV_ProdVariant'
                AND KEYID1 in (
                    SELECT pv.S_PRODVARIANTID
                    FROM lv_sensory_prod.S_PRODUCT p
                    JOIN lv_sensory_prod.S_PRODVARIANT pv
                        ON p.S_PRODUCTID = pv.PRODUCTID AND p.S_PRODUCTVERSIONID = pv.PRODUCTVERSIONID
                    WHERE p.S_PRODUCTID = '{self.new_fpp_gcas}'
                        AND p.U_REVISIONNUMBER = '{self.new_fpp_revision}'                    
                        AND pv.productionsiteaddressid = '{site}'
                )
        """
        df1 = self.LV.query_oracle_to_df(sql)
        print(df1)

        M.step = f'STEP 6a ({site})'
        M.description = 'Verify Product Variant Category: Exactly One Catgegory Record'
        M.expected = str(1) if self.categoryid else '0'
        M.actual = str(df1.shape[0])
        df = SM.evaluate_test(df, M, 'match')

        M.step = f'STEP 6b ({site})'
        M.description = 'Verify Product Variant Category: Correct Category'
        M.expected = self.categoryid
        M.actual = df1.iloc[0]['categoryid'] if self.categoryid else None
        df = SM.evaluate_test(df, M, 'match')

        return df

    def step7(self,df, site):
        M = Model.TestData()

        # Category Change Logs

        record_types = "'LV_ProdVariant','LV_SamplingPlan','Product'"

        sql = f"""
            SELECT cat.categoryid, cat.sdcid,
                c.changelogstatus, c.securitydepartment, c.checkedoutbydepartmentid , c.auditsequence, 
                cr.longdescription    
            FROM lv_sensory_prod.category cat
            JOIN lv_sensory_prod.CHANGELOG c ON cat.categoryid = c.LINKKEYID1 AND cat.sdcid = c.LINKKEYID2
            JOIN lv_sensory_prod.changerequest cr
                ON c.changerequestid = cr.changerequestid
            WHERE cat.categoryid = '{self.categoryid}'
                AND c.LINKSDCID = 'Category'
                AND cat.sdcid in ({record_types})        
        """

        df1 = self.LV.query_oracle_to_df(sql)
        record_count = str(df1.shape[0])

        M.step = f'STEP 7a ({site})'
        M.description = f'There is a change log change request on each category' if self.categoryid else 'No change requests for category'
        M.expected = '3' if self.categoryid else '0'
        M.actual = record_count
        df = SM.evaluate_test(df, M, 'match')

        return df

if __name__ == '__main__':
    sites = 1
    controlled_release = False
    # Non-Controlled State, One Site
    if sites == 1 and not controlled_release:
        TS = TestScripts01(
            # new_fpp_gcas='CQATEST_20221118150426',
            # new_fpp_revision='001',
            # is_new_fpp_in_controlled_release='N',
            # old_fpp_gcas='80683117',
            # old_fpp_revision='001',
            # is_old_fpp_in_controlled_release='N',
            # change_request_id='CQATEST003_DO_NOT_MIGRATE',
            # categoryid='CQATEST003_Category',    
            # change_request_department='B243'
            new_fpp_gcas='CQATEST_20221220085617',
            new_fpp_revision='001',
            is_new_fpp_in_controlled_release='N',
            old_fpp_gcas='80683117',
            old_fpp_revision='001',
            is_old_fpp_in_controlled_release='N',
            change_request_id='CQATEST003_DO_NOT_MIGRATE',
            categoryid='CQATEST003_Category',    
            change_request_department='B243'
        )
        print(TS.df)
    elif sites > 1 and not controlled_release:
        TS = TestScripts01(
            new_fpp_gcas='CQATEST_20221118150616',
            new_fpp_revision='001',
            is_new_fpp_in_controlled_release='N',
            old_fpp_gcas='80683118',
            old_fpp_revision='001',
            is_old_fpp_in_controlled_release='N',
            change_request_id='CQATEST003_DO_NOT_MIGRATE',
            categoryid='CQATEST003_Category',   
            change_request_department='B243'
        )
        print(TS.df)
    elif sites == 1 and controlled_release:
        TS = TestScripts01(
            new_fpp_gcas='CQATEST_20221118154507',
            new_fpp_revision='001',
            is_new_fpp_in_controlled_release='Y',
            old_fpp_gcas='82312600',
            old_fpp_revision='001',
            is_old_fpp_in_controlled_release='Y',
            change_request_id='CQATEST003_DO_NOT_MIGRATE',
            categoryid='CQATEST003_Category',
            change_request_department='A410'
        )
        print(TS.df)
    # TS.LV.conn.close()
