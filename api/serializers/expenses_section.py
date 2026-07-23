from decimal import Decimal

from django.db.models import Sum
from rest_framework import serializers

from api.mixins import TenantModelSerializer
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


def _date_filter(qs, request, date_field='date'):
    date_from = request.query_params.get('date_from')
    date_to = request.query_params.get('date_to')
    if date_from:
        qs = qs.filter(**{f'{date_field}__gte': date_from})
    if date_to:
        qs = qs.filter(**{f'{date_field}__lte': date_to})
    return qs


class ExpenseCategorySerializer(TenantModelSerializer):
    total_expense = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = ExpenseCategory
        fields = '__all__'

    def get_status_display(self, obj):
        return 'সক্রিয়' if obj.is_active else 'নিষ্ক্রিয়'

    def get_total_expense(self, obj):
        request = self.context.get('request')
        qs = obj.expenses.all()
        if request:
            qs = _date_filter(qs, request)
        return qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')


class ExpenseDetailSerializer(TenantModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    staff_name = serializers.CharField(source='staff.name', read_only=True)
    collector_name = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = '__all__'

    def get_collector_name(self, obj):
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.username
        return obj.staff.name if obj.staff_id else '—'


class IncomeExpenseSectorSerializer(TenantModelSerializer):
    total_deposit = serializers.SerializerMethodField()
    total_expense = serializers.SerializerMethodField()
    total_profit = serializers.SerializerMethodField()

    class Meta:
        model = IncomeExpenseSector
        fields = '__all__'

    def _tx_qs(self, obj, tx_type):
        request = self.context.get('request')
        qs = obj.transactions.filter(transaction_type=tx_type)
        if request:
            qs = _date_filter(qs, request)
        return qs

    def get_total_deposit(self, obj):
        return self._tx_qs(obj, IncomeExpenseTransaction.TransactionType.DEPOSIT).aggregate(
            s=Sum('amount')
        )['s'] or Decimal('0')

    def get_total_expense(self, obj):
        return self._tx_qs(obj, IncomeExpenseTransaction.TransactionType.EXPENSE).aggregate(
            s=Sum('amount')
        )['s'] or Decimal('0')

    def get_total_profit(self, obj):
        return self.get_total_deposit(obj) - self.get_total_expense(obj)


class IncomeExpenseTransactionSerializer(TenantModelSerializer):
    sector_name = serializers.CharField(source='sector.name', read_only=True)
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)

    class Meta:
        model = IncomeExpenseTransaction
        fields = '__all__'


class CashDepositCategorySerializer(TenantModelSerializer):
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = CashDepositCategory
        fields = '__all__'

    def get_total_amount(self, obj):
        request = self.context.get('request')
        qs = obj.entries.all()
        if request:
            qs = _date_filter(qs, request)
        return qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')


class CashDepositEntrySerializer(TenantModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = CashDepositEntry
        fields = '__all__'


class OwnerTransactionSerializer(TenantModelSerializer):
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    collector_name = serializers.SerializerMethodField()

    class Meta:
        model = OwnerTransaction
        fields = '__all__'

    def get_collector_name(self, obj):
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.username
        return '—'


class OpeningCashEntrySerializer(TenantModelSerializer):
    class Meta:
        model = OpeningCashEntry
        fields = '__all__'
