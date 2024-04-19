import math
from rest_framework import serializers
from .models import CopyMaterialItem


class CopyMaterialItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CopyMaterialItem
        fields = '__all__'


class CopyMaterialTriggerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CopyMaterialItem
        fields = ('filename',)


class FileUploadSerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=20)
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