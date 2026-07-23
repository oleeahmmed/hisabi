from rest_framework import serializers

from api.mixins import TenantModelSerializer
from api.serializers.fields import OptionalFileField, OptionalImageField
from parties.models import Customer, Guarantor, PartyContact, PartyLedger, Staff, Supplier


class CustomerSerializer(TenantModelSerializer):
    photo = OptionalImageField(required=False, allow_null=True)
    nid_photo = OptionalImageField(required=False, allow_null=True)
    installment_form = OptionalFileField(required=False, allow_null=True)
    customer_info = serializers.SerializerMethodField()
    area_name = serializers.CharField(source='area.name', read_only=True, default='')
    mobile_info = serializers.SerializerMethodField()
    installment_form_url = serializers.SerializerMethodField()
    photo_url = serializers.SerializerMethodField()
    nid_photo_url = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = '__all__'

    def get_customer_info(self, obj):
        parts = [f'নামঃ {obj.name}']
        if obj.address:
            parts.append(f'ঠিকানাঃ {obj.address}')
        if obj.guarantor_info:
            parts.append(f'জামানতকারীঃ {obj.guarantor_info}')
        return ' '.join(parts)

    def get_mobile_info(self, obj):
        parts = [f'মোবাইলঃ {obj.phone}']
        if obj.nid:
            parts.append(f'NID নাম্বারঃ {obj.nid}')
        if obj.area:
            parts.append(f'এলাকার নামঃ {obj.area.name}')
        return ' '.join(parts)

    def _file_url(self, obj, field):
        f = getattr(obj, field, None)
        if f:
            try:
                return f.url
            except ValueError:
                pass
        return ''

    def get_installment_form_url(self, obj):
        return self._file_url(obj, 'installment_form')

    def get_photo_url(self, obj):
        return self._file_url(obj, 'photo')

    def get_nid_photo_url(self, obj):
        return self._file_url(obj, 'nid_photo')

    def create(self, validated_data):
        opening = validated_data.get('opening_due', 0)
        if 'current_due' not in validated_data:
            validated_data['current_due'] = opening
        if not validated_data.get('registered_date'):
            from django.utils import timezone
            validated_data['registered_date'] = timezone.localdate()
        return super().create(validated_data)


class SupplierSerializer(TenantModelSerializer):
    supplier_info = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = '__all__'

    def get_supplier_info(self, obj):
        parts = [f'নামঃ {obj.name}']
        if obj.address:
            parts.append(f'ঠিকানাঃ {obj.address}')
        return ' '.join(parts)

    def create(self, validated_data):
        opening = validated_data.get('opening_balance', 0)
        if 'current_balance' not in validated_data:
            validated_data['current_balance'] = opening
        if not validated_data.get('registered_date'):
            from django.utils import timezone
            validated_data['registered_date'] = timezone.localdate()
        return super().create(validated_data)


class StaffSerializer(TenantModelSerializer):
    login_password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    has_login = serializers.SerializerMethodField()

    class Meta:
        model = Staff
        fields = '__all__'
        extra_kwargs = {
            'user': {'read_only': True},
        }

    def get_has_login(self, obj):
        return bool(obj.user_id and obj.login_id)

    def _sync_user(self, staff, raw_password=None):
        request = self.context.get('request')
        shop = getattr(request, 'tenant', None) if request else staff.shop
        if not shop:
            return staff
        from parties.staff_user import deactivate_staff_login, sync_staff_login_user
        if staff.is_active and staff.login_id:
            sync_staff_login_user(staff, shop, raw_password)
            staff.login_password = ''
            staff.save(update_fields=['login_password'])
        elif staff.user_id:
            deactivate_staff_login(staff)
        return staff

    def create(self, validated_data):
        raw_password = validated_data.pop('login_password', None)
        self._ensure_designation_ref(validated_data)
        request = self.context.get('request')
        shop = getattr(request, 'tenant', None) if request else None
        login_id = (validated_data.get('login_id') or '').strip()
        if shop and login_id:
            from core.staff_limits import can_add_staff_login
            ok, max_u, total = can_add_staff_login(shop)
            if not ok:
                raise serializers.ValidationError({
                    'login_id': f'সর্বোচ্চ {max_u} জন লগইন ইউজার। বর্তমানে {total} জন।',
                })
        staff = super().create(validated_data)
        return self._sync_user(staff, raw_password)

    def update(self, instance, validated_data):
        raw_password = validated_data.pop('login_password', None)
        self._ensure_designation_ref(validated_data, instance)
        request = self.context.get('request')
        shop = getattr(request, 'tenant', None) if request else instance.shop
        login_id = (validated_data.get('login_id') or instance.login_id or '').strip()
        if shop and login_id and not instance.user_id:
            from core.staff_limits import can_add_staff_login
            ok, max_u, total = can_add_staff_login(shop, exclude_staff_id=instance.pk)
            if not ok:
                raise serializers.ValidationError({
                    'login_id': f'সর্বোচ্চ {max_u} জন লগইন ইউজার। বর্তমানে {total} জন।',
                })
        staff = super().update(instance, validated_data)
        return self._sync_user(staff, raw_password)

    def _ensure_designation_ref(self, validated_data, instance=None):
        ref = validated_data.get('designation_ref')
        if ref:
            validated_data['designation'] = ref.name
            return
        shop = getattr(self.context.get('request'), 'tenant', None)
        if not shop and instance:
            shop = instance.shop
        name = validated_data.get('designation') or (instance.designation if instance else '')
        if shop and name and not validated_data.get('designation_ref'):
            from parties.models import StaffDesignation
            matched = StaffDesignation.objects.filter(shop=shop, name__iexact=name.strip()).first()
            if matched:
                validated_data['designation_ref'] = matched


class GuarantorSerializer(TenantModelSerializer):
    class Meta:
        model = Guarantor
        fields = '__all__'


class PartyLedgerSerializer(TenantModelSerializer):
    class Meta:
        model = PartyLedger
        fields = '__all__'


class PartyContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartyContact
        fields = '__all__'
