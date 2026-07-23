from django.db import models

from core.choices import PaymentMethod, PaymentType
from core.models import ShopScopedModel


class Sale(ShopScopedModel):
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales',
        verbose_name='ক্রেতা',
    )
    invoice_no = models.CharField(max_length=50, blank=True, verbose_name='ইনভয়েস নং')
    date = models.DateField(verbose_name='তারিখ')
    payment_type = models.CharField(max_length=10, choices=PaymentType.choices, verbose_name='পেমেন্ট ধরন')
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট')
    paid = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='পরিশোধিত')
    due = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বাকি')
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ছাড়')
    staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales',
        verbose_name='স্টাফ',
    )
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'বিক্রয়'
        verbose_name_plural = 'বিক্রয়সমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'বিক্রয় #{self.id} — {self.date}'


class SaleLine(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('inventory.Product', on_delete=models.PROTECT, related_name='sale_lines')
    qty = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='পরিমাণ')
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='বিক্রয় মূল্য')
    vat_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ভ্যাট')
    total = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মোট')

    class Meta:
        verbose_name = 'বিক্রয় লাইন'
        verbose_name_plural = 'বিক্রয় লাইনসমূহ'

    def __str__(self):
        return f'{self.product} x {self.qty}'


class SaleReturn(ShopScopedModel):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='returns')
    date = models.DateField(verbose_name='তারিখ')
    reason = models.TextField(blank=True, verbose_name='কারণ')
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট')

    class Meta:
        verbose_name = 'বিক্রয় ফেরত'
        verbose_name_plural = 'বিক্রয় ফেরতসমূহ'

    def __str__(self):
        return f'ফেরত — বিক্রয় #{self.sale_id}'


class SaleReturnLine(models.Model):
    sale_return = models.ForeignKey(SaleReturn, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('inventory.Product', on_delete=models.PROTECT, related_name='sale_return_lines')
    qty = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='পরিমাণ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='টাকা')

    class Meta:
        verbose_name = 'বিক্রয় ফেরত লাইন'
        verbose_name_plural = 'বিক্রয় ফেরত লাইনসমূহ'

    def __str__(self):
        return f'{self.product} x {self.qty}'


class SalePayment(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='payments')
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    method = models.CharField(max_length=10, choices=PaymentMethod.choices, verbose_name='পদ্ধতি')
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = 'বিক্রয় পেমেন্ট'
        verbose_name_plural = 'বিক্রয় পেমেন্টসমূহ'

    def __str__(self):
        return f'{self.amount} — {self.date}'


class DueCollection(ShopScopedModel):
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.CASCADE,
        related_name='due_collections',
        verbose_name='ক্রেতা',
    )
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='due_collections',
        verbose_name='স্টাফ',
    )
    sms_sent = models.BooleanField(default=False, verbose_name='SMS পাঠানো হয়েছে')
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'বাকি কালেকশন'
        verbose_name_plural = 'বাকি কালেকশনসমূহ'
        ordering = ['-date']

    def __str__(self):
        return f'{self.customer} — {self.amount}'


class CreditSaleLedger(ShopScopedModel):
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.CASCADE,
        related_name='credit_ledgers',
        verbose_name='ক্রেতা',
    )
    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='credit_ledgers',
        verbose_name='বিক্রয়',
    )
    due_amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='বাকি')
    collected = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='আদায়')
    remaining = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='অবশিষ্ট')

    class Meta:
        verbose_name = 'বাকি বিক্রয় লেজার'
        verbose_name_plural = 'বাকি বিক্রয় লেজারসমূহ'

    def __str__(self):
        return f'{self.customer} — বাকি {self.remaining}'


class ProductSample(ShopScopedModel):
    date = models.DateField(verbose_name='তারিখ')
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='product_samples',
        verbose_name='ক্রেতা',
    )
    product = models.ForeignKey(
        'inventory.Product',
        on_delete=models.PROTECT,
        related_name='samples',
        verbose_name='পণ্য',
    )
    qty = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='পরিমাণ')
    note = models.TextField(blank=True, verbose_name='মন্তব্য')

    class Meta:
        verbose_name = 'পণ্যের নমুনা'
        verbose_name_plural = 'পণ্যের নমুনাসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.product} x {self.qty} — {self.date}'
