from django.db import models

from core.choices import ContractStatus
from core.models import ShopScopedModel


class InstallmentFormTemplate(ShopScopedModel):
    class TemplateType(models.TextChoices):
        MOBILE = 'mobile', 'মোবাইল কিস্তি বিক্রয় ফরম'
        SIMPLE = 'simple', 'সহজ কিস্তিতে পণ্য বিক্রয় ফরম'

    name = models.CharField(max_length=150, verbose_name='টেমপ্লেট নাম')
    template_type = models.CharField(max_length=20, choices=TemplateType.choices, verbose_name='ধরন')
    is_default = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'কিস্তি ফরম টেমপ্লেট'
        verbose_name_plural = 'কিস্তি ফরম টেমপ্লেটসমূহ'

    def __str__(self):
        return self.name


class InstallmentTerms(ShopScopedModel):
    terms_text = models.JSONField(
        default=list,
        help_text='৬টি শর্তাবলী — JSON array of strings',
        verbose_name='শর্তাবলী',
    )
    is_default = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'কিস্তি শর্তাবলী'
        verbose_name_plural = 'কিস্তি শর্তাবলীসমূহ'

    def __str__(self):
        return f'শর্তাবলী — {self.shop}'


class InstallmentContract(ShopScopedModel):
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.PROTECT,
        related_name='installment_contracts',
        verbose_name='ক্রেতা',
    )
    guarantor = models.ForeignKey(
        'parties.Guarantor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contracts',
        verbose_name='জামিনদার',
    )
    assigned_staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_installment_contracts',
        verbose_name='দায়িত্বপ্রাপ্ত স্টাফ',
    )
    member_no = models.CharField(max_length=30, blank=True, verbose_name='সদস্য নম্বর')
    receipt_no = models.CharField(max_length=50, blank=True, verbose_name='রশিদ নং')
    form_type = models.CharField(max_length=100, verbose_name='ফরমের ধরন')
    contract_date = models.DateField(verbose_name='চুক্তির তারিখ')
    photo = models.ImageField(upload_to='installments/photos/', blank=True, null=True, verbose_name='ছবি')
    status = models.CharField(
        max_length=20,
        choices=ContractStatus.choices,
        default=ContractStatus.ACTIVE,
        verbose_name='অবস্থা',
    )
    terms = models.ForeignKey(
        InstallmentTerms,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contracts',
        verbose_name='শর্তাবলী',
    )
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'কিস্তি চুক্তি'
        verbose_name_plural = 'কিস্তি চুক্তিসমূহ'
        ordering = ['-contract_date', '-id']

    def __str__(self):
        return f'চুক্তি #{self.id} — {self.customer}'


class InstallmentProduct(models.Model):
    contract = models.OneToOneField(
        InstallmentContract,
        on_delete=models.CASCADE,
        related_name='product_info',
        verbose_name='চুক্তি',
    )
    product_name = models.CharField(max_length=200, verbose_name='পণ্যের নাম')
    brand_model = models.CharField(max_length=150, blank=True, verbose_name='ব্র্যান্ড/মডেল')
    serial_code = models.CharField(max_length=100, blank=True, verbose_name='সিরিয়াল/কোড নং')
    color_warranty = models.CharField(max_length=150, blank=True, verbose_name='রঙ/ওয়ারেন্টি')
    product = models.ForeignKey(
        'inventory.Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='installment_products',
        verbose_name='পণ্য (স্টক)',
    )

    class Meta:
        verbose_name = 'কিস্তি পণ্য'
        verbose_name_plural = 'কিস্তি পণ্যসমূহ'

    def __str__(self):
        return self.product_name


class InstallmentProductLine(models.Model):
    contract = models.ForeignKey(
        InstallmentContract,
        on_delete=models.CASCADE,
        related_name='product_lines',
        verbose_name='চুক্তি',
    )
    product = models.ForeignKey(
        'inventory.Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='installment_lines',
        verbose_name='পণ্য',
    )
    product_name = models.CharField(max_length=200, verbose_name='পণ্যের নাম')
    qty = models.DecimalField(max_digits=14, decimal_places=3, default=1, verbose_name='পরিমাণ')
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='বিক্রয় মূল্য')
    vat_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ভ্যাট')
    total = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মোট')

    class Meta:
        verbose_name = 'কিস্তি পণ্য লাইন'
        verbose_name_plural = 'কিস্তি পণ্য লাইনসমূহ'

    def __str__(self):
        return f'{self.product_name} x {self.qty}'


class InstallmentSchedule(models.Model):
    class InstallmentType(models.TextChoices):
        MONTHLY = 'monthly', 'মাসিক'
        WEEKLY = 'weekly', 'সাপ্তাহিক'
        DAILY = 'daily', 'দৈনিক'

    contract = models.OneToOneField(
        InstallmentContract,
        on_delete=models.CASCADE,
        related_name='schedule',
        verbose_name='চুক্তি',
    )
    total_price = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মোট মূল্য')
    down_payment = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ডাউন পেমেন্ট')
    due_amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='বাকি টাকা')
    installment_count = models.PositiveIntegerField(verbose_name='মোট কিস্তি সংখ্যা')
    installment_amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='প্রতি কিস্তি পরিমাণ')
    installment_type = models.CharField(
        max_length=20,
        choices=InstallmentType.choices,
        default=InstallmentType.MONTHLY,
        verbose_name='কিস্তির ধরন',
    )
    first_date = models.DateField(verbose_name='প্রথম কিস্তি তারিখ')
    last_date = models.DateField(verbose_name='শেষ কিস্তি তারিখ')

    class Meta:
        verbose_name = 'কিস্তি সময়সূচি'
        verbose_name_plural = 'কিস্তি সময়সূচিসমূহ'

    def __str__(self):
        return f'সময়সূচি — চুক্তি #{self.contract_id}'


class InstallmentPayment(models.Model):
    class PaymentStatus(models.TextChoices):
        PENDING = 'pending', 'বকেয়া'
        PARTIAL = 'partial', 'আংশিক'
        PAID = 'paid', 'পরিশোধিত'
        OVERDUE = 'overdue', 'মেয়াদোত্তীর্ণ'

    contract = models.ForeignKey(
        InstallmentContract,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='চুক্তি',
    )
    installment_no = models.PositiveIntegerField(verbose_name='কিস্তি নং')
    due_date = models.DateField(verbose_name='নির্ধারিত তারিখ')
    due_amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='কিস্তি পরিমাণ')
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='পরিশোধিত')
    paid_date = models.DateField(null=True, blank=True, verbose_name='পরিশোধের তারিখ')
    late_charge = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='জরিমানা')
    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        verbose_name='অবস্থা',
    )
    collected_by = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='installment_payments',
        verbose_name='আদায়কারী',
    )

    class Meta:
        verbose_name = 'কিস্তি পেমেন্ট'
        verbose_name_plural = 'কিস্তি পেমেন্টসমূহ'
        unique_together = [['contract', 'installment_no']]
        ordering = ['installment_no']

    def __str__(self):
        return f'কিস্তি {self.installment_no} — {self.contract}'


class InstallmentDefaultCharge(models.Model):
    payment = models.ForeignKey(
        InstallmentPayment,
        on_delete=models.CASCADE,
        related_name='default_charges',
        verbose_name='পেমেন্ট',
    )
    charge_percent = models.DecimalField(max_digits=5, decimal_places=2, default=10, verbose_name='শতাংশ')
    charge_amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='জরিমানা পরিমাণ')
    applied_date = models.DateField(auto_now_add=True)

    class Meta:
        verbose_name = 'বকেয়া জরিমানা'
        verbose_name_plural = 'বকেয়া জরিমানাসমূহ'

    def __str__(self):
        return f'{self.charge_amount} ({self.charge_percent}%)'


class InstallmentCollection(ShopScopedModel):
    contract = models.ForeignKey(
        InstallmentContract,
        on_delete=models.CASCADE,
        related_name='collections',
        verbose_name='চুক্তি',
    )
    payment = models.ForeignKey(
        InstallmentPayment,
        on_delete=models.CASCADE,
        related_name='collections',
        verbose_name='কিস্তি',
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    date = models.DateField(verbose_name='তারিখ')
    receipt_no = models.CharField(max_length=50, blank=True, verbose_name='রসিদ নং')
    profit_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='লাভ')
    note = models.CharField(max_length=255, blank=True, verbose_name='নোট')
    staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='installment_collections',
        verbose_name='স্টাফ',
    )

    class Meta:
        verbose_name = 'কিস্তি কালেকশন'
        verbose_name_plural = 'কিস্তি কালেকশনসমূহ'
        ordering = ['-date']

    def __str__(self):
        return f'{self.amount} — {self.date}'


class InstallmentSMSReminder(models.Model):
    class SMSStatus(models.TextChoices):
        PENDING = 'pending', 'অপেক্ষমাণ'
        SENT = 'sent', 'পাঠানো'
        FAILED = 'failed', 'ব্যর্থ'

    contract = models.ForeignKey(
        InstallmentContract,
        on_delete=models.CASCADE,
        related_name='sms_reminders',
        verbose_name='চুক্তি',
    )
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='পাঠানোর সময়')
    message = models.TextField(verbose_name='বার্তা')
    status = models.CharField(max_length=20, choices=SMSStatus.choices, default=SMSStatus.PENDING)

    class Meta:
        verbose_name = 'কিস্তি SMS রিমাইন্ডার'
        verbose_name_plural = 'কিস্তি SMS রিমাইন্ডারসমূহ'

    def __str__(self):
        return f'SMS — চুক্তি #{self.contract_id}'


class InstallmentOwnershipTransfer(models.Model):
    contract = models.ForeignKey(
        InstallmentContract,
        on_delete=models.CASCADE,
        related_name='ownership_transfers',
        verbose_name='চুক্তি',
    )
    transfer_date = models.DateField(verbose_name='হস্তান্তর তারিখ')
    note = models.TextField(blank=True, verbose_name='নোট')

    class Meta:
        verbose_name = 'মালিকানা হস্তান্তর'
        verbose_name_plural = 'মালিকানা হস্তান্তরসমূহ'

    def __str__(self):
        return f'হস্তান্তর — চুক্তি #{self.contract_id}'


class StaffCustomerAssignment(ShopScopedModel):
    staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.CASCADE,
        related_name='customer_assignments',
        verbose_name='স্টাফ',
    )
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.CASCADE,
        related_name='staff_assignments',
        verbose_name='ক্রেতা',
    )

    class Meta:
        verbose_name = 'স্টাফ-ক্রেতা বরাদ্দ'
        verbose_name_plural = 'স্টাফ-ক্রেতা বরাদ্দসমূহ'
        unique_together = [['staff', 'customer']]

    def __str__(self):
        return f'{self.staff} → {self.customer}'


class InstallmentDateRequest(ShopScopedModel):
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.CASCADE,
        related_name='installment_date_requests',
        verbose_name='ক্রেতা',
    )
    date = models.DateField(verbose_name='তারিখ')
    description = models.TextField(blank=True, verbose_name='বর্ণনা')

    class Meta:
        verbose_name = 'অনুরোধকৃত কিস্তির তারিখ'
        verbose_name_plural = 'অনুরোধকৃত কিস্তির তারিখসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.customer} — {self.date}'
