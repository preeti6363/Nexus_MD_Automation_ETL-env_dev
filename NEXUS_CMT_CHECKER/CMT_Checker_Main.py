
import oracle_RMS as orc
import pandas as pd
import numpy as np
import os
import sys

from MDAutomation_ETL.MD_Load_Key import MD_Load_Key

import warnings
from datetime import datetime
key = MD_Load_Key()

import checker_functions as cf
from tkinter.constants import TRUE
import logging
import traceback
logger = logging.getLogger()

class cmt_checker_main():
    def __init__(self) -> None:
        pass
    
    # Main program for data quality checks
    def cmt_checker_main(self, change_request, dq_chk):
        
        try:
            handler = logging.FileHandler(key.log_path+'DataQualityReview_.log' + datetime.now().strftime(" %m_%d %H_%M_%S"))
            logger.addHandler(handler)
            #Create empty summary dataframe
            summary_df=pd.DataFrame(columns=['Tab','Chk_type','Check','Actions_Needed'])

            # set 'build' environment
            env='mdps'

            countobj=cf.count_objects_in_cr(change_request)
            if countobj.iloc[0]['COUNTOBJ']==0:
                print("We found no items in the Change Request")
                return 'NotFound'
            else:
                #Define variables
                file='DataQualityReview_'+change_request+datetime.now().strftime(" %m_%d %H_%M_%S")+'.xlsx'
                outfile=key.path+file
                #Initiate writer
                writer = pd.ExcelWriter(outfile, engine='openpyxl')

                #read in SQL checks excel file
                xl_file = key.cDrive + ('build_SQL_checks.xlsx')
                checks_df=cf.read_excel(xl_file)
                cols = checks_df.select_dtypes(['object']).columns
                checks_df[cols] = checks_df[cols].apply(lambda x: x.str.strip())

                #Addedto filter by check type if applicable
                checks_df=cf.filter_chks(checks_df,dq_chk)

                print("Running checks")
                # jira_ok=1
                # got_jira=0
                # loop through each row in the checks file
                for i,row  in checks_df.iterrows():
                    # create dataframe with fixed columns
                    tabname=row.Tab +"_"+ row.ID  
                    df_perm_columms = pd.DataFrame({'Tab': tabname,'Chk_type':[row.Chk_type],'Check':[row.Check] ,'Actions_Needed':[row.Actions_Needed]})
                
                    if pd.isna(row.code):  # if you don't find any code in a row skip it
                        pass 
                    else:   #Run queries
                        #Check production for same item is part of CMT and is special check with different set of code
                        if (row.code=='get_prod_data') & (dq_chk is False): 
                            df=cf.prod_data(change_request)
                            summary_df=cf.write_results(writer,df,tabname,df_perm_columms,summary_df)   
#                         elif (row.code.find('JIRA') != -1) & (dq_chk is False):
#                             if got_jira==0 :  # if we haven't already retrieved JIRA data, get it                   
#                                 merge_df=cf.prep_jira('mdps',change_request)                                 
#                                 got_jira=1
#                                 if isinstance(merge_df, str) ==True:  # check if you found any jira data based upon Long Description
#                                     jira_row = pd.DataFrame([[1]], columns=['count'])
#                                     summary_df=cf.write_results(writer,jira_row,tabname,df_perm_columms,summary_df)
#                                     jira_ok=0                                   
#                                 else:                                                      
#                                     jira_row = pd.DataFrame()
#                                     summary_df=cf.write_results(writer,jira_row,tabname,df_perm_columms,summary_df)
#                                     jira_ok=1

#                             elif (row.code.find('JIRA') != -1) & (dq_chk is False) & jira_ok==1:
#                                 #merge_df=cf.prep_jira('mdps',change_request)
#                                 if (row.code=='JIRA_comp_missing'):
#                                     df=cf.jira_comp_missing(merge_df)
#                                     summary_df=cf.write_results(writer,df,tabname,df_perm_columms,summary_df)
#                                 elif (row.code=='JIRA_status'):
#                                     df=cf.jira_status(merge_df)
#                                     summary_df=cf.write_results(writer,df,tabname,df_perm_columms,summary_df)
#                                 elif (row.code=='JIRA_version'): 
#                                     df=cf.jira_version(merge_df)
#                                     summary_df=cf.write_results(writer,df,tabname,df_perm_columms,summary_df)
#                                 elif (row.code=='JIRA_jira_not_CR'):
#                                     df=cf.compare_jira_CR(merge_df,'JIRA')
#                                     summary_df=cf.write_results(writer,df,tabname,df_perm_columms,summary_df)
#                                 else:
#                                     df=cf.compare_jira_CR(merge_df,'CR')   
#                                     summary_df=cf.write_results(writer,df,tabname,df_perm_columms,summary_df) 
                        else: #Run the one environment queries
                            df=cf.send_query_to_env(row.code,env,change_request) 
                            summary_df=cf.write_results(writer,df,tabname,df_perm_columms,summary_df)          
  
                # write out summary
                summary_df.to_excel(writer, sheet_name='Summary',index=False,encoding = 'utf-8-sig')
                print(summary_df[['Tab','count']])
    
                # dependency checks will toggle based on dq_chk toggle
                if (not dq_chk):
                # run dependency checks
                    print ('Running Dependency Checks.')
                    depend_df = self.cmt_dependency_main(change_request)
                    depend_df.to_excel(writer, sheet_name = 'Dependencies',index=False,encoding = 'utf-8-sig')

                # save file after all sheets appended
                writer.save()
            

                # close Oracle  connection
                # cf.Oserv.close_connection()
                
                print("All checks completed.")   

                return summary_df
        except Exception as e:
            print(traceback.format_exc())
            logger.exception("Exception : ", str(e))

    # Main program for dependency checks
    def cmt_dependency_main(self,changerequestid):

        env = 'mdps'
        code = "SELECT DISTINCT '' AS SDCID, '' KEY1, '' KEY2, '' KEY3,LINKSDCID,LINKKEYID1,LINKKEYID2,LINKKEYID3 FROM LV_SENSORY_PROD.CHANGELOG WHERE CHANGELOGSTATUS NOT IN ('Deleted','CheckOut Aborted','CheckOut Rolledback') and CHANGEREQUESTID  = '<Change Request ID>' ORDER BY LINKSDCID"
        ## Pull values from CR, currently hardcoded for testing.

        allobjects_df = cf.send_query_to_env(code,env,changerequestid)
        allobjects_df = allobjects_df.fillna('')
        allobjects_df = allobjects_df.astype(str)   
        allobjects_df = allobjects_df.replace('(null)','')
        allobjects_df  = allobjects_df.reset_index(drop=True)

        #create a copy of all objects DF to allow removal of objects existing in CR later in processing
        crcopy_df = allobjects_df.copy()
        crcopy_df = crcopy_df.assign(PROD='')

        # Create the empty dependencies dataframe
        depend_df = pd.DataFrame(columns = ['CHANGELOGKEYS','SDCID','TABLEID','KEY1','KEY2','KEY3','TYPE','LINKID','LINKSDCID','SDCCOLUMNID','SDCCOLUMNID2','SDCCOLUMNID3','LINKTABLEID','LINKKEY1','LINKKEY2','LINKKEY3','ACTIVEFLAG','SQL'])

        # Read in excel file of dependencies and format in to dataframe - N/A's become blanks, columns typed as strings
        #  Warning to catch openpyxl style error
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            depend_df = pd.read_excel(key.cDrive + 'CMT Checks - Full_10NOV21.xlsx', engine="openpyxl")
        depend_df = depend_df.fillna('')
        depend_df = depend_df.astype(str)
        depend_df['CHANGELOGKEYS'] = depend_df['CHANGELOGKEYS'].str.strip()

        # Generate Generic SQL for each dataframe dependency
        depend_df['SQL'] = depend_df.apply(lambda x: ("select '" + x['SDCID'] + "' SDCID," + x['CHANGELOGKEYS'] + ( (", '" + x['LINKSDCID'] + "' LINKSDCID") if x['LINKSDCID'] else ",'' LINKSDCID") + ( (', '+ x['LINKKEY1'] + ' LINKKEYID1') if x['LINKKEY1'] else ",'' LINKKEYID1") + ( (', '+x['LINKKEY2'] + ' LINKKEYID2') if x['LINKKEY2'] else ",'' LINKKEYID2") + ( (', '+x['LINKKEY3'] + ' LINKKEYID3') if x['LINKKEY3'] else ",'' LINKKEYID3") + ( (', '+x['ACTIVEFLAG']) if x['ACTIVEFLAG'] else '')  + ' from lv_sensory_prod.' + x['SECONDARYTABLEID'] + ' where (' + ( (x['LINKKEY1']) if x['LINKKEY1'] else '') + ( (', '+x['LINKKEY2']) if x['LINKKEY2'] else '') + ( (', '+x['LINKKEY3']) if x['LINKKEY3'] else '') + ') in (select distinct x.' + ( (x['SDCCOLUMNID']) if x['SDCCOLUMNID'] else '') + ((", case when x." + x['SDCCOLUMNID2'] +" = 'C' then y."+ x['LINKKEY2'] +" when x." + x['SDCCOLUMNID2']+ " is null then y."+ x['LINKKEY2'] +" else x."+ x['SDCCOLUMNID2'] +" end") if ("version" in x['LINKKEY2']) else ((", x." + x['SDCCOLUMNID2']) if x['SDCCOLUMNID2'] else '')) + ( (', x.'+x['SDCCOLUMNID3']) if x['SDCCOLUMNID3'] else '') + ' from lv_sensory_prod.' + x['PRIMARYTABLEID'] + ' x, ' + ( ('(select '+ x['LINKKEY1']+ ',max(' + x['LINKKEY2']+ ') as ' + x['LINKKEY2'] + ' from lv_sensory_prod.' + x['SECONDARYTABLEID']+ ' group by '+ x['LINKKEY1'] +')') if ("version" in x['LINKKEY2']) else ('lv_sensory_prod.' + x['SECONDARYTABLEID'] ) ) + ' y where y.'+ x['LINKKEY1'] + ' = x.' + x['SDCCOLUMNID'] + ' and (x.' + ( (x['KEY1']) if x['KEY1'] else '') + ( (', x.'+x['KEY2']) if x['KEY2'] else '') + ( (', x.'+x['KEY3']) if x['KEY3'] else '') + ') in ((' + x['CHANGELOGKEYS'] + '))'  +')') if (x['SDCCOLUMNID'] != '') else ("select '" + x['SDCID'] + "' SDCID," + x['CHANGELOGKEYS'] + ( (", '" + x['LINKSDCID'] + "' LINKSDCID") if x['LINKSDCID'] else ",'' LINKSDCID") + ( (', '+ x['LINKKEY1'] + ' LINKKEYID1') if x['LINKKEY1'] else ",'' LINKKEYID1") + ( (', '+x['LINKKEY2'] + ' LINKKEYID2') if x['LINKKEY2'] else ",'' LINKKEYID2") + ( (', '+x['LINKKEY3'] + ' LINKKEYID3') if x['LINKKEY3'] else ",'' LINKKEYID3") + ( (', '+x['ACTIVEFLAG']) if x['ACTIVEFLAG'] else '') + ' from lv_sensory_prod.' + x['SECONDARYTABLEID'] + ' where (' + ( (x['LINKKEY1']) if x['LINKKEY1'] else '') + ( (', '+x['LINKKEY2']) if x['LINKKEY2'] else '') + ( (', '+x['LINKKEY3']) if x['LINKKEY3'] else '') + ') in (select distinct x.' + ( (x['SDCCOLUMNID']) if x['SDCCOLUMNID'] else '') + ((", case when x." + x['SDCCOLUMNID2'] +" = 'C' then y."+ x['LINKKEY2'] +" when x." + x['SDCCOLUMNID2']+ " is null then y."+ x['LINKKEY2'] +" else x."+ x['SDCCOLUMNID2'] +" end") if ("version" in x['LINKKEY2']) else ((", x." + x['SDCCOLUMNID2']) if x['SDCCOLUMNID2'] else '')) + ( (', x.'+x['SDCCOLUMNID3']) if x['SDCCOLUMNID3'] else '') + ' from lv_sensory_prod.' + x['PRIMARYTABLEID'] + ' x, ' + ( ('(select '+ x['LINKKEY1']+ ',max(' + x['LINKKEY2']+ ') as ' + x['LINKKEY2'] + ' from lv_sensory_prod.' + x['SECONDARYTABLEID']+ ' group by '+ x['LINKKEY1'] +')') if ("version" in x['LINKKEY2']) else ('lv_sensory_prod.' + x['SECONDARYTABLEID'] ) ) + ' y where y.'+ x['LINKKEY1'] + ' = x.' + x['SDCCOLUMNID'] + ' and (x.' + ( (x['KEY1']) if x['KEY1'] else '') + ( (', x.'+x['KEY2']) if x['KEY2'] else '') + ( (', x.'+x['KEY3']) if x['KEY3'] else '') + ') in ((' + x['CHANGELOGKEYS'] + '))' +')'),axis=1)
        
        # iterate through CR, find objects that match the current Dependency SDC
        # if a match occurs, the links are added to the list, and the SQL is updated with the linkkeys
        i = 0
        while i < ( len(allobjects_df) - 1) :

            # Create an empty staging array that will hold all SQL checks in a CR
            d = np.empty((0))

            # Create empty CR output np array that will contain the needed SQL
            sql_df = pd.DataFrame(columns = ['SQL'])

            # temp variables for updating the object-specific values in the attribute and worksheet sql queries
            attrsql_str =  "select distinct " + (("'"+ allobjects_df.at[i,'LINKSDCID'] +"' SDCID, '"+ allobjects_df.at[i,'LINKKEYID1']+"' KEY1") if allobjects_df.at[i,'LINKKEYID1'] else ",'' KEY1") + ((", '"+allobjects_df.at[i,'LINKKEYID2']+"' KEY2") if allobjects_df.at[i,'LINKKEYID2'] else ",'' KEY2") + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"' KEY3") if allobjects_df.at[i,'LINKKEYID3'] else ",'' KEY3") + ", 'Attribute' as LINKSDCID, sdcid as LINKKEYID1,attributeid as LINKKEYID2, '' as LINKKEYID3 from lv_sensory_prod.sdcattributedef where (sdcid,attributeid) in (select attributesdcid,attributeid from lv_sensory_prod.sdiattribute where (sdcid,keyid1"+ ( (",keyid2") if allobjects_df.at[i,'LINKKEYID2'] else '' ) + ((",keyid3") if allobjects_df.at[i,'LINKKEYID3'] else '') +") in (("+ ((("'"+allobjects_df.at[i,'LINKSDCID']+"'"+",'"+allobjects_df.at[i,'LINKKEYID1'] + "'") if allobjects_df.at[i,'LINKKEYID1'] else "''")+((", '"+allobjects_df.at[i,'LINKKEYID2']+"'") if allobjects_df.at[i,'LINKKEYID2'] else '') + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"'") if allobjects_df.at[i,'LINKKEYID3'] else '')) + ')))'
            wkshtsql_str = "select distinct " + (("'"+ allobjects_df.at[i,'LINKSDCID'] +"' SDCID, '"+ allobjects_df.at[i,'LINKKEYID1']+"' KEY1") if allobjects_df.at[i,'LINKKEYID1'] else ",'' KEY1") + ((", '"+allobjects_df.at[i,'LINKKEYID2']+"' KEY2") if allobjects_df.at[i,'LINKKEYID2'] else ",'' KEY2") + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"' KEY3") if allobjects_df.at[i,'LINKKEYID3'] else ",'' KEY3") + ", 'LV_Worksheet' as LINKSDCID, worksheetid as LINKKEYID1, '' as LINKKEYID2, '' as LINKKEYID3  from lv_sensory_prod.worksheet where (worksheetid) in (select distinct worksheetid from lv_sensory_prod.sdiworksheetrule where (sdcid,keyid1"+ ( (",keyid2") if allobjects_df.at[i,'LINKKEYID2'] else '' ) + ((",keyid3") if allobjects_df.at[i,'LINKKEYID3'] else '') +") in (("+ ((("'"+allobjects_df.at[i,'LINKSDCID']+"'"+",'"+allobjects_df.at[i,'LINKKEYID1'] + "'") if allobjects_df.at[i,'LINKKEYID1'] else "''")+((", '"+allobjects_df.at[i,'LINKKEYID2']+"'") if allobjects_df.at[i,'LINKKEYID2'] else '') + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"'") if allobjects_df.at[i,'LINKKEYID3'] else '')) + ")))"
            swisql_str =   "select distinct " + (("'"+ allobjects_df.at[i,'LINKSDCID'] +"' SDCID, '"+ allobjects_df.at[i,'LINKKEYID1']+"' KEY1") if allobjects_df.at[i,'LINKKEYID1'] else ",'' KEY1") + ((", '"+allobjects_df.at[i,'LINKKEYID2']+"' KEY2") if allobjects_df.at[i,'LINKKEYID2'] else ",'' KEY2") + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"' KEY3") if allobjects_df.at[i,'LINKKEYID3'] else ",'' KEY3") + ", 'WorkItem' as LINKSDCID, workitemid as LINKKEYID1, workitemversionid as LINKKEYID2, '' as LINKKEYID3 from lv_sensory_prod.workitem where (workitemid,workitemversionid) in (select distinct x.workitemid,case when x.workitemversionid is null then y.workitemversionid when x.workitemversionid = 'C' then y.workitemversionid else x.workitemversionid end from lv_sensory_prod.sdiworkitem x,(select distinct workitemid,max(workitemversionid) as workitemversionid from lv_sensory_prod.workitem group by workitemid) y where x.workitemid = y.workitemid and (x.sdcid,x.keyid1"+ ( (", x.keyid2") if allobjects_df.at[i,'LINKKEYID2'] else '' ) + ((", x.keyid3") if allobjects_df.at[i,'LINKKEYID3'] else '') +") in (("+ ((("'"+allobjects_df.at[i,'LINKSDCID']+"'"+",'"+allobjects_df.at[i,'LINKKEYID1'] + "'") if allobjects_df.at[i,'LINKKEYID1'] else "''")+((", '"+allobjects_df.at[i,'LINKKEYID2']+"'") if allobjects_df.at[i,'LINKKEYID2'] else '') + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"'") if allobjects_df.at[i,'LINKKEYID3'] else '')) + ')))'
            sssql_str =    "select distinct " + (("'"+ allobjects_df.at[i,'LINKSDCID'] +"' SDCID, '"+ allobjects_df.at[i,'LINKKEYID1']+"' KEY1") if allobjects_df.at[i,'LINKKEYID1'] else ",'' KEY1") + ((", '"+allobjects_df.at[i,'LINKKEYID2']+"' KEY2") if allobjects_df.at[i,'LINKKEYID2'] else ",'' KEY2") + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"' KEY3") if allobjects_df.at[i,'LINKKEYID3'] else ",'' KEY3") + ", 'SpecSDC' as LINKSDCID, specid as LINKKEYID1, specversionid as LINKKEYID2, '' as LINKKEYID3 from lv_sensory_prod.spec where (specid,specversionid) in (select distinct x.specid,case when x.specversionid is null then y.specversionid when x.specversionid = 'C' then y.specversionid else x.specversionid end from lv_sensory_prod.sdispec x,(select distinct specid,max(specversionid) as specversionid from lv_sensory_prod.spec group by specid) y where x.specid = y.specid and (x.sdcid,x.keyid1"+ ( (", x.keyid2") if allobjects_df.at[i,'LINKKEYID2'] else '' ) + ((", x.keyid3") if allobjects_df.at[i,'LINKKEYID3'] else '') +") in (("+ ((("'"+allobjects_df.at[i,'LINKSDCID']+"'"+",'"+allobjects_df.at[i,'LINKKEYID1'] + "'") if allobjects_df.at[i,'LINKKEYID1'] else "''")+((", '"+allobjects_df.at[i,'LINKKEYID2']+"'") if allobjects_df.at[i,'LINKKEYID2'] else '') + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"'") if allobjects_df.at[i,'LINKKEYID3'] else '')) + ')))'


            # query environment to see if a dependent attributes exists
            a_tmp = cf.send_query_to_env( attrsql_str,env,'' )

            # check if an attribute dependency has been found
            if not a_tmp.empty:
                for x,row in a_tmp.iterrows():
                    # check prod for Attribute, based on a unique SQL query for prod
                    prod_attrsql_str = 'select distinct '+ "'Attribute' as LINKSDCID, " +'sdcid as "LINKKEYID1", attributeid as "LINKKEYID2", ' +"''"+' as "LINKKEYID3" from lv_sensory_prod.sdcattributedef where sdcid = ' +"'"+ row.LINKKEYID1 +"'"+ ' and attributeid = ' +"'"+ row.LINKKEYID2 +"'"
                    a_prod_tmp = cf.send_query_to_env( prod_attrsql_str,'prod','' )

                    # remove all attributes that already exist in Prod
                    if not a_prod_tmp.empty:
                        a_tmp = a_tmp.drop([x])

            # add dependent attribute to overall list and drop duplicates
            allobjects_df = allobjects_df.append(a_tmp)

            # remove any duplicate attributes that may have been added
            allobjects_df = allobjects_df.drop_duplicates(subset = ['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'],ignore_index=True).reset_index(drop=True)


            # query environment to see if dependent worksheets exists
            w_tmp = cf.send_query_to_env( wkshtsql_str,env,'' )
            
            # check if a worksheet dependency has been found
            if not w_tmp.empty:

                for x,row in w_tmp.iterrows():
                    wkshtsql_str = 'select distinct '+ "'LV_Worksheet'" +' as "LINKSDCID", worksheetid as "LINKKEYID1", '+"''"+' as "LINKKEYID2", '+"''"+' as "LINKKEYID3" from lv_sensory_prod.worksheet where worksheetid = ' + "'" + row.LINKKEYID1 + "'"
                    w_prod_tmp = cf.send_query_to_env( wkshtsql_str,'prod','' )

                    # remove all Worksheets that already exist in Prod
                    if not w_prod_tmp.empty:
                        w_tmp = w_tmp.drop([x])

                # add dependent worksheets to overall list and drop duplicates
                allobjects_df = allobjects_df.append(w_tmp)
                allobjects_df = allobjects_df.drop_duplicates(subset = ['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'],ignore_index=True).reset_index(drop=True)


            # query environment to see if dependent workitems exists
            wi_tmp = cf.send_query_to_env( swisql_str,env,'' )

            # check if a workitem dependency has been found
            if not wi_tmp.empty:
                for x,row in wi_tmp.iterrows():
                    # check prod for WorkItems, based on a unique SQL query for prod
                    prod_swisql_str = 'select distinct '+ "'WorkItem'" +' as "LINKSDCID", workitemid as "LINKKEYID1", workitemversionid as "LINKKEYID2", '+"''"+' as "LINKKEYID3" from lv_sensory_prod.workitem where workitemid = ' + "'" + row.LINKKEYID1 + "' and workitemversionid = " + row.LINKKEYID2
                    wi_prod_tmp = cf.send_query_to_env( prod_swisql_str,'prod','' )

                    # remove all WorkItems that already exist in Prod
                    if not wi_prod_tmp.empty:
                        wi_tmp = wi_tmp.drop([x])
        
                # add dependent workitems to overall list and drop duplicates
                allobjects_df = allobjects_df.append(wi_tmp)


                # remove any duplicate workitems that may have been added
                allobjects_df = allobjects_df.drop_duplicates(subset = ['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'],ignore_index=True).reset_index(drop=True)


            # query environment to see if dependent specs exists
            ss_tmp = cf.send_query_to_env( sssql_str,env,'' )

            # check if a spec dependency has been found
            if not ss_tmp.empty:
                for x,row in ss_tmp.iterrows():
                # check prod for Specs, based on a unique SQL query for prod
                    prod_sssql_str = 'select distinct '+ "'SpecSDC'" +' as "LINKSDCID",specid as "LINKKEYID1", specversionid as "LINKKEYID2", '+"''"+' as "LINKKEYID3" from lv_sensory_prod.spec where specid = ' + "'" + row.LINKKEYID1 + "' and specversionid = " + row.LINKKEYID2
                    ss_prod_tmp = cf.send_query_to_env( prod_sssql_str,'prod','' )

                    # remove all Specs that already exist in Prod
                    if not ss_prod_tmp.empty:
                        ss_tmp = ss_tmp.drop([x])

                # add dependent specs to overall list and drop duplicates
                allobjects_df = allobjects_df.append(ss_tmp)

                # remove any duplicate specs that may have been added
                allobjects_df = allobjects_df.drop_duplicates(subset = ['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'],ignore_index=True).reset_index(drop=True)


            # iterate through each check looking for SDC matches
            for j in range(len(depend_df)):
                # perform dependency checks if the SDCs match to the an SDCID in the dependency df
                if (allobjects_df.at[i,'LINKSDCID'] == depend_df.at[j,'SDCID']):
                    
                    # temp variable for updating the object-specific values in the main sql query
                    sql_str = depend_df.at[j,'SQL']
                
                    # perform replacements in main query to specify the parent object
                    sql_str = sql_str.replace("' SDCID," + depend_df.at[j,'CHANGELOGKEYS'],(("' SDCID, '"+ allobjects_df.at[i,'LINKKEYID1']+"' KEY1") if allobjects_df.at[i,'LINKKEYID1'] else ",'' KEY1") + ((", '"+allobjects_df.at[i,'LINKKEYID2']+"' KEY2") if allobjects_df.at[i,'LINKKEYID2'] else ",'' KEY2") + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"' KEY3") if allobjects_df.at[i,'LINKKEYID3'] else ",'' KEY3"))
                    sql_str = sql_str.replace("("+depend_df.at[j,'CHANGELOGKEYS'],((("('"+allobjects_df.at[i,'LINKKEYID1'] + "'") if allobjects_df.at[i,'LINKKEYID1'] else "''")+((", '"+allobjects_df.at[i,'LINKKEYID2']+"'") if allobjects_df.at[i,'LINKKEYID2'] else '') + ((", '"+allobjects_df.at[i,'LINKKEYID3']+"'") if allobjects_df.at[i,'LINKKEYID3'] else '')))

                    sql_str = sql_str.replace('(x.'+depend_df.at[j,'KEY1']+', x.'+depend_df.at[j,'KEY2'], ('(x.'+depend_df.at[j,'KEY1']+', x.'+depend_df.at[j,'KEY2']) if allobjects_df.at[i,'LINKKEYID2'] else '(x.'+depend_df.at[j,'KEY1'] )
                    sql_str = sql_str.replace(', x.'+depend_df.at[j,'KEY3']+')', (', x.'+depend_df.at[j,'KEY3']+')') if allobjects_df.at[i,'LINKKEYID3'] else ')' )
                    
                    # add matched Links to staging array
                    d = np.append(d,np.array([sql_str]),axis=0)

            # Add all of the object-specific dependency sql to a df to be executed
            sql_df = pd.DataFrame( d,columns = ['SQL'] )
            
            # Only append if dependency SQL returns an object/results
            if not sql_df.empty:
                for k in range(len(sql_df)):

                    tmp = ''
                    
                    # query environment to see if a dependent object exists
                    tmp = cf.send_query_to_env( sql_df.at[k,'SQL'],env,'' )


                    # if there is a dependency, add to the list of objects
                    if not tmp.empty :

                        # add dependent object to overall list
                        allobjects_df = allobjects_df.append(tmp)

                        # remove any duplicate objects that may have been added
                        allobjects_df = allobjects_df.drop_duplicates(subset = ['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'],ignore_index=True).reset_index(drop=True)
            i+=1   
            # keep track of the dependency check progress - fix floating point
            #print ( str("{:.2f}".format(round(i/len(allobjects_df),3) * 100)) + '% (' + str(i) + ' of ' + str(len(allobjects_df)) +') Completed.' )
        print('Dependency checks Completed.')

        # query prod for all listed dependencies
        print('Comparing to Prod.')
        prod_df = prod_df=cf.pull_prod_depend_data(allobjects_df)

        # add column to clearly identify the "Exists In Prod" dependent objects
        prod_df = prod_df.assign(PROD='Exists In Prod')
        prod_df = prod_df.fillna('')
        allobjects_df = allobjects_df.fillna('')

        # cross-check with Prod to find all objects in CR already existing in Prod
        allobjects_df = pd.merge(allobjects_df,prod_df[['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3','PROD']],on=['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'],how='outer',indicator=True) 
        allobjects_bothdf = allobjects_df[ ( (allobjects_df['_merge'] == 'both') & (allobjects_df['PROD'] == 'Exists In Prod') & (allobjects_df['SDCID'] == '') ) ]
        allobjects_leftdf = allobjects_df[ ( (allobjects_df['_merge'] == 'left_only') & (allobjects_df['PROD'] != 'Exists In Prod') & (allobjects_df['SDCID'] != '')) ]
        allobjects_df = pd.concat([allobjects_bothdf,allobjects_leftdf],ignore_index=True).drop(columns =['_merge']).fillna('')

        # # drop unique objects already in the CR. Output now displays: Missing & in CR, In CR & in Prod
        allobjects_df = pd.merge(allobjects_df,crcopy_df[['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3']],on = ['LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'],how='outer',indicator=True)
        
        allobjects_bothdf = allobjects_df[ ( (allobjects_df['_merge'] == 'both') & (allobjects_df['PROD'] == 'Exists In Prod') & (allobjects_df['SDCID'] == '') )]
        
        allobjects_leftdf = allobjects_df[( (allobjects_df['_merge'] == 'left_only') &  (allobjects_df['PROD'] == '') & ~(allobjects_df['SDCID'] == '') )]
        
        allobjects_df = pd.concat([allobjects_bothdf,allobjects_leftdf],ignore_index=True).drop(columns =['_merge'])
        allobjects_df = allobjects_df.apply(lambda PROD: PROD.str.replace('Exists In Prod', 'Exists in Prod and in CR'))

        print('Processing and exporting to Excel.')
        # remove NaN, sort, output to CSV
        allobjects_df = allobjects_df.fillna('')
        allobjects_df = allobjects_df.sort_values(['SDCID','KEY1','KEY2','KEY3','LINKSDCID','LINKKEYID1','LINKKEYID2','LINKKEYID3'])

        print('Dependency checks Completed.')

        return allobjects_df
