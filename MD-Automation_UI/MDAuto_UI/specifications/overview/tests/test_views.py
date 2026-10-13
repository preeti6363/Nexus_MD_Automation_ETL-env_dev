import json
from unittest.mock import Mock, patch

import httpx
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from nexus.connectors.rest_client import NexusRestClientError
from specifications.overview.nexus_gateway import (
    VERSION_CREATION_ERROR_DETAIL,
)
from specifications.overview.nexus_repository import NexusSpecificationsRepositoryError
from specifications.overview.services import NonexistentNexusSpecificationDateError


SPECIFICATIONS_URL = '/api/specifications/'
SECURITY_DEPARTMENTS_URL = '/api/specifications/security-departments/'
SPECIFICATION_DETAILS_URL = '/api/specifications/01075072_Common_All_B680/1/'
SPECIFICATION_EDIT_OPTIONS_URL = '/api/specifications/edit-options/'
SPECIFICATION_VERSIONS_URL = (
    '/api/specifications/01075072_Common_All_B680/001/versions/'
)
VERSION_SPEC_ID = '01075072_Common_All_B680'


@pytest.fixture
def api_client():
    return APIClient()


@patch('specifications.overview.views.get_specification_search_service')
def test_specifications_endpoint_returns_a_paginated_response(
    mock_get_service,
    api_client,
):
    service = Mock()
    service.search_specifications.return_value = {
        'specifications': [
            {
                'spec_id': '01057364_Common_All_9979',
                'spec_version': '3',
                'spec_description': 'Common specification',
                'reference_key': 'GCAS-123',
                'security_department': None,
                'spec_version_status': 'A',
            }
        ],
        'page': 3,
        'page_size': 50,
        'total': 137,
        'total_pages': 3,
    }
    mock_get_service.return_value = service

    response = api_client.get(
        SPECIFICATIONS_URL,
        {
            'spec_id': '01057364',
            'spec_version': '3',
            'reference_key': ' GCAS-123 ',
            'page': 3,
            'page_size': 50,
        },
    )

    assert response.status_code == 200
    assert response.json() == service.search_specifications.return_value
    service.search_specifications.assert_called_once_with(
        spec_id='01057364',
        spec_version='3',
        reference_key='GCAS-123',
        page=3,
        page_size=50,
    )


@patch('specifications.overview.views.get_specification_search_service')
def test_specifications_endpoint_uses_pagination_defaults(
    mock_get_service,
    api_client,
):
    service = Mock()
    service.search_specifications.return_value = {
        'specifications': [],
        'page': 1,
        'page_size': 50,
        'total': 0,
        'total_pages': 0,
    }
    mock_get_service.return_value = service

    response = api_client.get(SPECIFICATIONS_URL)

    assert response.status_code == 200
    service.search_specifications.assert_called_once_with(
        spec_id='',
        spec_version='',
        reference_key='',
        page=1,
        page_size=50,
    )


@pytest.mark.parametrize(
    'query_params',
    [
        {'page': 0},
        {'page_size': 0},
        {'page_size': 501},
    ],
)
def test_specifications_endpoint_rejects_invalid_pagination(
    api_client,
    query_params,
):
    response = api_client.get(SPECIFICATIONS_URL, query_params)

    assert response.status_code == 400


@patch(
    'specifications.overview.views.get_specification_search_service',
    side_effect=NexusSpecificationsRepositoryError('Oracle is unavailable.'),
)
def test_specifications_endpoint_returns_bad_gateway_for_database_error(
    _mock_get_service,
    api_client,
):
    response = api_client.get(SPECIFICATIONS_URL)

    assert response.status_code == 502
    assert response.json() == {
        'detail': 'Unable to search specifications in Nexus.',
    }


@patch('specifications.overview.views.get_security_department_search_service')
def test_security_departments_endpoint_returns_a_paginated_response(
    mock_get_service,
    api_client,
):
    service = Mock()
    service.search_security_departments.return_value = {
        'items': [
            {
                'department_id': '0007',
                'department_description': 'DIMENSIONAL MDSE INC-WHRTN-PGM',
            }
        ],
        'total': 137,
        'offset': 40,
        'limit': 40,
    }
    mock_get_service.return_value = service

    response = api_client.get(
        SECURITY_DEPARTMENTS_URL,
        {
            'search': ' plant ',
            'offset': 40,
            'limit': 40,
        },
    )

    assert response.status_code == 200
    assert response.json() == service.search_security_departments.return_value
    service.search_security_departments.assert_called_once_with(
        search='plant',
        offset=40,
        limit=40,
    )


@patch('specifications.overview.views.get_security_department_search_service')
def test_security_departments_endpoint_uses_defaults(mock_get_service, api_client):
    service = Mock()
    service.search_security_departments.return_value = {
        'items': [],
        'total': 0,
        'offset': 0,
        'limit': 40,
    }
    mock_get_service.return_value = service

    response = api_client.get(SECURITY_DEPARTMENTS_URL)

    assert response.status_code == 200
    service.search_security_departments.assert_called_once_with(
        search='',
        offset=0,
        limit=40,
    )


@pytest.mark.parametrize(
    'query_params',
    [
        {'offset': -1},
        {'limit': 0},
        {'limit': 101},
    ],
)
def test_security_departments_endpoint_rejects_invalid_pagination(
    api_client,
    query_params,
):
    response = api_client.get(SECURITY_DEPARTMENTS_URL, query_params)

    assert response.status_code == 400


@patch(
    'specifications.overview.views.get_security_department_search_service',
    side_effect=NexusSpecificationsRepositoryError('Oracle is unavailable.'),
)
def test_security_departments_endpoint_returns_safe_bad_gateway(
    _mock_get_service,
    api_client,
):
    response = api_client.get(SECURITY_DEPARTMENTS_URL)

    assert response.status_code == 502
    assert response.json() == {
        'detail': 'Unable to retrieve security departments from Nexus.',
    }


@patch('specifications.overview.views.get_specification_edit_options_service')
def test_specification_edit_options_endpoint_returns_all_option_lists(
    mock_get_service,
    api_client,
):
    service = Mock()
    service.get_edit_options.return_value = {
        'spec_version_status': [{'value': 'A', 'label': 'Active'}],
        'rule_type': [{'value': 'B', 'label': 'Banded'}],
        'spec_usage': [{'value': 'Product', 'label': 'SAP Materials'}],
        'reference_system': [{'value': 'Enovia', 'label': 'Enovia'}],
        'default_condition': [{'value': 'Ambient', 'label': 'Ambient'}],
    }
    mock_get_service.return_value = service

    response = api_client.get(SPECIFICATION_EDIT_OPTIONS_URL)

    assert response.status_code == 200
    assert response.json() == service.get_edit_options.return_value
    service.get_edit_options.assert_called_once_with()


@patch(
    'specifications.overview.views.get_specification_edit_options_service',
    side_effect=NexusSpecificationsRepositoryError('Oracle is unavailable.'),
)
def test_specification_edit_options_endpoint_returns_safe_bad_gateway(
    _mock_get_service,
    api_client,
):
    response = api_client.get(SPECIFICATION_EDIT_OPTIONS_URL)

    assert response.status_code == 502
    assert response.json() == {
        'detail': 'Unable to retrieve specification edit options from Nexus.',
    }


@patch('specifications.overview.views.get_specification_details_service')
def test_specification_details_endpoint_returns_a_nested_response(
    mock_get_service,
    api_client,
):
    service = Mock()
    service.get_specification_details.return_value = {
        'specification': {
            'spec_id': '01075072_Common_All_B680',
            'spec_version': '1',
            'spec_description': 'Common specification',
            'spec_version_status': {'value': 'A', 'label': 'Active'},
            'oos_generating': True,
            'spec_purpose': None,
            'spec_usage': {'value': 'Product', 'label': 'SAP Materials'},
            'rule_type': {'value': 'B', 'label': 'Banded'},
            'default_condition': None,
            'effective_date': None,
            'approval_date': None,
            'create_date': None,
            'create_by': {'value': 'EB0579', 'label': 'Katoch.pk Prateek'},
            'mod_date': None,
            'mod_by': {'value': 'CL3273', 'label': 'Lopezalequin.j Jameslly'},
            'security_department': 'B680',
            'security_department_description': 'Prague Lab',
            'reference_system': 'Enovia',
            'reference_key': '01075072.010',
            'manufacturing_status': None,
            'enovia_part_path_key': None,
            'restricted': False,
            'ats_number': None,
            'ats_expiration_date': None,
        }
    }
    mock_get_service.return_value = service

    response = api_client.get(SPECIFICATION_DETAILS_URL)

    assert response.status_code == 200
    assert response.json() == service.get_specification_details.return_value
    service.get_specification_details.assert_called_once_with(
        spec_id='01075072_Common_All_B680',
        spec_version='1',
    )


@patch('specifications.overview.views.get_specification_details_service')
def test_specification_details_endpoint_returns_not_found_for_missing_record(
    mock_get_service,
    api_client,
):
    service = Mock()
    service.get_specification_details.return_value = None
    mock_get_service.return_value = service

    response = api_client.get(SPECIFICATION_DETAILS_URL)

    assert response.status_code == 404
    assert response.json() == {'detail': 'Specification not found.'}


@patch(
    'specifications.overview.views.get_specification_details_service',
    side_effect=NexusSpecificationsRepositoryError('Oracle is unavailable.'),
)
def test_specification_details_endpoint_returns_bad_gateway_for_database_error(
    _mock_get_service,
    api_client,
):
    response = api_client.get(SPECIFICATION_DETAILS_URL)

    assert response.status_code == 502
    assert response.json() == {
        'detail': 'Unable to retrieve specification details from Nexus.',
    }


@patch(
    'specifications.overview.views.get_specification_details_service',
    side_effect=NonexistentNexusSpecificationDateError(
        'Nexus specification date is nonexistent in the source zone.'
    ),
)
def test_specification_details_endpoint_returns_safe_bad_gateway_for_spring_gap(
    _mock_get_service,
    api_client,
):
    response = api_client.get(SPECIFICATION_DETAILS_URL)

    assert response.status_code == 502
    assert response.json() == {
        'detail': 'Unable to retrieve specification details from Nexus.',
    }


@pytest.fixture
def authenticated_api_client(api_client):
    api_client.force_authenticate(user=Mock(is_authenticated=True))
    return api_client


@pytest.fixture
def version_upstream():
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository'
        ) as repository_factory,
        patch(
            'specifications.overview.nexus_gateway.create_nexus_rest_client'
        ) as client_factory,
    ):
        repository = repository_factory.return_value
        repository.get_details.return_value = {'versionstatus': 'P'}
        client_factory.return_value.post_json.return_value = Mock(
            status_code=200,
            payload={
                'output': {
                    'newkeyid1': VERSION_SPEC_ID,
                    'newkeyid2': '0007-revision',
                    'metadata': 'not public',
                }
            },
        )
        yield repository_factory, repository, client_factory


@pytest.mark.parametrize(
    ('request_body', 'audit_payload'),
    [
        ({}, {}),
        ({'audit_reason': ''}, {}),
        ({'audit_reason': '   '}, {}),
        ({'audit_reason': ' Approved revision '}, {'auditreason': 'Approved revision'}),
    ],
)
def test_specification_versions_returns_only_new_identity(
    api_client, version_upstream, request_body, audit_payload,
):
    _, repository, client_factory = version_upstream
    url = reverse('specification-versions', args=[VERSION_SPEC_ID, '001'])
    assert url == SPECIFICATION_VERSIONS_URL

    response = api_client.post(url, request_body, format='json')

    assert response.status_code == 201
    assert response.json() == {
        'specification': {'spec_id': VERSION_SPEC_ID, 'spec_version': '0007-revision'}
    }
    repository.get_details.assert_called_once_with(VERSION_SPEC_ID, '001')
    client_factory.assert_called_once_with()
    client_factory.return_value.post_json.assert_called_once_with(
        'actions/AddSDIVersion',
        {
            'sdcid': 'SpecSDC',
            'keyid1': VERSION_SPEC_ID,
            'keyid2': '001',
            **audit_payload,
        },
    )


def test_specification_versions_anonymous_post_checks_source_before_action(api_client, version_upstream):
    repository_factory, repository, client_factory = version_upstream
    repository.get_details.return_value = None

    response = api_client.post(SPECIFICATION_VERSIONS_URL, {}, format='json')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Specification not found.'}
    repository_factory.assert_called_once_with()
    repository.get_details.assert_called_once_with(VERSION_SPEC_ID, '001')
    client_factory.assert_not_called()


@pytest.mark.parametrize(
    'request_body',
    [
        {'unknown': 'ignored'},
        {'auditreason': 'not the API field'},
        {'spec_id': 'other'},
        {'spec_version': 'new'},
        {'audit_reason': 'valid', 'eventnotify': 'Y'},
        {'audit_reason': None},
        {'audit_reason': True},
        {'audit_reason': 123},
        {'audit_reason': []},
        {'audit_reason': {}},
        [],
        [1],
        None,
        True,
        7,
        'not an object',
    ],
)
def test_specification_versions_rejects_invalid_request_without_upstream_effects(
    authenticated_api_client, version_upstream, request_body,
):
    repository_factory, repository, client_factory = version_upstream

    response = authenticated_api_client.generic(
        'POST',
        SPECIFICATION_VERSIONS_URL,
        data=json.dumps(request_body),
        content_type='application/json',
    )

    assert response.status_code == 400
    repository_factory.assert_not_called()
    repository.get_details.assert_not_called()
    client_factory.assert_not_called()


def test_specification_versions_rejects_invalid_json_without_upstream_effects(
    authenticated_api_client, version_upstream,
):
    repository_factory, _, client_factory = version_upstream

    response = authenticated_api_client.generic(
        'POST', SPECIFICATION_VERSIONS_URL, data='{', content_type='application/json',
    )

    assert response.status_code == 400
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


@pytest.mark.parametrize('field', ['spec_id', 'spec_version'])
@pytest.mark.parametrize('key', [' ', 'x' * 41, '1;2', '\t001', '001\n', '001\x7f', '001\x85'])
def test_specification_versions_rejects_invalid_source_keys_before_upstream(
    authenticated_api_client, version_upstream, field, key,
):
    repository_factory, _, client_factory = version_upstream
    source = {'spec_id': VERSION_SPEC_ID, 'spec_version': '001', field: key}
    url = reverse('specification-versions', kwargs=source)

    response = authenticated_api_client.post(url, {}, format='json')

    assert response.status_code == 400
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


def test_specification_versions_trims_source_keys_but_not_controls(
    authenticated_api_client, version_upstream,
):
    _, repository, client_factory = version_upstream
    url = reverse('specification-versions', args=[f' {VERSION_SPEC_ID} ', ' 001 '])

    response = authenticated_api_client.post(url, {}, format='json')

    assert response.status_code == 201
    repository.get_details.assert_called_once_with(VERSION_SPEC_ID, '001')
    payload = client_factory.return_value.post_json.call_args.args[1]
    assert payload['keyid1'] == VERSION_SPEC_ID
    assert payload['keyid2'] == '001'


@pytest.mark.parametrize('source_status', ['P', 'C', 'A', 'E', 'X', None, 'custom'])
def test_specification_versions_does_not_block_any_source_status(
    authenticated_api_client, version_upstream, source_status,
):
    _, repository, client_factory = version_upstream
    repository.get_details.return_value = {'versionstatus': source_status}

    response = authenticated_api_client.post(SPECIFICATION_VERSIONS_URL, {}, format='json')

    assert response.status_code == 201
    client_factory.return_value.post_json.assert_called_once()


@pytest.mark.parametrize('source', ['missing', 'template'])
def test_specification_versions_missing_or_template_source_has_no_post_or_token_fetch(
    authenticated_api_client, version_upstream, source,
):
    _, repository, client_factory = version_upstream
    repository.get_details.return_value = None
    url = reverse('specification-versions', args=[source, '001'])

    response = authenticated_api_client.post(url, {}, format='json')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Specification not found.'}
    repository.get_details.assert_called_once_with(source, '001')
    client_factory.assert_not_called()


@pytest.mark.parametrize('failure_location', ['repository_factory', 'query', 'client_factory', 'action'])
def test_specification_versions_infrastructure_failure_is_safe(
    authenticated_api_client, version_upstream, failure_location, caplog,
):
    repository_factory, repository, client_factory = version_upstream
    if failure_location == 'repository_factory':
        repository_factory.side_effect = NexusSpecificationsRepositoryError('private config')
    elif failure_location == 'query':
        repository.get_details.side_effect = NexusSpecificationsRepositoryError('private query')
    elif failure_location == 'client_factory':
        client_factory.side_effect = NexusRestClientError('private token')
    else:
        client_factory.return_value.post_json.side_effect = NexusRestClientError('private payload')

    response = authenticated_api_client.post(SPECIFICATION_VERSIONS_URL, {}, format='json')

    assert response.status_code == 502
    assert response.json() == {'detail': VERSION_CREATION_ERROR_DETAIL}
    assert 'private' not in caplog.text
    if failure_location in ('repository_factory', 'query'):
        client_factory.assert_not_called()
    if failure_location == 'action':
        client_factory.return_value.post_json.assert_called_once()
        repository.get_details.assert_called_once()


@pytest.mark.parametrize(
    'payload',
    [
        {},
        {'output': {}},
        {'output': {'newkeyid1': VERSION_SPEC_ID, 'newkeyid2': '001'}},
        {'output': {'newkeyid1': 'other', 'newkeyid2': '002'}},
        {'output': {'newkeyid1': VERSION_SPEC_ID, 'newkeyid2': '002;003'}},
        {'output': {'newkeyid1': VERSION_SPEC_ID, 'newkeyid2': 2}},
        {
            'error': 'private action rejection',
            'output': {'newkeyid1': VERSION_SPEC_ID, 'newkeyid2': '002'},
        },
        {
            'output': {
                'newkeyid1': VERSION_SPEC_ID,
                'newkeyid2': '002',
                'errors': ['private output rejection'],
            },
        },
    ],
)
def test_specification_versions_bad_action_output_returns_safe_502_once(
    authenticated_api_client, version_upstream, payload, caplog,
):
    _, repository, client_factory = version_upstream
    client_factory.return_value.post_json.return_value.payload = payload

    response = authenticated_api_client.post(SPECIFICATION_VERSIONS_URL, {}, format='json')

    assert response.status_code == 502
    assert response.json() == {'detail': VERSION_CREATION_ERROR_DETAIL}
    assert 'private' not in caplog.text
    repository.get_details.assert_called_once_with(VERSION_SPEC_ID, '001')
    client_factory.return_value.post_json.assert_called_once()


@pytest.mark.parametrize('outcome', ['success', 'timeout', 'http_error', 'invalid_json'])
def test_specification_versions_with_actual_rest_transport_sends_only_one_post(
    authenticated_api_client, outcome, caplog,
):
    requests = []

    def handle_request(request):
        requests.append(request)
        if outcome == 'timeout':
            raise httpx.ReadTimeout('Action outcome is unknown.', request=request)
        if outcome == 'http_error':
            return httpx.Response(503, json={'error': 'upstream failure'})
        if outcome == 'invalid_json':
            return httpx.Response(200, content=b'not JSON')
        return httpx.Response(
            200, json={'output': {'newkeyid1': VERSION_SPEC_ID, 'newkeyid2': '0007'}},
        )

    async_client = httpx.AsyncClient

    def mocked_http_client(**kwargs):
        assert kwargs == {'verify': True}
        return async_client(transport=httpx.MockTransport(handle_request), **kwargs)

    repository = Mock()
    repository.get_details.return_value = {'versionstatus': 'P'}
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository',
            return_value=repository,
        ),
        patch(
            'nexus.connectors.rest_client.MdmaConfig.get_instance',
            return_value=Mock(
                environment='nexus.example.invalid',
                labvantage_rest_token='unit-test-token',
            ),
        ),
        patch('nexus.connectors.rest_client.httpx.AsyncClient', side_effect=mocked_http_client),
    ):
        response = authenticated_api_client.post(
            SPECIFICATION_VERSIONS_URL, {'audit_reason': ' Approved revision '}, format='json',
        )

    assert len(requests) == 1
    assert requests[0].method == 'POST'
    assert str(requests[0].url) == (
        'https://nexus.example.invalid/labvantage/rest/actions/AddSDIVersion'
    )
    assert 'processas' not in requests[0].headers
    assert requests[0].headers['authorization'] == 'Token unit-test-token'
    assert json.loads(requests[0].content) == {
        'sdcid': 'SpecSDC',
        'keyid1': VERSION_SPEC_ID,
        'keyid2': '001',
        'auditreason': 'Approved revision',
    }
    assert 'unit-test-token' not in caplog.text
    assert 'Approved revision' not in caplog.text
    repository.get_details.assert_called_once_with(VERSION_SPEC_ID, '001')
    if outcome == 'success':
        assert response.status_code == 201
        assert response.json() == {
            'specification': {'spec_id': VERSION_SPEC_ID, 'spec_version': '0007'}
        }
    else:
        assert response.status_code == 502
        assert response.json() == {'detail': VERSION_CREATION_ERROR_DETAIL}
