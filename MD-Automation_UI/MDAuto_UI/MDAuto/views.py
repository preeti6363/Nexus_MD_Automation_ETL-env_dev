from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib.auth.models import User
from rest_framework import viewsets, permissions
from . import serializers
import pandas as pd
import base64
from urllib.parse import urlencode
import urllib.parse
from lxml import etree
from urllib.parse import unquote
from MDAuto_UI.settings.config import Config
import re

pd.options.mode.chained_assignment = None
from django.http import JsonResponse
from MDAutomation_ETL import (Config_FPM, Extraction_Verification, helper_functions, Prod_Load_Staging, MD_Load_Key,
                              Specification_Transformation, Spec_Load_Staging, SamplingPlan_Transformation,
                              SP_Load_Staging, Category_Load_Staging)
from MDAutomation_ETL import (Site_Info, TestMethod_Transformation, TM_Load_Staging,
                              Matching_Engine,
                              TM_Template_Verification, TM_Template_Transformation, API_Load)
from django.views.decorators.csrf import csrf_exempt
import json
import logging
import traceback
import numpy as np
from .permissions import ReadOnly
from .models import (ADataload, MDAutoPost, TrnUnits, ACounter)
from .utils import store_data, store_data_append
from django_pandas.io import read_frame
from datetime import datetime
from nexus.connectors.nexus_db import (
    get_batch_types, 
    get_user_departments,
    get_latest_sampling_plan_record,
    get_latest_spec_records,
    get_pinned_spec_records,
    get_sampling_plan_linked_specs,
)
from nexus.permissions import format_site_access_denial
from MDAuto.saml_validator import get_ping_certificate, validate_saml_response, InvalidSignature

key = MD_Load_Key.MD_Load_Key.get_instance()
help = helper_functions.helper_functions()


def get_robot_users():
    """
    Configure ROBOT_USERS as a comma-separated list in .env (local) 
    Example: ROBOT_USERS=mfgtester600.im,mfgtester601.im,mfgtester602.im
    """
    raw = Config.get_credential('ROBOT_USERS') or ''
    return [u.strip().lower() for u in raw.split(',') if u.strip()]

logger = logging.getLogger()
site_info = Site_Info.Site_Info()
api_ld = API_Load.API_Load(help, site_info, key, logger)
ev = Extraction_Verification.Extraction_Verification(help, site_info, key)
tmt = TestMethod_Transformation.TestMethod_Transformation(help, site_info, key)
me = Matching_Engine.Matching_Engine(help, site_info, key, tmt, ev)
st = Specification_Transformation.Specification_Transformation(help, site_info, key)
spt = SamplingPlan_Transformation.SamplingPlan_Transformation(help, site_info, key)
cs = Category_Load_Staging.Category_Load_Staging(help, site_info, key)
ps = Prod_Load_Staging.Prod_Load_Staging(help, site_info, key)
tmtemp = TM_Template_Transformation.TM_Template_Transformation(help, site_info, key, ev, tmt)
tmver = TM_Template_Verification.TM_Template_Verification(help, site_info, key, ev, tmt, tmtemp)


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
        max_seq_value = 0
        if (counter_table.loc[counter_table['change_request_id'] == changeRequestID]['sequence'].isnull().max()):
            max_seq_value = 0
        else:
            max_seq_value = counter_table.loc[counter_table['change_request_id'] == changeRequestID]['sequence'].max()
        return max_seq_value
    except Exception as e:
        print('Exception', str(e))


def is_controlled_release(type_of_work):
    return str(type_of_work or '').strip().lower().startswith('gxp')


def get_expected_spec_ids(new_arr):
    if new_arr.empty:
        return []

    expected_spec_ids = []
    spec_lists = new_arr.apply(
        lambda row: help.spec_id_mods(
            row['S_APPLICATION'],
            row['S_TEST_GROUP'],
            row['S_GCAS'],
            row['FP_SITECODE'],
        ),
        axis=1,
    )

    for spec_list in spec_lists:
        if isinstance(spec_list, list):
            expected_spec_ids.extend(spec_id for spec_id in spec_list if spec_id)
        elif spec_list:
            expected_spec_ids.append(spec_list)

    return list(dict.fromkeys(expected_spec_ids))


def get_selected_finished_product_gcas(products):
    return [
        product['U_REFERENCEKEY']
        for product in products
        if isinstance(product, dict)
        and product.get('PRODUCTCLASSIFICATION') == 'Finished Product Part'
        and product.get('U_REFERENCEKEY')
    ]


def get_selected_spec_driving_gcas(products):
    return [
        product['U_REFERENCEKEY']
        for product in products
        if isinstance(product, dict)
        and product.get('PRODUCTCLASSIFICATION') != 'Finished Product Part'
        and product.get('U_REFERENCEKEY')
    ]


def resolve_sampling_plan_id(result, selected_finished_product_gcas):
    sampling_plan_id = str(result.get('SamplingPlanId') or '').strip()
    if sampling_plan_id:
        return sampling_plan_id

    site_code = str(result.get('SiteCode') or '').strip()
    if selected_finished_product_gcas and site_code:
        return f"{selected_finished_product_gcas[0]}_Common_{site_code}"

    return ''


def evaluate_skip_selection_flow(result, new_arr):
    sampling_plan_id = str(result.get('SamplingPlanId') or '').strip()
    if not sampling_plan_id:
        return {
            'skip_selection_flow': False,
            'skip_selection_reason': 'sampling_plan_id_not_provided',
        }

    expected_spec_ids = get_expected_spec_ids(new_arr)
    if not expected_spec_ids:
        return {
            'skip_selection_flow': False,
            'skip_selection_reason': 'no_expected_specifications',
        }

    sampling_plan_record = get_latest_sampling_plan_record(sampling_plan_id)
    if sampling_plan_record is None:
        return {
            'skip_selection_flow': False,
            'skip_selection_reason': 'sampling_plan_missing_or_invalid_status',
            'sampling_plan_id': sampling_plan_id,
            'expected_spec_ids': expected_spec_ids,
        }

    linked_specs = get_sampling_plan_linked_specs(
        sampling_plan_id,
        sampling_plan_record['SAMPLINGPLANVERSIONID'],
    )
    all_candidate_spec_ids = list(dict.fromkeys(list(linked_specs.keys()) + expected_spec_ids))
    spec_records = get_latest_spec_records(all_candidate_spec_ids)
    pinned_records = get_pinned_spec_records(linked_specs)
    green_spec_ids = []
    green_spec_versions = {}
    spec_statuses = {}
    for spec_id in all_candidate_spec_ids:
        linked_versions = linked_specs.get(spec_id, set())
        pinned_versions = [
            version_id for version_id in linked_versions
            if str(version_id).strip().isdigit()
            and (spec_id, str(version_id).strip()) in pinned_records
        ]
        if pinned_versions:
            green_spec_ids.append(spec_id)
            green_spec_versions[spec_id] = sorted(pinned_versions)
            spec_statuses[spec_id] = pinned_records[(spec_id, sorted(pinned_versions)[0])]['spec_status']
        elif 'C' in linked_versions and spec_id in spec_records:
            green_spec_ids.append(spec_id)
            green_spec_versions[spec_id] = [str(spec_records[spec_id]['spec_version_id'])]
            spec_statuses[spec_id] = spec_records[spec_id]['spec_status']

    missing_spec_ids = [
        spec_id for spec_id in all_candidate_spec_ids
        if spec_id not in spec_records and not any((spec_id, str(version_id).strip()) in pinned_records
                                                   for version_id in linked_specs.get(spec_id, set())
                                                   if str(version_id).strip().isdigit())
    ]
    unlinked_spec_ids = [spec_id for spec_id in all_candidate_spec_ids if not linked_specs.get(spec_id)]
    existing_spec_ids = [
        spec_id for spec_id in all_candidate_spec_ids
        if spec_id in spec_records or any((spec_id, str(version_id).strip()) in pinned_records
                                          for version_id in linked_specs.get(spec_id, set())
                                          if str(version_id).strip().isdigit())
    ]
    release_mode = 'controlled' if is_controlled_release(result.get('typeOfWorks')) else 'non-controlled'
    has_linked_existing_spec = bool(green_spec_ids)

    skip_selection_flow = has_linked_existing_spec
    if skip_selection_flow:
        skip_selection_reason = f'{release_mode}_requirements_met'
    else:
        skip_selection_reason = 'no_linked_existing_specifications'

    return {
        'skip_selection_flow': skip_selection_flow,
        'skip_selection_reason': skip_selection_reason,
        'release_mode': release_mode,
        'sampling_plan_id': sampling_plan_id,
        'sampling_plan_status': sampling_plan_record['SP_VERSIONSTATUS'],
        'sampling_plan_version_id': sampling_plan_record['SAMPLINGPLANVERSIONID'],
        'expected_spec_ids': all_candidate_spec_ids,
        'green_spec_ids': green_spec_ids,
        'existing_spec_ids': existing_spec_ids,
        'linked_spec_ids': list(linked_specs.keys()),
        'linked_existing_spec_ids': green_spec_ids,
        'missing_spec_ids': missing_spec_ids,
        'unlinked_spec_ids': unlinked_spec_ids,
        'unresolved_spec_ids': [spec_id for spec_id in all_candidate_spec_ids if spec_id not in green_spec_ids],
        'spec_statuses': spec_statuses,
        'green_spec_versions': green_spec_versions,
        'linked_spec_versions': {
            spec_id: sorted(version_id for version_id in version_ids if version_id)
            for spec_id, version_ids in linked_specs.items()
        },
    }


def get_skip_selection_source(new_arr, products):
    selected_finished_product_gcas = get_selected_finished_product_gcas(products)
    selected_spec_driving_gcas = get_selected_spec_driving_gcas(products)
    product_gcas = [product.get('U_REFERENCEKEY') for product in products if isinstance(product, dict)]
    selected_new_arr = new_arr[new_arr['S_GCAS'].isin(product_gcas)]
    spec_driving_source = selected_new_arr[
        (selected_new_arr['S_GCAS'].isin(selected_spec_driving_gcas))
        & (selected_new_arr['BAP_SAP_TYPE'] != 'FERT')
    ]
    if spec_driving_source.empty:
        return selected_new_arr[selected_new_arr['S_GCAS'].isin(selected_finished_product_gcas)]
    return spec_driving_source


def _sanitize_pickle_key_component(value):
    safe_value = str(value or '').strip()
    if not safe_value:
        raise ValueError('invalid_key_component')
    if len(safe_value) > 255:
        raise ValueError('invalid_key_component')
    if not re.fullmatch(r'[A-Za-z0-9._-]+', safe_value):
        raise ValueError('invalid_key_component')
    return safe_value


@csrf_exempt
def samplingplanshortcutcheckapi(request):
    try:
        result = json.loads(request.body)
        username = _sanitize_pickle_key_component(result.get('username'))
        if not username:
            return JsonResponse({'error': 'username_not_provided'}, status=400)

        selected_plan = help.read_pickle_dataframe(f'{username}.shortcut_product_api_call')
        if str(selected_plan.get('SamplingPlanId') or '').strip() != str(result.get('sampling_plan_id') or '').strip():
            return JsonResponse({'eligible': False, 'error': 'sampling_plan_selection_changed'}, status=409)
        source = help.read_pickle_dataframe(f'{username}.skip_selection_source')
        details = evaluate_skip_selection_flow(
            {'SamplingPlanId': result.get('sampling_plan_id')},
            source,
        )
        return JsonResponse({
            'eligible': details['skip_selection_flow'],
            'details': details,
        })
    except Exception:
        logger.exception('Sampling plan shortcut eligibility revalidation failed')
        return JsonResponse({'error': 'sampling_plan_shortcut_check_failed'}, status=400)


@csrf_exempt
def samplingplanshortcutloadapi(request):
    try:
        result = json.loads(request.body)
        username = _sanitize_pickle_key_component(result.get('username'))
        sampling_plan_id = str(result.get('sampling_plan_id') or '').strip()
        if not username or not sampling_plan_id:
            return JsonResponse({'error': 'shortcut_selection_not_provided'}, status=400)

        source = help.read_pickle_dataframe(f'{username}.skip_selection_source')
        details = evaluate_skip_selection_flow({'SamplingPlanId': sampling_plan_id}, source)
        if not details['skip_selection_flow']:
            return JsonResponse({
                'eligible': False,
                'details': details,
            }, status=409)

        product_api_call = help.read_pickle_dataframe(f'{username}.shortcut_product_api_call')
        if str(product_api_call.get('SamplingPlanId') or '').strip() != sampling_plan_id:
            return JsonResponse({'error': 'sampling_plan_selection_changed'}, status=409)
        product_load = help.read_pickle_dataframe(f'{username}.shortcut_product_load')[0]
        new_arr = help.read_pickle_dataframe(f'{username}.shortcut_new_arr')
        prod_frame = help.read_pickle_dataframe(f'{username}.shortcut_prod_frame')
        finished_product_list = help.read_pickle_dataframe(f'{username}.shortcut_finished_product')
        component_equivalents = help.read_pickle_dataframe(f'{username}.df_componentEquivalents')
        product_api_call['SamplingPlanId'] = sampling_plan_id
        product_api_call_list = [product_api_call]
        sampling_plan_frame = pd.DataFrame([{'SamplingPlanID': sampling_plan_id}])

        pv_frame, update_pv_frame, prod_frame, product_version = ps.pv_stage(
            new_arr,
            component_equivalents,
            site_info.prod_version,
            prod_frame,
            product_api_call_list,
            finished_product_list,
            sampling_plan_frame,
            help,
            site_info,
            key,
        )
        for variant_frame in (pv_frame, update_pv_frame):
            if not variant_frame.empty:
                variant_frame['SAMPLINGPLANID'] = sampling_plan_id
                # Blank (NULL in LV) means the variant always follows the Current sampling plan version
                variant_frame['SAMPLINGPLANVERSIONID'] = ''
                variant_frame['SPECID'] = ''

        loaded = bool(result.get('load_approval'))
        category_id = product_load['categoryid']
        change_request_id = product_load['changeRequestID']
        if loaded:
            if pd.DataFrame(product_load['cr_frame']).empty:
                change_request_id = api_ld.cr_creation(
                    product_load['LongDescription'], product_load['DepartmentID'], key, logger,
                )
                if not change_request_id:
                    raise RuntimeError('Change request creation failed')
            if not prod_frame.empty:
                api_ld.product_load(prod_frame, product_version, help, key, logger)
            if product_load['cat_check'] == 'Not Exist':
                api_ld.category_load(category_id, help, key, logger)
            if not pv_frame.empty or not update_pv_frame.empty:
                product_variant_loaded = api_ld.prodvariant_load(
                    pv_frame,
                    update_pv_frame,
                    category_id,
                    help,
                    key,
                    logger,
                    include_spec_links=False,
                )
                if not product_variant_loaded:
                    raise RuntimeError('Product variant API load failed')
            # Shortcut reuses the existing sampling plan/specs, so only product and product variant are linked to the CR
            api_ld.cmt_load(
                pd.DataFrame(columns=['S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID']),
                pd.DataFrame(columns=['SPECID', 'SPECVERSIONID']),
                pd.DataFrame(columns=['WORKITEMID', 'WORKITEMVERSIONID']),
                pd.DataFrame(columns=['PARAMLISTID', 'PARAMLISTVERSIONID', 'VARIANTID']),
                prod_frame.reindex(columns=['S_PRODUCTID', 'S_PRODUCTVERSIONID']),
                pv_frame.reindex(columns=[
                    'S_PRODVARIANTID', 'PRODUCTID', 'SAMPLINGPLANID', 'SUPPLIERADDRESSID', 'MANUFACTURERADDRESSID',
                ]),
                update_pv_frame.reindex(columns=['S_PRODVARIANTID', 'SAMPLINGPLANID']),
                product_load['site_code_str'],
                category_id,
                change_request_id,
                help,
                key,
                logger,
            )

        return JsonResponse({
            'loaded': loaded,
            'sampling_plan_id': sampling_plan_id,
            'sampling_plan_version_id': details['sampling_plan_version_id'],
            'change_request_id': change_request_id,
            'product_version': product_version.to_json(orient='records'),
        })
    except Exception:
        logger.exception('Sampling plan shortcut load failed')
        return JsonResponse({'error': 'sampling_plan_shortcut_load_failed'}, status=400)


class UserViewSet(viewsets.ModelViewSet):
    """
    Provides basic CRUD functions for the User model
    """
    queryset = User.objects.using('default').all()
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
        submitted_username = result['username']

        # Robot users bypass SSO — validate against the DB but skip PingID redirect
        robot_users = get_robot_users()
        if submitted_username.lower() in robot_users:
            username = ev.check_login(submitted_username)
            if username != 'Invalid':
                context = {'user': username, 'skip_sso': True}
                return JsonResponse(context)
            else:
                response_data = {'error': 'Invalid user'}
                response = HttpResponse(json.dumps(response_data), content_type="application/json")
                response.status_code = 400
                return response

        # Normal SSO flow
        username = ev.check_login(submitted_username)
        if (username != 'Invalid'):
            if (username.lower() == submitted_username.lower()):
                context = {'user': username, 'skip_sso': False}
                return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response


@csrf_exempt
def retaintemplate(request):
    try:
        retain_template = ev.get_retain_samples()
        json_records = retain_template.reset_index(drop=True).to_json(orient='records')
        data = json.loads(json_records)
        context = {'sample_template': data}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response

@csrf_exempt
def sampletemplates(request):
    templates = ev.get_sample_templates()
    return JsonResponse({'sample_templates': sorted(templates['S_SAMPLEID'].tolist())}, status=200)


@csrf_exempt
def batchtypes(request):
    batch_types = get_batch_types()
    return JsonResponse({"batch_types": sorted(batch_types)}, status=200)

@csrf_exempt
def homepage(request):
    data = request.body.decode('UTF-8')
    data = unquote(data)
    data = data.replace("SAMLResponse=", "")

    saml_data = base64.b64decode(data).decode('UTF-8')

    # Validate the SAML response signature against the PingID certificate
    # hosted in the Azure Blob Storage 'certs' container.
    # Set PING_CERT_BLOB in the environment / .env to override the blob name.
    try:
        cert_blob = Config.get_credential('PING_CERT_BLOB') or 'ping-signing.pem'
        cert_pem = get_ping_certificate(key.sa_account, key.sa_account_key, cert_blob)
        validate_saml_response(saml_data, cert_pem)
    except InvalidSignature as exc:
        logger.error('SAML signature validation failed: %s', exc)
        return HttpResponse('Unauthorized: invalid SAML signature', status=403)
    except Exception as exc:
        logger.error('SAML certificate fetch or validation error: %s', exc)
        return HttpResponse('Service unavailable: unable to validate SAML response', status=503)

    saml_xml = f'''{saml_data}'''
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    root = etree.fromstring(saml_xml, parser=parser)
    attributes = {}
    for attribute_element in root.xpath('//saml:Attribute',
                                        namespaces={'saml': 'urn:oasis:names:tc:SAML:2.0:assertion'}):
        attribute_name = attribute_element.get('Name')
        attribute_value = \
            attribute_element.xpath('saml:AttributeValue',
                                    namespaces={'saml': 'urn:oasis:names:tc:SAML:2.0:assertion'})[
                0].text
        attributes[attribute_name] = attribute_value

    result = urllib.parse.quote(attributes['shortname'])
    help.write_pickle_dataframe(data, f"""{attributes['shortname']}_{attributes['T-number']}.saml_token""")
    help.write_pickle_dataframe(data, f"""{attributes['shortname']}_{attributes['shortname']}.saml_token""")
    return redirect(f"""{key.redirect_url}/home?shortname={result}""")


@csrf_exempt
def getsamlresponseapi(request):
    result = json.loads(request.body)
    shortname = _sanitize_pickle_key_component(result.get('shortname'))
    userid = _sanitize_pickle_key_component(result.get('userid'))
    saml_response = help.read_pickle_dataframe(f"""{shortname}_{userid}.saml_token""")
    context = {'saml_response': saml_response}
    return JsonResponse(context)


@csrf_exempt
def productapi(request):
    # DESCRIPTION: to view product web page in UI
    # INPUTS:
    #     select product from web UI to start this view funtion
    # OUTPUTS:
    #     to display product details page using excel files created from MD tool
    # ---------------------------------------------------------------------------
    try:
        key = MD_Load_Key.MD_Load_Key.get_instance()
        result = json.loads(request.body)
        print("user selection", result)
        typeApprove = result['typeApprove']
        username = result['username']

        CRNew = result['CRCreate']
        CRExist = result['CRExist']
        if ((CRNew == None) | (CRNew == '')):
            CRNew = None
        if ((CRExist == None) | (CRExist == '')):
            CRExist = None
        gcas_list = []
        if (result['GCAS'] != None):
            for i in result['GCAS'].split(','):
                gcas_list.append(i)
            if (result['FpGCAS'] != []):
                for index in range(len(result['FpGCAS'])):
                    for x in result['FpGCAS'][index]:
                        gcas_list.append(result['FpGCAS'][index][x])
                        for i in gcas_list:
                            if (i == None):
                                gcas_list.remove(None)
                            elif (i == ''):
                                gcas_list.remove('')

        site_code = result['SiteCode']
        site_code_list = []
        for i in gcas_list:
            site_code_list.append(result['SiteCode'])
        categoryid = CRExist
        cr_desc = CRExist
        cat_check, cr_frame = ev.check_existing_Category(key, categoryid, cr_desc)
        if (CRExist != None) & (CRNew == None):
            if not cr_frame.empty:
                changeRequestID = cr_frame['CHANGEREQUESTID'].values[0]
                LongDescription = cr_frame['LONGDESCRIPTION'].values[0]
                DepartmentID = cr_frame['SECURITYDEPARTMENT'].values[0]

            elif cr_frame.empty:
                return JsonResponse({'crError': 'Invalid Change request ID'})
        elif (CRNew != None) & (CRExist == None):
            categoryid = CRNew[0:40]
            cr_desc = CRNew
            changeRequestID = CRNew
            LongDescription = cr_desc
            DepartmentID = site_code_list[0]
        elif (CRNew == None) & (CRExist == None):
            return JsonResponse({'crError': 'Please enter Valid Change request ID'})
        elif (CRNew != None) & (CRExist != None):
            return JsonResponse({'crError_1': 'Please choose one Change request ID for Validation'})
        # Verify user has access to the resolved department in Nexus
        user_departments = get_user_departments(username)
        if not user_departments or DepartmentID not in user_departments:
            return JsonResponse(
                {'permissionError': format_site_access_denial([DepartmentID])},
                status=403
            )
        # PULL SOURCE DATA FROM FPM through API call
        new_arr, units_dict, df_componentEquivalents = ev.data_pull_multiple_fp(gcas_list, site_code_list, help,
                                                                                site_info, key)

        if (new_arr.__contains__('not found')):
            data = []
            data = json.loads(new_arr)
            context = {'productsError': data}
            return JsonResponse(context)
        # Exit control when data already exists in target system
        if new_arr.empty:
            response = HttpResponse(json.dumps("All Data already exists in the target system"),
                                    content_type="application/json")
            response.status_code = 204
            return response
        # PERFORM PRODUCT STAGING
        ps = Prod_Load_Staging.Prod_Load_Staging(help, site_info, key)
        prod_frame = ps.prod_stage(result, new_arr, site_info.prod_version, help, site_info, key)
        # Inserts into dataload for Audit purpose
        rand = counter_pull(changeRequestID) + 1
        dataload = pd.DataFrame()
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
                dataload = dataload._append(dict1, ignore_index=True)
                store_data(dataload, 'a_dataload', key)
                data1 = {'change_request_id': [changeRequestID], 'type': ['PKG'], 'sequence': [rand]}
                if ACounter.objects.filter(change_request_id=changeRequestID, type='PKG').exists():
                    ACounter.objects.filter(change_request_id=changeRequestID).update(sequence=rand)
                else:
                    counter_frame = pd.DataFrame.from_dict(data1)
                    ev.store_data_append(counter_frame, 'a_counter')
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
                dataload = dataload._append(dict2, ignore_index=True)
                store_data(dataload, 'a_dataload', key)
                data2 = {'change_request_id': [changeRequestID], 'type': ['RM'], 'sequence': [rand]}
                if ACounter.objects.filter(change_request_id=changeRequestID, type='RM').exists():
                    ACounter.objects.filter(change_request_id=changeRequestID).update(sequence=rand)
                else:
                    counter_frame = pd.DataFrame.from_dict(data2)
                    ev.store_data_append(counter_frame, 'a_counter')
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
                dataload = dataload._append(dict3, ignore_index=True)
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
                    ev.store_data_append(counter_frame, 'a_counter')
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
            dataload = dataload._append(dict, ignore_index=True)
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
                ev.store_data_append(counter_frame, 'a_counter')
        product_load = pd.DataFrame()
        product_dict = {'typeApprove': result['typeApprove'],
                        'changeRequestID': changeRequestID,
                        'LongDescription': LongDescription,
                        'DepartmentID': DepartmentID,
                        'categoryid': categoryid,
                        'gcas_str': gcas_list,
                        'site_code_str': site_code,
                        'rand': rand,
                        'cat_check': cat_check,
                        'cr_frame': cr_frame,
                        'username': username,
                        'a_dataload': dataload
                        }

        product_load = product_load._append(product_dict, ignore_index=True)
        df_componentEquivalentsName = f"""{username}.df_componentEquivalents"""
        help.write_pickle_dataframe(df_componentEquivalents, df_componentEquivalentsName)
        help.write_pickle_dataframe(new_arr, f"""{username}.new_arr""")
        store_data(dataload, 'a_dataload', key)
        # parsing the DataFrame in json format.
        json_records = prod_frame.reset_index(drop=True).to_json(orient='records')
        product_load_json = product_load.reset_index(drop=True).to_json(orient='records')
        data = json.loads(json_records)
        product_load = json.loads(product_load_json)
        context = {
            'products': data,
            'product_load': product_load,
            'product_api_call': result,
        }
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
    # ---------------------------------------------------------------------------
    try:
        print('*** BEGIN Master Frame Transformation ***')
        result = json.loads(request.body)
        username = _sanitize_pickle_key_component(result["product_load"][0].get('username'))
        new_arr = help.read_pickle_dataframe(f"""{username}.new_arr""")
        selected_finished_product_gcas = get_selected_finished_product_gcas(result["product"])
        selected_spec_driving_gcas = get_selected_spec_driving_gcas(result["product"])
        finished_product_list = help.get_finished_product(result["product"])
        product_api_call_list = [result["product_api_call"]]
        product_list = [x['U_REFERENCEKEY'] for x in result["product"] if type(x) == dict]
        fp_product_list = help.get_product_list(result["product"], finished_product_list)
        typeApprove = result["product_load"][0]['typeApprove']
        changeRequestID = result["product_load"][0]['changeRequestID']
        rand = result["product_load"][0]['rand']

        units_dict = units_pull()
        prod_frame = pd.DataFrame(result["product"]).reset_index(drop=True)
        DI = prod_frame['dataload_id'].iloc[0]
        selected_new_arr = new_arr[new_arr['S_GCAS'].isin(product_list)]
        skip_selection_source = get_skip_selection_source(new_arr, result['product'])
        spec_driving_skip_source = selected_new_arr[
            (selected_new_arr['S_GCAS'].isin(selected_spec_driving_gcas))
            & (selected_new_arr['BAP_SAP_TYPE'] != 'FERT')
        ]
        if spec_driving_skip_source.empty:
            skip_selection_source = selected_new_arr[selected_new_arr['S_GCAS'].isin(selected_finished_product_gcas)]
        else:
            skip_selection_source = spec_driving_skip_source
        skip_selection_result = dict(result["product_api_call"])
        skip_selection_result['SamplingPlanId'] = resolve_sampling_plan_id(
            result["product_api_call"],
            selected_finished_product_gcas,
        )
        skip_selection_details = evaluate_skip_selection_flow(skip_selection_result, skip_selection_source)
        username = result['product_load'][0]['username']
        help.write_pickle_dataframe(skip_selection_source, f'{username}.skip_selection_source')
        new_arr = selected_new_arr[selected_new_arr["BAP_SAP_TYPE"] != 'FERT']
        help.write_pickle_dataframe(skip_selection_result, f'{username}.shortcut_product_api_call')
        help.write_pickle_dataframe(result['product_load'], f'{username}.shortcut_product_load')
        help.write_pickle_dataframe(new_arr, f'{username}.shortcut_new_arr')
        help.write_pickle_dataframe(prod_frame, f'{username}.shortcut_prod_frame')
        help.write_pickle_dataframe(finished_product_list, f'{username}.shortcut_finished_product')
        samples = spt.checkSamplingPlanId(product_api_call_list, new_arr, finished_product_list, )
        prod_frame = prod_frame[prod_frame['U_REFERENCEKEY'].isin(fp_product_list)]
        tm_frame = tmt.tm_transform(new_arr, help, site_info, key, units_dict)
        master_frame, tm_new_arr = tmt.master_remove_stage(tm_frame, new_arr)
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
        # parsing the DataFrame in json format.
        json_records = master_frame.reset_index(drop=True).to_json(orient='records')
        tm_frame = tm_frame.reset_index(drop=True).to_json(orient='records')
        new_arr = new_arr.reset_index(drop=True).to_json(orient='records')
        tm_new_arr = tm_new_arr.reset_index(drop=True).to_json(orient='records')
        prod_frame = prod_frame.reset_index(drop=True).to_json(orient='records')
        data = json.loads(json_records)
        data1 = json.loads(tm_frame)
        data2 = json.loads(new_arr)
        data3 = json.loads(tm_new_arr)
        data4 = json.loads(prod_frame)
        context = {'master_frame': data
            , 'tm_frame': data1, 'new_arr_masterframe': data2, 'tm_new_arr': data3, 'prod_frame_masterframe': data4,
                   'finished_product': finished_product_list,
                   'skip_selection_flow': skip_selection_details['skip_selection_flow'],
                   'skip_selection_details': skip_selection_details}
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
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN TM Selection ***")
        # Load Result from Frontend
        result = json.loads(request.body)
        master_frame = pd.DataFrame(result["master_frame"])
        master_frame['approve_match'] = 'Y'
        typeApprove = result["product_load"][0]['typeApprove']
        changeRequestID = result["product_load"][0]['changeRequestID']
        rand = result["product_load"][0]['rand']
        prod_frame = pd.DataFrame(result["prod_frame_masterframe"])
        new_arr = pd.DataFrame(result["new_arr_masterframe"])
        tm_frame = pd.DataFrame(result["tm_frame"])
        tm_new_arr = pd.DataFrame(result["tm_new_arr"])

        tm_new_arr.rename(columns={'Defaultofrepeats': 'DefaultofRepeats'}, inplace=True)
        # extract dataload ID
        DI = prod_frame['dataload_id'].iloc[0]
        # remove master
        tm_frame = tmt.master_remove_exec(master_frame, tm_frame, tm_new_arr)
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
        # parsing the DataFrame in json format.
        json_records = tm_frame_merged.reset_index(drop=True).to_json(orient='records')
        tm_frame = tm_frame.reset_index(drop=True).to_json(orient='records')
        data = json.loads(json_records)
        data1 = json.loads(tm_frame)
        context = {'testMethods': data,
                   'tm_frame_testmethod': data1}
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
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN Master Matching ***")
        result = json.loads(request.body)
        test_method_result = result["testMethods"]
        typeApprove = result["product_load"][0]['typeApprove']
        changeRequestID = result["product_load"][0]['changeRequestID']
        rand = result["product_load"][0]['rand']
        tm_frame = pd.DataFrame(result["tm_frame_testmethod"])
        new_arr = pd.DataFrame(result["new_arr_masterframe"])
        product_api_call_list = result["product_api_call"]
        DI = tm_frame['dataload_id'].iloc[0]
        tm_list = [x['TestMethodID'] for x in test_method_result if type(x) == dict]
        joinindex_list = [x['JoinIndex'] for x in test_method_result if type(x) == dict]
        joinkey_list = [x['JoinKey'] for x in test_method_result if type(x) == dict]

        tm_frame = tm_frame.loc[
            (tm_frame['TestMethodID'].isin(tm_list)) & (tm_frame['JoinIndex'].isin(joinindex_list)) & (
                tm_frame['JoinKey'].isin(joinkey_list))]
        new_arr = new_arr.loc[(new_arr['index1'].isin(joinindex_list)) & (new_arr['S_GCAS'].isin(joinkey_list))]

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
        # Add nexus_parameter_list_id field
        matches, match_all, error_df = me.populate_matches(tm_match_keys)
        matches = matches.loc[:, ~matches.columns.duplicated()]
        master_match = master_match.loc[:, ~master_match.columns.duplicated()]
        matches = matches.drop_duplicates(subset=['WORKITEMID', 'PARAMID', 'tm_gcas', 'MASTER_GCAS', 'PARAMLISTID', 'VARIANTID']).fillna('')
        master_match = master_match.merge(
            matches[['tm_gcas', 'JoinIndex', 'WORKITEMID', 'PARAMID', 'MASTER_GCAS', 'PARAMLISTID']],
            how='left',
            left_on=['Method GCAS', 'JoinIndex', 'Existing Method ID', 'Existing Reportable Parameter', 'MASTER_GCAS'],
            right_on=['tm_gcas', 'JoinIndex', 'WORKITEMID', 'PARAMID', 'MASTER_GCAS']
        )
        master_match.drop(columns=['PARAMID', 'WORKITEMID'], inplace=True)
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
                                     'Method GCAS': 'method_gcas', 'PARAMLISTID': 'nexus_parameter_list_id'}, inplace=True)
        # Dataframe in Json format
        # parsing the DataFrame in json format.

        # Add enovia_tm_specifics field
        master_match = master_match.merge(new_arr[['index1', 'S_TEST_METHOD_SPECIFICS']], how='left', left_on='JoinIndex', right_on='index1')
        master_match.rename(columns={'S_TEST_METHOD_SPECIFICS': 'enovia_tm_specifics'}, inplace=True)

        json_records = master_match.reset_index(drop=True).to_json(orient='records')
        tm_match_keys = tm_match_keys.reset_index(drop=True).to_json(orient='records')
        tm_frame = tm_frame.reset_index(drop=True).to_json(orient='records')
        new_arr = new_arr.reset_index(drop=True).to_json(orient='records')
        data = json.loads(json_records)
        data1 = json.loads(tm_match_keys)
        data2 = json.loads(tm_frame)
        data3 = json.loads(new_arr)
        context = {'master_match': data,
                   'tm_match_keys': data1, 'tm_frame_mastermatching': data2, 'new_arr_mastermatching': data3}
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
    # ---------------------------------------------------------------------------
    try:
        print("***  Begins Method matching ***")
        result = json.loads(request.body)
        master_match_ui = pd.DataFrame(result["master_match"])
        master_match_ui['approve_match'] = 'Y'

        # if no master matches are provided in UI, instantiate DF with necessary columns for subsequent transformations
        if (master_match_ui.empty):
            master_match_ui = pd.DataFrame(
                columns=['source_label_s_field', 'incoming_method_id', 'incoming_reportable_parameter', 'approve_match',
                         'existing_method_id', 'existing_reportable_parameter', 'method_gcas', 'MASTER_GCAS',
                         'MASTER_VERSION'])
        tm_match_keys = pd.DataFrame(result["tm_match_keys"])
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
        # Add nexus_parameter_list_id field
        matches, match_all, error_df = me.populate_matches(tm_match_keys)
        matches = matches.loc[:, ~matches.columns.duplicated()]
        tm_match_keys = tm_match_keys.loc[:, ~tm_match_keys.columns.duplicated()]
        matches = matches.drop_duplicates(subset=['JoinIndex', 'WORKITEMID', 'PARAMID', 'tm_gcas', 'MASTER_GCAS', 'PARAMLISTID', 'VARIANTID']).fillna('')
        matches['JoinIndex'] = pd.to_numeric(matches['JoinIndex'], errors='coerce').astype('float64')
        tm_match_keys = tm_match_keys.merge(
            matches[['tm_gcas', 'JoinIndex', 'WORKITEMID', 'PARAMID', 'MASTER_GCAS', 'PARAMLISTID']],
            how='left',
            left_on=['Method GCAS', 'JoinIndex', 'Existing Method ID', 'Existing Reportable Parameter', 'MASTER_GCAS'],
            right_on=['tm_gcas', 'JoinIndex', 'WORKITEMID', 'PARAMID', 'MASTER_GCAS']
        )
        tm_match_keys.drop(columns=['PARAMID', 'WORKITEMID'], inplace=True)
        # Add enovia_tm_specifics field
        new_arr = pd.DataFrame(result["new_arr_mastermatching"])
        tm_match_keys = tm_match_keys.merge(new_arr[['index1', 'S_TEST_METHOD_SPECIFICS']], how='left', left_on='JoinIndex', right_on='index1')

        tm_match_keys.rename(
            columns={'Part GCAS': 'part_gcas', 'Part Type': 'part_type', 'Part Description': 'part_description',
                     'Incoming Method ID': 'incoming_method_id',
                     'Incoming Reportable Parameter': 'incoming_reportable_parameter', 'Approve Match': 'approve_match',
                     'Existing Method ID': 'existing_method_id',
                     'Existing Reportable Parameter': 'existing_reportable_parameter', 'Method GCAS': 'method_gcas'},
            inplace=True)
        for old_column, new_column in (('PARAMLISTID', 'nexus_parameter_list_id'), ('S_TEST_METHOD_SPECIFICS', 'enovia_tm_specifics')):
            if new_column in tm_match_keys.columns:
                tm_match_keys.drop(columns=[old_column], inplace=True)
            else:
                tm_match_keys.rename(columns={old_column: new_column}, inplace=True)

        # parsing the DataFrame in json format.
        tm_match_keys.reset_index(drop=True, inplace=True)
        json_records = tm_match_keys.reset_index(drop=True).to_json(orient='records')
        master_match_ui = master_match_ui.reset_index(drop=True).to_json(orient='records')
        data = json.loads(json_records)
        data1 = json.loads(master_match_ui)
        context = {'match_store': data,
                   'master_match_ui': data1}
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

        tm_match_keys_ui = pd.DataFrame(result["match_store"])
        tm_match_keys_ui['approve_match'] = 'Y'
        tm_frame = pd.DataFrame(result["tm_frame_mastermatching"])
        tm_match_keys = pd.DataFrame(result["tm_match_keys"])
        new_arr = pd.DataFrame(result["new_arr_mastermatching"])
        tm_match_keys = tm_match_keys.loc[~(tm_match_keys['approve_match'] == 'Y')]
        for column in ['JoinIndex_x', 'JoinIndex_y']:
            if column in tm_match_keys_ui.columns:
                tm_match_keys_ui['JoinIndex'] = tm_match_keys_ui[column]
                tm_match_keys_ui.drop(columns=[column], inplace=True)
        tm_match_keys = pd.concat([tm_match_keys, tm_match_keys_ui], ignore_index=True)
        tm_match_keys_ui.rename(
            columns={'part_gcas': 'Part GCAS', 'part_type': 'Part Type', 'part_description': 'Part Description',
                     'incoming_method_id': 'Incoming Method ID',
                     'incoming_reportable_parameter': 'Incoming Reportable Parameter', 'approve_match': 'Approve Match',
                     'existing_method_id': 'Existing Method ID',
                     'existing_reportable_parameter': 'Existing Reportable Parameter', 'method_gcas': 'Method GCAS'},
            inplace=True)
        tm_match_keys.rename(
            columns={'part_gcas': 'Part GCAS', 'part_type': 'Part Type', 'part_description': 'Part Description',
                     'incoming_method_id': 'Incoming Method ID',
                     'incoming_reportable_parameter': 'Incoming Reportable Parameter', 'approve_match': 'Approve Match',
                     'existing_method_id': 'Existing Method ID',
                     'existing_reportable_parameter': 'Existing Reportable Parameter', 'method_gcas': 'Method GCAS'},
            inplace=True)
        DI = tm_frame['dataload_id'].iloc[0]
        matches, match_all, error_df = me.populate_matches(tm_match_keys)
        if not error_df.empty:
            return JsonResponse({'MatchingErrorIndexes': error_df.to_dict(orient='records')}, status=400)
        else:
            # Attaches new_arr, adds source_label to tm_frame, tags matches
            matches, tm_frame = me.attach_new_arr(matches, tm_frame, new_arr, match_all)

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

            # Master tm_frame review
            master_tmrev = tmt.master_tmrev_stage(tm_frame)
            # parsing the DataFrame in json format.
            matches = matches.loc[:, ~matches.columns.duplicated()]
            json_records = master_tmrev.reset_index(drop=True).to_json(orient='records')
            tm_frame = tm_frame.reset_index(drop=True).to_json(orient='records')
            matches = matches.reset_index(drop=True).to_json(orient='records')
            tm_match_keys_ui = tm_match_keys_ui.reset_index(drop=True).to_json(orient='records')
            data = json.loads(json_records)
            data1 = json.loads(tm_frame)
            data2 = json.loads(matches)
            data3 = json.loads(tm_match_keys_ui)
            context = {'master_review': data,
                       'tm_frame_masterReview': data1, 'matches': data2, 'tm_match_keys_ui': data3, }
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
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN SME MAIN REVIEW ***")

        # Load Result from Frontend
        result = json.loads(request.body)
        master_tmrev = pd.DataFrame(result["master_review"])
        master_tmrev['approve_match'] = 'Y'
        if not master_tmrev.empty:
            store_data(master_tmrev, 'a_master_review_frame', key)
        tm_frame = pd.DataFrame(result["tm_frame_masterReview"])
        DI = tm_frame['dataload_id'].iloc[0]
        # Remove columns and duplicates to create the output for tmrev main page
        main_tmrev = tmt.main_tmrev_stage(tm_frame)
        # parsing the DataFrame in json format.
        json_records = main_tmrev.reset_index(drop=True).to_json(orient='records')
        master_tmrev = master_tmrev.reset_index(drop=True).to_json(orient='records')
        data = json.loads(json_records)
        data1 = json.loads(master_tmrev)
        context = {'review_frame': data, 'master_tmrev': data1}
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
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN MODEL ASSIGN ***")
        # Load Result from Frontend
        result = json.loads(request.body)
        main_tmrev = pd.DataFrame(result["review_frame"])
        new_arr = pd.DataFrame(result["new_arr_mastermatching"])
        master_tmrev = pd.DataFrame(result["master_tmrev"])
        tm_frame = pd.DataFrame(result["tm_frame_masterReview"])
        tm_frame = tmt.master_tmrev_exec(tm_frame, master_tmrev, main_tmrev)
        tm_frame_for_model_match = tmt.model_match_prepper(tm_frame, new_arr)
        # perform model matching
        tm_frame_model_matched = tmt.model_matching_main(tm_frame_for_model_match, ev, help, wi_list='', ui=False)

        tm_frame_model_matched = tm_frame_model_matched.drop(['WORKITEMDESCARRAY'], axis=1)

        # should store

        tm_frame_notna = tm_frame_model_matched['WORKITEMID'].notna()

        tm_frame_nonDup = ~tm_frame_model_matched['TestMethodID'].duplicated()
        tm_frame_model_matched = tm_frame_model_matched[tm_frame_notna & tm_frame_nonDup]
        tm_frame_new = tm_frame_model_matched.drop_duplicates(['WORKITEMID', 'TestMethodID'])
        if not tm_frame_new.empty:
            store_data(tm_frame_new, 'a_tm_frame_model_matched', key)
        json_records = tm_frame_new.to_json(orient='records')
        tm_frame_for_model_match = tm_frame_for_model_match.to_json(orient='records')
        data = json.loads(json_records)
        data1 = json.loads(tm_frame_for_model_match)
        context = {'model_frame': data,
                   'tm_frame_for_model_match': data1}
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
    # ---------------------------------------------------------------------------
    try:
        print("*** BEGIN TRANSFORMATION ***")
        # Load Result from Frontend
        result = json.loads(request.body)
        load_approval = result["load_approval"]
        tm_frame_model_matched_ui = pd.DataFrame(load_approval[:-1])
        if not tm_frame_model_matched_ui.empty:
            store_data(tm_frame_model_matched_ui, 'a_tm_frame_model_matched', key)
        load_boolean = load_approval.pop(-1)
        print('***LOAD BOOLEAN = ', load_boolean, '***')
        product_api_call_list = [result["product_api_call"]]
        finished_product_list = result["finished_product"]
        site_code = result["product_load"][0]['site_code_str']
        cat_check = result["product_load"][0]['cat_check']
        categoryid = result["product_load"][0]['categoryid']
        LongDescription = result["product_load"][0]['LongDescription']
        changeRequestID = result["product_load"][0]['changeRequestID']
        DepartmentID = result["product_load"][0]['DepartmentID']
        cr_frame = result["product_load"][0]['cr_frame']
        cr_frame = pd.DataFrame(cr_frame)
        df_componentEquivalentsName = f"""{result["product_api_call"]["username"]}.df_componentEquivalents"""
        df_componentEquivalents = help.read_pickle_dataframe(df_componentEquivalentsName)
        units_dict = units_pull()
        new_arr = pd.DataFrame(result["new_arr_mastermatching"])
        prod_frame = pd.DataFrame(result["prod_frame_masterframe"])
        match_frame = pd.DataFrame(result["matches"])
        for column in ['index1_x', 'index1_y']:
            if column in match_frame.columns:
                match_frame['index1'] = match_frame[column]
                match_frame.drop(columns=[column], inplace=True)
        tm_frame = pd.DataFrame(result["tm_frame_masterReview"])
        if len(match_frame) > 0:
            tm_frame = pd.merge(match_frame[['GeneratedTMID', 'SuggestedParameter', 'JoinKey']],
                                tm_frame,
                                how='inner', on=['JoinKey', 'GeneratedTMID', 'SuggestedParameter'])
            tm_frame = tm_frame.fillna('')
        # choice needs matches added to it
        if not tm_frame_model_matched_ui.empty:
            tm_frame_model_matched = tmt.choice_model_ex(tm_frame_model_matched_ui, new_arr)
            tm_frame = tmt.model_match_method_recovery(tm_frame_model_matched, tm_frame)
            # reorder columns

            # hardcode blank values
            tm_frame = tmt.tm_hardcoder(tm_frame)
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
        help.excel(
            pd.merge(tm_frame, new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'], how='left'),
            'tm_frame_new_arr+Matches')
        # PRODUCT VARIANT LOAD TABLES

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
        spec_frame = st.spec_transform(new_arr, tm_frame, help, site_info, key)
        if len(match_frame) > 0:
            # Create specs that attach to existing LV Test Methods/Parameter Lists
            spec_frame_match = st.spec_transform_sm(match_frame, help)
            # Merge those two dataframes together to create official specification intermediate frame
            spec_frame_merged = st.spec_merge(spec_frame, spec_frame_match)

        # CREATE SAMPLING PLAN INTERMEDIATE TABLE
        # create sampling plan dataframe that attaches to new methods

        sampling_plan_frame = spt.sp_transform(new_arr, tm_frame, spec_frame, product_api_call_list,
                                               finished_product_list, help,
                                               site_info)
        # create sampling plan dataframe that attaches to existing methods in LV
        print("length of match frame", len(match_frame))
        if len(match_frame) > 0:
            # only run this portion of the code if there are matches to process
            sampling_plan_frame_match = spt.sp_transform(match_frame, tm_frame_match, spec_frame_match,
                                                         product_api_call_list, finished_product_list, help,
                                                         site_info)
            # merge those two dataframes to create official sampling plan intermediate frame
            sampling_plan_frame_merged = spt.sp_merge(sampling_plan_frame, sampling_plan_frame_match, help)
            spec_frame = spec_frame_merged
            sampling_plan_frame = sampling_plan_frame_merged

        # REMOVE EXISTING RECORDS
        # remove existing LV test methods from the test method dataframe
        # we do not want these test methods to be loaded, because they already exist
        indexNames = tm_frame[tm_frame['match_bool'] == 'T'].index
        # Delete these row indexes from dataFrame
        tm_frame.drop(indexNames, inplace=True)

        # OUTPUT MERGED DATAFRAMES FOR TESTING
        spec_frame['JoinIndex'] = spec_frame['JoinIndex'].astype('str')
        spec_frame_new_arr = spec_frame.merge(new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'],
                                              how='left')
        sampling_plan_frame['JoinIndex'] = sampling_plan_frame['JoinIndex'].astype('str')
        sampling_plan_frame_new_arr = sampling_plan_frame.merge(new_arr, left_on=['JoinIndex', 'JoinKey'],
                                                                right_on=['index1', 'S_GCAS'], how='left')

        sampling_plan_frame_new_arr['Template'] = sampling_plan_frame_new_arr['SP_SourceLabel'].map(
            lambda x: result["product_api_call"]['templates'] if x == 'Retain' else "ReceptReq")


        # sampling_plan_frame = ev.remove_existing_sampling_plans(sampling_plan_frame)

        # TEST METHOD LOAD TABLES
        tms = TM_Load_Staging.TM_Load_Staging(help, site_info, key)
        if not tm_frame_model_matched_ui.empty:
            workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table = tms.tm_stage(
                tm_frame, units_dict, site_info.tm_version, help, site_info, key)
            instrument_frame_table = tms.instruments_stage(instrument_frame, help, site_info, key)
            reagent_frame_table = tms.reagents_stage(reagent_frame, help, site_info, key)
            attribute_frame_table = tms.attributes_stage(attribute_frame, help, site_info, key)
            # Add Report Group CoA Attributes to Parameter Lists
            attribute_frame_table = attribute_frame_table._append(
                tms.sdi_attributes_stage(tm_frame, help, site_info, key), ignore_index=True)

        # SPEC LOAD TABLES
        ss = Spec_Load_Staging.Spec_Load_Staging(help, site_info, key)
        spec_table, specrule_table, specparamitems_table, specparamlimits_table, speclimittype_table = ss.spec_stage(
            spec_frame, units_dict, site_info.spec_version, help, site_info, key)
        if not tm_frame_model_matched_ui.empty:
            param_limits_table = ss.param_limit_stage(param_limit_frame, help, site_info, key)

        # SAMPLING PLAN LOAD TABLES
        sps = SP_Load_Staging.SP_Load_Staging(help, site_info, key)
        samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table = sps.sp_stage(
            sampling_plan_frame, site_info.sp_version, product_api_call_list, help, site_info, key)
        # check duplicate SP and remove them
        samplingplan_table_load, processstage_table_load, spdetail_table_load, spitem_table_load, spdetailitem_table_load = ev.remove_existing_sampling_plans(
            samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table)

        pv_frame, update_pv_frame, prod_frame, product_version = ps.pv_stage(new_arr, df_componentEquivalents,
                                                                             site_info.prod_version,
                                                                             prod_frame, product_api_call_list,
                                                                             finished_product_list, sampling_plan_frame,
                                                                             help, site_info,
                                                                             key)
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
            print('* 4. Check if Sampling Plan Already Exists *')

            api_ld.samplingplan_load(samplingplan_table_load, processstage_table_load, spdetail_table_load,
                                     spitem_table_load,
                                     spdetailitem_table_load, help, key, logger)
            if not tm_frame_model_matched_ui.empty:
                print("-----------------------------------")
                print('* 5. QC Method API Load Begins *')
                api_ld.qcmethod_load(workitem_table, help, key, logger)

            print("-----------------------------------")
            print('* 6. Product API Load Begins *')
            api_ld.product_load(prod_frame, product_version, help, key, logger)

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
            samplingplan_table = samplingplan_table[samplingplan_table['VERSIONSTATUS'] != 'C']
            spec_table = spec_table[spec_table['VERSIONSTATUS'] != 'C']
            api_ld.cmt_load(samplingplan_table, spec_table, workitem_table, paramlist_table, prod_frame, pv_frame,
                            update_pv_frame, site_code, categoryid, changeRequestID, help, key, logger)

            if not tm_frame_model_matched_ui.empty:
                print("-----------------------------------")
                print('* 10. LES Worksheet Template API *')
                api_ld.lesworksheet_load(workitem_table, help, key, logger)

            print("-----------------------------------")
            print('* 11. Dataload Audit table update status')
            ADataload.objects.filter(dataload_id='CR-0321-00024').update(dataload_status='Completed')

            print('*** End Load ***')

        # parsing the DataFrame in json format.
        json_records = prod_frame.reset_index(drop=True).to_json(orient='records')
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
def dataloadapi(request):
    try:
        print("*** BEGIN DataLoad Audit Table Fetch ***")
        qs = ADataload.objects.all()
        dl_frame = read_frame(qs)
        new_json = dl_frame.to_json(orient='records')
        request.session['dl_frame'] = new_json
        json_records = dl_frame.reset_index(drop=True).to_json(orient='records')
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
    try:
        print("*** BEGIN Data save for Audit Table ***")
        result = json.loads(request.body)
        a_dataload = pd.DataFrame(result)
        store_data(a_dataload, 'a_dataload', key)
        context = {'dataload': 'success'}
        return JsonResponse(context)
    except Exception as e:
        print(traceback.format_exc())
        response_data = {'error': str(e)}
        response = HttpResponse(json.dumps(response_data), content_type="application/json")
        response.status_code = 400
        print('response_data:', response_data)
    return response
