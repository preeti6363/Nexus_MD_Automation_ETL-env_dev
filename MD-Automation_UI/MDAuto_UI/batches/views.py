import csv
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from django.http import JsonResponse, HttpResponse
from django.db import close_old_connections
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
from nexus.connectors.nexus_db import get_user_departments


def _execute_batch_upload_in_background(data_set_run_id: int, batch_payloads: list[dict]) -> None:
    """Run Nexus batch creation outside request/response to keep uploads responsive."""
    close_old_connections()

    data_set_run = None
    try:
        data_set_run = DataSetRun.objects.get(id=data_set_run_id)

        def _run_one(payload: dict) -> None:
            close_old_connections()
            batch_serializer = BatchCreateSerializer(data=payload)
            batch_serializer.is_valid(raise_exception=True)
            execute_batch_creation(batch_serializer, data_set_run)

        created_count = 0
        errors = []
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(_run_one, payload): payload for payload in batch_payloads}
            for future in as_completed(futures):
                try:
                    future.result()
                    created_count += 1
                except Exception as e:
                    errors.append(str(e))

        if errors:
            data_set_run.status = ERROR
            data_set_run.details = f'Created {created_count} batches; {len(errors)} failed. First error: {errors[0]}'
        else:
            data_set_run.status = SUCCESS
            data_set_run.details = f'Created {created_count} batches'
        data_set_run.save(update_fields=['status', 'details'])
    except Exception as e:
        if data_set_run is not None:
            data_set_run.status = ERROR
            data_set_run.details = str(e)
            data_set_run.save(update_fields=['status', 'details'])
    finally:
        close_old_connections()


class BatchCreateView(APIView):
    authentication_classes = []
    permission_classes = []
    serializer_class = BatchCreateSerializer

    def post(self, request, *args, **kwargs):
        user_id = request.data.get('user_id', '')
        if not user_id:
            return JsonResponse({'error': 'user_id is required'}, status=400)

        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        department = serializer.validated_data['security_department_site']
        user_departments = get_user_departments(user_id)
        if not user_departments or department not in user_departments:
            return JsonResponse(
                {'error': f"User does not have access to department '{department}'"},
                status=403
            )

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

        user_id = serializer.validated_data['user_id']
        site = serializer.validated_data['site']
        user_departments = get_user_departments(user_id)
        if not user_departments or site not in user_departments:
            return JsonResponse(
                {'error': f"User does not have access to site '{site}'"},
                status=403
            )

        upload_file = serializer.validated_data['file']
        batch_payloads = parse_batch_upload_file(upload_file, serializer.validated_data['site'])

        # Validate all parsed batch payloads up-front; heavy execution runs in a thread.
        for batch_payload in batch_payloads:
            batch_serializer = BatchCreateSerializer(data=batch_payload)
            batch_serializer.is_valid(raise_exception=True)

        title = serializer.validated_data.get('title') or upload_file.name
        data_set_run = DataSetRun.objects.create(
            title=title,
            status=PROGRESS,
            details=f'Queued {len(batch_payloads)} batches for processing',
        )

        worker = threading.Thread(
            target=_execute_batch_upload_in_background,
            args=(data_set_run.id, batch_payloads),
            daemon=True,
        )
        worker.start()

        return JsonResponse(
            {
                'dataset_run_id': data_set_run.id,
                'status': data_set_run.status,
                'details': data_set_run.details,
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
        date_from = self.request.query_params.get('date_from')
        if date_from is not None:
            queryset = queryset.filter(created_at__date__gte=date_from)
        return queryset

    @action(detail=True)
    def download(self, request, pk=None):
        dataset = self.get_object()
        response = HttpResponse(
            content_type='text/csv',
            headers={'Content-Disposition': f'attachment; filename="{dataset.created_at}.csv"'},
        )
        writer = csv.writer(response)
        writer.writerow(['BatchID', 'SampleID', 'WorksheetID', 'QCBatchID', 'QCMethod', 'Test Method'])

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