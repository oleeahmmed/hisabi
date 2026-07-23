from django.db import models

from core.validators import validate_bd_phone


class Shop(models.Model):
    """দোকান — একই ডাটাবেসে shop FK দিয়ে ডেটা আলাদা (single-tenant / SQLite)."""

    member_id = models.CharField(max_length=30, unique=True, verbose_name='সদস্য আইডি')
    name = models.CharField(max_length=200, verbose_name='দোকানের নাম')
    proprietor = models.CharField(max_length=150, blank=True, verbose_name='প্রোপাইটর')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    phone = models.CharField(max_length=11, validators=[validate_bd_phone], verbose_name='মোবাইল')
    logo = models.ImageField(upload_to='shops/logos/', blank=True, null=True)
    business_type = models.ForeignKey(
        'accounts.BusinessType',
        on_delete=models.PROTECT,
        related_name='shops',
        verbose_name='ব্যবসার ধরন',
    )
    is_active = models.BooleanField(default=True, verbose_name='সক্রিয়')
    paid_until = models.DateField(null=True, blank=True, verbose_name='সাবস্ক্রিপশন মেয়াদ')
    # লেগেসি ফিল্ড — ট্রায়াল বন্ধ; ক্রেডিট সাবস্ক্রিপশনই একমাত্র পথ। সবসময় False রাখুন।
    on_trial = models.BooleanField(default=False, verbose_name='ট্রায়াল (বন্ধ)')
    auto_renew = models.BooleanField(default=False, verbose_name='অটো রিনিউ')
    auto_renew_plan = models.ForeignKey(
        'accounts.SubscriptionPlan',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='auto_renew_shops',
        verbose_name='অটো রিনিউ প্ল্যান',
    )
    created_on = models.DateField(auto_now_add=True, verbose_name='তৈরির তারিখ')
    enabled_modules = models.JSONField(
        default=list,
        blank=True,
        verbose_name='সক্রিয় মডিউল',
        help_text='মালিক যে মডিউল চয়ন করেছেন',
    )
    modules_configured = models.BooleanField(
        default=False,
        verbose_name='মডিউল সেটআপ সম্পন্ন',
    )

    class Meta:
        verbose_name = 'দোকান'
        verbose_name_plural = 'দোকানসমূহ'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.member_id})'
