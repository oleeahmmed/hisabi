from django.contrib import admin

from .models import (
    SomitiCollection,
    SomitiDeposit,
    SomitiLoan,
    SomitiLoanRepayment,
    SomitiMember,
    SomitiProfile,
    SomitiShare,
    SomitiWithdrawal,
)


@admin.register(SomitiProfile)
class SomitiProfileAdmin(admin.ModelAdmin):
    list_display = ('name', 'registration_no', 'established_date', 'shop')
    list_filter = ('shop',)


@admin.register(SomitiMember)
class SomitiMemberAdmin(admin.ModelAdmin):
    list_display = ('member_no', 'name', 'phone', 'somiti', 'status', 'join_date')
    list_filter = ('somiti', 'status')
    search_fields = ('name', 'member_no', 'phone')


@admin.register(SomitiShare)
class SomitiShareAdmin(admin.ModelAdmin):
    list_display = ('member', 'share_count', 'share_value')


@admin.register(SomitiDeposit)
class SomitiDepositAdmin(admin.ModelAdmin):
    list_display = ('member', 'date', 'amount', 'deposit_type')


@admin.register(SomitiWithdrawal)
class SomitiWithdrawalAdmin(admin.ModelAdmin):
    list_display = ('member', 'date', 'amount', 'approved_by')


@admin.register(SomitiLoan)
class SomitiLoanAdmin(admin.ModelAdmin):
    list_display = ('member', 'principal', 'interest_rate', 'start_date', 'status')


@admin.register(SomitiLoanRepayment)
class SomitiLoanRepaymentAdmin(admin.ModelAdmin):
    list_display = ('loan', 'date', 'principal_paid', 'interest_paid')


@admin.register(SomitiCollection)
class SomitiCollectionAdmin(admin.ModelAdmin):
    list_display = ('somiti', 'date', 'total_collected', 'collected_by', 'shop')
