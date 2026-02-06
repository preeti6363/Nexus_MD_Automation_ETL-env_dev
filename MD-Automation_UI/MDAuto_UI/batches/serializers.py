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
    receive_samples = serializers.BooleanField(default=False)
    batch_id = serializers.CharField(max_length=50, required=False)
    type = serializers.CharField(max_length=255) # Finished, Intermediate, Raw Material etc
    process_stage = serializers.CharField(max_length=255) # Unplanned etc
    sampling_plan_id = serializers.CharField(max_length=255, required=False)
    sampling_plan_version = serializers.CharField(required=False)
    level = serializers.CharField(max_length=50, required=False)

    @staticmethod
    def get_edit_status_payload(sample_id: str, status: str, description: str = ''):
        return {
        "keyid1": sample_id, 
        "sdcid": "Sample", 
        "samplestatus": status,
        "auditreason": "Updating Sample status",
        "sampledesc": description
    }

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
            'template',
            'title',
            'product',
            'product_type',
            'product_variant',
            'security_department_site',
            'samples',
            'inspection_type',
            'receive_samples'
        ]
    @property
    def unique_sample_process_stages(self):
        return {sample['process_stage'] for sample in self.validated_data['samples']}
    
    def create(self):
        validated_data = self.validated_data.copy()
        validated_data.pop('samples', None)
        batch = Batch.objects.create(**validated_data)
        return batch
    
    def validate_product_variant(self, value):
        product = self.initial_data.get('product')
        product_variants = get_product_variants_from_product(product)
        if value not in product_variants:
            raise serializers.ValidationError("Product variant does not belong to the product.")
        return value

    def get_payload(self, description: str = ''):
        return {
            "sdcid": "Batch",
            "batchdesc": description,
            "copies": 1,
            "securitydepartment": self.validated_data['security_department_site'],
            "u_referencesystem": "SAP",
            "productsiteaddressid": self.validated_data['security_department_site'],
            "prodvariantid": self.validated_data['product_variant'],
            "productid": self.validated_data['product'],
            "u_batchform": self.validated_data['product_type'],
            "templateid": self.validated_data.get('product_type', 'Raw Material'),
            "u_insptype": self.validated_data.get('inspection_type', ''),
        }

    def get_samples_payload(self, batch_id: str, sampling_plan: str, sampling_plan_version: int, description: str = '', batch_stages: dict | None = {}):
        if batch_stages == None:
            batch_stages = {}
        return [{
            "sdcid": "Sample", 
            "batchid": batch_id,
            "copies": validated_data['quantity'],
            "auditreason": "Created by MDAutomation",
            "sourcespsourcelabel": validated_data['source_label'],
            "sampledesc": description,
            "templateid": validated_data['template'],
            "samplestatus": RECEIVED if validated_data['receive_samples'] else INITIAL,
            "sampletypeid": validated_data['type'],
            "sourcesplevelid": validated_data.get('level', ''),
            "sourcespid": sampling_plan,
            "sourcespversionid": sampling_plan_version,
            "productid": self.validated_data.get('product'),
            "batchstageid": next((stage_id for stage_id, label in batch_stages.items() if label == validated_data.get('process_stage', '')), None)
        } for validated_data in self.validated_data.get('samples', [])]
    
    

class DataSetRunSerializer(serializers.ModelSerializer):
    objects_created = serializers.SerializerMethodField(read_only=True)
    batch = serializers.SerializerMethodField(read_only=True)
    title = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = DataSetRun
        fields = ['id', 'title', 'created_at', 'batch', 'status', 'objects_created', 'details']

    def get_batch(self, obj):
        if obj.batch and obj.objects_created:
            return obj.objects_created.split(',')[0]
        return None
    
    def get_objects_created(self, obj):
        return obj.objects_created.split(',')
    
    def get_title(self, obj):
        if obj.batch:
            return obj.batch.title
        return ''