from django.db import models

from core.choices import PaymentMethod, PaymentType
from core.models import ShopScopedModel


class Purchase(ShopScopedModel):
    supplier = models.ForeignKey(
        'parties.Supplier',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='purchases',
        verbose_name='সরবরাহকারী',
    )
    invoice_no = models.CharField(max_length=50, blank=True, verbose_name='ইনভয়েস নং')
    date = models.DateField(verbose_name='তারিখ')
    payment_type = models.CharField(max_length=10, choices=PaymentType.choices, verbose_name='পেমেন্ট ধরন')
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট')
    paid = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='পরিশোধিত')
    due = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বাকি')
    staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='purchases',
        verbose_name='স্টাফ',
    )
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'ক্রয়'
        verbose_name_plural = 'ক্রয়সমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'ক্রয় #{self.id} — {self.date}'


class PurchaseLine(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('inventory.Product', on_delete=models.PROTECT, related_name='purchase_lines')
    batch = models.ForeignKey(
        'inventory.BatchMaster',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='purchase_lines',
        verbose_name='ব্যাচ',
    )
    qty = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='পরিমাণ')
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='ক্রয় মূল্য')
    vat_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ভ্যাট')
    sale_price = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বিক্রয় মূল্য')
    expiry_date = models.DateField(null=True, blank=True, verbose_name='মেয়াদ')
    total = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মোট')

    class Meta:
        verbose_name = 'ক্রয় লাইন'
        verbose_name_plural = 'ক্রয় লাইনসমূহ'

    def __str__(self):
        return f'{self.product} x {self.qty}'


class PurchaseReturn(ShopScopedModel):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='returns')
    date = models.DateField(verbose_name='তারিখ')
    reason = models.TextField(blank=True, verbose_name='কারণ')
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট')

    class Meta:
        verbose_name = 'ক্রয় ফেরত'
        verbose_name_plural = 'ক্রয় ফেরতসমূহ'

    def __str__(self):
        return f'ফেরত — ক্রয় #{self.purchase_id}'


class PurchaseReturnLine(models.Model):
    purchase_return = models.ForeignKey(PurchaseReturn, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('inventory.Product', on_delete=models.PROTECT, related_name='purchase_return_lines')
    qty = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='পরিমাণ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='টাকা')

    class Meta:
        verbose_name = 'ক্রয় ফেরত লাইন'
        verbose_name_plural = 'ক্রয় ফেরত লাইনসমূহ'

    def __str__(self):
        return f'{self.product} x {self.qty}'


class PurchasePayment(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='payments')
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    method = models.CharField(max_length=10, choices=PaymentMethod.choices, verbose_name='পদ্ধতি')
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = 'ক্রয় পেমেন্ট'
        verbose_name_plural = 'ক্রয় পেমেন্টসমূহ'

    def __str__(self):
        return f'{self.amount} — {self.date}'


class SupplierPayment(ShopScopedModel):
    supplier = models.ForeignKey(
        'parties.Supplier',
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='সরবরাহকারী',
    )
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'সরবরাহকারী পেমেন্ট'
        verbose_name_plural = 'সরবরাহকারী পেমেন্টসমূহ'

    def __str__(self):
        return f'{self.supplier} — {self.amount}'
