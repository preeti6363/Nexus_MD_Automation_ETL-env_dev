import itertools

import pandas as pd
import numpy as np
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key
import cx_Oracle
key = MD_Load_Key()

class SamplingPlan_Transformation:
    # Initializer
    def __init__(self, help, site_info, key):
        self.help = help
        #self.test = test
        self.site_info = site_info
        self.key = key
        self.match_frame =None

    def checkSamplingPlanId(self, product_api_call_list, new_arr, finished_product_list):
        sm = []
        for item in product_api_call_list:
            sm.append(item['SamplingPlanId'])
        pl = []
        if finished_product_list != []:
            for item in finished_product_list:
                pl.append(item['S_PRODUCTID'])
        data = []

        if finished_product_list != []:
            for i, j in zip(product_api_call_list, finished_product_list):
                if i["SamplingPlanId"] == "" and j["PRODVARIANTTYPE"] == "Finished":
                    for (k, l) in itertools.zip_longest(pl, sm):
                        d = k + '_Common_' + i["SiteCode"]
                        #d = k + '_Common_' + new_arr['FP_SITECODE'].astype(str)
                        data.append(d)
                else:
                    data.append(i["SamplingPlanId"])

        else:
            for i in product_api_call_list:
                if i["SamplingPlanId"] == "":
                    data.append(new_arr['S_GCAS'].astype(str) + '_Common_' + i["SiteCode"])
                else:
                    data.append(i["SamplingPlanId"])

        data = pd.DataFrame(data)
        data = data.T.drop_duplicates().T
        data = data.values.tolist()
        data = str(data)
        data = data.replace('[[', '').replace('], [', ',').replace(']]', '').replace("'", "")
        data = data.split(",")
        return data

    def get_sp_spec(self, product_api_call_list, sp_name):
        for sp in product_api_call_list:
            if sp['SamplingPlanId'] == "":
                return sp_name
            else:
                return ''

    def checkSamplingPlanDesc(self, product_api_call_list, new_arr):
        for i in product_api_call_list:
            if i["SamplingPlanId"] == "":
                return new_arr['S_GCAS'].astype(str) + ' Common ' + new_arr['FP_SITECODE'].astype(str)
            else:
                return i["SamplingPlanId"]

    def sp_transform(self,new_arr, tm_frame, spec_frame, product_api_call_list, finished_product_list,
                     help,
                     site_info):
        # --------------------------------------------------------------------------
        # DESCRIPTION: creates new sampling plans from enovia, spec, and test method data
        # INPUTS:
        #     new_arr - enovia raw dataframe
        #     tm_frame - intermediate test method dataframe
        #     spec_frame - intermediate specification dataframe
        #     help, test, site_info, key - instantiated classes
        # OUTPUTS:
        #     sampling_plan_frame - dataframe of sampling plans derived from input data
        # NOTES: this script is used for both the formation of sampling plans connecting to existing methods and new methods
        # REVISION HISTORY
        # Name              Date         Reason    Github Commit
        # VK Thamizhazagan  Feb-2020     Created   UKN
        # ---------------------------------------------------------------------------

        # Instantiate Sampling Plan Tables
        sampling_plan_frame = pd.DataFrame(
            columns=['SamplingPlanID', 'SamplingPlanDescription', 'SP_ProcessStage', 'SP_Level', 'SP_SourceLabel',
                     'SP_Linked_Item_ID', 'SP_Linked_Item_Version', 'Match', 'TM_Spec', 'TM_Sequence',
                     'SampleCountRule', 'Template', 'SP_Notes', 'MatchCheck', 'SiteCode', 'removeIfDuplicate'])
        sampling_plan_frame_tm = pd.DataFrame(
            columns=['SamplingPlanDescription', 'SP_ProcessStage', 'SP_Level', 'SP_SourceLabel',
                     'SP_Linked_Item_ID', 'SP_Linked_Item_Version', 'Match', 'TM_Spec', 'TM_Sequence',
                     'SampleCountRule', 'Template', 'SP_Notes', 'MatchCheck', 'SiteCode', 'removeIfDuplicate',
                     'JoinIndex', 'JoinKey'])
        sampling_plan_frame_spec = pd.DataFrame(
            columns=['SamplingPlanID', 'SamplingPlanDescription', 'SP_ProcessStage', 'SP_Level', 'SP_SourceLabel',
                     'SP_Linked_Item_ID', 'SP_Linked_Item_Version', 'Match', 'TM_Spec', 'TM_Sequence',
                     'SampleCountRule', 'Template', 'SP_Notes', 'MatchCheck', 'SiteCode', 'removeIfDuplicate',
                     'JoinIndex', 'JoinKey'])


        if 'JoinKey' in new_arr:
            new_arr = new_arr.set_index(["JoinKey", "PART_TYPE", "PART_DESC", "source_label_s_field", "GeneratedTMID", "SuggestedParameter","WORKITEMID", "PARAMID", "MASTER_VERSION", "MASTER_GCAS", "temp_key", "T_PRIMARYKEY","U_PROCEDURENUMBER", "WORKITEMDESC", "WORKITEMVERSIONID", "PARAMLISTID", "VARIANTID", "PARAMLISTVERSIONID","PARAMTYPE", "DATATYPES", "ENTRYREFTYPEID", "DISPLAYFORMAT", "TRANSFORMRULE", "match_bool", "JoinIndex","TestMethodID", "S_GCAS", "OLD_TM_NAME", "BAP_VERSION", "BAP_TYPE", "BAP_STATUS", "BAP_DESCRIPTION","BAP_SAP_DESCRIPTION", "BAP_SAP_TYPE", "PRODUCT_CATEGORY_PLATFORM", "SEGMENT", "BRAND", "PLANT","PLANT_CODE", "AUTHORIZED_TO_PRODUCE", "AUTHORIZED_TO_USE", "AUTHORIZED", "ACTIVATED", "S_NO","S_CHARACTERISTIC", "S_CHARACTERISTIC_SPECIFICS", "S_TM_NAME", "TEST_METHOD_LOGIC", "TEST_METHOD_ORIGIN","S_OTHER_TEST_METHOD_NUMBER", "S_TEST_METHOD_SPECIFICS", "TEST_METHOD_REF_DOC_NAME", "S_SAMPLING","SUBGROUP", "PLANT_TESTING_LEVEL", "PLANT_TESTING_RETESTING", "RETESTING_UNIT_OF_MEASURE","LOWER_SPECIFICATION_LIMIT", "LOWER_RRL", "LOWER_TARGET", "S_TARGET", "UPPER_TARGET", "UPPER_RRL","UPPER_SPECIFICATION_LIMIT", "UNIT_OF_MEASURE", "REPORT_TO_NEAREST", "REPORT_TYPE", "RELEASE_CRITERIA","ACTION_REQUIRED", "CRITICALITY_FACTOR", "S_BASIS", "S_APPLICATION", "REFERENCE_SPECIFICATION_TYPE","REFERENCE_NAME", "REFERENCE_REVISION", "REFERENCE_TYPE", "FP_SITECODE", "orig_other_tm_num","orig_tm_origin", "orig_tm_name", "S_METHOD_VERSION", "index1", "NAME", "REVISION", "TYPE","TEST_METHOD_NAME", "TEST_METHOD_REVISION", "BAT_DESCRIPTION", "BAT_SAP_DESCRIPTION", "TEST_METHOD_TYPE","TEST_METHOD_SAP_TYPE", "TEST_METHOD_STATUS", "METHOD_MERGED", "isVendorMethod", "isInternalMethod","isMicroMethod", "isCharacterDuplicate", "isCharacterStillDuplicate", "dataload_id"]).apply(lambda x: x.str.split(',').explode()).reset_index()
        else:
            new_arr = new_arr.set_index(
                ['S_GCAS', 'OLD_TM_NAME', 'BAP_VERSION', 'BAP_TYPE', 'BAP_STATUS', 'BAP_DESCRIPTION',
                 'BAP_SAP_DESCRIPTION', 'BAP_SAP_TYPE', 'PRODUCT_CATEGORY_PLATFORM', 'SEGMENT', 'BRAND', 'PLANT',
                 'PLANT_CODE', 'AUTHORIZED_TO_PRODUCE', 'AUTHORIZED_TO_USE', 'AUTHORIZED', 'ACTIVATED', 'S_NO',
                 'S_CHARACTERISTIC', 'S_CHARACTERISTIC_SPECIFICS', 'S_TM_NAME', 'TEST_METHOD_LOGIC',
                 'TEST_METHOD_ORIGIN', 'S_OTHER_TEST_METHOD_NUMBER', 'S_TEST_METHOD_SPECIFICS',
                 'TEST_METHOD_REF_DOC_NAME', 'S_SAMPLING', 'SUBGROUP', 'PLANT_TESTING_LEVEL', 'PLANT_TESTING_RETESTING',
                 'RETESTING_UNIT_OF_MEASURE', 'LOWER_SPECIFICATION_LIMIT', 'LOWER_RRL', 'LOWER_TARGET', 'S_TARGET',
                 'UPPER_TARGET', 'UPPER_RRL', 'UPPER_SPECIFICATION_LIMIT', 'UNIT_OF_MEASURE', 'REPORT_TO_NEAREST',
                 'REPORT_TYPE', 'RELEASE_CRITERIA', 'ACTION_REQUIRED', 'CRITICALITY_FACTOR', 'S_BASIS', 'S_APPLICATION',
                 'REFERENCE_SPECIFICATION_TYPE', 'REFERENCE_NAME', 'REFERENCE_REVISION', 'REFERENCE_TYPE',
                 'FP_SITECODE', 'orig_other_tm_num', 'orig_tm_origin', 'orig_tm_name', 'S_METHOD_VERSION', 'index1',
                 'NAME', 'REVISION', 'TYPE', 'TEST_METHOD_NAME', 'TEST_METHOD_REVISION', 'BAT_DESCRIPTION',
                 'BAT_SAP_DESCRIPTION', 'TEST_METHOD_TYPE', 'TEST_METHOD_SAP_TYPE', 'TEST_METHOD_STATUS',
                 'METHOD_MERGED', 'isVendorMethod', 'isInternalMethod', 'isMicroMethod', 'isCharacterDuplicate',
                 'isCharacterStillDuplicate', 'dataload_id']).apply(lambda x: x.str.split(',').explode()).reset_index()

        # TEST METHOD ROWS
        sampling_plan_frame_tm['isVendorMethod'] = new_arr['isVendorMethod']
        sampling_plan_frame_tm['isMicroMethod'] = new_arr['isMicroMethod']
        sampling_plan_frame_tm['Template'] = 'ReceptReq'
        sampling_plan_frame_tm['SampleCountRule'] = 1
        sampling_plan_frame_tm['TM_Sequence'] = new_arr['S_NO']
        sampling_plan_frame_tm['TM_Spec'] = 'WorkItem'
        sampling_plan_frame_tm['JoinIndex'] = new_arr['index1']
        sampling_plan_frame_tm['JoinKey'] = new_arr['S_GCAS']
        sampling_plan_frame_tm['SapType'] = new_arr['BAP_SAP_TYPE']
        sampling_plan_frame_tm['Application'] = new_arr['S_APPLICATION']
        sampling_plan_frame_tm['PlantTestingRetesting'] = new_arr['PLANT_TESTING_RETESTING']
        sampling_plan_frame_tm['TestGroup'] = new_arr['S_TEST_GROUP']
        sampling_plan_frame_tm['SapType'] = new_arr['BAP_SAP_TYPE']
        sampling_plan_frame_tm['SiteCode'] = new_arr['FP_SITECODE']
        sampling_plan_frame_tm['SP_ProcessStage'] = new_arr.apply(
            lambda x: help.process_stage(x['BAP_SAP_TYPE'], x['S_TEST_GROUP'], x['S_APPLICATION']), axis=1 ,result_type='reduce')
        # Labels aged product samplings as 'Recontrol'
        sampling_plan_frame_tm['Recon_Level'] = new_arr.apply(
            lambda x: help.Level_Recon(x['PLANT_TESTING_RETESTING'], x['S_APPLICATION'], x['isVendorMethod']), axis=1 ,result_type='reduce')
        # Translates level from enovia into NEXUS Level
        sampling_plan_frame_tm['SP_Level'] = new_arr.apply(
            lambda x: help.SP_Level_check(x['PLANT_TESTING_LEVEL'], x['isVendorMethod'], sampling_plan_frame_tm, x),
            axis=1 ,result_type='reduce')
        sampling_plan_frame_SamplingPlanID = self.checkSamplingPlanId(product_api_call_list, new_arr,
                                                                      finished_product_list)
        print('SP name in sample transform' ,sampling_plan_frame_SamplingPlanID )
        sm_tm = pd.DataFrame(sampling_plan_frame_SamplingPlanID, columns=['SamplingPlanID'])
        print('SP name in sample transform 1', sm_tm)
        sampling_plan_frame_tm['key'] = 1
        sm_tm['key'] = 1
        sampling_plan_frame_tm = pd.merge(sm_tm, sampling_plan_frame_tm, on='key').drop('key',axis=1)
        self.help.excel(sampling_plan_frame_tm, 'sampling_plan_frame_tm_1')
        sampling_plan_frame_tm['SamplingPlanDescription'] = sampling_plan_frame_tm['SamplingPlanID']
        sampling_plan_frame_tm['SamplingPlanDescription'] = sampling_plan_frame_tm['SamplingPlanDescription'].astype(
            str)
        sampling_plan_frame_tm['SamplingPlanDescription'] = sampling_plan_frame_tm['SamplingPlanDescription'].replace(
            "_", " ")
        # Add test method ID information to the sampling plan frame. Allows sampling plan to link to test methods in LV
        # Merge in test method linking data to the sampling plan rows
        # Dropping duplicates removes the extra rows that would link to specs or include extra parameters
        temp = tm_frame
        # Note: This line below causes a loss of data when existing method matching selects two matches for the same method
        temp = temp.drop_duplicates(subset=['TestMethodID', 'JoinKey', 'JoinIndex'], keep='first', inplace=False)
        sampling_plan_frame_tm = pd.merge(sampling_plan_frame_tm, temp[
            ['TestMethodID', 'TestMethodVersionID', 'JoinKey', 'JoinIndex', 'match_bool', 'source_label_s_field']],
                                          how='left',
                                          left_on=['JoinKey', 'JoinIndex'],
                                          right_on=['JoinKey', 'JoinIndex'],
                                          copy=False)
        # Map the link to test method
        sampling_plan_frame_tm['SP_Linked_Item_ID'] = sampling_plan_frame_tm['TestMethodID']
        # Version will be 1 unless coming from a matched method
        sampling_plan_frame_tm['SP_Linked_Item_Version'] = sampling_plan_frame_tm['TestMethodVersionID']
        # Assign a 'full' testing counterpart to each test method that undergoes 'Reduced' testing
        smp_df = sampling_plan_frame_tm.loc[sampling_plan_frame_tm['SP_Level'] == 'Reduced']
        smp_df['SP_Level'] = 'Full'

        # create these various fields using functions
        # Add the rows with the extra levels to the test method sampling plans
        sampling_plan_frame_tm = sampling_plan_frame_tm._append(smp_df, ignore_index=True)
        # Drop all null rows?
        sampling_plan_frame_tm = sampling_plan_frame_tm.dropna(how='all')
        sampling_plan_frame_tm = sampling_plan_frame_tm.reset_index(drop=True)

        # SPEC ROW
        sampling_plan_frame_spec['SampleCountRule'] = 1
        sampling_plan_frame_spec['JoinIndex'] = new_arr['index1']
        sampling_plan_frame_spec['JoinKey'] = new_arr['S_GCAS']
        sampling_plan_frame_spec['isMicroMethod'] = new_arr['isMicroMethod']
        sampling_plan_frame_spec['isVendorMethod'] = new_arr['isVendorMethod']
        sampling_plan_frame_spec['Template'] = 'ReceptReq'
        sampling_plan_frame_spec['SampleCountRule'] = 1
        sampling_plan_frame_spec['TM_Sequence'] = 0
        sampling_plan_frame_spec['TM_Spec'] = 'SpecSDC'
        sampling_plan_frame_spec['JoinIndex'] = new_arr['index1']
        sampling_plan_frame_spec['JoinKey'] = new_arr['S_GCAS']
        sampling_plan_frame_spec['Application'] = new_arr['S_APPLICATION']
        sampling_plan_frame_spec['PlantTestingRetesting'] = new_arr['PLANT_TESTING_RETESTING']
        sampling_plan_frame_spec['TestGroup'] = new_arr['S_TEST_GROUP']
        sampling_plan_frame_spec['SapType'] = new_arr['BAP_SAP_TYPE']
        sampling_plan_frame_spec['SiteCode'] = new_arr['FP_SITECODE']
        sampling_plan_frame_spec['SP_ProcessStage'] = new_arr.apply(
            lambda x: help.process_stage(x['BAP_SAP_TYPE'], x['S_TEST_GROUP'], x['S_APPLICATION']), axis=1 ,result_type='reduce')
        sampling_plan_frame_spec['Recon_Level'] = new_arr.apply(
            lambda x: help.Level_Recon(x['PLANT_TESTING_RETESTING'], x['S_APPLICATION'], x['isVendorMethod']), axis=1 ,result_type='reduce')
        sampling_plan_frame_spec['SP_Level'] = new_arr.apply(
            lambda x: help.SP_Level_check(x['PLANT_TESTING_LEVEL'], x['isVendorMethod'], sampling_plan_frame_spec, x),
            axis=1 ,result_type='reduce')
        # Merge in specification linking data to sampling plan rows
        sampling_plan_frame_SamplingPlanID = self.checkSamplingPlanId(product_api_call_list, new_arr,
                                                                      finished_product_list)

        sm_tm_spec = pd.DataFrame(sampling_plan_frame_SamplingPlanID, columns=['SamplingPlanID_spec'])
        sampling_plan_frame_spec['key'] = 1
        sm_tm_spec['key'] = 1
        sampling_plan_frame_spec = pd.merge(sm_tm_spec, sampling_plan_frame_spec, on='key').drop('key',axis=1)
        self.help.excel(sampling_plan_frame_spec, 'ssampling_plan_frame_specme_tm_1')
        list = sampling_plan_frame_spec['SamplingPlanID_spec'].to_frame(name='SamplingPlanID_spec')
        list = list['SamplingPlanID_spec'].tolist()
        sampling_plan_frame_spec['SamplingPlanID'] = self.get_sp_spec(product_api_call_list, list)

        sampling_plan_frame_spec['SamplingPlanDescription'] = sampling_plan_frame_spec['SamplingPlanID']
        sampling_plan_frame_spec['SamplingPlanDescription'] = sampling_plan_frame_spec[
            'SamplingPlanDescription'].astype(
            str)
        sampling_plan_frame_spec['SamplingPlanDescription'] = sampling_plan_frame_spec[
            'SamplingPlanDescription'].replace(
            "_", " ")
        sampling_plan_frame_spec['SP_Linked_Item_Version'] = "C"
        spec_temp = spec_frame

        # put all source labels per joinkey/joinindex into comma separated list
        spec_temp = (spec_temp.groupby(['JoinKey', 'JoinIndex', 'SpecID', 'match_bool'])
                     .agg({'source_label_s_field': lambda x: x.tolist()})
                     .reset_index())
        spec_temp['source_label_s_field'] = spec_temp['source_label_s_field'].apply(','.join)
        spec_temp.loc[:, 'source_label_s_field'] = spec_temp['source_label_s_field'].replace(' ', '')
        spec_temp = spec_temp.drop_duplicates(subset=['JoinKey', 'JoinIndex'],
                                              keep='first',
                                              inplace=False)
        sampling_plan_frame_spec = pd.merge(sampling_plan_frame_spec,
                                            spec_temp.reindex(columns=['SpecID', 'JoinKey', 'JoinIndex', 'match_bool',
                                                                       'source_label_s_field']),
                                            how='left',
                                            left_on=['JoinKey', 'JoinIndex'],
                                            right_on=['JoinKey', 'JoinIndex'])
        # Map sampling plan linking information
        sampling_plan_frame_spec['SP_Linked_Item_ID'] = sampling_plan_frame_spec['SpecID']
        # Assign a 'full' testing counterpart to each spec that undergoes 'Reduced' testing
        smp_df = sampling_plan_frame_spec.loc[sampling_plan_frame_spec['SP_Level'] == 'Reduced']
        smp_df['SP_Level'] = 'Full'
        sampling_plan_frame_spec = sampling_plan_frame_spec._append(smp_df, ignore_index=True)
        # This field has already been mapped to SP_Linked_Item_ID
        sampling_plan_frame_spec = sampling_plan_frame_spec.drop(columns=['SpecID'])
        sampling_plan_frame_spec = sampling_plan_frame_spec.dropna(how='all')
        sampling_plan_frame_spec = sampling_plan_frame_spec.reset_index(drop=True)
        # _append together spec and test method sampling plan rows into one singular dataframe
        sampling_plan_frame1 = sampling_plan_frame._append([sampling_plan_frame_spec], ignore_index=True)
        self.help.excel(sampling_plan_frame1, 'sampling_plan_frame1')
        sampling_plan_frame2 = sampling_plan_frame._append([sampling_plan_frame_tm], ignore_index=True)
        self.help.excel(sampling_plan_frame2, 'sampling_plan_frame2')
        sampling_plan_frame = sampling_plan_frame1._append([sampling_plan_frame2], ignore_index=True)
        self.help.excel(sampling_plan_frame, 'sampling_plan_frame_3')
        # Add new rows for recontrol / aged product
        recon = sampling_plan_frame.loc[sampling_plan_frame['Recon_Level'] == 'Recontrol']
        recon['SP_ProcessStage'] = 'Aged Product'
        sampling_plan_frame = sampling_plan_frame._append(recon, ignore_index=True)
        # Fill blank source labels with the 'Analytical' Tag
        # Split Source Label by commas
        sampling_plan_frame['SP_SourceLabel'] = sampling_plan_frame['source_label_s_field']
        sampling_plan_frame = sampling_plan_frame.fillna('')
        y = sampling_plan_frame.assign(
            **{'SP_SourceLabel': sampling_plan_frame['SP_SourceLabel'].str.split(r",", expand=False)})
        sampling_plan_frame = y.explode('SP_SourceLabel')
        # Sorts sampling plans by ID. For development clarity
        #sampling_plan_frame.sort_values("SamplingPlanID", axis=0, ascending=True, inplace=True, na_position='last')
        self.help.excel(sampling_plan_frame, 'sampling_plan_frame_version11')
        # Drop duplicates created during sampling plan creation process
        sampling_plan_frame = sampling_plan_frame.drop_duplicates(subset=
                                                                  ['SamplingPlanID', 'SamplingPlanDescription',
                                                                   'SP_ProcessStage',
                                                                   'SP_Level', 'SP_SourceLabel', 'SP_Linked_Item_ID',
                                                                   'SP_Linked_Item_Version', 'TM_Spec'],
                                                                  keep='first', inplace=False)
        sampling_plan_frame = sampling_plan_frame.fillna('')
        # REMOVE NULL SP_LINKED_ITEM_ID SAMPLING PLANS FROM THE FRAME
        sampling_plan_frame = sampling_plan_frame[sampling_plan_frame['SP_Linked_Item_ID'] != '']

        # sampling_plan_frame['Template'] = help.template_selection(product_api_call_list,sampling_plan_frame['SP_SourceLabel'])
        # DETERIMINE STAGE AND SPECS FOR SAMPLING PLAN if compounding
        sampling_plan_frame = self.assignProcessStageCompounding(sampling_plan_frame)

        # PERFORM TITLE CASING
        sampling_plan_frame['SP_ProcessStage'] = sampling_plan_frame.apply(
            lambda x: help.titleCase(x.SP_ProcessStage, site_info, help), axis=1 ,result_type='reduce')
        self.help.excel(sampling_plan_frame, 'sampling_plan_frame_version12')
        # REORDER PROCESS STAGE
        sampling_plan_frame = self.orderProcessStages(sampling_plan_frame)
        sampling_plan_frame = sampling_plan_frame.drop_duplicates()
        sampling_plan_frame = sampling_plan_frame.reset_index(drop=True)

        self.help.excel(sampling_plan_frame, 'sampling_plan_frame_version')
        if len(sampling_plan_frame) > 0:
            samplingplanidSeries = sampling_plan_frame['SamplingPlanID']
            samplingplanid_sql_string = self.help.generate_unique_sql_string(samplingplanidSeries, sep=',', are_strings=True)
            print('samplingplanid_sql_string',samplingplanid_sql_string)
            sql_samplingplan_version_id = '''SELECT S_SAMPLINGPLANID  AS SamplingPlanID , SAMPLINGPLANVERSIONID, VERSIONSTATUS AS SP_VERSIONSTATUS
            FROM (SELECT ROW_NUMBER() OVER (PARTITION BY S_SAMPLINGPLANID ORDER BY S_SAMPLINGPLANID,TO_NUMBER(S_SAMPLINGPLANVERSIONID) DESC) AS R,
                S_SAMPLINGPLANID ,max(S_SAMPLINGPLANVERSIONID) AS SAMPLINGPLANVERSIONID, VERSIONSTATUS
            FROM S_SAMPLINGPLAN   where  S_SAMPLINGPLANID in ({})
            group by S_SAMPLINGPLANID ,VERSIONSTATUS ,S_SAMPLINGPLANVERSIONID order by S_SAMPLINGPLANVERSIONID desc
            )  WHERE R = 1 '''.format(samplingplanid_sql_string)

            read_sampling_plan_version = help.sql_query_utility(sql_samplingplan_version_id)
            print('read_sampling_plan_version' ,read_sampling_plan_version)

            samplingplan_version_frame = pd.DataFrame(columns=['SAMPLINGPLANID'])
            #print('check values' ,sampling_plan_frame['SamplingPlanID'].reset_index(drop=True, inplace=True))
            # print('check values', sampling_plan_frame['SamplingPlanID'].to_frame(name='SamplingPlanID'))
            self.help.excel(sampling_plan_frame, '2sampling_plan_frame_version')
            samplingplan_version_frame['SAMPLINGPLANID'] = sampling_plan_frame['SamplingPlanID']
            #print('values fr ' , samplingplan_version_frame)
            dfNew = pd.merge(samplingplan_version_frame, read_sampling_plan_version, how="left", left_on=['SAMPLINGPLANID'], right_on=['SAMPLINGPLANID'])
            # dfNew.drop(dfNew.filter(regex='_1$').columns, axis=1, inplace=True)
            #print('test passed')
            dfNew1 = dfNew.replace(np.nan, '0')
            #print(dfNew1)
            sm_version ,version_status = help.get_version_status_id(dfNew1)
            sampling_plan_frame['S_SAMPLINGPLANVERSIONID'] = sm_version
            sampling_plan_frame['VERSIONSTATUS'] = version_status
            self.help.excel(sampling_plan_frame, '3sampling_plan_frame_version')
            #print('Sp version:' ,sampling_plan_frame['S_SAMPLINGPLANVERSIONID'])

        return sampling_plan_frame

    def orderProcessStages(self, sampling_plan_frame):
        # ORDER FOR CORRECT ORDER OF PROCESS STAGES
        # this needs to change so that strings not in the list are not deleted
        process_stage_order = ['In Process', 'Bulk Release', 'Packed', 'Stability', 'Aged Product', 'Full', 'Reduced',
                               'Raw Material Received']
        # add the correct order of process stages onto the front of the process stage list
        # then remove the second occurrence of each word
        # this leaves the indicated order with those left out attached behind
        process_stage_order = self.help.removeListDuplicates(
            process_stage_order + list(sampling_plan_frame['SP_ProcessStage'].unique()))
        # perform reordering according
        sampling_plan_frame['SP_ProcessStage'] = pd.Categorical(sampling_plan_frame['SP_ProcessStage'],
                                                                categories=process_stage_order, ordered=True)
        sampling_plan_frame_sorted = sampling_plan_frame.sort_values(
            ['SamplingPlanID', 'SP_Linked_Item_ID', 'SP_ProcessStage'])
        self.help.excel(sampling_plan_frame_sorted, 'sorted sampling_plan_frame_version')


        self.help.excel(sampling_plan_frame, 'unsorted sampling_plan_frame_version')

        return sampling_plan_frame

    def assignProcessStageCompounding(self, sampling_plan_frame):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: assigns process stage information to Bulk release and Raw Material methods
        #              Rows with raw material SapTypes will get duplicated so there is one Raw Material and another Bulk, Analytical etc.
        # INPUTS:
        #     sampling_plan_frame - intermediate dataframe of enovia sampling plans
        # OUTPUTS:
        #     sampling_plan_frame - intermediate dataframe now with process stage information added
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    May-2020     Created   UKN
        # ---------------------------------------------------------------------------
        # create compounding DF
        sampling_plan_frame = sampling_plan_frame.fillna('')
        # sampling plants containing compouding and without a test group assigned 'Bulk Release'
        sp_compounding_bulk = sampling_plan_frame[
            (sampling_plan_frame.Application.str.lower().str.contains('compounding')) & (
                    sampling_plan_frame.TestGroup == '')]
        sp_compounding_bulk['SP_ProcessStage'] = 'Bulk Release'
        # sampling plans with ROH (raw material) SapType assigned 'Raw Material Recieived'
        sp_compounding_raw = sp_compounding_bulk[sp_compounding_bulk['SapType'] == 'ROH']
        sp_compounding_raw['SP_ProcessStage'] = 'Raw Material Recieved'
        sp_not_compounding = sampling_plan_frame[
            (~sampling_plan_frame.Application.str.lower().str.contains('compounding')) | (
                    sampling_plan_frame.TestGroup != '')]
        sampling_plan_frame = pd.concat([sp_compounding_bulk, sp_compounding_raw, sp_not_compounding])
        return sampling_plan_frame

    def sp_merge(self, sampling_plan_frame, sampling_plan_frame_sm, help):
        # adds the sampling plan data referencing matched rows to the non matched data
        sampling_plan_frame_merged = pd.merge(sampling_plan_frame, sampling_plan_frame_sm, how='outer',
                                              left_on=['JoinKey', 'JoinIndex'], right_on=['JoinKey', 'JoinIndex'])
        # Merge replace just takes the extra columns created with _x and _y suffixes and makes them a single column
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'Recon_Level')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SP_Level')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SP_Linked_Item_ID')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SP_Linked_Item_Version')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SP_Notes')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SP_ProcessStage')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SP_SourceLabel')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SampleCountRule')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SamplingPlanDescription')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SamplingPlanID')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'TM_Sequence')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'TM_Spec')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'Template')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'isVendorMethod')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'match_bool')
        sampling_plan_frame_merged = help.merge_replace(sampling_plan_frame_merged, 'SiteCode')
        return sampling_plan_frame_merged
