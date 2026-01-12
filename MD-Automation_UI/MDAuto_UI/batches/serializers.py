from rest_framework import serializers

INITIAL = 'Initial'
RECEIVED = 'Received'
SAMPLES_STATUS = [
    (INITIAL, 'Initial'),
    (RECEIVED, 'Received'),
]

class SamplesListSerializer(serializers.ListSerializer):
    
    def get_payload(self):
        return [{
            "sdcid": "Sample", 
            "batchid": validated_data['batch_id'],
            "copies": validated_data['quantity'],
            "auditreason": "Created by MDAutomation",
            "sourcespsourcelabel": validated_data['source_label'],
            "templateid": validated_data['template'],
            "samplestatus": validated_data['status'],
            "sampletype": validated_data['type'],
            "sourcespid": validated_data['sampling_plan_id'],
            "sourcespversionid": validated_data['sampling_plan_version'],
        } for validated_data in self.validated_data]

class SamplesSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(default=1)
    source_label = serializers.CharField(max_length=100)    # Retain, Analytical, Vendora data etc
    template = serializers.CharField(max_length=50)
    status = serializers.ChoiceField(choices=SAMPLES_STATUS, default=INITIAL)
    batch_id = serializers.CharField(max_length=50, required=False)
    type = serializers.CharField(max_length=255) # Finished, Intermediate, Raw Material etc
    sampling_plan_id = serializers.CharField(max_length=255, required=False)
    sampling_plan_version = serializers.CharField(required=False)

    
    class Meta:
        list_serializer_class = SamplesListSerializer
    
class BatchCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    product = serializers.CharField(max_length=100)
    product_type = serializers.CharField(max_length=255)
    product_variant = serializers.CharField(max_length=50)
    security_department_site = serializers.CharField(max_length=8)
    samples = SamplesSerializer(many=True, required=False)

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
            "sourcespid": sampling_plan,
            "sourcespversionid": sampling_plan_version,
        } for validated_data in self.validated_data['samples']]