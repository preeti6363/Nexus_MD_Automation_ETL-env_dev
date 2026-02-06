from nexus.connectors.nexus_rest import post_addsdi, post_editsdi, get_samples
from nexus.connectors.nexus_db import (
    get_sampling_plan_from_product_variant,
    get_product_description,
    get_batch_stages,
    get_process_stages,
    get_product_variant_state,
    get_level_samples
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
    if not receive_samples:
        return
    if sample.get('samplestatus', '').lower() != RECEIVED.lower():
        payload = SamplesSerializer.get_edit_status_payload(
            sample['s_sampleid'], RECEIVED, product_description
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
    """Create additional samples as specified in the serializer."""
    if not serializer.validated_data.get('samples', []):
        return []
    samples_payload = serializer.get_samples_payload(
        batch_id=batch_id,
        sampling_plan=sampling_plan,
        sampling_plan_version=sampling_plan_version,
        description=product_description,
        batch_stages=batch_stages
    )
    return create_samples_from_payloads(samples_payload)


def create_dataset_audit_record(batch: Batch, batch_id: str, sample_ids: list[str]) -> None:
    """Create a DataSetRun audit record."""
    DataSetRun.objects.create(
        batch=batch,
        objects_created=f"{batch_id},{','.join(sample_ids)}",
        status=SUCCESS,
        details="",
    )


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