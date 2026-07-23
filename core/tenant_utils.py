"""লগইন ইউজার অনুযায়ী সঠিক দোকান (tenant) বেছে নেওয়া।"""


def resolve_request_tenant(request):
    """
    JWT/সেশন ইউজারের default_shop বা ShopUser/Staff থেকে tenant।
    অতিথি হলে প্রথম সক্রিয় দোকান।
    """
    user = getattr(request, 'user', None)
    if user and getattr(user, 'is_authenticated', False):
        default_shop = getattr(user, 'default_shop', None)
        if default_shop and default_shop.is_active:
            return default_shop

        from accounts.models import ShopUser

        membership = (
            ShopUser.objects.filter(user=user, is_active=True, shop__is_active=True)
            .select_related('shop')
            .order_by('-is_owner', 'shop_id')
            .first()
        )
        if membership:
            return membership.shop

        from parties.models import Staff

        staff = (
            Staff.objects.filter(user=user, is_active=True, shop__is_active=True)
            .select_related('shop')
            .first()
        )
        if staff:
            return staff.shop

        if user.is_staff or user.is_superuser:
            from tenants.models import Shop

            return Shop.objects.filter(is_active=True).order_by('pk').first()

    from tenants.models import Shop

    return Shop.objects.filter(is_active=True).order_by('pk').first()


def bind_request_tenant(request):
    tenant = resolve_request_tenant(request)
    request.tenant = tenant
    request.current_shop = tenant
    return tenant
