from django.conf import settings
import requests
from mda_workflows.services.labvantage import Services #TODO: Get rid of Services dependency
from mda_workflows.services.config import MdmaConfig #TODO: Get rid of MDMAConfig dependency



def post_addsdi(payload: dict) -> requests.Response | None:
    mdma_config = MdmaConfig.get_instance(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    response = requests.post(labvantage_service.addsdi_url, json=payload, headers=labvantage_service.headers)
    if response.status_code != 200:
        print(f'Error sending addsdi: {response.status_code} - {response.text}\nPayload: {payload}')
        return response.json()
    return response.json()

def post_editsdi(payload: dict) -> requests.Response | None:
    mdma_config = MdmaConfig.get_instance(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    response = requests.post(labvantage_service.editsdi_url, json=payload, headers=labvantage_service.headers)
    if response.status_code != 200:
        print(f'Error sending editsdi: {response.status_code} - {response.text}\nPayload: {payload}')
        return 
    return response.json()

def get_samples(batch_id: str) -> requests.Response | None:
    mdma_config = MdmaConfig.get_instance(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    response = requests.get(labvantage_service.base_url + f'sdc/samples?queryid=ByBatch&param1={batch_id}', headers=labvantage_service.headers)
    if response.status_code == 404:
        body = response.json() if response.content else {}
        if body.get('message') == 'No data found':
            return {'samples': []}
    if response.status_code != 200:
        print(f'Error sending get_samples: {response.status_code} - {response.text}\n')
        return 
    return response.json()

def get_sample_tests(sample_id: str) -> requests.Response | None:
    mdma_config = MdmaConfig.get_instance(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    response = requests.get(labvantage_service.base_url + f'sdc/samples/{sample_id}/datasets', headers=labvantage_service.headers)
    if response.status_code != 200:
        print(f'Error sending get_sample_tests: {response.status_code} - {response.text}\n')
        return 
    return response.json()

def get_batch_sampling_plan_info(batch_id: str) -> requests.Response | None:
    mdma_config = MdmaConfig.get_instance(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    response = requests.get(labvantage_service.base_url + f'rest/actions/actions/GetMESBatchSamplingPlanInfo', headers=labvantage_service.headers)
    if response.status_code != 200:
        print(f'Error sending get_batch_sampling_plan_info: {response.status_code} - {response.text}\n')
        return 
    return response.json()

def post_action(action_url: str, payload: dict) -> requests.Response | None:
    mdma_config = MdmaConfig.get_instance(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    print(f'Posting action to URL: {labvantage_service.base_url + f"actions/{action_url}"} with payload: {payload}')
    print(f'Headers: {labvantage_service.headers}')
    response = requests.post(labvantage_service.base_url + f'actions/{action_url}', json=payload, headers=labvantage_service.headers)
    if response.status_code != 200:
        print(f'Error sending action: {response.status_code} - {response.text}\nPayload: {payload}')
        return 
    return response.json()


def post_action_batch(action_id: str, payloads: list[dict]) -> dict | None:
    """Send multiple actions of the same type in a single actionblock request."""
    mdma_config = MdmaConfig.get_instance(download_cert=False)
    labvantage_service = Services(mdma_config=mdma_config)
    body = {
        "actionblock": [
            {"action": {"id": action_id, "name": f"action{i}", "property": p}}
            for i, p in enumerate(payloads)
        ]
    }
    response = requests.post(labvantage_service.base_url + 'actions', json=body, headers=labvantage_service.headers)
    if response.status_code != 200:
        print(f'Error sending action batch ({action_id}): {response.status_code} - {response.text}')
        return None
    return response.json()