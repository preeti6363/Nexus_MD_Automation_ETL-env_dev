import pytest
from rest_framework.test import APIClient

from columnsettings.models import TableColumnSettings


TABLE_SETTINGS_URL = '/mdauto/table-column-settings/'
TABLE_SETTINGS_ALL_URL = '/mdauto/table-column-settings/all/'


@pytest.fixture
def api_client():
    return APIClient()


def _get(api_client, tableid='enovia.prod', user='user-a'):
    return api_client.get(
        TABLE_SETTINGS_URL,
        {'tableid': tableid},
        HTTP_X_MDAUTO_USER=user,
    )


def _get_all(api_client, user='user-a'):
    return api_client.get(
        TABLE_SETTINGS_ALL_URL,
        HTTP_X_MDAUTO_USER=user,
    )


def _put(api_client, payload, tableid='enovia.prod', user='user-a'):
    return api_client.put(
        f'{TABLE_SETTINGS_URL}?tableid={tableid}',
        payload,
        format='json',
        HTTP_X_MDAUTO_USER=user,
    )


def _columns(column_name='U_REFERENCEKEY', order_num=0, hidden=False):
    return [
        {
            'column_name': column_name,
            'column_label': 'Part GCAS',
            'hidden': hidden,
            'order_num': order_num,
        },
    ]


@pytest.mark.django_db
def test_get_returns_empty_columns_marker_when_settings_do_not_exist(api_client):
    response = _get(api_client)

    assert response.status_code == 200
    assert response.json() == {'table_id': 'enovia.prod', 'columns': []}


@pytest.mark.django_db
def test_get_returns_existing_settings_for_user_and_table(api_client):
    columns = [
        {
            'column_name': 'U_REFERENCEKEY',
            'column_label': 'Part GCAS',
            'hidden': False,
            'order_num': 0,
        },
    ]
    setting = TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=columns,
    )

    response = _get(api_client, user=' user-a ')
    data = response.json()

    assert response.status_code == 200
    assert data['table_id'] == 'enovia.prod'
    assert data['columns'] == columns
    assert data['version'] == setting.version
    assert data['updated_at']


@pytest.mark.django_db
def test_get_isolates_settings_between_users(api_client):
    TableColumnSettings.objects.create(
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
    user_b_columns = [
        {
            'column_name': 'U_REVISIONNUMBER',
            'column_label': 'Part Revision',
            'hidden': True,
            'order_num': 0,
        },
    ]
    TableColumnSettings.objects.create(
        user_key='user-b',
        table_id='enovia.prod',
        columns_json=user_b_columns,
    )

    response = _get(api_client, user='user-b')

    assert response.status_code == 200
    assert response.json()['columns'] == user_b_columns


@pytest.mark.django_db
def test_get_missing_tableid_returns_400(api_client):
    response = api_client.get(TABLE_SETTINGS_URL, HTTP_X_MDAUTO_USER='user-a')

    assert response.status_code == 400
    assert response.json() == {'detail': 'Query parameter tableid is required.'}


@pytest.mark.django_db
def test_get_invalid_tableid_returns_400(api_client):
    response = _get(api_client, tableid='enovia prod')

    assert response.status_code == 400
    assert response.json() == {'detail': 'Invalid tableid.'}


@pytest.mark.django_db
def test_get_unknown_tableid_returns_404(api_client):
    response = _get(api_client, tableid='home.previousRuns')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Unknown tableid.'}


@pytest.mark.django_db
def test_get_missing_user_header_returns_400(api_client):
    response = api_client.get(TABLE_SETTINGS_URL, {'tableid': 'enovia.prod'})

    assert response.status_code == 400
    assert response.json() == {'detail': 'Header X-MDAuto-User is required.'}


@pytest.mark.django_db
def test_get_invalid_user_header_returns_400(api_client):
    response = _get(api_client, user='user a')

    assert response.status_code == 400
    assert response.json() == {'detail': 'Invalid X-MDAuto-User header.'}


@pytest.mark.django_db
def test_put_creates_new_settings_snapshot(api_client):
    payload = {'table_id': 'enovia.prod', 'columns': _columns()}

    response = _put(api_client, payload)
    data = response.json()
    setting = TableColumnSettings.objects.get(user_key='user-a', table_id='enovia.prod')

    assert response.status_code == 200
    assert setting.columns_json == payload['columns']
    assert setting.version == 1
    assert data['table_id'] == 'enovia.prod'
    assert data['columns'] == payload['columns']
    assert data['version'] == 1
    assert data['updated_at']


@pytest.mark.django_db
def test_put_updates_existing_settings_and_increments_version(api_client):
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=_columns(),
    )
    updated_columns = _columns(column_name='U_REVISIONNUMBER', hidden=True)

    response = _put(api_client, {'table_id': 'enovia.prod', 'columns': updated_columns})
    setting = TableColumnSettings.objects.get(user_key='user-a', table_id='enovia.prod')

    assert response.status_code == 200
    assert setting.columns_json == updated_columns
    assert setting.version == 2
    assert response.json()['version'] == 2


@pytest.mark.django_db
def test_put_reset_stores_empty_columns_and_next_get_returns_reset_marker(api_client):
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=_columns(),
    )

    reset_response = _put(api_client, {'table_id': 'enovia.prod', 'columns': []})
    get_response = _get(api_client)
    setting = TableColumnSettings.objects.get(user_key='user-a', table_id='enovia.prod')

    assert reset_response.status_code == 200
    assert reset_response.json()['columns'] == []
    assert reset_response.json()['version'] == 2
    assert setting.columns_json == []
    assert setting.version == 2
    assert get_response.status_code == 200
    assert get_response.json()['columns'] == []


@pytest.mark.django_db
def test_put_missing_user_header_returns_400_and_does_not_save(api_client):
    response = api_client.put(
        f'{TABLE_SETTINGS_URL}?tableid=enovia.prod',
        {'table_id': 'enovia.prod', 'columns': _columns()},
        format='json',
    )

    assert response.status_code == 400
    assert response.json() == {'detail': 'Header X-MDAuto-User is required.'}
    assert not TableColumnSettings.objects.exists()


@pytest.mark.django_db
def test_put_body_table_id_mismatch_returns_400_and_does_not_save(api_client):
    response = _put(api_client, {'table_id': 'enovia.method-match', 'columns': _columns()})

    assert response.status_code == 400
    assert response.json() == {'detail': 'Request body table_id must match query parameter tableid.'}
    assert not TableColumnSettings.objects.exists()


@pytest.mark.django_db
def test_put_unknown_tableid_returns_404_and_does_not_save(api_client):
    response = _put(
        api_client,
        {'table_id': 'home.previousRuns', 'columns': []},
        tableid='home.previousRuns',
    )

    assert response.status_code == 404
    assert response.json() == {'detail': 'Unknown tableid.'}
    assert not TableColumnSettings.objects.exists()


@pytest.mark.django_db
def test_get_all_returns_empty_settings_when_user_has_no_records(api_client):
    response = _get_all(api_client)

    assert response.status_code == 200
    assert response.json() == {'settings': []}


@pytest.mark.django_db
def test_get_all_returns_every_record_for_user_ordered_by_table_id(api_client):
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.test-method',
        columns_json=_columns('U_REFERENCEKEY'),
    )
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.master-frame',
        columns_json=_columns('U_REVISIONNUMBER'),
    )
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=_columns('PRODUCTDESC'),
    )

    response = _get_all(api_client)
    data = response.json()

    assert response.status_code == 200
    assert [entry['table_id'] for entry in data['settings']] == [
        'enovia.master-frame',
        'enovia.prod',
        'enovia.test-method',
    ]
    assert data['settings'][1]['columns'] == _columns('PRODUCTDESC')
    assert data['settings'][1]['version']
    assert data['settings'][1]['updated_at']


@pytest.mark.django_db
def test_get_all_excludes_records_outside_supported_table_ids(api_client):
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='legacy.unsupported',
        columns_json=_columns('LEGACY_COLUMN'),
    )
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=_columns('U_REFERENCEKEY'),
    )

    response = _get_all(api_client)

    assert response.status_code == 200
    assert [entry['table_id'] for entry in response.json()['settings']] == ['enovia.prod']


@pytest.mark.django_db
def test_get_all_isolates_settings_between_users(api_client):
    TableColumnSettings.objects.create(
        user_key='user-a',
        table_id='enovia.prod',
        columns_json=_columns('U_REFERENCEKEY'),
    )
    TableColumnSettings.objects.create(
        user_key='user-b',
        table_id='enovia.prod',
        columns_json=_columns('U_REVISIONNUMBER'),
    )
    TableColumnSettings.objects.create(
        user_key='user-b',
        table_id='enovia.master-frame',
        columns_json=_columns('U_REVISIONNUMBER'),
    )

    response = _get_all(api_client, user='user-b')
    data = response.json()

    assert response.status_code == 200
    assert [entry['table_id'] for entry in data['settings']] == [
        'enovia.master-frame',
        'enovia.prod',
    ]
    assert all(entry['columns'] == _columns('U_REVISIONNUMBER') for entry in data['settings'])


@pytest.mark.django_db
def test_get_all_missing_user_header_returns_400(api_client):
    response = api_client.get(TABLE_SETTINGS_ALL_URL)

    assert response.status_code == 400
    assert response.json() == {'detail': 'Header X-MDAuto-User is required.'}


@pytest.mark.django_db
def test_get_all_invalid_user_header_returns_400(api_client):
    response = _get_all(api_client, user='user a')

    assert response.status_code == 400
    assert response.json() == {'detail': 'Invalid X-MDAuto-User header.'}

