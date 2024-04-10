import pytest
import pandas as pd
from copyfpc.validators import InputValidatorCopyFPC

input_file = './copyfpc/tests/copy_fpc_input.xlsx'
input_file_success = './copyfpc/tests/copy_fpc_input_success.xlsx'
sheet_name = "MD Automat UseCase1 CopyFPC"


@pytest.mark.parametrize("data, expected", [
        (['col1', 'col1'], ['col1']),
        (['col1', 'col2'], []),
    ],
)
def test_check_duplicated_columns(data, expected):
    columns = pd.Series(data) # Arrange
    result = InputValidatorCopyFPC.check_duplicated_columns(columns) # Act
    assert result == expected # Assert

@pytest.mark.parametrize("data, expected_cols, expected", [
        (['col1', 'col2'], ['col1', 'col2', 'col3'], ['col3']),
        (['col1', 'col2'], ['col1', 'col2'], []),
    ],
)
def test_check_missing_columns(data, expected_cols, expected):
    columns = pd.Series(data) # Arrange
    result = InputValidatorCopyFPC.check_missing_columns(columns, expected_cols)
    assert result == expected # Assert

@pytest.mark.parametrize("input_file, column, expected", [
        (input_file_success, 'New FPP Final Status', []), # successful run
        (input_file, 'missing', [i for i in list(range(6))]), # missing column run
        (input_file, 'NEW FPP GCAS', [3]), # failed run
    ],
)
def test_check_for_null(input_file, column, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    result = validator.check_for_null(column=column)
    assert result == expected

@pytest.mark.parametrize("input_file, column, length, expected", [
        (input_file_success, 'NEW FPP GCAS', 8, []), # successful run
        (input_file, 'missing', 8, [i for i in list(range(6))]), # missing column run
        (input_file, 'NEW FPP GCAS', 9, [i for i in list(range(6))]), # bad length run
    ],
)
def test_check_length(input_file, column, length, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    result = validator.check_length(column=column, length=length)
    assert result == expected

@pytest.mark.parametrize("input_file, column, members, expected", [
        (input_file_success, 'New FPP Final Status', ('P', 'C'), []), # successful run
        (input_file, 'missing', ['A'], [i for i in list(range(6))]), # missing column run
        (input_file_success, 'New FPP Final Status', ['P'], [1]), # bad length run
    ],
)
def test_check_membership(input_file, column, members, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    result = validator.check_membership(column=column, members=members)
    assert result == expected


@pytest.mark.parametrize("input_file, column, column2, expected", [
        (input_file_success, 'Is NEW FPP In Controlled Release?', 'Is OLD FPP In Controlled Release?', []), # successful run
        (input_file, 'Is NEW FPP In Controlled Release?', 'Is OLD FPP In Controlled Release?', [1]), # bad length run
        (input_file, 'missing', 'Is OLD FPP In Controlled Release?', [i for i in list(range(6))]), # missing column run
    ],
)
def test_check_equality(input_file, column, column2, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    result = validator.check_equality(column=column, column2=column2)
    assert result == expected

@pytest.mark.parametrize("input_file, column, expected", [
        (input_file_success, 'NEW FPP GCAS', []), # successful run
        (input_file, 'NEW FPP GCAS', [2, 4]), # bad length run
        (input_file, 'missing', [i for i in list(range(6))]), # missing column run
    ],
)
def test_check_uniqueness(input_file, column, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    result = validator.check_uniqueness(column=column)
    assert result == expected

@pytest.mark.parametrize("input_file, expected", [
    (input_file_success, {}), (input_file, {'title': [1]}),
])
def test_run_many_list(input_file, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    func = validator.check_for_null
    items = ['Title']
    result = validator.run_many(func, items)
    assert result == expected

@pytest.mark.parametrize("input_file, expected", [
    (input_file_success, {}), (input_file, {'title': [1]}),
])
def test_run_many_dict(input_file, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    func = validator.check_for_null
    items = ['Title']
    result = validator.run_many(func, items)
    assert result == expected

@pytest.mark.parametrize("input_file, expected", [
    (input_file_success, {}),
])
def test_validate_success(input_file, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    result = validator.validate()
    assert result == expected

@pytest.mark.parametrize("input_file, expected", [
    (input_file, {'missing_columns': ['New FPP Final Status'],
                  'null_errors': {'title': [1], 'new_fpp_gcas': [3], 'new_fpp_final_status': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]},
                  'length_errors': {'new_fpp_gcas': [3]},
                  'membership_errors': {'new_fpp_final_status': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]}, 'equality_errors': {'is_new_fpp_in_controlled_release': [1]},
                  'uniqueness_error': {'new_fpp_gcas': [2, 4]}}),
])
def test_validate_failed(input_file, expected):
    validator = InputValidatorCopyFPC(input_file=input_file)
    validator.df = validator.df.iloc[:6]
    result = validator.validate()
    assert result['null_errors']['title'] == expected['null_errors']['title']