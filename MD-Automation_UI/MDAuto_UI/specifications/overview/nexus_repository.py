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

SEARCH_SECURITY_DEPARTMENTS_SQL = """
    WITH filtered_departments AS (
        SELECT
            departmentid,
            departmentdesc
        FROM department
        WHERE activeflag = 'Y'
            AND (
                :search IS NULL
                OR UPPER(departmentid) LIKE '%' || UPPER(:search) || '%' ESCAPE '\\'
                OR UPPER(departmentdesc) LIKE '%' || UPPER(:search) || '%' ESCAPE '\\'
            )
    ),
    numbered_departments AS (
        SELECT
            departmentid,
            departmentdesc,
            COUNT(*) OVER () AS total,
            ROW_NUMBER() OVER (ORDER BY departmentid ASC) AS row_number
        FROM filtered_departments
    ),
    paged_departments AS (
        SELECT
            departmentid,
            departmentdesc,
            total,
            row_number
        FROM numbered_departments
        WHERE row_number BETWEEN :first_row AND :last_row
    )
    SELECT
        departmentid,
        departmentdesc,
        total,
        row_number
    FROM paged_departments
    UNION ALL
    SELECT
        NULL AS departmentid,
        NULL AS departmentdesc,
        filtered_total.total,
        NULL AS row_number
    FROM (SELECT COUNT(*) AS total FROM filtered_departments) filtered_total
    WHERE NOT EXISTS (SELECT 1 FROM paged_departments)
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
        COALESCE(spec_use.refdisplayvalue, spec_use.refvalueid) AS spec_usage_label,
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
        security_department.departmentdesc AS security_department_description,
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
    LEFT JOIN department security_department
        ON security_department.departmentid = spec.securitydepartment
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

GET_DEFAULT_CONDITION_OPTIONS_SQL = """
    SELECT
        refvalueid,
        refdisplayvalue
    FROM refvalue
    WHERE reftypeid = 'Spec Condition'
        AND (activeflag IS NULL OR activeflag <> 'N')
    ORDER BY usersequence ASC NULLS LAST, refvalueid ASC
"""

IS_ACTIVE_SECURITY_DEPARTMENT_SQL = """
    SELECT 1
    FROM department
    WHERE departmentid = :security_department
        AND activeflag = 'Y'
"""


class NexusSpecificationsRepositoryError(Exception):
    """Raised when the Nexus Oracle database cannot be queried."""


@dataclass(frozen=True)
class NexusSpecificationsPage:
    """A page of specification records and the total matching record count."""

    specifications: list[dict[str, str | None]]
    total: int


@dataclass(frozen=True)
class NexusSecurityDepartmentsPage:
    """A page of active Nexus security departments and the matching count."""

    departments: list[dict[str, str | None]]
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

    def search_security_departments(
        self,
        search: str,
        offset: int,
        limit: int,
    ) -> NexusSecurityDepartmentsPage:
        try:
            with self._engine.connect() as connection:
                rows: Sequence[dict[str, object]] = connection.execute(
                    text(SEARCH_SECURITY_DEPARTMENTS_SQL),
                    {
                        'search': self._escape_like(search) or None,
                        'first_row': offset + 1,
                        'last_row': offset + limit,
                    },
                ).mappings().all()
        except SQLAlchemyError as error:
            logger.error(
                'Nexus security department search failed: error_type=%s',
                type(error).__name__,
                exc_info=True,
            )
            raise NexusSpecificationsRepositoryError(
                'Nexus security department search failed.'
            ) from error

        departments = [
            {
                'departmentid': str(row['departmentid']),
                'departmentdesc': self._as_optional_string(
                    row['departmentdesc']
                ),
            }
            for row in rows
            if row['departmentid'] is not None
        ]
        total = int(rows[0]['total']) if rows else 0
        return NexusSecurityDepartmentsPage(departments=departments, total=total)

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

    def get_default_condition_options(self) -> list[dict[str, str | None]]:
        """Return selectable active Nexus Default Condition values."""
        return self._get_active_reference_value_options(
            GET_DEFAULT_CONDITION_OPTIONS_SQL,
            'Spec Condition',
        )

    def is_active_security_department(self, security_department: str) -> bool:
        try:
            with self._engine.connect() as connection:
                row = connection.execute(
                    text(IS_ACTIVE_SECURITY_DEPARTMENT_SQL),
                    {'security_department': security_department},
                ).first()
        except SQLAlchemyError as error:
            logger.error(
                'Nexus active security department query failed: error_type=%s',
                type(error).__name__,
            )
            raise NexusSpecificationsRepositoryError(
                'Nexus active security department query failed.'
            ) from error
        return row is not None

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

        options = []
        for row in rows:
            value = self._as_optional_string(row['refvalueid'])
            display_value = self._as_optional_string(row['refdisplayvalue'])
            options.append(
                {
                    'value': value,
                    'label': display_value if display_value is not None else value,
                }
            )
        return options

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
            service_name=mdma_config.labvantage_database_service_name,
            redact_errors=True,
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
