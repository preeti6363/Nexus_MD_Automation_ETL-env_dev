import pandas as pd
import numpy as np
import pickle
from datetime import datetime
class Testing:
    def __init__(self, help, key):
        self.help = help
        self.key = key

    def TestIn(self, excel_name, specific_transformation, help, key): #reads in prefabricated test data

        output = pd.read_csv(key.test_path + excel_name + '.csv', index_col = 0)
        print('Length of Input: ',len(output))
        output = specific_transformation(output)
        output = output.fillna('')
        return output

    def TestOut(self, real_output, expected_output_excel, specific_transformation, help, key): # reads in fabricated results and compares them to actual results
        expected_output_df = pd.read_csv(key.test_path + expected_output_excel + '.csv', index_col = 0) # reads in expected output
        expected_output_df = specific_transformation(expected_output_df)# provides type transformations based on issues importing from excel
        real_output = real_output.fillna('')
        differences = expected_output_df[~expected_output_df.apply(tuple,1).isin(real_output.apply(tuple,1))] 
        differences2 = real_output[~real_output.apply(tuple,1).isin(expected_output_df.apply(tuple,1))] # creates dataframe that finds differences in df row
        if (len(differences) == 0) & (len(expected_output_df) == len(real_output)):
            print('Pass')
        else:
            print('Fail')
        print("Length of Expected Output: " , len(expected_output_df) , "\nLength of Real Output:  ", len(real_output)) # compares lengths
        help.excel(real_output, expected_output_excel + '_real')
        print("EXPECTED OUTPUT\n" , differences)
        print("REAL OUTPUT\n", differences2)



    #CUSTOM FUNCTIONS TO ALLOW FOR UNIQUE TESTING FOR EACH ITEM
    def vendor_assignment_transformation(self, new_arr):
        new_arr['ACTIVATED'] = new_arr['ACTIVATED'].astype(str).str.upper()
        new_arr['AUTHORIZED_TO_PRODUCE'] = new_arr['AUTHORIZED_TO_PRODUCE'].astype(str).str.upper()
        new_arr['AUTHORIZED_TO_USE'] = new_arr['AUTHORIZED_TO_USE'].astype(str).str.upper()
        new_arr = new_arr.fillna('')
        return new_arr

    def string_transformation(self, frame_in):
        frame_out = frame_in.fillna('')
        frame_out = frame_out.astype(str)
        return frame_out




    # AUTOMATED REGRESSION TEST PACKAGE
    def find_diffs(self, new_output_df, old_output_df):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: finds rows that have changed between two files and returns two dataframes indicating what has changed
        # INPUTS:
        #       new_output_df - df of what the output of some function is now
        #       old_output_df - df of what the output of some function used to be
        # NOTES: # number of columns must be the same or else everything will get returned
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    9/25         Created   None
        #---------------------------------------------------------------------------
        expected_output_diffs = old_output_df[~old_output_df.apply(tuple,1).isin(new_output_df.apply(tuple,1))] 
        real_output_diffs = new_output_df[~new_output_df.apply(tuple,1).isin(old_output_df.apply(tuple,1))]
        return real_output_diffs, expected_output_diffs

    def publish_diffs(self, dataframe_name, report_file_name, real_output_diffs, expected_output_diffs, uniqueID):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: takes results of regression test for a single file and publishes the results to excel and text files
        # INPUTS:
        #       dataframe_name - string with the dataframe name being analyzed in this test
        #       report_file_name - string with txt file name for report
        #       real_output_diffs - df of rows changed by code change in new output
        #       expected_output_diffs - df of rows changed by code change in old output
        #       unique_id - list or string of columns used to join real_output_diffs and expected_output_diffs
        # NOTES: # number of columns must be the same
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    9/25         Created   None
        #---------------------------------------------------------------------------
        if len(real_output_diffs) == 0 & len(expected_output_diffs) == 0:
            # if the two dataframes are the same
            # create output string
            output_string = dataframe_name + ' passes regression'
            # save to report file
            report_file = open(self.key.path + report_file_name, 'a')
            report_file.write('\n' + output_string)
            # print
            print(output_string)
        else:
            # create output string
            output_string = '\n' + dataframe_name + ' fails regression\n   ' + str(len(expected_output_diffs)) + ' rows from originial input were changed\n   ' + 'See file in "Output" folder ' + dataframe_name + '_regression'
            # save to report file
            report_file = open(self.key.path + report_file_name, 'a')
            report_file.write(output_string)
            # print
            print(output_string)

            diffs_merged = self.format_diffs(real_output_diffs, expected_output_diffs, dataframe_name, uniqueID)
            self.help.excel(diffs_merged, dataframe_name + '_regression')

    def format_diffs(self, real_output_diffs, expected_output_diffs, dataframe_name, uniqueID):
        # formats the differences dataframes into a single, readable format
        diffs_merged = pd.merge(expected_output_diffs, real_output_diffs, on = uniqueID, how = 'outer', suffixes = ('_OLD', '_NEW'))
        diffs_merged = self.sort_cols_regression(diffs_merged, real_output_diffs, expected_output_diffs)
        diffs_merged = self.add_columns_changed(diffs_merged, uniqueID)
        return diffs_merged

    def add_columns_changed(self, diffs_merged, uniqueID):
        # adds two columns to the diffs merged dataframe
        # Cols_Changed = list of all columns with a difference between new and old
        # Num_Cols_Changed = lengths of that list
        
        # Divide out old and new dataframes
        # this is different from real/expected_output_diffs because the sorting and inclusion of missing rows 
        new_diffs_merged, old_diffs_merged = self.divide_new_old(diffs_merged.copy(), uniqueID)

        # create boolean dataframe indicating changes between old and new dataframes
        # True means the cells are the same
        diff_boolean_df = new_diffs_merged == old_diffs_merged
        diffs_merged['Cols_Changed'] = diff_boolean_df.apply(lambda x: list(x.index[x == False]), axis = 1)
        diffs_merged['Num_Cols_Changed'] = diffs_merged.apply(lambda x: len(x.Cols_Changed), axis = 1)

        return diffs_merged

    def divide_new_old(self, diffs_merged, uniqueID):
        # splits merged diffs dataframe into two dataframes of the old and new columns
        old_cols = [col for col in list(diffs_merged.columns) if '_OLD' in col]
        new_cols = [col for col in list(diffs_merged.columns) if '_NEW' in col]

        old_diffs_merged = diffs_merged[old_cols]
        new_diffs_merged = diffs_merged[new_cols]

        # remove old and new from column names
        old_cols_clean = [col.replace('_OLD', '') for col in list(old_diffs_merged.columns)]
        new_cols_clean = [col.replace('_NEW', '') for col in list(new_diffs_merged.columns)]

        old_diffs_merged.columns = old_cols_clean
        new_diffs_merged.columns = new_cols_clean

        # remove unique ID(s) column(s) from dataframes
        old_diffs_merged = old_diffs_merged[old_diffs_merged.columns.difference(list(uniqueID))]
        new_diffs_merged = new_diffs_merged[new_diffs_merged.columns.difference(list(uniqueID))]
                
        return new_diffs_merged, old_diffs_merged

    def sort_cols_regression(self, diffs_merged, real_output_diffs, expected_output_diffs):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: reorders the columns of a merged dataframe with the new and old columns alternating
        # OUTPUTS:   
        #     diffs_merged - input dataframe now with columns reordered
        # NOTES: # number of columns must be the same
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    9/25         Created   None
        #---------------------------------------------------------------------------
        expected_cols = expected_output_diffs.columns
        merged_cols = []

        # create list of each columns alternating
        for i, real_col in enumerate(real_output_diffs):
            merged_cols = merged_cols + [expected_cols[i] + '_OLD']
            merged_cols = merged_cols + [real_col + '_NEW']
        # convert list to series
        merged_cols = pd.Series(merged_cols)
        # reorder the columns according to new order
        diffs_merged = diffs_merged.reindex(merged_cols, axis=1)
        return diffs_merged

    def uniform_sort_dataframe(self, df):
        # sorts a dataframe by each column that it contains in order
        df = df.sort_values(list(df.columns))
        return df
    
    def pickle_and_unpickle(self, df):
        # pickles a dataframe and then recreates it from that pickle file
        # thought to be useful for comparing a live dataframe with a previously pickled one
        with open(self.key.test_path + 'df.pickle', 'wb') as f:
            pickle.dump(df, f)
        df = self.help.read_pickle_dataframe('df')
        return df

    def individual_regression_test(self, new_output_df, old_output_df, dataframe_name, report_file_name, uniqueID):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: performs a regression test comparing two files together and publishing the differences in a readable fashion
        # INPUTS:
        #       new_output_df - dataframe after change to the code was made
        #       old_output_df - dataframe before change to the code was made
        #       dataframe_name - string with the dataframe name being analyzed in this test
        #       report_file_name - string with txt file name for report
        #       unique_id - list or string of columns used to join real_output_diffs and expected_output_diffs
        # NOTES: # number of columns must be the same
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    9/25         Created   None
        #---------------------------------------------------------------------------
        new_output_df = self.uniform_sort_dataframe(new_output_df)
        old_output_df = self.uniform_sort_dataframe(old_output_df)
        new_output_df = self.pickle_and_unpickle(new_output_df)
        old_output_df = self.pickle_and_unpickle(old_output_df)
        real_output_diffs, expected_output_diffs = self.find_diffs(new_output_df, old_output_df)
        self.publish_diffs(dataframe_name, report_file_name, real_output_diffs, expected_output_diffs, uniqueID)

    def create_report_file(self, report_file_name):
        # takes string of report file name and creates or adds to this report file with run information
        report_file = open(self.key.path + report_file_name, 'a')
        report_file.write('\n\n' + 'Regression test performed at ' + datetime.now().strftime(" %m/%d %H:%M"))

    def regression_test_script(self, report_file_name, dataframe_list, old_dataframe_name_list):
        self.create_report_file(report_file_name)
        for i, new_df in enumerate(dataframe_list):
            old_df = self.help.read_pickle_dataframe(old_dataframe_name_list[i])
            self.individual_regression_test(new_df, old_df, old_dataframe_name_list[i], report_file_name, ['JoinIndex', 'JoinKey'])

    


