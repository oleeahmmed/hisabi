from django.contrib import admin

from core.models import ProjectSettings, StoreSetup


@admin.register(ProjectSettings)
class ProjectSettingsAdmin(admin.ModelAdmin):
    list_display = ('platform_name', 'bkash_merchant_number', 'updated_at')


@admin.register(StoreSetup)
class StoreSetupAdmin(admin.ModelAdmin):
    list_display = ('store_name', 'member_id', 'proprietor', 'phone', 'updated_at')
    search_fields = ('store_name', 'member_id', 'proprietor', 'phone')
