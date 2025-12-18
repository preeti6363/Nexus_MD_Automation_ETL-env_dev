from rest_framework import serializers

INITIAL = 'Initial'
RECEIVED = 'Received'
SAMPLES_STATUS = [
    (INITIAL, 'Initial'),
    (RECEIVED, 'Received'),
]

class SamplesSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(default=1)
    source_label = serializers.CharField(max_length=100)    # Retain, Analytical, Vendora data etc
    sample_template = serializers.CharField(max_length=50)
    status = serializers.ChoiceField(choices=SAMPLES_STATUS, default=INITIAL)
    batch_id = serializers.CharField(max_length=50, required=False)
    sample_type = serializers.CharField(max_length=255) # Finished, Intermediate, Raw Material etc

    def get_payload(self):
        return {
            "sdcid": "Sample", 
            "batchid": self.validated_data['batch_id'],
            "copies": self.validated_data['quantity'],
            "auditreason": "Created by MDAutomation",
            "sourcespsourcelabel": self.validated_data['source_label'],
            "templateid": self.validated_data['sample_template'],
            "samplestatus": self.validated_data['status'],
            "sampletype": self.validated_data['sample_type'],
        }
    
class BatchCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    product = serializers.CharField(max_length=100)
    product_type = serializers.CharField(max_length=255)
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
    
class ProductVariantSerializer(serializers.Serializer):
    product_variant = serializers.CharField(max_length=50)
