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

def get_process_stages_and_inspection_types(sampling_plan_id: str, sampling_plan_version_id: int) -> tuple[list[str], list[str]]:
    query = f"""
    SELECT UNIQUE 
        LABEL, U_INSPECTIONTYPE
    FROM
        S_PROCESSSTAGE
    WHERE 
        S_SAMPLINGPLANID = '{sampling_plan_id}'
        AND S_SAMPLINGPLANVERSIONID  = {sampling_plan_version_id}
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

def get_source_labels_and_levels(sampling_plan_id: str, sampling_plan_version_id: int) -> tuple[list[str], list[str]]:
    query = f"""
    SELECT UNIQUE
        LEVELID, SOURCELABEL 
    FROM 
        S_SPDETAIL 
    WHERE 
        S_SAMPLINGPLANID = '{sampling_plan_id}'
        AND S_SAMPLINGPLANVERSIONID  = {sampling_plan_version_id}
    """
    result = help.sql_query_utility(query)
    return list(result['SOURCELABEL'].unique()), list(result['LEVELID'].unique())