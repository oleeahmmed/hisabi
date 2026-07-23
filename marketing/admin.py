from django.contrib import admin

from .models import AdCategory, AdView, Advertisement


@admin.register(AdCategory)
class AdCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ('title', 'shop', 'status', 'published_at', 'category')
    list_filter = ('shop', 'status', 'category')
    search_fields = ('title',)


@admin.register(AdView)
class AdViewAdmin(admin.ModelAdmin):
    list_display = ('ad', 'viewed_at', 'viewer_ip')
