from rest_framework.response import Response
from rest_framework.views import APIView

from mda_workflows.services.config import MdmaConfig
from mda_workflows.services.labvantage import Services

class DepartmentListView(APIView):
    def get(self, request, *args, **kwargs):
        try:
            config = MdmaConfig()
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
            config = MdmaConfig()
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

