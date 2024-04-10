import json
import requests
import msal
from msal.authority import (AuthorityBuilder, AZURE_PUBLIC)
import sys
import os

CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
PARENT_PATH = os.path.dirname(CURRENT_PATH)
sys.path.append(PARENT_PATH)

# sys.path.append('app/services')
# import config as Config
from utils.make_api_request import make_api_request


class GraphAPI:
    def __init__(self, mdma_config):
        print('Init GraphAPI')
        # Pass in an instance of the MdmaConfig class.  
        # NOTE:If it is not passed it, it will instantiate an instance of the config class which may slow down the application as this operation takes a few seconds.
        self.__config = mdma_config

        # NOTE: to get the site id use the following URL construct: https://pgone.sharepoint.com/sites/LIMSELN/_api/site/id
        self.__token = self.__config.graphapi_token
        self.__sharepoint_site_id = self.__config.sharepoint_site_id

        self.base_url = 'https://graph.microsoft.com/v1.0/sites/{siteid}/'.format(siteid=self.__sharepoint_site_id)
        self.list_url = self.base_url + 'lists/'

        self.header1 = {'Authorization': 'Bearer {token}'.format(token=self.__token)}
        self.header2 = {'Authorization': 'Bearer {token}'.format(token=self.__token), 'Content-Type':'application/json'}

    def __request_delete(self, url):
        print('REQUEST.DELETE: {url}'.format(url=url))
        response = make_api_request(url=url, method='DELETE', headers=self.header1)
        return response

    def __request_get(self, url):
        print('REQUEST.GET: {url}'.format(url=url))
        response = make_api_request(url=url, method='GET', headers=self.header1)
        return response

    def __request_patch(self, url, body):
        print('REQUEST.PATCH: {url}'.format(url=url))
        print('BODY:', body)
        response = make_api_request(url=url, method='PATCH', json=body, headers=self.header2)
        return response

    def __request_post(self, url, body):
        print('REQUEST.POST: {url}'.format(url=url))
        print('BODY:')
        self.pprint(body)
        response = make_api_request(url=url, method='POST', json=body, headers=self.header2)
        if not response.ok: self.pprint(response.json())
        return response

    def items_create_item(self, listid, field_dictionary):
        url = self.list_url+listid+'/items'
        r = self.__request_post(url=url, body=field_dictionary)
        return r.json()

    def items_get_items(self, listid):
        url = self.list_url+listid+'/items?expand=fields'
        r = self.__request_get(url)
        return r.json()

    def items_get_items_filtered(self, listid, fieldname, fieldvalue):
        filterstring = "&$filter=fields/{fieldname} eq '{fieldvalue}'".format(fieldname=fieldname, fieldvalue=fieldvalue)
        url = self.list_url+listid+'/items?&expand=fields'+filterstring
        r = self.__request_get(url)
        print(f'Filtered items: {str(r.json())}')
        return r.json()

    def items_update_item(self, listid, itemid, field_dictionary):
        print(f'Attempt to update list item id {itemid} with following values: {field_dictionary}.')
        url = self.list_url+'{listid}/items/{itemid}/fields'.format(listid=listid, itemid=itemid)
        r = self.__request_patch(url=url, body=field_dictionary)
        print(f'Update for item {itemid} complete.')
        return r.json()

    def list_columns(self, listid):
        # Fetches and returns the details of all the columns in a list.
        url = self.list_url + '{listid}/columns'.format(listid=listid)
        r = self.__request_get(url)
        return r.json()
    
    def list_column(self, listid, display_name):
        # Fetches a returns the details for a specific column in a list.
        data = self.list_columns(listid)
        columns = data['value']
        for column in columns:
            column_display_name = column['displayName']
            if column_display_name == display_name:
                return column
        return {}

    def list_column_by_column_name(self, listid, name):
        # Fetches a returns the details for a specific column in a list.
        data = self.list_columns(listid)
        columns = data['value']
        for column in columns:
            column_name = column['name']
            if column_name == name:
                return column
        return {}

    def list_column_definition_get(self, listid, columnid):
        url = self.list_url + '{listid}/columns/{columnid}'.format(listid=listid, columnid=columnid)
        r = self.__request_get(url)
        return r.json()

    def list_column_definition_update_choices(self, listid, columnid, choices):
        # Update the picklist values to the new set of picklist values.
        url = self.list_url + '{listid}/columns/{columnid}'.format(listid=listid, columnid=columnid)
        body = {'choice':{'choices': choices}}
        response = self.__request_patch(url=url, body=body)
        self.pprint(response.json())
        return response

    def list_column_definition_update(self, listid, columnid, body):
        # Update the picklist values to the new set of picklist values.
        url = self.list_url + '{listid}/columns/{columnid}'.format(listid=listid, columnid=columnid)
        response = self.__request_patch(url=url, body=body)
        self.pprint(response.json())
        return response

    def list_content_types(self, listid):
        # FYI: Not sure what this does.  Getting empty result when quering.
        url = self.list_url + '{listid}/contentTypes'.format(listid=listid)
        r = self.__request_get(url)
        return r.json()

    def list_create_column(self, listid, body):
        url = self.list_url + '{listid}/columns'.format(listid=listid)
        response = self.__request_post(url=url, body=body)
        self.pprint(response.json())
        return response.json()

    def list_delete(self, listid):
        # Delete SharePoint list.
        url = self.list_url+listid
        self.__request_delete(url)
       
    def list_delete_if_exists(self, listname):
        data = self.list_get_list(listname)
        listid = dict(data).get('id')
        if listid != None:
            # If a valid list id is returned, then delete the list.
            self.list_delete(listid)
            print('LIST',listname,'DELETED')
        else:
            print('LIST',listname,'NOT FOUND')
        
    def list_get_list(self, listname):
        # Fetches the list details for a list based on the list name.
        url = self.list_url + '{listtitle}'.format(listtitle=listname)
        r = self.__request_get(url)
        return r.json()

    def site_create_list(self, listname):
        # Creates a SharePoint list.

        self.list_delete_if_exists(listname)

        url = self.base_url + 'lists'
        body = {
            "displayName": listname,
            "columns": [],
            "list": {
                "template": "genericList"
            }
        }
        response = self.__request_post(url=url, body=body)
        self.pprint(response.json())
    
    def site_get_lists(self):
        # Fetches all the lists details for the SharePoint site.
        url = self.base_url + 'lists'
        r = self.__request_get(url)
        return r.json()

    def site_list_content_types(self):
        url = self.base_url + 'contentTypes'
        r = self.__request_get(url)
        return r.json()
    
    def pprint(self,dictionary):
        # Parses dictonaryies when printing to console to make it easier to read.
        print(json.dumps(dictionary, indent=4))

if __name__ == '__main__':
    mdma_config = Config.MdmaConfig()
    G = GraphAPI(mdma_config)
    listname = mdma_config.sharepoint_listname_usecase_01
    list_details = G.list_get_list(listname=listname)
    # G.pprint(list_details)
    listid = list_details['id']
    items = G.items_get_items(listid)
    G.pprint(items)

    # items = G.items_get_items_filtered(listid=listid, fieldname='start_automation', fieldvalue='Yes')
    # G.pprint(items)
    # itemid = '1'
    # fields = {
    #     'automation_status':'Pending'
    # }
    # r = G.items_update_item(listid, itemid, field_dictionary=fields)
    # G.pprint(r)
    import random

    # Create Test Records
    num1 = random.randrange(10000000,99999999,1)
    num2 = random.randrange(10000000,99999999,1)
    records = [
        {
            'fields': {
                'Title': 'Test Record '+str(num1),
                'new_fpp_gcas': str(num1),
                'new_fpp_revision':'001',
                'is_new_fpp_in_controlled_release':'No',
                'old_fpp_gcas':'87777777',
                'old_fpp_revision':'002',
                'is_old_fpp_in_controlled_release':'No',
                'category_id':'April Fresh',
                'change_request_id':'April Fresh',
                'change_request_department':'MBC',
                'start_automation':'No',
            }
        },
        {
            'fields': {
                'Title': 'Test Record '+str(num2),
                'new_fpp_gcas': str(num2),
                'new_fpp_revision':'001',
                'is_new_fpp_in_controlled_release':'No',
                'old_fpp_gcas':'87777777',
                'old_fpp_revision':'002',
                'is_old_fpp_in_controlled_release':'No',
                'category_id':'April Fresh',
                'change_request_id':'April Fresh',
                'change_request_department':'MBC',
                'start_automation':'yes',
            }
        },
    ]
    for record in records:
        G.items_create_item(listid, record)

