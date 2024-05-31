import math

from rest_framework import serializers
from .models import CopyFpcItem


class CopyFpcItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CopyFpcItem
        fields = '__all__'


class CopyFpcTriggerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CopyFpcItem
        fields = ('filename',)


class FileUploadSerializer(serializers.Serializer):
    department = serializers.CharField(max_length=50)
    change_request = serializers.CharField(max_length=50)
    user_id = serializers.CharField(max_length=20)
    filename = serializers.CharField(max_length=100, required=False)
    upload = serializers.IntegerField(required=False)
    file = serializers.FileField()

    def to_representation(self, instance):
        """
        Object instance -> Dict of primitive datatypes.
        """
        result = super().to_representation(instance)

        # Iterate over the result and replace 'nan' values
        for key, value in result.items():
            if isinstance(value, float) and math.isnan(value):
                result[key] = None  # or any other value that makes sense in your context

        return result

