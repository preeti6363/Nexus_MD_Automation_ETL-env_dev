from django.shortcuts import render
from rest_framework.views import APIView
from .serializers import BatchCreateSerializer, SamplesSerializer, ProductVariantSerializer
from nexus.connectors.nexus_rest import post_addsdi
from nexus.connectors.nexus_db import get_sampling_plan_from_product_variant, get_process_stages_from_sampling_plan, get_source_labels_from_sampling_plan
from django.http import JsonResponse

class BatchCreateView(APIView):
    authentication_classes = [] # TODO: Add authentication, as of writing there's none in whole app?
    permission_classes = [] # TODO: Add permissions, as of writing there's none in whole app?
    serializer_class = BatchCreateSerializer

    def post(self, request, *args, **kwargs):
        samples_data = request.data.pop('samples', None)
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch_payload = serializer.get_payload()
        response_data = post_addsdi(batch_payload)
        batch_id = response_data['output']['newkeyid1']
        if samples_data:
            samples_serializer = SamplesSerializer(data={**samples_data, 'batch_id': batch_id})
            samples_serializer.is_valid(raise_exception=True)
            samples_payload = samples_serializer.get_payload()
            response = post_addsdi(samples_payload)
        if response_data is None: 
            return JsonResponse({"error": "Failed to create batch"}, status=500)
        return JsonResponse({
                "message": f"Created batch with ID {batch_id}"
            }, status=201)

class ProductVariantView(APIView):
    authentication_classes = [] # TODO: Add authentication, as of writing there's none in whole app?
    permission_classes = [] # TODO: Add permissions, as of writing there's none in whole app?
    serializer_class = ProductVariantSerializer

    def retrieve(self, request, product_variant_id: str, *args, **kwargs):
        serializer = self.serializer_class(data={"product_variant": product_variant_id})
        serializer.is_valid(raise_exception=True)
        product_variant = serializer.validated_data['product_variant']

        sampling_plan_id, sampling_plan_version_id = get_sampling_plan_from_product_variant(product_variant)
        
        if not sampling_plan_id:
            return JsonResponse({
                "error": f"No sampling plan found for product variant {product_variant}"
            }, status=404)
        
        process_stages = get_process_stages_from_sampling_plan(sampling_plan_id, sampling_plan_version_id)

        source_labels = get_source_labels_from_sampling_plan(sampling_plan_id, sampling_plan_version_id)


        return JsonResponse({
                "process_stages": process_stages,
                "source_labels": source_labels
            }, status=200)