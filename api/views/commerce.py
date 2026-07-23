from api.serializers.commerce import (
    DueCollectionSerializer,
    ProductSampleSerializer,
    PurchaseReturnSerializer,
    PurchaseSerializer,
    SaleReturnSerializer,
    SaleSerializer,
    SupplierPaymentSerializer,
)
from api.viewsets import TenantModelViewSet
from purchases.models import Purchase, PurchaseReturn, SupplierPayment
from sales.models import DueCollection, ProductSample, Sale, SaleReturn


class PurchaseViewSet(TenantModelViewSet):
    queryset = Purchase.objects.select_related('supplier').prefetch_related('lines', 'payments')
    serializer_class = PurchaseSerializer
    filterset_fields = ['payment_type', 'supplier', 'date']
    search_fields = ['invoice_no', 'supplier__name', 'note']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get('has_due') == 'true':
            qs = qs.filter(due__gt=0)
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs


class PurchaseReturnViewSet(TenantModelViewSet):
    queryset = PurchaseReturn.objects.select_related('purchase').prefetch_related('lines')
    serializer_class = PurchaseReturnSerializer
    filterset_fields = ['date', 'purchase']
    search_fields = ['reason', 'purchase__invoice_no']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs


class SaleViewSet(TenantModelViewSet):
    queryset = Sale.objects.select_related('customer').prefetch_related('lines', 'payments')
    serializer_class = SaleSerializer
    filterset_fields = ['payment_type', 'customer', 'date']
    search_fields = ['invoice_no', 'customer__name', 'customer__phone', 'note']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get('has_due') == 'true':
            qs = qs.filter(due__gt=0)
        if self.request.query_params.get('credit_only') == 'true':
            qs = qs.filter(payment_type='credit')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs


class SaleReturnViewSet(TenantModelViewSet):
    queryset = SaleReturn.objects.select_related('sale').prefetch_related('lines')
    serializer_class = SaleReturnSerializer
    filterset_fields = ['date', 'sale']
    search_fields = ['reason', 'sale__invoice_no']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs


class DueCollectionViewSet(TenantModelViewSet):
    queryset = DueCollection.objects.select_related('customer', 'staff')
    serializer_class = DueCollectionSerializer
    filterset_fields = ['customer', 'date']


class ProductSampleViewSet(TenantModelViewSet):
    queryset = ProductSample.objects.select_related('customer', 'product')
    serializer_class = ProductSampleSerializer
    filterset_fields = ['date', 'customer', 'product']
    search_fields = ['product__name', 'customer__name', 'note']


class SupplierPaymentViewSet(TenantModelViewSet):
    queryset = SupplierPayment.objects.select_related('supplier')
    serializer_class = SupplierPaymentSerializer
