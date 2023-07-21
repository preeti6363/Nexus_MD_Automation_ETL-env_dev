from sqlalchemy.types import Integer, Text, String, DateTime, Date
from sqlalchemy.dialects.oracle import \
    BFILE, BLOB, CHAR, CLOB, DATE, \
    DOUBLE_PRECISION, FLOAT, INTERVAL, LONG, NCLOB, NCHAR, \
    NUMBER, NVARCHAR, NVARCHAR2, RAW, TIMESTAMP, VARCHAR, \
    VARCHAR2
from sqlalchemy import create_engine
from sqlalchemy import exc
import sqlalchemy as sa
from datetime import date
import cx_Oracle
import os
import pandas as pd
import numpy as np
import re
import timeit
import pickle

from MDAutomation_ETL.MD_Load_Key import MD_Load_Key
from MDAutomation_ETL.helper_functions import helper_functions
from MDAutomation_ETL.Testing import Testing
from MDAutomation_ETL.Site_Info import Site_Info
from MDAutomation_ETL.Extraction_Verification import Extraction_Verification
from datetime import datetime
from MDAutomation_ETL.TestMethod_Transformation import TestMethod_Transformation
from MDAutomation_ETL.TM_Load_Staging import TM_Load_Staging
#from MDAutomation_ETL.TM_Load import TM_Load
from MDAutomation_ETL.Spec_Load_Staging import Spec_Load_Staging
import logging
logger = logging.getLogger()


today = date.today()

key = MD_Load_Key()
help = helper_functions()
test = Testing(help, key)
site_info = Site_Info()
ev = Extraction_Verification(help, test, site_info, key)
tmt = TestMethod_Transformation(help, test, site_info, key)
#os.chdir(key.ch_dir)
os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'


class TM_Template_Transformation:
    #Initializer
    def __init__(self, help, test, site_info, key, ev, tmt):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.ev = ev
        self.tmt = tmt

    def model_methods_pull(self, df):        
        tm_frame = df[(df['Model Method ID'] != '')]
        tm_frame = tm_frame.reset_index(drop = True)
        
        id_str = help.generate_unique_sql_string(tm_frame['Model Method ID'],sep=',', are_strings=True)
        print(id_str)
        id_str = " and w.workitemid in (" + id_str +") "        
        
        model_methods = self.ev.sandbox_pull_no_trn(id_str)
        model_methods['ModelIndex'] = model_methods.index.astype(str)
        
        return model_methods

    def join_model_methods(self, tm_frame, model_methods):
        #  merge model methods with test method data
        tm_frame_models = pd.merge(tm_frame, model_methods, left_on='Model Method ID', right_on='WORKITEMID', how='left')
        return tm_frame_models

    def parameter_matching_main(self, tm_frame_models, model_methods):
        #---------------------------------------------------------------------------
        # DESCRIPTION: decides and labels the model method parameters that are reportable and match the case listed by the model method
        # INPUTS:
        #       tm_frame_models - test method dataframe merged with model method data
        #       model_methods - all model methods in the system
        # OUTPUTS:
        #       tm_frame_models - test method dataframe with correctly labeled or added rows
        # NOTES: # In cases where a single parameter can not be chosen the match the one from enoiva/load template, the input parameter is added along with the model ones
        #       # definitions for these cases and their labeling can be found below
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    10/13         Created   None
        #---------------------------------------------------------------------------
        tm_generic_models = tm_frame_models[(tm_frame_models['Model Method ID'] == 'MODM_GENERAL_Internal/External')]
        tm_frame_models = tm_frame_models[(tm_frame_models['Model Method ID'] != 'MODM_GENERAL_Internal/External')]
        # Split generic out from "Approved and non-approved"
        # PLVariant == 'Reportable'  PLVariant != 'Reportable'
        tm_gen_nr = tm_generic_models[(tm_generic_models['PLVariant'] != 'Reportable')]
        tm_generic_models = tm_generic_models[(tm_generic_models['PLVariant'] == 'Reportable')]
        
        #Generic Model Matching "MODM_GENERAL_Internal/External"
        # Performance Option (PO) - no enovia data
        tm_frame_PO = tm_generic_models[(tm_generic_models['VARIANTID'] == 'Performance Options')]
        tm_frame_ROI = tm_generic_models[(tm_generic_models['VARIANTID'].isin(['Intermediate','Report Only']))]
        tm_frame_R = tm_generic_models[(tm_generic_models['VARIANTID'] == 'Reportable')]
        tm_frame_I = tm_gen_nr[(tm_gen_nr['VARIANTID'] == 'Intermediate')]
        
        tm_frame_PO['MM_MatchID'] = 'Generic Template-PO'
        mm_combine_columns_param_PO = ['VARIANTID','WORKITEM_SEQUENCE','USERSEQUENCE','PARAMTYPE','NUMREPLICATES','REPORTFLAG','MANDATORYFLAG','CALCRULE','M_DEFAULTVALUE','DATATYPES','ENTRYREFTYPEID','PARAMID']
        enov_combine_columns_param_PO = ['PLVariant','PLSequence','ParamSequence','ParameterType','Replicates','Reportable','Mandatory','Calculation','DefaultValue','DataType','RefType','Parameter_Consumable_Instrument']             
        tm_frame_PO = self.tmt.column_mapper(tm_frame_PO,enov_combine_columns_param_PO,mm_combine_columns_param_PO)
        tm_frame_PO['Units'] = ''
        tm_frame_PO['DecimalPlace'] = ''
        
        # Report Only AND Intermediate (ROI) Param List - Param, RefType, DataType, unit, rounding - From ENOVIA
        tm_frame_ROI['MM_MatchID'] = 'Generic Template-ROI'
        mm_combine_columns_param_ROI = ['VARIANTID','WORKITEM_SEQUENCE','USERSEQUENCE','PARAMTYPE','NUMREPLICATES','REPORTFLAG','MANDATORYFLAG','CALCRULE','M_DEFAULTVALUE']
        enov_combine_columns_param_ROI = ['PLVariant','PLSequence','ParamSequence','ParameterType','Replicates','Reportable','Mandatory','Calculation','DefaultValue']
        tm_frame_ROI = self.tmt.no_null_column_mapper(tm_frame_ROI,enov_combine_columns_param_ROI,mm_combine_columns_param_ROI)
        tm_frame_ROI = tm_frame_ROI.fillna('')

        # Reportable Param List (R) - Param, RefType, unit, rounding - From ENOVIA
        tm_frame_R['MM_MatchID'] = 'Generic Template-R'
        mm_combine_columns_param_R = ['VARIANTID','WORKITEM_SEQUENCE','USERSEQUENCE','PARAMTYPE','NUMREPLICATES','REPORTFLAG','MANDATORYFLAG','CALCRULE','M_DEFAULTVALUE','DATATYPES','ENTRYREFTYPEID']
        enov_combine_columns_param_R = ['PLVariant','PLSequence','ParamSequence','ParameterType','Replicates','Reportable','Mandatory','Calculation','DefaultValue','DataType','RefType']
        tm_frame_R = self.tmt.no_null_column_mapper(tm_frame_R,enov_combine_columns_param_R,mm_combine_columns_param_R)
        tm_frame_R = tm_frame_R.fillna('')

        # Additional Parameter Lists with Not-Reportable - give workitemrule from the intermediate parameter list
        tm_frame_I['MM_MatchID'] = 'Generic Template-IntAdd'
        mm_combine_columns_param_I = ['WORKITEM_SEQUENCE']
        enov_combine_columns_param_I = ['PLSequence']
        tm_frame_I = self.tmt.column_mapper(tm_frame_I,enov_combine_columns_param_I,mm_combine_columns_param_I)
        tm_frame_I = tm_frame_I.fillna('')

        tm_models_generic = pd.concat([tm_frame_PO,tm_frame_I, tm_frame_ROI, tm_frame_R], ignore_index=True)
      

        # DISCERN PARAM MATCH ROWS
        # create S_CHARACTERISTIC field because this is a field only present in Enovia Extract
        # PCI represents that here
        tm_frame_models['S_CHARACTERISTIC'] = tm_frame_models['Parameter_Consumable_Instrument']
        # check for param matches to determine how you treat the data
        param_match = self.help.param_matcher(tm_frame_models)
        param_match = self.help.remove_non_parameters(param_match)
        # find rows where one test method has multiple PCI's that match the PARAMID
        param_match, multi_param_match = self.help.multi_param_match_finder(param_match, 'TestMethodID')
        # DISCERN PARAM PARTNERS and NON MATCHES
        partners, non_param_matches, multi_partners = self.tmt.model_partners_finder(tm_frame_models, param_match, multi_param_match)

        # Isolate input rows for the methods where a reportable parameter match was not decided
        # no matches found case
        enovia_add_frame = non_param_matches.drop_duplicates(['JoinIndex', 'JoinKey'])
        # Remove Model method data from these rows
        enovia_add_frame = self.tmt.modelDataDeleter(enovia_add_frame, model_methods)
        # Multiple matches found case
        multi_enovia_add_frame = multi_param_match.drop_duplicates(['JoinIndex', 'JoinKey'])
        # Remove Model method data from these rows
        multi_enovia_add_frame = self.tmt.modelDataDeleter(multi_enovia_add_frame, model_methods)

        # LABEL DATAFRAMES
        # these are reportable parameters from models that matched with the enovia parameter
        param_match['MM_MatchID'] = 'Param Match'
        # these are their non-reportable parameters
        partners['MM_MatchID'] = 'Partners'
        # these are parameters when none matched with the envoia parameter
        non_param_matches['MM_MatchID'] = 'Non Partner'
        # this is the enovia paramter for the case above
        enovia_add_frame['MM_MatchID'] = 'Enovia Param Match'
        # this is when multiple model parameters matched with the enovia one
        # these have the same labeling because the Multi Enovia Add is considered the reportable parameter in this situation
        multi_param_match['MM_MatchID'] = 'Multi Param Match'
        multi_partners['MM_MatchID'] = 'Multi Param Match'
        # this is the enovia paramter for the case above
        multi_enovia_add_frame['MM_MatchID'] = 'Multi Envoia Add'

        tm_frame_models = pd.concat([param_match, partners, non_param_matches, enovia_add_frame, multi_param_match, multi_partners, multi_enovia_add_frame], ignore_index=True)
        return tm_frame_models, tm_models_generic

    def map_manual_models(self, tm_frame_models, tm_models_generic):
        #---------------------------------------------------------------------------
        # DESCRIPTION: Maps the fields from model methods that will be placed in the test method dataframe
        #               will not map in the cases where these fields are empty on the model, or the row has had that information removed. See(Enovia Param Match, Multi Enovia Add)            #                 above
        # INPUTS:
        #       tm_frame_models - test method dataframe merged with model method data
        # OUTPUTS:
        #       tm_frame_models - test method dataframe with correctly mapped columns
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    10/13         Created   None
        #---------------------------------------------------------------------------
        # map model method values to proper fields
        # Map mm_combine_columns to enov_combine_columns
        # data from models
        tm_rep = tm_frame_models[tm_frame_models['MM_MatchID'] == 'Enovia Param Match']
        tm_nonrep = tm_frame_models[tm_frame_models['MM_MatchID'] != 'Enovia Param Match']

        mm_combine_nr = ['VARIANTID', 'WORKITEM_SEQUENCE', 'S_INSTRUMENTTYPE', 'USERSEQUENCE', 'PARAMID', 'PARAMTYPE',
                              'NUMREPLICATES', 'ENTRYREFTYPEID', 'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_INSTRUMENTFIELDID', 'DATATYPES', 'M_DEFAULTVALUE','DISPLAYUNITS']
        enov_combine_nr = ['PLVariant', 'PLSequence', 'IntegratedInstrumentType', 'ParamSequence', 'Parameter_Consumable_Instrument','ParameterType',
                             'Replicates', 'RefType', 'Reportable', 'Mandatory', 'Calculation', 'InstrumentFieldID', 'DataType', 'DefaultValue','Units']
        tm_nonrep = self.tmt.column_mapper(tm_nonrep, enov_combine_nr, mm_combine_nr)
        

        mm_combine_rep = ['VARIANTID', 'WORKITEM_SEQUENCE', 'S_INSTRUMENTTYPE', 'USERSEQUENCE', 'PARAMID', 'PARAMTYPE',
                              'NUMREPLICATES', 'ENTRYREFTYPEID', 'REPORTFLAG', 'MANDATORYFLAG', 'CALCRULE', 'M_INSTRUMENTFIELDID', 'DATATYPES', 'M_DEFAULTVALUE']
        enov_combine_rep = ['PLVariant', 'PLSequence', 'IntegratedInstrumentType', 'ParamSequence', 'Parameter_Consumable_Instrument','ParameterType',
                             'Replicates', 'RefType', 'Reportable', 'Mandatory', 'Calculation', 'InstrumentFieldID', 'DataType', 'DefaultValue']
        tm_rep = self.tmt.no_null_column_mapper(tm_rep, enov_combine_rep, mm_combine_rep)

        #tm_rep = self.tmt.units_mapper(tm_rep)
        tm_nonrep = tm_nonrep.fillna('')
        tm_rep = tm_rep.fillna('')
    
        frames = [tm_models_generic,tm_rep,tm_nonrep]
        tm_frame_models = pd.concat(frames)

        return tm_frame_models

    def apply_manual_model_main(self, tm_frame):
        #---------------------------------------------------------------------------
        # DESCRIPTION: Applies model methods to the items chosen by SMEs to have model methods attached
        # INPUTS:
        #       tm_frame - test method dataframe pulled from load template
        # OUTPUTS:
        #       tm_frame - test method dataframe with models applied
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    10/13         Created   None
        #---------------------------------------------------------------------------
        # seperate out methods that SME's have matched models to
        non_model_tms = tm_frame.loc[tm_frame['Model Method ID'] == '']
        model_tms = tm_frame.loc[tm_frame['Model Method ID'] != '']

        # retrieve model methods
        model_methods = self.model_methods_pull(model_tms)
        # merge models information with corresponding method
        tm_frame_models = self.join_model_methods(model_tms, model_methods)
        # correctly label and account for reportable parameters
        tm_frame_models, tm_models_generic = self.parameter_matching_main(tm_frame_models, model_methods)
        # map model method fields onto tm_frame fields

        tm_frame_models = self.map_manual_models(tm_frame_models, tm_models_generic)

        # This is throwing an error but needs to be fixed!!!!! - AC July52021

        # give manualled added parameter lists the same PLSequence as their counterparts in the model method
        #tm_frame_models = self.tmt.plsequence_uniformity(tm_frame_models)
        #!!!!!!
        
        # remove attributes duplicated by the models
        tm_frame_models = tm_frame_models[(tm_frame_models['TMAttribute'] != 'Y') | (tm_frame_models['MM_MatchID'] == 'Enovia Param Match') | (tm_frame_models['MM_MatchID'] == 'Multi Envoia Add')]
        # add back methods that had no model attached
        tm_frame = pd.concat([tm_frame_models, non_model_tms], ignore_index=True)
       
        return tm_frame


    def load_template_read(self):
        #---------------------------------------------------------------------------
        # DESCRIPTION: Read and load data for loading template
        #              filename and path location are defined in Key file
        # INPUTS:
        #       None
        # OUTPUTS:
        #       tm_frame - Original data contained in file
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason                       Github Commit
        # JC Cespedes    10/13         Created                      None
        # Matt Stoddard  10/21/2020    Updated DataType Column      Replaced Values with correct codes for database upload
        #---------------------------------------------------------------------------           
        df_TM = self.help.read_excel_tab(self.key.load_template_path + self.key.load_template_input, self.key.load_template_tab_TM)
        # cast numeric decimal place fields as integers
        df_TM.loc[df_TM.DecimalPlace != '', 'DecimalPlace'] = df_TM[df_TM.DecimalPlace != ''].DecimalPlace.astype(int)
        print ("Reading Template file completed")
        # rename refsystem
        df_TM = df_TM.rename(columns = {'RefSystem':'Refsys', 'CRDepartment':'Department','ChangeRequestID':'Category'})
        # rename parameter_consumable_instrument_attribute
        df_TM = df_TM.rename(columns = {'Parameter_Consumable_Instrument_Attribute':'Parameter_Consumable_Instrument'})
        # replace values in DataType with appropriate letter codes and values for database upload
        df_TM['DataType'] = df_TM['DataType'].replace(['Any', 'Consumable', 'Date', 'Date (Calc)', 'Date Only', 'Date Only (Calc)', 'Numeric', 'Numeric (Calc)', 'SDC', 'Text', 'Text (Calc)', 'Validated Reference'], ['A', 'Reagent', 'D', 'DC', 'O', 'OC', 'N', 'NC', 'S', 'T', 'TC', 'V'])
        # translate datatypes
        df_TM = df_TM[df_TM['TestMethodID'] != '']
        return df_TM


    def create_tm_fields(self, tm_frame):
        #---------------------------------------------------------------------------
        # DESCRIPTION: Create and populate new columns required to apply the trasformations
        #              defined in next part of the process
        # INPUTS:
        #       tm_frame - test method dataframe pulled from load template
        # OUTPUTS:
        #       tm_frame - test method dataframe new columns populated
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # JC Cespedes    10/13         Created   None
        #---------------------------------------------------------------------------       
        # where parameter list id is blank, fill with test method id 
        tm_frame.loc[tm_frame['ParameterListID'] == '', 'ParameterListID'] = tm_frame[tm_frame['ParameterListID'] == '']['TestMethodID']
        # IF NULL HARDCODING
        # where parametertype is blank, fill in with standard
        tm_frame.loc[tm_frame['ParameterType'] == '', 'ParameterType'] = 'Standard'
        # where TMAttribute is blank, fill in with N
        tm_frame.loc[tm_frame['TMAttribute'] == '', 'TMAttribute'] = 'N'
        # where Replicates is blank, fill in with 1
        tm_frame.loc[tm_frame['Replicates'] == '', 'Replicates'] = '1'  
        # where Reportable is blank, fill in with Y
        tm_frame.loc[tm_frame['Reportable'] == '', 'Reportable'] = 'Y'        
        # where Replicates type is blank, fill in with Y
        tm_frame.loc[tm_frame['Mandatory'] == '', 'Mandatory'] = 'Y'        


        # where suggested parameter exists overwrite the parameter_consumable_instrument
        tm_frame.loc[tm_frame['SuggestedParameter'] != '', 'Parameter_Consumable_Instrument'] = tm_frame[tm_frame['SuggestedParameter'] != '']['SuggestedParameter']
        tm_frame['ParameterListDesc'] = tm_frame['ParameterListID'] + " - " + tm_frame['PLVariant']
        tm_frame['JoinKey'] = tm_frame.apply(lambda x: str(x['RefKey'])[0:8] if self.help.is_number(x['RefKey']) else '99999999', axis=1)
        if ~('ParameterDesc' in tm_frame.columns):
            tm_frame['ParameterDesc'] = np.nan
        tm_frame['ParameterDesc'] = tm_frame.apply(lambda x: x['ParameterDesc'] if pd.notnull(x['ParameterDesc']) else x['Parameter_Consumable_Instrument'], axis=1)
        tm_frame['JoinIndex'] = np.arange(1, 1+len(tm_frame['JoinKey']))

        # This line generated the RefKey as the concatenation of RefKey + RefVersion
        # (initially this value was represented in the same cell i.e. '65498723.003')
        # RefVersionPad is a temporaly column to compose the ref version to specifications
        tm_frame['RefVersionPad'] = tm_frame.apply(lambda x: "." + str(int(x['RefVersion'])).zfill(3) if help.is_number(x['RefVersion']) else '', axis=1)
        tm_frame['RefKey'] = tm_frame['RefKey'].astype(str) + tm_frame['RefVersionPad']
        tm_frame = tm_frame.drop(['RefVersionPad'], axis=1)


        # generate sequences based on group-by 'ParameterListID' and 'PLVariant'
        # sequences returned by assign_unique_id is a Series structure
        tm_frame_tmp = help.assign_unique_id(tm_frame, 'TestMethodID', ['ParameterListID', 'PLVariant'], 'PLSequence',20)
        tm_frame['PLSequence'] = tm_frame_tmp.values
        # remove those PLSequences that won't get a work item item
        tm_frame.loc[tm_frame['PLVariant'].str.startswith('QC'), 'PLSequence'] = ''

        # generate sequences based on group-by 'ParameterListID', 'PLVariant','Parameter_Consumable_Instrument' and'ParameterType'
        # sequences returned by assign_unique_id is a Series structure
        tm_frame_tmp = help.assign_unique_id(tm_frame, 'TestMethodID', ['ParameterListID', 'PLVariant','Parameter_Consumable_Instrument','ParameterType'], 'ParamSequence',1)
        tm_frame['ParamSequence'] = tm_frame_tmp.values

        #Hardcoded values section
        tm_frame['Cancellable'] = 'Y'
        tm_frame['Modifiable'] = 'N'
        tm_frame['frame'] = 'Load Template'
        tm_frame['Instrument Model'] = ''

        return tm_frame

    def model_methods_requested(self, tm_template_frame):
        # returns True boolean if there are models requested in the template dataframe False if not
        if list(tm_template_frame['Model Method ID'].unique()) == ['']:
            return False
        else:
            return True


    def upversion_from_destination(self, source_df, dest_df, source_id_col, dest_id_col, source_version_col, dest_version_col):
        # dest_df must only contain id's and versions
        # select items of the highest version
        dest_df = dest_df.groupby(by = dest_id_col).max(numeric_only = True).reset_index()
        # join with existing master data items
        source_df = pd.merge(source_df, dest_df, left_on = source_id_col, right_on = dest_id_col, how = 'left')
        # fill nulls with zero so they will be upversioned to 1
        source_df[dest_version_col] = source_df[dest_version_col].fillna(0).astype(int)
        # set versions to existing versions +1
        source_df[source_version_col] = source_df[dest_version_col] + 1
        return source_df

    def conduct_upversion_alert(self, tm_frame):
        # Writes an alert file to notify user what methods have been upversioned
        # if tm_frame has been upversioned at all
        upversioned_df = tm_frame[(tm_frame['TestMethodVersionID'] > 1) | (tm_frame['ParamListVersionID'] > 1)]
        if len(upversioned_df) > 0:
            print("--------------------------------------------------------------")
            print("Methods or Parameter Lists specified already exist in NEXUS")
            print('View "Upversioned Methods" file in "Outputs" folder to see these methods')
            print("--------------------------------------------------------------")
            self.help.excel(upversioned_df, 'Upversioned Methods')
        else:
            print("--------------------------------------------------------------")
            print("No Methods or Parameter Lists specified exist in NEXUS")
            print("--------------------------------------------------------------")


    def upversion_main(self, tm_frame):
        # save columns that exists upon entering function
        keep_cols = tm_frame.columns
        # table names in destination
        dest_table_name_list = ['WORKITEM', 'PARAMLIST']
        # unique id fields
        source_id_col_list = [['TestMethodID'], ['ParameterListID', 'PLVariant']]
        dest_id_col_list = [['WORKITEMID'], ['PARAMLISTID', 'VARIANTID']]
        # version fields
        source_version_col_list = ['TestMethodVersionID', 'ParamListVersionID']
        dest_version_col_list = ['WORKITEMVERSIONID', 'PARAMLISTVERSIONID']
        # apply upversioning to each field specified 
        for i, dest_table_name in enumerate(dest_table_name_list):
            # default version to 1
            tm_frame[source_version_col_list[i]] = 1
            # create a string that is separated by commas from list
            dest_id_col_string = ','.join(dest_id_col_list[i])
            # select field and version information from destination db
            dest_df = ev.custom_sql_query_md_release('''select {}, {} from {}'''.format(dest_id_col_string, dest_version_col_list[i], dest_table_name))  
            # upversion the new data where necessary
            tm_frame = self.upversion_from_destination(tm_frame, dest_df, source_id_col_list[i], dest_id_col_list[i], source_version_col_list[i], dest_version_col_list[i])
        # remove columns unnecessarily added during the process
        # Note: if duplicated columns get _x, _y suffixes in the merge above this will cause column deletion, this does not happen as applied currently (10/28)
        tm_frame = tm_frame.reindex(list(keep_cols) + source_version_col_list, axis = 1)
        self.conduct_upversion_alert(tm_frame)
        return tm_frame


    def assign_unique_wotkitemitemid_by_type(self, tm_template_frame):
        # unused function
        tm_frame_tmp = help.assign_unique_id(tm_template_frame, 'TestMethodID', ['PLVariant'], 'WORKITEMITEMID_Aux', key.starting_sequence_instruments_reagents)
        tm_template_frame['WORKITEMITEMID_Aux'] = tm_frame_tmp.values
        #tm_template_frame['WORKITEMITEMID'] = tm_template_frame.apply(lambda x: x['WORKITEMITEMID_Aux'] if (x['DataType']=='Instrument' or x['DataType']=='Reagent') else x['WORKITEMITEMID'], axis=1)
        tm_template_frame['WORKITEMITEMID'] = tm_template_frame.apply(lambda x: x['WORKITEMITEMID'] if (x['WORKITEMITEMID']!='') else x['WORKITEMITEMID_Aux'], axis=1)
        tm_template_frame = tm_template_frame.drop('WORKITEMITEMID_Aux', 1)
        return tm_template_frame

