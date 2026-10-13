"""Serializers owned by the Specifications overview section."""

from collections.abc import Mapping
from datetime import date, datetime, time, timezone
import re
import unicodedata

from rest_framework import serializers

from .nexus_dates import (
    NEXUS_SOURCE_TIME_ZONE,
    NonexistentNexusSpecificationDateError,
    normalize_nexus_datetime,
)


class SpecificationResponseItemSerializer(serializers.Serializer):
    spec_id = serializers.CharField(source='specid')
    spec_version = serializers.CharField(source='specversionid')
    spec_description = serializers.CharField(source='specdesc', allow_null=True)
    reference_key = serializers.CharField(source='u_referencekey', allow_null=True)
    security_department = serializers.CharField(
        source='securitydepartment',
        allow_null=True,
    )
    spec_version_status = serializers.CharField(source='versionstatus', allow_null=True)


class SpecificationSearchSerializer(serializers.Serializer):
    spec_id = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
        trim_whitespace=True,
    )
    spec_version = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
        trim_whitespace=True,
    )
    reference_key = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
        trim_whitespace=True,
    )
    page = serializers.IntegerField(default=1, min_value=1)
    page_size = serializers.IntegerField(default=50, min_value=1, max_value=500)


class SpecificationSearchResponseSerializer(serializers.Serializer):
    specifications = SpecificationResponseItemSerializer(many=True)
    page = serializers.IntegerField(min_value=1)
    page_size = serializers.IntegerField(min_value=1)
    total = serializers.IntegerField(min_value=0)
    total_pages = serializers.IntegerField(min_value=0)


class SecurityDepartmentSearchSerializer(serializers.Serializer):
    search = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
        trim_whitespace=True,
    )
    offset = serializers.IntegerField(default=0, min_value=0)
    limit = serializers.IntegerField(default=40, min_value=1, max_value=100)


class SecurityDepartmentItemSerializer(serializers.Serializer):
    department_id = serializers.CharField(source='departmentid')
    department_description = serializers.CharField(
        source='departmentdesc',
        allow_null=True,
    )


class SecurityDepartmentSearchResponseSerializer(serializers.Serializer):
    items = SecurityDepartmentItemSerializer(many=True)
    total = serializers.IntegerField(min_value=0)
    offset = serializers.IntegerField(min_value=0)
    limit = serializers.IntegerField(min_value=1)


class ValueLabelSerializer(serializers.Serializer):
    value = serializers.CharField(allow_null=True)
    label = serializers.CharField(allow_null=True)


class SpecificationEditOptionsResponseSerializer(serializers.Serializer):
    spec_version_status = ValueLabelSerializer(many=True)
    rule_type = ValueLabelSerializer(many=True)
    spec_usage = ValueLabelSerializer(many=True)
    reference_system = ValueLabelSerializer(many=True)
    default_condition = ValueLabelSerializer(many=True)


class SpecificationDetailsSerializer(serializers.Serializer):
    spec_id = serializers.CharField(source='specid')
    spec_version = serializers.CharField(source='specversionid')
    spec_description = serializers.CharField(source='specdesc', allow_null=True)
    spec_version_status = ValueLabelSerializer()
    oos_generating = serializers.BooleanField()
    spec_purpose = serializers.CharField(source='u_specpurpose', allow_null=True)
    spec_usage = ValueLabelSerializer()
    rule_type = ValueLabelSerializer()
    default_condition = serializers.CharField(
        source='defaultcondition',
        allow_null=True,
    )
    effective_date = serializers.DateTimeField(
        source='versioneffectivedt',
        allow_null=True,
        default_timezone=timezone.utc,
    )
    approval_date = serializers.DateTimeField(
        source='versionapproveddt',
        allow_null=True,
        default_timezone=timezone.utc,
    )
    create_date = serializers.DateTimeField(
        source='createdt',
        allow_null=True,
        default_timezone=timezone.utc,
    )
    create_by = ValueLabelSerializer()
    mod_date = serializers.DateTimeField(
        source='moddt',
        allow_null=True,
        default_timezone=timezone.utc,
    )
    mod_by = ValueLabelSerializer()
    security_department = serializers.CharField(
        source='securitydepartment',
        allow_null=True,
    )
    security_department_description = serializers.CharField(
        allow_null=True,
    )
    reference_system = serializers.CharField(
        source='u_referencesystem',
        allow_null=True,
    )
    reference_key = serializers.CharField(source='u_referencekey', allow_null=True)
    manufacturing_status = serializers.CharField(
        source='u_manufacturingstatus',
        allow_null=True,
    )
    enovia_part_path_key = serializers.CharField(
        source='u_enoviapartpathkey',
        allow_null=True,
    )
    restricted = serializers.BooleanField()
    ats_number = serializers.CharField(source='u_atsnumber', allow_null=True)
    ats_expiration_date = serializers.DateTimeField(
        source='u_atsexpirationdate',
        allow_null=True,
        default_timezone=timezone.utc,
    )


class SpecificationDetailsResponseSerializer(serializers.Serializer):
    specification = SpecificationDetailsSerializer()


class SpecificationDetailsRequestSerializer(serializers.Serializer):
    spec_id = serializers.CharField(trim_whitespace=True)
    spec_version = serializers.CharField(trim_whitespace=True)


class StrictStringField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail('invalid')
        return super().to_internal_value(data)


class SingleSDIKeyField(StrictStringField):
    def __init__(self, **kwargs):
        kwargs.setdefault('trim_whitespace', False)
        super().__init__(max_length=40, **kwargs)

    def to_internal_value(self, data):
        if (
            isinstance(data, str)
            and (
                ';' in data
                or '/' in data
                or any(unicodedata.category(char) in ('Cc', 'Cf', 'Cs') for char in data)
            )
        ):
            raise serializers.ValidationError('Expected a single SDI key.')
        value = super().to_internal_value(data)
        if not value.strip():
            raise serializers.ValidationError('Expected a single SDI key.')
        if not self.trim_whitespace and value != value.strip():
            raise serializers.ValidationError('Expected a canonical SDI key.')
        return value


class SpecificationVersionIdentitySerializer(serializers.Serializer):
    spec_id = SingleSDIKeyField()
    spec_version = SingleSDIKeyField()


class SpecificationVersionSourceSerializer(serializers.Serializer):
    spec_id = SingleSDIKeyField(trim_whitespace=True)
    spec_version = SingleSDIKeyField(trim_whitespace=True)


class SpecificationVersionRequestSerializer(serializers.Serializer):
    audit_reason = StrictStringField(required=False, allow_blank=True)

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = set(data) - set(self.fields)
            if unknown_fields:
                raise serializers.ValidationError(
                    {field: 'Unknown field.' for field in unknown_fields}
                )
        return super().to_internal_value(data)


class SpecificationVersionResponseSerializer(serializers.Serializer):
    specification = SpecificationVersionIdentitySerializer()


class StrictBooleanField(serializers.BooleanField):
    def to_internal_value(self, data):
        if type(data) is not bool:
            self.fail('invalid', input=data)
        return data


class SpecificationEditDateField(serializers.DateTimeField):
    DATE_PATTERN = r'[0-9]{4}-[0-9]{2}-[0-9]{2}'
    TIMESTAMP_PATTERN = (
        DATE_PATTERN + r'T[0-9]{2}:[0-9]{2}:[0-9]{2}'
        r'(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-5][0-9])'
    )
    default_error_messages = {
        'invalid': 'Expected YYYY-MM-DD or an ISO 8601 timestamp with an explicit timezone.',
        'precision': 'Sub-second timestamps are not supported.',
        'ambiguous': 'This timestamp cannot be preserved by the Nexus date readback policy.',
    }

    def __init__(self, **kwargs):
        super().__init__(default_timezone=NEXUS_SOURCE_TIME_ZONE, **kwargs)

    def to_internal_value(self, data):
        if data == '':
            return None
        if isinstance(data, str):
            if re.fullmatch(self.DATE_PATTERN, data):
                try:
                    data = datetime.combine(
                        date.fromisoformat(data), time(), tzinfo=NEXUS_SOURCE_TIME_ZONE,
                    )
                except ValueError:
                    self.fail('invalid')
            elif not re.fullmatch(self.TIMESTAMP_PATTERN, data):
                self.fail('invalid')
        return super().to_internal_value(data)

    def enforce_timezone(self, value):
        if value.tzinfo is None or value.utcoffset() is None:
            self.fail('invalid')
        if value.microsecond:
            self.fail('precision')
        local_value = super().enforce_timezone(value)
        try:
            readback = normalize_nexus_datetime(local_value.replace(tzinfo=None))
            original = value.astimezone(timezone.utc)
        except (NonexistentNexusSpecificationDateError, OverflowError, ValueError):
            self.fail('invalid')
        if readback != original:
            self.fail('ambiguous')
        return local_value


class SpecificationEditRequestSerializer(serializers.Serializer):
    IGNORED_DATE_FIELDS = frozenset({
        'approval_date',
        'create_date',
        'mod_date',
    })

    spec_description = StrictStringField(
        required=False, allow_null=True, allow_blank=True,
        max_length=255, trim_whitespace=False,
    )
    oos_generating = StrictBooleanField(required=False)
    spec_usage = StrictStringField(
        required=False, allow_null=True, allow_blank=True,
        max_length=80, trim_whitespace=False,
    )
    rule_type = StrictStringField(required=False, trim_whitespace=False)
    default_condition = StrictStringField(
        required=False, allow_null=True, allow_blank=True,
        max_length=80, trim_whitespace=False,
    )
    security_department = StrictStringField(
        required=False, allow_null=True, allow_blank=True,
        max_length=40, trim_whitespace=False,
    )
    reference_system = StrictStringField(
        required=False, allow_null=True, allow_blank=True,
        max_length=80, trim_whitespace=False,
    )
    reference_key = StrictStringField(
        required=False, allow_null=True, allow_blank=True,
        max_length=80, trim_whitespace=False,
    )
    ats_number = StrictStringField(
        required=False, allow_null=True, allow_blank=True,
        max_length=40, trim_whitespace=False,
    )
    effective_date = SpecificationEditDateField(required=False, allow_null=True)
    ats_expiration_date = SpecificationEditDateField(required=False, allow_null=True)
    audit_reason = StrictStringField(required=False, allow_blank=True)

    def validate_rule_type(self, value):
        if value not in ('S', 'B', 'C', 'E'):
            raise serializers.ValidationError('Expected a rule type code: S, B, C or E.')
        return value

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = set(data) - set(self.fields) - self.IGNORED_DATE_FIELDS
            if unknown_fields:
                if any(
                    isinstance(field, str)
                    and any(unicodedata.category(char) == 'Cs' for char in field)
                    for field in unknown_fields
                ):
                    raise serializers.ValidationError(
                        {'non_field_errors': ['Unknown field.']}
                    )
                raise serializers.ValidationError(
                    {field: 'Unknown field.' for field in unknown_fields}
                )
            data = {
                key: value
                for key, value in data.items()
                if key not in self.IGNORED_DATE_FIELDS
            }
        return super().to_internal_value(data)


class SpecificationEditResponseSerializer(serializers.Serializer):
    specification = SpecificationVersionIdentitySerializer()
    updated_fields = serializers.ListField(child=serializers.CharField())
