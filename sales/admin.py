from django.contrib import admin

from .models import (
    CreditSaleLedger,
    DueCollection,
    Sale,
    SaleLine,
    SalePayment,
    SaleReturn,
    SaleReturnLine,
)


class SaleLineInline(admin.TabularInline):
    model = SaleLine
    extra = 1


class SalePaymentInline(admin.TabularInline):
    model = SalePayment
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id', 'invoice_no', 'customer', 'date', 'payment_type', 'total', 'paid', 'due', 'shop')
    list_filter = ('shop', 'payment_type', 'date')
    inlines = [SaleLineInline, SalePaymentInline]


@admin.register(SaleReturn)
class SaleReturnAdmin(admin.ModelAdmin):
    list_display = ('sale', 'date', 'total', 'shop')


@admin.register(SaleReturnLine)
class SaleReturnLineAdmin(admin.ModelAdmin):
    list_display = ('sale_return', 'product', 'qty', 'amount')


@admin.register(DueCollection)
class DueCollectionAdmin(admin.ModelAdmin):
    list_display = ('customer', 'date', 'amount', 'staff', 'sms_sent', 'shop')
    list_filter = ('shop', 'date', 'sms_sent')


@admin.register(CreditSaleLedger)
class CreditSaleLedgerAdmin(admin.ModelAdmin):
    list_display = ('customer', 'sale', 'due_amount', 'collected', 'remaining', 'shop')
    list_filter = ('shop',)
