from django.conf import settings
import requests
from mda_workflows.services.labvantage import Services #TODO: Get rid of Services dependency
from mda_workflows.services.config import MdmaConfig #TODO: Get rid of MDMAConfig dependency



def post_addsdi(payload: dict) -> requests.Response | None:
    mdma_config = MdmaConfig(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    response = requests.post(labvantage_service.addsdi_url, json=payload, headers=labvantage_service.headers)
    if response.status_code != 200:
        print(f'Error sending addsdi: {response.status_code} - {response.text}\nPayload: {payload}')
        return 
    return response.json()

