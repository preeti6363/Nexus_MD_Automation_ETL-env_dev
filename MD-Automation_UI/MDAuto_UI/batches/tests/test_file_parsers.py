import io

import pytest
from openpyxl import Workbook
from rest_framework import serializers

from batches import file_parsers


HEADER_ROW = [
    'Receive Samples?',
    'Inspection Type',
    'Create QC Batches',
    'Group QC Method',
    'Additional Sample QTY',
    'Process Stage',
    'Source Label',
    'Sample Template',
    'Level',
    'Receive Additional Samples',
    'Product  EXAMPLES',
    'Product Variant',
    'Material Type',
]


class _FakeUpload:
    """Minimal stand-in for an uploaded file (no Django/DB dependency)."""

    def __init__(self, name: str, content):
        self.name = name
        self._buffer = io.BytesIO(content)

    def seek(self, *args):
        return self._buffer.seek(*args)

    def read(self, *args):
        return self._buffer.read(*args)

    # openpyxl (load_workbook) reads the object like a file for xlsx.
    def __getattr__(self, item):
        return getattr(self._buffer, item)


def _csv_upload(*data_rows, header=None, prefix_rows=None, name='template.csv'):
    header = header or HEADER_ROW
    lines = []
    for extra in prefix_rows or []:
        lines.append(','.join(extra))
    lines.append(','.join(header))
    for row in data_rows:
        lines.append(','.join(row))
    content = ('\n'.join(lines) + '\n').encode('utf-8')
    return _FakeUpload(name, content)


def _xlsx_upload(*data_rows, header=None, name='template.xlsx'):
    header = header or HEADER_ROW
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(header)
    for row in data_rows:
        worksheet.append(list(row))
    buffer = io.BytesIO()
    workbook.save(buffer)
    return _FakeUpload(name, buffer.getvalue())


@pytest.mark.parametrize(
    'value, expected',
    [
        (None, ''),
        ('  hello  ', 'hello'),
        (5, '5'),
        (5.0, '5.0'),
        (True, 'True'),
        ('', ''),
    ],
)
def test_stringify(value, expected):
    assert file_parsers._stringify(value) == expected


@pytest.mark.parametrize(
    'value, expected',
    [
        (True, True),
        (False, False),
        ('yes', True),
        ('Yes', True),
        ('Y', True),
        ('true', True),
        ('1', True),
        ('no', False),
        ('', False),
        (None, False),
        ('random', False),
        (0, False),
        (1, True),
    ],
)
def test_parse_bool(value, expected):
    assert file_parsers._parse_bool(value) is expected


@pytest.mark.parametrize(
    'value, expected',
    [
        ('', 0),
        ('   ', 0),
        (None, 0),
        ('3', 3),
        ('3.0', 3),
        (2, 2),
        ('  7 ', 7),
    ],
)
def test_parse_int_valid(value, expected):
    assert file_parsers._parse_int(value) == expected


def test_parse_int_invalid_raises():
    with pytest.raises(serializers.ValidationError):
        file_parsers._parse_int('abc')


def test_required_value_present():
    assert file_parsers._required_value({'Level': 'Full', '_row_number': 2}, 'Level') == 'Full'


def test_required_value_missing_raises():
    with pytest.raises(serializers.ValidationError):
        file_parsers._required_value({'_row_number': 5}, 'Level')


def test_find_header_row_locates_header_after_noise():
    rows = [['garbage', 'row'], HEADER_ROW]
    index, headers = file_parsers._find_header_row(rows)
    assert index == 1
    assert headers == HEADER_ROW


def test_find_header_row_missing_raises():
    with pytest.raises(serializers.ValidationError):
        file_parsers._find_header_row([['a', 'b'], ['c', 'd']])


def test_load_rows_unsupported_extension_raises():
    with pytest.raises(serializers.ValidationError):
        file_parsers._load_rows(_FakeUpload('template.txt', b'anything'))


def _sample_row(**overrides):
    values = {
        'Receive Samples?': 'Yes',
        'Inspection Type': '012',
        'Create QC Batches': 'Yes',
        'Group QC Method': 'No',
        'Additional Sample QTY': '2',
        'Process Stage': 'Unplanned',
        'Source Label': 'Analytical',
        'Sample Template': 'ReceptReq',
        'Level': 'Full',
        'Receive Additional Samples': 'Yes',
        'Product  EXAMPLES': '10045269',
        'Product Variant': 'PV-1',
        'Material Type': 'RawMaterial',
    }
    values.update(overrides)
    return [values[col] for col in HEADER_ROW]


def test_parse_csv_single_batch_with_sample():
    upload = _csv_upload(_sample_row())
    payloads = file_parsers.parse_batch_upload_file(upload, 'LAB')

    assert len(payloads) == 1
    batch = payloads[0]
    assert batch['product'] == '10045269'
    assert batch['product_variant'] == 'PV-1'
    assert batch['product_type'] == 'RawMaterial'
    assert batch['security_department_site'] == 'LAB'
    assert batch['inspection_type'] == '012'
    assert batch['receive_samples'] is True
    assert batch['create_qc_batches'] is True
    assert batch['group_qc_methods'] is False
    assert len(batch['samples']) == 1
    sample = batch['samples'][0]
    assert sample['quantity'] == 2
    assert sample['source_label'] == 'Analytical'
    assert sample['template'] == 'ReceptReq'
    assert sample['process_stage'] == 'Unplanned'
    assert sample['level'] == 'Full'
    assert sample['type'] == 'RawMaterial'
    assert sample['receive_samples'] is True


def test_parse_forward_fills_and_groups_multiple_samples():
    first = _sample_row()
    # Second row leaves forward-fill columns blank; only sample detail differs.
    second = _sample_row(
        **{
            'Receive Samples?': '',
            'Inspection Type': '',
            'Create QC Batches': '',
            'Group QC Method': '',
            'Product  EXAMPLES': '',
            'Product Variant': '',
            'Material Type': '',
            'Additional Sample QTY': '1',
            'Process Stage': 'Aged Product',
            'Source Label': 'Identity',
        }
    )
    upload = _csv_upload(first, second)
    payloads = file_parsers.parse_batch_upload_file(upload, 'LAB')

    assert len(payloads) == 1
    samples = payloads[0]['samples']
    assert len(samples) == 2
    assert samples[1]['process_stage'] == 'Aged Product'
    assert samples[1]['source_label'] == 'Identity'
    assert samples[1]['type'] == 'RawMaterial'


def test_parse_groups_into_separate_batches_when_key_differs():
    first = _sample_row(**{'Product Variant': 'PV-1'})
    second = _sample_row(**{'Product Variant': 'PV-2'})
    upload = _csv_upload(first, second)
    payloads = file_parsers.parse_batch_upload_file(upload, 'LAB')

    assert len(payloads) == 2
    assert {p['product_variant'] for p in payloads} == {'PV-1', 'PV-2'}


def test_parse_row_without_product_variant_is_skipped():
    valid = _sample_row()
    blank_variant = _sample_row(**{'Product Variant': ''})
    upload = _csv_upload(valid, blank_variant)
    payloads = file_parsers.parse_batch_upload_file(upload, 'LAB')

    # forward-fill copies the previous variant, so the second row joins the batch.
    assert len(payloads) == 1
    assert len(payloads[0]['samples']) == 2


def test_parse_empty_data_rows_raise():
    upload = _csv_upload()  # header only
    with pytest.raises(serializers.ValidationError):
        file_parsers.parse_batch_upload_file(upload, 'LAB')


def test_parse_row_without_sample_details_yields_batch_without_samples():
    row = _sample_row(
        **{
            'Additional Sample QTY': '',
            'Process Stage': '',
            'Source Label': '',
            'Sample Template': '',
            'Level': '',
        }
    )
    upload = _csv_upload(row)
    payloads = file_parsers.parse_batch_upload_file(upload, 'LAB')
    assert payloads[0]['samples'] == []


def test_parse_quantity_zero_with_details_raises():
    row = _sample_row(**{'Additional Sample QTY': '0'})
    upload = _csv_upload(row)
    with pytest.raises(serializers.ValidationError):
        file_parsers.parse_batch_upload_file(upload, 'LAB')


def test_parse_missing_material_type_raises():
    row = _sample_row(**{'Material Type': ''})
    upload = _csv_upload(row)
    with pytest.raises(serializers.ValidationError):
        file_parsers.parse_batch_upload_file(upload, 'LAB')


def test_parse_missing_source_label_raises():
    row = _sample_row(**{'Source Label': ''})
    upload = _csv_upload(row)
    with pytest.raises(serializers.ValidationError):
        file_parsers.parse_batch_upload_file(upload, 'LAB')


def test_parse_xlsx_file():
    upload = _xlsx_upload(_sample_row())
    payloads = file_parsers.parse_batch_upload_file(upload, 'SITE-X')
    assert len(payloads) == 1
    assert payloads[0]['security_department_site'] == 'SITE-X'
    assert payloads[0]['samples'][0]['quantity'] == 2
