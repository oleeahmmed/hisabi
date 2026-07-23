from django.core.management.base import BaseCommand

from parties.models import Staff
from parties.staff_user import sync_staff_login_user


class Command(BaseCommand):
    help = 'আগে তৈরি স্টাফদের জন্য User + ShopUser সিঙ্ক (লগইন সচল করতে)'

    def handle(self, *args, **options):
        ok = 0
        skip = 0
        for staff in Staff.objects.select_related('shop').filter(is_active=True):
            if not (staff.login_id or '').strip():
                skip += 1
                continue
            try:
                sync_staff_login_user(staff, staff.shop)
                ok += 1
                self.stdout.write(f'  ✓ {staff.name} ({staff.login_id})')
            except Exception as exc:
                self.stderr.write(self.style.ERROR(f'  ✗ {staff.name}: {exc}'))
        self.stdout.write(self.style.SUCCESS(f'সম্পন্ন — {ok} সিঙ্ক, {skip} বাদ (লগইন আইডি নেই)'))
