from django.db import models

from core.models import ShopScopedModel


class SMSTemplate(ShopScopedModel):
    class Trigger(models.TextChoices):
        DUE_REMINDER = 'due_reminder', 'বাকি স্মারক'
        MONTHLY = 'monthly', 'মাসিক'
        INSTALLMENT = 'installment', 'কিস্তি'
        CUSTOM = 'custom', 'কাস্টম'

    name = models.CharField(max_length=100, verbose_name='টেমপ্লেট নাম')
    body = models.TextField(verbose_name='বার্তা')
    trigger = models.CharField(max_length=20, choices=Trigger.choices, verbose_name='ট্রিগার')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'SMS টেমপ্লেট'
        verbose_name_plural = 'SMS টেমপ্লেটসমূহ'

    def __str__(self):
        return self.name


class SMSLog(ShopScopedModel):
    class SMSStatus(models.TextChoices):
        PENDING = 'pending', 'অপেক্ষমাণ'
        SENT = 'sent', 'পাঠানো'
        FAILED = 'failed', 'ব্যর্থ'

    recipient_phone = models.CharField(max_length=11, verbose_name='প্রাপক')
    message = models.TextField(verbose_name='বার্তা')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='পাঠানোর সময়')
    status = models.CharField(max_length=20, choices=SMSStatus.choices, default=SMSStatus.PENDING)
    cost = models.DecimalField(max_digits=8, decimal_places=2, default=0, verbose_name='খরচ')
    template = models.ForeignKey(
        SMSTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs',
    )
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        verbose_name = 'SMS লগ'
        verbose_name_plural = 'SMS লগসমূহ'
        ordering = ['-sent_at', '-id']

    def __str__(self):
        return f'{self.recipient_phone} — {self.status}'


class SMSQuota(ShopScopedModel):
    month = models.DateField(verbose_name='মাস')
    monthly_limit = models.PositiveIntegerField(default=0, verbose_name='মাসিক সীমা')
    used_count = models.PositiveIntegerField(default=0, verbose_name='ব্যবহৃত')

    class Meta:
        verbose_name = 'SMS কোটা'
        verbose_name_plural = 'SMS কোটাসমূহ'
        unique_together = [['shop', 'month']]

    def __str__(self):
        return f'{self.shop} — {self.month}: {self.used_count}/{self.monthly_limit}'


class NotificationSetting(ShopScopedModel):
    auto_due_sms = models.BooleanField(default=True, verbose_name='স্বয়ংক্রিয় বাকি SMS')
    low_stock_alert = models.BooleanField(default=True, verbose_name='স্টক সতর্কতা')
    sms_on_sale = models.BooleanField(default=False, verbose_name='বিক্রয়ে SMS')
    sms_on_installment_due = models.BooleanField(default=True, verbose_name='কিস্তি বকেয়ায় SMS')
    reminder_days_before = models.PositiveIntegerField(default=3, verbose_name='কত দিন আগে স্মারক')

    class Meta:
        verbose_name = 'নোটিফিকেশন সেটিং'
        verbose_name_plural = 'নোটিফিকেশন সেটিংসমূহ'

    def __str__(self):
        return f'সেটিং — {self.shop}'


class SMSWallet(ShopScopedModel):
    balance = models.PositiveIntegerField(default=67, verbose_name='SMS ব্যালেন্স')

    class Meta:
        verbose_name = 'SMS ওয়ালেট'
        verbose_name_plural = 'SMS ওয়ালেটসমূহ'

    def __str__(self):
        return f'SMS: {self.balance}'


class SMSPurchaseRecord(ShopScopedModel):
    package_label = models.CharField(max_length=100, verbose_name='প্যাকেজ')
    sms_count = models.PositiveIntegerField(verbose_name='SMS সংখ্যা')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='মূল্য')

    class Meta:
        verbose_name = 'SMS ক্রয়'
        verbose_name_plural = 'SMS ক্রয়সমূহ'
        ordering = ['-created_at']

    def __str__(self):
        return self.package_label


class SMSBroadcastRequest(ShopScopedModel):
    date = models.DateField(verbose_name='তারিখ')
    message = models.TextField(verbose_name='বার্তা')
    char_count = models.PositiveIntegerField(default=0, verbose_name='অক্ষর')
    sms_parts = models.PositiveIntegerField(default=1, verbose_name='SMS সংখ্যা')
    status = models.CharField(max_length=20, default='pending', verbose_name='স্ট্যাটাস')

    class Meta:
        verbose_name = 'SMS অনুরোধ'
        verbose_name_plural = 'SMS অনুরোধসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.date} — {self.char_count} chars'
