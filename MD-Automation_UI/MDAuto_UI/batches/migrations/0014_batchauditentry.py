from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('batches', '0013_rename_group_samples_batch_group_qc_methods'),
    ]

    operations = [
        migrations.CreateModel(
            name='BatchAuditEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sample_id', models.CharField(max_length=100)),
                ('worksheet_id', models.CharField(blank=True, default='', max_length=100)),
                ('qc_batch_id', models.CharField(blank=True, default='', max_length=100)),
                ('qc_method', models.CharField(blank=True, default='', max_length=100)),
                ('workitem', models.CharField(blank=True, default='', max_length=100)),
                ('batch', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='audit_entries', to='batches.batch')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]