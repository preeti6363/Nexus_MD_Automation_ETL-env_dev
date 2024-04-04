import json
import pandas as pd


class jParser:
    def __init__self(self):
        print('Parser')

    # Converst of list of dictionaries to a DataFrame.
    def __parse_list_of_dictionaries_to_df(self, dictionaries):
        df = pd.DataFrame()
        for dictionary in dictionaries:
            cols = []
            data = []
            for key in dictionary:
                cols.append(key)
                data.append(dictionary[key])
            df1 = pd.DataFrame([data], columns=cols)
            df = df._append(df1)
        return df

    # Parse Baseic Elements NOTE: data needs to be a list.
    def parse_basic_elements(self, data):
        # Sap Description
        if (len(data) > 0):
            df_basicElements = self.__parse_list_of_dictionaries_to_df(data)
            sap_description = df_basicElements[(df_basicElements['key'] == 'SapDescription')]['value'].iloc[0]
        else:
            sap_description = ''

        return {
            'SapDescription': sap_description
        }

    def parse_parts(self, parts):
        headers = ['NAME', 'REVISION', 'TYPE', 'DESCRIPTION', 'SAP_DESCRIPTION', 'DEV_COMMENTS']
        df_parts = pd.DataFrame(columns=headers)
        for part in parts:
            name = part['name']
            revision = part['revision']
            etype = part['type']
            description = part['description']
            sap_description = self.parse_basic_elements(part['basicElements'])['SapDescription']

            data = [[name, revision, etype, description, sap_description, '']]

            df_part = pd.DataFrame(data, columns=headers)
            df_parts = df_parts._append(df_part)
        print('df_parts\n', df_parts)

        return {
            'df_parts': df_parts
        }

    # Parse Plants
    def parse_plants(self, name, revision, etype, dictionaries):
        df_plants = self.__parse_list_of_dictionaries_to_df(dictionaries)
        df_plants.rename(columns={
            'name': 'PLANT_NAME',
            'code': 'PLANT_CODE',
            'authorizedToProduce': 'AUTHORIZED_TO_PRODUCE',
            'authorizedToUse': 'AUTHORIZED_TO_USE',
            'authorized': 'AUTHORIZIED',
            'activated': 'ACTIVATED'
        }, inplace=True)

        column_list = ['NAME', 'REVISION', 'TYPE', 'PLANT_NAME', 'PLANT_CODE', 'AUTHORIZED_TO_PRODUCE',
                       'AUTHORIZED_TO_USE', 'AUTHORIZIED', 'ACTIVATED']

        # Build only if there are data in the data frame.
        if (df_plants.shape[0] > 0):
            df_plants['NAME'] = name
            df_plants['REVISION'] = revision
            df_plants['TYPE'] = etype

            df_plants = df_plants[column_list]
        return df_plants


class jBomParser:
    def __init__(self):
        pass

    # Get top level data for a given part.
    def get_part(self, jdata):

        headers = ['NAME', 'REVISION', 'TYPE']

        try:
            name = jdata['name']
        except:
            try:
                name = jdata['identifier']
            except:
                try:
                    name = jdata['gcas']
                except:
                    name = 'None'
        try:
            revision = jdata['revision']
        except:
            revision = ''

        try:
            etype = jdata['type']
        except:
            etype = ''

        data = [[name, revision, etype]]
        df = pd.DataFrame(data, columns=headers)
        return df

    # Recursive method for drilling thru dicitionaries and lists.
    def explode_bom(self, j):
        headers = ['NAME', 'REVISION', 'TYPE']
        df = pd.DataFrame(columns=headers)
        if (type(j) == dict):

            # Fetch Data at level.
            df = df._append(self.get_part(j))

            # Recursive Loop for lower level explosion.
            keys = ['customerUnit', 'innerPack', 'consumerUnits', 'assemblies', 'parts', 'substitutes', 'substitute',
                    'formulations', 'phases', 'phase', 'material', 'ingredients', 'ingredientSubstitutes']
            for key in keys:
                if key in j.keys():
                    df = df._append(self.explode_bom(j[key]))

        elif (type(j) == list):
            for each in j:
                df = df._append(self.explode_bom(each))
        else:
            print('Error, j is not a list or a dictionary')

        return (df)


class jSpecParser:
    # Parse Sepcification Data
    def __init__(self):
        pass


    def parse_spec(self, jdata):

        def parse(dictionaries, reference=False):

            # Parse plant testing.  e.g. FR 3 M into 3 fields
            def parse_plant_testing_string(s):
                if (s == None):
                    return {
                        'a': '',
                        'b': '',
                        'c': ''
                    }
                else:
                    a = s[0:s.find(' ')]
                    s = s[s.find(' ') + 1:]
                    b = s[0:s.find(' ')]
                    c = s[s.find(' ') + 1:]

                    return {
                        'a': a,
                        'b': b,
                        'c': c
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

            method_headers = ['NAME', 'REVISION', 'TYPE', 'TEST_METHOD_NAME', 'TEST_METHOD_REVISION']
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
                no = d['rowId']  # Verified against 10000001
                try:
                    no = d['rowId']
                except KeyError:
                    no = ''
                    pass
                # path = '' # Data not available in json spec section.
                 # Verified against 10000001
                try:
                    characteristics = d['characteristic']
                except KeyError:
                    characteristics = ''
                    pass
                 # Verified against 10000001
                try:
                    characteristics_specifics = d['characteristicSpecifics']
                except KeyError:
                    characteristics_specifics = ''
                    pass

                # Provides a list of method dictionaries, for easier consumption of the data.
                 # Verified against 10047972
                try:
                    methods = d['testMethods']['methods']
                except KeyError:
                    methods = ''
                    pass

                # Test Tmethods. Structure all for 1:*, there presented as a list.
                test_method_name = []  # Verified against 10047972
                if d['testMethods']['methods'] is not None:
                    for method in d['testMethods']['methods']:
                        test_method_name.append(str(method['name']) + '.' + str(method['revision']))
                        df_methods = df_methods._append(
                            pd.DataFrame([[name, revision, etype, method['name'], method['revision']]],
                                         columns=method_headers))
                #test_method_logic = d['testMethods']['logic']  # Verified against 10047972
                try:
                    test_method_logic = d['testMethods']['logic']
                except KeyError:
                    test_method_logic = ''
                    pass

                try:
                    test_method_origin = d['testMethods']['origin']
                except KeyError:
                    test_method_origin = ''
                    pass
                try:
                    other_test_method_number = d['testMethods']['number']
                except KeyError:
                    other_test_method_number = ''
                    pass
                try:
                    test_method_specifics = d['testMethods']['specifics']
                except KeyError:
                    test_method_specifics = ''
                    pass
                # Test Method References.  Structure all for 1:*, there presented as a list.
                test_method_reference_document_name = []  # Verified against 10047972
                for ref in d['testMethodReferences']:
                    test_method_reference_document_name.append(str(ref['name']))
                try:
                    sampling = d['plantTesting']['sampling']
                except KeyError:
                    sampling = ''
                    pass
                try:
                    subgroup = d['plantTesting']['subgroup']
                except KeyError:
                    subgroup = ''
                    pass

                # plant testing
                try:
                    ptl = d['plantTesting']['level']
                except KeyError:
                    ptl = ''
                    pass
                plant_testing_level = parse_plant_testing_string(ptl)['a']  # Verified against 10047972
                plant_testing_retesting = parse_plant_testing_string(ptl)['b']  # Verified against 10047972
                retesting_unit_of_measure = parse_plant_testing_string(ptl)['c']  # Verified against 10047972

                try:
                    lower_specification_limit = d['targets']['lowerLimit']
                except KeyError:
                    lower_specification_limit = ''
                    pass
                try:
                    lower_routine_release_limit = d['targets']['lowerRoutineReleaseLimit']
                except KeyError:
                    lower_routine_release_limit = ''
                    pass
                try:
                    lower_target = d['targets']['lowerTarget']
                except KeyError:
                    lower_target = ''
                    pass

                try:
                    target = d['targets']['target']
                except KeyError:
                    target = ''
                    pass
                try:
                    upper_target = d['targets']['upperTarget']
                except KeyError:
                    upper_target = ''
                    pass
                try:
                    upper_routine_release_limit = d['targets']['upperRoutineReleaseLimit']
                except KeyError:
                    upper_routine_release_limit = ''
                    pass
                try:
                    upper_specification_limit = d['targets']['upperLimit']
                except KeyError:
                    upper_specification_limit = ''
                    pass

                try:
                    unit_of_measure = d['targets']['unitOfMeasure']
                except KeyError:
                    unit_of_measure = ''
                    pass

                try:
                    report_to_nearest = d['targets']['reportToNearest']
                except KeyError:
                    report_to_nearest = ''
                    pass

                try:
                    report_type = d['targets']['reportType']
                except KeyError:
                    report_type = ''
                    pass

                try:
                    release_criteria = d['targets']['releaseCriteria']
                except KeyError:
                    release_criteria = ''
                    pass

                try:
                    action_required = d['targets']['actionRequired']
                except KeyError:
                    action_required = ''
                    pass
                try:
                    criticalilty_factor = d['criticality']
                except KeyError:
                    criticalilty_factor = ''
                    pass

                try:
                    basis = d['basis']
                except KeyError:
                    basis = ''
                    pass

                try:
                    test_group = d['testGroups']
                except KeyError:
                    test_group = ''
                    pass

                try:
                    application = d['application']
                except KeyError:
                    application = ''
                    pass
                # Fetches Reference Information if this is an inherited specification.
                if (reference):
                    reference_specification_type = 'Checking...'
                    reference_name = 'Checking...'
                    reference_revision = 'Checking...'
                    reference_type = 'Checking...'

                    ref_list = jdata['relatedSpecifications']
                    for each in ref_list:
                        if (each['specificationType'] == 'Master'):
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

                df1 = pd.DataFrame([data], columns=cols)
                df = df._append(df1)

            df_methods

            return {
                'df_specs': df,
                'df_methods': df_methods
            }

        d1 = parse(jdata['performanceSpecificationsReference'], reference=True)
        d2 = parse(jdata['performanceSpecifications'])

        df_specs = d1['df_specs']._append(d2['df_specs'])
        df_methods = d1['df_methods']._append(d2['df_methods'])

        df_specs.fillna('', inplace=True)
        df_specs.reset_index(drop=True, inplace=True)

        df_methods.drop_duplicates(keep='first', inplace=True)
        df_methods.fillna('', inplace=True)
        df_methods = df_methods.sort_values('TEST_METHOD_NAME')
        df_methods.reset_index(drop=True, inplace=True)

        return {
            'df_specs': df_specs,
            'df_methods': df_methods
        }


