import json
import logging
import os
from types import SimpleNamespace
from unittest.mock import patch

import django
import pandas as pd
import pytest

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'MDAuto_UI.settings.unit_test')
django.setup()

from MDAuto import views


def evaluate(plan_status='C', linked_specs=None, current_specs=None, pinned_specs=None):
    with patch.object(views, 'get_expected_spec_ids', return_value=['SPEC1']), \
            patch.object(views, 'get_latest_sampling_plan_record', return_value={
                'SAMPLINGPLANVERSIONID': '2',
                'SP_VERSIONSTATUS': plan_status,
            }), \
            patch.object(views, 'get_sampling_plan_linked_specs', return_value=linked_specs or {}), \
            patch.object(views, 'get_latest_spec_records', return_value=current_specs or {}), \
            patch.object(views, 'get_pinned_spec_records', return_value=pinned_specs or {}):
        return views.evaluate_skip_selection_flow(
            {'SamplingPlanId': 'PLAN1'},
            pd.DataFrame([{}]),
        )


@pytest.mark.parametrize('plan_status', ['C', 'P'])
def test_current_or_provisional_plan_with_green_dynamic_spec_is_eligible(plan_status):
    result = evaluate(
        plan_status=plan_status,
        linked_specs={'SPEC1': {'C'}},
        current_specs={'SPEC1': {'spec_version_id': '3', 'spec_status': 'P'}},
    )

    assert result['skip_selection_flow'] is True
    assert result['green_spec_ids'] == ['SPEC1']


@pytest.mark.parametrize('spec_status', ['C', 'P'])
def test_dynamic_c_link_resolves_only_current_or_provisional_spec(spec_status):
    result = evaluate(
        linked_specs={'SPEC1': {'C'}},
        current_specs={'SPEC1': {'spec_version_id': '4', 'spec_status': spec_status}},
    )

    assert result['green_spec_ids'] == ['SPEC1']
    assert result['green_spec_versions'] == {'SPEC1': ['4']}


def test_existing_numeric_pinned_version_is_green_regardless_of_status():
    result = evaluate(
        linked_specs={'SPEC1': {'7'}},
        pinned_specs={('SPEC1', '7'): {'spec_version_id': '7', 'spec_status': 'R'}},
    )

    assert result['skip_selection_flow'] is True
    assert result['green_spec_ids'] == ['SPEC1']
    assert result['spec_statuses'] == {'SPEC1': 'R'}


def test_missing_numeric_pinned_version_is_not_green():
    result = evaluate(linked_specs={'SPEC1': {'7'}})

    assert result['skip_selection_flow'] is False
    assert result['green_spec_ids'] == []


def test_mixed_green_and_non_green_expected_specs_allow_shortcut():
    with patch.object(views, 'get_expected_spec_ids', return_value=['SPEC1', 'SPEC2', 'SPEC3']), \
            patch.object(views, 'get_latest_sampling_plan_record', return_value={
                'SAMPLINGPLANVERSIONID': '2', 'SP_VERSIONSTATUS': 'C',
            }), \
            patch.object(views, 'get_sampling_plan_linked_specs', return_value={
                'SPEC1': {'C'}, 'SPEC2': {'C'},
            }), \
            patch.object(views, 'get_latest_spec_records', return_value={
                'SPEC1': {'spec_version_id': '3', 'spec_status': 'C'},
            }), \
            patch.object(views, 'get_pinned_spec_records', return_value={}):
        result = views.evaluate_skip_selection_flow({'SamplingPlanId': 'PLAN1'}, pd.DataFrame([{}]))

    assert result['skip_selection_flow'] is True
    assert result['green_spec_ids'] == ['SPEC1']
    assert result['unresolved_spec_ids'] == ['SPEC2', 'SPEC3']


def test_zero_green_specs_disables_shortcut():
    result = evaluate(linked_specs={'SPEC1': {'C'}})

    assert result['skip_selection_flow'] is False
    assert result['skip_selection_reason'] == 'no_linked_existing_specifications'


def test_plan_version_mismatch_stages_existing_variant_for_update():
    candidates = pd.DataFrame({
        'E_PRODVARIANTID': ['PV-1', 'PV-2', 'PV-3'],
        'E_PRODUCTVERSIONID': ['3', '3', '2'],
        'PRODUCTVERSIONID': ['3', '3', '3'],
        'E_SAMPLINGPLANVERSIONID': ['4', '5', '4'],
        'SAMPLINGPLANVERSIONID': ['5', '5', '5'],
    })

    updates = views.Prod_Load_Staging.plan_version_mismatch_updates(candidates)

    assert updates['S_PRODVARIANTID'].tolist() == ['PV-1']


def test_pv_stage_creates_one_variant_for_a_filtered_new_arr():
    row = {
        'S_GCAS': '20097108', 'BAP_VERSION': '004', 'BAP_TYPE': 'Formulation Part', 'BAP_SAP_TYPE': 'HALB',
        'FP_SITECODE': '4106', 'S_APPLICATION': '', 'S_TEST_GROUP': 'BULK',
    }
    # Shortcut stages a filtered selection, so new_arr keeps a non 0..n index.
    new_arr = pd.DataFrame([row, row], index=[25, 297])
    existing_variant_columns = [
        'E_PRODVARIANTID', 'PRODUCTID', 'E_SUPPLIERADDRESSID', 'PRODUCTIONSITEADDRESSID',
        'E_PRODUCTVERSIONID', 'E_SAMPLINGPLANID', 'E_SAMPLINGPLANVERSIONID',
    ]

    def sql_query(sql, *args, **kwargs):
        if 'MAX(S_PRODVARIANTID)' in sql:
            return pd.DataFrame({'MAX(S_PRODVARIANTID)': ['PV-26-00000100']})
        if 'FROM s_prodvariant' in sql:
            return pd.DataFrame(columns=existing_variant_columns)
        return pd.DataFrame(columns=['PRODUCTID', 'PRODUCTVERSIONID', 'VERSIONSTATUS'])

    with patch.object(views.ps.help, 'sql_query_utility', side_effect=sql_query):
        pv_frame, update_pv_frame, _, _ = views.ps.pv_stage(
            new_arr,
            pd.DataFrame(columns=['PART_NAME', 'PART_REVISION', 'PART_TYPE', 'EQUIVALENT_CODE', 'COMPONENT_EQUIVALENT']),
            views.site_info.prod_version,
            pd.DataFrame([{'S_PRODUCTID': '80761466'}]),
            [{
                'SamplingPlanId': '20097108_Common_4106', 'autoBatchApproval': False,
                'typeOfWorks': 'GxP with Auto Approval',
            }],
            [{'PRODVARIANTTYPE': 'Finished', 'S_PRODUCTID': '80761466'}],
            pd.DataFrame([{'SamplingPlanID': '20097108_Common_4106'}]),
            views.help,
            views.site_info,
            views.key,
        )

    new_variant_ids = set(pv_frame['S_PRODVARIANTID']) | set(update_pv_frame['S_PRODVARIANTID'])
    assert len(new_variant_ids) == 1
    assert set(pv_frame['U_PROCESSNUM']) == {'20097108'}


def test_eligibility_uses_the_selected_sampling_plan_version_links():
    with patch.object(views, 'get_expected_spec_ids', return_value=['SPEC1']), \
            patch.object(views, 'get_latest_sampling_plan_record', return_value={
                'SAMPLINGPLANVERSIONID': '5', 'SP_VERSIONSTATUS': 'P',
            }), \
            patch.object(views, 'get_sampling_plan_linked_specs', return_value={'SPEC1': {'C'}}) as linked_specs, \
            patch.object(views, 'get_latest_spec_records', return_value={
                'SPEC1': {'spec_version_id': '6', 'spec_status': 'C'},
            }), \
            patch.object(views, 'get_pinned_spec_records', return_value={}):
        result = views.evaluate_skip_selection_flow({'SamplingPlanId': 'PLAN1'}, pd.DataFrame([{}]))

    assert result['green_spec_ids'] == ['SPEC1']
    linked_specs.assert_called_once_with('PLAN1', '5')


def test_shortcut_check_revalidates_plan_state_on_backend():
    request = SimpleNamespace(body=json.dumps({
        'username': 'user1',
        'sampling_plan_id': 'PLAN1',
    }).encode())
    with patch.object(views.help, 'read_pickle_dataframe', side_effect=[
        {'SamplingPlanId': 'PLAN1'}, pd.DataFrame([{}]),
    ]), \
            patch.object(views, 'get_expected_spec_ids', return_value=['SPEC1']), \
            patch.object(views, 'get_latest_sampling_plan_record', return_value=None):
        response = views.samplingplanshortcutcheckapi(request)

    result = json.loads(response.content)
    assert result['eligible'] is False
    assert result['details']['skip_selection_reason'] == 'sampling_plan_missing_or_invalid_status'


def test_shortcut_check_rejects_a_plan_changed_in_the_request():
    request = SimpleNamespace(body=json.dumps({
        'username': 'user1',
        'sampling_plan_id': 'OTHER_PLAN',
    }).encode())
    with patch.object(views.help, 'read_pickle_dataframe', return_value={'SamplingPlanId': 'PLAN1'}):
        response = views.samplingplanshortcutcheckapi(request)

    assert response.status_code == 409
    assert json.loads(response.content)['error'] == 'sampling_plan_selection_changed'


def test_shortcut_load_reuses_existing_plan_and_skips_object_creation_stages():
    request = SimpleNamespace(body=json.dumps({
        'username': 'user1',
        'sampling_plan_id': 'PLAN1',
        'load_approval': True,
    }).encode())
    plan_details = {
        'skip_selection_flow': True,
        'sampling_plan_status': 'P',
        'sampling_plan_version_id': '5',
    }
    pv_frame = pd.DataFrame([{
        'SAMPLINGPLANID': 'OLD_PLAN',
        'SAMPLINGPLANVERSIONID': '4',
        'SPECID': 'SPEC1',
        'PRODUCTVERSIONID': '3',
    }])
    product_load = [{
        'categoryid': 'CAT1', 'cat_check': 'Exist', 'changeRequestID': 'CR name', 'cr_frame': [],
        'LongDescription': 'CR name', 'DepartmentID': '4106', 'site_code_str': '4106',
    }]
    pickle_values = {
        'user1.skip_selection_source': pd.DataFrame([{}]),
        'user1.shortcut_product_api_call': {'SamplingPlanId': 'PLAN1'},
        'user1.shortcut_product_load': product_load,
        'user1.shortcut_new_arr': pd.DataFrame([{'S_GCAS': '100'}]),
        'user1.shortcut_prod_frame': pd.DataFrame([{'S_PRODUCTID': 'P1'}]),
        'user1.shortcut_finished_product': [],
        'user1.df_componentEquivalents': pd.DataFrame(),
    }
    with patch.object(views, 'evaluate_skip_selection_flow', return_value=plan_details), \
            patch.object(views.help, 'read_pickle_dataframe', side_effect=lambda name: pickle_values[name]), \
            patch.object(views.ps, 'pv_stage', return_value=(
                pv_frame, pd.DataFrame(), pd.DataFrame([{'S_PRODUCTID': 'P1'}]), pd.DataFrame([['3']]),
            )) as pv_stage, \
            patch.object(views.api_ld, 'product_load') as product_load_call, \
            patch.object(views.api_ld, 'prodvariant_load') as prodvariant_load_call, \
            patch.object(views.api_ld, 'spec_load') as spec_load_call, \
            patch.object(views.api_ld, 'samplingplan_load') as samplingplan_load_call, \
            patch.object(views.api_ld, 'workitem_load') as workitem_load_call, \
            patch.object(views.api_ld, 'cr_creation', return_value='CR-26-0001') as cr_creation_call, \
            patch.object(views.api_ld, 'cmt_load') as cmt_load_call:
        response = views.samplingplanshortcutloadapi(request)

    assert response.status_code == 200
    response_body = json.loads(response.content)
    assert response_body['sampling_plan_id'] == 'PLAN1'
    assert response_body['sampling_plan_version_id'] == '5'
    assert response_body['loaded'] is True
    assert response_body['change_request_id'] == 'CR-26-0001'
    cr_creation_call.assert_called_once_with('CR name', '4106', views.key, views.logger)
    cmt_args = cmt_load_call.call_args.args
    assert cmt_args[0].empty and cmt_args[1].empty and cmt_args[2].empty and cmt_args[3].empty
    assert cmt_args[4]['S_PRODUCTID'].tolist() == ['P1']
    assert cmt_args[7:10] == ('4106', 'CAT1', 'CR-26-0001')
    product_load_call.assert_called_once()
    pv_stage.assert_called_once()
    loaded_variant_frame = prodvariant_load_call.call_args.args[0]
    assert loaded_variant_frame.loc[0, 'SAMPLINGPLANID'] == 'PLAN1'
    assert loaded_variant_frame.loc[0, 'SAMPLINGPLANVERSIONID'] == ''
    assert loaded_variant_frame.loc[0, 'SPECID'] == 'SPEC1'
    assert prodvariant_load_call.call_args.kwargs['include_spec_links'] is True
    assert len(pv_stage.call_args.args) == 10
    spec_load_call.assert_not_called()
    samplingplan_load_call.assert_not_called()
    workitem_load_call.assert_not_called()


def shortcut_load_with_change_request(cr_frame, cr_creation_result):
    request = SimpleNamespace(body=json.dumps({
        'username': 'user1',
        'sampling_plan_id': 'PLAN1',
        'load_approval': True,
    }).encode())
    pickle_values = {
        'user1.skip_selection_source': pd.DataFrame([{}]),
        'user1.shortcut_product_api_call': {'SamplingPlanId': 'PLAN1'},
        'user1.shortcut_product_load': [{
            'categoryid': 'CAT1', 'cat_check': 'Exist', 'changeRequestID': 'CR-EXISTING', 'cr_frame': cr_frame,
            'LongDescription': 'CR name', 'DepartmentID': '4106', 'site_code_str': '4106',
        }],
        'user1.shortcut_new_arr': pd.DataFrame([{'S_GCAS': '100'}]),
        'user1.shortcut_prod_frame': pd.DataFrame([{'S_PRODUCTID': 'P1'}]),
        'user1.shortcut_finished_product': [],
        'user1.df_componentEquivalents': pd.DataFrame(),
    }
    with patch.object(views, 'evaluate_skip_selection_flow', return_value={
                'skip_selection_flow': True, 'sampling_plan_version_id': '5',
            }), \
            patch.object(views.help, 'read_pickle_dataframe', side_effect=lambda name: pickle_values[name]), \
            patch.object(views.ps, 'pv_stage', return_value=(
                pd.DataFrame(), pd.DataFrame(), pd.DataFrame([{'S_PRODUCTID': 'P1'}]), pd.DataFrame([['3']]),
            )), \
            patch.object(views.api_ld, 'product_load') as product_load_call, \
            patch.object(views.api_ld, 'cr_creation', return_value=cr_creation_result) as cr_creation_call, \
            patch.object(views.api_ld, 'cmt_load') as cmt_load_call:
        response = views.samplingplanshortcutloadapi(request)
    return response, cr_creation_call, product_load_call, cmt_load_call


def test_shortcut_load_reuses_selected_existing_change_request():
    response, cr_creation_call, _, cmt_load_call = shortcut_load_with_change_request(
        [{'CHANGEREQUESTID': 'CR-EXISTING'}], None,
    )

    assert response.status_code == 200
    assert json.loads(response.content)['change_request_id'] == 'CR-EXISTING'
    cr_creation_call.assert_not_called()
    assert cmt_load_call.call_args.args[9] == 'CR-EXISTING'


def test_shortcut_load_stops_before_loading_when_change_request_creation_fails():
    response, _, product_load_call, cmt_load_call = shortcut_load_with_change_request([], None)

    assert response.status_code == 400
    product_load_call.assert_not_called()
    cmt_load_call.assert_not_called()


def test_strict_product_variant_loader_surfaces_load_errors():
    columns = [
        'S_PRODVARIANTID', 'PRODUCTID', 'SAMPLINGPLANID', 'SUPPLIERADDRESSID',
        'MANUFACTURERADDRESSID', 'PRODVARIANTDESC', 'SPECID', 'PRODVARIANTTYPE',
        'PRODVARIANTRULEID', 'SAMPLINGPLANVERSIONID', 'CURRENTSTATEID',
        'MANUFACTURERADDRESSTYPE', 'SUPPLIERADDRESSTYPE', 'USERSEQUENCE',
        'PRODUCTIONSITEADDRESSID', 'PRODUCTIONSITEADDRESSTYPE', 'U_REVISIONNUMBER',
        'U_PROCESSNUM', 'U_AUTORELEASEFLAG', 'U_TYPEOFWORK', 'U_UNITSID',
        'PRODUCTVERSIONID',
    ]
    variant_frame = pd.DataFrame([[''] * len(columns)], columns=columns)
    logger = logging.getLogger('sampling-plan-shortcut-test')

    with patch.object(views.API_Load, 'AzureLoggingHandler', return_value=logging.NullHandler()), \
            patch.object(views.api_ld.help, 'prodvariant_addSDI_api_call', side_effect=RuntimeError('AddSDI failed')):
        with pytest.raises(RuntimeError, match='Product variant API load failed'):
            views.api_ld.prodvariant_load(
                variant_frame,
                pd.DataFrame(columns=columns),
                'CAT1',
                views.help,
                views.key,
                logger,
                include_spec_links=False,
            )


def test_shortcut_load_rejects_eligibility_that_went_stale_after_click_check():
    request = SimpleNamespace(body=json.dumps({
        'username': 'user1',
        'sampling_plan_id': 'PLAN1',
        'load_approval': True,
    }).encode())
    with patch.object(views.help, 'read_pickle_dataframe', side_effect=[
            pd.DataFrame([{}]), {'SamplingPlanId': 'PLAN1'},
    ]), \
            patch.object(views, 'evaluate_skip_selection_flow', return_value={
                'skip_selection_flow': False,
                'skip_selection_reason': 'no_green_specifications',
            }), \
            patch.object(views.ps, 'pv_stage') as pv_stage, \
            patch.object(views.api_ld, 'prodvariant_load') as prodvariant_load:
        response = views.samplingplanshortcutloadapi(request)

    assert response.status_code == 409
    assert json.loads(response.content)['eligible'] is False
    pv_stage.assert_not_called()
    prodvariant_load.assert_not_called()
