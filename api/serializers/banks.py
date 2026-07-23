from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from api.mixins import TenantModelSerializer
from ledger.models import BankAccount, BankTransaction


class BankAccountSerializer(TenantModelSerializer):
    display_name = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = BankAccount
        fields = '__all__'
        read_only_fields = ['current_balance']

    def get_display_name(self, obj):
        return f'{obj.account_name} — {obj.bank_name}'

    def get_status_display(self, obj):
        return 'সক্রিয়' if obj.is_active else 'নিষ্ক্রিয়'

    def create(self, validated_data):
        opening = validated_data.get('opening_balance') or Decimal('0')
        validated_data['current_balance'] = opening
        return super().create(validated_data)


class BankTransactionSerializer(TenantModelSerializer):
    account_name = serializers.CharField(source='account.account_name', read_only=True)
    bank_name = serializers.CharField(source='account.bank_name', read_only=True)
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)

    class Meta:
        model = BankTransaction
        fields = '__all__'
        read_only_fields = ['balance_before', 'balance_after']

    def create(self, validated_data):
        account = validated_data['account']
        tx_type = validated_data['transaction_type']
        amount = validated_data['amount']
        balance_before = account.current_balance or Decimal('0')

        with transaction.atomic():
            if BankTransaction.is_credit(tx_type):
                balance_after = balance_before + amount
            else:
                balance_after = max(balance_before - amount, Decimal('0'))

            account.current_balance = balance_after
            account.save(update_fields=['current_balance'])

            validated_data['balance_before'] = balance_before
            validated_data['balance_after'] = balance_after
            return super().create(validated_data)
