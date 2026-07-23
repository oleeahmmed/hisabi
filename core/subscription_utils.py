"""সাবস্ক্রিপশন সক্রিয় কিনা — শুধু ক্রেডিট/পেইড মাসিক সাবস্ক্রিপশন।"""
import calendar
from datetime import date, timedelta

from django.utils import timezone

from accounts.models import ShopSubscription


def add_calendar_months(d, months):
    """ক্যালেন্ডার মাস যোগ — মাসের শেষ দিন clamp করা হয়।"""
    months = int(months or 0)
    if months == 0:
        return d
    year, month, day = d.year, d.month, d.day
    month += months
    while month > 12:
        year += 1
        month -= 12
    while month < 1:
        year -= 1
        month += 12
    day = min(day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def get_effective_paid_until(shop):
    """দোকানের কার্যকর মেয়াদ শেষ তারিখ (paid_until বা সর্বশেষ পরিশোধিত সাবস্ক্রিপশন)।"""
    ends = []
    if shop.paid_until:
        ends.append(shop.paid_until)
    latest = (
        ShopSubscription.objects.filter(
            shop=shop,
            payment_status=ShopSubscription.PaymentStatus.PAID,
        )
        .order_by('-end_date')
        .first()
    )
    if latest:
        ends.append(latest.end_date)
    return max(ends) if ends else None


def format_bn_date(d):
    if not d:
        return '—'
    return d.strftime('%d/%m/%Y')


def get_subscription_status(shop):
    """ক্রেডিট-ভিত্তিক মাসিক সাবস্ক্রিপশন স্ট্যাটাস (ট্রায়াল নেই)।"""
    if not shop:
        return {
            'is_active': False,
            'on_trial': False,
            'trial_ends': None,
            'paid_until': None,
            'reason': 'no_shop',
            'message': 'দোকান পাওয়া যায়নি।',
            'days_remaining': 0,
            'is_extension_ready': False,
            'next_period_start': None,
            'next_period_end': None,
            'billing': 'monthly',
            'current_subscription': None,
        }

    today = timezone.localdate()
    sub = (
        ShopSubscription.objects.filter(shop=shop)
        .select_related('plan')
        .order_by('-end_date', '-start_date')
        .first()
    )
    paid_until = get_effective_paid_until(shop)

    is_active = False
    reason = 'expired'
    message = 'সাবস্ক্রিপশন নেই বা মেয়াদ শেষ। ক্রেডিট দিয়ে মাসিক প্ল্যান সাবস্ক্রাইব করুন।'
    days_remaining = 0

    if paid_until and paid_until >= today:
        is_active = True
        reason = 'paid'
        days_remaining = (paid_until - today).days
        plan_name = ''
        if sub and sub.payment_status == ShopSubscription.PaymentStatus.PAID:
            plan_name = f' "{sub.plan.name}"'
        message = (
            f'মাসিক সাবস্ক্রিপশন{plan_name} সক্রিয় — '
            f'{format_bn_date(paid_until)} পর্যন্ত ({days_remaining} দিন বাকি)।'
        )
    elif sub and sub.payment_status == ShopSubscription.PaymentStatus.PAID and sub.end_date >= today:
        is_active = True
        reason = 'subscription_record'
        paid_until = sub.end_date
        days_remaining = (sub.end_date - today).days
        message = (
            f'প্ল্যান "{sub.plan.name}" সক্রিয় — '
            f'{format_bn_date(sub.end_date)} পর্যন্ত ({days_remaining} দিন বাকি)।'
        )

    is_extension_ready = bool(
        paid_until and paid_until >= today and reason in ('paid', 'subscription_record', 'paid_until')
    )
    if is_extension_ready:
        next_start = paid_until + timedelta(days=1)
        next_end = add_calendar_months(paid_until, 1)
    else:
        next_start = today
        next_end = add_calendar_months(today, 1)

    sub_data = None
    if sub:
        sub_data = {
            'id': sub.id,
            'plan_id': sub.plan_id,
            'plan_name': sub.plan.name,
            'plan_price': str(sub.plan.price_monthly),
            'start_date': sub.start_date,
            'end_date': sub.end_date,
            'payment_status': sub.payment_status,
        }

    return {
        'is_active': is_active,
        'on_trial': False,
        'trial_ends': None,
        'paid_until': paid_until,
        'reason': reason,
        'message': message,
        'days_remaining': days_remaining,
        'billing': 'monthly',
        'is_extension_ready': is_extension_ready,
        'next_period_start': next_start,
        'next_period_end': next_end,
        'current_subscription': sub_data,
        'shop_name': shop.name,
        'member_id': shop.member_id,
    }


def is_subscription_active(shop):
    return get_subscription_status(shop)['is_active']


def apply_subscription_renewal(shop, plan, months=1):
    """
    মাসিক সাবস্ক্রিপশন সক্রিয়/নবায়ন (ক্রেডিট ডেবিটের পর)।
    সক্রিয় থাকলে মেয়াদ শেষের পর থেকে মাস যোগ হয়।
    মেয়াদ শেষ হলে আজ থেকে নতুন করে শুরু।
    """
    today = timezone.localdate()
    months = max(1, int(months or 1))

    paid_until = get_effective_paid_until(shop)
    is_extension = bool(paid_until and paid_until >= today)

    if is_extension:
        start = paid_until + timedelta(days=1)
        end = add_calendar_months(paid_until, months)
        if end < start:
            end = add_calendar_months(start, months) - timedelta(days=1)
            if end < start:
                end = add_calendar_months(start, months)
    else:
        start = today
        end = add_calendar_months(today, months)

    ShopSubscription.objects.filter(
        shop=shop,
        payment_status=ShopSubscription.PaymentStatus.PAID,
        end_date__lt=today,
    ).update(payment_status=ShopSubscription.PaymentStatus.EXPIRED)

    sub = ShopSubscription.objects.create(
        shop=shop,
        plan=plan,
        start_date=start,
        end_date=end,
        payment_status=ShopSubscription.PaymentStatus.PAID,
    )
    shop.paid_until = end
    # ট্রায়াল সম্পূর্ণ বন্ধ — ক্রেডিট সাবস্ক্রিপশনই একমাত্র পথ
    if getattr(shop, 'on_trial', False):
        shop.on_trial = False
        shop.save(update_fields=['paid_until', 'on_trial'])
    else:
        shop.save(update_fields=['paid_until'])
    sub._hk_is_extension = is_extension
    sub._hk_previous_end = paid_until if is_extension else None
    return sub
