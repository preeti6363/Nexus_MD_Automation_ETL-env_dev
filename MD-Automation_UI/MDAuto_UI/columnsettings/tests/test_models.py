import pytest
from django.db import IntegrityError

from columnsettings.models import TableColumnSettings


@pytest.mark.django_db
def test_table_column_settings_stores_reset_marker_as_empty_json_list():
    setting = TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=[],
    )

    setting.refresh_from_db()

    assert setting.columns_json == []
    assert setting.version == 1
    assert setting.created_at is not None
    assert setting.updated_at is not None


@pytest.mark.django_db(transaction=True)
def test_table_column_settings_enforces_unique_user_and_table_pair():
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=[],
    )

    TableColumnSettings.objects.create(
        user_key='user-b',
        table_id='enovia.prod',
        columns_json=[],
    )
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.master-frame',
        columns_json=[],
    )

    with pytest.raises(IntegrityError):
        TableColumnSettings.objects.create(
            user_key='user-a',
            table_id='enovia.prod',
            columns_json=[],
        )


@pytest.mark.django_db
def test_table_column_settings_increment_version_persists_with_updated_columns():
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
    original_updated_at = setting.updated_at

    setting.columns_json = []
    setting.increment_version()
    setting.save()
    setting.refresh_from_db()

    assert setting.columns_json == []
    assert setting.version == 2
    assert setting.updated_at >= original_updated_at
