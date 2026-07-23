from django.contrib.auth.models import AbstractUser
from django.db import models

from core.models import TimestampedModel
from core.validators import validate_bd_phone


class BusinessType(models.Model):
    code = models.SlugField(max_length=50, unique=True)
    name_bn = models.CharField(max_length=100, verbose_name='নাম (বাংলা)')
    name_en = models.CharField(max_length=100, blank=True, verbose_name='নাম (ইংরেজি)')
    module_flags = models.JSONField(
        default=dict,
        blank=True,
        help_text='e.g. {"stock": true, "installment": true, "somiti": false}',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'ব্যবসার ধরন'
        verbose_name_plural = 'ব্যবসার ধরনসমূহ'
        ordering = ['name_bn']

    def __str__(self):
        return self.name_bn


class User(AbstractUser):
    phone = models.CharField(
        max_length=11,
        blank=True,
        validators=[validate_bd_phone],
        verbose_name='মোবাইল',
    )
    member_id = models.CharField(max_length=30, blank=True, verbose_name='সদস্য আইডি')
    default_shop = models.ForeignKey(
        'tenants.Shop',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='default_users',
        verbose_name='ডিফল্ট দোকান',
    )

    class Meta:
        verbose_name = 'ব্যবহারকারী'
        verbose_name_plural = 'ব্যবহারকারীগণ'

    def __str__(self):
        return self.get_full_name() or self.username


class Permission(models.Model):
    codename = models.CharField(max_length=100, unique=True)
    name_bn = models.CharField(max_length=150, verbose_name='নাম')
    module = models.CharField(max_length=50, verbose_name='মডিউল')

    class Meta:
        verbose_name = 'অনুমতি'
        verbose_name_plural = 'অনুমতিসমূহ'
        ordering = ['module', 'codename']

    def __str__(self):
        return self.name_bn


class Role(models.Model):
    shop = models.ForeignKey('tenants.Shop', on_delete=models.CASCADE, related_name='roles')
    name = models.CharField(max_length=100, verbose_name='ভূমিকার নাম')
    permissions = models.ManyToManyField(Permission, blank=True, related_name='roles')
    permission_json = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = 'ভূমিকা'
        verbose_name_plural = 'ভূমিকাসমূহ'
        unique_together = [['shop', 'name']]

    def __str__(self):
        return f'{self.name} — {self.shop.name}'


class ShopUser(models.Model):
    shop = models.ForeignKey('tenants.Shop', on_delete=models.CASCADE, related_name='shop_users')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shop_memberships')
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='shop_users',
    )
    is_owner = models.BooleanField(default=False, verbose_name='মালিক')
    can_collect = models.BooleanField(default=False, verbose_name='কালেকশন করতে পারবে')
    can_sell = models.BooleanField(default=False, verbose_name='বিক্রয় করতে পারবে')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'দোকান ব্যবহারকারী'
        verbose_name_plural = 'দোকান ব্যবহারকারীগণ'
        unique_together = [['shop', 'user']]

    def __str__(self):
        return f'{self.user} @ {self.shop}'


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100, verbose_name='প্ল্যান')
    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='মাসিক মূল্য')
    max_users = models.PositiveIntegerField(default=1, verbose_name='সর্বোচ্চ ইউজার')
    sms_quota = models.PositiveIntegerField(default=0, verbose_name='SMS কোটা')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'সাবস্ক্রিপশন প্ল্যান'
        verbose_name_plural = 'সাবস্ক্রিপশন প্ল্যানসমূহ'

    def __str__(self):
        return self.name


class ShopSubscription(models.Model):
    class PaymentStatus(models.TextChoices):
        PENDING = 'pending', 'অপেক্ষমাণ'
        PAID = 'paid', 'পরিশোধিত'
        EXPIRED = 'expired', 'মেয়াদোত্তীর্ণ'

    shop = models.ForeignKey('tenants.Shop', on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT, related_name='subscriptions')
    start_date = models.DateField(verbose_name='শুরুর তারিখ')
    end_date = models.DateField(verbose_name='শেষ তারিখ')
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )

    class Meta:
        verbose_name = 'দোকান সাবস্ক্রিপশন'
        verbose_name_plural = 'দোকান সাবস্ক্রিপশনসমূহ'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.shop} — {self.plan}'


class SubscriptionRenewalRequest(models.Model):
    """ইউজার পেমেন্ট প্রুফ দিয়ে নবায়ন অনুরোধ — সুপার অ্যাডমিন ভেরিফাই করে।"""

    class PaymentMethod(models.TextChoices):
        BKASH = 'bkash', 'bKash'
        NAGAD = 'nagad', 'Nagad'
        ROCKET = 'rocket', 'Rocket'

    class Status(models.TextChoices):
        PENDING = 'pending', 'অপেক্ষমাণ'
        APPROVED = 'approved', 'অনুমোদিত'
        REJECTED = 'rejected', 'প্রত্যাখ্যাত'

    MAX_REQUESTS_PER_MONTH = 3

    shop = models.ForeignKey(
        'tenants.Shop',
        on_delete=models.CASCADE,
        related_name='renewal_requests',
        verbose_name='দোকান',
    )
    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name='renewal_requests',
        verbose_name='প্ল্যান',
    )
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='renewal_requests',
        verbose_name='অনুরোধকারী',
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        verbose_name='পেমেন্ট মাধ্যম',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='পরিমাণ')
    transaction_reference = models.CharField(max_length=80, verbose_name='ট্রানজেকশন/রেফারেন্স')
    sender_mobile = models.CharField(max_length=15, blank=True, verbose_name='প্রেরকের মোবাইল')
    note = models.TextField(blank=True, verbose_name='ইউজার নোট')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='স্ট্যাটাস',
    )
    admin_comment = models.TextField(blank=True, verbose_name='অ্যাডমিন মন্তব্য')
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_renewals',
        verbose_name='রিভিউ করেছেন',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='রিভিউ সময়')
    months = models.PositiveIntegerField(default=1, verbose_name='মাসের সংখ্যা')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'সাবস্ক্রিপশন নবায়ন অনুরোধ'
        verbose_name_plural = 'সাবস্ক্রিপশন নবায়ন অনুরোধসমূহ'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.shop} — {self.get_payment_method_display()} — {self.status}'


class LoginSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_sessions')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    device = models.CharField(max_length=255, blank=True)
    logged_in_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'লগইন সেশন'
        verbose_name_plural = 'লগইন সেশনসমূহ'
        ordering = ['-logged_in_at']

    def __str__(self):
        return f'{self.user} @ {self.logged_in_at}'


class ShopWallet(TimestampedModel):
    shop = models.OneToOneField(
        'tenants.Shop',
        on_delete=models.CASCADE,
        related_name='wallet',
        verbose_name='দোকান',
    )
    balance = models.DecimalField(
        max_digits=12, decimal_places=2, default=0, verbose_name='ব্যালেন্স (টাকা)',
    )

    class Meta:
        verbose_name = 'দোকান ওয়ালেট'
        verbose_name_plural = 'দোকান ওয়ালেট'

    def __str__(self):
        return f'{self.shop} — ৳{self.balance}'


class CreditAddRequest(TimestampedModel):
    class PaymentMethod(models.TextChoices):
        BKASH = 'bkash', 'bKash'
        NAGAD = 'nagad', 'Nagad'
        ROCKET = 'rocket', 'Rocket'

    class Status(models.TextChoices):
        PENDING = 'pending', 'অপেক্ষমাণ'
        APPROVED = 'approved', 'অনুমোদিত'
        REJECTED = 'rejected', 'প্রত্যাখ্যাত'

    MAX_PENDING = 2
    MAX_PER_MONTH = 10

    shop = models.ForeignKey(
        'tenants.Shop', on_delete=models.CASCADE, related_name='credit_requests',
    )
    requested_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='credit_requests',
    )
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_reference = models.CharField(max_length=80)
    sender_mobile = models.CharField(max_length=15, blank=True)
    note = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    admin_comment = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_credits',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'ক্রেডিট যোগ অনুরোধ'
        verbose_name_plural = 'ক্রেডিট যোগ অনুরোধসমূহ'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.shop} +৳{self.amount} ({self.status})'


class WalletLedger(TimestampedModel):
    class EntryType(models.TextChoices):
        CREDIT_TOPUP = 'credit_topup', 'ক্রেডিট যোগ'
        SUBSCRIBE = 'subscribe', 'সাবস্ক্রিপশন'
        RENEW = 'renew', 'নবায়ন'
        SMS_BUY = 'sms_buy', 'SMS ক্রয়'
        AUTO_RENEW = 'auto_renew', 'অটো রিনিউ'
        ADJUST = 'adjust', 'সমন্বয়'

    shop = models.ForeignKey(
        'tenants.Shop', on_delete=models.CASCADE, related_name='wallet_ledgers',
    )
    entry_type = models.CharField(max_length=20, choices=EntryType.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reference = models.CharField(max_length=120, blank=True)
    note = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='wallet_ledgers',
    )

    class Meta:
        verbose_name = 'ওয়ালেট লেজার'
        verbose_name_plural = 'ওয়ালেট লেজার'
        ordering = ['-created_at']
