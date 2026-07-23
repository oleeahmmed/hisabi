class JWTUserMiddleware:
    """API JWT টোকেন থেকে request.user সেট — tenant middleware এর আগে।"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(request.user, 'is_authenticated', False):
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            if auth_header.startswith('Bearer '):
                from rest_framework_simplejwt.authentication import JWTAuthentication

                try:
                    auth = JWTAuthentication()
                    result = auth.authenticate(request)
                    if result:
                        request.user, request.auth = result
                except Exception:
                    pass
        return self.get_response(request)


class SingleShopMiddleware:
    """Single-tenant mode — লগইন ইউজারের দোকান request.tenant হিসেবে সেট করে।"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from core.tenant_utils import bind_request_tenant

        bind_request_tenant(request)
        return self.get_response(request)


class TenantContextMiddleware:
    """Backward-compatible alias — request.tenant already set by SingleShopMiddleware."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not hasattr(request, 'tenant'):
            request.tenant = None
        request.current_shop = request.tenant
        return self.get_response(request)


class SubscriptionGateMiddleware:
    """সাবস্ক্রিপশন মেয়াদ শেষ হলে ব্যবসায়িক API ব্লক — নবায়ন/সেটআপ ছাড়া।"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from core.subscription_gate import subscription_blocks_request
        from core.tenant_utils import bind_request_tenant

        bind_request_tenant(request)

        if subscription_blocks_request(request):
            from django.http import JsonResponse
            return JsonResponse(
                {
                    'detail': 'সাবস্ক্রিপশন মেয়াদ শেষ বা সক্রিয় নয়। ড্যাশবোর্ড থেকে নবায়ন অনুরোধ করুন।',
                    'code': 'subscription_expired',
                },
                status=403,
            )
        return self.get_response(request)
