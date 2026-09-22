"""Oracle queries owned by the Specifications overview section."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
import logging

from azure.core.exceptions import AzureError
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from mda_workflows.services.config import MdmaConfig
from mda_workflows.utils.db_utils import get_engine


logger = logging.getLogger(__name__)

SEARCH_SPECIFICATIONS_SQL = """
    WITH filtered_specs AS (
        SELECT
            specid,
            specversionid,
            specdesc,
            u_referencekey,
            securitydepartment,
            versionstatus
        FROM spec
        WHERE (templateflag IS NULL OR templateflag <> 'Y')
            AND (
                :spec_id IS NULL
                OR UPPER(specid) LIKE '%' || UPPER(:spec_id) || '%' ESCAPE '\\'
            )
            AND (
                :spec_version IS NULL
                OR specversionid = :spec_version
            )
            AND (
                :reference_key IS NULL
                OR UPPER(u_referencekey) LIKE '%' || UPPER(:reference_key) || '%' ESCAPE '\\'
            )
    ),
    numbered_specs AS (
        SELECT
            specid,
            specversionid,
            specdesc,
            u_referencekey,
            securitydepartment,
            versionstatus,
            COUNT(*) OVER () AS total,
            ROW_NUMBER() OVER (
                ORDER BY specid ASC, specversionid ASC
            ) AS row_number
        FROM filtered_specs
    ),
    paged_specs AS (
        SELECT
            specid,
            specversionid,
            specdesc,
            u_referencekey,
            securitydepartment,
            versionstatus,
            total,
            row_number
        FROM numbered_specs
        WHERE row_number BETWEEN :first_row AND :last_row
    )
    SELECT
        specid,
        specversionid,
        specdesc,
        u_referencekey,
        securitydepartment,
        versionstatus,
        total,
        row_number
    FROM paged_specs
    UNION ALL
    SELECT
        NULL AS specid,
        NULL AS specversionid,
        NULL AS specdesc,
        NULL AS u_referencekey,
        NULL AS securitydepartment,
        NULL AS versionstatus,
        filtered_total.total,
        NULL AS row_number
    FROM (SELECT COUNT(*) AS total FROM filtered_specs) filtered_total
    WHERE NOT EXISTS (SELECT 1 FROM paged_specs)
    ORDER BY row_number NULLS LAST
"""

GET_SPECIFICATION_DETAILS_SQL = """
    SELECT
        spec.specid,
        spec.specversionid,
        spec.specdesc,
        spec.versionstatus,
        spec.oosgeneratingflag,
        spec.u_specpurpose,
        spec.specusetype,
        spec_use.refdisplayvalue AS spec_usage_label,
        spec.ruletypeflag,
        spec.defaultcondition,
        spec.versioneffectivedt,
        spec.versionapproveddt,
        spec.createdt,
        spec.createby,
        COALESCE(created_by.sysuserdesc, created_by.logonname, spec.createby)
            AS create_by_label,
        spec.moddt,
        spec.modby,
        COALESCE(mod_by.sysuserdesc, mod_by.logonname, spec.modby) AS mod_by_label,
        spec.securitydepartment,
        spec.u_referencesystem,
        spec.u_referencekey,
        spec.u_manufacturingstatus,
        spec.u_enoviapartpathkey,
        CASE
            WHEN EXISTS (
                SELECT 1
                FROM u_specmarket
                WHERE specid = spec.specid
                    AND specversionid = spec.specversionid
                UNION ALL
                SELECT 1
                FROM u_specsite
                WHERE specid = spec.specid
                    AND specversionid = spec.specversionid
                UNION ALL
                SELECT 1
                FROM u_specorganization
                WHERE specid = spec.specid
                    AND specversionid = spec.specversionid
            ) THEN 'Y'
            ELSE 'N'
        END AS restricted,
        spec.u_atsnumber,
        spec.u_atsexpirationdate
    FROM spec
    LEFT JOIN refvalue spec_use
        ON spec_use.reftypeid = 'SpecUse'
        AND spec_use.refvalueid = spec.specusetype
    LEFT JOIN sysuser created_by
        ON created_by.sysuserid = spec.createby
    LEFT JOIN sysuser mod_by
        ON mod_by.sysuserid = spec.modby
    WHERE spec.specid = :spec_id
        AND spec.specversionid = :spec_version
        AND (spec.templateflag IS NULL OR spec.templateflag <> 'Y')
"""

GET_SPEC_USAGE_OPTIONS_SQL = """
    SELECT
        refvalueid,
        refdisplayvalue
    FROM refvalue
    WHERE reftypeid = 'SpecUse'
        AND (activeflag IS NULL OR activeflag <> 'N')
    ORDER BY usersequence ASC NULLS LAST, refvalueid ASC
"""

GET_REFERENCE_SYSTEM_OPTIONS_SQL = """
    SELECT
        refvalueid,
        refdisplayvalue
    FROM refvalue
    WHERE reftypeid = 'ExternalReferenceSys'
        AND (activeflag IS NULL OR activeflag <> 'N')
    ORDER BY usersequence ASC NULLS LAST, refvalueid ASC
"""


class NexusSpecificationsRepositoryError(Exception):
    """Raised when the Nexus Oracle database cannot be queried."""


@dataclass(frozen=True)
class NexusSpecificationsPage:
    """A page of specification records and the total matching record count."""

    specifications: list[dict[str, str | None]]
    total: int


class NexusSpecificationsRepository:
    """Read paginated specification search results from Nexus Oracle."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def search(
        self,
        spec_id: str,
        spec_version: str,
        reference_key: str,
        page: int,
        page_size: int,
    ) -> NexusSpecificationsPage:
        try:
            with self._engine.connect() as connection:
                rows: Sequence[dict[str, object]] = connection.execute(
                    text(SEARCH_SPECIFICATIONS_SQL),
                    {
                        'spec_id': self._escape_like(spec_id) or None,
                        'spec_version': spec_version or None,
                        'reference_key': self._escape_like(reference_key) or None,
                        'first_row': (page - 1) * page_size + 1,
                        'last_row': page * page_size,
                    },
                ).mappings().all()
        except SQLAlchemyError as error:
            logger.error(
                'Nexus specification database search failed: error_type=%s',
                type(error).__name__,
                exc_info=True,
            )
            raise NexusSpecificationsRepositoryError(
                'Nexus specification database search failed.'
            ) from error

        specifications = [
            {
                'specid': str(row['specid']),
                'specversionid': str(row['specversionid']),
                'specdesc': self._as_optional_string(row['specdesc']),
                'u_referencekey': (
                    self._as_optional_string(row['u_referencekey'])
                ),
                'securitydepartment': self._as_optional_string(
                    row['securitydepartment']
                ),
                'versionstatus': self._as_optional_string(row['versionstatus']),
            }
            for row in rows
            if row['specid'] is not None
        ]
        total = int(rows[0]['total']) if rows else 0
        return NexusSpecificationsPage(specifications=specifications, total=total)

    def get_spec_usage_options(self) -> list[dict[str, str | None]]:
        """Return selectable active Nexus Spec Use reference values."""
        return self._get_active_reference_value_options(
            GET_SPEC_USAGE_OPTIONS_SQL,
            'SpecUse',
        )

    def get_reference_system_options(self) -> list[dict[str, str | None]]:
        """Return selectable active Nexus Reference System values."""
        return self._get_active_reference_value_options(
            GET_REFERENCE_SYSTEM_OPTIONS_SQL,
            'ExternalReferenceSys',
        )

    def _get_active_reference_value_options(
        self,
        options_sql: str,
        reference_type_id: str,
    ) -> list[dict[str, str | None]]:
        try:
            with self._engine.connect() as connection:
                rows: Sequence[dict[str, object]] = connection.execute(
                    text(options_sql),
                ).mappings().all()
        except SQLAlchemyError as error:
            logger.error(
                'Nexus specification %s options query failed: error_type=%s',
                reference_type_id,
                type(error).__name__,
                exc_info=True,
            )
            raise NexusSpecificationsRepositoryError(
                'Nexus specification edit options query failed.'
            ) from error

        return [
            {
                'value': self._as_optional_string(row['refvalueid']),
                'label': self._as_optional_string(row['refdisplayvalue']),
            }
            for row in rows
        ]

    def get_details(
        self,
        spec_id: str,
        spec_version: str,
    ) -> dict[str, object] | None:
        try:
            with self._engine.connect() as connection:
                row = connection.execute(
                    text(GET_SPECIFICATION_DETAILS_SQL),
                    {
                        'spec_id': spec_id,
                        'spec_version': spec_version,
                    },
                ).mappings().one_or_none()
        except SQLAlchemyError as error:
            logger.error(
                'Nexus specification details query failed: error_type=%s',
                type(error).__name__,
                exc_info=True,
            )
            raise NexusSpecificationsRepositoryError(
                'Nexus specification details query failed.'
            ) from error

        if row is None:
            return None
        return dict(row)

    @staticmethod
    def _escape_like(value: str) -> str:
        return value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')

    @staticmethod
    def _as_optional_string(value: object) -> str | None:
        return str(value) if value is not None else None


@lru_cache(maxsize=1)
def create_nexus_specifications_repository() -> NexusSpecificationsRepository:
    """Create the process-wide pooled Oracle repository for the active environment."""
    try:
        mdma_config = MdmaConfig.get_instance(download_cert=False)
        engine = get_engine(
            username=mdma_config.labvantage_database_username,
            password=mdma_config.labvantage_database_password,
            server=mdma_config.labvantage_database_server,
            port=mdma_config.labvantage_database_port,
            sid=mdma_config.labvantage_database_sid,
        )
    except (
        AttributeError,
        AzureError,
        KeyError,
        OSError,
        SQLAlchemyError,
        TypeError,
        ValueError,
    ) as error:
        logger.error(
            'Nexus specification database configuration is unavailable: error_type=%s',
            type(error).__name__,
            exc_info=True,
        )
        raise NexusSpecificationsRepositoryError(
            'Nexus specification database configuration is unavailable.'
        ) from error
    return NexusSpecificationsRepository(engine)
