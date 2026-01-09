from MDAutomation_ETL import helper_functions
help = helper_functions.helper_functions() 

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

def get_process_stages() -> list[str]:
    query = f"""
    SELECT UNIQUE
        LABEL
    FROM
        S_PROCESSSTAGE 
    """
    result = help.sql_query_utility(query)
    return result['LABEL'].tolist()

def get_source_labels() -> list[str]:
    query = f"""
    SELECT UNIQUE
        SOURCELABEL
    FROM 
        S_SPDETAIL 
    """
    result = help.sql_query_utility(query)
    return result['SOURCELABEL'].tolist()