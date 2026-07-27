from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='TableColumnSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('user_key', models.CharField(max_length=256)),
                ('table_id', models.CharField(max_length=128)),
                ('columns_json', models.JSONField(default=list)),
                ('version', models.PositiveIntegerField(default=1)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'mda_table_column_settings',
                'indexes': [
                    models.Index(fields=['user_key'], name='idx_tcs_user'),
                    models.Index(fields=['table_id'], name='idx_tcs_table'),
                ],
                'constraints': [
                    models.UniqueConstraint(fields=('user_key', 'table_id'), name='unique_user_table_settings'),
                ],
            },
        ),
    ]
