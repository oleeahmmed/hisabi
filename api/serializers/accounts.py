from rest_framework import serializers

from accounts.models import (
    BusinessType,
    LoginSession,
    Role,
    ShopSubscription,
    ShopUser,
    SubscriptionPlan,
    SubscriptionRenewalRequest,
    User,
)
from api.mixins import TenantModelSerializer
from tenants.models import Shop


class BusinessTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessType
        fields = '__all__'


class ShopSerializer(serializers.ModelSerializer):
    business_type_name = serializers.CharField(source='business_type.name_bn', read_only=True)

    class Meta:
        model = Shop
        fields = [
            'id', 'member_id', 'name', 'proprietor', 'address', 'phone',
            'logo', 'business_type', 'business_type_name', 'is_active',
            'paid_until', 'created_on',
        ]
        read_only_fields = ['created_on']

    def create(self, validated_data):
        validated_data['on_trial'] = False
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data.pop('on_trial', None)
        instance.on_trial = False
        return super().update(instance, validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'phone', 'member_id', 'default_shop', 'is_staff', 'is_superuser']
        read_only_fields = ['id', 'username', 'is_staff', 'is_superuser', 'member_id', 'default_shop']


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=4)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'password']

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=['password'])
        return user


class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=4)

    class Meta:
        model = User
        fields = ['username', 'password', 'phone', 'member_id', 'first_name', 'last_name']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class RoleSerializer(TenantModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'


class ShopUserSerializer(TenantModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ShopUser
        fields = '__all__'


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = '__all__'


class ShopSubscriptionSerializer(TenantModelSerializer):
    plan_name = serializers.CharField(source='plan.name', read_only=True)
    shop_name = serializers.CharField(source='shop.name', read_only=True)

    class Meta:
        model = ShopSubscription
        fields = '__all__'


class SubscriptionRenewalRequestSerializer(serializers.ModelSerializer):
    plan_name = serializers.CharField(source='plan.name', read_only=True)
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    shop_member_id = serializers.CharField(source='shop.member_id', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    requested_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SubscriptionRenewalRequest
        fields = [
            'id', 'shop', 'shop_name', 'shop_member_id', 'plan', 'plan_name',
            'requested_by', 'requested_by_name',
            'payment_method', 'payment_method_display',
            'amount', 'transaction_reference', 'sender_mobile', 'note',
            'status', 'status_display', 'admin_comment',
            'reviewed_by', 'reviewed_at', 'months',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'shop', 'requested_by', 'status', 'admin_comment',
            'reviewed_by', 'reviewed_at', 'created_at', 'updated_at',
            'shop_name', 'shop_member_id', 'plan_name',
            'payment_method_display', 'status_display', 'requested_by_name',
        ]

    def get_requested_by_name(self, obj):
        u = obj.requested_by
        if not u:
            return ''
        return u.get_full_name() or u.username

    def validate_transaction_reference(self, value):
        value = (value or '').strip()
        if len(value) < 4:
            raise serializers.ValidationError('ট্রানজেকশন রেফারেন্স কমপক্ষে ৪ অক্ষরের হতে হবে।')
        return value

    def validate_amount(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError('সঠিক পরিমাণ লিখুন।')
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        tenant = getattr(request, 'tenant', None) if request else None
        if not tenant:
            raise serializers.ValidationError('দোকান পাওয়া যায়নি।')

        from django.utils import timezone
        now = timezone.localtime()
        used = SubscriptionRenewalRequest.objects.filter(
            shop=tenant,
            created_at__year=now.year,
            created_at__month=now.month,
        ).count()
        if used >= SubscriptionRenewalRequest.MAX_REQUESTS_PER_MONTH:
            raise serializers.ValidationError(
                f'এই মাসে সর্বোচ্চ {SubscriptionRenewalRequest.MAX_REQUESTS_PER_MONTH}টি '
                'সাবস্ক্রিপশন অনুরোধ করা যাবে। পরের মাসে আবার চেষ্টা করুন।'
            )

        pending = SubscriptionRenewalRequest.objects.filter(
            shop=tenant,
            status=SubscriptionRenewalRequest.Status.PENDING,
        ).exists()
        if pending:
            raise serializers.ValidationError(
                'আপনার একটি অপেক্ষমাণ অনুরোধ আছে। অ্যাডমিন যাচাই না করা পর্যন্ত নতুন অনুরোধ পাঠানো যাবে না।'
            )

        plan = attrs.get('plan')
        if plan and not plan.is_active:
            raise serializers.ValidationError({'plan': 'এই প্ল্যান সক্রিয় নয়।'})

        return attrs

    def create(self, validated_data):
        request = self.context['request']
        tenant = request.tenant
        validated_data['shop'] = tenant
        validated_data['requested_by'] = request.user
        validated_data['status'] = SubscriptionRenewalRequest.Status.PENDING
        return super().create(validated_data)


class LoginSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginSession
        fields = '__all__'
        read_only_fields = ['logged_in_at']
