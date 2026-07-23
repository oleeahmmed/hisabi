from django.contrib import admin

from .models import (
    AcademicYear,
    ClassBatch,
    FeeHead,
    FeeInvoice,
    FeePayment,
    Institution,
    Student,
)


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ('name', 'institution_type', 'phone', 'shop')
    list_filter = ('shop', 'institution_type')


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ('name', 'institution', 'start_date', 'end_date', 'is_current')
    list_filter = ('institution', 'is_current')


@admin.register(ClassBatch)
class ClassBatchAdmin(admin.ModelAdmin):
    list_display = ('name', 'institution', 'year', 'fee_amount')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('roll_no', 'name', 'institution', 'class_batch', 'is_active')
    search_fields = ('name', 'roll_no', 'phone')
    list_filter = ('institution', 'is_active')


@admin.register(FeeHead)
class FeeHeadAdmin(admin.ModelAdmin):
    list_display = ('name', 'institution', 'default_amount')


@admin.register(FeeInvoice)
class FeeInvoiceAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'total', 'paid', 'due')
    list_filter = ('date',)


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'date', 'amount', 'method', 'receipt_no')
