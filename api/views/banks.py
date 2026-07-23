from decimal import Decimal

from django.db.models import Sum
from rest_framework.decorators import action
from rest_framework.response import Response

from api.serializers.banks import BankAccountSerializer, BankTransactionSerializer
from api.viewsets import TenantModelViewSet
from ledger.models import BankAccount, BankTransaction


class BankAccountViewSet(TenantModelViewSet):
    queryset = BankAccount.objects.all()
    serializer_class = BankAccountSerializer
    filterset_fields = ['is_active', 'bank_name']
    search_fields = ['bank_name', 'branch_name', 'account_name', 'account_number']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get('active_only') == 'true':
            qs = qs.filter(is_active=True)
        return qs


class BankTransactionViewSet(TenantModelViewSet):
    queryset = BankTransaction.objects.select_related('account')
    serializer_class = BankTransactionSerializer
    filterset_fields = ['date', 'account', 'transaction_type']
    search_fields = ['account__account_name', 'account__bank_name', 'description']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs

    @action(detail=False, methods=['get'])
    def total_summary(self, request):
        qs = self.filter_queryset(self.get_queryset())
        total = qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({'total_amount': total, 'count': qs.count()})
