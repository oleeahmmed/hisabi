"""স্টাফ/সাব-ইউজার সীমা — সাবস্ক্রিপশন প্ল্যান অনুযায়ী।"""
from accounts.models import ShopSubscription, ShopUser
from parties.models import Staff


def get_active_plan_max_users(shop):
    if not shop:
        return 1
    sub = (
        ShopSubscription.objects.filter(shop=shop, payment_status=ShopSubscription.PaymentStatus.PAID)
        .select_related('plan')
        .order_by('-end_date')
        .first()
    )
    if sub and sub.plan_id:
        return sub.plan.max_users or 1
    # সাবস্ক্রিপশন না থাকলে শুধু মালিক (১ ইউজার)
    return 1


def can_add_staff_login(shop, exclude_staff_id=None):
    max_users = get_active_plan_max_users(shop)
    qs = Staff.objects.filter(shop=shop, is_active=True).exclude(login_id='')
    if exclude_staff_id:
        qs = qs.exclude(pk=exclude_staff_id)
    staff_count = qs.count()
    owners = ShopUser.objects.filter(shop=shop, is_active=True, is_owner=True).count()
    total = owners + staff_count
    return total < max_users, max_users, total
