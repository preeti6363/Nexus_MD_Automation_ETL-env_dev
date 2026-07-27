import pytest
from django.utils import timezone

from columnsettings.models import TableColumnSettings
from columnsettings.serializers import TableColumnSettingsSerializer


def _valid_payload():
    return {
        'table_id': 'enovia.prod',
        'columns': [
            {
                'column_name': ' U_REFERENCEKEY ',
                'column_label': ' Part GCAS ',
                'hidden': False,
                'order_num': 0,
            },
            {
                'column_name': 'U_REVISIONNUMBER',
                'column_label': 'Part Revision',
                'hidden': True,
                'order_num': 1,
            },
        ],
    }


def _serializer(payload, tableid='enovia.prod'):
    return TableColumnSettingsSerializer(data=payload, context={'tableid': tableid})


def _detail(serializer):
    detail = serializer.errors['detail']
    if isinstance(detail, list):
        detail = detail[0]
    return str(detail)


def test_valid_save_payload_passes_and_trims_values():
    serializer = _serializer(_valid_payload())

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {
        'table_id': 'enovia.prod',
        'columns': [
            {
                'column_name': 'U_REFERENCEKEY',
                'column_label': 'Part GCAS',
                'hidden': False,
                'order_num': 0,
            },
            {
                'column_name': 'U_REVISIONNUMBER',
                'column_label': 'Part Revision',
                'hidden': True,
                'order_num': 1,
            },
        ],
    }


def test_reset_payload_with_empty_columns_passes():
    serializer = _serializer({'table_id': 'enovia.prod', 'columns': []})

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {'table_id': 'enovia.prod', 'columns': []}


@pytest.mark.parametrize(
    ('payload', 'tableid', 'expected_detail'),
    [
        ({'table_id': 'enovia.prod', 'columns': []}, '', 'Query parameter tableid is required.'),
        ({'columns': []}, 'enovia.prod', 'Request body table_id is required.'),
        ({'table_id': 'enovia.method-match', 'columns': []}, 'enovia.prod', 'Request body table_id must match query parameter tableid.'),
        ({'table_id': 'enovia.prod', 'columns': {}}, 'enovia.prod', 'Request body columns must be an array.'),
        ({'table_id': 'enovia.prod', 'columns': ['bad']}, 'enovia.prod', 'Column at index 0 must be an object.'),
        ({'table_id': 'enovia.prod', 'columns': [{'column_name': ' ', 'column_label': 'Part GCAS', 'hidden': False, 'order_num': 0}]}, 'enovia.prod', 'Column at index 0 must have a non-empty column_name.'),
        ({'table_id': 'enovia.prod', 'columns': [{'column_name': 'U_REFERENCEKEY', 'column_label': 'Part GCAS', 'hidden': 'false', 'order_num': 0}]}, 'enovia.prod', 'Column U_REFERENCEKEY must have boolean hidden value.'),
        ({'table_id': 'enovia.prod', 'columns': [{'column_name': 'U_REFERENCEKEY', 'column_label': 'Part GCAS', 'hidden': False, 'order_num': -1}]}, 'enovia.prod', 'Column U_REFERENCEKEY must have order_num as a finite number greater than or equal to 0.'),
        ({'table_id': 'enovia.prod', 'columns': [{'column_name': 'U_REFERENCEKEY', 'column_label': 'Part GCAS', 'hidden': False, 'order_num': 1.5}]}, 'enovia.prod', 'Column U_REFERENCEKEY must have order_num as a finite number greater than or equal to 0.'),
        ({'table_id': 'enovia.prod', 'columns': [{'column_name': 'U_REFERENCEKEY', 'column_label': 'Part GCAS', 'hidden': False, 'order_num': 0}, {'column_name': ' U_REFERENCEKEY ', 'column_label': 'Part GCAS duplicate', 'hidden': True, 'order_num': 1}]}, 'enovia.prod', 'Duplicate column_name is not allowed: U_REFERENCEKEY.'),
        ({'table_id': 'enovia.prod', 'columns': [{'column_name': 'U_REFERENCEKEY', 'column_label': 'Part GCAS', 'hidden': False, 'order_num': 0}, {'column_name': 'U_REVISIONNUMBER', 'column_label': 'Part Revision', 'hidden': True, 'order_num': 0}]}, 'enovia.prod', 'Duplicate order_num is not allowed: 0.'),
        ({'table_id': 'enovia prod', 'columns': []}, 'enovia prod', 'Invalid tableid.'),
    ],
)
def test_invalid_payloads_return_detail_error(payload, tableid, expected_detail):
    serializer = _serializer(payload, tableid=tableid)

    assert not serializer.is_valid()
    assert _detail(serializer) == expected_detail


def test_non_object_body_returns_detail_error():
    serializer = _serializer(['not-an-object'])

    assert not serializer.is_valid()
    assert _detail(serializer) == 'Request body must be an object.'


@pytest.mark.django_db
def test_representation_matches_frontend_dto_shape_for_model_instance():
    setting = TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=[
            {
                'column_name': 'U_REFERENCEKEY',
                'column_label': 'Part GCAS',
                'hidden': False,
                'order_num': 0,
            },
        ],
    )
    setting.updated_at = timezone.now()
    setting.save()

    data = TableColumnSettingsSerializer(setting).data

    assert data['table_id'] == 'enovia.prod'
    assert data['columns'] == setting.columns_json
    assert data['version'] == 1
    assert data['updated_at']
