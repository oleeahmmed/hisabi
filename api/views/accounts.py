from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.models import BusinessType, ShopSubscription, SubscriptionPlan
from api.permission_utils import get_user_permission_context
from api.permissions import HasAPIPermission, IsTenantMember
from api.serializers.accounts import (
    BusinessTypeSerializer,
    ShopSerializer,
    ShopSubscriptionSerializer,
    SubscriptionPlanSerializer,
    UserProfileUpdateSerializer,
    UserRegisterSerializer,
    UserSerializer,
)
from api.viewsets import TenantModelViewSet
from tenants.models import Shop


class RegisterView(generics.CreateAPIView):
    serializer_class = UserRegisterSerializer
    permission_classes = [AllowAny]


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        ser = UserProfileUpdateSerializer(request.user, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(UserSerializer(request.user).data)


class TenantInfoView(APIView):
    permission_classes = [IsTenantMember]

    def get(self, request):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({'detail': 'No tenant context'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ShopSerializer(tenant).data)


class UserPermissionsView(APIView):
    """লগইন ইউজারের মেনু/অ্যাকশন অনুমতি — টেবিল বাটন দেখানোর জন্য।"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tenant = getattr(request, 'tenant', None)
        ctx = get_user_permission_context(request.user, tenant)
        codes = sorted(ctx.get('codes') or [])
        if ctx.get('is_admin'):
            return Response({'is_admin': True, 'is_owner': ctx.get('is_owner', True), 'codes': ['*']})

        staff_name = ''
        designation_name = ''
        if tenant:
            from parties.models import Staff
            staff = Staff.objects.filter(
                shop=tenant, user=request.user, is_active=True,
            ).select_related('designation_ref').first()
            if staff:
                staff_name = staff.name
                designation_name = staff.designation or (
                    staff.designation_ref.name if staff.designation_ref else ''
                )

        return Response({
            'is_admin': False,
            'is_owner': False,
            'is_sub_user': bool(staff_name),
            'staff_name': staff_name,
            'designation_name': designation_name,
            'codes': codes,
        })


class BusinessTypeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BusinessType.objects.filter(is_active=True)
    serializer_class = BusinessTypeSerializer
    permission_classes = [AllowAny]


class SubscriptionPlanViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [AllowAny]


class ShopSubscriptionViewSet(TenantModelViewSet):
    queryset = ShopSubscription.objects.select_related('plan', 'shop')
    serializer_class = ShopSubscriptionSerializer
    filterset_fields = ['payment_status', 'plan', 'shop']

    def get_queryset(self):
        qs = super().get_queryset()
        tenant = getattr(self.request, 'tenant', None)
        if tenant:
            return qs.filter(shop=tenant)
        return qs
