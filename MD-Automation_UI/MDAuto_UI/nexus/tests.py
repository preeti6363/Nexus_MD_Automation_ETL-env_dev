from unittest.mock import Mock, patch

from nexus.connectors.nexus_rest import get_samples


@patch('nexus.connectors.nexus_rest.MdmaConfig.get_instance')
@patch('nexus.connectors.nexus_rest.Services')
@patch('nexus.connectors.nexus_rest.requests.get')
def test_get_samples_returns_empty_list_for_no_data_404(mock_get, mock_services, _mock_get_instance):
	mock_services.return_value.base_url = 'https://example/'
	mock_services.return_value.headers = {'Authorization': 'Bearer token'}

	mock_response = Mock()
	mock_response.status_code = 404
	mock_response.content = b'{"message": "No data found"}'
	mock_response.json.return_value = {'message': 'No data found'}
	mock_get.return_value = mock_response

	result = get_samples('B-20260423-00005')

	assert result == {'samples': []}


@patch('nexus.connectors.nexus_rest.MdmaConfig.get_instance')
@patch('nexus.connectors.nexus_rest.Services')
@patch('nexus.connectors.nexus_rest.requests.get')
@patch('builtins.print')
def test_get_samples_logs_and_returns_none_for_unexpected_error(
	mock_print,
	mock_get,
	mock_services,
	_mock_get_instance,
):
	mock_services.return_value.base_url = 'https://example/'
	mock_services.return_value.headers = {'Authorization': 'Bearer token'}

	mock_response = Mock()
	mock_response.status_code = 500
	mock_response.content = b'{"message": "Internal server error"}'
	mock_response.text = '{"message": "Internal server error"}'
	mock_get.return_value = mock_response

	result = get_samples('B-20260423-00005')

	assert result is None
	mock_print.assert_called_once()
