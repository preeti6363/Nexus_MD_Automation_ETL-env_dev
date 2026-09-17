from django.db import models

SUCCESS = 'Success'
ERROR = 'Error'
PROGRESS = 'InProgress'
BATCH_FAILED = 'BatchFailed'
SAMPLE_FAILED = 'SampleFailed'

STATUS_CHOICES = [
    (SUCCESS, SUCCESS), 
    (ERROR, ERROR), 
    (PROGRESS, 'In progress'),
    (BATCH_FAILED, 'Failed to create batch'), 
    (SAMPLE_FAILED, 'Failed to create additional samples')
]

class DataSetRun(models.Model):
    title = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES)
    details = models.TextField(max_length=10000, null=True, blank=True)

class Batch(models.Model):
    product = models.CharField(max_length=100)
    product_type = models.CharField(max_length=255)
    product_variant = models.CharField(max_length=50)
    security_department_site = models.CharField(max_length=50)
    inspection_type = models.CharField(max_length=255, null=True, blank=True)
    batch_id = models.CharField(max_length=100, null=True, blank=True)
    samples = models.TextField(null=True, blank=True)
    data_set_run = models.ForeignKey(DataSetRun, related_name='batches', on_delete=models.CASCADE, null=True, blank=True)
    receive_samples = models.BooleanField(default=False)
    template = models.CharField(max_length=255, blank=True, null=True)
    group_qc_methods = models.BooleanField(default=False)
    create_qc_batches = models.BooleanField(default=False)

    def __str__(self):
        return self.data_set_run.title if self.data_set_run else 'Unknown dataset run'


class DataSetRunAuditEntry(models.Model):
    data_set_run = models.ForeignKey(DataSetRun, related_name='audit_entries', on_delete=models.CASCADE)
    batch_id = models.CharField(max_length=100, blank=True, default='')
    sample_id = models.CharField(max_length=100, blank=True, default='')
    worksheet_id = models.CharField(max_length=100, blank=True, default='')
    qc_batch_id = models.CharField(max_length=100, blank=True, default='')
    qc_method = models.CharField(max_length=100, blank=True, default='')
    workitem = models.CharField(max_length=100, blank=True, default='')

    class Meta:
        ordering = ['id']

