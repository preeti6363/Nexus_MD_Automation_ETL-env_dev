import pandas as pd
import numpy as np
import re
import os
import cx_Oracle
from datetime import date
import sqlalchemy as sa
from sqlalchemy import exc
from sqlalchemy import create_engine
from string import ascii_uppercase
import traceback
import time
from datetime import datetime
import sys
import fpm
from MDAutomation_ETL.Config_FPM import Config_FPM
from MDAutomation_ETL.SamplingPlan_Transformation import SamplingPlan_Transformation
import pyodbc
# from MDAuto.models import (TrnUnits)
from django_pandas.io import read_frame
import itertools
from MDAutomation_ETL.Testing import Testing
from MDAutomation_ETL.Site_Info import Site_Info
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key

site_info = Site_Info()
key = MD_Load_Key()  # add to security and path

# site_info = Site_Info.Site_Info()
# key = MD_Load_Key.MD_Load_Key()
test = Testing(help, key)
from sqlalchemy.dialects.oracle import \
    BFILE, BLOB, CHAR, CLOB, DATE, \
    DOUBLE_PRECISION, FLOAT, INTERVAL, LONG, NCLOB, NCHAR, \
    NUMBER, NVARCHAR, NVARCHAR2, RAW, TIMESTAMP, VARCHAR, \
    VARCHAR2

from sqlalchemy.types import Integer, Text, String, DateTime, Date

today = date.today()

# Instantiate base class
cf = Config_FPM()
st = SamplingPlan_Transformation(help, test, site_info, key)


class Extraction_Verification:
    def __init__(self, help, test, site_info, key):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key

    def data_pull(self, gcas_str, site_code_str, help, test, site_info, key, new_arr, df_methods):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Pull the enovia information from the NEXUS2 tables and convert into usable dataframe
        # INPUTS:  
        #     help - instance of helper_functions class
        #     test - instance of testing class
        #     site_info - instance of site_info class
        #     key - instance of MD_Load_Key class
        # OUTPUTS:   
        #     new_arr - dataframe that represents the rows of enovia specification data from the extract
        #     units_dict - dictionary pulled from a manually maintained database table to correctly convert units to labVantage form
        #     Enovia_LVS_merged_inner - Enovia data that has been recognized as existing within the desination database
        #                                  This is only for PG methods
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name                      Date         Reason                Github Commit  
        # Vinith Thamizhazagan      Feb-2020     Created                N/A
        # Siraz                     May-2021     Updated FPM inputs
        # ---------------------------------------------------------------------------
        # os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # # Queries nx_migrate database to create source dataframe
        # no_bat_df2, df_methods, df_componentEquivalents = self.construct_initial_query(gcas_str, site_code_str, help)
        # if (no_bat_df2.__contains__('not found') ):
        #     print(no_bat_df2,  'no_bat_df2')
        #     return no_bat_df2, '', ''

        # split rows with multiple GCAS and splitting characters into multiple rows
        # new_arr = self.enovia_row_splitting(no_bat_df2)

        # MERGE BAT AND NON BAT
        new_arr = new_arr.merge(df_methods, left_on=['S_GCAS', 'BAP_VERSION', 'S_TM_NAME'],
                                right_on=['NAME', 'REVISION', 'TEST_METHOD_NAME'], how='left')
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file7.csv')
        # REMOVE VALIDATION DOCUMENTS
        new_arr = self.remove_validation_documents(new_arr)
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file8.csv')
        # REMOVE VERSION FROM ASTM METHODS 5-26
        new_arr = self.astm_version_remover(new_arr)
        new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file9.csv')
        # creates vendor methods and also labels existing rows as vendor methods if needed
        new_arr = self.discern_plant_vendor_methods(new_arr)
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file10.csv')
        # Split Frame
        # Some methods had an enovia method GCAS and in TM_Origin had compendia listed
        # wanted one enoiva method and one compendia methods
        new_arr = self.enov_comp_splitter(new_arr)
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file11.csv')
        # ASSIGN MICRO METHODS
        # checks for micro or mct in test method id fields used for source label assignment
        new_arr = self.assign_micro_methods(new_arr)
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file12.csv')

        # units table data pull
        units_dict = self.units_pull(key)

        # SPECIAL CHARACTER CLEANING
        new_arr.loc[:, 'S_APPLICATION'] = new_arr['S_APPLICATION'].str.replace('-', ' ')
        new_arr.loc[:, 'S_APPLICATION'] = new_arr['S_APPLICATION'].str.replace(':', ' ')
        new_arr.loc[:, 'S_OTHER_TEST_METHOD_NUMBER'] = new_arr['S_OTHER_TEST_METHOD_NUMBER'].str.replace('&lt;', '')
        new_arr.loc[:, 'S_OTHER_TEST_METHOD_NUMBER'] = new_arr['S_OTHER_TEST_METHOD_NUMBER'].str.replace('&gt;', '')
        new_arr.loc[:, 'S_OTHER_TEST_METHOD_NUMBER'] = new_arr['S_OTHER_TEST_METHOD_NUMBER'].str.replace(r"\(.*\)", "",
                                                                                                         regex=True)
        new_arr.loc[:, 'BAT_SAP_DESCRIPTION'] = new_arr['BAT_SAP_DESCRIPTION'].str.replace(r'\bnan\b', '', regex=True)
        # translate legacy product type name
        new_arr.loc[:, 'BAP_TYPE'] = new_arr['BAP_TYPE'].replace('pgRawMaterial', 'Raw Material Part')

        # MARK FOR CHARACTERISITIC DUPLICATION
        # creates new column that marks duplicates across the columns below
        # information is used for Parameter Consumable Instrument Assignment
        new_arr = self.mark_characterisitic_duplicates(new_arr)
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file13.csv')
        # Search for Identification Characteristics (ABC)
        # Searching for single, Isolated and capital letter (A-Z) with filters 
        # where S_CHARACTERISTIC_SPECIFICS is empty string & S_CHARACTERISTIC = 'Identification'
        new_arr = self.assign_characteristics(new_arr)
        # new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file14.csv')

        return new_arr, units_dict

    def data_pull_multiple_fp(self, gcas_str, site_code_str, help, test, site_info, key):
        new_arr_list = []
        df_componentEquivalents_list = []
        # iterates over 3 lists and till all are exhausted
        print('getting multiple')
        for (a, b) in itertools.zip_longest(gcas_str, site_code_str):
            print(a, b)
            # new_arr_new, units_dict_new, df_componentEquivalents_new = self.data_pull(a, b, help, test, site_info, key)
            new_arr_new, df_methods, df_componentEquivalents_new = self.construct_initial_query(a, b, help)
            if (new_arr_new.__contains__('not found')):
                return new_arr_new, '', ''

            new_arr_new = self.enovia_row_splitting(new_arr_new)

            new_arr_list.append(new_arr_new)
            df_componentEquivalents_list.append(df_componentEquivalents_new)
        # new_arr_list.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\new_arr_list.csv')
        final_new_arr = pd.concat(new_arr_list)
        final_new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\final_new_arr.csv')

        final_new_arr = final_new_arr.drop_duplicates()
        final_new_arr, units_dict_new = self.data_pull(gcas_str, site_code_str, help, test, site_info, key,
                                                       final_new_arr, df_methods)
        final_new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file6.csv')
        final_df_CE = pd.concat(df_componentEquivalents_list)

        return final_new_arr, units_dict_new, final_df_CE

    def discern_plant_vendor_methods(self, input_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: applies logic for the assignment and creation of vendor methods
        # INPUTS:  
        #     input_arr - enovia new_arr dataframe
        # OUTPUTS:   
        #     new_arr  - enovia dataframe with rows added and labeled for vendor methods
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick bray    Jul-2020     Created      UKN
        # ---------------------------------------------------------------------------

        # Determine which performance spec rows are run at the lab per site
        characteristicList = ['code dating', 'contamination', 'count', 'expiration period', 'expiration', 'sampling',
                              'storage', 'height', 'label information', 'pallet', 'sampling', 'shelf life',
                              'storage conditions', 'unit count', 'weight', 'width']
        # input_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\input_arr1.csv')
        # test_column = self.help.caselessContains(input_arr.S_TEST_GROUP,"as received")
        # rohFrame = input_arr[(input_arr.BAP_SAP_TYPE == 'FERT')]
        # rohFrame = input_arr[((input_arr.BAP_SAP_TYPE == 'ROH') | ((input_arr.BAP_SAP_TYPE == 'FERT') & (self.help.caselessContains(input_arr.S_TEST_GROUP, "as received"))))]
        rohFrame = input_arr[((input_arr.BAP_SAP_TYPE == 'ROH') | ((input_arr.BAP_SAP_TYPE == 'HALB') & (
            self.help.caselessContains(input_arr.S_TEST_GROUP, "as received"))))]
        rohFrame1 = input_arr[((input_arr.BAP_SAP_TYPE == 'FERT'))]
        # rohFrame = rohFrame[self.help.caselessContains(input_arr.S_TEST_GROUP,"as received")]
        rohFrame.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\rohFrame.csv')
        rohFrame1.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\rohFrame1.csv')
        rohFrame = pd.concat([rohFrame, rohFrame1])
        rohFrame1.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\rohFrame2.csv')
        rohFrame.loc[((rohFrame['ACTION_REQUIRED'] == 'REPORT') & (
            ~(rohFrame['S_APPLICATION'].str.lower().str.contains('recontrol', regex=True)))), 'isVendorMethod'] = True
        rohFrame.loc[((rohFrame['ACTION_REQUIRED'] == 'REPORT') & (
            (rohFrame['S_APPLICATION'].str.lower().str.contains('recontrol', regex=True)))), 'isInternalMethod'] = True
        rohFrame.loc[((rohFrame['PLANT_TESTING_LEVEL'] == 'F') | (
                rohFrame.PLANT_TESTING_LEVEL == 'FR')), 'isInternalMethod'] = True

        # HALB products with Test Group = PACKED or PACKED RELEASE. a Criticality Factor != Logisitcs, a characteristic not in the list above, and with activiated and authorized to produce = TRUE
        halbFrame1 = input_arr[(self.help.caselessContains(input_arr.BAP_SAP_TYPE, 'HALB')) &
                               ((self.help.caselessContains(input_arr.S_TEST_GROUP, 'PACKED')) |
                                (self.help.caselessContains(input_arr.S_TEST_GROUP, 'PACKED RELEASE'))) &
                               (~self.help.caselessContains(input_arr.CRITICALITY_FACTOR, 'LOGISTICS')) &
                               ~input_arr.S_CHARACTERISTIC.str.lower().isin(characteristicList) &
                               (input_arr.ACTIVATED != 'FALSE') & ((input_arr.AUTHORIZED_TO_USE != 'FALSE') | (
                input_arr.AUTHORIZED_TO_PRODUCE != 'FALSE'))]
        halbFrame1 = halbFrame1.assign(isInternalMethod=True)
        # halbFrame1.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\halbFrame1.csv')
        # HALB products with Test Group != PACKED or PACKED RELEASE, a test group not containing 'as recieved', and authorized to use = TRUE
        halbFrame2 = input_arr[(self.help.caselessContains(input_arr.BAP_SAP_TYPE, 'HALB')) &
                               (~self.help.caselessContains(input_arr.S_TEST_GROUP, 'PACKED')) &
                               (~self.help.caselessContains(input_arr.S_TEST_GROUP, 'PACKED RELEASE')) &
                               (~self.help.caselessContains(input_arr.S_TEST_GROUP, 'as received')) &
                               (input_arr.ACTIVATED != 'FALSE') & ((input_arr.AUTHORIZED_TO_USE != 'FALSE') | (
                input_arr.AUTHORIZED_TO_PRODUCE != 'FALSE'))]
        halbFrame2 = halbFrame2.assign(isInternalMethod=True)
        # halbFrame2.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\halbFrame2.csv')
        # Join all tables above

        output_arr = pd.concat([rohFrame, halbFrame1, halbFrame2])
        output_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\output_arr.csv')
        # Remove Blanks and or everything that has a false
        remove_arr = output_arr[(output_arr['isVendorMethod'] == True) | (output_arr['isInternalMethod'] == True)]
        remove_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\remove_arr.csv')
        remove_arr['isInternalMethod'] = remove_arr['isInternalMethod'].fillna(False)
        remove_arr['isVendorMethod'] = remove_arr['isVendorMethod'].fillna(False)
        new_arr = remove_arr.reset_index(drop=True)
        new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\new_arrremove_arr.csv')

        #  #ROH products and HALBs containing as recieved treated as ROH Products
        # #All rows treated as ROH products that do not fall into one of the three categories above are dropeed

        # #HALB products with Test Group = PACKED or PACKED RELEASE. a Criticality Factor != Logisitcs, a characteristic not in the list above, and with activiated and authorized to produce = TRUE
        # #All HALB products not falling into the above two categories or treated as a ROH product are dropped
        # #All FERT products are dropped

        return new_arr

    def units_pull(self, key):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: pulls preconfigured database table and converts to a dictionary
        # INPUTS:  
        #     key - instance of md_load_key class 
        # OUTPUTS:   
        #     units_dict - dictionary for unit translation
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # VT            Mar-2020      Created     N/A
        # ---------------------------------------------------------------------------
        # oracle_db = sa.create_engine("oracle://nx_migrate:Fri06_Mar@am-use1-db-or-lims-dev-1.chttpy0ujv2p.us-east-1.rds.amazonaws.com:1521/limsdb", encoding="utf8")
        # connection = oracle_db.connect()
        # connection = pyodbc.connect(
        #     r'DRIVER={ODBC Driver 13 for SQL Server};Server=azw-nxautomwind;Database=azw-nxautowind;Trusted_Connection=yes;')
        driver = (r'DRIVER={ODBC Driver 13 for SQL Server};Server=%s;Database=%s;Trusted_Connection=yes;' % (
        self.key.server, self.key.database))
        connection = pyodbc.connect(r'%s' % driver)
        # connection = pyodbc.connect(
        #     r'DRIVER={ODBC Driver 13 for SQL Server};Server=%s;Database=%s;Trusted_Connection=yes;') %(self.key.server ,self.key.database)

        # qs = TrnUnits.objects.all()
        # units_table = read_frame(qs)
        # units_table = units_table.rename(columns={"ENOVIA_UNIT": "enovia_unit", "LVS_UNIT":"lvs_unit"})

        sql = '''select * from TRN_UNITS'''
        units_table = pd.read_sql(sql, con=connection)
        units_table.set_index('ENOVIA_UNIT', inplace=True)
        units_dict = units_table.to_dict()['LVS_UNIT']
        return units_dict

    def sandbox_pull_no_trn(self, where_clause):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: This is a modifiable query used to pull model methods and suggested model methods from destination db 
        # INPUTS:  
        #     where_clause - a string that can add extra qualifiers to the script
        # OUTPUTS:   
        #     mm_data - model method data 
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    June-2020  Created    UKN
        # ---------------------------------------------------------------------------
        # Model Methods
        dsn_tns = cx_Oracle.makedsn(self.key.ref_cred.makedsn1, self.key.ref_cred.makedsn2, self.key.ref_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        conn = pool.acquire(user=self.key.ref_cred.user, password=self.key.ref_cred.password)

        sql = ''' 
                select distinct
        w.workitemid as workitemid,
        w.workitemversionid,
        w.workitemdesc,
        w.versionstatus,
        wi.workitemitemid,
        pi.paramlistid, 
        pi.variantid, 
        pi.paramlistversionid, 
        pi.usersequence,
        pi.paramid, 
        pi.paramtype, 
        pi.datatypes, 
        pi.entryreftypeid, 
        pi.displayformat, 
        pi.transformrule,
        p.limitruleid,
        p.limitruleversionid,
        p.s_instrumenttype,
        p.s_paramlisttype,
        p.modifiableflag as MODIFIABLEFLAG,
        pi.numreplicates,
        pi.displayunits,
        pi.calcrule,
        pi.reportflag,
        pi.mandatoryflag,
        pi.instrumentfieldid as M_INSTRUMENTFIELDID,
        pi.u_adhocspec,
        pi.defaultvalue as M_DEFAULTVALUE,
        wi.repeatcount,
        wi.workitemitemrule,
        wi.usersequence as workitem_sequence,
        wi.mandatoryflag as WORKITEM_MANDATORY,
        wi.forcenewflag as WORKITEM_FORCENEW,
        p.paramlistid as qcb_paramlistid,
        p.variantid as qcb_variantid,
        pi.editorstyleid,
        pi.entrysdcid
        
        from paramlistitem pi 
        join (SELECT paramlistid, variantid, max (paramlistversionid) maxvers 
        FROM paramlist GROUP BY paramlistid, variantid) maxvers ON maxvers.paramlistid = pi.paramlistid 
            and maxvers.variantid = pi.variantid AND maxvers.maxvers = pi.paramlistversionid
        left join paramlist p on pi.paramlistid = p.paramlistid and pi.variantid = p.variantid 
            and pi.paramlistversionid = p.paramlistversionid 
        left join workitemitem wi on wi.keyid1 = p.paramlistid and wi.keyid3 = p.variantid
        join workitem w on w.workitemid = p.paramlistid
        JOIN (SELECT workitemid, max (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON 
            maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
        where p.activeflag = 'Y' and p.versionstatus not in ('E','A') 
        and p.paramlistid NOT LIKE 'RQC%' 
        and p.variantid like 'QC %' 
        and wi.workitemitemid is null {0} 

        UNION
        
        select distinct
        w.workitemid,
        w.workitemversionid,
        w.workitemdesc,
        w.versionstatus,
        wi.workitemitemid,
        pi.paramlistid, 
        pi.variantid, 
        pi.paramlistversionid, 
        pi.usersequence,
        pi.paramid, 
        pi.paramtype, 
        pi.datatypes, 
        pi.entryreftypeid, 
        pi.displayformat, 
        pi.transformrule,
        p.limitruleid,
        p.limitruleversionid,
        p.s_instrumenttype,
        p.s_paramlisttype,
        p.modifiableflag as MODIFIABLEFLAG,
        pi.numreplicates,
        pi.displayunits,
        pi.calcrule,
        pi.reportflag,
        pi.mandatoryflag,
        pi.instrumentfieldid as M_INSTRUMENTFIELDID,
        pi.u_adhocspec,
        pi.defaultvalue as M_DEFAULTVALUE,
        wi.repeatcount,
        wi.workitemitemrule,
        wi.usersequence as workitem_sequence,
        wi.mandatoryflag as WORKITEM_MANDATORY,
        wi.forcenewflag as WORKITEM_FORCENEW,
        qcb.paramlistid as qcb_paramlistid,
        qcb.variantid as qcb_variantid,
        pi.editorstyleid,
        pi.entrysdcid

        from workitem w 
        JOIN (SELECT workitemid, max (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON 
            maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
        join workitemitem wi on  w.workitemid = wi.workitemid and wi.workitemversionid = w.workitemversionid
        left join paramlistitem pi on wi.keyid1 = pi.paramlistid and wi.keyid3 = variantid
        join (SELECT paramlistid, variantid, max (paramlistversionid) maxvers 
        FROM paramlist GROUP BY paramlistid, variantid) maxvers ON maxvers.paramlistid = pi.paramlistid 
            and maxvers.variantid = pi.variantid AND maxvers.maxvers = pi.paramlistversionid
        left join paramlist p on pi.paramlistid = p.paramlistid and pi.variantid = p.variantid 
            and pi.paramlistversionid = p.paramlistversionid  
        left join paramlist qcb on qcb.paramlistid = w.workitemid AND qcb.variantid like 'QC%'
        where w.activeflag = 'Y' and p.activeflag = 'Y' and w.versionstatus not in ('E') 
        and p.versionstatus not in ('E') and w.workitemid NOT LIKE 'RQC%' {0} '''.format(where_clause)

        mm_data = pd.read_sql(sql, con=conn)
        conn.close()
        return mm_data.fillna('')

    def sandbox_pull_extra_tables(self, workitem_string):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: pulls instruments, reagents, attributes and paramlimits 
        # INPUTS:  
        #     workitem_string - string of test methodIDs from models seperated by commas
        # OUTPUTS:   
        #     instrument_table - table of instruments that correspond to existing matched models
        #     attribute_table
        #     reagent_table
        #     paramlimit_table
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray   July-2020   Created   UKN 
        # ---------------------------------------------------------------------------
        # takes in a select list of workitems existing in enovia and searches for their corresponding tables in sandbox
        # list is formatted in string fit for sql

        # Handle situation with no model method matches
        if workitem_string != '()':
            workitem_string = 'and w.workitemid IN {}'.format(workitem_string)
        else:
            workitem_string = ''

        dsn_tns = cx_Oracle.makedsn(self.key.ref_cred.makedsn1, self.key.ref_cred.makedsn2, self.key.ref_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        conn = pool.acquire(user=self.key.ref_cred.user, password=self.key.ref_cred.password)

        # INSTRUMENTS SQL
        instrument_sql = '''Select
        w.workitemid,
        w.workitemversionid,
        --WorkItemInstrumentType
        wii.instrumentcount as wii_instrumentcount, 
        wii.instrumenttypeid as wii_instrumenttypeid, 
        wii.mandatoryflag as wii_mandatoryflag, 
        wii.usersequence as wii_usersequence, 
        wii.workiteminstrumentitemid as wii_workiteminstrumentitemid, 
        wii.workitemitemid as wii_workitemitemid
      
        from workitem w 
        JOIN (SELECT workitemid, max (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
        JOIN workiteminstrument wii on wii.workitemid = w.workitemid and wii.workitemversionid = w.workitemversionid
        where w.activeflag = 'Y' and w.versionstatus not in ('E','A') {}'''.format(workitem_string)

        # REAGENTS SQL
        reagent_sql = '''Select
        w.workitemid,
        --WorkitemReagentType
        wir.mandatoryflag as wir_mandatoryflag, 
        wir.reagenttypeid as wir_reagenttypeid, 
        wir.reagenttypeitemid as wir_reagenttypeitemid, 
        wir.usersequence as wir_usersequence, 
        wir.workitemitemid as wir_workitemitemid
        
        from workitem w 
        JOIN (SELECT workitemid, max (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
        JOIN workitemreagenttype wir on wir.workitemid = w.workitemid and wir.workitemversionid = w.workitemversionid
        WHERE w.activeflag = 'Y' and w.versionstatus not in ('E','A') {}'''.format(workitem_string)

        # ATTRIBUTES SQL
        attribute_sql = '''Select
        w.workitemid,
        w.workitemversionid,
        --SDIAttribute
        sda.attributeid as sda_attributeid, 
        sda.attributeinstance as sda_attributeinstance, 
        sda.attributesdcid as sda_attributesdcid, 
        sda.attributesourcetype as sda_attributesourcetype, 
        sda.clobvalue as sda_clobvalue, 
        sda.copydowncontext as sda_copydowncontext, 
        sda.datatype as sda_datatype, 
        sda.editorstyleid as sda_editorstyleid, 
        sda.editreftypeid as sda_editreftypeid, 
        sda.editsdcid as sda_editsdcid, 
        sda.hiddenflag as sda_hiddenflag, 
        sda.instructionflag as sda_instructionflag, 
        sda.instructiontext as sda_instructiontext, 
        sda.mandatoryflag as sda_mandatoryflag, 
        sda.sdcid as sda_sdcid, 
        sda.sourceattributeinstance as sda_sourceattributeinstance, 
        sda.sourcesdcid as sda_sourcesdcid, 
        sda.usersequence as sda_usersequence
         
        from workitem w 
        JOIN (SELECT workitemid, max (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
        JOIN sdiattribute sda ON sda.keyid1 = w.workitemid and w.workitemversionid = sda.keyid2 and sda.sdcid = 'WorkItem' and sda.attributesdcid = 'SDIWorkItem'
        WHERE w.activeflag = 'Y' and w.versionstatus not in ('E','A') {}'''.format(workitem_string)

        # PARAM LIMITS SQL
        param_limit_sql = '''Select
        w.workitemid,
        w.versionstatus,
		--ParamListItems
		pi.paramlistid, 
        pi.variantid,  
        pi.paramid, 
		--ParamLimits
        pll.paramtype as pll_paramtype, 
        pll.limitfailedactionid as pll_limitfailedactionid, 
        pll.limittypeid as pll_limittypeid, 
        pll.managedflag as pll_managedflag, 
        pll.operator as pll_operator, 
        pll.value1 as value1,
        pll.value2 as value2,
        pll.paramid as pll_paramid, 
        pll.unitsid as pll_unitsid, 
        pll.usersequence as pll_usersequence
        
        from workitem w 
        JOIN (SELECT workitemid, max (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
        --left join paramlist p on pi.paramlistid = p.paramlistid and pi.variantid = p.variantid and pi.paramlistversionid = p.paramlistversionid 
        join workitemitem wi on  w.workitemid = wi.workitemid and wi.workitemversionid = w.workitemversionid
        join paramlistitem pi on wi.keyid1 = pi.paramlistid and wi.keyid3 = variantid and wi.keyid2 = paramlistversionid
        join paramlimits pll on pll.paramlistid = pi.paramlistid and 
            pll.variantid = pi.variantid and pll.paramlistversionid = pi.paramlistversionid and pll.paramid = pi.paramid and pll.paramtype = pi.paramtype
        where wi.keyid2 <> 'C' and w.activeflag = 'Y' and w.versionstatus not in ('E','A') {0}
        
        UNION

        Select
        w.workitemid,
        w.versionstatus,
		--ParamListItems
		pi.paramlistid, 
        pi.variantid,  
        pi.paramid, 
		--ParamLimits
        pll.paramtype as pll_paramtype, 
        pll.limitfailedactionid as pll_limitfailedactionid, 
        pll.limittypeid as pll_limittypeid, 
        pll.managedflag as pll_managedflag, 
        pll.operator as pll_operator, 
        pll.value1 as value1,
        pll.value2 as value2,
        pll.paramid as pll_paramid, 
        pll.unitsid as pll_unitsid, 
        pll.usersequence as pll_usersequence
        
        from workitem w 
        JOIN (SELECT workitemid, max (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
        --left join paramlist p on pi.paramlistid = p.paramlistid and pi.variantid = p.variantid and pi.paramlistversionid = p.paramlistversionid 
        join workitemitem wi on  w.workitemid = wi.workitemid and wi.workitemversionid = w.workitemversionid
        join paramlistitem pi on wi.keyid1 = pi.paramlistid and wi.keyid3 = variantid
        join (SELECT paramlistid, variantid, max (paramlistversionid) maxvers 
        FROM paramlist GROUP BY paramlistid, variantid) maxvers ON maxvers.paramlistid = pi.paramlistid and maxvers.variantid = pi.variantid AND maxvers.maxvers = pi.paramlistversionid
        join paramlimits pll on pll.paramlistid = pi.paramlistid and 
            pll.variantid = pi.variantid and pll.paramlistversionid = pi.paramlistversionid and pll.paramid = pi.paramid and pll.paramtype = pi.paramtype
        where wi.keyid2 = 'C' and w.activeflag = 'Y' and w.versionstatus not in ('E','A') {0}
        
        
        
        '''.format(workitem_string)

        # PERFORM QUERIES
        instrument_data = pd.read_sql(instrument_sql, con=conn)
        reagent_data = pd.read_sql(reagent_sql, con=conn)
        attribute_data = pd.read_sql(attribute_sql, con=conn)
        param_limit_data = pd.read_sql(param_limit_sql, con=conn)
        conn.close()
        return instrument_data.fillna(''), reagent_data.fillna(''), attribute_data.fillna(''), param_limit_data.fillna(
            '')

    def enovia_row_splitting(self, source_df2):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: splits rows pulled from enovia that refer to multiple test methods into multiple different rows
        # INPUTS:  
        #     source_df2 - analagous to new_arr. raw enovia dataframe 
        # OUTPUTS:   
        #     new_arr - input dataframe but now split on certain characters
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray   Jun - 2020    Created   UKN
        # ---------------------------------------------------------------------------
        # seperates rows containing multiple gcas into multiples rows with one gcas each
        # excludes specified other test methods numbers from this splitting
        not_to_be_split_otmn_list = ['Scanner-lab or line']
        # creates frame of rows not to be split
        not_to_be_split_frame = source_df2[source_df2['S_OTHER_TEST_METHOD_NUMBER'].isin(not_to_be_split_otmn_list)]
        # creates frame of rows to be split
        source_df2 = source_df2[~source_df2['S_OTHER_TEST_METHOD_NUMBER'].isin(not_to_be_split_otmn_list)]

        # Adjust for FPM List Data changed "|"" to "," on the split
        source_df2.loc[:, 'S_TM_NAME'] = source_df2['S_TM_NAME'].astype('str')
        source_df2.loc[:, 'S_TM_NAME'] = source_df2['S_TM_NAME'].replace(' ', '')
        x = source_df2.assign(**{'S_TM_NAME': source_df2['S_TM_NAME'].str.split(',')})
        arr = x.explode('S_TM_NAME')
        arr.insert(1, "OLD_TM_NAME", source_df2['S_TM_NAME'], True)
        arr2 = arr.reset_index(drop=True)

        # splitting up rows based on special characters or words in TM string
        # changed bc query
        y = arr2.assign(**{'S_OTHER_TEST_METHOD_NUMBER': arr2['S_OTHER_TEST_METHOD_NUMBER'].str.split(
            r" or | OR |&amp;| and |:|,|;| or", expand=False)})
        arr3 = y.explode('S_OTHER_TEST_METHOD_NUMBER')

        # appends back those not eligible to split
        arr3 = arr3.append(not_to_be_split_frame)

        new_arr = arr3.reset_index(drop=True)
        new_arr.fillna('', inplace=True)

        # Make new column S_METHOD_VERSION that has the test method GCAS.00RevisionNumber
        new_arr['S_METHOD_VERSION'] = new_arr['S_TM_NAME']
        new_arr['S_TM_NAME'] = new_arr['S_TM_NAME'].str.split('.').str[0]
        new_arr['S_TM_NAME'] = new_arr['S_TM_NAME'].str.strip()

        new_arr = new_arr.drop(columns=['COMPONENT_EQUIVALENTS'], axis=1)
        # Extracting first list value from list for PRODUCT_CATEGORY_PLATFORM
        for i in new_arr.index:
            product_category_platform = new_arr['PRODUCT_CATEGORY_PLATFORM'][i]
            new_arr['PRODUCT_CATEGORY_PLATFORM'][i] = product_category_platform[0] if product_category_platform else ''

        new_arr = new_arr.drop_duplicates()

        new_arr['index1'] = new_arr.index
        new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file9159.csv')
        return new_arr

    def astm_version_remover(self, new_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: removes version from astm rows in the S_OTHER_TEST_METHOD_NUMBER field 
        # INPUTS:  
        #     new_arr
        # OUTPUTS:   
        #     new_arr - now with verisons removed 
        # NOTES: this is a direct requirement likely in ALM 
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray   May-2020     Created     UKN  
        # Ashley Crumholt Jun-2021    Fixed
        # ---------------------------------------------------------------------------
        astm = new_arr[(new_arr['TEST_METHOD_ORIGIN'].str.contains('ASTM')) & (
            new_arr['S_OTHER_TEST_METHOD_NUMBER'].str.contains('-'))]
        astm['S_OTHER_TEST_METHOD_NUMBER'] = astm['S_OTHER_TEST_METHOD_NUMBER'].apply(
            lambda x: x.split('-')[0] if x.split('-')[0][-1].isdigit() else x)
        new_arr = new_arr[((~new_arr['TEST_METHOD_ORIGIN'].str.contains('ASTM')) | (
            ~new_arr['S_OTHER_TEST_METHOD_NUMBER'].str.contains('-')))]
        new_arr = pd.concat([new_arr, astm])
        new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file101.csv')
        return new_arr

    def enov_comp_splitter(self, new_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Finds methods that should be split into one compendia method and one PG method and splits them
        # INPUTS:  
        #     new_arr
        # OUTPUTS:   
        #     new_arr - now with new rows added
        # NOTES: 
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray   May-2020     Created     UKN  
        # ---------------------------------------------------------------------------
        origin_list = ['PG', 'P AND G', 'SUPPLIER', 'USP', 'EP', 'JP', 'NF', 'USP-EP', 'USP/EP', 'USP-NF', 'FCC', 'P&G',
                       'PANDG', 'SOP', 'Site / P&G', 'Site/ P&G', 'Site/P&G', 'Site/PG']
        filtered_arr = new_arr[(new_arr['TEST_METHOD_ORIGIN'] != '') & (new_arr['S_TM_NAME'] != '') & \
                               (new_arr['S_TM_NAME'] != 'None') & \
                               (~new_arr['TEST_METHOD_ORIGIN'].isin(origin_list)) & \
                               (new_arr['S_TM_NAME'] != '64018297') & \
                               (new_arr['S_TM_NAME'] != '64018298')]
        filtered_arr1 = filtered_arr.copy()
        filtered_arr1 = filtered_arr1.drop(['TEST_METHOD_ORIGIN', 'S_OTHER_TEST_METHOD_NUMBER'], axis=1)
        filtered_arr2 = filtered_arr.copy()
        filtered_arr2 = filtered_arr2.drop(['S_TM_NAME', 'BAT_SAP_DESCRIPTION'], axis=1)
        filtered_arr1 = filtered_arr1.reset_index(drop=True)
        filtered_arr1['index1'] = filtered_arr1.index
        filtered_arr2 = filtered_arr2.reset_index(drop=True)
        filtered_arr2['index1'] = filtered_arr2.index

        new_arr = new_arr[(new_arr['TEST_METHOD_ORIGIN'] == '') | \
                          (new_arr['TEST_METHOD_ORIGIN'].isin(origin_list)) | (new_arr['S_TM_NAME'] == '') | \
                          (new_arr['S_TM_NAME'] == 'None') | (new_arr['S_TM_NAME'] != '64018297') | \
                          (new_arr['S_TM_NAME'] != '64018298')]

        new_arr = new_arr.append([filtered_arr1, filtered_arr2], ignore_index=True)
        new_arr = new_arr.reset_index(drop=True)
        new_arr['index1'] = new_arr.index
        new_arr.to_csv(r'C:\MD_ETL\backupfolder_do not delete\0605\file99.csv')
        return new_arr

    def assign_micro_methods(self, new_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Finds methods that should be labeled micro and marks them wih "true" in the isMicroMethod field
        # INPUTS:  
        #     new_arr
        # OUTPUTS:   
        #     new_arr - now with new column added
        # NOTES: 
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray   May-2020     Created     UKN  
        # ---------------------------------------------------------------------------
        new_arr['MockTMName'] = (new_arr['S_CHARACTERISTIC'] + ' ' + new_arr['TEST_METHOD_ORIGIN'] + ' ' + new_arr[
            'S_OTHER_TEST_METHOD_NUMBER'] + ' ' + new_arr['BAP_SAP_DESCRIPTION'] + ' ' + new_arr[
                                     'BAT_SAP_DESCRIPTION']).fillna('')
        new_arr.loc[
            new_arr['MockTMName'].str.lower().str.contains('mct|micro|gram stain', regex=True), 'isMicroMethod'] = True
        new_arr['isMicroMethod'] = new_arr['isMicroMethod'].fillna(False)
        new_arr = new_arr.drop(['MockTMName'], axis=1)
        return new_arr

    def mark_characterisitic_duplicates(self, new_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: adds a field called 'isCharacterDuplicate' that indicates if additional informaiton will need to be added to the characteristic to make it unique  
        # INPUTS:  
        #     new_arr - enovia df
        # OUTPUTS:   
        #     new_arr - now with column added 
        # NOTES: this field will be referenced in the creation of the Parameter_Consumable_Instrument field in test method transformation
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    Jul-2020    Created     UKN
        # ---------------------------------------------------------------------------
        new_arr.loc[new_arr[
            ['S_GCAS', 'S_CHARACTERISTIC', 'S_CHARACTERISTIC_SPECIFICS', 'S_TEST_GROUP', 'PLANT_TESTING_LEVEL',
             'S_METHOD_VERSION', 'S_TM_NAME', 'TEST_METHOD_LOGIC', 'TEST_METHOD_ORIGIN', 'S_OTHER_TEST_METHOD_NUMBER',
             'TEST_METHOD_REF_DOC_NAME', 'S_SAMPLING', 'SUBGROUP', 'PLANT_TESTING_RETESTING', 'ACTION_REQUIRED',
             'CRITICALITY_FACTOR']].duplicated(keep=False), 'isCharacterDuplicate'] = True
        new_arr.isCharacterDuplicate = new_arr.isCharacterDuplicate.fillna(False)

        new_arr.loc[new_arr[
            ['S_GCAS', 'S_CHARACTERISTIC', 'S_CHARACTERISTIC_SPECIFICS', 'S_TEST_METHOD_SPECIFICS', 'S_TEST_GROUP',
             'S_SAMPLING', 'PLANT_TESTING_LEVEL', 'S_METHOD_VERSION', 'S_TM_NAME', 'TEST_METHOD_LOGIC',
             'TEST_METHOD_ORIGIN', 'S_OTHER_TEST_METHOD_NUMBER', 'PLANT_TESTING_RETESTING', 'S_APPLICATION',
             'ACTION_REQUIRED', 'CRITICALITY_FACTOR']].duplicated(keep=False), 'isCharacterStillDuplicate'] = True
        new_arr.isCharacterStillDuplicate = new_arr.isCharacterStillDuplicate.fillna(False)

        return new_arr

    def remove_validation_documents(self, new_arr):
        # DESCRIPTION: Pull the enovia information from the NEXUS2 tables and convert into usable dataframe
        # INPUTS:  
        #     new_arr - dataframe that represents the rows of enovia specification data from the extract
        # OUTPUTS:   
        #     new_arr - now with validation documents removed
        # NOTES: this function currently does nothing as the validation documents were removed from the extract
        # REVISION HISTORY  
        # Name                      Date         Reason                 Github Commit  
        # Patrick Bray            Jul-2020     Created                  N/A
        # Ashley Crumholt         May-2021     FPM Updates              N/A
        # Siraz                   May-2021     updated validation reports
        # ---------------------------------------------------------------------------
        validation_reports = pd.read_csv(
            self.key.test_path + 'List of Enovia GCAS Methods that are Validation Reports.csv').fillna('')
        validation_reports = validation_reports[validation_reports['DESCRIPTION'].str.contains('Validation|VALIDATION')]
        new_arr_no_vd = new_arr[~new_arr['S_TM_NAME'].astype(str).isin(validation_reports['NAME'].astype(str))]
        print('Validation Reports Found: ', len(new_arr) - len(new_arr_no_vd))
        new_arr = new_arr_no_vd.copy()
        return new_arr

    # DATABASE QUERY FUNCTIONS
    def custom_sql_query_mda(self, sql):
        # accepts a string to use as query from md_automation
        dsn_tns = cx_Oracle.makedsn(self.key.dest_cred.makedsn1, self.key.dest_cred.makedsn2,
                                    self.key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        conn = pool.acquire(user=self.key.dest_cred.user, password=self.key.dest_cred.password)
        df = pd.read_sql(sql, con=conn)
        conn.close()
        return df.fillna('')

    def custom_sql_query_md_release(self, sql):
        # accepts a string to use as query from md_release
        print('server credentials ', self.key.ref_cred.makedsn1)
        dsn_tns = cx_Oracle.makedsn(self.key.ref_cred.makedsn1, self.key.ref_cred.makedsn2, self.key.ref_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        conn = pool.acquire(user=self.key.ref_cred.user, password=self.key.ref_cred.password)
        df = pd.read_sql(sql, con=conn)
        conn.close()
        return df.fillna('')

    def custom_sql_query_nx_migrate(self, sql):
        # accepts a string to use as query from nx_migrate
        dsn_tns = cx_Oracle.makedsn(self.key.source_cred.makedsn1, self.key.source_cred.makedsn2,
                                    self.key.source_cred.makedsn3)
        conn = cx_Oracle.connect(user=self.key.source_cred.user, password=self.key.source_cred.password, dsn=dsn_tns)
        df = pd.read_sql(sql, con=conn)
        conn.close()
        return df.fillna('')

    def construct_initial_query(self, gcas_str, site_code_str, help):
        # start timer
        start_process_time = time.time()

        # Extract from FPM
        # Fpm = fpm.FPM('CSV','','')
        # FPM Connection
        Fpm = fpm.FPM(cf.env(), cf.un(), cf.pw())
        # FPM extraction
        # ddf = Fpm.query(gcas_str, '002', 'Finished Product Part')
        # ddf = Fpm.query(gcas_str, gcasversion_str, fptype_str)
        ddf = Fpm.query(gcas_str, '', '')
        # Check valid GCAS
        if isinstance(ddf, list):
            if ('error_message' in ddf[1]):
                return (ddf[1]['error_message'], '', '')
        # print(ddf.get('error_message') == 'error_message')
        # for items in ddf:

        # if ('error_message' in ddf[1]):
        #     return ddf[1]['error_message']
        #     else:
        # DEFINE DATA FRAMES
        # Parts lists only product description, type, version
        df_parts = ddf['df_parts']
        # spec limits per test per product
        df_specs = ddf['df_specs']
        # test method gcas to description matching
        df_methods = ddf['df_methods']
        # plants has which site codes run which products
        df_plants = ddf['df_plants']
        # component equivalent have which sites run which suppliers for the product variant
        df_componentEquivalents = ddf['df_componentEquivalents']

        # FILTER DATA FRAMES
        df_plants = df_plants[df_plants["PLANT_NAME"].str.contains(site_code_str)]
        df_componentEquivalents = df_componentEquivalents[
            (df_componentEquivalents["PQR_PLANT_CODE"].str.contains(site_code_str)) & (
                    df_componentEquivalents["STATE"] == 'Release') & (
                    df_componentEquivalents["PQR_STATE"] == 'Approved')]
        df_specs = df_specs[(~df_specs['NO'].str.contains('-1'))]
        df_parts = df_parts[(~df_parts["NAME"].str.contains('CUP'))]

        # Water products will not be created, water will be tested using environmental monitoring techniques in NEXUS
        water_gcas = ['10000001', '10048874', '10048877', '10053825', '10091827', '13003292', '90099684', '91273853',
                      '91273854', '91290230', '91290231', '91305146', '91305147', '91348568', '91488737', '91569090',
                      '91575743', '91680630', '91722794', '91722911', '91740923', '91766419', '95599203', '99503115']
        df_specs = df_specs[(~df_specs['NAME'].isin(water_gcas))]

        process_char = ['Sampling', 'Reuse', 'Storage conditions', 'Stability storage conditions',
                        'Stability interval(S)', 'Stability test interval(s)', 'Temperature', 'Shipping information',
                        'Frequency']
        df_specs = df_specs[(~df_specs['CHARACTERISTICS'].isin(process_char))]

        # Option to split data output by TYPE
        # df_parts = df_parts[(df_parts["TYPE"].str.contains('Packag'))]
        # df_parts = df_parts[(df_parts["TYPE"].str.contains('Raw Material'))]
        # df_parts = df_parts[(df_parts["TYPE"].str.contains('Formul'))]

        # Apply idxmax() and use .loc() on dataframe to filter the rows with max values:
        # version = df_methods['TEST_METHOD_REVISION'].astype(str).replace('', '', regex=True)
        # print ("VERSION")
        # print (version)
        # df_methods.loc[df_methods.groupby(["NAME", "REVISION", "TYPE", "TEST_METHOD_NAME"])["TEST_METHOD_REVISION"].idxmax()]

        # MERGE DATA FRAMES
        no_bat_df2 = pd.merge(df_parts, df_plants, how='inner', on=['NAME', 'REVISION', 'TYPE'])
        help.excel(no_bat_df2, 'v_no_bat_df2_NoSpecs')

        no_bat_df2 = pd.merge(no_bat_df2, df_specs, how='inner', left_on=['NAME', 'REVISION', 'TYPE'],
                              right_on=['NAME', 'REVISION', 'TYPE'])
        help.excel(no_bat_df2, 'v_no_bat_df2_Specs')
        df_componentEquivalents = pd.merge(df_parts, df_componentEquivalents, how='left',
                                           left_on=['NAME', 'REVISION', 'TYPE'],
                                           right_on=['PART_NAME', 'PART_REVISION', 'PART_TYPE'])
        # help.excel(df_componentEquivalents, 'df_componentEquivalents_postJoin')

        # RENAME DATA FRAME COLUMNS
        df_methods.rename(columns={'TEST_METHOD_DESCRIPTION': 'BAT_DESCRIPTION',
                                   'TEST_METHOD_SAP_DESCRIPTION': 'BAT_SAP_DESCRIPTION'}, inplace=True)

        no_bat_df2.rename(columns={'NAME': 'S_GCAS',
                                   'CHARACTERISTICS': 'S_CHARACTERISTIC',
                                   'CHARACTERISTICS_SPECIFICS': 'S_CHARACTERISTIC_SPECIFICS',
                                   'NO': 'S_NO',
                                   'LOWER_ROUTINE_RELEASE_LIMIT': 'LOWER_RRL',
                                   'UPPER_ROUTINE_RELEASE_LIMIT': 'UPPER_RRL',
                                   'TARGET': 'S_TARGET',
                                   'BASIS': 'S_BASIS',
                                   'APPLICATION': 'S_APPLICATION',
                                   'TEST_GROUP': 'S_TEST_GROUP',
                                   'TEST_METHOD_NAME': 'S_TM_NAME',
                                   'TEST_METHOD_SPECIFICS': 'S_TEST_METHOD_SPECIFICS',
                                   'OTHER_TEST_METHOD_NUMBER': 'S_OTHER_TEST_METHOD_NUMBER',
                                   'PLANT_NAME': 'PLANT',
                                   'TYPE': 'BAP_TYPE',
                                   'SAP_TYPE': 'BAP_SAP_TYPE',
                                   'SAP_DESCRIPTION': 'BAP_SAP_DESCRIPTION',
                                   'DESCRIPTION': 'BAP_DESCRIPTION',
                                   'STATUS': 'BAP_STATUS',
                                   'REVISION_x': 'BOM_VERSION',
                                   'SAMPLING': 'S_SAMPLING',
                                   'REVISION': 'BAP_VERSION',
                                   'TEST_METHOD_REFERENCE_DOCUMENT_NAME': 'TEST_METHOD_REF_DOC_NAME'
                                   }, inplace=True)

        # Make dictionary lists into strings
        no_bat_df2['S_TM_NAME'] = no_bat_df2['S_TM_NAME'].apply(', '.join)
        no_bat_df2['S_TEST_GROUP'] = no_bat_df2['S_TEST_GROUP'].apply(', '.join)
        no_bat_df2['TEST_METHOD_REF_DOC_NAME'] = no_bat_df2['TEST_METHOD_REF_DOC_NAME'].apply(', '.join)
        no_bat_df2 = no_bat_df2.drop(columns=['METHODS'])
        no_bat_df2 = no_bat_df2.assign(S_TM_NAME=no_bat_df2.S_TM_NAME.str.split(",")).explode('S_TM_NAME')

        # TEMPORARY BANDAID REMOVE
        # no_bat_df2 = no_bat_df2[(~no_bat_df2["S_TM_NAME"].str.contains('96282807'))]

        # Create additional columns
        no_bat_df2['FP_SITECODE'] = site_code_str

        df_methods['METHOD_MERGED'] = df_methods['TEST_METHOD_NAME'] + "." + df_methods['TEST_METHOD_REVISION']

        # Verification Purposes - Holds original value
        no_bat_df2['orig_other_tm_num'] = no_bat_df2['S_OTHER_TEST_METHOD_NUMBER']
        no_bat_df2['orig_tm_origin'] = no_bat_df2['TEST_METHOD_ORIGIN']
        no_bat_df2['orig_tm_name'] = no_bat_df2['S_TM_NAME']

        # help.excel(no_bat_df2, 'no_bat_df2_init')
        # help.excel(df_componentEquivalents, 'df_componentEquivalents_init')
        # help.excel(df_methods, 'df_methods_init')

        end_process_time = time.time()
        print("-----------------------------------")
        print(" Data Extraction Process completed IN " + self.help.time_diff(start_process_time, end_process_time))
        print("-----------------------------------")

        return no_bat_df2, df_methods, df_componentEquivalents

    def assign_characteristics(self, new_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Search for Identification Characteristics (ABC)
        # INPUTS:  
        #     input_arr - enovia new_arr dataframe
        # OUTPUTS:   
        #     new_arr  - enovia dataframe with column labeled characteristics specifics when S_CHARACTERISTIC_SPECIFICS is empty string & S_CHARACTERISTIC = 'Identification'
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name     Date         Reason          ALM
        # Siraz    March-2021   Created         2164
        # Siraz    March-2021   Defect fix    
        # ---------------------------------------------------------------------------
        # Create list of aphabets with isolated Capital letters to check probability
        lst_with_space = [' {} '.format(elem) for elem in list(ascii_uppercase)]
        lst_Rspace = [' {}'.format(elem) for elem in list(ascii_uppercase)]
        lst_Lspace = ['{} '.format(elem) for elem in list(ascii_uppercase)]
        lst_wo_space = ['{}'.format(elem) for elem in list(ascii_uppercase)]
        lst_spChar = ['.', '-', '_', ',']
        lst_with_spchar = []
        for val in list(ascii_uppercase):
            for j in lst_spChar:
                lst_with_spchar.append(' {} '.format(val + j))
                lst_with_spchar.append(' {} '.format(j + val))

        try:
            # Iterate over list created 
            for c in lst_with_spchar:
                new_arr['S_CHARACTERISTIC_SPECIFICS'] = np.where((new_arr['S_CHARACTERISTIC_SPECIFICS'] == '') & (
                    new_arr['S_TEST_METHOD_SPECIFICS'].str.contains(pat=c, regex=False)) & (new_arr[
                                                                                                'S_CHARACTERISTIC'] == 'Identification'),
                                                                 c.strip().translate(
                                                                     {ord(char): "" for char in ",.-_"}),
                                                                 new_arr['S_CHARACTERISTIC_SPECIFICS'])
            for c in lst_Lspace:
                new_arr['S_CHARACTERISTIC_SPECIFICS'] = np.where((new_arr['S_CHARACTERISTIC_SPECIFICS'] == '') & (
                    new_arr['S_TEST_METHOD_SPECIFICS'].str.startswith(pat=c)) & (new_arr[
                                                                                     'S_CHARACTERISTIC'] == 'Identification'),
                                                                 c.strip(), new_arr['S_CHARACTERISTIC_SPECIFICS'])
            for c in lst_with_space:
                new_arr['S_CHARACTERISTIC_SPECIFICS'] = np.where((new_arr['S_CHARACTERISTIC_SPECIFICS'] == '') & (
                    new_arr['S_TEST_METHOD_SPECIFICS'].str.contains(pat=c, regex=False)) & (new_arr[
                                                                                                'S_CHARACTERISTIC'] == 'Identification'),
                                                                 c.strip(), new_arr['S_CHARACTERISTIC_SPECIFICS'])
            for c in lst_Rspace:
                new_arr['S_CHARACTERISTIC_SPECIFICS'] = np.where((new_arr['S_CHARACTERISTIC_SPECIFICS'] == '') & (
                    new_arr['S_TEST_METHOD_SPECIFICS'].str.endswith(pat=c)) & (new_arr[
                                                                                   'S_CHARACTERISTIC'] == 'Identification'),
                                                                 c.strip(), new_arr['S_CHARACTERISTIC_SPECIFICS'])
            for c in lst_wo_space:
                new_arr['S_CHARACTERISTIC_SPECIFICS'] = np.where(
                    (new_arr['S_CHARACTERISTIC_SPECIFICS'] == '') & (new_arr['S_TEST_METHOD_SPECIFICS'] == c) & (
                            new_arr['S_CHARACTERISTIC'] == 'Identification'), c,
                    new_arr['S_CHARACTERISTIC_SPECIFICS'])

            return new_arr

        except Exception as e:
            print('assign Characteristics error:', str(e))

    def remove_existing_child_rec(self, new_arr):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Existing Child Table Filter  
        # INPUTS:  
        #     input_arr - enovia new_arr dataframe
        # OUTPUTS:   
        #     new_arr  - remove destination LV already exist records from new_arr
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name     Date         Reason          ALM
        # Siraz    March-2021   Created         
        # ---------------------------------------------------------------------------
        try:
            # Specification records to drop already in LVS
            specIDSeries = new_arr.apply(
                lambda x: self.help.spec_id_mods(x['S_APPLICATION'], x['S_TEST_GROUP'], x['S_GCAS'], x['FP_SITECODE']),
                axis=1)
            specID = self.help.generate_unique_sql_string(specIDSeries, sep=',', are_strings=True)
            specID_sql = 'select distinct specid from spec where specid IN ({0})'.format(specID)
            specID_drop = self.custom_sql_query_mda(specID_sql)
            spec_lst_to_drop = self.help.dataframe_tolist(specID_drop)

            # Sampling plans records to drop already in LVS
            sampIDSeries = st.checkSamplingPlanId(self.help, new_arr)
            sampID = self.help.generate_unique_sql_string(sampIDSeries, sep=',', are_strings=True)
            samp_sql = 'select distinct S_SAMPLINGPLANID from S_SAMPLINGPLAN where S_SAMPLINGPLANID IN ({0})'.format(
                sampID)
            sampID_drop = self.custom_sql_query_mda(samp_sql)
            samp_lst_to_drop = self.help.dataframe_tolist(sampID_drop)
            new_arr = new_arr[~new_arr.S_GCAS.isin(samp_lst_to_drop) | ~new_arr.S_GCAS.isin(spec_lst_to_drop)]
            return new_arr

        except Exception as e:
            print('error while dropping existing child records:', str(e))

    def remove_existing_sampling_plans(self, sampling_plan_frame):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Existing Child Table Filter - remove sampling plans
        # INPUTS:  
        #     input_arr - sampling_plan_frame dataframe
        # OUTPUTS:   
        #     sampling_plan_frame  - remove destination LV already exist records from sampling_plan_frame
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name     Date         Reason          ALM
        # Siraz    April-2021   Created         
        # ---------------------------------------------------------------------------
        try:
            # Sampling plans records to drop already in LVS
            sampIDSeries = sampling_plan_frame['SamplingPlanID']
            sampID = self.help.generate_unique_sql_string(sampIDSeries, sep=',', are_strings=True)
            samp_sql = 'select distinct S_SAMPLINGPLANID from S_SAMPLINGPLAN where S_SAMPLINGPLANID IN ({0})'.format(
                sampID)
            sampID_drop = self.custom_sql_query_mda(samp_sql)
            samp_lst_to_drop = sampID_drop['S_SAMPLINGPLANID'].tolist()
            sampling_plan_frame = sampling_plan_frame[~sampling_plan_frame.SamplingPlanID.isin(samp_lst_to_drop)]
            return sampling_plan_frame

        except Exception as e:
            print(traceback.format_exc())
            print('error while dropping existing sampling plans records:', str(e))

    def remove_existing_specs(self, spec_frame):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: Existing Child Table Filter - remove specs
        # INPUTS:  
        #     input_arr - spec_frame dataframe
        # OUTPUTS:   
        #     spec_frame  - remove destination LV already exist records from spec_frame
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name     Date         Reason          ALM
        # Siraz    April-2021   Created         
        # ---------------------------------------------------------------------------
        try:
            specIDSeries = spec_frame['SpecID']
            specID = self.help.generate_unique_sql_string(specIDSeries, sep=',', are_strings=True)
            specID_sql = 'select distinct specid from spec where specid IN ({0})'.format(specID)
            specID_drop = self.custom_sql_query_mda(specID_sql)
            spec_lst_to_drop = specID_drop['SPECID'].tolist()
            spec_frame = spec_frame[~spec_frame.SpecID.isin(spec_lst_to_drop)]
            return spec_frame

        except Exception as e:
            print(traceback.format_exc())
            print('error while dropping existing specs records:', str(e))

    # Check and return whether Category is already existing in target system or not
    def check_existing_Category(self, key, categoryid, cr_desc):

        dsn_tns = cx_Oracle.makedsn(self.key.dest_cred.makedsn1, self.key.dest_cred.makedsn2,
                                    self.key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        conn = pool.acquire(user=self.key.dest_cred.user, password=self.key.dest_cred.password)

        category_sql = "select distinct categoryid from category where sdcid = 'LV_ProdVariant'"
        cr_desc_sql = "select * from changerequest"
        cat_table = pd.read_sql(category_sql, con=conn)
        cr_desc_table = pd.read_sql(cr_desc_sql, con=conn)
        cat_match = cat_table[cat_table['CATEGORYID'] == categoryid]
        cr_frame = cr_desc_table[cr_desc_table['CHANGEREQUESTID'] == cr_desc]
        if cat_match.empty:
            cat_match_result = 'Not Exist'
        else:
            cat_match_result = 'Exist'
        return cat_match_result, cr_frame

    def check_login(self, username):
        dsn_tns = cx_Oracle.makedsn(self.key.def_cred.makedsn1, self.key.def_cred.makedsn2, self.key.def_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        # pool.close(force=True)
        conn = pool.acquire(user=self.key.def_cred.user, password=self.key.def_cred.password)

        sql = '''select su.sysuserid, su.logonname from sysuser su
                join sysuserjobtype sj on su.sysuserid = sj.sysuserid
                where jobtypeid in ('GlobalMasterData','SysAdmin','NonProd_GlobalMD','LocalMasterData') '''
        user_data = pd.read_sql(sql, con=conn)
        conn.close()
        tnum = user_data[user_data['SYSUSERID'].str.contains(username, case=False, na=False)]
        sname = user_data[user_data['LOGONNAME'].str.contains(username, case=False, na=False)]
        if not tnum.empty:
            tn = tnum['SYSUSERID'].values[0]
            return tn
        elif not sname.empty:
            sn = sname['LOGONNAME'].values[0]
            return sn
        else:
            return ("Invalid")
