import pandas as pd
from datetime import datetime

FOR = ' FOR '
COLUMNS = ['Time Stamp','Step','Description','Expected Result','Actual Result','Test Result','Test Result Detail']

# Evalaluate TestData and add to summary dataframe.  Checks to see if the actual and expected values are the same.
def evaluate_test(df, test_data_model, method='match'):
    # NOTE: Valid methods include: match, in, input.
    m=test_data_model
    
    # Tests to see if the actual and expected values match.
    if method == 'match':
        if m.actual == m.expected:
            m.test = 'PASS'
            m.test_detail = f'PASS: The expected value of "{m.expected}" matches the actual value of "{m.actual}" FOR {m.scope}'
        else:
            m.test = 'FAIL'
            m.test_detail = f'FAIL: The expected value of "{m.expected}" DOES NOT match the actual value of "{m.actual}" FOR {m.scope}'
    
    # Tests to see if the expected value is in the actual value.
    elif method == 'in':
        if m.expected in m.actual:
            m.test = 'PASS'
            m.test_detail = 'PASS: The expected value of "' + m.expected + '" is in the actual value of "' + m.actual + FOR + m.scope
        else:
            m.test = 'FAIL'
            m.test_detail = 'FAIL: The expected value of "' + m.expected + '" IS NOT in the actual value of "' + m.actual + FOR + m.scope
    
    # Tests to see if the expected value is not in the actual value.
    elif method == 'not in':
        if m.expected in m.actual:
            m.test = 'FAIL'
            m.test_detail = 'FAIL: The expected value of "' + m.expected + '" is in the actual value of "' + m.actual + FOR + m.scope
        else:
            m.test = 'PASS'
            m.test_detail = 'PASS: The expected value of "' + m.expected + '" IS NOT in the actual value of "' + m.actual + FOR + m.scope

    # If the value is an input value.  NOTE: No tests occur, purely for documentation purposes.
    elif method == 'input':
        m.test = ''
        m.test_detail = ''

    # Summarizes the Test
    elif method == 'summarize':
        test_result = 'Test Result'
        m.step = 'SUMMARY'
        m.description = 'Summary of the Results'
        passes = df[df[test_result] == 'PASS'].shape[0]
        fails = df[df[test_result] == 'FAIL'].shape[0]
        m.test_detail = 'PASSES='+str(passes)+'; FAILS='+str(fails)
        if fails == 0:
            m.test = 'PASS'
        else:
            m.test = 'FAIL'

    m.timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    data = [m.timestamp, m.step, m.description, m.expected, m.actual, m.test, m.test_detail]
    df1 = pd.DataFrame([data], columns=COLUMNS)
    df = pd.concat([df,df1])
    return df
