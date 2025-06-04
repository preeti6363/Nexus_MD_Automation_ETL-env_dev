import datetime
from django.db import models


def generate_fpc_string():
    now = datetime.datetime.now()
    formatted_string = now.strftime('copyfpc_%Y%m%d_%H%M%S')
    return formatted_string


class CopyFpcItem(models.Model):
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

    STATUS_CHOICES = [
        ('New', 'New'), ('Queued', 'Queued'), ('In Progress', 'In Progress'),
        ('Success', 'Success'), ('Error', 'Error'),
    ]

    FPP_STATUS_CHOICES = [('P', 'P'), ('C', 'C')]

    title = models.CharField(max_length=255)
    department = models.CharField(max_length=50)
    change_request = models.CharField(max_length=50)
    new_fpp_gcas = models.CharField(max_length=8)
    new_fpp_revision = models.CharField(max_length=3, choices=REVISION_CHOICES)
    new_fpp_final_status = models.CharField(max_length=1, choices=FPP_STATUS_CHOICES, default='P')
    is_new_fpp_in_controlled_release = models.BooleanField()
    old_fpp_gcas = models.CharField(max_length=8)
    old_fpp_revision = models.CharField(max_length=3, choices=REVISION_CHOICES)
    old_fpp_nexus_product_version = models.CharField(max_length=3, blank=True)
    is_old_fpp_in_controlled_release = models.BooleanField()
    category = models.CharField(max_length=50, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=256, null=True, blank=True)
    ou = models.CharField(max_length=50, choices=OU_CHOICES, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='New')
    details = models.TextField(max_length=10000, null=True, blank=True)
    filename = models.CharField(max_length=50, default=generate_fpc_string)

    def __str__(self) -> str:
        return f"CopyFPC item {self.id}: {self.old_fpp_gcas} -> {self.new_fpp_gcas}"
