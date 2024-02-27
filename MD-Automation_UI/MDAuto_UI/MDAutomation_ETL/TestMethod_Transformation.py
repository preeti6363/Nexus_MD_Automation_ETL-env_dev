import numpy as np
import pandas as pd
import re
from datetime import datetime
from pathlib import Path
from MDAutomation_ETL.Extraction_Verification import Extraction_Verification
# from MDAutomation_ETL.Testing import Testing
from MDAutomation_ETL.Site_Info import Site_Info
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key
import sys
import cx_Oracle

key = MD_Load_Key()
# test = Testing(help, key)
site_info = Site_Info()
ev = Extraction_Verification(help, site_info, key)


class TestMethod_Transformation:
    # Initializer
    def __init__(self, help, site_info, key):
        self.help = help
        # self.test = test
        self.site_info = site_info
        self.key = key
        self.ev = ev

        self.review_rename_dict = {
            'S_GCAS': 'PART GCAS',
            'BAP_TYPE': 'PART TYPE',
            'BAP_SAP_DESCRIPTION': 'PART DESCRIPTION',
            'isVendorMethod_x': 'isVendorMethod(0No,1Yes)',
            'S_NO': 'SPEC ROW',
            'match_bool': 'MatchedExisting(T)',
            'isCharacterDuplicate_x': 'CheckTestMethodSpecifics(0N,1Y)',
            'WORKITEMID': 'Model Assigned',
            'TestMethodID': 'Test Method ID',
            # 'TestMethodDesc':'Test Method Desc',
            'Refsys': 'Procedure Source',
            'RefKey': 'Procedure Number',
            'Parameter_Consumable_Instrument': 'Parameter ID',
            'SuggestedParameter': '_4Change Parameter ID_',
            'S_CHARACTERISTIC_SPECIFICS': 'CHARACTERISTIC SPECIFICS',
            'S_CHARACTERISTIC': 'CHARACTERISTIC',
            'S_APPLICATION': 'APPLICATION',
            'S_TEST_GROUP': 'TEST GROUP',
            'orig_other_tm_num': 'TM OTHER NUM',
            'orig_tm_origin': 'TM ORIGIN',
            # 'orig_tm_name':'TM GCAS',
            'S_SAMPLING': 'SAMPLING',
            'RELEASE_CRITERIA': 'RELEASE CRITERIA',
            'LOWER_SPECIFICATION_LIMIT': 'LOWER SPECIFICATION LIMIT',
            'LOWER_RRL': 'LOWER RRL',
            'LOWER_TARGET': 'LOWER TARGET',
            'S_TARGET': 'TARGET',
            'UPPER_TARGET': 'UPPER TARGET',
            'UPPER_RRL': 'UPPER RRL',
            'UPPER_SPECIFICATION_LIMIT': 'UPPER SPECIFICATION LIMIT',
            # 'UNIT_OF_MEASURE':'UNIT OF MEASURE',
            # 'REPORT_TO_NEAREST':'REPORT TO NEAREST',
            'PLANT_TESTING_LEVEL': 'PLANT TESTING LEVEL',
            'PLANT_TESTING_RETESTING': 'PLANT TESTING RETESTING',
            'REPORT_TYPE': 'REPORT TYPE',
            'ACTION_REQUIRED': 'ACTION REQUIRED',
            'CRITICALITY_FACTOR': 'CRITICALITY FACTOR',
            'S_TEST_METHOD_SPECIFICS': 'TEST METHOD SPECIFICS',
            'S_BASIS': 'BASIS'
        }

    def tm_transform(self, new_arr, help, site_info, key, units_dict):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: creates a dataframe representing individual test methods from raw enovia data
        # INPUTS:  
        #     new_arr - dataframe of raw enovia data
        #     help - instance of helper_functions class
        #     test - instance of testing class
        #     site_info - instance of site_info class
        #     key - instance of MD Load Key class
        #     units_dict - dictionary for the conversion of enovia units to their LV counterparts
        # OUTPUTS:   
        #     tm_frame - dataframe of enovia test methods
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name                   Date         Reason    Github Commit  
        # Vinith Thamizhazagn    May- 2020   Created   UKN 
        # ---------------------------------------------------------------------------
        # Fields referenced as variables

        tm_origin = 'TEST_METHOD_ORIGIN'
        other_tm_num = 'S_OTHER_TEST_METHOD_NUMBER'

        # Instantiate Test Method Tables
        tm_frame = pd.DataFrame(
            columns=['TestMethodID', 'TestMethodDesc', 'RefKey', 'Department', 'ProductCategoryPlatform',
                     'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
                     'ParameterListDesc', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType', 'InstrumentModel',
                     'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc',
                     'ParameterType', 'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable',
                     'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID',
                     'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat',
                     'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'JoinKey', 'Refsys', 'Category',
                     'S_TEST_METHOD_SPECIFICS'])
        enov_frame = pd.DataFrame(
            columns=['TestMethodID', 'TestMethodDesc', 'RefKey', 'Department', 'ProductCategoryPlatform',
                     'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
                     'ParameterListDesc', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType', 'InstrumentModel',
                     'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc',
                     'ParameterType', 'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable',
                     'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID',
                     'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat',
                     'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'JoinKey', 'Refsys', 'Category',
                     'S_TEST_METHOD_SPECIFICS'])
        comp_frame = pd.DataFrame(
            columns=['TestMethodID', 'TestMethodDesc', 'RefKey', 'Department', 'ProductCategoryPlatform',
                     'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
                     'ParameterListDesc', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType', 'InstrumentModel',
                     'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc',
                     'ParameterType', 'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable',
                     'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID',
                     'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat',
                     'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'JoinKey', 'Refsys', 'Category',
                     'S_TEST_METHOD_SPECIFICS'])
        comp_special_frame = pd.DataFrame(
            columns=['TestMethodID', 'TestMethodDesc', 'RefKey', 'Department', 'ProductCategoryPlatform',
                     'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
                     'ParameterListDesc', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType', 'InstrumentModel',
                     'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc',
                     'ParameterType', 'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable',
                     'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID',
                     'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat',
                     'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'JoinKey', 'Refsys', 'Category',
                     'S_TEST_METHOD_SPECIFICS'])
        other_frame = pd.DataFrame(
            columns=['TestMethodID', 'TestMethodDesc', 'RefKey', 'Department', 'ProductCategoryPlatform',
                     'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
                     'ParameterListDesc', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType', 'InstrumentModel',
                     'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc',
                     'ParameterType', 'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable',
                     'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID',
                     'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat',
                     'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'JoinKey', 'Refsys', 'Category',
                     'S_TEST_METHOD_SPECIFICS'])
        prefix_frame = pd.DataFrame(
            columns=['TestMethodID', 'TestMethodDesc', 'RefKey', 'Department', 'ProductCategoryPlatform',
                     'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
                     'ParameterListDesc', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType', 'InstrumentModel',
                     'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc',
                     'ParameterType', 'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable',
                     'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID',
                     'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat',
                     'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'JoinKey', 'Refsys', 'Category',
                     'S_TEST_METHOD_SPECIFICS'])
        new_arr.fillna('', inplace=True)

        # PG TEST METHODS
        # PG Methods are those methods that contain a Test Method Name in the form of an 8 digit number
        # list of GCAS number to be excluded from enovia frame
        # 64018297 is for supplier
        # 64018298 is for compendia
        # 64018291 is micro enovia included in enov below

        # new_arr_enov = new_arr[new_arr['BAT_DESCRIPTION'].notna()]
        # new_arr_enov2 = new_arr[new_arr['BAT_DESCRIPTION'] != '']

        enovia_reject_list = ['96282807', '64018297', '64018298']
        # Creates dataframe of objects in new_arr to be treated as PG Methods
        enov = new_arr[((new_arr['S_TM_NAME'] != '') & \
                        (new_arr['S_TM_NAME'] != 'None') & \
                        (new_arr['S_TM_NAME'].str.lower() != 'nan') & \
                        (~new_arr['S_TM_NAME'].isin(enovia_reject_list))) | \
                       (new_arr['S_TM_NAME'] == '64018291') | (new_arr['S_TM_NAME'] == '64018290')]
        enov = enov.assign(frame='enov')

        # Perform Test Method field transformations that are unique to PG test methods
        # Create a Test Method ID using the Test Method GCAS and Basic Attribute Description
        enov_frame['TestMethodID'] = enov.apply(
            lambda x: help.enovia_naming(x['S_TM_NAME'], x['BAT_SAP_DESCRIPTION'], x['BAT_DESCRIPTION']), axis=1,
            result_type='reduce')
        enov_frame['TestMethodDesc'] = enov['S_TM_NAME'] + ' (' + enov['S_OTHER_TEST_METHOD_NUMBER'] + ') ' + enov[
            'BAT_DESCRIPTION']
        # Parameter List is same as test method ID
        enov_frame['ParameterListID'] = enov_frame['TestMethodID']
        # Since all records coming from Enovia will be placed in the Reportable parameter list, this variant can be hardcoded to reportable
        # Records of other variants are added in the TEKO and Model Methods portions of the code
        enov_frame['PLVariant'] = 'Reportable'
        enov_frame['ParameterListDesc'] = enov['S_TM_NAME'] + ' ' + enov['BAT_DESCRIPTION'] + ' - ' + enov_frame[
            'PLVariant']
        # S_METHOD_VERSION = 98765432.003
        enov_frame['RefKey'] = enov['S_METHOD_VERSION']
        enov_frame['Refsys'] = 'Enovia'
        # Infer datatype from the presence of limits in the enovia spec data
        enov_frame['DataType'] = enov.apply(lambda x: help.spec_check(x['S_TARGET'],
                                                                      x['LOWER_TARGET'],
                                                                      x['UPPER_TARGET'],
                                                                      x['UPPER_RRL'],
                                                                      x['LOWER_RRL'],
                                                                      x['UPPER_SPECIFICATION_LIMIT'],
                                                                      x['LOWER_SPECIFICATION_LIMIT'],
                                                                      x['UNIT_OF_MEASURE'],
                                                                      x['REPORT_TO_NEAREST']),
                                            axis=1, result_type='reduce')
        # Create the parameter name using primarily the characteristic and characteristic specifics
        # where necessary the test method specifics and release criteria are added as indicated by the the isCharacterDuplicate field

        # if new_arr['S_CHARACTERISTIC'] != 'Particle Size':
        # enov_frame['Parameter_Consumable_Instrument'] = enov['S_CHARACTERISTIC'] + ' ' + enov['S_CHARACTERISTIC_SPECIFICS'] +\
        # (' ' + enov['S_TEST_METHOD_SPECIFICS'] )*enov['isCharacterDuplicate']
        # elif new_arr['S_CHARACTERISTIC'] == 'Particle Size':

        enov_frame['S_TEST_METHOD_SPECIFICS'] = enov['S_TEST_METHOD_SPECIFICS']
        enov_frame['isCharacterDuplicate'] = enov['isCharacterDuplicate']
        enov_frame['Parameter_Consumable_Instrument'] = enov['S_CHARACTERISTIC'] + ' ' + enov[
            'S_CHARACTERISTIC_SPECIFICS']  # + (' ' + enov['S_TEST_METHOD_SPECIFICS'] )*enov['isCharacterDuplicate']
        # enov_frame['Parameter_Consumable_Instrument'] = enov_frame.apply(lambda x: (x['Parameter_Consumable_Instrument']  + ' ' + x['S_TEST_METHOD_SPECIFICS']) if ((x['Parameter_Consumable_Instrument'] = 'Particle size' | x['Parameter_Consumable_Instrument'] = 'Sieve analysis') & x['isCharacterDuplicate'] == True) else x['Parameter_Consumable_Instrument'],axis=1 ,result_type='reduce')

        # Only adds extra columns for duplicates
        enov_frame['ParamSequence'] = enov['S_NO']
        enov_frame['Units'] = enov['UNIT_OF_MEASURE']
        # Convert REPORT_TO_NEAREST to Decimal Place Field
        # 1.0 converts to 0, .1 converts to 1, .01 converts to 2  etc.
        enov_frame['DecimalPlace'] = enov.apply(
            lambda x: '' if x['REPORT_TO_NEAREST'] == '' else 0 if x['REPORT_TO_NEAREST'] == '1.0' else 0 if
            x['REPORT_TO_NEAREST'] == '1' else str(x['REPORT_TO_NEAREST'])[::-1].find('.'), axis=1,
            result_type='reduce')
        # Infers if the reftype should be set to PassFail using the spec information
        # This dropdown list is set for non-numeric parameters
        enov_frame['RefType'] = enov.apply(lambda x: help.spec_reftype(x['S_TARGET'],
                                                                       x['LOWER_TARGET'],
                                                                       x['UPPER_TARGET'],
                                                                       x['UPPER_RRL'],
                                                                       x['LOWER_RRL'],
                                                                       x['UPPER_SPECIFICATION_LIMIT'],
                                                                       x['LOWER_SPECIFICATION_LIMIT'],
                                                                       x['UNIT_OF_MEASURE'],
                                                                       x['REPORT_TO_NEAREST']),
                                           axis=1, result_type='reduce')
        enov_frame['Department'] = enov['FP_SITECODE']
        enov_frame['JoinKey'] = enov['S_GCAS']
        # Unique Identifier used to indicate a unique record from Enovia
        enov_frame['JoinIndex'] = enov['index1']
        enov_frame['isVendorMethod'] = enov['isVendorMethod']
        enov_frame['isInternalMethod'] = enov['isInternalMethod']
        enov_frame['isCharacterStillDuplicate'] = enov['isCharacterStillDuplicate']
        enov_frame['Parameter_Consumable_Instrument'] = np.where((enov['S_CHARACTERISTIC'].str.contains(
            pat='Particle size|Sieve analysis', regex=True) & (enov['isCharacterDuplicate'] == 1)),
                                                                 enov['S_CHARACTERISTIC'] + ' ' + enov[
                                                                     'RELEASE_CRITERIA'] + ' ' + enov[
                                                                     'S_TEST_METHOD_SPECIFICS'],
                                                                 enov['S_CHARACTERISTIC'] + ' ' + enov[
                                                                     'S_CHARACTERISTIC_SPECIFICS'])
        # Flag to indicate this was an Enovia method
        enov_frame['frame'] = 'enov'

        # COMPENDIA TEST METHODS
        # Compendia test methods have specified origins based on the organization they are published by
        # These origins are referenced in the self.site_info.comp_origin_list in site_info.py
        comp = new_arr[((new_arr['TEST_METHOD_ORIGIN'].isin(self.site_info.comp_origin_list)) | (
            new_arr.S_OTHER_TEST_METHOD_NUMBER.isin(self.site_info.comp_origin_list))) & \
                       (new_arr['S_TM_NAME'] != '64018291')]
        comp = comp.assign(frame='comp')
        help.excel(comp, 'comp')
        # Perform Test Method Field transformations that are unique to compendia methods
        comp_frame['TestMethodID'] = comp.apply(lambda x: help.tm_comp_naming(x[tm_origin],
                                                                              x['S_TEST_METHOD_SPECIFICS'],
                                                                              x[other_tm_num],
                                                                              x['S_CHARACTERISTIC'],
                                                                              x['BAP_SAP_DESCRIPTION'],
                                                                              x['S_CHARACTERISTIC_SPECIFICS'],
                                                                              True),
                                                axis=1, result_type='reduce')
        comp_frame['TestMethodDesc'] = comp.apply(lambda x: help.tm_comp_naming(x[tm_origin],
                                                                                x['S_TEST_METHOD_SPECIFICS'],
                                                                                x[other_tm_num],
                                                                                x['S_CHARACTERISTIC'],
                                                                                x['BAP_SAP_DESCRIPTION'],
                                                                                x['S_CHARACTERISTIC_SPECIFICS'],
                                                                                False),
                                                  axis=1, result_type='reduce')
        # Parameter List is same as test method ID
        comp_frame['ParameterListID'] = comp.apply(lambda x: help.tm_comp_naming(x[tm_origin],
                                                                                 x['S_TEST_METHOD_SPECIFICS'],
                                                                                 x[other_tm_num],
                                                                                 x['S_CHARACTERISTIC'],
                                                                                 x['BAP_SAP_DESCRIPTION'],
                                                                                 x['S_CHARACTERISTIC_SPECIFICS'],
                                                                                 True),
                                                   axis=1, result_type='reduce')
        comp_frame['PLVariant'] = 'Reportable'
        comp_frame['RefKey'] = comp.apply(
            lambda x: help.origin_number_combo(x[tm_origin], x[other_tm_num], x['S_TEST_METHOD_SPECIFICS'],
                                               is_id=False), axis=1, result_type='reduce')
        comp_frame['Refsys'] = 'Compendia'
        comp_frame['DataType'] = comp.apply(lambda x: help.spec_check(x['S_TARGET'],
                                                                      x['LOWER_TARGET'],
                                                                      x['UPPER_TARGET'],
                                                                      x['UPPER_RRL'],
                                                                      x['LOWER_RRL'],
                                                                      x['UPPER_SPECIFICATION_LIMIT'],
                                                                      x['LOWER_SPECIFICATION_LIMIT'],
                                                                      x['UNIT_OF_MEASURE'],
                                                                      x['REPORT_TO_NEAREST']),
                                            axis=1, result_type='reduce')

        comp_frame['isCharacterDuplicate'] = comp['isCharacterDuplicate']

        comp_frame['S_TEST_METHOD_SPECIFICS'] = comp['S_TEST_METHOD_SPECIFICS']
        comp_frame['Parameter_Consumable_Instrument'] = comp['S_CHARACTERISTIC'] + ' ' + comp[
            'S_CHARACTERISTIC_SPECIFICS']  # + (' ' + comp['S_TEST_METHOD_SPECIFICS'])*comp['isCharacterDuplicate'] #Only adds extra columns for duplicates
        comp_frame['Parameter_Consumable_Instrument'] = np.where(
            (comp['S_CHARACTERISTIC'].str.contains(pat='Aflatoxin', regex=True) & (comp['isCharacterDuplicate'] == 1)),
            comp['S_CHARACTERISTIC'] + ' ' + comp['S_TEST_METHOD_SPECIFICS'],
            comp['S_CHARACTERISTIC'] + ' ' + comp['S_CHARACTERISTIC_SPECIFICS'])

        # comp_frame['Parameter_Consumable_Instrument'] = comp_frame.apply(lambda x: x['Parameter_Consumable_Instrument'] + ' ' + x['S_TEST_METHOD_SPECIFICS'] if (x['isCharacterDuplicate'] == True & x['Parameter_Consumable_Instrument'] = 'Aflatoxin') else (x['Parameter_Consumable_Instrument']),axis=1 ,result_type='reduce')
        comp_frame['ParamSequence'] = comp['S_NO']
        comp_frame['Units'] = comp['UNIT_OF_MEASURE']
        comp_frame['DecimalPlace'] = comp.apply(
            lambda x: '' if x['REPORT_TO_NEAREST'] == '' else 0 if x['REPORT_TO_NEAREST'] == '1.0'
            else 0 if x['REPORT_TO_NEAREST'] == '1' else str(x['REPORT_TO_NEAREST'])[::-1].find('.'), axis=1,
            result_type='reduce')
        comp_frame['RefType'] = comp.apply(lambda x: help.spec_reftype(x['S_TARGET'],
                                                                       x['LOWER_TARGET'],
                                                                       x['UPPER_TARGET'],
                                                                       x['UPPER_RRL'],
                                                                       x['LOWER_RRL'],
                                                                       x['UPPER_SPECIFICATION_LIMIT'],
                                                                       x['LOWER_SPECIFICATION_LIMIT'],
                                                                       x['UNIT_OF_MEASURE'],
                                                                       x['REPORT_TO_NEAREST']),
                                           axis=1, result_type='reduce')
        comp_frame['Department'] = comp['FP_SITECODE']
        comp_frame['JoinKey'] = comp['S_GCAS']
        comp_frame['JoinIndex'] = comp['index1']
        comp_frame['isVendorMethod'] = comp['isVendorMethod']
        comp_frame['isInternalMethod'] = comp['isInternalMethod']
        comp_frame['isCharacterStillDuplicate'] = comp['isCharacterStillDuplicate']
        comp_frame['frame'] = 'comp'
        help.excel(comp_frame , 'comp_frame')
        # COMP SPECIAL CATCHES USP WITH BLANK TEST METHOD ORIGIN
        # These methods will be assumed to be of the origin 'USP'
        # comp_special = new_arr[((new_arr['TEST_METHOD_ORIGIN'] == 'None') | (new_arr['TEST_METHOD_ORIGIN'] == '')) & (new_arr['S_TM_NAME'] == '64018298')]
        comp_special = new_arr[(new_arr['S_TM_NAME'] == '64018298') & \
                               ((~new_arr['TEST_METHOD_ORIGIN'].isin(self.site_info.comp_origin_list)) & \
                                (~new_arr.S_OTHER_TEST_METHOD_NUMBER.isin(self.site_info.comp_origin_list)))]
        comp_special['frame'] = 'comp special'

        # Comp special test method recieve similar transformations to the other compendia test methods
        comp_special_frame['TestMethodID'] = comp_special.apply(lambda x: help.tm_comp_naming('USP',
                                                                                              x[
                                                                                                  'S_TEST_METHOD_SPECIFICS'],
                                                                                              x[other_tm_num],
                                                                                              x['S_CHARACTERISTIC'],
                                                                                              x['BAP_SAP_DESCRIPTION'],
                                                                                              x[
                                                                                                  'S_CHARACTERISTIC_SPECIFICS'],
                                                                                              True), axis=1,
                                                                result_type='reduce')
        comp_special_frame['TestMethodDesc'] = comp_special.apply(lambda x: help.tm_comp_naming('USP',
                                                                                                x[
                                                                                                    'S_TEST_METHOD_SPECIFICS'],
                                                                                                x[other_tm_num],
                                                                                                x['S_CHARACTERISTIC'],
                                                                                                x[
                                                                                                    'BAP_SAP_DESCRIPTION'],
                                                                                                x[
                                                                                                    'S_CHARACTERISTIC_SPECIFICS'],
                                                                                                False), axis=1,
                                                                  result_type='reduce')
        comp_special_frame['ParameterListID'] = comp_special.apply(lambda x: help.tm_comp_naming('USP',
                                                                                                 x[
                                                                                                     'S_TEST_METHOD_SPECIFICS'],
                                                                                                 x[other_tm_num],
                                                                                                 x['S_CHARACTERISTIC'],
                                                                                                 x[
                                                                                                     'BAP_SAP_DESCRIPTION'],
                                                                                                 x[
                                                                                                     'S_CHARACTERISTIC_SPECIFICS'],
                                                                                                 True), axis=1,
                                                                   result_type='reduce')
        comp_special_frame['PLVariant'] = 'Reportable'
        # USP is the assumed arigin
        comp_special_frame['RefKey'] = 'USP' + ' ' + comp_special[other_tm_num]
        comp_special_frame['Refsys'] = 'Compendia'
        comp_special_frame['DataType'] = comp_special.apply(lambda x: help.spec_check(x['S_TARGET'],
                                                                                      x['LOWER_TARGET'],
                                                                                      x['UPPER_TARGET'],
                                                                                      x['UPPER_RRL'],
                                                                                      x['LOWER_RRL'],
                                                                                      x['UPPER_SPECIFICATION_LIMIT'],
                                                                                      x['LOWER_SPECIFICATION_LIMIT'],
                                                                                      x['UNIT_OF_MEASURE'],
                                                                                      x['REPORT_TO_NEAREST']),
                                                            axis=1, result_type='reduce')
        comp_special_frame['isCharacterDuplicate'] = comp_special['isCharacterDuplicate']
        comp_special_frame['S_TEST_METHOD_SPECIFICS'] = comp_special['S_TEST_METHOD_SPECIFICS']
        comp_special_frame['Parameter_Consumable_Instrument'] = comp_special['S_CHARACTERISTIC'] + ' ' + comp_special[
            'S_CHARACTERISTIC_SPECIFICS']
        # comp_special_frame['Parameter_Consumable_Instrument'] = comp_special_frame.apply(lambda x: x['Parameter_Consumable_Instrument'] if x['isCharacterDuplicate'] == False else (x['Parameter_Consumable_Instrument'] + ' ' + x['S_TEST_METHOD_SPECIFICS']),axis=1 ,result_type='reduce')
        comp_special_frame['ParamSequence'] = comp_special['S_NO']
        comp_special_frame['Units'] = comp_special['UNIT_OF_MEASURE']
        comp_special_frame['DecimalPlace'] = comp_special.apply(
            lambda x: '' if x['REPORT_TO_NEAREST'] == '' else 0 if x['REPORT_TO_NEAREST'] == '1.0' else 0 if x[
                                                                                                                 'REPORT_TO_NEAREST'] == '1' else str(
                x['REPORT_TO_NEAREST'])[::-1].find('.'), axis=1, result_type='reduce')
        comp_special_frame['RefType'] = comp_special.apply(lambda x: help.spec_reftype(x['S_TARGET'],
                                                                                       x['LOWER_TARGET'],
                                                                                       x['UPPER_TARGET'],
                                                                                       x['UPPER_RRL'],
                                                                                       x['LOWER_RRL'],
                                                                                       x['UPPER_SPECIFICATION_LIMIT'],
                                                                                       x['LOWER_SPECIFICATION_LIMIT'],
                                                                                       x['UNIT_OF_MEASURE'],
                                                                                       x['REPORT_TO_NEAREST']),
                                                           axis=1, result_type='reduce')
        comp_special_frame['Department'] = comp_special['FP_SITECODE']
        comp_special_frame['JoinKey'] = comp_special['S_GCAS']
        comp_special_frame['JoinIndex'] = comp_special['index1']
        comp_special_frame['isVendorMethod'] = comp_special['isVendorMethod']
        comp_special_frame['isInternalMethod'] = comp_special['isInternalMethod']
        comp_special_frame['isCharacterStillDuplicate'] = comp_special['isCharacterStillDuplicate']
        comp_special_frame['frame'] = 'comp special'

        # OTHER TEST METHODS
        # Methods in the "Other" Category do not fit into the enovia and compendia categories.
        # These are typically supplier or manufacturer methods. You can see the different types of methods in the other_tm_naming function in helper_functions.py
        other = new_arr[((new_arr.S_TM_NAME == '') | \
                         (new_arr['S_TM_NAME'] == 'None') | \
                         (new_arr['S_TM_NAME'].str.lower() == 'nan') | \
                         (new_arr['S_TM_NAME'] == '64018297')) & \
                        (new_arr['S_TM_NAME'] != '64018298') & \
                        ((~new_arr.TEST_METHOD_ORIGIN.isin(self.site_info.comp_origin_list)) & \
                         (~new_arr.S_OTHER_TEST_METHOD_NUMBER.isin(self.site_info.comp_origin_list)) & \
                         (~new_arr.TEST_METHOD_ORIGIN.isin(self.site_info.prefix_origin_list)) & \
                         (~new_arr.S_OTHER_TEST_METHOD_NUMBER.isin(self.site_info.prefix_origin_list)))]

        other = other.assign(frame='other')

        # Perform Test Method fields transformations specified for "other" methods
        other_frame['TestMethodID'] = other.apply(
            lambda x: help.other_tm_naming(x['S_CHARACTERISTIC'], x['S_CHARACTERISTIC_SPECIFICS'],
                                           x['S_TEST_METHOD_SPECIFICS'], x['S_OTHER_TEST_METHOD_NUMBER']), axis=1,
            result_type='reduce')
        other_frame['TestMethodDesc'] = other_frame['TestMethodID']
        other_frame['ParameterListID'] = other_frame['TestMethodID']
        other_frame['PLVariant'] = 'Reportable'
        other_frame['RefKey'] = other[other_tm_num]
        other_frame['Refsys'] = other[tm_origin]
        other_frame['DataType'] = other.apply(lambda x: help.spec_check(x['S_TARGET'],
                                                                        x['LOWER_TARGET'],
                                                                        x['UPPER_TARGET'],
                                                                        x['UPPER_RRL'],
                                                                        x['LOWER_RRL'],
                                                                        x['UPPER_SPECIFICATION_LIMIT'],
                                                                        x['LOWER_SPECIFICATION_LIMIT'],
                                                                        x['UNIT_OF_MEASURE'],
                                                                        x['REPORT_TO_NEAREST']),
                                              axis=1, result_type='reduce')
        other_frame['Parameter_Consumable_Instrument'] = other['S_CHARACTERISTIC'] + ' ' + other[
            'S_CHARACTERISTIC_SPECIFICS']  # +(' ' + other['S_TEST_METHOD_SPECIFICS'])*other['isCharacterDuplicate'] # only applies to duplicate characteristics
        other_frame['ParamSequence'] = other['S_NO']
        other_frame['Units'] = other['UNIT_OF_MEASURE']
        other_frame['DecimalPlace'] = other.apply(
            lambda x: '' if x['REPORT_TO_NEAREST'] == '' else 0 if x['REPORT_TO_NEAREST'] == '1.0' else 0 if x[
                                                                                                                 'REPORT_TO_NEAREST'] == '1' else str(
                x['REPORT_TO_NEAREST'])[::-1].find('.'), axis=1, result_type='reduce')
        other_frame['RefType'] = other.apply(lambda x: help.spec_reftype(x['S_TARGET'],
                                                                         x['LOWER_TARGET'],
                                                                         x['UPPER_TARGET'],
                                                                         x['UPPER_RRL'],
                                                                         x['LOWER_RRL'],
                                                                         x['UPPER_SPECIFICATION_LIMIT'],
                                                                         x['LOWER_SPECIFICATION_LIMIT'],
                                                                         x['UNIT_OF_MEASURE'],
                                                                         x['REPORT_TO_NEAREST']),
                                             axis=1, result_type='reduce')
        other_frame['Department'] = other['FP_SITECODE']
        other_frame['JoinKey'] = other['S_GCAS']
        other_frame['JoinIndex'] = other['index1']
        other_frame['isVendorMethod'] = other['isVendorMethod']
        other_frame['isInternalMethod'] = other['isInternalMethod']
        other_frame['isCharacterDuplicate'] = other['isCharacterDuplicate']
        other_frame['isCharacterStillDuplicate'] = other['isCharacterStillDuplicate']
        other_frame['frame'] = 'other'

        # PREFIX TEST METHODS
        # Methods in the "Prefix" category have a method indication prefix, but are not compendials (ASTM, ISO).
        prefix = new_arr[((new_arr.TEST_METHOD_ORIGIN.isin(self.site_info.prefix_origin_list)) | \
                          (new_arr.S_OTHER_TEST_METHOD_NUMBER.isin(self.site_info.prefix_origin_list)))]
        prefix = prefix.assign(frame='prefix')
        # Perform Test Method Field transformations that are unique to prefix (not compendia) methods
        prefix_frame['TestMethodID'] = prefix.apply(lambda x: help.tm_prefix_naming(x[tm_origin],
                                                                                    x['S_TEST_METHOD_SPECIFICS'],
                                                                                    x[other_tm_num],
                                                                                    x['S_CHARACTERISTIC'],
                                                                                    x['S_CHARACTERISTIC_SPECIFICS'],
                                                                                    True),
                                                    axis=1, result_type='reduce')
        prefix_frame['TestMethodDesc'] = prefix.apply(lambda x: help.tm_prefix_naming(x[tm_origin],
                                                                                      x['S_TEST_METHOD_SPECIFICS'],
                                                                                      x[other_tm_num],
                                                                                      x['S_CHARACTERISTIC'],
                                                                                      x['S_CHARACTERISTIC_SPECIFICS'],
                                                                                      False),
                                                      axis=1, result_type='reduce')
        # Parameter List is same as test method ID
        prefix_frame['ParameterListID'] = prefix.apply(lambda x: help.tm_prefix_naming(x[tm_origin],
                                                                                       x['S_TEST_METHOD_SPECIFICS'],
                                                                                       x[other_tm_num],
                                                                                       x['S_CHARACTERISTIC'],
                                                                                       x['S_CHARACTERISTIC_SPECIFICS'],
                                                                                       True),
                                                       axis=1, result_type='reduce')
        prefix_frame['PLVariant'] = 'Reportable'
        prefix_frame['RefKey'] = prefix.apply(
            lambda x: help.origin_number_combo(x[tm_origin], x[other_tm_num], x['S_TEST_METHOD_SPECIFICS'],
                                               is_id=False), axis=1, result_type='reduce')
        prefix_frame['Refsys'] = prefix.apply(lambda x: help.prefix_refsys(x[tm_origin], x[other_tm_num]), axis=1,
                                              result_type='reduce')
        prefix_frame['DataType'] = prefix.apply(lambda x: help.spec_check(x['S_TARGET'],
                                                                          x['LOWER_TARGET'],
                                                                          x['UPPER_TARGET'],
                                                                          x['UPPER_RRL'],
                                                                          x['LOWER_RRL'],
                                                                          x['UPPER_SPECIFICATION_LIMIT'],
                                                                          x['LOWER_SPECIFICATION_LIMIT'],
                                                                          x['UNIT_OF_MEASURE'],
                                                                          x['REPORT_TO_NEAREST']),
                                                axis=1, result_type='reduce')
        prefix_frame['Parameter_Consumable_Instrument'] = prefix['S_CHARACTERISTIC'] + ' ' + prefix[
            'S_CHARACTERISTIC_SPECIFICS']
        # (' ' + prefix['S_TEST_METHOD_SPECIFICS'])*prefix['isCharacterDuplicate']
        # (' ' + prefix['RELEASE_CRITERIA'])*prefix['isCharacterStillDuplicate']
        # Only adds extra columns for duplicates
        prefix_frame['ParamSequence'] = prefix['S_NO']
        prefix_frame['Units'] = prefix['UNIT_OF_MEASURE']
        prefix_frame['DecimalPlace'] = prefix.apply(
            lambda x: '' if x['REPORT_TO_NEAREST'] == '' else 0 if x['REPORT_TO_NEAREST'] == '1.0'
            else 0 if x['REPORT_TO_NEAREST'] == '1' else str(x['REPORT_TO_NEAREST'])[::-1].find('.'), axis=1,
            result_type='reduce')
        prefix_frame['RefType'] = prefix.apply(lambda x: help.spec_reftype(x['S_TARGET'],
                                                                           x['LOWER_TARGET'],
                                                                           x['UPPER_TARGET'],
                                                                           x['UPPER_RRL'],
                                                                           x['LOWER_RRL'],
                                                                           x['UPPER_SPECIFICATION_LIMIT'],
                                                                           x['LOWER_SPECIFICATION_LIMIT'],
                                                                           x['UNIT_OF_MEASURE'],
                                                                           x['REPORT_TO_NEAREST']),
                                               axis=1, result_type='reduce')
        prefix_frame['Department'] = prefix['FP_SITECODE']
        prefix_frame['JoinKey'] = prefix['S_GCAS']
        prefix_frame['JoinIndex'] = prefix['index1']
        prefix_frame['isVendorMethod'] = prefix['isVendorMethod']
        prefix_frame['isInternalMethod'] = prefix['isInternalMethod']
        prefix_frame['isCharacterDuplicate'] = prefix['isCharacterDuplicate']
        prefix_frame['isCharacterStillDuplicate'] = prefix['isCharacterStillDuplicate']
        prefix_frame['frame'] = 'prefix'

        # _append FRAMES TO CREATE TEST METHOD FRAME
        tm_frame = tm_frame._append([enov_frame, comp_frame, comp_special_frame, other_frame, prefix_frame],
                                    ignore_index=True)
        tm_frame = tm_frame.drop(['S_TEST_METHOD_SPECIFICS'], axis=1)
        tm_frame['orig_datatype'] = tm_frame['DataType']

        # TESTING FOR DUPLICATES AND DROPPED ROWS
        self.test_duplicates_and_lost(new_arr, enov, comp, comp_special, other, prefix, help)

        # APPLY UNIVERSAL FIELDS TO THE TEST METHODS
        tm_frame['Cancellable'] = 'Y'
        tm_frame['Modifiable'] = 'N'

        # DECIMAL MAXING
        # casts all decimals as the maximum decimal applied to a tm of the same tm id and parameterlist id
        tm_frame = self.decimal_max(tm_frame)

        # UNITS UNIFORMITY
        # casts all units as the most common unit applied to tm of the same tm id and parameterlist id
        tm_frame = self.units_uniformity(tm_frame, units_dict)

        # Perform General cleaning on special characters processed unusually
        tm_frame = self.general_cleaning_script(tm_frame)
        # PERFORM ABBREVIATIONS INTELLIGENT TRIMMING 5-27
        # maximum for ID's allowed is 40, 80 for descriptions
        max_id_len = 40 - len(site_info.tm_version)
        max_desc_len = 80 - len(site_info.tm_version)

        # PERFORM TITLE CASING
        tm_frame['TestMethodID'] = tm_frame.apply(lambda x: help.titleCase(x.TestMethodID, site_info, help), axis=1,
                                                  result_type='reduce')
        tm_frame['TestMethodDesc'] = tm_frame.apply(lambda x: help.titleCase(x.TestMethodDesc, site_info, help), axis=1,
                                                    result_type='reduce')
        tm_frame['ParameterListID'] = tm_frame.apply(lambda x: help.titleCase(x.ParameterListID, site_info, help),
                                                     axis=1, result_type='reduce')
        tm_frame['Parameter_Consumable_Instrument'] = tm_frame.apply(
            lambda x: help.titleCase(x.Parameter_Consumable_Instrument, site_info, help), axis=1, result_type='reduce')

        # PERFORM COLUMN CLEANING
        tm_frame['TestMethodID'] = help.column_cleaner(site_info.cleaning, tm_frame, 'TestMethodID')
        tm_frame['TestMethodDesc'] = help.column_cleaner(site_info.cleaning, tm_frame, 'TestMethodDesc')
        tm_frame['ParameterListID'] = help.column_cleaner(site_info.cleaning, tm_frame, 'ParameterListID')
        tm_frame['Parameter_Consumable_Instrument'] = help.column_cleaner(site_info.cleaning, tm_frame,
                                                                          'Parameter_Consumable_Instrument')

        # Will be saved for matching value, move around according to how general or specific the tm name should be saved
        tm_frame['GeneratedTMID'] = tm_frame['TestMethodID']

        tm_frame['TestMethodID'] = help.column_abbreviator_driver(site_info.abbreviations, tm_frame['TestMethodID'],
                                                                  max_id_len)
        tm_frame['TestMethodDesc'] = help.column_abbreviator_driver(site_info.abbreviations, tm_frame['TestMethodDesc'],
                                                                    max_desc_len)
        tm_frame['ParameterListID'] = help.column_abbreviator_driver(site_info.abbreviations,
                                                                     tm_frame['ParameterListID'], max_id_len)
        tm_frame['Parameter_Consumable_Instrument'] = help.column_abbreviator_driver(site_info.abbreviations, tm_frame[
            'Parameter_Consumable_Instrument'], max_desc_len)
        # truncating fields to load capability's string length
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.slice(0, max_id_len)
        tm_frame['TestMethodDesc'] = tm_frame['TestMethodDesc'].str.slice(0, max_desc_len)
        tm_frame['ParameterListID'] = tm_frame['ParameterListID'].str.slice(0, max_id_len)
        tm_frame['SuggestedParameter'] = tm_frame['Parameter_Consumable_Instrument']
        tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].str.slice(0, 40)

        tm_frame = tm_frame.merge(new_arr[['S_GCAS', 'index1', 'BAP_TYPE', 'BAP_SAP_DESCRIPTION', 'S_TM_NAME',
                                           'isMicroMethod', 'REFERENCE_NAME', 'REFERENCE_REVISION']],
                                  left_on=['JoinKey', 'JoinIndex'], right_on=['S_GCAS', 'index1'], how='inner')
        tm_frame = tm_frame.fillna('')
        tm_frame['JoinIndex'] = tm_frame['JoinIndex'].astype('Int64')
        tm_frame.rename(columns={'BAP_TYPE': 'PART_TYPE',
                                 'BAP_SAP_DESCRIPTION': 'PART_DESC', 'S_TM_NAME': 'tm_gcas',
                                 'isMicroMethod': 'MicroMethod', 'REFERENCE_NAME': 'MASTER_GCAS',
                                 'REFERENCE_REVISION': 'MASTER_VERSION'}, inplace=True)

        tm_frame = tm_frame.drop(columns=['S_GCAS', 'index1'])

        return tm_frame

    def decimal_max(self, tm_frame):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: converts all decimal places for test method parameter list combos to the decimal place that is the highest
        # INPUTS:
        #     tm_frame - intermediate dataframe of enovia test methods
        # OUTPUTS:
        #     tm_frame - now with decimals updated
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    Jun- 2020   Created    UKN
        # ---------------------------------------------------------------------------
        tm_frame_decimals = tm_frame[tm_frame['DecimalPlace'] != '']  # only target those decimals containing numbers
        tm_frame_no_decimals = tm_frame[tm_frame['DecimalPlace'] == '']  # opposite filter
        # apply max accross all fields sharing testmethod id and paramterlist id
        # tm_frame_decimals['DecimalPlace'] = tm_frame_decimals.groupby(['TestMethodID','ParameterListID'])['DecimalPlace'].transform('max')
        tm_frame_decimals.loc[:, 'DecimalPlace'] = tm_frame_decimals.groupby(['TestMethodID', 'ParameterListID'])[
            'DecimalPlace'].transform('max')

        # join tables
        tm_frame = pd.concat([tm_frame_decimals, tm_frame_no_decimals])
        return tm_frame

    def test_duplicates_and_lost(self, new_arr, enov, comp, comp_special, other, prefix, help):
        # Outputs 2 dataframes that indicate what data is being lost or duplicated in the test method transformation process
        new_arr_check = pd.concat([enov, comp, comp_special, other, prefix])
        new_arr_lost = new_arr[~new_arr.index.isin(new_arr_check.index)]
        # help.excel = (new_arr_lost,'new_arr_lost')
        new_arr_add = new_arr_check[new_arr_check.index.duplicated(keep=False)]
        # help.excel = (new_arr_add,'new_arr_add')

    def general_cleaning_script(self, tm_frame):
        # This function contains a number of exceptions that are handled for the input of special characters from the extracts
        # extra spaces and ampersand removal
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].replace('\s+', ' ', regex=True)
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.strip()
        tm_frame['TestMethodDesc'] = tm_frame['TestMethodDesc'].replace('\s+', ' ', regex=True)
        tm_frame['TestMethodDesc'] = tm_frame['TestMethodDesc'].str.strip()
        tm_frame['ParameterListID'] = tm_frame['ParameterListID'].replace('\s+', ' ', regex=True)
        tm_frame['ParameterListID'] = tm_frame['ParameterListID'].str.strip()
        tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].replace('\s+', ' ',
                                                                                                          regex=True)
        tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].str.strip()
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.replace('&amp;', 'and')
        tm_frame['TestMethodDesc'] = tm_frame['TestMethodDesc'].str.replace('&amp;', 'and')
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.replace('&', ' and ')
        tm_frame['TestMethodDesc'] = tm_frame['TestMethodDesc'].str.replace('&', ' and ')
        tm_frame['ParameterListID'] = tm_frame['ParameterListID'].str.replace('&amp;', 'and')
        tm_frame['ParameterListID'] = tm_frame['ParameterListID'].str.replace('&', ' and ')
        tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].str.replace('&amp;',
                                                                                                              'and')
        tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].str.replace('&',
                                                                                                              ' and ')
        tm_frame['ParameterListDesc'] = tm_frame['ParameterListDesc'].str.replace('&amp;', 'and')
        tm_frame['ParameterListDesc'] = tm_frame['ParameterListDesc'].str.replace('&', ' and ')
        return tm_frame

    def test_method_version(self, tm_match_frame, product_api_call_list):
        for i in product_api_call_list:
            if i["curTstMethodVersion"]:
                return 'C'
            else:
                return tm_match_frame['WORKITEMVERSIONID']

    def tm_sm_transform(self, tm_match_frame, product_api_call_list, help):
        '''
        Takes the input matching data for test methods and reformats it to align with
         the format of the not matched data.
        This includes renaming fields as well as assigning method data from the destination db to
         values typically populated by the tool.
        NOTE: We do not use descriptions from the destination due to their irregularity.
        '''
        rename_dict = {
            'VARIANTID': 'PLVariant',
            'PARAMTYPE': 'ParameterType',
            'DATATYPES': 'DataType',
            'PARAMID': 'Parameter_Consumable_Instrument',
            'ENTRYREFTYPEID': 'RefType'}
        tm_match_frame = tm_match_frame.rename(columns=rename_dict)
        if len(tm_match_frame) > 0:
            tm_match_frame['TestMethodID'] = tm_match_frame['WORKITEMID']
            tm_match_frame['TestMethodVersionID'] = self.test_method_version(tm_match_frame, product_api_call_list)
            tm_match_frame['ParameterListID'] = tm_match_frame['PARAMLISTID']
            tm_match_frame['ParamListVersionID'] = tm_match_frame['PARAMLISTVERSIONID']
            tm_match_frame['TestMethodDesc'] = tm_match_frame['TestMethodID']
            tm_match_frame['ParameterListDesc'] = tm_match_frame['ParameterListID']
        return tm_match_frame

    def tm_merge(self, tm_frame, tm_frame_sm, help):
        tm_frame_merged = pd.merge(tm_frame, tm_frame_sm[
            ['TestMethodID', 'TestMethodDesc', 'RefType', 'Parameter_Consumable_Instrument', 'PLVariant',
             'ParameterType', 'ParameterListID', 'ParameterListDesc', 'JoinKey', 'JoinIndex', 'match_bool']],
                                   how='outer', left_on=['JoinKey', 'JoinIndex'], right_on=['JoinKey', 'JoinIndex'])
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'TestMethodID')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'TestMethodDesc')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'RefType')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterListID')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterListDesc')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'Parameter_Consumable_Instrument')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterType')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'PLVariant')
        return tm_frame_merged

    def tm_merge_remove(self, tm_frame, tm_frame_sm, help):
        tm_frame_merged = pd.merge(tm_frame, tm_frame_sm[
            ['TestMethodID', 'TestMethodDesc', 'RefType', 'Parameter_Consumable_Instrument', 'PLVariant',
             'ParameterType', 'ParameterListID', 'ParameterListDesc', 'JoinKey', 'JoinIndex']], how='outer',
                                   left_on=['JoinKey', 'JoinIndex'], right_on=['JoinKey', 'JoinIndex'])
        tm_frame_merged = help.merge_eliminate(tm_frame_merged, 'TestMethodID')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'TestMethodDesc')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'RefType')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterListID')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterListDesc')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'Parameter_Consumable_Instrument')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterType')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'PLVariant')
        return tm_frame_merged

    # MODEL MATCHING FUNCTIONS FORMATTED FOR PY FILES
    # Explodes dataframe on two columns
    # I cannot explain how this works - PB
    def explode(self, df, lst_cols, fill_value=''):
        # make sure `lst_cols` is a list
        if lst_cols and not isinstance(lst_cols, list):
            lst_cols = [lst_cols]
        # all columns except `lst_cols`
        idx_cols = df.columns.difference(lst_cols)

        # calculate lengths of lists
        lens = df[lst_cols[0]].str.len()

        if (lens > 0).all():
            # ALL lists in cells aren't empty
            return pd.DataFrame({
                col: np.repeat(df[col].values, df[lst_cols[0]].str.len())
                for col in idx_cols
            }).assign(**{col: np.concatenate(df[col].values) for col in lst_cols}) \
                       .loc[:, df.columns]
        else:
            # at least one list in cells is empty
            return pd.DataFrame({
                col: np.repeat(df[col].values, df[lst_cols[0]].str.len())
                for col in idx_cols
            }).assign(**{col: np.concatenate(df[col].values) for col in lst_cols}) \
                       ._append(df.loc[lens == 0, idx_cols]).fillna(fill_value) \
                       .loc[:, df.columns]

    # Inner merge on two columns containing Regex
    def inner_merge_regex(self, df1, df2, left_on, right_on):
        # left on should have the regex characters
        # find indicies where regex matches
        idx = [(i, j) for i, r in enumerate(df1[left_on]) for j, v in enumerate(df2[right_on]) if
               re.match(r.lower(), v.lower(), re.IGNORECASE)]
        # check for no matches
        if len(idx) == 0:
            # return empty data frame
            return pd.DataFrame(columns=df1.columns.append(df2.columns))
        # unpack tuple
        df1_idx, df2_idx = zip(*idx)
        # reset index and join dataframes
        t = df1.iloc[list(df1_idx)].reset_index(drop=True)
        t1 = df2.iloc[list(df2_idx)].reset_index(drop=True)
        return pd.concat([t, t1], axis=1)


    def prime_key_prepper(self, source_data, model_methods):
        # PREPARE PRIME KEY MATCHING
        model_methods['WORKITEMDESCARRAY'] = model_methods['WORKITEMDESC'].str.split(',')
        # create prime keyword for joining
        model_methods.loc[:, 'KeyPrime'] = model_methods.WORKITEMDESCARRAY.map(lambda x: x[0])
        # make keyprime suitable for regex contains
        model_methods['KeyPrime'] = model_methods['KeyPrime'].str.strip()
        model_methods['regex'] = ".* " + model_methods['KeyPrime'] + " .*"
        # concatenates all fields we will be searching for keywords in
        source_data['ID_Info'] = ' ' + source_data['BAT_SAP_DESCRIPTION'] + ' ' + source_data[
            'S_TEST_METHOD_SPECIFICS'] + ' ' + source_data['S_CHARACTERISTIC'] + ' '
        return source_data, model_methods

    def remove_unwanted_key_words(self, input_frame):
        # removes (A) words and their commas from workitem desc in model methods
        input_frame['WORKITEMDESC'] = input_frame.apply(lambda x: re.sub(r'[\,] [\(]\D[\)]', '', x['WORKITEMDESC']),
                                                        axis=1, result_type='reduce')
        return input_frame

    def multi_word_matching(self, input_frame):
        # takes in a dataframe that is model methods and test methods joined on the first keyword
        # returns only those that match on multiple keywords OR only have one keyword in the model

        # creates necessary regex columns needed for match
        if len(input_frame) > 0:
            input_frame = self.secondary_keys_prepper(input_frame)
            # define columns that consitute a unique tm or mm
            source_unique_cols = ['JoinIndex', 'JoinKey']
            model_unique_cols = ['WORKITEMID', 'WORKITEMDESC', 'PARAMID', 'ModelIndex']
            # group by with sum for re.match
            # creates column WORKITEMDESCARRAY_REGEX_MATCH_gb that states number of matched keywords
            input_frame = input_frame.join(
                input_frame.groupby(source_unique_cols + model_unique_cols)['WORKITEMDESCARRAY_REGEX_MATCH'].agg(sum),
                on=source_unique_cols + model_unique_cols, rsuffix='_gb')
            # create column with number of keywords for the model method
            input_frame['NumKeywords'] = input_frame['WORKITEMDESCARRAY'].str.len()
            # Apply filter stated at top of this method
            # returns only those that match on multiple keywords OR only have one keyword in the model
            output_frame = input_frame.loc[
                (input_frame['NumKeywords'] < 2) | (input_frame['WORKITEMDESCARRAY_REGEX_MATCH_gb'] > 1)]
            output_frame = output_frame.drop(
                ['WORKITEMDESCARRAY_REGEX_MATCH_gb', 'WORKITEMDESCARRAY_REGEX', 'PriorityPoints',
                 'WORKITEMDESCARRAY_REGEX_MATCH'], axis=1)
        else:
            return input_frame

        return output_frame

    def has_list(self, x):
        return any(isinstance(i, list) for i in x)

    def has_array(self, x):
        return any(isinstance(i, np.ndarray) for i in x)

    def drop_duplicates_ignore_lists(self, dataframe):
        # find list columns to exclude from duplicates drop
        list_columns = dataframe.columns[dataframe.apply(self.has_list)].tolist() + dataframe.columns[
            dataframe.apply(self.has_array)].tolist()
        # drop duplicates
        dataframe = dataframe.drop_duplicates(subset=dataframe.columns.difference(list_columns))
        return dataframe

    # drops duplicates and finds test methods in source missing from matched_methods
    def no_match_finder(self, source_data, matched_methods):
        matched_methods = self.drop_duplicates_ignore_lists(matched_methods)
        # find those without a match on the unique keys
        # no_match_frame = source_data[~(source_data['JoinKey'].isin(matched_methods['JoinKey']) * source_data['JoinIndex'].isin(matched_methods['JoinIndex']))]
        no_match_frame = source_data[~(source_data['JoinIndex'].astype(str) + source_data['JoinKey'].astype(str)).isin(
            matched_methods['JoinIndex'].astype(str) + matched_methods['JoinKey'].astype(str))]
        return no_match_frame, matched_methods

    def parameter_match_prepper(self, source_data, model_methods, key_prime_match):
        # split dataframe in source and mm info
        key_prime_match_source = key_prime_match[source_data.columns]
        key_prime_match_mm = key_prime_match[model_methods.columns]
        key_prime_match_mm['JoinIndex_mm'] = key_prime_match['JoinIndex']
        key_prime_match_mm['JoinKey_mm'] = key_prime_match['JoinKey']

        # prepare regex column
        key_prime_match_source['S_CHARACTERISTIC_REGEX'] = ".* " + key_prime_match_source[
            'S_CHARACTERISTIC'].str.strip() + " .*"
        # prepare paramID
        key_prime_match_mm['PARAMID'] = " " + key_prime_match_mm['PARAMID'].str.strip() + " "

        # you need to run this through one test method at a time
        key_prime_match_source_list = list(
            dict(tuple(key_prime_match_source.groupby(['JoinIndex', 'JoinKey']))).values())
        key_prime_match_mm_list = list(dict(tuple(key_prime_match_mm.groupby(['JoinIndex_mm', 'JoinKey_mm']))).values())
        return key_prime_match_source_list, key_prime_match_mm_list

    def single_match_finder(self, dataframe, unique_source_keys, unique_match_key):
        # discern if one unique_source_keys combo matches with a single distinct unique_match_key column
        # if it does, returns to single_match_frame
        # if it matches to multiple, return to multiple_match_frame
        # pass over if empty
        if len(dataframe) == 0:
            return dataframe, dataframe
        else:
            # creates list of distinct unique match keys for each unique source key, in a column "unique"
            unique_counts = dataframe.groupby(unique_source_keys, as_index=False)[unique_match_key].agg(['unique'])
            # attaches that "unique" column to the input dataframe
            dataframe = pd.merge(dataframe, unique_counts, left_on=unique_source_keys, right_on=unique_source_keys,
                                 how='left')
            # finds the length of the list of distinct values
            dataframe['unique_count'] = dataframe['unique'].str.len()
            # sepertes by count into single and multiple
            single_match_frame = dataframe[dataframe['unique_count'] <= 1]
            multiple_match_frame = dataframe[dataframe['unique_count'] > 1]
            return single_match_frame.drop(['unique_count', 'unique'], axis=1,
                                           result_type='reduce'), multiple_match_frame.drop(
                ['unique_count', 'unique'], axis=1)

    def secondary_keys_main(self, param_match):
        # SECONDARY KEY MATCHING SCRIPT
        # FIND SINGLE MATCHES
        unique_source_keys = ['JoinIndex', 'JoinKey']
        single_param_match_frame, multiple_param_match_frame = self.single_match_finder(param_match, unique_source_keys,
                                                                                        'WORKITEMID')

        # checks if any multiple matches were found
        if len(multiple_param_match_frame) > 0:
            # PREPARE SECONDARY KEY PRIORITIZATION
            sec_key_match_frame = self.secondary_keys_prepper(multiple_param_match_frame)
            # PERFORM SECONDARY KEY PRIORITIZATION
            sec_key_match_frame = self.secondary_keys_matcher(sec_key_match_frame)
            # FIND SINGLE MATCHES
            single_sec_key_match_frame, multiple_sec_key_match_frame = self.single_match_finder(sec_key_match_frame,
                                                                                                unique_source_keys,
                                                                                                'WORKITEMID')
            # Establish First Two output Frames
            single_match_frame = pd.concat([single_sec_key_match_frame, single_param_match_frame])
            multiple_match_frame = multiple_sec_key_match_frame.copy()
            return single_match_frame, multiple_match_frame, sec_key_match_frame
        else:
            # returns single match and two empty dataframes
            return single_param_match_frame, multiple_param_match_frame, multiple_param_match_frame

    def secondary_keys_prepper(self, multiple_match_frame):
        # define column for explode
        multiple_match_frame['WORKITEMDESCARRAY_REGEX'] = multiple_match_frame['WORKITEMDESCARRAY']
        # lambda will fail if empty
        # multiple_match_frame['PriorityPoints'] = multiple_match_frame.apply(lambda x: list(reversed(range(1,len(x['WORKITEMDESCARRAY'])+1))) , axis =1 )
        # ASSIGN PRIORITY LIST integers from 100 down that give priority to earlier words
        multiple_match_frame['PriorityPoints'] = multiple_match_frame.apply(
            lambda x: list(reversed(range(100 - len(x['WORKITEMDESCARRAY']), 100))), axis=1, result_type='reduce')
        # Input custom built explode (explodes off two columns simultaneously)
        multiple_match_frame = self.explode(multiple_match_frame, ['WORKITEMDESCARRAY_REGEX', 'PriorityPoints'],
                                            fill_value='')
        # add regex characters
        multiple_match_frame['WORKITEMDESCARRAY_REGEX'] = '.* ' + multiple_match_frame[
            'WORKITEMDESCARRAY_REGEX'].str.strip() + ' .*'
        # add column as re.match
        multiple_match_frame['WORKITEMDESCARRAY_REGEX_MATCH'] = multiple_match_frame.apply(
            lambda x: bool(re.match(x['WORKITEMDESCARRAY_REGEX'].strip(), x['ID_Info'], re.IGNORECASE)), axis=1,
            result_type='reduce')
        return multiple_match_frame

    def secondary_keys_matcher(self, multiple_match_frame):
        source_unique_cols = ['JoinIndex', 'JoinKey']
        model_unique_cols = ['WORKITEMID', 'WORKITEMDESC', 'PARAMID', 'ModelIndex']
        # group by with sum for re.match
        multiple_match_frame = multiple_match_frame.join(
            multiple_match_frame.groupby(source_unique_cols + model_unique_cols)['WORKITEMDESCARRAY_REGEX_MATCH'].agg(
                sum), on=source_unique_cols + model_unique_cols, rsuffix='_gb')
        # find match with most keyword matches
        multiple_match_frame = multiple_match_frame[
            multiple_match_frame.groupby(source_unique_cols)['WORKITEMDESCARRAY_REGEX_MATCH_gb'].transform(max) ==
            multiple_match_frame['WORKITEMDESCARRAY_REGEX_MATCH_gb']]
        # PERFORM KEY PRIORITY PRIORITIZATION
        # set non matching priority rows to zero
        multiple_match_frame['PriorityPointsTrue'] = multiple_match_frame['PriorityPoints'] * multiple_match_frame[
            'WORKITEMDESCARRAY_REGEX_MATCH']
        # sum total priority for each mm tm combo
        multiple_match_frame = multiple_match_frame.join(
            multiple_match_frame.groupby(source_unique_cols + model_unique_cols)['PriorityPointsTrue'].agg(sum),
            on=source_unique_cols + model_unique_cols, rsuffix='_gb')
        # return the mm tm combos that are the max priority for that test method
        multiple_match_frame = multiple_match_frame[
            multiple_match_frame.groupby(source_unique_cols)['PriorityPointsTrue_gb'].transform(max) ==
            multiple_match_frame['PriorityPointsTrue_gb']]
        # condense dataframe
        multiple_match_frame = multiple_match_frame.drop(
            ['WORKITEMDESCARRAY_REGEX_MATCH_gb', 'WORKITEMDESCARRAY_REGEX', 'PriorityPoints',
             'WORKITEMDESCARRAY_REGEX_MATCH', 'WORKITEMDESCARRAY_REGEX_MATCH_gb', 'PriorityPointsTrue',
             'PriorityPointsTrue_gb'], axis=1, result_type='reduce')
        multiple_match_frame = self.drop_duplicates_ignore_lists(multiple_match_frame)

        return multiple_match_frame

    def param_matcher(self, single_match_frame):
        # returns values in dataframe where CHARACTERISTIC IN PARAMID
        # prepare regex column
        single_match_frame['S_CHARACTERISTIC_REGEX'] = ".* " + single_match_frame[
            'S_CHARACTERISTIC'].str.strip() + " .*"
        # prepare paramID
        single_match_frame['PARAMID_buffer'] = "  " + single_match_frame['PARAMID'].str.strip() + "  "

        # match on characteristic IN paramid
        param_idx = [i for i, regex in enumerate(single_match_frame['S_CHARACTERISTIC_REGEX']) if
                     re.match(regex, single_match_frame.iloc[i]['PARAMID_buffer'], re.IGNORECASE)]
        param_match = single_match_frame.iloc[list(param_idx)]
        # only want where model method variant is reportable (could solve datatype misalignment issues)
        return param_match

    def multi_param_match_finder(self, param_match):
        # finds the parameter matches where one TestMethodID connects to multiple Parameter Consumable Instruments
        # in param_match dataframe
        single_param_match, multi_param_match = self.single_match_finder(param_match,
                                                                         ['TestMethodID', 'VARIANTID', 'PARAMTYPE'],
                                                                         'Parameter_Consumable_Instrument')
        return single_param_match, multi_param_match

    # returns those that are partners but not param matches, and those that are not partners nor param matches
    def model_partners_finder(self, single_match_frame, param_match):
        # get all param matches together to compare
        all_param_matches = param_match
        # those test that aren't represented in the param_match frame OR multi_param_match
        non_param_matches = single_match_frame[
            ~(single_match_frame['JoinIndex'].astype(str) + single_match_frame['JoinKey'].astype(str)).isin(
                all_param_matches['JoinIndex'].astype(str) + all_param_matches['JoinKey'].astype(str))]

        # those test methods that are represented in the param_match frame
        params_and_partners = single_match_frame[
            (single_match_frame['JoinIndex'].astype(str) + single_match_frame['JoinKey'].astype(str)).isin(
                param_match['JoinIndex'].astype(str) + param_match['JoinKey'].astype(str))]
        # those rows of the test method that are repepresented in param BUT do not match on param
        partners = params_and_partners[~((params_and_partners['JoinIndex'].astype(str) + params_and_partners[
            'JoinKey'].astype(str) + params_and_partners['ModelIndex']).isin(
            param_match['JoinIndex'].astype(str) + param_match['JoinKey'].astype(str) + param_match['ModelIndex']))]

        # find rows represented in multi_param_match
        # multi_params_and_partners = single_match_frame[(single_match_frame['JoinIndex'].astype(str) + single_match_frame['JoinKey'].astype(str)).isin(multi_param_match['JoinIndex'].astype(str) + multi_param_match['JoinKey'].astype(str))]
        # those rows of the test method that are repepresented in multi param BUT do not match on param
        # multi_partners = multi_params_and_partners[~((multi_params_and_partners['JoinIndex'].astype(str) + multi_params_and_partners['JoinKey'].astype(str) + multi_params_and_partners['ModelIndex']).isin(multi_param_match['JoinIndex'].astype(str) + multi_param_match['JoinKey'].astype(str) + multi_param_match['ModelIndex']))]

        return partners, non_param_matches

    # sets columns in from_cols to columns in to_cols
    def column_mapper(self, df, from_cols, to_cols):
        for idx, to_col in enumerate(to_cols):
            from_col = from_cols[idx]
            df[from_col] = df[to_col]
        return df

    def no_null_column_mapper(self, df, from_cols, to_cols):
        df = df.reset_index(drop=True)
        for idx, to_col in enumerate(to_cols):
            from_col = from_cols[idx]

            df.loc[df[to_col] != '', from_col] = df[to_col]
        return df

    # correct this, it is causing units to be left off where data type = 'A'
    # AC6621

    # special formatter to deal with units misalignment issue addressed on 7-13-2020
    # overwrites with model units but only on frames where model datatype is N or NC
    # 8/31 Revision removed data type and blank Display Format constraints that caused defect 2229 - PB
    def units_mapper(self, df):
        df['Units'] = df['DISPLAYUNITS']
        return df

    def modelDataDeleter(self, input_frame, model_methods):
        # makes all columns present in the model_methods frame blank in the input frame
        model_method_columns = model_methods.columns.intersection(input_frame.columns).difference(
            ['JoinIndex', 'JoinKey'])
        # input_frame[model_method_columns] = ['']*len(model_method_columns)
        input_frame.loc[:, model_method_columns] = [''] * len(model_method_columns)
        return input_frame

    # properly format and combine model method and enovia data
    def match_output_formatter(self, param_match, partners, non_param_match, model_methods, qcmethod):
        # Mark Param Matches
        param_match['MM_MatchID'] = 'Param Match'
        # Mark Partners
        partners['MM_MatchID'] = 'Partners'
        qcmethod['MM_MatchID'] = 'Partners'
        # Mark Enovia Data
        # non_param_match['MM_MatchID'] = 'Non Partner'
        non_param_match = non_param_match.assign(MM_MatchID='Non Partner')
        # Mark Multi Param Matches
        # multi_param_match['MM_MatchID'] = 'Multi Param Match'

        # MAP PARAM COLUMNS
        mm_combine_columns_param = ['VARIANTID', 'WORKITEM_SEQUENCE', 'S_INSTRUMENTTYPE', 'USERSEQUENCE', 'PARAMID',
                                    'PARAMTYPE', 'NUMREPLICATES', 'ENTRYREFTYPEID', 'REPORTFLAG', 'MANDATORYFLAG',
                                    'CALCRULE', 'M_INSTRUMENTFIELDID', 'DATATYPES', 'M_DEFAULTVALUE']
        enov_combine_columns_param = ['PLVariant', 'PLSequence', 'IntegratedInstrumentType', 'ParamSequence',
                                      'Parameter_Consumable_Instrument', 'ParameterType', 'Replicates', 'RefType',
                                      'Reportable', 'Mandatory', 'Calculation', 'InstrumentFieldID', 'DataType',
                                      'DefaultValue']

        param_match = self.no_null_column_mapper(param_match, enov_combine_columns_param, mm_combine_columns_param)
        # remove these two so they are not carried over in lambda functions on staging tables
        param_match['DISPLAYFORMAT'] = ''
        param_match['TRANSFORMRULE'] = ''

        # MAP PARTNER COLUMNS
        mm_combine_columns = ['VARIANTID', 'WORKITEM_SEQUENCE', 'S_INSTRUMENTTYPE', 'USERSEQUENCE', 'PARAMID',
                              'PARAMTYPE', 'NUMREPLICATES', 'ENTRYREFTYPEID', 'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE',
                              'M_INSTRUMENTFIELDID', 'DATATYPES', 'M_DEFAULTVALUE']
        enov_combine_columns = ['PLVariant', 'PLSequence', 'IntegratedInstrumentType', 'ParamSequence',
                                'Parameter_Consumable_Instrument', 'ParameterType', 'Replicates', 'RefType',
                                'Reportable', 'Mandatory', 'Calculation', 'InstrumentFieldID', 'DataType',
                                'DefaultValue']
        partners = self.column_mapper(partners, enov_combine_columns, mm_combine_columns)
        partners = self.units_mapper(partners)
        qcmethod = self.column_mapper(qcmethod, enov_combine_columns, mm_combine_columns)
        qcmethod = self.units_mapper(qcmethod)

        # CREATE ROWS FOR ENOVIA REPORTABLE PARAMETER
        # enovia methods that don't match parameter at all
        # extra row for enovia data
        enovia_add_frame = non_param_match.drop_duplicates(['JoinIndex', 'JoinKey'])

        # Remove Model method data from these rows
        # enovia_add_frame = self.modelDataDeleter(enovia_add_frame, model_methods)
        # Mark Enovia Param Matches
        # enovia_add_frame['MM_MatchID'] = 'Enovia Param Match'
        enovia_add_frame = enovia_add_frame.assign(MM_MatchID='Enovia Param Match')

        # MAP NON PARAM MATCHES
        # PERFORM COLUMN MAPPING ON non param matches without extra columns added
        non_param_match = self.no_null_column_mapper(non_param_match, enov_combine_columns, mm_combine_columns)
        non_param_match = self.units_mapper(non_param_match)

        # MAP MULTI PARAM MATCHES
        # PERFORM COLUMN MAPPING ON multi param matches without extra columns added
        # multi_param_match = self.no_null_column_mapper(multi_param_match, enov_combine_columns, mm_combine_columns)
        # multi_param_match = self.units_mapper(multi_param_match)

        # CREATES ROWS FOR MULTIPLE ENOVIA REPORTABLE PARAMETERS
        # multi_enovia_add_frame = multi_param_match.drop_duplicates(['JoinIndex','JoinKey'])
        # multi_enovia_add_frame = self.modelDataDeleter(multi_enovia_add_frame, model_methods)

        # multi_enovia_add_frame['MM_MatchID'] = 'Multi Enovia Param Match'
        # multi_enovia_add_frame=multi_enovia_add_frame.assign(MM_MatchID= 'Multi Enovia Param Match')

        approved_mm_match_out = pd.concat([param_match, partners, non_param_match, enovia_add_frame, qcmethod])
        # approved_mm_match_out = pd.concat([param_match, partners, non_param_match, multi_param_match])
        return approved_mm_match_out.fillna('')

    # 30APR2021 The query to search for suggested model methods will retun no rows.
    # Suggests Matches from Rows already existing in Sandbox
    # requires the characteristic within the WORKITEMID And DESC
    # also requires a paramID to Characterisitic Match

    def suggested_model_matcher(self, source_data, sbx_methods):
        # -- DESCRIPTION: matches enovia methods that didn't match on a model to an existing method within the destination DB
        # -- INPUTS:
        # --     source_data - this is the enovia test method dataframe
        # --     sbx_methods - these are the pulled methods from the destination database
        # -- OUTPUTS:
        # --     single_match - these are the enovia rows that matched with a single suggested method
        # --     multi_match - these are the enovia rows that matched with multiple suggested methods (currently unsused)
        # -- NOTES: <any caveats to running of this script>
        # -- REVISION HISTORY
        # -- Name            Date         Reason    Github Commit
        # -- Patrick Bray    Jul-2020     Created   Unkown
        # -- Patrick Bray    31-Aug-2020  Added units mapping to suggested partners   Add Units mapping to suggested partners
        # ---------------------------------------------------------------------------

        # spaces added for searching on complete words
        sbx_methods['Suggested_ID_Info'] = '  ' + sbx_methods['WORKITEMID'] + ' ' + sbx_methods['WORKITEMDESC'] + '  '
        # adds data necessary for a contains regex
        # source_data['characteristic_regex'] = ".* " + source_data['S_CHARACTERISTIC'].str.strip() + " .*"
        source_data.loc[:, 'characteristic_regex'] = ".* " + source_data['S_CHARACTERISTIC'].str.strip() + " .*"
        # perform regex match on characteristic
        inner_merge_data = self.inner_merge_regex(source_data, sbx_methods, left_on='characteristic_regex',
                                                  right_on='Suggested_ID_Info')

        # match on characteristic in parameter
        param_match = self.param_matcher(inner_merge_data)
        # find rows where one test method has multiple PCI's that match the PARAMID
        # more importantly, removes those rows from param_match
        param_match, multi_param_match = self.multi_param_match_finder(param_match)

        # add partners (those that share a WORKITEMID with a method that matches on parameter)
        # it is accepted that non_param_matches and multi_partners are not used in this function
        partners, non_param_matches, multi_partners = self.model_partners_finder(inner_merge_data, param_match,
                                                                                 multi_param_match)
        # add units to partners
        partners = self.units_mapper(partners)
        # Flag different suggested methods
        partners['MM_MatchID'] = 'Suggested Partner'
        param_match['MM_MatchID'] = 'Suggested'
        # add together the partners and param match frames
        # NOTE multi param matches are not considered for suggested matches
        suggested_partners_and_param = partners._append(param_match)

        # splits out suggestions where one is found vs multiple
        single_match, multi_match = self.single_match_finder(suggested_partners_and_param,
                                                             ['JoinIndex', 'JoinKey', 'BAT_SAP_DESCRIPTION',
                                                              'S_TEST_METHOD_SPECIFICS', 'S_CHARACTERISTIC'],
                                                             'WORKITEMID')
        # perform carry over of sandbox data
        mm_combine_columns_param = ['VARIANTID', 'WORKITEM_SEQUENCE', 'S_INSTRUMENTTYPE', 'USERSEQUENCE', 'PARAMID',
                                    'PARAMTYPE', 'NUMREPLICATES', 'ENTRYREFTYPEID', 'REPORTFLAG', 'MANDATORYFLAG',
                                    'CALCRULE', 'M_INSTRUMENTFIELDID', 'DATATYPES', 'M_DEFAULTVALUE']
        enov_combine_columns_param = ['PLVariant', 'PLSequence', 'IntegratedInstrumentType', 'ParamSequence',
                                      'Parameter_Consumable_Instrument', 'ParameterType', 'Replicates', 'RefType',
                                      'Reportable', 'Mandatory', 'Calculation', 'InstrumentFieldID', 'DataType',
                                      'DefaultValue']

        single_match = self.no_null_column_mapper(single_match, enov_combine_columns_param, mm_combine_columns_param)

        return single_match, multi_match

    def model_matching_pull(self, ev):
        # PULL IN MODEL METHODS FOR APPROVED MATCHING
        modm_clause = " AND w.workitemid LIKE 'MODM%' and pi.paramlistid like 'MODM%' and w.workitemid not like '%MODM_GENERAL%' "
        model_methods = ev.sandbox_pull_no_trn(modm_clause)
        model_methods['ModelIndex'] = model_methods.index.astype(str)
        # PULL NON-MODEL METHOD DATA FOR SUGGESTED MATCHING
        modm_clause = "AND w.workitemid is null"
        non_mm_sbx_data = ev.sandbox_pull_no_trn(modm_clause)
        non_mm_sbx_data['ModelIndex'] = non_mm_sbx_data.index.astype(str)
        # PULL Model Generic Template
        modm_clause = "AND w.workitemid = 'MODM_GENERAL_Internal/External'"
        model_generic = ev.sandbox_pull_no_trn(modm_clause)
        model_generic['ModelIndex'] = model_generic.index.astype(str)
        return model_methods, non_mm_sbx_data, model_generic

    def model_matching_pull_ui(self, ev, wi_list):
        # PULL IN MODEL METHODS FOR APPROVED MATCHING
        modm_clause = "AND w.workitemid IN ({0})".format(wi_list)
        print(modm_clause)
        model_methods = ev.sandbox_pull_no_trn(modm_clause)
        model_methods['ModelIndex'] = model_methods.index.astype(str)
        # PULL NON-MODEL METHOD DATA FOR SUGGESTED MATCHING
        modm_clause = "AND w.workitemid is null"
        non_mm_sbx_data = ev.sandbox_pull_no_trn(modm_clause)
        non_mm_sbx_data['ModelIndex'] = non_mm_sbx_data.index.astype(str)
        # PULL Model Generic Template
        modm_clause = "AND w.workitemid = 'MODM_GENERAL_Internal/External'"
        model_generic = ev.sandbox_pull_no_trn(modm_clause)
        model_generic['ModelIndex'] = model_generic.index.astype(str)
        return model_methods, non_mm_sbx_data, model_generic

    def param_preferencer(self, multiple_match_frame):
        # find rows that match on param
        matched_on_params = self.param_matcher(multiple_match_frame)
        # join teogether potential partners on Model and Enov combos
        param_preferenced = multiple_match_frame[(
                multiple_match_frame['JoinIndex'].astype(str) + multiple_match_frame['JoinKey'].astype(str) +
                multiple_match_frame['WORKITEMID'].astype(str)).isin(
            matched_on_params['JoinIndex'].astype(str) + matched_on_params['JoinKey'].astype(str) + matched_on_params[
                'WORKITEMID'].astype(str))]
        # find single matches
        single_match_frame_param, multiple_match_frame_param = self.single_match_finder(param_preferenced,
                                                                                        ['JoinIndex', 'JoinKey'],
                                                                                        'WORKITEMID')
        # Join back those where none of the potential matches had a parameter match
        no_param_match = multiple_match_frame[
            ~(multiple_match_frame['JoinIndex'].astype(str) + multiple_match_frame['JoinKey'].astype(str)).isin(
                matched_on_params['JoinIndex'].astype(str) + matched_on_params['JoinKey'].astype(str))]
        return single_match_frame_param, multiple_match_frame_param._append(no_param_match)

    def allPotentialMatchFinder(self, source_data, model_methods):
        # PRIME KEY PREPARATION
        source_data, model_methods = self.prime_key_prepper(source_data, model_methods)
        # PERFORM PRIME KEY MATCHING
        key_prime_match = self.inner_merge_regex(model_methods, source_data, left_on='regex', right_on='ID_Info')
        # PERFORM MULTI WORD MATCHING
        key_prime_match = self.multi_word_matching(key_prime_match)
        # find no matches and drop duplicates
        no_match_frame, key_prime_match = self.no_match_finder(source_data, key_prime_match)

        return key_prime_match, no_match_frame

    def narrowDownMultipleMatches(self, potential_match):
        # SECONDARY KEYS PREFERENCING
        # In the case of multiple matches, find the matches that are better than their counterparts if possible
        single_key_match_frame, multiple_key_match_frame, sec_key_match_frame = self.secondary_keys_main(
            potential_match)
        print('Single Keyword Matches Found: ', len(single_key_match_frame.drop_duplicates(['JoinIndex', 'JoinKey'])))
        print('Multiple Keyword Matches Found: ',
              len(multiple_key_match_frame.drop_duplicates(['JoinIndex', 'JoinKey'])))
        # CHECK FOR PARAM MATCHES TO DISCERN BETWEEEN MULTIPLES
        # In the case of multiple matches, find the matches that have a param match and therefore are better than their counterparts if possible
        single_param_match_frame, multiple_match_frame = self.param_preferencer(multiple_key_match_frame)
        print('Multiple Matches after Param Preferencer: ',
              len(multiple_match_frame.drop_duplicates(['JoinIndex', 'JoinKey'])))
        # Join together single matches found in secondary keys to those found in parameters
        single_match_frame = single_param_match_frame._append(single_key_match_frame)
        return single_match_frame, multiple_match_frame

    def model_matching_main(self, source_data, ev, help, wi_list, ui=False):

        modm_clause = " AND w.workitemid LIKE 'MODM%' and pi.paramlistid like 'MODM%' and w.workitemid not like '%MODM_GENERAL%' "
        model_methods = ev.sandbox_pull_no_trn(modm_clause)
        model_methods['ModelIndex'] = model_methods.index.astype(str)

        # dsn_tns = cx_Oracle.makedsn(self.key.ref_cred.makedsn1, self.key.ref_cred.makedsn2, self.key.ref_cred.makedsn3)
        # pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        # conn = pool.acquire(user=self.key.ref_cred.user, password=self.key.ref_cred.password)

        sql = ''' 
        select distinct
        w.workitemid as workitemid,
        w.workitemdesc,
        pi.paramid

        from workitem w
        join workitemitem wi on w.workitemid = wi.workitemid and w.workitemversionid = wi.workitemversionid
        join paramlist p on p.paramlistid = wi.keyid1 and p.variantid = wi.keyid3
        join paramlistitem pi on pi.paramlistid = p.paramlistid and p.variantid = pi.variantid
        where w.versionstatus not in ('E','A') and p.versionstatus not in ('E','A') and w.activeflag = 'Y' and p.activeflag = 'Y' and w.workitemid LIKE 'MODM%' and w.workitemid not like '%MODM_GENERAL%' and p.variantid like 'Reportable%'  

        '''
        model_methods = self.help.sql_query_utility(sql)
        model_methods['ModelIndex'] = model_methods.index.astype(str)

        # MODEL MATCHING MAIN
        print('***BEGIN MODEL METHOD MATCHING***')
        print('start @: ', help.datetime())
        print('Length of Enovia Data ', len(source_data.drop_duplicates(['JoinIndex', 'JoinKey'])))

        # POTENTIAL MATCHES
        # Find all combinations of model methods and test methods that could possibly be considered a match
        potential_match, no_match_frame = self.allPotentialMatchFinder(source_data, model_methods)

        # NARROW DOWN MATCHES
        # Assign as many of these matches as possible to be single matches
        single_match_frame, multiple_match_frame = self.narrowDownMultipleMatches(potential_match)

        # DISCERN PARAM MATCH ROWS
        # check for param matches to determine how you treat the data
        # param_match = self.param_matcher(single_match_frame)
        # find rows where one test method has multiple PCI's that match the PARAMID
        # param_match, multi_param_match = self.multi_param_match_finder(param_match)
        # print('Parameter Matches Found: ', len(param_match.drop_duplicates(['JoinIndex','JoinKey'])))
        # DISCERN PARAM PARTNERS and NON MATCHES
        # partners, non_param_matches, multi_partners = self.model_partners_finder(single_match_frame, param_match, multi_param_match)
        # print('Non Param Matches Found: ', len(non_param_matches))
        # FORMAT APPROVED OUTPUT FRAME
        # approved_mm_match_out = self.match_output_formatter(param_match, partners, non_param_matches, multi_partners, model_methods)
        approved_mm_match_out = single_match_frame.fillna('')

        # OUTPUT MULTIPLE MATCHES
        multiple_match_frame = multiple_match_frame.sort_values(['JoinIndex', 'JoinKey'])

        # left out match will carried over in model template mapping
        # model_generic_frame = self.model_generic_mapping(no_match_frame, model_generic, approved_mm_match_out)
        no_match_frame['WORKITEMID'] = 'MODM_GENERAL_Internal/External'
        no_match_frame['WORKITEMDESC'] = 'generic desc'
        model_generic_frame = no_match_frame.fillna('')

        frames = [approved_mm_match_out, model_generic_frame, multiple_match_frame]
        tm_frame = pd.concat(frames)
        # tm_frame = self.label_bonus_parameters(tm_frame)
        tm_frame = tm_frame.drop(['PARAMID', 'ModelIndex'], axis=1)
        tm_frame = tm_frame.drop_duplicates(['JoinKey', 'JoinIndex', 'TestMethodID', 'Parameter_Consumable_Instrument'])

        print('finish Model Main @: ', help.datetime())
        return tm_frame

    def label_bonus_parameters(self, tm_frame):
        # DESCRIPTION: Adds a label of 'Bonus Enovia Parameter' to each enovia parameter
        # that was on the same method as a parameter that matched with a model
        # INPUT: tm_frame
        # OUTPUT:  tm_frame with 'Bonus Enovia Parameter' label added to MM_MatchID
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray   7-Jan-2020    Created   Resolve defect ELE-61719

        # methods that have at least one match on a model
        uses_model_list = tm_frame.loc[tm_frame['MM_MatchID'] != '']['TestMethodID']
        # Label parameters that are in that list but don't have a model match ID with the bonus parameter tag
        tm_frame.loc[tm_frame['TestMethodID'].isin(uses_model_list) & (
                tm_frame['MM_MatchID'] == ''), 'MM_MatchID'] = 'Bonus Enovia Parameter'
        return tm_frame

    def model_match_prepper(self, tm_frame_merged, new_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: creates a test method frame of all test methods that are eligible for model method pairing
        #               also merges in new_arr data encessary for model matching
        # INPUTS:
        #     tm_frame_merged - test method frame with all data, existing and new methods
        #     new_arr - enovia raw dataframe
        # OUTPUTS:
        #     tm_frame_merged - test method frame with vendor methods, existing methods, supplier methods and not_for_model_tm_ids removed
        # NOTES: this process has room for improvement
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray   16-Sep-2020  Created    Clean Main Function
        # ---------------------------------------------------------------------------

        # not_for_model_tm_ids = ['Print Quality']
        # leave out single matches and vendor methods
        # NOTE this logic must be reflected in the function below labeled model_match_method_recovery
        tm_frame_for_model_match = tm_frame_merged[(tm_frame_merged['match_bool'] != 'T')]
        # merge in data used for model matching
        # tm_frame_for_model_match['JoinIndex'] = tm_frame_for_model_match['JoinIndex'].astype(str)
        tm_frame_for_model_match = pd.merge(tm_frame_for_model_match, new_arr[
            ['BAT_SAP_DESCRIPTION', 'S_TEST_METHOD_SPECIFICS', 'S_CHARACTERISTIC', 'index1', 'S_GCAS']],
                                            left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'], how='left')
        return tm_frame_for_model_match

    def model_match_method_recovery(self, tm_frame_model_matched, tm_frame_merged):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: recovers test methods that were filtered out in model_match_prepper function
        # INPUTS:
        #     tm_frame_model_matched - dataframe of test methods that were eligible for model methods, some with model methods attached
        #     tm_frame_merged - dataframe of all test methods that were present prior to filtering for model methods
        # OUTPUTS:
        #     tm_frame - input frame with filtered out methods appended
        # NOTES: this process has room for improvement
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray   16-Sep-2020  Created    Clean Main Function
        # ---------------------------------------------------------------------------
        # not_for_model_tm_ids = ['Print Quality']
        # NOTE this logic must be reflected above in the function labeled model_match_prepper
        tm_frame = tm_frame_model_matched._append(tm_frame_merged[(tm_frame_merged['match_bool'] == 'T')])

        return tm_frame

    # END MODEL MATCHING FUNCTIONS

    def tm_hardcoder(self, tm_frame):
        tm_frame = tm_frame.fillna('')

        tm_frame['WORKITEMITEMRULE'] = tm_frame['WORKITEMITEMRULE'].replace('',
                                                                            '''{"includerule":[{"includetimepoint":"includealways"}],"includerule(text)":" {{This Rule applies Always}}","reflexrule":[{"reflexruletype":"available","timepoint":"initially"}],"reflexrule(text)":" {{Make Available}} {{Initially}}"}''')
        tm_frame['REPEATCOUNT'] = tm_frame['REPEATCOUNT'].replace('', '1')
        tm_frame['S_PARAMLISTTYPE'] = tm_frame['S_PARAMLISTTYPE'].replace('', 'Procedural')
        tm_frame['Replicates'] = tm_frame['Replicates'].replace('', '1')
        tm_frame['Reportable'] = tm_frame['Reportable'].replace('', 'Y')
        tm_frame['Mandatory'] = tm_frame['Mandatory'].replace('', 'Y')
        tm_frame['WORKITEM_MANDATORY'] = tm_frame['WORKITEM_MANDATORY'].replace('', 'Y')
        tm_frame['WORKITEM_FORCENEW'] = tm_frame['WORKITEM_FORCENEW'].replace('', 'Y')
        tm_frame['MODIFIABLEFLAG'] = tm_frame['MODIFIABLEFLAG'].replace('', 'N')
        tm_frame['ParameterType'] = tm_frame['ParameterType'].replace('', 'Standard')
        # Requirements ELE...0253 and ELE...0260
        tm_frame['WORKITEMITEMRULE'] = tm_frame['WORKITEMITEMRULE'].astype(str)
        tm_frame['Calculation'] = tm_frame['Calculation'].astype(str)
        tm_frame['WORKITEMID'] = tm_frame['WORKITEMID'].astype(str)
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].astype(str)

        tm_frame['QCB_PARAMLISTID'] = tm_frame.apply(lambda x: x['TestMethodID'] if (x['QCB_VARIANTID'] != '') else '',
                                                     axis=1, result_type='reduce')

        # Remove -V if the method does not match and isVendorMethod is true
        # tm_frame['TestMethodID'] = tm_frame.apply(lambda x: x['TestMethodID'].replace('-V','') if ((x['match_bool'] != 'T') & (x['isVendorMethod'] == True) & (x['TestMethodID'].endswith('-V')) ) else x['TestMethodID'],axis=1 ,result_type='reduce')
        # tm_frame['ParameterListID'] = tm_frame.apply(lambda x: x['ParameterListID'].replace('-V','') if ((x['match_bool'] != 'T') & (x['isVendorMethod'] == True) & (x['TestMethodID'].endswith('-V'))) else x['TestMethodID'],axis=1 ,result_type='reduce')
        tm_frame['ParameterListID'] = tm_frame.apply(
            lambda x: x['TestMethodID'] if (x['TestMethodID'] != x['ParameterListID']) & (x['match_bool'] != 'T') else
            x['ParameterListID'], axis=1, result_type='reduce')
        # FIND AND REPLACE WORKITEMID in Calculations and Reflex Rules
        tm_frame['WORKITEMITEMRULE'] = tm_frame.apply(
            lambda x: x['WORKITEMITEMRULE'].replace(x['WORKITEMID'], x['TestMethodID']) if (
                    (x['WORKITEMID'] != '') & (x['WORKITEMID'] in x['WORKITEMITEMRULE'])) else x[
                'WORKITEMITEMRULE'], axis=1, result_type='reduce')
        tm_frame['Calculation'] = tm_frame.apply(
            lambda x: x['Calculation'].replace(x['WORKITEMID'], x['TestMethodID']) if (
                    (x['WORKITEMID'] != '') & (x['WORKITEMID'] in x['Calculation'])) else x['Calculation'],
            axis=1,
            result_type='reduce')  # TODO BANDAID SOLUTION # replaces those that are repeated a bunch of times with the default workitemrule
        # tm_frame.loc[tm_frame['WORKITEMITEMRULE'].str.len() > 2000, 'WORKITEMITEMRULE'] = '''{"includerule":[{"includetimepoint":"includealways"}],"includerule(text)":" {{This Rule applies Always}}","reflexrule":[{"reflexruletype":"available","timepoint":"initially"}],"reflexrule(text)":" {{Make Available}} {{Initially}}"}'''

        # FIND AND REPLACE PARAMID PLACEHOLDER ON GENERIC MODEL in Reflex Rules and Calculations
        tm_frame['WORKITEMITEMRULE'] = tm_frame.apply(
            lambda x: x['WORKITEMITEMRULE'].replace('PLACEHOLDER', x['Parameter_Consumable_Instrument']) if (
                    (x['WORKITEMID'] == 'MODM_GENERAL_Interal/External') & (
                    'PLACEHOLDER' in x['WORKITEMITEMRULE'])) else x['WORKITEMITEMRULE'], axis=1, result_type='reduce')
        tm_frame['Calculation'] = tm_frame.apply(
            lambda x: x['Calculation'].replace('PLACEHOLDER', x['Parameter_Consumable_Instrument']) if (
                    'PLACEHOLDER' in x['Calculation']) else x['Calculation'], axis=1, result_type='reduce')

        # Addressing the problem on RefType with TEKO source data
        tm_frame.loc[(tm_frame['DataType'] == 'V') & (tm_frame['frame'] == 'TEKO'), 'RefType'] = 'PassFail'
        tm_frame.loc[(tm_frame['DataType'] != 'V') & (tm_frame['frame'] == 'TEKO'), 'RefType'] = ''

        # Clean TEKO Param List Variants
        tm_frame.loc[(tm_frame['PLVariant'] == 'Sample Preparation'), 'PLVariant'] = 'Preparation'

        # Replacing "Reportable" hardcode part from ParamList and replace it with the value of PLVariant
        tm_frame['ParameterListDesc'] = tm_frame.apply(lambda x: x['ParameterListDesc'].replace('Reportable', ''),
                                                       axis=1, result_type='reduce')
        tm_frame['ParameterListDesc'] = tm_frame.apply(lambda x: x['ParameterListDesc'] + x['PLVariant'], axis=1,
                                                       result_type='reduce')
        # Trim length of parameter
        tm_frame.loc[:, 'Parameter_Consumable_Instrument'] = tm_frame.Parameter_Consumable_Instrument.str.slice(0,
                                                                                                                40 - len(
                                                                                                                    self.site_info.tm_version))

        return tm_frame

        # Fix this

    def units_uniformity(self, tm_frame, units_dict):
        # takes in the test method frame
        # replaces numeric units with the most common units of that type where they match on 'TestMethodID','ParameterListID','Parameter ID'

        tm_frame_v = tm_frame[tm_frame['DataType'] != 'N']
        tm_frame = tm_frame[tm_frame['DataType'] == 'N']
        # tm_frame_v = tm_frame[tm_frame['RefType'] != 'None']
        # print(tm_frame_v['RefType'])
        # tm_frame = tm_frame[tm_frame['RefType'] == 'None']
        tm_frame.loc[:, 'Units'] = tm_frame['Units'].map(units_dict).fillna(tm_frame['Units'])
        tm_frame.loc[:, 'Units'] = tm_frame['Units'].astype(str)
        # tm_frame['Units'].astype(str)
        tm_frame.loc[:, 'Units'] = \
            tm_frame.groupby(['TestMethodID', 'ParameterListID', 'Parameter_Consumable_Instrument'])['Units'].transform(
                lambda x: x.value_counts().index[0])
        tm_frame = tm_frame._append(tm_frame_v)
        return tm_frame

        # updates the versions of all refKeys in tm_frame to the latest version

    def refkey_uniformity(self, tm_frame_in):
        # only performed on refkeys that have version
        tm_frame_no_dot = tm_frame_in[~tm_frame_in['RefKey'].str.contains('.')]
        # tm_frame has the dots
        tm_frame = tm_frame_in[tm_frame_in['RefKey'].str.contains('.')]
        if len(tm_frame) > 0:
            version_arrs = tm_frame['RefKey'].str.split('.', n=1, expand=True)
            tm_frame['version'] = version_arrs[1]
            # make all of them the max version
            tm_frame.loc[:, 'version'] = tm_frame.groupby(['TestMethodID'])['version'].transform('max')
            tm_frame.loc[:, 'RefKey'] = version_arrs[0] + '.' + tm_frame['version']

        tm_frame_out = tm_frame._append(tm_frame_no_dot)
        tm_frame_out = tm_frame_out.fillna('')

        tm_frame_out['originalRefKey'] = tm_frame_in['RefKey']
        # TODO BANDAID SOLUTION
        tm_frame_out['RefKey'] = tm_frame_out.apply(lambda x: x['originalRefKey'] if x['RefKey'] == '' else x['RefKey'],
                                                    axis=1, result_type='reduce')
        return tm_frame_out

        # adds instrument and reagent information
        # CURRENTLY UNUSED REPLACED BY FUNCTION BELOW

    def instrument_and_reagent_transformation(self, ev, tm_frame):
        # DEAD CODE
        print('length in adder: ', len(tm_frame))
        # ONLY PULLS INSTRUMENTS AND REAGENTS WITH MATCHING WORKITEMIDS
        # creates string to add to sql query
        unique_workitemids = tm_frame['WORKITEMID']
        unique_workitemids = unique_workitemids.drop_duplicates()
        unique_workitemids = unique_workitemids[unique_workitemids != '']
        workitemid_string = str(unique_workitemids.tolist()).replace(']', ')').replace('[', '(')
        extra_cols = ev.sandbox_pull_extra_cols(workitemid_string)
        print('length extra cols', len(extra_cols))
        # lets not return tm_frame lets return a instrument and reagent frame that matches the test method id ?and paramlist id?
        instrument_reagent_frame = pd.merge(tm_frame, extra_cols, on='WORKITEMID', how='inner')
        instrument_reagent_frame.to_csv(self.key.path + 'instrument_reagent_frame.csv')
        # instrument_reagent_frame = instrument_reagent_frame.drop_duplicates(subset = ['TestMethodID'])
        print('length out adder: ', len(instrument_reagent_frame))
        return instrument_reagent_frame

    def extra_datframes_creator(self, ev, tm_frame):
        # ONLY PULLS INSTRUMENTS AND REAGENTS WITH MATCHING WORKITEMIDS
        # creates string to add to sql query
        unique_workitemids = tm_frame['WORKITEMID']
        unique_workitemids = unique_workitemids.drop_duplicates()
        unique_workitemids = unique_workitemids[unique_workitemids != '']
        workitemid_string = str(unique_workitemids.tolist()).replace(']', ')').replace('[', '(')
        # PULL DATA FROM SANDBOX
        instrument_frame, reagent_frame, attribute_frame, param_limit_frame = ev.sandbox_pull_extra_tables(
            workitemid_string)
        # JOIN IN TEST METHOD DATA TO ALLOW FOR MATCHING IN LV
        instrument_frame = pd.merge(tm_frame, instrument_frame, on='WORKITEMID', how='inner')
        reagent_frame = pd.merge(tm_frame, reagent_frame, on='WORKITEMID', how='inner')
        attribute_frame = pd.merge(tm_frame, attribute_frame, on='WORKITEMID', how='inner')
        param_limit_frame = pd.merge(tm_frame, param_limit_frame, on='WORKITEMID', how='inner')
        instrument_frame.to_csv(self.key.path + 'instrument_frame.csv')
        reagent_frame.to_csv(self.key.path + 'reagent_frame.csv')
        attribute_frame.to_csv(self.key.path + 'attribute_frame.csv')
        param_limit_frame.to_csv(self.key.path + 'param_limit_frame.csv')
        print('*** LENGTHS OF EXTRA MODEL TABLES SHOWN BELOW ***')
        print(len(instrument_frame))
        print(len(reagent_frame))
        print(len(attribute_frame))
        print(len(param_limit_frame))
        return instrument_frame, reagent_frame, attribute_frame, param_limit_frame

    def parameterlistdesc_uniformity(self, tm_frame):
        # applies naming rules that should be updated after model methods / TEKO
        # compendia origin -> number space not needed for parameter list description
        max_desc_len = 80

        tm_frame['ParameterListDesc'] = tm_frame['ParameterListID'] + ' - ' + tm_frame['PLVariant']
        # commented out for load template funcitonality
        # tm_frame['ParameterListDesc'] = tm_frame.apply(lambda x : self.help.titleCase(x.ParameterListDesc, self.site_info, self.help), axis = 1)
        # tm_frame['ParameterListDesc'] = self.help.column_cleaner( self.site_info.cleaning,tm_frame, 'ParameterListDesc')
        tm_frame['ParameterListDesc'] = self.help.column_abbreviator_driver(self.site_info.abbreviations,
                                                                            tm_frame['ParameterListDesc'], max_desc_len)
        tm_frame['ParameterListDesc'] = tm_frame['ParameterListDesc'].str.slice(0, 80)
        return tm_frame

    def version_assign(self, tm_frame):
        # set versions = 1 by default
        tm_frame['ParamListVersionID'] = '1'
        tm_frame['TestMethodVersionID'] = '2'
        return tm_frame

    def plsequence_uniformity(self, tm_frame):
        # when parameters are added from the manual load sheet they recieve a PLSequence starting at 20
        # models can be added with these same parameter lists and will have their own PLSequences (under 20)
        # this function makes sure those manual parameter lists get the same PLSequence as their model counterparts
        # it will only occur to the first parameter list ID specified per test method
        tm_frame['PLSequence'] = tm_frame['PLSequence']
        # isolate the first parameter list mentioned on each test method in the load sheet
        # this should typically be all parameter lists
        tm_frame_edit = tm_frame.drop_duplicates(subset=['TestMethodID', 'PLVariant', 'PLSequence', 'WORKITEMITEMID'],
                                                 keep='first')
        tm_frame_edit = tm_frame[(tm_frame['TestMethodID'] + tm_frame['ParameterListID']).isin(
            tm_frame_edit['TestMethodID'] + tm_frame_edit['ParameterListID'])]
        # all the ones that were mentioned after the first one
        tm_frame_remain = tm_frame[~tm_frame.isin(tm_frame_edit)].dropna()
        tm_frame_edit = tm_frame_edit.drop_duplicates()
        # reassign duplicated parameters to have the same PLSequence
        tm_frame_edit['PLSequence'] = \
            tm_frame_edit.groupby(['TestMethodID', 'ParameterListID', 'PLVariant', 'PLSequence'])[
                'PLSequence'].transform(
                'min')
        tm_frame = pd.concat([tm_frame_edit, tm_frame_remain])

        return tm_frame

    def create_PLSequence(self, tm_frame):
        # Creates PLSequences that weren't taken from models
        # Note: Only to be used in full automation
        tm_frame = tm_frame.fillna('')
        tm_frame_target = tm_frame[tm_frame['PLSequence'] == '']
        tm_frame_filled = tm_frame[tm_frame['PLSequence'] != '']
        tm_frame_target = tm_frame_target.drop(columns=['PLSequence'])
        tm_frame_target['PLSequence'] = self.help.assign_unique_id(tm_frame_target, 'TestMethodID',
                                                                   ['ParameterListID', 'PLVariant'], 'PLSequence',
                                                                   20).values
        tm_frame = pd.concat([tm_frame_filled, tm_frame_target], ignore_index=True)
        # tm_frame = self.plsequence_uniformity(tm_frame)
        return tm_frame

    ##################################################################################################
    # GENERIC MODEL MAPPING
    ##################################################################################################
    def model_generic_mapping(self, no_match_frame, source_data, approved_mm_match_out):
        no_match_frame['join_nk'] = '1'
        source_data['join_nk'] = '1'

        # Catches test methods that match models on some specs but not others, these methods should be marked as 'Enovia Param Matches' and not go through generic matching
        # This should be changed in the future along with how approved models match the enovia parameter, note that workitemid will not be applied to 'ENOVIA Param match'
        # Finds list of test methods that have approved matches
        approved_no_match_methods = pd.DataFrame(approved_mm_match_out, columns=['TestMethodID'])
        approved_no_match_methods = approved_no_match_methods.drop_duplicates()

        # Makes frame where no_match_frame has testmethodid in the list of approved matches
        approved_no_match_frame = no_match_frame[
            (no_match_frame['TestMethodID'].isin(approved_no_match_methods['TestMethodID']))]
        approved_no_match_frame['MM_MatchID'] = 'Enovia Param Match'

        # Removes approved match rows from no_match_frame
        no_match_frame = no_match_frame[
            (~no_match_frame['TestMethodID'].isin(approved_no_match_methods['TestMethodID']))]

        # Generic Model Matching
        # Performance Option (PO) - no enovia data
        tm_frame_PO = no_match_frame.merge(source_data, how='inner')
        tm_frame_PO['MM_MatchID'] = 'Generic Template-PO'
        mm_combine_columns_param_PO = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE', 'NUMREPLICATES',
                                       'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE', 'DATATYPES',
                                       'ENTRYREFTYPEID', 'PARAMID']
        enov_combine_columns_param_PO = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                         'Reportable', 'Mandatory', 'Calculation', 'DefaultValue', 'DataType',
                                         'RefType', 'Parameter_Consumable_Instrument']
        tm_frame_PO = self.column_mapper(tm_frame_PO, enov_combine_columns_param_PO, mm_combine_columns_param_PO)
        tm_frame_PO = tm_frame_PO[tm_frame_PO['PLVariant'] == 'Performance Options']
        tm_frame_PO['Units'] = ''
        tm_frame_PO['DecimalPlace'] = ''

        # Report Only AND Intermediate (ROI) Param List - Param, RefType, DataType, unit, rounding - From ENOVIA
        tm_frame_ROI = no_match_frame.merge(source_data, how='inner')
        tm_frame_ROI['MM_MatchID'] = 'Generic Template-ROI'
        mm_combine_columns_param_ROI = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE', 'NUMREPLICATES',
                                        'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE']
        enov_combine_columns_param_ROI = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                          'Reportable', 'Mandatory', 'Calculation', 'DefaultValue']
        tm_frame_ROI = self.no_null_column_mapper(tm_frame_ROI, enov_combine_columns_param_ROI,
                                                  mm_combine_columns_param_ROI)
        tm_frame_ROI = tm_frame_ROI[tm_frame_ROI['PLVariant'].isin(['Intermediate', 'Report Only'])]

        # Reportable Param List (R) - Param, RefType, unit, rounding - From ENOVIA
        tm_frame_R = no_match_frame.merge(source_data, how='inner')
        tm_frame_R['MM_MatchID'] = 'Generic Template-R'
        mm_combine_columns_param_R = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE', 'NUMREPLICATES',
                                      'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE', 'DATATYPES',
                                      'ENTRYREFTYPEID']
        enov_combine_columns_param_R = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                        'Reportable', 'Mandatory', 'Calculation', 'DefaultValue', 'DataType', 'RefType']
        tm_frame_R = self.no_null_column_mapper(tm_frame_R, enov_combine_columns_param_R, mm_combine_columns_param_R)
        tm_frame_R = tm_frame_R[tm_frame_R['PLVariant'] == 'Reportable']

        frames = [tm_frame_PO, tm_frame_R, tm_frame_ROI, approved_no_match_frame]
        tm_frame = pd.concat(frames)

        return tm_frame

    ####################################################################################################################################################
    # CHOICE - READ IN SHEETS FROM SMES WITH VALUES TO MODIFY BEFORE LOADING
    # TEMPORARY BEFORE UI FINALIZED 7-7-21
    ####################################################################################################################################################
    ## Choose to remove rows from tm_frame
    def choice_remove_ex(self, tm_frame, new_arr, match_frame, gcas_str):
        # DEAD CODE
        review_file_path = Path(key.input_path + 'input_frame' + '.csv')
        if review_file_path.is_file():
            # Read file from excel
            input_frame = self.help.read_excel(key.input_path + 'input_frame' + '.csv')
            input_frame = input_frame.fillna('')

            new_arr['S_GCAS'] = new_arr['S_GCAS'].astype(str)
            new_arr['index1'] = new_arr['index1'].astype(np.float64)

            input_frame['JoinIndex'] = input_frame['JoinIndex'].astype(np.float64)
            tm_frame['JoinIndex'] = tm_frame['JoinIndex'].astype(np.float64)
            match_frame['JoinIndex'] = match_frame['JoinIndex'].astype(np.float64)

            tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.strip()
            tm_frame['GeneratedTMID'] = tm_frame['GeneratedTMID'].str.strip()
            tm_frame['GeneratedTMID2'] = tm_frame['GeneratedTMID2'].str.strip()
            match_frame['TestMethodID'] = match_frame['TestMethodID'].str.strip()
            input_frame['Test Method ID'] = input_frame['Test Method ID'].str.strip()

            tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].str.strip()
            match_frame['Parameter_Consumable_Instrument'] = match_frame['Parameter_Consumable_Instrument'].str.strip()
            input_frame['Parameter ID'] = input_frame['Parameter ID'].str.strip()

            input_frame['JoinKey'] = input_frame['JoinKey'].astype(str)
            tm_frame['JoinKey'] = tm_frame['JoinKey'].astype(str)
            match_frame['JoinKey'] = match_frame['JoinKey'].astype(str)

            # perform removal
            print('****! Original TM_Frame was Modified via Excel Review Output Revisions !****')
            remove_frame = input_frame[input_frame['_1Remove_'] != 'Y']

            tm_frame1 = pd.merge(tm_frame, remove_frame[['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID']],
                                 left_on=['FPGCAS', 'JoinKey', 'JoinIndex', 'GeneratedTMID'],
                                 right_on=['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID'], how='right')
            tm_frame2 = pd.merge(tm_frame, remove_frame[['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID']],
                                 left_on=['FPGCAS', 'JoinKey', 'JoinIndex', 'GeneratedTMID2'],
                                 right_on=['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID'], how='right')
            frames = [tm_frame1, tm_frame2]
            tm_frame = pd.concat(frames)
            tm_frame = tm_frame.fillna('')
            tm_frame = tm_frame[(tm_frame['TestMethodID'] != '')]
            tm_frame = tm_frame.drop_duplicates()
            tm_frame = tm_frame.reset_index(drop=True)

            # Remove Existing Specs and Sampling plans
            tm_frame = tm_frame.merge(new_arr[['S_GCAS', 'index1']], right_on=['S_GCAS', 'index1'],
                                      left_on=['FPGCAS', 'JoinKey', 'JoinIndex'], how='inner')
            tm_frame = tm_frame.drop(columns=['S_GCAS', 'index1'])

            if new_arr.empty:
                print("All Data already exists in the target system")
                sys.exit()

            tm_frame['InputTMID'] = tm_frame['Test Method ID']
            tm_frame = tm_frame.drop(columns=['Test Method ID'])

            match_frame1 = pd.merge(match_frame, remove_frame[['JoinKey', 'JoinIndex', 'Test Method ID']],
                                    left_on=['JoinKey', 'JoinIndex', 'GeneratedTMID'],
                                    right_on=['JoinKey', 'JoinIndex', 'Test Method ID'], how='inner')
            match_frame2 = pd.merge(match_frame, remove_frame[['JoinKey', 'JoinIndex', 'Test Method ID']],
                                    left_on=['JoinKey', 'JoinIndex', 'GeneratedTMID2'],
                                    right_on=['JoinKey', 'JoinIndex', 'Test Method ID'], how='inner')
            mframes = [match_frame1, match_frame2]
            match_frame = pd.concat(mframes)
            match_frame = match_frame.fillna('')
            match_frame = match_frame[(match_frame['TestMethodID'] != '')]
            match_frame = match_frame.drop_duplicates()
            match_frame = match_frame.reset_index(drop=True)
            match_frame = match_frame.drop(columns=['Test Method ID'])

            new_arr = pd.merge(new_arr, remove_frame[['FP GCAS', 'JoinKey', 'JoinIndex']], left_on=['S_GCAS', 'index1'],
                               right_on=['JoinKey', 'JoinIndex'], how='inner')
            new_arr = new_arr.drop(columns=['JoinKey', 'JoinIndex'])

            return tm_frame, new_arr, match_frame
        else:
            return tm_frame, new_arr, match_frame

    ## Choose Different Matches for the test methods
    def choice_rematch_ex(self, tm_frame, match_frame, new_arr):
        # DEAD CODE
        review_file_path = Path(key.input_path + 'input_frame' + '.csv')
        if review_file_path.is_file():
            # Read file from excel
            rematch_frame = self.help.read_excel(key.input_path + 'input_frame' + '.csv')
            rematch_frame = rematch_frame.fillna('')

            rematch_frame['JoinIndex'] = rematch_frame['JoinIndex'].astype(np.float64)
            tm_frame['JoinIndex'] = tm_frame['JoinIndex'].astype(np.float64)
            match_frame['JoinIndex'] = match_frame['JoinIndex'].astype(np.float64)

            rematch_frame['FP GCAS'] = rematch_frame['FP GCAS'].astype(str)

            tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.strip()
            tm_frame['GeneratedTMID'] = tm_frame['GeneratedTMID'].str.strip()
            tm_frame['GeneratedTMID2'] = tm_frame['GeneratedTMID2'].str.strip()
            match_frame['TestMethodID'] = match_frame['TestMethodID'].str.strip()
            rematch_frame['Test Method ID'] = rematch_frame['Test Method ID'].str.strip()

            rematch_frame['JoinKey'] = rematch_frame['JoinKey'].astype(str)
            tm_frame['JoinKey'] = tm_frame['JoinKey'].astype(str)
            match_frame['JoinKey'] = match_frame['JoinKey'].astype(str)

            # merge input frame with tm_frame
            tm_frame1 = tm_frame.merge(rematch_frame[['FP GCAS', 'JoinIndex', 'JoinKey', 'Test Method ID',
                                                      '_2ChangeExistingMethod_', 'ExistingMethod(s)',
                                                      '_3Change Test Method ID_']],
                                       left_on=['FPGCAS', 'JoinIndex', 'JoinKey', 'GeneratedTMID'],
                                       right_on=['FP GCAS', 'JoinIndex', 'JoinKey', 'Test Method ID'], how='inner')
            tm_frame2 = tm_frame.merge(rematch_frame[['FP GCAS', 'JoinIndex', 'JoinKey', 'Test Method ID',
                                                      '_2ChangeExistingMethod_', 'ExistingMethod(s)',
                                                      '_3Change Test Method ID_']],
                                       left_on=['FPGCAS', 'JoinIndex', 'JoinKey', 'GeneratedTMID2'],
                                       right_on=['FP GCAS', 'JoinIndex', 'JoinKey', 'Test Method ID'], how='inner')
            frametm = [tm_frame1, tm_frame2]
            tm_frame = pd.concat(frametm)
            tm_frame = tm_frame.fillna('')
            tm_frame = tm_frame[(tm_frame['TestMethodID'] != '')]
            tm_frame = tm_frame.drop_duplicates()
            tm_frame = tm_frame.reset_index(drop=True)

            tm_frame['match_bool'] = tm_frame.apply(lambda x: 'T' if ((x['_2ChangeExistingMethod_'] != 'N') and (
                    x['_2ChangeExistingMethod_'] != '' or x['ExistingMethod(s)'] != '')) else '', axis=1,
                                                    result_type='reduce')

            tm_frame['_3Change Test Method ID_'] = tm_frame['_3Change Test Method ID_'].astype(str)

            # Set change existing method to N if the user submitted a new test method ID
            tm_frame['_2ChangeExistingMethod_'] = tm_frame.apply(lambda x: 'N' if (
                    (x['_3Change Test Method ID_'] != '') and (x['ExistingMethod(s)'] != '') and (
                    x['_2ChangeExistingMethod_'] != 'N') and (x['_2ChangeExistingMethod_'] != '')) else x[
                '_2ChangeExistingMethod_'], axis=1, result_type='reduce')

            # THIS WILL BE USED TO MAKE NEW MATCH FRAME
            tm_frame['ExistingMethod(s)'] = tm_frame.apply(
                lambda x: x['_2ChangeExistingMethod_'] if (x['_2ChangeExistingMethod_'] != '') & (
                        x['_2ChangeExistingMethod_'] != 'N') else x['ExistingMethod(s)'], axis=1, result_type='reduce')
            tm_frame['ExistingMethod(s)'] = tm_frame.apply(
                lambda x: '' if (x['_2ChangeExistingMethod_'] == 'N') else x['ExistingMethod(s)'], axis=1,
                result_type='reduce')

            # Find methods that may have been created by the tool in previous loads but the match sheet had not rematched
            rematch_list = tm_frame.copy()
            rematch_list = rematch_list.fillna('')
            rematch_list = rematch_list[(rematch_list['match_bool'] != 'T')]

            if not rematch_list.empty:
                rematch_list['newtm'] = rematch_list.apply(
                    lambda x: x['TestMethodID'] if (x['_3Change Test Method ID_'] == '') else x[
                        '_3Change Test Method ID_'], axis=1, result_type='reduce')
                rematch_list = rematch_list.fillna('')

                tmIDSeries = rematch_list.apply(lambda x: x['newtm'], axis=1, result_type='reduce')
                tmID = self.help.generate_unique_sql_string(tmIDSeries, sep=',', are_strings=True)
                tmID_sql = 'select distinct workitemid as newtm from workitem where workitemid IN ({0})'.format(tmID)

                # dsn_tns = cx_Oracle.makedsn(self.key.dest_cred.makedsn1, self.key.dest_cred.makedsn2,
                #                             self.key.dest_cred.makedsn3)
                # pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
                # conn = pool.acquire(user=self.key.dest_cred.user, password=self.key.dest_cred.password)
                # tmID_drop = pd.read_sql(tmID_sql, con=conn)
                # conn.close()
                tmID_drop = self.help.sql_query_utility(tmID_sql)
                # tm_lst_to_drop = self.help.dataframe_tolist(tmID_drop)
                # make match_bool = 'T'
                tm_frame['temp_tm'] = tm_frame.apply(
                    lambda x: x['TestMethodID'] if (x['_3Change Test Method ID_'] == '') else x[
                        '_3Change Test Method ID_'], axis=1, result_type='reduce')

                newmatch_tm = tm_frame.merge(tmID_drop, left_on=['temp_tm'], right_on=['NEWTM'], how='inner')
                newmatch_tm['match_bool'] = 'T'
                newmatch_tm['ExistingMethod(s)'] = newmatch_tm['temp_tm']

                tm_frame_nm = tm_frame.merge(tmID_drop, left_on=['temp_tm'], right_on=['NEWTM'], how='left')
                tm_frame_nm = tm_frame_nm.fillna('')
                tm_frame_nm = tm_frame_nm[tm_frame_nm['NEWTM'] == '']

                frames = [newmatch_tm, tm_frame_nm]
                tm_frame = pd.concat(frames)
                tm_frame = tm_frame.reset_index(drop=True)

                # tm_frame['match_bool'] = tm_frame.apply(lambda x: 'T' if ((x['match_bool'] != 'T') and ((x['_3Change Test Method ID_'] in (tmID_drop['WORKITEMID'])) or (x['TestMethodID'] in (tmID_drop['WORKITEMID'])))) else x['match_bool'],axis=1 ,result_type='reduce')
                # tm_frame['ExistingMethod(s)'] = tm_frame.apply(lambda x: x['_3Change Test Method ID_'] if (x['match_bool'] == 'T') and (x['ExistingMethod(s)'] == '') and (x['_3Change Test Method ID_'] in (tmID_drop['WORKITEMID'])) else x['ExistingMethod(s)'],axis=1 ,result_type='reduce')
                # tm_frame['ExistingMethod(s)'] = tm_frame.apply(lambda x: x['TestMethodID'] if (x['match_bool'] == 'T') and (x['ExistingMethod(s)'] == '') and (x['TestMethodID'] in (tmID_drop['WORKITEMID'])) else x['ExistingMethod(s)'],axis=1 ,result_type='reduce')

            # TM Frame output with new match_bool filled in
            tm_frame = tm_frame.fillna('')
            tm_frame = tm_frame.drop(columns=['Test Method ID', '_3Change Test Method ID_'])

            # multiple matches splitting on |
            tm_frame.loc[:, 'ExistingMethod(s)'] = tm_frame['ExistingMethod(s)'].astype('str')
            x = tm_frame.assign(**{'ExistingMethod(s)': tm_frame['ExistingMethod(s)'].str.split('|')})
            arr = x.explode('ExistingMethod(s)')
            arr.insert(1, "OLD_ExistingMethod(s)", tm_frame['ExistingMethod(s)'], True)
            tm_mod = arr.reset_index(drop=True)
            tm_mod = tm_mod.fillna('')

            # #Prepare Data Frame to _append to pickle file
            # df = tm_mod.drop_duplicates(['TestMethodID','Parameter_Consumable_Instrument','ExistingMethod(s)'])[['TestMethodID','Parameter_Consumable_Instrument','ExistingMethod(s)']]
            # df = df.fillna('')
            # df = df[df['ExistingMethod(s)' != '']]
            # df['Approve Match'] = 'Y'

            # # Convert tm_frame column names to readable format
            # df = df.rename(columns={'TestMethodID': 'Incoming Method ID',
            # 'Parameter_Consumable_Instrument': 'Incoming Reportable Parameter',
            # 'ExistingMethod(s)': 'Existing Method ID'
            # } ,inplace = True)

            # #Update Pickle File with matches from excel
            # previous_matches = self.help.read_pickle_dataframe('method_match_store')

            # Find Source Data from NEXUS for new matches
            match_ids = tm_mod[tm_mod['ExistingMethod(s)'] != '']
            match_ids = tm_mod.drop_duplicates(['ExistingMethod(s)'])[['ExistingMethod(s)']]
            match_ids = match_ids.reset_index(drop=True)

            # Prepare tm_mod - remove model rows for match frame
            # Remove Model Rows
            tm_mod = tm_mod[(tm_mod['MM_MatchID'] != 'Partners') & \
                            (tm_mod['MM_MatchID'] != 'Non Partner') & \
                            (tm_mod['MM_MatchID'] != 'Multi Param Match') & \
                            (tm_mod['MM_MatchID'] != 'Suggested Partner') & \
                            (tm_mod['MM_MatchID'] != 'Generic Template-ROI') & \
                            (tm_mod['MM_MatchID'] != 'Generic Template-PO') & \
                            (tm_mod['isTEKOPartner'] != True)]

            # Remove Columns from NEXUS that were added with models in tm_mod - tm_mod will be used for match_frame
            tm_mod = tm_mod.drop_duplicates(
                ['TestMethodID', 'TestMethodDesc', 'TestMethodVersionID', 'RefKey', 'Department',
                 'ProductCategoryPlatform', 'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence',
                 'ParameterListID',
                 'ParameterListDesc', 'ParamListVersionID', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType',
                 'InstrumentModel',
                 'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc',
                 'ParameterType', 'DataType',
                 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable', 'Mandatory', 'DecimalPlace',
                 'Calculation', 'DefaultValue',
                 'InstrumentFieldID', 'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest',
                 'SeparateContainersperRepeat',
                 'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'Refsys', 'frame', 'match_bool',
                 'JoinIndex', 'JoinKey', 'ExistingMethod(s)', 'GeneratedTMID', 'GeneratedTMID2', 'InputTMID'])
            order_tm = ['TestMethodID', 'TestMethodDesc', 'TestMethodVersionID', 'RefKey', 'Department',
                        'ProductCategoryPlatform', 'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence',
                        'ParameterListID', 'ParameterListDesc', 'ParamListVersionID', 'Cancellable', 'Modifiable',
                        'IntegratedInstrumentType', 'InstrumentModel', 'ParamSequence',
                        'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc', 'ParameterType',
                        'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable', 'Mandatory',
                        'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID', 'QuantityPerRepeat',
                        'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat', 'DefaultofRepeats',
                        'DestructiveTest', 'ContainerReuseTest', 'Refsys', 'frame', 'match_bool', 'JoinIndex',
                        'JoinKey', 'ExistingMethod(s)', 'GeneratedTMID', 'GeneratedTMID2', 'InputTMID']
            print('order pass', order_tm['TestMethodVersionID'])
            tm_mod = tm_mod.reindex(order_tm, axis=1, result_type='reduce')

            wi_id_str = self.help.generate_unique_sql_string(match_ids['ExistingMethod(s)'], sep=',', are_strings=True)
            sql = '''
                SELECT DISTINCT w.u_procedurenumber,
                w.workitemid,
                w.workitemdesc,
                w.workitemversionid,
                pi.paramlistid,
                pi.variantid,
                pi.paramlistversionid,
                pi.paramid,
                pi.paramtype,
                pi.datatypes, 
                pi.entryreftypeid,
                pi.displayformat,
                pi.transformrule
                FROM workitem w 
                JOIN (SELECT workitemid, MAX (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
                JOIN workitemitem wi ON  w.workitemid = wi.workitemid AND wi.workitemversionid = w.workitemversionid
                LEFT JOIN paramlistitem pi ON wi.keyid1 = pi.paramlistid AND wi.keyid3 = variantid
                JOIN (SELECT paramlistid, variantid, MAX (paramlistversionid) maxvers 
                FROM paramlist GROUP BY paramlistid, variantid) maxvers ON maxvers.paramlistid = pi.paramlistid AND maxvers.variantid = pi.variantid 
                AND maxvers.maxvers = pi.paramlistversionid
                -- procedurenumber doesn't start with 'LW'
                WHERE (w.u_procedurenumber NOT LIKE 'LW%' OR w.u_procedurenumber IS NULL)
                -- is active and not expired
                AND w.versionstatus != ('E') AND w.activeflag = 'Y' and pi.reportflag = 'Y' and pi.variantid like 'Reportable%' 
                -- no model methods or methods with TO, Track Only or GAIM
                AND w.workitemid NOT LIKE 'MODM%' AND w.workitemid NOT LIKE '% TO' AND w.workitemid NOT LIKE '%Track Only%' AND w.workitemid NOT LIKE '%GAIM%'       
                '''.format(
                "and w.workitemid IN (" + wi_id_str + ") AND UPPER(pi.variantid) LIKE 'REPORTABLE%' and pi.reportflag = 'Y' ")

            # Query DB
            sql_df = self.help.sql_query_utility(sql)
            # Join that information with the matching keys.
            match_df = pd.merge(tm_mod, sql_df, how='inner', right_on='WORKITEMID', left_on='ExistingMethod(s)')
            # Only take the parameter matches that were best
            match_df = self.help.match_best_keys(match_df, 'Parameter_Consumable_Instrument', 'PARAMID',
                                                 ['TestMethodID', 'Parameter_Consumable_Instrument'])
            # Merge matches with New_arr
            match_frame = pd.merge(match_df, new_arr, how='inner', left_on=['JoinIndex', 'JoinKey'],
                                   right_on=['index1', 'S_GCAS'])

            return tm_frame, match_frame
        else:
            return tm_frame, match_frame

    ## Choose Different IDs for the test methods and params
    def choice_tmparamid_ex(self, tm_frame):
        # DEAD CODE
        review_file_path = Path(key.input_path + 'input_frame' + '.csv')
        if review_file_path.is_file():
            # Read file from excel
            input_frame = self.help.read_excel(key.input_path + 'input_frame' + '.csv')
            input_frame = input_frame.fillna('')

            input_frame['JoinIndex'] = input_frame['JoinIndex'].astype(np.float64)
            tm_frame['JoinIndex'] = tm_frame['JoinIndex'].astype(np.float64)
            tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.strip()
            input_frame['Test Method ID'] = input_frame['Test Method ID'].str.strip()
            tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].str.strip()
            input_frame['Parameter ID'] = input_frame['Parameter ID'].str.strip()
            input_frame['JoinKey'] = input_frame['JoinKey'].astype(str)
            tm_frame['JoinKey'] = tm_frame['JoinKey'].astype(str)
            input_frame['FP GCAS'] = input_frame['FP GCAS'].astype(str)
            tm_frame['orig_TestMethodID'] = tm_frame['TestMethodID']
            tm_frame['orig_Param_Cons_ins'] = tm_frame['Parameter_Consumable_Instrument']
            tm_frame['orig_TestMethodDesc'] = tm_frame['TestMethodDesc']
            tm_frame['orig_RefKey'] = tm_frame['RefKey']
            tm_frame['orig_RefSys'] = tm_frame['Refsys']

            input_frame['NewTMDesc'] = input_frame['TestMethodDesc']

            new_tmid1 = pd.merge(tm_frame, input_frame[
                ['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID', '_3Change Test Method ID_', 'NewTMDesc',
                 'Procedure Source', 'Procedure Number', 'Parameter ID', '_4Change Parameter ID_']],
                                 left_on=['FPGCAS', 'JoinKey', 'JoinIndex', 'GeneratedTMID'],
                                 right_on=['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID'], how='inner')
            new_tmid2 = pd.merge(tm_frame, input_frame[
                ['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID', '_3Change Test Method ID_', 'NewTMDesc',
                 'Procedure Source', 'Procedure Number', 'Parameter ID', '_4Change Parameter ID_']],
                                 left_on=['FPGCAS', 'JoinKey', 'JoinIndex', 'GeneratedTMID2'],
                                 right_on=['FP GCAS', 'JoinKey', 'JoinIndex', 'Test Method ID'], how='inner')
            newframe = [new_tmid1, new_tmid2]
            tm_frame = pd.concat(newframe)
            tm_frame = tm_frame.fillna('')
            tm_frame = tm_frame[(tm_frame['TestMethodID'] != '')]
            tm_frame = tm_frame.drop_duplicates()
            tm_frame = tm_frame.reset_index(drop=True)
            tm_frame = tm_frame.drop(columns=['FP GCAS', 'Test Method ID', 'Parameter ID'])

            # FIND AND REPLACE TestMethodID in Calculations and Reflex Rules with new ID
            tm_frame['WORKITEMITEMRULE'] = tm_frame.apply(
                lambda x: x['WORKITEMITEMRULE'].replace(x['TestMethodID'], x['_3Change Test Method ID_']) if (
                        x['_3Change Test Method ID_'] != '') else x['WORKITEMITEMRULE'], axis=1, result_type='reduce')
            tm_frame['Calculation'] = tm_frame.apply(
                lambda x: x['Calculation'].replace(x['TestMethodID'], x['_3Change Test Method ID_']) if (
                        x['_3Change Test Method ID_'] != '') else x['Calculation'], axis=1, result_type='reduce')

            # # FIND AND REPLACE PARAMETER_CONSUMABLE_INSTRUMENTL in Reflex Rules and Calculations with new Param
            # tm_frame['paramrule'] = "}" + tm_frame['Parameter_Consumable_Instrument'] + "("
            # tm_frame['WORKITEMITEMRULE'] = tm_frame.apply(lambda x: x['WORKITEMITEMRULE'].replace(x['Parameter_Consumable_Instrument'],x['_4Change Parameter ID_']) if ((x['_4Change Parameter ID_'] != '') & (x['paramrule'] in x['WORKITEMITEMRULE'])) else x['WORKITEMITEMRULE'],axis=1 ,result_type='reduce')
            # tm_frame['paramcalc'] = "[" + tm_frame['Parameter_Consumable_Instrument'] + ";"
            # tm_frame['paramcalc2'] = "|" + tm_frame['Parameter_Consumable_Instrument'] + ";"
            # tm_frame['Calculation'] = tm_frame.apply(lambda x: x['Calculation'].replace(x['Parameter_Consumable_Instrument'],x['_4Change Parameter ID_']) if (x['_4Change Parameter ID_'] != '') & ((x['paramcalc'] in x['Calculation']) | (x['paramcalc2'] in x['Calculation'])) else x['Calculation'],axis=1 ,result_type='reduce')

            # Replace Test Method ID and Parameter ID
            tm_frame['TestMethodID'] = tm_frame.apply(
                lambda x: x['_3Change Test Method ID_'] if (x['_3Change Test Method ID_'] != '') & (
                        x['match_bool'] != 'T') else x['TestMethodID'], axis=1, result_type='reduce')
            tm_frame['ParameterListID'] = tm_frame.apply(
                lambda x: x['_3Change Test Method ID_'] if (x['_3Change Test Method ID_'] != '') & (
                        x['match_bool'] != 'T') else x['ParameterListID'], axis=1, result_type='reduce')
            tm_frame['Parameter_Consumable_Instrument'] = tm_frame.apply(
                lambda x: x['_4Change Parameter ID_'] if (x['_4Change Parameter ID_'] != '') & (
                        x['match_bool'] != 'T') else x['Parameter_Consumable_Instrument'], axis=1, result_type='reduce')

            # replace tm desc, refkey, refsys
            tm_frame['TestMethodDesc'] = tm_frame.apply(
                lambda x: x['NewTMDesc'] if (x['NewTMDesc'] != x['TestMethodDesc'] and x['NewTMDesc'] != '') else x[
                    'TestMethodDesc'], axis=1, result_type='reduce')
            # tm_frame['TestMethodDesc'] = tm_frame.apply(lambda x: x['TestMethodID'] if (x['_3Change Test Method ID_'] != '') & (x['NewTMDesc'] == x['TestMethodDesc']) else x['TestMethodDesc'], axis=1 ,result_type='reduce')
            tm_frame['Refsys'] = tm_frame.apply(lambda x: x['Procedure Source'] if (x['frame'] != 'enov') and (
                    x['RefKey'] != x['Procedure Source']) else x['RefKey'], axis=1, result_type='reduce')
            tm_frame['RefKey'] = tm_frame.apply(lambda x: x['Procedure Number'] if (x['frame'] != 'enov') and (
                    x['Refsys'] != x['Procedure Number']) else x['Refsys'], axis=1, result_type='reduce')

            # tm_frame = tm_frame.drop(columns = ['_3Change Test Method ID_','NewTMDesc','Procedure Source','Procedure Number','ExistingMethod(s)','_2ChangeExistingMethod_'])
            tm_frame = self.parameterlistdesc_uniformity(tm_frame)
            # Returns TM_Frame - updated, with model data, matched data, without new_arr columns
            return tm_frame
        else:
            print("No input_frame")
            return tm_frame

    ## Choose Different Model Assigned
    def choice_model_ex(self, tm_frame, new_arr):
        tm_frame_notmatch = tm_frame[(tm_frame['match_bool'] != 'T')]
        tm_frame_notmatch = tm_frame_notmatch.fillna('')
        if not tm_frame_notmatch.empty:
            # Split frames into matches and not matches
            tm_frame_not_touched = tm_frame[(tm_frame['match_bool'] == 'T')]
            tm_frame = tm_frame[(tm_frame['match_bool'] != 'T')]
            tm_frame = tm_frame.fillna('')
            model_only = tm_frame.drop_duplicates(['WORKITEMID'])[['WORKITEMID']]

            # GENERATE SQL STRING TO PULL BACK SOURCE DATA FROM TM_FRAME
            id_str = self.help.generate_unique_sql_string(model_only['WORKITEMID'], sep=',', are_strings=True)
            id_str = " and w.workitemid in (" + id_str + ") "
            print(id_str)

            new_model_met = self.ev.sandbox_pull_no_trn(id_str)
            new_model_met['ModelIndex'] = new_model_met.index.astype(str)

            # MERGE PULLED SOURCE DATA WITH TM_FRAME
            new_model_met = pd.merge(tm_frame, new_model_met, left_on=['WORKITEMID'], right_on=['WORKITEMID'],
                                     how='inner')
            new_model_met = new_model_met.fillna('')

            # SPLIT INTO GENERIC AND NON-GENERIC
            tm_generic_models = new_model_met[(new_model_met['WORKITEMID'] == 'MODM_GENERAL_Internal/External')]
            qcmethod = new_model_met[new_model_met['WORKITEMITEMID'] == '']
            source_data = new_model_met[(new_model_met['WORKITEMID'] != 'MODM_GENERAL_Internal/External') & (
                    new_model_met['WORKITEMITEMID'] != '')]

            # Approved and Non-Approved Models - any besides generic
            # DISCERN PARAM MATCH ROWS
            # check for param matches to determine how you treat the data
            report_params = source_data[
                (source_data['VARIANTID'].str.lower().str.contains('reportable', regex=True)) & (
                        source_data['REPORTFLAG'] == 'Y')]
            param_match = self.param_matcher(report_params)

            # find rows where one test method has multiple PCI's that match the PARAMID
            # param_match, multi_param_match = self.multi_param_match_finder(param_match)

            # print('Parameter Matches Found: ', len(param_match.drop_duplicates(['TestMethodID','PARAMID','Parameter_Consumable_Instrument','JoinIndex','JoinKey'])))
            # DISCERN PARAM PARTNERS and NON MATCHES
            partners, non_param_matches = self.model_partners_finder(source_data, param_match)
            print('Non Param Matches Found: ', len(non_param_matches))

            # FORMAT APPROVED OUTPUT FRAME
            approved_mm_match_out = self.match_output_formatter(param_match, partners, non_param_matches, source_data,
                                                                qcmethod)
            approved_mm_match_out['DataType'] = approved_mm_match_out.apply(
                lambda x: 'A' if ((x['WORKITEMID'] != '') and (x['MM_MatchID'] == 'Param Match')) else x['DataType'],
                axis=1, result_type='reduce')

            # Generic Model Matching "MODM_GENERAL_Internal/External"
            tm_frame_PO = tm_generic_models[(tm_generic_models['VARIANTID'] == 'Performance Options')]
            tm_frame_ROI = tm_generic_models[(tm_generic_models['VARIANTID'].isin(['Intermediate', 'Report Only']))]
            tm_frame_R = tm_generic_models[(tm_generic_models['VARIANTID'] == 'Reportable')]
            # Performance Option (PO) - no enovia data
            tm_frame_PO['MM_MatchID'] = 'Generic Template-PO'
            mm_combine_columns_param_PO = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE',
                                           'NUMREPLICATES', 'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE',
                                           'DATATYPES', 'ENTRYREFTYPEID', 'PARAMID']
            enov_combine_columns_param_PO = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                             'Reportable', 'Mandatory', 'Calculation', 'DefaultValue', 'DataType',
                                             'RefType', 'Parameter_Consumable_Instrument']
            tm_frame_PO = self.column_mapper(tm_frame_PO, enov_combine_columns_param_PO, mm_combine_columns_param_PO)
            tm_frame_PO['Units'] = ''
            tm_frame_PO['DecimalPlace'] = ''
            # Report Only AND Intermediate (ROI) Param List - Param, RefType, DataType, unit, rounding - From ENOVIA
            tm_frame_ROI['MM_MatchID'] = 'Generic Template-ROI'
            mm_combine_columns_param_ROI = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE',
                                            'NUMREPLICATES', 'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE',
                                            'M_DEFAULTVALUE']
            enov_combine_columns_param_ROI = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                              'Reportable', 'Mandatory', 'Calculation', 'DefaultValue']
            tm_frame_ROI = self.column_mapper(tm_frame_ROI, enov_combine_columns_param_ROI,
                                              mm_combine_columns_param_ROI)
            tm_frame_ROI = tm_frame_ROI.fillna('')
            tm_frame_ROI['DataType'] = tm_frame_ROI['orig_datatype']
            # Reportable Param List (R) - Param, RefType, unit, rounding - From ENOVIA
            tm_frame_R['MM_MatchID'] = 'Generic Template-R'
            mm_combine_columns_param_R = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE',
                                          'NUMREPLICATES', 'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE',
                                          'DATATYPES', 'ENTRYREFTYPEID']
            enov_combine_columns_param_R = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                            'Reportable', 'Mandatory', 'Calculation', 'DefaultValue', 'DataType',
                                            'RefType']
            tm_frame_R = self.column_mapper(tm_frame_R, enov_combine_columns_param_R, mm_combine_columns_param_R)
            tm_frame_R = tm_frame_R.fillna('')
            model_generic_frame = pd.concat([tm_frame_PO, tm_frame_ROI, tm_frame_R], ignore_index=True)

            # _append Generic, approved, and Matched methods
            frames = [model_generic_frame, approved_mm_match_out, tm_frame_not_touched]
            tm_frame = pd.concat(frames)
            tm_frame = self.label_bonus_parameters(tm_frame)
            tm_frame = tm_frame.drop(
                columns=['VARIANTID', 'BAT_SAP_DESCRIPTION', 'S_TEST_METHOD_SPECIFICS', 'S_CHARACTERISTIC', 'index1',
                         'S_GCAS'])  # tm_frame = self.create_PLSequence(tm_frame)

        tm_frame['ParameterListDesc'] = tm_frame.apply(lambda x: x['TestMethodID'] + x['PLVariant'], axis=1,
                                                       result_type='reduce')
        print('Model Choice Done')
        return tm_frame.fillna('')

    ##########################################################################################
    # Review Sheet Outputs
    ##########################################################################################
    def sme_review_output(self, tm_frame, new_arr, gcas_list, site_code_list, help, ui=False):
        # Review Steps
        # Prepare Test Method Frames for Review
        tm_frame_rev = tm_frame[(tm_frame['MM_MatchID'] != 'Partners') & \
                                (tm_frame['MM_MatchID'] != 'Non Partner') & \
                                (tm_frame['MM_MatchID'] != 'Multi Param Match') & \
                                (tm_frame['MM_MatchID'] != 'Suggested Partner') & \
                                (tm_frame['MM_MatchID'] != 'Generic Template-ROI') & \
                                (tm_frame['MM_MatchID'] != 'Generic Template-PO')]
        # Join New Arr
        review_output = pd.merge(tm_frame_rev, new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'],
                                 how='left')
        tm_frame_new_arr = pd.merge(tm_frame, new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'],
                                    how='left')  # Make match review frame for merging with tm_frame_initial
        gcas_str = ' '.join(gcas_list)
        site_code_str = ' '.join(site_code_list)
        if ui:
            tm_match_rev = help.read_pickle_dataframe('method_match_store_ui').fillna('')
            help.excel(tm_match_rev, 'REV_MatchDecisions_All' + site_code_str + "_" + gcas_str)
            tm_match_app = tm_match_rev.copy()
        else:
            tm_match_rev = help.read_pickle_dataframe('method_match_store').fillna('')
            # set 'y' to 'Y' in case of improper input
            tm_match_rev['Approve Match'] = tm_match_rev['Approve Match'].str.upper()
            help.excel(tm_match_rev, 'REV_MatchDecisions_All' + site_code_str + "_" + gcas_str)
            # Fill improper user inputs with 'N'
            tm_match_rev.loc[tm_match_rev['Approve Match'] != 'Y', 'Approve Match'] = 'N'
            tm_match_app = tm_match_rev[tm_match_rev['Approve Match'] == 'Y']
        order_tm_match = ['Incoming Method ID', 'Incoming Reportable Parameter', 'Existing Method ID']
        tm_match_app = tm_match_app.reindex(order_tm_match, axis=1, result_type='reduce')

        # Group by methods matched
        tm_match_app = tm_match_app.groupby(['Incoming Method ID', 'Incoming Reportable Parameter'])[
            'Existing Method ID'].apply('|'.join).reset_index()
        tm_match_app.rename(columns={
            'Incoming Method ID': 'M_TestMethodID',
            'Incoming Reportable Parameter': 'M_ParamID',
            'Existing Method ID': 'ExistingMethod(s)', }, inplace=True)

        # merge matched methods with tm_frame
        review_output = pd.merge(tm_match_app, review_output,
                                 right_on=['TestMethodID', 'Parameter_Consumable_Instrument'],
                                 left_on=['M_TestMethodID', 'M_ParamID'], how='right')

        # Rename Columns
        review_output.rename(columns=self.review_rename_dict, inplace=True)
        tm_frame_new_arr.rename(columns=self.review_rename_dict, inplace=True)

        # Reorder columns
        # Initial Sheet (combines site review and method review)
        order_tm_rev = ['FP GCAS', 'PART GCAS', 'PART TYPE', 'PART DESCRIPTION', 'Source Label(s)',
                        'isVendorMethod(0No,1Yes)', 'SPEC ROW', '_1Remove_', 'MatchedExisting(T)', 'ExistingMethod(s)',
                        '_2ChangeExistingMethod_', 'Test Method ID', '_3Change Test Method ID_', 'Model Assigned',
                        '_5Change Model Assigned_',
                        'TestMethodDesc', 'Procedure Source', 'Procedure Number', 'Parameter ID',
                        '_4Change Parameter ID_', 'CheckTestMethodSpecifics(0N,1Y)', 'TM OTHER NUM',
                        'TM ORIGIN', 'orig_tm_name', 'CHARACTERISTIC', 'CHARACTERISTIC SPECIFICS', 'TEST_METHOD_LOGIC',
                        'APPLICATION', 'SAMPLING',
                        'TEST METHOD SPECIFICS', 'TEST GROUP', 'RELEASE CRITERIA', 'LOWER SPECIFICATION LIMIT',
                        'LOWER RRL', 'LOWER TARGET', 'TARGET',
                        'UPPER TARGET', 'UPPER RRL', 'UPPER SPECIFICATION LIMIT', 'UNIT_OF_MEASURE',
                        'REPORT_TO_NEAREST', 'PLANT TESTING LEVEL', 'PLANT TESTING RETESTING',
                        'REPORT TYPE', 'ACTION REQUIRED', 'CRITICALITY FACTOR', 'BASIS', 'JoinIndex', 'JoinKey']
        review_output = review_output.reindex(order_tm_rev, axis=1, result_type='reduce')

        review_output = review_output.drop_duplicates(
            ['FP GCAS', 'PART GCAS', 'PART TYPE', 'PART DESCRIPTION', 'Source Label(s)', 'isVendorMethod(0No,1Yes)',
             'SPEC ROW', '_1Remove_', 'MatchedExisting(T)', 'ExistingMethod(s)',
             '_2ChangeExistingMethod_', 'Test Method ID', '_3Change Test Method ID_', 'Model Assigned',
             '_5Change Model Assigned_',
             'TestMethodDesc', 'Procedure Source', 'Procedure Number', 'Parameter ID', '_4Change Parameter ID_',
             'CheckTestMethodSpecifics(0N,1Y)', 'TM OTHER NUM',
             'TM ORIGIN', 'orig_tm_name', 'CHARACTERISTIC', 'CHARACTERISTIC SPECIFICS', 'TEST_METHOD_LOGIC',
             'APPLICATION', 'SAMPLING',
             'TEST METHOD SPECIFICS', 'TEST GROUP', 'RELEASE CRITERIA', 'LOWER SPECIFICATION LIMIT', 'LOWER RRL',
             'LOWER TARGET', 'TARGET',
             'UPPER TARGET', 'UPPER RRL', 'UPPER SPECIFICATION LIMIT', 'UNIT_OF_MEASURE', 'REPORT_TO_NEAREST',
             'PLANT TESTING LEVEL', 'PLANT TESTING RETESTING',
             'REPORT TYPE', 'ACTION REQUIRED', 'CRITICALITY FACTOR', 'BASIS', 'JoinIndex', 'JoinKey'])
        review_output = review_output.reset_index(drop=True)

        # Filter lists by part type
        # PKG
        tm_init_pkg = review_output[(review_output["PART TYPE"].str.contains('Packag'))]
        help.excel(tm_init_pkg, 'REV_PKG_' + site_code_str + "_" + gcas_str)
        # RM
        tm_init_rm = review_output[(review_output["PART TYPE"].str.contains('Raw Material'))]
        help.excel(tm_init_rm, 'REV_RM_' + site_code_str + "_" + gcas_str)
        # Formulation Part
        tm_init_fp = review_output[(review_output["PART TYPE"].str.contains('Formul'))]
        help.excel(tm_init_fp, 'REV_FP_' + site_code_str + "_" + gcas_str)

        return review_output
        tm_init_fp_mod = tm_frame_new_arr[(tm_frame_new_arr["PART TYPE"].str.contains('Formul'))]
        # tm_init_fp_met = tm_frame_meta[(tm_frame_meta["PART TYPE"].str.contains('Formul'))]
        # tm_init_fp_sit = tm_frame_site[(tm_frame_site["PART TYPE"].str.contains('Formul'))]
        help.excel(tm_init_fp, 'REV_FP_' + site_code_str + "_" + gcas_str)
        # help.excel(tm_init_fp_met,'REV_MethodOnly_FP')
        # help.excel(tm_init_fp_sit,'REV_SiteExclude_FP')
        # help.excel(tm_init_fp_mod, 'REV_Initial+Models_FP')
        # Catches any not rm, fp, or pkg data
        # tm_init_no = review_output[((~review_output["PART TYPE"].str.contains('Formul')) & (~review_output["PART TYPE"].str.contains('Raw Material')) & (review_output["PART TYPE"].str.contains('Packag')))]
        # tm_init_no_mod = tm_frame_new_arr[((~tm_frame_new_arr["PART TYPE"].str.contains('Formul')) & (~tm_frame_new_arr["PART TYPE"].str.contains('Raw Material')) & (tm_frame_new_arr["PART TYPE"].str.contains('Packag')))]
        # tm_init_no_met = tm_frame_meta[((~tm_frame_meta["PART TYPE"].str.contains('Formul')) & (~tm_frame_meta["PART TYPE"].str.contains('Raw Material')) & (tm_frame_meta["PART TYPE"].str.contains('Packag')))]
        # tm_init_no_sit = tm_frame_site[((~tm_frame_site["PART TYPE"].str.contains('Formul')) & (~tm_frame_site["PART TYPE"].str.contains('Raw Material')) & (tm_frame_site["PART TYPE"].str.contains('Packag')))]
        # help.excel(tm_init_no_met,'REV_Method_NO')
        # help.excel(tm_init_no_sit,'REV_SiteExclude_NO')
        # help.excel(tm_init_no, 'REV_Initial_NO')
        # help.excel(tm_init_no_mod, 'REV_Initial+Models_NO')
        return review_output

        return review_output

    def choice_review(self, tm_frame, new_arr, match_frame, review_frame, help):
        # Removes Unused Rows
        print('* CHOICE: tm_frame Number of Rows b4 removal : ', len(tm_frame))
        tm_frame = pd.merge(tm_frame, review_frame[
            ['JoinKey', 'JoinIndex', 'Test Method ID', 'TestMethod Desc', 'Model Assigned', 'Procedure Source',
             'Procedure Number', 'Parameter ID']], left_on=['JoinKey', 'JoinIndex', 'TestMethodID'],
                            right_on=['JoinKey', 'JoinIndex', 'Test Method ID'], how='right')
        print('* CHOICE: tm_frame Number of Rows after removal : ', len(tm_frame))
        # tm_frame = tm_frame.drop(columns = ['Test Method ID'])
        # help.excel(tm_frame,'CHOICE_tmframe_AfterRemove')

        print('* CHOICE: match_frame Number of Rows b4 removal : ', len(match_frame))
        match_frame = pd.merge(match_frame, review_frame[['JoinKey', 'JoinIndex', 'Test Method ID']],
                               left_on=['JoinKey', 'JoinIndex', 'TestMethodID'],
                               right_on=['JoinKey', 'JoinIndex', 'Test Method ID'], how='inner')
        print('* CHOICE: match_frame Number of Rows after removal : ', len(match_frame))
        # match_frame = match_frame.drop(columns = ['Test Method ID'])
        # help.excel(match_frame,'CHOICE_matchframe_AfterRemove')

        print('* CHOICE: new_arr Number of Rows b4 removal : ', len(new_arr))
        # help.excel(new_arr,'new_arr_b4remove')
        new_arr = pd.merge(new_arr, review_frame[['JoinKey', 'JoinIndex']], left_on=['S_GCAS', 'index1'],
                           right_on=['JoinKey', 'JoinIndex'], how='inner')
        new_arr = new_arr.drop(columns=['JoinKey', 'JoinIndex'])
        # help.excel(new_arr,'CHOICE_NewArr_AfterRemove')
        print('* CHOICE: new_arr Number of Rows after removal : ', len(new_arr))
        # tm_frame, new_arr, match_frame = self.choice_remove_ex(tm_frame, new_arr, match_frame, review_frame, ui = True)
        # Rematches NEXUS Methods
        review_frame['JoinIndex'] = review_frame['JoinIndex'].astype(np.float64)
        tm_frame['JoinIndex'] = tm_frame['JoinIndex'].astype(np.float64)
        match_frame['JoinIndex'] = match_frame['JoinIndex'].astype(np.float64)
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].str.strip()
        tm_frame['Test Method ID'] = tm_frame['Test Method ID'].str.strip()
        match_frame['TestMethodID'] = match_frame['TestMethodID'].str.strip()
        review_frame['Test Method ID'] = review_frame['Test Method ID'].str.strip()
        review_frame['JoinKey'] = review_frame['JoinKey'].astype(str)
        tm_frame['JoinKey'] = tm_frame['JoinKey'].astype(str)
        match_frame['JoinKey'] = match_frame['JoinKey'].astype(str)
        review_frame['Parameter ID'] = review_frame['Parameter ID'].str.strip()
        tm_frame['Parameter_Consumable_Instrument'] = tm_frame['Parameter_Consumable_Instrument'].str.strip()
        tm_frame['match_bool'] = tm_frame.apply(lambda x: 'T' if (x['Test Method ID'] != x['TestMethodID']) else '',
                                                axis=1, result_type='reduce')
        # help.excel(tm_frame,'CHOICE_tmframe_newMatchBool')

        # multiple matches splitting on |
        tm_frame.loc[:, 'Test Method ID'] = tm_frame['Test Method ID'].astype('str')
        x = tm_frame.assign(**{'Test Method ID': tm_frame['Test Method ID'].str.split('|')})
        arr = x.explode('Test Method ID')
        arr.insert(1, "OLD_ExistingMethod(s)", tm_frame['Test Method ID'], True)
        tm_mod = arr.reset_index(drop=True)
        tm_mod = tm_mod.fillna('')
        # help.excel(tm_mod,'CHOICE_tmframe_split')
        # Find Source Data from NEXUS for new matches
        match_ids = tm_mod[tm_mod['Test Method ID'] != '']
        match_ids = tm_mod.drop_duplicates(['Test Method ID'])
        match_ids = match_ids.reset_index(drop=True)
        # help.excel(match_ids,"match_ids")

        # Prepare tm_mod - remove model rows for match frame
        # Remove Model Rows
        tm_mod = tm_mod[(tm_mod['MM_MatchID'] != 'Partners') & \
                        (tm_mod['MM_MatchID'] != 'Non Partner') & \
                        (tm_mod['MM_MatchID'] != 'Multi Param Match') & \
                        (tm_mod['MM_MatchID'] != 'Suggested Partner') & \
                        (tm_mod['MM_MatchID'] != 'Generic Template-ROI') & \
                        (tm_mod['MM_MatchID'] != 'Generic Template-PO') & \
                        (tm_mod['isTEKOPartner'] != True)]

        # Remove Columns from NEXUS that were added with models in tm_mod - tm_mod will be used for match_frame
        tm_mod = tm_mod.drop_duplicates(
            ['TestMethodID', 'TestMethodDesc', 'TestMethodVersionID', 'RefKey', 'Department',
             'ProductCategoryPlatform', 'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
             'ParameterListDesc', 'ParamListVersionID', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType',
             'InstrumentModel',
             'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc', 'ParameterType',
             'DataType',
             'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable', 'Mandatory', 'DecimalPlace', 'Calculation',
             'DefaultValue',
             'InstrumentFieldID', 'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest',
             'SeparateContainersperRepeat',
             'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'Refsys', 'frame', 'match_bool', 'JoinIndex',
             'JoinKey', 'Test Method ID', 'TestMethod Desc', 'Model Assigned', 'Procedure Source', 'Procedure Number',
             'Parameter ID'])
        order_tm = ['TestMethodID', 'TestMethodDesc', 'TestMethodVersionID', 'RefKey', 'Department',
                    'ProductCategoryPlatform', 'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence',
                    'ParameterListID', 'ParameterListDesc', 'ParamListVersionID', 'Cancellable', 'Modifiable',
                    'IntegratedInstrumentType', 'InstrumentModel', 'ParamSequence', 'Parameter_Consumable_Instrument',
                    'SuggestedParameter', 'ParameterDesc', 'ParameterType', 'DataType', 'Replicates', 'TMAttribute',
                    'Units', 'RefType', 'Reportable', 'Mandatory', 'DecimalPlace', 'Calculation', 'DefaultValue',
                    'InstrumentFieldID', 'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest',
                    'SeparateContainersperRepeat', 'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest',
                    'Refsys', 'frame', 'match_bool', 'JoinIndex', 'JoinKey', 'Test Method ID', 'TestMethod Desc',
                    'Model Assigned', 'Procedure Source', 'Procedure Number', 'Parameter ID']
        tm_mod = tm_mod.reindex(order_tm, axis=1, result_type='reduce')

        wi_id_str = help.generate_unique_sql_string(match_ids['Test Method ID'], sep=',', are_strings=True)
        sql = '''
            SELECT DISTINCT w.u_procedurenumber,
            w.workitemid,
            w.workitemdesc,
            w.workitemversionid,
            pi.paramlistid,
            pi.variantid,
            pi.paramlistversionid,
            pi.paramid,
            pi.paramtype,
            pi.datatypes, 
            pi.entryreftypeid,
            pi.displayformat,
            pi.transformrule
            FROM workitem w 
            JOIN (SELECT workitemid, MAX (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
            JOIN workitemitem wi ON  w.workitemid = wi.workitemid AND wi.workitemversionid = w.workitemversionid
            LEFT JOIN paramlistitem pi ON wi.keyid1 = pi.paramlistid AND wi.keyid3 = variantid
            JOIN (SELECT paramlistid, variantid, MAX (paramlistversionid) maxvers 
            FROM paramlist GROUP BY paramlistid, variantid) maxvers ON maxvers.paramlistid = pi.paramlistid AND maxvers.variantid = pi.variantid 
            AND maxvers.maxvers = pi.paramlistversionid
            -- procedurenumber doesn't start with 'LW'
            WHERE (w.u_procedurenumber NOT LIKE 'LW%' OR w.u_procedurenumber IS NULL)
            -- is active and not expired
            AND w.versionstatus != ('E') AND w.activeflag = 'Y' and pi.reportflag = 'Y' and pi.variantid like 'Reportable%' 
            -- no model methods or methods with TO, Track Only or GAIM
            AND w.workitemid NOT LIKE 'MODM%' AND w.workitemid NOT LIKE '% TO' AND w.workitemid NOT LIKE '%Track Only%' AND w.workitemid NOT LIKE '%GAIM%'       
            '''.format(
            "and w.workitemid IN (" + wi_id_str + ") AND UPPER(pi.variantid) LIKE 'REPORTABLE%' and pi.reportflag = 'Y' ")

        # Query DB
        sql_df = self.help.sql_query_utility(sql)
        # help.excel(sql_df, "sql_df")
        # Join that information with the matching keys.
        match_df = pd.merge(tm_mod, sql_df, how='inner', right_on='WORKITEMID', left_on='Test Method ID')
        # help.excel(match_df, "match_df_check")
        # Only take the parameter matches that were best
        match_df = help.match_best_keys(match_df, 'Parameter_Consumable_Instrument', 'PARAMID',
                                        ['TestMethodID', 'Parameter_Consumable_Instrument'])
        # Merge matches with New_arr
        match_frame = pd.merge(match_df, new_arr, how='inner', left_on=['JoinIndex', 'JoinKey'],
                               right_on=['index1', 'S_GCAS'])
        # help.excel(match_frame,'CHOICE_matchframe_new')

        print("** Just completed rematching **")

        tm_frame['orig_TestMethodID'] = tm_frame['Test Method ID']
        tm_frame['orig_Param_Cons_ins'] = tm_frame['Parameter ID']
        tm_frame['orig_TestMethodDesc'] = tm_frame['TestMethod Desc']
        tm_frame['orig_RefKey'] = tm_frame['Procedure Number']
        tm_frame['orig_RefSys'] = tm_frame['Procedure Source']

        tm_frame['WORKITEMITEMRULE'] = tm_frame['WORKITEMITEMRULE'].astype(str)
        tm_frame['Calculation'] = tm_frame['Calculation'].astype(str)
        tm_frame['TestMethodID'] = tm_frame['TestMethodID'].astype(str)
        tm_frame['Test Method ID'] = tm_frame['Test Method ID'].astype(str)

        # FIND AND REPLACE TestMethodID in Calculations and Reflex Rules with new ID
        tm_frame['WORKITEMITEMRULE'] = tm_frame.apply(
            lambda x: x['WORKITEMITEMRULE'].replace(x['TestMethodID'], x['Test Method ID']) if (
                    x['Test Method ID'] != x['TestMethodID']) else x['WORKITEMITEMRULE'], axis=1, result_type='reduce')
        tm_frame['Calculation'] = tm_frame.apply(
            lambda x: x['Calculation'].replace(x['TestMethodID'], x['Test Method ID']) if (
                    x['Test Method ID'] != x['TestMethodID']) else x['Calculation'], axis=1, result_type='reduce')
        # FIND AND REPLACE PARAMETER_CONSUMABLE_INSTRUMENTL in Reflex Rules and Calculations with new Param
        tm_frame['WORKITEMITEMRULE'] = tm_frame.apply(
            lambda x: x['WORKITEMITEMRULE'].replace(x['Parameter_Consumable_Instrument'], x['Parameter ID']) if (
                    (x['Parameter ID'] != x['Parameter_Consumable_Instrument']) & (
                    x['Parameter ID'] in x['WORKITEMITEMRULE'])) else x['WORKITEMITEMRULE'], axis=1,
            result_type='reduce')
        tm_frame['Calculation'] = tm_frame.apply(
            lambda x: x['Calculation'].replace(x['Parameter_Consumable_Instrument'], x['Parameter ID']) if (
                    x['Parameter ID'] in x['Calculation']) else x['Calculation'], axis=1, result_type='reduce')
        tm_frame['RefKey'] = tm_frame.apply(
            lambda x: x['Procedure Source'] if (x['frame'] != 'enov') and (x['RefKey'] != x['Procedure Source']) else x[
                'RefKey'], axis=1, result_type='reduce')
        tm_frame['Refsys'] = tm_frame.apply(
            lambda x: x['Procedure Number'] if (x['frame'] != 'enov') and (x['Refsys'] != x['Procedure Number']) else x[
                'Refsys'], axis=1, result_type='reduce')

        # tm_frame = tm_frame.drop('TestMethodID', 'TestMethodDesc', '')
        tm_frame['TestMethodID'] = tm_frame.apply(
            lambda x: x['Test Method ID'] if x['TestMethodID'] != x['Test Method ID'] else x['TestMethodID'], axis=1,
            result_type='reduce')
        tm_frame['TestMethodDesc'] = tm_frame.apply(
            lambda x: x['TestMethod Desc'] if x['TestMethodDesc'] != x['TestMethod Desc'] else x['TestMethodDesc'],
            axis=1, result_type='reduce')
        tm_frame = self.parameterlistdesc_uniformity(tm_frame)
        # help.excel(tm_frame,"tm_frame_check")
        print("** Just completed replacing TM, ParamID **")
        # tm_frame, match_frame = self.choice_rematch_ex(tm_frame, match_frame, new_arr)
        # Renames test methods, refkey, tmdescription
        # tm_frame = self.choice_tmparamid_ex(tm_frame)
        # Assigns New Models
        model = tm_frame[tm_frame['Model Assigned'] != '']
        # Prepare tm_frame + matches
        # Remove Model Rows
        tm_frame = tm_frame[(tm_frame['MM_MatchID'] != 'Partners') & \
                            (tm_frame['MM_MatchID'] != 'Non Partner') & \
                            (tm_frame['MM_MatchID'] != 'Multi Param Match') & \
                            (tm_frame['MM_MatchID'] != 'Suggested Partner') & \
                            (tm_frame['MM_MatchID'] != 'Generic Template-ROI') & \
                            (tm_frame['MM_MatchID'] != 'Generic Template-PO')]
        # temp solution
        tm_frame['orig_datatype'] = tm_frame['DataType']
        # remove new_arr columns
        tm_frame = tm_frame.drop_duplicates(
            ['WORKITEMID', 'TestMethodID', 'TestMethodDesc', 'TestMethodVersionID', 'RefKey', 'Department',
             'ProductCategoryPlatform', 'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID',
             'ParameterListDesc', 'ParamListVersionID', 'Cancellable', 'Modifiable', 'IntegratedInstrumentType',
             'InstrumentModel',
             'ParamSequence', 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc', 'ParameterType',
             'DataType',
             'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable', 'Mandatory', 'DecimalPlace', 'Calculation',
             'DefaultValue',
             'InstrumentFieldID', 'QuantityPerRepeat', 'QuantityUnits', 'SeperateContainersperTest',
             'SeparateContainersperRepeat',
             'DefaultofRepeats', 'DestructiveTest', 'ContainerReuseTest', 'Refsys', 'frame', 'isCharacterDuplicate',
             'isVendorMethod',
             'isTEKOPartner', 'match_bool', 'JoinIndex', 'JoinKey', 'isCharacterStillDuplicate', 'isMatchModel',
             'orig_datatype', 'orig_TestMethodID', 'orig_Param_Cons_ins', 'orig_TestMethodDesc', 'orig_RefKey',
             'orig_RefSys', 'Model Assigned', 'source_label_s_field'])
        tm_frame = tm_frame.reset_index(drop=True)
        order_tm_mod = ['WORKITEMID', 'TestMethodID', 'TestMethodDesc', 'TestMethodVersionID', 'RefKey', 'Department',
                        'ProductCategoryPlatform', 'TestingLabType', 'WorkAreaType', 'PLVariant', 'PLSequence',
                        'ParameterListID', 'ParameterListDesc', 'ParamListVersionID', 'Cancellable', 'Modifiable',
                        'IntegratedInstrumentType', 'InstrumentModel', 'ParamSequence',
                        'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc', 'ParameterType',
                        'DataType', 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable', 'Mandatory',
                        'DecimalPlace', 'Calculation', 'DefaultValue', 'InstrumentFieldID', 'QuantityPerRepeat',
                        'QuantityUnits', 'SeperateContainersperTest', 'SeparateContainersperRepeat', 'DefaultofRepeats',
                        'DestructiveTest', 'ContainerReuseTest', 'Refsys', 'frame', 'isCharacterDuplicate',
                        'isVendorMethod', 'isInternalMethod', 'isTEKOPartner', 'source_label_s_field', 'match_bool',
                        'JoinIndex', 'JoinKey', 'isCharacterStillDuplicate', 'isMatchModel', 'orig_datatype',
                        'orig_TestMethodID', 'orig_Param_Cons_ins', 'orig_TestMethodDesc', 'orig_RefKey', 'orig_RefSys',
                        'Model Assigned']
        tm_frame = tm_frame.reindex(order_tm_mod, axis=1, result_type='reduce')
        # ch_mod = review_frame.fillna('')
        # help.excel(tm_frame,"tm_frame_chcek0")

        # Split frames into matches and not matches
        tm_frame_not_touched = tm_frame[(tm_frame['match_bool'] == 'T')]
        tm_frame = tm_frame[(tm_frame['match_bool'] != 'T')]
        tm_frame = tm_frame.fillna('')
        tm_frame = tm_frame.reset_index(drop=True)

        # replace workitemid with value in change model assigned
        tm_frame['WORKITEMID'] = tm_frame.apply(
            lambda x: x['Model Assigned'] if ((x['Model Assigned'] != '') and (x['Model Assigned'] != 'nan')) else x[
                'WORKITEMID'], axis=1, result_type='reduce')
        # tm_frame['WORKITEMID'] = tm_frame.apply(lambda x: x['_5Change Model Assigned_'] if ((x['_5Change Model Assigned_'] != '') and (x['_5Change Model Assigned_'] != 'nan')) else x['WORKITEMID'],axis=1 ,result_type='reduce')
        tm_frame['WORKITEMID'] = tm_frame.apply(
            lambda x: 'MODM_GENERAL_Internal/External' if (x['WORKITEMID'] == '') else x['WORKITEMID'], axis=1,
            result_type='reduce')
        # help.excel(tm_frame,"tm_frame_chcek1")
        # MODEL MATCHING MAIN
        tm_frame = self.model_match_prepper(tm_frame, new_arr)
        # help.excel(tm_frame,"tm_frame_chcek2")

        tm_frame = tm_frame.fillna('')
        model_only = tm_frame.drop_duplicates(['WORKITEMID'])[['WORKITEMID']]
        # help.excel(model_only,"model_only")

        # GENERATE SQL STRING TO PULL BACK SOURCE DATA FROM TM_FRAME
        id_str = help.generate_unique_sql_string(model_only['WORKITEMID'], sep=',', are_strings=True)
        id_str = " and w.workitemid in (" + id_str + ") "
        new_model_met = self.ev.sandbox_pull_no_trn(id_str)
        new_model_met['ModelIndex'] = new_model_met.index.astype(str)

        # MERGE PULLED SOURCE DATA WITH TM_FRAME
        new_model_met = pd.merge(tm_frame, new_model_met, left_on=['WORKITEMID'], right_on=['WORKITEMID'], how='inner')

        # SPLIT INTO GENERIC AND NON-GENERIC
        tm_generic_models = new_model_met[new_model_met['WORKITEMID'] == 'MODM_GENERAL_Internal/External']

        source_data = new_model_met[new_model_met['WORKITEMID'] != 'MODM_GENERAL_Internal/External']

        # Approved and Non-Approved Models - any besides generic
        # DISCERN PARAM MATCH ROWS
        # check for param matches to determine how you treat the data
        param_match = self.param_matcher(source_data)
        # find rows where one test method has multiple PCI's that match the PARAMID
        param_match, multi_param_match = self.multi_param_match_finder(param_match)
        print('Parameter Matches Found: ', len(param_match.drop_duplicates(
            ['TestMethodID', 'Parameter_Consumable_Instrument', 'JoinIndex', 'JoinKey'])))
        # DISCERN PARAM PARTNERS and NON MATCHES
        partners, non_param_matches, multi_partners = self.model_partners_finder(source_data, param_match,
                                                                                 multi_param_match)
        print('Non Param Matches Found: ', len(non_param_matches))

        # FORMAT APPROVED OUTPUT FRAME
        approved_mm_match_out = self.match_output_formatter(param_match, partners, non_param_matches, source_data,
                                                            qcmethod)
        approved_mm_match_out['DataType'] = approved_mm_match_out.apply(
            lambda x: 'A' if ((x['WORKITEMID'] != '') and (x['MM_MatchID'] == 'Param Match')) else x['DataType'],
            axis=1, result_type='reduce')

        # Generic Model Matching "MODM_GENERAL_Internal/External"
        tm_frame_PO = tm_generic_models[(tm_generic_models['VARIANTID'] == 'Performance Options')]
        tm_frame_ROI = tm_generic_models[(tm_generic_models['VARIANTID'].isin(['Intermediate', 'Report Only']))]
        tm_frame_R = tm_generic_models[(tm_generic_models['VARIANTID'] == 'Reportable')]
        # Performance Option (PO) - no enovia data
        tm_frame_PO['MM_MatchID'] = 'Generic Template-PO'
        mm_combine_columns_param_PO = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE', 'NUMREPLICATES',
                                       'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE', 'DATATYPES',
                                       'ENTRYREFTYPEID', 'PARAMID']
        enov_combine_columns_param_PO = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                         'Reportable', 'Mandatory', 'Calculation', 'DefaultValue', 'DataType',
                                         'RefType', 'Parameter_Consumable_Instrument']
        tm_frame_PO = self.column_mapper(tm_frame_PO, enov_combine_columns_param_PO, mm_combine_columns_param_PO)
        tm_frame_PO['Units'] = ''
        tm_frame_PO['DecimalPlace'] = ''
        # Report Only AND Intermediate (ROI) Param List - Param, RefType, DataType, unit, rounding - From ENOVIA
        tm_frame_ROI['MM_MatchID'] = 'Generic Template-ROI'
        mm_combine_columns_param_ROI = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE', 'NUMREPLICATES',
                                        'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE']
        enov_combine_columns_param_ROI = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                          'Reportable', 'Mandatory', 'Calculation', 'DefaultValue']
        tm_frame_ROI = self.column_mapper(tm_frame_ROI, enov_combine_columns_param_ROI, mm_combine_columns_param_ROI)
        tm_frame_ROI = tm_frame_ROI.fillna('')
        tm_frame_ROI['DataType'] = tm_frame_ROI['orig_datatype']
        # Reportable Param List (R) - Param, RefType, unit, rounding - From ENOVIA
        tm_frame_R['MM_MatchID'] = 'Generic Template-R'
        mm_combine_columns_param_R = ['VARIANTID', 'WORKITEM_SEQUENCE', 'USERSEQUENCE', 'PARAMTYPE', 'NUMREPLICATES',
                                      'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_DEFAULTVALUE', 'DATATYPES',
                                      'ENTRYREFTYPEID']
        enov_combine_columns_param_R = ['PLVariant', 'PLSequence', 'ParamSequence', 'ParameterType', 'Replicates',
                                        'Reportable', 'Mandatory', 'Calculation', 'DefaultValue', 'DataType', 'RefType']
        tm_frame_R = self.column_mapper(tm_frame_R, enov_combine_columns_param_R, mm_combine_columns_param_R)
        tm_frame_R = tm_frame_R.fillna('')
        model_generic_frame = pd.concat([tm_frame_PO, tm_frame_ROI, tm_frame_R], ignore_index=True)

        # _append Generic, approved, and Matched methods
        # help.excel(approved_mm_match_out,'MOD_approved_mm_match_out')
        frames = [model_generic_frame, approved_mm_match_out, tm_frame_not_touched]
        tm_frame = pd.concat(frames)
        tm_frame = self.label_bonus_parameters(tm_frame)
        tm_frame = tm_frame.drop(
            columns=['BAT_SAP_DESCRIPTION', 'S_TEST_METHOD_SPECIFICS', 'S_CHARACTERISTIC', 'index1', 'S_GCAS'], axis=1)
        # tm_frame = self.create_PLSequence(tm_frame)
        # help.excel(tm_frame,'CHOICE_MODEL_OUTPUT')
        return tm_frame, new_arr, match_frame, review_frame

    def master_remove_stage(self, tm_frame, new_arr):
        tm_frame = tm_frame[tm_frame['MASTER_GCAS'].ne('') & tm_frame['MASTER_GCAS'].ne('Checking...')]
        tm_new_arr = tm_frame.merge(new_arr[
                                        ['S_NO', 'S_GCAS', 'index1', 'S_CHARACTERISTIC', 'S_CHARACTERISTIC_SPECIFICS',
                                         'S_TM_NAME', 'TEST_METHOD_LOGIC', 'TEST_METHOD_ORIGIN',
                                         'S_OTHER_TEST_METHOD_NUMBER', 'S_TEST_METHOD_SPECIFICS',
                                         'TEST_METHOD_REF_DOC_NAME', 'S_SAMPLING', 'SUBGROUP', 'PLANT_TESTING_LEVEL',
                                         'PLANT_TESTING_RETESTING', 'RETESTING_UNIT_OF_MEASURE',
                                         'LOWER_SPECIFICATION_LIMIT', 'LOWER_RRL', 'LOWER_TARGET', 'S_TARGET',
                                         'UPPER_TARGET', 'UPPER_RRL', 'UPPER_SPECIFICATION_LIMIT', 'UNIT_OF_MEASURE',
                                         'REPORT_TO_NEAREST', 'REPORT_TYPE', 'RELEASE_CRITERIA', 'ACTION_REQUIRED',
                                         'CRITICALITY_FACTOR', 'S_BASIS', 'S_TEST_GROUP', 'S_APPLICATION',
                                         'REFERENCE_SPECIFICATION_TYPE', 'REFERENCE_NAME', 'REFERENCE_REVISION',
                                         'REFERENCE_TYPE']]
                                    , left_on=['JoinKey', 'JoinIndex'], right_on=['S_GCAS', 'index1'], how='inner')
        master_frame = tm_new_arr.fillna('')
        master_frame = master_frame.drop(
            columns=['PART_DESC', 'PART_TYPE', 'JoinKey', 'JoinIndex', 'index1', 'S_GCAS', 'isCharacterDuplicate',
                     'isVendorMethod', 'isInternalMethod', 'isCharacterStillDuplicate'],
            axis=1)  # ,'NAME','REVISION','BAP_VERSION','BAP_TYPE','BAP_DESCRIPTION','BAP_SAP_DESCRIPTION','PRODUCT_CATEGORY_PLATFORM','SEGMENT','BAP_SAP_TYPE','BAP_STATUS','BRAND','AUTHORIZED_TO_PRODUCE','AUTHORIZED_TO_USE','AUTHORIZED','ACTIVATED',],axis=1 ,result_type='reduce')
        master_frame = master_frame.drop_duplicates().fillna('')
        # Future Release pull from saved masters and provide "defaults"
        # sql = 'select * from a_master_remove where MASTER_GCAS,MASTER_VERSION IN ({})'.format_sql
        # removes rows from m
        # master_frame = master_frame.merge(df_sql,on = ['MASTER_GCAS','MASTER_VERSION'])
        master_frame['Remove'] = ''
        return master_frame.fillna(''), tm_new_arr.fillna('')

    def master_remove_exec(self, master_frame, tm_frame, tm_new_arr):
        if master_frame.empty:
            tm_frame = tm_frame[tm_frame['MASTER_GCAS'] == '']
            # tm_frame = tm_frame[tm_frame['MASTER_GCAS'].ne('') & tm_frame['MASTER_GCAS'].ne('Checking...')]
            return tm_frame
        else:
            # read master options back in - hypothetical as this will be done in the UI
            tm_new_arr = tm_new_arr.fillna('')

            # Remove unneccesary columns from master before join
            master_frame = master_frame[
                ['MASTER_GCAS', 'MASTER_VERSION', 'GeneratedTMID', 'Parameter_Consumable_Instrument',
                 'S_CHARACTERISTIC', 'S_CHARACTERISTIC_SPECIFICS', 'S_TM_NAME', 'TEST_METHOD_LOGIC'
                    , 'TEST_METHOD_ORIGIN', 'S_OTHER_TEST_METHOD_NUMBER',
                 'S_TEST_METHOD_SPECIFICS', 'TEST_METHOD_REF_DOC_NAME', 'S_SAMPLING', 'SUBGROUP', 'PLANT_TESTING_LEVEL',
                 'PLANT_TESTING_RETESTING',
                 'RETESTING_UNIT_OF_MEASURE', 'LOWER_SPECIFICATION_LIMIT', 'LOWER_RRL', 'LOWER_TARGET', 'S_TARGET',
                 'UPPER_TARGET', 'UPPER_RRL',
                 'UPPER_SPECIFICATION_LIMIT', 'UNIT_OF_MEASURE', 'REPORT_TO_NEAREST', 'REPORT_TYPE', 'RELEASE_CRITERIA',
                 'ACTION_REQUIRED', 'CRITICALITY_FACTOR',
                 'S_BASIS', 'S_TEST_GROUP', 'S_APPLICATION']]
            self.help.excel(master_frame, 'master_frame-test1.0')

            master_frame = master_frame.fillna('')
            # merge masters back with tm_new_arr to add back join index and join key
            tm_frame_a = tm_new_arr.merge(master_frame,
                                          on=['MASTER_GCAS', 'MASTER_VERSION', 'GeneratedTMID',
                                              'Parameter_Consumable_Instrument', 'S_CHARACTERISTIC',
                                              'S_CHARACTERISTIC_SPECIFICS', 'S_TM_NAME', 'TEST_METHOD_LOGIC'
                                              , 'TEST_METHOD_ORIGIN', 'S_OTHER_TEST_METHOD_NUMBER',
                                              'S_TEST_METHOD_SPECIFICS', 'TEST_METHOD_REF_DOC_NAME', 'S_SAMPLING',
                                              'SUBGROUP', 'PLANT_TESTING_LEVEL', 'PLANT_TESTING_RETESTING',
                                              'RETESTING_UNIT_OF_MEASURE', 'LOWER_SPECIFICATION_LIMIT', 'LOWER_RRL',
                                              'LOWER_TARGET', 'S_TARGET', 'UPPER_TARGET', 'UPPER_RRL',
                                              'UPPER_SPECIFICATION_LIMIT', 'UNIT_OF_MEASURE', 'REPORT_TO_NEAREST',
                                              'REPORT_TYPE', 'RELEASE_CRITERIA', 'ACTION_REQUIRED',
                                              'CRITICALITY_FACTOR',
                                              'S_BASIS', 'S_TEST_GROUP', 'S_APPLICATION'],
                                          how='inner')

            tm_frame_a = tm_frame_a[
                ['TestMethodID', 'TestMethodDesc', 'RefKey', 'Department', 'ProductCategoryPlatform', 'TestingLabType',
                 'WorkAreaType', 'PLVariant', 'PLSequence', 'ParameterListID', 'ParameterListDesc', 'Cancellable',
                 'Modifiable', 'IntegratedInstrumentType', 'InstrumentModel', 'ParamSequence',
                 'Parameter_Consumable_Instrument', 'SuggestedParameter', 'ParameterDesc', 'ParameterType', 'DataType',
                 'Replicates', 'TMAttribute', 'Units', 'RefType', 'Reportable', 'Mandatory', 'DecimalPlace',
                 'Calculation', 'DefaultValue', 'InstrumentFieldID', 'QuantityPerRepeat', 'QuantityUnits',
                 'SeperateContainersperTest', 'SeparateContainersperRepeat', 'DefaultofRepeats', 'DestructiveTest',
                 'ContainerReuseTest', 'JoinKey', 'JoinIndex', 'tm_gcas', 'Refsys', 'Category', 'GeneratedTMID',
                 'PART_TYPE', 'PART_DESC', 'MASTER_GCAS', 'MASTER_VERSION', 'frame', 'isCharacterDuplicate',
                 'isVendorMethod', 'isInternalMethod', 'MicroMethod', 'isCharacterStillDuplicate', 'orig_datatype']]
            tm_frame_a = tm_frame_a.copy().fillna('')

            tm_frame = tm_frame.fillna('')
            tm_frame = tm_frame[tm_frame['MASTER_GCAS'] == '']
            # tm_frame = tm_frame[tm_frame['MASTER_GCAS'].ne('') & tm_frame['MASTER_GCAS'].ne('Checking...')]

            frames = [tm_frame, tm_frame_a]
            tm_frame = pd.concat(frames)

            return tm_frame

    # Master tm_frame review
    def master_tmrev_stage(self, tm_frame):
        master_tmrev = tm_frame[(tm_frame['MASTER_GCAS'] != '') & (tm_frame['match_bool'] != 'T')]

        master_tmrev = master_tmrev.drop(columns=['PART_DESC', 'PART_TYPE', 'JoinKey', 'JoinIndex', 'ParamSequence'])

        master_tmrev = master_tmrev[
            ['MASTER_GCAS', 'MASTER_VERSION', 'TestMethodID', 'Parameter_Consumable_Instrument', 'source_label_s_field',
             'TestMethodDesc', 'RefKey', 'Refsys', 'GeneratedTMID', 'SuggestedParameter']]
        master_tmrev = master_tmrev.drop_duplicates().fillna('')

        #
        return master_tmrev.fillna('')

    def main_tmrev_stage(self, tm_frame):
        # Prepare Output for Main Review Page (No Matches, No Masters)
        # drops columns and duplicates removes matches
        main_tmrev = tm_frame[(tm_frame['match_bool'] != 'T') & (tm_frame['MASTER_GCAS'] == '')]
        main_tmrev = main_tmrev[['PART_TYPE', 'JoinKey', 'PART_DESC', 'TestMethodID', 'Parameter_Consumable_Instrument',
                                 'source_label_s_field', 'TestMethodDesc', 'RefKey', 'Refsys', 'GeneratedTMID',
                                 'SuggestedParameter']]
        main_tmrev = main_tmrev.fillna('').drop_duplicates().reset_index()
        # drop duplicates on joinkey, GeneratedTMID, testmethodid, testmethoddesc, refkey, refsys, parameter_consumable_instrument, 'SuggestedParameter, sourcelabel
        return main_tmrev

    # Choices from the master and main page are appended to tm_frame
    def master_tmrev_exec(self, tm_frame, master_tmrev, main_tmrev):
        tm_frame = tm_frame.fillna('')
        # set tm_a to merge with master frame to reassign join keys
        tm_frame_a = tm_frame[(tm_frame['MASTER_GCAS'] != '') & (tm_frame['match_bool'] != 'T')]

        # Matches to _append at the end
        tm_frame_c = tm_frame[(tm_frame['match_bool'] == 'T')]

        # Main merge
        tm_frame_b = tm_frame[(tm_frame['MASTER_GCAS'] == '') & (tm_frame['match_bool'] != 'T')]

        tm_frame_b = tm_frame_b.fillna('')
        tm_frame_a = tm_frame_a.fillna('')
        tm_frame_c = tm_frame_c.fillna('')

        # MERGE MASTER TO KEYS
        tm_frame_a = tm_frame_a.drop(
            ['source_label_s_field', 'TestMethodDesc', 'RefKey', 'Refsys', 'Parameter_Consumable_Instrument',
             'TestMethodID'], axis=1)

        # MERGE MAIN TO KEYS
        tm_frame_b = tm_frame_b.drop(
            ['source_label_s_field', 'TestMethodDesc', 'RefKey', 'Refsys', 'Parameter_Consumable_Instrument',
             'TestMethodID', 'PART_TYPE', 'PART_DESC'], axis=1)
        if (master_tmrev.empty):
            columns = ['MASTER_GCAS', 'MASTER_VERSION', 'TestMethodID', 'Parameter_Consumable_Instrument',
                       'source_label_s_field', 'TestMethodDesc', 'RefKey'
                , 'Refsys', 'GeneratedTMID', 'SuggestedParameter']
            master_tmrev = pd.DataFrame(columns=columns)
        master_merge = master_tmrev.merge(tm_frame_a,
                                          on=['MASTER_GCAS', 'MASTER_VERSION', 'GeneratedTMID', 'SuggestedParameter']
                                          , how='inner')
        master_merge = master_merge.fillna('').drop_duplicates().reset_index()

        if (main_tmrev.empty):
            main_tmrev = pd.DataFrame(columns=master_merge.columns)

        main_merge = main_tmrev.merge(tm_frame_b, on=['JoinKey', 'GeneratedTMID', 'SuggestedParameter']
                                      , how='inner')
        main_merge = main_merge.fillna('').drop_duplicates().reset_index(drop=True)

        tm_frame = pd.concat([main_merge, master_merge, tm_frame_c])
        tm_frame = tm_frame.reset_index(drop=True)

        return tm_frame.fillna('')

    def tmid_verify(self, tm_frame):
        # Prevents user from exiting the test method review page until the issues are resolved
        # # Verify that the tm_id is 40characters, does not already exist in target .env, ParamID is under 40 characters
        pl_id_str = self.help.generate_unique_sql_string(tm_frame.TestMethodID, sep=',', are_strings=True)
        sqlpl = ''' select distinct PARAMLISTID as ID, ACTIVEFLAG as MD_ACTIVEFLAG, 'PARAMLIST' 
                    from paramlist where PARAMLISTID in ({0})
                    UNION
                    select distinct WORKITEMID as ID, ACTIVEFLAG as MD_ACTIVEFLAG, 'TESTMETHOD'
                    from workitem where WORKITEMID in ({0})                    
                     '''.format(pl_id_str)
        #     # Query DB
        sql_pl = self.help.sql_query_utility(sqlpl)
        pl_violations_frame = sql_pl.drop_duplicates().fillna('')

        if len(pl_violations_frame) > 0:
            print(
                'Test Method IDs are already in use. \n Please either rename the Test Method on the previous page or remove existing Parameter Lists from NEXUS')
            self.help.excel(pl_violations_frame, 'ERROR_TMID_AlreadyUsed_Rename')
            return 'Error_DuplicateIDs'

    # tm_frame.loc[len(tm_frame['TestMethodID']) > 40, 'lengthissue'] = 'T'
    # tm_frame = tm_frame.fillna('')
    # len_violations = tm_frame[tm_frame['lengthissue'] == 'T']

    # if len(len_violations) > 0 :
    #    print('Test Method ID or Parameter Length Issue')
    #    self.help.excel(len_violations,'ID Length Violations')
    #    return 'Error Length'
