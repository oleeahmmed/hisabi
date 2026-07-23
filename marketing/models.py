from django.db import models

from core.models import ShopScopedModel


class AdCategory(models.Model):
    name = models.CharField(max_length=100, verbose_name='বিভাগ')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'বিজ্ঞাপন বিভাগ'
        verbose_name_plural = 'বিজ্ঞাপন বিভাগসমূহ'

    def __str__(self):
        return self.name


class Advertisement(ShopScopedModel):
    class AdStatus(models.TextChoices):
        DRAFT = 'draft', 'খসড়া'
        PUBLISHED = 'published', 'প্রকাশিত'
        EXPIRED = 'expired', 'মেয়াদোত্তীর্ণ'

    title = models.CharField(max_length=200, verbose_name='শিরোনাম')
    description = models.TextField(blank=True, verbose_name='বিবরণ')
    category = models.ForeignKey(
        AdCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='advertisements',
        verbose_name='বিভাগ',
    )
    product = models.ForeignKey(
        'inventory.Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='advertisements',
        verbose_name='পণ্য',
    )
    image = models.ImageField(upload_to='ads/', blank=True, null=True, verbose_name='ছবি')
    status = models.CharField(max_length=20, choices=AdStatus.choices, default=AdStatus.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True, verbose_name='প্রকাশের সময়')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='মেয়াদ শেষ')

    class Meta:
        verbose_name = 'বিজ্ঞাপন'
        verbose_name_plural = 'বিজ্ঞাপনসমূহ'
        ordering = ['-published_at']

    def __str__(self):
        return self.title


class AdView(models.Model):
    ad = models.ForeignKey(Advertisement, on_delete=models.CASCADE, related_name='views')
    viewed_at = models.DateTimeField(auto_now_add=True)
    viewer_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        verbose_name = 'বিজ্ঞাপন ভিউ'
        verbose_name_plural = 'বিজ্ঞাপন ভিউসমূহ'

    def __str__(self):
        return f'{self.ad} @ {self.viewed_at}'
