import pandas as pd
import numpy as np
from datetime import date,datetime
from pytz import timezone
today = date.today()

class Category_Load_Staging:
    def __init__(self, help, test, site_info, key):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key

    def create_category_item(self, staging_frame_list, id_field_list, sdcid_list):
        #---------------------------------------------------------------------------
        # DESCRIPTION: creates a category item table for a load
        # INPUTS:
        #       staging_frame_list - list of all staging frames to recieve categories
        #       id_fields - list of all id's to be linked to those dataframes (same order)
        #       sdcid_list - list of all sdcid's cooresponding to the master data type (same order)
        # OUTPUTS:
        #       category_item_table - category item table ready to load to LabVantage
        # NOTES:
        # REVISION HISTORY
        # Name            Date         Reason    Github Commit
        # Patrick Bray    10/19/2020    Created    create categories
        # instantiate dataframes
        category_item_table = pd.DataFrame()
        # add each master data type to the category item table
        for i, staging_frame in enumerate(staging_frame_list):
            # create temporary empty dataframe for newest datatype
            category_item_temp = pd.DataFrame()
            # only create for those that contain a category
            staging_frame = staging_frame[staging_frame['Category'] != '']
            category_item_temp['CATEGORYID'] = staging_frame['Category']
            category_item_temp['SDCID'] = sdcid_list[i]
            # references staging frame id
            category_item_temp['KEYID1'] = staging_frame[id_field_list[i]]
            # creation fields (universal)
            category_item_temp['MODDT'] = today.strftime("%d-%b-%Y")
            category_item_temp['MODBY'] = 'MD_AUTOMATION'
            category_item_temp['MODTOOL'] = 'AddSDI'
            category_item_temp['CREATEDT'] = today.strftime("%d-%b-%Y")
            category_item_temp['CREATEBY'] = 'MD_AUTOMATION'
            category_item_temp['CREATETOOL'] = 'AddSDI'
            # append the new datatype to the existing table
            category_item_table = pd.concat([category_item_table, category_item_temp], ignore_index = True)
        category_item_table = self.help.cleanup_dataframe(category_item_table)
        return category_item_table

    def create_category(self, category_item_table):
        # creates the category table ready for LabVantage
        category_table = category_item_table.drop('KEYID1', axis =1)
        category_table= category_table.drop_duplicates()
        category_table['ACTIVEFLAG'] = 'Y'
        return category_table

    def tag_category(self,staging_frame_list):
        # DESCRIPTION: Generating automatically Category column for given list 
        # INPUTS:  
        #     staging frame list 
        # OUTPUTS:   
        #     if Category columns is not available then assign it to provided dataframe
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason         Github Commit  
        # Siraz           Nov-2020     created        None
        # Patrick         Dec-4-2020    Add env tag   (NEW MD LOAD KEY) implemented env tag for categories, requests env from user 
        # Raviteja        Dec-9-2020    Add EST Time    
        #---------------------------------------------------  ------------------------
        assign_tag = "Auto-" + self.key.dest_cred.category_tag + '_' + datetime.now(timezone('EST')).strftime("%d-%b-%Y_%H:%M")
        for i in staging_frame_list:
            if 'Category' not in i.columns:
                i['Category'] = assign_tag
        return staging_frame_list, assign_tag