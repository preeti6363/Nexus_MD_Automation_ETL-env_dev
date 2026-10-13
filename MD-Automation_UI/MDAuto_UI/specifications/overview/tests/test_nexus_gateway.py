from unittest.mock import Mock, patch

import pytest

from nexus.connectors.rest_client import NexusJsonResponse, NexusRestClientError
from specifications.overview.nexus_gateway import (
    NexusSpecificationVersion,
    NexusSpecificationVersionError,
    NexusSpecificationVersionGateway,
    VERSION_CREATION_ERROR_DETAIL,
)


SPEC_ID = '01075072_Common_All_B680'
SOURCE_VERSION = '001'
NEW_VERSION = 'revision-007'


@pytest.fixture
def rest_client():
    client = Mock()
    client.post_json.return_value = NexusJsonResponse(
        status_code=200,
        payload={
            'output': {
                'newkeyid1': SPEC_ID,
                'newkeyid2': NEW_VERSION,
                'newkeyid3': 'ignored',
            },
            'integration_metadata': 'not public',
        },
    )
    return client


@pytest.mark.parametrize(
    ('reason', 'audit_payload'),
    [
        ('', {}),
        ('   ', {}),
        (' Approved revision ', {'auditreason': 'Approved revision'}),
    ],
)
def test_gateway_posts_only_add_sdi_version_properties(rest_client, reason, audit_payload):
    result = NexusSpecificationVersionGateway(rest_client).create_version(
        SPEC_ID, SOURCE_VERSION, reason,
    )

    assert result == NexusSpecificationVersion(SPEC_ID, NEW_VERSION)
    rest_client.post_json.assert_called_once_with(
        'actions/AddSDIVersion',
        {
            'sdcid': 'SpecSDC',
            'keyid1': SPEC_ID,
            'keyid2': SOURCE_VERSION,
            **audit_payload,
        },
    )


def test_gateway_creates_client_lazily_and_uses_its_result(rest_client):
    with patch(
        'specifications.overview.nexus_gateway.create_nexus_rest_client',
        return_value=rest_client,
    ) as factory:
        gateway = NexusSpecificationVersionGateway()
        factory.assert_not_called()

        result = gateway.create_version(SPEC_ID, SOURCE_VERSION)

    factory.assert_called_once_with()
    assert result.spec_version == NEW_VERSION


@pytest.mark.parametrize('status_code', [200, 201, 202])
def test_gateway_accepts_success_statuses_with_confirmed_identity(rest_client, status_code):
    rest_client.post_json.return_value = NexusJsonResponse(
        status_code, {'output': {'newkeyid1': SPEC_ID, 'newkeyid2': NEW_VERSION}},
    )

    assert NexusSpecificationVersionGateway(rest_client).create_version(
        SPEC_ID, SOURCE_VERSION,
    ).spec_version == NEW_VERSION


@pytest.mark.parametrize(
    'payload',
    [
        None,
        [],
        'raw response',
        {},
        {'newkeyid1': SPEC_ID, 'newkeyid2': NEW_VERSION},
        {'output': None},
        {'output': []},
        {'output': [{'newkeyid1': SPEC_ID, 'newkeyid2': NEW_VERSION}]},
        {'output': {}},
        {'output': {'keyid1': SPEC_ID, 'keyid2': NEW_VERSION}},
        {'output': {'newkeyid1': SPEC_ID}},
        {'output': {'newkeyid2': NEW_VERSION}},
        {'output': {'newkeyid1': 'different-spec', 'newkeyid2': NEW_VERSION}},
        {'output': {'newkeyid1': SPEC_ID, 'newkeyid2': SOURCE_VERSION}},
    ],
)
def test_gateway_rejects_malformed_or_semantically_wrong_output(rest_client, payload):
    rest_client.post_json.return_value = NexusJsonResponse(200, payload)

    with pytest.raises(NexusSpecificationVersionError) as error:
        NexusSpecificationVersionGateway(rest_client).create_version(SPEC_ID, SOURCE_VERSION)

    assert str(error.value) == VERSION_CREATION_ERROR_DETAIL
    rest_client.post_json.assert_called_once()


@pytest.mark.parametrize('key', ['newkeyid1', 'newkeyid2'])
@pytest.mark.parametrize(
    'value',
    [
        None, '', ' ', 7, True, [], {}, ['001', '002'],
        '001;002', '002/003', 'x' * 41, '\n002', '002\t', '002\x00', '002\x7f',
        ' 002', '002 ', f' {SOURCE_VERSION} ',
        '002\x85', '002\u200b',
    ],
)
def test_gateway_rejects_non_single_text_output_keys(rest_client, key, value):
    output = {'newkeyid1': SPEC_ID, 'newkeyid2': NEW_VERSION, key: value}
    rest_client.post_json.return_value = NexusJsonResponse(200, {'output': output})

    with pytest.raises(NexusSpecificationVersionError, match=VERSION_CREATION_ERROR_DETAIL):
        NexusSpecificationVersionGateway(rest_client).create_version(SPEC_ID, SOURCE_VERSION)

    rest_client.post_json.assert_called_once()


@pytest.mark.parametrize('location', ['envelope', 'output'])
@pytest.mark.parametrize('field', ['error', 'errors'])
@pytest.mark.parametrize('value', ['internal upstream error', ['failure'], {'code': 'denied'}])
def test_gateway_rejects_explicit_nonempty_errors_even_with_valid_keys(
    rest_client, location, field, value,
):
    output = {'newkeyid1': SPEC_ID, 'newkeyid2': NEW_VERSION}
    payload = {'output': output}
    (payload if location == 'envelope' else output)[field] = value
    rest_client.post_json.return_value = NexusJsonResponse(200, payload)

    with pytest.raises(NexusSpecificationVersionError) as error:
        NexusSpecificationVersionGateway(rest_client).create_version(SPEC_ID, SOURCE_VERSION)

    assert str(error.value) == VERSION_CREATION_ERROR_DETAIL


@pytest.mark.parametrize('empty_error', [None, '', [], {}])
def test_gateway_accepts_empty_error_envelopes(rest_client, empty_error):
    rest_client.post_json.return_value = NexusJsonResponse(
        200,
        {
            'error': empty_error,
            'errors': empty_error,
            'output': {
                'newkeyid1': SPEC_ID,
                'newkeyid2': NEW_VERSION,
                'error': empty_error,
                'errors': empty_error,
            },
        },
    )

    assert NexusSpecificationVersionGateway(rest_client).create_version(
        SPEC_ID, SOURCE_VERSION,
    ).spec_version == NEW_VERSION


def test_gateway_preserves_textual_version_without_arithmetic(rest_client):
    rest_client.post_json.return_value = NexusJsonResponse(
        201, {'output': {'newkeyid1': SPEC_ID, 'newkeyid2': '0007-revision'}},
    )

    assert NexusSpecificationVersionGateway(rest_client).create_version(
        SPEC_ID, SOURCE_VERSION,
    ).spec_version == '0007-revision'


def test_gateway_accepts_forty_character_keys(rest_client):
    spec_id = 's' * 40
    version = 'v' * 40
    rest_client.post_json.return_value = NexusJsonResponse(
        201, {'output': {'newkeyid1': spec_id, 'newkeyid2': version}},
    )

    assert NexusSpecificationVersionGateway(rest_client).create_version(
        spec_id, SOURCE_VERSION,
    ) == NexusSpecificationVersion(spec_id, version)


@pytest.mark.parametrize('key', ['spec_id', 'spec_version'])
@pytest.mark.parametrize('value', ['', ' ', 7, True, None, 'x' * 41, '1;2', '1/2', '\t001'])
def test_gateway_invalid_source_does_not_fetch_token_or_post(key, value):
    source = {'spec_id': SPEC_ID, 'spec_version': SOURCE_VERSION, key: value}
    with patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as factory:
        with pytest.raises(NexusSpecificationVersionError):
            NexusSpecificationVersionGateway().create_version(**source)

    factory.assert_not_called()


def test_gateway_converts_transport_failure_without_leaking_or_retrying(rest_client, caplog):
    rest_client.post_json.side_effect = NexusRestClientError(
        'private-token headers secret upstream payload',
    )

    with pytest.raises(NexusSpecificationVersionError) as error:
        NexusSpecificationVersionGateway(rest_client).create_version(SPEC_ID, SOURCE_VERSION)

    assert str(error.value) == VERSION_CREATION_ERROR_DETAIL
    assert 'error_type=NexusRestClientError' in caplog.text
    assert 'private-token' not in caplog.text
    assert 'secret upstream payload' not in caplog.text
    rest_client.post_json.assert_called_once()


def test_gateway_maps_configuration_failure_to_safe_domain_error(caplog):
    with patch(
        'specifications.overview.nexus_gateway.create_nexus_rest_client',
        side_effect=NexusRestClientError('private configuration'),
    ) as factory:
        with pytest.raises(NexusSpecificationVersionError) as error:
            NexusSpecificationVersionGateway().create_version(SPEC_ID, SOURCE_VERSION)

    assert str(error.value) == VERSION_CREATION_ERROR_DETAIL
    assert 'private configuration' not in caplog.text
    factory.assert_called_once()


def test_gateway_rejects_unsuccessful_http_status_even_with_valid_output(rest_client):
    rest_client.post_json.return_value = NexusJsonResponse(
        503, {'output': {'newkeyid1': SPEC_ID, 'newkeyid2': NEW_VERSION}},
    )

    with pytest.raises(NexusSpecificationVersionError):
        NexusSpecificationVersionGateway(rest_client).create_version(SPEC_ID, SOURCE_VERSION)
