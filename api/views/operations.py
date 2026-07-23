from api.serializers.operations import (
    CashAccountSerializer,
    DailySheetSerializer,
    ExpenseSerializer,
    InstallmentCollectionSerializer,
    InstallmentContractSerializer,
    InstallmentContractWriteSerializer,
    InstallmentTermsSerializer,
    ProfitLossSnapshotSerializer,
)
from api.viewsets import TenantModelViewSet
from installments.models import InstallmentCollection, InstallmentContract, InstallmentTerms
from ledger.models import CashAccount, DailySheet, Expense, ProfitLossSnapshot


class ExpenseViewSet(TenantModelViewSet):
    queryset = Expense.objects.select_related('category', 'staff')
    serializer_class = ExpenseSerializer
    filterset_fields = ['category', 'date']


class CashAccountViewSet(TenantModelViewSet):
    queryset = CashAccount.objects.all()
    serializer_class = CashAccountSerializer


class DailySheetViewSet(TenantModelViewSet):
    queryset = DailySheet.objects.all()
    serializer_class = DailySheetSerializer
    filterset_fields = ['date']


class ProfitLossSnapshotViewSet(TenantModelViewSet):
    queryset = ProfitLossSnapshot.objects.all()
    serializer_class = ProfitLossSnapshotSerializer


class InstallmentContractViewSet(TenantModelViewSet):
    queryset = InstallmentContract.objects.select_related(
        'customer', 'guarantor', 'product_info', 'schedule',
    ).prefetch_related('payments')
    filterset_fields = ['status', 'form_type', 'contract_date']
    search_fields = ['member_no', 'customer__name', 'customer__phone']

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return InstallmentContractWriteSerializer
        return InstallmentContractSerializer


class InstallmentCollectionViewSet(TenantModelViewSet):
    queryset = InstallmentCollection.objects.select_related('contract', 'payment', 'staff')
    serializer_class = InstallmentCollectionSerializer


class InstallmentTermsViewSet(TenantModelViewSet):
    queryset = InstallmentTerms.objects.all()
    serializer_class = InstallmentTermsSerializer
