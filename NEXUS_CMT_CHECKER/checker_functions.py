#MAIN.PY
 #Developed by R. Siepel
 #Purpose:  Run basic SQL checks against change request and output objects that are bad
 #Development Date:  Sep 1, 2021

 #Updated 9/8 to branch based on type of check CMT or DQ and added checks against prod
 
import oracle_RMS as orc
import pandas as pd
pd.options.mode.chained_assignment = None  # default='warn'
import os
import jira
import glob
import json
from numbers import Number
from decimal import Decimal

from MDAutomation_ETL.MD_Load_Key import MD_Load_Key
# from MD_Load_Key import MD_Load_Key
key = MD_Load_Key()
import logging
import traceback
from openpyxl import load_workbook

#Oserv=orc.Services()

#utility to write out data for debugging purposes
def debug_write(df,sheet):
        book = load_workbook(key.path+'CMT_Checks_debug.xlsx')
        debug_writer = pd.ExcelWriter(key.path+'CMT_Checks_debug.xlsx', engine='openpyxl') 
        debug_writer.book = book
        debug_writer.sheets = dict((ws.title, ws) for ws in book.worksheets)
        df.to_excel(debug_writer, sheet_name=sheet)
        debug_writer.save()


def read_csv_file(file,dtype_str):
    df=pd.read_csv(file,sep=',',index_col=False,encoding='utf-8-sig',dtype=dtype_str)
    df.dropna(how="all", inplace=True)
    return df

def read_excel(xl_file):
    df=pd.read_excel(xl_file, dtype=str)
    return df

def write_excel_sheet(writer, sheet,df):
    df.to_excel(writer, sheet_name=sheet,index=False,encoding='utf-8-sig')

def is_float(value):
  try:
    float(value)
    return True
  except:
    return False

def write_results(writer,df,tabname,df_perm_columms,summary_df):
    #write out results 
    if df.empty:  #output only the checks columns (create row for summary)
        df=df_perm_columms
    else:  #Merge output with all check columns
        df=df_perm_columms.merge(df,how='cross')
        write_excel_sheet(writer, tabname, df)           
    # create summary table showing counts per check
    summary_df=create_summary(df,summary_df)
    return summary_df

def create_summary(df,summary_df):
    if list(df)==['Tab', 'Chk_type', 'Check', 'Actions_Needed']:  #handle checks with no matches
        summary_row=df
        summary_row['count']=0
    else:    
        summary_row=df.groupby(['Tab','Chk_type','Check','Actions_Needed']).size().reset_index(name='count')
        summary_row['count']=pd.to_numeric(summary_row['count'])
    summary_df=summary_df.append(summary_row)
    return summary_df

def find_rows_in_prod(mdps_df,prod_df):
    # get columns to merge on from columns returned in prod df
    merge_columns=common_elements(mdps_df, prod_df)
    # now we combine mdps and prod to get fnal results
    df = pd.merge(mdps_df, prod_df, how='inner', on =merge_columns)
    return df

# NEW code added 11/2 to trap for CR with no objects checked into CR
def count_objects_in_cr(change_request):
    env='mdps'
    code="""           
            select count(*) as countobj from lv_sensory_prod.changelog cl
            where cl.changerequestid='<Change Request ID>'
    """   
    countobj=send_query_to_env(code,env,change_request)
    return countobj

def send_query_to_env(code,env,change_request):
    if code.find("<Change Request ID>"):
        sql=code.replace("<Change Request ID>",change_request)
    else:
        sql=code
    conn = key.conn
    print('print the key',key.Token_id)
    # if env=='prod':
    #     conn = key.conn_prod()
    # else:
    #     conn = key.conn_mdps()
    df=run_query(conn,sql)
    return df

def query_to_df(conn, sql_in):
    try:
        df = pd.read_sql_query(sql = sql_in, con = conn )
        #print("Try")

    except Exception as e:
        print("Exception")
        print(traceback.format_exc())
        print(e)
        print(sql_in)
        logging.warning('oracle.query_to_df e='+str(e)+' sql='+sql_in)
        quit()

    return df

def run_query(conn,sql):
    df=query_to_df(conn,sql)
    return df

def filter_chks(df,dq_chk):
    if dq_chk is True:
        df = df[df['Chk_type']=='DQ']
    else:
        df = df[df['Chk_type'].isin(['CMT','DQ'])]  
    return df

def filepath(filename):
    maindir= os.getcwd()+'\\'
    filename=file=maindir+filename
    return filename

def common_elements(df1, df2):
    result = []
    list1=list(df1)
    list2=list(df2)
    for element in list1:
        if element in list2:
            result.append(element)
    
    return result


def pull_mdps_data(change_request):
    env='mdps'
    xl_file=key.cDrive + "mdps_sql.xlsx"
    df_code=read_excel(xl_file)
    code=df_code['code'].iloc[0]
    mdps_df=send_query_to_env(code,env,change_request)
    mdps_df = mdps_df.fillna('')
    mdps_df = mdps_df.astype(str)
    mdps_df = mdps_df.replace('(null)','')
    return mdps_df


def filter_df(df,colname,maskval,dtype):
    maskval=maskval.lower()
    mask=df[colname].astype(dtype).str.lower().str.contains((maskval))
    df=df[mask]
    return df

def df_merge(df1,df2,leftkey,rightkey,merge_type):
    merged_df=df1.merge(df2,left_on=leftkey, right_on=rightkey,how=merge_type, indicator=True)
    merged_df.rename(columns={'_merge': 'keep_flag'}, inplace=True)
    return merged_df 

def data_clean(df,column_name):
    copyname='copy_'+column_name
    df[copyname]=df[column_name]
    df[copyname]=df[copyname].str.lower()  #make string lowercase
    if df[copyname].count()>0:
        df[copyname].replace(to_replace=[r"\\t|\\n|\\r", "\t|\n|\r"], value=["",""], regex=True, inplace=True)  # remove embedeed CR, LF, indent
        df[copyname]=df[copyname].str.replace(' ', '')  #remove all whitespace
    return df

def prep_jira_for_matching(jira_df):
    version_jira=jira_df[['key','component','fix_version', 'status_name','copy_LINKSDCID','summary','copy_summary','versioned']]
    # get expired flag and version
    for i,row  in version_jira.iterrows():
        version_jira.at[i,'expired_flag']=''
        version_jira.at[i,'version']=''
        version_jira.at[i,'match_key']=''
        lower_val=row.copy_summary.lower() 
        # work expired
        expired=lower_val.split('-')

        if 'expired' in expired[len(expired)-1]: # account for variations on how expired is written
            val='E'
            if '-expired' in lower_val:
                #version_jira.at[i,'copy_summary'] = lower_val.replace('-expired','')
                lower_val = row.copy_summary.lower().replace('-expired','')              
            else:
                #version_jira.at[i,'copy_summary'] = lower_val.replace('expired','')
                lower_val = row.copy_summary.lower().replace('expired','')
        else: 
            val=''
        # if i>30 and i<40:
        #     print(i,"row",row.summary)
        #     print("copy_summary",row.copy_summary)
        #     print("expired flag", val)
        version_jira.at[i,'expired_flag']=val

        # version
        if row.versioned=='Y':
            v=lower_val.split('-v')[-1]  # find the dash and then extract after -
            clean_summary=lower_val.split('-v')[0]
            if v==lower_val:  # no version found
                val='M'
            else:  # version found 
                if is_float(v):
                    val=v.split('.')[0]         
                else:
                    val='M' 
        else: 
            val=''
            clean_summary=row.copy_summary
        version_jira.at[i,'version']=val

        # if i>30 and i<40:
        #     print("versioned",row.versioned)
        #     print("split for version",lower_val.split('-v')[-1])
        #     print("numeric check",is_float(lower_val.split('-v')[-1]))
        #     print("clean_summary",clean_summary)
        #     print("identified version",val)
        #     #print("version",lower_val.replace('-v' + v,'').split('.')[0])
        #     print("matchkey",row.copy_LINKSDCID + '|' + clean_summary + '|' + val)
        version_jira.at[i,'match_key'] = row.copy_LINKSDCID + '|' + clean_summary + '|' + val
    version_jira=version_jira[['key','component','summary','fix_version', 'status_name','versioned','expired_flag','version','match_key']]
    return version_jira

def jira_output_columns(df,flag):
    if flag==1:
        df=df[['key','component','summary','fix_version', 'status_name','expired_flag','version']]
    if flag==2:
        df=df[['key','component','summary','fix_version', 'status_name','expired_flag','version','match_status']]
    if flag==3:
        df=df[['CHANGELOGID','LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','INSTRUMENTDESC','match_status']]


    else:
        pass
    return df

def prep_cr_for_matching(cr_df):
    
    for i,row  in cr_df.iterrows():
        if row.versioned=='Y':
            cr_df.at[i,'match_key'] = row.copy_LINKSDCID + '|' + row.copy_LINKKEYID1 + '|' + row.copy_LINKKEYID2
        else: 
            cr_df.at[i,'match_key'] = row.copy_LINKSDCID + '|' + row.copy_LINKKEYID1 + '|' 
        # instruments have a second possible match so add addtional key
        if row.LINKSDCID=='Instrument':
            if row.copy_INSTRUMENTDESC!=None:
                cr_df.at[i,'match_key2'] = row.copy_LINKSDCID + '|' + str(row.copy_INSTRUMENTDESC) + '|' 
            else:
                cr_df.at[i,'match_key2'] =''
        else:
            cr_df.at[i,'match_key2'] =''

    version_cr=cr_df[['CHANGELOGID','LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','INSTRUMENTDESC','versioned','match_key','match_key2']]
    return version_cr
  
def pull_CR_data(env,change_request):
    mdps_df=pull_mdps_data(change_request)
    mapfile=key.cDrive + 'LV_JIRA_object_mapping.xlsx'
    map_df=read_excel(mapfile)
    #Merge the mapping to the jira and mdps dataframes
    mdps_df=df_merge(mdps_df,map_df,leftkey='LINKSDCID',rightkey='LINKSDCID',merge_type='left')
    match_mdps=filter_df(mdps_df,'keep_flag','both','str')
    return match_mdps


def pull_jira_data(env,change_request):
    global longdesc
    j = jira.JIRA()
    # get Fixversion from query to get CR Long Description
    code="select longdescription from lv_sensory_prod.changerequest where changerequestid =  '<Change Request ID>' "
    ldesc=send_query_to_env(code,env,change_request)
    maskval=ldesc.iloc[0]['LONGDESCRIPTION']
    longdesc=maskval

    project_name = 'E2E LIMS ELN'
    data=j.get_jira_issue_search_post_json(project_name,maskval)

    if data.get('errorMessages')==None:
        file = combine_csv_into_one(key.path+'temp',longdesc)
        cr_jira=read_csv_file(file,'str')
        cr_jira=cr_jira[['key','component_name','summary','assigneefix_version_name','status_name']]
        cr_jira.rename(columns={'component_name': 'component','assigneefix_version_name': 'fix_version'}, inplace=True)
        #create multiple rows for each component value in JIRA
        col_list='component'
     
        print("Jira object count",len(cr_jira.index))
        #debug_write(cr_jira,'cr_jira')
        #delete csv from temp file
        delete_all_csv(key.path+'temp',longdesc)
        # read in mappings to translate JIRA objects to LV Objects
        mapfile=key.cDrive + 'LV_JIRA_object_mapping.xlsx'
        map_df=read_excel(mapfile)
      
        #Merge the mapping to the jira and mdps dataframes - changed to outer to keep empty components
        cr_jira=df_merge(cr_jira,map_df,leftkey='component',rightkey='component',merge_type='outer')
        cr_jira = cr_jira[cr_jira.key.notnull()]
        #match_jira=filter_df(cr_jira,'keep_flag','both','str')
        match_jira=cr_jira[['key','component','LINKSDCID','summary','versioned','fix_version', 'status_name']]
        return match_jira
    else:
      
        errs=''.join(data.get('errorMessages'))
        msg="ERROR Encountered: "+ errs
        return msg

def save_json_to_file(data,filename):
    # Make a temporary directory if it does not exist.
    if not os.path.exists('temp'):
        os.makedirs('temp')
        with open('temp/' + filename + '.json', 'w') as outfile:
            json.dump(data, outfile, indent=4)


def prep_jira(env,change_request):
    cr_df=pull_CR_data(env,change_request)
    jira_df=pull_jira_data(env,change_request)
    #debug_write(jira_df,'jira_df')

    if isinstance(jira_df, str) ==True:  # skip if we returned an error message vs dataframe
        return(jira_df)
    else:
        jira_df = jira_df.astype(str)  
        # copy columns and clean copied columns
        looplist=['LINKSDCID','summary']
        for x in looplist:
            jira_df=data_clean(jira_df,x)
        looplist=['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','INSTRUMENTDESC']
        for x in looplist:
            cr_df=data_clean(cr_df,x)
        #prepare data for matching
        match_cr=prep_cr_for_matching(cr_df)
        match_jira=prep_jira_for_matching(jira_df)
        # remove cards in backlog status
        match_jira=match_jira[(match_jira['status_name']!="1 Backlog")]
         #compare CR to Jira Cards
        
        #debug_write(match_jira,'match_jira')
        #debug_write(match_cr,'match_cr')
        
        merge_df=df_merge(match_jira,match_cr,leftkey='match_key',rightkey='match_key',merge_type='outer')
        #debug_write(merge_df,'merge_df1')
        merge_df=merge_df[['key','component','summary','fix_version','status_name','versioned_x','expired_flag','version','match_key','match_key2',
                          'CHANGELOGID','LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','INSTRUMENTDESC','keep_flag']]
        merge_df.rename(columns={'versioned_x': 'versioned'}, inplace=True)
        merge_df.key.fillna(merge_df.CHANGELOGID, inplace=True)
        
        #debug_write(merge_df,'merge_df2')
        
        if len(merge_df.match_key2.value_counts()) > 0:
            merge_df2=df_merge(match_jira,match_cr,leftkey='match_key',rightkey='match_key2',merge_type='inner')
         
            merge_df2=merge_df2[['key','component','summary','fix_version','status_name','versioned_x','expired_flag','version','match_key_x','match_key2',
                           'CHANGELOGID','LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','INSTRUMENTDESC','keep_flag']]
            merge_df2.rename(columns={'versioned_x': 'versioned','match_key_x': 'match_key'}, inplace=True)
            #debug_write(merge_df2,'merge_df3')
        
        if merge_df2.empty==False:
            merge_df=handle_instrument(merge_df,merge_df2)
        #debug_write(merge_df,'pre jira actions')    
        merge_df=set_jira_actions(merge_df)
        #debug_write(merge_df,'post jira actions')    
        return merge_df

#CODE UPDATED 12/14/2021 by R SIEPEL to address bug on instruments.
def handle_instrument(merge_df,merge_df2):

    print("Handle instruments sub routine")
    # instruments originally matched on LINKKEYID1 but later moved in INSTRUMENT DESC.  We need to handle either option
    common = merge_df.merge(merge_df2,on=['key']).drop_duplicates().reset_index(drop=True)
    common=common[['key','component_x','summary_x','fix_version_x','status_name_x','versioned_x','expired_flag_x','version_x','match_key_x',
                           'CHANGELOGID_y','LINKSDCID_y','LINKKEYID1_y','LINKKEYID2_y','LINKKEYID3_y','INSTRUMENTDESC_y','keep_flag_y']]
    common.rename(columns={'component_x':'component',
                            'summary_x':'summary',
                            'fix_version_x':'fix_version',
                            'status_name_x':'status_name',
                            'versioned_x':'versioned',
                            'expired_flag_x':'expired_flag',
                            'version_x':'version',
                            'match_key_x':'match_key',
                            'CHANGELOGID_y':'CHANGELOGID',
                            'LINKSDCID_y':'LINKSDCID',
                            'LINKKEYID1_y':'LINKKEYID1',
                            'LINKKEYID2_y':'LINKKEYID2',
                            'LINKKEYID3_y':'LINKKEYID3',
                            'INSTRUMENTDESC_y':'INSTRUMENTDESC',
                            'keep_flag_y'  :'keep_flag'  
                            }, inplace=True)

    not_matched_df=merge_df[(~merge_df.key.isin(common.key))].drop_duplicates().reset_index(drop=True)
    not_matched_df=not_matched_df[(~not_matched_df.key.isin(common.CHANGELOGID))].drop_duplicates().reset_index(drop=True)

    merge_df=pd.concat([not_matched_df, merge_df2], ignore_index=True)
    return merge_df

def jira_comp_missing(df):
    # JIRA Cards in proper status
    miss_comp_df=df[(df['keep_flag'].isin(("left_only","both")))]
    miss_comp_df = miss_comp_df[miss_comp_df['component'].str.len() == 0]
    miss_comp_dd=jira_output_columns(miss_comp_df,1)
    return miss_comp_df

def jira_status(df):
    # JIRA Cards in proper status
    df=df[(df['keep_flag'].isin(("left_only","both")))]  
    df=df.dropna(subset = ['status_name'])
    status_df=df[(~df['status_name'].isin(("8 Approved","9 Packaged","10 Promoted")))]
    #status_df=df[(~df['status_name'].isin(("8 Approved","10 Promoted")))]
    status_df=jira_output_columns(status_df,1)
    return status_df

def get_linkkey1(df,linksdcid):
    # NEW added 11/1 to speed up performance by limiting production data pull
    df=df.loc[df['LINKSDCID'] == linksdcid]
    key1_df=df[['LINKKEYID1']].drop_duplicates()
    return key1_df

def find_key1_name(code,find_str):
    # NEW added 11/1 to speed up performance by limiting production data pull
    #code=code.upper()
    #find_str=find_str.upper()
    col_name=code.split(find_str)[0]
    col_name=col_name.split(',')[1].strip()
    return col_name

def chunker(seq, size):
     # NEW added 11/1 
    return (seq[pos:pos + size] for pos in range(0, len(seq), size))

def prod_data(change_request):
    #get mdps data
    mdps_df=pull_mdps_data(change_request)
    #keep only the LINKSDCID values
    object_df=mdps_df[['LINKSDCID']].drop_duplicates()
    #get production data for LINKSDCID values only
    prod_df=pull_prod_data(mdps_df,object_df)
    #Compare on multiple values prod to mdps
    df=find_rows_in_prod(mdps_df,prod_df)
    #Remove expired from list
    df=df.loc[df['PROD_VERSIONSTATUS'] != 'E']
    return df

def pull_prod_data(mdps_df,object_df):   
      # Updated 11/1 to speed up performance by limiting to LINKEYID1 values 
    prod_df = pd.DataFrame(columns=['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','VERSIONSTATUS'])
    #build SQL for prod queries df
    xl_file=key.cDrive + "prod_sql.xlsx"
    sql_prod_df=read_excel(xl_file)
    #get LINKSDCID from CR
    match=sql_prod_df.linksdcid.isin(object_df.LINKSDCID)
    sql_df=sql_prod_df[match] 
    env='prod'
    # loop through each row in the checks file
    for x,row in sql_df.iterrows():
        code=row.code 
        # NEW added 11/1 to speed up performance by limiting production data pull.  Code from ASIS customized for my application
        find_str='as LINKKEYID1,'
        key1name=find_key1_name(code,find_str)
        key1_df=get_linkkey1(mdps_df,row.linksdcid )
        key1list = key1_df[key1_df['LINKKEYID1'] != '']
        key1list = key1_df['LINKKEYID1'].values.tolist()
        key1list = list(set(key1list))
        SqlToAppend = ' '
        strgroup = ' '
        groupctr = 1
        for group in chunker(key1list, 1000):      
            strgroup = "','".join(group)
            if groupctr == 1:
                SqlToAppend = " AND ("+ key1name + " in ( '"  +  strgroup + "')"
            else:
                SqlToAppend = SqlToAppend + " OR " + key1name + " in ( '"  +  strgroup + "')"
            groupctr += 1
        SqlToAppend = SqlToAppend + ' )'  
        code=code + SqlToAppend
        results=send_query_to_env(code,env,change_request='')
        prod_df=prod_df.append(results)
    
    prod_df = prod_df.fillna('')
    prod_df = prod_df.astype(str)
    prod_df = prod_df.replace('(null)','')
    prod_df.rename(columns={'VERSIONSTATUS': 'PROD_VERSIONSTATUS'}, inplace=True)
    return prod_df  

def pull_prod_depend_data(object_df):   
    prod_df = pd.DataFrame(columns=['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','VERSIONSTATUS','PROD_ACTIVEFLAG'])
    #build SQL for prod queries df
    xl_file=key.cDrive + "prod_dependency_sql.xlsx"
    sql_prod_df=read_excel(xl_file)
    #get LINKSDCID from CR
    match=sql_prod_df.linksdcid.isin(object_df.LINKSDCID)
    sql_df=sql_prod_df[match] 
    env='prod'
    # loop through each row in the checks file
    for x,row in sql_df.iterrows():
        code=row.code
        #loop through matching prod queries to bring back data and append to prod_df
        results=send_query_to_env(code,env,change_request='')
        prod_df=prod_df.append(results)
    prod_df.rename(columns={'VERSIONSTATUS': 'PROD_VERSIONSTATUS'}, inplace=True)
    prod_df = prod_df.fillna('')
    return prod_df  

def jira_version(df):
    # JIRA Cards has required version
    df= df[(df['keep_flag'].isin(("left_only","both")))]  
    df=df.dropna(subset = ['versioned'])
    version_df=filter_df(df,"version","M","str")
    version_df=jira_output_columns(version_df,1)
    return version_df

def set_jira_actions(df):
    for i,row  in df.iterrows():
        if row.keep_flag=='left_only':
            df.at[i,'match_status'] = "In JIRA only.  No matching CR object"
        elif row.keep_flag=='right_only':
            df.at[i,'match_status'] = "In CR only.  No matching JIRA card" 
        else:
            df.at[i,'match_status'] = "Match between JIRA Card and CR Object" 
    return df

def compare_jira_CR(df,flag):  
    if flag==('JIRA'):
        df=filter_df(df,'match_status','In JIRA only.  No matching CR object','str')
        df=jira_output_columns(df,2)
    elif (flag=='CR'):
        df=filter_df(df,'match_status','In CR only.  No matching JIRA card','str')
        df=jira_output_columns(df,3)
    else:
        pass
    return df

def write_excel_tab(writer,df,col_list,tabname):
    if not df.empty:
        df=df[col_list]
        df.to_excel(writer, sheet_name=tabname,index=False)

# NEW code added 11/2 to trap for CR with no objects checked into CR

def count_objects_in_cr(change_request):

    env='mdps'
    code="""
    select count(*) as countobj from lv_sensory_prod.changelog cl
    where cl.changerequestid='<Change Request ID>'
    """
    countobj=send_query_to_env(code,env,change_request)
    print(countobj, 'this is obj in cr')
    return countobj


def combine_csv_into_one(source_dir,longdesc):
    # All files ending with .csv
    csv_filename=longdesc.replace(" ", "_") 
    all_filenames=glob.glob(source_dir+"/*"+csv_filename+"*.csv")
    
    combined_csv_data = pd.concat([pd.read_csv(source_dir) for source_dir in all_filenames])
    #sort the combined record by key and then updated desc
    combined_csv_data.sort_values(by=['key','updated'],ascending=False,inplace=True)
    # keep only the first record for each key
    combined_csv_data.drop_duplicates(subset='key', keep="first",inplace=True)
    #write out csv file
    file='combined_csv_data.csv'
    combined_csv_data.to_csv(file,index=False,encoding='utf-8-sig' ) 
    return file

def delete_all_csv(f,longdesc):
    dir_name = f
    csv_filename=longdesc.replace(" ", "_")
    test = os.listdir(dir_name)
    for item in test:
        if item.endswith(".csv") :
            if csv_filename in item:
                os.remove(os.path.join(dir_name, item))
       
