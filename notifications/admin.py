from django.contrib import admin

from .models import NotificationSetting, SMSLog, SMSQuota, SMSTemplate


@admin.register(SMSTemplate)
class SMSTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'trigger', 'shop', 'is_active')
    list_filter = ('shop', 'trigger')


@admin.register(SMSLog)
class SMSLogAdmin(admin.ModelAdmin):
    list_display = ('recipient_phone', 'status', 'sent_at', 'cost', 'shop')
    list_filter = ('shop', 'status')


@admin.register(SMSQuota)
class SMSQuotaAdmin(admin.ModelAdmin):
    list_display = ('shop', 'month', 'monthly_limit', 'used_count')


@admin.register(NotificationSetting)
class NotificationSettingAdmin(admin.ModelAdmin):
    list_display = ('shop', 'auto_due_sms', 'low_stock_alert', 'sms_on_sale')
