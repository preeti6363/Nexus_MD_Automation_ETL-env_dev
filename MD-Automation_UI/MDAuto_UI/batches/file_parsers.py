import csv
import io
from collections import OrderedDict
from itertools import zip_longest
from pathlib import Path

from openpyxl import load_workbook
from rest_framework import serializers


HEADER_ROW_MARKER = 'Receive Samples?'
REQUIRED_HEADERS = {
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
}
FORWARD_FILL_HEADERS = {
    'Receive Samples?',
    'Inspection Type',
    'Create QC Batches',
    'Group QC Method',
    'Product  EXAMPLES',
    'Product Variant',
    'Material Type',
}


def parse_batch_upload_file(uploaded_file, site: str) -> list[dict]:
    rows = _load_rows(uploaded_file)
    header_index, headers = _find_header_row(rows)
    data_rows = rows[header_index + 1:]
    normalized_rows = _normalize_rows(headers, data_rows)
    return _build_batch_payloads(normalized_rows, site)


def _load_rows(uploaded_file) -> list[list[str]]:
    extension = Path(uploaded_file.name).suffix.lower()
    uploaded_file.seek(0)

    if extension == '.csv':
        content = uploaded_file.read()
        if isinstance(content, bytes):
            text = content.decode('utf-8-sig')
        else:
            text = content
        return list(csv.reader(io.StringIO(text)))

    if extension == '.xlsx':
        workbook = load_workbook(uploaded_file, data_only=True, read_only=True)
        worksheet = workbook.active
        return [list(row) for row in worksheet.iter_rows(values_only=True)]

    raise serializers.ValidationError('Unsupported file type.')


def _find_header_row(rows: list[list[str]]) -> tuple[int, list[str]]:
    for index, row in enumerate(rows):
        normalized = [_stringify(value) for value in row]
        if HEADER_ROW_MARKER in normalized and REQUIRED_HEADERS.issubset(set(normalized)):
            return index, normalized
    raise serializers.ValidationError('Could not find the expected upload template header row.')


def _normalize_rows(headers: list[str], rows: list[list[str]]) -> list[dict]:
    normalized_rows = []
    previous_values = {}

    for row_number, row in enumerate(rows, start=2):
        normalized = {
            header: _stringify(value)
            for header, value in zip_longest(headers, row, fillvalue='')
            if header
        }

        if not any(normalized.values()):
            continue

        for header in FORWARD_FILL_HEADERS:
            if not normalized.get(header):
                normalized[header] = previous_values.get(header, '')
            elif normalized[header]:
                previous_values[header] = normalized[header]

        if not normalized.get('Product Variant'):
            continue

        normalized['_row_number'] = row_number
        normalized_rows.append(normalized)

    if not normalized_rows:
        raise serializers.ValidationError('The uploaded file does not contain any batch rows.')

    return normalized_rows


def _build_batch_payloads(rows: list[dict], site: str) -> list[dict]:
    grouped_batches = OrderedDict()

    for row in rows:
        product = row.get('Product  EXAMPLES', '')
        if not product:
            raise serializers.ValidationError(
                f"Row {row['_row_number']}: Product  EXAMPLES is required."
            )

        product_variant = row.get('Product Variant', '')
        if not product_variant:
            raise serializers.ValidationError(
                f"Row {row['_row_number']}: Product Variant is required."
            )

        product_type = row.get('Material Type', '')
        if not product_type:
            raise serializers.ValidationError(
                f"Row {row['_row_number']}: Material Type is required."
            )

        batch_key = (
            product,
            product_variant,
            product_type,
            _parse_bool(row.get('Receive Samples?')),
            row.get('Inspection Type', ''),
            _parse_bool(row.get('Group QC Method')),
            _parse_bool(row.get('Create QC Batches')),
            site,
        )

        payload = grouped_batches.setdefault(
            batch_key,
            {
                'product': product,
                'product_variant': product_variant,
                'product_type': product_type,
                'security_department_site': site,
                'inspection_type': row.get('Inspection Type', ''),
                'receive_samples': _parse_bool(row.get('Receive Samples?')),
                'group_qc_methods': _parse_bool(row.get('Group QC Method')),
                'create_qc_batches': _parse_bool(row.get('Create QC Batches')),
                'samples': [],
            },
        )

        quantity = _parse_int(row.get('Additional Sample QTY'))
        has_sample_details = any(
            row.get(column)
            for column in ('Process Stage', 'Source Label', 'Sample Template', 'Level')
        )

        if quantity <= 0 and not has_sample_details:
            continue

        if quantity <= 0:
            raise serializers.ValidationError(
                f"Row {row['_row_number']}: Additional Sample QTY must be greater than 0 when sample details are provided."
            )

        payload['samples'].append(
            {
                'quantity': quantity,
                'source_label': _required_value(row, 'Source Label'),
                'template': _required_value(row, 'Sample Template'),
                'receive_samples': _parse_bool(row.get('Receive Additional Samples')),
                'type': product_type,
                'process_stage': _required_value(row, 'Process Stage'),
                'level': _required_value(row, 'Level'),
            }
        )

    return list(grouped_batches.values())


def _required_value(row: dict, column_name: str) -> str:
    value = row.get(column_name, '')
    if value:
        return value
    raise serializers.ValidationError(
        f"Row {row['_row_number']}: {column_name} is required."
    )


def _parse_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    normalized = _stringify(value).strip().lower()
    return normalized in {'true', 'yes', 'y', '1'}


def _parse_int(value) -> int:
    normalized = _stringify(value).strip()
    if not normalized:
        return 0
    try:
        return int(float(normalized))
    except ValueError as exc:
        raise serializers.ValidationError(f'Invalid integer value: {value}') from exc


def _stringify(value) -> str:
    if value is None:
        return ''
    return str(value).strip()