from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from api.mixins import TenantModelSerializer
from api.viewsets import TenantModelViewSet
from loans.models import CreditGiven, Debtor, Lender, LoanReceived


class LenderSerializer(TenantModelSerializer):
    class Meta:
        model = Lender
        fields = '__all__'
        read_only_fields = ['current_balance']

    def create(self, validated_data):
        opening = validated_data.get('opening_balance') or Decimal('0')
        validated_data['current_balance'] = opening
        return super().create(validated_data)


class LoanReceivedSerializer(TenantModelSerializer):
    lender_name = serializers.CharField(source='lender.name', read_only=True)
    lender_phone = serializers.CharField(source='lender.phone', read_only=True)

    class Meta:
        model = LoanReceived
        fields = '__all__'
        read_only_fields = ['balance_before', 'balance_after']

    def create(self, validated_data):
        lender = validated_data['lender']
        amount = validated_data['amount']
        balance_before = lender.current_balance or Decimal('0')
        balance_after = balance_before + amount
        with transaction.atomic():
            lender.current_balance = balance_after
            lender.save(update_fields=['current_balance'])
            validated_data['balance_before'] = balance_before
            validated_data['balance_after'] = balance_after
            return super().create(validated_data)


class DebtorSerializer(TenantModelSerializer):
    class Meta:
        model = Debtor
        fields = '__all__'
        read_only_fields = ['current_balance']

    def create(self, validated_data):
        opening = validated_data.get('opening_balance') or Decimal('0')
        validated_data['current_balance'] = opening
        return super().create(validated_data)


class CreditGivenSerializer(TenantModelSerializer):
    debtor_name = serializers.CharField(source='debtor.name', read_only=True)
    debtor_phone = serializers.CharField(source='debtor.phone', read_only=True)

    class Meta:
        model = CreditGiven
        fields = '__all__'
        read_only_fields = ['balance_before', 'balance_after']

    def create(self, validated_data):
        debtor = validated_data['debtor']
        amount = validated_data['amount']
        balance_before = debtor.current_balance or Decimal('0')
        balance_after = balance_before + amount
        with transaction.atomic():
            debtor.current_balance = balance_after
            debtor.save(update_fields=['current_balance'])
            validated_data['balance_before'] = balance_before
            validated_data['balance_after'] = balance_after
            return super().create(validated_data)


class LenderViewSet(TenantModelViewSet):
    queryset = Lender.objects.all()
    serializer_class = LenderSerializer
    search_fields = ['name', 'phone']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(registered_date__gte=date_from)
        if date_to:
            qs = qs.filter(registered_date__lte=date_to)
        return qs

    @action(detail=False, methods=['get'])
    def total_summary(self, request):
        total = Lender.objects.filter(shop=request.tenant, is_active=True).aggregate(
            s=Sum('current_balance'),
        )['s'] or Decimal('0')
        return Response({'total_loan': total})


class LoanReceivedViewSet(TenantModelViewSet):
    queryset = LoanReceived.objects.select_related('lender')
    serializer_class = LoanReceivedSerializer
    filterset_fields = ['date', 'lender']
    search_fields = ['lender__name', 'description']


class DebtorViewSet(TenantModelViewSet):
    queryset = Debtor.objects.all()
    serializer_class = DebtorSerializer
    search_fields = ['name', 'phone']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(registered_date__gte=date_from)
        if date_to:
            qs = qs.filter(registered_date__lte=date_to)
        return qs

    @action(detail=False, methods=['get'])
    def total_summary(self, request):
        total = Debtor.objects.filter(shop=request.tenant, is_active=True).aggregate(
            s=Sum('current_balance'),
        )['s'] or Decimal('0')
        return Response({'total_credit': total})


class CreditGivenViewSet(TenantModelViewSet):
    queryset = CreditGiven.objects.select_related('debtor')
    serializer_class = CreditGivenSerializer
    filterset_fields = ['date', 'debtor']
    search_fields = ['debtor__name', 'description']
