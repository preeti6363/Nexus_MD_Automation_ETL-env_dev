import asyncio
import logging
import ssl
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest
from azure.core.exceptions import ServiceRequestError

from nexus.connectors.rest_client import (
    NexusRestClient,
    NexusRestClientError,
    create_nexus_rest_client,
)


def test_client_maps_http_errors_to_transport_errors():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
        max_retries=1,
    )
    response = Mock()
    response.raise_for_status.side_effect = httpx.HTTPStatusError(
        'Nexus error',
        request=Mock(),
        response=Mock(status_code=404),
    )

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        return_value=response,
    ):
        with pytest.raises(NexusRestClientError, match='Nexus REST request failed'):
            client.get_json('sdc/Specs')


def test_client_maps_invalid_json_to_transport_error():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
        max_retries=1,
    )
    response = Mock(status_code=200)
    response.json.side_effect = ValueError('invalid JSON')

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        return_value=response,
    ):
        with pytest.raises(NexusRestClientError, match='Nexus returned invalid JSON'):
            client.get_json('sdc/Specs')


def test_client_returns_json_for_an_explicitly_accepted_http_error_status():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
        max_retries=1,
    )
    response = Mock(status_code=404)
    response.json.return_value = {'message': 'No data found'}

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        return_value=response,
    ):
        result = client.get_json('sdc/Specs', accepted_status_codes=(404,))

    assert result.status_code == 404
    assert result.payload == {'message': 'No data found'}


def test_client_logs_http_errors_without_authentication_data(caplog):
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token secret-token'},
        verify=True,
        max_retries=1,
    )
    response = Mock()
    response.raise_for_status.side_effect = httpx.HTTPStatusError(
        '401 Client Error: Unauthorized for sdc/Specs?param1=01057364',
        request=Mock(),
        response=Mock(status_code=401),
    )
    caplog.set_level(logging.ERROR, logger='nexus.connectors.rest_client')

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        return_value=response,
    ):
        with pytest.raises(NexusRestClientError):
            client.get_json('sdc/Specs?param1=01057364')

    assert 'method=GET path=sdc/Specs attempt=1/1 status_code=401' in caplog.text
    assert 'secret-token' not in caplog.text
    assert '?param1=01057364' in caplog.text


def test_client_retries_transient_get_errors():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
    )
    failed_response = Mock()
    failed_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        'Nexus error',
        request=Mock(),
        response=Mock(status_code=503),
    )
    successful_response = Mock(status_code=200)
    successful_response.json.return_value = {'Specs': []}

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        side_effect=[failed_response, successful_response],
    ) as request:
        with patch(
            'nexus.connectors.rest_client.asyncio.sleep',
            new_callable=AsyncMock,
        ) as sleep:
            result = client.get_json('sdc/Specs')

    assert result.payload == {'Specs': []}
    assert request.call_count == 2
    sleep.assert_awaited_once_with(1)


def test_client_does_not_retry_post_requests():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
    )
    response = Mock()
    response.raise_for_status.side_effect = httpx.HTTPStatusError(
        'Nexus error',
        request=Mock(),
        response=Mock(status_code=503),
    )

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        return_value=response,
    ) as request:
        with pytest.raises(NexusRestClientError, match='Nexus REST request failed'):
            client.post_json('actions/AddSDI', {'key': 'value'})

    request.assert_awaited_once()


@pytest.mark.parametrize(
    'kwargs',
    [
        {'timeout': 6},
        {'total_timeout': 16},
        {'max_retries': 3},
        {'retry_delay': 2},
    ],
)
def test_client_rejects_transport_limits_above_configured_maximums(kwargs):
    with pytest.raises(ValueError):
        NexusRestClient(
            base_url='https://nx-d.pg.com/labvantage/rest/',
            headers={'authorization': 'Token token'},
            verify=True,
            **kwargs,
        )


def test_client_does_not_retry_non_network_request_errors():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
    )

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        side_effect=httpx.TooManyRedirects('Too many redirects'),
    ) as request:
        with pytest.raises(NexusRestClientError, match='Nexus REST request failed'):
            client.get_json('sdc/Specs')

    request.assert_awaited_once()


def test_client_does_not_retry_tls_verification_errors():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
    )
    error = httpx.ConnectError('TLS verification failed', request=Mock())
    error.__cause__ = ssl.SSLCertVerificationError('certificate verify failed')

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        side_effect=error,
    ) as request:
        with pytest.raises(NexusRestClientError, match='Nexus REST request failed'):
            client.get_json('sdc/Specs')

    request.assert_awaited_once()


def test_client_sends_post_json_payload():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
        max_retries=1,
    )
    response = Mock(status_code=201)
    response.json.return_value = {'result': 'created'}

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        return_value=response,
    ) as request:
        result = client.post_json('actions/AddSDI', {'key': 'value'})

    assert result.status_code == 201
    assert result.payload == {'result': 'created'}
    assert request.call_args.kwargs == {
        'method': 'POST',
        'url': 'https://nx-d.pg.com/labvantage/rest/actions/AddSDI',
        'params': None,
        'json': {'key': 'value'},
        'headers': {'authorization': 'Token token'},
        'timeout': 5,
    }


def test_client_uses_the_five_second_per_attempt_timeout():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
        max_retries=1,
    )
    response = Mock(status_code=200)
    response.json.return_value = {'Specs': []}

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        return_value=response,
    ) as request:
        client.get_json('sdc/Specs')

    assert request.call_args.kwargs['timeout'] == 5


def test_client_cancels_an_active_request_at_the_total_deadline():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
        total_timeout=0.1,
        max_retries=1,
    )

    async def delayed_response(**_kwargs):
        await asyncio.sleep(0.2)

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        side_effect=delayed_response,
    ):
        with pytest.raises(NexusRestClientError, match='timed out'):
            client.get_json('sdc/Specs')


@patch('nexus.connectors.rest_client.NexusRestClient')
@patch('nexus.connectors.rest_client.MdmaConfig.get_instance')
def test_client_factory_uses_active_environment_token_and_default_tls_verification(
    mock_config,
    mock_client,
):
    config = Mock(
        environment='nx-q.pg.com',
        labvantage_rest_token='token',
    )
    mock_config.return_value = config

    create_nexus_rest_client()

    mock_config.assert_called_once_with(download_cert=False)
    mock_client.assert_called_once_with(
        base_url='https://nx-q.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify=True,
    )


@patch(
    'nexus.connectors.rest_client.MdmaConfig.get_instance',
    side_effect=ServiceRequestError('Key Vault is unavailable.'),
)
def test_client_factory_maps_configuration_errors_to_transport_error(_mock_config):
    with pytest.raises(NexusRestClientError, match='configuration is unavailable'):
        create_nexus_rest_client()


def test_client_maps_certificate_os_errors_to_transport_error():
    client = NexusRestClient(
        base_url='https://nx-d.pg.com/labvantage/rest/',
        headers={'authorization': 'Token token'},
        verify='/tmp/nexus.pem',
        max_retries=1,
    )

    with patch(
        'nexus.connectors.rest_client.httpx.AsyncClient.request',
        new_callable=AsyncMock,
        side_effect=OSError('Invalid CA bundle'),
    ):
        with pytest.raises(NexusRestClientError, match='Nexus REST request failed'):
            client.get_json('sdc/Specs')
