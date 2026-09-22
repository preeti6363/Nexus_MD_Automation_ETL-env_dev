"""Services owned by the Specifications overview section."""

from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from .nexus_repository import NexusSpecificationsRepository
from .serializers import (
    SpecificationDetailsResponseSerializer,
    SpecificationEditOptionsResponseSerializer,
    SpecificationSearchResponseSerializer,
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
NEXUS_SOURCE_TIME_ZONE = ZoneInfo('America/New_York')
DETAILS_DATE_FIELDS = (
    'versioneffectivedt',
    'versionapproveddt',
    'createdt',
    'moddt',
    'u_atsexpirationdate',
)


class NonexistentNexusSpecificationDateError(Exception):
    """A raw Nexus local date falls within the spring-forward gap."""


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
        if value is None:
            return None
        if value.tzinfo is not None and value.utcoffset() is not None:
            return value.astimezone(timezone.utc)

        local_value = value.replace(tzinfo=NEXUS_SOURCE_TIME_ZONE, fold=0)
        round_tripped_value = (
            local_value.astimezone(timezone.utc)
            .astimezone(NEXUS_SOURCE_TIME_ZONE)
            .replace(tzinfo=None)
        )
        if round_tripped_value != value:
            raise NonexistentNexusSpecificationDateError(
                'Nexus specification date is nonexistent in the source zone.'
            )
        return local_value.astimezone(timezone.utc)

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
