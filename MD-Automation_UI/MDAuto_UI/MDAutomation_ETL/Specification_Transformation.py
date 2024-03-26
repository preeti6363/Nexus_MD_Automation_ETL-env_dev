import pandas as pd
import numpy as np


class Specification_Transformation:
    def __init__(self, help, site_info, key):
        self.help = help
        self.site_info = site_info
        self.key = key
    def spec_transform(self, new_arr, tm_frame, help, site_info, key):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: creates specification data from enovia data and links to paraeter lists
        # INPUTS:  
        #     new_arr - raw enovia dataframe
        #     tm_frame - intermediate test method dataframe
        # OUTPUTS:   
        #     spec_frame - intermediate specification dataframe
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Vinith T        Feb-2020    Created    UKN  
        #---------------------------------------------------------------------------        

        #filter unwanted tm rows from spec
        tm_frame = self.spec_filter(tm_frame)

        #specification table
        spec_frame = pd.DataFrame(columns=['SpecID', 'SpecDescription', 'RefKey', 'ParameterListID', 'Match', 'VariantID', 'ParameterID', 'ParameterType', 'LimitLabel', 'InSpecRefTypeValue', 'LowOperatorAlert', 'LowRoutineAlert', 'LowOperatorPass', 'LowSpecLimitPass', 'UpOperatorPass', 'UpSpecLimitPass', 'UpOperatorAlert', 'UpRoutineAlert', 'TargetValue', 'SpecType', 'Parent_ReleaseCriteria', 'ProcedureNumber', 'ENOV_DATATYPES', 'JoinKey','removeIfDuplicate'])
    
        #Specification Table
        spec_frame['isVendorMethod'] = new_arr['isVendorMethod']
        spec_frame['Parent_ReportType'] = new_arr['REPORT_TYPE']
        spec_frame['LowSpecLimitPass'] = new_arr['LOWER_SPECIFICATION_LIMIT']
        spec_frame['UpSpecLimitPass'] = new_arr['UPPER_SPECIFICATION_LIMIT']
        spec_frame['TargetValue'] = new_arr['S_TARGET']
        spec_frame['LowTargetValue'] = new_arr['LOWER_TARGET']
        spec_frame['UpTargetValue'] = new_arr['UPPER_TARGET']
        spec_frame['LowRoutineAlert'] = new_arr['LOWER_RRL']
        spec_frame['UpRoutineAlert'] = new_arr['UPPER_RRL']
        spec_frame['Parent_ReleaseCriteria'] = new_arr['RELEASE_CRITERIA']
        spec_frame['JoinKey'] = new_arr['S_GCAS']
        spec_frame['JoinIndex'] = new_arr['index1']
        spec_frame['Units'] = new_arr['UNIT_OF_MEASURE'] 
        # Convert Decimal place from 0.001 Enovia format to 3 (Automation tool format)
        spec_frame['DecimalPlace'] = new_arr.apply(lambda x: '' if x['REPORT_TO_NEAREST'] == '' else 0 
                                                    if x['REPORT_TO_NEAREST'] == '1.0' else 0 if x['REPORT_TO_NEAREST'] == '1' 
                                                    else str(x['REPORT_TO_NEAREST'])[::-1].find('.'), axis = 1)
        spec_frame['UpRoutineAlert'] = new_arr['UPPER_TARGET']
        spec_frame['LowRoutineAlert'] = new_arr['LOWER_TARGET']
        # Assign version front padded with zeros
        version = new_arr['BAP_VERSION'].astype(str)#.replace('\.0', '', regex=True)
        version = version.str.zfill(3)
        spec_frame['RefKey'] = new_arr['S_GCAS'].astype(str) +'.' + version

        #operator assignment
        spec_frame['UpOperatorAlert'] = ['>=' if x != '' else '' for x in spec_frame['UpRoutineAlert']]
        spec_frame['LowOperatorAlert'] = ['<=' if x != '' else '' for x in spec_frame['LowRoutineAlert']]
        spec_frame['LowOperatorPass'] = ['>=' if x != '' else '' for x in spec_frame['LowSpecLimitPass']]
        spec_frame['UpOperatorPass'] = ['<=' if x != '' else '' for x in spec_frame['UpSpecLimitPass']]

        # Assign the spec ID using logic stored in spec_id_mods function
        spec_frame['SpecID'] = new_arr.apply(lambda x: help.spec_id_mods(x['S_APPLICATION'], x['S_TEST_GROUP'], x['S_GCAS'], x['FP_SITECODE']), axis = 1)

        print("print spec 1" ,spec_frame['SpecID'] )
        spec_frame['SpecDescription'] =  new_arr.apply(lambda x: help.spec_id_mods(x['S_APPLICATION'], x['S_TEST_GROUP'], x['S_GCAS'], x['FP_SITECODE']), axis = 1)
        spec_frame['SpecDescription'] = spec_frame['SpecDescription'].str.replace('_',' ', regex=True)

        spec_frame['SiteCode'] = new_arr['FP_SITECODE']
        spec_frame['ENOV_DATATYPES'] = new_arr.apply(lambda x: help.spec_check(x['S_TARGET'],
                                                                                        x['LOWER_TARGET'],
                                                                                        x['UPPER_TARGET'],
                                                                                        x['UPPER_RRL'],
                                                                                        x['LOWER_RRL'],
                                                                                        x['UPPER_SPECIFICATION_LIMIT'],
                                                                                        x['LOWER_SPECIFICATION_LIMIT'],
                                                                                        x['UNIT_OF_MEASURE'],
                                                                                        x['REPORT_TO_NEAREST']), 
                                                                                        axis = 1)

        # Validated Reference Specs
        # These specs don't have any numeric limits, they will be presented with a passfail dropdown list.
        filtered_spec = spec_frame[(spec_frame['TargetValue'] == '') &\
                                   (spec_frame['UpSpecLimitPass'] == '') &\
                                   (spec_frame['LowSpecLimitPass'] == '') &\
                                   (spec_frame['Units'] == '')]
        filtered_spec = filtered_spec.assign(InSpecRefTypeValue = 'Pass')
        filtered_spec.loc[:,'LimitLabel'] = filtered_spec['Parent_ReleaseCriteria']
        filtered_spec = filtered_spec.assign(SpecType = 'PassFail')

        # Numeric Specs
        # These specs have numeric limits. We Create limit labels based on those limits available.
        filtered_null_spec = spec_frame[(spec_frame['TargetValue'] != '') |\
                                        (spec_frame['UpSpecLimitPass'] != '') |\
                                        (spec_frame['LowSpecLimitPass'] != '')]
        filtered_null_spec.loc[:,'LimitLabel'] = filtered_null_spec.apply(lambda x: help.spec_operators(x['TargetValue'], x['LowSpecLimitPass'], x['UpSpecLimitPass']), axis = 1)
        # Join the new limit labels into the spec frame
        # This code has room for improvement in terms of efficiency and organization
        spec_frame = pd.merge(spec_frame, filtered_null_spec['LimitLabel'], how = 'left', left_index = True, right_index = True, copy = False)
        spec_frame['LimitLabel_x'] = spec_frame['LimitLabel_y']
        spec_frame = spec_frame.drop(columns = ['LimitLabel_y'])
        spec_frame = spec_frame.rename(columns = {'LimitLabel_x':'LimitLabel'})
        # Insert use release criteria where the Limit Label is Blank
        spec_frame['LimitLabel'].fillna(spec_frame['Parent_ReleaseCriteria'], inplace=True)
        spec_frame = spec_frame.rename(columns = {'ParameterListID_x':'ParameterListID'})
        spec_frame = pd.merge(spec_frame, filtered_spec[['InSpecRefTypeValue', 'SpecType']], how = 'left', left_index = True, right_index = True, copy = False) 
        spec_frame['InSpecRefTypeValue_x'] = spec_frame['InSpecRefTypeValue_y']
        spec_frame = spec_frame.drop(columns = ['InSpecRefTypeValue_y'])
        spec_frame = spec_frame.rename(columns = {'InSpecRefTypeValue_x':'InSpecRefTypeValue'})
        spec_frame['SpecType_x'] = spec_frame['SpecType_y']
        spec_frame = spec_frame.drop(columns = ['SpecType_y'])
        spec_frame = spec_frame.rename(columns = {'SpecType_x':'SpecType'})

        # MERGE IN TEST METHOD DATA TO SPEC FRAME
        # This section combines the test method frame with the specification dataframe
        # This allows for the filling of the spec columns that reference the parameter on the parameter list
        temp = tm_frame
        spec_frame = pd.merge(spec_frame, temp, left_on = ['JoinKey', 'JoinIndex'], right_on = ['JoinKey', 'JoinIndex'])
        spec_frame = spec_frame.rename(columns = {'isVendorMethod_y':'isVendorMethod'})
        spec_frame = spec_frame.drop('isVendorMethod_x', axis = 1)
        spec_frame['ParameterListID_x'] = spec_frame['ParameterListID_y']
        spec_frame = spec_frame.rename(columns = {'ParameterListID_x':'ParameterListID'})
        spec_frame['ParameterType_x'] = spec_frame['ParameterType_y']
        spec_frame = spec_frame.rename(columns = {'ParameterType_x':'ParameterType'})
        spec_frame['ParameterID'] = spec_frame['Parameter_Consumable_Instrument']
        spec_frame['VariantID'] = spec_frame['PLVariant']

        # Clean Dataframe
        spec_frame = spec_frame.rename(columns = {'RefKey_x':'RefKey'})
        spec_frame = spec_frame.drop(['SpecType',  'Parent_ReportType', 'Calculation', 'Cancellable', 'ContainerReuseTest', 'DefaultValue', 'DefaultofRepeats', 'Department', 'DestructiveTest', 'InstrumentFieldID', 'InstrumentModel','ParameterDesc', 'ParameterListDesc', 'ParameterListID_y', 'Mandatory', 'Modifiable', 'PLSequence', 'PLVariant', 'ParameterType_y', 'Parameter_Consumable_Instrument', 'ProductCategoryPlatform', 'QuantityPerRepeat', 'QuantityUnits', 'RefKey_y', 'Refsys', 'Replicates', 'Reportable', 'SeparateContainersperRepeat', 'SeperateContainersperTest', 'SuggestedParameter', 'TMAttribute', 'TestMethodDesc', 'TestMethodID', 'TestingLabType', 'WorkAreaType', 'ParameterType_y'], axis = 1)
        spec_frame = spec_frame.drop_duplicates(subset = ['SpecID', 'ParameterListID', 'VariantID', 'ParameterID', 'ParameterType'])
        spec_frame = spec_frame.drop(['Units_y'], axis = 1)
        spec_frame = spec_frame.rename(columns = {'Units_x' : 'Units'})
        spec_frame = spec_frame.drop(['DecimalPlace_y'], axis = 1)
        spec_frame = spec_frame.rename(columns = {'DecimalPlace_x' : 'DecimalPlace'})
        spec_frame = spec_frame.rename(columns = {'DataType' : 'DataTypes'})
        # set all values with TC datatype to Pass on InSpecRefTypeValue
        spec_frame.loc[spec_frame['DataTypes'] == 'TC', 'InSpecRefTypeValue'] = 'Pass'
        spec_frame = spec_frame.drop_duplicates()
        self.help.excel(spec_frame, 'spec_frame_new')
        if len(spec_frame) > 0:
            dfNew1 = self.getspec_version(spec_frame)
            self.help.excel(dfNew1, 'dfNew2spec_version')
            sm_version, version_status = help.get_version_status_id(dfNew1)
            spec_frame['SpecVersion'] = sm_version
            self.help.excel(spec_frame, '3SPECID_frame_version')
            print('SPECID version:', spec_frame['SpecVersion'])

        return spec_frame
        
	#Any changes made to the above spec frame must be verified against the below code for mirrorred changes   
    def spec_transform_sm(self, concat_source_match, help):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: creates specification data from envoia data that links to an existing LabVantage Method
        # INPUTS:  
        #     concat_source_match - enovia data linked to the exisitng LabVantage method information
        # OUTPUTS:   
        #     spec_frame_sm - intermediate dataframe of specs that link to exisitng methods
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Vinith T        Jun-2020    Created    UKN  
        #---------------------------------------------------------------------------   
        spec_frame_sm = pd.DataFrame(columns=['SpecID', 'SpecDescription', 'RefKey', 'ParameterListID', 'Match', 'VariantID', 'ParameterID', 'ParameterType', 'LimitLabel', 'InSpecRefTypeValue', 'LowOperatorAlert', 'LowRoutineAlert', 'LowOperatorPass', 'LowSpecLimitPass', 'UpOperatorPass', 'UpSpecLimitPass', 'UpOperatorAlert', 'UpRoutineAlert', 'TargetValue', 'SpecType', 'Parent_ReleaseCriteria', 'ProcedureNumber', 'ENOV_DATATYPES', 'JoinKey', 'DataTypes','removeIfDuplicate','source_label_s_field'])

        spec_frame_sm['SpecID'] =  concat_source_match.apply(lambda x: help.spec_id_mods(x['S_APPLICATION'], x['S_TEST_GROUP'], x['S_GCAS'], x['FP_SITECODE']), axis = 1)
        spec_frame_sm['SpecDescription'] =  concat_source_match.apply(lambda x: help.spec_id_mods(x['S_APPLICATION'], x['S_TEST_GROUP'], x['S_GCAS'], x['FP_SITECODE']), axis = 1)#spec_frame['SpecID']
        spec_frame_sm['SpecDescription'] = spec_frame_sm['SpecDescription'].str.replace('_',' ', regex=True)
        # Below fields are from matched MDRelease Data
        spec_frame_sm['ParameterListID'] = concat_source_match['PARAMLISTID']
        spec_frame_sm['VariantID'] = concat_source_match['VARIANTID']
        spec_frame_sm['ParamListVersionID'] = concat_source_match['PARAMLISTVERSIONID']
        spec_frame_sm['ParameterID'] = concat_source_match['PARAMID']
        # All others are from Enovia Extract (new_arr)
        spec_frame_sm['RefType'] = concat_source_match['ENTRYREFTYPEID']
        spec_frame_sm['ProcedureNumber'] = concat_source_match['U_PROCEDURENUMBER']
        spec_frame_sm['ParameterType'] = concat_source_match['PARAMTYPE']
        spec_frame_sm['Units'] = concat_source_match['UNIT_OF_MEASURE']
        spec_frame_sm['isVendorMethod'] = concat_source_match['isVendorMethod']
        spec_frame_sm['Parent_ReportType'] = concat_source_match['REPORT_TYPE']
        spec_frame_sm['LowSpecLimitPass'] = concat_source_match['LOWER_SPECIFICATION_LIMIT']
        spec_frame_sm['UpSpecLimitPass'] = concat_source_match['UPPER_SPECIFICATION_LIMIT']
        spec_frame_sm['TargetValue'] = concat_source_match['S_TARGET']
        spec_frame_sm['LowTargetValue'] = concat_source_match['LOWER_TARGET']
        spec_frame_sm['UpTargetValue'] = concat_source_match['UPPER_TARGET']
        spec_frame_sm['LowRoutineAlert'] = concat_source_match['LOWER_RRL']
        spec_frame_sm['UpRoutineAlert'] = concat_source_match['UPPER_RRL']
        spec_frame_sm['Parent_ReleaseCriteria'] = concat_source_match['RELEASE_CRITERIA']
        spec_frame_sm['SiteCode'] = concat_source_match['FP_SITECODE']
        spec_frame_sm['DataTypes'] = concat_source_match['DATATYPES']
        spec_frame_sm['UpRoutineAlert'] = concat_source_match['UPPER_TARGET']
        spec_frame_sm['LowRoutineAlert'] = concat_source_match['LOWER_TARGET']
        spec_frame_sm['match_bool'] = 'T'
        spec_frame_sm['ENOV_DATATYPES'] = concat_source_match.apply(lambda x: help.spec_check(x['S_TARGET'],
                                                                                        x['LOWER_TARGET'],
                                                                                        x['UPPER_TARGET'],
                                                                                        x['UPPER_RRL'],
                                                                                        x['LOWER_RRL'],
                                                                                        x['UPPER_SPECIFICATION_LIMIT'],
                                                                                        x['LOWER_SPECIFICATION_LIMIT'],
                                                                                        x['UNIT_OF_MEASURE'],
                                                                                        x['REPORT_TO_NEAREST']), 
                                                                                        axis = 1)
        spec_frame_sm['removeIfDuplicate'] = ''
        spec_frame_sm['source_label_s_field'] = concat_source_match['source_label_s_field']
                                                                                        
        # checks for null limits to create LimitLabel field
        #filtered_spec = spec_frame_sm[(spec_frame_sm['TargetValue'] == '') & (spec_frame_sm['UpSpecLimitPass'] == '') & (spec_frame_sm['LowSpecLimitPass'] == '') & (spec_frame_sm['Units'] == '')] 
        filtered_spec = spec_frame_sm[(spec_frame_sm['ENOV_DATATYPES'] == 'V')]

        # filtered_spec['InSpecRefTypeValue'] = 'Pass' #PB_EDIT 5-8 commented out
        filtered_spec = filtered_spec.assign(InSpecRefTypeValue = 'Pass') #PB_EDIT 5-8 commented out
        filtered_spec.loc[:,'LimitLabel'] = filtered_spec['Parent_ReleaseCriteria'] #not working need to check
        # filtered_spec['SpecType'] = 'PassFail'
        filtered_spec = filtered_spec.assign(SpecType = 'PassFail')
        
        #filtered_null_spec = spec_frame_sm[(spec_frame_sm['TargetValue'] != '') | (spec_frame_sm['UpSpecLimitPass'] != '') | (spec_frame_sm['LowSpecLimitPass'] != '')]
        filtered_null_spec = spec_frame_sm[(spec_frame_sm['ENOV_DATATYPES'] == 'N')] 
        filtered_null_spec.loc[:,'LimitLabel'] = filtered_null_spec.apply(lambda x: help.spec_operators(x['TargetValue'], x['LowSpecLimitPass'], x['UpSpecLimitPass']), axis = 1)
        spec_frame_sm = pd.merge(spec_frame_sm, filtered_null_spec['LimitLabel'], how = 'left', left_index = True, right_index = True, copy = False)
        spec_frame_sm['LimitLabel_x'] = spec_frame_sm['LimitLabel_y']
        spec_frame_sm = spec_frame_sm.drop(columns = ['LimitLabel_y'])
        spec_frame_sm = spec_frame_sm.rename(columns = {'LimitLabel_x':'LimitLabel'})

        spec_frame_sm['LimitLabel'].fillna(spec_frame_sm['Parent_ReleaseCriteria'], inplace=True)
        
        spec_frame_sm = pd.merge(spec_frame_sm, filtered_spec[['InSpecRefTypeValue', 'SpecType']], how = 'left', left_index = True, right_index = True, copy = False) 

        spec_frame_sm['InSpecRefTypeValue_x'] = spec_frame_sm['InSpecRefTypeValue_y']
        spec_frame_sm = spec_frame_sm.drop(columns = ['InSpecRefTypeValue_y'])
        spec_frame_sm = spec_frame_sm.rename(columns = {'InSpecRefTypeValue_x':'InSpecRefTypeValue'})
        spec_frame_sm['SpecType_x'] = spec_frame_sm['SpecType_y']
        spec_frame_sm = spec_frame_sm.drop(columns = ['SpecType_y'])
        spec_frame_sm = spec_frame_sm.rename(columns = {'SpecType_x':'SpecType'})
        
        # Operator Assignment
        spec_frame_sm['LowOperatorPass'] = ['>=' if x != '' else '' for x in spec_frame_sm['LowSpecLimitPass']]
        spec_frame_sm['UpOperatorPass'] = ['<=' if x != '' else '' for x in spec_frame_sm['UpSpecLimitPass']]
        spec_frame_sm['UpOperatorAlert'] = ['>=' if x != '' else '' for x in spec_frame_sm['UpRoutineAlert']]
        spec_frame_sm['LowOperatorAlert'] = ['<=' if x != '' else '' for x in spec_frame_sm['LowRoutineAlert']]
        
        
        version = concat_source_match['BAP_VERSION'].astype(str)#.replace('\.0', '', regex=True)
        version = version.str.zfill(3)
        spec_frame_sm['RefKey'] = concat_source_match['S_GCAS'].astype(str) +'.' + version
        
        spec_frame_sm['JoinKey'] = concat_source_match['JoinKey']
        spec_frame_sm['JoinIndex'] = concat_source_match['JoinIndex']

        if len(spec_frame_sm) > 0:
            dfNew1 = self.getspec_version(spec_frame_sm)
            self.help.excel(dfNew1, 'dfNew1spec_version')
            sm_version, version_status = help.get_version_status_id(dfNew1)
            spec_frame_sm['SpecVersion'] = sm_version
            spec_frame_sm['versionstatus'] = version_status
            self.help.excel(spec_frame_sm, '3SPECID_frame_version')
            print('SPECID version:', spec_frame_sm['SpecVersion'])
        return spec_frame_sm
    
    def spec_merge(self, spec_frame, spec_frame_sm):
        help = self.help
        spec_frame_merged = pd.merge(spec_frame, spec_frame_sm, how = 'outer', left_on = ['JoinKey', 'JoinIndex'], right_on = ['JoinKey', 'JoinIndex'])
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'SpecID')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'SpecDescription')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'RefKey')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'ParameterListID')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'ParamListVersionID')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'VariantID')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'ParameterID')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'ParameterType')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'LimitLabel')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'InSpecRefTypeValue')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'LowOperatorAlert')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'LowRoutineAlert')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'LowOperatorPass')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'LowSpecLimitPass')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'UpOperatorPass')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'UpSpecLimitPass')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'UpOperatorAlert')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'UpRoutineAlert')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'LowTargetValue')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'UpTargetValue')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'TargetValue')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'Parent_ReleaseCriteria')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'ProcedureNumber')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'DataTypes')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'RefType')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'Units')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'isVendorMethod')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'SiteCode')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'match_bool')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'ENOV_DATATYPES')
        spec_frame_merged = help.merge_replace(spec_frame_merged, 'removeIfDuplicate')
        return spec_frame_merged	

    # filters out test methods that do not match on parameter with a row in enovia
    def spec_filter(self, tm_frame):
        # targets these tags from model method match
        # picks only the reportable parameters from the various parameter lists, only these get made into specs
        tm_frame = tm_frame[(tm_frame['MM_MatchID']  != 'Partners') &\
                            (tm_frame['MM_MatchID'] != 'Non Partner') &\
                            (tm_frame['MM_MatchID'] != 'Multi Param Match') &\
                            (tm_frame['MM_MatchID'] != 'Suggested Partner') &\
                            (tm_frame['MM_MatchID'] != 'Generic Template-ROI') &\
                            (tm_frame['MM_MatchID'] != 'Generic Template-PO')]

        return tm_frame

    def getspec_version(self ,spec_frame):
        specidSeries = spec_frame['SpecID']
        specid_sql_string = self.help.generate_unique_sql_string(specidSeries, sep=',', are_strings=True)
        print('specid_sql_string', specid_sql_string)
        sql_spec_version_id = '''SELECT SPECID , SPECVERSIONID, VERSIONSTATUS AS SPEC_VERSIONSTATUS
                    FROM (SELECT ROW_NUMBER() OVER (PARTITION BY SPECID ORDER BY SPECID,TO_NUMBER(SPECVERSIONID) DESC) AS R,
                        SPECID ,max(SPECVERSIONID) AS SPECVERSIONID, VERSIONSTATUS
                    FROM spec   where  SPECID in ({})
                    group by SPECID ,VERSIONSTATUS ,SPECVERSIONID order by SPECVERSIONID desc
                    )  WHERE R = 1 '''.format(specid_sql_string)

        read_spec_version = self.help.sql_query_utility(sql_spec_version_id)
        print('read_spec_version', read_spec_version)

        spec_version_frame = pd.DataFrame(columns=['SPECID'])
        spec_version_frame['SPECID'] = spec_frame['SpecID']
        print('values SPECID ', spec_version_frame)
        dfNew = pd.merge(spec_version_frame, read_spec_version, how="left", left_on=['SPECID'],
                         right_on=['SPECID'])
        dfNew1 = dfNew.replace(np.nan, '0')
        return dfNew1