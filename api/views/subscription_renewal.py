"""সাবস্ক্রিপশন নবায়ন অনুরোধ — ইউজার সাবমিট, সুপার অ্যাডমিন গ্রহণ/প্রত্যাখ্যান।"""
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import SubscriptionPlan, SubscriptionRenewalRequest
from api.permissions import IsStaffUser, IsTenantMember
from api.serializers.accounts import (
    SubscriptionPlanSerializer,
    SubscriptionRenewalRequestSerializer,
)
from core.models import ProjectSettings
from core.subscription_utils import apply_subscription_renewal


class AdminSubscriptionPlanViewSet(viewsets.ModelViewSet):
    """সুপার অ্যাডমিন — প্ল্যান তৈরি/সম্পাদনা।"""
    queryset = SubscriptionPlan.objects.all().order_by('price_monthly')
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsStaffUser]


class SubscriptionRenewalRequestViewSet(viewsets.ModelViewSet):
    """
    ইউজার: নিজের দোকানের অনুরোধ তৈরি/দেখা (মাসে সর্বোচ্চ ৩)।
    স্টাফ: সব অনুরোধ দেখা ও approve/reject।
    """
    serializer_class = SubscriptionRenewalRequestSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    def get_permissions(self):
        if self.action in ('approve', 'reject'):
            return [IsStaffUser()]
        if self.action in ('create', 'my_quota'):
            return [IsTenantMember()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = SubscriptionRenewalRequest.objects.select_related(
            'shop', 'plan', 'requested_by', 'reviewed_by',
        )
        user = self.request.user
        if user.is_staff or user.is_superuser:
            status_q = self.request.query_params.get('status')
            if status_q:
                qs = qs.filter(status=status_q)
            search = self.request.query_params.get('q')
            if search:
                qs = qs.filter(
                    Q(shop__name__icontains=search)
                    | Q(shop__member_id__icontains=search)
                    | Q(transaction_reference__icontains=search)
                )
            return qs
        tenant = getattr(self.request, 'tenant', None)
        if not tenant:
            return qs.none()
        return qs.filter(shop=tenant)

    def list(self, request, *args, **kwargs):
        """সাধারণ ইউজার — নিজের অনুরোধ; স্টাফ হলে সব।"""
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({'detail': 'দোকান পাওয়া যায়নি।'}, status=status.HTTP_400_BAD_REQUEST)
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj = ser.save()
        return Response(self.get_serializer(obj).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='my-quota')
    def my_quota(self, request):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({'detail': 'No tenant'}, status=404)
        now = timezone.localtime()
        used = SubscriptionRenewalRequest.objects.filter(
            shop=tenant,
            created_at__year=now.year,
            created_at__month=now.month,
        ).count()
        limit = SubscriptionRenewalRequest.MAX_REQUESTS_PER_MONTH
        return Response({
            'used': used,
            'limit': limit,
            'remaining': max(0, limit - used),
        })

    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, pk=None):
        req = self.get_object()
        if req.status != SubscriptionRenewalRequest.Status.PENDING:
            return Response({'detail': 'ইতিমধ্যে প্রক্রিয়াকৃত।'}, status=400)
        comment = (request.data.get('admin_comment') or '').strip()
        months = request.data.get('months') or req.months or 1
        try:
            months = max(1, int(months))
        except (TypeError, ValueError):
            months = 1
        sub = apply_subscription_renewal(req.shop, req.plan, months=months)
        req.status = SubscriptionRenewalRequest.Status.APPROVED
        req.admin_comment = comment
        req.reviewed_by = request.user
        req.reviewed_at = timezone.now()
        req.months = months
        req.save()
        return Response({
            'detail': 'সাবস্ক্রিপশন নবায়ন হয়েছে।',
            'request': self.get_serializer(req).data,
            'subscription_id': sub.id,
            'paid_until': req.shop.paid_until,
        })

    @action(detail=True, methods=['post'], url_path='reject')
    def reject(self, request, pk=None):
        req = self.get_object()
        if req.status != SubscriptionRenewalRequest.Status.PENDING:
            return Response({'detail': 'ইতিমধ্যে প্রক্রিয়াকৃত।'}, status=400)
        comment = (request.data.get('admin_comment') or '').strip()
        if not comment:
            return Response({'detail': 'প্রত্যাখ্যানের কারণ লিখুন।'}, status=400)
        req.status = SubscriptionRenewalRequest.Status.REJECTED
        req.admin_comment = comment
        req.reviewed_by = request.user
        req.reviewed_at = timezone.now()
        req.save()
        return Response({
            'detail': 'অনুরোধ প্রত্যাখ্যান হয়েছে।',
            'request': self.get_serializer(req).data,
        })


class PaymentTutorialView(APIView):
    """পেমেন্ট মাধ্যম অনুযায়ী টিউটোরিয়াল — সাবস্ক্রিপশন ফর্ম।"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        method = request.query_params.get('method', 'bkash')
        tenant = getattr(request, 'tenant', None)
        cfg = ProjectSettings.load()
        cid = ''
        due = cfg.default_subscription_amount
        if tenant:
            cid = tenant.member_id or ''
            if cid and not str(cid).startswith('P'):
                cid = f'P{cid}'
            plan_id = request.query_params.get('plan')
            if plan_id:
                plan = SubscriptionPlan.objects.filter(pk=plan_id, is_active=True).first()
                if plan:
                    due = plan.price_monthly
        return Response(cfg.payment_method_tutorial(method, due_amount=due, cid=cid))
