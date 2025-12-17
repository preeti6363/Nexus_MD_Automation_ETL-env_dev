from rest_framework import serializers

FINISHED = 'Finished'
INTERMEDIATE = 'Intermediate'
RAW_MATERIAL = 'Raw Material'
PRODUCT_TYPE_CHOICES = [
    (FINISHED, 'Finished'),
    (INTERMEDIATE, 'Intermediate'),
    (RAW_MATERIAL, 'Raw Material'),
]

INITIAL = 'Initial'
RECEIVED = 'Received'
SAMPLES_STATUS = [
    (INITIAL, 'Initial'),
    (RECEIVED, 'Received'),
]

class SamplesSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(default=1)
    source_label = serializers.CharField(max_length=100)
    status = serializers.ChoiceField(choices=SAMPLES_STATUS, default=INITIAL)
    batch_id = serializers.CharField(max_length=50, required=False)

    def get_payload(self):
        return {
            "sdcid": "Sample", 
            "batchid": self.validated_data['batch_id'],
            "copies": self.validated_data['quantity'],
            "auditreason": "Created by MDAutomation",
            "sourcelabel": self.validated_data['source_label'],
            "samplestatus": self.validated_data['status'],
        }
    
class BatchCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    product = serializers.CharField(max_length=100)
    product_type = serializers.ChoiceField(choices=PRODUCT_TYPE_CHOICES) # Is it needed?
    product_variant = serializers.CharField(max_length=50)
    security_department_site = serializers.CharField(max_length=8)

    def get_payload(self):
        return {
            "sdcid": "Batch",
            "copies": 1,
            "securitydepartmentsite": self.validated_data['security_department_site'],
            "productsiteaddressid": self.validated_data['security_department_site'],
            "prodvariantid": self.validated_data['product_variant'],
            "productid": self.validated_data['product'],
            "u_batchform": self.validated_data['product_type'],
            "batchdesc": self.validated_data['title'],
        }