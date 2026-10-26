from rest_framework.response import Response
from rest_framework.views import APIView
from http import HTTPStatus

from mda_workflows.services.config import MdmaConfig
from mda_workflows.services.labvantage import Services
from .connectors.nexus_db import get_process_stages_and_inspection_types, get_product_variants_from_product, get_sampling_plan_from_product_variant, get_source_labels_and_levels

class DepartmentListView(APIView):
    def get(self, request, *args, **kwargs):
        try:
            config = MdmaConfig.get_instance()
            client = Services(mdma_config=config)
            result = client.get_department_list()
            return Response({"result": result}, status=200)
        except Exception as e:
            print(e)
            return Response({"error": str(e)}, status=500)


class RevisionListView(APIView):
    def get(self, request, *args, **kwargs):
        result = [str(item).zfill(3) for item in range(1, 76)]
        return Response({"result": result}, status=200)


class ChangeRequestListView(APIView):
    def get(self, request, *args, **kwargs):
        try:
            config = MdmaConfig.get_instance()
            client = Services(mdma_config=config)
            df_inprogress = client.get_change_request(changerequeststatus='In Progress')
            df_accepted = client.get_change_request(changerequeststatus='Accepted')
            inprogress = df_inprogress['changerequestid']
            accepted = df_accepted['changerequestid']
            result = inprogress.to_list() + accepted.to_list()
            return Response({"result": result}, status=200)
        except Exception as e:
            print(e)
            return Response({"error": str(e)}, status=500)

class ProductView(APIView):
    def get(self, request, product_id, *args, **kwargs):
        return Response({"product_variants": sorted(get_product_variants_from_product(product_id))}, status=HTTPStatus.OK)

class ProductVariantView(APIView):
    def get(self, request, product_variant_id, name=None):
        sampling_plan, sampling_plan_version, _ = get_sampling_plan_from_product_variant(product_variant_id)
        if not sampling_plan:
            return Response({'product': "Product doesn't exist."}, status=HTTPStatus.NOT_FOUND)
        sampling_plan_version = sampling_plan_version or 1
        process_stages, inspection_types = get_process_stages_and_inspection_types(sampling_plan, sampling_plan_version)
        source_labels, levels = get_source_labels_and_levels(sampling_plan, sampling_plan_version)
        return Response(
            {
                "process_stages": sorted(process_stages),    
                "inspection_types": sorted(inspection_types),
                "source_labels": sorted(source_labels),
                "levels": sorted(levels),
            },
            status=HTTPStatus.OK
        )