from django.db import models

SUCCESS = 'Success'
ERROR = 'Error'
BATCH_FAILED = 'BatchFailed'
SAMPLE_FAILED = 'SampleFailed'

class Batch(models.Model):
    title = models.CharField(max_length=255)
    product = models.CharField(max_length=100)
    product_type = models.CharField(max_length=255)
    product_variant = models.CharField(max_length=50)
    security_department_site = models.CharField(max_length=50)
    inspection_type = models.CharField(max_length=255, blank=True, null=True)
    receive_samples = models.BooleanField(default=False)
    template = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.title

STATUS_CHOICES = [
    (SUCCESS, SUCCESS), 
    (ERROR, ERROR), 
    (BATCH_FAILED, 'Failed to create batch'), 
    (SAMPLE_FAILED, 'Failed to create additional samples')
]

class DataSetRun(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    batch = models.OneToOneField(Batch, related_name='data_set_run', on_delete=models.CASCADE)
    objects_created = models.TextField()
    status = models.CharField(max_length=50, choices=STATUS_CHOICES)

    details = models.TextField(max_length=10000, null=True, blank=True)
