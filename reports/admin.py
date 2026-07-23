from django.contrib import admin

from .models import AuditLog, ReportExport, StaffReportMetric


@admin.register(ReportExport)
class ReportExportAdmin(admin.ModelAdmin):
    list_display = ('report_type', 'export_format', 'shop', 'generated_at')
    list_filter = ('shop', 'report_type', 'export_format')


@admin.register(StaffReportMetric)
class StaffReportMetricAdmin(admin.ModelAdmin):
    list_display = ('staff', 'date', 'sales_total', 'collection_total', 'shop')
    list_filter = ('shop', 'date')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'model_name', 'object_id', 'user', 'shop', 'timestamp')
    list_filter = ('shop', 'action', 'model_name')
