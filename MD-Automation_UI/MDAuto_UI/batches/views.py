import csv
from datetime import datetime
from django.http import JsonResponse, HttpResponse
import pandas as pd
from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.decorators import action



from nexus.connectors.nexus_rest import post_addsdi, post_editsdi, get_samples
from nexus.connectors.nexus_db import get_sampling_plan_from_product_variant, get_product_description
from MDAutomation_ETL.fpm import update_blob




from .serializers import BatchCreateSerializer, DataSetRunSerializer, SamplesSerializer, RECEIVED
from .models import  DataSetRun, SUCCESS


class BatchCreateView(APIView):
    authentication_classes = [] # TODO: Add authentication, as of writing there's none in whole app?
    permission_classes = [] # TODO: Add permissions, as of writing there's none in whole app?
    serializer_class = BatchCreateSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch_instance = serializer.create()
        product_description = get_product_description(serializer.data['product'])
        batch_payload = serializer.get_payload(description=product_description)
        response_data = post_addsdi(batch_payload)
        if response_data.get("code") == 500:
            return JsonResponse({"error": response_data.get("message", "Unexpected Error")}, status=500)
        batch_id = response_data['output']['newkeyid1']
        samples_created = []
        default_samples = get_samples(batch_id) or {}
        default_samples = default_samples.get('samples', [])
       
        for sample in default_samples:
            sample_id = sample['s_sampleid']
            samples_created.append(sample_id)

            if not serializer.data.get('receive_samples', False):
                continue

            if sample.get('samplestatus', '').lower() != RECEIVED.lower():
                edit_sample_response = post_editsdi(SamplesSerializer.get_edit_status_payload(sample_id, RECEIVED, product_description))

        if serializer.data['samples']:
            sampling_plan, sampling_plan_version = get_sampling_plan_from_product_variant(serializer.validated_data['product_variant'])
            samples_payload = serializer.get_samples_payload(batch_id=batch_id, sampling_plan=sampling_plan, sampling_plan_version=sampling_plan_version, description=product_description)
            for payload in samples_payload:
                response = post_addsdi(payload)
                if response.get("code") == 500:
                    return JsonResponse({"error": response.get("message", "Unexpected Error")}, status=500)
                samples_created.extend(response['output']['newkeyid1'].split(';'))
        if response_data is None: 
            return JsonResponse({"error": "Failed to create batch"}, status=500)

        # blob = update_blob(
        #     blob_name,
        #     pd.DataFrame(
        #         [{'batch_id': batch_id, 'sample_id': sample_id} for sample_id in samples_created] if samples_created else 
        #         [{'batch_id': batch_id, 'sample_id': None}]
        #     ),
        #     container="batches"
        # )

        DataSetRun.objects.create(
            batch=batch_instance,
            objects_created=f"{batch_id},{','.join(samples_created)}",
            status=SUCCESS,
            details="",
        )
        return JsonResponse({
            "batch_id": batch_id,
            "samples": samples_created
            }, status=201)
 
class DatasetsPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100
    page_query_param = 'page'


class DatasetViewSet(viewsets.ModelViewSet):
    authentication_classes = []
    permission_classes = []
    serializer_class = DataSetRunSerializer
    pagination_class = DatasetsPagination
    
    def get_queryset(self):
        queryset = DataSetRun.objects.all().order_by('-id')
        title = self.request.query_params.get('title')
        if title is not None:
            queryset = queryset.filter(batch__title__icontains=title)
        return queryset
    
    @action(detail=True)
    def download(self, request, pk=None):
        dataset = self.get_object()
        response = HttpResponse(
            content_type='text/csv',
            headers={'Content-Disposition': f'attachment; filename="{dataset.created_at}.csv"'},
        )

        writer = csv.writer(response)
        writer.writerow(['batch_id', 'sample_id'])
        objects_created = dataset.objects_created.split(',')
        batch_id = objects_created.pop(0)
        for obj in objects_created:
            writer.writerow([batch_id, obj])
        
        return response