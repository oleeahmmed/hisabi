from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import SubscriptionPlan
from api.permissions import HasAPIPermission, IsStaffUser, IsTenantMember
from api.serializers.accounts import SubscriptionPlanSerializer
from api.serializers.core import ProjectSettingsSerializer, StoreSetupSerializer
from core.models import ProjectSettings, StoreSetup
from core.subscription_utils import get_subscription_status


def _sync_shop_from_setup(tenant, setup):
    """StoreSetup সংরক্ষণের পর Shop মডেলও আপডেট — সব জায়গায় একই নাম দেখাবে।"""
    fields = []
    if setup.store_name and setup.store_name != tenant.name:
        tenant.name = setup.store_name
        fields.append('name')
    if setup.proprietor is not None and setup.proprietor != tenant.proprietor:
        tenant.proprietor = setup.proprietor
        fields.append('proprietor')
    if setup.member_id and setup.member_id != tenant.member_id:
        tenant.member_id = setup.member_id
        fields.append('member_id')
    if setup.phone and setup.phone != tenant.phone:
        tenant.phone = setup.phone
        fields.append('phone')
    if setup.address is not None and setup.address != tenant.address:
        tenant.address = setup.address
        fields.append('address')
    if fields:
        tenant.save(update_fields=fields)


class StoreSetupView(APIView):
    """GET: সব টেনান্ট মেম্বার (সাইডবার ব্র্যান্ড)। লিখন: মালিক।"""
    permission_path_key = 'store-setup'
    required_permission = 'store_setup'

    def get_permissions(self):
        if self.request.method in ('GET', 'HEAD', 'OPTIONS'):
            return [IsTenantMember()]
        return [HasAPIPermission()]

    def _tenant(self, request):
        return getattr(request, 'tenant', None)

    def get(self, request):
        tenant = self._tenant(request)
        if not tenant:
            return Response({'detail': 'No tenant context'}, status=status.HTTP_404_NOT_FOUND)
        setup = StoreSetup.for_tenant(tenant)
        return Response(StoreSetupSerializer(setup, context={'request': request}).data)

    def put(self, request):
        return self._update(request, partial=False)

    def patch(self, request):
        return self._update(request, partial=True)

    def _update(self, request, partial):
        tenant = self._tenant(request)
        if not tenant:
            return Response({'detail': 'No tenant context'}, status=status.HTTP_404_NOT_FOUND)
        setup = StoreSetup.for_tenant(tenant)
        ser = StoreSetupSerializer(setup, data=request.data, partial=partial, context={'request': request})
        ser.is_valid(raise_exception=True)
        setup = ser.save()
        _sync_shop_from_setup(tenant, setup)
        return Response(StoreSetupSerializer(setup, context={'request': request}).data)


class PublicBrandView(APIView):
    """লগইন/হোম — পাবলিক প্ল্যাটফর্ম নাম।"""
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        cfg = ProjectSettings.load()
        return Response({
            'platform_name': cfg.platform_name or 'হিসাব খাতা',
            'billing_footer_note': cfg.billing_footer_note or '',
        })


class ProjectSettingsView(APIView):
    """সুপার অ্যাডমিন — প্ল্যাটফর্ম সেটআপ (bKash, Rocket, পেমেন্ট নির্দেশনা)।"""
    permission_classes = [IsStaffUser]

    def get(self, request):
        cfg = ProjectSettings.load()
        return Response(ProjectSettingsSerializer(cfg).data)

    def patch(self, request):
        cfg = ProjectSettings.load()
        ser = ProjectSettingsSerializer(cfg, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        cfg = ser.save()
        return Response(ProjectSettingsSerializer(cfg).data)


class BillingConfigView(APIView):
    """বিল পেমেন্ট পেজ — প্রজেক্ট সেটআপ থেকে ডাইনামিক তথ্য।"""
    permission_classes = [IsTenantMember]

    def get(self, request):
        tenant = getattr(request, 'tenant', None)
        cfg = ProjectSettings.load()
        cid = ''
        due_amount = cfg.default_subscription_amount
        if tenant:
            cid = tenant.member_id
            if cid and not str(cid).startswith('P'):
                cid = f'P{cid}'
            from accounts.models import ShopSubscription
            sub = ShopSubscription.objects.filter(shop=tenant).order_by('-start_date').first()
            if sub and sub.plan_id:
                due_amount = sub.plan.price_monthly
        data = cfg.billing_config(due_amount=due_amount, cid=cid)
        data['customer_cid'] = cid
        data['due_amount'] = due_amount
        return Response(data)


class SubscriptionStatusView(APIView):
    """ড্যাশবোর্ড — সাবস্ক্রিপশন স্ট্যাটাস + উপলব্ধ প্ল্যান।"""
    permission_classes = [IsTenantMember]

    def get(self, request):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({'detail': 'No tenant context'}, status=status.HTTP_404_NOT_FOUND)
        status_data = get_subscription_status(tenant)
        plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price_monthly')
        status_data['plans'] = SubscriptionPlanSerializer(plans, many=True).data
        return Response(status_data)
