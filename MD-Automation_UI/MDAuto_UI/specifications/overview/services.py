"""Services owned by the Specifications overview section."""

from datetime import datetime
from typing import Any

from rest_framework.exceptions import ValidationError

from .nexus_dates import (
    NEXUS_SOURCE_TIME_ZONE as NEXUS_SOURCE_TIME_ZONE,
    NonexistentNexusSpecificationDateError as NonexistentNexusSpecificationDateError,
    normalize_nexus_datetime,
)
from .nexus_gateway import (
    EDIT_FIELD_PROPERTIES,
    NexusSpecificationEditGateway,
    NexusSpecificationVersionGateway,
)
from .nexus_logging import safe_edit_logging
from .nexus_repository import NexusSpecificationsRepository
from .serializers import (
    SpecificationDetailsResponseSerializer,
    SpecificationEditOptionsResponseSerializer,
    SpecificationEditResponseSerializer,
    SpecificationSearchResponseSerializer,
    SpecificationVersionResponseSerializer,
    SecurityDepartmentSearchResponseSerializer,
)


VERSION_STATUS_LABELS = {
    'P': 'Provisional',
    'C': 'Current',
    'A': 'Active',
    'E': 'Expired',
    'X': 'Expired',
}
RULE_TYPE_LABELS = {
    'S': 'Structured',
    'B': 'Banded',
    'C': 'Custom',
    'E': 'Expression (unsupported)',
}
DETAILS_DATE_FIELDS = (
    'versioneffectivedt',
    'versionapproveddt',
    'createdt',
    'moddt',
    'u_atsexpirationdate',
)


class SpecificationNotProvisionalError(Exception):
    """The source status does not permit overview editing."""


class SpecificationEditService:
    def __init__(
        self,
        nexus_repository: NexusSpecificationsRepository,
        nexus_gateway: NexusSpecificationEditGateway,
    ) -> None:
        self._nexus_repository = nexus_repository
        self._nexus_gateway = nexus_gateway

    @safe_edit_logging()
    def edit_specification(
        self,
        spec_id: str,
        spec_version: str,
        edits: dict[str, object],
        audit_reason: str = '',
    ) -> dict[str, Any] | None:
        details = self._nexus_repository.get_details(spec_id, spec_version)
        if details is None:
            return None
        if details.get('versionstatus') != 'P':
            raise SpecificationNotProvisionalError(
                'Only Provisional specifications can be edited.'
            )

        lookup_getters = {
            'spec_usage': self._nexus_repository.get_spec_usage_options,
            'reference_system': self._nexus_repository.get_reference_system_options,
            'default_condition': self._nexus_repository.get_default_condition_options,
        }
        errors = {}
        for field, getter in lookup_getters.items():
            value = edits.get(field)
            if value is not None and value != '':
                if not any(option['value'] == value for option in getter()):
                    errors[field] = 'Unknown or inactive option.'
        department = edits.get('security_department')
        if department is not None and department != '':
            if not self._nexus_repository.is_active_security_department(department):
                errors['security_department'] = 'Unknown or inactive department.'
        if errors:
            raise ValidationError(errors)

        updated_fields = sorted(set(edits) & EDIT_FIELD_PROPERTIES.keys())
        if updated_fields:
            self._nexus_gateway.edit_specification(
                spec_id=spec_id,
                spec_version=spec_version,
                edits=edits,
                audit_reason=audit_reason,
            )
        return SpecificationEditResponseSerializer({
            'specification': {'spec_id': spec_id, 'spec_version': spec_version},
            'updated_fields': updated_fields,
        }).data


class SpecificationVersionService:
    def __init__(
        self,
        nexus_repository: NexusSpecificationsRepository,
        nexus_gateway: NexusSpecificationVersionGateway,
    ) -> None:
        self._nexus_repository = nexus_repository
        self._nexus_gateway = nexus_gateway

    def create_specification_version(
        self,
        spec_id: str,
        spec_version: str,
        audit_reason: str = '',
    ) -> dict[str, dict[str, str]] | None:
        if self._nexus_repository.get_details(spec_id, spec_version) is None:
            return None
        version = self._nexus_gateway.create_version(
            spec_id=spec_id,
            spec_version=spec_version,
            audit_reason=audit_reason,
        )
        return SpecificationVersionResponseSerializer(
            {'specification': version}
        ).data


class SpecificationSearchService:
    """Coordinate paginated specification search through Nexus Oracle."""

    def __init__(self, nexus_repository: NexusSpecificationsRepository) -> None:
        self._nexus_repository = nexus_repository

    def search_specifications(
        self,
        spec_id: str,
        spec_version: str,
        reference_key: str,
        page: int,
        page_size: int,
    ) -> dict[str, Any]:
        nexus_page = self._nexus_repository.search(
            spec_id=spec_id,
            spec_version=spec_version,
            reference_key=reference_key,
            page=page,
            page_size=page_size,
        )
        return SpecificationSearchResponseSerializer(
            {
                'specifications': nexus_page.specifications,
                'page': page,
                'page_size': page_size,
                'total': nexus_page.total,
                'total_pages': (nexus_page.total + page_size - 1) // page_size,
            }
        ).data


class SpecificationEditOptionsService:
    """Build the backend-owned option lists for specification editing."""

    def __init__(self, nexus_repository: NexusSpecificationsRepository) -> None:
        self._nexus_repository = nexus_repository

    def get_edit_options(self) -> dict[str, list[dict[str, str | None]]]:
        return SpecificationEditOptionsResponseSerializer(
            {
                'spec_version_status': self._options_from_labels(
                    VERSION_STATUS_LABELS,
                ),
                'rule_type': self._options_from_labels(RULE_TYPE_LABELS),
                'spec_usage': self._nexus_repository.get_spec_usage_options(),
                'reference_system': (
                    self._nexus_repository.get_reference_system_options()
                ),
                'default_condition': (
                    self._nexus_repository.get_default_condition_options()
                ),
            }
        ).data

    @staticmethod
    def _options_from_labels(
        labels: dict[str, str],
    ) -> list[dict[str, str]]:
        return [
            {'value': value, 'label': label}
            for value, label in labels.items()
        ]


class SecurityDepartmentSearchService:
    """Coordinate searchable security department pagination through Nexus."""

    def __init__(self, nexus_repository: NexusSpecificationsRepository) -> None:
        self._nexus_repository = nexus_repository

    def search_security_departments(
        self,
        search: str,
        offset: int,
        limit: int,
    ) -> dict[str, Any]:
        nexus_page = self._nexus_repository.search_security_departments(
            search=search,
            offset=offset,
            limit=limit,
        )
        return SecurityDepartmentSearchResponseSerializer(
            {
                'items': nexus_page.departments,
                'total': nexus_page.total,
                'offset': offset,
                'limit': limit,
            }
        ).data


class SpecificationDetailsService:
    """Map one Nexus specification into the details endpoint contract."""

    def __init__(self, nexus_repository: NexusSpecificationsRepository) -> None:
        self._nexus_repository = nexus_repository

    def get_specification_details(
        self,
        spec_id: str,
        spec_version: str,
    ) -> dict[str, Any] | None:
        details = self._nexus_repository.get_details(spec_id, spec_version)
        if details is None:
            return None

        normalized_details = {
            **details,
            **{
                field: self._normalize_nexus_datetime(details[field])
                for field in DETAILS_DATE_FIELDS
            },
        }
        return SpecificationDetailsResponseSerializer(
            {
                'specification': {
                    **normalized_details,
                    'spec_version_status': self._value_label(
                        normalized_details['versionstatus'],
                        VERSION_STATUS_LABELS,
                    ),
                    'oos_generating': (
                        normalized_details['oosgeneratingflag'] == 'Y'
                    ),
                    'spec_usage': {
                        'value': normalized_details['specusetype'],
                        'label': normalized_details['spec_usage_label'],
                    },
                    'rule_type': self._value_label(
                        normalized_details['ruletypeflag'],
                        RULE_TYPE_LABELS,
                    ),
                    'create_by': {
                        'value': normalized_details['createby'],
                        'label': normalized_details['create_by_label'],
                    },
                    'mod_by': {
                        'value': normalized_details['modby'],
                        'label': normalized_details['mod_by_label'],
                    },
                    'restricted': normalized_details['restricted'] == 'Y',
                }
            }
        ).data

    @staticmethod
    def _normalize_nexus_datetime(value: datetime | None) -> datetime | None:
        return normalize_nexus_datetime(value)

    @staticmethod
    def _value_label(
        value: object,
        labels: dict[str, str],
    ) -> dict[str, str | None]:
        normalized_value = str(value) if value is not None else None
        return {
            'value': normalized_value,
            'label': labels.get(normalized_value) if normalized_value else None,
        }
