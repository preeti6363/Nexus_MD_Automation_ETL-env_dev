import time
from functools import wraps
import pandas as pd

from MDAutomation_ETL import helper_functions
help = helper_functions.helper_functions()

FALLBACK_SAMPLING_PLAN_VERSION = '1'


def _text_id_param(value: object) -> str | None:
    return str(value) if value is not None else None


def ttl_cache(ttl_seconds: int = 180, maxsize: int = 256):
    """LRU cache with a per-entry time-to-live (TTL). Thread-safe for reads."""
    def decorator(func):
        _cache: dict = {}
        _timestamps: dict = {}

        @wraps(func)
        def wrapper(*args):
            now = time.monotonic()
            if args in _cache and (now - _timestamps[args]) < ttl_seconds:
                return _cache[args]
            result = func(*args)
            if len(_cache) >= maxsize:
                oldest = min(_timestamps, key=_timestamps.__getitem__)
                del _cache[oldest]
                del _timestamps[oldest]
            _cache[args] = result
            _timestamps[args] = now
            return result

        wrapper.cache_clear = lambda: (_cache.clear(), _timestamps.clear())
        return wrapper
    return decorator


def get_user_departments(logon_name: str) -> list[str]:
    """Return the list of department IDs the user is assigned to in Nexus."""
    result = help.sql_query_utility(
        """
        SELECT d.DEPARTMENTID
        FROM DEPARTMENTSYSUSER d
        INNER JOIN SYSUSER s ON d.SYSUSERID = s.SYSUSERID
        WHERE s.LOGONNAME = :logon_name
        """,
        params={'logon_name': logon_name},
    )
    if result.empty:
        return []
    return result['DEPARTMENTID'].tolist()


def get_sysuserid_from_logonname(logon_name: str) -> str:
    """Return the Nexus SYSUSERID for a given LOGONNAME"""
    result = help.sql_query_utility(
        "SELECT s.SYSUSERID FROM SYSUSER s WHERE s.LOGONNAME = :logon_name",
        params={'logon_name': logon_name},
    )
    if result.empty:
        return ''
    return result['SYSUSERID'].iloc[0]



@ttl_cache()
def get_product_variants_from_product(product_id: str) -> list[str]:
    query = """
    SELECT 
        S_PRODVARIANTID 
    FROM 
        S_PRODVARIANT
    WHERE 
        PRODUCTID = :product_id
    """

    result = help.sql_query_utility(query, params={'product_id': _text_id_param(product_id)})
    return result['S_PRODVARIANTID'].tolist()

@ttl_cache()
def get_sampling_plan_from_product_variant(product_variant_id: str) -> tuple[str, str] | tuple[None, None]:
    query = """
    SELECT 
        SAMPLINGPLANID, SAMPLINGPLANVERSIONID 
    FROM 
        S_PRODVARIANT
    WHERE 
        S_PRODVARIANTID = :product_variant_id
    """
    result = help.sql_query_utility(
        query,
        params={'product_variant_id': _text_id_param(product_variant_id)},
    )

    if result.empty:
        return (None, None)
    sampling_plan_id = result.iloc[0]['SAMPLINGPLANID']
    sampling_plan_version_id = result.iloc[0]['SAMPLINGPLANVERSIONID']
    
    if pd.isna(sampling_plan_version_id) or sampling_plan_version_id == '':
        query = """
        SELECT
            S_SAMPLINGPLANVERSIONID
        FROM
            S_SAMPLINGPLAN ss
        WHERE
            S_SAMPLINGPLANID = :sampling_plan_id
            AND VERSIONSTATUS  = 'C'
        """
        version_result = help.sql_query_utility(
            query,
            params={'sampling_plan_id': _text_id_param(sampling_plan_id)},
        )
        if not version_result.empty:
            sampling_plan_version_id = version_result.iloc[0]['S_SAMPLINGPLANVERSIONID']
    if pd.isna(sampling_plan_version_id) or sampling_plan_version_id == '':
        version_result = help.sql_query_utility(
            """
            SELECT S_SAMPLINGPLANVERSIONID
            FROM S_SAMPLINGPLAN
            WHERE S_SAMPLINGPLANID = :sampling_plan_id
              AND S_SAMPLINGPLANVERSIONID = :sampling_plan_version_id
            """,
            params={
                'sampling_plan_id': _text_id_param(sampling_plan_id),
                'sampling_plan_version_id': FALLBACK_SAMPLING_PLAN_VERSION,
            },
        )
        if not version_result.empty:
            sampling_plan_version_id = version_result.iloc[0]['S_SAMPLINGPLANVERSIONID']
    return (sampling_plan_id, sampling_plan_version_id)


def get_sampling_plan_security_department(sampling_plan_id: str | None, sampling_plan_version_id: str | int | None) -> str:
    """Resolve the department from the exact sampling plan version used by a batch."""
    result = help.sql_query_utility(
        """
        SELECT SECURITYDEPARTMENT
        FROM S_SAMPLINGPLAN
        WHERE S_SAMPLINGPLANID = :sampling_plan_id
          AND S_SAMPLINGPLANVERSIONID = :sampling_plan_version_id
        """,
        params={
            'sampling_plan_id': _text_id_param(sampling_plan_id),
            'sampling_plan_version_id': _text_id_param(sampling_plan_version_id),
        },
    )
    department = result.iloc[0]['SECURITYDEPARTMENT'] if not result.empty else None
    if pd.isna(department) or not str(department).strip():
        raise ValueError(
            f"Cannot resolve security department for sampling plan "
            f"{sampling_plan_id!r}, version {sampling_plan_version_id!r}."
        )
    return str(department)


def get_batch_types() -> list[str]:
    query = f"""
    SELECT UNIQUE 
        BATCHTYPE
    FROM 
        S_BATCH
    """

    result = help.sql_query_utility(query)
    return result['BATCHTYPE'].tolist()

def get_process_stages_and_inspection_types(sampling_plan: str, sampling_plan_id: int) -> tuple[list[str], list[str]]:
    query = f"""
    SELECT UNIQUE 
        LABEL, U_INSPECTIONTYPE
    FROM
        S_PROCESSSTAGE
    WHERE 
        S_SAMPLINGPLANID = '{sampling_plan}'
        AND S_SAMPLINGPLANVERSIONID  = {sampling_plan_id}
    """
    result = help.sql_query_utility(query)
    return list(result['LABEL'].unique()), list(result['U_INSPECTIONTYPE'].unique())

@ttl_cache()
def get_product_description(product_id: str) -> None | str:
    query = f"""
    SELECT 
        PRODUCTDESC
    FROM 
        S_PRODUCT 
    WHERE 
        S_PRODUCTID = '{product_id}'
    ORDER BY 
        S_PRODUCTVERSIONID 
    DESC 
    """
    result = help.sql_query_utility(query)
    if not result.empty:
        return result.iloc[0]['PRODUCTDESC']
    return None

def get_source_labels_and_levels(sampling_plan: str, sampling_plan_id: int) -> tuple[list[str], list[str]]:
    query = f"""
    SELECT UNIQUE
        LEVELID, SOURCELABEL 
    FROM 
        S_SPDETAIL 
    WHERE 
        S_SAMPLINGPLANID = '{sampling_plan}'
        AND S_SAMPLINGPLANVERSIONID  = {sampling_plan_id}
    """
    result = help.sql_query_utility(query)
    return list(result['SOURCELABEL'].unique()), list(result['LEVELID'].unique())

def get_batch_stages(batch_id: str) -> dict[str, str]:
    query = f"""
    SELECT
        S_BATCHSTAGEID, LABEL
    FROM 
        S_BATCHSTAGE
    WHERE 
        BATCHID  = '{batch_id}'
    """
    result = help.sql_query_utility(query)
    if result.empty:
        return {}
    
    # Convert DataFrame to dictionary: stage_id -> label
    return dict(zip(result['S_BATCHSTAGEID'], result['LABEL']))

def get_process_stages(sampling_plan: str, sampling_plan_id: int, labels: list[str]) -> dict[str, int]:
    query = f"""
    SELECT
        LABEL, S_PROCESSSTAGEID
    FROM
        S_PROCESSSTAGE
    WHERE
        S_SAMPLINGPLANID = '{sampling_plan}'
        AND S_SAMPLINGPLANVERSIONID = {sampling_plan_id}
        AND LABEL IN ({"'" + "', '".join(labels) + "'"})
    """
    result = help.sql_query_utility(query)
    if result.empty:
        return {}
    
    return dict(zip(result['LABEL'], result['S_PROCESSSTAGEID']))

@ttl_cache()
def get_product_variant_state(product_variant: str) -> str | None:
    query = f"""
    SELECT
        CURRENTSTATEID
    FROM
        S_PRODVARIANT
    WHERE
        S_PRODVARIANTID = '{product_variant}'
    """
    result = help.sql_query_utility(query)
    if not result.empty:
        return result.iloc[0]['CURRENTSTATEID']
    return None

def get_workitem_keys_for_sample(
    sampling_plan: str,
    sampling_plan_version: int,
    process_stage_label: str,
    level: str,
    template: str,
    source_label: str,
) -> list[tuple[str, str]]:
    result = help.sql_query_utility(f"""
    SELECT si.ITEMKEYID1, si.ITEMKEYID2
    FROM S_SPITEM si
    INNER JOIN S_SPDETAILITEM sdi
        ON si.S_SAMPLINGPLANID = sdi.S_SAMPLINGPLANID
        AND si.S_SAMPLINGPLANVERSIONID = sdi.S_SAMPLINGPLANVERSIONID
        AND si.S_SAMPLINGPLANITEMNO = sdi.S_SAMPLINGPLANITEMNO
    INNER JOIN S_SPDETAIL sd
        ON sdi.S_SAMPLINGPLANID = sd.S_SAMPLINGPLANID
        AND sdi.S_SAMPLINGPLANVERSIONID = sd.S_SAMPLINGPLANVERSIONID
        AND sdi.S_SAMPLINGPLANDETAILNO = sd.S_SAMPLINGPLANDETAILNO
    INNER JOIN S_PROCESSSTAGE ps
        ON sd.PROCESSSTAGEID = ps.S_PROCESSSTAGEID
        AND sd.S_SAMPLINGPLANID = ps.S_SAMPLINGPLANID
        AND sd.S_SAMPLINGPLANVERSIONID = ps.S_SAMPLINGPLANVERSIONID
    WHERE si.S_SAMPLINGPLANID = '{sampling_plan}'
    AND si.S_SAMPLINGPLANVERSIONID = '{sampling_plan_version}'
    AND si.ITEMSDCID = 'WorkItem'
    AND sd.LEVELID = '{level}'
    AND sd.TEMPLATEKEYID1 = '{template}'
    AND sd.SOURCELABEL = '{source_label}'
    AND ps.LABEL = '{process_stage_label}'
    """)
    if result.empty:
        return []
    return list(zip(result['ITEMKEYID1'], result['ITEMKEYID2']))

def get_level_samples(sampling_plan: str, sampling_plan_id: int, level_id: str):
    query = f"""
    SELECT
        sp.SOURCELABEL, 
        sp.TEMPLATEKEYID1, 
        sp.LEVELID, 
        sp.PROCESSSTAGEID,
        sp.COUNTRULE,
        ps.LABEL
    FROM 
        S_SPDETAIL sp
    INNER JOIN 
        S_PROCESSSTAGE ps ON sp.PROCESSSTAGEID = ps.S_PROCESSSTAGEID 
        AND sp.S_SAMPLINGPLANID = ps.S_SAMPLINGPLANID 
        AND sp.S_SAMPLINGPLANVERSIONID = ps.S_SAMPLINGPLANVERSIONID
    WHERE 
        sp.S_SAMPLINGPLANID = '{sampling_plan}'
        AND sp.S_SAMPLINGPLANVERSIONID = {sampling_plan_id}
        AND sp.LEVELID = '{level_id}'
        AND sp.COUNTRULE != '0'
    """
    result = help.sql_query_utility(query)
    
    if result.empty:
        return []
    
    return [
        {
            'source_label': row['SOURCELABEL'],
            'template': row['TEMPLATEKEYID1'],
            'level': row['LEVELID'],
            'process_stage': row['LABEL'], 
            'quantity': int(row['COUNTRULE']) if str(row['COUNTRULE']).isdigit() else 1,
        }
        for _, row in result.iterrows()
    ]

@ttl_cache()
def get_qcmethods_for_sampling_plan(sampling_plan: str, sampling_plan_version: int) -> dict[str, tuple[str, str]]:
    result = help.sql_query_utility(f"""
    SELECT si.ITEMKEYID1 AS WORKITEMID, qw.S_QCMETHODID, qw.S_QCMETHODVERSIONID
    FROM S_SPITEM si
    INNER JOIN S_QCMETHOD_WORKITEM qw ON si.ITEMKEYID1 = qw.WORKITEMID
    WHERE si.S_SAMPLINGPLANID = '{sampling_plan}'
    AND si.S_SAMPLINGPLANVERSIONID = '{sampling_plan_version}'
    AND si.ITEMSDCID = 'WorkItem'
    """)
    if result.empty:
        return {}
    return {
        row['WORKITEMID']: (row['S_QCMETHODID'], row['S_QCMETHODVERSIONID'])
        for _, row in result.iterrows()
    }


def get_worksheet_ids_for_qc_batches(qc_batch_ids: list[str]) -> dict[str, str]:
    """Resolve worksheet IDs by QC batch IDs using a single WORKSHEETSDI query."""
    unique_ids = [qid for qid in dict.fromkeys(qc_batch_ids) if qid]
    if not unique_ids:
        return {}

    in_clause = ', '.join(f"'{str(qid).replace(chr(39), chr(39)*2)}'" for qid in unique_ids)
    result = help.sql_query_utility(
        f"""
        SELECT WORKSHEETID, KEYID1
        FROM WORKSHEETSDI
        WHERE KEYID1 IN ({in_clause})
        """
    )
    if result.empty:
        return {}

    worksheet_ids: dict[str, str] = {}
    for _, row in result.iterrows():
        row_qc_batch_id = row['KEYID1']
        worksheet_id = row['WORKSHEETID']
        if worksheet_id:
            worksheet_ids.setdefault(row_qc_batch_id, worksheet_id)

    return worksheet_ids


def get_latest_sampling_plan_record(sampling_plan_id: str) -> dict | None:
    """
    Fetch the latest sampling plan record with acceptable version status (P or C).
    Returns dict with SAMPLINGPLANID, SAMPLINGPLANVERSIONID, SP_VERSIONSTATUS or None if not found.
    """
    if not sampling_plan_id:
        return None

    sql = """
        SELECT SAMPLINGPLANID, SAMPLINGPLANVERSIONID, SP_VERSIONSTATUS
        FROM (
            SELECT
                ROW_NUMBER() OVER (
                    PARTITION BY S_SAMPLINGPLANID
                    ORDER BY TO_NUMBER(S_SAMPLINGPLANVERSIONID) DESC
                ) AS ROW_NUM,
                S_SAMPLINGPLANID AS SAMPLINGPLANID,
                S_SAMPLINGPLANVERSIONID AS SAMPLINGPLANVERSIONID,
                VERSIONSTATUS AS SP_VERSIONSTATUS
            FROM S_SAMPLINGPLAN
            WHERE S_SAMPLINGPLANID = :sampling_plan_id
              AND VERSIONSTATUS IN ('P', 'C')
        )
        WHERE ROW_NUM = 1
    """
    sampling_plan_frame = help.sql_query_utility(
        sql,
        params={'sampling_plan_id': _text_id_param(sampling_plan_id)},
    )
    if sampling_plan_frame.empty:
        return None
    return sampling_plan_frame.iloc[0].to_dict()


def get_latest_spec_records(spec_ids: list[str]) -> dict[str, dict]:
    """
    Fetch the latest spec records for given spec IDs with acceptable version status (P or C).
    Returns dict mapping SPECID -> {spec_version_id, spec_status}.
    """
    if not spec_ids:
        return {}

    spec_id_sql = help.generate_unique_sql_string(pd.Series(spec_ids), sep=',', are_strings=True)
    sql = f"""
        SELECT SPECID, SPECVERSIONID, SPEC_VERSIONSTATUS
        FROM (
            SELECT
                ROW_NUMBER() OVER (
                    PARTITION BY SPECID
                    ORDER BY TO_NUMBER(SPECVERSIONID) DESC
                ) AS ROW_NUM,
                SPECID,
                SPECVERSIONID,
                VERSIONSTATUS AS SPEC_VERSIONSTATUS
            FROM SPEC
            WHERE SPECID IN ({spec_id_sql})
              AND VERSIONSTATUS IN ('P', 'C')
        )
        WHERE ROW_NUM = 1
    """
    spec_frame = help.sql_query_utility(sql)
    if spec_frame.empty:
        return {}

    records = {}
    for _, row in spec_frame.iterrows():
        records[row['SPECID']] = {
            'spec_version_id': row['SPECVERSIONID'],
            'spec_status': row['SPEC_VERSIONSTATUS'],
        }
    return records


def get_pinned_spec_records(linked_specs: dict[str, set[str]]) -> dict[tuple[str, str], dict]:
    """Fetch exact pinned spec versions without filtering by version status."""
    pinned_links = [
        (str(spec_id), str(version_id).strip())
        for spec_id, version_ids in linked_specs.items()
        for version_id in sorted(version_ids)
        if str(version_id).strip().isdigit()
    ]
    if not pinned_links:
        return {}

    conditions = []
    params = {}
    for index, (spec_id, version_id) in enumerate(pinned_links):
        spec_param = f'spec_id_{index}'
        version_param = f'spec_version_id_{index}'
        conditions.append(f'(SPECID = :{spec_param} AND SPECVERSIONID = :{version_param})')
        params[spec_param] = _text_id_param(spec_id)
        params[version_param] = _text_id_param(version_id)

    sql = f"""
        SELECT SPECID, SPECVERSIONID, SPEC_VERSIONSTATUS
        FROM SPEC
        WHERE {' OR '.join(conditions)}
    """
    spec_frame = help.sql_query_utility(sql, params=params)
    if spec_frame.empty:
        return {}

    return {
        (str(row['SPECID']).strip(), str(row['SPECVERSIONID']).strip()): {
            'spec_version_id': str(row['SPECVERSIONID']).strip(),
            'spec_status': row['SPEC_VERSIONSTATUS'],
        }
        for _, row in spec_frame.iterrows()
    }


def get_sampling_plan_linked_specs(sampling_plan_id: str, sampling_plan_version_id: str) -> dict[str, set]:
    """
    Fetch specs linked to a sampling plan via S_SPITEM (with ITEMSDCID='SpecSDC').
    Returns dict mapping SPECID -> set of linked version IDs.
    """
    if not sampling_plan_id or not sampling_plan_version_id:
        return {}

    sql = """
        SELECT ITEMKEYID1 AS SPECID, ITEMKEYID2 AS SPECVERSIONID
        FROM S_SPITEM
        WHERE S_SAMPLINGPLANID = :sampling_plan_id
          AND S_SAMPLINGPLANVERSIONID = :sampling_plan_version_id
          AND ITEMSDCID = 'SpecSDC'
    """
    linked_spec_frame = help.sql_query_utility(
        sql,
        params={
            'sampling_plan_id': _text_id_param(sampling_plan_id),
            'sampling_plan_version_id': _text_id_param(sampling_plan_version_id),
        },
    )
    if linked_spec_frame.empty:
        return {}

    linked_specs = {}
    for _, row in linked_spec_frame.iterrows():
        spec_id = row['SPECID']
        if not spec_id:
            continue
        linked_specs.setdefault(spec_id, set()).add(str(row['SPECVERSIONID']).strip())
    return linked_specs
