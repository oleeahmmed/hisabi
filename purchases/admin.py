from django.contrib import admin

from .models import (
    Purchase,
    PurchaseLine,
    PurchasePayment,
    PurchaseReturn,
    PurchaseReturnLine,
    SupplierPayment,
)


class PurchaseLineInline(admin.TabularInline):
    model = PurchaseLine
    extra = 1


class PurchasePaymentInline(admin.TabularInline):
    model = PurchasePayment
    extra = 0


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('id', 'invoice_no', 'supplier', 'date', 'payment_type', 'total', 'paid', 'due', 'shop')
    list_filter = ('shop', 'payment_type', 'date')
    inlines = [PurchaseLineInline, PurchasePaymentInline]


@admin.register(PurchaseReturn)
class PurchaseReturnAdmin(admin.ModelAdmin):
    list_display = ('purchase', 'date', 'total', 'shop')


@admin.register(PurchaseReturnLine)
class PurchaseReturnLineAdmin(admin.ModelAdmin):
    list_display = ('purchase_return', 'product', 'qty', 'amount')


@admin.register(SupplierPayment)
class SupplierPaymentAdmin(admin.ModelAdmin):
    list_display = ('supplier', 'date', 'amount', 'shop')
    list_filter = ('shop', 'date')
