from django.shortcuts import render
from rest_framework.views import APIView
from .serializers import BatchCreateSerializer, SamplesSerializer
from nexus.connectors.nexus_rest import post_addsdi
from nexus.connectors.nexus_db import get_sampling_plan_from_product_variant
from django.http import JsonResponse

class BatchCreateView(APIView):
    authentication_classes = [] # TODO: Add authentication, as of writing there's none in whole app?
    permission_classes = [] # TODO: Add permissions, as of writing there's none in whole app?
    serializer_class = BatchCreateSerializer
    SAMPLES_FIELD = 'samples'

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch_payload = serializer.get_payload()
        response_data = post_addsdi(batch_payload)
        batch_id = response_data['output']['newkeyid1']
        samples_created = []
        if serializer.data[self.SAMPLES_FIELD]:
            sampling_plan, sampling_plan_version = get_sampling_plan_from_product_variant(serializer.validated_data['product_variant'])
            samples_payload = serializer.get_samples_payload(batch_id=batch_id, sampling_plan=sampling_plan, sampling_plan_version=sampling_plan_version)
            for payload in samples_payload:
                response = post_addsdi(payload)
                samples_created.extend(response['output']['newkeyid1'].split(';'))
        if response_data is None: 
            return JsonResponse({"error": "Failed to create batch"}, status=500)
        return JsonResponse({
            "batch_id": batch_id,
            "samples": samples_created
            }, status=201)