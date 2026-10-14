from unittest.mock import patch

import pandas as pd

from MDAuto import views


EXPECTED_SPEC_IDS = ['SPEC-1', 'SPEC-2']
SAMPLING_PLAN_RECORD = {
    'SAMPLINGPLANVERSIONID': '1',
    'SP_VERSIONSTATUS': 'C',
}
SPEC_RECORDS = {
    'SPEC-1': {'spec_version_id': '1', 'spec_status': 'C'},
    'SPEC-2': {'spec_version_id': '2', 'spec_status': 'P'},
}


def evaluate_skip_selection(type_of_works, linked_specs, spec_records):
    pinned_records = {
        (spec_id, str(version_id).strip()): {
            'spec_version_id': str(version_id).strip(),
            'spec_status': spec_records[spec_id]['spec_status'],
        }
        for spec_id, version_ids in linked_specs.items()
        for version_id in version_ids
        if spec_id in spec_records
        and str(version_id).strip() == str(spec_records[spec_id]['spec_version_id'])
    }
    with (
        patch.object(views, 'get_expected_spec_ids', return_value=EXPECTED_SPEC_IDS),
        patch.object(views, 'get_latest_sampling_plan_record', return_value=SAMPLING_PLAN_RECORD),
        patch.object(views, 'get_sampling_plan_linked_specs', return_value=linked_specs),
        patch.object(views, 'get_latest_spec_records', return_value=spec_records),
        patch.object(views, 'get_pinned_spec_records', return_value=pinned_records),
    ):
        return views.evaluate_skip_selection_flow(
            {'SamplingPlanId': 'PLAN-1', 'typeOfWorks': type_of_works},
            pd.DataFrame([{}]),
        )


def test_controlled_release_requires_a_linked_existing_specification():
    result = evaluate_skip_selection('GxP', {}, SPEC_RECORDS)

    assert result['skip_selection_flow'] is False
    assert result['skip_selection_reason'] == 'no_linked_existing_specifications'
    assert result['linked_existing_spec_ids'] == []


def test_controlled_release_can_skip_when_at_least_one_existing_spec_is_linked():
    result = evaluate_skip_selection('GxP', {'SPEC-1': {'1'}}, SPEC_RECORDS)

    assert result['skip_selection_flow'] is True
    assert result['linked_existing_spec_ids'] == ['SPEC-1']


def test_controlled_release_can_skip_even_if_some_expected_specs_are_missing():
    result = evaluate_skip_selection(
        'GxP',
        {'SPEC-1': {'1'}},
        {'SPEC-1': SPEC_RECORDS['SPEC-1']},
    )

    assert result['skip_selection_flow'] is True
    assert result['missing_spec_ids'] == ['SPEC-2']
    assert result['linked_existing_spec_ids'] == ['SPEC-1']


def test_non_controlled_release_can_skip_when_at_least_one_existing_spec_is_linked():
    result = evaluate_skip_selection('Non-GxP', {'SPEC-1': {'1'}}, SPEC_RECORDS)

    assert result['skip_selection_flow'] is True
    assert result['linked_existing_spec_ids'] == ['SPEC-1']
    assert result['unlinked_spec_ids'] == ['SPEC-2']


def test_non_controlled_release_can_skip_when_all_expected_specs_exist_and_are_linked():
    result = evaluate_skip_selection(
        'Non-GxP',
        {'SPEC-1': {'1'}, 'SPEC-2': {'2'}},
        SPEC_RECORDS,
    )

    assert result['skip_selection_flow'] is True
    assert result['linked_existing_spec_ids'] == EXPECTED_SPEC_IDS


def test_specs_linked_on_plan_but_not_in_enovia_are_included_and_green():
    # LINKED-ONLY is linked on the plan and exists in Nexus, but was never in EXPECTED_SPEC_IDS from Enovia
    records = dict(SPEC_RECORDS)
    records['LINKED-ONLY'] = {'spec_version_id': '1', 'spec_status': 'C'}
    result = evaluate_skip_selection(
        'GxP',
        {'LINKED-ONLY': {'1'}},
        records,
    )

    assert result['skip_selection_flow'] is True
    assert 'LINKED-ONLY' in result['expected_spec_ids']
    assert 'LINKED-ONLY' in result['green_spec_ids']