"""API পাথ — সাবস্ক্রিপশন ছাড়া ব্লক করলে এই এন্ডপয়েন্টগুলো খোলা থাকে।"""

from core.subscription_utils import is_subscription_active

SUBSCRIPTION_SAFE_API_PREFIXES = (
    '/api/v1/auth/',
    '/api/v1/store-setup/',
    '/api/v1/project-settings/',
    '/api/v1/public-brand/',
    '/api/v1/billing-config/',
    '/api/v1/subscription-status/',
    '/api/v1/subscription-plans/',
    '/api/v1/bill-summary/',
    '/api/v1/tenant/',
    '/api/v1/wallet/',
    '/api/v1/credit-requests/',
    '/api/v1/shop-modules/',
)


def is_subscription_safe_path(path, method):
    if not path.startswith('/api/'):
        return True
    if path.startswith('/api/v1/service-requests'):
        return method in ('GET', 'HEAD', 'OPTIONS', 'POST')
    if path.startswith('/api/v1/subscriptions') and method in ('GET', 'HEAD', 'OPTIONS'):
        return True
    if path.startswith('/api/v1/subscription-renewal-requests'):
        return method in ('GET', 'HEAD', 'OPTIONS', 'POST')
    if path.startswith('/api/v1/payment-tutorial'):
        return method in ('GET', 'HEAD', 'OPTIONS')
    return any(path.startswith(prefix) for prefix in SUBSCRIPTION_SAFE_API_PREFIXES)


def subscription_blocks_request(request):
    if not request.path.startswith('/api/v1/'):
        return False
    if is_subscription_safe_path(request.path, request.method):
        return False
    user = getattr(request, 'user', None)
    if user and getattr(user, 'is_staff', False):
        return False
    tenant = getattr(request, 'tenant', None)
    if not tenant:
        return False
    return not is_subscription_active(tenant)
