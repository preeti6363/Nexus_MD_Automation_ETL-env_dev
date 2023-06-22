from os import read, stat_result
from pickle import TRUE
from re import T, match
from time import process_time_ns
from typing import Sequence
from django import utils
from django.db.models.query import QuerySet
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseRedirect, HttpResponseNotAllowed
from django.contrib.auth.models import User
from numpy.core.defchararray import count
from numpy.core.fromnumeric import prod
from requests.models import Response
from sqlalchemy import engine
from sqlalchemy.log import echo_property
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from . import serializers
import pandas as pd

pd.options.mode.chained_assignment = None  # default='warn'
import json
from django.http import JsonResponse
from pandas import DataFrame
from MDAutomation_ETL import (Config_FPM, Extraction_Verification, helper_functions, Prod_Load_Staging, MD_Load_Key,
                              Specification_Transformation, Spec_Load_Staging, SamplingPlan_Transformation,
                              SP_Load_Staging, UI_Transformation, Category_Load_Staging)
from MDAutomation_ETL import (Site_Info, Testing, TestMethod_Transformation, TM_Load_Staging, TEKO_Extraction,
                              Matching_Engine,
                              TM_Template_Verification, TM_Template_Transformation, API_Load)
from NEXUS_CMT_CHECKER.CMT_Checker_Main import cmt_checker_main
from django.views.decorators.csrf import csrf_exempt
from django.views import View
import json, sys
import logging
import traceback
import numpy as np
from .permissions import ReadOnly
from .models import (ADataload, AMasterFrame, AReviewFrame, ATmNewArr, MDAutoPost, AProdFrame, ANewArr, ATmFrame,
                     AMethodMatchStore, ATmFrameFinal,
                     TrnUnits, ATmFrameForModelMatch, AMatchFrameMm, AMasterFrame, ATmNewArr, AMasterMatchStore,
                     ATmFrameIntermediate,
                     AMasterReviewFrame, ACounter, ATmFrameReview, ATmFrameModelMatched)
import sqlalchemy as sa
from .utils import store_data, store_data_append
from django_pandas.io import read_frame
from datetime import datetime
from numpy import random
from rest_framework.views import exception_handler

# Instantiate Base Classes
key = MD_Load_Key.MD_Load_Key()
help = helper_functions.helper_functions()
test = Testing.Testing(help, key)
logger = logging.getLogger()
site_info = Site_Info.Site_Info()
api_ld = API_Load.API_Load(help, test, site_info, key, logger)
# Instantiate Secondary Classes
ev = Extraction_Verification.Extraction_Verification(help, test, site_info, key)
test = Testing.Testing(help, key)
# ev = help.read_pickle_dataframe('ev')
tmt = TestMethod_Transformation.TestMethod_Transformation(help, test, site_info, key)
me = Matching_Engine.Matching_Engine(help, test, site_info, key, tmt, ev)
st = Specification_Transformation.Specification_Transformation(help, test, site_info, key)
spt = SamplingPlan_Transformation.SamplingPlan_Transformation(help, test, site_info, key)
cs = Category_Load_Staging.Category_Load_Staging(help, test, site_info, key)
uit = UI_Transformation.UI_Transformation(help, test, site_info, key)
ps = Prod_Load_Staging.Prod_Load_Staging(help, test, site_info, key)
tmtemp = TM_Template_Transformation.TM_Template_Transformation(help, test, site_info, key, ev, tmt)
tmver = TM_Template_Verification.TM_Template_Verification(help, test, site_info, key, ev, tmt, tmtemp)


def index(request, path=''):
    """
    The home page. This renders the container for the single-page app.
    """
    return render(request, 'index.html')


def units_pull():
    try:
        qs = TrnUnits.objects.all()
        units_table = read_frame(qs)
        units_table.set_index('ENOVIA_UNIT', inplace=True)
        units_dict = units_table.to_dict()['LVS_UNIT']
        return units_dict
    except Exception as e:
        print('Exception', str(e))


def counter_pull(changeRequestID):
    try:
        qs = ACounter.objects.all()
        counter_table = read_frame(qs)
        if (counter_table.loc[counter_table['change_request_id'] == changeRequestID]['sequence'].isnull().max()):
            max_seq_value = 0
        else:
            max_seq_value = counter_table.loc[counter_table['change_request_id'] == changeRequestID]['sequence'].max()
        return max_seq_value
    except Exception as e:
        print('Exception', str(e))


class UserViewSet(viewsets.ModelViewSet):
    """
    Provides basic CRUD functions for the User model
    """
    queryset = User.objects.using('default').all()
    # queryset = Sysuser.objects.using('mdps').all()
    # print(queryset)
    serializer_class = serializers.UserSerializer
    permission_classes = (ReadOnly,)


class MDAutoPostViewSet(viewsets.ModelViewSet):
    """
    Provides basic CRUD functions for the Blog Post model
    """
    queryset = MDAutoPost.objects.all()
    serializer_class = serializers.MDAutoPostSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@csrf_exempt
def loginapi(request):
    try:
        result = json.loads(request.body)
        print(result)
        username = ev.check_login(result['username'])
        if (username != 'Invalid'):
            if (username.lower() == result['username'].lower() and key.login_password == result['password']):
                context = {'user': username}
                return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def productapi(request):
    # DESCRIPTION: to view product web page in UI
    # INPUTS:
    #     select product from web UI to start this view funtion
    # OUTPUTS:
    #     to display product details page using excel files created from MD tool
    # NOTES: <any caveats to running of this script>
    # REVISION HISTORY
    # Name            Date         Reason       Github Commit
    # Siraz           Nov-2020     created       None
    # Siraz           May-2021     Updated FPM
    # Siraz           Sep-2021     Audit save
    # ---------------------------------------------------------------------------
    try:
        key = MD_Load_Key.MD_Load_Key()
        print('key to check ', key.Token_id)
        result = json.loads(request.body)
        global product_api_call_list
        product_api_call_list = []
        product_api_call_list.append(result)
        print('product_api_call_list', product_api_call_list)
        typeApprove = result['typeApprove']
        username = result['username']
        help.write_pickle_dataframe(typeApprove, 'typeApprove')
        username = result['username']

        # source_label = result['SourceLabel']
        # help.write_pickle_dataframe(source_label, 'source_label')

        CRNew = result['CRCreate']
        CRExist = result['CRExist']
        if ((CRNew == None) | (CRNew == '')):
            CRNew = None
        if ((CRExist == None) | (CRExist == '')):
            CRExist = None
        print("Exist CR: ", CRExist)
        print("New CR: ", CRNew)
        gcas_list = []
        if (result['GCAS'] != None):
            for i in result['GCAS'].split(','):
                gcas_list.append(i)
            if (result['FpGCAS'] != []):
                for index in range(len(result['FpGCAS'])):
                    for key in result['FpGCAS'][index]:
                        gcas_list.append(result['FpGCAS'][index][key])
                        for i in gcas_list:
                            if (i == None):
                                gcas_list.remove(None)
                            elif (i == ''):
                                gcas_list.remove('')
        print("FPGCAS:", gcas_list)
        sampling_plan_Id_list = []
        if (result['SamplingPlanId'] != None):
            for i in gcas_list:
                sampling_plan_Id_list.append(result['SamplingPlanId'])
                help.write_pickle_dataframe(sampling_plan_Id_list, 'sampling_plan_Id_str')
        print("Sampling Plan Id: ", sampling_plan_Id_list)
        site_code_list = []
        for i in gcas_list:
            site_code_list.append(result['SiteCode'])
        print("Site Code: ", site_code_list)
        # if (result['CRExist'] != None or result['CRExist'] != ''):
        categoryid = CRExist
        cr_desc = CRExist
        cat_check, cr_frame = ev.check_existing_Category(key, categoryid, cr_desc)
        help.write_pickle_dataframe(cr_frame, "cr_frame")
        if (CRExist != None) & (CRNew == None):
            if not cr_frame.empty:
                print("Valid Change required ID")
                changeRequestID = cr_frame['CHANGEREQUESTID'].values[0]
                help.write_pickle_dataframe(changeRequestID, "changeRequestID")
                print('ChangeRequestID :', cr_frame['CHANGEREQUESTID'].values[0])
                LongDescription = cr_frame['LONGDESCRIPTION'].values[0]
                help.write_pickle_dataframe(LongDescription, "LongDescription")
                print('LongDescription :', cr_frame['LONGDESCRIPTION'].values[0])
                DepartmentID = cr_frame['SECURITYDEPARTMENT'].values[0]
                print('DepartmentID :', cr_frame['SECURITYDEPARTMENT'].values[0])
                help.write_pickle_dataframe(DepartmentID, "DepartmentID")

            elif cr_frame.empty:
                print("Invalid Change required ID")
                return JsonResponse({'crError': 'Invalid Change request ID'})
        elif (CRNew != None) & (CRExist == None):
            # CRNew = ''
            categoryid = CRNew[0:40]
            cr_desc = CRNew
            changeRequestID = CRNew
            # changeRequestID = api_ld.cr_creation(cr_desc, site_code_list[0], key, logger)
            help.write_pickle_dataframe(changeRequestID, "changeRequestID")
            print("changeRequestID :", changeRequestID)
            print("longDescription :", cr_desc)
            LongDescription = cr_desc
            help.write_pickle_dataframe(LongDescription, "LongDescription")
            print("Department :", site_code_list[0])
            DepartmentID = site_code_list[0]
            help.write_pickle_dataframe(DepartmentID, "DepartmentID")
        elif (CRNew == None) & (CRExist == None):
            return JsonResponse({'crError': 'Please enter Valid Change request ID'})
        elif (CRNew != None) & (CRExist != None):
            return JsonResponse({'crError_1': 'Please choose one Change request ID for Validation'})
        # Store Change request choosen option and CR number
        help.write_pickle_dataframe(cat_check, "cat_check")
        help.write_pickle_dataframe(categoryid, "categoryid")
        # PULL SOURCE DATA FROM FPM through API call
        new_arr, units_dict, df_componentEquivalents = ev.data_pull_multiple_fp(gcas_list, site_code_list, help, test,
                                                                                site_info, key)
        if (new_arr.__contains__('not found')):
            data = []
            data = json.loads(new_arr)
            context = {'productsError': data}
            return JsonResponse(context)
        # remove dataset already existing in destination LV system
        # new_arr = ev.remove_existing_child_rec(new_arr)
        # Exit control when data already exists in target system
        if new_arr.empty:
            print("All Data already exists in the target system")
            response = HttpResponse(json.dumps("All Data already exists in the target system"),
                                    content_type="application/json")
            response.status_code = 204
            return response
        # PERFORM PRODUCT STAGING
        ps = Prod_Load_Staging.Prod_Load_Staging(help, test, site_info, key)
        new = new_arr.drop_duplicates(
            ['S_GCAS', 'OLD_TM_NAME', 'BAP_VERSION', 'BAP_TYPE', 'OLD_TM_NAME', 'BAP_DESCRIPTION', 'BAP_STATUS'])[
            ['S_GCAS', 'OLD_TM_NAME', 'BAP_VERSION', 'BAP_TYPE', 'OLD_TM_NAME', 'BAP_DESCRIPTION', 'BAP_STATUS']]
        prod_frame = ps.prod_stage(new_arr, site_info.prod_version, help, test, site_info, key)
        prod_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\testfiles\productprodframe.csv')
        # store_data(df_componentEquivalents, 'componentEquivalents', key)
        # Inserts into dataload for Audit purpose
        rand = counter_pull(changeRequestID) + 1
        dataload = pd.DataFrame()
        # counter_frame = pd.DataFrame()
        if (typeApprove):
            if ((prod_frame[(prod_frame['PRODUCTCLASSIFICATION'].str.contains('Packag'))]).empty == False):
                DI1 = "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand)
                dict1 = {'dataload_id': DI1,
                         'dataload_type': 'Finished Product',
                         'dataload_status': 'In progress',
                         'dataload_desc': cr_desc,
                         'changerequestid': changeRequestID,
                         'longdescription': LongDescription,
                         'department': DepartmentID,
                         'createby': username,
                         'createdt': datetime.now().strftime("%d-%b-%y"),
                         'autoseqnum': rand
                         }
                dataload = dataload.append(dict1, ignore_index=True)
                store_data(dataload, 'a_dataload', key)
                data1 = {'change_request_id': [changeRequestID], 'type': ['PKG'], 'sequence': [rand]}
                if ACounter.objects.filter(change_request_id=changeRequestID, type='PKG').exists():
                    ACounter.objects.filter(change_request_id=changeRequestID).update(sequence=rand)
                else:
                    counter_frame = pd.DataFrame.from_dict(data1)
                    store_data_append(counter_frame, 'a_counter', key)
                prod_frame['dataload_id'] = np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Packag')),
                                                     "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                        (prod_frame['PRODUCTCLASSIFICATION'].str.contains('Raw Material', regex=False)),
                        "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                        np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Formul', regex=False)),
                                 "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
            if ((prod_frame[(prod_frame['PRODUCTCLASSIFICATION'].str.contains('Raw Material'))]).empty == False):
                DI2 = "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand)
                dict2 = {'dataload_id': DI2,
                         'dataload_type': 'Finished Product',
                         'dataload_status': 'In progress',
                         'dataload_desc': cr_desc,
                         'changerequestid': changeRequestID,
                         'longdescription': LongDescription,
                         'department': DepartmentID,
                         'createby': username,
                         'createdt': datetime.now().strftime("%d-%b-%y"),
                         'autoseqnum': rand
                         }
                dataload = dataload.append(dict2, ignore_index=True)
                store_data(dataload, 'a_dataload', key)
                data2 = {'change_request_id': [changeRequestID], 'type': ['RM'], 'sequence': [rand]}
                if ACounter.objects.filter(change_request_id=changeRequestID, type='RM').exists():
                    ACounter.objects.filter(change_request_id=changeRequestID).update(sequence=rand)
                else:
                    counter_frame = pd.DataFrame.from_dict(data2)
                    store_data_append(counter_frame, 'a_counter', key)
                prod_frame['dataload_id'] = np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Packag')),
                                                     "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                        (prod_frame['PRODUCTCLASSIFICATION'].str.contains('Raw Material', regex=False)),
                        "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                        np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Formul', regex=False)),
                                 "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
            if ((prod_frame[(prod_frame['PRODUCTCLASSIFICATION'].str.contains('Formul'))]).empty == False) or (
                    (prod_frame[(prod_frame['PRODUCTCLASSIFICATION'].str.contains('Finish'))]).empty == False):
                DI3 = "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand)
                dict3 = {'dataload_id': DI3,
                         'dataload_type': 'Finished Product',
                         'dataload_status': 'In progress',
                         'dataload_desc': cr_desc,
                         'changerequestid': changeRequestID,
                         'longdescription': LongDescription,
                         'department': DepartmentID,
                         'createby': username,
                         'createdt': datetime.now().strftime("%d-%b-%y"),
                         'autoseqnum': rand
                         }
                dataload = dataload.append(dict3, ignore_index=True)
                order_by = ['dataload_id', 'dataload_type', 'dataload_status', 'dataload_desc', 'changerequestid',
                            'longdescription', 'department', 'createby', 'createdt', 'autoseqnum']
                dataload = dataload.reindex(order_by, axis=1)
                prod_frame['dataload_id'] = np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Packag')),
                                                     "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                        (prod_frame['PRODUCTCLASSIFICATION'].str.contains('Raw Material', regex=False)),
                        "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                        np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Formul', regex=False)),
                                 "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
                new_arr['dataload_id'] = np.where((new_arr['BAP_TYPE'].str.contains('Packag')),
                                                  "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                        (new_arr['BAP_TYPE'].str.contains('Raw Material', regex=False)),
                        "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                        np.where((new_arr['BAP_TYPE'].str.contains('Formul', regex=False)),
                                 "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
                store_data(dataload, 'a_dataload', key)
                data3 = {'change_request_id': [changeRequestID], 'type': ['FP'], 'sequence': [rand]}
                if ACounter.objects.filter(change_request_id=changeRequestID, type='FP').exists():
                    ACounter.objects.filter(change_request_id=changeRequestID).update(sequence=rand)
                else:
                    counter_frame = pd.DataFrame.from_dict(data3)
                    store_data_append(counter_frame, 'a_counter', key)
        else:
            DI = "DL_{0}_{1}_{2}".format(changeRequestID, 'All', rand)
            dict = {'dataload_id': DI,
                    'dataload_type': 'Finished Product',
                    'dataload_status': 'In progress',
                    'dataload_desc': cr_desc,
                    'changerequestid': changeRequestID,
                    'longdescription': LongDescription,
                    'department': DepartmentID,
                    'createby': username,
                    'createdt': datetime.now().strftime("%d-%b-%y"),
                    'autoseqnum': rand
                    }
            dataload = dataload.append(dict, ignore_index=True)
            order_by = ['dataload_id', 'dataload_type', 'dataload_status', 'dataload_desc', 'changerequestid',
                        'longdescription', 'department', 'createby', 'createdt', 'autoseqnum']
            dataload = dataload.reindex(order_by, axis=1)
            new_arr['dataload_id'] = DI
            prod_frame['dataload_id'] = DI
            store_data(dataload, 'a_dataload', key)
            data = {'change_request_id': [changeRequestID], 'type': ['All'], 'sequence': [rand]}
            if ACounter.objects.filter(change_request_id=changeRequestID).exists():
                ACounter.objects.filter(change_request_id=changeRequestID).update(sequence=rand)
            else:
                counter_frame = pd.DataFrame.from_dict(data)
                store_data_append(counter_frame, 'a_counter', key)
        prod_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\testfiles\prodframe in productapi.csv')
        store_data(new_arr, 'a_new_arr', key)
        store_data(prod_frame, 'a_prod_frame', key)

        help.write_pickle_dataframe(df_componentEquivalents, 'df_componentEquivalents')
        help.write_pickle_dataframe(gcas_list, 'gcas_str')
        help.write_pickle_dataframe(site_code_list, 'site_code_str')
        help.write_pickle_dataframe(rand, 'rand')
        # json format to post thru API
        # parsing the DataFrame in json format. 
        json_records = prod_frame.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'products': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def masterframeapi(request):
    # DESCRIPTION: performs all steps after user intervention is completed to create
    #  the staging tables that are prepared for load to LVS
    # INPUTS:  
    #     API gets inputs
    # OUTPUTS:   
    #     master frame
    # NOTES: <any caveats to running of this script>  
    # REVISION HISTORY  
    # Name         Date               Reason    Github Commit  
    # Siraz        oct-2021        created   None
    # ---------------------------------------------------------------------------
    try:
        print('*** BEGIN Master Frame Transformation ***')
        global finished_product_list
        finished_product_list = []
        result = json.loads(request.body)
        print('result', result)
        finished_product = help.get_finished_product(result)
        finished_product_list.append(finished_product)
        print('finished_product_list', finished_product_list)
        product_list = [x['U_REFERENCEKEY'] for x in result if type(x) == dict]
        print('product_list', product_list)
        fp_product_list = help.get_product_list(result, finished_product_list)
        print('fp list', fp_product_list)
        typeApprove = help.read_pickle_dataframe('typeApprove')
        changeRequestID = help.read_pickle_dataframe('changeRequestID')
        rand = help.read_pickle_dataframe('rand')
        units_dict = units_pull()
        qs = AProdFrame.objects.all()
        qs1 = ANewArr.objects.all()
        prod_frame = read_frame(qs)
        prod_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\testfiles\prod_data_load.csv')
        DI = prod_frame['dataload_id'].iloc[0]
        new_arr = read_frame(qs1)
        new_arr = new_arr[new_arr['S_GCAS'].isin(product_list)]
        prod_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\testfiles\prod_frame_ini.csv')
        prod_frame = prod_frame[prod_frame['U_REFERENCEKEY'].isin(fp_product_list)]
        prod_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\testfiles\prod_frame_ini_after.csv')
        # print('prod_frame',prod_frame)
        # added to mitigate failure to load master frame the first time Part masters are shown to user
        if (AMasterFrame.objects == True):
            qs2 = AMasterFrame.objects.all()
            master_frame_old = read_frame(qs2)
        # filter = master_frame_old['dataload_id'] == DI
        # master_frame_old = master_frame_old.where(filter, inplace = True)
        # print(master_frame_old)
        # if not(master_frame_old.empty):
        #     json_records = master_frame_old.reset_index().to_json(orient ='records') 
        #     data = [] 
        #     data = json.loads(json_records) 
        #     context = {'master_frame': data} 
        #     print('direct pull')
        #     return JsonResponse(context)
        tm_frame = tmt.tm_transform(new_arr, help, test, site_info, key, units_dict)
        # print(tm_frame ,'tm_frame')
        master_frame, tm_new_arr = tmt.master_remove_stage(tm_frame, new_arr)
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\master_frame_new_arr.csv')
        # tm_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\master_frame_tm_frame.csv')
        # master_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\testfiles\master_frame.csv')
        if (typeApprove):
            tm_frame['dataload_id'] = np.where((tm_frame['PART_TYPE'].str.contains('Packag')),
                                               "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                    (tm_frame['PART_TYPE'].str.contains('Raw Material', regex=False)),
                    "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                    np.where((tm_frame['PART_TYPE'].str.contains('Formul', regex=False)),
                             "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
            prod_frame['dataload_id'] = np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Packag')),
                                                 "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                    (prod_frame['PRODUCTCLASSIFICATION'].str.contains('Raw Material', regex=False)),
                    "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                    np.where((prod_frame['PRODUCTCLASSIFICATION'].str.contains('Formul', regex=False)),
                             "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
            tm_new_arr['dataload_id'] = np.where((tm_new_arr['PART_TYPE'].str.contains('Packag')),
                                                 "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                    (tm_new_arr['PART_TYPE'].str.contains('Raw Material', regex=False)),
                    "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                    np.where((tm_new_arr['PART_TYPE'].str.contains('Formul', regex=False)),
                             "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
            master_frame['dataload_id'] = np.where((master_frame['REFERENCE_TYPE'].str.contains('Packag')),
                                                   "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                    (master_frame['REFERENCE_TYPE'].str.contains('Raw Material', regex=False)),
                    "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                    np.where((master_frame['REFERENCE_TYPE'].str.contains('Formul', regex=False)),
                             "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
        else:
            prod_frame['dataload_id'] = DI
            tm_frame['dataload_id'] = DI
            tm_new_arr['dataload_id'] = DI
            master_frame['dataload_id'] = DI
        store_data(tm_frame, 'a_tm_frame', key)
        store_data(new_arr, 'a_new_arr', key)
        store_data(master_frame, 'a_master_frame', key)
        store_data(tm_new_arr, 'a_tm_new_arr', key)
        store_data(prod_frame, 'a_prod_frame', key)
        # parsing the DataFrame in json format. 
        json_records = master_frame.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'master_frame': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def testmethodapi(request):
    # DESCRIPTION: performs all steps after user intervention is completed to create
    #  the staging tables that are prepared for load to LVS
    # INPUTS:  
    #     selected Raw and Intermediate product GCAS's
    # OUTPUTS:   
    #     saves staging table dataframes to views class
    # NOTES: <any caveats to running of this script>  
    # REVISION HISTORY  
    # Name         Date               Reason    Github Commit  
    # Siraz        May-2021        created   None
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN TM Selection ***")
        # Load Result from Frontend
        result = json.loads(request.body)
        master_frame = pd.DataFrame(result)
        master_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\master_frame_test.csv')
        master_frame['approve_match'] = 'Y'
        # Split type approval
        typeApprove = help.read_pickle_dataframe('typeApprove')
        changeRequestID = help.read_pickle_dataframe('changeRequestID')
        rand = help.read_pickle_dataframe('rand')
        qs = AProdFrame.objects.all()
        qs1 = ANewArr.objects.all()

        qs3 = ATmNewArr.objects.all()
        qs4 = ATmFrame.objects.all()
        prod_frame = read_frame(qs)
        prod_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\prod_frame_master.csv')
        new_arr = read_frame(qs1)

        tm_new_arr = read_frame(qs3)
        tm_frame = read_frame(qs4)
        help.excel(master_frame, 'master_frametesting12')
        help.excel(tm_new_arr, 'tm_new_arrtesting12')

        tm_new_arr.rename(columns={'Defaultofrepeats': 'DefaultofRepeats'}, inplace=True)
        # extract dataload ID
        DI = prod_frame['dataload_id'].iloc[0]
        # remove master
        # tm_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\tm_frame_test.csv')
        # tm_new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\tm_new_arr_test.csv')
        tm_frame = tmt.master_remove_exec(master_frame, tm_frame, tm_new_arr)
        help.excel(tm_frame, 'tm_frame_bef')
        if (typeApprove):
            tm_frame['datalmoad_id'] = np.where((tm_frame['PART_TYPE'].str.contains('Packag')),
                                                "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                    (tm_frame['PART_TYPE'].str.contains('Raw Material', regex=False)),
                    "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                    np.where((tm_frame['PART_TYPE'].str.contains('Formul', regex=False)),
                             "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
        else:
            tm_frame['dataload_id'] = DI
        tm_frame_merged = pd.merge(tm_frame, new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'],
                                   how='left')
        help.excel(tm_frame, 'tm_frame_test1.0')
        store_data(tm_frame, 'a_tm_frame', key)
        # parsing the DataFrame in json format. 
        json_records = tm_frame_merged.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'testMethods': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def mastermatchingapi(request):
    # DESCRIPTION: to view product web page in UI
    # INPUTS:
    #     selection from web UI to start this view funtion
    # OUTPUTS:
    #     to display master match
    # NOTES: <any caveats to running of this script>
    # REVISION HISTORY
    # Name            Date         Reason       Github Commit
    # Siraz           Oct-2021     created       None
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN Master Matching ***")
        # Post API result
        result = json.loads(request.body)
        tm_frame = pd.DataFrame(result)
        print(tm_frame)
        # Split type approval
        typeApprove = help.read_pickle_dataframe('typeApprove')
        changeRequestID = help.read_pickle_dataframe('changeRequestID')
        rand = help.read_pickle_dataframe('rand')
        qs = ATmFrame.objects.all()
        tm_frame = read_frame(qs)
        qs1 = ANewArr.objects.all()
        new_arr = read_frame(qs1)
        # qs2 = AMasterMatchStore.objects.all()
        # master_match_old = read_frame(qs2)
        DI = tm_frame['dataload_id'].iloc[0]
        print(tm_frame.loc[:0, 'dataload_id'])
        tm_list = [x['TestMethodID'] for x in result if type(x) == dict]
        joinindex_list = [x['JoinIndex'] for x in result if type(x) == dict]
        joinkey_list = [x['JoinKey'] for x in result if type(x) == dict]
        dataload_id_list = [x['dataload_id'] for x in tm_frame if type(x) == dict]
        # master_match_old = master_match_old.loc[(master_match_old['dataload_id'].isin(dataload_id_list))]
        # print(master_match_old)
        # if not(master_match_old.empty):
        #     json_records = master_match_old.reset_index().to_json(orient ='records') 
        #     data = [] 
        #     data = json.loads(json_records) 
        #     context = {'master_match': data} 
        #     print('direct pull')
        #     return JsonResponse(context)
        # should we still be using this here?
        tm_frame = tm_frame.loc[
            (tm_frame['TestMethodID'].isin(tm_list)) & (tm_frame['JoinIndex'].isin(joinindex_list)) & (
                tm_frame['JoinKey'].isin(joinkey_list))]
        new_arr = new_arr.loc[(new_arr['index1'].isin(joinindex_list)) & (new_arr['S_GCAS'].isin(joinkey_list))]
        # extract dataload ID

        # Method Matching 
        # Make All Matches and output excel/UI to user
        tm_match_keys = me.tm_match_main(tm_frame, product_api_call_list)
        # MASTER MATCHES
        # Stages Master Match Frame for output to user in UI - No Backend Output/Input
        master_match = me.master_match_stage(tm_match_keys)
        if (typeApprove):
            tm_match_keys['dataload_id'] = np.where((tm_match_keys['Part Type'].str.contains('Packag')),
                                                    "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where(
                    (tm_match_keys['Part Type'].str.contains('Raw Material', regex=False)),
                    "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand),
                    np.where((tm_match_keys['Part Type'].str.contains('Formul', regex=False)),
                             "DL_{0}_{1}_{2}".format(changeRequestID, 'FP', rand), '')))
        else:
            tm_match_keys['dataload_id'] = DI
            master_match['dataload_id'] = DI
        tm_match_keys.rename(
            columns={'Part GCAS': 'part_gcas', 'Part Type': 'part_type', 'Part Description': 'part_description',
                     'Incoming Method ID': 'incoming_method_id',
                     'Incoming Reportable Parameter': 'incoming_reportable_parameter', 'Approve Match': 'approve_match',
                     'Existing Method ID': 'existing_method_id',
                     'Existing Reportable Parameter': 'existing_reportable_parameter', 'Method GCAS': 'method_gcas'},
            inplace=True)
        master_match.rename(columns={'Incoming Method ID': 'incoming_method_id',
                                     'Incoming Reportable Parameter': 'incoming_reportable_parameter',
                                     'Approve Match': 'approve_match', 'Existing Method ID': 'existing_method_id',
                                     'Existing Reportable Parameter': 'existing_reportable_parameter',
                                     'Method GCAS': 'method_gcas'}, inplace=True)
        store_data(master_match, 'a_master_match_store', key)
        store_data(tm_match_keys, 'a_method_match_store', key)
        store_data(tm_frame, 'a_tm_frame', key)
        store_data(new_arr, 'a_new_arr', key)
        # Dataframe in Json format
        # parsing the DataFrame in json format. 
        json_records = master_match.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'master_match': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def matchingapi(request):
    # DESCRIPTION: to view product web page in UI
    # INPUTS:
    #     select product from web UI to start this view funtion
    # OUTPUTS:
    #     to display product details page using excel files created from MD tool
    # NOTES: <any caveats to running of this script>
    # REVISION HISTORY
    # Name            Date         Reason       Github Commit
    # Siraz           May-2021     created       None
    # Siraz           Oct-2021     updated       Added new columns for match frame
    # ---------------------------------------------------------------------------
    try:
        print("***  Begins Method matching ***")
        # Post API result
        result = json.loads(request.body)
        master_match_ui = pd.DataFrame(result)
        master_match_ui['approve_match'] = 'Y'

        # if no master matches are provided in UI, instantiate DF with necessary columns for subsequent transformations
        if (master_match_ui.empty):
            master_match_ui = pd.DataFrame(
                columns=['source_label_s_field', 'incoming_method_id', 'incoming_reportable_parameter', 'approve_match',
                         'existing_method_id', 'existing_reportable_parameter', 'method_gcas', 'MASTER_GCAS',
                         'MASTER_VERSION'])

        print(master_match_ui)

        # Split type approval
        typeApprove = help.read_pickle_dataframe('typeApprove')
        changeRequestID = help.read_pickle_dataframe('changeRequestID')
        qs = ATmFrame.objects.all()
        tm_frame = read_frame(qs)
        qs2 = AMasterMatchStore.objects.all()
        master_match = read_frame(qs2)
        master_match = master_match.loc[~(master_match['approve_match'] == 'Y')]
        master_match = pd.concat([master_match, master_match_ui], ignore_index=True)
        store_data(master_match_ui, 'a_master_match_store', key)
        qs4 = AMethodMatchStore.objects.all()
        tm_match_keys = read_frame(qs4)
        # DI = tm_frame['dataload_id'].iloc[0]
        # rename columns as per transformation in backend
        tm_match_keys.rename(
            columns={'part_gcas': 'Part GCAS', 'part_type': 'Part Type', 'part_description': 'Part Description',
                     'incoming_method_id': 'Incoming Method ID',
                     'incoming_reportable_parameter': 'Incoming Reportable Parameter', 'approve_match': 'Approve Match',
                     'existing_method_id': 'Existing Method ID',
                     'existing_reportable_parameter': 'Existing Reportable Parameter', 'method_gcas': 'Method GCAS'},
            inplace=True)
        master_match_ui.rename(columns={'incoming_method_id': 'Incoming Method ID',
                                        'incoming_reportable_parameter': 'Incoming Reportable Parameter',
                                        'approve_match': 'Approve Match', 'existing_method_id': 'Existing Method ID',
                                        'existing_reportable_parameter': 'Existing Reportable Parameter',
                                        'method_gcas': 'Method GCAS'}, inplace=True)
        tm_match_keys = me.master_match_exec(master_match_ui, tm_match_keys)
        tm_match_keys.rename(
            columns={'Part GCAS': 'part_gcas', 'Part Type': 'part_type', 'Part Description': 'part_description',
                     'Incoming Method ID': 'incoming_method_id',
                     'Incoming Reportable Parameter': 'incoming_reportable_parameter', 'Approve Match': 'approve_match',
                     'Existing Method ID': 'existing_method_id',
                     'Existing Reportable Parameter': 'existing_reportable_parameter', 'Method GCAS': 'method_gcas'},
            inplace=True)
        # Save dataframe to db
        # store_data(tm_frame, 'a_tm_frame_intermediate', key)
        # store_data(matches, 'a_match_frame_mm', key)
        store_data(tm_match_keys, 'a_method_match_store', key)
        # parsing the DataFrame in json format. 
        json_records = tm_match_keys.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'match_store': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def masterReviewapi(request):
    try:
        print("*** BEGIN Master SME REVIEW ***")
        result = json.loads(request.body)
        tm_match_keys_ui = pd.DataFrame(result)
        tm_match_keys_ui['approve_match'] = 'Y'
        print(tm_match_keys_ui)
        qs = ATmFrame.objects.all()
        tm_frame = read_frame(qs)
        qs2 = AMethodMatchStore.objects.all()
        tm_match_keys = read_frame(qs2)
        # tm_match_keys.rename(columns= {'source_label_s_field':'Source Label(s)','part_gcas':'Part GCAS','part_type':'Part Type','part_description':'Part Description', 'incoming_method_id':'Incoming Method ID','incoming_reportable_parameter':'Incoming Reportable Parameter', 'approve_match':'Approve Match','existing_method_id':'Existing Method ID', 'existing_reportable_parameter':'Existing Reportable Parameter', 'method_gcas':'Method GCAS'},inplace=True)
        qs3 = ANewArr.objects.all()
        new_arr = read_frame(qs3)
        # qs4 = AMasterReviewFrame.objects.all()
        # master_tmrev = read_frame(qs4)
        # if not master_tmrev.empty:
        #     json_records = master_tmrev.reset_index().to_json(orient ='records') 
        #     data = [] 
        #     data = json.loads(json_records) 
        #     context = {'master_review': data} 
        #     return JsonResponse(context)
        tm_match_keys = tm_match_keys.loc[~(tm_match_keys['approve_match'] == 'Y')]
        tm_match_keys = pd.concat([tm_match_keys, tm_match_keys_ui], ignore_index=True)
        tm_match_keys_ui.rename(
            columns={'part_gcas': 'Part GCAS', 'part_type': 'Part Type', 'part_description': 'Part Description',
                     'incoming_method_id': 'Incoming Method ID',
                     'incoming_reportable_parameter': 'Incoming Reportable Parameter', 'approve_match': 'Approve Match',
                     'existing_method_id': 'Existing Method ID',
                     'existing_reportable_parameter': 'Existing Reportable Parameter', 'method_gcas': 'Method GCAS'},
            inplace=True)
        store_data(tm_match_keys_ui, 'a_method_match_store_ui', key)
        tm_match_keys.rename(
            columns={'part_gcas': 'Part GCAS', 'part_type': 'Part Type', 'part_description': 'Part Description',
                     'incoming_method_id': 'Incoming Method ID',
                     'incoming_reportable_parameter': 'Incoming Reportable Parameter', 'approve_match': 'Approve Match',
                     'existing_method_id': 'Existing Method ID',
                     'existing_reportable_parameter': 'Existing Reportable Parameter', 'method_gcas': 'Method GCAS'},
            inplace=True)
        DI = tm_frame['dataload_id'].iloc[0]
        if (me.populate_matches(tm_match_keys_ui) == 'MatchingError'):
            return JsonResponse(
                {'MatchingError': '! ERROR: The Test Method, Parameter combinations below do not exist in MDPS !'})
        else:
            help.excel(tm_match_keys, '55.whatis tm_match_keys before in pop')
            matches, match_all = me.populate_matches(tm_match_keys)
            help.excel(matches, '55.whatis matches before in pop')
            help.excel(match_all, '55.whatis match_all before in pop')
            # Attaches new_arr, adds source_label to tm_frame, tags matches
            matches, tm_frame = me.attach_new_arr(matches, tm_frame, new_arr, match_all)
            help.excel(matches, '55.whatis matches before in pop after newarr')
            help.excel(tm_frame, '55.whatis tm_frame before in pop after newarr')
            print(str(len(matches)), 'MATCHES:\n')
            # add source label

            tm_frame.loc[((tm_frame['source_label_s_field'].str.lower().str.contains('vendor data',
                                                                                     regex=True))), 'isVendorMethod'] = True
            matches.loc[((matches['source_label_s_field'].str.lower().str.contains('vendor data',
                                                                                   regex=True))), 'isVendorMethod'] = True
            tm_frame.loc[(~(tm_frame['source_label_s_field'].str.lower().str.contains('vendor data',
                                                                                      regex=True))), 'isVendorMethod'] = False
            matches.loc[(~(matches['source_label_s_field'].str.lower().str.contains('vendor data',
                                                                                    regex=True))), 'isVendorMethod'] = False

            tm_frame.loc[((tm_frame['isVendorMethod'] == True) & (tm_frame['isInternalMethod'] == True) & (
                    tm_frame['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro,Vendor Data'
            tm_frame.loc[((tm_frame['isVendorMethod'] == True) & (tm_frame['isInternalMethod'] == True) & (
                    tm_frame['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical,Vendor Data'
            tm_frame.loc[((tm_frame['isVendorMethod'] == False) & (tm_frame['isInternalMethod'] == True) & (
                    tm_frame['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical'
            tm_frame.loc[((tm_frame['isVendorMethod'] == False) & (tm_frame['isInternalMethod'] == True) & (
                    tm_frame['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro'
            tm_frame.loc[((tm_frame['isVendorMethod'] == True) & (
                    tm_frame['isInternalMethod'] == False)), 'source_label_s_field'] = 'Vendor Data'

            # matches.loc[((matches['isVendorMethod'] == True) & (matches['isInternalMethod'] == True) & (matches['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro,Vendor Data'
            # matches.loc[((matches['isVendorMethod'] == True) & (matches['isInternalMethod'] == True) & (matches['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical,Vendor Data'
            # matches.loc[((matches['isVendorMethod'] == False)& (matches['isInternalMethod'] == True) & (matches['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical'
            # matches.loc[((matches['isVendorMethod'] == False)& (matches['isInternalMethod'] == True) & (matches['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro'
            # matches.loc[((matches['isVendorMethod'] == True) & (matches['isInternalMethod'] == False)), 'source_label_s_field'] = 'Vendor Data'

            # Master tm_frame review
            master_tmrev = tmt.master_tmrev_stage(tm_frame)
            help.excel(master_tmrev, 'master_tmrev-test13.0')
            store_data(master_tmrev, 'a_master_review_frame', key)
            store_data(tm_frame, 'a_tm_frame_intermediate', key)
            store_data(matches, 'a_match_frame_mm', key)
            # parsing the DataFrame in json format. 
            json_records = master_tmrev.reset_index().to_json(orient='records')
            data = []
            data = json.loads(json_records)
            context = {'master_review': data}
            return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def reviewapi(request):
    # DESCRIPTION: this API helps user to add, remove and modify TM & param IDs from UI
    # INPUTS:  
    #     tm_frame, prod frame, model matched and also related data
    # OUTPUTS:   
    #     saves staging table dataframes to views class
    # NOTES: <any caveats to running of this script>  
    # REVISION HISTORY  
    # Name            Date                  Reason    Github Commit  
    # Siraz           July - 2021          Updated
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN SME MAIN REVIEW ***")
        # Split type approval
        typeApprove = help.read_pickle_dataframe('typeApprove')
        changeRequestID = help.read_pickle_dataframe('changeRequestID')
        rand = help.read_pickle_dataframe('rand')
        # Load Result from Frontend
        result = json.loads(request.body)
        master_tmrev = pd.DataFrame(result)
        master_tmrev['approve_match'] = 'Y'
        if not master_tmrev.empty:
            store_data(master_tmrev, 'a_master_review_frame', key)
        # qs = AMasterReviewFrame.objects.all()
        # master_tmrev = read_frame(qs)
        qs = ATmFrameIntermediate.objects.all()
        tm_frame = read_frame(qs)
        qs1 = ATmFrameReview.objects.all()
        main_tmrev = read_frame(qs1)
        # if not main_tmrev.empty:
        #     new_json = main_tmrev.to_json(orient = 'records')
        #     request.session['tm_frame_review'] = new_json
        #     json_records = main_tmrev.reset_index().to_json(orient ='records') 
        #     data = [] 
        #     data = json.loads(json_records) 
        #     context = {'review_frame': data} 
        #     return JsonResponse(context)
        # tm_list = [x['incoming_method_id'] for x in result if type(x) == dict]
        # tm_frame = tm_frame[tm_frame['TestMethodID'].isin(tm_list)]
        # master_tmrev = master_tmrev[master_tmrev['TestMethodID'].isin(tm_list)]
        DI = tm_frame['dataload_id'].iloc[0]
        # Remove columns and duplicates to create the output for tmrev main page
        main_tmrev = tmt.main_tmrev_stage(tm_frame)

        # if typeApprove:
        #     tm_frame['dataload_id'] = np.where((tm_frame['PART_TYPE'].str.contains('Packag')), "DL_{0}_{1}_{2}".format(changeRequestID, 'PKG', rand), np.where((tm_frame['PART_TYPE'].str.contains('Raw Material', regex=False)), "DL_{0}_{1}_{2}".format(changeRequestID, 'RM', rand), np.where((tm_frame['PART_TYPE'].str.contains('Formul', regex=False)), "DL_{0}_{1}".format(changeRequestID, 'FP', rand), '')))
        # else:
        #     tm_frame['dataload_id'] = DI
        store_data(main_tmrev, 'a_tm_frame_review', key)
        # tm_frame = tm_frame.drop_duplicates(['TestMethodID', 'PLVariant', 'ParameterListID', 'Parameter_Consumable_Instrument'])
        # parsing the DataFrame in json format. 
        json_records = main_tmrev.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'review_frame': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def modelassignapi(request):
    # DESCRIPTION: this API helps user to add, remove and modify model names ie WorkItemIds from UI
    # INPUTS:  
    #     match frame for matching models
    # OUTPUTS:   
    #     saves staging table dataframes to views class
    # NOTES: <any caveats to running of this script>  
    # REVISION HISTORY  
    # Name            Date                  Reason    Github Commit  
    # Siraz           June - 2021          Updated
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN MODEL ASSIGN ***")
        # Split type approval
        typeApprove = help.read_pickle_dataframe('typeApprove')
        # Load Result from Frontend
        result = json.loads(request.body)
        main_tmrev = pd.DataFrame(result)
        # store_data(main_tmrev, 'a_tm_frame_review', key)
        # extract dataload ID
        # tm_list = [x['TestMethodID'] for x in result if type(x) == dict]
        qs = ANewArr.objects.all()
        new_arr = read_frame(qs)
        qs1 = AMasterReviewFrame.objects.all()
        master_tmrev = read_frame(qs1)
        qs1 = ATmFrameIntermediate.objects.all()
        tm_frame = read_frame(qs1)
        # tm_frame = tm_frame[tm_frame['TestMethodID'].isin(tm_list)]
        # qs2 = ATmFrameReview.objects.all()
        # main_tmrev = read_frame(qs2)
        tm_frame = tmt.master_tmrev_exec(tm_frame, master_tmrev, main_tmrev)

        # DI = tm_frame['dataload_id'].iloc[0]
        # if (tmt.tmid_verify(tm_frame) == 'Error_DuplicateIDs'):
        #    return JsonResponse ({'Error_DuplicateIDs': 'Test Method IDs are already in use. \n Please either rename the Test Method on the previous page or remove existing Parameter Lists from NEXUS'})
        # store_data(tm_frame, 'a_tm_frame', key)
        tm_frame_for_model_match = tmt.model_match_prepper(tm_frame, new_arr)
        # perform model matching
        tm_frame_model_matched = tmt.model_matching_main(tm_frame_for_model_match, ev, help, wi_list='', ui=False)
        # tm_frame_model_matched = tm_frame_model_matched.loc[:,~tm_frame_model_matched.columns.duplicated()]
        help.excel(tm_frame_model_matched, 'tm_frame_model_matched-check1')
        store_data(tm_frame_for_model_match, 'a_tm_frame_for_model_match', key)

        tm_frame_model_matched = tm_frame_model_matched.drop(['WORKITEMDESCARRAY'], axis=1)

        # should store

        tm_frame_notna = tm_frame_model_matched['WORKITEMID'].notna()

        tm_frame_nonDup = ~tm_frame_model_matched['TestMethodID'].duplicated()
        tm_frame_model_matched = tm_frame_model_matched[tm_frame_notna & tm_frame_nonDup]
        tm_frame_new = tm_frame_model_matched.drop_duplicates(['WORKITEMID', 'TestMethodID'])
        if not tm_frame_new.empty:
            store_data(tm_frame_new, 'a_tm_frame_model_matched', key)
        # Extract selected products and methods
        # Should pull all JoinKey, JoinIndex
        # parsing the DataFrame in json format. 
        json_records = tm_frame_new.to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'model_frame': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def transformapi(request):
    # DESCRIPTION: performs all steps after user intervention is completed to create
    #  the staging tables that are prepared for load to LVS
    # INPUTS:  
    #     selected Raw and Intermediate product GCAS's
    # OUTPUTS:   
    #     saves staging table dataframes to views class
    # NOTES: <any caveats to running of this script>  
    # REVISION HISTORY

    # Name            Date                  Reason    Github Commit  
    # Patrick Bray    January-12-2021       created   None
    # Siraz           June - 2021          Updated
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN TRANSFORMATION ***")
        # Load Result from Frontend
        result = json.loads(request.body)
        tm_frame_model_matched_ui = pd.DataFrame(result[:-1])
        if not tm_frame_model_matched_ui.empty:
            store_data(tm_frame_model_matched_ui, 'a_tm_frame_model_matched', key)
        load_boolean = result.pop(-1)
        print('***LOAD BOOLEAN = ', load_boolean, '***')
        tmp_list = result[:-1]
        WI_frame = pd.DataFrame(result)

        # tm_list = [x['TestMethodID'] for x in result if type(x) == dict]
        # WI = help.generate_unique_sql_string(WI_frame['WORKITEMID'],sep=',', are_strings=True)
        # Load saved data
        df_componentEquivalents = help.read_pickle_dataframe('df_componentEquivalents')
        gcas_str = help.read_pickle_dataframe('gcas_str')
        site_code_str = help.read_pickle_dataframe('site_code_str')
        cat_check = help.read_pickle_dataframe('cat_check')
        categoryid = help.read_pickle_dataframe('categoryid')
        LongDescription = help.read_pickle_dataframe('LongDescription')
        changeRequestID = help.read_pickle_dataframe('changeRequestID')
        DepartmentID = help.read_pickle_dataframe('DepartmentID')
        cr_frame = help.read_pickle_dataframe('cr_frame')
        gcas_str = ' '.join(gcas_str)
        site_code_str = ' '.join(site_code_str)
        site_code = site_code_str[0] if (type(site_code_str) == 'list') else site_code_str
        # Load data from models/ mssql database
        units_dict = units_pull()
        qs = ANewArr.objects.all()
        new_arr = read_frame(qs)
        qs1 = AProdFrame.objects.all()
        prod_frame = read_frame(qs1)
        qs2 = AMatchFrameMm.objects.all()
        match_frame = read_frame(qs2)
        qs2 = ATmFrameIntermediate.objects.all()
        tm_frame = read_frame(qs2)
        qs3 = ATmFrameModelMatched.objects.all()
        # choice needs matches added to it
        if not tm_frame_model_matched_ui.empty:
            tm_frame_model_matched = tmt.choice_model_ex(tm_frame_model_matched_ui, new_arr)
            tm_frame = tmt.model_match_method_recovery(tm_frame_model_matched, tm_frame)
            help.excel(tm_frame, 'tm_frame-aft choice md')
            # tm_frame = tm_frame.drop(['CALCRULE', 'WORKITEMITEMRULE', 'WORKITEMDESCARRAY'], axis=1)
            # store_data(tm_frame, 'a_tm_frame_final_1', key)
            # reorder columns

            # hardcode blank values
            tm_frame = tmt.tm_hardcoder(tm_frame)
            # enforce uniformity across the refkey
            # tm_frame = tmt.refkey_uniformity(tm_frame)
            # enforce uniformity across the parameterlist description (accounts for changes to PL Variant from models / TEKO)
            tm_frame = tmt.parameterlistdesc_uniformity(tm_frame)
            # manage PLSequence creation
            tm_frame = tmt.create_PLSequence(tm_frame)
        # assign verions
        tm_frame = tmt.version_assign(tm_frame)

        order_tm = ['TestMethodID', 'TestMethodDesc', 'TestMethodVersionID', 'RefKey', 'Department',
                    'ProductCategoryPlatform', 'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence',
                    'ParameterListID', 'ParameterListDesc', 'ParamListVersionID', 'Cancellable', 'Modifiable',
                    'IntegratedInstrumentType', 'InstrumentModel', 'ParamSequence', 'Parameter_Consumable_Instrument',
                    'SuggestedParameter', 'ParameterDesc', 'ParameterType', 'DataType', 'Replicates', 'TMAttribute',
                    'Units', 'RefType', 'Reportable', 'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue',
                    'InstrumentFieldID', 'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest',
                    'SeparateContainersperRepeat', 'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest',
                    'Refsys', 'frame', 'isCharacterDuplicate', 'isVendorMethod', 'isInternalMethod',
                    'source_label_s_field', 'isTEKOPartner', 'match_bool', 'orig_datatype', 'orig_TestMethodID',
                    'orig_Param_Cons_ins', 'orig_TestMethodDesc', 'orig_RefKey', 'orig_RefSys', 'GeneratedTMID',
                    'GeneratedTMID2', 'MASTER_GCAS', 'MASTER_VERSION', 'WORKITEMID', 'JoinIndex', 'JoinKey',
                    'WORKITEMITEMID', 'REPEATCOUNT', 'WORKITEMITEMRULE', 'LIMITRULEID', 'LIMITRULEVERSIONID',
                    'S_PARAMLISTTYPE', 'DISPLAYUNITS', 'DISPLAYFORMAT', 'TRANSFORMRULE', 'MM_MatchID',
                    'WORKITEM_FORCENEW', 'MODIFIABLEFLAG', 'WORKITEM_MANDATORY', 'QCB_VARIANTID', 'QCB_PARAMLISTID',
                    'isCharacterStillDuplicate', 'isMatchModel', 'CREATEWORKSHEETRULE', 'CREATELESRULE',
                    'U_DESCREENAUTOCALCSCOPE', 'PREFERREDDATAENTRYVIEW', 'U_ADJUSTREPEATCOUNTSCOPE',
                    'S_TRAININGREQFLAG', 'S_OVERRIDEALLOWEDFLAG', 'S_CANCELLABLEFLAG', 'P_CREATEWORKSHEETRULE',
                    'S_DEFAULTUSAGETIME', 'INC_INCUBATIONFLAG', 'P_TESTINGDEPARTMENTID', 'P_WORKAREADEPARTMENTID',
                    'P_AUTOASSIGNANALYSTID', 'P_AUTOASSIGNRULE', 'P_TESTINGLABTYPE', 'ENTRYSDCID',
                    'CALCRULEEDITABLEFLAG', 'UNCERTAINTYFUNCTION', 'UNCERTAINTYDISPLAYFORMAT', 'UNCERTAINTYMANAGEDFLAG',
                    'UNCERTAINTYASYMMETRICFLAG', 'UNCERTAINTYFUNCTIONUPPER', 'UNCERTAINTYDISPLAYFORMATUPPER',
                    'DISPLAYUNDERPARAMNAME', 'DISPLAYUNDERPARAMTYPE', 'MAPPINGPARAMID', 'MAPPINGPARAMTYPE',
                    'QCTRANSFERFLAG', 'EDITORSTYLEID', 'S_SHIPPABLEFLAG', 'TESTINGDEPARTMENTID', 'DUEDTOFFSET',
                    'DUEDTOFFSETTIMEUNIT', 'WORKAREADEPARTMENTID', 'AUTOASSIGNANALYSTID', 'AUTOASSIGNRULE',
                    'TESTINGLABTYPE']
        tm_frame = tm_frame.reindex(order_tm, axis=1)

        # CREATE TEST METHOD MATCH DATAFRAME USING EXISTING NEXUS LABVANTAGE TEST METHOD DATA

        tm_frame_match = tmt.tm_sm_transform(match_frame, product_api_call_list, help)
        # Print tm_new_arr+Matches - Dev/testing review output
        help.excel(
            pd.merge(tm_frame, new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'], how='left'),
            'tm_frame_new_arr+Matches')
        # PRODUCT VARIANT LOAD TABLES
        prod_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\prod_frame_view.csv')
        # tm_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\tm_frametest.csv')

        pv_frame, update_pv_frame, prod_frame = ps.pv_stage(new_arr, df_componentEquivalents, site_info.prod_version,
                                                            prod_frame, product_api_call_list, finished_product_list,
                                                            help, test, site_info,
                                                            key)
        help.excel(prod_frame, 'P-prod_frame')
        help.excel(pv_frame, 'P-pv_frame')
        help.excel(update_pv_frame, 'P-update_pv_frame')
        # REMOVE EXISTING NEXUS TEST METHODS FROM tm_frame
        ''' we do not want these test methods to be loaded, because they already exist, 
        these will be handled in match_frame for the specifications and sampling plans, 
        see tm_sm_transform '''
        indexNames = tm_frame[tm_frame['match_bool'] == 'T'].index
        # Delete these row indexes from dataFrame
        tm_frame.drop(indexNames, inplace=True)
        # OBTAIN EXTRA TABLES TO JOIN TO TEST METHODS
        if not tm_frame_model_matched_ui.empty:
            instrument_frame, reagent_frame, attribute_frame, param_limit_frame = tmt.extra_datframes_creator(ev,
                                                                                                              tm_frame)
        # CREATE SPECIFICATION INTERMEDIATE TABLE
        spec_frame = st.spec_transform(new_arr, tm_frame, help, test, site_info, key)
        help.excel(spec_frame, 'spec_frame_test11.0')
        if len(match_frame) > 0:
            # Create specs that attach to existing LV Test Methods/Parameter Lists
            spec_frame_match = st.spec_transform_sm(match_frame, help)
            # Merge those two dataframes together to create official specification intermediate frame
            spec_frame_merged = st.spec_merge(spec_frame, spec_frame_match)

        # CREATE SAMPLING PLAN INTERMEDIATE TABLE
        # create sampling plan dataframe that attaches to new methods

        sampling_plan_frame = spt.sp_transform(new_arr, tm_frame, spec_frame, product_api_call_list, help, test,
                                               site_info, key)
        # create sampling plan dataframe that attaches to existing methods in LV
        if len(match_frame) > 0:
            # only run this portion of the code if there are matches to process
            sampling_plan_frame_match = spt.sp_transform(match_frame, tm_frame_match, spec_frame_match,
                                                         product_api_call_list, help, test, site_info, key)
            # merge those two dataframes to create official sampling plan intermediate frame
            sampling_plan_frame_merged = spt.sp_merge(sampling_plan_frame, sampling_plan_frame_match, help)
            spec_frame = spec_frame_merged
            sampling_plan_frame = sampling_plan_frame_merged

        # REMOVE EXISTING RECORDS
        # Remove specifications already existings in LV system
        # spec_frame = ev.remove_existing_specs(spec_frame)
        # Remove sampling plans already existings in LV system
        # sampling_plan_frame = ev.remove_existing_sampling_plans(sampling_plan_frame)
        # remove existing LV test methods from the test method dataframe
        # we do not want these test methods to be loaded, because they already exist
        indexNames = tm_frame[tm_frame['match_bool'] == 'T'].index
        # Delete these row indexes from dataFrame
        tm_frame.drop(indexNames, inplace=True)

        # OUTPUT MERGED DATAFRAMES FOR TESTING
        spec_frame_new_arr = spec_frame.merge(new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'],
                                              how='left')
        sampling_plan_frame_new_arr = sampling_plan_frame.merge(new_arr, left_on=['JoinIndex', 'JoinKey'],
                                                                right_on=['index1', 'S_GCAS'], how='left')
        help.excel(spec_frame_new_arr, 'spec_frame_new_arr')
        help.excel(sampling_plan_frame_new_arr, 'sampling_plan_frame_new_arr')

        # TEST METHOD LOAD TABLES
        tms = TM_Load_Staging.TM_Load_Staging(help, test, site_info, key)
        if not tm_frame_model_matched_ui.empty:
            workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table = tms.tm_stage(
                tm_frame, units_dict, site_info.tm_version, help, test, site_info, key)
            instrument_frame_table = tms.instruments_stage(instrument_frame, help, test, site_info, key)
            reagent_frame_table = tms.reagents_stage(reagent_frame, help, test, site_info, key)
            attribute_frame_table = tms.attributes_stage(attribute_frame, help, test, site_info, key)
            # Add Report Group CoA Attributes to Parameter Lists
            attribute_frame_table = attribute_frame_table.append(
                tms.sdi_attributes_stage(tm_frame, help, test, site_info, key), ignore_index=True)

            help.excel(workitem_table, 'TM-workitem_table')
            help.excel(workitemitem_table, 'TM-workitemitem_table')
            help.excel(paramlist_table, 'TM-paramlist_table')
            help.excel(paramlistitem_table, 'TM-paramlistitem_table')
            help.excel(param_table, 'TM-param_table')
            help.excel(instrument_frame_table, 'TM-instrument_frame_table')
            help.excel(reagent_frame_table, 'TM-reagent_frame_table')
            help.excel(attribute_frame_table, 'TM-attribute_frame_table')

        # SPEC LOAD TABLES
        ss = Spec_Load_Staging.Spec_Load_Staging(help, test, site_info, key)
        spec_table, specrule_table, specparamitems_table, specparamlimits_table, speclimittype_table = ss.spec_stage(
            spec_frame, units_dict, site_info.spec_version, help, test, site_info, key)
        if not tm_frame_model_matched_ui.empty:
            param_limits_table = ss.param_limit_stage(param_limit_frame, help, test, site_info, key)
            help.excel(param_limits_table, 'SPEC-param_limits_table')
        help.excel(spec_table, 'SPEC-spec_table')
        help.excel(specrule_table, 'SPEC-specrule_table')
        help.excel(specparamitems_table, 'SPEC-specparamitems_table')
        help.excel(specparamlimits_table, 'SPEC-specparamlimits_table')
        help.excel(speclimittype_table, 'SPEC-speclimittype_table')

        # SAMPLING PLAN LOAD TABLES
        sps = SP_Load_Staging.SP_Load_Staging(help, test, site_info, key)
        samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table = sps.sp_stage(
            sampling_plan_frame, site_info.sp_version, product_api_call_list, help, test, site_info, key)
        help.excel(samplingplan_table, 'SP-samplingplan_table')
        help.excel(processstage_table, 'SP-processstage_table')
        help.excel(spdetail_table, 'SP-spdetail_table')
        help.excel(spitem_table, 'SP-spitem_table')
        help.excel(spdetailitem_table, 'SP-spdetailitem_table')

        # Create Review Data Before Load file for user
        help.create_review_file(pv_frame, prod_frame, tm_frame, new_arr, spec_frame_new_arr,
                                sampling_plan_frame_new_arr)

        # LOAD Verification
        if (tmver.load_verify(tm_frame.copy(), pv_frame.copy()) == 'Error_Unit_Supplier'):
            return JsonResponse({
                'Error_Unit_Suppler': '1. Test Method Violations found before Loading to Destination. DB \n Please contact a member of the Automation team to resolve. \n\n        2. Supplier Violations found before Loading to Destination DB. \n  See "Supplier Load Violation" output file, \n and add the supplier information from SAP as an Organization in NEXUS'})
        elif (tmver.load_verify(tm_frame.copy(), pv_frame.copy()) == 'Error_Supplier'):
            return JsonResponse({
                'Error_Supplier': 'There are Supplier load violations please review violation files in the Output Folder'})
        elif (tmver.load_verify(tm_frame.copy(), pv_frame.copy()) == 'Error_Unit'):
            return JsonResponse({
                'Error_Unit': 'Test Method Violations found before Loading to Destination DB \n Please contact a member of the Automation team to resolve \n Supplier Violations found before Loading to Destination DB \n See "Supplier Load Violation" output file, \n and add the supplier information from SAP as an Organization in NEXUS'})

        # Begin Load Process
        if load_boolean:
            print('*** BEGIN LOAD PIECE - 10 steps ***')
            # two print statements below were added by Yasir on 1/20
            print('here is the TM frame model matched UI variable:')
            print(tm_frame_model_matched_ui)
            if tm_frame_model_matched_ui.empty:
                print('*** Loads only Specs, Sampling Plans, Products & PV ***')
                workitem_table = pd.DataFrame(
                    columns=['WORKITEMID', 'WORKITEMDESC', 'WORKITEMTYPEFLAG', 'NOTES', 'AUDITSEQUENCE', 'TEMPLATEFLAG',
                             'CREATEDT', 'CREATEBY', 'CREATETOOL', 'MODDT', 'MODBY', 'MODTOOL', 'DUEDTOFFSET',
                             'DUEDTOFFSETTIMEUNIT', 'QUANTITY', 'QUANTITYUNITS', 'QUANTITYTYPE',
                             'CONTAINERSPERTESTFLAG', 'CONTAINERSPERREPEATFLAG', 'NUMREPEATS', 'DESTRUCTIVETESTFLAG',
                             'REUSECONTAINERFLAG', 'CREATEWORKSHEETRULE', 'ACTIVEFLAG', 'WORKITEMVERSIONID',
                             'CREATELESRULE', 'U_PROCEDURESOURCE', 'U_PROCEDURENUMBER', 'TESTINGLABTYPE',
                             'U_DESCREENAUTOCALCSCOPE', 'WORKITEMUSEFLAG'])
                paramlist_table = pd.DataFrame(
                    columns=['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID', 'LIMITRULEID', 'LIMITRULEVERSIONID',
                             'APPROVALTYPEID', 'PARAMLISTDESC', 'MODIFIABLEFLAG', 'AUDITSEQUENCE', 'CREATEDT',
                             'CREATEBY', 'CREATETOOL', 'MODDT', 'MODBY', 'MODTOOL', 'VERSIONSTATUS', 'S_PARAMLISTTYPE',
                             'S_TRAININGREQFLAG', 'S_OVERRIDEALLOWEDFLAG', 'S_INSTRUMENTTYPE', 'S_CANCELLABLEFLAG',
                             'S_INSTRUMENTMODEL', 'CREATEWORKSHEETRULE', 'ACTIVEFLAG', 'S_DEFAULTUSAGETIME',
                             'INC_INCUBATIONFLAG', 'TESTINGDEPARTMENTID', 'WORKAREADEPARTMENTID', 'AUTOASSIGNANALYSTID',
                             'AUTOASSIGNRULE', 'TESTINGLABTYPE'])

            if cr_frame.empty:
                print('* Change Request API Load Begins *')
                changeRequestID = api_ld.cr_creation(LongDescription, DepartmentID, key, logger)
                print("changeRequestID :", changeRequestID)
                print("longDescription :", LongDescription)
                print("Department :", DepartmentID)
            # the "not" was added by Yasir on 1/20
            if not tm_frame_model_matched_ui.empty:
                print('* 1. Param List API Load Begins *')
                api_ld.paramlist_load(paramlist_table, param_table, paramlistitem_table, param_limits_table, help, key,
                                      logger)
            # the "not" was added by yasir on 1/20
            if not tm_frame_model_matched_ui.empty:
                print("-----------------------------------")
                print('* 2. Test Method API Load Begins *')
                api_ld.workitem_load(workitem_table, workitemitem_table, instrument_frame_table, reagent_frame_table,
                                     attribute_frame_table, help, key, logger)

            print("-----------------------------------")
            print('* 3. Spec API Load Begins *')
            api_ld.spec_load(spec_table, specrule_table, specparamitems_table, specparamlimits_table,
                             speclimittype_table, help, key, logger)

            print("-----------------------------------")
            print('* 4. Sampling Plan API Load Begins *')
            api_ld.samplingplan_load(samplingplan_table, processstage_table, spdetail_table, spitem_table,
                                     spdetailitem_table, help, key, logger)
            # the "not" was added by yasir on 1/20
            if not tm_frame_model_matched_ui.empty:
                print("-----------------------------------")
                print('* 5. QC Method API Load Begins *')
                api_ld.qcmethod_load(workitem_table, help, key, logger)

            print("-----------------------------------")
            print('* 6. Product API Load Begins *')
            api_ld.product_load(prod_frame, help, key, logger)

            print("-----------------------------------")
            print('* 7. Category API Load Begins *')
            if cat_check == 'Not Exist':
                api_ld.category_load(categoryid, help, key, logger)
            else:
                print('Category already present')

            print("-----------------------------------")
            print('* 8. Product Variant API Load Begins *')
            api_ld.prodvariant_load(pv_frame, update_pv_frame, categoryid, help, key, logger)

            print("-----------------------------------")
            print('* 9. CMT Load Begins *')
            api_ld.cmt_load(samplingplan_table, spec_table, workitem_table, paramlist_table, prod_frame, pv_frame,
                            update_pv_frame, site_code, categoryid, changeRequestID, help, key, logger)
            # the "not" was added by yasir 1/20
            if not tm_frame_model_matched_ui.empty:
                print("-----------------------------------")
                print('* 10. LES Worksheet Template API *')
                api_ld.lesworksheet_load(workitem_table, help, key, logger)

            print("-----------------------------------")
            print('* 11. Dataload Audit table update status')
            ADataload.objects.filter(dataload_id='CR-0321-00024').update(dataload_status='Completed')

            print('*** End Load ***')

        # parsing the DataFrame in json format. 
        json_records = prod_frame.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'products': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def cmtCheckerApi(request):
    try:

        # loads input data json
        result = json.loads(request.body)
        if (result['ChangeRequest'] != ''):
            print(result['ChangeRequest'])

            # assign input ChangeRequest to a variable
            ChangeRequest = result['ChangeRequest']

            # assign data quality check bool to a variable
            dq_chk = result['dqValue']
            print('***DQ Check BOOLEAN = ', dq_chk, '***')

            # instantiate cmt checker class
            cmt = cmt_checker_main()

            # run checks based on inputs
            summary_frame = cmt.cmt_checker_main(ChangeRequest, dq_chk)

            # new_json = summary_frame.to_json(orient = 'records')
            # request.session['summary_frame'] = new_json

            # convert summary frame of checks back to json for output
            json_records = summary_frame.reset_index().to_json(orient='records')

            # wrap json results in variable 'data', and outputs as 'context' in JsonResponse
            data = []
            data = json.loads(json_records)
            context = {'summary': data}
            return JsonResponse(context)
        else:
            print("Invalid CR")
            response = HttpResponse(json.dumps("Invalid CR"), content_type="application/json")
            response.status_code = 204
            return response
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        # logger.exception('Exception', exc_info = True)
        # logger.error("Error Found", exc_info =  True)
        print('response_data:', response_data)
    return response


@csrf_exempt
def dataloadapi(request):
    # DESCRIPTION: Displays Dataload Audit table
    # INPUTS:  
    #     fetch Dataload audit table from mssql DB
    # OUTPUTS:   
    #     output Dataload table
    # NOTES: <any caveats to running of this script>  
    # REVISION HISTORY  
    # Name         Date               Reason    Github Commit  
    # Siraz        Sep-2021           created   None
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN DataLoad Audit Table Fetch ***")
        qs = ADataload.objects.all()
        dl_frame = read_frame(qs)
        new_json = dl_frame.to_json(orient='records')
        request.session['dl_frame'] = new_json
        # parsing the DataFrame in json format. 
        json_records = dl_frame.reset_index().to_json(orient='records')
        data = []
        data = json.loads(json_records)
        context = {'dataload': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def savedataapi(request):
    # DESCRIPTION: Displays Dataload Audit table
    # INPUTS:  
    #     fetch Dataload audit table from mssql DB
    # OUTPUTS:   
    #     output Dataload table
    # NOTES: <any caveats to running of this script>  
    # REVISION HISTORY  
    # Name         Date               Reason    Github Commit  
    # Siraz        Sep-2021           created   None
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN Data save for Audit Table ***")
        result = json.loads(request.body)
        a_dataload = pd.DataFrame(result)
        print(a_dataload)
        store_data(a_dataload, 'a_dataload', key)
        # qs = ADataload.objects.all()
        # dl_frame = read_frame(qs)
        # new_json = dl_frame.to_json(orient = 'records')
        # request.session['dl_frame'] = new_json
        # parsing the DataFrame in json format. 
        # json_records = dl_frame.reset_index().to_json(orient ='records') 
        # data = ['success'] 
        # data = json.loads(json_records) 
        context = {'dataload': 'success'}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response
