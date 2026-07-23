from django.contrib import admin

from .models import (
    CashAccount,
    CashTransaction,
    DailySheet,
    DailySheetEntry,
    Expense,
    ExpenseCategory,
    ProfitLossSnapshot,
)


class DailySheetEntryInline(admin.TabularInline):
    model = DailySheetEntry
    extra = 0


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'shop')
    list_filter = ('shop',)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('date', 'amount', 'category', 'staff', 'shop')
    list_filter = ('shop', 'date', 'category')


@admin.register(CashAccount)
class CashAccountAdmin(admin.ModelAdmin):
    list_display = ('name', 'opening_balance', 'current_balance', 'is_default', 'shop')
    list_filter = ('shop',)


@admin.register(CashTransaction)
class CashTransactionAdmin(admin.ModelAdmin):
    list_display = ('account', 'transaction_type', 'amount', 'date')
    list_filter = ('transaction_type', 'date')


@admin.register(DailySheet)
class DailySheetAdmin(admin.ModelAdmin):
    list_display = ('date', 'opening_cash', 'total_sale', 'total_purchase', 'closing_cash', 'shop')
    list_filter = ('shop', 'date')
    inlines = [DailySheetEntryInline]


@admin.register(ProfitLossSnapshot)
class ProfitLossSnapshotAdmin(admin.ModelAdmin):
    list_display = ('period_start', 'period_end', 'gross_profit', 'net_profit', 'shop')
    list_filter = ('shop',)
