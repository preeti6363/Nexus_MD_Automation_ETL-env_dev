from datetime import datetime
import pandas as pd
from rest_framework.views import APIView
from .serializers import BatchCreateSerializer, DataSetRunSerializer
from nexus.connectors.nexus_rest import post_addsdi
from nexus.connectors.nexus_db import get_sampling_plan_from_product_variant
from django.http import JsonResponse
from .models import  DataSetRun, SUCCESS
from MDAutomation_ETL.fpm import update_blob

class BatchCreateView(APIView):
    authentication_classes = [] # TODO: Add authentication, as of writing there's none in whole app?
    permission_classes = [] # TODO: Add permissions, as of writing there's none in whole app?
    serializer_class = BatchCreateSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch_instance = serializer.save()
        batch_payload = serializer.get_payload()
        response_data = post_addsdi(batch_payload)
        batch_id = response_data['output']['newkeyid1']
        samples_created = []
        if serializer.data['samples']:
            sampling_plan, sampling_plan_version = get_sampling_plan_from_product_variant(serializer.validated_data['product_variant'])
            samples_payload = serializer.get_samples_payload(batch_id=batch_id, sampling_plan=sampling_plan, sampling_plan_version=sampling_plan_version)
            for payload in samples_payload:
                response = post_addsdi(payload)
                samples_created.extend(response['output']['newkeyid1'].split(';'))
        if response_data is None: 
            return JsonResponse({"error": "Failed to create batch"}, status=500)
        
        blob = update_blob(
            f"{batch_instance.id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            pd.DataFrame(
                [{'batch_id': batch_id, 'sample_id': sample_id} for sample_id in samples_created] if samples_created else 
                [{'batch_id': batch_id, 'sample_id': None}]
            ),
            container="batches"
        )

        DataSetRun.objects.create(
            batch=batch_instance,
            objects_created=f"{batch_id},{','.join(samples_created)}",
            status=SUCCESS,
            details="",
            file_url=blob.url
        )
        return JsonResponse({
            "batch_id": batch_id,
            "samples": samples_created
            }, status=201)

class DatasetsView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, *args, **kwargs):
        datasets = DataSetRun.objects.all()
        serializer = DataSetRunSerializer(datasets, many=True)
        return JsonResponse(serializer.data, safe=False, status=200)
    