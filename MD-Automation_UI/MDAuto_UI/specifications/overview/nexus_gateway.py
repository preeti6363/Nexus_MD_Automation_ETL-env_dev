"""Nexus action adapters owned by the Specifications overview section."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
import logging

from rest_framework.exceptions import ValidationError

from nexus.connectors.rest_client import (
    NexusRestClient,
    NexusRestClientError,
    create_nexus_rest_client,
)

from .serializers import (
    SpecificationEditRequestSerializer,
    SpecificationVersionIdentitySerializer,
    SpecificationVersionSourceSerializer,
)
from .nexus_logging import safe_edit_logging


logger = logging.getLogger(__name__)
VERSION_CREATION_ERROR_DETAIL = 'Unable to create a new specification version in Nexus.'
SPECIFICATION_EDIT_ERROR_DETAIL = 'Unable to edit the specification in Nexus.'
EDIT_FIELD_PROPERTIES = {
    'spec_description': 'specdesc',
    'oos_generating': 'oosgeneratingflag',
    'spec_usage': 'specusetype',
    'rule_type': 'ruletypeflag',
    'default_condition': 'defaultcondition',
    'security_department': 'securitydepartment',
    'reference_system': 'u_referencesystem',
    'reference_key': 'u_referencekey',
    'ats_number': 'u_atsnumber',
    'effective_date': 'versioneffectivedt',
    'ats_expiration_date': 'u_atsexpirationdate',
}


class NexusSpecificationVersionError(Exception):
    """The action could not confirm a newly created specification identity."""


@dataclass(frozen=True)
class NexusSpecificationVersion:
    spec_id: str
    spec_version: str


class NexusSpecificationVersionGateway:
    def __init__(self, rest_client: NexusRestClient | None = None) -> None:
        self._rest_client = rest_client

    def create_version(
        self,
        spec_id: str,
        spec_version: str,
        audit_reason: str = '',
    ) -> NexusSpecificationVersion:
        try:
            source = SpecificationVersionSourceSerializer(
                data={'spec_id': spec_id, 'spec_version': spec_version}
            )
            source.is_valid(raise_exception=True)
            spec_id = source.validated_data['spec_id']
            spec_version = source.validated_data['spec_version']
            payload = {
                'sdcid': 'SpecSDC',
                'keyid1': spec_id,
                'keyid2': spec_version,
            }
            if audit_reason.strip():
                payload['auditreason'] = audit_reason.strip()

            client = (
                self._rest_client
                if self._rest_client is not None
                else create_nexus_rest_client()
            )
            response = client.post_json('actions/AddSDIVersion', payload)
            if not 200 <= response.status_code < 300:
                raise ValueError('Unexpected action HTTP status.')
            return self._parse_identity(response.payload, spec_id, spec_version)
        except (
            NexusRestClientError,
            ValidationError,
            AttributeError,
            KeyError,
            OSError,
            TypeError,
            ValueError,
        ) as error:
            logger.error(
                'Specification version action failed: error_type=%s',
                type(error).__name__,
            )
            raise NexusSpecificationVersionError(VERSION_CREATION_ERROR_DETAIL) from error

    @staticmethod
    def _parse_identity(
        payload: object,
        spec_id: str,
        spec_version: str,
    ) -> NexusSpecificationVersion:
        if not isinstance(payload, Mapping):
            raise ValueError('Expected an action response mapping.')
        output = payload.get('output')
        if not isinstance(output, Mapping):
            raise ValueError('Expected an action output mapping.')
        for envelope in (payload, output):
            if envelope.get('error') or envelope.get('errors'):
                raise ValueError('Nexus reported an action error.')
        identity = SpecificationVersionIdentitySerializer(
            data={
                'spec_id': output.get('newkeyid1'),
                'spec_version': output.get('newkeyid2'),
            }
        )
        identity.is_valid(raise_exception=True)
        values = identity.validated_data
        if values['spec_id'] != spec_id or values['spec_version'] == spec_version:
            raise ValueError('Nexus did not confirm a new version of the source.')
        return NexusSpecificationVersion(**values)


class NexusSpecificationEditError(Exception):
    """The action could not confirm that the specification edit succeeded."""


class NexusSpecificationEditGateway:
    def __init__(self, rest_client: NexusRestClient | None = None) -> None:
        self._rest_client = rest_client

    @safe_edit_logging()
    def edit_specification(
        self,
        spec_id: str,
        spec_version: str,
        edits: Mapping[str, object],
        audit_reason: str = '',
    ) -> None:
        try:
            source = SpecificationVersionSourceSerializer(
                data={'spec_id': spec_id, 'spec_version': spec_version}
            )
            source.is_valid(raise_exception=True)
            request = SpecificationEditRequestSerializer(
                data={**edits, 'audit_reason': audit_reason}
            )
            request.is_valid(raise_exception=True)
            values = request.validated_data
            submitted_fields = set(values) & EDIT_FIELD_PROPERTIES.keys()
            if not submitted_fields:
                return
            payload = {
                'sdcid': 'SpecSDC',
                'keyid1': source.validated_data['spec_id'],
                'keyid2': source.validated_data['spec_version'],
            }
            for field in submitted_fields:
                value = values[field]
                if field == 'oos_generating':
                    value = 'Y' if value else 'N'
                elif value is None:
                    value = ''
                elif isinstance(value, datetime):
                    value = value.replace(tzinfo=None).isoformat(sep=' ', timespec='seconds')
                payload[EDIT_FIELD_PROPERTIES[field]] = value
            if values['audit_reason']:
                payload['auditreason'] = values['audit_reason']

            client = (
                self._rest_client
                if self._rest_client is not None
                else create_nexus_rest_client()
            )
            response = client.post_json('actions/EditSDI', payload)
            if not 200 <= response.status_code < 300:
                raise ValueError('Unexpected action HTTP status.')
            self._validate_success(response.payload)
        except (
            NexusRestClientError,
            ValidationError,
            AttributeError,
            KeyError,
            OSError,
            TypeError,
            ValueError,
        ) as error:
            logger.error(
                'Specification edit action failed: error_type=%s',
                type(error).__name__,
            )
            raise NexusSpecificationEditError(SPECIFICATION_EDIT_ERROR_DETAIL) from error

    @staticmethod
    def _validate_success(payload: object) -> None:
        if not isinstance(payload, Mapping):
            raise ValueError('Expected an action response mapping.')
        if type(payload.get('code')) is not int or payload['code'] != 200:
            raise ValueError('Expected an action success code.')
        if payload.get('status') != 'OK':
            raise ValueError('Expected an action success status.')
        output = payload.get('output')
        if not isinstance(output, Mapping):
            raise ValueError('Expected an action output mapping.')
        for envelope in (payload, output):
            if envelope.get('error') or envelope.get('errors'):
                raise ValueError('Nexus reported an action error.')
