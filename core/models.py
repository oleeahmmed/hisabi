from django.conf import settings
from django.db import models


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ShopScopedModel(TimestampedModel):
    shop = models.ForeignKey(
        'tenants.Shop',
        on_delete=models.CASCADE,
        related_name='%(class)ss',
        verbose_name='দোকান',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_created',
        verbose_name='তৈরি করেছেন',
    )

    class Meta:
        abstract = True


class StoreSetup(TimestampedModel):
    """দোকানের সকল তথ্য — ড্যাশবোর্ড, ফুটার, রিপোর্ট ইত্যাদিতে ব্যবহার হয়।"""

    shop = models.OneToOneField(
        'tenants.Shop',
        on_delete=models.CASCADE,
        related_name='store_setup',
        verbose_name='দোকান',
    )
    store_name = models.CharField(max_length=200, verbose_name='দোকানের নাম')
    proprietor = models.CharField(max_length=150, blank=True, verbose_name='প্রোপ্রাইটর')
    tagline = models.CharField(max_length=200, blank=True, verbose_name='ট্যাগলাইন')
    member_id = models.CharField(max_length=30, blank=True, verbose_name='সদস্য আইডি / CID')
    business_type = models.CharField(max_length=100, blank=True, verbose_name='ব্যবসার ধরন')
    address = models.TextField(blank=True, verbose_name='ঠিকানা')
    phone = models.CharField(max_length=20, blank=True, verbose_name='মোবাইল')
    email = models.EmailField(blank=True, verbose_name='ইমেইল')
    website = models.URLField(blank=True, verbose_name='ওয়েবসাইট')
    logo = models.ImageField(upload_to='store/logos/', blank=True, null=True, verbose_name='লোগো')
    tin_number = models.CharField(max_length=50, blank=True, verbose_name='TIN নম্বর')
    trade_license = models.CharField(max_length=50, blank=True, verbose_name='ট্রেড লাইসেন্স')
    bin_number = models.CharField(max_length=50, blank=True, verbose_name='BIN নম্বর')
    currency_symbol = models.CharField(max_length=10, default='৳', verbose_name='মুদ্রা')
    invoice_footer = models.TextField(blank=True, verbose_name='ইনভয়েস ফুটার নোট')
    copyright_text = models.CharField(
        max_length=300,
        blank=True,
        verbose_name='কপিরাইট',
        help_text='পেজের নিচে দেখাবে',
    )

    class Meta:
        verbose_name = 'দোকান সেটআপ'
        verbose_name_plural = 'দোকান সেটআপ'

    def __str__(self):
        return self.store_name

    @classmethod
    def for_tenant(cls, tenant):
        """Tenant থেকে সেটআপ নাও; না থাকলে Shop তথ্য দিয়ে তৈরি করো।"""
        setup, _ = cls.objects.get_or_create(
            shop=tenant,
            defaults={
                'store_name': tenant.name,
                'proprietor': tenant.proprietor,
                'member_id': tenant.member_id,
                'address': tenant.address,
                'phone': tenant.phone,
                'business_type': getattr(tenant.business_type, 'name', '') if tenant.business_type_id else '',
                'copyright_text': f'© {tenant.name}',
            },
        )
        return setup


class ProjectSettings(TimestampedModel):
    """প্ল্যাটফর্ম-ব্যাপী সেটআপ — সুপার অ্যাডমিন সম্পাদনা (singleton)।"""

    platform_name = models.CharField(max_length=120, default='হিসাব খাতা Plus', verbose_name='প্ল্যাটফর্ম নাম')

    bkash_merchant_number = models.CharField(max_length=20, blank=True, verbose_name='bKash মার্চেন্ট নম্বর')
    nagad_number = models.CharField(max_length=20, blank=True, verbose_name='Nagad নম্বর')
    rocket_number = models.CharField(max_length=20, blank=True, verbose_name='Rocket নম্বর')
    dbbl_number = models.CharField(max_length=30, blank=True, verbose_name='DBBL / Nexus নম্বর')

    default_subscription_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=299, verbose_name='ডিফল্ট সাবস্ক্রিপশন বিল',
    )
    billing_footer_note = models.TextField(
        blank=True,
        default='২৪ থেকে ৪৮ ঘণ্টার মধ্যে বিল আপডেট এবং একাউন্ট সক্রিয় করতে বিল পেমেন্ট করুন।',
        verbose_name='বিল পেমেন্ট নোট',
    )

    bkash_intro_template = models.TextField(
        blank=True,
        default=(
            'আপনার বকেয়া বিল {due_amount} টাকা পরিশোধ করুন বিকাশ মার্চেন্ট অ্যাকাউন্টে: '
            '{bkash_number} এই বিকাশ নাম্বারে।'
        ),
        verbose_name='bKash ভূমিকা (প্লেসহোল্ডার: {due_amount}, {bkash_number}, {cid})',
    )
    cid_reference_warning = models.TextField(
        blank=True,
        default=(
            'পেমেন্টের সময় রেফারেন্সে CID: {cid} নাম্বার প্রদান করা বাধ্যতামূলক, '
            'অন্যথায় আপনার হিসাব খাতার অ্যাকাউন্ট চালু হতে বিলম্ব হতে পারে।'
        ),
        verbose_name='CID রেফারেন্স সতর্কতা',
    )
    bkash_guide_title = models.CharField(max_length=200, default='বিকাশে বিল পেমেন্ট পদ্ধতি', blank=True)
    bkash_guide_subtitle = models.CharField(max_length=200, default='Payment Via bKash App', blank=True)
    bkash_payment_steps = models.JSONField(default=list, blank=True, verbose_name='bKash পেমেন্ট ধাপ')
    bkash_payment_notes = models.JSONField(default=list, blank=True, verbose_name='bKash অতিরিক্ত নোট')
    counter_number_hint = models.CharField(
        max_length=200, blank=True, default='কাউন্টার নাম্বার চাইলে ১ লিখুন', verbose_name='কাউন্টার নম্বর হিন্ট',
    )

    nagad_intro_template = models.TextField(
        blank=True,
        default=(
            'আপনার বকেয়া বিল {due_amount} টাকা পরিশোধ করুন নগদ নম্বরে: '
            '{nagad_number}। রেফারেন্সে CID: {cid} লিখুন।'
        ),
        verbose_name='Nagad ভূমিকা',
    )
    nagad_guide_title = models.CharField(max_length=200, default='নগদে বিল পেমেন্ট পদ্ধতি', blank=True)
    nagad_payment_steps = models.JSONField(default=list, blank=True, verbose_name='Nagad পেমেন্ট ধাপ')
    nagad_payment_notes = models.JSONField(default=list, blank=True, verbose_name='Nagad অতিরিক্ত নোট')

    rocket_intro_template = models.TextField(
        blank=True,
        default=(
            'আপনার বকেয়া বিল {due_amount} টাকা পরিশোধ করুন রকেট নম্বরে: '
            '{rocket_number}। রেফারেন্সে CID: {cid} লিখুন।'
        ),
        verbose_name='Rocket ভূমিকা',
    )
    rocket_guide_title = models.CharField(max_length=200, default='রকেটে বিল পেমেন্ট পদ্ধতি', blank=True)
    rocket_payment_steps = models.JSONField(default=list, blank=True, verbose_name='Rocket পেমেন্ট ধাপ')
    rocket_payment_notes = models.JSONField(default=list, blank=True, verbose_name='Rocket অতিরিক্ত নোট')

    support_phones = models.CharField(max_length=500, blank=True, verbose_name='সাপোর্ট ফোন (কমা দিয়ে)')
    call_phones = models.CharField(max_length=500, blank=True, verbose_name='কল ফোন (কমা দিয়ে)')

    show_nagad = models.BooleanField(default=True, verbose_name='Nagad দেখান')
    show_rocket = models.BooleanField(default=True, verbose_name='Rocket দেখান')
    show_dbbl = models.BooleanField(default=True, verbose_name='DBBL দেখান')

    class Meta:
        verbose_name = 'প্রজেক্ট সেটআপ'
        verbose_name_plural = 'প্রজেক্ট সেটআপ'

    def __str__(self):
        return self.platform_name or 'প্রজেক্ট সেটআপ'

    @classmethod
    def default_steps(cls):
        return [
            'আপনার বিকাশ এ লগইন করুন',
            'পেমেন্ট বাটন এ ক্লিক করুন',
            'নাম্বারটি লিখুন {bkash_number}',
            'টাকার পরিমাণ লিখুন',
            'রেফারেন্স এ আপনার CID নাম্বার লিখুন ({cid})',
            'পাসওয়ার্ড দিন এবং কনফার্ম করুন',
        ]

    @classmethod
    def default_notes(cls):
        return ['অবশ্যই আপনার CID নম্বর লিখবেন']

    @classmethod
    def default_nagad_steps(cls):
        return [
            'নগদ অ্যাপে লগইন করুন',
            'Send Money বা Payment বেছে নিন',
            'নম্বর লিখুন: {nagad_number}',
            'টাকার পরিমাণ লিখুন ({due_amount})',
            'রেফারেন্সে CID: {cid} লিখুন',
            'পিন দিয়ে কনফার্ম করুন',
        ]

    @classmethod
    def default_rocket_steps(cls):
        return [
            'রকেট (*322#) বা অ্যাপে যান',
            'Send Money বেছে নিন',
            'নম্বর লিখুন: {rocket_number}',
            'টাকার পরিমাণ লিখুন ({due_amount})',
            'রেফারেন্সে CID: {cid} লিখুন',
            'পিন দিয়ে কনফার্ম করুন',
        ]

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(
            pk=1,
            defaults={
                'bkash_payment_steps': cls.default_steps(),
                'bkash_payment_notes': cls.default_notes(),
                'nagad_payment_steps': cls.default_nagad_steps(),
                'rocket_payment_steps': cls.default_rocket_steps(),
                'support_phones': '01708331713, 01708331714',
                'call_phones': '01931101313, 01708331713',
            },
        )
        if created and not obj.bkash_merchant_number:
            obj.bkash_merchant_number = ''
        return obj

    def phone_list(self, field_name):
        raw = getattr(self, field_name, '') or ''
        return [p.strip() for p in raw.split(',') if p.strip()]

    def format_text(self, template, **ctx):
        text = template or ''
        for key, val in ctx.items():
            text = text.replace('{' + key + '}', str(val))
        return text

    def payment_method_tutorial(self, method, due_amount=None, cid=''):
        """একটি পেমেন্ট মাধ্যমের টিউটোরিয়াল — সাবস্ক্রিপশন রিনিউ ফর্মে দেখানোর জন্য।"""
        due = due_amount if due_amount is not None else self.default_subscription_amount
        ctx = {
            'due_amount': due,
            'bkash_number': self.bkash_merchant_number or '',
            'nagad_number': self.nagad_number or '',
            'rocket_number': self.rocket_number or '',
            'cid': cid,
            'merchant_number': self.bkash_merchant_number or '',
        }
        method = (method or 'bkash').lower()
        if method == 'nagad':
            steps = self.nagad_payment_steps or self.default_nagad_steps()
            return {
                'method': 'nagad',
                'title': self.nagad_guide_title or 'নগদে পেমেন্ট',
                'pay_to': self.nagad_number,
                'intro': self.format_text(self.nagad_intro_template, **ctx),
                'steps': [self.format_text(s, **ctx) for s in steps],
                'notes': list(self.nagad_payment_notes or self.default_notes()),
                'cid_warning': self.format_text(self.cid_reference_warning, **ctx),
            }
        if method == 'rocket':
            steps = self.rocket_payment_steps or self.default_rocket_steps()
            return {
                'method': 'rocket',
                'title': self.rocket_guide_title or 'রকেটে পেমেন্ট',
                'pay_to': self.rocket_number,
                'intro': self.format_text(self.rocket_intro_template, **ctx),
                'steps': [self.format_text(s, **ctx) for s in steps],
                'notes': list(self.rocket_payment_notes or self.default_notes()),
                'cid_warning': self.format_text(self.cid_reference_warning, **ctx),
            }
        steps = self.bkash_payment_steps or self.default_steps()
        return {
            'method': 'bkash',
            'title': self.bkash_guide_title or 'বিকাশে পেমেন্ট',
            'pay_to': self.bkash_merchant_number,
            'intro': self.format_text(self.bkash_intro_template, **ctx),
            'steps': [self.format_text(s, **ctx) for s in steps],
            'notes': list(self.bkash_payment_notes or self.default_notes()),
            'cid_warning': self.format_text(self.cid_reference_warning, **ctx),
        }

    def billing_config(self, due_amount=None, cid=''):
        due = due_amount if due_amount is not None else self.default_subscription_amount
        bkash = self.bkash_merchant_number or ''
        ctx = {
            'due_amount': due,
            'bkash_number': bkash,
            'nagad_number': self.nagad_number or '',
            'rocket_number': self.rocket_number or '',
            'cid': cid,
            'merchant_number': bkash,
        }
        steps = self.bkash_payment_steps or self.default_steps()
        return {
            'platform_name': self.platform_name,
            'bkash_merchant_number': bkash,
            'nagad_number': self.nagad_number,
            'rocket_number': self.rocket_number,
            'dbbl_number': self.dbbl_number,
            'default_subscription_amount': self.default_subscription_amount,
            'billing_footer_note': self.billing_footer_note,
            'bkash_intro': self.format_text(self.bkash_intro_template, **ctx),
            'cid_reference_warning': self.format_text(self.cid_reference_warning, **ctx),
            'bkash_guide_title': self.bkash_guide_title,
            'bkash_guide_subtitle': self.bkash_guide_subtitle,
            'bkash_payment_steps': [self.format_text(s, **ctx) for s in steps],
            'bkash_payment_notes': list(self.bkash_payment_notes or self.default_notes()),
            'nagad_intro': self.format_text(self.nagad_intro_template, **ctx),
            'nagad_guide_title': self.nagad_guide_title,
            'nagad_payment_steps': [
                self.format_text(s, **ctx) for s in (self.nagad_payment_steps or self.default_nagad_steps())
            ],
            'nagad_payment_notes': list(self.nagad_payment_notes or self.default_notes()),
            'rocket_intro': self.format_text(self.rocket_intro_template, **ctx),
            'rocket_guide_title': self.rocket_guide_title,
            'rocket_payment_steps': [
                self.format_text(s, **ctx) for s in (self.rocket_payment_steps or self.default_rocket_steps())
            ],
            'rocket_payment_notes': list(self.rocket_payment_notes or self.default_notes()),
            'tutorials': {
                'bkash': self.payment_method_tutorial('bkash', due, cid),
                'nagad': self.payment_method_tutorial('nagad', due, cid),
                'rocket': self.payment_method_tutorial('rocket', due, cid),
            },
            'counter_number_hint': self.counter_number_hint,
            'support_phones': self.phone_list('support_phones'),
            'call_phones': self.phone_list('call_phones'),
            'show_nagad': self.show_nagad,
            'show_rocket': self.show_rocket,
            'show_dbbl': self.show_dbbl,
        }
