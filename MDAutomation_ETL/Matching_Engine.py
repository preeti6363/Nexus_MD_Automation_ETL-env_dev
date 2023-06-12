from re import S, match
import pandas as pd
import os
import cx_Oracle
from pandas.core.frame import DataFrame
import sqlalchemy as sa
import numpy as np
import sys
from sqlalchemy import exc
from sqlalchemy import create_engine
import logging
from sqlalchemy.dialects.oracle import \
            BFILE, BLOB, CHAR, CLOB, DATE, \
            DOUBLE_PRECISION, FLOAT, INTERVAL, LONG, NCLOB, NCHAR, \
            NUMBER, NVARCHAR, NVARCHAR2, RAW, TIMESTAMP, VARCHAR, \
            VARCHAR2
from datetime import datetime
import utils
import pyodbc

class Matching_Engine:
    #Initializer
    def __init__(self, help, test, site_info, key, tmt, ev):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.tmt = tmt
        self.ev = ev
        # Convert tm_frame column names to readable format
        self.rename_dict = {
            'JoinKey': 'Part GCAS',
            'PART_TYPE': 'Part Type',
            'PART_DESC': 'Part Description',
            'GeneratedTMID': 'Incoming Method ID',
            'SuggestedParameter': 'Incoming Reportable Parameter',
            'WORKITEMID': 'Existing Method ID',
            'PARAMID':'Existing Reportable Parameter',
            'tm_gcas':'Method GCAS',
            }
        # preferable order for display
        self.approve_order = [
            'Part GCAS',
            'Part Type',
            'Part Description',
            'source_label_s_field',
            'Incoming Method ID',
            'Incoming Reportable Parameter',
            'Approve Match',
            'Existing Method ID',
            'Existing Reportable Parameter',
            'Method GCAS'
            ]

        self.save_order = [
            'Incoming Method ID',
            'Incoming Reportable Parameter',
            'Existing Method ID',
            'Existing Reportable Parameter'
            ]

        # name to save match pickle as
        self.match_store_name = 'method_match_store'

    def tm_match_main(self, tm_frame,product_api_call_list, strength_threshold=90, suggest_count=20):
        # DESCRIPTION: facilitates preliminary matching for test methods id's
        # INPUTS:   
        #     tm_frame - test method intermediate dataframe without models or TEKO applied
        #     strength_treshold OPTIONAL - number between 0 and 100, strength required recommend a match
        #     suggest_count OPTIONAL - the maximum number of matches suggested above the threshold
        #          the lower this number is the faster the program will run
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    12/23        Created   None
        #---------------------------------------------------------------------------
        # Drop fields not needed for matching and drop duplicates
        tm_frame_trim = self.prepare_df_for_matching(tm_frame, ['tm_gcas','GeneratedTMID','SuggestedParameter','isVendorMethod','isInternalMethod','MicroMethod','JoinKey','frame','PART_TYPE','PART_DESC','MASTER_GCAS','MASTER_VERSION'])
        tm_frame_trim = tm_frame_trim.fillna('')
        
        # split into methods for different matching paths
        tm_frame_gen = tm_frame_trim[tm_frame_trim['frame'] != 'enov']
        tm_frame_pg = tm_frame_trim[tm_frame_trim['frame'] == 'enov']

        # perform matching accross different paths
        if tm_frame_pg.empty:
            gen_merged_df = self.match_gen_methods(tm_frame_gen, strength_threshold, suggest_count)
            tm_match_keys_df = gen_merged_df.copy()
        elif tm_frame_gen.empty:
            pg_merged_df = self.match_pg_methods(tm_frame_pg)
            tm_match_keys_df = pg_merged_df.copy()
        else:
            gen_merged_df = self.match_gen_methods(tm_frame_gen, strength_threshold, suggest_count)
            pg_merged_df = self.match_pg_methods(tm_frame_pg)
            tm_match_keys_df = pd.concat([gen_merged_df, pg_merged_df], ignore_index = True)

        # Merge matches with tm_frame to include all methods, not just the ones that match.  
        # This will allow a user to provide a match for one the tool did not pick up, workitemid will be null on some rows
        allmethods = pd.merge(tm_match_keys_df[['JoinKey','GeneratedTMID','SuggestedParameter','WORKITEMID']],tm_frame_trim,on = ['GeneratedTMID','SuggestedParameter','JoinKey'],how = 'right')
        allmethods = allmethods.fillna('')

        ###################################################################
        # merge Saved Approvals in, Read from Database to pull approvals
        ###################################################################
        wi_id_str = self.help.generate_unique_sql_string(allmethods.GeneratedTMID, sep=',', are_strings=True)  
        pg_tmname = self.help.generate_unique_sql_string(allmethods.tm_gcas, sep=',', are_strings=True)      
        applysql = "incoming_method_id in (" + wi_id_str + ") OR tm_gcas in (" + pg_tmname + ") "

        sql = '''select distinct incoming_method_id as "incoming_method_id", incoming_reportable_parameter as "incoming_reportable_parameter", existing_method_id as "existing_method_id", existing_reportable_parameter as "existing_reportable_parameter", tm_gcas as "tm_gcas" 
        from a_trn_method_approved where {}
        '''.format(applysql)

        # dsn_tns = cx_Oracle.makedsn(self.key.source_cred.makedsn1, self.key.source_cred.makedsn2, self.key.source_cred.makedsn3)
        # conn = cx_Oracle.connect(user=self.key.source_cred.user, password=self.key.source_cred.password, dsn=dsn_tns)
        conn = pyodbc.connect(r'DRIVER={ODBC Driver 13 for SQL Server};Server=azw-nxautomwin;Database=azw-nxautowin;Trusted_Connection=yes;')
        df = pd.read_sql(sql, con = conn)
        conn.close()

        df = df.fillna('')
        df['Approve Match'] = df['Approve Match'] = 'Y' 
            
        #split before merge, to merge on TM_GCAS or Incoming Method ID
        split_pg = allmethods[allmethods['tm_gcas'] != '']
        split_gen = allmethods[allmethods['tm_gcas'] == '']
        allmethods['incoming_reportable_parameter'] = ''
        allmethods['incoming_method_id'] = ''
        allmethods['existing_method_id'] = ''
        allmethods['existing_reportable_parameter'] = ''
        split_pg['tempkey'] = split_pg['tm_gcas'] + split_pg['SuggestedParameter'] +split_pg['WORKITEMID']
        split_gen['tempkey'] = split_gen['GeneratedTMID'] + split_gen['SuggestedParameter'] +split_gen['WORKITEMID']

        #merge PG Methods
        pg_approved = df.merge(split_pg[['tm_gcas','GeneratedTMID','SuggestedParameter','JoinKey','isVendorMethod','isInternalMethod','MicroMethod','frame','PART_TYPE','PART_DESC','MASTER_GCAS','MASTER_VERSION']],
        left_on = ['tm_gcas','incoming_reportable_parameter'],right_on = ['tm_gcas','SuggestedParameter'],how = 'inner')
        pg_approved = pg_approved.fillna('')
        pg_approved['tempkey'] = pg_approved['tm_gcas'] + pg_approved['SuggestedParameter'] +pg_approved['existing_method_id']

        #merge generic methods
        #split_gen = split_gen.drop(['tm_gcas'], axis=1)
        gen_approved = df.merge(split_gen[['GeneratedTMID','SuggestedParameter','JoinKey','isVendorMethod','isInternalMethod','MicroMethod','frame','PART_TYPE','PART_DESC','MASTER_GCAS','MASTER_VERSION']],
        left_on = ['incoming_method_id','incoming_reportable_parameter'],right_on = ['GeneratedTMID','SuggestedParameter'],how = 'inner')
        gen_approved = gen_approved.fillna('')
        gen_approved['tempkey'] = gen_approved['GeneratedTMID'] + gen_approved['SuggestedParameter'] +gen_approved['existing_method_id']
        
        all_approved = pd.concat([gen_approved,pg_approved], ignore_index = True)

        all_approved['WORKITEMID'] = all_approved['existing_method_id']
        all_approved = all_approved.drop_duplicates(['JoinKey','GeneratedTMID','SuggestedParameter','WORKITEMID','existing_reportable_parameter'])
        remove_list = all_approved['tempkey']

        final_all = pd.concat([split_pg,split_gen], ignore_index = True)
        final_all['Approve Match'] = ''

        final_all = final_all[~final_all['tempkey'].isin(remove_list)]

        final_match = pd.concat([all_approved,final_all], ignore_index = True)
        final_match = final_match.sort_values(by=['Approve Match'])

        #drop duplicates
        final_match = final_match.drop_duplicates(['JoinKey','GeneratedTMID','SuggestedParameter','WORKITEMID','existing_reportable_parameter'])
        final_match = final_match.drop(['tempkey'], axis=1)
        final_match = final_match.fillna('')
        #add "Existing Reportable Parameters" for users to choose/modify if an approved param has not already been added
        req_param = final_match[((final_match['WORKITEMID'] != '') & (final_match['existing_reportable_parameter'] == ''))]
        noreq_param = final_match[((final_match['existing_reportable_parameter'] != '') & (final_match['WORKITEMID'] != ''))|(final_match['WORKITEMID'] == '')]

        workitemdistinct = req_param[['WORKITEMID']]
        workitemdistinct = workitemdistinct.drop_duplicates()

        if workitemdistinct.empty:
            reqparam_df = req_param.fillna('')
        else:
            gcaslist = workitemdistinct['WORKITEMID'].values.tolist()
            gcaslist = list(set(gcaslist))
            SqlToAppend = ' '
            strgroup = ' '
            groupctr = 1
            for group in self.chunker(gcaslist, 900):  #Change the 20 to 50, 512/8 = 64 , 518 is the character limit of regex, 8 is the gcas length      
                strgroup = "','".join(group)
                if groupctr == 1:
                    SqlToAppend = "w.workitemid IN ('" + strgroup + "')" 
                else:
                    SqlToAppend = SqlToAppend + " OR w.workitemid IN ('"+ strgroup + "')" 
                groupctr += 1
            SqlToAppend = SqlToAppend

            sql = self.format_matching_query('''
            w.workitemid,
            pi.paramid''',
            SqlToAppend )

            # Query DB
            sql_df = self.ev.custom_sql_query_md_release(sql)
            # Join that information with the matching keys.
            reqparam_df = pd.merge(req_param, sql_df, how = 'left', on = 'WORKITEMID')
            reqparam_df = reqparam_df.fillna('')
            reqparam_df = reqparam_df[reqparam_df['PARAMID'] != '']

        # Only take the parameter matches that were best
        reqparam_df = self.help.match_best_keys(reqparam_df, 'SuggestedParameter', 'PARAMID', ['GeneratedTMID','WORKITEMID','SuggestedParameter'])
        noreq_param['PARAMID'] = noreq_param['existing_reportable_parameter']


        # Concat existing matches with new params
        tm_match_keys_df = pd.concat([reqparam_df,noreq_param], ignore_index = True)
        print('tm_match_keys_df check' , tm_match_keys_df)

        # Remove columns, Rename Columns, and sort for final output to user
        tm_match_keys_df = self.prepare_df_for_approval(tm_match_keys_df,product_api_call_list)

        return tm_match_keys_df

    def matching_engine_main(self, tm_frame, new_arr):
        '''
        Performs all the actions needed to facilitate method matching
        This is called by main and is the parent function for this entire file
        '''
        #Make All Matches and output excel/UI to user
        tm_match_keys = self.tm_match_main(tm_frame)

        # MASTER MATCHES
        #Stages Master Match Frame for output to user in UI - No Backend Output/Input
        master_match = self.master_match_stage(tm_match_keys)

        #Combines choices from MASTER matches to the rest of the frame from UI - No Backend Output/Input
        tm_match_keys = self.master_match_exec(master_match,tm_match_keys) 
        
        # Only for backend Process to determine if new output sheet is needed and reading input sheet
        matches = self.process_match_approvals(tm_match_keys)

        # Present Error if new test method,parameter provided does not exist in db or Save matches to the database (UI save approvals)
        # Makes match frame
        matches, match_all = self.populate_matches(matches)

        # Attaches new_arr, adds source_label to tm_frame, tags matches
        matches, tm_frame = self.attach_new_arr(matches, tm_frame, new_arr, match_all)
        print(str(len(matches)), 'MATCHES:\n')
        return matches.fillna(''), tm_frame

    def format_matching_query(self, select_fields, custom_where=''):
        '''Creates a sql query in the form of the string to be used for matching'''
        # add an and if necessary
        if custom_where != '' and custom_where[0:3].lower() != 'and':
            custom_where = 'AND ' + custom_where

        sql = '''SELECT DISTINCT {0}
            FROM workitem w 
            JOIN (SELECT workitemid, MAX (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid  
            JOIN workitemitem wi ON w.workitemid = wi.workitemid AND wi.workitemversionid = w.workitemversionid and wi.keyid2 = 'C' 
            LEFT JOIN paramlistitem pi ON wi.keyid1 = pi.paramlistid AND wi.keyid3 = variantid and pi.reportflag = 'Y' 
            JOIN (SELECT paramlistid, variantid, MAX (paramlistversionid) maxvers 
            FROM paramlist GROUP BY paramlistid, variantid) maxvers ON maxvers.paramlistid = pi.paramlistid AND maxvers.variantid = pi.variantid 
            AND maxvers.maxvers = pi.paramlistversionid
            WHERE 
            -- is active and not expired
            w.versionstatus not in ('E','A') AND w.activeflag = 'Y' AND UPPER(pi.variantid) LIKE '%REPORTABLE%'
            {1}

            UNION

            SELECT DISTINCT {0}
            FROM workitem w 
            JOIN (SELECT workitemid, MAX (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
            JOIN workitemitem wi ON  w.workitemid = wi.workitemid AND wi.workitemversionid = w.workitemversionid and wi.keyid2 not in ('C') and wi.keyid3 like '%Reportable%' 
            LEFT JOIN paramlistitem pi ON wi.keyid1 = pi.paramlistid AND wi.keyid3 = pi.variantid and wi.keyid2 = pi.paramlistversionid
            WHERE 
            -- is active and not expired
            w.versionstatus not in ('E','A') AND w.activeflag = 'Y' and pi.reportflag = 'Y' AND UPPER(pi.variantid) LIKE '%REPORTABLE%'
            -- custom where clause 
             {1} '''.format(select_fields, custom_where)
        return sql

    def prepare_df_for_matching(self, df, display_fields_list, reportable_field = None):
        '''
        Creates a unique dataframe using only the fields required for matching
        Adds Fields from New_arr that are required
        '''
     
        df.loc[df['frame'] != 'enov','tm_gcas'] = ''

        # only show fields desired
        df = df[display_fields_list]
        df = df.drop_duplicates()
        return df


    def field_match_merge(self, source_df, dest_df):
        '''
        Used in PG test method matching.
        Merges the source data 'tm_gcas' field with the first 8 characters of the 'WORKITEMID'
        field from the destination.
        '''
        dest_df.loc[:, 'tm_gcas'] = dest_df['WORKITEMID'].str.slice(0,8)

        source_df['tm_gcas'] = source_df['tm_gcas'].astype(str)
        dest_df['tm_gcas'] = dest_df['tm_gcas'].astype(str)

        merged_df = pd.merge(source_df, dest_df, on = ['tm_gcas'], how = 'inner')

        return merged_df.fillna('')

    def match_pg_methods(self, tm_frame):
        # DESCRIPTION: matches methods to items in the destination database where the 
        # OUTPUTS:   
        #     comp_wi_id_series - series of all workitemids
        # NOTES: this will pull all methods that aren't PG, this includes stability, packaging etc.
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    12/22        Created   None
        #---------------------------------------------------------------------------
        # generate sql-friendly string of tm_names seperated by pipes
        # remove duplicates

        gcaslist = tm_frame[tm_frame['tm_gcas'] != '']
        gcaslist = tm_frame['tm_gcas'].values.tolist()
        gcaslist = list(set(gcaslist))
        SqlToAppend = ' '
        strgroup = ' '
        groupctr = 1
        for group in self.chunker(gcaslist, 40):  #Change the 20 to 50, 512/8 = 64 , 518 is the character limit of regex, 8 is the gcas length      
            strgroup = "|".join(group)
            if groupctr == 1:
                SqlToAppend = ' AND ( (REGEXP_LIKE (w.workitemid, ' + '\''  +  strgroup + '\'' + '))' 
            else:
                SqlToAppend = SqlToAppend + ' OR (REGEXP_LIKE (w.workitemid, ' + '\'' + strgroup + '\'' + '))' 
            groupctr += 1
        SqlToAppend = SqlToAppend + ' )'

        sql = '''SELECT DISTINCT w.workitemid
            FROM workitem w 
            JOIN (SELECT workitemid, MAX (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid  
            JOIN workitemitem wi ON w.workitemid = wi.workitemid AND wi.workitemversionid = w.workitemversionid and wi.keyid2 = 'C' 
            LEFT JOIN paramlistitem pi ON wi.keyid1 = pi.paramlistid AND wi.keyid3 = variantid and pi.reportflag = 'Y' 
            JOIN (SELECT paramlistid, variantid, MAX (paramlistversionid) maxvers 
            FROM paramlist GROUP BY paramlistid, variantid) maxvers ON maxvers.paramlistid = pi.paramlistid AND maxvers.variantid = pi.variantid 
            AND maxvers.maxvers = pi.paramlistversionid
            WHERE 
            -- is active and not expired
            w.versionstatus not in ('E','A')
            -- no model methods or methods with TO, Track Only or GAIM
            AND w.workitemid NOT LIKE '% TO' AND w.workitemid NOT LIKE '%Track Only%' AND w.workitemid NOT LIKE '%GAIM%' AND w.activeflag = 'Y'  and wi.keyid3 like '%Reportable%'
            -- custom where clause
            {0}

            UNION

            SELECT DISTINCT w.workitemid 
            FROM workitem w 
            JOIN (SELECT workitemid, MAX (workitemversionid) maxvers FROM workitem GROUP BY workitemid) maxvers ON maxvers.maxvers = w.workitemversionid AND maxvers.workitemid = w.workitemid
            JOIN workitemitem wi ON  w.workitemid = wi.workitemid AND wi.workitemversionid = w.workitemversionid and wi.keyid2 not in ('C') and wi.keyid3 like '%Reportable%' 
            LEFT JOIN paramlistitem pi ON wi.keyid1 = pi.paramlistid AND wi.keyid3 = pi.variantid and wi.keyid2 = pi.paramlistversionid
            WHERE 
            -- is active and not expired
            w.versionstatus not in ('E','A') AND w.activeflag = 'Y' and pi.reportflag = 'Y' 
            -- no model methods or methods with TO, Track Only or GAIM
            AND w.workitemid NOT LIKE '% TO' AND w.workitemid NOT LIKE '%Track Only%' AND w.workitemid NOT LIKE '%GAIM%'
            -- custom where clause 
             {0} '''.format(SqlToAppend)

        pg_dest_df = self.ev.custom_sql_query_md_release(sql)
        pg_merged_df = self.field_match_merge(source_df=tm_frame, dest_df=pg_dest_df)

        return pg_merged_df
            
    def pull_gen_id_series(self):
        # DESCRIPTION: pulls all methods except those that are PG methods
        # OUTPUTS:   
        #     comp_wi_id_series - series of all workitemids
        # NOTES: this will pull all methods that aren't PG, this includes stability, packaging etc.
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    12/22        Created   None
        #---------------------------------------------------------------------------
        
        sql = '''
        SELECT DISTINCT w.workitemid 
            FROM workitem w 
            WHERE 
            -- is active and not expired
            w.versionstatus not in ('E','A') AND w.activeflag = 'Y' and (u_proceduresource not in ('Enovia') or  u_proceduresource is null)
            -- REMOVE INSTRUMENT METHODS ETC
            AND w.workitemid NOT LIKE 'MODM%' AND w.workitemid NOT LIKE '% TO' AND w.workitemid NOT LIKE '%Track Only%' 
            AND w.workitemid NOT LIKE '%GAIM%' AND w.workitemid NOT LIKE 'IV_%' AND w.workitemid NOT LIKE 'IM_%' AND w.workitemid NOT LIKE 'RQC%'
            AND w.workitemid NOT LIKE 'IC_%' AND w.workitemid NOT LIKE 'ICM_%' AND w.workitemid NOT LIKE 'EXP-%'
        '''
        gen_wi_id_series = self.ev.custom_sql_query_md_release(sql)

        return gen_wi_id_series

    def match_gen_methods(self, tm_frame, strength_threshold, suggest_count):
        # DESCRIPTION: Performs generic matching accross all methods that aren't PG methods
        # OUTPUTS:   
        #     gen_merged_df - dataframe of source methods and parameters that matched with destination methods
        #                     many to many management
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    12/23        Created   None
        #---------------------------------------------------------------------------
        # pull distinct generic ids
        comp_wi_id_series = self.pull_gen_id_series()
# Time this to see how long it takes
        gen_merged_df = self.help.fuzzy_merge(tm_frame,
        comp_wi_id_series,
        key1='GeneratedTMID', key2='WORKITEMID', threshold=strength_threshold, limit=suggest_count)

        return gen_merged_df

    def template_selection_bool(self, product_api_call_list):
        for i in product_api_call_list:
            if i["SourceLabel"] == 'Retain':
                return True
            else:
                return False
    def prepare_df_for_approval(self, df,product_api_call_list):
        # performs the actions necessary to format the matching dataframe for approval
        # Remove unwanted fields and sorts the values
        #add source label
        if self.template_selection_bool(product_api_call_list) == True:
            df.loc[((df['isVendorMethod'] == True) & (df['isInternalMethod'] == True) & (df['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro,Vendor Data,Retain'
            df.loc[((df['isVendorMethod'] == True) & (df['isInternalMethod'] == True) & (df['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical,Vendor Data,Retain'
            df.loc[((df['isVendorMethod'] == False)& (df['isInternalMethod'] == True) & (df['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical,Retain'
            df.loc[((df['isVendorMethod'] == False)& (df['isInternalMethod'] == True) & (df['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro,Retain'
            df.loc[((df['isVendorMethod'] == True) & (df['isInternalMethod'] == False)), 'source_label_s_field'] = 'Vendor Data,Retain'
        else:
            df.loc[((df['isVendorMethod'] == True) & (df['isInternalMethod'] == True) & (df['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro,Vendor Data'
            df.loc[((df['isVendorMethod'] == True) & (df['isInternalMethod'] == True) & (df['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical,Vendor Data'
            df.loc[((df['isVendorMethod'] == False) & (df['isInternalMethod'] == True) & (df['MicroMethod'] == False)), 'source_label_s_field'] = 'Analytical'
            df.loc[((df['isVendorMethod'] == False) & (df['isInternalMethod'] == True) & (df['MicroMethod'] == True)), 'source_label_s_field'] = 'Micro'
            df.loc[((df['isVendorMethod'] == True) & (df['isInternalMethod'] == False)), 'source_label_s_field'] = 'Vendor Data'

        # Rename Fields
        df = df.rename(columns = self.rename_dict)
        print('fields to add data' ,df)
        try:
            df = df.drop(['isVendorMethod','isInternalMethod','MicroMethod','existing_method_id','incoming_method_id','incoming_reportable_parameter','existing_reportable_parameter','frame'], axis = 1)
        except:
            print('Fields to drop not found')

        # Reorder Columns
        print('after drop fields to add data', df)
        df = self.reorder_columns(df, self.approve_order)
        # Sort Values
        df = df.sort_values(by = ['Incoming Method ID','Approve Match','Existing Method ID'])
        return df

    def reorder_columns (self, df, approve_order):
        '''
        Sets columns in df to the column order definted in list (column_order)
        those columns not in the list are included at the end
        '''
        assert type(approve_order) is list
        # Ensure you keep columns not in the order list
        approve_order = approve_order + list(set(df.columns)-set(approve_order))
        # reorder columns
        df = df.reindex(approve_order, axis = 1)
        return df

    def attach_new_arr(self, matches, tm_frame, new_arr, match_all):
        '''
        Joins test method and new_arr data for use when creating specs/sampling plans from
        matched data later in the program
        Trims Test Method ID
        '''
        #matches = matches.astype(str).fillna('')
        #match all does not have workitemversionid, or other nexus fields
        match_all = match_all.drop(['WORKITEMID','PARAMID'],axis=1).fillna('')

        tm_frame['JoinKey'] = tm_frame['JoinKey'].astype(str)
        match_all['JoinKey'] = match_all['JoinKey'].astype(str)
        matches['JoinKey'] = matches['JoinKey'].astype(str)
        new_arr['S_GCAS'] = new_arr['S_GCAS'].astype(str)



        match_all = match_all.fillna('')
        
        match_all = match_all.drop_duplicates(subset=['JoinKey','GeneratedTMID','SuggestedParameter'],
                                            keep = 'first',inplace=False)
        # Rename columns required for further transformation
        match_all = match_all.rename(columns = {'Source Label(s)':'source_label_s_field'})
        matches = matches.rename(columns = {'Source Label(s)':'source_label_s_field'})

        # Modify TM_Frame to tag matches
        tm_frame = pd.merge(match_all[['GeneratedTMID','SuggestedParameter','JoinKey','source_label_s_field']], 
                            tm_frame,
                     how = 'right', on = ['JoinKey','GeneratedTMID','SuggestedParameter']) 

        tm_frame = tm_frame.fillna('')
        tm_frame = pd.merge(matches[['GeneratedTMID','SuggestedParameter','JoinKey','Approve Match']], 
                            tm_frame,
                     how = 'right', on = ['JoinKey','GeneratedTMID','SuggestedParameter']) 
        tm_frame = tm_frame.fillna('')

        tm_frame['match_bool'] = ''
        tm_frame.loc[tm_frame['Approve Match'] == 'Y', 'match_bool'] = 'T'
        tm_frame = tm_frame.drop(['Approve Match'], axis = 1)
        tm_frame = tm_frame.drop_duplicates()
        tm_frame = tm_frame.drop(['tm_gcas'],axis=1)

        # modify matches to only show approved, merge with TM_FRAME and New_arr
        #matches = matches[matches['Approve Match'] == 'Y']
        matches.loc[matches['Approve Match'] == 'Y', 'match_bool'] = 'T'
        matches = matches.drop(['Approve Match'], axis = 1)
        matches = pd.merge(matches, tm_frame[['GeneratedTMID', 'SuggestedParameter', 'JoinIndex', 'JoinKey','TestMethodID']], how = 'inner', on = ['GeneratedTMID', 'SuggestedParameter','JoinKey']) 
        matches = matches.fillna('')
        # matches['JoinIndex'] = matches['JoinIndex'].astype(str)
        # new_arr['index1'] = new_arr['index1'].astype(str)
        
        matches = pd.merge(matches, new_arr, how = 'inner', left_on = ['JoinIndex', 'JoinKey'], right_on = ['index1', 'S_GCAS'])
        matches = matches.fillna('')
        matches = matches.drop(['tm_gcas'],axis=1)
        matches = matches.drop_duplicates().fillna('')

        # modify isVendorMethod column to reflect values in source_label_s_field
        tm_frame.loc[((tm_frame['source_label_s_field'].str.lower().str.contains('vendor data', regex = True))), 'isVendorMethod'] = True
        matches.loc[((matches['source_label_s_field'].str.lower().str.contains('vendor data', regex = True))), 'isVendorMethod'] = True
        tm_frame.loc[(~(tm_frame['source_label_s_field'].str.lower().str.contains('vendor data', regex = True))), 'isVendorMethod'] = False
        matches.loc[(~(matches['source_label_s_field'].str.lower().str.contains('vendor data', regex = True))), 'isVendorMethod'] = False

        return matches.fillna(''), tm_frame.fillna('')

    def populate_matches(self, match_keys):
        '''Takes matches approved by the tool and searches the destination database for their relevant information.
        Then it joins these fields with the match data. Checks that test methods exist.
        '''
        # Create Querys
        
        #match_keys['Part GCAS'] = match_keys['Part GCAS']
        match_keys['temp_key'] = match_keys['Part GCAS'].astype(str) + match_keys['Incoming Method ID'] + match_keys['Incoming Reportable Parameter']
        match_df = match_keys.copy()
        match_keys = match_keys[match_keys['Approve Match'] == 'Y']
        self.help.excel(match_df, 'match_df_check1.0')
        match_df = match_df[~match_df['temp_key'].isin(match_keys['temp_key'])]
        self.help.excel(match_df, 'match_df_check2.0')
        self.help.excel(match_keys, 'match_keys_check1.0')
        if match_keys.empty:

            match_df = self.return_df_format(match_df)
            match_app = self.return_df_format(match_keys)
            return match_app, match_df
        else:
            match_keys['T_PRIMARYKEY'] = match_keys['Existing Method ID'] + "','" + match_keys['Existing Reportable Parameter']
    #Change to pull Workitem,ParamID
    #Verify that the test method,param provided actually exists        
            wi_id_str = self.help.generate_unique_sql_string(match_keys.T_PRIMARYKEY, sep='),(', are_strings=True)
            sql = self.format_matching_query('''
            w.u_procedurenumber,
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
            pi.transformrule''',
            "(w.workitemid,pi.paramid) IN ((" + wi_id_str + ")) ")
            # Query DB
            sql_df = self.ev.custom_sql_query_md_release(sql)

            match_app = pd.merge(match_keys, sql_df, how = 'left', left_on = ['Existing Method ID','Existing Reportable Parameter'], right_on = ['WORKITEMID','PARAMID'])        
            match_app = match_app.drop_duplicates().fillna('')
            match_issue = match_app[(match_app['WORKITEMVERSIONID'] == '')]

            if match_issue.empty:
                # Saves the decisions made as part of this load to the match_store for future reference
                #remove part columns, drop duplicates, rename columns to table
                print('Prepare Matches to DB')
         
                df = match_app.drop(['Part GCAS','Part Description','Part Type','Approve Match','T_PRIMARYKEY'], axis = 1)
                df = df.drop_duplicates()
                df.rename(columns={'Incoming Method ID':'incoming_method_id', 'Incoming Reportable Parameter':'incoming_reportable_parameter', 'Existing Method ID':'existing_method_id','Method GCAS':'tm_gcas','Existing Reportable Parameter':'existing_reportable_parameter'},inplace=True)

            # Change to MSSQL DB
                #save to db
                # os.chdir(self.key.ch_dir)
                # os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'          
                # #handler = self.logging.FileHandler(self.key.log_path+"approve_table.log")
                # #self.logger.addHandler(handler)
                
                # dsn_tns = cx_Oracle.makedsn(self.key.source_cred.makedsn1, self.key.source_cred.makedsn2, self.key.source_cred.makedsn3)
                # pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
                # conn = pool.acquire(user = self.key.source_cred.user, password = self.key.source_cred.password)
                # oracle_db = sa.create_engine(self.key.source_cred.get_engine())
                # connection = oracle_db.connect()
    
            #ADD Only save matches that are not already saved  
                # df_match = df.copy().fillna('')
                # df_match = df_match.astype(str)
                # df_match.loc[df_match['tm_gcas'] == '', 'T_PRIMARYKEY1'] = df_match['incoming_method_id'] + "','" + df_match['incoming_reportable_parameter'] + "','" + df_match['existing_method_id'] + "','" + df_match['existing_reportable_parameter']
                # df_match.loc[df_match['tm_gcas'] != '', 'T_PRIMARYKEY2'] = df_match['tm_gcas'] + "','" + df_match['incoming_reportable_parameter'] + "','" + df_match['existing_method_id'] + "','" + df_match['existing_reportable_parameter']
                # print(df_match, 'df_match')
                # wa_id_str1 = self.help.generate_unique_sql_string(df_match.T_PRIMARYKEY1, sep='),(', are_strings=True)
                # wa_id_str2 = self.help.generate_unique_sql_string(df_match.T_PRIMARYKEY2, sep='),(', are_strings=True)
                
                # sql = '''select incoming_method_id,
                #              incoming_reportable_parameter, 
                #              existing_method_id, 
                #              existing_reportable_parameter, 
                #              tm_gcas
                #             from trn_method_approved 
                #             --where (incoming_method_id, incoming_reportable_parameter, existing_method_id, 
                #             --existing_reportable_parameter) IN (({0})) 
                #             --or (tm_gcas, incoming_reportable_parameter, existing_method_id, 
                #             --existing_reportable_parameter) IN (({1})) '''.format(wa_id_str1,wa_id_str2)

                # sql_df = pd.read_sql(sql, con = conn)
                
                # df_gen = df[df['tm_gcas'] == '']
                # df_gen = df_gen.merge(sql_df[['INCOMING_METHOD_ID','INCOMING_REPORTABLE_PARAMETER','EXISTING_METHOD_ID','EXISTING_REPORTABLE_PARAMETER']]
                #     ,left_on = ['incoming_method_id','incoming_reportable_parameter','existing_method_id','existing_reportable_parameter']
                #     ,right_on = ['INCOMING_METHOD_ID','INCOMING_REPORTABLE_PARAMETER','EXISTING_METHOD_ID','EXISTING_REPORTABLE_PARAMETER']
                #     ,how='left')

                
                # df_pg = df[df['tm_gcas'] != '']
                # df_pg = df_pg.merge(sql_df[['TM_GCAS','INCOMING_REPORTABLE_PARAMETER','EXISTING_METHOD_ID','EXISTING_REPORTABLE_PARAMETER']]
                #     ,left_on = ['tm_gcas','incoming_reportable_parameter','existing_method_id','existing_reportable_parameter']
                #     ,right_on = ['TM_GCAS','INCOMING_REPORTABLE_PARAMETER','EXISTING_METHOD_ID','EXISTING_REPORTABLE_PARAMETER']
                #     ,how='left')

                if len(df) > 0:
                    print('Saving Matches to DB')
                    utils.store_data_append(df[['incoming_method_id','incoming_reportable_parameter', 'existing_method_id', 'existing_reportable_parameter', 'tm_gcas']], 'a_trn_method_approved', self.key)
                    # for i in range(len(df)):
                    #     try:
                    #         df.iloc[i:i+1].to_sql(name = 'trn_method_approved', con=connection, if_exists = 'append')
                    #     except:
                    #         e = sys.exc_info()[0]
                    #         print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'trn_method_approved'))
                    #         #df.iloc[i:i+1].to_csv(self.key.path + 'failed_approve_table' + str(i) + '.csv')
                    #         #self.logger.error("Duplicate Found", exc_info  = True)
                    match_df = self.return_df_format(match_df)
                    match_app = self.return_df_format(match_app)
                else:
                    print("All Matches already exist nothing to save")
                    #conn.close()
                    match_df = self.return_df_format(match_df)
                    match_app = self.return_df_format(match_app)
            else:
                print('! ERROR: The Test Method, Parameter combinations do not exist in MDPS !')

                self.help.excel(match_issue,'ERROR_Match_InvalidMethod')
                match_df = pd.DataFrame()
                return 'MatchingError'
            
            return match_app, match_df

    def process_match_approvals(self, new_matches):
        ''' Not for UI, only used for backend process to read from excel sheet
            Outputs messages to the user in the form of print statements to indicate what needs to change with the file
            Input process.
            Also facilitates the saving of the newly approved matches to the database/pickle.
        '''
        # Read New Match File
        try:
            #Check if there is a file and if that file has the same incoming method IDs
            input_matches = pd.read_excel(self.key.input_path + self.key.method_match_approval).fillna('')
            input_matches['Approve Match'] = input_matches['Approve Match'].str.upper()
        except:
            # Output New Match File
            new_matches.to_excel(self.key.path + self.match_store_name+datetime.now().strftime(" %m_%d %H_%M_%S")+ '.xlsx', encoding='utf-8')
            print('''No match approval found.\n
            Please add a completed match file to the 'Input' folder\n
            and/or update the 'method_match_approval' variable name in the 'MD_Load_Key.py' file\n
            Empty match file can be found in 'Output' folder: '''+ self.match_store_name)
            sys.exit()
 
        gen_match = new_matches[['Incoming Method ID']].reset_index(drop = True)
        gen_match['A'] = 'A'
        input_match = input_matches[['Incoming Method ID']].reset_index(drop = True)

        new_sheet = gen_match.merge(input_match, on = ['Incoming Method ID'], how = 'inner')
        new_sheet = new_sheet.fillna('')
        new_sheet = new_sheet[new_sheet['A'] != 'A']

        if new_sheet.empty:
            matches = input_matches.copy()
        else:
            # Output New Match File
            new_matches.to_excel(self.key.path + self.match_store_name+datetime.now().strftime(" %m_%d %H_%M_%S")+ '.xlsx', encoding='utf-8')
            print('''New Matching Decisions are Needed\n
            please review and update input excel file ''' + self.match_store_name)
            sys.exit()
        return matches

    def return_df_format(self, df):
        ''' Renames the fields to their Automation-Tool readable versions.
        Also removes Approve Match field'''
        # Rename Fields
        reverse_rename_dict = {v: k for k, v in self.rename_dict.items()}
        df = df.rename(columns = reverse_rename_dict)
        return df
    
    def return_df_format_UI(self, df):
        ''' Renames the fields to their Automation-Tool readable versions.
        Also removes Approve Match field'''
        # Rename Fields
        reverse_rename_dict = {v: k for k, v in self.rename_dict.items()}
        df = df.rename(columns = reverse_rename_dict)
        return df
        
    def chunker(self, seq, size):
        return (seq[pos:pos + size] for pos in range(0, len(seq), size))

    def master_match_stage(self,tm_match_keys):
    #Stages Master Match Frame for output to user in UI
    # Outputs frame without part information show all same columns on previous matching page 
        master_match = tm_match_keys[tm_match_keys['MASTER_GCAS'] != '']
        master_match = master_match.drop(['Part GCAS','Part Type','Part Description'], axis = 1)
        master_match = master_match.drop_duplicates(['Incoming Method ID','Incoming Reportable Parameter','MASTER_GCAS','MASTER_VERSION','Existing Method ID','Existing Reportable Parameter']).fillna('')
        return master_match

    def master_match_exec(self,master_match,tm_match_keys):
    #Combines choices from matches to the rest of the frame
        # Remove master existing data from tm_match_keys to prep for merge
        merge_frame = tm_match_keys[tm_match_keys['MASTER_GCAS'] != '']
        merge_frame = merge_frame.drop_duplicates().fillna('')
        merge_frame = merge_frame.rename(columns={'source_label_s_field':'temp_sourcelabel'})
        merge_frame = merge_frame.drop(['Existing Method ID','Existing Reportable Parameter','Approve Match','Method GCAS'],axis=1)
        merge_frame = merge_frame.drop_duplicates().fillna('')
        
        #  only approved matches are concatenated with to non-master tm_match_keys
        # master_match = master_match[master_match['Approve Match'] == 'Y']
        tm_match_keys = tm_match_keys[tm_match_keys['MASTER_GCAS'] == '']

        #master_match.rename(columns={'TestMethodID':'Incoming Method ID', 'SuggestedParameter':'Incoming Reportable Parameter' }, inplace = True)
        # merge master choices to a subset of method match frame to pull product gcas information,
        master_match = master_match.merge(merge_frame,on = ['Incoming Method ID','Incoming Reportable Parameter','MASTER_GCAS','MASTER_VERSION'], how = 'inner') 
        master_match = master_match.fillna('')
        master_match.loc[master_match['source_label_s_field'] == '', 'source_label_s_field'] =  master_match['temp_sourcelabel']
        master_match = master_match.fillna('')
        master_match = master_match.drop(['temp_sourcelabel'],axis=1)

        # append frames to make new tm_match_keys to be output on the main match choices
        tm_match_keys = pd.concat([tm_match_keys,master_match], ignore_index=True)
        tm_match_keys = tm_match_keys.drop_duplicates(['Part GCAS','Incoming Method ID','Incoming Reportable Parameter','MASTER_GCAS','MASTER_VERSION','Existing Method ID','Existing Reportable Parameter'])
        
        return tm_match_keys

