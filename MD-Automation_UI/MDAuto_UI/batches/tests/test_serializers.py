from types import SimpleNamespace
from unittest.mock import patch

import pytest

from batches import serializers as batch_serializers
from batches.serializers import (
    BatchCreateSerializer,
    DataSetRunSerializer,
    SamplesSerializer,
    INITIAL,
    RECEIVED,
)


def _valid_batch_data(**overrides):
    data = {
        'product': 'P-1',
        'product_type': 'RawMaterial',
        'product_variant': 'PV-1',
        'inspection_type': '012',
        'receive_samples': False,
        'group_qc_methods': False,
        'create_qc_batches': False,
        'samples': [
            {
                'quantity': 2,
                'source_label': 'Analytical',
                'template': 'ReceptReq',
                'receive_samples': True,
                'type': 'RawMaterial',
                'process_stage': 'Unplanned',
                'level': 'Full',
            }
        ],
    }
    data.update(overrides)
    return data


def _validated_serializer(data):
    serializer = BatchCreateSerializer(data=data)
    with patch.object(batch_serializers, 'get_product_variants_from_product', return_value=['PV-1']):
        assert serializer.is_valid(), serializer.errors
    return serializer


def test_get_edit_status_payload():
    payload = SamplesSerializer.get_edit_status_payload('S-1', RECEIVED, 'desc')
    assert payload == {
        'keyid1': 'S-1',
        'sdcid': 'Sample',
        'samplestatus': RECEIVED,
        'auditreason': 'Updating Sample status',
        'sampledesc': 'desc',
    }


def test_validate_product_variant_rejects_unrelated_variant():
    serializer = BatchCreateSerializer(data=_valid_batch_data(product_variant='PV-BAD'))
    with patch.object(batch_serializers, 'get_product_variants_from_product', return_value=['PV-1']):
        assert not serializer.is_valid()
    assert 'product_variant' in serializer.errors


def test_unique_sample_process_stages():
    data = _valid_batch_data(
        samples=[
            {'quantity': 1, 'source_label': 'A', 'template': 'T', 'type': 'RM',
             'process_stage': 'Unplanned'},
            {'quantity': 1, 'source_label': 'B', 'template': 'T', 'type': 'RM',
             'process_stage': 'Aged'},
            {'quantity': 1, 'source_label': 'C', 'template': 'T', 'type': 'RM',
             'process_stage': 'Unplanned'},
        ]
    )
    serializer = _validated_serializer(data)
    assert serializer.unique_sample_process_stages == {'Unplanned', 'Aged'}


def test_unique_sample_process_stages_without_samples_key():
    # `samples` is optional; a payload that omits it entirely must not raise.
    data = _valid_batch_data()
    data.pop('samples')
    serializer = _validated_serializer(data)
    assert 'samples' not in serializer.validated_data
    assert serializer.unique_sample_process_stages == set()


def test_get_payload_builds_batch_payload():
    serializer = _validated_serializer(_valid_batch_data())
    payload = serializer.get_payload('SITE-A', description='Product Desc', createdby='john.doe')
    assert payload['sdcid'] == 'Batch'
    assert payload['batchdesc'] == 'Product Desc'
    assert payload['securitydepartment'] == 'SITE-A'
    assert payload['productsiteaddressid'] == 'Non_Prod'
    assert payload['prodvariantid'] == 'PV-1'
    assert payload['productid'] == 'P-1'
    assert payload['u_batchform'] == 'RawMaterial'
    assert payload['u_insptype'] == '012'
    assert payload['createdby'] == 'john.doe'


@pytest.mark.django_db
@pytest.mark.parametrize(('product_type', 'expected_template'), [
    ('Finished Product', 'Finished'),
    ('Intermediate', 'Intermediate'),
    ('Raw Material', 'Raw Material'),
    ('Pack Material', 'Raw Material'),
    ('Finished', 'Finished'),
    ('RawMaterial', 'RawMaterial'),
])
def test_batch_template_mapping_before_persistence_and_nexus_payload(product_type, expected_template):
    serializer = _validated_serializer(_valid_batch_data(product_type=product_type))

    batch = serializer.create('SITE-A')
    batch.refresh_from_db()
    payload = serializer.get_payload('SITE-A')

    assert batch.template == expected_template
    assert batch.product_type == product_type
    assert batch.security_department_site == 'SITE-A'
    assert payload['securitydepartment'] == 'SITE-A'
    assert payload['templateid'] == expected_template
    assert payload['u_batchform'] == product_type
    sample_payload = serializer.get_samples_payload(
        batch_id='B-1', sampling_plan='SP-1', sampling_plan_version=1
    )[0]
    assert sample_payload['templateid'] == 'ReceptReq'
    assert sample_payload['sampletypeid'] == 'RawMaterial'


@pytest.mark.parametrize(('template', 'expected_template'), [
    ('Finished Product', 'Finished'),
    ('Intermediate', 'Intermediate'),
    ('Raw Material', 'Raw Material'),
    ('Pack Material', 'Raw Material'),
    ('Custom Template', 'Custom Template'),
    ('', 'RawMaterial'),
    (None, 'RawMaterial'),
])
def test_batch_template_mapping_with_explicit_template(template, expected_template):
    serializer = _validated_serializer(_valid_batch_data(template=template))
    assert serializer.validated_data['template'] == expected_template
    assert serializer.get_payload('SITE-A')['templateid'] == expected_template


def test_get_samples_payload_maps_fields_and_stage():
    serializer = _validated_serializer(_valid_batch_data())
    payloads = serializer.get_samples_payload(
        batch_id='B-1',
        sampling_plan='SP-1',
        sampling_plan_version=1,
        description='desc',
        batch_stages={'stage-1': 'Unplanned'},
        createdby='john.doe',
    )
    assert len(payloads) == 1
    sample = payloads[0]
    assert sample['batchid'] == 'B-1'
    assert sample['copies'] == 2
    assert sample['sourcespsourcelabel'] == 'Analytical'
    assert sample['templateid'] == 'ReceptReq'
    assert sample['samplestatus'] == RECEIVED  # receive_samples True
    assert sample['sourcesplevelid'] == 'Full'
    assert sample['batchstageid'] == 'stage-1'
    assert sample['createdby'] == 'john.doe'


@pytest.mark.parametrize(('material_type', 'sample_type'), [
    ('Finished Product', 'Finished'),
    ('Intermediate', 'Intermediate'),
    ('Raw Material', 'Raw Material'),
    ('Pack Material', 'Raw Material'),
    ('Custom Material', 'Custom Material'),
    ('Finished', 'Finished'),
])
def test_get_samples_payload_maps_sample_type(material_type, sample_type):
    data = _valid_batch_data()
    data['samples'][0]['type'] = material_type
    serializer = _validated_serializer(data)

    payloads = serializer.get_samples_payload(
        batch_id='B-1', sampling_plan='SP-1', sampling_plan_version=1
    )

    assert payloads[0]['sampletypeid'] == sample_type
    assert payloads[0]['templateid'] == 'ReceptReq'
    assert serializer.validated_data['samples'][0]['type'] == material_type


def test_get_samples_payload_status_initial_when_not_receiving():
    data = _valid_batch_data()
    data['samples'][0]['receive_samples'] = False
    serializer = _validated_serializer(data)
    payloads = serializer.get_samples_payload(
        batch_id='B-1', sampling_plan='SP-1', sampling_plan_version=1
    )
    assert payloads[0]['samplestatus'] == INITIAL


def test_get_samples_payload_handles_none_batch_stages():
    serializer = _validated_serializer(_valid_batch_data())
    payloads = serializer.get_samples_payload(
        batch_id='B-1', sampling_plan='SP-1', sampling_plan_version=1, batch_stages=None
    )
    assert payloads[0]['batchstageid'] is None


def test_get_objects_created_from_audit_entries():
    audit_entries = [
        SimpleNamespace(batch_id='B-1', sample_id='S-2'),
        SimpleNamespace(batch_id='B-1', sample_id='S-1'),
        SimpleNamespace(batch_id='', sample_id='S-X'),  # skipped (no batch)
    ]
    obj = SimpleNamespace(
        audit_entries=SimpleNamespace(all=lambda: audit_entries),
        batches=SimpleNamespace(all=lambda: []),
    )
    result = DataSetRunSerializer().get_objects_created(obj)
    assert result == [{'batch_id': 'B-1', 'samples': ['S-1', 'S-2']}]


def test_get_objects_created_falls_back_to_batches():
    batches = [SimpleNamespace(batch_id='B-9', samples='S-1,S-2')]
    obj = SimpleNamespace(
        audit_entries=SimpleNamespace(all=lambda: []),
        batches=SimpleNamespace(all=lambda: batches),
    )
    result = DataSetRunSerializer().get_objects_created(obj)
    assert result == [{'batch_id': 'B-9', 'samples': ['S-1', 'S-2']}]


def test_get_objects_created_fallback_empty_samples():
    batches = [SimpleNamespace(batch_id='B-9', samples='')]
    obj = SimpleNamespace(
        audit_entries=SimpleNamespace(all=lambda: []),
        batches=SimpleNamespace(all=lambda: batches),
    )
    result = DataSetRunSerializer().get_objects_created(obj)
    assert result == [{'batch_id': 'B-9', 'samples': []}]
