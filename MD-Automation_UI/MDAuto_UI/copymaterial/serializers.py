import math
from rest_framework import serializers
from .models import CopyMaterialItem


class CopyMaterialItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CopyMaterialItem
        fields = '__all__'

    def validate_product_id(self, value):
        if len(value) != 8:
            raise serializers.ValidationError("product_id must be exactly 8 characters long.")
        return value


class CopyMaterialTriggerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CopyMaterialItem
        fields = ('filename',)


class FileUploadSerializer(serializers.Serializer):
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