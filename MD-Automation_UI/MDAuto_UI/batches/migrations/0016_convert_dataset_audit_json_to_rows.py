from django.db import migrations, models



class Migration(migrations.Migration):

    dependencies = [
        ('batches', '0015_merge_batchauditentry_into_datasetrun'),
    ]

    operations = [
        migrations.CreateModel(
            name='DataSetRunAuditEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('batch_id', models.CharField(blank=True, default='', max_length=100)),
                ('sample_id', models.CharField(blank=True, default='', max_length=100)),
                ('worksheet_id', models.CharField(blank=True, default='', max_length=100)),
                ('qc_batch_id', models.CharField(blank=True, default='', max_length=100)),
                ('qc_method', models.CharField(blank=True, default='', max_length=100)),
                ('workitem', models.CharField(blank=True, default='', max_length=100)),
                ('data_set_run', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='audit_entries', to='batches.datasetrun')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.RemoveField(
            model_name='datasetrun',
            name='audit_entries',
        ),
    ]
