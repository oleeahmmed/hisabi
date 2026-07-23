from django.db import models

from core.choices import StockMovementType
from core.models import ShopScopedModel, TimestampedModel


class ProductCategory(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='বিভাগ')
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='প্যারেন্ট',
    )

    class Meta:
        verbose_name = 'পণ্য বিভাগ'
        verbose_name_plural = 'পণ্য বিভাগসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class Unit(ShopScopedModel):
    name = models.CharField(max_length=30, verbose_name='একক')

    class Meta:
        verbose_name = 'একক'
        verbose_name_plural = 'এককসমূহ'

    def __str__(self):
        return self.name


class Area(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='এলাকা')
    is_active = models.BooleanField(default=True, verbose_name='সক্রিয়')

    class Meta:
        verbose_name = 'এলাকা'
        verbose_name_plural = 'এলাকাসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class BatchMaster(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='ব্যাচ নাম')
    is_active = models.BooleanField(default=True, verbose_name='সক্রিয়')

    class Meta:
        verbose_name = 'ব্যাচ'
        verbose_name_plural = 'ব্যাচসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class VATProfile(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='ভ্যাট ট্যাগ নাম')
    vat_percent = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='ভ্যাট %')
    start_date = models.DateField(verbose_name='মেয়াদ শুরু')
    end_date = models.DateField(null=True, blank=True, verbose_name='মেয়াদ শেষ')

    class Meta:
        verbose_name = 'ভ্যাট প্রোফাইল'
        verbose_name_plural = 'ভ্যাট প্রোফাইলসমূহ'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.name} ({self.vat_percent}%)'


class ProductBarcode(ShopScopedModel):
    product = models.ForeignKey(
        'Product',
        on_delete=models.CASCADE,
        related_name='barcode_sets',
        verbose_name='পণ্য',
    )
    barcode = models.CharField(max_length=100, blank=True, verbose_name='বারকোড')
    is_active = models.BooleanField(default=True, verbose_name='সক্রিয়')

    class Meta:
        verbose_name = 'পণ্য বারকোড'
        verbose_name_plural = 'পণ্য বারকোডসমূহ'
        ordering = ['-created_at']

    def __str__(self):
        return self.barcode or f'Barcode #{self.pk}'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.barcode:
            self.barcode = f'HK{self.product_id}{self.pk:06d}'
            super().save(update_fields=['barcode'])


class Product(ShopScopedModel):
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
        verbose_name='বিভাগ',
    )
    name = models.CharField(max_length=200, verbose_name='পণ্যের নাম')
    brand = models.CharField(max_length=100, blank=True, verbose_name='ব্র্যান্ড')
    company_name = models.CharField(max_length=150, blank=True, verbose_name='কোম্পানির নাম')
    model = models.CharField(max_length=100, blank=True, verbose_name='মডেল')
    sku = models.CharField(max_length=50, blank=True, verbose_name='SKU')
    barcode = models.CharField(max_length=100, blank=True, verbose_name='বারকোড')
    serial_code = models.CharField(max_length=100, blank=True, verbose_name='সিরিয়াল/কোড')
    color = models.CharField(max_length=50, blank=True, verbose_name='রঙ')
    warranty = models.CharField(max_length=100, blank=True, verbose_name='ওয়ারেন্টি')
    unit = models.ForeignKey(
        Unit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
        verbose_name='একক',
    )
    vat_profile = models.ForeignKey(
        VATProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
        verbose_name='ভ্যাট',
    )
    opening_stock = models.DecimalField(max_digits=14, decimal_places=3, default=0, verbose_name='শুরুর মজুদ')
    purchase_price = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ক্রয় মূল্য')
    sale_price = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বিক্রয় মূল্য')
    current_stock = models.DecimalField(max_digits=14, decimal_places=3, default=0, verbose_name='বর্তমান স্টক')
    min_stock_alert = models.DecimalField(max_digits=14, decimal_places=3, default=0, verbose_name='স্টক সতর্কতা')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'পণ্য'
        verbose_name_plural = 'পণ্যসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class StockMovement(ShopScopedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=10, choices=StockMovementType.choices, verbose_name='ধরন')
    qty = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='পরিমাণ')
    date = models.DateField(verbose_name='তারিখ')
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.PositiveIntegerField(null=True, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'স্টক মুভমেন্ট'
        verbose_name_plural = 'স্টক মুভমেন্টসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.product} {self.movement_type} {self.qty}'


class StockBatch(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='batches')
    batch_no = models.CharField(max_length=50, verbose_name='ব্যাচ নং')
    expiry_date = models.DateField(null=True, blank=True, verbose_name='মেয়াদ')
    qty = models.DecimalField(max_digits=14, decimal_places=3, default=0, verbose_name='পরিমাণ')

    class Meta:
        verbose_name = 'স্টক ব্যাচ'
        verbose_name_plural = 'স্টক ব্যাচসমূহ'

    def __str__(self):
        return f'{self.product} — {self.batch_no}'


class StockAdjustment(ShopScopedModel):
    date = models.DateField(verbose_name='তারিখ')
    reason = models.TextField(blank=True, verbose_name='কারণ')
    approved_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_adjustments_approved',
    )

    class Meta:
        verbose_name = 'স্টক সমন্বয়'
        verbose_name_plural = 'স্টক সমন্বয়সমূহ'

    def __str__(self):
        return f'সমন্বয় {self.date}'


class StockAdjustmentLine(models.Model):
    adjustment = models.ForeignKey(StockAdjustment, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='adjustment_lines')
    qty_change = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='পরিবর্তন')

    class Meta:
        verbose_name = 'সমন্বয় লাইন'
        verbose_name_plural = 'সমন্বয় লাইনসমূহ'

    def __str__(self):
        return f'{self.product}: {self.qty_change}'


class StockAlert(ShopScopedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='alerts')
    threshold = models.DecimalField(max_digits=14, decimal_places=3, verbose_name='সীমা')
    notified_at = models.DateTimeField(null=True, blank=True, verbose_name='নোটিফাই সময়')
    is_resolved = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'স্টক সতর্কতা'
        verbose_name_plural = 'স্টক সতর্কতাসমূহ'

    def __str__(self):
        return f'{self.product} — threshold {self.threshold}'
