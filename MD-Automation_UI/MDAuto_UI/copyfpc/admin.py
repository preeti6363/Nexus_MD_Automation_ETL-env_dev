from django.contrib import admin
from .models import CopyFpcItem


class CopyFpcItemAdmin(admin.ModelAdmin):
    list_display = ('title',
                    'new_fpp_gcas',
                    'new_fpp_revision',
                    'is_new_fpp_in_controlled_release',
                    'is_old_fpp_in_controlled_release',
                    'old_fpp_gcas',
                    'old_fpp_revision',
                    'category',
                    'created',
                    'created_by',
                    'ou',
                    'filename')
    list_filter = ('is_new_fpp_in_controlled_release',
                   'is_old_fpp_in_controlled_release',
                   'category',
                   'created',
                   'created_by',
                   'ou')
    search_fields = ('title',
                     'new_fpp_gcas',
                     'old_fpp_gcas',
                     'created_by',
                     'filename')
    date_hierarchy = 'created'
    ordering = ('created',)


admin.site.register(CopyFpcItem, CopyFpcItemAdmin)