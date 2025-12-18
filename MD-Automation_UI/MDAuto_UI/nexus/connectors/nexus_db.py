from MDAutomation_ETL import helper_functions
help = helper_functions.helper_functions() 

# TODO: Write db handlers for batches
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

def get_process_stages_from_sampling_plan(sampling_plan_id: str, sampling_plan_version_id: str) -> list[str]:
    query = f"""
    SELECT 
        LABEL
    FROM
        S_PROCESSSTAGE
    WHERE 
        S_SAMPLINGPLANID =  '{sampling_plan_id}' AND 
        S_SAMPLINGPLANVERSIONID = {sampling_plan_version_id}
    """
    result = help.sql_query_utility(query)
    return result['LABEL'].tolist()

def get_source_labels_from_sampling_plan(sampling_plan_id: str, sampling_plan_version_id: str) -> list[str]:
    query = f"""
    SELECT 
        SOURCELABEL
    FROM 
        S_SPDETAIL 
    WHERE 
        S_SAMPLINGPLANID =  '{sampling_plan_id}' AND 
        S_SAMPLINGPLANVERSIONID = {sampling_plan_version_id}
    """
    result = help.sql_query_utility(query)
    return result['SOURCELABEL'].tolist()