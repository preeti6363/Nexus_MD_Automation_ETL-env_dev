import pandas as pd
import numpy as np
import re
import os
import cx_Oracle
from datetime import date
import sqlalchemy as sa
from sqlalchemy import exc
from sqlalchemy import create_engine
from MDAutomation_ETL import MD_Load_Key, helper_functions
import pyodbc
# from MDAutomation_ETL.helper_functions import helper_functions
key = MD_Load_Key
help = helper_functions.helper_functions()
class TEKO_Extraction:
    def __init__(self, help, test, site_info, key):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
    def data_pull(self, key):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: obtains teko data from database
        # INPUTS:  
        #     key - instance of MD_Load_Key
        # OUTPUTS:   
        #     teko_arr - Teko test methods ready to join with enovia counterparts
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Vinith T       Jun-2020     Created     UKN 
        #---------------------------------------------------------------------------
        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'
        dsn_tns = cx_Oracle.makedsn(key.source_cred.makedsn1, key.source_cred.makedsn2, key.source_cred.makedsn3)
        conn = cx_Oracle.connect(user=key.source_cred.user, password=key.source_cred.password, dsn=dsn_tns)
        #conn = pyodbc.connect(r'DRIVER={ODBC Driver 13 for SQL Server};Server=azw-nxautomwin;Database=azw-nxautowin;Trusted_Connection=yes;')
        # Pulls entire TEKO Database Table
        # Opportunity for performance improvement exists here, only pulling records that will be used by automation tool
        sql = '''SELECT * FROM TEKO_TESTMETHOD'''
        teko_arr = pd.read_sql(sql, con = conn)
        conn.close()

        #Trimming the final 4 characters in refkey and assigning the resulting 8 digit GCAS into a JoinKey column
        teko_arr.insert(0, "TEKO_Key", teko_arr['REFKEY'].str.slice(0,8))
        return teko_arr
    def teko_unit_mapping(self, teko_arr, units_dict):
        # corrects the units that exist within the teko database to be units that comply with NEXUS restrictions
        teko_units = {
            "percent" : "%",
            "Percent" : "%",
            "deg F"   : "°F",
            "Deg F"   : "°F",
            "Fahrenheit"   : "°F",
            "micrograms (?g)/mL" : "µg/mL",
            "milligrams/mL" : "mg/mL",
            "uL/mL" : "µL/mL",
            "ml" : "mL",
            "grams" : "g",
            "centipoise" : "cP"
            }
        units_dict.update(teko_units)
        # Performs the translation of the units
        # the map function sets those units not in the keys of the dict to None (NullValue)
        # the fillna() call mititgates this undesired action
        teko_arr['UNITS'] = teko_arr['UNITS'].map( units_dict ).fillna(teko_arr['UNITS'])
        return teko_arr

    def teko_datatype_transformation(self, teko_arr):
        # applys the logic stored in the TEKO_Datatype helper function to every row of the DATATYPE column
        teko_arr['DATATYPE'] = teko_arr.apply(lambda x: help.TEKO_datatype(x['DATATYPE']), axis = 1) 
        return teko_arr

    def teko_merge(self, teko_arr, tm_frame, help):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: Connects the test method dataframe methods to their corresponding methods from the TEKO database
        # INPUTS:  
        #     teko_arr - TEKO test methods with an isolated field "TEKO_Key" to match with enovia test method GCAS
        #     tm_frame - dataframe of enovia test methods 
        # OUTPUTS:   
        #     tm_frame_merged - enovia test methods with TEKO data added and incorporated
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Vinith T        Jun-2020     Created   UKN 
        #---------------------------------------------------------------------------
        # SEPERATE OUT MODEL METHODS
        tm_frame = tm_frame.fillna('')
        # apply filters to those methods that we do not want to bring TEKO information onto
        # No Model Method data, existing data, or vendor methods
        tm_frame_models = tm_frame[(tm_frame['MM_MatchID'] != '') |\
                                   (tm_frame['match_bool'] == 'T') |\
                                   (tm_frame['isVendorMethod'] != False)]
        # This captures all the rows that weren't in the prior filter
        tm_frame = tm_frame[(tm_frame['MM_MatchID'] == '') &\
                            (tm_frame['match_bool'] != 'T') &\
                            (tm_frame['isVendorMethod'] == False)]
        # Tag records that came from TEKO
        teko_arr["frame"] = "TEKO"
        tm_frame.insert(0, "TEKO_Key", tm_frame['RefKey'].str.slice(0,8))
        # Add the teko data into the test method dataframe
        tm_frame_merged = pd.merge(tm_frame,
                                  teko_arr[['TESTMETHODID',
                                            'TESTMETHODDESC',
                                            'REFTYPE',
                                            'PARAM_CONSUMABLE_INSTRUMENT',
                                            'PLVARIANT',
                                            'PARAMETERTYPE',
                                            'PARAMETERLISTID',
                                            'PARAMETERLISTDESC',
                                            'UNITS',
                                            'DATATYPE',
                                            'PARAMSEQUENCE',
                                            'PLSEQUENCE',
                                            'TEKO_Key',
                                            'frame']],
                                  how = 'left',
                                  left_on = ['TEKO_Key'],
                                  right_on = ['TEKO_Key'])
        # Flag those fields that match on parameter
        tm_frame_merged = self.flag_param_matches(tm_frame_merged)

        # Write over TEKO datatypes on TEKO parameter matches with new_arr datatypes
        tm_frame_merged.loc[(tm_frame_merged['isTEKOPartner'] == False) & (tm_frame_merged['frame_y'] == 'TEKO'), 'DATATYPE'] = tm_frame_merged['DataType']

        # Write over enovia data with TEKO data
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'RefType', 'REFTYPE')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterListDesc', 'PARAMETERLISTDESC')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'Parameter_Consumable_Instrument', 'PARAM_CONSUMABLE_INSTRUMENT')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParameterType', 'PARAMETERTYPE')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'PLVariant', 'PLVARIANT')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'PLSequence', 'PLSEQUENCE')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'DataType', 'DATATYPE')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'ParamSequence', 'PARAMSEQUENCE')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'Units', 'UNITS')
        tm_frame_merged = help.merge_replace(tm_frame_merged, 'frame')
        tm_frame_merged = tm_frame_merged.rename(columns={"PLVARIANT": "PLVariant", "DATATYPE": "DataType", "PARAMSEQUENCE": "ParamSequence"})


        # Add reportable parameter to those TEKO frames that lack one
        #tm_frame_merged = self.reportableParamAdder(tm_frame_merged, tm_frame)

        # ADD MODEL METHODS BACK IN
        tm_frame_merged = tm_frame_models.append(tm_frame_merged)
        tm_frame_merged = tm_frame_merged.reset_index(drop = True)
        
        return tm_frame_merged
    

    def flag_param_matches(self, single_match_frame):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: finds values in dataframe where CHARACTERISTIC IN PARAM_CONSUMABLE INSTRUMENT
        #               These are considered reportable parameters
        #               This tool labels which parameters are reportable and which are not
        #               this determination is shown in 'isTEKOPartner' Column (False if Reportable, True if not)
        # INPUTS:  
        #     single_match_frame - enovia dataframe joined with matching TEKO data  
        # OUTPUTS:   
        #     single_match_frame - enovia dataframe joined with matching TEKO data  
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    Aug-2020  Created       UKN
        # Patrick Bray    1-Sep-2020    Edited for 2240 2240 Defect fix for TEKO flag_param_matches
        # choose between multiples by preferencing those that are exact matches
        #--------------------------------------------------------------------------- 
        
        # prepare Characterisitc column
        single_match_frame['S_CHARACTERISTIC_REGEX'] = ".* "  + single_match_frame['S_CHARACTERISTIC'].str.strip() +  " .*"
        # prepare PCI 
        single_match_frame['PCI_buffer'] = "  "  + single_match_frame['PARAM_CONSUMABLE_INSTRUMENT'].str.strip() +  "  "

        # isloate rows that match exactly on characteristic IN PCI
        exact_param_idx = [i for i, regex in enumerate(single_match_frame['S_CHARACTERISTIC']) if re.match(str(regex), str(single_match_frame.iloc[i]['PARAM_CONSUMABLE_INSTRUMENT']), re.IGNORECASE)]
        exact_param_match = single_match_frame.iloc[list(exact_param_idx)]
        # isloate rows that match on characteristic IN PCI
        param_idx = [i for i, regex in enumerate(single_match_frame['S_CHARACTERISTIC_REGEX']) if re.match(str(regex), str(single_match_frame.iloc[i]['PCI_buffer']), re.IGNORECASE)]
        param_match = single_match_frame.iloc[list(param_idx)]

        param_match = exact_param_match.append(param_match)

        # only want where model method variant is reportable
        param_match = param_match[param_match['PLVARIANT'] == 'Reportable']

        # Remove rows that weren't chosen to be exact matches but a counterpart was
        # In the case where both or neither was chosen as a param match, it will choose the first
        param_match = param_match.drop_duplicates(subset = ['TEKO_Key','TestMethodID', 'JoinIndex'], keep = 'first')
        


        # flag those fields in input that are teko partners
        # these are the feilds that will be eligible as partners
        TEKO_partner_mask = (single_match_frame['PARAM_CONSUMABLE_INSTRUMENT'] != '') & (single_match_frame['S_CHARACTERISTIC'] != '')
        # mark those in param_match as false
        TEKO_partner_mask = (TEKO_partner_mask) & ~((single_match_frame['JoinIndex'].astype(str) + single_match_frame['JoinKey'].astype(str) + single_match_frame['TESTMETHODID'].astype(str) + single_match_frame['PARAM_CONSUMABLE_INSTRUMENT'].astype(str)).isin(param_match['JoinIndex'].astype(str) + param_match['JoinKey'].astype(str) + single_match_frame['TESTMETHODID'].astype(str) + single_match_frame['PARAM_CONSUMABLE_INSTRUMENT'].astype(str)))
        # mark those that are not TEKO as false
        TEKO_partner_mask = (TEKO_partner_mask) & (single_match_frame['frame_y'] == 'TEKO')


        # assign boolean field to mark TEKO partners
        single_match_frame['isTEKOPartner'] = TEKO_partner_mask
        return single_match_frame

    def reportableParamAdder(self, teko_frame, tm_frame_no_teko):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: finds where a unique test method has no reportable parameter
        # INPUTS:  
        #     teko_frame - enovia dataframe merged with TEKO data
        #     tm_frame_no_teko - enovia dataframe from before the TEKO merge
        # OUTPUTS:   
        #     teko_frame - final test method output from TEKO with reportable parameters preserved
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    Jul-2020    Created    UKN  
        #---------------------------------------------------------------------------
        # Finds where a join index join key combo (unique test method) has only TEKO partners

        # create column with list of options for TEKO partners for each test method
        partner_unique = teko_frame.groupby(['JoinIndex','JoinKey'])['isTEKOPartner'].agg(['unique'])
        # add that information onto orginial tm_frame
        tm_frame_no_teko = pd.merge(tm_frame_no_teko, partner_unique, on = ['JoinIndex','JoinKey'], how = 'left')
        # find those test methods that only have teko partners / no param match
        tm_frame_reportables = tm_frame_no_teko.loc[tm_frame_no_teko['unique'].astype(str) == '[ True]']
        tm_frame_reportables = tm_frame_reportables.drop(columns = ['unique'])
        tm_frame_reportables['frame'] = 'TEKO'
        # add the reportable parameters to the teko added frame
        teko_frame = teko_frame.append(tm_frame_reportables)
        return teko_frame