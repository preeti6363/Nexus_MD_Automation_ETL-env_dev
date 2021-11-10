# The purposes of this module is solely for development and debugging puproses.

import config as c
import fpm

def test_spec(name, revision, etype):
    Fpm = fpm.FPM('PROD',c.un(),c.pw())
    dictionary = Fpm.get_populated_specification(name,revision,etype)
    # print('df_parts >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_part'])
    # print('df_plants >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_plants'])
    # print('df_specs >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_specs'])
    # print('df_methods >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_methods'])
    # print('df_componentEquivalents >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_componentEquivalents'])

    # dictionary = Fpm.query(name,revision,etype)
    # print('df_parts >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_parts'])
    # print('df_plants >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_plants'])
    # print('df_specs >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_specs'])
    # print('df_methods >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_methods'])
    # print('df_componentEquivalents >>>>>>>>>>>>>>>>>>>>>')
    # print(dictionary['df_componentEquivalents'])
    # dictionary['df_specs'].to_csv('temp/specs.csv')

    # df = dictionary['df_part']
    # print(df.iloc[0]['DESCRIPTION'])
    # print(dictionary['df_part'].iloc[0]['DESCRIPTION'])

    Fpm.logout()

# test_spec('80305406','003','Finished Product Part')
# test_spec('10000001','009','Raw Material')  # Contain Alternates
# test_spec('95275240','006','Formulation Part')  # Contains Defined Material 91726193
test_spec('91726193','001','Raw Material')  # Defined Material for Formulation Part 95275240
# test_spec('10048874','004','Raw Material')
# test_spec('60047645','011','Test Method Specification')
# test_spec('60056701','004','Test Method Specification')
