from unittest.mock import Mock, patch

import pytest
from rest_framework.test import APIClient

from specifications.overview.nexus_repository import NexusSpecificationsRepositoryError
from specifications.overview.services import NonexistentNexusSpecificationDateError


SPECIFICATIONS_URL = '/api/specifications/'
SPECIFICATION_DETAILS_URL = '/api/specifications/01075072_Common_All_B680/1/'
SPECIFICATION_EDIT_OPTIONS_URL = '/api/specifications/edit-options/'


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
