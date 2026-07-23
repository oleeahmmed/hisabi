from django.db.models import Sum
from rest_framework.decorators import action
from rest_framework.response import Response

from api.serializers.parties import (
    CustomerSerializer,
    GuarantorSerializer,
    StaffSerializer,
    SupplierSerializer,
)
from api.viewsets import TenantModelViewSet
from parties.models import Customer, Guarantor, Staff, Supplier


class CustomerViewSet(TenantModelViewSet):
    queryset = Customer.objects.select_related('area')
    serializer_class = CustomerSerializer
    search_fields = ['name', 'phone', 'nid', 'member_no', 'address']
    filterset_fields = ['is_active', 'area']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get('has_due') == 'true':
            qs = qs.filter(current_due__gt=0)
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(registered_date__gte=date_from)
        if date_to:
            qs = qs.filter(registered_date__lte=date_to)
        return qs

    @action(detail=False, methods=['get'])
    def due_summary(self, request):
        qs = self.get_queryset().filter(current_due__gt=0)
        total = qs.aggregate(s=Sum('current_due'))['s'] or 0
        count = qs.count()
        return Response({'total_due': total, 'customer_count': count})


class SupplierViewSet(TenantModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    search_fields = ['name', 'phone', 'address']
    filterset_fields = ['is_active']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(registered_date__gte=date_from)
        if date_to:
            qs = qs.filter(registered_date__lte=date_to)
        return qs


class StaffViewSet(TenantModelViewSet):
    queryset = Staff.objects.all()
    serializer_class = StaffSerializer
    search_fields = ['name', 'phone']


class GuarantorViewSet(TenantModelViewSet):
    queryset = Guarantor.objects.all()
    serializer_class = GuarantorSerializer
    search_fields = ['name', 'phone']
