from api.serializers.inventory import ProductCategorySerializer, ProductSerializer, StockMovementSerializer, UnitSerializer
from api.viewsets import TenantModelViewSet
from inventory.models import Product, ProductCategory, StockMovement, Unit


class ProductCategoryViewSet(TenantModelViewSet):
    queryset = ProductCategory.objects.all()
    serializer_class = ProductCategorySerializer
    search_fields = ['name']


class UnitViewSet(TenantModelViewSet):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer


class ProductViewSet(TenantModelViewSet):
    queryset = Product.objects.select_related('category', 'unit')
    serializer_class = ProductSerializer
    search_fields = ['name', 'brand', 'sku', 'serial_code']
    filterset_fields = ['category', 'is_active']


class StockMovementViewSet(TenantModelViewSet):
    queryset = StockMovement.objects.select_related('product')
    serializer_class = StockMovementSerializer
    filterset_fields = ['movement_type', 'product']
