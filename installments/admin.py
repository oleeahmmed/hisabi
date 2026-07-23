from django.contrib import admin

from .models import (
    InstallmentCollection,
    InstallmentContract,
    InstallmentDefaultCharge,
    InstallmentFormTemplate,
    InstallmentOwnershipTransfer,
    InstallmentPayment,
    InstallmentProduct,
    InstallmentSchedule,
    InstallmentSMSReminder,
    InstallmentTerms,
)


class InstallmentProductInline(admin.StackedInline):
    model = InstallmentProduct
    extra = 0


class InstallmentScheduleInline(admin.StackedInline):
    model = InstallmentSchedule
    extra = 0


class InstallmentPaymentInline(admin.TabularInline):
    model = InstallmentPayment
    extra = 0
    fields = ('installment_no', 'due_date', 'due_amount', 'paid_amount', 'status')


@admin.register(InstallmentFormTemplate)
class InstallmentFormTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'template_type', 'shop', 'is_default')
    list_filter = ('shop', 'template_type')


@admin.register(InstallmentTerms)
class InstallmentTermsAdmin(admin.ModelAdmin):
    list_display = ('shop', 'is_default')


@admin.register(InstallmentContract)
class InstallmentContractAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'member_no', 'form_type', 'contract_date', 'status', 'shop')
    list_filter = ('shop', 'status', 'form_type', 'contract_date')
    search_fields = ('member_no', 'customer__name', 'customer__phone')
    inlines = [InstallmentProductInline, InstallmentScheduleInline, InstallmentPaymentInline]


@admin.register(InstallmentCollection)
class InstallmentCollectionAdmin(admin.ModelAdmin):
    list_display = ('contract', 'payment', 'amount', 'date', 'receipt_no', 'staff')
    list_filter = ('shop', 'date')


@admin.register(InstallmentDefaultCharge)
class InstallmentDefaultChargeAdmin(admin.ModelAdmin):
    list_display = ('payment', 'charge_percent', 'charge_amount', 'applied_date')


@admin.register(InstallmentSMSReminder)
class InstallmentSMSReminderAdmin(admin.ModelAdmin):
    list_display = ('contract', 'sent_at', 'status')


@admin.register(InstallmentOwnershipTransfer)
class InstallmentOwnershipTransferAdmin(admin.ModelAdmin):
    list_display = ('contract', 'transfer_date')
