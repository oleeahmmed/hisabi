from django.contrib import admin

from .models import Shop


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ('member_id', 'name', 'proprietor', 'phone', 'paid_until', 'is_active')
    search_fields = ('member_id', 'name', 'proprietor')
    list_filter = ('business_type', 'is_active')
    exclude = ('on_trial',)
