from django.db import models

class InspectionType(models.Model):
    insp_type = models.CharField(max_length=255)