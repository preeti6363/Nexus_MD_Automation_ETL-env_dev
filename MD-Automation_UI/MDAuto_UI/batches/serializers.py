from rest_framework import serializers
from nexus.connectors.nexus_db import get_product_variants_from_product 
from .models import Batch, DataSetRun

SAMPLE_TYPE_MAPPING = {
    'Finished Product': 'Finished',
    'Pack Material': 'Raw Material',
}

INITIAL = 'Initial'
RECEIVED = 'Received'
SAMPLES_STATUS = [
    (INITIAL, 'Initial'),
    (RECEIVED, 'Received'),
]

BATCH_TEMPLATE_MAPPING = {
    'Finished Product': 'Finished',
    'Intermediate': 'Intermediate',
    'Raw Material': 'Raw Material',
    'Pack Material': 'Raw Material',
}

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
    
class BatchCreateSerializer(serializers.ModelSerializer):
    samples = SamplesSerializer(many=True, required=False)

    class Meta:
        model = Batch
        fields = [
            'template',
            'product',
            'product_type',
            'product_variant',
            'samples',
            'inspection_type',
            'receive_samples',
            'group_qc_methods',
            'create_qc_batches',
        ]
    @property
    def unique_sample_process_stages(self):
        return {sample['process_stage'] for sample in self.validated_data.get('samples', [])}
    
    def validate(self, attrs):
        template = attrs.get('template') or attrs['product_type']
        attrs['template'] = BATCH_TEMPLATE_MAPPING.get(template, template)
        return attrs

    def create(self, security_department: str):
        validated_data = self.validated_data.copy()
        validated_data.pop('samples', None)
        validated_data['security_department_site'] = security_department
        batch = Batch.objects.create(**validated_data)
        return batch
    
    def validate_product_variant(self, value):
        product = self.initial_data.get('product')
        product_variants = get_product_variants_from_product(product)
        if value not in product_variants:
            raise serializers.ValidationError("Product variant does not belong to the product.")
        return value

    def get_payload(self, security_department: str, description: str = '', createdby: str = ''):
        return {
            "sdcid": "Batch",
            "batchdesc": description,
            "copies": 1,
            "securitydepartment": security_department,
            "u_referencesystem": "SAP",
            "productsiteaddressid": "Non_Prod",
            "prodvariantid": self.validated_data['product_variant'],
            "productid": self.validated_data['product'],
            "u_batchform": self.validated_data['product_type'],
            "templateid": self.validated_data['template'],
            "u_insptype": self.validated_data.get('inspection_type', ''),
            "createdby": createdby,
        }

    def get_samples_payload(self, batch_id: str, sampling_plan: str, sampling_plan_version: int, description: str = '', batch_stages: dict | None = {}, createdby: str = ''):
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
            "sampletypeid": SAMPLE_TYPE_MAPPING.get(validated_data['type'], validated_data['type']),
            "sourcesplevelid": validated_data.get('level', ''),
            "sourcespid": sampling_plan,
            "sourcespversionid": sampling_plan_version,
            "productid": self.validated_data.get('product'),
            "batchstageid": next((stage_id for stage_id, label in batch_stages.items() if label == validated_data.get('process_stage', '')), None),
            "createdby": createdby,
        } for validated_data in self.validated_data.get('samples', [])]


class BatchUploadSerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=100)
    file = serializers.FileField()
    title = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate_file(self, value):
        name = value.name.lower()
        if not (name.endswith('.csv') or name.endswith('.xlsx')):
            raise serializers.ValidationError('Only .csv and .xlsx files are supported.')
        return value

class DataSetRunSerializer(serializers.ModelSerializer):
    objects_created = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = DataSetRun
        fields = ['id', 'title', 'created_at', 'created_by', 'status', 'objects_created', 'details']

    def get_objects_created(self, obj):
        grouped = {}
        for row in obj.audit_entries.all():
            batch_id = row.batch_id
            sample_id = row.sample_id
            if not batch_id:
                continue
            grouped.setdefault(batch_id, set())
            if sample_id:
                grouped[batch_id].add(sample_id)

        if grouped:
            return [
                {
                    'batch_id': batch_id,
                    'samples': sorted(sample_ids),
                }
                for batch_id, sample_ids in grouped.items()
            ]

        return [
            {
                'batch_id': batch.batch_id,
                'samples': batch.samples.split(',') if batch.samples else []
            }
            for batch in obj.batches.all()
        ]
    