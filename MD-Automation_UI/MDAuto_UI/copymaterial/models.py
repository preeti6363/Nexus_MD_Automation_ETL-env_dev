import datetime
from django.db import models


def generate_fpc_string():
    now = datetime.datetime.now()
    formatted_string = now.strftime('copymaterial_%Y%m%d_%H%M%S')
    return formatted_string


class CopyMaterialItem(models.Model):
    OU_CHOICES = [
        ("Baby", "Baby"),
        ("Beauty", "Beauty"),
        ("Corporate", "Corporate"),
        ("Fabric & Home", "Fabric & Home"),
        ("Family", "Family"),
        ("Feminine", "Feminine"),
        ("Grooming", "Grooming"),
        ("Health", "Health"),
    ]

    REVISION_CHOICES = [(str(i).zfill(3), str(i).zfill(3)) for i in range(1, 76)]

    TOW_CHOICES = [('GxP', 'GxP'), ('GxP with Auto Approval', 'GxP with Auto Approval'), ('Non-GxP', 'Non-GxP'),
                   ('Non-GxP with Approval', 'Non-GxP with Approval')]

    STATUS_CHOICES = [
        ('New', 'New'), ('Queued', 'Queued'), ('In Progress', 'In Progress'),
        ('Success', 'Success'), ('Error', 'Error'),
    ]

    FPP_STATUS_CHOICES = [('P', 'P'), ('C', 'C')]

    title = models.CharField(max_length=255)
    product_id = models.CharField(max_length=8)
    enovia_product_revision = models.CharField(max_length=3, choices=REVISION_CHOICES)
    source_site = models.CharField(max_length=50)  # CHOICES FROM REQUEST
    target_site = models.CharField(max_length=50)  # CHOICES FROM REQUEST
    category = models.CharField(max_length=50, null=True, blank=True)
    change_request = models.CharField(max_length=50)  # CHOICES FROM REQUEST
    type_of_work = models.CharField(max_length=50, choices=TOW_CHOICES, null=True, blank=True)
    is_auto_batch_release = models.BooleanField(default=True)
    auto_print_label = models.BooleanField(default=False)
    spec_version_status = models.CharField(max_length=1, choices=FPP_STATUS_CHOICES, default='P')
    sampling_plan_version_status = models.CharField(max_length=1, choices=FPP_STATUS_CHOICES, default='P',
                                                    null=True, blank=True)
    source_site_nexus_version = models.CharField(max_length=50, null=True, blank=True)
    ou = models.CharField(max_length=50, choices=OU_CHOICES, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=256, null=True, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='New')
    details = models.TextField(max_length=10000, null=True, blank=True)
    filename = models.CharField(max_length=50, default=generate_fpc_string)

    def __str__(self) -> str:
        return f"CopyMaterial item {self.id}: {self.product_id}.{self.enovia_product_revision}"
