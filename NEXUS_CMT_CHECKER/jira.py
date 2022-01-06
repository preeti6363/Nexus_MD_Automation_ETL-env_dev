#R Siepel Update 6/22/2021
# Jira.py
#Service Layer for jira api used by main.py

import requests
from requests.auth import HTTPBasicAuth
import json
import os
import pandas as pd
import numpy as np
from datetime import datetime
from pandas.io.json import json_normalize
import glob
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key
key = MD_Load_Key()


import secrets as s

class JIRA:
    # Constructor: This method runs when you instantiate the class.  
    def __init__(self):
        email = s.un()
        api_key = s.api_key()
        self.base_url = 'https://jira-pg.atlassian.net/rest/api/3/'
        self.headers = {'Accept':'application/json'}
        self.auth = HTTPBasicAuth(email, api_key)


    # Method to save json data to a file.  NOTE: Created as a method as it will likley be reused.
    def save_json_to_file(self,data,filename):
        # Make a temporary directory if it does not exist.
        if not os.path.exists(key.path+'temp'):
            os.makedirs(key.path+'temp')
        with open(key.path+'temp/' + filename + '.json', 'w') as outfile:
            json.dump(data, outfile, indent=4)

    def convert_json_to_csv(self,filename,csv_filename):
        # Method for string concatenation for lists.
        def concat(base_value, new_value):
            delimitor = '|'
            if(base_value == ''):
                base_value = new_value
            else:
                base_value = base_value + delimitor + new_value
            return base_value

        # Open JSON File and load content in to memory.        
        with open(key.path+'temp/'+filename+'.json') as json_file:
            data = json.load(json_file)

        # Itterate thru dictionary to flatten data into pandas dataframe.
        columns = [
            'id',
            'key',
            'summary',
            'component_name',
            'description_content_content_text',
            'assignee_email_address',
            'assignee_display_name',
            'assignee'
            'fix_version_name',
            'updated',
            'labels',
            'status_name',
            ]  # The column headers for the dataframe / csv file.
        
        # Summary DataFrame that will be appended to.
        df = pd.DataFrame(columns=columns)  

        # Itterate thru the issues
        for issue in data['issues']:
            # Fetch the Issue ID
            id = issue['id']

            # Fetch the Issue Key
            ikey = issue['key']

            # Fetch the Issue Summary
            summary = issue['fields']['summary']

            # Fetch the Issue Component Names:  Note, This could be a 1:*
            component_name = ''
            for component in issue['fields']['components'] :
                component_name = concat(component_name,component['name'])

            # Fetch the Description Text.  Note: This is a double list.  So I may not of done it the way you want it.  I errored on the side of fetching all the data, vs just the rist entry.
            description_content_content_text = ''
            try: # NOTE: Had to add this test, as sometimes there was an entry with out a text key
                for description_content in issue['fields']['description']['content']:
                    for content in description_content['content']:
                        try:  # NOTE: Had to add this test, as sometimes there was an entry with out a text key.
                            description_content_content_text = concat(description_content_content_text,content['text'])
                        except:
                            description_content_content_text=''
                        #pass
            except:
                description_content_content_text=''
        
            # Assignee Email Address
            try:    # NOTE: An email address doesn't always exist.
                assignee_email_address = issue['fields']['assignee']['emailAddress']
            except:
                assignee_email_address=''
                #pass
            
            # Assignee Name
            try:
                assignee_display_name = issue['fields']['assignee']['displayName']
            except:
                assignee_display_name = issue['fields']['assignee']
                #pass

            # Fix Version Name
            fix_version_name = ''
            for fix_version in issue['fields']['fixVersions']:
                fix_version_name = concat(fix_version_name,fix_version['name'])

            # Updated
            updated = issue['fields']['updated']

            # Label
            labels = ''
            for label in issue['fields']['labels']:
                labels = concat(labels,label)


            # Status Name
            status_name = issue['fields']['status']['name']

            # Builds a dataframe for a given entry.  NOTE: the sytax is df = pd.DataFrame(<data> column=<list of column headers>)
            df1 = pd.DataFrame(
                [[
                    id,
                    ikey,
                    summary,
                    component_name,
                    description_content_content_text,
                    assignee_email_address,
                    assignee_display_name,
                    fix_version_name,
                    updated,
                    labels,
                    status_name,
                    ]],
                columns = columns
            )

            # Appends to summary dataframe.
            df = df.append(df1)

        df = df.replace(np.nan, '', regex=True)
        df.reset_index(inplace=True, drop=True)
        df.to_csv(key.path+'temp/'+csv_filename+'.csv',index=False,encoding='utf-8-sig')

    # Fetch Issues via Post Request.  NOTE: Must specificy the field you are looking for in method, or refact to pass into method.
    def get_jira_issue_search_post_json(self,project,fixversion):    
        #Method for getting the total issues for a project
        def get_jira_project_totals(self,project,cutoff_date):
                # https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/#api-rest-api-3-search-get
                url = self.base_url + 'search'
                #query = {'jql':"project = '"+project+"' AND updated>='"+cutoff_date+"'",}
                query = {'jql':"project = '"+project+"'AND issuetype = 'Task' AND status != '11 Descoped' AND fixVersion='"+fixversion+"'",}
                response = requests.request('GET', url=url, headers=self.headers, auth=self.auth, params=query)
                data = response.json()
                try:
                    total = data['total']
                except:
                    total=0
                return total

        #Method for recursively fetching issues.
        def fetch_issues(project,startAt, maxResults,sub_total,fixversion):
            url = self.base_url + 'search'
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }

            payload = json.dumps( {
                "expand": ["issues"],
                
                "jql":"project = '"+project+"'AND issuetype = 'Task' AND status != '11 Descoped' AND fixVersion='"+fixversion+"'",
                "maxResults": maxResults,
                "fieldsByKeys": False,
                 "fields": ["key","summary","assignee","status","labels","components","updated","summary","description","fixVersions"],
                "startAt": startAt
                } )

            # API Call.        
            response = requests.request('POST', url=url, data=payload, headers=headers, auth=self.auth)
            data = response.json()

            #Query next page of issues and append to current list of issues

            if(startAt + maxResults < sub_total):
                startAt = startAt + maxResults
                data_new = fetch_issues(project,startAt,maxResults,sub_total,fixversion)
                data['issues'] =  data['issues'] + data_new['issues']
            return data

        #Method for recursively fetching issues since cutoff date.
        
        def fetch_issues_by_fixversion(project,startAt, maxResults,sub_total,fixversion):
            #KEEP FUNCTION
            #https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/#api-rest-api-3-search-post
            url = self.base_url + 'search'
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
            # Add jira documentation URL
            payload = json.dumps( {
                "expand": ["issues"],
                "jql": "project = '"+project+"'AND issuetype = 'Task' AND status != '11 Descoped' AND fixVersion='"+fixversion+"'",
                "maxResults": maxResults,
                "fieldsByKeys": False,
                "fields": ["key","summary","assignee","status","labels","components","updated","summary","description","fixVersions"],
                "startAt": startAt
                } )

            # API Call.        
            response = requests.request('POST', url=url, data=payload, headers=headers, auth=self.auth)
            data = response.json()

            #Query next page of issues and append to current list of issues

            if(startAt + maxResults < sub_total):
                startAt = startAt + maxResults
                data_new = fetch_issues(project,startAt,maxResults,sub_total,fixversion)
                data['issues'] =  data['issues'] + data_new['issues']
            return data


        # The maximum number of issues returned per api call.  Start with the first issue.
        total=get_jira_project_totals(self,project,fixversion)
        if total==0:
            data={'errorMessages': ["The name does not exist for the field 'fixVersion'."], 'warningMessages': []}
        else:
            maxResults = 50
            startAt = 0
            # write out csv files in chunks
            total_fetched = 0
            issues_df=pd.DataFrame
        
            if total<1000:
                sub_total=total
            else:
                sub_total=1000
                    
            while (total_fetched<total):
                data = fetch_issues_by_fixversion(project,startAt,maxResults,sub_total+startAt,fixversion)
                self.save_json_to_file(data,'issue_search_post')
                csv_filename=fixversion+"_"+str(startAt)
                csv_filename=csv_filename.replace(" ", "_")
                self.convert_json_to_csv("issue_search_post",csv_filename)
                total_fetched=total_fetched+len(data['issues'])
                startAt=total_fetched
        return data 



    
