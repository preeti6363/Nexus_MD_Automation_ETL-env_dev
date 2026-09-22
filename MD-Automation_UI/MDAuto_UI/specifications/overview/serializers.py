"""Serializers owned by the Specifications overview section."""

from datetime import timezone

from rest_framework import serializers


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


class ValueLabelSerializer(serializers.Serializer):
    value = serializers.CharField(allow_null=True)
    label = serializers.CharField(allow_null=True)


class SpecificationEditOptionsResponseSerializer(serializers.Serializer):
    spec_version_status = ValueLabelSerializer(many=True)
    rule_type = ValueLabelSerializer(many=True)
    spec_usage = ValueLabelSerializer(many=True)
    reference_system = ValueLabelSerializer(many=True)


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
