from django.db import models


class TableColumnSettings(models.Model):
    user_key = models.CharField(max_length=256)
    table_id = models.CharField(max_length=128)
    columns_json = models.JSONField(default=list)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def increment_version(self):
        self.version += 1

    def __str__(self):
        return f"{self.user_key}:{self.table_id} v{self.version}"

    class Meta:
        db_table = 'mda_table_column_settings'
        constraints = [
            models.UniqueConstraint(
                fields=['user_key', 'table_id'],
                name='unique_user_table_settings',
            ),
        ]
        indexes = [
            models.Index(fields=['user_key'], name='idx_tcs_user'),
            models.Index(fields=['table_id'], name='idx_tcs_table'),
        ]
