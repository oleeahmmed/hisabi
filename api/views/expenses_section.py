from decimal import Decimal

from django.db.models import Sum
from rest_framework.decorators import action
from rest_framework.response import Response

from api.serializers.expenses_section import (
    CashDepositCategorySerializer,
    CashDepositEntrySerializer,
    ExpenseCategorySerializer,
    ExpenseDetailSerializer,
    IncomeExpenseSectorSerializer,
    IncomeExpenseTransactionSerializer,
    OpeningCashEntrySerializer,
    OwnerTransactionSerializer,
)
from api.viewsets import TenantModelViewSet
from ledger.models import (
    CashDepositCategory,
    CashDepositEntry,
    Expense,
    ExpenseCategory,
    IncomeExpenseSector,
    IncomeExpenseTransaction,
    OpeningCashEntry,
    OwnerTransaction,
)


class _DateFilterMixin:
    date_field = 'date'

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(**{f'{self.date_field}__gte': date_from})
        if date_to:
            qs = qs.filter(**{f'{self.date_field}__lte': date_to})
        return qs


class ExpenseCategoryViewSet(TenantModelViewSet):
    queryset = ExpenseCategory.objects.all()
    serializer_class = ExpenseCategorySerializer
    search_fields = ['name']
    filterset_fields = ['is_active']

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.query_params.get('status')
        if status == 'active':
            qs = qs.filter(is_active=True)
        elif status == 'inactive':
            qs = qs.filter(is_active=False)
        return qs

    @action(detail=False, methods=['get'])
    def totals(self, request):
        qs = self.filter_queryset(self.get_queryset())
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        expense_qs = Expense.objects.filter(category__in=qs)
        if date_from:
            expense_qs = expense_qs.filter(date__gte=date_from)
        if date_to:
            expense_qs = expense_qs.filter(date__lte=date_to)
        total = expense_qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({'total_expense': total, 'count': qs.count()})


class ExpenseRecordViewSet(_DateFilterMixin, TenantModelViewSet):
    queryset = Expense.objects.select_related('category', 'staff', 'created_by')
    serializer_class = ExpenseDetailSerializer
    filterset_fields = ['category', 'date', 'staff']
    search_fields = ['description', 'category__name', 'staff__name']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get('staff_only') == 'true':
            qs = qs.filter(staff__isnull=False)
        return qs

    @action(detail=False, methods=['get'])
    def report_summary(self, request):
        qs = self.filter_queryset(self.get_queryset())
        total = qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({'total_expense': total, 'count': qs.count()})

    @action(detail=False, methods=['get'])
    def salary_report(self, request):
        qs = self.filter_queryset(self.get_queryset())
        staff_id = request.query_params.get('staff')
        if staff_id and staff_id != 'all':
            qs = qs.filter(staff_id=staff_id)
        total = qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({'total_salary': total, 'count': qs.count()})


class IncomeExpenseSectorViewSet(TenantModelViewSet):
    queryset = IncomeExpenseSector.objects.all()
    serializer_class = IncomeExpenseSectorSerializer
    search_fields = ['name']

    @action(detail=False, methods=['get'])
    def totals(self, request):
        qs = self.filter_queryset(self.get_queryset())
        tx_qs = IncomeExpenseTransaction.objects.filter(sector__in=qs)
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        if date_from:
            tx_qs = tx_qs.filter(date__gte=date_from)
        if date_to:
            tx_qs = tx_qs.filter(date__lte=date_to)
        deposit = tx_qs.filter(
            transaction_type=IncomeExpenseTransaction.TransactionType.DEPOSIT
        ).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        expense = tx_qs.filter(
            transaction_type=IncomeExpenseTransaction.TransactionType.EXPENSE
        ).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({
            'total_deposit': deposit,
            'total_expense': expense,
            'total_profit': deposit - expense,
        })


class IncomeExpenseTransactionViewSet(_DateFilterMixin, TenantModelViewSet):
    queryset = IncomeExpenseTransaction.objects.select_related('sector')
    serializer_class = IncomeExpenseTransactionSerializer
    filterset_fields = ['sector', 'transaction_type', 'date']
    search_fields = ['description', 'sector__name']


class CashDepositCategoryViewSet(TenantModelViewSet):
    queryset = CashDepositCategory.objects.all()
    serializer_class = CashDepositCategorySerializer
    search_fields = ['name']


class CashDepositEntryViewSet(_DateFilterMixin, TenantModelViewSet):
    queryset = CashDepositEntry.objects.select_related('category')
    serializer_class = CashDepositEntrySerializer
    filterset_fields = ['category', 'date']
    search_fields = ['description', 'category__name']


class OwnerTransactionViewSet(_DateFilterMixin, TenantModelViewSet):
    queryset = OwnerTransaction.objects.select_related('created_by')
    serializer_class = OwnerTransactionSerializer
    filterset_fields = ['transaction_type', 'date']
    search_fields = ['description']

    def get_queryset(self):
        qs = super().get_queryset()
        tx_type = self.request.query_params.get('type')
        if tx_type in ('withdrawal', 'deposit'):
            qs = qs.filter(transaction_type=tx_type)
        return qs

    @action(detail=False, methods=['get'])
    def report_summary(self, request):
        qs = self.filter_queryset(self.get_queryset())
        withdrawal = qs.filter(
            transaction_type=OwnerTransaction.TransactionType.WITHDRAWAL
        ).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        deposit = qs.filter(
            transaction_type=OwnerTransaction.TransactionType.DEPOSIT
        ).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({
            'total_withdrawal': withdrawal,
            'total_deposit': deposit,
            'count': qs.count(),
        })


class OpeningCashEntryViewSet(_DateFilterMixin, TenantModelViewSet):
    queryset = OpeningCashEntry.objects.all()
    serializer_class = OpeningCashEntrySerializer
    search_fields = ['description']

    @action(detail=False, methods=['get'])
    def total_summary(self, request):
        qs = self.filter_queryset(self.get_queryset())
        total = qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({'total_amount': total, 'count': qs.count()})
