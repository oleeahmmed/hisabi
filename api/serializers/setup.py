from rest_framework import serializers

from api.mixins import TenantModelSerializer
from inventory.models import Area, BatchMaster, ProductBarcode, VATProfile
from parties.models import DesignationPermission, ServiceRequest, StaffDesignation


class StaffDesignationSerializer(TenantModelSerializer):
    class Meta:
        model = StaffDesignation
        fields = '__all__'


class DesignationPermissionSerializer(TenantModelSerializer):
    designation_name = serializers.CharField(source='designation.name', read_only=True)

    class Meta:
        model = DesignationPermission
        fields = '__all__'


class ServiceRequestSerializer(TenantModelSerializer):
    """দোকান মালিক: তৈরি; স্ট্যাটাস/মন্তব্য শুধু দেখা। সুপার: solve/reject অ্যাকশন দিয়ে লেখে।"""
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    shop_member_id = serializers.CharField(source='shop.member_id', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ServiceRequest
        fields = [
            'id', 'shop', 'shop_name', 'shop_member_id',
            'service_type', 'mobile', 'description',
            'status', 'status_display', 'admin_comment',
            'created_at',
        ]
        read_only_fields = [
            'id', 'shop', 'shop_name', 'shop_member_id',
            'status', 'status_display', 'admin_comment', 'created_at',
        ]


class AreaSerializer(TenantModelSerializer):
    class Meta:
        model = Area
        fields = '__all__'


class BatchMasterSerializer(TenantModelSerializer):
    class Meta:
        model = BatchMaster
        fields = '__all__'


class VATProfileSerializer(TenantModelSerializer):
    class Meta:
        model = VATProfile
        fields = '__all__'


class ProductBarcodeSerializer(TenantModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = ProductBarcode
        fields = '__all__'
