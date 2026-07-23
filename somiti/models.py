from django.db import models

from core.models import ShopScopedModel
from core.validators import validate_bd_phone, validate_nid


class SomitiProfile(ShopScopedModel):
    name = models.CharField(max_length=200, verbose_name='সমিতির নাম')
    registration_no = models.CharField(max_length=50, blank=True, verbose_name='নিবন্ধন নং')
    established_date = models.DateField(null=True, blank=True, verbose_name='প্রতিষ্ঠার তারিখ')

    class Meta:
        verbose_name = 'সমিতি প্রোফাইল'
        verbose_name_plural = 'সমিতি প্রোফাইলসমূহ'

    def __str__(self):
        return self.name


class SomitiMember(models.Model):
    class MemberStatus(models.TextChoices):
        ACTIVE = 'active', 'সক্রিয়'
        INACTIVE = 'inactive', 'নিষ্ক্রিয়'
        SUSPENDED = 'suspended', 'স্থগিত'

    somiti = models.ForeignKey(SomitiProfile, on_delete=models.CASCADE, related_name='members')
    member_no = models.CharField(max_length=30, verbose_name='সদস্য নং')
    name = models.CharField(max_length=150, verbose_name='নাম')
    nid = models.CharField(max_length=17, blank=True, validators=[validate_nid], verbose_name='এনআইডি')
    phone = models.CharField(max_length=11, validators=[validate_bd_phone], verbose_name='মোবাইল')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    join_date = models.DateField(verbose_name='যোগদানের তারিখ')
    status = models.CharField(max_length=20, choices=MemberStatus.choices, default=MemberStatus.ACTIVE)

    class Meta:
        verbose_name = 'সমিতি সদস্য'
        verbose_name_plural = 'সমিতি সদস্যগণ'
        unique_together = [['somiti', 'member_no']]
        ordering = ['member_no']

    def __str__(self):
        return f'{self.name} ({self.member_no})'


class SomitiShare(models.Model):
    member = models.ForeignKey(SomitiMember, on_delete=models.CASCADE, related_name='shares')
    share_count = models.PositiveIntegerField(default=0, verbose_name='শেয়ার সংখ্যা')
    share_value = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='শেয়ার মূল্য')

    class Meta:
        verbose_name = 'সমিতি শেয়ার'
        verbose_name_plural = 'সমিতি শেয়ারসমূহ'

    def __str__(self):
        return f'{self.member} — {self.share_count} শেয়ার'


class SomitiDeposit(models.Model):
    class DepositType(models.TextChoices):
        SAVINGS = 'savings', 'সঞ্চয়'
        MONTHLY = 'monthly', 'মাসিক'

    member = models.ForeignKey(SomitiMember, on_delete=models.CASCADE, related_name='deposits')
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    deposit_type = models.CharField(max_length=20, choices=DepositType.choices, verbose_name='ধরন')
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'সমিতি জমা'
        verbose_name_plural = 'সমিতি জমাসমূহ'
        ordering = ['-date']

    def __str__(self):
        return f'{self.member} — {self.amount}'


class SomitiWithdrawal(models.Model):
    member = models.ForeignKey(SomitiMember, on_delete=models.CASCADE, related_name='withdrawals')
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    approved_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='somiti_withdrawals_approved',
    )
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'সমিতি উত্তোলন'
        verbose_name_plural = 'সমিতি উত্তোলনসমূহ'

    def __str__(self):
        return f'{self.member} — {self.amount}'


class SomitiLoan(models.Model):
    class LoanStatus(models.TextChoices):
        ACTIVE = 'active', 'সক্রিয়'
        CLOSED = 'closed', 'বন্ধ'
        DEFAULTED = 'defaulted', 'বকেয়া'

    member = models.ForeignKey(SomitiMember, on_delete=models.CASCADE, related_name='loans')
    principal = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মূলধন')
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='সুদ (%)')
    start_date = models.DateField(verbose_name='শুরুর তারিখ')
    tenure_months = models.PositiveIntegerField(verbose_name='মেয়াদ (মাস)')
    status = models.CharField(max_length=20, choices=LoanStatus.choices, default=LoanStatus.ACTIVE)

    class Meta:
        verbose_name = 'সমিতি ঋণ'
        verbose_name_plural = 'সমিতি ঋণসমূহ'

    def __str__(self):
        return f'ঋণ — {self.member}'


class SomitiLoanRepayment(models.Model):
    loan = models.ForeignKey(SomitiLoan, on_delete=models.CASCADE, related_name='repayments')
    date = models.DateField(verbose_name='তারিখ')
    principal_paid = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মূল পরিশোধ')
    interest_paid = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='সুদ পরিশোধ')

    class Meta:
        verbose_name = 'সমিতি ঋণ পরিশোধ'
        verbose_name_plural = 'সমিতি ঋণ পরিশোধসমূহ'

    def __str__(self):
        return f'{self.loan} — {self.date}'


class SomitiCollection(ShopScopedModel):
    somiti = models.ForeignKey(SomitiProfile, on_delete=models.CASCADE, related_name='collections')
    date = models.DateField(verbose_name='তারিখ')
    total_collected = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মোট আদায়')
    collected_by = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='somiti_collections',
        verbose_name='আদায়কারী',
    )
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'সমিতি কালেকশন'
        verbose_name_plural = 'সমিতি কালেকশনসমূহ'

    def __str__(self):
        return f'কালেকশন {self.date} — {self.total_collected}'
