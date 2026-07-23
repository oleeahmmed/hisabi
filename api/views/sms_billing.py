import math
from decimal import Decimal

from django.db import transaction
from django.db.models import F
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import ShopSubscription
from api.mixins import TenantModelSerializer
from api.permissions import HasAPIPermission, IsShopOwner, IsTenantMember
from api.viewsets import TenantModelViewSet
from core.models import ProjectSettings
from notifications.models import SMSBroadcastRequest, SMSPurchaseRecord, SMSWallet


class SMSWalletSerializer(TenantModelSerializer):
    class Meta:
        model = SMSWallet
        fields = '__all__'


class SMSPurchaseRecordSerializer(TenantModelSerializer):
    class Meta:
        model = SMSPurchaseRecord
        fields = '__all__'


class SMSBroadcastRequestSerializer(TenantModelSerializer):
    class Meta:
        model = SMSBroadcastRequest
        fields = '__all__'

    def validate(self, attrs):
        attrs = super().validate(attrs)
        request = self.context.get('request')
        tenant = getattr(request, 'tenant', None)
        if tenant:
            wallet, _ = SMSWallet.objects.get_or_create(shop=tenant, defaults={'balance': 0})
            msg = attrs.get('message', '')
            parts = max(1, math.ceil(len(msg) / 59))
            if wallet.balance < parts:
                raise serializers.ValidationError({
                    'message': f'SMS ব্যালেন্স অপর্যাপ্ত। প্রয়োজন {parts}, আছে {wallet.balance}।',
                })
        return attrs

    def create(self, validated_data):
        msg = validated_data.get('message', '')
        parts = max(1, math.ceil(len(msg) / 59))
        validated_data['char_count'] = len(msg)
        validated_data['sms_parts'] = parts
        return super().create(validated_data)


class SMSWalletViewSet(TenantModelViewSet):
    queryset = SMSWallet.objects.all()
    serializer_class = SMSWalletSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    @action(detail=False, methods=['get'])
    def balance(self, request):
        tenant = request.tenant
        wallet, _ = SMSWallet.objects.get_or_create(shop=tenant, defaults={'balance': 0})
        return Response({'balance': wallet.balance})

    @action(detail=False, methods=['post'], permission_classes=[IsTenantMember, IsShopOwner])
    def purchase(self, request):
        """লেগ্যাসি — এখন wallet/buy-sms ব্যবহার করুন।"""
        return Response(
            {
                'detail': 'SMS এখন ক্রেডিট থেকে কিনতে হবে। /subscriptions/?tab=sms ব্যবহার করুন।',
                'redirect': '/subscriptions/?tab=sms',
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class SMSBroadcastRequestViewSet(TenantModelViewSet):
    queryset = SMSBroadcastRequest.objects.all()
    serializer_class = SMSBroadcastRequestSerializer
    search_fields = ['message']

    @transaction.atomic
    def perform_create(self, serializer):
        tenant = getattr(self.request, 'tenant', None)
        wallet = None
        if tenant:
            wallet, _ = SMSWallet.objects.select_for_update().get_or_create(
                shop=tenant, defaults={'balance': 0},
            )
        instance = serializer.save(
            shop=tenant,
            created_by=self.request.user if self.request.user.is_authenticated else None,
        )
        if wallet and instance.sms_parts:
            wallet.balance = F('balance') - instance.sms_parts
            wallet.save(update_fields=['balance'])


class BillSummaryView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'billing'

    def get(self, request):
        tenant = request.tenant
        cfg = ProjectSettings.load()
        sub = ShopSubscription.objects.filter(shop=tenant).order_by('-start_date').first()
        due_amount = cfg.default_subscription_amount
        if sub and sub.plan_id:
            due_amount = sub.plan.price_monthly
        last_paid = sub.start_date if sub and sub.payment_status == 'paid' else None
        next_due = sub.end_date if sub else None
        return Response({
            'member_id': tenant.member_id,
            'customer_cid': f'P{tenant.member_id}' if not str(tenant.member_id).startswith('P') else tenant.member_id,
            'due_amount': due_amount,
            'merchant_number': cfg.bkash_merchant_number,
            'last_paid_amount': due_amount if last_paid else Decimal('0'),
            'last_paid_date': last_paid,
            'next_due_date': next_due,
            'paid_until': tenant.paid_until,
        })
