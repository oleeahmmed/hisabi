"""ক্রেডিট ওয়ালেট API — টপআপ (অ্যাডমিন ভেরিফাই) + সাবস্ক্রাইব/SMS অটো ডেবিট।"""
from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.credit_services import approve_credit_request, reject_credit_request
from accounts.models import (
    CreditAddRequest,
    SubscriptionPlan,
    WalletLedger,
)
from api.permissions import IsStaffUser, IsTenantMember
from core.models import ProjectSettings
from core.subscription_utils import apply_subscription_renewal, get_subscription_status
from core.wallet_utils import debit_wallet, get_or_create_wallet
from notifications.models import SMSPurchaseRecord, SMSWallet


class CreditAddRequestSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    shop_member_id = serializers.CharField(source='shop.member_id', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = CreditAddRequest
        fields = [
            'id', 'shop', 'shop_name', 'shop_member_id',
            'payment_method', 'payment_method_display',
            'amount', 'transaction_reference', 'sender_mobile', 'note',
            'status', 'status_display', 'admin_comment',
            'reviewed_by', 'reviewed_at', 'created_at',
        ]
        read_only_fields = [
            'id', 'shop', 'status', 'admin_comment', 'reviewed_by', 'reviewed_at', 'created_at',
            'shop_name', 'shop_member_id', 'payment_method_display', 'status_display',
        ]

    def validate_amount(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError('সঠিক পরিমাণ লিখুন।')
        if value < 50:
            raise serializers.ValidationError('সর্বনিম্ন ৳৫০ ক্রেডিট যোগ করতে হবে।')
        return value

    def validate_transaction_reference(self, value):
        value = (value or '').strip()
        if len(value) < 4:
            raise serializers.ValidationError('ট্রানজেকশন আইডি কমপক্ষে ৪ অক্ষরের হতে হবে।')
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        tenant = getattr(request, 'tenant', None) if request else None
        if not tenant:
            raise serializers.ValidationError('দোকান পাওয়া যায়নি।')
        pending = CreditAddRequest.objects.filter(
            shop=tenant, status=CreditAddRequest.Status.PENDING,
        ).count()
        if pending >= CreditAddRequest.MAX_PENDING:
            raise serializers.ValidationError(
                f'ইতিমধ্যে {pending}টি অপেক্ষমাণ অনুরোধ আছে। অ্যাডমিন যাচাই না করা পর্যন্ত অপেক্ষা করুন।'
            )
        now = timezone.localtime()
        used = CreditAddRequest.objects.filter(
            shop=tenant,
            created_at__year=now.year,
            created_at__month=now.month,
        ).count()
        if used >= CreditAddRequest.MAX_PER_MONTH:
            raise serializers.ValidationError(
                f'এই মাসে সর্বোচ্চ {CreditAddRequest.MAX_PER_MONTH}টি ক্রেডিট অনুরোধ করা যাবে।'
            )
        return attrs

    def create(self, validated_data):
        request = self.context['request']
        validated_data['shop'] = request.tenant
        validated_data['requested_by'] = request.user
        validated_data['status'] = CreditAddRequest.Status.PENDING
        return super().create(validated_data)


class WalletOverviewView(APIView):
    permission_classes = [IsTenantMember]

    def get(self, request):
        tenant = request.tenant
        wallet = get_or_create_wallet(tenant)
        sub = get_subscription_status(tenant)
        plans = list(
            SubscriptionPlan.objects.filter(is_active=True)
            .order_by('price_monthly')
            .values('id', 'name', 'price_monthly', 'max_users', 'sms_quota')
        )
        for p in plans:
            p['price_monthly'] = str(p['price_monthly'])
            p['billing'] = 'monthly'
            p['action'] = 'extend' if sub.get('is_extension_ready') else 'subscribe'
            p['covers_until'] = sub.get('next_period_end')
            p['covers_from'] = sub.get('next_period_start')
        sms_wallet, _ = SMSWallet.objects.get_or_create(shop=tenant, defaults={'balance': 0})
        return Response({
            'balance': str(wallet.balance),
            'sms_balance': sms_wallet.balance,
            'auto_renew': tenant.auto_renew,
            'auto_renew_plan': tenant.auto_renew_plan_id,
            'subscription': sub,
            'plans': plans,
            'sms_packages': [
                {'label': '২১৫ SMS', 'sms_count': 215, 'amount': '100'},
                {'label': '৫৪০ SMS', 'sms_count': 540, 'amount': '250'},
                {'label': '৬৫০ SMS', 'sms_count': 650, 'amount': '300'},
                {'label': '১১০০ SMS', 'sms_count': 1100, 'amount': '500'},
                {'label': '২৩০০ SMS', 'sms_count': 2300, 'amount': '1000'},
            ],
        })

    def patch(self, request):
        """অটো রিনিউ অন/অফ।"""
        tenant = request.tenant
        if 'auto_renew' in request.data:
            tenant.auto_renew = bool(request.data.get('auto_renew'))
        plan_id = request.data.get('auto_renew_plan')
        if plan_id:
            plan = SubscriptionPlan.objects.filter(pk=plan_id, is_active=True).first()
            if not plan:
                return Response({'detail': 'প্ল্যান পাওয়া যায়নি'}, status=400)
            tenant.auto_renew_plan = plan
        elif request.data.get('auto_renew_plan') is None and 'auto_renew_plan' in request.data:
            tenant.auto_renew_plan = None
        tenant.save(update_fields=['auto_renew', 'auto_renew_plan'])
        return Response({
            'auto_renew': tenant.auto_renew,
            'auto_renew_plan': tenant.auto_renew_plan_id,
        })


class CreditAddRequestViewSet(viewsets.ModelViewSet):
    serializer_class = CreditAddRequestSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    def get_permissions(self):
        if self.action in ('approve', 'reject'):
            return [IsStaffUser()]
        return [IsTenantMember()]

    def get_queryset(self):
        qs = CreditAddRequest.objects.select_related('shop', 'requested_by', 'reviewed_by')
        user = self.request.user
        if user.is_staff or user.is_superuser:
            st = self.request.query_params.get('status')
            if st:
                qs = qs.filter(status=st)
            q = self.request.query_params.get('q')
            if q:
                qs = qs.filter(
                    Q(shop__name__icontains=q)
                    | Q(shop__member_id__icontains=q)
                    | Q(transaction_reference__icontains=q)
                )
            return qs.order_by('-created_at')
        tenant = getattr(self.request, 'tenant', None)
        return qs.filter(shop=tenant).order_by('-created_at') if tenant else qs.none()

    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, pk=None):
        req = self.get_object()
        if req.status != CreditAddRequest.Status.PENDING:
            return Response({'detail': 'ইতিমধ্যে প্রক্রিয়াকৃত।'}, status=400)
        try:
            wallet, req = approve_credit_request(
                req,
                user=request.user,
                admin_comment=(request.data.get('admin_comment') or 'পেমেন্ট যাচাইকৃত'),
            )
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)
        return Response({
            'detail': 'ক্রেডিট যোগ হয়েছে।',
            'balance': str(wallet.balance),
            'request': self.get_serializer(req).data,
        })

    @action(detail=True, methods=['post'], url_path='reject')
    def reject(self, request, pk=None):
        req = self.get_object()
        try:
            req = reject_credit_request(
                req,
                user=request.user,
                admin_comment=(request.data.get('admin_comment') or ''),
            )
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)
        return Response({'detail': 'প্রত্যাখ্যান হয়েছে।', 'request': self.get_serializer(req).data})


class WalletSubscribeView(APIView):
    """ওয়ালেট থেকে মাসিক সাবস্ক্রাইব / পরের মাস এক্সটেনশন — অ্যাডমিন ছাড়াই।"""
    permission_classes = [IsTenantMember]

    def post(self, request):
        tenant = request.tenant
        plan_id = request.data.get('plan')
        months = max(1, min(12, int(request.data.get('months') or 1)))
        plan = SubscriptionPlan.objects.filter(pk=plan_id, is_active=True).first()
        if not plan:
            return Response({'detail': 'প্ল্যান বাছুন।'}, status=400)

        status_before = get_subscription_status(tenant)
        is_extension = bool(status_before.get('is_extension_ready'))
        total = Decimal(str(plan.price_monthly)) * months
        try:
            with transaction.atomic():
                debit_wallet(
                    tenant, total,
                    entry_type=WalletLedger.EntryType.RENEW if is_extension else WalletLedger.EntryType.SUBSCRIBE,
                    reference=f'plan:{plan.id}',
                    note=(
                        f'পরের {months} মাস এক্সটেনশন — {plan.name}'
                        if is_extension
                        else f'মাসিক সাবস্ক্রিপশন — {plan.name} × {months} মাস'
                    ),
                    user=request.user,
                )
                sub = apply_subscription_renewal(tenant, plan, months=months)
                tenant.refresh_from_db()
                tenant.auto_renew_plan = plan
                if request.data.get('enable_auto_renew'):
                    tenant.auto_renew = True
                tenant.save(update_fields=['auto_renew', 'auto_renew_plan'])
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)

        wallet = get_or_create_wallet(tenant)
        paid_until = tenant.paid_until
        if is_extension:
            detail = (
                f'পরের মাসের সাবস্ক্রিপশন যোগ হয়েছে! '
                f'মেয়াদ এখন {paid_until:%d/%m/%Y} পর্যন্ত।'
            )
        else:
            detail = (
                f'মাসিক সাবস্ক্রিপশন সক্রিয়! '
                f'মেয়াদ {paid_until:%d/%m/%Y} পর্যন্ত।'
            )
        return Response({
            'detail': detail,
            'is_extension': is_extension,
            'billing': 'monthly',
            'months': months,
            'start_date': sub.start_date,
            'end_date': sub.end_date,
            'paid_until': paid_until,
            'balance': str(wallet.balance),
            'subscription_id': sub.id,
            'subscription': get_subscription_status(tenant),
        })


class WalletBuySMSView(APIView):
    """ওয়ালেট থেকে SMS কিনুন।"""
    permission_classes = [IsTenantMember]

    def post(self, request):
        tenant = request.tenant
        sms_count = int(request.data.get('sms_count') or 0)
        amount = Decimal(str(request.data.get('amount') or 0))
        label = (request.data.get('package_label') or '').strip() or f'{sms_count} SMS'
        if sms_count < 1 or amount <= 0:
            return Response({'detail': 'অবৈধ প্যাকেজ'}, status=400)
        try:
            with transaction.atomic():
                debit_wallet(
                    tenant, amount,
                    entry_type=WalletLedger.EntryType.SMS_BUY,
                    reference=label,
                    note=f'{sms_count} SMS',
                    user=request.user,
                )
                sms_wallet, _ = SMSWallet.objects.select_for_update().get_or_create(
                    shop=tenant, defaults={'balance': 0},
                )
                from django.db.models import F
                sms_wallet.balance = F('balance') + sms_count
                sms_wallet.save(update_fields=['balance'])
                sms_wallet.refresh_from_db()
                SMSPurchaseRecord.objects.create(
                    shop=tenant,
                    package_label=label,
                    sms_count=sms_count,
                    amount=amount,
                    created_by=request.user if request.user.is_authenticated else None,
                )
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)
        wallet = get_or_create_wallet(tenant)
        return Response({
            'detail': 'SMS ক্রয় সফল!',
            'balance': str(wallet.balance),
            'sms_balance': sms_wallet.balance,
        })


class WalletLedgerView(APIView):
    permission_classes = [IsTenantMember]

    def get(self, request):
        tenant = request.tenant
        rows = WalletLedger.objects.filter(shop=tenant).order_by('-created_at')[:50]
        return Response([
            {
                'id': r.id,
                'entry_type': r.entry_type,
                'entry_type_display': r.get_entry_type_display(),
                'amount': str(r.amount),
                'balance_after': str(r.balance_after),
                'reference': r.reference,
                'note': r.note,
                'created_at': r.created_at,
            }
            for r in rows
        ])
