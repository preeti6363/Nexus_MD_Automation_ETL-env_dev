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
        if not os.path.exists('temp'):
            os.makedirs('temp')
        with open('temp/' + filename + '.json', 'w') as outfile:
            json.dump(data, outfile, indent=4)

    #Method for fetching issues.
    def fetch_issues(self,project,fixversion):
        url = self.base_url + 'search'
        headers = {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }

        payload = json.dumps( {
                "expand": ["issues"],
                "jql": "project = '"+project+"' AND status != '11 Descoped' AND fixVersion='"+fixversion+"'",
                "maxResults": 5000,
                "fieldsByKeys": False,
                 "fields": ["key","summary","assignee","status","labels","components","updated","summary","description","fixVersions"]
   
                } )

            # API Call.        
        response = requests.request('POST', url=url, data=payload, headers=headers, auth=self.auth)
        data = response.json()
        self.save_json_to_file(data,'issue_search_post')
        return data

    
        
    def convert_json_to_df(self,filename):
        # Method for string concatenation for lists.
        def concat(base_value, new_value):
            delimitor = '|'
            if(base_value == ''):
                base_value = new_value
            else:
                base_value = base_value + delimitor + new_value
            return base_value

        # Open JSON File and load content in to memory.
        
        with open('temp/'+filename+'.json') as json_file:
            #print("json filename:", json_file)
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
            key = issue['key']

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
                    key,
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
        df=df[['key','component_name','summary','description_content_content_text','assigneefix_version_name','status_name']]
        df.rename(columns={'component_name': 'component','description_content_content_text': 'description','assigneefix_version_name': 'fix_version'}, inplace=True)
 
        return df


        




        
        

    