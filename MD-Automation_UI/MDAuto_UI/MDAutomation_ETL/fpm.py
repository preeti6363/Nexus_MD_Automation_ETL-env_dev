import json
import tempfile
from io import BytesIO, StringIO

import numpy as np
import os
import sys
import pandas as pd
import requests
from azure.storage.blob import BlobServiceClient
from requests.auth import HTTPBasicAuth
import time, datetime
import urllib3

#import jparser
from .jparser import *
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key

key = MD_Load_Key()

# Global Variables
ONLINE = True  # True will query API, False will not query API.  NOTE: Offline mode is primarily used for code development and debugging.


def get_blob(blob_name, container_name='test'):
    container_name = container_name
    #print(f'Fetching blob {blob_name} from container {container_name}...')
    account_url = f'https://{key.sa_account}.blob.core.windows.net'
    blob_service_client = BlobServiceClient(account_url=account_url,
                                            credential={"account_name": key.sa_account,
                                                        "account_key": key.sa_account_key})
    blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)

    blob_data = blob_client.download_blob()
    blob_stream = BytesIO()
    blob_data.readinto(blob_stream)
    blob_stream.seek(0)
    return blob_stream


def update_blob(blob_name, df, container='test'):
    container_name = container
    #print('Creating blob client for update_blob...')
    account_url = f'https://{key.sa_account}.blob.core.windows.net'
    blob_service_client = BlobServiceClient(account_url=account_url,
                                            credential={"account_name": key.sa_account,
                                                        "account_key": key.sa_account_key})
    blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
    #print('Converting df to in-memory format...')
    csv_buffer = StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_content = csv_buffer.getvalue()
    csv_buffer.close()
    #print('Updating...')
    blob_client.upload_blob(csv_content, overwrite=True)
    #print('Done.')


def check_blob_exists(container_name, blob_name):
    account_url = f'https://{key.sa_account}.blob.core.windows.net'
    blob_service_client = BlobServiceClient(account_url=account_url,
                                            credential={"account_name": key.sa_account,
                                                        "account_key": key.sa_account_key})

    # Get a blob client for the specified container and blob
    blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)

    # Check if the blob exists
    exists = blob_client.exists()

    print(f"Blob {'exists' if exists else 'does not exist'} in container '{container_name}'.")
    return exists


class FPM:
    # Constructor
    def __init__(self, environment, username, password, save_csv=False, save_json=False):
        # True: Save file to computer.  # False: Do not save to computer.
        self.save_json = save_json
        self.save_csv = save_csv
        self.root_path = os.path.dirname(os.path.abspath(__file__)) + '/'

        self.response_message_summary = []
        self.is_okay = True  # Set to false of any of the api repsonses are not okay.

        # Sets up logging directory & file.
        self.__username = username
        self.log(initiate=True)

        # Create's a temporary directory.
        # if not os.path.exists(self.root_path + 'temp'):
        #     os.mkdir(self.root_path + 'temp')

        if ONLINE:
            # Surpresses Requests Warnings
            urllib3.disable_warnings()

            if (environment == 'PROD'):
                self.url = 'https://azw-nxfpmwinsrv.cloud-pg.com/api'
            elif (environment == 'QA'):
                self.url = 'https://azw-nxfpmwinqa1.cloud-pg.com/api'
            elif (environment == 'DEV'):
                # self.url = 'https://azw-nxfpmwinsrv.cloud-pg.com/api'
                self.url = 'https://azw-nxfpmwind01.cloud-pg.com/api'
                #self.url = 'https://azw-nx-fdmdev01.int.pg.com/api'
            elif (environment == 'TEST'):
                # self.url = 'https://azw-nxfpmwinsrv.cloud-pg.com/api'
                self.url = 'https://azw-nxfpmwind01.cloud-pg.com/api'
                # self.url = 'https://azw-nx-fdmdev01.int.pg.com/api'
            elif (environment == 'CSV'):
                self.url = 'csv'
                return

            else:
                print('The environment you provided does match a valid envionrment of TEST or PROD.  You provided',
                      environment)
                print('The program is now terminating')
                quit()

            # Queries
            self.api_key = 'Bearer ' + self.login(username, password)
            print(self.api_key)
            # Globar Variables for Class that are used in constructing data.
            self.headers = {'Content-Type': 'application/json', 'Accept': 'application/json',
                            'Authorization': self.api_key}
            self.verify = False
        else:
            self.url = ''
            self.api_key = ''
            self.headers = ''

        # Structure for the Parts Dataframe.
        self.parts_headers = ''
        self.root_parent_name = ''
        self.root_parent_revision = ''
        self.root_parent_type = ''
        self.jp = jParser()

    # Saves a json repsonse to a file.
    def save_json_to_file(self, jsonfile, filename):
        #print(f'Running save_json_to_file for file {filename}...')
        temp_dir = tempfile.gettempdir()  # sys temp
        temp_file_path = os.path.join(temp_dir, f"{filename}.json")
        with open(temp_file_path, 'w') as temp_file:  # Open in text mode
            #print(f'Writing {filename} to {temp_file_path}...')
            json.dump(jsonfile, temp_file)
            #print(f'JSON saved in {temp_file_path}!')
        # if(self.save_json):
        #     path = self.root_path + 'temp/' + filename + '.json'
        #     with open(path,'w') as outfile:
        #         json.dump(jsonfile, outfile)

    # Loads a json file to variable.
    def load_from_file(self, filename):
        # path = self.root_path + 'temp/' + filename + '.json'
        # with open('temp/'+filename+'.json', "r") as read_file:
        #     jsonfile = json.load(read_file)
        # return jsonfile
        #print('load_from_file...')
        temp_dir = tempfile.gettempdir()  # sys temp
        #print('Reading from', temp_dir + '\\' + name_string + '.pickle', '...')
        with open(temp_dir + '\\' + filename + '.json', 'rb') as read_file:
            jsonfile = json.load(read_file)
            return jsonfile

    # Method to peform get requests.  Includes additional logging functionality.
    def query_api(self, request_type='post', url=None, headers=None, data=None, json=None):

        if (request_type.lower() == 'post'):
            if data == None:
                r = requests.post(url=url, headers=headers, verify=self.verify)
            else:
                r = requests.post(url=url, headers=headers, data=data, verify=False)
        elif (request_type.lower() == 'get'):

            if data == None:
                r = requests.get(url=url, headers=headers, verify=self.verify)
            else:
                r = requests.get(url=url, headers=headers, data=data, verify=self.verify)
        elif (request_type.lower() == 'delete'):
            r = requests.delete(url=url, headers=headers, verify=self.verify, json=json)
        self.log(url=url, response=str(r))
        if r.ok:
            message = ''
        else:
            message = r.text
            self.is_okay = False

        response_message_dictionary = {
            'response': r,
            'url': url,
            'error_message': message
        }
        #print('message' ,response_message_dictionary)
        self.response_message_summary.append(response_message_dictionary)

        return r

    # 1.1: FP Manager Log in.  Returns authentication key.
    def login(self, username, password):
        if ONLINE:
            print('\nLogging Into FP Manager...')

            un = username
            pw = password

            headers = {'Content-Type': 'application/json'}
            url = self.url + '/users/login'
            body = '{"domain":"na.pg.com","username":"' + un + '","password":"' + pw + '"}'

            r = self.query_api(request_type='post', url=url, headers=headers, data=body)
            key = r.text
            key = key.replace('"', "")
            return key
        else:
            return ''

    # 1.2 Logout
    def logout(self):
        if ONLINE:
            print('\nLogging Out of FP Manager....   NOTE: 204 Response means successful log out.')
            headers = self.headers
            url = self.url + '/users/logout'
            r = self.query_api(request_type='post', url=url, headers=headers)

    # 1.3 User Information
    def user_information(self):
        if ONLINE:
            print('\nQuerying user_information...')
            url = self.url + '/users/userinfo'
            r = requests.get(url=url, headers=self.headers, verify=False)
            self.log(url=url, response=str(r))
            # print(r)
            return r.json()

    # 2.1 Get Finished Product Groups
    def get_finished_product_groups(self):
        # print('\nFetching Finished Product Groups.')
        headers = {'Authorization': self.api_key}
        url = self.url + '/groups/finishedproduct'
        r = self.query_api(request_type='get', url=url, headers=headers)
        # r = requests.get(url=url,headers=headers,verify=self.verify)
        # self.log(url=url,response=str(r))
        # print(r)
        return r.json()

    # 3.1 Get Finished Products.  Fetches the finished products for a given FPM group and returns the JSON.
    def get_finished_products(self, finished_product_group):
        # print('\nFetching Finished Products for group',finished_product_group)
        finished_product_group = finished_product_group.replace(' ', '%20')
        headers = {'Authorization': self.api_key}
        url = self.url + '/finishedproducts?group=' + finished_product_group
        r = self.query_api(request_type='get', url=url, headers=headers)
        # r = requests.get(url=url,headers=headers,verify=True)
        # self.log(url=url,response=str(r))
        # print(r)
        return r.json()

    # 3.? Delete Finished Product
    def delete_finished_product(self, finished_product_id):
        # print('\nDeleting Finished Product',finished_product_id)
        headers = {'Authorization': self.api_key, 'Content-Type': 'application/json'}
        url = self.url + '/finishedproducts/' + finished_product_id
        # print('url:',url)
        self.query_api(request_type='delete', url=url, headers=headers,
                       json=json.dumps({'reason': 'Automated Data Clean Up'}))
        # r = requests.delete(url=url,headers=headers,verify=self.verify,json=json.dumps({'reason':'Automated Data Clean Up'}))
        # self.log(url=url,response=str(r))
        # print(r)

    # 7.1 Get Formulas
    def get_formulas_bom(self, name, revision, etype):

        jbp = jBomParser()

        parts_headers = ['PARENT_NAME', 'PARENT_REVISION', 'PARENT_TYPE', 'NAME', 'REVISION', 'TYPE', 'SAP_TYPE',
                         'DESCRIPTION', 'SAP_DESCRIPTION', 'DEV_COMMENTS', 'SOURCE_FILE']
        df_parts = pd.DataFrame(columns=parts_headers)

        # Fetch JSON via FPM.  NOTE: For pgFormulatedProduct, this needs to be fetched from the specification api evaluating ingredients instead of the formula API.  NOTE: When FPM 4.0 release, then one can just use the Formula API.

        if (etype == 'pgFormulatedProduct'):
            url = self.url + '/specifications/' + str(name) + ',' + str(revision) + ',' + etype
            #print('\nQuerying6...  '+url)
            r = self.query_api(request_type='get', url=url, headers=self.headers)
            # r = requests.get(url=url, headers=self.headers,verify=False)
            # self.log(url=url,response=str(r),name=str(name),revision=str(revision),)
            # print(r)
            jdata = r.json()
            if (revision == ''):
                revision = jdata['revision']
            filename = str(name) + '.' + str(revision) + ' specifications'
            self.save_json_to_file(jdata, filename)
        else:
            if ONLINE:
                url = self.url + '/formulas/' + str(name) + ',' + str(revision) + ',' + etype
                #print('\nQuerying8...  '+url)
                r = self.query_api(request_type='get', url=url, headers=self.headers)
                # r = requests.get(url=url, headers=self.headers,verify=False)
                # self.log(url=url,response=str(r),name=str(name),revision=str(revision),)
                # print(r)
                jdata = r.json()
                if (revision == ''):
                    revision = jdata['revision']
                filename = str(name) + '.' + str(revision) + ' formulas'
                self.save_json_to_file(jdata, filename)
            else:
                jdata = self.load_from_file(filename)

        df = jbp.explode_bom(jdata)

        parent_name = jdata['identifier']
        parent_revision = jdata['revision']
        parent_type = jdata['type']

        df_parts = pd.DataFrame(columns=parts_headers)

        # df = jbp.explode_bom(jdata)

        df.drop_duplicates(keep='first', inplace=True)
        df = df.sort_values('NAME')
        df.reset_index(drop=True, inplace=True)

        # Add in parent information to build out dataframe.
        df_parts = df_parts._append(df)
        df_parts['PARENT_NAME'] = parent_name
        df_parts['PARENT_REVISION'] = parent_revision
        df_parts['PARENT_TYPE'] = parent_type
        df_parts = df_parts[parts_headers]

        # Setting up data for recursive bom exlposion, as additional queries need to be made to fetch all of the data.
        sub_bom_type_list = ['Formulation Part', 'pgFormulatedProduct']
        df_for_query = df_parts[
            df_parts['TYPE'].isin(sub_bom_type_list) & ~df['NAME'].isin(df_parts['PARENT_NAME'].to_list())]
        for index, row in df_for_query.iterrows():
            # print(row['NAME'])
            df1 = self.get_formulas_bom(row['NAME'], str(row['REVISION']), row['TYPE'])
            df_parts = df_parts._append(df1)

        df.drop_duplicates(keep='first', inplace=True)
        df = df.sort_values('NAME')
        df.reset_index(drop=True, inplace=True)

        df_parts = df_parts._append(df)

        df_parts.drop_duplicates(subset=['NAME', 'REVISION', 'TYPE'], keep='first', inplace=True)
        df_parts = df_parts.sort_values('NAME')
        df_parts.reset_index(drop=True, inplace=True)
        df_parts = df_parts[parts_headers]

        return (df_parts)

    # 8.1 Get Populated Speification  NOTE: 2020/11/17 Work in progress...
    def get_populated_specification(self, name, revision, etype):
        # print('Getting Populated Specification for',name,revision,etype)
        # Parase of list of dictionaries which hold key-values pairs, and converts them to a dictionary.
        part_headers = ['NAME', 'REVISION', 'TYPE', 'STATUS', 'DESCRIPTION', 'SAP_DESCRIPTION', 'SAP_TYPE',
                        'COMPONENT_EQUIVALENTS']
        data = [[name, revision, etype, '', '', '', '', '']]
        df_part = pd.DataFrame(data, columns=part_headers)

        if etype == "pgCustomerUnitPart":
            print("empty not com", etype)
            return  {
                        'df_part': df_part,
                        'df_specs': pd.DataFrame(),
                        'df_plants': pd.DataFrame(),
                        'df_methods': pd.DataFrame(),
                        'df_componentEquivalents': pd.DataFrame(),
                    }

        else:
            def parse_key_values_pairs_to_dict(pairs):
                d = {}
                for pair in pairs:
                    key = pair['key']
                    value = pair['value']
                    d[key] = value
                return d

            # Parse list of dictionaries into a pandas dataframe.  Primarily used for plants.
            def parse_list_of_dictionaries_to_dataframe(dictionary_list):
                df = pd.DataFrame()
                for dictionary in dictionary_list:
                    cols = []
                    data = []
                    for key in dictionary:
                        cols.append(key)
                        data.append(dictionary[key])
                    df1 = pd.DataFrame([data], columns=cols)
                    df = df._append(df1)
                df.reset_index(drop=True, inplace=True)
                return df

            # Addes leading zeros if they are missing, and stores as string vs number.
            def format_revision(revision):
                r = revision
                if (len(r) == 1):
                    r = '00' + str(r)
                if (len(r) == 2):
                    r = '0' + str(r)
                return str(r)

            # Format Plant Authorization to be TRUE or FALSE
            def format_plant_auth(value):
                # This doesn't work if ONLINE=False
                if (value == 'Yes'):
                    return 'TRUE'
                elif (value == 'No'):
                    return 'FALSE'

            part_headers = ['NAME', 'REVISION', 'TYPE', 'STATUS', 'DESCRIPTION', 'SAP_DESCRIPTION', 'SAP_TYPE',
                            'COMPONENT_EQUIVALENTS']
            data = [[name, revision, etype, '', '', '', '', '']]
            df_part = pd.DataFrame(data, columns=part_headers)

            # Fetch JSON via FPM.
            if ONLINE:
                url = self.url + '/specifications/' + str(name) + ',' + str(revision) + ',' + etype
                #print('\nQuerying...  '+url)
                r = self.query_api(request_type='get', url=url, headers=self.headers)

                # If record cannot be found, return empty dataframes but return the part with the info passed to this method.
                if ('400' in str(r)):
                    return {
                        'df_part': df_part,
                        'df_specs': pd.DataFrame(),
                        'df_plants': pd.DataFrame(),
                        'df_methods': pd.DataFrame(),
                        'df_componentEquivalents': pd.DataFrame(),
                    }
                else:
                    jdata = r.json()
                    if (revision == ''):
                        revision = jdata['revision']
                    filename = str(name) + '.' + str(revision) + ' specficiations'
                    self.save_json_to_file(jdata, filename)
            else:
                jdata = self.load_from_file(filename)

            # Create df_part.
            basic_elements = parse_key_values_pairs_to_dict(jdata['basicElements'])

            description = jdata['description']
            sap_description = basic_elements['SapDescription']
            sap_type = basic_elements['SapType']
            status = basic_elements['Status']
            component_equivalents = jdata['componentEquivalents']
            alternates = jdata['alternates']
            try:
                defined_materials = jdata['definedMaterials']
            except:
                pass

            # Parsing Product Catagory Platform field.  NOTE: can appear as muliple enteries with the same key in extendedElements within the FPM JSON.
            product_category_platform = []
            for item in jdata['extendedElements']:
                if 'ProductCategoryPlatforms/ProductCategoryPlatform' in item['key']:
                    product_category_platform.append(item['value'])

            try:
                segment = jdata['ownership']['productHierarchy']['segment']
            except KeyError:
                segment = ''
                pass
            try:
                brand = jdata['ownership']['productHierarchy']['brands'][
                    0]  # NOTE: This is a single selection field in Enovia.
            except:
                brand = ''

            part_headers = ['NAME', 'REVISION', 'TYPE', 'STATUS', 'DESCRIPTION', 'SAP_DESCRIPTION', 'SAP_TYPE',
                            'COMPONENT_EQUIVALENTS', 'PRODUCT_CATEGORY_PLATFORM', 'SEGMENT', 'BRAND']
            data = [[name, str(revision), etype, status, description, sap_description, sap_type, component_equivalents,
                     product_category_platform, segment, brand]]
            df_part = pd.DataFrame(data, columns=part_headers)

            # Create df_plants
            df_plants = parse_list_of_dictionaries_to_dataframe(jdata['plants'])
            df_plants['NAME'] = name
            df_plants['REVISION'] = revision
            df_plants['TYPE'] = etype
            df_plants.rename(columns={'name': 'PLANT_NAME'}, inplace=True)
            df_plants.rename(columns={'code': 'PLANT_CODE'}, inplace=True)
            df_plants.rename(columns={'authorizedToProduce': 'AUTHORIZED_TO_PRODUCE'}, inplace=True)
            df_plants.rename(columns={'authorizedToUse': 'AUTHORIZED_TO_USE'}, inplace=True)
            df_plants.rename(columns={'authorized': 'AUTHORIZED'}, inplace=True)
            df_plants.rename(columns={'activated': 'ACTIVATED'}, inplace=True)

            # print(df_plants)
            if (df_plants.shape[0] > 0):
                df_plants[['AUTHORIZED_TO_PRODUCE', 'AUTHORIZED_TO_USE', 'AUTHORIZED', 'ACTIVATED']] = df_plants[
                    ['AUTHORIZED_TO_PRODUCE', 'AUTHORIZED_TO_USE', 'AUTHORIZED', 'ACTIVATED']].replace('Yes', 'TRUE')
                df_plants[['AUTHORIZED_TO_PRODUCE', 'AUTHORIZED_TO_USE', 'AUTHORIZED', 'ACTIVATED']] = df_plants[
                    ['AUTHORIZED_TO_PRODUCE', 'AUTHORIZED_TO_USE', 'AUTHORIZED', 'ACTIVATED']].replace('No', 'FALSE')

            # Create df_specs
            jsp = jSpecParser()
            spec_dictionary = jsp.parse_spec(jdata)
            df_specs = spec_dictionary['df_specs']
            df_methods = spec_dictionary['df_methods']

            # Create df_componentEquivalents
            component_equivalents_headers = ['PART_NAME', 'PART_REVISION', 'PART_TYPE', 'COMPONENT_EQUIVALENT',
                                             'EQUIVALENT_NAME', 'EQUIVALENT_CODE', 'NAME', 'REVISION', 'STATE', 'PQR_NAME',
                                             'PQR_STATE', 'PQR_PLANT_NAME', 'PQR_PLANT_CODE',
                                             'PQR_PLANT_AUTHORIZED_TO_PRODUCE', 'PQR_PLANT_AUTHORIZED_TO_USE',
                                             'PQR_PLANT_AUTHORIZED', 'PQR_PLANT_ACTIVATED']
            df_componentEquivalents = pd.DataFrame(columns=component_equivalents_headers)

            components = ['manufacturers', 'suppliers', 'equivalentParts']
            for component in components:

                # Only process if there is data.
                if (len(jdata['componentEquivalents'][component]) > 0):
                    for d in jdata['componentEquivalents'][component]:
                        if (component == 'manufacturers'):
                            equivalentName = d['manufacturerName']
                            equivalentCode = d['manufacturerCode']
                        elif (component == 'suppliers'):
                            equivalentName = d['supplierName']
                            equivalentCode = d['supplierCode']
                        elif (component == 'equivalentParts'):
                            print(
                                "NOTE: This portion of the code still needs to be developed for equivalentParts.  Need example to complete this portion of the code.")
                        else:
                            equivalentName = ''
                            equivalentCode = ''

                        e_name = d['name']
                        e_revision = format_revision(d['revision'])
                        e_state = d['state']

                        # Loop thru pqrs
                        for pqr in d['pqRs']:
                            pqr_name = pqr['name']
                            pqr_state = pqr['state']

                            # Loop thru plants
                            for plant in pqr['plants']:
                                pqr_plant_name = plant['name']
                                pqr_plant_code = plant['code']
                                pqr_plant_authorizedToProduce = format_plant_auth(plant['authorizedToProduce'])
                                pqr_plant_authorizedToUse = format_plant_auth(plant['authorizedToUse'])
                                pqr_plant_authorized = format_plant_auth(plant['authorized'])
                                pqr_plant_activated = format_plant_auth(plant['activated'])

                                data = [name, revision, etype, component, equivalentName, equivalentCode, e_name,
                                        e_revision, e_state, pqr_name, pqr_state, pqr_plant_name, pqr_plant_code,
                                        pqr_plant_authorizedToProduce, pqr_plant_authorizedToUse, pqr_plant_authorized,
                                        pqr_plant_activated]

                                df1 = pd.DataFrame([data], columns=component_equivalents_headers)
                                df_componentEquivalents = df_componentEquivalents._append(df1)

            df_componentEquivalents.reset_index(drop=True, inplace=True)

            # Fetch Alternate Information if it exists.  NOTE: This is a recursive methods, as the all the data assocaited with the alternate is required.  NOTE: Alternates are primarily associated with Raw Material Parts.
            if alternates:  # NOTE: Empty Dictionaries return false, non-empth dictionaries return true.
                for alternate in alternates:
                    dictionary_alternates_df = self.get_populated_specification(alternate['name'], alternate['revision'],
                                                                                alternate['type'])
                    df_part = df_part._append(dictionary_alternates_df['df_part'])
                    df_specs = df_specs._append(dictionary_alternates_df['df_specs'])
                    df_plants = df_plants._append(dictionary_alternates_df['df_plants'])
                    df_methods = df_methods._append(dictionary_alternates_df['df_methods'])
                    df_componentEquivalents = df_componentEquivalents._append(
                        dictionary_alternates_df['df_componentEquivalents'])

            # Fetches Defined Materials if it exists.  NOTE: A defined material is the recoding of a formulation parts as a raw material.
            # NOTE: dfinedMaterials dictionary key is not present in non-formulation part json repsones.  Therefore this is set up on a try accept.
            try:
                if defined_materials:
                    for defined_material in defined_materials:  # NOTE: Empty Lists return false, non-empth dictionaries return true.
                        dictionary_defined_materials_df = self.get_populated_specification(defined_material['identifier'],
                                                                                           defined_material['revision'],
                                                                                           defined_material['type'])
                        df_part = df_part._append(dictionary_defined_materials_df['df_part'])
                        df_specs = df_specs._append(dictionary_defined_materials_df['df_specs'])
                        df_plants = df_plants._append(dictionary_defined_materials_df['df_plants'])
                        df_methods = df_methods._append(dictionary_defined_materials_df['df_methods'])
                        df_componentEquivalents = df_componentEquivalents._append(
                            dictionary_defined_materials_df['df_componentEquivalents'])
            except:
                pass

            # Includes alternates * Defined Materials
            return {
                'df_part': df_part,
                'df_specs': df_specs,
                'df_plants': df_plants,
                'df_methods': df_methods,
                'df_componentEquivalents': df_componentEquivalents,
                'data': r.json()
            }

    # 8.1 Get Populated Speification  NOTE: 2020/11/17 Work in progress...
    def get_populated_specification_bom(self, name, revision, etype):
        print('name' ,name)
        print('revision', revision)
        print('etype', etype)
        jbp = jBomParser()

        def get_part_info(data):
            headers = ['NAME', 'REVISION', 'TYPE']
            name = data['name']
            try:
                parent_name = jdata['name']
            except:
                parent_name = jdata['identifier']
            # print('dict')

        # Fetch JSON via FPM.
        filename = str(name) + '.' + str(revision) + ' specficiations'
        if ONLINE:
            url = self.url + '/specifications/' + str(name) + ',' + str(revision) + ',' + etype
            #print('\nQuerying2...  '+url)
            r = self.query_api(request_type='get', url=url, headers=self.headers)
            jdata = r.json()
            self.save_json_to_file(jdata, filename)
        else:
            jdata = self.load_from_file(filename)

        if not self.is_okay:
            return self.response_message_summary

        # Initialize Empty DataFrames to Hold Data.  NOTE: These dataframes get returned as an output of this method.

        parts_headers = ['PARENT_NAME', 'PARENT_REVISION', 'PARENT_TYPE', 'NAME', 'REVISION', 'TYPE', 'DESCRIPTION',
                         'SAP_DESCRIPTION', 'DEV_COMMENTS', 'SOURCE_FILE']
        if etype == "pgCustomerUnitPart":
            print("empty not com", etype)
            return pd.DataFrame(columns=parts_headers)

        else:
            jbp = jBomParser()

            def get_part_info(data):
                headers = ['NAME', 'REVISION', 'TYPE']
                name = data['name']
                try:
                    parent_name = jdata['name']
                except:
                    parent_name = jdata['identifier']
                # print('dict')

            # Fetch JSON via FPM.
            filename = str(name) + '.' + str(revision) + ' specficiations'
            if ONLINE:
                url = self.url + '/specifications/' + str(name) + ',' + str(revision) + ',' + etype
                #print('\nQuerying2...  '+url)
                r = self.query_api(request_type='get', url=url, headers=self.headers)
                # r = requests.get(url=url, headers=self.headers,verify=False)
                # self.log(url=url,response=str(r),name=str(name),revision=str(revision),)
                # print(r)
                jdata = r.json()
                self.save_json_to_file(jdata, filename)
            else:
                jdata = self.load_from_file(filename)

            if not self.is_okay:
                return self.response_message_summary

            # Initialize Empty DataFrames to Hold Data.  NOTE: These dataframes get returned as an output of this method.

            parent_name = jdata['identifier']
            parent_revision = str(jdata['revision'])
            parent_type = jdata['type']

            df_parts = pd.DataFrame(columns=parts_headers)
            df = jbp.explode_bom(jdata)

            df.drop_duplicates(keep='first', inplace=True)
            df = df.sort_values('NAME')
            df.reset_index(drop=True, inplace=True)

            # print(df)

            # Add in parent information to build out dataframe.
            df_parts = df_parts._append(df)
            df_parts['PARENT_NAME'] = parent_name
            df_parts['PARENT_REVISION'] = parent_revision
            df_parts['PARENT_TYPE'] = parent_type
            df_parts = df_parts[parts_headers]

            # Setting up data for recursive bom exlposion, as additional queries need to be made to fetch all of the data.
            sub_bom_type_list = ['Finished Product Part', 'Packaging Assembly Part', 'pgAssembledProductPart',
                                 'Formulation Part', 'pgFormulatedProduct']
            df_for_query = df_parts[
                df_parts['TYPE'].isin(sub_bom_type_list) & ~df['NAME'].isin(df_parts['PARENT_NAME'].to_list())]
            # print(df_for_query)
            for index, row in df_for_query.iterrows():
                # print(row['NAME'])
                if (row['TYPE'] == 'Formulation Part' or row['TYPE'] == 'pgFormulatedProduct'):
                    df1 = self.get_formulas_bom(row['NAME'], str(row['REVISION']), row['TYPE'])
                else:
                    df1 = self.get_populated_specification_bom(row['NAME'], str(row['REVISION']), row['TYPE'])
                df_parts = df_parts._append(df1)

            df_parts = df_parts[parts_headers]

            return (df_parts)


    # The master method used to query the data.  Holds the business logic.
    def query(self, name, revision, etype):

        if (self.url == 'csv'):
            # Load data from CSV files
            parts_stream = get_blob('df_parts.csv')
            df_parts = pd.read_csv(parts_stream, dtype=str)

            specs_stream = get_blob('df_specs.csv')
            df_specs = pd.read_csv(specs_stream,
                                   dtype={
                                       'NAME': str,
                                       'REVISION': str,
                                       'NO': str,
                                       # 'TEST_METHOD_NAME':str,
                                       'SAMPLING': str,
                                       'PLANT_TESTING_RETESTING': str,
                                       'LOWER_SPECIFICATION_LIMIT': str,
                                       'LOWER_ROUTINE_RELEASE_LIMIT': str,
                                       'LOWER_TARGET': str,
                                       'TARGET': str,
                                       'UPPER_TARGET': str,
                                       'UPPER_ROUTINE_RELEASE_LIMIT': str,
                                       'UPPER_SPECIFICATION_LIMIT': str,
                                       'REPORT_TO_NEAREST': str,
                                       'REFERENCE_NAME': str,
                                       'REFERENCE_REVISION': str,
                                   },
                                   converters={
                                       "TEST_METHOD_NAME": lambda x: x.strip("[']").split("', '"),
                                       "METHODS": lambda x: x.strip("[']").split("', '"),
                                       "TEST_METHOD_REFERENCE_DOCUMENT_NAME": lambda x: x.strip("[']").split("', '"),
                                       "TEST_GROUP": lambda x: x.strip("[']").split("', '"),
                                   }

                                   )
            methods_stream = get_blob('df_methods.csv')
            # df_methods = pd.read_csv(self.root_path + 'test/df_methods.csv',
            df_methods = pd.read_csv(methods_stream,
                                     dtype={
                                         'NAME': str,
                                         'REVISION': str,
                                         'TEST_METHOD_NAME': str,
                                         'TEST_METHOD_REVISION': str,
                                     }
                                     )
            plants_stream = get_blob('df_plants.csv')
            df_plants = pd.read_csv(plants_stream, dtype=str)
            # df_plants = pd.read_csv(self.root_path + 'test/df_plants.csv', dtype=str)
            componentEquivalents_stream = get_blob('df_componentEquivalents.csv')
            df_componentEquivalents = pd.read_csv(componentEquivalents_stream, dtype=str)
            # df_componentEquivalents = pd.read_csv(self.root_path + 'test/df_componentEquivalents.csv', dtype=str)

            # Replace NAN values with blanks.
            df_parts = df_parts.replace(np.nan, '', regex=True)
            df_specs = df_specs.replace(np.nan, '', regex=True)
            df_methods = df_methods.replace(np.nan, '', regex=True)
            df_plants = df_plants.replace(np.nan, '', regex=True)
            df_componentEquivalents = df_componentEquivalents.replace(np.nan, '', regex=True)

            return {
                'df_parts': df_parts,
                'df_specs': df_specs,
                'df_methods': df_methods,
                'df_plants': df_plants,
                'df_componentEquivalents': df_componentEquivalents
            }

        # Get all parts.  e.g. Explode BOM.
        df_parts = self.get_populated_specification_bom(name, revision, etype)

        if not self.is_okay:
            return self.response_message_summary

        # Clean up df_parts
        del df_parts['PARENT_NAME']
        del df_parts['PARENT_REVISION']
        del df_parts['PARENT_TYPE']

        # Replace nan values with blank.
        df_parts = df_parts.fillna('')
        df_parts = df_parts.replace(np.nan, '', regex=True)

        # Remove records of the following types:
        df_parts = df_parts[df_parts['TYPE'] != '']
        df_parts = df_parts[df_parts['TYPE'] != 'Formulation Phase']
        df_parts = df_parts[df_parts['TYPE'] != 'pgPhase']
        df_parts = df_parts[df_parts['TYPE'] != 'Formulation Process']

        df_parts.drop_duplicates(subset=['NAME', 'REVISION', 'TYPE'], keep='first', inplace=True)
        df_parts = df_parts.sort_values('NAME')
        df_parts.reset_index(drop=True, inplace=True)

        df_parts['ROOT_PARENT_NAME'] = name
        df_parts['ROOT_PARENT_REVISION'] = revision
        df_parts['ROOT_PARENT_TYPE'] = etype

        # Fetch information for each part.
        df_parts2 = pd.DataFrame()
        df_specs = pd.DataFrame()
        df_methods = pd.DataFrame()
        df_plants = pd.DataFrame()
        df_componentEquivalents = pd.DataFrame()

        # Loop through parts, and build out the data.
        for index, row in df_parts.iterrows():
            d = self.get_populated_specification(row['NAME'], row['REVISION'], row['TYPE'])
            df_parts2 = df_parts2._append(d['df_part'])  # Adds in the mete data for the part.
            df_specs = df_specs._append(d['df_specs'])
            df_methods = df_methods._append(d['df_methods'])
            df_plants = df_plants._append(d['df_plants'])
            df_componentEquivalents = df_componentEquivalents._append(d['df_componentEquivalents'])

        # # Debug Script NOTE: Losing 98684210 in the for loop above.
        # for index,row in df_parts2.iterrows():
        #     if(row['NAME']=='98684210'):
        #         print('FOUND IT')
        #         print(df_parts2)
        #         quit()

        df_parts2.reset_index(drop=True, inplace=True)
        df_specs.reset_index(drop=True, inplace=True)
        df_methods.reset_index(drop=True, inplace=True)
        df_plants.reset_index(drop=True, inplace=True)
        df_componentEquivalents.reset_index(drop=True, inplace=True)

        # Update df_methods with SAP_Description and Discription information.
        df_methods['TEST_METHOD_DESCRIPTION'] = ''
        df_methods['TEST_METHOD_SAP_DESCRIPTION'] = ''
        df_methods['TEST_METHOD_TYPE'] = ''
        df_methods['TEST_METHOD_SAP_TYPE'] = ''
        df_methods['TEST_METHOD_STATUS'] = ''

        # print(df_methods)

        df_methods_for_query = df_methods[['TEST_METHOD_NAME', 'TEST_METHOD_REVISION']]
        df_methods_for_query.drop_duplicates(keep='first', inplace=True)
        df_methods_for_query.reset_index(drop=True, inplace=True)

        for index, row in df_methods_for_query.iterrows():
            d = self.get_populated_specification(row['TEST_METHOD_NAME'], row['TEST_METHOD_REVISION'],
                                                 'Test Method Specification')
            if (d['df_part'].shape[0] > 0):
                description = d['df_part'].iloc[0]['DESCRIPTION']
                sap_description = d['df_part'].iloc[0]['SAP_DESCRIPTION']
                status = d['df_part'].iloc[0]['STATUS']
                sap_type = d['df_part'].iloc[0]['SAP_TYPE']
                tm_type = d['df_part'].iloc[0]['TYPE']
            else:
                description = '***NOT FOUND***'
                sap_description = '***NOT FOUND***'
                status = '***NOT FOUND***'
                sap_type = '***NOT FOUND***'
                tm_type = '***NOT FOUND***'
            df_methods.loc[
                df_methods['TEST_METHOD_NAME'] == row['TEST_METHOD_NAME'], 'TEST_METHOD_DESCRIPTION'] = description
            df_methods.loc[df_methods['TEST_METHOD_NAME'] == row[
                'TEST_METHOD_NAME'], 'TEST_METHOD_SAP_DESCRIPTION'] = sap_description
            df_methods.loc[df_methods['TEST_METHOD_NAME'] == row['TEST_METHOD_NAME'], 'TEST_METHOD_STATUS'] = status
            df_methods.loc[df_methods['TEST_METHOD_NAME'] == row['TEST_METHOD_NAME'], 'TEST_METHOD_SAP_TYPE'] = sap_type
            df_methods.loc[df_methods['TEST_METHOD_NAME'] == row['TEST_METHOD_NAME'], 'TEST_METHOD_TYPE'] = tm_type

        # print(df_parts2)
        # print(df_specs)
        # print(df_methods)
        # print(df_plants)
        # print(df_componentEquivalents)

        # If flag is set to True, then save the data to csv in the respective folder based on the GCAS.
        if (self.save_csv):
            # Create's a temporary directory.
            # path = self.root_path + 'temp/' + str(name) + '/'
            # if not os.path.exists(path):
            #     os.mkdir(path)

            # Drop COMPONENT_EQUIVALENTS from df_parts2 as it does not reload well in to excel.  This cretes a problem when loding the csv into Excel, where people often use this appraoch to verify data.
            df_parts3 = df_parts2.drop('COMPONENT_EQUIVALENTS', 1)

            df_parts3.to_csv(path + 'df_parts.csv', index=False)
            df_specs.to_csv(path + 'df_specs.csv', index=False)
            df_methods.to_csv(path + 'df_methods.csv', index=False)
            df_plants.to_csv(path + 'df_plants.csv', index=False)
            df_componentEquivalents.to_csv(path + 'df_componentEquivalents.csv', index=False)

            update_blob('df_parts.csv', df_parts3)
            update_blob('df_specs.csv', df_specs)
            update_blob('df_methods.csv', df_methods)
            update_blob('df_plants.csv', df_plants)
            update_blob('df_componentEquivalents.csv', df_componentEquivalents)

            # Also saves at the root temp directory, for use with power bi.
            # path = self.root_path + 'temp/'
            temp_dir = tempfile.gettempdir()
            filename = 'your_temp_file_name_here.csv'  # Example filename, adjust as needed
            path = f'{temp_dir}/{filename}/'
            df_parts2.to_csv(path + 'df_parts.csv', index=False)
            df_specs.to_csv(path + 'df_specs.csv', index=False)
            df_methods.to_csv(path + 'df_methods.csv', index=False)
            df_plants.to_csv(path + 'df_plants.csv', index=False)
            df_componentEquivalents.to_csv(path + 'df_componentEquivalents.csv', index=False)

        # print(df_parts2)
        # print(df_specs)
        # print(df_methods)
        # print(df_plants)
        # print(df_componentEquivalents)

        return {
            'df_parts': df_parts2,
            'df_specs': df_specs,
            'df_methods': df_methods,
            'df_plants': df_plants,
            'df_componentEquivalents': df_componentEquivalents
        }

    # Logging method
    def log(self, initiate=False, url='', name='', revision='', response=''):
        # Initialized Variables
        # path = self.root_path + 'logs'
        filename = 'fpm.log'
        # pathfile = path + '/' + filename

        # Log File Structure:
        cols = ['TIME_STAMP', 'USERNAME', 'API_CALL', 'NAME', 'REVISION', 'RESPONSE']
        df = pd.DataFrame(columns=cols)

        # Initiate the log file.  1) Creates if it does not exists. 2) Removes any data that is older than 3 days.
        if initiate:
            #     # Create path if it does not yet exist.
            #     if not os.path.exists(path):
            #         os.mkdir(path)

            # if not os.path.exists(pathfile):
            # Create ititial log file.
            # df.to_csv(pathfile,index=False)
            if check_blob_exists(container_name='log', blob_name=filename):
                update_blob(filename, df, container='log')

            # Remove entries past date threshold (days)
            dt = 30
            # df = pd.read_csv(pathfile,dtype=str)
            stream = get_blob(filename, container_name='log')
            df = pd.read_csv(stream, dtype=str)
            retention_time = (datetime.datetime.now() - datetime.timedelta(days=dt)).strftime('%Y-%m-%d %H:%M:%S')
            df = df[df['TIME_STAMP'] > retention_time]
            # df.to_csv(pathfile,index=False)
            update_blob(filename, df, container='log')


        else:
            # Create record for logging.
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            data = [timestamp, str(self.__username), str(url), str(name), str(revision), str(response)]
            df = pd.DataFrame([data], columns=cols)
            stream = get_blob(filename, container_name='log')
            base_df = pd.read_csv(stream, dtype=str)
            result_df = pd.concat([base_df, df])
            # df.to_csv(pathfile,index=False,header=False,mode='a' )
            update_blob(filename, result_df, container='log')