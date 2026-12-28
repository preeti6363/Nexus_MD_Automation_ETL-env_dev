from django.db import migrations, models


def set_existing_auto_print_labels_false(apps, schema_editor):
    CopyMaterialItem = apps.get_model('copymaterial', 'CopyMaterialItem')
    CopyMaterialItem.objects.filter(auto_print_label__isnull=True).update(auto_print_label=False)


def reverse_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('copymaterial', '0010_copymaterialitem_auto_print_label'),
    ]

    operations = [
        migrations.RunPython(set_existing_auto_print_labels_false, reverse_noop),
        migrations.AlterField(
            model_name='copymaterialitem',
            name='auto_print_label',
            field=models.BooleanField(default=False),
        ),
    ]
