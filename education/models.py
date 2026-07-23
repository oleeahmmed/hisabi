from django.db import models

from core.choices import PaymentMethod
from core.models import ShopScopedModel
from core.validators import validate_bd_phone


class Institution(ShopScopedModel):
    class InstitutionType(models.TextChoices):
        MADRASA = 'madrasa', 'মাদ্রাসা'
        SCHOOL = 'school', 'স্কুল'
        COACHING = 'coaching', 'কোচিং সেন্টার'
        TRAINING = 'training', 'ট্রেনিং সেন্টার'

    name = models.CharField(max_length=200, verbose_name='প্রতিষ্ঠানের নাম')
    institution_type = models.CharField(max_length=20, choices=InstitutionType.choices, verbose_name='ধরন')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    phone = models.CharField(max_length=11, blank=True, validators=[validate_bd_phone], verbose_name='মোবাইল')

    class Meta:
        verbose_name = 'শিক্ষা প্রতিষ্ঠান'
        verbose_name_plural = 'শিক্ষা প্রতিষ্ঠানসমূহ'

    def __str__(self):
        return self.name


class AcademicYear(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='academic_years')
    name = models.CharField(max_length=50, verbose_name='শিক্ষাবর্ষ')
    start_date = models.DateField(verbose_name='শুরু')
    end_date = models.DateField(verbose_name='শেষ')
    is_current = models.BooleanField(default=False, verbose_name='বর্তমান')

    class Meta:
        verbose_name = 'শিক্ষাবর্ষ'
        verbose_name_plural = 'শিক্ষাবর্ষসমূহ'
        unique_together = [['institution', 'name']]

    def __str__(self):
        return f'{self.institution} — {self.name}'


class ClassBatch(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='class_batches')
    year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name='class_batches',
        verbose_name='শিক্ষাবর্ষ',
    )
    name = models.CharField(max_length=100, verbose_name='শ্রেণী/ব্যাচ')
    fee_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মাসিক ফি')

    class Meta:
        verbose_name = 'শ্রেণী/ব্যাচ'
        verbose_name_plural = 'শ্রেণী/ব্যাচসমূহ'

    def __str__(self):
        return f'{self.name} — {self.year}'


class Student(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='students')
    class_batch = models.ForeignKey(
        ClassBatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students',
        verbose_name='শ্রেণী',
    )
    roll_no = models.CharField(max_length=30, verbose_name='রোল নং')
    name = models.CharField(max_length=150, verbose_name='নাম')
    father_name = models.CharField(max_length=150, blank=True, verbose_name='পিতার নাম')
    phone = models.CharField(max_length=11, blank=True, validators=[validate_bd_phone], verbose_name='মোবাইল')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'শিক্ষার্থী'
        verbose_name_plural = 'শিক্ষার্থীগণ'
        unique_together = [['institution', 'roll_no']]
        ordering = ['roll_no']

    def __str__(self):
        return f'{self.name} ({self.roll_no})'


class FeeHead(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='fee_heads')
    name = models.CharField(max_length=100, verbose_name='ফি শিরোনাম')
    default_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ডিফল্ট পরিমাণ')

    class Meta:
        verbose_name = 'ফি শিরোনাম'
        verbose_name_plural = 'ফি শিরোনামসমূহ'

    def __str__(self):
        return self.name


class FeeInvoice(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='invoices')
    date = models.DateField(verbose_name='তারিখ')
    fee_head = models.ForeignKey(
        FeeHead,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='invoices',
        verbose_name='ফি শিরোনাম',
    )
    total = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মোট')
    paid = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='পরিশোধিত')
    due = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বাকি')
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'ফি ইনভয়েস'
        verbose_name_plural = 'ফি ইনভয়েসসমূহ'
        ordering = ['-date']

    def __str__(self):
        return f'{self.student} — {self.total}'


class FeePayment(models.Model):
    invoice = models.ForeignKey(FeeInvoice, on_delete=models.CASCADE, related_name='payments')
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    method = models.CharField(max_length=10, choices=PaymentMethod.choices, verbose_name='পদ্ধতি')
    receipt_no = models.CharField(max_length=50, blank=True, verbose_name='রসিদ নং')

    class Meta:
        verbose_name = 'ফি পেমেন্ট'
        verbose_name_plural = 'ফি পেমেন্টসমূহ'

    def __str__(self):
        return f'{self.amount} — {self.date}'
