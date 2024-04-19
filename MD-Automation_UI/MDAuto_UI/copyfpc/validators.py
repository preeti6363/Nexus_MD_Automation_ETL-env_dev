from nexus.input_validator import BaseInputValidator

class InputValidatorCopyFPC(BaseInputValidator):
    """
    This is an input validator for input files used for Use Case 1.
    Args:
        input_file: XLMX file.
    """

    required_columns = [
        'Title','NEW FPP GCAS', 'NEW FPP REVISION', 'New FPP Final Status',
        'Is NEW FPP In Controlled Release?', 'OLD FPP GCAS', 'OLD FPP REVISION',
        'Is OLD FPP In Controlled Release?', 'Category', 'Change Request',
        'Department', 'Template Data Created', 'Template Data Created By',
        'Template Name', 'Template Version', 'OU', 'Target Environment',
        'Start Automation', 'Automation Status', 'Automation Details'
    ]
    non_null_columns = [
            'Title','NEW FPP GCAS', 'NEW FPP REVISION', 'New FPP Final Status',
            'Is NEW FPP In Controlled Release?', 'OLD FPP GCAS', 'OLD FPP REVISION',
            'Is OLD FPP In Controlled Release?', 'Change Request', 'Department'
    ]
    column_lengths = {'NEW FPP GCAS': 8, 'OLD FPP GCAS': 8,
                      'NEW FPP REVISION': 3, 'OLD FPP REVISION': 3}
    membership_list = {
        'Is NEW FPP In Controlled Release?': ['Yes', 'No'],
        'Is OLD FPP In Controlled Release?': ['Yes', 'No'],
        'New FPP Final Status': ['P', 'C']
    }
    equality_list = {
        'Is NEW FPP In Controlled Release?': 'Is OLD FPP In Controlled Release?'
    }
    unique_list = ['NEW FPP GCAS']
    sheet_name = 'MD Automat UseCase1 CopyFPC'


if __name__ == '__main__':
    input_file = './tests/test_validators/copy_fpc_input.xlsx'
    # input_file = './tests/test_validators/copy_fpc_input_success.xlsx'
    validator = InputValidatorCopyFPC(input_file=input_file)
    # func = validator.check_for_null
    # items = ['Title']
    # result = validator.run_many(func, items)
    # print(result)
    print(validator.validate())
    print(validator.errors)
    # print(validator.errors)
    # print(validator.resolve_validation(validator.errors))
