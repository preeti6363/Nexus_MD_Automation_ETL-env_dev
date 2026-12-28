import datetime
import threading
import logging

from django.conf import settings
from rest_framework import generics
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import CopyMaterialItemSerializer, FileUploadSerializer, CopyMaterialTriggerSerializer
from .validators import InputValidatorCopyMaterial
from .models import CopyMaterialItem

from mda_workflows.services.config import MdmaConfig
from mda_workflows.services.labvantage import Services
from mda_workflows.business_logic_usecase02 import UseCase02LocalizeMaterial
from mda_workflows.services.enovia import Enovia

from MDAutomation_ETL.Config_FPM import Config_FPM
from MDAutomation_ETL.fpm import FPM
from nexus.connectors.nexus_db import get_user_departments
from nexus.permissions import format_site_access_denial

logger = logging.getLogger(__name__)


def parse_auto_print_label(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in ('yes', 'y', 'true', '1')


class CopyMaterialItemListView(APIView):
    serializer_class = CopyMaterialItemSerializer
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        queryset = CopyMaterialItem.objects.all()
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
        created_by = serializer.validated_data.get('created_by', '')
        user_departments = get_user_departments(created_by or '')
        source_site = serializer.validated_data.get('source_site', '')
        target_site = serializer.validated_data.get('target_site', '')
        permission_errors = {}
        if not user_departments or source_site not in user_departments:
            permission_errors['source_site'] = format_site_access_denial([source_site])
        if not user_departments or target_site not in user_departments:
            permission_errors['target_site'] = format_site_access_denial([target_site])
        if permission_errors:
            return Response(permission_errors, status=403)
        serializer.save()
        return Response(serializer.data, status=201)


class CopyMaterialItemView(generics.RetrieveUpdateDestroyAPIView):
    queryset = CopyMaterialItem.objects.all()
    serializer_class = CopyMaterialItemSerializer
    lookup_field = 'pk'


class FileUploadView(generics.CreateAPIView):
    serializer_class = FileUploadSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        # Use serializer for initial file handling
        file_serializer = self.get_serializer(data=request.data)
        file_serializer.is_valid(raise_exception=True)

        # Access the file from the serializer
        file = file_serializer.validated_data['file']
        change_request = request.data.get('change_request')
        filename = request.data.get('filename')
        user_id = request.data.get('user_id')
        upload = int(request.data.get('upload', 0))

        # validate filename
        if not filename:
            filename = f"copymaterial_{user_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if CopyMaterialItem.objects.filter(filename=filename).exists():
            return Response({"error": f"File {filename} already exists. Choose different name or leave blank"}, status=400)

        # Instantiate and use the custom validator
        try:
            validator = InputValidatorCopyMaterial(file)
            print('Validator created.')
            errors = validator.validate()
            print(errors)
        except Exception as e:
            return Response({"error": str(e),
                             "hint": f"Validator error. Make sure you used the official template."},
                            status=400)
        dict_data = validator.parse_df_to_dict() 


        # Verify user has access to all source and target sites referenced in the file
        user_departments = get_user_departments(user_id)
        if 'source_site' in validator.df.columns and 'target_site' in validator.df.columns:
            required_sites = set(
                validator.df['source_site'].dropna().tolist() +
                validator.df['target_site'].dropna().tolist()
            )
            denied = [s for s in required_sites if s not in user_departments]
            if not user_departments or denied:
                denied_sites = denied or required_sites
                return Response(
                    {"error": format_site_access_denial(denied_sites)},
                    status=403
                )


        try:
            if not errors and upload:
                # save the file to the database in bulk
                new_objects = []
                for _, row in validator.df.iterrows():
                    obj = CopyMaterialItem(
                        change_request=change_request,
                        product_id=row['product_id'],
                        title=row['title'],
                        enovia_product_revision=row['enovia_product_revision'],
                        source_site=row['source_site'],
                        source_site_nexus_version=row['source_site_nexus_version'],
                        target_site=row['target_site'],
                        category=row['category'],
                        type_of_work=row.get('type_of_work') or '',
                        is_auto_batch_release=(
                            False if row['is_auto_batch_release'] == 'No' else bool(row['is_auto_batch_release'])),
                        auto_print_label=parse_auto_print_label(row.get('auto_print_label')),
                        spec_version_status=row['spec_version_status'],
                        sampling_plan_version_status=row['sampling_plan_version_status'],
                        ou=row['ou'],
                        created_by=user_id,
                        filename=filename
                    )
                    new_objects.append(obj)
                CopyMaterialItem.objects.bulk_create(new_objects)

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


def process_items(queryset, labvantage, enovia):
    # Trigger this from source file maybe??
    print("QS LEN: " + str(len(queryset)))
    for item in queryset:
        print('\n')
        print(item.id)
        item.status = 'Running'
        item.save()

        # Verify user still has access to source and target sites before running
        user_departments = get_user_departments(item.created_by or '')
        denied = [s for s in [item.source_site, item.target_site] if s not in user_departments]
        if not user_departments or denied:
            item.status = 'Failed'
            item.details = format_site_access_denial(denied or [item.source_site, item.target_site])
            item.save()
            continue

        try:
            workflow = UseCase02LocalizeMaterial(
                productid=item.product_id,
                enoviaproductrevision=item.enovia_product_revision,
                sourcesite=item.source_site,
                source_site_nexus_version=item.source_site_nexus_version,
                targetsite=item.target_site,
                changerequestid=item.change_request,
                catagoryid=item.category,
                productvariant_typeofwork=item.type_of_work or '',
                productvariant_autobatchapproval=item.is_auto_batch_release,
                productvariant_auto_print_label=item.auto_print_label,
                productvariant_distributionregion='',
                final_version_status_spec=item.spec_version_status,
                final_version_status_sampling_plan=item.sampling_plan_version_status,
                labvantage=labvantage,  # Problem here
                enovia=enovia  # Problem here
            )
            run = workflow.run_businesslogic()
            print(run)
            item.status = 'Success' if run.success else 'Failed'
            item.details = run.message
        except Exception as e:
            print(str(e))
            item.status = 'Failed'
            item.details = str(e)
        finally:
            item.save()


class TriggerCopymaterial(APIView):
    serializer_class = CopyMaterialTriggerSerializer
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        queryset = CopyMaterialItem.objects.none()
        obj_id = request.query_params.get('id')
        filename = request.query_params.get('filename')

        if obj_id is not None:
            queryset = CopyMaterialItem.objects.filter(id=obj_id)
        elif filename is not None:
            queryset = CopyMaterialItem.objects.filter(filename=filename)
        else:
            return Response({"detail": "No valid identifier provided."}, status=400)

        if not queryset.exists():
            return Response({"detail": "No results for given parameters"}, status=404)

        serializer = CopyMaterialItemSerializer(queryset, many=True)
        return Response(serializer.data, status=200)

    def post(self, request, *args, **kwargs):
        try:
            queryset = CopyMaterialItem.objects.none()
            obj_id = request.query_params.get('id')
            filename = request.query_params.get('filename')

            if obj_id is not None:
                queryset = CopyMaterialItem.objects.filter(id=obj_id)
            elif filename is not None:
                queryset = CopyMaterialItem.objects.filter(filename=filename)
            else:
                return Response({"detail": "No valid identifier provided."}, status=400)

            if not queryset.exists():
                return Response({"detail": "No results for given parameters"}, status=404)

            # Set all items as 'Queued'
            for item in queryset:
                item.status = 'Queued'
                item.details = ''
                item.save()

            # build fpm for querying
            mdma_config = MdmaConfig.get_instance()
            cf = Config_FPM()
            my_fpm = FPM(cf.env(), cf.un(), cf.pw())
            try:
                fpm_token = my_fpm.login(cf.un(), cf.pw())
            finally:
                my_fpm.close()
            print("fpm_token")
            print(fpm_token)

            # build labvantage class before triggering
            LV = Services(mdma_config)
            E = Enovia(mdma_config, fpm_token)
            if LV.rest_policy_connectivity_rest_test().ok:
                thread = threading.Thread(target=process_items, args=(queryset, LV, E))
                thread.start()
            else:
                return Response({'message': "Could not connect to Labvantage Serivce."}, status=500)

            target = filename or obj_id
            return Response({'message': f"{target} triggered. All items set as Queued"}, status=200)
        except Exception as e:
            logger.exception("Error while triggering copy material workflow: %s", e)
            return Response({'message': 'An internal error has occurred.'}, status=500)




