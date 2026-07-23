from django.db import models

from core.models import ShopScopedModel


class ExpenseCategory(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='বিভাগ')
    is_active = models.BooleanField(default=True, verbose_name='অবস্থা')

    class Meta:
        verbose_name = 'খরচের বিভাগ'
        verbose_name_plural = 'খরচের বিভাগসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class Expense(ShopScopedModel):
    category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expenses',
        verbose_name='বিভাগ',
    )
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    description = models.TextField(blank=True, verbose_name='বিবরণ')
    staff = models.ForeignKey(
        'parties.Staff',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expenses',
        verbose_name='স্টাফ',
    )

    class Meta:
        verbose_name = 'খরচ'
        verbose_name_plural = 'খরচসমূহ'
        ordering = ['-date']

    def __str__(self):
        return f'{self.amount} — {self.date}'


class CashAccount(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='হিসাবের নাম')
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='প্রারম্ভিক')
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বর্তমান')
    is_default = models.BooleanField(default=False, verbose_name='ডিফল্ট')

    class Meta:
        verbose_name = 'ক্যাশ অ্যাকাউন্ট'
        verbose_name_plural = 'ক্যাশ অ্যাকাউন্টসমূহ'

    def __str__(self):
        return self.name


class CashTransaction(models.Model):
    class TransactionType(models.TextChoices):
        IN = 'in', 'প্রবেশ'
        OUT = 'out', 'প্রস্থান'

    account = models.ForeignKey(CashAccount, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=5, choices=TransactionType.choices, verbose_name='ধরন')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    date = models.DateField(verbose_name='তারিখ')
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.PositiveIntegerField(null=True, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'ক্যাশ লেনদেন'
        verbose_name_plural = 'ক্যাশ লেনদেনসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.transaction_type} {self.amount}'


class DailySheet(ShopScopedModel):
    date = models.DateField(verbose_name='তারিখ')
    opening_cash = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='প্রারম্ভিক নগদ')
    total_sale = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট বিক্রয়')
    total_purchase = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট ক্রয়')
    total_expense = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট খরচ')
    closing_cash = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='শেষ নগদ')
    is_closed = models.BooleanField(default=False, verbose_name='বন্ধ')

    class Meta:
        verbose_name = 'দৈনিক হিসাব'
        verbose_name_plural = 'দৈনিক হিসাবসমূহ'
        unique_together = [['shop', 'date']]
        ordering = ['-date']

    def __str__(self):
        return f'দৈনিক হিসাব {self.date}'


class DailySheetEntry(models.Model):
    class EntryType(models.TextChoices):
        SALE = 'sale', 'বিক্রয়'
        PURCHASE = 'purchase', 'ক্রয়'
        EXPENSE = 'expense', 'খরচ'
        COLLECTION = 'collection', 'কালেকশন'
        OTHER = 'other', 'অন্যান্য'

    sheet = models.ForeignKey(DailySheet, on_delete=models.CASCADE, related_name='entries')
    entry_type = models.CharField(max_length=20, choices=EntryType.choices, verbose_name='ধরন')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    description = models.CharField(max_length=255, blank=True, verbose_name='বিবরণ')

    class Meta:
        verbose_name = 'দৈনিক হিসাব এন্ট্রি'
        verbose_name_plural = 'দৈনিক হিসাব এন্ট্রিসমূহ'

    def __str__(self):
        return f'{self.entry_type}: {self.amount}'


class ProfitLossSnapshot(ShopScopedModel):
    period_start = models.DateField(verbose_name='শুরু')
    period_end = models.DateField(verbose_name='শেষ')
    gross_profit = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='গ্রস প্রফিট')
    net_profit = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='নেট প্রফিট')
    total_expense = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট খরচ')
    total_sale = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট বিক্রয়')
    total_purchase = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='মোট ক্রয়')

    class Meta:
        verbose_name = 'লাভ-লোকসান স্ন্যাপশট'
        verbose_name_plural = 'লাভ-লোকসান স্ন্যাপশটসমূহ'
        ordering = ['-period_end']

    def __str__(self):
        return f'{self.period_start} — {self.period_end}'


class AdvanceFeeType(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='ফি টাইপ')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'অগ্রিম ফি টাইপ'
        verbose_name_plural = 'অগ্রিম ফি টাইপসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class AdvanceTransaction(ShopScopedModel):
    class TransactionType(models.TextChoices):
        COLLECTION = 'collection', 'অগ্রিম কালেকশন'
        WITHDRAWAL = 'withdrawal', 'উত্তোলন'
        ADMISSION_FEE = 'admission_fee', 'ভর্তি ফি'
        DISTRIBUTION_FEE = 'distribution_fee', 'বিতরণ ফি'

    date = models.DateField(verbose_name='তারিখ')
    customer = models.ForeignKey(
        'parties.Customer',
        on_delete=models.PROTECT,
        related_name='advance_transactions',
        verbose_name='ক্রেতা',
    )
    area = models.ForeignKey(
        'inventory.Area',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='advance_transactions',
        verbose_name='এলাকা',
    )
    transaction_type = models.CharField(
        max_length=30,
        choices=TransactionType.choices,
        verbose_name='লেনদেনের ধরন',
    )
    fee_type = models.ForeignKey(
        AdvanceFeeType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions',
        verbose_name='ফি টাইপ',
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    balance_before = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='আগের ব্যালেন্স')
    balance_after = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='পরের ব্যালেন্স')
    description = models.TextField(blank=True, verbose_name='বর্ণনা')
    send_sms = models.BooleanField(default=False, verbose_name='SMS পাঠান')

    class Meta:
        verbose_name = 'অগ্রিম লেনদেন'
        verbose_name_plural = 'অগ্রিম লেনদেনসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.get_transaction_type_display()} — {self.amount}'


class BankAccount(ShopScopedModel):
    bank_name = models.CharField(max_length=120, verbose_name='ব্যাংকের নাম')
    branch_name = models.CharField(max_length=120, verbose_name='ব্রাঞ্চ নাম')
    account_name = models.CharField(max_length=120, verbose_name='একাউন্টের নাম')
    account_type = models.CharField(max_length=80, verbose_name='একাউন্ট টাইপ')
    account_number = models.CharField(max_length=50, verbose_name='একাউন্ট নম্বর')
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='হিসাব শুরুর টাকা')
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বর্তমান ব্যালেন্স')
    is_active = models.BooleanField(default=True, verbose_name='স্ট্যাটাস')

    class Meta:
        verbose_name = 'ব্যাংক একাউন্ট'
        verbose_name_plural = 'ব্যাংক একাউন্টসমূহ'
        ordering = ['bank_name', 'account_name']

    def __str__(self):
        return f'{self.account_name} ({self.bank_name})'


class BankTransaction(ShopScopedModel):
    class TransactionType(models.TextChoices):
        CASH_TO_BANK = 'cash_to_bank', 'ক্যাশ হতে ব্যাংকে টাকা জমা'
        BANK_TO_CASH = 'bank_to_cash', 'ব্যাংক হতে ক্যাশে টাকা জমা'
        PROFIT_RECEIVE = 'profit_receive', 'ব্যাংক হতে লাভ গ্রহণ'
        PROFIT_PAY = 'profit_pay', 'ব্যাংককে লাভ প্রদান'
        BANK_CHARGE = 'bank_charge', 'ব্যাংক কর্তৃক বিবিধ চার্জ কর্তন'

    _CREDIT_TYPES = {TransactionType.CASH_TO_BANK, TransactionType.PROFIT_RECEIVE}

    date = models.DateField(verbose_name='তারিখ')
    account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name='transactions',
        verbose_name='ব্যাংক একাউন্ট',
    )
    transaction_type = models.CharField(max_length=30, choices=TransactionType.choices, verbose_name='লেনদেনের ধরন')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='টাকার পরিমাণ')
    balance_before = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='আগের ব্যালেন্স')
    balance_after = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='পরের ব্যালেন্স')
    description = models.TextField(blank=True, verbose_name='বিস্তারিত')

    class Meta:
        verbose_name = 'ব্যাংক লেনদেন'
        verbose_name_plural = 'ব্যাংক লেনদেনসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.get_transaction_type_display()} — {self.amount}'

    @classmethod
    def is_credit(cls, tx_type):
        return tx_type in cls._CREDIT_TYPES


class IncomeExpenseSector(ShopScopedModel):
    name = models.CharField(max_length=150, verbose_name='খাতের নাম')
    is_active = models.BooleanField(default=True, verbose_name='অবস্থা')

    class Meta:
        verbose_name = 'আয়-ব্যয়ের খাত'
        verbose_name_plural = 'আয়-ব্যয়ের খাতসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class IncomeExpenseTransaction(ShopScopedModel):
    class TransactionType(models.TextChoices):
        DEPOSIT = 'deposit', 'জমা'
        EXPENSE = 'expense', 'খরচ'

    sector = models.ForeignKey(
        IncomeExpenseSector,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='খাত',
    )
    date = models.DateField(verbose_name='তারিখ')
    transaction_type = models.CharField(max_length=10, choices=TransactionType.choices, verbose_name='ধরন')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    description = models.TextField(blank=True, verbose_name='বর্ণনা')

    class Meta:
        verbose_name = 'আয়-ব্যয় লেনদেন'
        verbose_name_plural = 'আয়-ব্যয় লেনদেনসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.get_transaction_type_display()} — {self.amount}'


class CashDepositCategory(ShopScopedModel):
    name = models.CharField(max_length=150, verbose_name='খাতের নাম')
    is_active = models.BooleanField(default=True, verbose_name='অবস্থা')

    class Meta:
        verbose_name = 'নগদ জমার খাত'
        verbose_name_plural = 'নগদ জমার খাতসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class CashDepositEntry(ShopScopedModel):
    category = models.ForeignKey(
        CashDepositCategory,
        on_delete=models.CASCADE,
        related_name='entries',
        verbose_name='খাত',
    )
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='পরিমাণ')
    description = models.TextField(blank=True, verbose_name='বর্ণনা')

    class Meta:
        verbose_name = 'নগদ জমা'
        verbose_name_plural = 'নগদ জমাসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.amount} — {self.date}'


class OwnerTransaction(ShopScopedModel):
    class TransactionType(models.TextChoices):
        WITHDRAWAL = 'withdrawal', 'মালিক কর্তৃক উত্তোলন'
        DEPOSIT = 'deposit', 'মালিক কর্তৃক জমা'

    date = models.DateField(verbose_name='তারিখ')
    transaction_type = models.CharField(max_length=12, choices=TransactionType.choices, verbose_name='টাইপ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='টাকার পরিমাণ')
    description = models.TextField(blank=True, verbose_name='বর্ণনা')

    class Meta:
        verbose_name = 'মালিক লেনদেন'
        verbose_name_plural = 'মালিক লেনদেনসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.get_transaction_type_display()} — {self.amount}'


class OpeningCashEntry(ShopScopedModel):
    date = models.DateField(verbose_name='তারিখ')
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='টাকার পরিমাণ')
    description = models.TextField(blank=True, verbose_name='বর্ণনা')

    class Meta:
        verbose_name = 'হিসাব শুরুর ক্যাশ'
        verbose_name_plural = 'হিসাব শুরুর ক্যাশসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.amount} — {self.date}'
