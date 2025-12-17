from django.shortcuts import render
from rest_framework.views import APIView
from .serializers import BatchCreateSerializer, SamplesSerializer
from nexus.connectors.batch import post_addsdi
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