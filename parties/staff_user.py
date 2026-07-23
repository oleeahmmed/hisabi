"""স্টাফ (সাব-ইউজার) → Django User + ShopUser সিঙ্ক — লগইন ও দোকান অ্যাক্সেস।"""
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.exceptions import ValidationError

from accounts.models import ShopUser


def sync_staff_login_user(staff, shop, raw_password=None):
    """
    login_id দিয়ে User তৈরি/আপডেট; Staff.user ও ShopUser লিংক।
    প্যারেন্ট দোকানের subscription/SMS একই tenant দিয়ে ব্যবহার হবে।
    """
    if not shop:
        return None

    login_id = (staff.login_id or '').strip()
    if not login_id:
        if staff.user_id:
            _deactivate_staff_user(staff)
        return None

    User = get_user_model()
    password = (raw_password or staff.login_password or '').strip()
    if not password and not staff.user_id:
        raise ValidationError({'login_password': 'লগইনের জন্য পাসওয়ার্ড দিন।'})

    if User.objects.filter(username=login_id).exclude(pk=staff.user_id or 0).exists():
        raise ValidationError({'login_id': 'এই লগইন আইডি অন্য কেউ ব্যবহার করছে।'})

    with transaction.atomic():
        user = staff.user
        if user is None:
            user = User(
                username=login_id,
                phone=staff.phone or '',
                first_name=(staff.name or '')[:150],
                member_id=shop.member_id,
                default_shop=shop,
                is_staff=False,
                is_superuser=False,
            )
        else:
            user.username = login_id
            user.phone = staff.phone or user.phone
            user.first_name = (staff.name or '')[:150]
            user.default_shop = shop
            user.member_id = shop.member_id

        user.is_active = staff.is_active
        if password:
            user.set_password(password)
        user.save()

        ShopUser.objects.update_or_create(
            shop=shop,
            user=user,
            defaults={'is_owner': False, 'is_active': staff.is_active},
        )

        staff.user = user
        staff.main_user_phone = staff.main_user_phone or shop.phone
        staff.save(update_fields=['user', 'main_user_phone'])

    return user


def _deactivate_staff_user(staff):
    if not staff.user_id:
        return
    user = staff.user
    user.is_active = False
    user.save(update_fields=['is_active'])
    ShopUser.objects.filter(user=user, shop=staff.shop).update(is_active=False)


def deactivate_staff_login(staff):
    _deactivate_staff_user(staff)
