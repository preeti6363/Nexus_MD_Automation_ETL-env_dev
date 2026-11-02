from collections import defaultdict
from django.db import transaction
from nexus.connectors.nexus_rest import (
    get_sample_tests,
    post_action,
    post_action_batch,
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
    get_worksheet_ids_for_qc_batches,
)

from .serializers import BatchCreateSerializer, SamplesSerializer, RECEIVED
from .models import Batch, DataSetRun, DataSetRunAuditEntry


def create_batch_in_nexus(serializer: BatchCreateSerializer, product_description: str, security_department: str, createdby: str = '') -> str:
    """Create a batch in Nexus and return the batch ID."""
    payload = serializer.get_payload(security_department, description=product_description, createdby=createdby)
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


def process_existing_samples(batch_id: str, receive_samples: bool, product_description: str) -> tuple[list[str], list[str]]:
    """Process default samples and return their IDs and IDs that are received."""
    samples_created = []
    received_sample_ids = []
    samples_data = get_samples(batch_id) or {}
    for sample in samples_data.get('samples', []):
        sample_id = sample['s_sampleid']
        samples_created.append(sample_id)
        status = RECEIVED if receive_samples else sample.get('samplestatus', '')
        if status == RECEIVED:
            received_sample_ids.append(sample_id)
        receive_sample(sample, product_description, receive_samples)
    return samples_created, received_sample_ids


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
    createdby: str = '',
) -> tuple[list[str], list[str]]:
    """Create additional samples, attach workitems, and return received sample IDs."""
    samples_data = serializer.validated_data.get('samples', [])
    if not samples_data:
        return [], []

    samples_payload = serializer.get_samples_payload(
        batch_id=batch_id,
        sampling_plan=sampling_plan,
        sampling_plan_version=sampling_plan_version,
        description=product_description,
        batch_stages=batch_stages,
        createdby=createdby,
    )

    all_sample_ids = []
    received_sample_ids = []
    all_workitem_payloads = []

    for sample_data, payload in zip(samples_data, samples_payload):
        response = post_addsdi(payload)
        if response.get("code") == 500:
            raise ValueError(response.get("message", "Unexpected Error"))
        created_ids = response['output']['newkeyid1'].split(';')
        all_sample_ids.extend(created_ids)
        if sample_data.get('receive_samples', False):
            received_sample_ids.extend(created_ids)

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
                all_workitem_payloads.append({
                    "sdcid": "Sample",
                    "keyid1": sample_id,
                    "workitemid": item_key1,
                    "workitemversionid": item_key2,
                })

    if all_workitem_payloads:
        post_action_batch("AddSDIWorkItem", all_workitem_payloads)

    return all_sample_ids, received_sample_ids


def build_createby_payloads(
    batch_id: str,
    sample_ids: list[str],
    createdby: str,
    received_sample_ids: set[str],
) -> list[dict]:
    """Stamp createby everywhere and receivedby on received samples and the batch."""
    payloads = [{
        "sdcid": "Batch",
        "keyid1": batch_id,
        "createby": createdby,
        "receivedby": createdby,
    }]
    for sample_id in sample_ids:
        sample_payload = {
            "sdcid": "Sample",
            "keyid1": sample_id,
            "createby": createdby,
        }
        if sample_id in received_sample_ids:
            sample_payload["receivedby"] = createdby
        payloads.append(sample_payload)
    return payloads


def stamp_createby(
    batch_id: str,
    sample_ids: list[str],
    createdby: str,
    received_sample_ids: set[str],
) -> None:
    """Stamp createby and conditional receivedby in a single actionblock request."""
    if not createdby:
        return
    post_action_batch(
        "EditSDI",
        build_createby_payloads(batch_id, sample_ids, createdby, received_sample_ids),
    )


def create_dataset_audit_record(
    data_set_run: DataSetRun,
    batch: Batch,
    batch_id: str,
    sample_ids: list[str],
    audit_rows: list[dict],
) -> None:
    """Update batch with created IDs, link to DataSetRun and persist export rows."""
    batch.batch_id = batch_id
    batch.samples = ','.join(sample_ids)
    batch.data_set_run = data_set_run
    batch.save()

    entries = [
        DataSetRunAuditEntry(
            data_set_run=data_set_run,
            batch_id=row.get('batch_id', ''),
            sample_id=row.get('sample_id', ''),
            worksheet_id=row.get('worksheet_id', ''),
            qc_batch_id=row.get('qc_batch_id', ''),
            qc_method=row.get('qc_method', ''),
            workitem=row.get('workitem', ''),
        )
        for row in audit_rows
    ]
    DataSetRunAuditEntry.objects.bulk_create(entries)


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


def _create_and_edit_qc_batch(keyid: str, qcmethodid: str, qcmethodversionid: str, security_department: str) -> None:
    """Create a QC batch and update its security department."""
    resp = post_action("CreateQCBatch", {
        "keyid": keyid,
        "qcmethodid": qcmethodid,
        "qcmethodversionid": qcmethodversionid,
        "sitedepartmentid": security_department,
    })
    qcbatchid = resp.get("output", {}).get("qcbatchid") if resp else None
    if qcbatchid:
        post_action("EditSDI", {
            "sdcid": "QCBatch",
            "keyid1": qcbatchid,
            "securitydepartment": security_department,
        })


def create_qc_batches(samples_created: list[str], group_qc_methods: bool, sampling_plan: str, sampling_plan_version: int, security_department: str = '', sample_tests_cache: dict | None = None) -> None:
    """
    For each sample, fetch its tests and create QC batches in LabVantage.
    QC method is resolved via workitems linked to the sampling plan.
    If group_qc_methods is True, group by (qcmethodid, qcmethodversionid).
    """
    qcmethod_lookup = get_qcmethods_for_sampling_plan(sampling_plan, sampling_plan_version)

    sample_tests = []
    for sample_id in samples_created:
        data = (sample_tests_cache or {}).get(sample_id) or get_sample_tests(sample_id) or {}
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
                    "sitedepartmentid": security_department,
                })

    if not group_qc_methods:
        # Individual QC batch for each sample/test
        for st in sample_tests:
            _create_and_edit_qc_batch(
                keyid=st["sample_id"],
                qcmethodid=st["qcmethodid"],
                qcmethodversionid=st["qcmethodversionid"],
                security_department=security_department,
            )

    else:
        # Grouped QC batch for each unique (qcmethodid, qcmethodversionid)
        group_map = defaultdict(list)
        for st in sample_tests:
            key = (st["qcmethodid"], st["qcmethodversionid"])
            group_map[key].append(st["sample_id"])
        for (qcmethodid, qcmethodversionid), sample_ids in group_map.items():
            _create_and_edit_qc_batch(
                keyid=";".join(sample_ids),
                qcmethodid=qcmethodid,
                qcmethodversionid=qcmethodversionid,
                security_department=security_department,
            )


def execute_batch_creation(serializer: BatchCreateSerializer, data_set_run: DataSetRun, createdby: str = '') -> dict:
    sampling_plan, sampling_plan_version, security_department = get_sampling_plan_from_product_variant(
        serializer.validated_data['product_variant']
    )
    if not security_department:
        raise ValueError(
            f"Cannot resolve security department for sampling plan "
            f"{sampling_plan!r}, version {sampling_plan_version!r}."
        )
    batch_instance = serializer.create(security_department)
    product_description = get_product_description(serializer.validated_data['product'])
    batch_id = create_batch_in_nexus(serializer, product_description, security_department, createdby=createdby)

    if batch_instance.inspection_type:
        samples_created, received_sample_ids = process_existing_samples(
            batch_id,
            serializer.validated_data.get('receive_samples', False),
            product_description,
        )
    else:
        extend_samples_for_variant_state(
            serializer,
            sampling_plan,
            sampling_plan_version,
            serializer.validated_data['product_variant'],
        )
        samples_created = []
        received_sample_ids = []

    received_sample_ids = set(received_sample_ids)
    batch_stages = get_missing_batch_stages(
        serializer,
        batch_id,
        sampling_plan,
        sampling_plan_version,
    )
    additional_samples, additional_received_sample_ids = create_additional_samples(
        serializer,
        batch_id,
        product_description,
        batch_stages,
        sampling_plan,
        sampling_plan_version,
        createdby,
    )
    samples_created.extend(additional_samples)
    received_sample_ids.update(additional_received_sample_ids)

    stamp_createby(batch_id, samples_created, createdby, set(received_sample_ids))

    sample_tests_cache = {sid: get_sample_tests(sid) or {} for sid in samples_created}

    if serializer.validated_data.get('create_qc_batches', False):
        create_qc_batches(
            samples_created,
            serializer.validated_data.get('group_qc_methods', False),
            sampling_plan,
            sampling_plan_version,
            'Non_Prod',
            sample_tests_cache,
        )
        sample_tests_cache = {sid: get_sample_tests(sid) or {} for sid in samples_created}

    audit_rows = build_batch_audit_rows(batch_id, samples_created, sampling_plan, sampling_plan_version, sample_tests_cache)
    create_dataset_audit_record(data_set_run, batch_instance, batch_id, samples_created, audit_rows)

    return {
        'batch_id': batch_id,
        'samples': samples_created,
    }


def build_batch_audit_rows(
    batch_id: str,
    sample_ids: list[str],
    sampling_plan: str,
    sampling_plan_version: int,
    sample_tests_cache: dict | None = None,
) -> list[dict]:
    qcmethod_lookup = get_qcmethods_for_sampling_plan(sampling_plan, sampling_plan_version)
    audit_rows = []

    for sample_id in sample_ids:
        tests_response = (sample_tests_cache or {}).get(sample_id) or get_sample_tests(sample_id) or {}
        sample_rows = _extract_audit_rows_from_sample_tests(batch_id, sample_id, tests_response, qcmethod_lookup)
        if sample_rows:
            audit_rows.extend(sample_rows)
            continue
        audit_rows.append(
            {
                'batch_id': batch_id,
                'sample_id': sample_id,
                'worksheet_id': '',
                'qc_batch_id': '',
                'qc_method': '',
                'workitem': '',
            }
        )

    _populate_missing_worksheet_ids(audit_rows)
    return audit_rows


def _extract_audit_rows_from_sample_tests(
    batch_id: str,
    sample_id: str,
    tests_response: dict,
    qcmethod_lookup: dict[str, tuple[str, str]],
) -> list[dict]:
    audit_rows = []

    for sample in tests_response.get('samples', []):
        for test in sample.get('datasets', []):
            workitem = _get_first_value(test, 'sourceworkitemid', 'workitemid')
            qcmethod = qcmethod_lookup.get(workitem, ('', ''))
            audit_rows.append(
                {
                    'batch_id': batch_id,
                    'sample_id': sample.get('s_sampleid', sample_id),
                    'worksheet_id': _get_first_value(
                        test,
                        'worksheetid',
                        'worksheet_id',
                        'worksheet',
                        's_worksheetid',
                    ),
                    'qc_batch_id': _get_first_value(
                        test,
                        'qcbatchid',
                        'qc_batch_id',
                        'qcbatch',
                        's_qcbatchid',
                    ),
                    'qc_method': qcmethod[0],
                    'workitem': workitem,
                }
            )

    return audit_rows


def _get_first_value(payload: dict, *keys: str) -> str:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ''):
            return str(value)
    return ''


def _populate_missing_worksheet_ids(audit_rows: list[dict]) -> None:
    qc_batch_ids = [
        row.get('qc_batch_id', '')
        for row in audit_rows
        if not row.get('worksheet_id') and row.get('qc_batch_id')
    ]
    if not qc_batch_ids:
        return

    worksheet_lookup = get_worksheet_ids_for_qc_batches(qc_batch_ids)
    for row in audit_rows:
        if row.get('worksheet_id'):
            continue
        row['worksheet_id'] = worksheet_lookup.get(row.get('qc_batch_id', ''), '')