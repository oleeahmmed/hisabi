"""Seed default installment terms (masum_telecom4.html) for a shop."""

from django.core.management.base import BaseCommand

        from tenants.models import Shop
from installments.models import InstallmentTerms

DEFAULT_TERMS = [
    'নির্ধারিত মাসে কিস্তি পরিশোধ না করলে বকেয়া টাকার উপর প্রতি মাসে ১০% অতিরিক্ত চার্জ প্রযোজ্য হবে। (উপরোক্ত শর্তে আমি সম্মত। ক্রেতার স্বাক্ষর: .......................)',
    'কর্তৃপক্ষের অনুমতি ব্যতীত পণ্যের কোনো অভ্যন্তরীণ যন্ত্রাংশ পরিবর্তন, মডিফাই বা সিল নষ্ট করলে বা মোবাইল ফ্ল্যাশ করার চেষ্টা করলে ১,০০০ (এক হাজার) টাকা জরিমানা প্রযোজ্য হবে।',
    'সকল কিস্তি সম্পূর্ণ পরিশোধ না হওয়া পর্যন্ত পণ্যটির মূল মালিকানা মাসুম টেলিকমের নিকট সংরক্ষিত থাকবে।',
    'পণ্যটি ক্রেতার নিকট হস্তান্তরের পর তা হারিয়ে গেলে, চুরি হলে বা বাহ্যিকভাবে ক্ষতিগ্রস্ত হলে তার সম্পূর্ণ দায়ভার ক্রেতার উপর বর্তাবে।',
    'ক্রেতা প্রদত্ত ঠিকানা বা মোবাইল নম্বর পরিবর্তন হলে তাৎক্ষণিকভাবে কর্তৃপক্ষকে অবহিত করতে হবে।',
    'উপরোক্ত সকল শর্ত মনোযোগ সহকারে পড়ে, বুঝে এবং সম্পূর্ণ সম্মতি প্রদান করে ক্রেতা পণ্যটি অক্ষত অবস্থায় গ্রহণ করেছেন।',
]


class Command(BaseCommand):
    help = 'Create default installment terms for one or all shops'

    def add_arguments(self, parser):
        parser.add_argument('--shop-id', type=int, help='Shop primary key (default: all shops)')

    def handle(self, *args, **options):
        shops = Shop.objects.all()
        if options.get('shop_id'):
            shops = shops.filter(pk=options['shop_id'])

        created = 0
        for shop in shops:
            _, was_created = InstallmentTerms.objects.get_or_create(
                shop=shop,
                is_default=True,
                defaults={'terms_text': DEFAULT_TERMS},
            )
            if was_created:
                created += 1

        self.stdout.write(self.style.SUCCESS(f'Default terms ready. New: {created}'))
