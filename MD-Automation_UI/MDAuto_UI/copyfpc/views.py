import datetime
import threading

from rest_framework import generics
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser

from .serializers import CopyFpcItemSerializer, FileUploadSerializer, CopyFpcTriggerSerializer
from .validators import InputValidatorCopyFPC
from .models import CopyFpcItem

from mda_workflows.services.config import MdmaConfig
from mda_workflows.services.labvantage import Services
from mda_workflows.business_logic_usecase01 import UseCase01NewFppReplacesOldFpp
from nexus.connectors.nexus_db import get_user_departments
from nexus.permissions import format_site_access_denial


class CopyfpcItemListView(APIView):
    serializer_class = CopyFpcItemSerializer
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        queryset = CopyFpcItem.objects.all()
        obj_id = request.query_params.get('id')
        filename = request.query_params.get('filename')
        created_by = request.query_params.get('created_by')
        if obj_id is not None:
            queryset = queryset.filter(id=obj_id)
        if filename is not None:
            queryset = queryset.filter(filename=filename)
        if created_by is not None:
            queryset = queryset.filter(created_by__icontains=created_by)
        serializer = self.serializer_class(queryset, many=True)
        return Response(serializer.data, status=200)

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        department = serializer.validated_data.get('department', '')
        created_by = serializer.validated_data.get('created_by', '')
        user_departments = get_user_departments(created_by or '')
        if not user_departments or department not in user_departments:
            return Response(
                {"department": format_site_access_denial([department])},
                status=403
            )
        serializer.save()
        return Response(serializer.data, status=201)
    

class CopyfpcItemView(generics.RetrieveUpdateDestroyAPIView):
    queryset = CopyFpcItem.objects.all()
    serializer_class = CopyFpcItemSerializer
    lookup_field = 'pk'
    permission_classes = [permissions.AllowAny]


class FileUploadView(generics.CreateAPIView):
    serializer_class = FileUploadSerializer
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs):
        # Use serializer for initial file handling
        file_serializer = self.get_serializer(data=request.data)
        file_serializer.is_valid(raise_exception=True)

        # Access the file from the serializer
        file = file_serializer.validated_data['file']
        department = request.data.get('department')
        change_request = request.data.get('change_request')
        filename = request.data.get('filename')
        user_id = request.data.get('user_id')
        upload = int(request.data.get('upload', 0))

        # validate filename
        if not filename:
            filename = f"copyfpc_{user_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if CopyFpcItem.objects.filter(filename=filename).exists():
            return Response({"error": f"File {filename} already exists. Choose different name or leave blank"}, status=400)

        # Verify user has access to the requested department in Nexus
        user_departments = get_user_departments(user_id)
        if not user_departments or department not in user_departments:
            return Response(
                {"error": format_site_access_denial([department])},
                status=403
            )

        # Instantiate and use the custom validator
        try:
            validator = InputValidatorCopyFPC(file)
            print('Validator created.')
            errors = validator.validate()
            print(errors)
        except Exception as e:
            return Response({"error": str(e),
                             "hint": f"Validator error. Make sure you used the official template."},
                            status=400)
        dict_data = validator.parse_df_to_dict()

        try:
            if not errors and upload:
                # save the file to the database in bulk
                new_objects = []
                for _, row in validator.df.iterrows():
                    obj = CopyFpcItem(
                        department=department,
                        change_request=change_request,
                        title=row['title'],
                        new_fpp_gcas=row['new_fpp_gcas'],
                        new_fpp_revision=row['new_fpp_revision'],
                        new_fpp_final_status=row['new_fpp_final_status'],
                        is_new_fpp_in_controlled_release=(
                            False if row['is_new_fpp_in_controlled_release'] == 'No' else bool(
                                row['is_new_fpp_in_controlled_release'])),
                        old_fpp_gcas=row['old_fpp_gcas'],
                        old_fpp_revision=row['old_fpp_revision'],
                        old_fpp_nexus_product_version=row['old_fpp_nexus_version'],
                        is_old_fpp_in_controlled_release=(
                            False if row['is_old_fpp_in_controlled_release'] == 'No' else bool(
                                row['is_old_fpp_in_controlled_release'])),
                        category=row['category'],
                        created_by=user_id,
                        ou=row['ou'],
                        filename=filename
                    )
                    new_objects.append(obj)
                CopyFpcItem.objects.bulk_create(new_objects)

            # prepare response
            response_data = {
                'errors': errors,
                'filename': filename,
                'data': dict_data
            }
            return Response(response_data, status=200)

        except Exception as e:
            response_data = {'error': str(e)}
            return Response(response_data, status=500)


def process_items(queryset, labvantage):
    print("QS LEN: " + str(len(queryset)))
    for item in queryset:
        print('\n')
        print(item.id)
        item.status = 'Running'
        item.save()

        # Verify user still has access to the department before running
        user_departments = get_user_departments(item.created_by or '')
        if not user_departments or item.department not in user_departments:
            item.status = 'Failed'
            item.details = format_site_access_denial([item.department])
            item.save()
            continue

        workflow = UseCase01NewFppReplacesOldFpp(
            new_fpp_gcas=item.new_fpp_gcas,
            new_fpp_revision=item.new_fpp_revision,
            is_new_fpp_in_controlled_release=item.is_new_fpp_in_controlled_release,
            new_fpp_final_status=item.new_fpp_final_status,
            old_fpp_gcas=item.old_fpp_gcas,
            old_fpp_revision=item.old_fpp_revision,
            old_fpp_nexus_product_version=item.old_fpp_nexus_product_version,
            is_old_fpp_in_controlled_release=item.is_old_fpp_in_controlled_release,
            change_request_id=item.change_request,
            categoryid=item.category,
            change_request_department=item.department,
            labvantage=labvantage
            created_by=item.created_by
        )
        try:
            run = workflow.run_business_logic()
            item.status = 'Success' if run.success else 'Failed'
            item.details = run.message
        except Exception as e:
            item.status = 'Failed'
            item.details = str(e)
        finally:
            item.save()


class TriggerCopyfpc(APIView):
    serializer_class = CopyFpcTriggerSerializer
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        queryset = CopyFpcItem.objects.none()
        obj_id = request.query_params.get('id')
        filename = request.query_params.get('filename')

        if obj_id is not None:
            queryset = CopyFpcItem.objects.filter(id=obj_id)
        elif filename is not None:
            queryset = CopyFpcItem.objects.filter(filename=filename)
        else:
            return Response({"detail": "No valid identifier provided."}, status=400)

        if not queryset.exists():
            return Response({"detail": "No results for given parameters"}, status=404)

        serializer = CopyFpcItemSerializer(queryset, many=True)
        return Response(serializer.data, status=200)

    def post(self, request, *args, **kwargs):
        queryset = CopyFpcItem.objects.none()
        obj_id = request.query_params.get('id')
        filename = request.query_params.get('filename')

        if obj_id is not None:
            queryset = CopyFpcItem.objects.filter(id=obj_id)
        elif filename is not None:
            queryset = CopyFpcItem.objects.filter(filename=filename)
        else:
            return Response({"detail": "No valid identifier provided."}, status=400)

        if not queryset.exists():
            return Response({"detail": "No results for given parameters"}, status=404)

        # Set all items as 'Queued'
        for item in queryset:
            item.status = 'Queued'
            item.details = ''
            item.save()

        # build labvantage class before triggering
        LV = Services(MdmaConfig.get_instance())
        if LV.rest_policy_connectivity_rest_test().ok:
            thread = threading.Thread(target=process_items, args=(queryset, LV))
            thread.start()
        else:
            return Response({'message': "Could not connect to Labvantage Serivce."}, status=500)

        target = filename or obj_id
        return Response({'message': f"{target} triggered. All items set as Queued"}, status=200)

