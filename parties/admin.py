from django.contrib import admin

from .models import Customer, Guarantor, PartyContact, PartyLedger, Staff, Supplier


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'member_no', 'shop', 'current_due', 'is_active')
    search_fields = ('name', 'phone', 'nid', 'member_no')
    list_filter = ('shop', 'is_active')


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'shop', 'current_balance', 'is_active')
    search_fields = ('name', 'phone')
    list_filter = ('shop',)


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'designation', 'shop', 'commission_rate', 'is_active')
    search_fields = ('name', 'phone')
    list_filter = ('shop',)


@admin.register(Guarantor)
class GuarantorAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'relation', 'shop')
    search_fields = ('name', 'phone')
    list_filter = ('shop',)


@admin.register(PartyLedger)
class PartyLedgerAdmin(admin.ModelAdmin):
    list_display = ('party_type', 'party_id', 'date', 'debit', 'credit', 'balance', 'shop')
    list_filter = ('party_type', 'shop', 'date')


@admin.register(PartyContact)
class PartyContactAdmin(admin.ModelAdmin):
    list_display = ('party_type', 'party_id', 'contact_type', 'value', 'is_primary')
