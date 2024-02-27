import logging
import math
import os
import sys
from datetime import date
import tempfile
# from json.decoder import JSONDecodeError
import pandas as pd
import requests
import numpy as np

from azure.storage.blob import BlobServiceClient
today = date.today()
from MDAutomation_ETL.azure_logging_handler import AzureLoggingHandler
CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))

prodvariantid_list_cl = []


class API_Load:
    def __init__(self, help, site_info, key, logger):
        self.help = help
        # self.test = test
        self.site_info = site_info
        self.key = key
        self.logger = logger
        # self.verify = CURRENT_PATH + '\dev.cert'
        self.account = self.key.sa_account
        self.account_key = self.key.sa_account_key
        self.verify = self.download_blob_from_sa('certs', 'dev.cert')

        # DEBUG. DON'T USE IN PRODUCTION.
        # with open(self.verify, 'r') as cert_file:
        #     cert_contents = cert_file.read()
        #     print(cert_contents)

    def download_blob_from_sa(self, container, blob):
        """
        This function is designed to pick a blob from specified container by name and save it in a temp file.
        """
        account_url = f'https://{self.account}.blob.core.windows.net'
        blob_service_client = BlobServiceClient(account_url=account_url,
                                                credential={"account_name": self.account, "account_key": self.account_key})
        blob_client = blob_service_client.get_blob_client(container=container, blob=blob)
        print(f'Blob Client created...')
        try:
            blob_data = blob_client.download_blob().readall()
            print('Blob downloaded...')
            temp_dir = tempfile.gettempdir()  # sys temp
            temp_file_path = os.path.join(temp_dir, blob)
            with open(temp_file_path, 'wb') as temp_file:
                print(f'Writing {blob} to {temp_file_path}...')
                temp_file.write(blob_data)
                print(f'Certification from blob {blob} saved in {temp_file_path}!')
            return temp_file_path
        except Exception as e:
            print(f'Failed to load blob {blob}: ' + str(e))

    def qcmethod_load(self, workitem_table, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: creates QC Methods data from workitem data to load
        # INPUTS:
        #     workitem_table
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Siraz        May-2021    Created    UKN
        # ---------------------------------------------------------------------------
        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # S_QCMETHOD Table Load - Initializing key columns required for QCMethod api post method
        # key_qcmethod_addsdi = ['sdcid', 'keyid1', 'keyid2', 'qcmethoddesc', 'methodsdcid', 'templateflag', 'createlesrule', 'createworksheetrule', 'methodquerybasedonid']
        key_qcmethod_addsdi = ['sdcid', 'keyid1', 'keyid2', 'qcmethoddesc', 'methodsdcid', 'templateflag',
                               'createlesrule', 'createworksheetrule', 'paramlistid', 'variantid', 'checkinsdiflag']
        key_qcmethod_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'workitemid']

        df_tmp_wi = workitem_table.drop_duplicates(['WORKITEMID'])[
            ['WORKITEMID', 'WORKITEMDESC', 'WORKITEMVERSIONID', 'QCB_PARAMLISTID', 'QCB_VARIANTID']]
        workitem_list = df_tmp_wi.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'QCMethod_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log', blob_name='QCMethod_main.log'
        )
        logger.addHandler(handler)
        try:
            # QCMETHOD AddSDI load
            # handler = logging.FileHandler(key.log_path + 'AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.qcmethod_addSDI_api_call(workitem_list, key_qcmethod_addsdi)
            # qcMethod_addSDI_frame = pd.DataFrame(nested_dict_addsdi)
            # help.excel(qcMethod_addSDI_frame, 'qcMethod_addSDI_frame')
            conn = requests.get(key.ref_cred.url + '/' + 'connections', headers={'Authorization': key.Token_id},
                                verify=self.verify)
            connID = conn.json()['connections']['connectionid']
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = nested_dict_addsdi[i]
                    qcmethod_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                         headers={'Authorization': 'Token {}'.format(connID)},
                                                         verify=self.verify)
                except:
                    e = sys.exc_info()[0]
                    print('QCMETHOD AddSDI API error', qcmethod_addSDI_post)
                    logger.error("Error Found", exc_info=True)

            # S_QCMETHOD_WORKITEM Table AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + "AddSDIDetail.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.qcmethod_addSDIDetail_api_call(workitem_list, key_qcmethod_addsdiDetail)
            # qcMethod_addSDIDetail_frame = pd.DataFrame(nested_dict_addsdiDetail)
            # help.excel(qcMethod_addSDIDetail_frame, 'qcMethod_addSDIDetail_frame')
            print('QCMETHOD AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {"actionblock": [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    qcmethod_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                               json=dict_addsdiDetail,
                                                               headers={'Authorization': key.Token_id},
                                                               verify=self.verify)
                    res = qcmethod_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('AddSDIDetail API error', qcmethod_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                qcmethod_addSDI_post.close()
            logger.removeHandler(handler)
        except:
            e = sys.exc_info()
            print('QCMethod error: ', str(e))
            logger.error("QCMethod main error: ", exc_info=True)

    def cr_creation(self, assign_tag, site_code, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Create New Change request ID
        # INPUTS:
        #   assign_tag and site_code
        # OUTPUTS:
        #     Insert into LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Siraz        Sep-2021    Created    UKN
        # ---------------------------------------------------------------------------
        # Initializing key columns required for API post method
        key_changeRequest_AddSDI = ['sdcid', 'longdescription', 'changerequeststatus', 'assigneddepartmentid',
                                    'securitydepartment']
        # Change request ID Creation
        # handler = logging.FileHandler(key.log_path + 'CMT_ChangeRequest.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log', blob_name='CMT_ChangeRequest.log'
        )
        logger.addHandler(handler)
        # creates required dictionary to post Change request API
        value_ChangeRequest_AddSDI = list(
            "LV_ChangeRequest,{0},Accepted,{1},{1}".format(assign_tag, site_code).split(','))
        dict_changeRequest_addSDI = dict(zip(key_changeRequest_AddSDI, value_ChangeRequest_AddSDI))
        # conn = requests.get(key.ref_cred.url + '/' + 'connections', headers={'Authorization': key.Token_id},
        #                     verify=self.verify)
        # print(conn.json())
        # connID = conn.json()['connections']['connectionid']
        try:
            changeRequest_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'AddSDI',
                                               json=dict_changeRequest_addSDI,
                                               headers={'Authorization': key.Token_id}, verify=self.verify)
            changeRequestID = changeRequest_post.json()['output']['newkeyid1']
            return changeRequestID
        except:
            e = sys.exc_info()[0]
            print('CMT Change Request error', changeRequest_post)
            logger.error("Error Found", exc_info=True)
        changeRequest_post.close()

    def cmt_load(self, samplingplan_table, spec_table, workitem_table, paramlist_table, prod_frame, pv_frame,
                 update_pv_frame,
                 site_code_str,
                 assign_tag, changeRequestID, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Insert entries in change request and change log tables
        # INPUTS:
        #   category_table, workitem_table, paramlist_table, prod_frame, spec_table, samplingplan_table
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Siraz        May-2021    Created    UKN
        # ---------------------------------------------------------------------------
        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for CMT API post method
        key_changeRequest_AddSDI = ['sdcid', 'longdescription', 'changerequeststatus', 'assigneddepartmentid']
        key_changeLog_checkOutSDI = ['sdcid', 'keyid1', 'keyid2', 'keyid3', 'changerequestid', 'departmentid']

        # creating list of data points required for CMT change log table
        # df_cat_tmp = category_table[category_table.SDCID!='LV_ProdVariant'].drop_duplicates(['SDCID'])[['CATEGORYID','SDCID']]
        # unique_categoryID = df_cat_tmp.values.tolist()
        df_param_tmp = paramlist_table.drop_duplicates(['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID'])[
            ['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID']]
        unique_paramlist = df_param_tmp.values.tolist()
        df_workitem_tmp = workitem_table.drop_duplicates(['WORKITEMID', 'WORKITEMVERSIONID'])[
            ['WORKITEMID', 'WORKITEMVERSIONID']]
        unique_testMethodID = df_workitem_tmp.values.tolist()

        # prod_frame['PRODUCTVERSIONID'] = prod_frame['PRODUCTVERSIONID'].replace(np.nan, '1')
        # prod_frame['PRODUCTVERSIONID'] = prod_frame['PRODUCTVERSIONID'].replace('', '1')
        df_prod_tmp = prod_frame.drop_duplicates(['S_PRODUCTID', 'S_PRODUCTVERSIONID'])[
            ['S_PRODUCTID', 'S_PRODUCTVERSIONID']]

        unique_productID = df_prod_tmp.values.tolist()
        df_sp_tmp = samplingplan_table.drop_duplicates(['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID'])[
            ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID']]
        unique_samplingID = df_sp_tmp.values.tolist()
        df_spec_tmp = spec_table.drop_duplicates(['SPECID', 'SPECVERSIONID'])[['SPECID', 'SPECVERSIONID']]
        unique_specID = df_spec_tmp.values.tolist()
        df_tmp_pv_update = update_pv_frame.drop_duplicates(['S_PRODVARIANTID', 'SAMPLINGPLANID'])[
            ['S_PRODVARIANTID', 'SAMPLINGPLANID']]
        unique_update_prodVariantID = df_tmp_pv_update.values.tolist()
        df_tmp_pv = pv_frame.drop_duplicates(
            ['S_PRODVARIANTID', 'PRODUCTID', 'SAMPLINGPLANID', 'SUPPLIERADDRESSID', 'MANUFACTURERADDRESSID'])[
            ['S_PRODVARIANTID', 'PRODUCTID', 'SAMPLINGPLANID', 'SUPPLIERADDRESSID', 'MANUFACTURERADDRESSID']]
        unique_prodVariantID = df_tmp_pv.values.tolist()
        test_df_tmp_pv_update = pv_frame.drop_duplicates(['S_PRODVARIANTID', 'SAMPLINGPLANID'])[
            ['S_PRODVARIANTID', 'SAMPLINGPLANID']]
        test_unique_update_prodVariantID = test_df_tmp_pv_update.values.tolist()
        # handler = logging.FileHandler(key.log_path + 'CMT_Main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log', blob_name='CMT_Main.log'
        )
        logger.addHandler(handler)
        try:
            # handler = logging.FileHandler(key.log_path + 'pv_update_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log', blob_name='pv_update_changeLog.log'
            )
            logger.addHandler(handler)
            print("site_code_str", site_code_str)
            dict_pv_update_changeLog = help.changeLog_AddCheckOutSDI_main(prodvariantid_list_cl,
                                                                          key_changeLog_checkOutSDI,
                                                                          'LV_ProdVariant', site_code_str, assign_tag,
                                                                          changeRequestID, cat_allow=False,
                                                                          param_allow=False)
            # print("list before clear", prodvariantid_list_cl)
            # prodvariantid_list_cl.clear()
            # print("cleared list" , prodvariantid_list_cl)
            # cmt_pv_update_frame = pd.DataFrame(dict_pv_update_changeLog)
            # help.excel(cmt_pv_update_frame, 'cmt_pv_update_frame')
            print('Product variant ChangeLog of Length: ', len(dict_pv_update_changeLog))
            for i in range(len(dict_pv_update_changeLog)):
                print("CMT product variant", dict_pv_update_changeLog)
                try:
                    pv_update_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                             json=dict_pv_update_changeLog[i],
                                                             headers={'Authorization': key.Token_id},
                                                             verify=self.verify)
                    pv_update_result = pv_update_changeLog_post.json()
                    print("cmt product V json :", pv_update_result)
                except:
                    e = sys.exc_info()[0]
                    print('Product variant Change Log error', pv_update_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                pv_update_changeLog_post.close()

            # Changelog Product load
            # handler = logging.FileHandler(key.log_path + 'Product_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log', blob_name='Product_changeLog.log'
            )
            logger.addHandler(handler)
            dict_product_changeLog = help.changeLog_AddCheckOutSDI_main(unique_productID, key_changeLog_checkOutSDI,
                                                                        'Product', site_code_str, assign_tag,
                                                                        changeRequestID, cat_allow=False,
                                                                        param_allow=False)
            # cmt_prod_frame = pd.DataFrame(dict_product_changeLog)
            # help.excel(cmt_prod_frame, 'cmt_prod_frame')
            print('Product ChangeLog of Length: ', len(dict_product_changeLog))
            for i in range(len(dict_product_changeLog)):
                try:
                    product_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                           json=dict_product_changeLog[i],
                                                           headers={'Authorization': key.Token_id},
                                                           verify=self.verify)
                    prod_res = product_changeLog_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('Product Change Log error', product_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                product_changeLog_post.close()

            # Changelog Sampling Plan load
            # handler = logging.FileHandler(key.log_path + 'sp_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log', blob_name='sp_changeLog.log'
            )
            logger.addHandler(handler)
            dict_sp_changeLog = help.changeLog_AddCheckOutSDI_main(unique_samplingID, key_changeLog_checkOutSDI,
                                                                   'LV_SamplingPlan', site_code_str, assign_tag,
                                                                   changeRequestID, cat_allow=False, param_allow=False)
            # cmt_sp_frame = pd.DataFrame(dict_sp_changeLog)
            # help.excel(cmt_sp_frame, 'cmt_sp_frame')
            print('SamplingPlan ChangeLog of Length: ', len(dict_sp_changeLog))
            for i in range(len(dict_sp_changeLog)):
                try:
                    sp_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                      json=dict_sp_changeLog[i],
                                                      headers={'Authorization': key.Token_id},
                                                      verify=self.verify)
                    sp_result = sp_changeLog_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SamplingPlan Change Log error', sp_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                sp_changeLog_post.close()

            # Changelog Spec load
            # handler = logging.FileHandler(key.log_path + 'Spec_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log', blob_name='Spec_changeLog.log'
            )
            logger.addHandler(handler)
            dict_spec_changeLog = help.changeLog_AddCheckOutSDI_main(unique_specID, key_changeLog_checkOutSDI,
                                                                     'SpecSDC', site_code_str, assign_tag,
                                                                     changeRequestID, cat_allow=False,
                                                                     param_allow=False)
            # cmt_spec_frame = pd.DataFrame(dict_spec_changeLog)
            # help.excel(cmt_spec_frame, 'cmt_spec_frame')
            print('Spec ChangeLog of Length: ', len(dict_spec_changeLog))
            for i in range(len(dict_spec_changeLog)):
                try:
                    spec_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                        json=dict_spec_changeLog[i],
                                                        headers={'Authorization': key.Token_id},
                                                        verify=self.verify)
                    spec_res = spec_changeLog_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('Spec Change Log error', spec_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                spec_changeLog_post.close()

            # Changelog QCMethod load
            # handler = logging.FileHandler(key.log_path + 'qcMethod_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log', blob_name='qcMethod_changeLog.log'
            )
            logger.addHandler(handler)
            dict_qcMethod_changeLog = help.changeLog_AddCheckOutSDI_main(unique_testMethodID, key_changeLog_checkOutSDI,
                                                                         'QCMethod', site_code_str, assign_tag,
                                                                         changeRequestID, cat_allow=False,
                                                                         param_allow=False)
            # cmt_qcMethod_frame = pd.DataFrame(dict_qcMethod_changeLog)
            # help.excel(cmt_qcMethod_frame, 'cmt_qcMethod_frame')
            print('QCMethod ChangeLog of Length: ', len(dict_qcMethod_changeLog))
            for i in range(len(dict_qcMethod_changeLog)):
                try:
                    qcMethod_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                            json=dict_qcMethod_changeLog[i],
                                                            headers={'Authorization': key.Token_id},
                                                            verify=self.verify)
                    qcmethod_result = qcMethod_changeLog_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('QCMethod Change Log error', qcMethod_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                qcMethod_changeLog_post.close()

            # Changelog WorkItem load
            # handler = logging.FileHandler(key.log_path + 'workItem_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log', blob_name='workItem_changeLog.log'
            )
            logger.addHandler(handler)
            dict_workItem_changeLog = help.changeLog_AddCheckOutSDI_main(unique_testMethodID, key_changeLog_checkOutSDI,
                                                                         'WorkItem', site_code_str, assign_tag,
                                                                         changeRequestID, cat_allow=False,
                                                                         param_allow=False)
            # cmt_workItem_frame = pd.DataFrame(dict_workItem_changeLog)
            # help.excel(cmt_workItem_frame, 'cmt_workItem_frame')
            print('WorkItem ChangeLog of Length: ', len(dict_workItem_changeLog))
            for i in range(len(dict_workItem_changeLog)):
                try:
                    workItem_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                            json=dict_workItem_changeLog[i],
                                                            headers={'Authorization': key.Token_id},
                                                            verify=self.verify)
                    wi_res = workItem_changeLog_post.json()
                    print(wi_res)
                except:
                    e = sys.exc_info()[0]
                    print('WorkItem Change Log error', workItem_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                workItem_changeLog_post.close()

            # Changelog ParamList load
            # handler = logging.FileHandler(key.log_path + 'ParamList_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log', blob_name='ParamList_changeLog.log'
            )
            logger.addHandler(handler)
            dict_paramList_changeLog = help.changeLog_AddCheckOutSDI_main(unique_paramlist, key_changeLog_checkOutSDI,
                                                                          'ParamList', site_code_str, assign_tag,
                                                                          changeRequestID, cat_allow=False,
                                                                          param_allow=True)
            # cmt_paramList_frame = pd.DataFrame(dict_paramList_changeLog)
            # help.excel(cmt_paramList_frame, 'cmt_paramList_frame')
            print('ParamList ChangeLog of Length: ', len(dict_paramList_changeLog))
            for i in range(len(dict_paramList_changeLog)):
                try:
                    paramList_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                             json=dict_paramList_changeLog[i],
                                                             headers={'Authorization': key.Token_id},
                                                             verify=self.verify)
                    param_res = paramList_changeLog_post.json()
                    print(param_res)
                except:
                    e = sys.exc_info()[0]
                    print('ParamListID Change Log error', paramList_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                paramList_changeLog_post.close()
        except:
            e = sys.exc_info()
            print('CMT error: ', str(e))
            logger.error("CMT main error: ", exc_info=True)

    def samplingplan_load(self, samplingplan_table, processstage_table, spdetail_table, spitem_table,
                          spdetailitem_table, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Loads Sampling Plan Tables with API Calls
        # INPUTS:
        #     samplingplan_table, processstage_table, spitem_table, spdetail_table, spdetailitem_table
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Ashley       May-2021    Release 5 upgrades  UKN
        # ---------------------------------------------------------------------------

        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for api post method
        key_samplingplan_addsdi = ['sdcid', 'keyid1', 'keyid2', 'samplingplandesc', 'templateflag',
                                   'securitydepartment', 'securityuser', 'checkinsdiflag']
        key_processstage_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 's_processstageid', 'repeatcount',
                                         'templatesdcid', 'templatekeyid1', 'label', 'usersequence']
        key_spdetail_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 's_samplingplandetailno', 'levelid',
                                     'sourcelabel', 'templatekeyid1', 'templatesdcid', 'countrule', 'countruletype',
                                     'processstageid', 'usersequence']
        key_spitem_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 's_samplingplanitemno', 'usersequence',
                                   'itemsdcid', 'itemkeyid1', 'itemkeyid2']
        key_spdetailitem_addsdiDetail = ['sdcid', 'linkid', 'detaillinkid', 'keyid1', 'keyid2',
                                         's_samplingplandetailno', 's_samplingplanitemno']

        df_tmp_sp = samplingplan_table.drop_duplicates(['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID'])[
            ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'SAMPLINGPLANDESC', 'TEMPLATEFLAG', 'SECURITYDEPARTMENT',
             'SECURITYUSER']]
        samplingplan_list = df_tmp_sp.values.tolist()
        df_tmp_ps = \
            processstage_table.drop_duplicates(['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_PROCESSSTAGEID'])[
                ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_PROCESSSTAGEID', 'REPEATCOUNT', 'TEMPLATESDCID',
                 'TEMPLATEKEYID1', 'LABEL', 'USERSEQUENCE']]
        processstage_list = df_tmp_ps.values.tolist()
        df_tmp_spd = spdetail_table.drop_duplicates(
            ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_SAMPLINGPLANDETAILNO', 'PROCESSSTAGEID'])[
            ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_SAMPLINGPLANDETAILNO', 'LEVELID', 'SOURCELABEL',
             'TEMPLATEKEYID1', 'TEMPLATESDCID', 'COUNTRULE', 'COUNTRULETYPE', 'PROCESSSTAGEID', 'USERSEQUENCE']]
        spdetail_list = df_tmp_spd.values.tolist()
        df_tmp_spi = \
            spitem_table.drop_duplicates(['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_SAMPLINGPLANITEMNO'])[
                ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_SAMPLINGPLANITEMNO', 'USERSEQUENCE', 'ITEMSDCID',
                 'ITEMKEYID1', 'ITEMKEYID2']]
        spitem_list = df_tmp_spi.values.tolist()
        df_tmp_spdi = spdetailitem_table.drop_duplicates(
            ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_SAMPLINGPLANDETAILNO', 'S_SAMPLINGPLANITEMNO'])[
            ['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_SAMPLINGPLANDETAILNO', 'S_SAMPLINGPLANITEMNO']]
        spdetailitem_list = df_tmp_spdi.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'SamplingPlan_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='SamplingPlan_main.log'
        )
        logger.addHandler(handler)
        try:
            # SAMPLINGPLAN TABLE AddSDI load
            # handler = logging.FileHandler(key.log_path + 'SAMPLINGPLAN_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='SAMPLINGPLAN_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            dict_sp_addsdi = help.samplingplan_addSDI_api_call(samplingplan_list, key_samplingplan_addsdi)
            # samplingPlan_api_frame = pd.DataFrame(dict_sp_addsdi)
            # help.excel(samplingPlan_api_frame, 'samplingPlan_api_frame')
            print('AddSDI of length: ', len(dict_sp_addsdi))
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(dict_sp_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = dict_sp_addsdi[i]
                    # print('dict_addsdi', dict_addsdi)
                    samplingplan_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                             headers={'Authorization': key.Token_id},
                                                             verify=self.verify)
                    sp_results = samplingplan_addSDI_post.json()
                except ValueError as e:
                    # e = sys.exc_info()[0]
                    print('SAMPLINGPLAN AddSDI API error', samplingplan_addSDI_post)
                    print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i), 'AddSDI'))
                    logger.error("Error Found", exc_info=True)
                samplingplan_addSDI_post.close()

            # S_PROCESSSTAGE - AddSDIDetail load
            # logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + "PROCESSSTAGE_AddSDIDetail.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='PROCESSSTAGE_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            dict_processStage_addsdi = help.processstage_addSDIDetail_api_call(processstage_list,
                                                                               key_processstage_addsdiDetail)
            # sp_processStage_api_frame = pd.DataFrame(dict_processStage_addsdi)
            # help.excel(sp_processStage_api_frame, 'sp_processStage_api_frame')
            print('ProcessStage AddSDIDetail of length: ', len(dict_processStage_addsdi))
            print('dict_processStage_addsdi process' ,dict_processStage_addsdi)
            dict_addsdiDetail = {"actionblock": [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(dict_processStage_addsdi)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = dict_processStage_addsdi[i]
                    processstage_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                   json=dict_addsdiDetail,
                                                                   headers={'Authorization': key.Token_id},
                                                                   verify=self.verify)
                    spPS_results = processstage_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('PROCESSSTAGE AddSDIDetail API error', processstage_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                processstage_addSDIDetail_post.close()

            # S_SPDETAIL AddSDIDetail load
            # logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + "SPDETAIL_AddSDIDetail.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='SPDETAIL_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            dict_spDetail_addsdi = help.spdetail_addSDIDetail_api_call(spdetail_list, key_spdetail_addsdiDetail)
            # spDetail_api_frame = pd.DataFrame(dict_spDetail_addsdi)
            # help.excel(spDetail_api_frame, 'spDetail_api_frame')
            print('SPDETAIL AddSDIDetail of length: ', len(dict_spDetail_addsdi))
            dict_addsdiDetail = {"actionblock": [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(dict_spDetail_addsdi)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = dict_spDetail_addsdi[i]
                    spdetail_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                               json=dict_addsdiDetail,
                                                               headers={'Authorization': key.Token_id},
                                                               verify=self.verify)
                    spDetail_res = spdetail_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SPDETAIL AddSDIDetail API error', spdetail_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                spdetail_addSDIDetail_post.close()

            # S_SPITEM - AddSDIDetail load
            # logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + "SPITEM_AddSDIDetail.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='SPITEM_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            dict_spItem_addsdi = help.spitem_addSDIDetail_api_call(spitem_list, key_spitem_addsdiDetail)
            # spItem_api_frame = pd.DataFrame(dict_spItem_addsdi)
            # help.excel(spItem_api_frame, 'spItem_api_frame')
            print('SPITEM AddSDIDetail of length: ', len(dict_spItem_addsdi))
            dict_addsdiDetail = {"actionblock": [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(dict_spItem_addsdi)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = dict_spItem_addsdi[i]
                    spitem_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                             json=dict_addsdiDetail,
                                                             headers={'Authorization': key.Token_id},
                                                             verify=self.verify)
                    spItem_res = spitem_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SPITEM AddSDIDetail API error', spitem_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                spitem_addSDIDetail_post.close()

            # S_SPDETAILITEM - AddSDIDetail load
            # logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + "SPDETAILITEM_AddSDIDetail.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='SPDETAILITEM_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            dict_spDetailItem_addsdi = help.spdetailitem_addSDIDetail_api_call(spdetailitem_list,
                                                                               key_spdetailitem_addsdiDetail)
            # spDetailItem_api_frame = pd.DataFrame(dict_spDetailItem_addsdi)
            # help.excel(spDetailItem_api_frame, 'spDetailItem_api_frame')
            print('SPDETAILITEM AddSDIDetail of length: ', len(dict_spDetailItem_addsdi))
            dict_addsdiDetail = {"actionblock": [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(dict_spDetailItem_addsdi)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = dict_spDetailItem_addsdi[i]
                    spdetailitem_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                   json=dict_addsdiDetail,
                                                                   headers={'Authorization': key.Token_id},
                                                                   verify=self.verify)
                    spdetail_res = spdetailitem_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SPDETAILITEM AddSDIDetail API error', spdetailitem_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                spdetailitem_addSDIDetail_post.close()
        except:
            e = sys.exc_info()
            print('SamplingPlan error: ', str(e))
            logger.error("SamplingPlan main error: ", exc_info=True)

    def prodvariant_load(self, pv_frame, update_pv_frame, categoryid, help, key, logger, changeRequestID=None):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: creates Product Variant data using API calls
        # INPUTS:
        #     pv_frame
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Ashley       May-2021    Created    UKN
        # ---------------------------------------------------------------------------
        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        key_prodvariant_addsdi = ['sdcid', 'keyid1', 'prodvariantdesc', 'prodvarianttype', 'prodvariantruleid',
                                  'samplingplanid', 'samplingplanversionid', 'currentstateid', 'productid',
                                  'manufactureraddressid', 'manufactureraddresstype', 'supplieraddressid',
                                  'supplieraddresstype', 'usersequence', 'productionsiteaddressid',
                                  'productionsiteaddresstype', 'u_revisionnumber', 'u_processnum', 'u_autoreleaseflag',
                                  'u_typeofwork', 'u_unitsid',
                                  'productversionid']
        key_prodvariant_addcategoryitem = ['sdcid', 'keyid1', 'categoryid', 'propsmatch']
        key_prodvariant_editsdi = ['sdcid', 'keyid1', 'samplingplanid', 'u_typeofwork', 'u_autoreleaseflag',
                                   'productversionid']
        key_productvariant_addsdispec = ['sdcid', 'keyid1', 'specid', 'savespecversionascurrent', 'specversionid',
                                         'applyflag']

        df_tmp_pv = pv_frame.drop_duplicates(
            ['S_PRODVARIANTID', 'PRODUCTID', 'SAMPLINGPLANID', 'SUPPLIERADDRESSID', 'MANUFACTURERADDRESSID'])[
            ['S_PRODVARIANTID', 'PRODVARIANTDESC', 'SPECID', 'PRODVARIANTTYPE', 'PRODVARIANTRULEID', 'SAMPLINGPLANID',
             'SAMPLINGPLANVERSIONID', 'CURRENTSTATEID', 'PRODUCTID', 'MANUFACTURERADDRESSID', 'MANUFACTURERADDRESSTYPE',
             'SUPPLIERADDRESSID', 'SUPPLIERADDRESSTYPE', 'USERSEQUENCE', 'PRODUCTIONSITEADDRESSID',
             'PRODUCTIONSITEADDRESSTYPE', 'U_REVISIONNUMBER', 'U_PROCESSNUM', 'U_AUTORELEASEFLAG', 'U_TYPEOFWORK',
             'U_UNITSID', 'PRODUCTVERSIONID']]
        prodvariant_list = df_tmp_pv.values.tolist()
        df_tmp_pv_update = update_pv_frame.drop_duplicates(['S_PRODVARIANTID'])[
            ['S_PRODVARIANTID', 'SAMPLINGPLANID', 'SPECID', 'U_TYPEOFWORK', 'U_AUTORELEASEFLAG', 'PRODUCTVERSIONID']]
        update_prodvariant_list = df_tmp_pv_update.values.tolist()

        global prodvariantid_list_cl
        prodvariantid_list = []
        # handler = logging.FileHandler(key.log_path + 'ProdVariant_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='ProdVariant_main.log'
        )
        logger.addHandler(handler)
        try:
            # AddSDI load
            # handler = logging.FileHandler(key.log_path + 'PV_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='PV_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.prodvariant_addSDI_api_call(prodvariant_list, key_prodvariant_addsdi)
            # pv_api_frame = pd.DataFrame(nested_dict_addsdi)
            # help.excel(pv_api_frame, 'pv_api_frame')

            for i in range(len(nested_dict_addsdi)):
                print('data send to nexus for product variant', nested_dict_addsdi[i])
                try:
                    prodvariant_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'AddSDI',
                                                            json=nested_dict_addsdi[i],
                                                            headers={'Authorization': key.Token_id},
                                                            verify=self.verify)
                    productvariantid = prodvariant_addSDI_post.json()['output']['newkeyid1']
                    print('productvariantid', productvariantid)
                    prodvariantid_list.append(productvariantid)
                    # Get change log id for newly created Product Variant.
                    prodvariant_changelog_df = self.help.get_change_log(linkkeyid1=productvariantid, linkkeyid2=False)
                    prodvariant_changelogid = prodvariant_changelog_df.iloc[0]['changelogid']
                    # Add info to Product Variant Change Log
                    # Check in Change Log for the Product Variant
                    self.help.checkin_changelog(prodvariant_changelogid, {'Authorization': key.Token_id}, self.verify)
                    prodvariantid_list_cl.append([productvariantid, nested_dict_addsdi[i]['samplingplanid']])
                except:
                    e = sys.exc_info()[0]
                    print('Product Variant AddSDI API error', prodvariant_addSDI_post)
                    logger.error("Error Found", exc_info=True)
                prodvariant_addSDI_post.close()

            # EditSDI load
            # handler = logging.FileHandler(key.log_path + 'PV_EditSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='PV_EditSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_editsdi = help.prodvariant_editSDI_api_call(update_prodvariant_list, key_prodvariant_editsdi)
            pv_edit_api_frame = pd.DataFrame(nested_dict_editsdi)
            print('nested_dict_editsdi for update pv', nested_dict_editsdi)
            for i in range(len(nested_dict_editsdi)):
                try:
                    prodvariant_editSDI_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'EditSDI',
                                                             json=nested_dict_editsdi[i],
                                                             headers={'Authorization': key.Token_id},
                                                             verify=self.verify)
                except:
                    e = sys.exc_info()[0]
                    print('Product Variant EditSDI API error', prodvariant_editSDI_post)
                    logger.error("Error Found", exc_info=True)
                prodvariant_editSDI_post.close()

            # AddCategoryItem load
            # handler = logging.FileHandler(key.log_path + 'PV_AddCategoryItem.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='PV_AddCategoryItem.log'
            )
            logger.addHandler(handler)
            # adding edited product variant IDsfor category tagging
            for i in update_pv_frame.index:
                prodvariantid_list.append(update_pv_frame['S_PRODVARIANTID'][i])
                prodvariantid_list_cl.append(
                    [update_pv_frame['S_PRODVARIANTID'][i], update_pv_frame['SAMPLINGPLANID'][i]])
            # creates required dictionary to post through API
            nested_dict_addcategoryitem = help.prodvariant_addCategoryItem_api_call(categoryid, prodvariantid_list,
                                                                                    key_prodvariant_addcategoryitem)
            # pv_cat_api_frame = pd.DataFrame(nested_dict_addcategoryitem)
            # help.excel(pv_cat_api_frame, 'pv_cat_api_frame')
            dict_addcategoryitem = {'actionblock': [
                {"action": {
                    "id": "AddCategoryItem",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addcategoryitem)):
                try:
                    dict_addcategoryitem['actionblock'][0]['action']['name'] = 'action{}'.format(
                        help.my_random_string(3))
                    dict_addcategoryitem['actionblock'][0]['action']['property'] = nested_dict_addcategoryitem[i]
                    prodvariant_addCategoryItem_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                     json=dict_addcategoryitem,
                                                                     headers={'Authorization': key.Token_id},
                                                                     verify=self.verify)
                    pv_cat_res = prodvariant_addCategoryItem_post.json()

                except:
                    e = sys.exc_info()[0]
                    print('Product Variant AddCategoryItem API error', prodvariant_addCategoryItem_post)
                    logger.error("Error Found", exc_info=True)
                prodvariant_addCategoryItem_post.close()
            # Add additional spec
            # handler = logging.FileHandler(key.log_path + 'PV_AdditionalSpec.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='PV_AdditionalSpec.log'
            )
            logger.addHandler(handler)
            prodvariant_addspec_list = prodvariant_list + update_prodvariant_list

            nested_dict_addsdispec = help.prodvariant_addSDISpec_api_call(prodvariantid_list, prodvariant_addspec_list,
                                                                          key_productvariant_addsdispec)
            # pv_api_frame = pd.DataFrame(nested_dict_addsdispec)
            # help.excel(pv_api_frame, 'pv_api_spec_frame')
            print('ProdVariant AddSDI Spec of length: ', len(nested_dict_addsdispec))
            for i in range(len(nested_dict_addsdispec)):
                try:
                    prodvariant_addSDISpec_post = requests.post(
                        key.ref_cred.url + '/' + 'actions' + '/' + 'AddSDISpec',
                        json=nested_dict_addsdispec[i],
                        headers={'Authorization': key.Token_id},
                        verify=self.verify)
                except:
                    e = sys.exc_info()[0]
                    print('Product Variant AddSDI Spec API error', prodvariant_addSDISpec_post)
                    logger.error("Error Found", exc_info=True)
                prodvariant_addSDISpec_post.close()
        except:
            e = sys.exc_info()
            print('ProdVariant error: ', str(e))
            logger.error("ProdVariant main error: ", exc_info=True)

    # Param List API
    def paramlist_load(self, paramlist_table, param_table, paramlistitem_table, param_limits_table, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Loads Param List Tables with API Calls
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Ashley       May-2021    Release 5 upgrades  UKN
        # ---------------------------------------------------------------------------
        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for api post method
        key_param_addsdi = ['sdcid', 'keyid1', 'paramdesc']
        key_paramlist_addsdi = ['sdcid', 'keyid1', 'keyid2', 'keyid3', 'limitruleid', 'limitruleversionid',
                                'approvaltypeid', 'paramlistdesc', 'modifiableflag', 's_paramlisttype',
                                's_trainingreqflag', 's_overrideallowedflag', 's_instrumenttype', 's_cancellableflag',
                                's_instrumentmodel', 'createworksheetrule', 's_defaultusagetime', 'inc_incubationflag',
                                'testingdepartmentid', 'workareadepartmentid', 'autoassignanalystid', 'autoassignrule',
                                'testinglabtype', 'notes', 'maxactivitysize', 'checkinsdiflag']
        key_paramlistitem_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'paramid', 'paramtype',
                                          'numreplicates', 'mandatoryflag', 'displayunits', 'datatypes', 'defaultvalue',
                                          'displayformat', 'operatorrule', 'transformrule', 'entrysdcid',
                                          'entryreftypeid', 'calcrule', 'measurementactionid', 'usersequence',
                                          'transformdeferflag', 'instrumentfieldid', 'calcruleeditableflag',
                                          'uncertaintyfunction', 'uncertaintydisplayformat', 'uncertaintymanagedflag',
                                          'uncertaintyasymmetricflag', 'uncertaintyfunctionupper',
                                          'uncertaintydisplayformatupper', 'displayunderparamname',
                                          'displayunderparamtype', 'mappingparamid', 'mappingparamtype', 'reportflag',
                                          'qctransferflag', 'editorstyleid', 'u_adhocspec', 'separator']
        key_paramlimits_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'paramid', 'paramtype',
                                        'limittypeid', 'limitfailedactionid', 'managedflag', 'operator', 'unitsid',
                                        'usersequence', 'value1', 'value2']

        df_tmp_p = param_table.drop_duplicates(['PARAMID'])[['PARAMID', 'PARAMDESC']]
        param_list = df_tmp_p.values.tolist()
        df_tmp_pl = paramlist_table.drop_duplicates(['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID'])[
            ['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'LIMITRULEID', 'LIMITRULEVERSIONID', 'APPROVALTYPEID',
             'PARAMLISTDESC', 'MODIFIABLEFLAG', 'S_PARAMLISTTYPE', 'S_TRAININGREQFLAG', 'S_OVERRIDEALLOWEDFLAG',
             'S_INSTRUMENTTYPE', 'S_CANCELLABLEFLAG', 'S_INSTRUMENTMODEL', 'CREATEWORKSHEETRULE', 'S_DEFAULTUSAGETIME',
             'INC_INCUBATIONFLAG', 'TESTINGDEPARTMENTID', 'WORKAREADEPARTMENTID', 'AUTOASSIGNANALYSTID',
             'AUTOASSIGNRULE', 'TESTINGLABTYPE', 'NOTES', 'MAXACTIVITYSIZE']]
        paramlist_list = df_tmp_pl.values.tolist()
        df_tmp_pli = \
            paramlistitem_table.drop_duplicates(
                ['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE'])[
                ['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE', 'NUMREPLICATES',
                 'MANDATORYFLAG',
                 'DISPLAYUNITS', 'DATATYPES', 'DEFAULTVALUE', 'DISPLAYFORMAT', 'OPERATORRULE', 'TRANSFORMRULE',
                 'ENTRYSDCID', 'ENTRYREFTYPEID', 'CALCRULE', 'MEASUREMENTACTIONID', 'USERSEQUENCE',
                 'TRANSFORMDEFERFLAG',
                 'INSTRUMENTFIELDID', 'CALCRULEEDITABLEFLAG', 'UNCERTAINTYFUNCTION', 'UNCERTAINTYDISPLAYFORMAT',
                 'UNCERTAINTYMANAGEDFLAG', 'UNCERTAINTYASYMMETRICFLAG', 'UNCERTAINTYFUNCTIONUPPER',
                 'UNCERTAINTYDISPLAYFORMATUPPER', 'DISPLAYUNDERPARAMNAME', 'DISPLAYUNDERPARAMTYPE', 'MAPPINGPARAMID',
                 'MAPPINGPARAMTYPE', 'REPORTFLAG', 'QCTRANSFERFLAG', 'EDITORSTYLEID', 'U_ADHOCSPEC']]
        paramlistitem_list = df_tmp_pli.values.tolist()
        df_tmp_plim = param_limits_table.drop_duplicates(
            ['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE', 'LIMITTYPEID'])[
            ['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE', 'LIMITTYPEID',
             'LIMITFAILEDACTIONID', 'MANAGEDFLAG', 'OPERATOR', 'UNITSID', 'USERSEQUENCE', 'VALUE1', 'VALUE2']]
        paramlimits_list = df_tmp_plim.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'ParamList_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='ParamList_main.log'
        )
        logger.addHandler(handler)
        try:
            # PARAMLIST TABLE AddSDI load
            # handler = logging.FileHandler(key.log_path + 'ParamList_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='ParamList_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.paramlist_addSDI_api_call(paramlist_list, key_paramlist_addsdi)
            print('Paramlist_table AddSDI of length: ', len(nested_dict_addsdi))
            # conn = requests.get(key.ref_cred.url + '/' + 'connections', headers={'Authorization': key.Token_id},
            #                     verify=self.verify)
            # connID = conn.json()['connections']['connectionid']
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = nested_dict_addsdi[i]
                    paramlist_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                          headers={'Authorization': key.Token_id},
                                                          verify=self.verify)
                    pl_res = paramlist_addSDI_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('PARAMLIST AddSDI API error', paramlist_addSDI_post)
                    logger.error("Error Found", exc_info=True)
                paramlist_addSDI_post.close()

            # PARAM - AddSDI load
            # logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + 'param_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='param_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.param_addSDI_api_call(param_list, key_param_addsdi)
            print('Param_table AddSDI of length: ', len(nested_dict_addsdi))
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = nested_dict_addsdi[i]
                    param_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                      headers={'Authorization': key.Token_id},
                                                      verify=self.verify)
                    param_res = param_addSDI_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('param AddSDI API error', param_addSDI_post)
                    logger.error("Error Found", exc_info=True)
                param_addSDI_post.close()

            # paramlistitem AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + "paramlistitem_AddSDIDetail.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='paramlistitem_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.paramlistitem_addSDIDetail_api_call(paramlistitem_list,
                                                                                key_paramlistitem_addsdiDetail)
            print('paramlistitem_table AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {"actionblock": [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    paramlistitem_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                    json=dict_addsdiDetail,
                                                                    headers={'Authorization': key.Token_id},
                                                                    verify=self.verify)
                    pli_res = paramlistitem_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('paramlistitem AddSDIDetail API error', paramlistitem_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                paramlistitem_addSDIDetail_post.close()

            # PARAMLIMITS - AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + "paramlimits_AddSDIDetail.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='paramlimits_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.paramlimits_addSDIDetail_api_call(paramlimits_list,
                                                                              key_paramlimits_addsdiDetail)
            print('paramlimits AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {"actionblock": [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    paramlimits_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                  json=dict_addsdiDetail,
                                                                  headers={'Authorization': key.Token_id},
                                                                  verify=self.verify)
                    pls_res = paramlimits_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('paramlimits AddSDIDetail API error', paramlimits_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                paramlimits_addSDIDetail_post.close()
        except:
            e = sys.exc_info()
            print('ParamList error: ', str(e))
            logger.error("ParamList main error: ", exc_info=True)

    # Param List API
    def lesworksheet_load(self, workitem_table, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Loads SDIWorksheetRule Table for QCMethods and Test Methods with API Calls
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Ashley       May-2021    Release 5 upgrades  UKN
        # ---------------------------------------------------------------------------
        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # SDIWORKSHEETRULE Table Load for QCMethods and WorkItems - Initializing key columns required for LES Worksheet api post method
        key_addsdiWorksheetRule = ['sdcid', 'keyid1', 'keyid2', 'worksheetid', 'worksheetinstance', 'authorflag',
                                   'createflag', 'worksheetrule']
        key_addsdiWorksheetRule_WI = ['sdcid', 'keyid1', 'keyid2', 'keyid3', 'worksheetid', 'worksheetinstance',
                                      'authorflag', 'createflag', 'worksheetrule']

        df_tmp_wi = workitem_table.drop_duplicates(['WORKITEMID'])[
            ['WORKITEMID', 'WORKITEMVERSIONID', 'CONTAINERSPERTESTFLAG']]
        workitem_list = df_tmp_wi.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'LESWorksheet_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='LESWorksheet_main.log'
        )
        logger.addHandler(handler)
        try:
            # QCMETHOD SDIWorksheetRule load
            # handler = logging.FileHandler(key.log_path + "AddSDIWorksheetRule.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='AddSDIWorksheetRule.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API - AddSDIWorksheetRule
            nested_dict_addSDIWorksheetRule = help.qcmethod_addSDIWorksheetRule_api_call(workitem_list,
                                                                                         key_addsdiWorksheetRule)
            # qcMethod_addSDIWorksheetRule_frame = pd.DataFrame(nested_dict_addSDIWorksheetRule)
            # help.excel(qcMethod_addSDIWorksheetRule_frame, 'qcMethod_addSDIWorksheetRule_frame')
            print('QCMETHOD AddSDIWorksheetRule of length: ', len(nested_dict_addSDIWorksheetRule))
            conn = requests.get(key.ref_cred.url + '/' + 'connections', headers={'Authorization': key.Token_id},
                                verify=self.verify)
            connID = conn.json()['connections']['connectionid']
            dict_addsdiWorksheetRule = {"actionblock": [
                {"action": {
                    "id": "AddSDIWorksheetRule",
                    "name": "action",
                    "property": ''
                }}]}
            for i in range(len(nested_dict_addSDIWorksheetRule)):
                try:
                    dict_addsdiWorksheetRule['actionblock'][0]['action']['name'] = 'action{}'.format(
                        help.my_random_string(3))
                    dict_addsdiWorksheetRule['actionblock'][0]['action']['property'] = nested_dict_addSDIWorksheetRule[
                        i]
                    qcmethod_addSDIWorksheetRule_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                      json=dict_addsdiWorksheetRule, headers={
                            'Authorization': 'Token {}'.format(connID)}, verify=self.verify)
                    qc_res = qcmethod_addSDIWorksheetRule_post.json()
                except:
                    e = sys.exc_info()[0]
                    logger.error("Error Found", exc_info=True)
                qcmethod_addSDIWorksheetRule_post.close()

            # WORKITEM SDIWorksheetRule load
            logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + "AddSDIWorksheetRule.log")
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='AddSDIWorksheetRule.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API - AddSDIWorksheetRule
            nested_dict_addSDIWorksheetRuleWI = help.workitem_addSDIWorksheetRule_api_call(workitem_list,
                                                                                           key_addsdiWorksheetRule_WI)
            # addSDIWorksheetRuleWI_frame = pd.DataFrame(nested_dict_addSDIWorksheetRuleWI)
            # help.excel(addSDIWorksheetRuleWI_frame, 'Workitem_addSDIWorksheetRuleWI_frame')
            print('WORKITEM AddSDIWorksheetRule of length: ', len(nested_dict_addSDIWorksheetRuleWI))
            dict_addsdiWorksheetRule = {"actionblock": [
                {"action": {
                    "id": "AddSDIWorksheetRule",
                    "name": "action",
                    "property": ''
                }}]}
            for i in range(len(nested_dict_addSDIWorksheetRuleWI)):
                try:
                    dict_addsdiWorksheetRule['actionblock'][0]['action']['name'] = 'action{}'.format(
                        help.my_random_string(3))
                    dict_addsdiWorksheetRule['actionblock'][0]['action']['property'] = \
                        nested_dict_addSDIWorksheetRuleWI[i]
                    workitem_addSDIWorksheetRule_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                      json=dict_addsdiWorksheetRule,
                                                                      headers={'Authorization': key.Token_id},
                                                                      verify=self.verify)
                    qcwi_res = workitem_addSDIWorksheetRule_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('WorkItem AddSDIWorksheetRule API Error: ', workitem_addSDIWorksheetRule_post)
                    print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),
                                                                                          'AddSDIWorksheetRule'))
                    logger.error("Error Found", exc_info=True)
                workitem_addSDIWorksheetRule_post.close()
            logger.removeHandler(handler)
        except:
            e = sys.exc_info()
            print('LESWorksheet error: ', str(e))
            logger.error("LESWorksheet main error: ", exc_info=True)

    def cmt_temp_load(self, workitem_table, paramlist_table, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Insert entries in change request and change log tables
        # INPUTS:
        #   category_table, workitem_table, paramlist_table, prod_frame, spec_table, samplingplan_table
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name         Date        Reason    Github Commit
        # Siraz        May-2021    Created    UKN
        # ---------------------------------------------------------------------------
        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for CMT API post method
        key_changeLog_checkOutSDI = ['sdcid', 'keyid1', 'keyid2', 'keyid3', 'changerequestid', 'departmentid']

        # creating list of data points required for CMT change log table
        df_param_tmp = paramlist_table.drop_duplicates(['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID'])[
            ['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'Category', 'CRDepartment']]
        unique_paramlist = df_param_tmp.values.tolist()
        df_workitem_tmp = workitem_table.drop_duplicates(['WORKITEMID', 'WORKITEMVERSIONID'])[
            ['WORKITEMID', 'WORKITEMVERSIONID', 'Category', 'CRDepartment']]
        unique_testMethodID = df_workitem_tmp.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'CMT_Main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='CMT_Main.log'
        )
        logger.addHandler(handler)
        try:
            # Changelog WorkItem load
            # handler = logging.FileHandler(key.log_path + 'workItem_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='workItem_changeLog.log'
            )
            logger.addHandler(handler)
            dict_workItem_changeLog = help.changeLogTemp_AddCheckOutSDI_main(unique_testMethodID,
                                                                             key_changeLog_checkOutSDI, 'WorkItem',
                                                                             cat_allow=False, param_allow=False)
            # cmt_workItem_frame = pd.DataFrame(dict_workItem_changeLog)
            # help.excel(cmt_workItem_frame, 'cmt_workItem_frame')
            print('WorkItem ChangeLog of Length: ', len(dict_workItem_changeLog))
            for i in range(len(dict_workItem_changeLog)):
                try:
                    workItem_changeLogTemp_post = requests.post(
                        key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI', json=dict_workItem_changeLog[i],
                        headers={'Authorization': key.Token_id}, verify=self.verify)
                    wi_res = workItem_changeLogTemp_post.json()
                except:
                    e = sys.exc_info()[0]
                    logger.error("Error Found", exc_info=True)
                workItem_changeLogTemp_post.close()

            # Changelog ParamList load
            # handler = logging.FileHandler(key.log_path + 'ParamList_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='ParamList_changeLog.log'
            )
            logger.addHandler(handler)
            dict_paramList_changeLog = help.changeLogTemp_AddCheckOutSDI_main(unique_paramlist,
                                                                              key_changeLog_checkOutSDI, 'ParamList',
                                                                              cat_allow=False, param_allow=True)
            # cmt_paramList_frame = pd.DataFrame(dict_paramList_changeLog)
            # help.excel(cmt_paramList_frame, 'cmt_paramList_frame')
            print('ParamList ChangeLog of Length: ', len(dict_paramList_changeLog))
            for i in range(len(dict_paramList_changeLog)):
                try:
                    paramList_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                             json=dict_paramList_changeLog[i],
                                                             headers={'Authorization': key.Token_id},
                                                             verify=self.verify)
                    param_res = paramList_changeLog_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('ParamListID Change Log error', paramList_changeLog_post)
                    logger.error("Error Found", exc_info=True)
                paramList_changeLog_post.close()

            # Changelog QCMethod load
            # handler = logging.FileHandler(key.log_path + 'qcMethod_changeLog.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='qcMethod_changeLog.log'
            )
            logger.addHandler(handler)
            dict_qcMethod_changeLog = help.changeLogTemp_AddCheckOutSDI_main(unique_testMethodID,
                                                                             key_changeLog_checkOutSDI, 'QCMethod',
                                                                             cat_allow=False, param_allow=False)
            # cmt_qcMethod_frame = pd.DataFrame(dict_qcMethod_changeLog)
            # help.excel(cmt_qcMethod_frame, 'cmt_qcMethod_frame')
            print('QCMethod ChangeLog of Length: ', len(dict_qcMethod_changeLog))
            for i in range(len(dict_qcMethod_changeLog)):
                try:
                    qcMethod_changeLog_post = requests.post(key.ref_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',
                                                            json=dict_qcMethod_changeLog[i],
                                                            headers={'Authorization': key.Token_id},
                                                            verify=self.verify)
                    qcmethod_result = qcMethod_changeLog_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('QCMethod Change Log error', qcMethod_changeLog_post)
                    logger.error("Error Found", exc_info=True)

                qcMethod_changeLog_post.close()
        except:
            e = sys.exc_info()
            print('CMT error: ', str(e))
            logger.error("CMT main error: ", exc_info=True)

    def workitem_load(self, workitem_table, workitemitem_table, instrument_frame_table, reagent_frame_table,
                      attribute_frame_table, help, key, logger):

        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for api post method
        key_workitem_addsdi = ['sdcid', 'keyid1', 'keyid2', 'workitemdesc', 'workitemtypeflag', 'u_procedurenumber',
                               'u_proceduresource', 'workitemuseflag', 'createlesrule', 'createworksheetrule',
                               'checkinsdiflag', 'notes', 'u_descreenautocalcscope', 'duedtoffset',
                               'duedtoffsettimeunit', 'quantity', 'quantityunits', 'quantitytype',
                               'containerspertestflag', 'containersperrepeatflag', 'numrepeats', 'destructivetestflag',
                               'reusecontainerflag']
        key_workitemitem_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'workitemitemid', '__sdcid',
                                         '__keyid1', '__keyid2', '__keyid3', 'workitemitemdesc', 'mandatoryflag',
                                         'forcenewflag', 'repeatcount', 'workitemitemrule', 'maxactivitysize',
                                         'usersequence']
        key_workiteminstrument_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'workitemitemid',
                                               'instrumenttypeid', 'instrumentcount', 'usersequence', 'mandatoryflag']
        key_workitemreagenttype_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'reagenttypeitemid',
                                                'reagenttypeid', 'workitemitemid', 'mandatoryflag', 'usersequence']
        key_attribute_addsdiAttribute = ['sdcid', 'keyid1', 'keyid2', 'keyid3', 'attributeid', 'attributesdcid', 'type',
                                         'datatype', 'mandatory', 'usersequence', 'value', 'updatable', 'hidden',
                                         'instructionflag']

        df_tmp_wi = workitem_table.drop_duplicates(['WORKITEMID', 'WORKITEMVERSIONID'])[
            ['WORKITEMID', 'WORKITEMVERSIONID', 'WORKITEMDESC', 'WORKITEMTYPEFLAG', 'U_PROCEDURENUMBER',
             'U_PROCEDURESOURCE', 'WORKITEMUSEFLAG', 'CREATELESRULE', 'CREATEWORKSHEETRULE', 'NOTES',
             'U_DESCREENAUTOCALCSCOPE', 'DUEDTOFFSET', 'DUEDTOFFSETTIMEUNIT', 'QUANTITY', 'QUANTITYUNITS',
             'QUANTITYTYPE', 'CONTAINERSPERTESTFLAG', 'CONTAINERSPERREPEATFLAG', 'NUMREPEATS', 'DESTRUCTIVETESTFLAG',
             'REUSECONTAINERFLAG']]
        workitem_list = df_tmp_wi.values.tolist()
        df_tmp_wii = workitemitem_table.drop_duplicates(['WORKITEMID', 'WORKITEMVERSIONID', 'WORKITEMITEMID'])[
            ['WORKITEMID', 'WORKITEMVERSIONID', 'WORKITEMITEMID', 'SDCID', 'KEYID1', 'KEYID2', 'KEYID3',
             'WORKITEMITEMDESC', 'MANDATORYFLAG', 'FORCENEWFLAG', 'REPEATCOUNT', 'WORKITEMITEMRULE', 'MAXACTIVITYSIZE',
             'USERSEQUENCE']]
        workitemitem_list = df_tmp_wii.values.tolist()
        df_tmp_workiteminstr = \
            instrument_frame_table.drop_duplicates(['WORKITEMID', 'WORKITEMVERSIONID', 'WORKITEMINSTRUMENTITEMID'])[
                ['WORKITEMID', 'WORKITEMVERSIONID', 'WORKITEMINSTRUMENTITEMID', 'WORKITEMITEMID', 'INSTRUMENTTYPEID',
                 'INSTRUMENTCOUNT', 'USERSEQUENCE', 'MANDATORYFLAG']]
        workiteminstrument_list = df_tmp_workiteminstr.values.tolist()
        df_tmp_wr = reagent_frame_table.drop_duplicates(['WORKITEMID', 'WORKITEMVERSIONID', 'REAGENTTYPEITEMID'])[
            ['WORKITEMID', 'WORKITEMVERSIONID', 'REAGENTTYPEITEMID', 'REAGENTTYPEID', 'WORKITEMITEMID', 'MANDATORYFLAG',
             'USERSEQUENCE']]
        workitemreagenttype_list = df_tmp_wr.values.tolist()
        df_tmp_ta = attribute_frame_table.drop_duplicates(
            ['SDCID', 'KEYID1', 'KEYID2', 'KEYID3', 'ATTRIBUTEID', 'ATTRIBUTESDCID', 'ATTRIBUTEINSTANCE'])[
            ['SDCID', 'KEYID1', 'KEYID2', 'KEYID3', 'ATTRIBUTEID', 'ATTRIBUTESDCID', 'ATTRIBUTESOURCETYPE', 'DATATYPE',
             'MANDATORYFLAG', 'USERSEQUENCE', 'DEFAULTTEXTVALUE', 'UPDATEABLEFLAG', 'HIDDENFLAG', 'INSTRUCTIONFLAG']]
        attribute_list = df_tmp_ta.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'WorkItem_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='WorkItem_main.log'
        )
        logger.addHandler(handler)
        try:
            # WORKITEM TABLE AddSDI load
            # handler = logging.FileHandler(key.log_path + 'WorkItem_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='WorkItem_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.workitem_addSDI_api_call(workitem_list, key_workitem_addsdi)
            print('AddSDI of length: ', len(nested_dict_addsdi))
            # conn = requests.get(key.ref_cred.url + '/' + 'connections', headers={'Authorization': key.Token_id}
            #                     , verify=self.verify)
            # connID = conn.json()['connections']['connectionid']
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = nested_dict_addsdi[i]
                    workitem_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                         headers={'Authorization': key.Token_id},
                                                         verify=self.verify)
                    wi_res = workitem_addSDI_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('WORKITEM AddSDI API error', workitem_addSDI_post)
                    logger.error("Error Found", exc_info=True)
                workitem_addSDI_post.close()

            # WORKITEMITEM - AddSDIDetail load
            # logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + 'workitemitem_AddSDIDetail.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='workitemitem_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.workitemitem_addSDIDetail_api_call(workitemitem_list,
                                                                               key_workitemitem_addsdiDetail)
            print('Workitemitem AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {'actionblock': [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    workitemitem_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                   json=dict_addsdiDetail,
                                                                   headers={'Authorization': key.Token_id},
                                                                   verify=self.verify)
                    workitemitem_res = workitemitem_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('WorkItemItem AddSDIDetail API error', workitemitem_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                workitemitem_addSDIDetail_post.close()

            # WORKITEMINSTRUMENT - AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + 'workiteminstrument_AddSDIDetail.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='workiteminstrument_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.workiteminstrument_addSDIDetail_api_call(workiteminstrument_list,
                                                                                     key_workiteminstrument_addsdiDetail)
            print('Workiteminstrument AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {'actionblock': [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    workiteminstrument_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                         json=dict_addsdiDetail,
                                                                         headers={'Authorization': key.Token_id},
                                                                         verify=self.verify)
                    workiteminstr_res = workiteminstrument_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('WorkItemInstrument AddSDIDetail API error', workiteminstrument_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                workiteminstrument_addSDIDetail_post.close()

            # WORKITEMREAGENTTYPE - AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + 'workitemreagenttype_AddSDIDetail.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='workitemreagenttype_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.workitemreagenttype_addSDIDetail_api_call(workitemreagenttype_list,
                                                                                      key_workitemreagenttype_addsdiDetail)
            print('Workitemreagenttype AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {'actionblock': [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    workitemreagenttype_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                          json=dict_addsdiDetail,
                                                                          headers={'Authorization': key.Token_id},
                                                                          verify=self.verify)
                    wr_res = workitemreagenttype_addSDIDetail_post.json()
                    print(wr_res)
                except:
                    e = sys.exc_info()[0]
                    print('WorkItemReagentType AddSDIDetail API error', workitemreagenttype_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                workitemreagenttype_addSDIDetail_post.close()

            # TEST Attributes - AddSDIAttribute load
            # handler = logging.FileHandler(key.log_path + 'sdiattribute_AddSDIAttribute.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='sdiattribute_AddSDIAttribute.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiAttribute = help.attribute_addSDIAttribute_api_call(attribute_list,
                                                                                  key_attribute_addsdiAttribute)
            print('Attribute AddSDIAttribute of length: ', len(nested_dict_addsdiAttribute))
            dict_addsdiAttribute = {'actionblock': [
                {"action": {
                    "id": "AddSDIAttribute",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiAttribute)):
                try:
                    dict_addsdiAttribute['actionblock'][0]['action']['name'] = 'action{}'.format(
                        help.my_random_string(3))
                    dict_addsdiAttribute['actionblock'][0]['action']['property'] = nested_dict_addsdiAttribute[i]
                    attribute_addSDIAttribute_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                   json=dict_addsdiAttribute,
                                                                   headers={'Authorization': key.Token_id},
                                                                   verify=self.verify)
                    attr_res = attribute_addSDIAttribute_post.json()
                    print(attr_res)
                except:
                    e = sys.exc_info()[0]
                    print('Attribute AddSDIAttribute API error', attribute_addSDIAttribute_post)
                    logger.error("Error Found", exc_info=True)
                attribute_addSDIAttribute_post.close()
            # conn.close()
        except:
            e = sys.exc_info()
            print('WorkItem error: ', str(e))
            logger.error("WorkItem main error: ", exc_info=True)

    def spec_load(self, spec_table, specrule_table, specparamitems_table, specparamlimits_table, speclimittype_table,
                  help, key, logger):

        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for api post method
        key_spec_addsdi = ['sdcid', 'keyid1', 'keyid2', 'specdesc', 'ruletypeflag', 'spectypeflag', 'specusetype',
                           'u_referencesystem', 'u_referencekey', 'securitydepartment', 'checkinsdiflag']
        key_speclimittype_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'limittypesequence',
                                          'limittypeid', 'condition', 'operator1display', 'operator2display',
                                          'value1display', 'value2display', 'separatordisplay', 'usersequence']
        key_specrule_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'ruleno', 'ruledef', 'separator']
        key_specparamitems_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'paramlistid',
                                           'paramlistversionid', 'variantid', 'paramid', 'paramtype', 'datatypes',
                                           'entryreftypeid', 'reportflag', 'limitlabel', 'allowanyparamlistflag',
                                           'unitsid', 'entrysdcid', 'usersequence', 'displayformat', 'transformrule']
        key_specparamlimits_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'paramlistid',
                                            'paramlistversionid', 'variantid', 'paramid', 'paramtype',
                                            'limittypesequence', 'operator1', 'operator2', 'value1', 'value2']

        df_tmp_spec = spec_table.drop_duplicates(['SPECID', 'SPECVERSIONID'])[
            ['SPECID', 'SPECVERSIONID', 'SPECDESC', 'RULETYPEFLAG', 'SPECTYPEFLAG', 'SPECUSETYPE', 'U_REFERENCESYSTEM',
             'U_REFERENCEKEY', 'SECURITYDEPARTMENT']]
        spec_list = df_tmp_spec.values.tolist()
        df_tmp_slt = speclimittype_table.drop_duplicates(['SPECID', 'SPECVERSIONID', 'LIMITTYPESEQUENCE'])[
            ['SPECID', 'SPECVERSIONID', 'LIMITTYPESEQUENCE', 'LIMITTYPEID', 'CONDITION', 'OPERATOR1DISPLAY',
             'OPERATOR2DISPLAY', 'VALUE1DISPLAY', 'VALUE2DISPLAY', 'SEPARATORDISPLAY', 'USERSEQUENCE']]
        speclimittype_list = df_tmp_slt.values.tolist()
        df_tmp_sr = specrule_table.drop_duplicates(['SPECID', 'SPECVERSIONID', 'RULENO'])[
            ['SPECID', 'SPECVERSIONID', 'RULENO', 'RULEDEF']]
        specrule_list = df_tmp_sr.values.tolist()
        df_tmp_specparamitems = specparamitems_table.drop_duplicates(
            ['SPECID', 'SPECVERSIONID', 'PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE'])[
            ['SPECID', 'SPECVERSIONID', 'PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE',
             'DATATYPES', 'ENTRYREFTYPEID', 'REPORTFLAG', 'LIMITLABEL', 'ALLOWANYPARAMLISTFLAG', 'UNITSID',
             'ENTRYSDCID', 'USERSEQUENCE', 'DISPLAYFORMAT', 'TRANSFORMRULE']]
        specparamitems_list = df_tmp_specparamitems.values.tolist()
        df_tmp_spl = specparamlimits_table.drop_duplicates(
            ['SPECID', 'SPECVERSIONID', 'PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE',
             'LIMITTYPESEQUENCE'])[
            ['SPECID', 'SPECVERSIONID', 'PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'PARAMID', 'PARAMTYPE',
             'LIMITTYPESEQUENCE', 'OPERATOR1', 'OPERATOR2', 'VALUE1', 'VALUE2']]
        specparamlimits_list = df_tmp_spl.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'Spec_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='Spec_main.log'
        )
        logger.addHandler(handler)
        try:
            # SPEC TABLE AddSDI load
            # handler = logging.FileHandler(key.log_path + 'Spec_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='Spec_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.spec_addSDI_api_call(spec_list, key_spec_addsdi)
            print('AddSDI of length: ', len(nested_dict_addsdi))
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = nested_dict_addsdi[i]
                    spec_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                     headers={'Authorization': key.Token_id},
                                                     verify=self.verify)
                    spec_res = spec_addSDI_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SPEC AddSDI API error', spec_addSDI_post)
                    logger.error("Error Found", exc_info=True)
                spec_addSDI_post.close()

            # SPECLIMITTYPE - AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + 'speclimittype_AddSDIDetail.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='speclimittype_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.speclimittype_addSDIDetail_api_call(speclimittype_list,
                                                                                key_speclimittype_addsdiDetail)
            print('Speclimittype AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {'actionblock': [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    speclimittype_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                    json=dict_addsdiDetail,
                                                                    headers={'Authorization': key.Token_id},
                                                                    verify=self.verify)
                    slt_res = speclimittype_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SpecLimitType AddSDIDetail API error', speclimittype_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                speclimittype_addSDIDetail_post.close()

            # SPECPARAMITEMS - AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + 'specparamitems_AddSDIDetail.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='specparamitems_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.specparamitems_addSDIDetail_api_call(specparamitems_list,
                                                                                 key_specparamitems_addsdiDetail)
            print('Specparamitems AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {'actionblock': [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    specparamitems_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                     json=dict_addsdiDetail,
                                                                     headers={'Authorization': key.Token_id},
                                                                     verify=self.verify)
                    spi_res = specparamitems_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SpecParamItems AddSDIDetail API error', specparamitems_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                specparamitems_addSDIDetail_post.close()

            # SPECPARAMLIMITS - AddSDIDetail load
            # handler = logging.FileHandler(key.log_path + 'specparamlimits_AddSDIDetail.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='specparamlimits_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.specparamlimits_addSDIDetail_api_call(specparamlimits_list,
                                                                                  key_specparamlimits_addsdiDetail)
            print('Specparamlimits AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {'actionblock': [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    specparamlimits_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                                      json=dict_addsdiDetail,
                                                                      headers={'Authorization': key.Token_id},
                                                                      verify=self.verify)
                    spl_res = specparamlimits_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SpecParamLimits AddSDIDetail API error', specparamlimits_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
            specparamlimits_addSDIDetail_post.close()

            # SPECRULE - AddSDIDetail load
            # logger.removeHandler(handler)
            # handler = logging.FileHandler(key.log_path + 'specrule_AddSDIDetail.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='specrule_AddSDIDetail.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdiDetail = help.specrule_addSDIDetail_api_call(specrule_list, key_specrule_addsdiDetail)
            print('Specrule AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
            dict_addsdiDetail = {'actionblock': [
                {"action": {
                    "id": "AddSDIDetail",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdiDetail)):
                try:
                    dict_addsdiDetail['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdiDetail['actionblock'][0]['action']['property'] = nested_dict_addsdiDetail[i]
                    specrule_addSDIDetail_post = requests.post(key.ref_cred.url + '/' + 'actions',
                                                               json=dict_addsdiDetail,
                                                               headers={'Authorization': key.Token_id},
                                                               verify=self.verify)
                    sr_res = specrule_addSDIDetail_post.json()
                except:
                    e = sys.exc_info()[0]
                    print('SpecRule AddSDIDetail API error', specrule_addSDIDetail_post)
                    logger.error("Error Found", exc_info=True)
                specrule_addSDIDetail_post.close()
        except:
            e = sys.exc_info()
            print('Spec error: ', str(e))
            logger.error("Spec main error: ", exc_info=True)

    def category_load(self, categoryid, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Loads Category with API Calls
        # OUTPUTS:
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>
        # ---------------------------------------------------------------------------

        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for api post method
        key_category_addsdi = ['sdcid', 'keyid1', 'keyid2']
        # handler = logging.FileHandler(key.log_path + 'Category.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='Category.log'
        )
        logger.addHandler(handler)
        try:
            # CATEGORY TABLE AddSDI load
            # handler = logging.FileHandler(key.log_path + 'Category_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='Category_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.category_addSDI_api_call(categoryid, key_category_addsdi)
            print('AddSDI of length: ', len(nested_dict_addsdi))
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = nested_dict_addsdi[i]
                    category_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                         headers={'Authorization': key.Token_id},
                                                         verify=self.verify)

                    cat_res = category_addSDI_post.json()
                    print(cat_res)
                except:
                    e = sys.exc_info()[0]
                    print('CATEGORY AddSDI API error', category_addSDI_post)
                    logger.error("Error Found", exc_info=True)
                category_addSDI_post.close()
        except:
            e = sys.exc_info()
            print('Category error: ', str(e))
            logger.error("Category main error: ", exc_info=True)

    def product_load(self, prod_frame, product_version, help, key, logger):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: creates Product Variant data using API calls
        # INPUTS:
        #     prod_frame
        # OUTPUTS:
        #     Load to LV target system
        # ---------------------------------------------------------------------------
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        key_prod_addsdi = ['sdcid', 's_productid', 's_productversionid', 'productdesc', 'sampletypeid', 'templateflag',
                           'productmodeflag', 'productclassification', 'u_referencesystem', 'u_referencekey',
                           'u_revisionnumber', 'u_categoryplatform', 'u_enoviaprodstage', 'u_sapprodtype',
                           'u_enoviaprodcategory', 'u_enoviaprodsegment', 'u_longdesc', 'u_enoviaprodstatus',
                           'u_cp3targetuse', 'checkinsdiflag']

        # Remove Products that already exist from being loaded
        # prod_frame = prod_frame[prod_frame['PRODUCTVERSIONID'] == '']
        print("product version", product_version)
        prod_frame['S_PRODUCTVERSIONID'] = product_version
        print("prod ver", prod_frame['S_PRODUCTVERSIONID'])
        df_tmp_p = prod_frame.drop_duplicates(['S_PRODUCTID', 'S_PRODUCTVERSIONID'])[
            ['S_PRODUCTID', 'S_PRODUCTVERSIONID', 'PRODUCTDESC', 'SAMPLETYPEID', 'TEMPLATEFLAG', 'PRODUCTMODEFLAG',
             'PRODUCTCLASSIFICATION', 'U_REFERENCESYSTEM', 'U_REFERENCEKEY', 'U_REVISIONNUMBER', 'U_CATEGORYPLATFORM',
             'U_ENOVIAPRODSTAGE', 'U_SAPPRODTYPE', 'U_ENOVIAPRODCATEGORY', 'U_ENOVIAPRODSEGMENT', 'U_LONGDESC',
             'U_ENOVIAPRODSTATUS', 'U_CP3TARGETUSE']]
        prod_list = df_tmp_p.values.tolist()

        # handler = logging.FileHandler(key.log_path + 'Prod_main.log')
        # logger.addHandler(handler)
        handler = AzureLoggingHandler(
            account_name=self.account, account_key=self.account_key, container_name='log',
            blob_name='Prod_main.log'
        )
        logger.addHandler(handler)
        try:
            # AddSDI load
            # handler = logging.FileHandler(key.log_path + 'Prod_AddSDI.log')
            # logger.addHandler(handler)
            handler = AzureLoggingHandler(
                account_name=self.account, account_key=self.account_key, container_name='log',
                blob_name='Prod_AddSDI.log'
            )
            logger.addHandler(handler)
            # creates required dictionary to post through API
            nested_dict_addsdi = help.prod_addSDI_api_call(prod_list, key_prod_addsdi)
            p_api_frame = pd.DataFrame(nested_dict_addsdi)
            print('Product AddSDI of length: ', len(nested_dict_addsdi))
            dict_addsdi = {'actionblock': [
                {"action": {
                    "id": "AddSDI",
                    "name": "action",
                    "property": ''
                }}]}

            for i in range(len(nested_dict_addsdi)):
                try:
                    dict_addsdi['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                    dict_addsdi['actionblock'][0]['action']['property'] = nested_dict_addsdi[i]
                    print('product data', dict_addsdi)
                    print(key.Token_id)
                    ## new
                    # conn = requests.get(key.ref_cred.url + '/' + 'connections', headers={'Authorization': key.Token_id},
                    #                     verify=self.verify)
                    # connID = conn.json()['connections']['connectionid']
                    # product_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                    #                                     headers={'Authorization':  'Token {}'.format(connID)},
                    #                                     verify=self.verify)
                    ## end new
                    ## old
                    product_addSDI_post = requests.post(key.ref_cred.url + '/' + 'actions', json=dict_addsdi,
                                                        headers={'Authorization':  key.Token_id},
                                                        verify=self.verify)
                    ## end old
                    p_res = product_addSDI_post.json()
                    print(p_res)

                except:
                    e = sys.exc_info()[0]
                    print('Product AddSDI API error', product_addSDI_post)
                    logger.error("Error Found", exc_info=True)
                product_addSDI_post.close()
        except:
            e = sys.exc_info()
            print('Product error: ', str(e))
            logger.error("Product main error: ", exc_info=True)
