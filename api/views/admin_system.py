"""সুপার অ্যাডমিন — সিস্টেম ইউজার ও দোকান তালিকা।"""
from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.models import ShopUser
from api.permissions import IsStaffUser
from tenants.models import Shop

User = get_user_model()


class AdminSystemUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=4)
    shop_name = serializers.SerializerMethodField()
    is_shop_owner = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email', 'phone',
            'member_id', 'default_shop', 'shop_name', 'is_shop_owner',
            'is_active', 'is_staff', 'is_superuser', 'date_joined', 'password',
        ]
        read_only_fields = ['id', 'date_joined', 'shop_name', 'is_shop_owner']

    def get_shop_name(self, obj):
        if obj.default_shop_id:
            return obj.default_shop.name
        su = ShopUser.objects.filter(user=obj, is_active=True).select_related('shop').first()
        return su.shop.name if su else ''

    def get_is_shop_owner(self, obj):
        return ShopUser.objects.filter(user=obj, is_owner=True, is_active=True).exists()

    def validate_username(self, value):
        qs = User.objects.filter(username=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('এই ইউজারনেম ইতিমধ্যে আছে।')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password', None) or '1234'
        shop = validated_data.get('default_shop')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        if shop:
            ShopUser.objects.get_or_create(
                shop=shop,
                user=user,
                defaults={'is_owner': True, 'is_active': True},
            )
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        request = self.context.get('request')
        if request and instance.pk == request.user.pk:
            if 'is_superuser' in validated_data and not validated_data['is_superuser']:
                raise serializers.ValidationError({'is_superuser': 'নিজের সুপার ইউজার স্ট্যাটাস বন্ধ করা যাবে না।'})
            if 'is_active' in validated_data and not validated_data['is_active']:
                raise serializers.ValidationError({'is_active': 'নিজেকে নিষ্ক্রিয় করা যাবে না।'})
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=['password'])
        shop = user.default_shop
        if shop:
            ShopUser.objects.get_or_create(
                shop=shop,
                user=user,
                defaults={'is_owner': True, 'is_active': True},
            )
        return user


class AdminShopSerializer(serializers.ModelSerializer):
    business_type_name = serializers.CharField(source='business_type.name_bn', read_only=True)
    owner_username = serializers.SerializerMethodField()

    class Meta:
        model = Shop
        fields = [
            'id', 'member_id', 'name', 'proprietor', 'phone', 'address',
            'business_type', 'business_type_name', 'is_active',
            'paid_until', 'created_on', 'owner_username',
        ]
        read_only_fields = ['id', 'created_on', 'business_type_name', 'owner_username']

    def update(self, instance, validated_data):
        # ট্রায়াল সম্পূর্ণ বন্ধ
        validated_data.pop('on_trial', None)
        instance.on_trial = False
        return super().update(instance, validated_data)

    def get_owner_username(self, obj):
        su = ShopUser.objects.filter(shop=obj, is_owner=True, is_active=True).select_related('user').first()
        return su.user.username if su else ''


class AdminSystemUserViewSet(viewsets.ModelViewSet):
    """সুপার অ্যাডমিন — সকল সিস্টেম ইউজার।"""
    permission_classes = [IsStaffUser]
    serializer_class = AdminSystemUserSerializer
    http_method_names = ['get', 'post', 'patch', 'put', 'head', 'options']

    def get_queryset(self):
        qs = User.objects.select_related('default_shop').order_by('-date_joined')
        q = self.request.query_params.get('q')
        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(phone__icontains=q)
                | Q(member_id__icontains=q)
            )
        role = self.request.query_params.get('role')
        if role == 'staff':
            qs = qs.filter(Q(is_staff=True) | Q(is_superuser=True))
        elif role == 'owner':
            owner_ids = ShopUser.objects.filter(is_owner=True, is_active=True).values_list('user_id', flat=True)
            qs = qs.filter(id__in=owner_ids)
        elif role == 'active':
            qs = qs.filter(is_active=True)
        return qs


class AdminShopViewSet(viewsets.ModelViewSet):
    """সুপার অ্যাডমিন — সকল দোকান দেখা/সম্পাদনা (মেয়াদ ইত্যাদি)।"""
    permission_classes = [IsStaffUser]
    serializer_class = AdminShopSerializer
    queryset = Shop.objects.select_related('business_type').order_by('name')
    http_method_names = ['get', 'patch', 'put', 'head', 'options']

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get('q')
        if q:
            qs = qs.filter(
                Q(name__icontains=q) | Q(member_id__icontains=q) | Q(phone__icontains=q)
            )
        return qs
