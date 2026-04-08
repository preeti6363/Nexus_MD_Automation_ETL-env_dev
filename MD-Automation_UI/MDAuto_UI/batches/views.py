import csv
from django.http import JsonResponse, HttpResponse
from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser

from .file_parsers import parse_batch_upload_file
from .serializers import BatchCreateSerializer, BatchUploadSerializer, DataSetRunSerializer
from .models import DataSetRun, PROGRESS, ERROR, SUCCESS
from .batch_services import (
    execute_batch_creation,
)


class BatchCreateView(APIView):
    authentication_classes = []
    permission_classes = []
    serializer_class = BatchCreateSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        data_set_run = DataSetRun.objects.create(title=request.data.get('title', ''), status=PROGRESS, details="Started")
        try:
            result = execute_batch_creation(serializer, data_set_run)
        except Exception as e:
            data_set_run.details = str(e)
            data_set_run.status=ERROR
            data_set_run.save()
            raise e
        data_set_run.status=SUCCESS
        data_set_run.save()
        return JsonResponse(result, status=201)


class BatchFileUploadView(APIView):
    authentication_classes = []
    permission_classes = []
    parser_classes = [MultiPartParser, FormParser]
    serializer_class = BatchUploadSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        upload_file = serializer.validated_data['file']
        title = serializer.validated_data.get('title') or upload_file.name
        data_set_run = DataSetRun.objects.create(title=title, status=PROGRESS, details='Started')

        try:
            batch_payloads = parse_batch_upload_file(upload_file, serializer.validated_data['site'])
            created_batches = []
            for batch_payload in batch_payloads:
                batch_serializer = BatchCreateSerializer(data=batch_payload)
                batch_serializer.is_valid(raise_exception=True)
                created_batches.append(execute_batch_creation(batch_serializer, data_set_run))
        except Exception as e:
            data_set_run.details = str(e)
            data_set_run.status = ERROR
            data_set_run.save()
            raise e

        data_set_run.status = SUCCESS
        data_set_run.details = f'Created {len(created_batches)} batches'
        data_set_run.save()

        return JsonResponse(
            {
                'dataset_run_id': data_set_run.id,
                'batches': created_batches,
            },
            status=201,
        )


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
        writer.writerow(['BatchID', 'SampleID', 'WorksheetId', 'QCBathID', 'QCMethod', 'WorkItem'])

        for row in dataset.audit_entries.all():
            writer.writerow([
                row.batch_id,
                row.sample_id,
                row.worksheet_id,
                row.qc_batch_id,
                row.qc_method,
                row.workitem,
            ])
        return response