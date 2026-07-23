import re
from datetime import datetime

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BusinessType, ShopUser
from api.permissions import IsShopOwner, IsTenantMember
from core.menu_modules import DEFAULT_ENABLED_MODULES, MODULE_CATALOG, MODULE_PRESETS, normalize_modules
from core.subscription_utils import get_subscription_status
from core.wallet_utils import get_or_create_wallet
from tenants.models import Shop

User = get_user_model()


class SignupSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=4)
    phone = serializers.CharField(max_length=11)
    shop_name = serializers.CharField(max_length=200)
    proprietor = serializers.CharField(max_length=150, required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    business_type = serializers.IntegerField(required=False)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('এই ইউজারনেম ইতিমধ্যে আছে।')
        return value

    def validate_phone(self, value):
        digits = re.sub(r'\D', '', value or '')
        if len(digits) != 11 or not digits.startswith('01'):
            raise serializers.ValidationError('সঠিক ১১ ডিজিটের মোবাইল নম্বর দিন।')
        return digits

    def validate_business_type(self, value):
        if value and not BusinessType.objects.filter(pk=value, is_active=True).exists():
            raise serializers.ValidationError('ব্যবসার ধরন পাওয়া যায়নি।')
        return value

    @transaction.atomic
    def create(self, validated_data):
        bt_id = validated_data.get('business_type')
        if not bt_id:
            bt = BusinessType.objects.filter(is_active=True).order_by('pk').first()
            if not bt:
                raise serializers.ValidationError({'business_type': 'কোনো ব্যবসার ধরন নেই।'})
            bt_id = bt.id

        phone = validated_data['phone']
        suffix = datetime.now().strftime('%H%M%S')
        member_id = f'{phone[-6:]}-{suffix}'

        shop = Shop.objects.create(
            member_id=member_id,
            name=validated_data['shop_name'],
            proprietor=validated_data.get('proprietor') or validated_data['shop_name'],
            address=validated_data.get('address') or '',
            phone=phone,
            business_type_id=bt_id,
            enabled_modules=[],
            modules_configured=False,
        )

        user = User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
            phone=phone,
            member_id=member_id,
            first_name=validated_data.get('proprietor') or validated_data['shop_name'],
            default_shop=shop,
        )

        ShopUser.objects.create(shop=shop, user=user, is_owner=True, is_active=True)
        get_or_create_wallet(shop)

        from core.models import StoreSetup
        StoreSetup.for_tenant(shop)

        return {'user_id': user.id, 'shop_id': shop.id, 'member_id': member_id}


class SignupView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        ser = SignupSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.save()
        return Response(data, status=status.HTTP_201_CREATED)


class ShopModulesView(APIView):
    """দোকানের সদস্যরা subscription active থাকলে মডিউল/মেনু বেছে নেয়।"""
    permission_classes = [IsTenantMember]

    def _tenant(self, request):
        return getattr(request, 'tenant', None)

    def get(self, request):
        tenant = self._tenant(request)
        if not tenant:
            return Response({'detail': 'দোকান পাওয়া যায়নি'}, status=404)

        sub = get_subscription_status(tenant)
        from api.permission_utils import get_user_permission_context
        ctx = get_user_permission_context(request.user, tenant)

        return Response({
            'subscription_active': sub.get('is_active', False),
            'modules_configured': tenant.modules_configured,
            'enabled_modules': tenant.enabled_modules or [],
            'available_modules': MODULE_CATALOG,
            'presets': MODULE_PRESETS,
            'is_owner': bool(ctx.get('is_owner') or ctx.get('is_admin')),
        })

    def patch(self, request):
        tenant = self._tenant(request)
        if not tenant:
            return Response({'detail': 'দোকান পাওয়া যায়নি'}, status=404)

        sub = get_subscription_status(tenant)
        if not sub.get('is_active'):
            return Response(
                {'detail': 'সাবস্ক্রিপশন সক্রিয় নেই। আগে ক্রেডিট যোগ করে সাবস্ক্রাইব করুন।'},
                status=400,
            )

        modules = request.data.get('modules')
        if not isinstance(modules, list) or not modules:
            return Response({'detail': 'অন্তত একটি মডিউল বেছে নিন।'}, status=400)

        normalized = normalize_modules(modules)
        if len(normalized) <= 2:
            return Response({'detail': 'অন্তত একটি ব্যবসা মডিউল বেছে নিন।'}, status=400)

        tenant.enabled_modules = normalized
        tenant.modules_configured = True
        tenant.save(update_fields=['enabled_modules', 'modules_configured'])

        return Response({
            'enabled_modules': tenant.enabled_modules,
            'modules_configured': True,
            'message': 'মেনু সেটআপ সম্পন্ন হয়েছে।',
        })
