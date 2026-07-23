from django.db import models

from core.choices import LoanDirection, PartyType
from core.models import ShopScopedModel


class LoanAccount(ShopScopedModel):
    party_type = models.CharField(max_length=20, choices=PartyType.choices, verbose_name='পক্ষের ধরন')
    party_id = models.PositiveIntegerField(verbose_name='পক্ষ আইডি')
    loan_direction = models.CharField(max_length=10, choices=LoanDirection.choices, verbose_name='ঋণের ধরন')
    principal = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মূলধন')
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='সুদ (%)')
    start_date = models.DateField(verbose_name='শুরুর তারিখ')
    note = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'ঋণ হিসাব'
        verbose_name_plural = 'ঋণ হিসাবসমূহ'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.get_loan_direction_display()} — {self.principal}'


class LoanDisbursement(models.Model):
    loan = models.ForeignKey(LoanAccount, on_delete=models.CASCADE, related_name='disbursements')
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'ঋণ বিতরণ'
        verbose_name_plural = 'ঋণ বিতরণসমূহ'

    def __str__(self):
        return f'{self.amount} — {self.date}'


class LoanRepayment(models.Model):
    loan = models.ForeignKey(LoanAccount, on_delete=models.CASCADE, related_name='repayments')
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='মোট পরিশোধ')
    interest_portion = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='সুদ অংশ')
    principal_portion = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মূল অংশ')

    class Meta:
        verbose_name = 'ঋণ পরিশোধ'
        verbose_name_plural = 'ঋণ পরিশোধসমূহ'

    def __str__(self):
        return f'{self.amount} — {self.date}'


class LoanSchedule(models.Model):
    loan = models.ForeignKey(LoanAccount, on_delete=models.CASCADE, related_name='schedules')
    due_date = models.DateField(verbose_name='নির্ধারিত তারিখ')
    due_amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='কিস্তি পরিমাণ')
    paid = models.BooleanField(default=False, verbose_name='পরিশোধিত')
    paid_date = models.DateField(null=True, blank=True, verbose_name='পরিশোধের তারিখ')

    class Meta:
        verbose_name = 'ঋণ সময়সূচি'
        verbose_name_plural = 'ঋণ সময়সূচিসমূহ'
        ordering = ['due_date']

    def __str__(self):
        return f'{self.due_date} — {self.due_amount}'


class Lender(ShopScopedModel):
    registered_date = models.DateField(verbose_name='তারিখ')
    name = models.CharField(max_length=150, verbose_name='নাম')
    phone = models.CharField(max_length=11, verbose_name='মোবাইল')
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='হিসাব শুরুর টাকা')
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বর্তমান ঋণ')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'ঋণদাতা'
        verbose_name_plural = 'ঋণদাতাগণ'
        ordering = ['name']

    def __str__(self):
        return self.name


class LoanReceived(ShopScopedModel):
    date = models.DateField(verbose_name='তারিখ')
    lender = models.ForeignKey(Lender, on_delete=models.PROTECT, related_name='loans', verbose_name='ঋণদাতা')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='ঋণের পরিমাণ')
    balance_before = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    balance_after = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    description = models.TextField(blank=True, verbose_name='বর্ণনা')
    send_sms = models.BooleanField(default=False, verbose_name='SMS পাঠান')

    class Meta:
        verbose_name = 'ঋণ গ্রহণ'
        verbose_name_plural = 'ঋণ গ্রহণসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.lender} — {self.amount}'


class Debtor(ShopScopedModel):
    registered_date = models.DateField(verbose_name='তারিখ')
    name = models.CharField(max_length=150, verbose_name='নাম')
    phone = models.CharField(max_length=11, blank=True, verbose_name='মোবাইল')
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='হিসাব শুরুর টাকা')
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বর্তমান কর্জ')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'কর্জ গ্রহীতা'
        verbose_name_plural = 'কর্জ গ্রহীতাগণ'
        ordering = ['name']

    def __str__(self):
        return self.name


class CreditGiven(ShopScopedModel):
    date = models.DateField(verbose_name='তারিখ')
    debtor = models.ForeignKey(Debtor, on_delete=models.PROTECT, related_name='credits', verbose_name='গ্রহীতা')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='কর্জের পরিমাণ')
    balance_before = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    balance_after = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    description = models.TextField(blank=True, verbose_name='বর্ণনা')

    class Meta:
        verbose_name = 'কর্জ প্রদান'
        verbose_name_plural = 'কর্জ প্রদানসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.debtor} — {self.amount}'
