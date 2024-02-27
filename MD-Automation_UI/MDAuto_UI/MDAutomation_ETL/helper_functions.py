import tempfile

import cx_Oracle
import numpy as np
import pandas as pd
import pickle
import re
import sys
import io
import os
from datetime import datetime
# from .Site_Info import Site_Info
import sqlalchemy as sa
from sqlalchemy import exc
from sqlalchemy import create_engine
# from .MD_Load_Key import MD_Load_Key
# from MDAutomation_ETL import Site_Info, MD_Load_Key
from collections import Counter
from fuzzywuzzy import process
from fuzzywuzzy import fuzz
import uuid
from pathlib import Path
import requests
from io import BytesIO, StringIO
import itertools
from MDAutomation_ETL.Extraction_Verification import Extraction_Verification
# from MDAutomation_ETL.Testing import Testing
from MDAutomation_ETL.Site_Info import Site_Info
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key
import requests
from azure.storage.blob import BlobServiceClient, BlobClient, generate_blob_sas, BlobSasPermissions
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, BlobClient, ContentSettings

site_info = Site_Info()
key = MD_Load_Key()  # add to security and path

# site_info = Site_Info.Site_Info()
# key = MD_Load_Key.MD_Load_Key()
# test = Testing(help, key)
ev = Extraction_Verification(help, site_info, key)


class helper_functions:
    def __init__(self):
        self.site_info = site_info
        self.key = key
        self.where = 'WHERE rownum < 10000'

    def spec_id_mods(self, application, test_group, product_gcas, sitecode):
        test_group = test_group.upper()
        application = application.upper()
        # if application.contains("RECONTROL", flags=re.IGNORECASE, regex=True) == True | test_group.contains("BULK RECONTROL", flags=re.IGNORECASE, regex=True) == True:
        if "RECONTROL REUSE" in application or "BULK RECONTROL" in test_group or 'aged product' in test_group.lower():
            return (product_gcas + "_Common_AP_" + sitecode)  # change to AP?
        elif "PACKED" in test_group:
            return (product_gcas + "_Common_PACK_" + sitecode)
        elif "BULK RELEASE" in test_group:
            return (product_gcas + "_Common_BR_" + sitecode)
        # elif test_group.contains("STABILITY", flags=re.IGNORECASE, regex=True) == True:
        elif 'IN PROCESS' in test_group:  # PB_EDIT 5-18
            return (product_gcas + '_Common_IP_' + sitecode)
        elif "STABILITY" in test_group:
            return (product_gcas + "_Common_STAB_" + sitecode)
        else:
            return (product_gcas + "_Common_All_" + sitecode)

    def TEKO_datatype(self, dtype):
        if dtype == 'Numeric':
            return 'N'
        elif dtype == 'Reference':
            return 'V'
        else:
            return dtype

    def spec_operators(self, target, low, up):
        '''
        Creates a limit label to those numeric specs missing release criteria.
        Uses the spec limits to create the limit label and adds labels to help describe the limit.
        '''
        if low != '' and up == '':
            return ('NLT ' + str(low))
        elif low == '' and up != '':
            return ('NMT ' + str(up))
        elif low != '' and up != '':
            return ('Between ' + str(low) + '-' + str(up))
        elif target != '':
            return target

    def process_stage(self, bap, test_group, application):

        application = application.replace(':', ' ')
        application = application.replace('-', ' ')

        if bap == 'ROH' and test_group == '':
            return 'Raw Material Received'
        elif bap != 'ROH' and test_group == '' and (
                'compounding' in application.lower() or 'bulk release' in application.lower()):
            return 'Bulk Release'
        elif bap != 'ROH' and test_group == '' and 'stability' in application.lower():
            return 'Stability'
        elif bap != 'ROH' and test_group == '' and 'transport' in application.lower():
            return 'Transport Level'
        elif bap != 'ROH' and test_group == '' and 'wash out' in application.lower():
            return 'Wash Out'
        elif bap != 'ROH' and test_group == '' and (
                'aged' in application.lower() or 'recontrol' in application.lower()):
            return 'Aged Product'
        elif bap != 'ROH' and test_group == '' and 'bulk as made' in application.lower():
            return 'Bulk as Made'
        elif bap != 'ROH' and test_group == '' and 'bulk as received' in application.lower():
            return 'Bulk as Received'
        elif bap != 'ROH' and test_group == '' and 'bulk as shipped' in application.lower():
            return 'Bulk as Shipped'
        elif bap != 'ROH' and test_group == '' and 'changeover' in application.lower():
            return 'Changeover'
        elif bap != 'ROH' and test_group == '' and 'consumer level' in application.lower():
            return 'Consumer Level'
        elif bap != 'ROH' and test_group == '' and 'converting' in application.lower():
            return 'Converting'
        elif bap != 'ROH' and test_group == '' and 'customer level' in application.lower():
            return 'Customer Level'
        elif bap != 'ROH' and test_group == '' and 'finished product standards' in application.lower():
            return 'Finished Product Standards'
        elif bap != 'ROH' and test_group == '' and 'in process' in application.lower():
            return 'In Process'
        elif bap != 'ROH' and test_group == '' and 'inner pack' in application.lower():
            return 'Inner Pack'
        elif bap != 'ROH' and test_group == '' and 'intermediate' in application.lower():
            return 'Intermediate'
        elif bap != 'ROH' and test_group == '' and 'pack received' in application.lower():
            return 'Pack Received'
        elif bap != 'ROH' and test_group == '' and (
                'packed release' in application.lower() or 'packed release:' in application.lower()):
            return 'Packed Release'
        elif bap != 'ROH' and test_group == '' and 'process controlled' in application.lower():
            return 'Process Controlled'
        elif bap != 'ROH' and test_group == '' and 'print quality' in application.lower():
            return 'Print Quality'
        elif bap != 'ROH' and test_group == '' and 'premix' in application.lower():
            return 'Premix'
        elif bap != 'ROH' and test_group == '' and 'papermaking' in application.lower():
            return 'Papermaking'
        elif bap != 'ROH' and test_group == '' and 'packed' in application.lower():
            return 'Packed'
        elif bap != 'ROH' and test_group != '':
            return test_group
        else:
            return 'ENOV NULL MANUAL UPDT'

    def spec_check(self, target, lowtarget, uptarget, uprrl, lowrrl, uplimit, lowlimit, unit, report):
        if (target + lowtarget + uptarget + uprrl + lowrrl + uplimit + lowlimit + unit + report) == '':
            return 'V'
        else:
            return 'N'

    def spec_reftype(self, target, lowtarget, uptarget, uprrl, lowrrl, uplimit, lowlimit, unit, report):
        if (target + lowtarget + uptarget + uprrl + lowrrl + uplimit + lowlimit + unit, report) == '':
            return 'PassFail'
        # Infers if the reftype should be set to PassFail using the spec information
        # This dropdown list is set for non-numeric parameters

    def SP_Level_check(self, testing_level, isVendorMethod, df, mf):  # PB_EDIT 5-18
        if (('FR') in testing_level) | (isVendorMethod == True):
            return 'Reduced'
        elif testing_level == 'F':
            return 'Full'
        elif testing_level == '':
            return 'Full'
        else:
            return

    def Level_Recon(self, plant_retesting, application, isVendor):
        if (plant_retesting != '' or 'recontrol' in application.lower()) and (isVendor == False):
            return 'Recontrol'
        else:
            return

    def supplierID(self, description, tm_name, char):
        if description == 'SUPPLIER RESULTS':
            id = tm_name + ' ' + char
            return id
        else:
            id = tm_name + ' ' + description
            return id

    # Not currently being used
    def sourceLabel_help(self, Label, isVendor, isMicro):
        if isVendor == True:
            return 'Vendor Data'
        elif isMicro == True:
            return 'Micro'
        else:
            return Label

    def numberIso(self, inputColumn):
        return re.sub('[^0-9]', '', inputColumn)

    def datetime(self):
        return datetime.now().strftime(" %m_%d %H_%M_%S")

    def excel(self, table, tag, extension='csv'):
        # TO AZURE STORAGE
        print(f'Creating in-memory file with extension {extension}...')
        csv_buffer = StringIO()
        if extension == 'csv':
            table.to_csv(csv_buffer)
        else:
            table.to_excel(csv_buffer, encoding='utf-8')
        container_name = key.az_path
        blob_name = f"{tag}{datetime.now().strftime('%m_%d_%H_%M_%S')}.{extension}"
        print(f'Fetching blob {blob_name} from container {container_name} to update it...')
        account_url = f'https://{key.sa_account}.blob.core.windows.net'
        blob_service_client = BlobServiceClient(account_url=account_url,
                                                credential={"account_name": key.sa_account, "account_key": key.sa_account_key})
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
        csv_buffer.seek(0)  # Rewind the buffer
        print('Appending...')
        blob_client.upload_blob(csv_buffer.getvalue(), overwrite=True)
        print('Done.')
        # table.to_csv(key.path + tag + datetime.now().strftime(" %m_%d %H_%M_%S") + '.csv')

    def create_review_file(self, pv_frame, prod_frame, tm_frame, new_arr, spec_frame_new_arr,
                           sampling_plan_frame_new_arr):
        # TO AZURE STORAGE
        file_name = 'Review Data before Load ' + datetime.now().strftime(" %m_%d %H_%M_%S") + '.xlsx'
        temp_dir = tempfile.gettempdir()  # sys temp
        temp_file_path = os.path.join(temp_dir, file_name)
        with pd.ExcelWriter(
                temp_file_path) as writer:
            pv_frame.drop(columns='S_PRODVARIANTID').to_excel(writer, sheet_name='Product Variant')
            prod_frame.to_excel(writer, sheet_name='Product')
            pd.merge(tm_frame, new_arr, left_on=['JoinIndex', 'JoinKey'], right_on=['index1', 'S_GCAS'],
                     how='left').to_excel(writer, sheet_name='Test Method')
            spec_frame_new_arr.to_excel(writer, sheet_name='Specification')
            sampling_plan_frame_new_arr.to_excel(writer, sheet_name='Sampling Plan')
        # self.upload_review_file_to_azure_blob_with_sas(key.path, file_name)
        self.upload_review_file_to_azure_blob_with_sas(temp_dir, file_name)

    # Write CSV files to PG SharePoint drive and also add path in md_load_key file.
    def excel_PGDir(self, table, tag):
        # TO AZURE STORAGE
        csv_buffer = StringIO()
        table.to_csv(csv_buffer)
        container_name = key.pg_output_dir
        blob_name = f"{tag}{datetime.now().strftime('%m_%d_%H_%M_%S')}.csv"
        account_url = f'https://{key.sa_account}.blob.core.windows.net'
        blob_service_client = BlobServiceClient(account_url=account_url,
                                                credential={"account_name": key.sa_account, "account_key": key.sa_account_key})
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
        csv_buffer.seek(0)  # Rewind the buffer
        blob_client.upload_blob(csv_buffer.getvalue(), overwrite=True)

        # table.to_csv(key.pg_output_dir + tag + datetime.now().strftime(" %m_%d %H_%M_%S") + '.csv')

    # USED IN SQL MERGE TO REFORMAT VERSIONS
    def version_formatter(self, version_in):
        # if it ends with .0 remove the .0
        if version_in[-2:] == '.0':
            version_in = version_in[0:len(version_in) - 2]
        # remove periods
        version_in = version_in.replace('.', '')
        # add zeros to beginning
        version_in = version_in.zfill(3)
        return version_in

    # TITLE CASE FUNCITONS
    def containsDigit(self, word):
        return bool(re.search(r'\d', word))

    def reverseCase(self, word):
        word = word.lower()
        word = list(word)
        word[-1] = chr(ord(word[-1]) - 32)
        return ''.join(word)

    def titleCase(self, title, site_info, help):
        acronyms = site_info.acronyms
        exceptions = site_info.exceptions
        reverse_casing = site_info.reverse_casing
        title = title.replace('-', ' - ').replace('/', ' / ').replace(',', ' , ').replace('.', ' . ').replace('~',
                                                                                                              ' ~ ').replace(
            ':', ' : ').replace('(', ' ( ').replace(')', ' ) ')  # allows for splitting on special characters
        lowercase_words = re.split(' ', title.lower())  # splits to list
        if lowercase_words[
            0] in acronyms:  # or not lowercase_words[0].isalpha(): #containsDigit(lowercase_words[0]): deals with First Word
            final_words = [lowercase_words[0].upper()]
        elif lowercase_words[0] in reverse_casing:
            final_words = [help.reverseCase(lowercase_words[0])]
        else:
            final_words = [lowercase_words[0].capitalize()]
        # doesn't captialize exceptions, all caps if containing a number or non alphabetical special character, all caps for acronyms
        final_words += [word if word in exceptions else (word.upper() if (word in acronyms) else (
            help.reverseCase(word) if (word in reverse_casing) else word.capitalize())) for word in lowercase_words[1:]]
        final_title = " ".join(final_words)  # joins list with spaces

        lowercase_words2 = re.split(' ',
                                    final_title)  # This part takes care of the cases where codes have numbers in them
        final_words2 = []
        final_words2 += [word.upper() if help.containsDigit(word) else word for word in lowercase_words2]
        final_title2 = " ".join(final_words2)
        final_title2 = final_title2.replace(' - ', '-').replace(' / ', '/').replace(' , ', ',').replace(' . ',
                                                                                                        '.').replace(
            ' ~ ', '~').replace(' : ', ':').replace(' ( ', '(').replace(' ) ', ')')

        return final_title2

    # creates test method ID's for enovia (P&G) rows one by one
    def enovia_naming(self, tm_name, description_main, description_backup):
        if len(description_main) < 18:
            description_main = description_backup
        output_name = tm_name + ' ' + description_main
        return output_name

    # TEST METHOD NAMING
    def tm_comp_naming(self, tm_origin, test_method_specifics, other_tm_num, characteristic, bap_sap_description,
                       characteristic_specifics, is_id):
        # account for test methods that have an other_tm_num in test method specifics
        print('characteristic type' ,characteristic)
        if characteristic.lower() not in site_info.characteristic_list:
            name = self.origin_number_combo(tm_origin, other_tm_num, test_method_specifics,
                                            is_id) + ' ' + characteristic
            name = self.origin_remover(name)  # removes origin from all words in string except for the first
        else:
            new_bap_sap_desc = self.proddesc_cleaner(
                bap_sap_description)  # removes strings in parentheses from all words in string
            name = self.origin_number_combo(tm_origin, other_tm_num, test_method_specifics,
                                            is_id) + ' ' + new_bap_sap_desc + ' ' + characteristic
            name = self.origin_remover(name)  # removes origin from all words in string except for the first
        if characteristic.lower() == 'identification':
            name = name + ' ' + characteristic_specifics
        print("name", name)
        return name

    def origin_remover(self, tm_name):
        # removes all secondary appearances of the tm_originin the tm_name
        tm_name_in = tm_name.split(' ')
        # saves first word
        tm_name_clean = [tm_name_in[0]]
        # removes origin from all areas after the first word
        tm_name_clean += [word for word in tm_name_in[1:] if (word not in (self.site_info.comp_origin_list))]
        # joins list with spaces in between
        tm_name_out = ' '.join(tm_name_clean)
        return tm_name_out

    def proddesc_cleaner(self, tm_name):
        # removes all appearances of the comp_origin, ',;&', and any string in parentheses from bap_sap_description
        # remove ,;& from product descriptions
        tm_name = re.sub(r',', '', tm_name)
        tm_name = re.sub(r'\;', '', tm_name)
        tm_name = re.sub(r'\&*? ', ' ', tm_name)
        # remove 'in compliance w' from product descriptions
        tm_name = re.sub("in compliance w", '', tm_name)
        # remove words surrounded by parentheses
        tm_name = re.sub(r'\(.*?\)', '', tm_name)
        # remove extra spaces left from parentheses removal
        tm_name = re.sub(r'\(.*?\)\ *', '', tm_name)
        # remove compendia origins from product descriptions
        tm_name = ' '.join(i for i in tm_name.split() if i not in (self.site_info.comp_origin_list))
        return tm_name

    def other_tm_naming(self, characteristic, characteristic_specifics, test_method_specific, other_test_method_number):
        not_other_characteristic_list = ['material or component quality', 'appearance']
        not_other_characteristisic_specifics_list = ['cap', 'label', 'identification', 'cup']
        # other
        if (characteristic.lower() not in not_other_characteristic_list) and (
                characteristic_specifics.lower() not in not_other_characteristisic_specifics_list):
            return characteristic + ' ' + characteristic_specifics
        # non ga appearance
        elif characteristic.lower() == 'appearance':
            return characteristic + ' ' + test_method_specific
        # specific
        elif (
                characteristic_specifics.lower() in not_other_characteristisic_specifics_list) or characteristic.lower() == 'identification':
            return characteristic_specifics + ' ' + characteristic
        # material
        elif characteristic.lower() == 'material or component quality':
            return other_test_method_number + ' ' + characteristic
        else:
            return characteristic + ' ' + characteristic_specifics

    # INTELLIGENT TRIMMING FUNCTIONS
    def abbreviator(self, replacement_arr, new_arr_input):  # this is presently unused
        new_arr_in = new_arr_input.copy()
        for i in range(0, len(replacement_arr)):
            new_arr_in['BAT_SAP_DESCRIPTION'] = new_arr_in['BAT_SAP_DESCRIPTION'].str.replace(replacement_arr[i][0],
                                                                                              replacement_arr[i][1])
            new_arr_in['BAP_SAP_DESCRIPTION'] = new_arr_in['BAP_SAP_DESCRIPTION'].str.replace(replacement_arr[i][0],
                                                                                              replacement_arr[i][1])
            new_arr_in['BAT_DESCRIPTION'] = new_arr_in['BAT_DESCRIPTION'].str.replace(replacement_arr[i][0],
                                                                                      replacement_arr[i][1])
            new_arr_in['BAP_DESCRIPTION'] = new_arr_in['BAP_DESCRIPTION'].str.replace(replacement_arr[i][0],
                                                                                      replacement_arr[i][1])
            new_arr_in['S_CHARACTERISTIC'] = new_arr_in['S_CHARACTERISTIC'].str.replace(replacement_arr[i][0],
                                                                                        replacement_arr[i][1])
        return new_arr_in

    def column_abbreviator(self, replacement_arr, col_input, target_length):
        col_in = col_input.copy()
        col_in_short = col_in[col_in.str.len() <= target_length]  # divides column so as to only abbreviate long columns
        col_in_long = col_in[col_in.str.len() > target_length]
        for i in range(0, len(replacement_arr)):
            col_in_long = col_in_long.str.replace(replacement_arr.iloc[i]['Original'],
                                                  replacement_arr.iloc[i]['New'])  # applies abbreviations
        return pd.concat([col_in_short, col_in_long])

    def wordFrequencies(self, target_series, max_cell_len, min_word_freq, min_word_len):
        target_series = target_series[target_series.str.len() > max_cell_len]  # filters out short descriptions
        wordList = sum(target_series.str.split().tolist(), [])
        wordFreq = [wordList.count(w) for w in wordList]
        wordDict = dict(list(zip(wordList, wordFreq)))  # joins frequencies with distinct words
        wordDict = {key: val for key, val in wordDict.items() if val >= min_word_freq}  # filters out rare words
        wordDict = {key: val for key, val in wordDict.items() if len(key) >= min_word_len}  # filters out short words
        wordDict = [(wordDict[key], key) for key in wordDict]  # converts dictionary to array
        wordDict.sort()
        wordDict.reverse()
        return wordDict

    def trimming_report(self, length, new_arr_in):
        print('Cells over ' + str(length) + ' characters \n')
        print('BAP_SAP ', sum(new_arr_in['BAP_SAP_DESCRIPTION'].str.len() > length), ' / ', len(new_arr_in))
        print('BAT_SAP ', sum(new_arr_in['BAT_SAP_DESCRIPTION'].str.len() > length), ' / ', len(new_arr_in))
        print('BAP     ', sum(new_arr_in['BAP_DESCRIPTION'].str.len() > length), ' / ', len(new_arr_in))
        print('BAT     ', sum(new_arr_in['BAT_DESCRIPTION'].str.len() > length), ' / ', len(new_arr_in))

    # applies abbreviations sequenitally and stops once the length threshold has been satisfied
    def column_abbreviator_driver(self, replacement_arr, col_input, target_length):
        col_in = col_input.copy()
        max_priority = max(
            r for r in replacement_arr['Priority'])  # finds highest (least important) priority in rpelacement arr
        for priority in range(0, int(max_priority)):
            replacement_arr_subset = replacement_arr[replacement_arr[
                                                         'Priority'] == priority]  # filters replacement arr for highest prority first then to lower
            col_in = self.column_abbreviator(replacement_arr_subset, col_input, target_length)
        return col_in

    # CLEANING TM INFORMATION
    # performs necessary cleaning functions on a dataframe and its column
    def column_cleaner(self, cleaning_arr, dataframe, column_name):
        # delete words found twice
        dataframe[column_name] = dataframe.apply(lambda x: self.remove_duplicate_words(x[column_name]), axis=1)
        # deletes words starting with healthcare prefixes
        dataframe[column_name] = dataframe.apply(lambda x: self.remove_healthcare_words(x[column_name]), axis=1)
        # deletes all words and characrters specified in in cleaning_arr found in site_info
        for i in range(0, len(cleaning_arr)):
            dataframe[column_name] = dataframe[column_name].str.replace(cleaning_arr[i][0], cleaning_arr[i][1],
                                                                        regex=True)  # applies abbreviations
        return dataframe[column_name]

    # STAGE TABLES FUNCTIONS
    def origin_number_combo(self, origin, number, test_method_specifics, is_id):
        # Handles exception when compendia number is in test method specifics not other test method number
        if number == '' and origin != '' and origin in test_method_specifics:
            number = test_method_specifics

        if number == '':
            return origin
        if origin == 'PG' and number != '':
            return number
        if origin == 'SUPPLIER' and number != '':
            return number

        if origin in number[0:len(origin)]:  # this prevents origin repeating
            if is_id == False:
                return number
            else:
                return number.replace(' ', '')
        else:
            if number[0].isalpha():  # add space if other tm number starts with a letter
                return (origin + ' ' + number)
            else:
                if is_id == True:  # applies different spacing for id's vs descriptions
                    return (origin + number)
                else:
                    return (origin + ' ' + number)

    def remove_duplicate_words(self, input_string):
        # split input string separated by space
        input_string = input_string.split(" ")

        # joins two adjacent elements in iterable way
        for i in range(0, len(input_string)):
            input_string[i] = "".join(input_string[i])

            # now create dictionary using counter method
        # which will have strings as key and their
        # frequencies as value
        UniqW = Counter(input_string)

        # joins two adjacent elements in iterable way
        s = " ".join(UniqW.keys())
        return s

    def remove_healthcare_words(self, input_string):
        # split input string separated by space
        input_string = input_string.split(" ")
        healthcare_prefix_list = ['hca', 'hcb', 'hcd', 'hcf', 'hcg', 'hch', 'hci', 'hcj', 'hck', 'hcl', 'hcm', 'hcr',
                                  'hcx']
        # remove those words that start with a healthcare prefix
        output_string = []
        output_string += [i for i in input_string if i[0:3].lower() not in healthcare_prefix_list]
        return ' '.join(output_string)

    def removeListDuplicates(self, input_list):
        # joins two adjacent elements in iterable way
        for i in range(0, len(input_list)):
            input_list[i] = "".join(input_list[i])

            # now create dictionary using counter method
        # which will have strings as key and their
        # frequencies as value
        UniqW = Counter(input_list)
        # return list of unique keys
        return list(UniqW.keys())

    # PB_EDIT SPECLIMITTYPE HELPER
    def speclimittype_helper(self, input_table):
        limitTypeID = ['LowerSpecLimit', 'LowerRoutineRelease', 'TargetRange(InSpec)', 'Target(TGT)',
                       'UpperRoutineRelease', 'UpperSpecLimit']
        condition = ['Fail', 'Warning', 'Pass', 'Pass', 'Warning', 'Fail']
        output_table = pd.DataFrame(np.repeat(input_table.values, 6, axis=0))
        output_table.columns = input_table.columns

        output_table['LIMITTYPEID'] = limitTypeID * len(input_table)
        output_table['CONDITION'] = condition * len(input_table)
        output_table['LIMITTYPESEQUENCE'] = list(range(1, 7)) * len(input_table)
        output_table['USERSEQUENCE'] = list(range(1, 7)) * len(input_table)

        return output_table

    # PB EDIT SPECRULE HELPER

    def specrule_helper(self, input_table):
        rule_def = ['Fail;Fail', 'Warning;Warning', ';Pass']
        output_table = pd.DataFrame(np.repeat(input_table.values, 3, axis=0))
        output_table.columns = input_table.columns

        output_table['RULEDEF'] = rule_def * len(input_table)
        output_table['RULENO'] = list(range(1, 4)) * len(input_table)

        return output_table

    def rawmats(self, source):
        if source == 'ROH':
            return 'Raw Material'
        elif source == 'HALB':
            return 'Intermediate'
        elif source == 'FERT':
            return 'Finished'
        else:
            return source

    def caselessContains(self, column, word):
        return column.str.lower().str.contains(word.lower())

    def merge_replace(self, input_frame, col, colb=None):
        if colb is None:
            col_x = col + '_x'
            col_y = col + '_y'
            input_frame[col_x] = input_frame.apply(lambda x: x[col_y] if pd.notna(x[col_y]) else x[col_x], axis=1)
            input_frame = input_frame.rename(columns={col_x: col})
            input_frame = input_frame.drop(columns=[col_y])
        else:
            col_x = col
            col_y = colb
            input_frame[col_x] = input_frame.apply(lambda x: x[col_y] if pd.notna(x[col_y]) else x[col_x], axis=1)
            input_frame = input_frame.rename(columns={col_x: col})
            input_frame = input_frame.drop(columns=[col_y])
        return input_frame

    def merge_eliminate(self, input_frame, col, colb=None):
        if colb is None:
            col_x = col + '_x'
            col_y = col + '_y'
            input_frame[col_x] = input_frame.apply(lambda x: 'DELETE' if pd.notna(x[col_y]) else x[col_x], axis=1)
            input_frame = input_frame.rename(columns={col_x: col})
            input_frame = input_frame.drop(columns=[col_y])
        else:
            col_x = col
            col_y = colb
            input_frame[col_x] = input_frame.apply(lambda x: 'DELETE' if pd.notna(x[col_y]) else x[col_x], axis=1)
            input_frame = input_frame.rename(columns={col_x: col})
            input_frame = input_frame.drop(columns=[col_y])
        input_frame = input_frame[input_frame[col] != 'DELETE']
        return input_frame

    # PB_EDIT SPECPARAMLIMITS HELPER
    def specparamlimits_helper(self, input_table):
        split_table = pd.DataFrame(np.repeat(input_table.values, 6, axis=0))
        split_table.columns = input_table.columns
        split_table['LIMITTYPESEQUENCE'] = list(range(1, 7)) * len(input_table)

        # divide frames based on datatype category
        nFrame = split_table[(split_table['DATATYPES'] == 'N') | (split_table['DATATYPES'] == 'NC') | (
                (split_table['DATATYPES'] == 'A') & (split_table['ENOV_DATATYPES'] == 'N'))]
        vFrame = split_table[(split_table['DATATYPES'] == 'V') | (split_table['DATATYPES'] == 'TC') | (
                split_table['DATATYPES'] == 'T') | (
                                     (split_table['DATATYPES'] == 'A') & (split_table['ENOV_DATATYPES'] == 'V'))]

        vFrame1 = vFrame[vFrame['LIMITTYPESEQUENCE'] == 1]
        vFrame3 = vFrame[vFrame['LIMITTYPESEQUENCE'] == 3]
        vFrameOther = vFrame[(vFrame['LIMITTYPESEQUENCE'] != 1) & (vFrame['LIMITTYPESEQUENCE'] != 3)]
        # where limit type sequence is 1 assign these values
        vFrame1['OPERATOR1'] = 'Not In'
        vFrame1['VALUE1'] = vFrame1['InSpecRefTypeValue']
        # where limit type sequence is 3 assign these values
        vFrame3['OPERATOR1'] = 'In'
        vFrame3['VALUE1'] = vFrame3['InSpecRefTypeValue']
        self.excel(pd.DataFrame(vFrame) ,'vFrame' )
        self.excel(pd.DataFrame(nFrame) ,'nFrame' )
        nFrame = self.num_specparamlimits_helper(nFrame)
        output_frame = pd.concat([nFrame, vFrame1, vFrame3, vFrameOther], ignore_index=True)
        output_frame = output_frame.drop(
            columns=['LowOperatorPass', 'LowSpecLimitPass', 'UpOperatorPass', 'UpSpecLimitPass', 'TargetValue',
                     'LowTargetValue', 'UpTargetValue', 'InSpecRefTypeValue', 'UpOperatorAlert', 'LowOperatorAlert',
                     'LowRoutineAlert', 'UpRoutineAlert'])
        return output_frame

    def num_specparamlimits_helper(self, n_frame):
        self.excel(n_frame, 'INPUT')
        n_frame = n_frame.replace('', np.nan)
        # Remove Routine Alerts that match spec limits
        n_frame.loc[n_frame['LowRoutineAlert'] == n_frame['LowSpecLimitPass'], 'LowRoutineAlert'] = np.nan
        n_frame.loc[n_frame['UpRoutineAlert'] == n_frame['UpSpecLimitPass'], 'UpRoutineAlert'] = np.nan

        # SpecLimitType1
        mask = (~pd.isnull(n_frame['LowSpecLimitPass'])) & (n_frame['LIMITTYPESEQUENCE'] == 1)
        n_frame.loc[mask, 'OPERATOR1'] = '<'
        n_frame.loc[mask, 'VALUE1'] = n_frame['LowSpecLimitPass']
        # SpecLimitType2
        mask = (~pd.isnull(n_frame['LowRoutineAlert'])) & (n_frame['LIMITTYPESEQUENCE'] == 2)
        n_frame.loc[mask, 'OPERATOR1'] = '>='
        n_frame.loc[mask, 'VALUE1'] = n_frame['LowSpecLimitPass']
        n_frame.loc[mask, 'OPERATOR2'] = '<'
        n_frame.loc[mask, 'VALUE2'] = n_frame['LowRoutineAlert']
        # Spec Limit Type 3
        mask = (~pd.isnull(n_frame['LowSpecLimitPass'])) & (n_frame['LIMITTYPESEQUENCE'] == 3)
        n_frame.loc[mask, 'OPERATOR1'] = '>='
        n_frame.loc[mask, 'VALUE1'] = n_frame['LowSpecLimitPass']
        mask = (~pd.isnull(n_frame['UpSpecLimitPass'])) & (n_frame['LIMITTYPESEQUENCE'] == 3)
        n_frame.loc[mask, 'OPERATOR2'] = '<='
        n_frame.loc[mask, 'VALUE2'] = n_frame['UpSpecLimitPass']
        # Spec Limit Type 4
        mask4 = (n_frame['LIMITTYPESEQUENCE'] == 4)
        # Fill low target
        mask = mask4 & (~pd.isnull(n_frame['LowTargetValue']))
        n_frame.loc[mask, 'OPERATOR1'] = '>='
        n_frame.loc[mask, 'VALUE1'] = n_frame['LowTargetValue']
        # Fill up target
        mask = mask4 & (~pd.isnull(n_frame['UpTargetValue']))
        n_frame.loc[mask, 'OPERATOR1'] = '<='
        n_frame.loc[mask, 'VALUE1'] = n_frame['UpTargetValue']
        # Fill target (overwrite previous)
        mask = mask4 & (~pd.isnull(n_frame['TargetValue']))
        n_frame.loc[mask, 'OPERATOR1'] = '='
        n_frame.loc[mask, 'VALUE1'] = n_frame['TargetValue']
        # Fill target range (overwrite previous)
        mask = mask4 & (~pd.isnull(n_frame['LowTargetValue'])) & (~pd.isnull(n_frame['UpTargetValue']))
        n_frame.loc[mask, 'OPERATOR1'] = '>='
        n_frame.loc[mask, 'VALUE1'] = n_frame['LowTargetValue']
        n_frame.loc[mask, 'OPERATOR2'] = '<='
        n_frame.loc[mask, 'VALUE2'] = n_frame['UpTargetValue']
        # Spec Limit Type 5
        mask = (~pd.isnull(n_frame['UpRoutineAlert'])) & (n_frame['LIMITTYPESEQUENCE'] == 5)
        n_frame.loc[mask, 'OPERATOR1'] = '>'
        n_frame.loc[mask, 'VALUE1'] = n_frame['UpRoutineAlert']
        n_frame.loc[mask, 'OPERATOR2'] = '<='
        n_frame.loc[mask, 'VALUE2'] = n_frame['UpSpecLimitPass']
        # Spec Limit Type 6
        mask = (~pd.isnull(n_frame['UpSpecLimitPass'])) & (n_frame['LIMITTYPESEQUENCE'] == 6)
        n_frame.loc[mask, 'OPERATOR1'] = '>'
        n_frame.loc[mask, 'VALUE1'] = n_frame['UpSpecLimitPass']

        # relegate Value 2's to Value1's where value 1 is null
        mask = (pd.isnull(n_frame['VALUE1'])) & (~pd.isnull(n_frame['VALUE2']))
        n_frame.loc[mask, 'VALUE1'] = n_frame['VALUE2']
        n_frame.loc[mask, 'OPERATOR1'] = n_frame['OPERATOR2']
        n_frame.loc[mask, 'VALUE2'] = np.nan
        n_frame.loc[mask, 'OPERATOR2'] = np.nan

        n_frame = n_frame.fillna('')
        return n_frame

    def read_excel(self, input_filename):
        # TO AZURE STORAGE
        print('Extracting entities from', input_filename)
        path_parts = input_filename.split('\\')
        container_name = path_parts[-2]
        blob_name = path_parts[-1]
        print('Downloading blob')
        account_url = f'https://{key.sa_account}.blob.core.windows.net'
        blob_service_client = BlobServiceClient(account_url=account_url,
                                                credential={"account_name": key.sa_account, "account_key": key.sa_account_key})
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
        blob_data = blob_client.download_blob()
        print('Converting to df')
        blob_stream = BytesIO()
        blob_data.readinto(blob_stream)
        blob_stream.seek(0)
        if 'csv' in input_filename:
            excel_df = pd.read_csv(blob_stream, encoding='latin-1')
        else:
            excel_df = pd.read_excel(blob_stream, engine="openpyxl")
        # excel_df = pd.read_csv(input_filename, encoding='latin-1')
        return excel_df

    def read_excel_file(self):
        # TO AZURE STORAGE
        # DEAD CODE
        excel_df = pd.read_excel(key.cDrive, engine="openpyxl")
        return excel_df

    def read_excel_tab(self, input_filename, tab_name):
        # TO AZURE STORAGE
        print('Extracting entities from', input_filename)
        path_parts = input_filename.split('\\')
        container_name = path_parts[-2]
        blob_name = path_parts[-1]
        print('Downloading blob')
        account_url = f'https://{key.sa_account}.blob.core.windows.net'
        blob_service_client = BlobServiceClient(account_url=account_url,
                                                credential={"account_name": key.sa_account, "account_key": key.sa_account_key})
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
        blob_data = blob_client.download_blob()
        print('Converting to df')
        blob_stream = BytesIO()
        blob_data.readinto(blob_stream)
        blob_stream.seek(0)
        # only to be used for load templates because the first row is unwanted
        excel_df = pd.read_excel(blob_stream, sheet_name=tab_name, skiprows=[1])
        excel_df = excel_df.fillna('')
        return excel_df

    def clean_read_excel(self, input_frame, unique_database_keys):
        # cast columns from excel read file to mactch data types on source dataframe
        # All columns to string except columns index1 and isVenforMethod
        input_frame = input_frame.astype(str)
        input_frame["index1"] = input_frame["index1"].str.replace('.0', '')
        input_frame["index1"] = self.cast_to_int(input_frame["index1"])
        input_frame["isVendorMethod"] = input_frame["isVendorMethod"].astype(bool)
        input_frame["isInternalMethod"] = input_frame["isInternalMethod"].astype(bool)
        if unique_database_keys[0] != 'PGJoinIndex':
            input_frame['JoinIndex'] = input_frame['JoinIndex'].astype(np.float64)
        return input_frame

    def create_micro_columns(self, new_arr):
        # ASSIGN MICRO METHODS
        # checks for micro or mct in test method id fields used for source label assignment
        new_arr['MockTMName'] = (new_arr['S_CHARACTERISTIC'] + ' ' + new_arr['TEST_METHOD_ORIGIN'] + ' ' + new_arr[
            'S_OTHER_TEST_METHOD_NUMBER'] + ' ' + new_arr['BAP_SAP_DESCRIPTION'] + ' ' + new_arr[
                                     'BAT_SAP_DESCRIPTION']).fillna('')
        new_arr.loc[new_arr['MockTMName'].str.lower().str.contains('mct|micro', regex=True), 'isMicroMethod'] = True
        new_arr['isMicroMethod'] = new_arr['isMicroMethod'].fillna(False)
        new_arr = new_arr.drop(['MockTMName'], axis=1)

        return new_arr

    def print_dataframe_info(self, dframe, dframe_name='n-a'):
        # TO AZURE STORAGE
        # DEAD CODE
        buffer = io.StringIO()
        dframe.info(verbose=True, buf=buffer)
        s = buffer.getvalue()
        with open((key.path + "df_" + dframe_name + "_info_" + datetime.now().strftime(" %m_%d %H_%M_%S.%f")[
                                                               :-3] + ".txt"), "w", encoding="utf-8") as f:
            f.write(s)

    def cleanup_dataframe(self, dframe):
        # Remove duplicates from dataframes
        dframe = dframe.drop_duplicates().fillna('')

        # Loop every column in the data
        columns = list(dframe.columns)
        for col in columns:
            dframe[col] = dframe[col].astype(str)
            # Strip method only applicable to strings
            # dframe[col] = dframe[col].astype(str)'
            if dframe.dtypes[col] == 'object':
                try:
                    dframe[col] = dframe[col].str.strip()
                    # dframe[col] = dframe[col].apply(lambda x: x.str.strip(), axis = 1)
                    # dframe[col] = dframe[col].map(lambda x: x.strip(), axis = 1)
                except:
                    e = sys.exc_info()[0]
                    print("Err cleaning col:", col, str(e))
                    # self.print_dataframe_info(dframe)

        return dframe

    def time_diff(self, start, end):
        hours, rem = divmod(end - start, 3600)
        minutes, seconds = divmod(rem, 60)
        return " {:0>2}:{:0>2}:{:05.2f}".format(int(hours), int(minutes), seconds)

    # HELPER FUNCTIONS USED IN MATCHING
    def single_match_finder(self, dataframe, unique_source_keys, unique_match_key):
        # discern if one unique_source_keys combo matches with a single distinct unique_match_key column
        # if it does, returns to single_match_frame
        # if it matches to multiple, return to multiple_match_frame
        # pass over if empty
        if len(dataframe) == 0:
            return dataframe, dataframe
        else:
            # creates list of distinct unique match keys for each unique source key, in a column "unique"
            unique_counts = dataframe.groupby(unique_source_keys, as_index=False)[unique_match_key].agg(['unique'])
            # attaches that "unique" column to the input dataframe
            dataframe = pd.merge(dataframe, unique_counts, left_on=unique_source_keys, right_on=unique_source_keys,
                                 how='left')
            # finds the length of the list of distinct values
            dataframe['unique_count'] = dataframe['unique'].str.len()
            # sepertes by count into single and multiple
            single_match_frame = dataframe[dataframe['unique_count'] <= 1]
            multiple_match_frame = dataframe[dataframe['unique_count'] > 1]
            return single_match_frame.drop(['unique_count', 'unique'], axis=1), multiple_match_frame.drop(
                ['unique_count', 'unique'], axis=1)

    def explode(self, df, lst_cols, fill_value=''):
        # make sure `lst_cols` is a list
        if lst_cols and not isinstance(lst_cols, list):
            lst_cols = [lst_cols]
        # all columns except `lst_cols`
        idx_cols = df.columns.difference(lst_cols)

        # calculate lengths of lists
        lens = df[lst_cols[0]].str.len()

        if (lens > 0).all():
            # ALL lists in cells aren't empty
            return pd.DataFrame({
                col: np.repeat(df[col].values, df[lst_cols[0]].str.len())
                for col in idx_cols
            }).assign(**{col: np.concatenate(df[col].values) for col in lst_cols}) \
                       .loc[:, df.columns]
        else:
            # at least one list in cells is empty
            return pd.DataFrame({
                col: np.repeat(df[col].values, df[lst_cols[0]].str.len())
                for col in idx_cols
            }).assign(**{col: np.concatenate(df[col].values) for col in lst_cols}) \
                       ._append(df.loc[lens == 0, idx_cols]).fillna(fill_value) \
                       .loc[:, df.columns]

    # Inner merge on two columns containing Regex
    def inner_merge_regex(self, df1, df2, left_on, right_on):
        # left on should have the regex characters
        # find indicies where regex matches
        idx = [(i, j) for i, r in enumerate(df1[left_on]) for j, v in enumerate(df2[right_on]) if
               re.match(r.lower().strip().replace('(', '').replace(')', ''),
                        v.lower().strip().replace('(', '').replace(')', ''), re.IGNORECASE)]
        # check for no matches
        if len(idx) == 0:
            # return empty data frame
            return pd.DataFrame(columns=df1.columns._append(df2.columns))
        # unpack tuple
        df1_idx, df2_idx = zip(*idx)
        # reset index and join dataframes
        t = df1.iloc[list(df1_idx)].reset_index(drop=True)
        t1 = df2.iloc[list(df2_idx)].reset_index(drop=True)
        return pd.concat([t, t1], axis=1)  # Inner merge on two columns containing Regex

    def has_list(self, x):
        return any(isinstance(i, list) for i in x)

    def has_array(self, x):
        return any(isinstance(i, np.ndarray) for i in x)

    def is_number(self, x):
        x = str(x)
        return x.replace('.', '', 1).isdigit()

    def drop_duplicates_ignore_lists(self, dataframe):
        # find list columns to exclude from duplicates drop
        list_columns = dataframe.columns[dataframe.apply(self.has_list)].tolist() + dataframe.columns[
            dataframe.apply(self.has_array)].tolist()
        # drop duplicates
        dataframe = dataframe.drop_duplicates(subset=dataframe.columns.difference(list_columns))
        return dataframe

    def secondary_keys_main(self, param_match, unique_source_keys, unique_database_keys, database_match_name,
                            keyword_list_column):

        # example database keys = comp join index, modelIndex
        # example unique source keys = join index, join key
        # example database match name = workitemid
        # example keyword list column = workitemdescarray, tm_id_array

        # SECONDARY KEY MATCHING SCRIPT
        # FIND SINGLE MATCHES
        single_param_match_frame, multiple_param_match_frame = self.single_match_finder(param_match, unique_source_keys,
                                                                                        database_match_name)

        # checks if any multiple matches were found
        if len(multiple_param_match_frame) > 0:
            # PREPARE SECONDARY KEY PRIORITIZATION
            sec_key_match_frame = self.secondary_keys_prepper(multiple_param_match_frame, keyword_list_column)
            # PERFORM SECONDARY KEY PRIORITIZATION
            sec_key_match_frame = self.secondary_keys_matcher(sec_key_match_frame, unique_database_keys,
                                                              unique_source_keys)
            # FIND SINGLE MATCHES
            single_sec_key_match_frame, multiple_sec_key_match_frame = self.single_match_finder(sec_key_match_frame,
                                                                                                unique_source_keys,
                                                                                                database_match_name)
            # Establish First Two output Frames
            single_match_frame = pd.concat([single_sec_key_match_frame, single_param_match_frame])
            multiple_match_frame = multiple_sec_key_match_frame.copy()
            return single_match_frame, multiple_match_frame, sec_key_match_frame
        else:
            # returns single match and two empty dataframes
            return single_param_match_frame, multiple_param_match_frame, multiple_param_match_frame

    def secondary_keys_matcher(self, multiple_match_frame, source_unique_cols, model_unique_cols):
        # This function takes muliple matches and returns those that either match on the most words or highest priority words, in that order
        # will return both matches in the case of ties

        # though it may be counterintutitive, this is the correct inputs for compendia matching
        # this is because we are looking for test method words IN compendia, just like we look for model method words IN a test method
        # source_unique_cols = ['CompJoinIndex','CompJoinKey']
        # model_unique_cols = ['JoinIndex','JoinKey']

        # group by with sum for re.match
        multiple_match_frame = multiple_match_frame.join(
            multiple_match_frame.groupby(source_unique_cols + model_unique_cols)['WORKITEMDESCARRAY_REGEX_MATCH'].agg(
                sum), on=source_unique_cols + model_unique_cols, rsuffix='_gb')
        # find match with most keyword matches
        multiple_match_frame = multiple_match_frame[
            multiple_match_frame.groupby(source_unique_cols)['WORKITEMDESCARRAY_REGEX_MATCH_gb'].transform(max) ==
            multiple_match_frame['WORKITEMDESCARRAY_REGEX_MATCH_gb']]
        # PERFORM KEY PRIORITY PRIORITIZATION
        # set non matching priority rows to zero
        multiple_match_frame['PriorityPointsTrue'] = multiple_match_frame['PriorityPoints'] * multiple_match_frame[
            'WORKITEMDESCARRAY_REGEX_MATCH']
        # sum total priority for each mm tm combo
        multiple_match_frame = multiple_match_frame.join(
            multiple_match_frame.groupby(source_unique_cols + model_unique_cols)['PriorityPointsTrue'].agg(sum),
            on=source_unique_cols + model_unique_cols, rsuffix='_gb')
        # return the mm tm combos that are the max priority for that test method
        multiple_match_frame = multiple_match_frame[
            multiple_match_frame.groupby(source_unique_cols)['PriorityPointsTrue_gb'].transform(max) ==
            multiple_match_frame['PriorityPointsTrue_gb']]
        # condense dataframe
        multiple_match_frame = multiple_match_frame.drop(
            ['WORKITEMDESCARRAY_REGEX_MATCH_gb', 'WORKITEMDESCARRAY_REGEX', 'PriorityPoints',
             'WORKITEMDESCARRAY_REGEX_MATCH', 'WORKITEMDESCARRAY_REGEX_MATCH_gb', 'PriorityPointsTrue',
             'PriorityPointsTrue_gb'], axis=1)
        multiple_match_frame = self.drop_duplicates_ignore_lists(multiple_match_frame)

        return multiple_match_frame

    def secondary_keys_prepper(self, multiple_match_frame, keyword_list_column):
        # define column for explode
        multiple_match_frame['WORKITEMDESCARRAY_REGEX'] = multiple_match_frame[keyword_list_column]
        # lambda will fail if empty
        # multiple_match_frame['PriorityPoints'] = multiple_match_frame.apply(lambda x: list(reversed(range(1,len(x['WORKITEMDESCARRAY'])+1))) , axis =1 )
        # ASSIGN PRIORITY LIST integers from 100 down that give priority to earlier words
        multiple_match_frame['PriorityPoints'] = multiple_match_frame.apply(
            lambda x: list(reversed(range(100 - len(x[keyword_list_column]), 100))), axis=1)
        # Input custom built explode (explodes off two columns simultaneously)
        multiple_match_frame = self.explode(multiple_match_frame, ['WORKITEMDESCARRAY_REGEX', 'PriorityPoints'],
                                            fill_value='')
        # add regex characters
        multiple_match_frame['WORKITEMDESCARRAY_REGEX'] = '.* ' + multiple_match_frame[
            'WORKITEMDESCARRAY_REGEX'].str.strip() + ' .*'
        # add column as re.match

        multiple_match_frame['WORKITEMDESCARRAY_REGEX_MATCH'] = multiple_match_frame.apply(lambda x: bool(
            re.match(x['WORKITEMDESCARRAY_REGEX'].strip().strip().replace('(', '').replace(')', ''),
                     x['ID_Info'].strip().replace('(', '').replace(')', ''), re.IGNORECASE)), axis=1)

        return multiple_match_frame

    def param_preferencer(self, multiple_match_frame, database_match_name):
        # chooses from multiple matches, which ones can be prioritized because they contain a parameter match
        # find rows that match on param
        matched_on_params = self.param_matcher(multiple_match_frame)
        single, multiple = self.generic_preferencer(multiple_match_frame, matched_on_params, database_match_name)
        return single, multiple

    def generic_preferencer(self, input_frame, matched_frame, database_match_name):
        # takes an input dataframe "input_frame" that contains ALL multiple match rows to be considered
        # matched_frame is only those rows that satisfied the matching requirement in quesiton (prefix, param, etc.)

        # join teogether potential partners on Model and Enov combos
        preferenced = input_frame[(
                input_frame['JoinIndex'].astype(str) + input_frame['JoinKey'].astype(str) + input_frame[
            database_match_name].astype(str)).isin(
            matched_frame['JoinIndex'].astype(str) + matched_frame['JoinKey'].astype(str) + matched_frame[
                database_match_name].astype(str))]
        # find single matches
        single_match_frame, multiple_match_frame = self.single_match_finder(preferenced, ['JoinIndex', 'JoinKey'],
                                                                            database_match_name)
        # Join back those where none of the potential matches had a parameter match
        no_match = input_frame[~(input_frame['JoinIndex'].astype(str) + input_frame['JoinKey'].astype(str)).isin(
            matched_frame['JoinIndex'].astype(str) + matched_frame['JoinKey'].astype(str))]
        return single_match_frame, multiple_match_frame._append(no_match)

    def param_matcher(self, single_match_frame):
        # returns values in dataframe where CHARACTERISTIC IN PARAMID
        # prepare regex column
        single_match_frame['S_CHARACTERISTIC_REGEX'] = ".* " + single_match_frame['S_CHARACTERISTIC'].astype(
            str).str.strip() + " .*"
        # prepare paramID
        single_match_frame['PARAMID_buffer'] = "  " + single_match_frame['PARAMID'].astype(str).str.strip() + "  "

        # match on characteristic IN paramid
        param_idx = [i for i, regex in enumerate(single_match_frame['S_CHARACTERISTIC_REGEX']) if
                     re.match(regex, single_match_frame.iloc[i]['PARAMID_buffer'], re.IGNORECASE)]
        param_match = single_match_frame.iloc[list(param_idx)]
        # only want where model method variant is reportable (could solve datatype misalignment issues)
        param_match = param_match[param_match['VARIANTID'] == 'Reportable']
        return param_match

    def remove_non_parameters(self, param_match):
        # prevent non parameters from matching a parameter!
        param_match = param_match[(param_match['DataType'] != 'Instrument') & (param_match['DataType'] != 'Reagent') & (
                param_match['TMAttribute'] != 'Y')]
        return param_match

    # returns those that are partners but not param matches, and those that are not partners nor param matches
    def partners_finder(self, single_match_frame, param_match, multi_param_match, unique_source_keys,
                        unique_database_keys):
        # get all param matches together to compare
        all_param_matches = param_match._append(multi_param_match)
        # those test that aren't represented in the param_match frame OR multi_param_match
        non_param_matches = single_match_frame[~(
                single_match_frame[unique_source_keys[0]].astype(str) + single_match_frame[
            unique_source_keys[1]].astype(str)).isin(
            all_param_matches[unique_source_keys[0]].astype(str) + all_param_matches[unique_source_keys[1]].astype(
                str))]

        # those test methods that are represented in the param_match frame
        params_and_partners = single_match_frame[(
                single_match_frame[unique_source_keys[0]].astype(str) + single_match_frame[
            unique_source_keys[1]].astype(str)).isin(
            param_match[unique_source_keys[0]].astype(str) + param_match[unique_source_keys[1]].astype(str))]
        # those rows of the test method that are repepresented in param BUT do not match on param
        partners = params_and_partners[~((params_and_partners[unique_source_keys[0]].astype(str) + params_and_partners[
            unique_source_keys[1]].astype(str) + params_and_partners[unique_database_keys[0]] + params_and_partners[
                                              unique_database_keys[1]]).isin(
            param_match[unique_source_keys[0]].astype(str) + param_match[unique_source_keys[1]].astype(str) +
            param_match[unique_database_keys[0]] + params_and_partners[unique_database_keys[1]]))]

        # find rows represented in multi_param_match
        multi_params_and_partners = single_match_frame[(
                single_match_frame[unique_source_keys[0]].astype(str) + single_match_frame[
            unique_source_keys[1]].astype(str)).isin(
            multi_param_match[unique_source_keys[0]].astype(str) + multi_param_match[unique_source_keys[1]].astype(
                str))]
        # those rows of the test method that are repepresented in multi param BUT do not match on param
        multi_partners = multi_params_and_partners[~((multi_params_and_partners[unique_source_keys[0]].astype(str) +
                                                      multi_params_and_partners[unique_source_keys[1]].astype(str) +
                                                      multi_params_and_partners[unique_database_keys[0]] +
                                                      multi_params_and_partners[unique_database_keys[1]]).isin(
            multi_param_match[unique_source_keys[0]].astype(str) + multi_param_match[unique_source_keys[1]].astype(
                str) + multi_param_match[unique_database_keys[0]] + multi_param_match[unique_database_keys[1]]))]
        return partners, non_param_matches, multi_partners

    def multi_param_match_finder(self, param_match, database_match_name):
        # finds the parameter matches where one TestMethodID or WORKITEMID connects to multiple Parameters
        # in param_match dataframe
        single_param_match, multi_param_match = self.single_match_finder(param_match, [database_match_name], 'PARAMID')
        return single_param_match, multi_param_match

    def single_option_param_adder(self, single, param_match, unique_source_keys, unique_database_keys,
                                  database_match_name):
        # Those that only have one param to be chosen to match are automatically considered a match
        # no point in sending it to offshore if there is only one option
        # "trash" variable is understood to not be used in this function
        one_param_option, trash = self.single_match_finder(single, [database_match_name, 'S_CHARACTERISTIC'], 'PARAMID')
        # remove those rows that had already been found in param_match
        one_param_option = one_param_option[~(one_param_option[unique_source_keys[0]].astype(str) + one_param_option[
            unique_database_keys[0]].astype(str)).isin(
            param_match[unique_source_keys[0]].astype(str) + param_match[unique_database_keys[0]].astype(str))]
        # combine single options with the parameter matches and recognize them as parameter matches
        param_match = param_match._append(one_param_option)

        return param_match

    def prepare_for_manual_intervention(self, single, unique_source_keys, unique_database_keys, database_match_name):
        # database match name should be WORKITEMID as strings
        # unique source keys = join index join key
        # unique database keys = compjoinindex compjoin key  OR index1, S_GCAS @matt

        # Seperate rows that are reportable parameters
        # parameter match a characterisitic

        # DISCERN PARAM MATCH ROWS
        # check for param matches to determine how you treat the data
        param_match = self.param_matcher(single)
        # add those rows that only had one option for a param match
        param_match = self.single_option_param_adder(single, param_match, unique_source_keys, unique_database_keys,
                                                     database_match_name)
        # find rows where one test method has multiple PCI's that match the PARAMID
        param_match, multi_param_match = self.multi_param_match_finder(param_match, database_match_name)
        # DISCERN PARAM PARTNERS and NON MATCHES
        # it is understood that multi_partners are not used in this functions
        partners, non_param_matches, multi_partners = self.partners_finder(single, param_match, multi_param_match,
                                                                           unique_source_keys, unique_database_keys)

        return param_match, partners, non_param_matches, multi_param_match

    def manage_column_ordering(self, input_frame, test_method_identifier):
        # formats the output for testing to be palateable
        col_order = ['EDIT Method Match Choice', 'VIEW ' + test_method_identifier, 'VIEW Workitem ID',
                     'VIEW Characteristic', 'VIEW Param ID', 'VIEW Variant ID'] + list(input_frame.columns)
        input_frame['VIEW ' + test_method_identifier] = input_frame[test_method_identifier]
        input_frame['VIEW Workitem ID'] = input_frame['WORKITEMID']
        input_frame['VIEW Characteristic'] = input_frame['S_CHARACTERISTIC']
        input_frame['VIEW Param ID'] = input_frame['PARAMID']
        input_frame['VIEW Variant ID'] = input_frame['VARIANTID']
        input_frame = input_frame.reindex(col_order, axis=1)
        return input_frame

    def manage_duplicated_info(self, input_frame, match_columns):
        input_frame = input_frame.drop_duplicates(subset=match_columns)
        return input_frame

    def output_manual_intervention(self, single, multiple, non_param_matches, multi_param_match, match_columns,
                                   test_method_identifier, method_type):
        # formats and writes the excel file outputs in such a way that the data is easily read and decisions are made
        # this is the frame that is single matches but we're not sure which parameter is the reportable one
        param_descision_frame = non_param_matches._append(multi_param_match)

        # Order specific columns first that will be useful for offshore matching
        single = self.manage_column_ordering(single, test_method_identifier)
        multiple = self.manage_column_ordering(multiple, test_method_identifier)
        param_descision_frame = self.manage_column_ordering(param_descision_frame, test_method_identifier)

        single = self.manage_duplicated_info(single, match_columns)
        multiple = self.manage_duplicated_info(multiple, match_columns)
        param_descision_frame = self.manage_duplicated_info(param_descision_frame, match_columns)

        # Create Excel Files to be edited manually
        self.excel(single, method_type + '_single_matches_FOR_INTERVENTION')
        self.excel(multiple, method_type + '_multiple_matches_FOR_INTERVENTION')
        self.excel(param_descision_frame, method_type + '_param_decisions_FOR_INTERVENTION')

    def add_missing_duplicates_from_manual(self, manual_input, original_input, match_columns):
        manual_input = manual_input[manual_input['EDIT Method Match Choice'] == 'Y']
        # tried this but duplicate axis problems occureed, the merge should do the trick
        # output = original_input[original_input[unique_fields].isin(manual_input[unique_fields]).sum(axis = 1) == len(unique_fields)]
        output = pd.merge(original_input, manual_input[match_columns])
        return output

    # ---------------------------------------------------------------------------
    # DESCRIPTION: To properly assign display formats and transform rules
    #              (applies to create_display_format and create_transform_rule below)
    # INPUTS:
    #     staging_df - the frame that is being loaded into labvantage (specparamitems, paramlistitem)
    #     intermediate_df - the frame that was created by the transformation sections of the tool
    # OUTPUTS:
    #     staging_df - now with transform rules / displayformat added
    # NOTES: The logic for assigning these two fields should be identical any changes to one should be reflected in the other
    # REVISION HISTORY
    # Name            Date         Reason                                   Github Commit
    # Patrick Bray    09/10/2020  Created
    # Patrick Bray    10/12/2020  missing transform rules from model        implement display format improvement
    # Patrick Bray    10/14/2020  resolved error casting decimal place as int  cast decimal place as int
    # ---------------------------------------------------------------------------
    def create_display_format(self, staging_df, intermediate_df):
        # Ensure that the dislayformat comes from the decimal place field, unless the method is matched to a model (suggested or approved)
        staging_df['zero_series'] = '0'
        intermediate_df.DecimalPlace = intermediate_df.DecimalPlace.replace('', -1)
        intermediate_df['DecimalPlace'] = intermediate_df.DecimalPlace.astype(int)
        staging_df.loc[
            intermediate_df['DecimalPlace'] >= 0, 'DISPLAYFORMAT'] = '0.' + intermediate_df.DecimalPlace.astype(
            int) * staging_df.zero_series
        intermediate_df.DecimalPlace = intermediate_df.DecimalPlace.replace(-1, '')

        staging_df['DISPLAYFORMAT'] = staging_df['DISPLAYFORMAT'].replace('0.', '0')
        staging_df = staging_df.drop(['zero_series'], axis=1)
        staging_df = staging_df.fillna('')

        # write over with model method data where model matches
        partners_list = ['Partners', 'Non Partner', 'Suggested Partner']
        staging_df.loc[intermediate_df['MM_MatchID'].isin(partners_list), 'DISPLAYFORMAT'] = intermediate_df[
            'DISPLAYFORMAT']
        return staging_df

    def create_transform_rule(self, staging_df, intermediate_df):
        # populate transform rule from model methods
        intermediate_df['TRANSFORMRULE'] = intermediate_df.apply(
            lambda x: self.extract_transform_rule(str(x['DISPLAYFORMAT'])), axis=1)
        staging_df.loc[intermediate_df['DecimalPlace'] != '', 'TRANSFORMRULE'] = 'round([this],' + intermediate_df[
            'DecimalPlace'].astype(str) + ')'

        # write over with model method data where model matches
        partners_list = ['Partners', 'Non Partner', 'Suggested Partner']
        staging_df.loc[intermediate_df['MM_MatchID'].isin(partners_list), 'TRANSFORMRULE'] = intermediate_df[
            'TRANSFORMRULE']
        return staging_df

    def extract_transform_rule(self, display_format):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: reads a display_format string and returns the matching transform_rule string
        # INPUTS:
        #       display_format: string of display format e.g. 0.000
        # OUTPUTS:
        #       transform_rule: string of transform rule e.g. round([this],3)
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    9/25         Created   None
        # ---------------------------------------------------------------------------
        # remove the period leaving only zeros
        display_format = display_format.replace('.', '')
        # return blanks when display formats are blank or not in proper format
        if display_format == '':
            transform_rule = ''
        else:
            if (display_format[0] != '0') | (display_format[-1] != '0'):
                transform_rule = ''
            else:
                # create transform rule
                transform_rule = 'round([this],' + str(len(display_format.strip()) - 1) + ')'
        return transform_rule

    def write_pickle_dataframe(self, df, name_string):
        # TO AZURE STORAGE
        # same of this method is misleading. df is actually a string!
        print(f'Running write_pickle_dataframe for file {name_string} and following data: {df[:10]}...')
        temp_dir = tempfile.gettempdir()  # sys temp
        temp_file_path = os.path.join(temp_dir, f"{name_string}.pickle")
        with open(temp_file_path, 'wb') as temp_file:
            print(f'Writing {name_string} to {temp_file_path}...')
            pickle.dump(df, temp_file)
            print(f'Pickle saved in {temp_file_path}!')

    def read_pickle_dataframe(self, name_string):
        # TO AZURE STORAGE
        print('read_pickle_dataframe...')
        temp_dir = tempfile.gettempdir()  # sys temp
        print('Reading from', temp_dir + '\\' + name_string + '.pickle', '...')
        with open(temp_dir + '\\' + name_string + '.pickle', 'rb') as f:
            out_df = pickle.load(f)
            print('Picle extracted,')
        if type(out_df) == 'DataFrame':
            out_df = out_df.fillna('')
        return out_df

    def assign_unique_id(self, df, id_field, unique_fields, new_field_name, start_sequence=1):
        # ---------------------------------------------------------------------------
        # DESCRIPTION: creates a new column for each unique set of "unique_fields" on each "id_field" in df
        # INPUTS:
        #       df - dataframe for trasnformation
        #       id_field - string of id field, used to start at 1 for each new id
        #       unique_fields - unique combo of fields that each get a new id
        #       new_field_name - name of field to store unique id
        # OUTPUTS:
        #       df - dataframe with column added
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        #
        # ---------------------------------------------------------------------------
        # drop duplicates on every field and store in seperate df
        df_drop_duplicates = df.drop_duplicates(subset=[id_field] + unique_fields)
        df_drop_duplicates = df_drop_duplicates.sort_values(id_field)
        # assign unique ID's starting over at 1 for each id_field
        id_list = list(df_drop_duplicates[id_field])
        counts = {i: id_list.count(i) for i in id_list}.values()
        outID = [list(range(start_sequence, x + start_sequence)) for x in counts]
        df_drop_duplicates[new_field_name] = sum(outID, [])
        # merge back unique id's to corresponding fields, bringing back the lost duplicates
        df = df.merge(df_drop_duplicates, on=[id_field] + unique_fields, how='left')
        return df[new_field_name]

    def cast_to_int(self, pd_series):
        # accepts a pandas series and casts all those rows in it not empty strings to ints
        pd_series.loc[pd_series != ''] = pd_series[pd_series != ''].astype(int)
        return pd_series

    def load_checker(self):
        # DESCRIPTION: manages input from user detecting a requested load
        # INPUTS:
        #     none
        # OUTPUTS:
        #     load_boolean - boolean variable, True if Loading, False if not
        # NOTES: <any caveats to running of this script>
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Matt Stoddard                 created
        # ---------------------------------------------------------------------------

        load_check = True
        while load_check:
            load_choice = input("Do you want to load data to NEXUS? (Y/N): ")

            if (load_choice == 'Y') | (load_choice == 'y'):

                confirm = input(
                    "ALL DATA WILL BE LOADED TO NEXUS after transformation. Proceed? (Y/N): ")

                if (confirm == 'Y') | (confirm == 'y'):
                    load_boolean = True
                    load_check = False
                    print("Proceeding WITH Data Load")
                elif (confirm == 'N') | (confirm == 'n'):
                    load_boolean = False
                    load_check = False
                    print("Running Tool WITHOUT Data Load")

            elif (load_choice == 'N') | (load_choice == 'n'):
                load_boolean = False
                load_check = False
                print("Running Tool WITHOUT Data Load")
        return load_boolean

    def point_to_environment(self, key):
        # DESCRIPTION: aligns the destination credentials in md load key by user request
        # INPUTS:
        #     key - instance of MD Load Key Class
        # OUTPUTS:
        #     key - instance of MD Load Key Class with dest_cred variable possibly redefined
        # REVISION HISTORY
        # Name            Date         Reason              Github Commit
        # Patrick Bray   12/4/2020     Created             Add Environment Pointing Capabilities, new MD_Load_Key Required
        # ---------------------------------------------------------------------------
        loop_check = True
        while loop_check == True:
            load_choice = input(
                "To which environment would you like to load?\n Type 'n' for MD Release, 'm' for MD Prod Stage: ")
            if load_choice.lower() == 'n':
                loop_check = False
                # Reset connections in Key file
                key.ref_cred = key.mdr
            elif load_choice.lower() == 'm':
                key.ref_cred = key.mdps
                loop_check = False
            else:
                print('Invalid Input\n')
        return key

    def fuzzy_merge(self, df_1, df_2, key1, key2, threshold=90, limit=2):
        # DESCRIPTION: performs inner merge based on string similarities between two fields accross two dataframes
        # INPUTS:
        # :param df_1: the left table to join
        # :param df_2: the right table to join
        # :param key1: key column of the left table
        # :param key2: key column of the right table
        # :param threshold: how close the matches should be to return a match, based on Levenshtein distance
        # :param limit: the amount of matches that will get returned, these are sorted high to low
        # OUTPUTS:
        #     df_1 - dataframe with boths keys and matches
        # NOTES: from Stack Overflow https://stackoverflow.com/questions/13636848/is-it-possible-to-do-fuzzy-match-merge-with-python-pandas
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    12/22        Created   None
        if len(df_1) == 0 or len(df_2) == 0:
            return df_1
        # convert series2 to list
        s = df_2[key2].tolist()
        # extracts into a list of # (limit) tuples. (field, match strength)
        m = df_1[key1].apply(lambda x: process.extract(x, s, limit=limit))
        # assign list value to df_1
        df_1.loc[:, 'match_tuple'] = m
        # explode list into series of tuples
        df_1 = df_1.explode('match_tuple')
        # split tuple into two columns (key2, and match_strength)
        df_1[[key2, 'match_strength']] = pd.DataFrame(df_1['match_tuple'].to_list(), index=df_1.index)
        # eliminate matches below the threshold
        df_1 = df_1[df_1['match_strength'] >= threshold]
        # remove unneeded fields
        df_1 = df_1.drop(['match_tuple', 'match_strength'], axis=1)
        return df_1

    def generate_unique_sql_string(self, series, sep='|', are_strings=False):
        # DESCRIPTION: returns a string from a series of data to be used in sql queries
        # OUTPUTS:
        #     id_str - string of unique data items sepereated by pipes
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    12/22        Created   None
        # ---------------------------------------------------------------------------
        if len(series) == 0:
            print('WARNING: Returning Empty String for SQL query IN')
            return ''
        # remove duplicates
        #series = series.drop_duplicates()
        if are_strings:
            # add quotes
            series = "'" + series + "'"
        # remove blank rows
        series = series[~series.str.lower().isin(self.site_info.none_list)]
        # convert to string
        id_str = series.str.cat(sep=sep)
        return id_str

    def generate_unique_order_sql_string(self, series):
        print('series to test', series)
        sum = 0
        num = len(series)
        # series = [series]
        print(num, "num")
        print(type(series), "num")
        order_condition = ""
        # series = '80715483', '80680632'
        print("check type", type(series))
        for (i, j) in itertools.zip_longest(series, range(0, num)):
            t = f"""'{i}', {j} ,"""
            print(t)
            order_condition = order_condition + t
        condition = order_condition.rstrip(',')
        print("condition", condition)
        return condition

    def match_best_keys(self, df, key1, key2, by):
        '''
        Measures the Levensheim distance between two series (key1, key2 - strings of column name)
        within a dataframe (df).
        The strongest matches between these two fields for each unique value in the a grouped by (by - string column name(s))
        are kept. Other duplicate values from the by field with weaker matches are deleted.
        '''
        if (not df.empty):
            df['match_strength'] = df.apply(lambda x: fuzz.ratio(x[key1], x[key2]), axis=1)
            # Match with the best parameter in that series
            idx = df.groupby(by)['match_strength'].transform(max) == df['match_strength']
            df = df[idx]
            df = df.drop('match_strength', axis=1)
        return df

    def dataframe_tolist(self, ID_todrop):
        '''
        Takes dataframe and create list of string
        '''
        try:
            temp_list = ID_todrop.values.tolist()
            lst_to_drop = []
            if len(temp_list) > 0:
                for val in temp_list:
                    for subval in val:
                        lst = subval.split('_')[0]
                        lst_to_drop.append(lst)
                return lst_to_drop
            else:
                lst_to_drop.append('0')
                return lst_to_drop
        except Exception as e:
            print('Error from dataframe_tolist method: ', str(e))
            return (str(e))

    def my_random_string(self, string_length=10):
        '''Returns a random string of length string_length.'''
        random = str(uuid.uuid4())
        random = random.upper()
        random = random.replace("-", "")
        return random[0:string_length]

    def create_nested_lst(self, lst, num):
        ''' will create nested list required for API'''
        i = 0
        new_list = []
        while i < len(lst):
            new_list.append(lst[i:i + num])
            i += num
        return new_list

    # S_QCMETHOD - API
    def qcmethod_addSDI_api_call(self, workitem_list, key_qcmethod_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in workitem_list:
            list_val.append('QCMethod')
            list_val.append(i[0])
            list_val.append('1')
            list_val.append(i[1])
            list_val.append('Sample')
            list_val.append('N')
            list_val.append('On Creation')
            list_val.append('OnCreation')
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append('Y')
        num = len(key_qcmethod_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_qcmethod_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    # S_QCMETHOD_WORKITEM API
    def qcmethod_addSDIDetail_api_call(self, workitem_list, key_qcmethod_addsdiDetail):
        '''
        addsdiDetail API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addsdiDetail request actions
        '''
        list_val = []

        for i in workitem_list:
            list_val.append('QCMethod')
            list_val.append('WorkItems')
            list_val.append(i[0])
            list_val.append('1')
            list_val.append(i[0])
            list_val.append(i[0])
        num = len(key_qcmethod_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_qcmethod_addsdiDetail, nested_val[i])))

        return nested_dict

    # SDIWORKSHEETRULE - QC METHOD - API
    def qcmethod_addSDIWorksheetRule_api_call(self, workitem_list, key_addsdiWorksheetRule):
        '''
        addSDIWorksheetRule API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addSDIWorksheetRule request actions
        '''
        list_val = []
        for i in workitem_list:
            list_val.append('QCMethod')
            list_val.append(i[0])
            list_val.append('1')
            list_val.append('PnG QCBatch LES Worksheet_W')
            list_val.append('0')
            list_val.append('C')
            list_val.append('D')
            list_val.append('default')
        num = len(key_addsdiWorksheetRule)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_addsdiWorksheetRule, nested_val[i])))

        return nested_dict

    # SDIWORKSHEETRULE - TEST METHOD - API
    def workitem_addSDIWorksheetRule_api_call(self, workitem_list, key_addsdiWorksheetRule_WI):
        '''
        addSDIWorksheetRule API template call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addSDIWorksheetRule request actions
        '''
        list_val = []
        for i in workitem_list:
            list_val.append('WorkItem')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append('PnGStandard WorkItem LES Workshee_W')
            list_val.append('0')
            list_val.append('C')
            list_val.append('D')
            list_val.append('default')
        num = len(key_addsdiWorksheetRule_WI)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_addsdiWorksheetRule_WI, nested_val[i])))

        return nested_dict

    # CHANGELOG API
    def changeLog_AddCheckOutSDI_main(self, unique_ID, key_col_changeLog, sdcid, site_code_str, assign_tag,
                                      changeRequestID, cat_allow=False, param_allow=False):
        '''
        Change log API main to create required format to process API POST requests
        Generic method call takes list of required unique ID and
        creates dictionary required for AddCheckOutSDI request API actions
        '''
        list_tmp = []

        for i in unique_ID:
            if cat_allow:
                list_tmp.append(sdcid)
                list_tmp.append(i[0])
                list_tmp.append(i[1])
                list_tmp.append('')
                list_tmp.append(changeRequestID)
                list_tmp.append(site_code_str)
            elif param_allow:
                list_tmp.append(sdcid)
                list_tmp.append(i[0])
                list_tmp.append(i[1])
                list_tmp.append(i[2])
                list_tmp.append(changeRequestID)
                list_tmp.append(site_code_str)
            else:
                list_tmp.append(sdcid)
                list_tmp.append(i[0])
                list_tmp.append(i[1])
                list_tmp.append('')
                list_tmp.append(changeRequestID)
                list_tmp.append(site_code_str)

        nested_list = self.create_nested_lst(list_tmp, len(key_col_changeLog))
        nested_dict = []
        for i in range(len(nested_list)):
            nested_dict.append(dict(zip(key_col_changeLog, nested_list[i])))
        return nested_dict

    # S_SAMPLINGPLAN TABLE API
    def samplingplan_addSDI_api_call(self, samplingplan_list, key_samplingplan_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in samplingplan_list:
            list_val.append('LV_SamplingPlan')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append('Y')
        num = len(key_samplingplan_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_samplingplan_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    # S_PROCESSTAGE API
    def processstage_addSDIDetail_api_call(self, processstage_list, key_processstage_addsdiDetail):
        '''
        addsdiDetail API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addsdiDetail request actions
        '''
        list_val = []

        for i in processstage_list:
            list_val.append('LV_SamplingPlan')
            list_val.append('process stage')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
        num = len(key_processstage_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_processstage_addsdiDetail, nested_val[i])))

        return nested_dict

    # S_SPDETAIL API
    def spdetail_addSDIDetail_api_call(self, spdetail_list, key_spdetail_addsdiDetail):
        '''
        addsdiDetail API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addsdiDetail request actions
        '''
        list_val = []

        for i in spdetail_list:
            list_val.append('LV_SamplingPlan')
            list_val.append('detail')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
        num = len(key_spdetail_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_spdetail_addsdiDetail, nested_val[i])))

        return nested_dict

    # S_SPITEM API
    def spitem_addSDIDetail_api_call(self, spitem_list, key_spitem_addsdiDetail):
        '''
        addsdiDetail API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addsdiDetail request actions
        '''
        list_val = []

        for i in spitem_list:
            list_val.append('LV_SamplingPlan')
            list_val.append('item')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
        num = len(key_spitem_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_spitem_addsdiDetail, nested_val[i])))

        return nested_dict

    # S_SPDETAILITEM API
    def spdetailitem_addSDIDetail_api_call(self, spdetailitem_list, key_spdetailitem_addsdiDetail):
        '''
        addsdiDetail API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addsdiDetail request actions
        '''
        list_val = []

        for i in spdetailitem_list:
            list_val.append('LV_SamplingPlan')
            list_val.append('item')
            list_val.append('detail')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
        num = len(key_spdetailitem_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_spdetailitem_addsdiDetail, nested_val[i])))

        return nested_dict

    # S_PRODUCTVARIANT TABLE API
    def prodvariant_addSDI_api_call(self, prodvariant_list, key_prodvariant_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in prodvariant_list:
            list_val.append('LV_ProdVariant')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
            list_val.append(i[14])
            list_val.append(i[15])
            list_val.append(i[16])
            list_val.append(i[17])
            list_val.append(i[18])
            list_val.append(i[19])
            list_val.append(i[20])
            list_val.append(i[21])
        num = len(key_prodvariant_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_prodvariant_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    def getscid(self, prodvariant_list):
        for i in prodvariant_list:
            return i[2]

    def prodvariant_addSDISpec_api_call(self, prodvariantid_list, prodvariant_addspec_list,
                                        key_productvariant_addsdispec):
        '''
        AddSDISpec  API call to create additional spec in product variant
        '''
        list_val = []
        for (i, j) in itertools.zip_longest(prodvariantid_list, prodvariant_addspec_list):
            list_val.append('LV_ProdVariant')
            list_val.append(i)
            list_val.append(j[2])
            list_val.append('Y')
            list_val.append('C')
            list_val.append('N')
        num = len(key_productvariant_addsdispec)
        nested_val_addsdispec = self.create_nested_lst(list_val, num)
        nested_dict_addsdispec = []
        for i in range(len(nested_val_addsdispec)):
            nested_dict_addsdispec.append(dict(zip(key_productvariant_addsdispec, nested_val_addsdispec[i])))
        return nested_dict_addsdispec

    def prodvariant_editSDISpec_api_call(self, prodvariantid_list, prodvariant_list, key_productvariant_addsdispec):
        '''
        AddSDISpec  API call to create additional spec in product variant
        '''
        list_val = []

        for i in prodvariantid_list:
            list_val.append('LV_ProdVariant')
            list_val.append(i)
            list_val.append(self.getscid(prodvariant_list))
            list_val.append('Y')
            list_val.append('C')
            list_val.append('N')
        num = len(key_productvariant_addsdispec)
        nested_val_addsdispec = self.create_nested_lst(list_val, num)
        nested_dict_addsdispec = []
        for i in range(len(nested_val_addsdispec)):
            nested_dict_addsdispec.append(dict(zip(key_productvariant_addsdispec, nested_val_addsdispec[i])))

        return nested_dict_addsdispec

    # Load a tm_frame via a csv before the spec is built
    def tm_frame_selection(self, tm_frame):
        # TO AZURE STORAGE
        # DEAD CODE
        '''
        this method will choose tm_frame from input path if it exits with name tm_frame_template
        '''
        file_path = Path(self.key.input_path + 'tm_frame_template' + '.csv')
        if file_path.is_file():
            tm_frame = self.help.read_excel(key.input_path + 'tm_frame_template' + '.csv')
            print('*** Choosen tm_frame template file ***')
            return tm_frame.fillna('')
        else:
            print('*** tm_frame without change ***')
            return tm_frame

    # Parameter List API Load
    # Paramlist, paramlistitem, param, paramlimits
    # paramlist TABLE API
    def paramlist_addSDI_api_call(self, paramlist_list, key_paramlist_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in paramlist_list:
            list_val.append('ParamList')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
            list_val.append(i[14])
            list_val.append(i[15])
            list_val.append(i[16])
            list_val.append(i[17])
            list_val.append(i[18])
            list_val.append(i[19])
            list_val.append(i[20])
            list_val.append(i[21])
            list_val.append(i[22])
            list_val.append(i[23])
            list_val.append('Y')
        num = len(key_paramlist_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_paramlist_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    # PARAM TABLE API
    def param_addSDI_api_call(self, param_list, key_param_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in param_list:
            list_val.append('Param')
            list_val.append(i[0])
            list_val.append(i[1])
        num = len(key_param_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_param_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    # paramlistitem API
    def paramlistitem_addSDIDetail_api_call(self, paramlistitem_list, key_paramlistitem_addsdiDetail):
        '''
        addsdiDetail API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addsdiDetail request actions
        '''
        list_val = []

        for i in paramlistitem_list:
            list_val.append('ParamList')
            list_val.append('param list items')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
            list_val.append(i[14])
            list_val.append(i[15])
            list_val.append(i[16])
            list_val.append(i[17])
            list_val.append(i[18])
            list_val.append(i[19])
            list_val.append(i[20])
            list_val.append(i[21])
            list_val.append(i[22])
            list_val.append(i[23])
            list_val.append(i[24])
            list_val.append(i[25])
            list_val.append(i[26])
            list_val.append(i[27])
            list_val.append(i[28])
            list_val.append(i[29])
            list_val.append(i[30])
            list_val.append(i[31])
            list_val.append(i[32])
            list_val.append(i[33])
            list_val.append(i[34])
            list_val.append('|split;split|')
        num = len(key_paramlistitem_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_paramlistitem_addsdiDetail, nested_val[i])))

        return nested_dict

    # paramlimits API
    def paramlimits_addSDIDetail_api_call(self, paramlimits_list, key_paramlimits_addsdiDetail):
        '''
        addsdiDetail API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for addsdiDetail request actions
        '''
        list_val = []

        for i in paramlimits_list:
            list_val.append('ParamList')
            list_val.append('Item Limits')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])

        num = len(key_paramlimits_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_paramlimits_addsdiDetail, nested_val[i])))

        return nested_dict

    def prefix_refsys(self, tm_origin, other_tm_num, ):
        other_tm_num = other_tm_num.upper()
        tm_origin = tm_origin.upper()
        # if application.contains("RECONTROL", flags=re.IGNORECASE, regex=True) == True | test_group.contains("BULK RECONTROL", flags=re.IGNORECASE, regex=True) == True:
        if "ASTM" in other_tm_num or "ASTM" in tm_origin:  # add to this
            return ("ASTM")
        elif "JECFA" in other_tm_num or "JECFA" in tm_origin:  # add to this
            return ("JECFA")
        elif "FDA" in other_tm_num or "FDA" in tm_origin:  # add to this
            return ("FDA")
        elif "FINAT" in other_tm_num or "FINAT" in tm_origin or "FTM" in tm_origin or "FTM" in other_tm_num:  # add to this
            return ("FINAT")
        elif "ISO" in other_tm_num or "ISO" in tm_origin:  # add to this
            return ("ISO")
        elif "AATCC" in other_tm_num or "AATCC" in tm_origin:  # add to this
            return ("AATCC")
        elif "ANSI" in other_tm_num or "ANSI" in tm_origin:  # add to this
            return ("ANSI")
        elif "AOCS" in other_tm_num or "AOCS" in tm_origin:  # add to this
            return ("AOCS")
        elif "BAM" in other_tm_num or "BAM" in tm_origin:
            return ("BAM")
        elif "BIS" in other_tm_num or "BIS" in tm_origin:
            return ("BIS")
        elif "CEN" in other_tm_num or "CEN" in tm_origin:
            return ("CEN")
        elif "CIE" in other_tm_num or "CIE" in tm_origin:
            return ("CIE")
        elif "DIN" in other_tm_num or "DIN" in tm_origin:
            return ("DIN")
        elif "EDANA" in other_tm_num or "EDANA" in tm_origin:
            return ("EDANA")
        elif "EPA" in other_tm_num or "EPA" in tm_origin:
            return ("EPA")
        elif "FEA" in other_tm_num or "FEA" in tm_origin:
            return ("FEA")
        elif "FEFCO" in other_tm_num or "FEFCO" in tm_origin:
            return ("FEFCO")
        elif "Hunter" in other_tm_num or "Hunter" in tm_origin:
            return ("Hunter")
        elif "ICP" in other_tm_num or "ICP" in tm_origin:
            return ("ICP")
        elif "INDA" in other_tm_num or "INDA" in tm_origin:
            return ("INDA")
        elif "JCIC" in other_tm_num or "JCIC" in tm_origin:
            return ("JCIC")
        elif "JIS" in other_tm_num or "JIS" in tm_origin:
            return ("JIS")
        elif "NIST" in other_tm_num or "NIST" in tm_origin:
            return ("NIST")
        elif "PSTC" in other_tm_num or "PSTC" in tm_origin:
            return ("PSTC")
        elif "MSTM" in other_tm_num or "MSTM" in tm_origin:
            return ("MSTM")
        elif "TAPPI" in other_tm_num or "TAPPI" in tm_origin or "TAPI" in other_tm_num or "TAPI" in tm_origin:
            return ("TAPPI")
        elif "SGS" in other_tm_num or "SGS" in tm_origin:
            return ("SGS")
        else:
            return tm_origin + ' ' + other_tm_num

    # Prefix TEST METHOD NAMING
    def tm_prefix_naming(self, tm_origin, test_method_specifics, other_tm_num, characteristic, characteristic_specifics,
                         is_id):
        # account for test methods that have an other_tm_num in test method specifics
        if characteristic.lower() != 'identification':
            name = self.origin_number_combo(tm_origin, other_tm_num, test_method_specifics,
                                            is_id) + ' ' + characteristic
            name = self.origin_remover(name)  # removes origin from all words in string except for the first
        if characteristic.lower() == 'identification':
            name = name + ' ' + characteristic_specifics
        return name

        # CHANGELOG API

    def changeLogTemp_AddCheckOutSDI_main(self, unique_ID, key_col_changeLog, sdcid, cat_allow=False,
                                          param_allow=False):
        '''
        Change log API main to create required format to process API POST requests
        Generic method call takes list of required unique ID and
        creates dictionary required for AddCheckOutSDI request API actions
        '''
        list_tmp = []

        for i in unique_ID:
            if cat_allow:
                list_tmp.append(sdcid)
                list_tmp.append(i[0])
                list_tmp.append(i[1])
                list_tmp.append('')
                list_tmp.append(i[2])
                list_tmp.append(i[3])
            elif param_allow:
                list_tmp.append(sdcid)
                list_tmp.append(i[0])
                list_tmp.append(i[1])
                list_tmp.append(i[2])
                list_tmp.append(i[3])
                list_tmp.append(i[4])
            else:
                list_tmp.append(sdcid)
                list_tmp.append(i[0])
                list_tmp.append(i[1])
                list_tmp.append('')
                list_tmp.append(i[2])
                list_tmp.append(i[3])

        nested_list = self.create_nested_lst(list_tmp, len(key_col_changeLog))
        nested_dict = []
        for i in range(len(nested_list)):
            nested_dict.append(dict(zip(key_col_changeLog, nested_list[i])))
        return nested_dict

    def tm_frame_casting(self, tm_frame):
        tm_frame['TestMethodVersionID'] = tm_frame['TestMethodVersionID'].astype(int)
        tm_frame['Department'] = tm_frame['Department'].astype(str)
        tm_frame['ParamListVersionID'] = tm_frame['ParamListVersionID'].astype(int)
        tm_frame['ParamSequence'] = tm_frame['ParamSequence'].astype(int)
        return tm_frame

    def data_pull_multiple_fp(self, gcas_str, site_code_str, gcasversion_str, fptype_str):
        new_arr_list = []
        df_componentEquivalents_list = []
        # iterates over 3 lists and till all are exhausted
        for (a, b, c, d) in itertools.zip_longest(gcas_str, site_code_str, gcasversion_str, fptype_str):
            print(a, b, c, d)
            new_arr_new, units_dict_new, df_componentEquivalents_new = ev.data_pull(a, b, c, d, help, site_info,
                                                                                    key)
            new_arr_list.append(new_arr_new)
            df_componentEquivalents_list.append(df_componentEquivalents_new)
        final_new_arr = pd.concat(new_arr_list)
        final_df_CE = pd.concat(df_componentEquivalents_list)
        return final_new_arr, final_df_CE, units_dict_new

    # Test Method API Load
    # workitem, workitemitem
    # workitem TABLE API
    def workitem_addSDI_api_call(self, workitem_list, key_workitem_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in workitem_list:
            list_val.append('WorkItem')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append('Y')
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
            list_val.append(i[14])
            list_val.append(i[15])
            list_val.append(i[16])
            list_val.append(i[17])
            list_val.append(i[18])
            list_val.append(i[19])
            list_val.append(i[20])
        num = len(key_workitem_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_workitem_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    # workitemitem TABLE API
    def workitemitem_addSDIDetail_api_call(self, workitemitem_list, key_workitemitem_addsdiDetail):
        '''
        AddSDIDetail API call to create required format to process API POST requests
        takes list of testmethod ID and workitemitemid from workitemitem table frame and creates nested
        dictionary required for AddSDIDetail request actions
        '''
        list_val = []

        for i in workitemitem_list:
            list_val.append('WorkItem')
            list_val.append('WorkItemItems')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
        num = len(key_workitemitem_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_workitemitem_addsdiDetail, nested_val[i])))

        return nested_dict

    # workiteminstrument TABLE API
    def workiteminstrument_addSDIDetail_api_call(self, workiteminstrument_list, key_workiteminstrument_addsdiDetail):
        '''
        AddSDIDetail API call to create required format to process API POST requests
        takes list of testmethod ID and workitemitemid from workiteminstrument table frame and creates nested
        dictionary required for AddSDIDetail request actions
        '''
        list_val = []

        for i in workiteminstrument_list:
            list_val.append('WorkItem')
            list_val.append('WorkItem Instrument')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
        num = len(key_workiteminstrument_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_workiteminstrument_addsdiDetail, nested_val[i])))

        return nested_dict

    # workitemreagenttype TABLE API
    def workitemreagenttype_addSDIDetail_api_call(self, workitemreagenttype_list, key_workitemreagenttype_addsdiDetail):
        '''
        AddSDIDetail API call to create required format to process API POST requests
        takes list of testmethod ID and workitemitemid from workiteminstrument table frame and creates nested
        dictionary required for AddSDIDetail request actions
        '''
        list_val = []

        for i in workitemreagenttype_list:
            list_val.append('WorkItem')
            list_val.append('WorkItem Reagent')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
        num = len(key_workitemreagenttype_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_workitemreagenttype_addsdiDetail, nested_val[i])))

        return nested_dict

    # sdiattribute TABLE API
    def attribute_addSDIAttribute_api_call(self, attribute_list, key_attribute_addsdiAttribute):
        '''
        AddSDIAttribute API call to create required format to process API POST requests
        takes list of attributeid and keyid1,keyid2,keyid3 from attribute table frame and creates nested
        dictionary required for AddSDIAttribute request actions
        '''
        list_val = []

        for i in attribute_list:
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
        num = len(key_attribute_addsdiAttribute)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_attribute_addsdiAttribute, nested_val[i])))

        return nested_dict

    # Specification API Load
    # spec, speclimittype, specparamitems, specrule
    # spec TABLE API
    def spec_addSDI_api_call(self, spec_list, key_spec_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of Specification ID and Specification Desc from spec table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in spec_list:
            list_val.append('SpecSDC')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append('Y')
        num = len(key_spec_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_spec_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    # speclimittype TABLE API
    def speclimittype_addSDIDetail_api_call(self, speclimittype_list, key_speclimittype_addsdiDetail):
        '''
        AddSDIDetail API call to create required format to process API POST requests
        takes list of Spec ID and Limittypesequence from speclimittype table frame and creates nested
        dictionary required for AddSDIDetail request actions
        '''
        list_val = []

        for i in speclimittype_list:
            list_val.append('SpecSDC')
            list_val.append('Limit Types')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
        num = len(key_speclimittype_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_speclimittype_addsdiDetail, nested_val[i])))

        return nested_dict

    # specrule TABLE API
    def specrule_addSDIDetail_api_call(self, specrule_list, key_specrule_addsdiDetail):
        '''
        AddSDIDetail API call to create required format to process API POST requests
        takes list of Spec ID and Rule No from specrule table frame and creates nested
        dictionary required for AddSDIDetail request actions
        '''
        list_val = []

        for i in specrule_list:
            list_val.append('SpecSDC')
            list_val.append('Spec Rules')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append('|split;split|')
        num = len(key_specrule_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_specrule_addsdiDetail, nested_val[i])))

        return nested_dict

    # specparamitems TABLE API
    def specparamitems_addSDIDetail_api_call(self, specparamitems_list, key_specparamitems_addsdiDetail):
        '''
        AddSDIDetail API call to create required format to process API POST requests
        takes list of Spec ID, Spec Version ID, Paramlist ID, Paramlist Version ID, Variant ID, Param and Paramtype from specparamitems table frame and creates nested
        dictionary required for AddSDIDetail request actions
        '''
        list_val = []

        for i in specparamitems_list:
            list_val.append('SpecSDC')
            list_val.append('Param Items')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
            list_val.append(i[14])
            list_val.append(i[15])
            list_val.append(i[16])
        num = len(key_specparamitems_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_specparamitems_addsdiDetail, nested_val[i])))

        return nested_dict

    # specparamlimits TABLE API
    def specparamlimits_addSDIDetail_api_call(self, specparamlimits_list, key_specparamlimits_addsdiDetail):
        '''
        AddSDIDetail API call to create required format to process API POST requests
        takes list of Spec ID, Spec Version ID, Paramlist ID, Paramlist Version ID, Variant ID, Param, Paramtype and Limittype Sequence from specparamlimits table frame and creates nested
        dictionary required for AddSDIDetail request actions
        '''
        list_val = []

        for i in specparamlimits_list:
            list_val.append('SpecSDC')
            list_val.append('Param Limits')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
        num = len(key_specparamlimits_addsdiDetail)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_specparamlimits_addsdiDetail, nested_val[i])))

        return nested_dict

    # Category TABLE API
    def category_addSDI_api_call(self, categoryid, key_category_addsdi):
        list_val = []
        list_val.append('Category')
        list_val.append(categoryid)
        list_val.append('LV_ProdVariant')
        num = len(key_category_addsdi)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_category_addsdi, nested_val[i])))

        return nested_dict

    # Takes changerequest longdescription as input and returns CategoryID trimmed to 40 characters
    def changerequest_input(self):
        loop_check = True
        while loop_check == True:
            cr_desc = input("Enter Change Request Description: ")
            if len(cr_desc) > 255:
                print('Maximum character should be 255')
            else:
                loop_check = False
        categoryid = cr_desc[0:40]
        return categoryid, cr_desc

    # Categoryitem TABLE API
    def prodvariant_addCategoryItem_api_call(self, categoryid, prodvariantid_list, key_prodvariant_addcategoryitem):
        '''
        AddCategoryItem API call to create required format to process API POST requests
        takes list of ProductVariant ID and Category ID and creates nested dictionary required for
        AddCategoryItem request actions
        '''
        list_val = []

        for i in prodvariantid_list:
            list_val.append('LV_ProdVariant')
            list_val.append(i)
            list_val.append(categoryid)
            list_val.append('N')
        num = len(key_prodvariant_addcategoryitem)
        nested_val = self.create_nested_lst(list_val, num)
        nested_dict = []
        for i in range(len(nested_val)):
            nested_dict.append(dict(zip(key_prodvariant_addcategoryitem, nested_val[i])))

        return nested_dict

    # s_product TABLE API
    def prod_addSDI_api_call(self, prod_list, key_prod_addsdi):
        '''
        AddSDI API call to create required format to process API POST requests
        takes list of testmethod ID and testmethod Desc from workitem table frame and creates nested
        dictionary required for AddSDI request actions
        '''
        list_val = []

        for i in prod_list:
            list_val.append('Product')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[2])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
            list_val.append(i[6])
            list_val.append(i[7])
            list_val.append(i[8])
            list_val.append(i[9])
            list_val.append(i[10])
            list_val.append(i[11])
            list_val.append(i[12])
            list_val.append(i[13])
            list_val.append(i[14])
            list_val.append(i[15])
            list_val.append(i[16])
            list_val.append(i[17])
            list_val.append('Y')
        num = len(key_prod_addsdi)
        nested_val_addsdi = self.create_nested_lst(list_val, num)
        nested_dict_addsdi = []
        for i in range(len(nested_val_addsdi)):
            nested_dict_addsdi.append(dict(zip(key_prod_addsdi, nested_val_addsdi[i])))

        return nested_dict_addsdi

    # s_productvariant EDIT TABLE API
    def prodvariant_editSDI_api_call(self, update_prodvariant_list, key_prodvariant_editsdi):
        list_val = []

        for i in update_prodvariant_list:
            list_val.append('LV_ProdVariant')
            list_val.append(i[0])
            list_val.append(i[1])
            list_val.append(i[3])
            list_val.append(i[4])
            list_val.append(i[5])
        num = len(key_prodvariant_editsdi)
        nested_val_editsdi = self.create_nested_lst(list_val, num)
        nested_dict_editsdi = []
        for i in range(len(nested_val_editsdi)):
            nested_dict_editsdi.append(dict(zip(key_prodvariant_editsdi, nested_val_editsdi[i])))

        return nested_dict_editsdi

    def get_change_log(self, changelogid=False, changerequestid=False, linksdcid=False, linkkeyid1=False,
                       linkkeyid2=False):
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = self.where
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"
        sql = "SELECT * FROM LV_SENSORY_PROD.CHANGELOG " + where
        df = self.sql_query_utility(sql)
        df = df.rename(columns=str.lower)
        return df

    def checkin_changelog(self, changelogid, headers, verify):
        url = key.ref_cred.url + '/actions'

        field_dictionary = {
            "sdcid": 'LV_ChangeLog',
            "changelogid": changelogid,
        }

        body = {'actionblock':
            [
                {'action':
                    {
                        'id': 'CheckInSDI',
                        'name': 'action',
                        'property': field_dictionary
                    }
                }
            ]
        }
        response = requests.post(url=url, json=body, headers=headers, verify=verify)
        return response

    def get_finished_product(self, result):
        finished_data = []
        for product in result:
            if product['PRODUCTCLASSIFICATION'] == 'Finished Product Part':
                data = {
                    "PRODVARIANTTYPE": product['SAMPLETYPEID'],
                    "S_PRODUCTID": product['S_PRODUCTID']
                }
                finished_data.append(data)

        return finished_data
#merge
    def get_PRODUCTIONSITEADDRESSID(self, new_arr, finished_product_list):
        id = []
        if finished_product_list != []:
            for fp in finished_product_list:
                fp_code = new_arr['FP_SITECODE'].drop_duplicates()
                id.append(fp_code)
        else:
            fp_code = new_arr['FP_SITECODE'].drop_duplicates()
            id.append(fp_code)
        return pd.DataFrame(id).reset_index(drop=True)
#merge
    def get_version(self, version, finished_product_list):
        id = []
        if finished_product_list != []:
            for fp in finished_product_list:
                version = version.drop_duplicates()
                id.append(version)
        else:
            version = version.drop_duplicates()
            id.append(version)
        return pd.DataFrame(id).reset_index(drop=True)

#tocheck
    def get_U_PROCESSNUM(self, new_arr, finished_product_list):
        self.excel(new_arr, 'new_arr_newtest')
        print('check 3')
        id = []
        if finished_product_list != []:
            print('check 4')
            for fp in finished_product_list:
                print('check 5', new_arr['S_GCAS'])
                gcas_code = new_arr['S_GCAS'].drop_duplicates()
                id.append(gcas_code)
        else:
            gcas_code = new_arr['S_GCAS'].drop_duplicates()
            id.append(gcas_code)
        return pd.DataFrame(id).reset_index(drop=True)

    def get_product_id(self, new_arr, product_data, finished_product_list, product_api_call_list):
        product_list = product_data.tolist()
        list = []
        pd_list = []
        for sm in product_api_call_list:
            if finished_product_list != [] and sm['SamplingPlanId']:
                pr = [x['S_PRODUCTID'] for x in finished_product_list if type(x) == dict]
                pdes = [x['S_PRODUCTID'] + ' Common ' + new_arr['FP_SITECODE'] for x in finished_product_list if
                        type(x) == dict]
                print("pdes 1", pdes)
                pdes = pd.DataFrame(pdes).reset_index(drop=True)
                print("pdes 3", pdes)
                return pd.DataFrame(pr), pd.DataFrame(pdes).reset_index(drop=True)
            elif finished_product_list != [] and not sm['SamplingPlanId']:
                for l in product_list:
                    sep = '_'
                    l = str(l)
                    n = l.split(sep, 1)[0]
                    list.append(n)
                    pdes = l.replace("_", " ")
                    pd_list.append(pdes)
                    # print("pdes2", pd_list)
                return list, pd_list
            else:
                return new_arr['S_GCAS'], new_arr['S_GCAS'] + ' Common ' + new_arr['FP_SITECODE']

#merge
    def get_prodvariant_type(self, new_arr, finished_product_list):
        if finished_product_list != []:
            return [x['PRODVARIANTTYPE'] for x in finished_product_list if type(x) == dict]
        else:
            return new_arr.apply(lambda x: self.rawmats(x['BAP_SAP_TYPE']), axis=1)

#remain
    def get_product_list(self, result, finished_product_list):
        if finished_product_list != []:
            return [x['S_PRODUCTID'] for x in finished_product_list if type(x) == dict]

        else:
            return [x['U_REFERENCEKEY'] for x in result if type(x) == dict]

#to implement
    def get_product_metadata(self, new_arr, finished_product_list, version):
        id = []
        productionsiteadd_id = []
        if finished_product_list != []:
            productvariant_type = [x['PRODVARIANTTYPE'] for x in finished_product_list if type(x) == dict]
            for fp in finished_product_list:
                id.append(version)
                # get_PRODUCTIONSITEADDRESSID
                productionsiteadd_id.append(new_arr['FP_SITECODE'])

        else:
            productvariant_type = new_arr.apply(lambda x: self.rawmats(x['BAP_SAP_TYPE']), axis=1)
            id.append(version)
            productionsiteadd_id.append(new_arr['FP_SITECODE'])

        return productvariant_type, pd.DataFrame(id).reset_index(
            drop=True), pd.DataFrame(productionsiteadd_id).reset_index(drop=True)

    def template_selection(self, product_api_call_list, sp_sourceLabel_list):
        template_list = []
        sp_sourceLabel_list_values = sp_sourceLabel_list.values.tolist()
        for sourceLabel_list_values in sp_sourceLabel_list_values:
            if sourceLabel_list_values == 'Retain':
                for i in product_api_call_list:
                    source_template = i["templates"]
                    source_template = source_template.split()
                    template_list.append(source_template)
            else:
                source_template = 'ReceptReq'
                source_template = source_template.split()
                template_list.append(source_template)
        df = pd.DataFrame(template_list)
        return df

    # Call the function to upload the file to Azure Blob Storage using SAS token
    def upload_file_to_azure_blob_with_sas(self, azure_blob_data, tag):
        print('running upload_file_to_azure_blob_with_sas... ')
        print('azure_blob_data'+azure_blob_data)
        print('tag='+tag)
        # TO AZURE STORAGE
        try:
            file_name = tag + datetime.now().strftime(" %m_%d %H_%M_%S") + '.csv'
            file_data = azure_blob_data.to_csv(None, sep=",")
            container_name = key.az_path
            blob_name = file_name
            account_url = f"https://{key.sa_account}.blob.core.windows.net"
            blob_service_client = BlobServiceClient(account_url=account_url,
                                                    credential={"account_name": key.sa_account,
                                                                "account_key": key.sa_account_key})
            blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
            blob_client.upload_blob(file_data, overwrite=True)
            return True  # Successful upload
            # account_url = f"https://{key.azure_storage_account}.blob.core.windows.net"
            # # blob_service_client = BlobServiceClient(account_url)
            # blob_url_with_sas = f"{account_url}/{key.azure_container_name}/{file_name}?{key.sas_token}"
            # # Get a BlobClient using the blob URL with SAS token
            # blob_client = BlobClient.from_blob_url(blob_url_with_sas)
            # # Upload the file to Azure Blob Storage
            # blob_client.upload_blob(file_data)
            # return True  # Successful upload
        except Exception as e:
            # Handle any exceptions that might occur during the upload
            print(f"An error occurred: {str(e)}")
            return False  # Upload failed

    def upload_review_file_to_azure_blob_with_sas(self, file_path, file_name):
        # TO AZURE STORAGE
        print('running upload_review_file_to_azure_blob_with_sas with')
        print('file_path='+file_path)
        print('file_name='+file_name)
        try:
            container_name = key.az_path
            blob_name = file_name
            account_url = f"https://{key.sa_account}.blob.core.windows.net"
            blob_service_client = BlobServiceClient(account_url=account_url,
                                                    credential={"account_name": key.sa_account,
                                                                "account_key": key.sa_account_key})
            blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
            with open(file_path + '\\' + file_name, "rb") as data:
                blob_client.upload_blob(data, overwrite=True)
            return True  # Successful upload

        except Exception as e:
            # Handle any exceptions that might occur during the upload
            print(f"An error occurred: {str(e)}")
            return False  # Upload failed

    def get_product_version_id(self, prod_id_var):
        prod_id_var = pd.DataFrame(prod_id_var)
        id = []
        if prod_id_var.empty:
            print("empty product")
            id.append('1')
        else:
            VERSIONID = prod_id_var['PRODUCTVERSIONID']
            VERSIONSTATUS = prod_id_var['VERSIONSTATUS']

            for pd_id, pd_ve in itertools.zip_longest(VERSIONID, VERSIONSTATUS):
                # for pd_id, pd_ve in itertools.zip_longest(prod_id_var['PRODUCTVERSIONID'], prod_id_var['VERSIONSTATUS']):
                if pd_ve == 'P':
                    id.append(pd_id)
                else:
                    print('status :', pd_ve)
                    print('version id :', pd_id)
                    data = int(pd_id) + 1
                    data = str(data)
                    id.append(data)
        return pd.DataFrame(id).reset_index(drop=True)

    def sql_query_utility(self, sql):
        # accepts a string to use as query from md_automation
        # dsn_tns = cx_Oracle.makedsn(self.key.ref_cred.makedsn1, self.key.ref_cred.makedsn2,
        #                             self.key.ref_cred.makedsn3)
        # pool = cx_Oracle.SessionPool(dsn=dsn_tns, homogeneous=False, encoding="UTF-8")
        # conn = pool.acquire(user=self.key.ref_cred.user, password=self.key.ref_cred.password)
        #'oracle://' + self.user + ':' + self.password + '@' + self.makedsn1 + ':' + self.makedsn2 + '/' + self.makedsn3
        oracle_db = sa.create_engine('oracle://' + self.key.ref_cred.user + ':' + self.key.ref_cred.password + '@' + self.key.ref_cred.makedsn1 + ':' + self.key.ref_cred.makedsn2 + '/' + self.key.ref_cred.makedsn3)
        # engine = sa.create_engine("oracle+cx_oracle://usr:pswd@localhost/?service_name=orclpdb1",
        #                                   arraysize=1000)

        conn = oracle_db.connect()
        df = pd.read_sql(sql, con=conn)
        df.columns = df.columns.str.upper()
        conn.close()
        return df.fillna('')

    def get_version_status_id(self, id_var):
        id_var = pd.DataFrame(id_var)
        id = []
        ver = []
        if id_var.empty:
            print("empty spec or ")
            id.append('1')  ,ver.append('P')
        else:

            if 'SAMPLINGPLANVERSIONID' in id_var.columns:
                print('Sampling plan case')
                VERSIONID = id_var['SAMPLINGPLANVERSIONID']
                VERSIONSTATUS = id_var['SP_VERSIONSTATUS']

            elif 'SPECVERSIONID' in id_var.columns:
                print('Specification case')
                VERSIONID = id_var['SPECVERSIONID']
                VERSIONSTATUS = id_var['SPEC_VERSIONSTATUS']

            for pd_id, pd_ve in itertools.zip_longest(VERSIONID, VERSIONSTATUS):
                # for pd_id, pd_ve in itertools.zip_longest(prod_id_var['PRODUCTVERSIONID'], prod_id_var['VERSIONSTATUS']):
                if pd_ve == 'P':
                    id.append(pd_id) ,ver.append('P')
                elif pd_ve == 'C':
                    id.append(pd_id)  ,ver.append('C')
                else:
                    print('status :', pd_ve)
                    print('version id :', pd_id)
                    data = int(pd_id) + 1
                    data = str(data)
                    id.append(data) ,ver.append('P')
        return pd.DataFrame(id).reset_index(drop=True) , pd.DataFrame(ver).reset_index(drop=True)