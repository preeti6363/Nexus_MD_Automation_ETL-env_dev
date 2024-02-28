import pandas as pd
import cx_Oracle
import numpy as np
from datetime import datetime
from datetime import date

today = date.today()
import numpy as np
from MDAutomation_ETL.SamplingPlan_Transformation import SamplingPlan_Transformation
# from MDAutomation_ETL.Testing import Testing
from MDAutomation_ETL.Site_Info import Site_Info
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key

site_info = Site_Info()
key = MD_Load_Key()  # add to security and path
# test = Testing(help, key)

st = SamplingPlan_Transformation(help, site_info, key)


class Prod_Load_Staging:
    def __init__(self, help, site_info, key):
        self.help = help
        # self.test = test
        self.site_info = site_info
        self.key = key

    def prod_stage(self, result, new_arr, prod_version, help, site_info, key):
        # Product Frame
        prod_frame = pd.DataFrame(
            columns=['S_PRODUCTID', 'PRODUCTDESC', 'SAMPLETYPEID', 'CREATEDT', 'CREATEBY', 'CREATETOOL', 'MODDT',
                     'MODBY', 'MODTOOL', 'NOTES', 'AUDITSEQUENCE', 'TEMPLATEFLAG', 'ACTIVEFLAG', 'S_PRODUCTVERSIONID',
                     'VERSIONSTATUS', 'PRODUCTMODEFLAG', 'PRODUCTCLASSIFICATION', 'U_REFERENCESYSTEM', 'U_REFERENCEKEY',
                     'U_CATEGORYPLATFORM', 'U_REVISIONNUMBER', 'U_ENOVIAPRODSTAGE', 'U_SAPPRODTYPE',
                     'U_ENOVIAPRODCATEGORY', 'U_ENOVIAPRODSEGMENT', 'U_LONGDESC', 'U_ENOVIAPRODSTATUS'])

        # Product Frame Field Assignments
        prod_frame['S_PRODUCTID'] = prod_version + new_arr['S_GCAS']
        prod_frame['PRODUCTDESC'] = new_arr['BAP_SAP_DESCRIPTION']
        prod_frame['SAMPLETYPEID'] = new_arr.apply(lambda x: help.rawmats(x['BAP_SAP_TYPE']), axis=1)
        prod_frame['CREATEDT'] = today.strftime("%d-%b-%Y")
        prod_frame['CREATEBY'] = 'MD_AUTOMATION'
        prod_frame['CREATETOOL'] = 'AddSDI'
        prod_frame['MODDT'] = today.strftime("%d-%b-%Y")
        prod_frame['MODBY'] = 'MD_AUTOMATION'
        prod_frame['MODTOOL'] = 'AddSDI'
        prod_frame['AUDITSEQUENCE'] = 1
        prod_frame['TEMPLATEFLAG'] = 'N'
        prod_frame['ACTIVEFLAG'] = 'Y'
        prod_frame['S_PRODUCTVERSIONID'] = 1
        prod_frame['S_PRODUCTVERSIONID'] = prod_frame['S_PRODUCTVERSIONID'].astype(int)
        prod_frame['VERSIONSTATUS'] = 'P'
        prod_frame['PRODUCTMODEFLAG'] = 'F'
        prod_frame['PRODUCTCLASSIFICATION'] = new_arr['BAP_TYPE']
        prod_frame['U_REFERENCESYSTEM'] = 'Enovia'
        prod_frame['U_REFERENCEKEY'] = new_arr['S_GCAS']
        prod_frame['U_CATEGORYPLATFORM'] = new_arr['PRODUCT_CATEGORY_PLATFORM']
        prod_frame['U_ENOVIAPRODSEGMENT'] = new_arr['SEGMENT']
        prod_frame['U_CP3TARGETUSE'] = new_arr['BRAND']

        version = new_arr['BAP_VERSION']
        version = version.str.zfill(3)

        prod_frame['U_REVISIONNUMBER'] = version
        prod_frame['U_ENOVIAPRODSTATUS'] = new_arr['BAP_STATUS']
        # prod_frame['U_ENOVIAPRODSTAGE'] = new_arr['BAP_STAGE']
        prod_frame['U_SAPPRODTYPE'] = new_arr['BAP_SAP_TYPE']
        prod_frame['U_LONGDESC'] = new_arr['BAP_DESCRIPTION']

        # Trim spaces from dataframe
        prod_frame = help.cleanup_dataframe(prod_frame)
        return prod_frame

    def pv_stage(self, new_arr, df_componentEquivalents, prod_version, prod_frame, product_api_call_list,
                 finished_product_list,sampling_plan_frame, help,
                 site_info, key):

        # product variant
        pv_frame = pd.DataFrame(
            columns=['S_PRODVARIANTID', 'PRODVARIANTDESC', 'PRODVARIANTTYPE', 'PRODVARIANTRULEID',
                     'SAMPLINGPLANVERSIONID', 'CURRENTSTATEID', 'PRODUCTID', 'MANUFACTURERADDRESSID',
                     'MANUFACTURERADDRESSTYPE', 'SUPPLIERADDRESSID', 'SUPPLIERADDRESSTYPE', 'USERSEQUENCE', 'NOTES',
                     'AUDITSEQUENCE', 'CREATEDT', 'CREATEBY', 'CREATETOOL', 'MODDT', 'MODBY', 'MODTOOL',
                     'PRODUCTIONSITEADDRESSID', 'PRODUCTIONSITEADDRESSTYPE', 'ACTIVEFLAG', 'U_COUNTRYOFSALES',
                     'U_REVISIONNUMBER', 'U_PROCESSNUM', 'U_AUTORELEASEFLAG', 'U_TYPEOFWORK'])

        # merge component equivalent with new_arr to add MEP/SEP Supplier/Manufacturer data
        new_arr_CE = pd.merge(new_arr, df_componentEquivalents, how='left',
                              left_on=['S_GCAS', 'BAP_VERSION', 'BAP_TYPE'],
                              right_on=['PART_NAME', 'PART_REVISION', 'PART_TYPE'])
        new_arr_CE['EQUIVALENT_CODE'] = new_arr_CE['EQUIVALENT_CODE'].str.zfill(10)
        new_arr_CE = new_arr_CE.fillna('')
        sampling_plan_frame = sampling_plan_frame[(sampling_plan_frame['SamplingPlanID'] != '')].reset_index(drop=True)
        sampling_plan_frame = sampling_plan_frame.reset_index(drop=True)
        print('print data ',sampling_plan_frame['SamplingPlanID'])
        # SQL QUERY
        sql = '''select MAX(S_PRODVARIANTID) from S_ProdVariant'''
        prod_var_id = self.help.sql_query_utility(sql)
        pv_id = prod_var_id.max()
        pv_id = pv_id.str.lstrip('PV-')
        pv_id = pv_id.str.lstrip('24-')
        pv_id = pv_id.str.lstrip('23-')
        pv_id = pv_id.str.lstrip('22-')
        pv_id = pv_id.str.lstrip('21-')
        # pv_id = pv_id.str.lstrip('20-')
        version = new_arr['BAP_VERSION'].astype(str).replace('\.0', '', regex=True)
        version = version.str.zfill(3)
        get_prodvariant_type, get_version, get_PRODUCTIONSITEADDRESSID = self.help.get_product_metadata(
            new_arr, finished_product_list, version)
        pv_frame['PRODVARIANTTYPE'] = help.get_prodvariant_type(new_arr, finished_product_list)
        pv_frame['PRODVARIANTRULEID'] = 'ManuallyAdjusted'
        pv_frame['CURRENTSTATEID'] = 'Unqualified'
        pv_frame['USERSEQUENCE'] = 1
        pv_frame['AUDITSEQUENCE'] = 1
        pv_frame['CREATEDT'] = today.strftime("%d-%b-%Y")
        pv_frame['CREATEBY'] = 'System'
        pv_frame['CREATETOOL'] = 'AddSDI'
        pv_frame['MODDT'] = today.strftime("%d-%b-%Y")
        pv_frame['MODBY'] = 'System'
        pv_frame['MODTOOL'] = 'AddSDI'
        pv_frame['PRODUCTIONSITEADDRESSID'] = help.get_PRODUCTIONSITEADDRESSID(new_arr,
                                                                               finished_product_list)
        pv_frame['PRODUCTIONSITEADDRESSTYPE'] = 'Organization'
        pv_frame['ACTIVEFLAG'] = 'Y'
        pv_frame['U_REVISIONNUMBER'] = help.get_version(version, finished_product_list)
        pv_frame['MANUFACTURERADDRESSID'] = ''
        pv_frame['MANUFACTURERADDRESSTYPE'] = ''
        pv_frame['SUPPLIERADDRESSID'] = ''
        pv_frame['SUPPLIERADDRESSTYPE'] = ''
        # pv_frame['U_PROCESSNUM'] = help.get_U_PROCESSNUM(new_arr, finished_product_list)
        pv_frame['U_PROCESSNUM'] = new_arr['S_GCAS']
        pv_frame['U_UNITSID'] = 'Each'
        pv_frame['U_AUTORELEASEFLAG'] = self.check_auto_batch_approval(product_api_call_list)
        pv_frame['U_TYPEOFWORK'] = self.select_type_of_work(product_api_call_list)
        pv_frame['SPECID'] = self.specID_check(product_api_call_list, new_arr, finished_product_list, help)
        pv_frame['SAVESPECVERSIONASCURRENT'] = 'Y'
        pv_frame['SPECVERSIONID'] = 'C'
        pv_frame['APPLYFLAG'] = 'N'
        self.help.excel(pv_frame, 'pv_frame4.0')
        pv_frame_SamplingPlanID = st.checkSamplingPlanId(product_api_call_list, new_arr,
                                                         finished_product_list)

        pv_sp = pd.DataFrame(pv_frame_SamplingPlanID, columns=['SAMPLINGPLANID'])
        pv_frame['key'] = 1
        pv_sp['key'] = 1
        pv_frame = pd.merge(pv_sp, pv_frame, on='key').drop("key", 1)
        self.help.excel(pv_frame, 'pv_frame5.0')
        product_id, product_desc = help.get_product_id(new_arr, pv_frame['SAMPLINGPLANID'], finished_product_list,
                                                       product_api_call_list)

        pv_frame['PRODVARIANTDESC'] = product_desc
        pv_frame['PRODUCTID'] = product_id
        # Create Product Variants without a supplier and manufacturer
        pv_frame_ce = pd.DataFrame(
            columns=['S_PRODVARIANTID', 'PRODVARIANTDESC', 'PRODVARIANTTYPE', 'PRODVARIANTRULEID',
                     'SAMPLINGPLANVERSIONID', 'CURRENTSTATEID', 'PRODUCTID', 'MANUFACTURERADDRESSID',
                     'MANUFACTURERADDRESSTYPE', 'SUPPLIERADDRESSID', 'SUPPLIERADDRESSTYPE', 'USERSEQUENCE', 'NOTES',
                     'AUDITSEQUENCE', 'CREATEDT', 'CREATEBY', 'CREATETOOL', 'MODDT', 'MODBY', 'MODTOOL',
                     'PRODUCTIONSITEADDRESSID', 'PRODUCTIONSITEADDRESSTYPE', 'ACTIVEFLAG', 'U_COUNTRYOFSALES',
                     'U_REVISIONNUMBER', 'NOCOMPEQ_REM'])
        pv_frame_ce['PRODVARIANTTYPE'] = help.get_prodvariant_type(new_arr_CE, finished_product_list)
        pv_frame_ce['PRODVARIANTRULEID'] = 'ManuallyAdjusted'
        pv_frame_ce['CURRENTSTATEID'] = 'Unqualified'
        pv_frame_ce['USERSEQUENCE'] = 1
        pv_frame_ce['AUDITSEQUENCE'] = 1
        pv_frame_ce['CREATEDT'] = today.strftime("%d-%b-%Y")
        pv_frame_ce['CREATEBY'] = 'System'
        pv_frame_ce['CREATETOOL'] = 'AddSDI'
        pv_frame_ce['MODDT'] = today.strftime("%d-%b-%Y")
        pv_frame_ce['MODBY'] = 'System'
        pv_frame_ce['MODTOOL'] = 'AddSDI'
        pv_frame_ce['PRODUCTIONSITEADDRESSID'] = help.get_PRODUCTIONSITEADDRESSID(new_arr_CE, finished_product_list)
        pv_frame_ce['PRODUCTIONSITEADDRESSTYPE'] = 'Organization'
        pv_frame_ce['ACTIVEFLAG'] = 'Y'
        version_ce = new_arr_CE['BAP_VERSION'].astype(str).replace('\.0', '', regex=True)
        version_ce = version_ce.str.zfill(3)
        pv_frame_ce['U_REVISIONNUMBER'] = help.get_version(version_ce, finished_product_list)
        pv_frame_ce['SUPPLIERADDRESSID'] = new_arr_CE.apply(
            lambda x: x['EQUIVALENT_CODE'] if x['COMPONENT_EQUIVALENT'] != '' else '', axis=1)
        pv_frame_ce['SUPPLIERADDRESSTYPE'] = new_arr_CE.apply(
            lambda x: 'Organization' if x['COMPONENT_EQUIVALENT'] != '' else '', axis=1)
        pv_frame_ce['MANUFACTURERADDRESSID'] = ''
        pv_frame_ce['MANUFACTURERADDRESSTYPE'] = ''
        # pv_frame_ce['U_PROCESSNUM'] = help.get_U_PROCESSNUM(new_arr, finished_product_list)
        pv_frame_ce['U_PROCESSNUM'] = new_arr_CE['S_GCAS']
        pv_frame_ce['U_UNITSID'] = 'Each'
        pv_frame_ce['U_AUTORELEASEFLAG'] = self.check_auto_batch_approval(product_api_call_list)
        pv_frame_ce['U_TYPEOFWORK'] = self.select_type_of_work(product_api_call_list)
        pv_frame_ce['SPECID'] = self.specID_check(product_api_call_list, new_arr, finished_product_list, help)
        pv_frame_ce['SAVESPECVERSIONASCURRENT'] = 'Y'
        pv_frame_ce['SPECVERSIONID'] = 'C'
        pv_frame_ce['APPLYFLAG'] = 'N'
        pv_frame_ce_SamplingPlanID = st.checkSamplingPlanId(product_api_call_list, new_arr,
                                                            finished_product_list)
        pv_ce_sp = pd.DataFrame(pv_frame_ce_SamplingPlanID, columns=['SAMPLINGPLANID'])
        pv_frame_ce['key'] = 1
        pv_ce_sp['key'] = 1
        pv_frame_ce = pd.merge(pv_ce_sp, pv_frame_ce, on='key').drop("key", 1)
        self.help.excel(pv_frame_ce, 'pv_afterdup1.0')
        pv_frame_ce['PRODVARIANTDESC'] = product_desc
        self.help.excel(pv_frame_ce, 'pv_frame_ce1.001')
        pv_frame_ce['PRODUCTID'] = product_id
        frames = [pv_frame, pv_frame_ce]
        pv_frame = pd.concat(frames)

        pv_frame = pv_frame.drop_duplicates()
        pv_frame = pv_frame.reset_index(drop=True)
        self.help.excel(pv_frame_ce, 'pv_frame_condr5')

        # pv_frame['SAMPLINGPLANVERSIONID']  = pv_frame['SAMPLINGPLANVERSIONID'] .replace(np.nan, '0')
        self.help.excel(pv_frame_ce, 'pv_frame_con5')
        # Product Variant ID generation - This is autogenerated with the API, only here for verification purposes
        id_df = pd.DataFrame(columns=['ID'])
        self.help.excel(pv_frame_ce, 'pv_frame_con55')
        id_df['ID'] = range(int(pv_id) + 1, int(pv_id) + 1 + len(pv_frame))
        pv_frame = pd.DataFrame(pv_frame)
        pv_frame = pv_frame.drop_duplicates(subset=['PRODUCTID'])
        pv_frame = pv_frame.reset_index(drop=True)

        self.help.excel(pv_frame, 'pv_frame_con555')
        pad = id_df['ID']
        pad = pad.astype(str).str.zfill(8)
        self.help.excel(pv_frame, 'pv_frame055.0.0')
        pv_frame['S_PRODVARIANTID'] = 'PV-' + pad
        self.help.excel(pv_frame, 'pv_frame155.0.0')
        # Load hardcoded values
        pv_frame['CURRENTSTATEID'] = 'Unqualified'
        self.help.excel(pv_frame, 'pv_frame255.0.0')
        pv_sm_version = pd.DataFrame(columns=['SamplingPlanID','S_SAMPLINGPLANVERSIONID'])
        self.help.excel(sampling_plan_frame, 'psampling_plan_frame.0.0')
        pv_sm_version['SamplingPlanID'] = sampling_plan_frame['SamplingPlanID']
        pv_sm_version['S_SAMPLINGPLANVERSIONID'] = sampling_plan_frame['S_SAMPLINGPLANVERSIONID']
        print('data version  to sp ', pv_sm_version['S_SAMPLINGPLANVERSIONID'].reset_index(drop=True))
        pv_sm_version = pv_sm_version.drop_duplicates(subset=['SamplingPlanID']).reset_index(drop=True)
        self.help.excel(pv_sm_version, 'pv_sm_version')
        print('get value ',pv_sm_version['S_SAMPLINGPLANVERSIONID'].values[0])
        get_value = pv_sm_version['S_SAMPLINGPLANVERSIONID'].values[0]
        pv_frame['SAMPLINGPLANVERSIONID'] =  pv_sm_version['S_SAMPLINGPLANVERSIONID']
        pv_frame['SAMPLINGPLANVERSIONID'] = pv_frame['SAMPLINGPLANVERSIONID'].replace(np.nan, get_value)
        print('data to sp ' ,pv_sm_version['SamplingPlanID'].reset_index(drop=True).reset_index(drop=True))
        # pv_frame['SAMPLINGPLANVERSIONID'] = samplingplan_table['S_SAMPLINGPLANVERSIONID'].reset_index(drop=True)
        print('sp version in product', pv_frame['SAMPLINGPLANVERSIONID'])
        # Trim spaces from dataframe
        pv_frame = help.cleanup_dataframe(pv_frame)

        # # Take highest version ID from LV system and assign if incoming products exists else productversionid=1 as default
        # create sql string required to filter in where clause data from database
        product_id_frame = pv_frame['PRODUCTID']
        product_id_sql_string = self.help.generate_unique_sql_string(product_id_frame, sep=',', are_strings=True)
        print('product_id_sql_string', product_id_sql_string)
        # product_id_order_sql_string = self.help.generate_unique_order_sql_string(product_id_frame)
        # print("product_id_order_sql_string" ,product_id_order_sql_string)
        # Max version query
        # sql_prodId = '''select VERSIONSTATUS , S_PRODUCTID as PRODUCTID, max(S_PRODUCTVERSIONID) as PRODUCTVERSIONID  from s_product
        # where s_productid in ({})
        # group by s_PRODUCTID ,VERSIONSTATUS order by PRODUCTVERSIONID desc
        # FETCH FIRST 1 ROWS ONLY'''.format(product_id_sql_string)

        # sql_prodId = '''SELECT PRODUCTID,PRODUCTVERSIONID,VERSIONSTATUS FROM (SELECT ROW_NUMBER() OVER (PARTITION BY S_PRODUCTID ORDER BY S_PRODUCTID,S_PRODUCTVERSIONID DESC) AS R,
        #     S_PRODUCTID as PRODUCTID, max(S_PRODUCTVERSIONID) as PRODUCTVERSIONID ,VERSIONSTATUS
        # FROM s_product  T where s_productid in ({})  group by S_PRODUCTID ,VERSIONSTATUS ,S_PRODUCTVERSIONID  order by PRODUCTVERSIONID desc
        # )  WHERE R = 1 order by decode(PRODUCTID , {})'''.format(product_id_sql_string , product_id_order_sql_string)

        sql_prodId = '''SELECT PRODUCTID,PRODUCTVERSIONID,VERSIONSTATUS FROM (SELECT ROW_NUMBER() OVER (PARTITION BY S_PRODUCTID ORDER BY S_PRODUCTID,TO_NUMBER(S_PRODUCTVERSIONID) DESC) AS R, 
                   S_PRODUCTID as PRODUCTID, max(S_PRODUCTVERSIONID) as PRODUCTVERSIONID ,VERSIONSTATUS
               FROM s_product  T where s_productid in ({})  group by S_PRODUCTID ,VERSIONSTATUS ,S_PRODUCTVERSIONID  order by PRODUCTVERSIONID desc 
               )  WHERE R = 1 '''.format(product_id_sql_string
                                         )

        # print(sql)
        prod_id_var = self.help.sql_query_utility(sql_prodId)
        # prod_id_var = pd.read_sql(sql_prodId, con=conn)
        prod_version = pd.DataFrame(columns=['PRODUCTID'])

        prod_version['PRODUCTID'] = pv_frame['PRODUCTID']
        self.help.excel(prod_version, 'prod_version')
        dfNew = pd.merge(prod_version, prod_id_var, how="left", left_on=['PRODUCTID'], right_on=['PRODUCTID'])
        # dfNew.drop(dfNew.filter(regex='_1$').columns, axis=1, inplace=True)
        dfNew1 = dfNew.replace(np.nan, '0')
        print("prod_id_var", prod_id_var)
        print("dfNew", dfNew1)
        # conn.close()
        # Assign productversionid for existing products checking in LV destination system else 1 for new products
        pv_frame_merged = pv_frame.merge(prod_id_var, how='left', on='PRODUCTID')
        pv_frame['PRODUCTVERSIONID'] = pv_frame_merged['PRODUCTVERSIONID']
        pv_frame['PRODUCTVERSIONID'] = help.get_product_version_id(dfNew1)
        # product_version = pv_frame['PRODUCTVERSIONID']
        product_version = pv_frame['PRODUCTVERSIONID'].replace(np.nan, '1')
        print("version prod", product_version)
        self.help.excel(pv_frame, 'pv_frame77.0.0')
        # Check duplicates
        sitecode = pv_frame['PRODUCTIONSITEADDRESSID'].drop_duplicates()
        sitecode = self.help.generate_unique_sql_string(sitecode, sep=',', are_strings=True)
        # productvariantversion = self.help.generate_unique_sql_string(product_version, sep=',', are_strings=True)
        sampling_plan_series = self.help.generate_unique_sql_string(pv_frame['SAMPLINGPLANID'], sep=',',
                                                                    are_strings=True)
        print('product variant version query', sampling_plan_series)
        sql_prodVarId = '''SELECT   VERSIONSTATUS, E_PRODVARIANTID,  productid,    E_SUPPLIERADDRESSID,  productionsiteaddressid,  E_PRODUCTVERSIONID,  E_SAMPLINGPLANID
                                        FROM (SELECT ROW_NUMBER() OVER (PARTITION BY T.productid ORDER BY T.productid,T.s_prodvariantid DESC) AS R,
                           T.s_prodvariantid as E_PRODVARIANTID,
                                        T.productid,
                                        T.supplieraddressid AS E_SUPPLIERADDRESSID,
                                        T.productionsiteaddressid,
                                        productversionid as E_PRODUCTVERSIONID,
                                        samplingplanid as E_SAMPLINGPLANID,
                                        P.VERSIONSTATUS as VERSIONSTATUS
                       FROM s_prodvariant T 
                       join s_product P
                       on T.productid = P.S_PRODUCTID and T.productversionid = P.s_productversionid
                       where T.productid in ({0})
                       and productionsiteaddressid in ({1})  and (
                       samplingplanid in  ({2}) or samplingplanid = 'No Samples')
                     and T.activeflag = 'Y'  group by s_prodvariantid,productid ,supplieraddressid ,productionsiteaddressid
                     ,productversionid ,samplingplanid ,VERSIONSTATUS  order by E_PRODUCTVERSIONID desc    )  WHERE R = 1 '''.format(
            product_id_sql_string, sitecode, sampling_plan_series)
        # prodvar_exist = pd.read_sql(sql_prodVarId, con=conn)
        print('sql_prodVarId', sql_prodVarId)
        prodvar_exist = self.help.sql_query_utility(sql_prodVarId)
        prodvar_exist = prodvar_exist.fillna('')
        # prodvar_exist['E_PRODUCTVERSIONID'] = pv_frame['PRODUCTVERSIONID']
        self.help.excel(prodvar_exist, 'prodvar_exist77.0.0')
        prodvar_exist = prodvar_exist[(prodvar_exist['VERSIONSTATUS'] == 'P')].reset_index(drop=True)
        self.help.excel(prodvar_exist, 'prodvar_exiswithoutt77.0.0')
        if prodvar_exist.empty:
            pv_frame = pv_frame.copy().fillna('')
            update_pv_frame = pv_frame[pv_frame['SAMPLINGPLANID'] == 'No Samples']
            # No existing product variants
        else:
            prodvar_exist['KEY'] = prodvar_exist['PRODUCTID'] + prodvar_exist['E_SUPPLIERADDRESSID']
            pv_frame['KEY'] = pv_frame['PRODUCTID'] + pv_frame['SUPPLIERADDRESSID']
            self.help.excel(pv_frame, 'pv_frame_duperge.0.0')
            prodvar_nosamp = prodvar_exist[prodvar_exist['E_SAMPLINGPLANID'] == 'No Samples']
            prodvar_dup = prodvar_exist[prodvar_exist['E_SAMPLINGPLANID'] != 'No Samples']
            # prodvar_dup = prodvar_dup[prodvar_dup['E_PRODVARIANTID'] != pv_frame['PRODUCTVERSIONID']]
            # Segregating Existing Product Variants which needs to be updated and dropping already existing Product Variants
            # if prodvar_dup['E_PRODVARIANTID'].equals(pv_frame['PRODUCTVERSIONID']):
            #     prodvar_dup = prodvar_dup['E_PRODVARIANTID'].drop_duplicates()
            self.help.excel(prodvar_dup, 'pprodvar_duperge.0.0')
            # Find where product variants already exist
            pv_dupmerge = pv_frame.merge(prodvar_dup,
                                         left_on=['KEY', 'PRODUCTIONSITEADDRESSID', 'SAMPLINGPLANID', 'PRODUCTID'],
                                         right_on=['KEY', 'PRODUCTIONSITEADDRESSID', 'E_SAMPLINGPLANID', 'PRODUCTID'],
                                         how='left').fillna('')
            pv_dupmerge = pv_dupmerge.fillna('')
            self.help.excel(pv_dupmerge, 'pv_dupmerge.0.0')
            pv_dupmerge = pv_dupmerge[pv_dupmerge['E_PRODUCTVERSIONID'] != pv_dupmerge['PRODUCTVERSIONID']]
            self.help.excel(pv_dupmerge, 'pv_dupmergeprodvar_exist77.0.0')
            pv_dupmerge = pv_dupmerge.drop(['E_PRODVARIANTID', 'E_SAMPLINGPLANID'], axis=1)
            self.help.excel(pv_dupmerge, 'pv_dupmerge45.0.0')
            # Find where product variants need to be updated
            pv_nosamp = pv_dupmerge.merge(prodvar_nosamp, on=['KEY', 'PRODUCTIONSITEADDRESSID', 'PRODUCTID'],
                                          how='left')
            pv_nosamp = pv_nosamp.fillna('')
            self.help.excel(pv_nosamp, 'pv_nosampst77.0.0')
            update_pv_frame = pv_nosamp[
                (pv_nosamp['E_PRODVARIANTID'] != '') & (pv_nosamp['E_SAMPLINGPLANID'] == 'No Samples')]
            update_pv_frame['S_PRODVARIANTID'] = update_pv_frame['E_PRODVARIANTID']
            update_pv_frame = update_pv_frame.reset_index(drop=True)
            pv_frame = pv_nosamp[(pv_nosamp['E_PRODVARIANTID'] == '')]
            self.help.excel(pv_frame, 'pv_frameexist77.0.0')
            self.help.excel(update_pv_frame, 'update_pv_frame88.0.0')
            pv_frame = pv_frame.reset_index(drop=True)
            pv_frame = pv_frame.drop(columns=['KEY', 'E_SAMPLINGPLANID', 'E_PRODVARIANTID'])

        # Identify Products that already exist
        prod_frame = prod_frame.merge(prod_id_var, how='left', left_on=['S_PRODUCTID'], right_on=['PRODUCTID'])
        prod_frame = prod_frame.fillna('')
        self.help.excel(pv_frame, 'pv_frame66.0.0')
        return pv_frame, update_pv_frame, prod_frame, product_version

    def check_auto_batch_approval(self, product_api_call_list):
        for i in product_api_call_list:
            if i["autoBatchApproval"]:
                return 'Y'
            else:
                return 'N'

    def select_type_of_work(self, product_api_call_list):
        for i in product_api_call_list:
            return i['typeOfWorks']

    def specID_check(self, product_api_call_list, new_arr, finished_product_list, help):
        id = []
        if finished_product_list != []:
            for fp in finished_product_list:
                for i in product_api_call_list:
                    if i["SamplingPlanId"] == "":
                        id.append("")
                    else:
                        print('fail hua')
                        self.help.excel(new_arr,'new_arrtest')
                        spec = new_arr.apply(
                            lambda x: help.spec_id_mods(x['S_APPLICATION'], x['S_TEST_GROUP'], x['S_GCAS'],
                                                        x['FP_SITECODE']),
                            axis=1)
                        spec = spec.drop_duplicates().reset_index(drop=True)
                        print("spec aya" ,spec)
                        id.append(spec)
        else:
            for i in product_api_call_list:
                if i["SamplingPlanId"] == "":
                    id.append("")
                else:
                    spec = new_arr.apply(
                        lambda x: help.spec_id_mods(x['S_APPLICATION'], x['S_TEST_GROUP'], x['S_GCAS'],
                                                    x['FP_SITECODE']),
                        axis=1)
                    spec = spec.drop_duplicates().reset_index(drop=True)
                    id.append(spec)
        return pd.DataFrame(id).reset_index(drop=True)
