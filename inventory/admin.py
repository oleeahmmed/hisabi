from django.contrib import admin

from .models import (
    Product,
    ProductCategory,
    StockAdjustment,
    StockAdjustmentLine,
    StockAlert,
    StockBatch,
    StockMovement,
    Unit,
)


class StockAdjustmentLineInline(admin.TabularInline):
    model = StockAdjustmentLine
    extra = 1


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'shop', 'parent')
    list_filter = ('shop',)


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'shop')
    list_filter = ('shop',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand', 'sku', 'shop', 'sale_price', 'current_stock', 'is_active')
    search_fields = ('name', 'brand', 'sku', 'serial_code')
    list_filter = ('shop', 'category', 'is_active')


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('product', 'movement_type', 'qty', 'date', 'shop')
    list_filter = ('movement_type', 'shop', 'date')


@admin.register(StockBatch)
class StockBatchAdmin(admin.ModelAdmin):
    list_display = ('product', 'batch_no', 'expiry_date', 'qty')


@admin.register(StockAdjustment)
class StockAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('date', 'shop', 'approved_by')
    inlines = [StockAdjustmentLineInline]


@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = ('product', 'threshold', 'notified_at', 'is_resolved', 'shop')
    list_filter = ('is_resolved', 'shop')
