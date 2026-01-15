from django.contrib import admin
from .models import Batch, DataSetRun

# Register your models here.
admin.site.register(Batch)
admin.site.register(DataSetRun)