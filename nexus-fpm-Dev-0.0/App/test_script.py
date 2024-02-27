# This is an automated test script (unit test).
# Must have a folder titled "test_scripts"
# Must have the test script file in the "test_scripts" folder titled "FPM-NEXUS Master Data Tool Test Scripts.xlsx".  NOTE: xlsx files are on .gitignore and therefore must be manually entered.
# Output is a new xlsx file, with the run date as the suffix.
# LIFECYCLE: This script is in the process of being approved by the business and QA, was developed by Jonathan Ficke

# External Moldules
import pandas as pd
import datetime
import os
import sys

# Modules within the nexus-fmp repository
import config as c
import fpm


# The Automated Test Script Class (e.g. Unit tests)
class Test:
    # Class Contructor.
    def __init__(self):
        print('Instantiated the "Test" class')
        self.root_path = os.path.dirname(os.path.abspath(__file__)) + '/'
        self.filename = self.root_path + 'test_scripts/FPM-NEXUS Master Data Tool Test Scripts.xlsx'
        self.test_script_columns = ['ID','Description of Action','Expected Results','Observed Result','Comments']
    
    # Loads the FPM data for a given finished product code.    
    def load_fpm_data(self,fpc,revision,etype):
        print('Loading Finished Product Code',fpc,'from Finished Product Manager')
        FPM = fpm.FPM(c.env(), c.un(), c.pw(),save_csv=True,save_json=True)
        df_dict = FPM.query(fpc,revision,etype)
        if (FPM.url != 'csv'):
            FPM.logout()
        return df_dict

    # Load the data in the Excel file into a dictionary of pandas DataFrames.
    def load_test_scripts(self):
        print('Loading Test Script Data')
        # Opens the ExcelFile and generates a list of sheet names.
        xl = pd.ExcelFile(self.filename)
        sheets = xl.sheet_names

        df_dict = {}
        # Loops thru each of the sheets loading the data into pandas DataFrames.
        for sheet in sheets:
            # Test to ensure the sheet is valid requirment data.
            if (len(sheet) == 8):
                print('PASS:',sheet, "- Loaded as DataFrame")
                df = pd.read_excel(self.filename,sheet,converters={'Expected Results':str,'NAME':str,'REVISION':str})
                df_dict[sheet] = df
            else:
                print('FAIL:',sheet, "- Did not load as the sheet did not conform to a valid requirements sheet")
        return df_dict        

    # Run Automated Test
    def run_tests(self):
        
        def add_to_results_df(result,df_results):
            data = [row['ID'],row['Description of Action'],row['Expected Result'],result,row['Comments']]
            df1 = pd.DataFrame([data],columns=cols)
            df_results = df_results._append(df1)
            return df_results

        def test_r3(value,expectd_result,name,no):
            result = (value == expected_result)
            if(result == True):
                result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be match the value of '"+value+"' in df_specs for '"  + name + "' No. '"+no+"'"
            else:
                result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be match the value of '"+value+"' in df_specs for '"  + name + "' No. '"+no+"'"
            return result2
        
        print('Running Tests...')
        
        # STEP 1: Load test script data.
        test_dict = self.load_test_scripts()
        # print(test_dict)

        # STEP 2: Loop thru the different test scripts.
        for key, test_sript_df in test_dict.items():
            
            # Parse Data to get the FPC, Revision, and enovia Type.
            fpc =  str(test_sript_df.loc[0]['NAME'])
            revision = str(test_sript_df.loc[0]['REVISION'])
            etype =  str(test_sript_df.loc[0]['TYPE'])
            print(fpc,revision,etype)

            # STEP 3: Fetch data from FPM.
            fpm_dict = self.load_fpm_data(fpc,revision,etype)

            # STEP 4: Conduct Automated Tests.
            cols = self.test_script_columns
            df_results = pd.DataFrame(columns=cols)
            for index,row in test_sript_df.iterrows():
                
                result2 = 'FAIL- NO AUTOMATED TEST FOUND'
                expected_result = str(row['Expected Result'])
                name = str(row['NAME'])
                revision = str(row['REVISION'])
                etype = str(row['TYPE'])
                no = str(row['NO'])
                if('.' in no):
                    no = no[:no.find('.')]
                id_ = str(row['ID'])
                
                # Test Cases for R1
                if(id_.startswith('R1.')):
                    # Test Case for R1.x
                    if(id_.startswith('R1.')):
                        df_parts = fpm_dict['df_parts']
                        parts = df_parts['NAME'].tolist()
                        result = str(expected_result) in parts
                        if(result == True):
                            result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_parts['NAME']"
                        else:
                            result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_parts['NAME']"

                # Test Cases for R2
                elif(id_.startswith('R2.')):
                    # Test Case for R2.1: Enovia Type
                    if(id_.startswith('R2.1.')):
                        df_parts = fpm_dict['df_parts']
                        df1 = df_parts[df_parts['NAME'] == name]
                        value = str(df1.iloc[0]['TYPE'])
                        result = (value == expected_result)
                        if(result == True):
                            result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                        else:
                            result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                
                    # Test Case for R2.2: Enovia Revision
                    elif(id_.startswith('R2.2.')):
                        df_parts = fpm_dict['df_parts']
                        df1 = df_parts[df_parts['NAME'] == name]
                        value = str(df1.iloc[0]['REVISION'])
                        result = (value == expected_result)
                        if(result == True):
                            result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                        else:
                            result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                
                    # Test Case for R2.3: Enovia Lifecycle State
                    elif(id_.startswith('R2.3.')):
                        df_parts = fpm_dict['df_parts']
                        df1 = df_parts[df_parts['NAME'] == name]
                        value = str(df1.iloc[0]['STATUS'])
                        result = (value == expected_result)
                        if(result == True):
                            result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                        else:
                            result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                
                    # Test Case for R2.4: Enovia Description
                    elif(id_.startswith('R2.4.')):
                        df_parts = fpm_dict['df_parts']
                        df1 = df_parts[df_parts['NAME'] == name]
                        value = str(df1.iloc[0]['DESCRIPTION'])
                        result = (value == expected_result)
                        if(result == True):
                            result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                        else:
                            result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                
                    # Test Case for R2.5: SAP Desription
                    elif(id_.startswith('R2.5.')):
                        df_parts = fpm_dict['df_parts']
                        df1 = df_parts[df_parts['NAME'] == name]
                        value = str(df1.iloc[0]['SAP_DESCRIPTION'])
                        result = (value == expected_result)
                        if(result == True):
                            result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                        else:
                            result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                
                    # Test Case for R2.6: SAP Type
                    elif(id_.startswith('R2.6.')):
                        df_parts = fpm_dict['df_parts']
                        df1 = df_parts[df_parts['NAME'] == name]
                        value = str(df1.iloc[0]['SAP_TYPE'])
                        result = (value == expected_result)
                        if(result == True):
                            result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
                        else:
                            result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be match the value of '"+value+"' in df_parts for '"  + name + "'"
            
                # Test Cases for R3
                elif(id_.startswith('R3.')):
                    df_specs = fpm_dict['df_specs']
                    df1 = df_specs[(df_specs['NAME'] == name) & (df_specs['NO'] == no)]
                    value = 'NULL'
                    
                    # Test Case for R3.1: No
                    if(id_.startswith('R3.1.')):
                        value = str(df1.iloc[0]['NO'])
                    
                    # Test Case for R3.2: Characteristic
                    elif(id_.startswith('R3.2.')):
                        value = str(df1.iloc[0]['CHARACTERISTICS'])
                    
                    # Test Case for R3.3: Characteristic Specifics
                    elif(id_.startswith('R3.3.')):
                        value = str(df1.iloc[0]['CHARACTERISTICS_SPECIFICS'])
                    
                    # Test Case for R3.4: Test Method Name.  NOTE: This can be zero to many, and requires specialized logic to compare the lists.
                    elif(id_.startswith('R3.4.')):
                        # Reduce list of names.revision to only their names.
                        print(df1)
                        print(type(df1.iloc[0]['TEST_METHOD_NAME']),df1.iloc[0]['TEST_METHOD_NAME'])
                        value = df1.iloc[0]['TEST_METHOD_NAME']
                        for i in range(0,len(value)):
                            s = str(value[i])
                            s = s[:s.find('.')]
                            value[i] = s
                        value.sort()

                        # Convert Expected Result to list.
                        s = expected_result
                        n = s.count(',')
                        expected_names = []
                        for i in range(0,n+1):
                            if(i<n):
                                v = s[:s.find(',')]
                                s = s[s.find(',')+1:]
                            else:
                                v = s
                            print('v',v)
                            print('expected_names',type(expected_names),expected_names)
                            expected_names._append(v)
                        expected_names.sort()
                        expected_result = expected_names
                        print('value',type(value),value)
                        print('expected_result',type(expected_result),expected_result)
                        expected_result = str(expected_result)
                        value = str(value)
                    
                    # Test Case for R3.5: Test Method Logic
                    elif(id_.startswith('R3.5.')):
                        value = str(df1.iloc[0]['TEST_METHOD_LOGIC'])
                    
                    # Test Case for R3.6: Test Method Origin
                    elif(id_.startswith('R3.6.')):
                        value = str(df1.iloc[0]['TEST_METHOD_ORIGIN'])
                    
                    # Test Case for R3.7: Other Test Method Number
                    elif(id_.startswith('R3.7.')):
                        value = str(df1.iloc[0]['OTHER_TEST_METHOD_NUMBER'])
                    
                    # Test Case for R3.8: Test Method Specifics
                    elif(id_.startswith('R3.8.')):
                        value = str(df1.iloc[0]['TEST_METHOD_SPECIFICS'])
                    
                    # Test Case for R3.9: Test Method Refernce Document Name  NOTE: This value is returned from fpm as a list.  Test currently checks for only the first value in the list.
                    elif(id_.startswith('R3.9.')):
                        value = str(df1.iloc[0]['TEST_METHOD_REFERENCE_DOCUMENT_NAME'][0])
                    
                    # Test Case for R3.10: Sampling
                    elif(id_.startswith('R3.10.')):
                        value = str(df1.iloc[0]['SAMPLING'])
                    
                    # Test Case for R3.11: Subgroup
                    elif(id_.startswith('R3.11.')):
                        value = str(df1.iloc[0]['SUBGROUP'])
                    
                    # Test Case for R3.12: Plant Testing Level
                    elif(id_.startswith('R3.12.')):
                        value = str(df1.iloc[0]['PLANT_TESTING_LEVEL'])
                    
                    # Test Case for R3.13: Plant Testing : Retesting
                    elif(id_.startswith('R3.13.')):
                        value = str(df1.iloc[0]['PLANT_TESTING_RETESTING'])
                    
                    # Test Case for R3.14: Retesting : Unit of Measure
                    elif(id_.startswith('R3.14.')):
                        value = str(df1.iloc[0]['RETESTING_UNIT_OF_MEASURE'])
                    
                    # Test Case for R3.15: Lower Specification Limit
                    elif(id_.startswith('R3.15.')):
                        value = str(df1.iloc[0]['LOWER_SPECIFICATION_LIMIT'])
                    
                    # Test Case for R3.16: Lower Routine Release Limit
                    elif(id_.startswith('R3.16.')):
                        value = str(df1.iloc[0]['LOWER_ROUTINE_RELEASE_LIMIT'])
                    
                    # Test Case for R3.17: Lower Target
                    elif(id_.startswith('R3.17.')):
                        value = str(df1.iloc[0]['LOWER_TARGET'])
                    
                    # Test Case for R3.18: Target
                    elif(id_.startswith('R3.18.')):
                        value = str(df1.iloc[0]['TARGET'])
                    
                    # Test Case for R3.19: Upper Target
                    elif(id_.startswith('R3.19.')):
                        value = str(df1.iloc[0]['UPPER_TARGET'])
                    
                    # Test Case for R3.20: Upper Routine Release Limit
                    elif(id_.startswith('R3.20.')):
                        value = str(df1.iloc[0]['UPPER_ROUTINE_RELEASE_LIMIT'])
                    
                    # Test Case for R3.21: Upper Specification Limit
                    elif(id_.startswith('R3.21.')):
                        value = str(df1.iloc[0]['UPPER_SPECIFICATION_LIMIT'])
                    
                    # Test Case for R3.22: Unit of Measure
                    elif(id_.startswith('R3.22.')):
                        value = str(df1.iloc[0]['UNIT_OF_MEASURE'])
                    
                    # Test Case for R3.23: Report to Nearest
                    elif(id_.startswith('R3.23.')):
                        value = str(df1.iloc[0]['REPORT_TO_NEAREST'])
                    
                    # Test Case for R3.24: Report Type
                    elif(id_.startswith('R3.24.')):
                        value = str(df1.iloc[0]['REPORT_TYPE'])
                    
                    # Test Case for R3.25: Release Criteria
                    elif(id_.startswith('R3.25.')):
                        value = str(df1.iloc[0]['RELEASE_CRITERIA'])
                    
                    # Test Case for R3.26: Action Required
                    elif(id_.startswith('R3.26.')):
                        value = str(df1.iloc[0]['ACTION_REQUIRED'])
                    
                    # Test Case for R3.27: Criticality Factor
                    elif(id_.startswith('R3.27.')):
                        value = str(df1.iloc[0]['CRITICALITY_FACTOR'])
                    
                    # Test Case for R3.28: Basis
                    elif(id_.startswith('R3.28.')):
                        value = str(df1.iloc[0]['BASIS'])
                    
                    # Test Case for R3.29: Test Group: NOTE: This value is returned from fpm as a list.  Test currently checks for only the first value in the list.
                    elif(id_.startswith('R3.29.')):
                        value = str(df1.iloc[0]['TEST_GROUP'][0])
                    
                    # Test Case for R3.30: Application
                    elif(id_.startswith('R3.30.')):
                        value = str(df1.iloc[0]['APPLICATION'])
                    
                    # Test Case for R3.31a.1: Application
                    elif(id_.startswith('R3.31a.')):
                        value = str(df1.iloc[0]['REFERENCE_NAME'])
                    
                    # Test Case for R3.31a.1: Application
                    elif(id_.startswith('R3.31b.')):
                        value = str(df1.iloc[0]['REFERENCE_REVISION'])
                    
                    # Test Case for R3.32: Application
                    elif(id_.startswith('R3.32.')):
                        value = str(df1.iloc[0]['REFERENCE_TYPE'])
                    
                    result2 = test_r3(value,expected_result,name,no)
                    # df_results = add_to_results_df(test_result,df_results)

                # Test Cases for R4
                elif(id_.startswith('R4.')):
                    df_methods = fpm_dict['df_methods']
                    df1 = df_methods[(df_methods['TEST_METHOD_NAME'] == name)]
                    value = 'NULL'

                    # Test Case for R4.1: Test Method Name
                    if(id_.startswith('R4.1.')):
                        df2 = df_methods[(df_methods['TEST_METHOD_NAME'] == expected_result)]
                        if(df2.shape[0]>0): value = str(df2['TEST_METHOD_NAME'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_methods['TEST_METHOD_NAME']"
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_methods['TEST_METHOD_NAME']"

                    # Test Case for R4.2: Test Method Revision
                    elif(id_.startswith('R4.2.')):
                        value = str(df1.iloc[0]['TEST_METHOD_REVISION'])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found equal to the actual result of '" + value
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was found NOT equal to the actual result of '" + value

                    # Test Case for R4.3: Test Method Revision
                    elif(id_.startswith('R4.3.')):
                        value = str(df1.iloc[0]['TEST_METHOD_DESCRIPTION'])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found equal to the actual result of '" + value
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was found NOT equal to the actual result of '" + value

                    # Test Case for R4.4: Test Method Revision
                    elif(id_.startswith('R4.4.')):
                        value = str(df1.iloc[0]['TEST_METHOD_SAP_DESCRIPTION'])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found equal to the actual result of '" + value
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was found NOT equal to the actual result of '" + value

                # Test Cases for R5
                elif(id_.startswith('R5.')):
                    df_plants = fpm_dict['df_plants']
                    df1 = df_plants[(df_plants['NAME'] == name)]
                    value = 'NULL'

                    # Test Case for R5.1: Test Plant Name
                    if(id_.startswith('R5.1.')):
                        df2 = df_plants[(df_plants['PLANT_NAME'] == expected_result)]
                        if(df2.shape[0]>0): value = str(df2['PLANT_NAME'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_plants['PLANT_NAME']"
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_plants['PLANT_NAME']"

                    # Test Case for R5.2: Test Plant Code
                    elif(id_.startswith('R5.2.')):
                        df2 = df_plants[(df_plants['PLANT_CODE'] == expected_result)]
                        if(df2.shape[0]>0): value = str(df2['PLANT_CODE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_plants['PLANT_CODE']"
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_plants['PLANT_CODE']"

                    # Test Case for R5.3: Test Authorized to produce
                    elif(id_.startswith('R5.3.')):
                        df2 = df1[(df1['PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['AUTHORIZED_TO_PRODUCE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found equal to the actual result of '" + value + " for " + name + " " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was found NOT equal to the actual result of '" + value + " for " + name + " " + no

                    # Test Case for R5.3: Test Authorized to Use
                    elif(id_.startswith('R5.4.')):
                        df2 = df1[(df1['PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['AUTHORIZED_TO_USE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found equal to the actual result of '" + value + " for " + name + " " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was found NOT equal to the actual result of '" + value + " for " + name + " " + no

                    # Test Case for R5.3: Test Authorized
                    elif(id_.startswith('R5.5.')):
                        df2 = df1[(df1['PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['AUTHORIZED'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found equal to the actual result of '" + value + " for " + name + " " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was found NOT equal to the actual result of '" + value + " for " + name + " " + no

                    # Test Case for R5.3: Test Activated
                    elif(id_.startswith('R5.6.')):
                        df2 = df1[(df1['PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['ACTIVATED'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found equal to the actual result of '" + value + " for " + name + " " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was found NOT equal to the actual result of '" + value + " for " + name + " " + no

                # Test Cases for R6 - componentEquivalents
                elif(id_.startswith('R6.')):
                    df_componentEquivalents = fpm_dict['df_componentEquivalents']
                    df1 = df_componentEquivalents[(df_componentEquivalents['PART_NAME'] == name)]
                    value = 'NULL'

                    # Test Case for R6.1: Test Component Equivalent Type
                    if(id_.startswith('R6.1.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['COMPONENT_EQUIVALENT'] == expected_result)]
                        if(df2.shape[0]>0): value = str(df2['COMPONENT_EQUIVALENT'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['COMPONENT_EQUIVALENT']"
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['COMPONENT_EQUIVALENT']"

                    # Test Case for R6.2: Test Component Equivalent Name
                    elif(id_.startswith('R6.2.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['EQUIVALENT_NAME'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['EQUIVALENT_NAME'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['EQUIVALENT_NAME'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['EQUIVALENT_NAME'] for PQR PLANT CODE " + no

                    # Test Case for R6.3: Test Component Equivalent Code
                    elif(id_.startswith('R6.3.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['EQUIVALENT_CODE'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['EQUIVALENT_CODE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['EQUIVALENT_CODE'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['EQUIVALENT_CODE'] for PQR PLANT CODE " + no

                    # Test Case for R6.4: Test component equivalent record name.
                    elif(id_.startswith('R6.4.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['NAME'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['NAME'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['NAME'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['NAME'] for PQR PLANT CODE " + no

                    # Test Case for R6.5: Test component equivalent record revision.
                    elif(id_.startswith('R6.5.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['REVISION'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['REVISION'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['REVISION'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['REVISION'] for PQR PLANT CODE " + no

                    # Test Case for R6.6: Test component equivalent record lifecycle status.
                    elif(id_.startswith('R6.6.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['STATE'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['STATE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['STATE'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['STATE'] for PQR PLANT CODE " + no

                    # Test Case for R6.7: Test component equivalent PQR name.
                    elif(id_.startswith('R6.7.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_NAME'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_NAME'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_NAME'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_NAME'] for PQR PLANT CODE " + no

                    # Test Case for R6.8: Test component equivalent PQR lifecycle status.
                    elif(id_.startswith('R6.8.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_STATE'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_STATE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_STATE'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_STATE'] for PQR PLANT CODE " + no

                    # Test Case for R6.9: Test component equivalent PQR plant name.
                    elif(id_.startswith('R6.9.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_PLANT_NAME'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_PLANT_NAME'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_PLANT_NAME'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_PLANT_NAME'] for PQR PLANT CODE " + no

                    # Test Case for R6.10: Test component equivalent PQR plant code.
                    elif(id_.startswith('R6.10.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_PLANT_CODE'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_PLANT_CODE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_PLANT_CODE'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_PLANT_CODE'] for PQR PLANT CODE " + no

                    # Test Case for R6.11: Test component equivalent PQR Plant Authorized to Produce Status.
                    elif(id_.startswith('R6.11.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_PLANT_AUTHORIZED_TO_PRODUCE'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_PLANT_AUTHORIZED_TO_PRODUCE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_PLANT_AUTHORIZED_TO_PRODUCE'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_PLANT_AUTHORIZED_TO_PRODUCE'] for PQR PLANT CODE " + no

                    # Test Case for R6.12: Test component equivalent PQR Plant Authorized to Use Status.
                    elif(id_.startswith('R6.12.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_PLANT_AUTHORIZED_TO_USE'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_PLANT_AUTHORIZED_TO_USE'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_PLANT_AUTHORIZED_TO_USE'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_PLANT_AUTHORIZED_TO_USE'] for PQR PLANT CODE " + no

                    # Test Case for R6.13: Test component equivalent PQR Plant Authorized Status.
                    elif(id_.startswith('R6.13.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_PLANT_AUTHORIZED'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_PLANT_AUTHORIZED'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_PLANT_AUTHORIZED'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_PLANT_AUTHORIZED'] for PQR PLANT CODE " + no

                    # Test Case for R6.14: Test component equivalent PQR PlantActivated Status Status.
                    elif(id_.startswith('R6.14.')):
                        df2 = df_componentEquivalents[(df_componentEquivalents['PQR_PLANT_ACTIVATED'] == expected_result) & (df_componentEquivalents['PQR_PLANT_CODE'] == no)]
                        if(df2.shape[0]>0): value = str(df2['PQR_PLANT_ACTIVATED'].to_list()[0])
                        if(value == expected_result): result2 = "PASS  The expected value of '" + str(expected_result) + "' was found to be present in df_componentEquivalents['PQR_PLANT_ACTIVATED'] for PQR PLANT CODE " + no
                        else: result2 = "FAIL- The expected value of '" + str(expected_result) + "' was NOT found to be present in df_componentEquivalents['PQR_PLANT_ACTIVATED'] for PQR PLANT CODE " + no

                # Test Cases for R7 - Logging
                elif(id_.startswith('R7.')):
                    # Test Case for R7.1: Test for Time Stamp
                    if(id_.startswith('R7.1.')):
                        df_log = pd.read_csv(self.root_path + 'logs/fpm.log')
                        dt=1
                        retention_time = (datetime.datetime.now() - datetime.timedelta(days=dt)).strftime('%Y-%m-%d %H:%M:%S')
                        df_log = df_log[df_log['TIME_STAMP'] > retention_time]
                        df_log['TIME_STAMP'] = pd.to_datetime(df_log['TIME_STAMP'])
                        df2 = df_log[(df_log['NAME']) == name]
                        if(df2.shape[0]>0):
                            value = str(df2['TIME_STAMP'].to_list()[0])
                            result2 = "PASS  A date value of '" + str(value) + "' was found, which is within the day of this automated test."
                        else: result2 = "FAIL- No date value was found for the day in which the test script was run"

                    # Test Case for R7.2: Test for User Name
                    elif(id_.startswith('R7.2.')):
                        df_log = pd.read_csv(self.root_path + 'logs/fpm.log')
                        dt=1
                        retention_time = (datetime.datetime.now() - datetime.timedelta(days=dt)).strftime('%Y-%m-%d %H:%M:%S')
                        df_log = df_log[df_log['TIME_STAMP'] > retention_time]
                        df_log['TIME_STAMP'] = pd.to_datetime(df_log['TIME_STAMP'])
                        df2 = df_log[(df_log['NAME']) == name]
                        if(df2.shape[0]>0):
                            value = str(df2['USERNAME'].to_list()[0])
                            if (expected_result in value): result2 = "PASS  A username of '" + str(value) + "' was found, which contains the expected results of '"+expected_result+"'"
                            else: result2 = "FAIL-  A username of '" + str(value) + "' was was not found to contain the expected results of '"+expected_result+"'"
                        else: result2 = "FAIL- No record was found found for the day in which the test script was run"

                    # Test Case for R7.3: Test for api call.
                
                    elif(id_.startswith('R7.3.')):
                        df_log = pd.read_csv(self.root_path + 'logs/fpm.log')
                        dt=1
                        retention_time = (datetime.datetime.now() - datetime.timedelta(days=dt)).strftime('%Y-%m-%d %H:%M:%S')
                        df_log = df_log[df_log['TIME_STAMP'] > retention_time]
                        df_log['TIME_STAMP'] = pd.to_datetime(df_log['TIME_STAMP'])
                        df2 = df_log[(df_log['NAME']) == name]
                        if(df2.shape[0]>0):
                            value = str(df2['API_CALL'].to_list()[0])
                            if (expected_result in value): result2 = "PASS  An API call of '" + str(value) + "' was found, which contains the expected results of '"+expected_result+"'"
                            else: result2 = "FAIL-  An API call of '" + str(value) + "' was was not found to contain the expected results of '"+expected_result+"'"
                        else: result2 = "FAIL- No API call was found found for the day in which the test script was run"

                    # Test Case for R7.4: Test for GCAS Code
                    elif(id_.startswith('R7.4.')):
                        df_log = pd.read_csv(self.root_path + 'logs/fpm.log')
                        dt=1
                        retention_time = (datetime.datetime.now() - datetime.timedelta(days=dt)).strftime('%Y-%m-%d %H:%M:%S')
                        df_log = df_log[df_log['TIME_STAMP'] > retention_time]
                        df_log['TIME_STAMP'] = pd.to_datetime(df_log['TIME_STAMP'])
                        df2 = df_log[(df_log['NAME']) == name]
                        if(df2.shape[0]>0):
                            value = str(df2['NAME'].to_list()[0])
                            if (expected_result in value): result2 = "PASS  A GCAS Code of '" + str(value) + "' was found, which contains the expected results of '"+expected_result+"'"
                            else: result2 = "FAIL-  A GCAS Code of '" + str(value) + "' was was not found to contain the expected results of '"+expected_result+"'"
                        else: result2 = "FAIL- No record was found found for the day in which the test script was run"

                    # Test Case for R7.5: Test for Revision
                    elif(id_.startswith('R7.5.')):
                        df_log = pd.read_csv(self.root_path + 'logs/fpm.log', dtype = str, converters = {'TIME_STAMP': str})
                        dt=1
                        retention_time = (datetime.datetime.now() - datetime.timedelta(days=dt)).strftime('%Y-%m-%d %H:%M:%S')
                        df_log = df_log[df_log['TIME_STAMP'] > retention_time]
                        df_log['TIME_STAMP'] = pd.to_datetime(df_log['TIME_STAMP'])
                        df2 = df_log[(df_log['NAME']) == name]
                        if(df2.shape[0]>0):
                            value = str(df2['REVISION'].to_list()[0])
                            if (expected_result in value): result2 = "PASS  A revision of '" + str(value) + "' was found, which contains the expected results of '"+expected_result+"'"
                            else: result2 = "FAIL-  A revision of '" + str(value) + "' was was not found to contain the expected results of '"+expected_result+"'"
                        else: result2 = "FAIL- No record was found found for the day in which the test script was run"

                    # Test Case for R7.6: Test for User Name
                    elif(id_.startswith('R7.6.')):
                        df_log = pd.read_csv(self.root_path + 'logs/fpm.log')
                        dt=1
                        retention_time = (datetime.datetime.now() - datetime.timedelta(days=dt)).strftime('%Y-%m-%d %H:%M:%S')
                        df_log = df_log[df_log['TIME_STAMP'] > retention_time]
                        df_log['TIME_STAMP'] = pd.to_datetime(df_log['TIME_STAMP'])
                        df2 = df_log[(df_log['NAME']) == name]
                        if(df2.shape[0]>0):
                            value = str(df2['RESPONSE'].to_list()[0])
                            if (expected_result in value): result2 = "PASS  A response of '" + str(value) + "' was found, which contains the expected results of '"+expected_result+"'"
                            else: result2 = "FAIL-  A response of '" + str(value) + "' was was not found to contain the expected results of '"+expected_result+"'"
                        else: result2 = "FAIL- No record was found found for the day in which the test script was run"

                # Adds result to dataframe for test script test results.
                df_results = add_to_results_df(result2,df_results)

            # Clean up Results DataFrame and save as excel file.
            df_results.reset_index(drop = True, inplace = True)
            df_results.fillna('', inplace=True)
            print(df_results)
            df_results.to_excel(self.root_path + 'test_scripts/FPM-NEXUS Master Data Tool Test Results for '+str(fpc)+'.xlsx',index=False)

test = Test()
# test.load_fpm_data('80329836','002','Finished Product Part')
test.run_tests()