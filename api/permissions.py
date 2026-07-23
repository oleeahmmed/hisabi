from rest_framework.permissions import BasePermission, SAFE_METHODS

from api.permission_utils import (
    OWNER_ONLY_API_PATHS,
    OWNER_ONLY_VIEWSETS,
    get_user_permission_context,
    permission_allowed,
    resolve_viewset_permission,
    viewset_action_to_perm_action,
)


class IsTenantMember(BasePermission):
    """User must belong to current tenant shop."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        from core.tenant_utils import bind_request_tenant

        tenant = bind_request_tenant(request)
        if tenant is None:
            return request.user.is_staff or request.user.is_superuser
        if request.user.is_staff or request.user.is_superuser:
            return True
        from accounts.models import ShopUser
        if ShopUser.objects.filter(shop=tenant, user=request.user, is_active=True).exists():
            return True
        from parties.models import Staff
        return Staff.objects.filter(shop=tenant, user=request.user, is_active=True).exists()


class IsShopOwner(BasePermission):
    """দোকানের মালিক বা প্ল্যাটফর্ম অ্যাডমিন।"""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser or request.user.is_staff:
            return True
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return False
        from accounts.models import ShopUser
        return ShopUser.objects.filter(
            shop=tenant, user=request.user, is_owner=True, is_active=True,
        ).exists()


class HasTenantPermission(BasePermission):
    """ViewSet — designation permission codes অনুযায়ী API অ্যাক্সেস।"""

    def has_permission(self, request, view):
        if not IsTenantMember().has_permission(request, view):
            return False

        tenant = getattr(request, 'tenant', None)
        ctx = get_user_permission_context(request.user, tenant)
        if ctx.get('is_admin'):
            return True

        basename = getattr(view, 'basename', None)
        if basename in OWNER_ONLY_VIEWSETS and request.method not in SAFE_METHODS:
            return False

        action_name = getattr(view, 'action', None) or ''
        if basename and (basename, action_name) in OWNER_ONLY_VIEWSET_ACTIONS:
            return IsShopOwner().has_permission(request, view)

        code = resolve_viewset_permission(view)
        if not code:
            if ctx.get('is_admin'):
                return True
            if request.method in SAFE_METHODS:
                return True
            return False

        action = viewset_action_to_perm_action(
            request.method,
            getattr(view, 'action', None) or '',
        )
        return permission_allowed(ctx, code, action)


class HasAPIPermission(BasePermission):
    """APIView — required_permission attribute চেক।"""

    def has_permission(self, request, view):
        if not IsTenantMember().has_permission(request, view):
            return False

        code = getattr(view, 'required_permission', None)
        if not code:
            return True

        path_key = getattr(view, 'permission_path_key', None)
        if path_key and path_key in OWNER_ONLY_API_PATHS:
            if request.method in OWNER_ONLY_API_PATHS[path_key]:
                return IsShopOwner().has_permission(request, view)

        tenant = getattr(request, 'tenant', None)
        ctx = get_user_permission_context(request.user, tenant)
        if ctx.get('is_admin'):
            return True

        if code in ('store_setup', 'subscriptions') and request.method not in SAFE_METHODS:
            return False

        action = 'view' if request.method in SAFE_METHODS else 'edit'
        if request.method == 'DELETE':
            action = 'delete'
        return permission_allowed(ctx, code, action)


class IsStaffUser(BasePermission):
    """সুপার অ্যাডমিন / স্টাফ — প্রজেক্ট সেটআপ সম্পাদনা।"""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))
