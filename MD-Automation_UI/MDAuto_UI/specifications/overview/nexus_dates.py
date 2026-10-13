"""Nexus date semantics shared by overview reads and edits."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo


NEXUS_SOURCE_TIME_ZONE = ZoneInfo('America/New_York')


class NonexistentNexusSpecificationDateError(Exception):
    """A raw Nexus local date falls within the spring-forward gap."""


def normalize_nexus_datetime(value: datetime | None) -> datetime | None:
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
