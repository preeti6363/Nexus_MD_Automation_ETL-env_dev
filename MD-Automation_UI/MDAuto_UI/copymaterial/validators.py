import pandas as pd
import numpy as np

from nexus.input_validator import BaseInputValidator


class InputValidatorCopyMaterial(BaseInputValidator):
    """
    This is an input validator for input files used for Use Case 1.
    Args:
        input_file: XLMX file.
    """
    required_columns = [
        'Title', 'Product ID', 'Enovia Product Revision', 'Source Site',
        'Target Site', 'Category', 'Change Request', 'Type of Work',
        'Is Auto Batch Release', 'Spec Version Status',
        'Sampling Plan Version Status', 'OU'
    ]
    required_columns = [
        'Title', 'Product ID', 'Enovia Product Revision', 'Source Site',
        'Target Site', 'Category', 'Change Request', 'Type of Work',
        'Is Auto Batch Release', 'Spec Version Status',
        'Sampling Plan Version Status', 'OU'
    ]
    non_null_columns = [
        'Title', 'Product ID', 'Enovia Product Revision', 'Source Site',
        'Target Site', 'Category', 'Change Request', 'Type of Work',
        'Is Auto Batch Release', 'Spec Version Status',
        'Sampling Plan Version Status', 'OU'
    ]
    column_lengths = {'Product ID': 8, 'Enovia Product Revision': 3}
    membership_list = {
        'Is Auto Batch Release': ['Yes', 'No'],
        'Spec Version Status': ['P', 'C'],
        'Sampling Plan Version Status': ['P', 'C']
    }
    equality_list = {}
    unique_list = ['Product ID']
    sheet_name = "MDA CopyMaterial"

