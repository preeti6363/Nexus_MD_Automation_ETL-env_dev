import csv
from django.http import JsonResponse, HttpResponse
from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.decorators import action

from nexus.connectors.nexus_db import (
    get_sampling_plan_from_product_variant,
    get_product_description,
)

from .serializers import BatchCreateSerializer, DataSetRunSerializer
from .models import DataSetRun, PROGRESS, ERROR, SUCCESS
from .batch_services import (
    create_batch_in_nexus,
    create_qc_batches,
    process_existing_samples,
    extend_samples_for_variant_state,
    get_missing_batch_stages,
    create_additional_samples,
    create_dataset_audit_record,
)


class BatchCreateView(APIView):
    authentication_classes = []
    permission_classes = []
    serializer_class = BatchCreateSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        group_qc_methods = serializer.validated_data.get('group_qc_methods', False)
        should_create_qc_batches = serializer.validated_data.get('create_qc_batches', False)
        
        # Create DataSetRun first
        data_set_run = DataSetRun.objects.create(title=request.data.get('title', ''), status=PROGRESS, details="Started")
        try:
            batch_instance = serializer.create()
            product_description = get_product_description(serializer.data['product'])
            batch_id = create_batch_in_nexus(serializer, product_description)
            sampling_plan, sampling_plan_version = get_sampling_plan_from_product_variant(
                serializer.validated_data['product_variant']
            )

            # Handle samples
            if batch_instance.inspection_type:
                samples_created = process_existing_samples(
                    batch_id,
                    serializer.validated_data.get('receive_samples', False),
                    product_description
                )
            else:
                extend_samples_for_variant_state(
                    serializer,
                    sampling_plan,
                    sampling_plan_version,
                    serializer.validated_data['product_variant']
                )
                samples_created = []

            batch_stages = get_missing_batch_stages(
                serializer,
                batch_id,
                sampling_plan,
                sampling_plan_version,
            )
            additional_samples = create_additional_samples(
                serializer,
                batch_id,
                product_description,
                batch_stages,
                sampling_plan,
                sampling_plan_version,
            )
            samples_created.extend(additional_samples)
            if should_create_qc_batches:
                create_qc_batches(
                    samples_created,
                    group_qc_methods,
                    sampling_plan,
                    sampling_plan_version,
                    serializer.validated_data['security_department_site'],
                )
            create_dataset_audit_record(data_set_run, batch_instance, batch_id, samples_created)
        except Exception as e:
            data_set_run.details = str(e)
            data_set_run.status=ERROR
            data_set_run.save()
            raise e
        data_set_run.status=SUCCESS
        data_set_run.save()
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
            queryset = queryset.filter(title__icontains=title)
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
        
        for batch in dataset.batches.all():
            batch_id = batch.batch_id
            sample_ids = batch.samples.split(',') if batch.samples else []
            for sample_id in sample_ids:
                writer.writerow([batch_id, sample_id])
        return response