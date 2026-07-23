from rest_framework import serializers


class TenantModelSerializer(serializers.ModelSerializer):
    """Auto-set shop + created_by on write — client পাঠাবে না।"""

    TENANT_AUTO_FIELDS = ('shop', 'created_by')
    TENANT_SKIP_FK_CHECK = ()

    def get_fields(self):
        fields = super().get_fields()
        for name in self.TENANT_AUTO_FIELDS:
            if name in fields:
                fields[name].read_only = True
                fields[name].required = False
        return fields

    def _validate_tenant_fks(self, attrs):
        request = self.context.get('request')
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return attrs
        skip = set(self.TENANT_SKIP_FK_CHECK or ())
        for field_name, value in attrs.items():
            if field_name in skip or value is None:
                continue
            if hasattr(value, 'shop_id') and value.shop_id != tenant.pk:
                raise serializers.ValidationError({
                    field_name: 'এই রেকর্ড বর্তমান দোকানের নয়।',
                })
        return attrs

    def validate(self, attrs):
        attrs = super().validate(attrs)
        return self._validate_tenant_fks(attrs)

    def create(self, validated_data):
        request = self.context.get('request')
        if request and hasattr(self.Meta.model, 'shop_id'):
            tenant = getattr(request, 'tenant', None)
            if tenant and 'shop' not in validated_data:
                validated_data['shop'] = tenant
        if request and request.user.is_authenticated and 'created_by' not in validated_data:
            validated_data['created_by'] = request.user
        return super().create(validated_data)


class CreatedAtDateFilterMixin:
    """Query params: date_from, date_to on created_at."""

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)
        return qs
