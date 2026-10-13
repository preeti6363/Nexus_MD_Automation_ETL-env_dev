import json
import logging
from datetime import datetime, timezone
from unittest.mock import MagicMock, Mock, patch

import httpx
import pytest
from django.urls import reverse
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient
from sqlalchemy.exc import SQLAlchemyError

from nexus.connectors.rest_client import NexusJsonResponse, NexusRestClientError
from mda_workflows.utils.db_utils import get_engine
from specifications.overview.nexus_dates import normalize_nexus_datetime
from specifications.overview.nexus_gateway import (
    NexusSpecificationEditError,
    NexusSpecificationEditGateway,
    SPECIFICATION_EDIT_ERROR_DETAIL,
)
from specifications.overview.nexus_logging import safe_edit_logging
from specifications.overview.nexus_repository import (
    NexusSpecificationsRepository,
    NexusSpecificationsRepositoryError,
    create_nexus_specifications_repository,
)
from specifications.overview.serializers import (
    SpecificationEditRequestSerializer,
    SpecificationEditResponseSerializer,
)
from specifications.overview.services import (
    SpecificationEditService,
    SpecificationNotProvisionalError,
)


SPEC_ID = '01075072_Common_All_B680'
SPEC_VERSION = '001'
DETAILS_URL = f'/api/specifications/{SPEC_ID}/{SPEC_VERSION}/'
IDENTITY = {'spec_id': SPEC_ID, 'spec_version': SPEC_VERSION}
NULLABLE_FIELDS = {
    'spec_description': ('specdesc', 255),
    'spec_usage': ('specusetype', 80),
    'default_condition': ('defaultcondition', 80),
    'security_department': ('securitydepartment', 40),
    'reference_system': ('u_referencesystem', 80),
    'reference_key': ('u_referencekey', 80),
    'ats_number': ('u_atsnumber', 40),
}
DATE_FIELDS = {
    'effective_date': 'versioneffectivedt',
    'ats_expiration_date': 'u_atsexpirationdate',
}
ALL_EDITS = {
    'spec_description': ' Literal description; with spaces ',
    'oos_generating': True,
    'spec_usage': 'Product',
    'rule_type': 'B',
    'default_condition': 'Ambient',
    'security_department': 'B680',
    'reference_system': 'Enovia',
    'reference_key': ' literal;key ',
    'ats_number': ' ATS-123 ',
    'effective_date': '2026-10-15',
    'ats_expiration_date': '2026-12-15T17:34:56Z',
}
ALL_PROPERTIES = {
    'specdesc': ' Literal description; with spaces ',
    'oosgeneratingflag': 'Y',
    'specusetype': 'Product',
    'ruletypeflag': 'B',
    'defaultcondition': 'Ambient',
    'securitydepartment': 'B680',
    'u_referencesystem': 'Enovia',
    'u_referencekey': ' literal;key ',
    'u_atsnumber': ' ATS-123 ',
    'versioneffectivedt': '2026-10-15 00:00:00',
    'u_atsexpirationdate': '2026-12-15 12:34:56',
}
LOOKUPS = {
    'spec_usage': 'get_spec_usage_options',
    'reference_system': 'get_reference_system_options',
    'default_condition': 'get_default_condition_options',
    'security_department': 'is_active_security_department',
}
IGNORED_DATES = sorted(SpecificationEditRequestSerializer.IGNORED_DATE_FIELDS)


def success_payload():
    return {'code': 200, 'status': 'OK', 'output': {}}


def receipt(fields):
    return {'specification': IDENTITY, 'updated_fields': sorted(fields)}


def configure_repository(repository):
    repository.get_details.return_value = {'versionstatus': 'P', **ALL_EDITS}
    for field, getter in LOOKUPS.items():
        if field == 'security_department':
            getattr(repository, getter).return_value = True
        else:
            getattr(repository, getter).return_value = [
                {'value': ALL_EDITS[field], 'label': 'Display label'},
            ]
    return repository


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def authenticated_api_client(api_client):
    api_client.force_authenticate(user=Mock(is_authenticated=True))
    return api_client


@pytest.fixture
def edit_upstream():
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository'
        ) as repository_factory,
        patch(
            'specifications.overview.nexus_gateway.create_nexus_rest_client'
        ) as client_factory,
    ):
        repository = configure_repository(repository_factory.return_value)
        client_factory.return_value.post_json.return_value = NexusJsonResponse(
            200, success_payload(),
        )
        yield repository_factory, repository, client_factory


@pytest.fixture
def rest_client():
    client = Mock()
    client.post_json.return_value = NexusJsonResponse(200, success_payload())
    return client


@pytest.mark.parametrize('field', NULLABLE_FIELDS)
@pytest.mark.parametrize('invalid', [0, 12.5, True, False, [], {}, {'value': 'code', 'label': 'Label'}])
def test_edit_serializer_rejects_non_string_text_fields(field, invalid):
    serializer = SpecificationEditRequestSerializer(data={field: invalid})

    assert not serializer.is_valid()
    assert field in serializer.errors


@pytest.mark.parametrize('field', NULLABLE_FIELDS)
@pytest.mark.parametrize('value', [None, '', '  literal;text  '])
def test_edit_serializer_preserves_nullable_text_and_whitespace(field, value):
    serializer = SpecificationEditRequestSerializer(data={field: value})

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {field: value}


@pytest.mark.parametrize('field', NULLABLE_FIELDS)
def test_edit_serializer_enforces_exact_text_length_boundary(field):
    _, maximum = NULLABLE_FIELDS[field]
    serializer = SpecificationEditRequestSerializer(data={field: 'x' * maximum})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data[field] == 'x' * maximum
    serializer = SpecificationEditRequestSerializer(data={field: 'x' * (maximum + 1)})
    assert not serializer.is_valid()
    assert field in serializer.errors


@pytest.mark.parametrize('field', DATE_FIELDS)
@pytest.mark.parametrize(
    ('value', 'wire_value', 'readback'),
    [
        ('2026-10-15', '2026-10-15 00:00:00', '2026-10-15T04:00:00Z'),
        ('2026-12-15', '2026-12-15 00:00:00', '2026-12-15T05:00:00Z'),
        ('2028-02-29', '2028-02-29 00:00:00', '2028-02-29T05:00:00Z'),
        ('0001-01-01', '0001-01-01 00:00:00', '0001-01-01T04:56:02Z'),
        ('9999-12-31', '9999-12-31 00:00:00', '9999-12-31T05:00:00Z'),
        ('2026-10-15T16:34:56Z', '2026-10-15 12:34:56', '2026-10-15T16:34:56Z'),
        ('2026-12-15T17:34:56+00:00', '2026-12-15 12:34:56', '2026-12-15T17:34:56Z'),
        ('2026-10-15T14:34:56+02:00', '2026-10-15 08:34:56', '2026-10-15T12:34:56Z'),
        ('2026-10-15T01:30:00Z', '2026-10-14 21:30:00', '2026-10-15T01:30:00Z'),
        ('2026-12-15T23:59:59+05:45', '2026-12-15 13:14:59', '2026-12-15T18:14:59Z'),
        ('2026-10-15T16:34:56.000000Z', '2026-10-15 12:34:56', '2026-10-15T16:34:56Z'),
        ('2026-03-08T06:59:59Z', '2026-03-08 01:59:59', '2026-03-08T06:59:59Z'),
        ('2026-03-08T07:00:00Z', '2026-03-08 03:00:00', '2026-03-08T07:00:00Z'),
        ('2026-11-01T05:30:00Z', '2026-11-01 01:30:00', '2026-11-01T05:30:00Z'),
        ('2026-11-01T07:30:00Z', '2026-11-01 02:30:00', '2026-11-01T07:30:00Z'),
        ('9999-12-31T23:59:59Z', '9999-12-31 18:59:59', '9999-12-31T23:59:59Z'),
    ],
)
def test_patch_date_formats_preserve_calendar_days_and_timestamp_readbacks(
    api_client, edit_upstream, field, value, wire_value, readback,
):
    _, repository, client_factory = edit_upstream
    response = api_client.patch(DETAILS_URL, {field: value}, format='json')

    assert response.status_code == 200
    assert response.json() == receipt([field])
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    client_factory.return_value.post_json.assert_called_once_with(
        'actions/EditSDI',
        {
            'sdcid': 'SpecSDC', 'keyid1': SPEC_ID, 'keyid2': SPEC_VERSION,
            DATE_FIELDS[field]: wire_value,
        },
    )
    for getter in LOOKUPS.values():
        getattr(repository, getter).assert_not_called()
    assert normalize_nexus_datetime(datetime.fromisoformat(wire_value)) == (
        datetime.fromisoformat(readback.replace('Z', '+00:00'))
    )


@pytest.mark.parametrize('field', DATE_FIELDS)
@pytest.mark.parametrize('value', [None, ''])
def test_patch_date_clearing_is_a_write_not_a_noop(api_client, edit_upstream, field, value):
    _, repository, client_factory = edit_upstream
    response = api_client.patch(DETAILS_URL, {field: value}, format='json')

    assert response.status_code == 200
    assert response.json() == receipt([field])
    client_factory.return_value.post_json.assert_called_once_with(
        'actions/EditSDI',
        {
            'sdcid': 'SpecSDC', 'keyid1': SPEC_ID, 'keyid2': SPEC_VERSION,
            DATE_FIELDS[field]: '',
        },
    )
    for getter in LOOKUPS.values():
        getattr(repository, getter).assert_not_called()


@pytest.mark.parametrize('field', DATE_FIELDS)
@pytest.mark.parametrize('value', [
    True, False, 0, 1750000000000, [], {}, ['2026-10-15'],
    ' ', ' 2026-10-15', '2026-10-15 ', '2026-10-15\n',
    'invalid-date', '2026-02-29', '2026-13-01', '2026-10-32', '0000-01-01',
    '2026-10-15T12:34:56', '2026-10-15 12:34:56',
    '2026-10-15T12:34:56+24:00', '2026-10-15T12:34:56+00:60',
    '2026-10-15T25:00:00Z', '2026-10-15T12:34:60Z',
    '2026-10-15T12:34:56.001Z', '2026-10-15T12:34:56.000001Z',
    '2026-10-15T12:34:56.0000001Z',
    '2026-11-01T06:30:00Z', '2026-11-01T01:30:00-05:00',
    '0001-01-01T00:00:00Z', '9999-12-31T23:59:59-05:00',
    '\ud800', '2026-10-15\x00',
])
def test_patch_invalid_or_lossy_dates_are_400_before_any_integration(
    api_client, edit_upstream, field, value,
):
    repository_factory, _, client_factory = edit_upstream
    response = api_client.patch(
        DETAILS_URL,
        data=json.dumps({field: value, 'reference_key': 'must not be written'}),
        content_type='application/json',
    )
    assert response.status_code == 400
    assert set(response.json()) == {field}
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


@pytest.mark.parametrize('source', [None, {'versionstatus': 'A'}])
def test_patch_dates_still_require_an_existing_provisional_source(
    api_client, edit_upstream, source,
):
    _, repository, client_factory = edit_upstream
    repository.get_details.return_value = source
    response = api_client.patch(DETAILS_URL, {'effective_date': '2026-10-15'}, format='json')
    assert response.status_code == (404 if source is None else 409)
    client_factory.assert_not_called()


def test_edit_gateway_revalidates_native_dates_without_losing_their_timezone(rest_client):
    serializer = SpecificationEditRequestSerializer(
        data={'effective_date': '2026-10-15T16:34:56Z'},
    )
    assert serializer.is_valid(), serializer.errors
    value = serializer.validated_data['effective_date']
    assert value.astimezone(timezone.utc) == datetime(2026, 10, 15, 16, 34, 56, tzinfo=timezone.utc)

    NexusSpecificationEditGateway(rest_client).edit_specification(
        **IDENTITY, edits=serializer.validated_data,
    )
    assert rest_client.post_json.call_args.args[1]['versioneffectivedt'] == '2026-10-15 12:34:56'


@pytest.mark.parametrize('value', [
    '2026-10-15 12:34:56', '2026-11-01T06:30:00Z',
    datetime(2026, 10, 15, 12, 34, 56),
    datetime(2026, 10, 15, 12, 34, 56, 1, tzinfo=timezone.utc),
])
def test_edit_gateway_rejects_invalid_dates_before_fetching_a_token(value):
    with patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as factory:
        with pytest.raises(NexusSpecificationEditError):
            NexusSpecificationEditGateway().edit_specification(
                **IDENTITY, edits={'effective_date': value},
            )
    factory.assert_not_called()


@pytest.mark.parametrize('value', [True, False])
def test_edit_serializer_accepts_only_boolean_oos_values(value):
    serializer = SpecificationEditRequestSerializer(data={'oos_generating': value})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {'oos_generating': value}


@pytest.mark.parametrize('value', [None, 0, 1, 0.0, 1.0, 'true', 'false', 'Y', 'N', '', [], {}])
def test_edit_serializer_rejects_coercible_non_boolean_oos_values(value):
    serializer = SpecificationEditRequestSerializer(data={'oos_generating': value})
    assert not serializer.is_valid()
    assert 'oos_generating' in serializer.errors


@pytest.mark.parametrize('code', ['S', 'B', 'C', 'E'])
def test_edit_serializer_accepts_rule_type_codes(code):
    serializer = SpecificationEditRequestSerializer(data={'rule_type': code})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {'rule_type': code}


@pytest.mark.parametrize('value', [None, '', ' ', ' S ', 's', 'X', 1, True, [], {}, {'value': 'S'}])
def test_edit_serializer_rejects_invalid_rule_type(value):
    serializer = SpecificationEditRequestSerializer(data={'rule_type': value})
    assert not serializer.is_valid()
    assert 'rule_type' in serializer.errors


@pytest.mark.parametrize('value', [None, 7, True, [], {}])
def test_edit_serializer_rejects_non_string_audit_reason(value):
    serializer = SpecificationEditRequestSerializer(data={'audit_reason': value})
    assert not serializer.is_valid()
    assert 'audit_reason' in serializer.errors


@pytest.mark.parametrize('reason', ['', '   ', '  Approved;reason  '])
def test_edit_serializer_trims_only_audit_reason(reason):
    serializer = SpecificationEditRequestSerializer(data={'audit_reason': reason})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {'audit_reason': reason.strip()}


@pytest.mark.parametrize('date_field', IGNORED_DATES)
@pytest.mark.parametrize('value', [None, '', 'invalid-date', 13, False, ['bad'], {'anything': 'ignored'}])
def test_edit_serializer_ignores_every_date_without_parsing(date_field, value):
    serializer = SpecificationEditRequestSerializer(
        data={date_field: value, 'reference_key': ' keep;text '},
    )
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {'reference_key': ' keep;text '}


@pytest.mark.parametrize(
    'field',
    [
        'restricted', 'spec_id', 'spec_version', 'spec_version_status',
        'spec_purpose', 'create_by', 'mod_by', 'manufacturing_status',
        'security_department_description', 'enovia_part_path_key',
        'specdesc', 'versioneffectivedt', 'u_atsexpirationdate',
        'auditreason', 'processas', 'applylock', 'operationcheck', 'unknown',
    ],
)
def test_edit_serializer_rejects_unknown_and_read_only_fields(field):
    serializer = SpecificationEditRequestSerializer(
        data={'approval_date': {'ignored': True}, field: 'not permitted'},
    )
    assert not serializer.is_valid()
    assert set(serializer.errors) == {field}


@pytest.mark.parametrize('field', [
    '\ud800', '\udfff', 'unknown\ud800field', 'unknown\udfff',
])
def test_patch_rejects_unencodable_field_names_without_echoing_them(
    authenticated_api_client, edit_upstream, field,
):
    repository_factory, _, client_factory = edit_upstream
    response = authenticated_api_client.patch(
        DETAILS_URL,
        data=json.dumps({field: 1, 'unknown': 1, 'reference_key': 'not written'}),
        content_type='application/json',
    )

    assert response.status_code == 400
    assert response.json() == {'non_field_errors': ['Unknown field.']}
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


@pytest.mark.parametrize('field', ['\U00010000', 'unknown\u00e9field', '\ufffd'])
def test_patch_preserves_encodable_unknown_field_errors(
    authenticated_api_client, edit_upstream, field,
):
    repository_factory, _, client_factory = edit_upstream
    response = authenticated_api_client.patch(
        DETAILS_URL,
        data=json.dumps({field: 1}),
        content_type='application/json',
    )

    assert response.status_code == 400
    assert response.json() == {field: 'Unknown field.'}
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


@pytest.mark.parametrize('body', [None, [], [1], True, 7, 'not an object'])
def test_edit_serializer_requires_an_object(body):
    serializer = SpecificationEditRequestSerializer(data=body)
    assert not serializer.is_valid()


def test_edit_response_serializer_exposes_only_the_receipt_contract():
    serializer = SpecificationEditResponseSerializer({
        **receipt(['reference_key']),
        'raw_upstream': 'private',
        'specification': {**IDENTITY, 'output': 'private'},
    })
    assert serializer.data == receipt(['reference_key'])


def test_patch_all_eleven_fields_maps_exactly_one_edit_action_and_receipt(
    api_client, edit_upstream,
):
    _, repository, client_factory = edit_upstream
    assert reverse('specification-details', args=[SPEC_ID, SPEC_VERSION]) == DETAILS_URL

    response = api_client.patch(
        DETAILS_URL,
        {**ALL_EDITS, 'audit_reason': ' Approved revision ', 'mod_date': {'invalid': True}},
        format='json',
    )

    assert response.status_code == 200
    assert response.json() == receipt(ALL_EDITS)
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    for field, getter in LOOKUPS.items():
        if field == 'security_department':
            getattr(repository, getter).assert_called_once_with(ALL_EDITS[field])
        else:
            getattr(repository, getter).assert_called_once_with()
    client_factory.assert_called_once_with()
    client_factory.return_value.post_json.assert_called_once_with(
        'actions/EditSDI',
        {
            'sdcid': 'SpecSDC', 'keyid1': SPEC_ID, 'keyid2': SPEC_VERSION,
            **ALL_PROPERTIES, 'auditreason': 'Approved revision',
        },
    )


@pytest.mark.parametrize('field', ALL_EDITS)
def test_patch_partial_edit_sends_only_the_submitted_property(
    authenticated_api_client, edit_upstream, field,
):
    _, repository, client_factory = edit_upstream
    response = authenticated_api_client.patch(
        DETAILS_URL, {field: ALL_EDITS[field]}, format='json',
    )
    assert response.status_code == 200
    assert response.json() == receipt([field])
    property_name = (
        DATE_FIELDS[field] if field in DATE_FIELDS else (
            NULLABLE_FIELDS[field][0]
            if field in NULLABLE_FIELDS
            else {'rule_type': 'ruletypeflag', 'oos_generating': 'oosgeneratingflag'}[field]
        )
    )
    client_factory.return_value.post_json.assert_called_once_with(
        'actions/EditSDI',
        {
            'sdcid': 'SpecSDC', 'keyid1': SPEC_ID, 'keyid2': SPEC_VERSION,
            property_name: ALL_PROPERTIES[property_name],
        },
    )
    for lookup_field, getter in LOOKUPS.items():
        if lookup_field != field:
            getattr(repository, getter).assert_not_called()


@pytest.mark.parametrize('field', NULLABLE_FIELDS)
@pytest.mark.parametrize('value', [None, ''])
def test_patch_clearing_includes_an_empty_property_and_bypasses_lookups(
    authenticated_api_client, edit_upstream, field, value,
):
    _, repository, client_factory = edit_upstream
    response = authenticated_api_client.patch(DETAILS_URL, {field: value}, format='json')
    assert response.status_code == 200
    assert response.json() == receipt([field])
    client_factory.return_value.post_json.assert_called_once_with(
        'actions/EditSDI',
        {
            'sdcid': 'SpecSDC', 'keyid1': SPEC_ID, 'keyid2': SPEC_VERSION,
            NULLABLE_FIELDS[field][0]: '',
        },
    )
    for getter in LOOKUPS.values():
        getattr(repository, getter).assert_not_called()


def test_patch_false_oos_generating_sends_n(authenticated_api_client, edit_upstream):
    _, _, client_factory = edit_upstream
    response = authenticated_api_client.patch(
        DETAILS_URL, {'oos_generating': False}, format='json',
    )
    assert response.status_code == 200
    payload = client_factory.return_value.post_json.call_args.args[1]
    assert payload['oosgeneratingflag'] == 'N'


@pytest.mark.parametrize(
    'body',
    [
        {},
        {'audit_reason': ''},
        {'audit_reason': '   '},
        {'audit_reason': 'A valid audit reason with no edit'},
        {field: {'invalid-date': True} for field in IGNORED_DATES},
        {'approval_date': False, 'audit_reason': 'Ignored audit only'},
    ],
)
def test_patch_noop_checks_source_but_never_fetches_rest_token_or_posts(
    api_client, edit_upstream, body,
):
    _, repository, client_factory = edit_upstream
    response = api_client.patch(DETAILS_URL, body, format='json')
    assert response.status_code == 200
    assert response.json() == receipt([])
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    for getter in LOOKUPS.values():
        getattr(repository, getter).assert_not_called()
    client_factory.assert_not_called()


@pytest.mark.parametrize('reason', ['', '   ', '  Approved;reason  '])
def test_patch_sends_only_nonempty_trimmed_audit_reason(
    authenticated_api_client, edit_upstream, reason,
):
    _, _, client_factory = edit_upstream
    response = authenticated_api_client.patch(
        DETAILS_URL, {'reference_key': '', 'audit_reason': reason}, format='json',
    )
    assert response.status_code == 200
    payload = client_factory.return_value.post_json.call_args.args[1]
    if reason.strip():
        assert payload['auditreason'] == reason.strip()
    else:
        assert 'auditreason' not in payload
    assert response.json() == receipt(['reference_key'])


def test_anonymous_patch_still_requires_provisional_source(api_client, edit_upstream):
    repository_factory, repository, client_factory = edit_upstream
    repository.get_details.return_value = {'versionstatus': 'A'}
    response = api_client.patch(DETAILS_URL, ALL_EDITS, format='json')
    assert response.status_code == 409
    assert response.json() == {'detail': 'Only Provisional specifications can be edited.'}
    repository_factory.assert_called_once_with()
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    client_factory.assert_not_called()


def test_details_get_access_and_response_are_unchanged(api_client, edit_upstream):
    repository_factory, _, client_factory = edit_upstream
    original_response = {'specification': {'spec_id': SPEC_ID, 'restricted': False}}
    with patch('specifications.overview.views.get_specification_details_service') as factory:
        factory.return_value.get_specification_details.return_value = original_response
        response = api_client.get(DETAILS_URL)
    assert response.status_code == 200
    assert response.json() == original_response
    factory.return_value.get_specification_details.assert_called_once_with(
        spec_id=SPEC_ID, spec_version=SPEC_VERSION,
    )
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


@pytest.mark.parametrize('body', [{}, {'reference_key': 'new'}])
@pytest.mark.parametrize('source', ['missing', 'template'])
def test_patch_missing_or_template_source_is_404_without_post(
    authenticated_api_client, edit_upstream, body, source,
):
    _, repository, client_factory = edit_upstream
    repository.get_details.return_value = None
    response = authenticated_api_client.patch(
        reverse('specification-details', args=[source, SPEC_VERSION]), body, format='json',
    )
    assert response.status_code == 404
    assert response.json() == {'detail': 'Specification not found.'}
    repository.get_details.assert_called_once_with(source, SPEC_VERSION)
    client_factory.assert_not_called()


@pytest.mark.parametrize('body', [{}, {'reference_key': 'new'}, {'audit_reason': 'Only audit'}])
@pytest.mark.parametrize('status', ['C', 'A', 'E', 'X', '', 'p', ' P ', None, True, 0, 'unknown'])
def test_patch_rejects_every_non_p_status_even_for_noop(
    authenticated_api_client, edit_upstream, body, status,
):
    _, repository, client_factory = edit_upstream
    repository.get_details.return_value = {'versionstatus': status}
    response = authenticated_api_client.patch(DETAILS_URL, body, format='json')
    assert response.status_code == 409
    assert response.json() == {
        'detail': 'Only Provisional specifications can be edited.',
    }
    for getter in LOOKUPS.values():
        getattr(repository, getter).assert_not_called()
    client_factory.assert_not_called()


def test_patch_missing_status_is_409(authenticated_api_client, edit_upstream):
    _, repository, client_factory = edit_upstream
    repository.get_details.return_value = {}
    response = authenticated_api_client.patch(DETAILS_URL, {}, format='json')
    assert response.status_code == 409
    client_factory.assert_not_called()


@pytest.mark.parametrize(
    'body',
    [
        {'restricted': True}, {'reference_key': {'value': 'code'}},
        {'oos_generating': 'Y'}, {'rule_type': ''}, {'audit_reason': None},
        {'reference_key': 'x' * 81}, {'unknown': 1},
        [], [1], None, True, 7, 'not an object',
    ],
)
def test_invalid_patch_is_400_before_any_integration(
    authenticated_api_client, edit_upstream, body,
):
    repository_factory, _, client_factory = edit_upstream
    response = authenticated_api_client.generic(
        'PATCH', DETAILS_URL, data=json.dumps(body), content_type='application/json',
    )
    assert response.status_code == 400
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


def test_patch_invalid_json_is_400_before_any_integration(
    authenticated_api_client, edit_upstream,
):
    repository_factory, _, client_factory = edit_upstream
    response = authenticated_api_client.generic(
        'PATCH', DETAILS_URL, data='{', content_type='application/json',
    )
    assert response.status_code == 400
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


@pytest.mark.parametrize('field', ['spec_id', 'spec_version'])
@pytest.mark.parametrize('key', [' ', 'x' * 41, '1;2', '\t001', '001\n', '001\x00', '001\x7f', '001\u200b'])
def test_patch_reuses_single_sdi_key_validation(
    authenticated_api_client, edit_upstream, field, key,
):
    repository_factory, _, client_factory = edit_upstream
    source = {**IDENTITY, field: key}
    response = authenticated_api_client.patch(
        reverse('specification-details', kwargs=source), ALL_EDITS, format='json',
    )
    assert response.status_code == 400
    repository_factory.assert_not_called()
    client_factory.assert_not_called()


def test_patch_trims_source_keys_using_shared_version_source_rules(
    authenticated_api_client, edit_upstream,
):
    _, repository, client_factory = edit_upstream
    url = reverse('specification-details', args=[f' {SPEC_ID} ', f' {SPEC_VERSION} '])
    response = authenticated_api_client.patch(url, {'reference_key': 'value'}, format='json')
    assert response.status_code == 200
    assert response.json() == receipt(['reference_key'])
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    payload = client_factory.return_value.post_json.call_args.args[1]
    assert payload['keyid1'] == SPEC_ID
    assert payload['keyid2'] == SPEC_VERSION


@pytest.mark.parametrize('field', LOOKUPS)
@pytest.mark.parametrize('code', ['unknown', 'Display label', ' ', ' code with whitespace '])
def test_patch_dynamic_codes_are_revalidated_before_post_and_errors_are_field_specific(
    authenticated_api_client, edit_upstream, field, code,
):
    _, repository, client_factory = edit_upstream
    getter = getattr(repository, LOOKUPS[field])
    if field == 'security_department':
        getter.return_value = False
    response = authenticated_api_client.patch(
        DETAILS_URL, {field: code, 'reference_key': 'must not be written'}, format='json',
    )
    assert response.status_code == 400
    assert set(response.json()) == {field}
    getter.assert_called_once_with(*([code] if field == 'security_department' else []))
    client_factory.assert_not_called()


@pytest.mark.parametrize('field', LOOKUPS)
def test_patch_revalidates_codes_even_when_identical_to_source(
    authenticated_api_client, edit_upstream, field,
):
    _, repository, client_factory = edit_upstream
    getter = getattr(repository, LOOKUPS[field])
    getter.return_value = False if field == 'security_department' else []
    response = authenticated_api_client.patch(
        DETAILS_URL, {field: ALL_EDITS[field]}, format='json',
    )
    assert response.status_code == 400
    assert set(response.json()) == {field}
    client_factory.assert_not_called()


@pytest.mark.parametrize('field', LOOKUPS)
def test_patch_validated_lookup_codes_are_forwarded_literally(
    authenticated_api_client, edit_upstream, field,
):
    _, repository, client_factory = edit_upstream
    code = ' literal;code '
    getter = getattr(repository, LOOKUPS[field])
    if field != 'security_department':
        getter.return_value = [{'value': code, 'label': 'Display label'}]
    response = authenticated_api_client.patch(DETAILS_URL, {field: code}, format='json')
    assert response.status_code == 200
    property_name = NULLABLE_FIELDS[field][0]
    assert client_factory.return_value.post_json.call_args.args[1][property_name] == code
    if field == 'security_department':
        getter.assert_called_once_with(code)


def test_service_reports_all_invalid_lookups_without_writing():
    repository = configure_repository(Mock())
    gateway = Mock()
    for field, getter in LOOKUPS.items():
        getattr(repository, getter).return_value = False if field == 'security_department' else []
    service = SpecificationEditService(repository, gateway)
    with pytest.raises(ValidationError) as error:
        service.edit_specification(**IDENTITY, edits=ALL_EDITS)
    assert set(error.value.detail) == set(LOOKUPS)
    gateway.edit_specification.assert_not_called()


def test_service_returns_receipt_not_readback_or_diff():
    repository = configure_repository(Mock())
    gateway = Mock()
    gateway.edit_specification.return_value = {'private_upstream': 'ignored'}
    service = SpecificationEditService(repository, gateway)
    result = service.edit_specification(**IDENTITY, edits=ALL_EDITS)
    assert result == receipt(ALL_EDITS)
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    gateway.edit_specification.assert_called_once_with(
        **IDENTITY, edits=ALL_EDITS, audit_reason='',
    )


def test_service_provisional_error_is_a_domain_error():
    repository = configure_repository(Mock())
    repository.get_details.return_value = {'versionstatus': 'A'}
    with pytest.raises(SpecificationNotProvisionalError):
        SpecificationEditService(repository, Mock()).edit_specification(**IDENTITY, edits={})


@pytest.mark.parametrize(
    'failure_location',
    ['repository_factory', 'query', *LOOKUPS.values(), 'client_factory', 'action'],
)
def test_patch_infrastructure_errors_are_safe_and_never_retried(
    authenticated_api_client, edit_upstream, failure_location, caplog,
):
    repository_factory, repository, client_factory = edit_upstream
    if failure_location == 'repository_factory':
        repository_factory.side_effect = NexusSpecificationsRepositoryError('private configuration')
    elif failure_location == 'query':
        repository.get_details.side_effect = NexusSpecificationsRepositoryError('private Oracle')
    elif failure_location in LOOKUPS.values():
        getattr(repository, failure_location).side_effect = NexusSpecificationsRepositoryError(
            'private lookup query',
        )
    elif failure_location == 'client_factory':
        client_factory.side_effect = NexusRestClientError('private token configuration')
    else:
        client_factory.return_value.post_json.side_effect = NexusRestClientError('private payload')
    response = authenticated_api_client.patch(DETAILS_URL, ALL_EDITS, format='json')
    assert response.status_code == 502
    assert response.json() == {'detail': SPECIFICATION_EDIT_ERROR_DETAIL}
    assert 'private' not in caplog.text
    if failure_location not in ('client_factory', 'action'):
        client_factory.assert_not_called()
    if failure_location == 'action':
        client_factory.return_value.post_json.assert_called_once()


@pytest.mark.parametrize('status_code', [200, 201, 202, 299])
def test_edit_gateway_accepts_http_2xx_and_empty_success_output(rest_client, status_code):
    rest_client.post_json.return_value = NexusJsonResponse(status_code, success_payload())
    assert NexusSpecificationEditGateway(rest_client).edit_specification(
        **IDENTITY, edits={'reference_key': ''},
    ) is None
    rest_client.post_json.assert_called_once()


@pytest.mark.parametrize('status_code', [199, 300, 400, 401, 429, 500, 503])
def test_edit_gateway_rejects_non_2xx_even_with_success_envelope(rest_client, status_code):
    rest_client.post_json.return_value = NexusJsonResponse(status_code, success_payload())
    with pytest.raises(NexusSpecificationEditError, match=SPECIFICATION_EDIT_ERROR_DETAIL):
        NexusSpecificationEditGateway(rest_client).edit_specification(
            **IDENTITY, edits={'reference_key': 'value'},
        )
    rest_client.post_json.assert_called_once()


@pytest.mark.parametrize(
    'payload',
    [
        None, [], 'private upstream', {}, {'output': {}},
        {'code': 200, 'output': {}},
        {'status': 'OK', 'output': {}},
        {'code': 200, 'status': 'OK'},
        {'code': 200, 'status': 'OK', 'output': None},
        {'code': 200, 'status': 'OK', 'output': []},
        {'code': 200, 'status': 'OK', 'output': 'private output'},
        {'code': 200, 'status': 'OK', 'output': [{}]},
    ],
)
def test_edit_gateway_rejects_missing_or_malformed_envelopes(rest_client, payload, caplog):
    rest_client.post_json.return_value = NexusJsonResponse(200, payload)
    with pytest.raises(NexusSpecificationEditError) as error:
        NexusSpecificationEditGateway(rest_client).edit_specification(
            **IDENTITY, edits={'reference_key': 'value'},
        )
    assert str(error.value) == SPECIFICATION_EDIT_ERROR_DETAIL
    assert 'private' not in caplog.text
    rest_client.post_json.assert_called_once()


@pytest.mark.parametrize('code', [None, True, False, 200.0, '200', 0, 201, 500, [], {}])
def test_edit_gateway_requires_exact_integer_code_200(rest_client, code):
    rest_client.post_json.return_value = NexusJsonResponse(
        200, {**success_payload(), 'code': code},
    )
    with pytest.raises(NexusSpecificationEditError):
        NexusSpecificationEditGateway(rest_client).edit_specification(
            **IDENTITY, edits={'reference_key': 'value'},
        )
    rest_client.post_json.assert_called_once()


@pytest.mark.parametrize('status', [None, '', 'ok', 'ERROR', ' OK ', True, 200, [], {}])
def test_edit_gateway_requires_exact_ok_status(rest_client, status):
    rest_client.post_json.return_value = NexusJsonResponse(
        200, {**success_payload(), 'status': status},
    )
    with pytest.raises(NexusSpecificationEditError):
        NexusSpecificationEditGateway(rest_client).edit_specification(
            **IDENTITY, edits={'reference_key': 'value'},
        )


@pytest.mark.parametrize('location', ['envelope', 'output'])
@pytest.mark.parametrize('field', ['error', 'errors'])
@pytest.mark.parametrize('value', ['private rejection', ['private error'], {'private': 'code'}])
def test_edit_gateway_rejects_contradictory_nonempty_errors(
    rest_client, location, field, value, caplog,
):
    payload = success_payload()
    (payload if location == 'envelope' else payload['output'])[field] = value
    rest_client.post_json.return_value = NexusJsonResponse(200, payload)
    with pytest.raises(NexusSpecificationEditError):
        NexusSpecificationEditGateway(rest_client).edit_specification(
            **IDENTITY, edits={'reference_key': 'value'},
        )
    assert 'private' not in caplog.text
    rest_client.post_json.assert_called_once()


@pytest.mark.parametrize('empty_error', [None, '', [], {}])
def test_edit_gateway_accepts_empty_errors_and_ignores_output_metadata(rest_client, empty_error):
    rest_client.post_json.return_value = NexusJsonResponse(
        200,
        {
            **success_payload(),
            'error': empty_error, 'errors': empty_error,
            'output': {'error': empty_error, 'errors': empty_error, 'private_metadata': 'ignored'},
        },
    )
    NexusSpecificationEditGateway(rest_client).edit_specification(
        **IDENTITY, edits={'reference_key': 'value'},
    )


@pytest.mark.parametrize('key', ['spec_id', 'spec_version'])
@pytest.mark.parametrize('value', [None, '', ' ', True, 1, [], {}, 'x' * 41, '1;2', '1/2', '001\u200b'])
def test_edit_gateway_invalid_source_never_creates_rest_client(key, value):
    with patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as factory:
        with pytest.raises(NexusSpecificationEditError):
            NexusSpecificationEditGateway().edit_specification(
                **{**IDENTITY, key: value}, edits={'reference_key': 'value'},
            )
    factory.assert_not_called()


@pytest.mark.parametrize(
    'edits', [{'restricted': True}, {'oos_generating': 1}, {'reference_key': 42}],
)
def test_edit_gateway_defensively_validates_properties_before_fetching_token(edits):
    with patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as factory:
        with pytest.raises(NexusSpecificationEditError):
            NexusSpecificationEditGateway().edit_specification(**IDENTITY, edits=edits)
    factory.assert_not_called()


@pytest.mark.parametrize('edits', [{}, {'approval_date': {'unparsed': True}}])
def test_edit_gateway_noop_never_creates_a_rest_client(edits):
    with patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as factory:
        NexusSpecificationEditGateway().edit_specification(
            **IDENTITY, edits=edits, audit_reason='Audit only',
        )
    factory.assert_not_called()


@pytest.mark.parametrize('payload', [{'code': 500, 'status': 'OK', 'output': {}}, {'output': []}])
def test_patch_rejected_action_envelope_is_safe_502_once(
    authenticated_api_client, edit_upstream, payload, caplog,
):
    _, repository, client_factory = edit_upstream
    client_factory.return_value.post_json.return_value = NexusJsonResponse(200, payload)
    response = authenticated_api_client.patch(
        DETAILS_URL, {'reference_key': 'private submitted value'}, format='json',
    )
    assert response.status_code == 502
    assert response.json() == {'detail': SPECIFICATION_EDIT_ERROR_DETAIL}
    assert 'private submitted value' not in caplog.text
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    client_factory.return_value.post_json.assert_called_once()


@pytest.mark.parametrize('outcome', ['success', 'timeout', 'http_error', 'invalid_json', 'application_error'])
def test_patch_real_rest_factory_and_mock_transport_send_exactly_one_post(
    authenticated_api_client, outcome, caplog,
):
    requests = []

    def handle_request(request):
        requests.append(request)
        if outcome == 'timeout':
            raise httpx.ReadTimeout('private upstream timeout payload', request=request)
        if outcome == 'http_error':
            return httpx.Response(503, json={'error': 'private upstream HTTP payload'})
        if outcome == 'invalid_json':
            return httpx.Response(200, content=b'private invalid JSON payload')
        if outcome == 'application_error':
            return httpx.Response(200, json={**success_payload(), 'code': 500})
        return httpx.Response(200, json=success_payload())

    async_client = httpx.AsyncClient

    def mocked_http_client(**kwargs):
        assert kwargs == {'verify': True}
        return async_client(transport=httpx.MockTransport(handle_request), **kwargs)

    repository = configure_repository(Mock())
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository',
            return_value=repository,
        ),
        patch(
            'nexus.connectors.rest_client.MdmaConfig.get_instance',
            return_value=Mock(
                environment='nexus.example.invalid',
                labvantage_rest_token='private-unit-test-token',
            ),
        ) as config_factory,
        patch('nexus.connectors.rest_client.httpx.AsyncClient', side_effect=mocked_http_client),
    ):
        response = authenticated_api_client.patch(
            DETAILS_URL,
            {
                **ALL_EDITS,
                'audit_reason': ' private approved reason ',
                **{field: {'unparsed': 'private date'} for field in IGNORED_DATES},
            },
            format='json',
        )

    config_factory.assert_called_once_with(download_cert=False)
    assert len(requests) == 1
    request = requests[0]
    assert request.method == 'POST'
    assert str(request.url) == 'https://nexus.example.invalid/labvantage/rest/actions/EditSDI'
    assert not request.url.query
    assert request.headers['authorization'] == 'Token private-unit-test-token'
    assert request.headers['content-type'] == 'application/json'
    assert 'processas' not in request.headers
    assert json.loads(request.content) == {
        'sdcid': 'SpecSDC', 'keyid1': SPEC_ID, 'keyid2': SPEC_VERSION,
        **ALL_PROPERTIES, 'auditreason': 'private approved reason',
    }
    repository.get_details.assert_called_once_with(SPEC_ID, SPEC_VERSION)
    assert 'private' not in caplog.text
    assert 'Literal description' not in caplog.text
    if outcome == 'success':
        assert response.status_code == 200
        assert response.json() == receipt(ALL_EDITS)
    else:
        assert response.status_code == 502
        assert response.json() == {'detail': SPECIFICATION_EDIT_ERROR_DETAIL}


def test_patch_real_rest_configuration_failure_does_not_log_raw_exception(
    authenticated_api_client, caplog,
):
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository',
            return_value=configure_repository(Mock()),
        ),
        patch(
            'nexus.connectors.rest_client.MdmaConfig.get_instance',
            side_effect=ValueError('private token from configuration'),
        ),
        patch('nexus.connectors.rest_client.httpx.AsyncClient') as http_client,
    ):
        response = authenticated_api_client.patch(
            DETAILS_URL, {'reference_key': 'value'}, format='json',
        )
    assert response.status_code == 502
    assert response.json() == {'detail': SPECIFICATION_EDIT_ERROR_DETAIL}
    assert 'private' not in caplog.text
    http_client.assert_not_called()


def test_patch_real_repository_factory_failure_does_not_log_configuration(
    authenticated_api_client, caplog,
):
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository',
            side_effect=create_nexus_specifications_repository.__wrapped__,
        ),
        patch(
            'specifications.overview.nexus_repository.MdmaConfig.get_instance',
            side_effect=ValueError('private Oracle configuration'),
        ),
        patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as client_factory,
    ):
        response = authenticated_api_client.patch(
            DETAILS_URL, {'reference_key': 'value'}, format='json',
        )
    assert response.status_code == 502
    assert response.json() == {'detail': SPECIFICATION_EDIT_ERROR_DETAIL}
    assert 'private' not in caplog.text
    client_factory.assert_not_called()


@pytest.mark.parametrize('operation', ['get_details', *LOOKUPS.values()])
def test_patch_real_repository_errors_do_not_log_raw_sql_or_values(
    authenticated_api_client, operation, caplog,
):
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.side_effect = SQLAlchemyError('private SQL and bind parameters')
    repository = NexusSpecificationsRepository(engine)
    body = {'reference_key': 'value'}
    if operation != 'get_details':
        repository.get_details = Mock(return_value={'versionstatus': 'P'})
        field = next(field for field, getter in LOOKUPS.items() if getter == operation)
        body = {field: ALL_EDITS[field]}
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository',
            return_value=repository,
        ),
        patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as client_factory,
    ):
        response = authenticated_api_client.patch(DETAILS_URL, body, format='json')
    assert response.status_code == 502
    assert response.json() == {'detail': SPECIFICATION_EDIT_ERROR_DETAIL}
    assert 'private' not in caplog.text
    client_factory.assert_not_called()


def test_safe_edit_logging_is_scoped_and_preserves_existing_client_logging():
    logger = logging.getLogger('nexus.connectors.rest_client')
    exception = ValueError('private upstream exception')
    exc_info = (ValueError, exception, None)

    def make_record():
        return logger.makeRecord(
            logger.name, logging.ERROR, __file__, 1, 'Safe metadata', (), exc_info,
        )

    outside = make_record()
    assert logger.filter(outside)
    assert outside.exc_info is exc_info
    with safe_edit_logging():
        inside = make_record()
        inside.exc_text = 'private cached traceback'
        assert logger.filter(inside)
        assert inside.exc_info is None
        assert inside.exc_text is None
    after = make_record()
    assert logger.filter(after)
    assert after.exc_info is exc_info


def test_patch_engine_connection_failure_redacts_stdout_and_logs(
    authenticated_api_client, caplog, capsys,
):
    engine = MagicMock()
    engine.connect.side_effect = SQLAlchemyError('private Oracle diagnostic and credentials')
    config = Mock(
        labvantage_database_username='synthetic-user',
        labvantage_database_password='private-synthetic-password',
        labvantage_database_server='private.example.invalid',
        labvantage_database_port=1521,
        labvantage_database_sid='synthetic-sid',
    )
    with (
        patch(
            'specifications.overview.views.create_nexus_specifications_repository',
            side_effect=create_nexus_specifications_repository.__wrapped__,
        ),
        patch(
            'specifications.overview.nexus_repository.MdmaConfig.get_instance',
            return_value=config,
        ),
        patch('mda_workflows.utils.db_utils.create_engine', return_value=engine),
        patch('mda_workflows.utils.db_utils.time.sleep'),
        patch('mda_workflows.utils.db_utils.socket.socket') as socket_factory,
        patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as client_factory,
    ):
        response = authenticated_api_client.patch(
            DETAILS_URL, {'reference_key': 'value'}, format='json',
        )

    assert response.status_code == 502
    assert response.json() == {'detail': SPECIFICATION_EDIT_ERROR_DETAIL}
    assert engine.connect.call_count == 3
    socket_factory.assert_not_called()
    client_factory.assert_not_called()
    captured = capsys.readouterr()
    assert 'private' not in captured.out + captured.err + caplog.text
    assert 'error_type=SQLAlchemyError' in caplog.text


@pytest.mark.parametrize('redact_errors', [False, True])
def test_engine_error_redaction_is_opt_in_and_preserves_legacy_callers(
    redact_errors, capsys, caplog,
):
    engine = MagicMock()
    engine.connect.side_effect = SQLAlchemyError('private Oracle diagnostic')
    kwargs = {'redact_errors': True} if redact_errors else {}
    with (
        patch('mda_workflows.utils.db_utils.create_engine', return_value=engine),
        patch('mda_workflows.utils.db_utils.time.sleep'),
        patch('mda_workflows.utils.db_utils.socket.socket') as socket_factory,
    ):
        socket_factory.return_value.getsockname.return_value = ('127.0.0.1', 1234)
        with pytest.raises(SQLAlchemyError):
            get_engine('user', 'password', 'synthetic.invalid', 1521, 'sid', **kwargs)
    captured = capsys.readouterr()
    assert ('private Oracle diagnostic' in captured.out) is (not redact_errors)
    if redact_errors:
        socket_factory.assert_not_called()
        assert 'private' not in captured.out + captured.err + caplog.text
    else:
        socket_factory.assert_called_once()
