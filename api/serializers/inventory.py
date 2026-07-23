from rest_framework import serializers

from api.mixins import TenantModelSerializer
from inventory.models import (
    Product,
    ProductCategory,
    StockAdjustment,
    StockAdjustmentLine,
    StockAlert,
    StockBatch,
    StockMovement,
    Unit,
)


class ProductCategorySerializer(TenantModelSerializer):
    class Meta:
        model = ProductCategory
        fields = '__all__'


class UnitSerializer(TenantModelSerializer):
    class Meta:
        model = Unit
        fields = '__all__'


class ProductSerializer(TenantModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True, default='')
    unit_name = serializers.CharField(source='unit.name', read_only=True, default='')

    class Meta:
        model = Product
        fields = '__all__'

    def get_extra_kwargs(self):
        kwargs = super().get_extra_kwargs()
        if self.instance is not None:
            kwargs['current_stock'] = {'read_only': True}
        return kwargs

    def _sync_legacy_barcode(self, product):
        """লেগেসি ProductBarcode সক্রিয় রেকর্ড পণ্যের barcode দিয়ে আপডেট/তৈরি।"""
        from inventory.models import ProductBarcode
        code = (product.barcode or '').strip()
        if not code:
            return
        row = ProductBarcode.objects.filter(product=product, is_active=True).order_by('-id').first()
        if row:
            if row.barcode != code:
                row.barcode = code
                row.save(update_fields=['barcode'])
        else:
            ProductBarcode.objects.create(shop=product.shop, product=product, barcode=code, is_active=True)

    def create(self, validated_data):
        opening = validated_data.get('opening_stock', 0)
        product = super().create(validated_data)
        if opening and product.current_stock != opening:
            product.current_stock = opening
            product.save(update_fields=['current_stock'])
        if not (product.barcode or '').strip():
            product.barcode = f'HK{product.pk:08d}'
            product.save(update_fields=['barcode'])
        self._sync_legacy_barcode(product)
        return product

    def update(self, instance, validated_data):
        product = super().update(instance, validated_data)
        self._sync_legacy_barcode(product)
        return product


class StockMovementSerializer(TenantModelSerializer):
    class Meta:
        model = StockMovement
        fields = '__all__'


class StockBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockBatch
        fields = '__all__'


class StockAdjustmentLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockAdjustmentLine
        fields = '__all__'


class StockAdjustmentSerializer(TenantModelSerializer):
    lines = StockAdjustmentLineSerializer(many=True, read_only=True)

    class Meta:
        model = StockAdjustment
        fields = '__all__'


class StockAlertSerializer(TenantModelSerializer):
    class Meta:
        model = StockAlert
        fields = '__all__'
