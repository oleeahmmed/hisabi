from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from api.mixins import TenantModelSerializer
from ledger.models import AdvanceFeeType, AdvanceTransaction


class AdvanceFeeTypeSerializer(TenantModelSerializer):
    class Meta:
        model = AdvanceFeeType
        fields = '__all__'


class AdvanceTransactionSerializer(TenantModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    customer_phone = serializers.CharField(source='customer.phone', read_only=True)
    area_name = serializers.CharField(source='area.name', read_only=True, default='')
    fee_type_name = serializers.CharField(source='fee_type.name', read_only=True, default='')
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)

    class Meta:
        model = AdvanceTransaction
        fields = '__all__'
        read_only_fields = ['balance_before', 'balance_after']

    def create(self, validated_data):
        customer = validated_data['customer']
        tx_type = validated_data['transaction_type']
        amount = validated_data['amount']
        balance_before = customer.advance_balance or Decimal('0')

        with transaction.atomic():
            if tx_type == AdvanceTransaction.TransactionType.COLLECTION:
                balance_after = balance_before + amount
                customer.advance_balance = balance_after
                customer.save(update_fields=['advance_balance'])
            elif tx_type == AdvanceTransaction.TransactionType.WITHDRAWAL:
                balance_after = max(balance_before - amount, Decimal('0'))
                customer.advance_balance = balance_after
                customer.save(update_fields=['advance_balance'])
            else:
                balance_after = balance_before

            if not validated_data.get('area') and customer.area_id:
                validated_data['area'] = customer.area

            validated_data['balance_before'] = balance_before
            validated_data['balance_after'] = balance_after
            return super().create(validated_data)
