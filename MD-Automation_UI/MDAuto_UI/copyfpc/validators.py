import pandas as pd
import numpy as np


class InputValidatorCopyFPC():
    """
    This is an input validator for input files used for Use Case 1.
    Args:
        input_file: XLMX file.
    """

    required_columns = [
        'Title', 'NEW FPP GCAS', 'NEW FPP REVISION', 'New FPP Final Status',
        'Is NEW FPP In Controlled Release?', 'OLD FPP GCAS', 'OLD FPP REVISION',
        'Is OLD FPP In Controlled Release?', 'Category', 'Change Request',
        'Department', 'Template Data Created', 'Template Data Created By',
        'Template Name', 'Template Version', 'OU', 'Target Environment',
        'Start Automation', 'Automation Status', 'Automation Details'
    ]
    non_null_columns = [
        'Title', 'NEW FPP GCAS', 'NEW FPP REVISION', 'New FPP Final Status',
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

    def __init__(self, input_file) -> None:
        sheet_name = "MD Automat UseCase1 CopyFPC"
        self.df = pd.read_excel(input_file, sheet_name=sheet_name, dtype=str)
        self.df = self.df.map(lambda x: np.nan if isinstance(x, str) and x.strip() == '' else x)
        self.df.dropna(how='all', inplace=True)
        print(self.df)
        self.errors = {}

        self.non_null_columns = [
            'Title', 'NEW FPP GCAS', 'NEW FPP REVISION', 'New FPP Final Status',
            'Is NEW FPP In Controlled Release?', 'OLD FPP GCAS', 'OLD FPP REVISION',
            'Is OLD FPP In Controlled Release?', 'Change Request', 'Department'
        ]
        self.column_lengths = {'NEW FPP GCAS': 8, 'OLD FPP GCAS': 8,
                               'NEW FPP REVISION': 3, 'OLD FPP REVISION': 3}
        self.membership_list = {
            'Is NEW FPP In Controlled Release?': ['Yes', 'No'],
            'Is OLD FPP In Controlled Release?': ['Yes', 'No'],
            'New FPP Final Status': ['P', 'C']
        }
        self.equality_list = {
            'Is NEW FPP In Controlled Release?': 'Is OLD FPP In Controlled Release?'
        }
        self.unique_list = ['NEW FPP GCAS']

    @staticmethod
    def normalize_col_name(col_name):
        return col_name.lower().replace(' ', '_').replace('?', '')

    @staticmethod
    def check_duplicated_columns(columns):
        dups = columns[columns.duplicated(keep=False)].unique()
        print(f'duplicated_columns: {dups}')
        return list(dups)

    @staticmethod
    def check_missing_columns(columns, required_cols):
        missing_cols = set(required_cols) - set(columns)
        print(f'missing_columns: {missing_cols}')
        return list(missing_cols)

    def check_for_null(self, column):
        try:
            null_rows = self.df[self.df[column].isnull()]
            row_indices = null_rows.index.tolist()
        except KeyError:
            row_indices = list(range(len(self.df)))
        print(f'null_{column}: {row_indices}')
        return row_indices

    def check_length(self, column, length):
        try:
            length_series = self.df[column].astype(str).apply(len)
            row_indices = length_series[length_series != length].index.tolist()
        except KeyError:
            row_indices = list(range(len(self.df)))
        print(f'bad_length_{column}: {row_indices}')
        return row_indices

    def check_membership(self, column, members):
        try:
            errors = self.df[~self.df[column].isin(members)]
            row_indices = errors.index.to_list()
        except KeyError:
            row_indices = list(range(len(self.df)))
        print(f'not_member_{column}: {row_indices}')
        return row_indices

    def check_equality(self, column, column2):
        try:
            errors = self.df[self.df[column] != self.df[column2]]
            row_indices = errors.index.to_list()
        except KeyError:
            row_indices = list(range(len(self.df)))
        print(f'equality_errors: {row_indices}')
        return row_indices

    def check_uniqueness(self, column):
        try:
            duplicates = self.df[self.df.duplicated(column, keep=False)]
            row_indices = duplicates.index.to_list()
        except KeyError:
            row_indices = list(range(len(self.df)))
        print(f'uniquness_errors: {row_indices}')
        return row_indices

    def run_many(self, func, items):
        errors = {}
        if isinstance(items, list):
            for item in items:
                col_name = self.normalize_col_name(item)
                result = func(column=item)
                print(result)
                if result:
                    errors[col_name] = result
        if isinstance(items, dict):
            for key, value in items.items():
                col_name = self.normalize_col_name(key)
                result = func(key, value)
                if result:
                    errors[col_name] = result
        return errors

    def parse_df_to_dict(self):
        data = self.df.to_dict(orient='records')
        for record in data:
            for key, value in record.items():
                if isinstance(value, float) and np.isnan(value):
                    record[key] = None
        return data

    def validate(self):
        columns = self.df.columns
        self.errors['duplicated_columns'] = self.check_duplicated_columns(columns)
        self.errors['missing_columns'] = self.check_missing_columns(columns, self.required_columns)
        self.errors['null_errors'] = self.run_many(self.check_for_null, self.non_null_columns)
        self.errors['length_errors'] = self.run_many(self.check_length, self.column_lengths)
        self.errors['membership_errors'] = self.run_many(self.check_membership, self.membership_list)
        self.errors['equality_errors'] = self.run_many(self.check_equality, self.equality_list)
        self.errors['uniqueness_error'] = self.run_many(self.check_uniqueness, self.unique_list)

        # filter out successfull checks
        self.errors = {key: value for key, value in self.errors.items() if value}
        return self.errors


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
