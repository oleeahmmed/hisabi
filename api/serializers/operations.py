from rest_framework import serializers

from api.mixins import TenantModelSerializer
from installments.models import (
    InstallmentCollection,
    InstallmentContract,
    InstallmentFormTemplate,
    InstallmentPayment,
    InstallmentProduct,
    InstallmentSchedule,
    InstallmentTerms,
)
from ledger.models import CashAccount, DailySheet, Expense, ExpenseCategory, ProfitLossSnapshot


class ExpenseCategorySerializer(TenantModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = '__all__'


class ExpenseSerializer(TenantModelSerializer):
    class Meta:
        model = Expense
        fields = '__all__'


class CashAccountSerializer(TenantModelSerializer):
    class Meta:
        model = CashAccount
        fields = '__all__'


class DailySheetSerializer(TenantModelSerializer):
    class Meta:
        model = DailySheet
        fields = '__all__'


class ProfitLossSnapshotSerializer(TenantModelSerializer):
    class Meta:
        model = ProfitLossSnapshot
        fields = '__all__'


class InstallmentProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstallmentProduct
        fields = '__all__'


class InstallmentScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstallmentSchedule
        fields = '__all__'


class InstallmentPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstallmentPayment
        fields = '__all__'


class InstallmentContractSerializer(TenantModelSerializer):
    product_info = InstallmentProductSerializer(read_only=True)
    schedule = InstallmentScheduleSerializer(read_only=True)
    payments = InstallmentPaymentSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)

    class Meta:
        model = InstallmentContract
        fields = '__all__'


class InstallmentContractWriteSerializer(TenantModelSerializer):
    """Create contract with nested product + schedule (masum_telecom4 fields)."""

    product_name = serializers.CharField(write_only=True, required=False)
    brand_model = serializers.CharField(write_only=True, required=False)
    serial_code = serializers.CharField(write_only=True, required=False)
    color_warranty = serializers.CharField(write_only=True, required=False)
    total_price = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    down_payment = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    due_amount = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    installment_count = serializers.IntegerField(write_only=True, required=False)
    installment_amount = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    first_date = serializers.DateField(write_only=True, required=False)
    last_date = serializers.DateField(write_only=True, required=False)

    class Meta:
        model = InstallmentContract
        fields = '__all__'

    def create(self, validated_data):
        product_fields = {}
        for key in ('product_name', 'brand_model', 'serial_code', 'color_warranty'):
            if key in validated_data:
                product_fields[key] = validated_data.pop(key)
        schedule_fields = {}
        for key in ('total_price', 'down_payment', 'due_amount', 'installment_count',
                    'installment_amount', 'first_date', 'last_date'):
            if key in validated_data:
                schedule_fields[key] = validated_data.pop(key)

        contract = super().create(validated_data)
        if product_fields:
            InstallmentProduct.objects.create(contract=contract, **product_fields)
        if schedule_fields:
            InstallmentSchedule.objects.create(contract=contract, **schedule_fields)
        return contract


class InstallmentCollectionSerializer(TenantModelSerializer):
    class Meta:
        model = InstallmentCollection
        fields = '__all__'


class InstallmentTermsSerializer(TenantModelSerializer):
    class Meta:
        model = InstallmentTerms
        fields = '__all__'


class InstallmentFormTemplateSerializer(TenantModelSerializer):
    class Meta:
        model = InstallmentFormTemplate
        fields = '__all__'
