import os
import cx_Oracle
from datetime import date
import sqlalchemy as sa
import sys
from sqlalchemy import exc
from sqlalchemy import create_engine
import logging
import requests

today = date.today()

class API_Load:
    def __init__(self, help, test, site_info, key, logger):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.logger = logger

    def qcmethod_load(self, workitem_table, help, test, site_info, key, logger):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: creates QC Methods data from workitem data to load
        # INPUTS:  
        #     workitem_table
        # OUTPUTS:   
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name         Date        Reason    Github Commit  
        # Siraz        May-2021    Created    UKN  
        #--------------------------------------------------------------------------- 
        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for api post method 
        # key_addsdi = ['sdcid', 'keyid1', 'keyid2', 'qcmethoddesc', 'methodsdcid', 'templateflag', 'createlesrule', 'createworksheetrule', 'methodquerybasedonid']
        key_qcmethod_addsdi = ['sdcid', 'keyid1', 'keyid2', 'qcmethoddesc', 'methodsdcid', 'templateflag', 'createlesrule', 'createworksheetrule', 'paramlistid', 'variantid']
        key_qcmethod_addsdiDetail = ['sdcid', 'linkid', 'keyid1', 'keyid2', 'keyid3', 'workitemid']
        key_addsdiWorksheetRule = ['sdcid', 'keyid1', 'keyid2', 'worksheetid', 'worksheetinstance', 'authorflag', 'createflag','worksheetrule']

        df_tmp_wi = workitem_table.drop_duplicates(['WORKITEMID'])[['WORKITEMID','WORKITEMDESC','WORKITEMVERSIONID','QCB_PARAMLISTID','QCB_VARIANTID']]
        workitem_list = df_tmp_wi.values.tolist()

        # AddSDI load
        handler = logging.FileHandler(key.log_path+'AddSDI.log')
        logger.addHandler(handler)
        # creates required dictionary to post through API
        nested_dict_addsdi = help.qcmethod_addSDI_api_call(workitem_list, key_qcmethod_addsdi)
        print('QCMETHOD AddSDI of length: ', len(nested_dict_addsdi))
        conn = requests.post(key.dest_cred.url + '/' + 'connections', json = key.dest_cred.payloads)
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
                QCMethodTemp_addSDI_post = requests.post(key.dest_cred.url + '/' + 'actions',json = dict_addsdi,headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('QCMETHOD TEMP AddSDI API error', QCMethodTemp_addSDI_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        
        QCMethodTemp_addSDI_post.close()

        # AddSDIDetail load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"AddSDIDetail.log")
        logger.addHandler(handler)
        # creates required dictionary to post through API
        nested_dict_addsdiDetail = help.qcmethod_addSDIDetail_api_call(workitem_list, key_qcmethod_addsdiDetail)
        print('QCMETHOD AddSDIDetail of length: ', len(nested_dict_addsdiDetail))
        conn = requests.post(key.dest_cred.url + '/' + 'connections', json = key.dest_cred.payloads)
        connID = conn.json()['connections']['connectionid']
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
                qcmethod_temp_addSDIDetail_post = requests.post(key.dest_cred.url + '/' + 'actions',json = dict_addsdiDetail,headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('QCMETHOD TEMP AddSDIDetail API error', addSDIDetail_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDIDetail'))
                logger.error("Error Found", exc_info  = True)
        qcmethod_temp_addSDIDetail_post.close()

        # SDIWorksheetRule load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"AddSDIWorksheetRule.log")
        logger.addHandler(handler)
        
        # creates required dictionary to post through API - AddSDIWorksheetRule
        nested_dict_addSDIWorksheetRule = help.addSDIWorksheetRule_api_call(workitem_list, key_addsdiWorksheetRule)
        print('AddSDIWorksheetRule of length: ', len(nested_dict_addSDIWorksheetRule))
        conn = requests.post(key.dest_cred.url + '/' + 'connections', json = key.dest_cred.payloads)
        connID = conn.json()['connections']['connectionid']
        dict_addsdiWorksheetRule = {"actionblock": [
            {"action": {
                "id": "AddSDIWorksheetRule",
                "name": "action",
                "property": ''
                }}]}
        
        for i in range(len(nested_dict_addSDIWorksheetRule)):
            try:
                dict_addsdiWorksheetRule['actionblock'][0]['action']['name'] = 'action{}'.format(help.my_random_string(3))
                dict_addsdiWorksheetRule['actionblock'][0]['action']['property'] = nested_dict_addSDIWorksheetRule[i]
                addSDIWorksheetRule_post = requests.post(key.dest_cred.url + '/' + 'actions', json = dict_addsdiWorksheetRule, headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('AddSDIWorksheetRule API Error: ', addSDIWorksheetRule_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDIWorksheetRule'))
                logger.error("Error Found", exc_info  = True)

        addSDIWorksheetRule_post.close()
        conn.close()
        logger.removeHandler(handler)

    def cmt_load(self, category_table, workitem_table, paramlist_table, prod_frame, spec_table, samplingplan_table, gcas_str, site_code_str, assign_tag, help, test, site_info, key, logger):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: Insert entries in change request and change log tables
        # INPUTS:  
        #   category_table, workitem_table, paramlist_table, prod_frame, spec_table, samplingplan_table
        # OUTPUTS:   
        #     Load to LV target system
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name         Date        Reason    Github Commit  
        # Siraz        May-2021    Created    UKN  
        #---------------------------------------------------------------------------
        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Initializing key columns required for CMT API post method 
        key_changeRequest_AddSDI = ['sdcid', 'longdescription', 'externalreference', 'changerequeststatus', 'assigneddepartmentid']
        key_changeLog_checkOutSDI = ['sdcid', 'keyid1', 'keyid2', 'keyid3', 'changerequestid', 'departmentid']

        # creating list of data points required for CMT change log table
        df_cat_tmp = category_table.drop_duplicates(['SDCID'])[['CATEGORYID','SDCID']]
        unique_catergoryID = df_cat_tmp.values.tolist()
        df_param_tmp = paramlist_table.drop_duplicates(['PARAMLISTID'])[['PARAMLISTID','PARAMLISTVERSIONID','VARIANTID']]
        unique_paramlist = df_param_tmp.values.tolist()
        df_workitem_tmp = workitem_table.drop_duplicates(['WORKITEMID'])[['WORKITEMID','WORKITEMVERSIONID']]
        unique_testMethodID = df_workitem_tmp.values.tolist()
        df_prod_tmp = prod_frame.drop_duplicates(['S_PRODUCTID'])[['S_PRODUCTID','S_PRODUCTVERSIONID']]
        unique_productID = df_prod_tmp.values.tolist()
        df_sp_tmp = samplingplan_table.drop_duplicates(['S_SAMPLINGPLANID'])[['S_SAMPLINGPLANID','S_SAMPLINGPLANVERSIONID']]
        unique_samplingID = df_sp_tmp.values.tolist()
        df_spec_tmp = spec_table.drop_duplicates(['SPECID'])[['SPECID','SPECVERSIONID']]
        unique_specID = df_spec_tmp.values.tolist()

        # CMT Change request load
        handler = logging.FileHandler(key.log_path+'CMT_ChangeRequest.log')
        logger.addHandler(handler)
        # creates required dictionary to post Change request API
        externalRef_tag = gcas_str + ' ' + site_code_str
        value_ChangeRequest_AddSDI = list("LV_ChangeRequest,{0},{1},Accepted,{2}".format(assign_tag, externalRef_tag, site_code_str).split(','))
        dict_changeRequest_addSDI = dict(zip(key_changeRequest_AddSDI, value_ChangeRequest_AddSDI))
        print('CMT Change request of length: ', len(dict_changeRequest_addSDI))
        conn = requests.post(key.dest_cred.url + '/' + 'connections', json = key.dest_cred.payloads)
        connID = conn.json()['connections']['connectionid']
        try:
            changeRequest_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'AddSDI', json = dict_changeRequest_addSDI, headers = {'Authorization': 'Token {}'.format(connID)})
            changeRequestID = changeRequest_post.json()['output']['newkeyid1']
        except:
            e = sys.exc_info()[0]
            print('CMT Change Log error', changeRequest_post.json()['message'])
            print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
            logger.error("Error Found", exc_info  = True)
        changeRequest_post.close()

        # CMT Change log load - category, Product, Workitem, ParamlistID, , Spec, Sampling plans & QCMethod

        # Changelog Category load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+'category_changeLog.log')
        logger.addHandler(handler)
        dict_category_changeLog = help.changeLog_AddCheckOutSDI_main(unique_catergoryID, key_changeLog_checkOutSDI, 'Category', site_code_str, assign_tag, changeRequestID, cat_allow=True, param_allow=False)
        for i in range(len(dict_category_changeLog)):
            try:
                category_changeLog_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',json = dict_category_changeLog[i],headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('Category Change Log error', category_changeLog_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        category_changeLog_post.close()

        # Changelog Product load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+'Product_changeLog.log')
        logger.addHandler(handler)
        dict_product_changeLog = help.changeLog_AddCheckOutSDI_main(unique_productID, key_changeLog_checkOutSDI, 'Product',site_code_str, assign_tag, changeRequestID, cat_allow=False, param_allow=False)
        for i in range(len(dict_product_changeLog)):
            try:
                product_changeLog_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',json = dict_product_changeLog[i],headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('Product Change Log error', product_changeLog_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        product_changeLog_post.close()

        # Changelog WorkItem load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+'workItem_changeLog.log')
        logger.addHandler(handler)
        dict_workItem_changeLog = help.changeLog_AddCheckOutSDI_main(unique_testMethodID, key_changeLog_checkOutSDI, 'WorkItem', site_code_str, assign_tag, changeRequestID, cat_allow=False, param_allow=False)
        for i in range(len(dict_workItem_changeLog)):
            try:
                workItem_changeLog_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',json = dict_workItem_changeLog[i],headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('WorkItem Change Log error', workItem_changeLog_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        workItem_changeLog_post.close()
        
        # Changelog ParamList load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+'ParamList_changeLog.log')
        logger.addHandler(handler)
        dict_paramList_changeLog = help.changeLog_AddCheckOutSDI_main(unique_paramlist, key_changeLog_checkOutSDI, 'ParamList', site_code_str, assign_tag, changeRequestID, cat_allow=False, param_allow=True)
        for i in range(len(dict_paramList_changeLog)):
            try:
                paramList_changeLog_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',json = dict_paramList_changeLog[i],headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('ParamListID Change Log error', paramList_changeLog_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        paramList_changeLog_post.close()

        # Changelog Spec load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+'Spec_changeLog.log')
        logger.addHandler(handler)
        dict_spec_changeLog = help.changeLog_AddCheckOutSDI_main(unique_specID, key_changeLog_checkOutSDI, 'SpecSDC', site_code_str, assign_tag, changeRequestID,  cat_allow=False, param_allow=False)
        for i in range(len(dict_spec_changeLog)):
            try:
                spec_changeLog_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',json = dict_spec_changeLog[i],headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('Spec Change Log error', spec_changeLog_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        spec_changeLog_post.close()

        # Changelog Sampling Plan load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+'sp_changeLog.log')
        logger.addHandler(handler)
        dict_sp_changeLog = help.changeLog_AddCheckOutSDI_main(unique_samplingID, key_changeLog_checkOutSDI, 'LV_SamplingPlan', site_code_str, assign_tag,changeRequestID, cat_allow=False, param_allow=False)
        for i in range(len(dict_sp_changeLog)):
            try:
                sp_changeLog_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',json = dict_sp_changeLog[i],headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('QCMethod Change Log error', sp_changeLog_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        sp_changeLog_post.close()

        # Changelog QCMethod load
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+'qcMethod_changeLog.log')
        logger.addHandler(handler)
        dict_qcMethod_changeLog = help.changeLog_AddCheckOutSDI_main(unique_testMethodID, key_changeLog_checkOutSDI, 'QCMethod', site_code_str, assign_tag, changeRequestID, cat_allow=False, param_allow=False)
        for i in range(len(dict_qcMethod_changeLog)):
            try:
                qcMethod_changeLog_post = requests.post(key.dest_cred.url + '/' + 'actions' + '/' + 'CheckOutSDI',json = dict_qcMethod_changeLog[i],headers = {'Authorization': 'Token {}'.format(connID)})
            except:
                e = sys.exc_info()[0]
                print('QCMethod Change Log error', qcMethod_changeLog_post.json()['message'])
                print('ERROR:{0} \n Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'AddSDI'))
                logger.error("Error Found", exc_info  = True)
        qcMethod_changeLog_post.close()