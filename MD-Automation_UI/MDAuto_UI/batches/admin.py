from django.contrib import admin
from .models import Batch, DataSetRun, DataSetRunAuditEntry

# Register your models here.
admin.site.register(Batch)
admin.site.register(DataSetRun)
admin.site.register(DataSetRunAuditEntry)
