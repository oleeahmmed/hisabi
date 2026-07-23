from decimal import Decimal

from django.db.models import Sum
from rest_framework.decorators import action
from rest_framework.response import Response

from api.serializers.advances import AdvanceFeeTypeSerializer, AdvanceTransactionSerializer
from api.viewsets import TenantModelViewSet
from ledger.models import AdvanceFeeType, AdvanceTransaction


class AdvanceTransactionViewSet(TenantModelViewSet):
    queryset = AdvanceTransaction.objects.select_related(
        'customer', 'customer__area', 'area', 'fee_type',
    )
    serializer_class = AdvanceTransactionSerializer
    filterset_fields = ['date', 'customer', 'area', 'transaction_type', 'fee_type']
    search_fields = ['customer__name', 'customer__phone', 'description']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        tx_type = self.request.query_params.get('type')
        if tx_type == 'collection':
            qs = qs.filter(transaction_type=AdvanceTransaction.TransactionType.COLLECTION)
        elif tx_type == 'fee':
            qs = qs.filter(
                transaction_type__in=[
                    AdvanceTransaction.TransactionType.ADMISSION_FEE,
                    AdvanceTransaction.TransactionType.DISTRIBUTION_FEE,
                ]
            )
        area = self.request.query_params.get('area')
        if area and area != 'all':
            qs = qs.filter(area_id=area)
        return qs

    @action(detail=False, methods=['get'])
    def report_summary(self, request):
        qs = self.filter_queryset(self.get_queryset())
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        area = request.query_params.get('area')
        if area and area != 'all':
            qs = qs.filter(area_id=area)

        def _sum(t):
            return qs.filter(transaction_type=t).aggregate(s=Sum('amount'))['s'] or Decimal('0')

        total_collection = _sum(AdvanceTransaction.TransactionType.COLLECTION)
        total_withdrawal = _sum(AdvanceTransaction.TransactionType.WITHDRAWAL)
        total_admission = _sum(AdvanceTransaction.TransactionType.ADMISSION_FEE)
        total_distribution = _sum(AdvanceTransaction.TransactionType.DISTRIBUTION_FEE)
        total_cash = total_collection + total_admission + total_distribution - total_withdrawal

        return Response({
            'total_collection': total_collection,
            'total_withdrawal': total_withdrawal,
            'total_admission_fee': total_admission,
            'total_distribution_fee': total_distribution,
            'total_cash': total_cash,
            'count': qs.count(),
        })


class AdvanceFeeTypeViewSet(TenantModelViewSet):
    queryset = AdvanceFeeType.objects.filter(is_active=True)
    serializer_class = AdvanceFeeTypeSerializer
    search_fields = ['name']
