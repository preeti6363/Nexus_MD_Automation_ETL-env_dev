from collections import defaultdict
from nexus.connectors.nexus_rest import (
    get_sample_tests,
    post_action,
    post_addsdi,
    post_editsdi,
    get_samples,
)
from nexus.connectors.nexus_db import (
    get_sampling_plan_from_product_variant,
    get_product_description,
    get_batch_stages,
    get_process_stages,
    get_product_variant_state,
    get_level_samples,
    get_workitem_keys_for_sample,
    get_qcmethods_for_sampling_plan,
)

from .serializers import BatchCreateSerializer, SamplesSerializer, RECEIVED
from .models import DataSetRun, SUCCESS, Batch


def create_batch_in_nexus(serializer: BatchCreateSerializer, product_description: str) -> str:
    """Create a batch in Nexus and return the batch ID."""
    payload = serializer.get_payload(description=product_description)
    response = post_addsdi(payload)
    if response.get("code") == 500:
        raise ValueError(response.get("message", "Unexpected Error"))
    return response['output']['newkeyid1']


def receive_sample(sample: dict, product_description: str, receive_samples: bool) -> None:
    """Set sample status to RECEIVED if required."""
    status = sample.get('samplestatus', '')
    if receive_samples:
        status = RECEIVED
    payload = SamplesSerializer.get_edit_status_payload(
        sample['s_sampleid'], status, product_description
    )
    post_editsdi(payload)


def process_existing_samples(batch_id: str, receive_samples: bool, product_description: str) -> list[str]:
    """Process and optionally receive default samples for a batch."""
    samples_created = []
    samples_data = get_samples(batch_id) or {}
    for sample in samples_data.get('samples', []):
        samples_created.append(sample['s_sampleid'])
        receive_sample(sample, product_description, receive_samples)
    return samples_created


def create_samples_from_payloads(samples_payload: list[dict]) -> list[str]:
    """Create samples in Nexus from payloads and return their IDs."""
    created_sample_ids = []
    for payload in samples_payload:
        response = post_addsdi(payload)
        if response.get("code") == 500:
            raise ValueError(response.get("message", "Unexpected Error"))
        created_sample_ids.extend(response['output']['newkeyid1'].split(';'))
    return created_sample_ids


def create_additional_samples(
    serializer: BatchCreateSerializer,
    batch_id: str,
    product_description: str,
    batch_stages: dict[str, str],
    sampling_plan: str,
    sampling_plan_version: int,
) -> list[str]:
    """Create additional samples as specified in the serializer and attach workitems."""
    samples_data = serializer.validated_data.get('samples', [])
    if not samples_data:
        return []

    samples_payload = serializer.get_samples_payload(
        batch_id=batch_id,
        sampling_plan=sampling_plan,
        sampling_plan_version=sampling_plan_version,
        description=product_description,
        batch_stages=batch_stages
    )

    all_sample_ids = []

    for sample_data, payload in zip(samples_data, samples_payload):
        response = post_addsdi(payload)
        if response.get("code") == 500:
            raise ValueError(response.get("message", "Unexpected Error"))
        created_ids = response['output']['newkeyid1'].split(';')
        all_sample_ids.extend(created_ids)

        workitem_keys = get_workitem_keys_for_sample(
            sampling_plan,
            sampling_plan_version,
            process_stage_label=sample_data.get('process_stage', ''),
            level=sample_data.get('level', ''),
            template=sample_data.get('template', ''),
            source_label=sample_data.get('source_label', ''),
        )
        for sample_id in created_ids:
            for item_key1, item_key2 in workitem_keys:
                post_action("AddSDIWorkItem", {
                    "sdcid": "Sample",
                    "keyid1": sample_id,
                    "workitemid": item_key1,
                    "workitemversionid": item_key2,
                })

    return all_sample_ids


def create_dataset_audit_record(data_set_run: DataSetRun, batch: Batch, batch_id: str, sample_ids: list[str]) -> None:
    """Update batch with created IDs and link to DataSetRun."""
    batch.batch_id = batch_id
    batch.samples = ','.join(sample_ids)
    batch.data_set_run = data_set_run
    batch.save()


def get_missing_batch_stages(
    serializer: BatchCreateSerializer,
    batch_id: str,
    sampling_plan: str,
    sampling_plan_version: int,
) -> dict[str, str]:
    """Ensure all required batch stages exist, creating any missing ones."""
    existing_stages = get_batch_stages(batch_id)
    needed_labels = set(serializer.unique_sample_process_stages)
    existing_labels = set(existing_stages.values())
    missing_labels = needed_labels - existing_labels

    if not missing_labels:
        return existing_stages

    process_stages = get_process_stages(
        sampling_plan, sampling_plan_version, list(missing_labels)
    )
    for label, process_id in process_stages.items():
        response = post_addsdi({
            "sdcid": "LV_BatchStage",
            "batchid": batch_id,
            "processstageid": process_id,
            "label": label,
            "samplingplanid": sampling_plan,
            "samplingplanversionid": sampling_plan_version,
            "processstageinstance": 1,
        })
        existing_stages[response['output']['newkeyid1']] = label
    return existing_stages


def extend_samples_for_variant_state(
    serializer: BatchCreateSerializer,
    sampling_plan: str,
    sampling_plan_version: int,
    product_variant: str,
) -> None:
    """Extend serializer samples based on product variant state."""
    state = get_product_variant_state(product_variant)
    samples_level = None
    if state == 'Unqualified':
        samples_level = 'Full'
    elif state == 'Qualified':
        samples_level = 'Reduced'
    if samples_level:
        level_samples = get_level_samples(sampling_plan, sampling_plan_version, samples_level)
        for sample in level_samples:
            sample['receive_samples'] = serializer.validated_data.get('receive_samples', False)
            sample['type'] = serializer.validated_data.get('product_type', None)
        serializer._validated_data.setdefault('samples', []).extend(level_samples)

def create_qc_batches(samples_created: list[str], group_qc_methods: bool, sampling_plan: str, sampling_plan_version: int, security_department: str = '') -> None:
    """
    For each sample, fetch its tests and create QC batches in LabVantage.
    QC method is resolved via workitems linked to the sampling plan.
    If group_qc_methods is True, group by (qcmethodid, qcmethodversionid).
    """
    qcmethod_lookup = get_qcmethods_for_sampling_plan(sampling_plan, sampling_plan_version)

    sample_tests = []
    for sample_id in samples_created:
        data = get_sample_tests(sample_id) or {}
        for sample in data.get("samples", []):
            for test in sample.get("datasets", []):
                qcmethod = qcmethod_lookup.get(test.get("sourceworkitemid", ""))
                if qcmethod is None:
                    continue
                qcmethodid, qcmethodversionid = qcmethod
                sample_tests.append({
                    "sample_id": sample["s_sampleid"],
                    "qcmethodid": qcmethodid,
                    "qcmethodversionid": qcmethodversionid,
                    "securitydepartment": security_department,
                })

    if not group_qc_methods:
        # Individual QC batch for each sample/test
        for st in sample_tests:
            payload = {
                "keyid": st["sample_id"],
                "qcmethodid": st["qcmethodid"],
                "qcmethodversionid": st["qcmethodversionid"],
                "securitydepartment": security_department,
            }
            resp = post_action("CreateQCBatch", payload)

    else:
        # Grouped QC batch for each unique (qcmethodid, qcmethodversionid)
        group_map = defaultdict(list)
        for st in sample_tests:
            key = (st["qcmethodid"], st["qcmethodversionid"])
            group_map[key].append(st["sample_id"])
        for (qcmethodid, qcmethodversionid), sample_ids in group_map.items():
            payload = {
                "keyid": ";".join(sample_ids),
                "qcmethodid": qcmethodid,
                "qcmethodversionid": qcmethodversionid,
                "securitydepartment": security_department,
            }
            resp = post_action("CreateQCBatch", payload)