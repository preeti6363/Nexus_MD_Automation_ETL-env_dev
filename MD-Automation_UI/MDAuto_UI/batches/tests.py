from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from .batch_services import build_batch_audit_rows
from .file_parsers import parse_batch_upload_file
from .models import Batch, DataSetRun, DataSetRunAuditEntry, SUCCESS


@pytest.fixture
def api_client():
    return APIClient()


def test_parse_batch_upload_file_groups_rows_and_forward_fills():
    content = """ignored,ignored\nReceive Samples?,Inspection Type,Create QC Batches,Group QC Method,Additional Sample QTY,Process Stage,Source Label,Sample Template,Level,Receive Additional Samples,Product  EXAMPLES,Product Variant,Verification Status,Material GCAS (FERT, HALB, ROH),Description,Material Type\nYes,012,Yes,No,2,Unplanned,Analytical,ReceptReq,Full,Yes,10045269,PV-23-00004644,Not Evaluated,10045269_Common_B680,Desc,RawMaterial\n,,,,1,Aged Product,Identity,ReceptReq,Full,No,,,,,,\n"""
    upload = SimpleUploadedFile('template.csv', content.encode('utf-8'), content_type='text/csv')

    payloads = parse_batch_upload_file(upload, 'LAB')

    assert len(payloads) == 1
    assert payloads[0]['security_department_site'] == 'LAB'
    assert payloads[0]['product'] == '10045269'
    assert payloads[0]['product_variant'] == 'PV-23-00004644'
    assert payloads[0]['create_qc_batches'] is True
    assert len(payloads[0]['samples']) == 2
    assert payloads[0]['samples'][1]['process_stage'] == 'Aged Product'
    assert payloads[0]['samples'][1]['type'] == 'RawMaterial'


@pytest.mark.django_db
def test_batch_upload_endpoint_creates_dataset(api_client):
    content = """Receive Samples?,Inspection Type,Create QC Batches,Group QC Method,Additional Sample QTY,Process Stage,Source Label,Sample Template,Level,Receive Additional Samples,Product  EXAMPLES,Product Variant,Verification Status,Material GCAS (FERT, HALB, ROH),Description,Material Type\nYes,012,Yes,No,2,Unplanned,Analytical,ReceptReq,Full,Yes,10045269,PV-23-00004644,Not Evaluated,10045269_Common_B680,Desc,RawMaterial\n"""
    upload = SimpleUploadedFile('template.csv', content.encode('utf-8'), content_type='text/csv')

    def fake_execute_batch_creation(serializer, data_set_run):
        batch = serializer.create()
        batch.batch_id = 'B-100'
        batch.samples = 'S-100'
        batch.data_set_run = data_set_run
        batch.save()
        DataSetRunAuditEntry.objects.create(
            data_set_run=data_set_run,
            batch_id='B-100',
            sample_id='S-100',
            worksheet_id='WS-1',
            qc_batch_id='QCB-1',
            qc_method='QC-1',
            workitem='WI-1',
        )
        return {'batch_id': batch.batch_id, 'samples': ['S-100']}

    with patch('batches.serializers.get_product_variants_from_product', return_value=['PV-23-00004644']), patch(
        'batches.views.execute_batch_creation', side_effect=fake_execute_batch_creation
    ):
        response = api_client.post(
            reverse('batch_upload'),
            {'site': 'LAB', 'file': upload, 'title': 'Upload Run'},
            format='multipart',
        )

    assert response.status_code == 201
    assert response.json()['batches'] == [{'batch_id': 'B-100', 'samples': ['S-100']}]
    assert DataSetRun.objects.get().title == 'Upload Run'
    assert DataSetRun.objects.get().status == SUCCESS
    assert Batch.objects.get().security_department_site == 'LAB'


@pytest.mark.django_db
def test_dataset_download_uses_audit_entries(api_client):
    dataset = DataSetRun.objects.create(
        title='Run 1',
        status=SUCCESS,
        details='Done',
    )
    DataSetRunAuditEntry.objects.create(
        data_set_run=dataset,
        batch_id='B-200',
        sample_id='S-1',
        worksheet_id='WS-1',
        qc_batch_id='QCB-1',
        qc_method='QC-1',
        workitem='WI-1',
    )
    DataSetRunAuditEntry.objects.create(
        data_set_run=dataset,
        batch_id='B-200',
        sample_id='S-2',
        worksheet_id='WS-2',
        qc_batch_id='QCB-2',
        qc_method='QC-2',
        workitem='WI-2',
    )

    response = api_client.get(reverse('batch_history-download', kwargs={'pk': dataset.id}))
    decoded = response.content.decode('utf-8').splitlines()

    assert response.status_code == 200
    assert decoded[0] == 'BatchID,SampleID,WorksheetId,QCBathID,QCMethod,WorkItem'
    assert 'B-200,S-1,WS-1,QCB-1,QC-1,WI-1' in decoded
    assert 'B-200,S-2,WS-2,QCB-2,QC-2,WI-2' in decoded


def test_build_batch_audit_rows_enriches_missing_worksheet_id_from_qc_batch():
    with patch('batches.batch_services.get_qcmethods_for_sampling_plan', return_value={'WI-1': ('QC-1', '1')}), patch(
        'batches.batch_services.get_sample_tests',
        return_value={
            'samples': [
                {
                    's_sampleid': 'S-1',
                    'datasets': [
                        {
                            'sourceworkitemid': 'WI-1',
                            'qcbatchid': 'QCB-1',
                        }
                    ],
                }
            ]
        },
    ), patch(
        'batches.batch_services.get_worksheet_ids_for_qc_batches',
        return_value={'QCB-1': 'WS-DB-1'},
    ) as worksheet_lookup:
        rows = build_batch_audit_rows('B-1', ['S-1'], 'SP-1', 1)

    assert rows == [
        {
            'batch_id': 'B-1',
            'sample_id': 'S-1',
            'worksheet_id': 'WS-DB-1',
            'qc_batch_id': 'QCB-1',
            'qc_method': 'QC-1',
            'workitem': 'WI-1',
        }
    ]
    worksheet_lookup.assert_called_once_with(['QCB-1'])


def test_build_batch_audit_rows_keeps_existing_worksheet_id():
    with patch('batches.batch_services.get_qcmethods_for_sampling_plan', return_value={'WI-1': ('QC-1', '1')}), patch(
        'batches.batch_services.get_sample_tests',
        return_value={
            'samples': [
                {
                    's_sampleid': 'S-1',
                    'datasets': [
                        {
                            'sourceworkitemid': 'WI-1',
                            'qcbatchid': 'QCB-1',
                            'worksheetid': 'WS-API-1',
                        }
                    ],
                }
            ]
        },
    ), patch('batches.batch_services.get_worksheet_ids_for_qc_batches') as worksheet_lookup:
        rows = build_batch_audit_rows('B-1', ['S-1'], 'SP-1', 1)

    assert rows[0]['worksheet_id'] == 'WS-API-1'
    worksheet_lookup.assert_not_called()
