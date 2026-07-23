from rest_framework import viewsets

from api.permissions import HasTenantPermission, IsTenantMember


class TenantModelViewSet(viewsets.ModelViewSet):
    """Base ViewSet — tenant-scoped queryset + shop on create + permission codes."""

    permission_classes = [IsTenantMember, HasTenantPermission]
    tenant_permission = None

    def get_queryset(self):
        qs = super().get_queryset()
        tenant = getattr(self.request, 'tenant', None)
        if tenant and hasattr(qs.model, 'shop_id'):
            return qs.filter(shop=tenant)
        return qs

    def perform_create(self, serializer):
        extra = {}
        tenant = getattr(self.request, 'tenant', None)
        if tenant and 'shop' in serializer.fields:
            extra['shop'] = tenant
        if self.request.user.is_authenticated:
            extra['created_by'] = self.request.user
        serializer.save(**extra)
