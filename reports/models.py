from django.db import models

from core.models import ShopScopedModel


class ReportExport(ShopScopedModel):
    class ReportType(models.TextChoices):
        DAILY = 'daily', 'দৈনিক হিসাব'
        SALES = 'sales', 'বিক্রয়'
        PURCHASE = 'purchase', 'ক্রয়'
        STOCK = 'stock', 'স্টক'
        DUE = 'due', 'বাকি কালেকশন'
        PROFIT_LOSS = 'profit_loss', 'লাভ-লোকসান'
        INSTALLMENT = 'installment', 'কিস্তি'
        STAFF = 'staff', 'স্টাফ রিপোর্ট'
        PRODUCT = 'product', 'পণ্য রিপোর্ট'
        LEDGER = 'ledger', 'লেজার'

    class ExportFormat(models.TextChoices):
        PDF = 'pdf', 'PDF'
        EXCEL = 'excel', 'Excel'

    report_type = models.CharField(max_length=30, choices=ReportType.choices, verbose_name='রিপোর্ট ধরন')
    export_format = models.CharField(max_length=10, choices=ExportFormat.choices, verbose_name='ফরম্যাট')
    filters = models.JSONField(default=dict, blank=True, verbose_name='ফিল্টার')
    file = models.FileField(upload_to='reports/', blank=True, null=True, verbose_name='ফাইল')
    generated_at = models.DateTimeField(auto_now_add=True, verbose_name='তৈরির সময়')

    class Meta:
        verbose_name = 'রিপোর্ট এক্সপোর্ট'
        verbose_name_plural = 'রিপোর্ট এক্সপোর্টসমূহ'
        ordering = ['-generated_at']

    def __str__(self):
        return f'{self.get_report_type_display()} — {self.export_format}'


class StaffReportMetric(ShopScopedModel):
    staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.CASCADE,
        related_name='report_metrics',
        verbose_name='স্টাফ',
    )
    date = models.DateField(verbose_name='তারিখ')
    sales_total = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট বিক্রয়')
    collection_total = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট কালেকশন')
    purchase_total = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট ক্রয়')

    class Meta:
        verbose_name = 'স্টাফ রিপোর্ট মেট্রিক'
        verbose_name_plural = 'স্টাফ রিপোর্ট মেট্রিকসমূহ'
        unique_together = [['staff', 'date']]
        ordering = ['-date']

    def __str__(self):
        return f'{self.staff} — {self.date}'


class AuditLog(models.Model):
    shop = models.ForeignKey(
        'tenants.Shop',
        on_delete=models.CASCADE,
        related_name='audit_logs',
        verbose_name='দোকান',
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    action = models.CharField(max_length=50, verbose_name='কার্যক্রম')
    model_name = models.CharField(max_length=100, verbose_name='মডেল')
    object_id = models.PositiveIntegerField(verbose_name='অবজেক্ট আইডি')
    changes = models.JSONField(default=dict, blank=True, verbose_name='পরিবর্তন')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'অডিট লগ'
        verbose_name_plural = 'অডিট লগসমূহ'
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.action} {self.model_name}#{self.object_id}'
