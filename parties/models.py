from django.db import models

from core.choices import PartyType
from core.models import ShopScopedModel
from core.validators import validate_bd_phone, validate_nid


class Customer(ShopScopedModel):
    area = models.ForeignKey(
        'inventory.Area',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers',
        verbose_name='এলাকা',
    )
    name = models.CharField(max_length=100, verbose_name='নাম')
    father_name = models.CharField(max_length=100, blank=True, verbose_name='পিতার নাম')
    mother_name = models.CharField(max_length=100, blank=True, verbose_name='মাতার নাম')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    guarantor_info = models.TextField(blank=True, verbose_name='জামানতকারী')
    nid = models.CharField(max_length=17, blank=True, validators=[validate_nid], verbose_name='এনআইডি')
    phone = models.CharField(max_length=11, validators=[validate_bd_phone], verbose_name='মোবাইল')
    registered_date = models.DateField(null=True, blank=True, verbose_name='তারিখ')
    photo = models.ImageField(upload_to='customers/photos/', blank=True, null=True, verbose_name='ছবি')
    nid_photo = models.ImageField(upload_to='customers/nid/', blank=True, null=True, verbose_name='পরিচয় পত্র')
    installment_form = models.FileField(upload_to='customers/forms/', blank=True, null=True, verbose_name='কিস্তি ফরম')
    member_no = models.CharField(max_length=30, blank=True, verbose_name='সদস্য নম্বর')
    opening_due = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='প্রারম্ভিক বাকি')
    current_due = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বর্তমান বাকি')
    advance_balance = models.DecimalField(
        max_digits=14, decimal_places=2, default=0, verbose_name='অগ্রিম মূল্য',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'ক্রেতা'
        verbose_name_plural = 'ক্রেতাগণ'
        ordering = ['name']

    def __str__(self):
        return self.name


class Supplier(ShopScopedModel):
    name = models.CharField(max_length=150, verbose_name='নাম')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    phone = models.CharField(max_length=11, blank=True, validators=[validate_bd_phone], verbose_name='মোবাইল')
    registered_date = models.DateField(verbose_name='তারিখ', null=True, blank=True)
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='প্রারম্ভিক ব্যালেন্স')
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='বর্তমান ব্যালেন্স')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'সরবরাহকারী'
        verbose_name_plural = 'সরবরাহকারীগণ'
        ordering = ['name']

    def __str__(self):
        return self.name


class StaffDesignation(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='পদবির নাম')
    description = models.TextField(blank=True, verbose_name='বর্ণনা')
    created_by_phone = models.CharField(max_length=20, blank=True, verbose_name='তৈরি করেছেন')

    class Meta:
        verbose_name = 'স্টাফ পদবি'
        verbose_name_plural = 'স্টাফ পদবিসমূহ'
        ordering = ['name']

    def __str__(self):
        return self.name


class DesignationPermission(ShopScopedModel):
    designation = models.ForeignKey(
        StaffDesignation,
        on_delete=models.CASCADE,
        related_name='permission_sets',
        verbose_name='পদবি',
    )
    permission_codes = models.JSONField(default=list, verbose_name='অনুমতি কোড')

    class Meta:
        verbose_name = 'পদবি অনুমতি'
        verbose_name_plural = 'পদবি অনুমতিসমূহ'

    def __str__(self):
        return f'{self.designation} permissions'


class ServiceRequest(ShopScopedModel):
    class Status(models.TextChoices):
        PENDING = 'pending', 'অপেক্ষমাণ'
        SOLVED = 'solved', 'সমাধান'
        REJECTED = 'rejected', 'প্রত্যাখ্যাত'

    service_type = models.CharField(max_length=100, verbose_name='সার্ভিসের ধরন')
    mobile = models.CharField(max_length=11, validators=[validate_bd_phone], verbose_name='মোবাইল')
    description = models.TextField(verbose_name='বর্ণনা')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='স্ট্যাটাস')
    admin_comment = models.TextField(blank=True, verbose_name='মন্তব্য')

    class Meta:
        verbose_name = 'সার্ভিস অনুরোধ'
        verbose_name_plural = 'সার্ভিস অনুরোধসমূহ'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.service_type} — {self.created_at:%d/%m/%Y}'


class Staff(ShopScopedModel):
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff_profiles',
    )
    name = models.CharField(max_length=150, verbose_name='নাম')
    email = models.EmailField(blank=True, verbose_name='ইমেইল')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    phone = models.CharField(max_length=11, validators=[validate_bd_phone], verbose_name='মোবাইল')
    main_user_phone = models.CharField(max_length=11, blank=True, verbose_name='মূল ব্যবহারকারী')
    designation = models.CharField(max_length=100, blank=True, verbose_name='পদবি')
    designation_ref = models.ForeignKey(
        StaffDesignation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff_members',
        verbose_name='পদবি (রেফ)',
    )
    login_id = models.CharField(max_length=50, blank=True, verbose_name='লগইন আইডি')
    login_password = models.CharField(max_length=100, blank=True, verbose_name='পাসওয়ার্ড')
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        verbose_name='কমিশন (%)',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'স্টাফ'
        verbose_name_plural = 'স্টাফগণ'
        ordering = ['name']

    def __str__(self):
        return self.name


class Guarantor(ShopScopedModel):
    name = models.CharField(max_length=100, verbose_name='নাম')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    phone = models.CharField(max_length=11, validators=[validate_bd_phone], verbose_name='মোবাইল')
    relation = models.CharField(max_length=50, blank=True, verbose_name='সম্পর্ক')

    class Meta:
        verbose_name = 'জামিনদার'
        verbose_name_plural = 'জামিনদারগণ'
        ordering = ['name']

    def __str__(self):
        return self.name


class PartyLedger(ShopScopedModel):
    party_type = models.CharField(max_length=20, choices=PartyType.choices, verbose_name='পক্ষের ধরন')
    party_id = models.PositiveIntegerField(verbose_name='পক্ষ আইডি')
    date = models.DateField(verbose_name='তারিখ')
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ডেবিট')
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ক্রেডিট')
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name='ব্যালেন্স')
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.PositiveIntegerField(null=True, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        verbose_name = 'পক্ষ লেজার'
        verbose_name_plural = 'পক্ষ লেজারসমূহ'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.party_type} #{self.party_id} — {self.date}'


class PartyContact(models.Model):
    class ContactType(models.TextChoices):
        PHONE = 'phone', 'ফোন'
        EMAIL = 'email', 'ইমেইল'
        WHATSAPP = 'whatsapp', 'হোয়াটসঅ্যাপ'

    party_type = models.CharField(max_length=20, choices=PartyType.choices)
    party_id = models.PositiveIntegerField()
    contact_type = models.CharField(max_length=20, choices=ContactType.choices)
    value = models.CharField(max_length=255)
    is_primary = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'যোগাযোগ'
        verbose_name_plural = 'যোগাযোগসমূহ'

    def __str__(self):
        return f'{self.contact_type}: {self.value}'
