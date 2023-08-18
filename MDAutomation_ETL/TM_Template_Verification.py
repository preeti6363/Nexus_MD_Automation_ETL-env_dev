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
import sys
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

class TM_Template_Verification:
    #Initializer
    def __init__(self, help, test, site_info, key, ev, tmt, tmtemp):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.ev = ev
        self.tmt = tmt
        self.tmtemp = tmtemp

    def distinct_select_destination_mutable(self, table_name, field_name, optional_where):
        # takes a table name and field name as input strings
        # returns of series of distinct id's on the field name for the table specified
        # select distinct(field_name) from table_name
        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = key.dest_cred.user, password = key.dest_cred.password)
        sql = '''select distinct({}) from {} {}'''.format(field_name, table_name, optional_where)
        distinct_series = pd.read_sql(sql, con = conn)
        conn.close()
        return distinct_series.fillna('')

    def parent_field_verify(self, df, violations_frame, table_name, field_name, column_name):
        #---------------------------------------------------------------------------
        # DESCRIPTION: append to the violations dataframe the rows in df that don't have a parent key (column_name, field_name) in the destination (table_name)
        # INPUTS:
        #       df - template dataframe
        #       violations_frame - dataframe of violations in df so far
        #       table_name - name of table to check in destination db
        #       field_name - name of the field to check in table table_name
        #       column_name - name of the column to check in df
        # OUTPUTS:
        #       violations_frame - same as input violations frame but now with new violations appended
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    10/19/2020    Created    parent field verification
        # find the id fields that already exist in the destination
        id_series = self.distinct_select_destination_mutable(table_name, field_name, optional_where = '')
        # ignore those rows that are empty
        df = df[df[column_name] != '']
        # return dataframe of fields that don't have a parent in the system
        new_violators = df[~df[column_name].apply(str.lower).isin(id_series[field_name].apply(str.lower))]
        #new_violators = df[~df[column_name].isin(id_series[field_name])]
        # label the violations with the violation found
        new_violators['ViolationID'] = 'Parent key does not exist in ' + table_name + ' table.\n ' + column_name + ' should match an existing item in the ' + field_name + ' field'
        # append the new violations to the violations frame
        violations_frame = violations_frame.append(new_violators)
        return violations_frame

    def active_parent_field_verify(self, df, violations_frame, table_name, field_name, column_name, inactive_where_clause, active_where_clause):
        # DESCRIPTION: append to the violations dataframe the rows in df that don't have a parent key (column_name, field_name) ACTIVE in the destination (table_name)
        # INPUTS:
        #       df - template dataframe
        #       violations_frame - dataframe of violations in df so far
        #       table_name - name of table to check in destination db
        #       field_name - name of the field to check in table table_name
        #       column_name - name of the column to check in df
        # OUTPUTS:
        #       violations_frame - same as input violations frame but now with new violations appended
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    10/21/2020    Created    parent field verification

        # find the inactive id fields that already exist in the destination
        id_inactive_series = self.distinct_select_destination_mutable(table_name, field_name, inactive_where_clause)
        # find all active id fields that already exist in the destination
        id_active_series = self.distinct_select_destination_mutable(table_name, field_name, active_where_clause)
        # cast to series instead of dataframe
        id_active_series = pd.Series(id_active_series[field_name])
        id_inactive_series = pd.Series(id_inactive_series[field_name])
        # find those items that are inactive but not active
        id_series = id_inactive_series[~id_inactive_series.isin(id_active_series)]
        
        # ignore those rows that are empty
        df = df[df[column_name] != '']
        # return dataframe of fields that HAVE an inactive parent in the system
        new_violators = df[df[column_name].isin(id_series)]
        # label the violations with the violation found
        new_violators['ViolationID'] = 'Parent key in ' + table_name + ' table is inactive.\n ' + column_name + ' must match an active item in ' + field_name + ' field'
        # append the new violations to the violations frame
        violations_frame = violations_frame.append(new_violators)
        return violations_frame

    def parent_field_verify_driver(self, df, violations_frame):
        #---------------------------------------------------------------------------
        # DESCRIPTION: conduct parent field violation checks on all neccessary fields and tables
        # INPUTS:
        #       df - template dataframe
        #       violations_frame - dataframe of violations in df so far
        # OUTPUTS:
        #       violations_frame - same as input violations frame but now with new violations appended
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason                                Github Commit
        # Patrick Bray    10/19/2020    Created                              parent field verification
        # Patrick Bray    10/21/2020    Added accounting for active flags    account for active flags

        # prepare Parameter_Consumable_Instrument field by applying suggested parameter
        df.loc[df['SuggestedParameter'] != '', 'Parameter_Consumable_Instrument'] = df[df['SuggestedParameter'] != '']['SuggestedParameter']
        # isolate rows used to create certain master data types
        df_instruments = df[df['DataType'] == 'Instrument']
        df_reagents = df[df['DataType'] == 'Reagent']
        df_attributes = df[df['TMAttribute'] == 'Y']
        # specify tables, fields and columns to be checked for parent key errors
        table_name_list = ['UNITS', 'REFTYPE', 'INSTRUMENTTYPE', 'REAGENTTYPE', 'SDCATTRIBUTEDEF']
        field_name_list = ['UNITSID', 'REFTYPEID', 'INSTRUMENTTYPEID', 'REAGENTTYPEID', 'ATTRIBUTEID']
        column_name_list = ['Units', 'RefType', 'Parameter_Consumable_Instrument', 'Parameter_Consumable_Instrument', 'Parameter_Consumable_Instrument']
        df_list = [df, df, df_instruments, df_reagents, df_attributes]
        # add the parent key violations to the violations dataframe
        for i, table_string in enumerate(table_name_list):
            violations_frame = self.parent_field_verify(df_list[i], violations_frame, table_string, field_name_list[i], column_name_list[i])

        # Add parent key violations if the parent key matched is inactive
        table_name_list = ['UNITS', 'REFTYPE', 'INSTRUMENTTYPE', 'REAGENTTYPE']
        field_name_list = ['UNITSID', 'REFTYPEID', 'INSTRUMENTTYPEID', 'REAGENTTYPEID']
        column_name_list = ['Units', 'RefType', 'Parameter_Consumable_Instrument', 'Parameter_Consumable_Instrument']
        df_list = [df, df, df_instruments, df_reagents]
        # list of SQL clauses to find all inactive items      
        inactive_clause_list = ["where activeflag != 'Y'", "where activeflag != 'Y'", "where activeflag != 'Y'", "where activeflag != 'Y' or versionstatus = 'E'"]
        # list of SQL clauses to find all active items
        active_clause_list = ["where activeflag = 'Y'", "where activeflag = 'Y'", "where activeflag = 'Y'", "where activeflag = 'Y' and versionstatus != 'E'"]
        # add active parent key violations to the violations dataframe
        for i, table_string in enumerate(table_name_list):
            violations_frame = self.active_parent_field_verify(df_list[i], violations_frame, table_string, field_name_list[i], column_name_list[i], inactive_clause_list[i], active_clause_list[i])

        return violations_frame

    def existing_field_verify(self, df, violations_frame, table_name, field_name, column_name, column_version, md_type):
        # Unused as of 10/28/2020
        #---------------------------------------------------------------------------
        # DESCRIPTION: append to the violations dataframe the rows in df that already exist in destination db
        # INPUTS:
        #       df - template dataframe
        #       violations_frame - dataframe of violations in df so far
        #       table_name - name of table to check in destination db
        #       field_name - name of the field to check in table table_name
        #       column_name - name of the column to check in df
        #       md_type - name of the master data type checked against (used for error statements)
        # OUTPUTS:
        #       violations_frame - same as input violations frame but now with new violations appended
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason                   Github Commit
        # Patrick Bray    10/19/2020    Created                 parent field verification
        # Patrick Bray    10/28/2020   Honorable Discharge      Added Versioning Functionality
        # find the id fields that already exist in the destination
        id_series = self.distinct_select_destination_mutable(table_name, field_name, optional_where = '')
        # ignore those rows that are empty
        df = df[df[column_name] != '']
        # change column name to include testing prefix
        df[column_name] = column_version + df[column_name]
        # return dataframe of fields that have a duplicate in the system
        new_violators = df[df[column_name].isin(id_series[field_name])]
        # label the violations with the violation found
        new_violators['ViolationID'] = md_type + ' to load exists in the ' + table_name + ' table.\n ' + column_name + ' should not add to any ' + md_type + ' in the ' + field_name + ' field'
        # append the new violations to the violations frame
        violations_frame = violations_frame.append(new_violators)
        return violations_frame

    def model_method_verify(self, df, violations_frame):
        # DESCRIPTION: append to the violations dataframe the rows in df that contain a model method that is not valid
        # INPUTS:
        #       df - template dataframe
        #       violations_frame - dataframe of violations in df so far
        # OUTPUTS:
        #       violations_frame - same as input violations frame but now with new violations appended
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason       Github Commit
        # Patrick Bray    10/26/2020   Created      verify model methods exist

        # pull model methods
        model_methods = self.tmtemp.model_methods_pull(df)
        # only look at those that tried to reference a model 
        df = df[df['Model Method ID'] != '']
        # find those where model is not a valid model method
        new_violators = df[~df['Model Method ID'].isin(model_methods['WORKITEMID'])]
        # write error message
        new_violators['ViolationID'] = new_violators['Model Method ID'] + ' is not a valid model method'
        # append to violations dataframe
        violations_frame = violations_frame.append(new_violators)
        return violations_frame

    def load_template_verify(self, tm_template_frame):
       
        violations_frame = tm_template_frame.copy()
        violations_frame = self.required_fields_verify(violations_frame)
        violations_frame = self.parent_field_verify_driver(tm_template_frame, violations_frame)
        violations_frame = self.model_method_verify(tm_template_frame, violations_frame)
        # Removed existing fields verify 10/28 replaced by versioning
        # violations_frame = self.existing_field_verify(tm_template_frame, violations_frame, 'WORKITEM', 'WORKITEMID', 'TestMethodID', site_info.tm_version, 'Test Method')
        if len(violations_frame) > 0:
            print(str(len(violations_frame)) + ' violations found in Load Template\n Please review "Template Violations" file in the "Output" folder')
            self.help.excel(violations_frame, 'ERROR_Load_TemplateViolations')
            sys.exit()

    def required_fields_verify(self, violations_frame):
        #---------------------------------------------------------------------------
        # DESCRIPTION: Takes in copy of tm_template_frame and checks that mandatory fields are
        #              filled in
        # INPUTS:
        #       violations_frame - copy of tm_template_frame
        # OUTPUTS:
        #       violations_frame - only rows where violations occured
        # NOTES:
        # REVISION HISTORY
        # Name                Date         Reason                                   Github Commit
        # Matthew Stoddard    19OCT2020    Initial Creation
        #---------------------------------------------------------------------------

        violations_frame = violations_frame[(violations_frame['TestMethodID'] == '') | (violations_frame['TestMethodDesc'] == '') | (violations_frame['PLVariant'] == '') | (violations_frame['Parameter_Consumable_Instrument'] == '') | (violations_frame['DataType'] == '')]
        violations_frame['ViolationID'] = "Mandatory field empty. Check: TestMethodID, TestMethodDesc, PLVariant, Parameter_Consumable_Instrument, DataType"
        
        return violations_frame

    def load_verify(self, tm_frame, pv_frame):
        # DESCRIPTION: conduct parent field violation checks on all neccessary fields and tables
        # INPUTS:
        #       df - tm dataframe
        # OUTPUTS:
        #       if violations found exit the tool or else continue with other transformation
        # NOTES:
        # REVISION HISTORY
        # Name      Date         Reason    Github Commit
        # Siraz    04/20/2021    Created   Check Destination DB for Load Errors prior to executing load

        violations_frame = tm_frame.copy()
        violations_frame = self.required_fields_verify(violations_frame)
        violations_frame = self.parent_tm_field_verify_driver(tm_frame, violations_frame)
        violations_frame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\violations_frame.csv')
        pv_frame = pv_frame[pv_frame['SUPPLIERADDRESSID'] != '']
        if pv_frame.empty:
            pv_violations_frame = pv_frame.copy().fillna('')
        else:    
            sup_id_str = self.help.generate_unique_sql_string(pv_frame.SUPPLIERADDRESSID, sep=',', are_strings=True)
            sql = ''' select ADDRESSID, ACTIVEFLAG as MD_ACTIVEFLAG from address where addressid in ({}) '''.format(sup_id_str)
            # Query DB
            sql_df = self.ev.custom_sql_query_md_release(sql)
            print(sql_df)
            pv_violations_frame = pd.merge(pv_frame[['PRODUCTID','SUPPLIERADDRESSID']], sql_df, left_on = ['SUPPLIERADDRESSID'], right_on = ['ADDRESSID'], how ='left')        
            pv_violations_frame = pv_violations_frame.drop_duplicates().fillna('')
            pv_violations_frame = pv_violations_frame[(pv_violations_frame['MD_ACTIVEFLAG'] != 'Y')]

        print(len(pv_violations_frame))
        if len(violations_frame) > 0 and len(pv_violations_frame) > 0:
            self.help.excel(violations_frame, 'ERROR_TestMethod_UnitRefType')
            self.help.excel(pv_violations_frame, 'ERROR_ProdVariant_SupplierAddress')
            print(str(len(violations_frame)) + ' Test Method Violations found before Loading to Destination DB \n Please contact a member of the Automation team to resolve \n Supplier Violations found before Loading to Destination DB \n See "Supplier Load Violation" output file, \n and add the supplier information from SAP as an Organization in NEXUS')
            return 'Error_Unit_Supplier'
        elif len(violations_frame) > 0:
            self.help.excel(violations_frame, 'ERROR_TestMethod_UnitRefType')
            print(str(len(violations_frame)) + ' Test Method Violations found before Loading to Destination DB \n Please contact a member of the Automation team to resolve')
            return 'Error_Unit'
        elif len(pv_violations_frame) > 0:
            self.help.excel(pv_violations_frame, 'ERROR_ProdVariant_SupplierAddress')
            print(str(len(pv_violations_frame)) + ' Supplier Violations found before Loading to Destination DB \n See "Supplier Load Violation" output file, \n and add the supplier information from SAP as an Organization in NEXUS')
            return 'Error_Supplier'

    def parent_tm_field_verify_driver(self, df, violations_frame):
        #---------------------------------------------------------------------------
        # DESCRIPTION: conduct parent field violation checks on all neccessary fields and tables
        # INPUTS:
        #       df - tm dataframe
        #       violations_frame - dataframe of violations in df so far
        # OUTPUTS:
        #       violations_frame - same as input violations frame but now with new violations appended
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason                                Github Commit
        # Siraz    04/20/2021    Created  Check Destination DB for Load Errors prior to executing load
        # specify tables, fields and columns to be checked for parent key errors
        # table_name_list = ['UNITS', 'REFTYPE', 'INSTRUMENTTYPE']
        # field_name_list = ['UNITSID', 'REFTYPEID', 'INSTRUMENTTYPEID']
        # column_name_list = ['Units', 'RefType', 'IntegratedInstrumentType']
        table_name_list = ['INSTRUMENTTYPE','REFTYPE','UNITS']
        field_name_list = ['INSTRUMENTTYPEID','REFTYPEID','UNITSID']
        column_name_list = ['IntegratedInstrumentType','RefType','Units']
        df_list = [df, df, df]
        # add the parent key violations to the violations dataframe
        for i, table_string in enumerate(table_name_list):
            violations_frame = self.parent_field_verify(df_list[i], violations_frame, table_string, field_name_list[i], column_name_list[i])

        # Add parent key violations if the parent key matched is inactive
        table_name_list = ['UNITS', 'REFTYPE', 'INSTRUMENTTYPE']
        field_name_list = ['UNITSID', 'REFTYPEID', 'INSTRUMENTTYPEID']
        column_name_list = ['Units', 'RefType', 'IntegratedInstrumentType']
        df_list = [df, df, df]
        # list of SQL clauses to find all inactive items      
        inactive_clause_list = ["where activeflag != 'Y'", "where activeflag != 'Y'", "where activeflag != 'Y'"]
        # list of SQL clauses to find all active items
        active_clause_list = ["where activeflag = 'Y' or activeflag is NULL", "where activeflag = 'Y' or activeflag is NULL", "where activeflag = 'Y' or activeflag is NULL"]
        # add active parent key violations to the violations dataframe
        for i, table_string in enumerate(table_name_list):
            violations_frame = self.active_parent_field_verify(df_list[i], violations_frame, table_string, field_name_list[i], column_name_list[i], inactive_clause_list[i], active_clause_list[i])

        return violations_frame

       
