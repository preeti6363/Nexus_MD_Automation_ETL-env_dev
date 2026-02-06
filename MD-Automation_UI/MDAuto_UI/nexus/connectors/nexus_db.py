from MDAutomation_ETL import helper_functions
help = helper_functions.helper_functions() 

def get_product_variants_from_product(product_id: str) -> list[str]:
    query = f"""
    SELECT 
        S_PRODVARIANTID 
    FROM 
        S_PRODVARIANT
    WHERE 
        PRODUCTID = '{product_id}'
    """

    result = help.sql_query_utility(query)
    return result['S_PRODVARIANTID'].tolist()

def get_sampling_plan_from_product_variant(product_variant_id: str) -> tuple[str, str] | tuple[None, None]:
    query = f"""
    SELECT 
        SAMPLINGPLANID, SAMPLINGPLANVERSIONID 
    FROM 
        S_PRODVARIANT
    WHERE 
        S_PRODVARIANTID = '{product_variant_id}'
    """
    result = help.sql_query_utility(query)
    if not result.empty:
        # If samplingplanversiondid is null, return 1 as default version
        return (result.iloc[0]['SAMPLINGPLANID'], result.iloc[0]['SAMPLINGPLANVERSIONID'] or 1)
    return (None, None)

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
        AND sp.COUNTRULE > 0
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
            'quantity': row['COUNTRULE'],
        }
        for _, row in result.iterrows()
    ]