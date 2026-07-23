from django.contrib import admin

from .models import LoanAccount, LoanDisbursement, LoanRepayment, LoanSchedule


class LoanScheduleInline(admin.TabularInline):
    model = LoanSchedule
    extra = 0


@admin.register(LoanAccount)
class LoanAccountAdmin(admin.ModelAdmin):
    list_display = ('party_type', 'party_id', 'loan_direction', 'principal', 'interest_rate', 'shop', 'is_active')
    list_filter = ('shop', 'loan_direction', 'party_type')
    inlines = [LoanScheduleInline]


@admin.register(LoanDisbursement)
class LoanDisbursementAdmin(admin.ModelAdmin):
    list_display = ('loan', 'date', 'amount')


@admin.register(LoanRepayment)
class LoanRepaymentAdmin(admin.ModelAdmin):
    list_display = ('loan', 'date', 'amount', 'interest_portion', 'principal_portion')
