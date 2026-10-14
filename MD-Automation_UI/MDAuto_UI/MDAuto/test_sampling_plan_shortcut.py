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
        'sampling_plan_version_id': '5',
    }
    pv_frame = pd.DataFrame([{
        'SAMPLINGPLANID': 'OLD_PLAN',
        'SAMPLINGPLANVERSIONID': '',
        'SPECID': 'SPEC1',
        'PRODUCTVERSIONID': '3',
    }])
    product_load = [{'categoryid': 'CAT1', 'cat_check': 'Exist'}]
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
            patch.object(views.api_ld, 'workitem_load') as workitem_load_call:
        response = views.samplingplanshortcutloadapi(request)

    assert response.status_code == 200
    response_body = json.loads(response.content)
    assert response_body['sampling_plan_id'] == 'PLAN1'
    assert response_body['sampling_plan_version_id'] == '5'
    assert response_body['loaded'] is True
    product_load_call.assert_called_once()
    pv_stage.assert_called_once()
    loaded_variant_frame = prodvariant_load_call.call_args.args[0]
    assert loaded_variant_frame.loc[0, 'SAMPLINGPLANID'] == 'PLAN1'
    assert loaded_variant_frame.loc[0, 'SAMPLINGPLANVERSIONID'] == '5'
    assert loaded_variant_frame.loc[0, 'SPECID'] == ''
    assert prodvariant_load_call.call_args.kwargs['include_spec_links'] is False
    assert pv_stage.call_args.args[-1] == '5'
    spec_load_call.assert_not_called()
    samplingplan_load_call.assert_not_called()
    workitem_load_call.assert_not_called()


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
