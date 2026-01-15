from rest_framework import serializers
from nexus.connectors.nexus_db import get_product_variants_from_product 
from .models import Batch, DataSetRun

INITIAL = 'Initial'
RECEIVED = 'Received'
SAMPLES_STATUS = [
    (INITIAL, 'Initial'),
    (RECEIVED, 'Received'),
]

class SamplesListSerializer(serializers.ListSerializer):
    pass

class SamplesSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(default=1)
    source_label = serializers.CharField(max_length=100)    # Retain, Analytical, Vendora data etc
    template = serializers.CharField(max_length=50)
    status = serializers.ChoiceField(choices=SAMPLES_STATUS, default=INITIAL)
    batch_id = serializers.CharField(max_length=50, required=False)
    type = serializers.CharField(max_length=255) # Finished, Intermediate, Raw Material etc
    sampling_plan_id = serializers.CharField(max_length=255, required=False)
    sampling_plan_version = serializers.CharField(required=False)
    level = serializers.CharField(max_length=50, required=False)

    class Meta:
        list_serializer_class = SamplesListSerializer
    
class BatchReadSerializer(serializers.ModelSerializer):

    class Meta:
        model = Batch
        fields = [
            'title',
            'product',
            'product_type',
            'product_variant',
            'security_department_site',
            'inspection_type',
        ]

class BatchCreateSerializer(serializers.ModelSerializer):
    samples = SamplesSerializer(many=True, required=False)

    class Meta:
        model = Batch
        fields = [
            'title',
            'product',
            'product_type',
            'product_variant',
            'security_department_site',
            'samples',
            'inspection_type',
        ]

    def validate_product_variant(self, value):
        product = self.initial_data.get('product')
        product_variants = get_product_variants_from_product(product)
        if value not in product_variants:
            raise serializers.ValidationError("Product variant does not belong to the product.")
        return value

    def get_payload(self):
        return {
            "sdcid": "Batch",
            "copies": 1,
            "securitydepartment": self.validated_data['security_department_site'],
            "u_referencesystem": "SAP",
            "productsiteaddressid": self.validated_data['security_department_site'],
            "prodvariantid": self.validated_data['product_variant'],
            "productid": self.validated_data['product'],
            "u_batchform": self.validated_data['product_type'],
            "templateid": self.validated_data['product_type'],
            "batchdesc": self.validated_data['title'],
            "u_insptype": self.validated_data['inspection_type'],
        }

    def get_samples_payload(self, batch_id: str, sampling_plan: str, sampling_plan_version: int):
        return [{
            "sdcid": "Sample", 
            "batchid": batch_id,
            "copies": validated_data['quantity'],
            "auditreason": "Created by MDAutomation",
            "sourcespsourcelabel": validated_data['source_label'],
            "templateid": validated_data['template'],
            "samplestatus": validated_data['status'],
            "sampletype": validated_data['type'],
            "sourcesplevelid": validated_data.get('level', ''),
            "sourcespid": sampling_plan,
            "sourcespversionid": sampling_plan_version,
        } for validated_data in self.validated_data.get('samples', [])]
    

class DataSetRunSerializer(serializers.ModelSerializer):

    class Meta:
        model = DataSetRun
        fields = ['id', 'created_at', 'batch', 'status', 'objects_created', 'file_url', 'details']