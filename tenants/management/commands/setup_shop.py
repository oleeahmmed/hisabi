from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from accounts.models import BusinessType, ShopUser
from tenants.models import Shop


class Command(BaseCommand):
    help = 'প্রথম দোকান, admin ইউজার ও ব্যবসার ধরন সেটআপ (SQLite single-tenant)'

    def add_arguments(self, parser):
        parser.add_argument('--member-id', default='125307-3002')
        parser.add_argument('--name', default='মাসুম টেলিকম')
        parser.add_argument('--proprietor', default='মোঃ মাসুম খলিফা')
        parser.add_argument('--phone', default='01718235544')
        parser.add_argument('--business-type', type=int, default=14)
        parser.add_argument('--username', default='admin')
        parser.add_argument('--password', default='admin123')
        parser.add_argument('--skip-fixtures', action='store_true')

    def handle(self, *args, **options):
        if not options['skip_fixtures'] and not BusinessType.objects.exists():
            call_command('loaddata', 'initial_business_types')
            self.stdout.write(self.style.SUCCESS('ব্যবসার ধরন লোড হয়েছে'))

        business_type_id = options['business_type']
        if not BusinessType.objects.filter(pk=business_type_id).exists():
            business_type_id = BusinessType.objects.order_by('pk').values_list('pk', flat=True).first()
            if not business_type_id:
                self.stderr.write('কোনো BusinessType নেই — আগে loaddata initial_business_types চালান')
                return

        shop, created = Shop.objects.get_or_create(
            member_id=options['member_id'],
            defaults={
                'name': options['name'],
                'proprietor': options['proprietor'],
                'phone': options['phone'],
                'business_type_id': business_type_id,
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'দোকান তৈরি: {shop.name}'))
        else:
            self.stdout.write(f'দোকান আগে থেকেই আছে: {shop.name}')

        User = get_user_model()
        user, user_created = User.objects.get_or_create(
            username=options['username'],
            defaults={
                'member_id': options['member_id'],
                'default_shop': shop,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if user_created:
            user.set_password(options['password'])
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Admin তৈরি: {user.username} / {options["password"]}'))
        else:
            self.stdout.write(f'Admin আগে থেকেই আছে: {user.username}')

        ShopUser.objects.get_or_create(
            shop=shop,
            user=user,
            defaults={'is_owner': True, 'is_active': True},
        )

        self.stdout.write(self.style.SUCCESS('সেটআপ সম্পন্ন — python manage.py runserver'))
