import json
import pandas as pd

class jParser:
    def __init__self(self):
        print('Parser')

    # Converst of list of dictionaries to a DataFrame.
    def __parse_list_of_dictionaries_to_df(self,dictionaries):
        df = pd.DataFrame()
        for dictionary in dictionaries:
            cols = []
            data = []
            for key in dictionary:
                cols.append(key)
                data.append(dictionary[key])
            df1 = pd.DataFrame([data],columns=cols)
            df = df._append(df1)
        return df

    # Parse Baseic Elements NOTE: data needs to be a list.
    def parse_basic_elements(self,data):
        # Sap Description
        if(len(data)>0):
            df_basicElements = self.__parse_list_of_dictionaries_to_df(data)
            sap_description = df_basicElements[(df_basicElements['key']=='SapDescription')]['value'].iloc[0]
        else:
            sap_description = ''

        return {
            'SapDescription':sap_description
        }

    def parse_parts(self,parts):
        headers = ['NAME','REVISION','TYPE','DESCRIPTION','SAP_DESCRIPTION','DEV_COMMENTS']
        df_parts = pd.DataFrame(columns=headers)
        for part in parts:
            name = part['name']
            revision = part['revision']
            etype = part['type']
            description = part['description']
            sap_description = self.parse_basic_elements(part['basicElements'])['SapDescription']

            data = [[name,revision,etype,description,sap_description,'']]

            df_part = pd.DataFrame(data,columns=headers)
            df_parts = df_parts._append(df_part)
        print('df_parts\n',df_parts)

        return {
            'df_parts':df_parts
        }

    # Parse Plants    
    def parse_plants(self,name,revision,etype,dictionaries):
        df_plants = self.__parse_list_of_dictionaries_to_df(dictionaries)
        df_plants.rename(columns = {
            'name':'PLANT_NAME',
            'code':'PLANT_CODE', 
            'authorizedToProduce':'AUTHORIZED_TO_PRODUCE',
            'authorizedToUse':'AUTHORIZED_TO_USE',
            'authorized':'AUTHORIZIED',
            'activated':'ACTIVATED'
            }, inplace = True)

        column_list = ['NAME','REVISION','TYPE','PLANT_NAME','PLANT_CODE','AUTHORIZED_TO_PRODUCE','AUTHORIZED_TO_USE','AUTHORIZIED','ACTIVATED']

        # Build only if there are data in the data frame.
        if(df_plants.shape[0]>0):
            df_plants['NAME'] = name
            df_plants['REVISION'] = revision
            df_plants['TYPE'] = etype

            df_plants = df_plants[column_list]
        return df_plants

class jBomParser:
    def __init__(self):
        pass
        # print('jBomParser')

    # Get top level data for a given part.
    def get_part(self,jdata):
        headers = ['NAME','REVISION','TYPE']
        
        try:
            name = jdata['name']
        except:
            try:
                name = jdata['identifier']
            except:
                name = jdata['gcas']

        try:
            revision = jdata['revision']
        except:
            revision = ''

        try:
            etype = jdata['type']
        except:
            etype = ''

        data = [[name,revision,etype]]
        df = pd.DataFrame(data,columns=headers)
        return df

    # Recursive method for drilling thru dicitionaries and lists.
    def explode_bom(self,j):
        headers = ['NAME','REVISION','TYPE']
        df = pd.DataFrame(columns=headers)
        if(type(j)==dict):
            
            # Fetch Data at level.
            df = df._append(self.get_part(j))

            # Recursive Loop for lower level explosion.
            keys = ['customerUnit','innerPack','consumerUnits','assemblies','parts','substitutes','substitute','formulations','phases','phase','material','ingredients','ingredientSubstitutes']
            for key in keys:
                if key in j.keys():
                    df = df._append(self.explode_bom(j[key]))

        elif(type(j)==list):
            for each in j:
                df = df._append(self.explode_bom(each))
        else:
            print('Error, j is not a list or a dictionary')
        
        return(df)

class jSpecParser:
    # Parse Sepcification Data
    def __init__(self):
        pass
        # print('jSpecParser')

    def parse_spec(self,jdata):

        def parse(dictionaries,reference=False):
            
            # Parse plant testing.  e.g. FR 3 M into 3 fields
            def parse_plant_testing_string(s):
                if (s == None):
                    return {
                        'a':'',
                        'b':'',
                        'c':''
                    }
                else:
                    a = s[0:s.find(' ')]
                    s = s[s.find(' ')+1:]
                    b = s[0:s.find(' ')]
                    c = s[s.find(' ')+1:]

                    return {
                        'a':a,
                        'b':b,
                        'c':c
                    }
            
            cols = [
                'NAME',
                'REVISION',
                'TYPE',
                'NO',
                'CHARACTERISTICS',
                'CHARACTERISTICS_SPECIFICS',
                'METHODS',
                'TEST_METHOD_NAME',
                'TEST_METHOD_LOGIC',
                'TEST_METHOD_ORIGIN',
                'OTHER_TEST_METHOD_NUMBER',
                'TEST_METHOD_SPECIFICS',
                'TEST_METHOD_REFERENCE_DOCUMENT_NAME',
                'SAMPLING',
                'SUBGROUP',
                'PLANT_TESTING_LEVEL',
                'PLANT_TESTING_RETESTING',
                'RETESTING_UNIT_OF_MEASURE',
                'LOWER_SPECIFICATION_LIMIT',
                'LOWER_ROUTINE_RELEASE_LIMIT',
                'LOWER_TARGET',
                'TARGET',
                'UPPER_TARGET',
                'UPPER_ROUTINE_RELEASE_LIMIT',
                'UPPER_SPECIFICATION_LIMIT',
                'UNIT_OF_MEASURE',
                'REPORT_TO_NEAREST',
                'REPORT_TYPE',
                'RELEASE_CRITERIA',
                'ACTION_REQUIRED',
                'CRITICALITY_FACTOR',
                'BASIS',
                'TEST_GROUP',
                'APPLICATION',
                'REFERENCE_SPECIFICATION_TYPE',
                'REFERENCE_NAME',
                'REFERENCE_REVISION',
                'REFERENCE_TYPE'
                ]

            df = pd.DataFrame(columns=cols)

            method_headers = ['NAME','REVISION','TYPE','TEST_METHOD_NAME','TEST_METHOD_REVISION']
            df_methods = pd.DataFrame(columns=method_headers)

            try:
                name = jdata['name']
            except:
                name = jdata['identifier']
            revision = jdata['revision']
            etype = jdata['type']

            for d in dictionaries:
                # Initialize data for construction of datafrmae.

                # NOTE: Varables are set up to be one for one what is displayed in the front end of enovia under the "Tables" nav bar.
                no = d['rowId'] # Verified against 10000001
                # path = '' # Data not available in json spec section.
                characteristics = d['characteristic'] # Verified against 10000001
                characteristics_specifics = d['characteristicSpecifics'] # Verified against 10000001
                
                # Provides a list of method dictionaries, for easier consumption of the data.
                methods = d['testMethods']['methods'] # Verified against 10047972

                # Test Tmethods. Structure all for 1:*, there presented as a list.
                test_method_name = [] # Verified against 10047972
                if d['testMethods']['methods'] is not None:
                    for method in d['testMethods']['methods']:
                        test_method_name.append(str(method['name']) + '.' + str(method['revision']))
                        df_methods = df_methods._append(
                            pd.DataFrame([[name, revision, etype, method['name'], method['revision']]],
                                         columns=method_headers))
                test_method_logic = d['testMethods']['logic'] # Verified against 10047972
                test_method_origin = d['testMethods']['origin'] # Verified against 10000001
                other_test_method_number = d['testMethods']['number'] # Verified against 10000001
                test_method_specifics = d['testMethods']['specifics'] # Verified against 10000001
                
                # Test Method References.  Structure all for 1:*, there presented as a list.
                test_method_reference_document_name = [] # Verified against 10047972
                for ref in d['testMethodReferences']:
                    test_method_reference_document_name.append(str(ref['name']))

                sampling = d['plantTesting']['sampling'] # Verified against 10000001
                subgroup = d['plantTesting']['subgroup'] # Verified against 10047972
                
                # plant testing
                ptl = d['plantTesting']['level']
                plant_testing_level = parse_plant_testing_string(ptl)['a'] # Verified against 10047972
                plant_testing_retesting = parse_plant_testing_string(ptl)['b'] # Verified against 10047972
                retesting_unit_of_measure = parse_plant_testing_string(ptl)['c'] # Verified against 10047972
                
                lower_specification_limit = d['targets']['lowerLimit'] # Verified against 10047972
                lower_routine_release_limit = d['targets']['lowerRoutineReleaseLimit']
                lower_target = d['targets']['lowerTarget']
                target = d['targets']['target']
                upper_target = d['targets']['upperTarget']
                upper_routine_release_limit = d['targets']['upperRoutineReleaseLimit']
                upper_specification_limit = d['targets']['upperLimit'] # Verified against 10000001
                unit_of_measure = d['targets']['unitOfMeasure'] # Verified against 10000001
                report_to_nearest = d['targets']['reportToNearest'] # Verified against 10000001
                report_type = d['targets']['reportType'] # Verified against 10000001
                release_criteria = d['targets']['releaseCriteria'] # Verified against 10000001
                action_required = d['targets']['actionRequired'] # Verified against 10000001
                criticalilty_factor = d['criticality'] # Verified against 10000001
                basis = d['basis'] # Verified against 10000001
                test_group = d['testGroups']
                application = d['application'] # Verified against 10000001
                # Fetches Reference Information if this is an inherited specification.
                if(reference):
                    reference_specification_type = 'Checking...'
                    reference_name = 'Checking...'
                    reference_revision = 'Checking...'
                    reference_type = 'Checking...'

                    ref_list = jdata['relatedSpecifications']
                    for each in ref_list:
                        if(each['specificationType'] == 'Master'):
                            reference_specification_type = 'Master'
                            reference_name = each['name']
                            reference_revision = each['revision']
                            reference_type = each['type']
                else:
                    reference_specification_type = ''
                    reference_name = ''
                    reference_revision = ''
                    reference_type = ''

                data = [
                    name,
                    revision,
                    etype,
                    no,
                    characteristics,
                    characteristics_specifics,
                    methods,
                    test_method_name,
                    test_method_logic,
                    test_method_origin,
                    other_test_method_number,
                    test_method_specifics,
                    test_method_reference_document_name,
                    sampling,
                    subgroup,
                    plant_testing_level,
                    plant_testing_retesting,
                    retesting_unit_of_measure,
                    lower_specification_limit,
                    lower_routine_release_limit,
                    lower_target,
                    target,
                    upper_target,
                    upper_routine_release_limit,
                    upper_specification_limit,
                    unit_of_measure,
                    report_to_nearest,
                    report_type,
                    release_criteria,
                    action_required,
                    criticalilty_factor,
                    basis,
                    test_group,
                    application,
                    reference_specification_type,
                    reference_name,
                    reference_revision,
                    reference_type
                ]

                df1 =pd.DataFrame([data],columns=cols)
                df = df._append(df1)
            
            df_methods
            
            return {
                'df_specs':df,
                'df_methods':df_methods
                }

        d1 = parse(jdata['performanceSpecificationsReference'],reference=True)
        d2 = parse(jdata['performanceSpecifications'])

        df_specs = d1['df_specs']._append(d2['df_specs'])
        df_methods = d1['df_methods']._append(d2['df_methods'])

        df_specs.fillna('',inplace=True)
        df_specs.reset_index(drop = True, inplace = True)

        df_methods.drop_duplicates(keep = 'first', inplace = True)
        df_methods.fillna('',inplace=True)
        df_methods = df_methods.sort_values('TEST_METHOD_NAME')
        df_methods.reset_index(drop = True, inplace = True)

        return{
            'df_specs':df_specs,
            'df_methods':df_methods
        }


            