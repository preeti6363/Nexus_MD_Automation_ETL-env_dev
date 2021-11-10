# Performs the necessary transformations to present and accept data from the user interface
import pandas as pd
import numpy as np

class UI_Transformation:
    def __init__(self, help, test, site_info, key):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
    # PRE EXECUTION CHECKLIST
    def pre_execution_checklist_main(self, prod_frame, tm_frame, new_arr):
        return prod_frame, tm_frame, new_arr

    def output_product_df(self, prod_frame):
        pass

    def remove_select_products(self, prod_frame, tm_frame, new_arr):
        return prod_frame, tm_frame, new_arr

    def output_tm_df(self, tm_frame):
        pass
    
    # Multiple Finished Product Selection
    def retrieve_fp_info(self):
        # placeholder until this data can be input from the UI
        gcas_str = ['80305406']
        site_code_str = ['1725']
        # gcasversion_str = ['001','001', '002', '001']
        # fptype_str = ['Finished Product Part','Finished Product Part','Finished Product Part','Finished Product Part']
        return gcas_str, site_code_str