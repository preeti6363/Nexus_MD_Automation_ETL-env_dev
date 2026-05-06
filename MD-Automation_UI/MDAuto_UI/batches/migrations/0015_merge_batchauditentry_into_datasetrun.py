from django.db import migrations, models


def move_audit_entries_to_dataset(apps, schema_editor):
    DataSetRun = apps.get_model('batches', 'DataSetRun')
    BatchAuditEntry = apps.get_model('batches', 'BatchAuditEntry')

    dataset_map = {dataset.id: dataset for dataset in DataSetRun.objects.all()}
    for dataset in dataset_map.values():
        dataset.audit_entries = []

    entries = (
        BatchAuditEntry.objects
        .select_related('batch', 'batch__data_set_run')
        .order_by('id')
    )

    for entry in entries:
        batch = entry.batch
        dataset = getattr(batch, 'data_set_run', None)
        if dataset is None:
            continue
        dataset_map[dataset.id].audit_entries.append(
            {
                'batch_id': batch.batch_id or '',
                'sample_id': entry.sample_id,
                'worksheet_id': entry.worksheet_id,
                'qc_batch_id': entry.qc_batch_id,
                'qc_method': entry.qc_method,
                'workitem': entry.workitem,
            }
        )

    for dataset in dataset_map.values():
        dataset.save(update_fields=['audit_entries'])


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('batches', '0014_batchauditentry'),
    ]

    operations = [
        migrations.AddField(
            model_name='datasetrun',
            name='audit_entries',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.RunPython(move_audit_entries_to_dataset, noop_reverse),
        migrations.DeleteModel(
            name='BatchAuditEntry',
        ),
    ]