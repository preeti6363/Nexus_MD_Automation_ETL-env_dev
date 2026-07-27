import re
from datetime import datetime
from typing import Any, NoReturn

from rest_framework import serializers

_TABLE_ID_PATTERN = re.compile(r'^[A-Za-z0-9._-]+$')
_USER_KEY_PATTERN = re.compile(r'^[A-Za-z0-9._@-]+$')
SUPPORTED_TABLE_IDS = {
    'enovia.prod',
    'enovia.master-frame',
    'enovia.test-method',
    'enovia.master-method-match',
    'enovia.method-match',
    'enovia.master-sme-review',
    'enovia.sme-review',
}


def _detail_error(message: str) -> NoReturn:
    raise serializers.ValidationError({'detail': message})


def normalize_table_id(table_id: str) -> str:
    normalized = table_id.strip()
    if not normalized or len(normalized) > 128 or not _TABLE_ID_PATTERN.fullmatch(normalized):
        _detail_error('Invalid tableid.')

    return normalized


def normalize_user_key(user_key: str) -> str:
    normalized = user_key.strip()
    if not normalized or len(normalized) > 256 or not _USER_KEY_PATTERN.fullmatch(normalized):
        _detail_error('Invalid X-MDAuto-User header.')

    return normalized


def is_supported_table_id(table_id: str) -> bool:
    return table_id in SUPPORTED_TABLE_IDS


class ColumnSettingsSerializer(serializers.Serializer):
    column_name = serializers.CharField(max_length=255, trim_whitespace=True)
    column_label = serializers.CharField(max_length=255, trim_whitespace=True, allow_blank=True)
    hidden = serializers.BooleanField()
    order_num = serializers.IntegerField(min_value=0)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        index = self.context.get('index')
        index_label = index if index is not None else '<unknown>'

        if not isinstance(data, dict):
            _detail_error(f'Column at index {index_label} must be an object.')

        raw_column_name = data.get('column_name')
        if not isinstance(raw_column_name, str):
            _detail_error(f'Column at index {index_label} must have a non-empty column_name.')
        column_name = raw_column_name.strip()
        if not column_name:
            _detail_error(f'Column at index {index_label} must have a non-empty column_name.')

        raw_column_label = data.get('column_label')
        if not isinstance(raw_column_label, str):
            _detail_error(f'Column {column_name} must have column_label value.')
        column_label = raw_column_label.strip()

        hidden = data.get('hidden')
        if not isinstance(hidden, bool):
            _detail_error(f'Column {column_name} must have boolean hidden value.')

        order_num = data.get('order_num')
        if isinstance(order_num, bool) or not isinstance(order_num, int) or order_num < 0:
            _detail_error(
                f'Column {column_name} must have order_num as a finite number greater than or equal to 0.'
            )

        return {
            'column_name': column_name,
            'column_label': column_label,
            'hidden': hidden,
            'order_num': order_num,
        }


class TableColumnSettingsSerializer(serializers.Serializer):
    table_id = serializers.CharField(max_length=128, trim_whitespace=True)
    columns = ColumnSettingsSerializer(many=True)
    version = serializers.IntegerField(required=False, read_only=True)
    updated_at = serializers.DateTimeField(required=False, read_only=True)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict):
            _detail_error('Request body must be an object.')

        raw_query_table_id = self.context.get('tableid')
        if raw_query_table_id is None or not str(raw_query_table_id).strip():
            _detail_error('Query parameter tableid is required.')
        query_table_id = normalize_table_id(str(raw_query_table_id))

        raw_body_table_id = data.get('table_id')
        if isinstance(raw_body_table_id, str):
            body_table_id_value = raw_body_table_id
        else:
            _detail_error('Request body table_id is required.')
        if not body_table_id_value.strip():
            _detail_error('Request body table_id is required.')
        body_table_id = normalize_table_id(body_table_id_value)

        if body_table_id != query_table_id:
            _detail_error('Request body table_id must match query parameter tableid.')

        raw_columns = data.get('columns')
        if not isinstance(raw_columns, list):
            _detail_error('Request body columns must be an array.')
        columns: list[Any] = raw_columns

        normalized_columns: list[dict[str, Any]] = []
        seen_column_names: set[str] = set()
        seen_order_nums: set[int] = set()

        for index, column in enumerate(columns):
            serializer = ColumnSettingsSerializer(context={'index': index})
            normalized_column = serializer.run_validation(column)
            column_name = normalized_column['column_name']
            order_num = normalized_column['order_num']

            if column_name in seen_column_names:
                _detail_error(f'Duplicate column_name is not allowed: {column_name}.')
            seen_column_names.add(column_name)

            if order_num in seen_order_nums:
                _detail_error(f'Duplicate order_num is not allowed: {order_num}.')
            seen_order_nums.add(order_num)

            normalized_columns.append(normalized_column)

        return {
            'table_id': body_table_id,
            'columns': normalized_columns,
        }

    def to_representation(self, instance: Any) -> dict[str, Any]:
        table_id = instance.get('table_id') if isinstance(instance, dict) else instance.table_id
        columns = instance.get('columns') if isinstance(instance, dict) else instance.columns_json
        version = instance.get('version') if isinstance(instance, dict) else getattr(instance, 'version', None)
        updated_at = instance.get('updated_at') if isinstance(instance, dict) else getattr(instance, 'updated_at', None)

        representation = {
            'table_id': table_id,
            'columns': columns or [],
        }

        if version is not None:
            representation['version'] = version
        if updated_at is not None:
            if isinstance(updated_at, datetime):
                representation['updated_at'] = serializers.DateTimeField().to_representation(updated_at)
            else:
                representation['updated_at'] = updated_at

        return representation
