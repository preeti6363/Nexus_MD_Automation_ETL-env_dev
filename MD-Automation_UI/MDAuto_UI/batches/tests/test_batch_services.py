from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

import pytest

from batches import batch_services


def test_create_batch_in_nexus_returns_new_key():
    serializer = MagicMock()
    serializer.get_payload.return_value = {'payload': True}

    with patch.object(
        batch_services, 'post_addsdi',
        return_value={'output': {'newkeyid1': 'B-1'}},
    ) as post_addsdi:
        result = batch_services.create_batch_in_nexus(serializer, 'desc', 'SITE-A')

    assert result == 'B-1'
    serializer.get_payload.assert_called_once_with('SITE-A', description='desc', createdby='')
    post_addsdi.assert_called_once_with({'payload': True})


def test_create_batch_in_nexus_raises_on_error_code():
    serializer = MagicMock()
    serializer.get_payload.return_value = {}

    with patch.object(
        batch_services, 'post_addsdi',
        return_value={'code': 500, 'message': 'boom'},
    ):
        with pytest.raises(ValueError, match='boom'):
            batch_services.create_batch_in_nexus(serializer, 'desc', 'SITE-A')


def test_receive_sample_forces_received_status():
    sample = {'s_sampleid': 'S-1', 'samplestatus': 'Initial'}
    with patch.object(batch_services, 'post_editsdi') as post_editsdi, patch.object(
        batch_services.SamplesSerializer, 'get_edit_status_payload', return_value={'p': 1}
    ) as get_payload:
        batch_services.receive_sample(sample, 'desc', receive_samples=True)

    get_payload.assert_called_once_with('S-1', batch_services.RECEIVED, 'desc')
    post_editsdi.assert_called_once_with({'p': 1})


def test_receive_sample_keeps_existing_status_when_not_receiving():
    sample = {'s_sampleid': 'S-1', 'samplestatus': 'Initial'}
    with patch.object(batch_services, 'post_editsdi') as post_editsdi, patch.object(
        batch_services.SamplesSerializer, 'get_edit_status_payload', return_value={'p': 1}
    ) as get_payload:
        batch_services.receive_sample(sample, 'desc', receive_samples=False)

    get_payload.assert_called_once_with('S-1', 'Initial', 'desc')
    post_editsdi.assert_called_once()


def test_process_existing_samples_returns_ids_and_received_ids():
    samples = {'samples': [{'s_sampleid': 'S-1', 'samplestatus': 'Initial'},
                           {'s_sampleid': 'S-2', 'samplestatus': 'Received'}]}
    with patch.object(batch_services, 'get_samples', return_value=samples), patch.object(
        batch_services, 'receive_sample'
    ) as receive_sample:
        result = batch_services.process_existing_samples('B-1', False, 'desc')

    assert result == (['S-1', 'S-2'], ['S-2'])
    assert receive_sample.call_count == 2


def test_process_existing_samples_marks_requested_samples_as_received():
    samples = {'samples': [{'s_sampleid': 'S-1', 'samplestatus': 'Initial'}]}
    with patch.object(batch_services, 'get_samples', return_value=samples), patch.object(
        batch_services, 'receive_sample'
    ) as receive_sample:
        result = batch_services.process_existing_samples('B-1', True, 'desc')

    assert result == (['S-1'], ['S-1'])
    receive_sample.assert_called_once_with(samples['samples'][0], 'desc', True)


def test_process_existing_samples_handles_none_response():
    with patch.object(batch_services, 'get_samples', return_value=None), patch.object(
        batch_services, 'receive_sample'
    ) as receive_sample:
        result = batch_services.process_existing_samples('B-1', False, 'desc')

    assert result == ([], [])
    receive_sample.assert_not_called()


def test_create_samples_from_payloads_splits_ids():
    with patch.object(
        batch_services, 'post_addsdi',
        side_effect=[
            {'output': {'newkeyid1': 'S-1;S-2'}},
            {'output': {'newkeyid1': 'S-3'}},
        ],
    ):
        result = batch_services.create_samples_from_payloads([{'a': 1}, {'b': 2}])

    assert result == ['S-1', 'S-2', 'S-3']


def test_create_samples_from_payloads_raises_on_error():
    with patch.object(batch_services, 'post_addsdi', return_value={'code': 500, 'message': 'bad'}):
        with pytest.raises(ValueError, match='bad'):
            batch_services.create_samples_from_payloads([{'a': 1}])


def test_create_additional_samples_no_samples_returns_empty():
    serializer = MagicMock()
    serializer.validated_data = {'samples': []}
    result = batch_services.create_additional_samples(
        serializer, 'B-1', 'desc', {}, 'SP-1', 1
    )
    assert result == ([], [])


def test_create_additional_samples_creates_and_attaches_workitems():
    serializer = MagicMock()
    serializer.validated_data = {
        'samples': [
            {'process_stage': 'PS', 'level': 'Full', 'template': 'T', 'source_label': 'SL'}
        ]
    }
    serializer.get_samples_payload.return_value = [{'payload': 1}]

    with patch.object(
        batch_services, 'post_addsdi', return_value={'output': {'newkeyid1': 'S-1;S-2'}}
    ), patch.object(
        batch_services, 'get_workitem_keys_for_sample', return_value=[('WI-1', 'V-1')]
    ), patch.object(batch_services, 'post_action_batch') as post_action_batch:
        result = batch_services.create_additional_samples(
            serializer, 'B-1', 'desc', {'stg': 'PS'}, 'SP-1', 1
        )

    assert result == (['S-1', 'S-2'], [])
    # All workitem assignments sent in a single batched request.
    post_action_batch.assert_called_once_with('AddSDIWorkItem', [
        {'sdcid': 'Sample', 'keyid1': 'S-1', 'workitemid': 'WI-1', 'workitemversionid': 'V-1'},
        {'sdcid': 'Sample', 'keyid1': 'S-2', 'workitemid': 'WI-1', 'workitemversionid': 'V-1'},
    ])


def test_create_additional_samples_tracks_received_status():
    serializer = MagicMock()
    serializer.validated_data = {
        'samples': [
            {'process_stage': 'PS', 'receive_samples': True},
            {'process_stage': 'PS', 'receive_samples': False},
        ]
    }
    serializer.get_samples_payload.return_value = [{'payload': 1}, {'payload': 2}]

    with patch.object(
        batch_services, 'post_addsdi',
        side_effect=[
            {'output': {'newkeyid1': 'S-1;S-2'}},
            {'output': {'newkeyid1': 'S-3'}},
        ],
    ), patch.object(batch_services, 'get_workitem_keys_for_sample', return_value=[]):
        result = batch_services.create_additional_samples(
            serializer, 'B-1', 'desc', {}, 'SP-1', 1
        )

    assert result == (['S-1', 'S-2', 'S-3'], ['S-1', 'S-2'])


def test_create_additional_samples_raises_on_error():
    serializer = MagicMock()
    serializer.validated_data = {'samples': [{'process_stage': 'PS'}]}
    serializer.get_samples_payload.return_value = [{'payload': 1}]

    with patch.object(batch_services, 'post_addsdi', return_value={'code': 500, 'message': 'x'}):
        with pytest.raises(ValueError, match='x'):
            batch_services.create_additional_samples(
                serializer, 'B-1', 'desc', {}, 'SP-1', 1
            )


def test_get_missing_batch_stages_no_missing_returns_existing():
    serializer = MagicMock()
    serializer.unique_sample_process_stages = {'Unplanned'}
    existing = {'stage-1': 'Unplanned'}

    with patch.object(batch_services, 'get_batch_stages', return_value=existing), patch.object(
        batch_services, 'get_process_stages'
    ) as get_process_stages, patch.object(batch_services, 'post_addsdi') as post_addsdi:
        result = batch_services.get_missing_batch_stages(serializer, 'B-1', 'SP-1', 1)

    assert result == existing
    get_process_stages.assert_not_called()
    post_addsdi.assert_not_called()


def test_get_missing_batch_stages_creates_missing():
    serializer = MagicMock()
    serializer.unique_sample_process_stages = {'Unplanned', 'Aged'}
    existing = {'stage-1': 'Unplanned'}

    with patch.object(batch_services, 'get_batch_stages', return_value=dict(existing)), patch.object(
        batch_services, 'get_process_stages', return_value={'Aged': 'proc-9'}
    ), patch.object(
        batch_services, 'post_addsdi', return_value={'output': {'newkeyid1': 'stage-2'}}
    ) as post_addsdi:
        result = batch_services.get_missing_batch_stages(serializer, 'B-1', 'SP-1', 1)

    assert result == {'stage-1': 'Unplanned', 'stage-2': 'Aged'}
    post_addsdi.assert_called_once()


@pytest.mark.parametrize(
    'state, expected_level',
    [('Unqualified', 'Full'), ('Qualified', 'Reduced')],
)
def test_extend_samples_for_variant_state_adds_samples(state, expected_level):
    serializer = MagicMock()
    serializer.validated_data = {'receive_samples': True, 'product_type': 'RM'}
    serializer._validated_data = {}

    with patch.object(batch_services, 'get_product_variant_state', return_value=state), patch.object(
        batch_services, 'get_level_samples', return_value=[{'source_label': 'SL'}]
    ) as get_level_samples:
        batch_services.extend_samples_for_variant_state(serializer, 'SP-1', 1, 'PV-1')

    get_level_samples.assert_called_once_with('SP-1', 1, expected_level)
    added = serializer._validated_data['samples']
    assert added[0]['receive_samples'] is True
    assert added[0]['type'] == 'RM'


def test_extend_samples_for_variant_state_no_change_for_other_state():
    serializer = MagicMock()
    serializer.validated_data = {}
    serializer._validated_data = {}

    with patch.object(batch_services, 'get_product_variant_state', return_value='Other'), patch.object(
        batch_services, 'get_level_samples'
    ) as get_level_samples:
        batch_services.extend_samples_for_variant_state(serializer, 'SP-1', 1, 'PV-1')

    get_level_samples.assert_not_called()
    assert 'samples' not in serializer._validated_data


def test_create_and_edit_qc_batch_edits_when_batch_returned():
    with patch.object(
        batch_services, 'post_action',
        side_effect=[{'output': {'qcbatchid': 'QCB-1'}}, {}],
    ) as post_action:
        batch_services._create_and_edit_qc_batch('S-1', 'QM', 'V', 'DEPT')

    assert post_action.call_count == 2
    post_action.assert_any_call('EditSDI', {
        'sdcid': 'QCBatch',
        'keyid1': 'QCB-1',
        'securitydepartment': 'DEPT',
    })


def test_create_and_edit_qc_batch_skips_edit_when_no_batch():
    with patch.object(batch_services, 'post_action', return_value={'output': {}}) as post_action:
        batch_services._create_and_edit_qc_batch('S-1', 'QM', 'V', 'DEPT')

    assert post_action.call_count == 1


def _sample_tests_payload():
    return {
        'samples': [
            {
                's_sampleid': 'S-1',
                'datasets': [{'sourceworkitemid': 'WI-1'}, {'sourceworkitemid': 'WI-2'}],
            }
        ]
    }


def test_create_qc_batches_individual():
    lookup = {'WI-1': ('QM-1', '1'), 'WI-2': ('QM-2', '1')}
    with patch.object(batch_services, 'get_qcmethods_for_sampling_plan', return_value=lookup), patch.object(
        batch_services, 'get_sample_tests', return_value=_sample_tests_payload()
    ), patch.object(batch_services, '_create_and_edit_qc_batch') as create_qc:
        batch_services.create_qc_batches(['S-1'], False, 'SP-1', 1, 'DEPT')

    assert create_qc.call_count == 2


def test_create_qc_batches_grouped_by_method():
    lookup = {'WI-1': ('QM-1', '1'), 'WI-2': ('QM-1', '1')}
    payload = {
        'samples': [
            {'s_sampleid': 'S-1', 'datasets': [{'sourceworkitemid': 'WI-1'}]},
            {'s_sampleid': 'S-2', 'datasets': [{'sourceworkitemid': 'WI-2'}]},
        ]
    }
    with patch.object(batch_services, 'get_qcmethods_for_sampling_plan', return_value=lookup), patch.object(
        batch_services, 'get_sample_tests', return_value=payload
    ), patch.object(batch_services, '_create_and_edit_qc_batch') as create_qc:
        batch_services.create_qc_batches(['S-1'], True, 'SP-1', 1, 'DEPT')

    # Grouped into a single QC batch with the two samples joined by ';'.
    create_qc.assert_called_once()
    assert create_qc.call_args.kwargs['keyid'] == 'S-1;S-2'


def test_create_qc_batches_skips_unknown_workitem():
    with patch.object(batch_services, 'get_qcmethods_for_sampling_plan', return_value={}), patch.object(
        batch_services, 'get_sample_tests', return_value=_sample_tests_payload()
    ), patch.object(batch_services, '_create_and_edit_qc_batch') as create_qc:
        batch_services.create_qc_batches(['S-1'], False, 'SP-1', 1, 'DEPT')

    create_qc.assert_not_called()


def test_get_first_value_returns_first_non_empty():
    payload = {'a': '', 'b': None, 'c': 'value'}
    assert batch_services._get_first_value(payload, 'a', 'b', 'c') == 'value'


def test_get_first_value_returns_empty_when_all_missing():
    assert batch_services._get_first_value({}, 'a', 'b') == ''


def test_extract_audit_rows_from_sample_tests():
    tests_response = {
        'samples': [
            {
                's_sampleid': 'S-9',
                'datasets': [
                    {'sourceworkitemid': 'WI-1', 'worksheetid': 'WS-1', 'qcbatchid': 'QCB-1'}
                ],
            }
        ]
    }
    rows = batch_services._extract_audit_rows_from_sample_tests(
        'B-1', 'S-1', tests_response, {'WI-1': ('QM-1', '1')}
    )
    assert rows == [
        {
            'batch_id': 'B-1',
            'sample_id': 'S-9',
            'worksheet_id': 'WS-1',
            'qc_batch_id': 'QCB-1',
            'qc_method': 'QM-1',
            'workitem': 'WI-1',
        }
    ]


def test_build_batch_audit_rows_placeholder_when_no_tests():
    with patch.object(batch_services, 'get_qcmethods_for_sampling_plan', return_value={}), patch.object(
        batch_services, 'get_sample_tests', return_value={'samples': []}
    ), patch.object(batch_services, 'get_worksheet_ids_for_qc_batches') as worksheet_lookup:
        rows = batch_services.build_batch_audit_rows('B-1', ['S-1'], 'SP-1', 1)

    assert rows == [
        {
            'batch_id': 'B-1',
            'sample_id': 'S-1',
            'worksheet_id': '',
            'qc_batch_id': '',
            'qc_method': '',
            'workitem': '',
        }
    ]
    worksheet_lookup.assert_not_called()


def test_build_batch_audit_rows_enriches_missing_worksheet_from_db():
    tests_response = {
        'samples': [{'s_sampleid': 'S-1', 'datasets': [{'sourceworkitemid': 'WI-1', 'qcbatchid': 'QCB-1'}]}]
    }
    with patch.object(
        batch_services, 'get_qcmethods_for_sampling_plan', return_value={'WI-1': ('QM-1', '1')}
    ), patch.object(batch_services, 'get_sample_tests', return_value=tests_response), patch.object(
        batch_services, 'get_worksheet_ids_for_qc_batches', return_value={'QCB-1': 'WS-DB'}
    ) as worksheet_lookup:
        rows = batch_services.build_batch_audit_rows('B-1', ['S-1'], 'SP-1', 1)

    assert rows[0]['worksheet_id'] == 'WS-DB'
    worksheet_lookup.assert_called_once_with(['QCB-1'])


def test_populate_missing_worksheet_ids_no_lookup_when_nothing_missing():
    rows = [{'worksheet_id': 'WS-1', 'qc_batch_id': 'QCB-1'}]
    with patch.object(batch_services, 'get_worksheet_ids_for_qc_batches') as worksheet_lookup:
        batch_services._populate_missing_worksheet_ids(rows)
    worksheet_lookup.assert_not_called()


def test_create_dataset_audit_record_updates_batch_and_creates_entries():
    batch = MagicMock()
    # Unsaved model instance satisfies the FK assignment without touching the DB.
    data_set_run = batch_services.DataSetRun()
    audit_rows = [
        {'batch_id': 'B-1', 'sample_id': 'S-1', 'worksheet_id': 'WS-1',
         'qc_batch_id': 'QCB-1', 'qc_method': 'QM-1', 'workitem': 'WI-1'},
    ]

    with patch.object(batch_services.DataSetRunAuditEntry, 'objects') as objects:
        batch_services.create_dataset_audit_record(
            data_set_run, batch, 'B-1', ['S-1', 'S-2'], audit_rows
        )

    assert batch.batch_id == 'B-1'
    assert batch.samples == 'S-1,S-2'
    assert batch.data_set_run is data_set_run
    batch.save.assert_called_once()
    objects.bulk_create.assert_called_once()
    (entries,), _ = objects.bulk_create.call_args
    assert len(entries) == 1
    entry = entries[0]
    assert entry.data_set_run is data_set_run
    assert entry.batch_id == 'B-1'
    assert entry.sample_id == 'S-1'
    assert entry.worksheet_id == 'WS-1'
    assert entry.qc_batch_id == 'QCB-1'
    assert entry.qc_method == 'QM-1'
    assert entry.workitem == 'WI-1'


def test_build_createby_payloads_only_stamps_receivedby_for_received_samples():
    payloads = batch_services.build_createby_payloads(
        'B-1', ['S-1', 'S-2'], 'john.doe', {'S-2'}
    )

    assert payloads == [
        {'sdcid': 'Batch', 'keyid1': 'B-1', 'createby': 'john.doe', 'receivedby': 'john.doe'},
        {'sdcid': 'Sample', 'keyid1': 'S-1', 'createby': 'john.doe'},
        {'sdcid': 'Sample', 'keyid1': 'S-2', 'createby': 'john.doe', 'receivedby': 'john.doe'},
    ]


def test_stamp_createby_sends_single_actionblock_request():
    with patch.object(batch_services, 'post_action_batch') as post_action_batch:
        batch_services.stamp_createby('B-1', ['S-1', 'S-2'], 'john.doe', {'S-1'})

    post_action_batch.assert_called_once_with('EditSDI', [
        {'sdcid': 'Batch', 'keyid1': 'B-1', 'createby': 'john.doe', 'receivedby': 'john.doe'},
        {'sdcid': 'Sample', 'keyid1': 'S-1', 'createby': 'john.doe', 'receivedby': 'john.doe'},
        {'sdcid': 'Sample', 'keyid1': 'S-2', 'createby': 'john.doe'},
    ])


def test_stamp_createby_noop_without_createdby():
    with patch.object(batch_services, 'post_action_batch') as post_action_batch:
        batch_services.stamp_createby('B-1', ['S-1'], '', set())

    post_action_batch.assert_not_called()


def _make_serializer(inspection_type, validated_data):
    serializer = MagicMock()
    serializer.validated_data = validated_data
    batch_instance = SimpleNamespace(inspection_type=inspection_type)
    serializer.create.return_value = batch_instance
    return serializer, batch_instance


def test_execute_batch_creation_with_inspection_type():
    validated_data = {
        'product': 'P-1',
        'product_variant': 'PV-1',
        'receive_samples': True,
        'create_qc_batches': False,
    }
    serializer, _ = _make_serializer('012', validated_data)

    with patch.object(batch_services, 'get_product_description', return_value='desc'), patch.object(
        batch_services, 'create_batch_in_nexus', return_value='B-1'
    ) as create_batch_in_nexus, patch.object(
        batch_services, 'get_sampling_plan_from_product_variant', return_value=('SP-1', 1, 'SITE-A')
    ), patch.object(
        batch_services, 'process_existing_samples', return_value=(['S-1'], ['S-1'])
    ) as process_existing, patch.object(
        batch_services, 'extend_samples_for_variant_state'
    ) as extend_samples, patch.object(
        batch_services, 'get_missing_batch_stages', return_value={'stg': 'PS'}
    ), patch.object(
        batch_services, 'create_additional_samples', return_value=(['S-2'], [])
    ) as create_additional_samples, patch.object(
        batch_services, 'build_batch_audit_rows', return_value=[]
    ), patch.object(batch_services, 'create_dataset_audit_record') as create_audit, patch.object(
        batch_services, 'stamp_createby'
    ) as stamp_createby, patch.object(
        batch_services, 'get_sample_tests', return_value={'samples': []}
    ) as get_tests:
        result = batch_services.execute_batch_creation(serializer, data_set_run=object(), createdby='john.doe')

        assert result == {'batch_id': 'B-1', 'samples': ['S-1', 'S-2']}
        assert get_tests.call_args_list == [call('S-1'), call('S-2')]
        process_existing.assert_called_once()
        extend_samples.assert_not_called()
        serializer.create.assert_called_once_with('SITE-A')
        create_batch_in_nexus.assert_called_once_with(serializer, 'desc', 'SITE-A', createdby='john.doe')
        create_additional_samples.assert_called_once_with(
            serializer,
            'B-1',
            'desc',
            {'stg': 'PS'},
            'SP-1',
            1,
            'john.doe',
        )
        stamp_createby.assert_called_once_with('B-1', ['S-1', 'S-2'], 'john.doe', {'S-1'})
        create_audit.assert_called_once()


@pytest.mark.parametrize('group_qc_methods', [False, True])
@pytest.mark.parametrize('worksheet_in_response', [False, True])
def test_execute_batch_creation_without_inspection_type_creates_qc(group_qc_methods, worksheet_in_response):
    validated_data = {
        'product': 'P-1',
        'product_variant': 'PV-1',
        'receive_samples': False,
        'create_qc_batches': True,
        'group_qc_methods': group_qc_methods,
    }
    serializer, batch_instance = _make_serializer('', validated_data)
    data_set_run = object()
    before_qc = {
        'samples': [{'s_sampleid': 'S-2', 'datasets': [{'sourceworkitemid': 'WI-1'}]}]
    }
    after_qc_test = {'sourceworkitemid': 'WI-1', 'qcbatchid': 'QCB-1'}
    if worksheet_in_response:
        after_qc_test['worksheetid'] = 'WS-1'
    after_qc = {'samples': [{'s_sampleid': 'S-2', 'datasets': [after_qc_test]}]}

    with patch.object(batch_services, 'get_product_description', return_value='desc'), patch.object(
        batch_services, 'create_batch_in_nexus', return_value='B-1'
    ) as create_batch_in_nexus, patch.object(
        batch_services, 'get_sampling_plan_from_product_variant', return_value=('SP-1', 1, 'SITE-A')
    ), patch.object(
        batch_services, 'process_existing_samples'
    ) as process_existing, patch.object(
        batch_services, 'extend_samples_for_variant_state'
    ) as extend_samples, patch.object(
        batch_services, 'get_missing_batch_stages', return_value={}
    ), patch.object(
        batch_services, 'create_additional_samples', return_value=(['S-2'], ['S-2'])
    ) as create_additional_samples, patch.object(
        batch_services, 'create_qc_batches'
    ) as create_qc, patch.object(
        batch_services, 'get_sample_tests', side_effect=[before_qc, after_qc]
    ) as get_tests, patch.object(
        batch_services, 'get_qcmethods_for_sampling_plan', return_value={'WI-1': ('QM-1', '1')}
    ), patch.object(
        batch_services, 'get_worksheet_ids_for_qc_batches', return_value={'QCB-1': 'WS-1'}
    ) as worksheet_lookup, patch.object(
        batch_services, 'create_dataset_audit_record'
    ) as create_audit, patch.object(
        batch_services, 'stamp_createby'
    ) as stamp_createby:
        create_qc.side_effect = lambda *args: get_tests.assert_called_once_with('S-2')
        result = batch_services.execute_batch_creation(serializer, data_set_run=data_set_run, createdby='john.doe')

        assert result == {'batch_id': 'B-1', 'samples': ['S-2']}
        process_existing.assert_not_called()
        extend_samples.assert_called_once()
        serializer.create.assert_called_once_with('SITE-A')
        create_batch_in_nexus.assert_called_once_with(serializer, 'desc', 'SITE-A', createdby='john.doe')
        create_additional_samples.assert_called_once_with(
            serializer,
            'B-1',
            'desc',
            {},
            'SP-1',
            1,
            'john.doe',
        )
        stamp_createby.assert_called_once_with('B-1', ['S-2'], 'john.doe', {'S-2'})
        create_qc.assert_called_once_with(
            ['S-2'], group_qc_methods, 'SP-1', 1, 'Non_Prod', {'S-2': before_qc}
        )
        assert get_tests.call_count == 2
        create_audit.assert_called_once_with(
            data_set_run, batch_instance, 'B-1', ['S-2'],
            [{
                'batch_id': 'B-1',
                'sample_id': 'S-2',
                'worksheet_id': 'WS-1',
                'qc_batch_id': 'QCB-1',
                'qc_method': 'QM-1',
                'workitem': 'WI-1',
            }],
        )
        if worksheet_in_response:
            worksheet_lookup.assert_not_called()
        else:
            worksheet_lookup.assert_called_once_with(['QCB-1'])


@pytest.mark.parametrize('plan', [('SP-1', 2, None), (None, None, None)])
def test_execute_batch_creation_resolves_department_before_creating_batch(plan):
    serializer, _ = _make_serializer('', {'product': 'P-1', 'product_variant': 'PV-1'})
    with patch.object(
        batch_services, 'get_sampling_plan_from_product_variant', return_value=plan
    ) as plan_lookup, patch.object(batch_services, 'post_addsdi') as post_addsdi:
        with pytest.raises(ValueError, match='Cannot resolve security department'):
            batch_services.execute_batch_creation(serializer, data_set_run=object())

    plan_lookup.assert_called_once_with('PV-1')
    serializer.create.assert_not_called()
    post_addsdi.assert_not_called()
