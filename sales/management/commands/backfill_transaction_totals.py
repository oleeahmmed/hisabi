"""Backfill Sale/Purchase/Installment totals from line rows when header is 0."""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from api.effective_totals import (
    installment_effective_total_price,
    purchase_effective_due,
    purchase_effective_total,
    sale_effective_due,
    sale_effective_total,
)
from installments.models import InstallmentContract, InstallmentSchedule
from purchases.models import Purchase
from sales.models import Sale


class Command(BaseCommand):
    help = 'Fix saved transactions where total/total_price is 0 but lines have amounts'

    def add_arguments(self, parser):
        parser.add_argument('--shop-id', type=int, help='Limit to one shop/tenant id')
        parser.add_argument('--dry-run', action='store_true', help='Print changes without saving')

    @transaction.atomic
    def handle(self, *args, **options):
        dry = options['dry_run']
        shop_id = options.get('shop_id')
        sale_qs = Sale.objects.prefetch_related('lines')
        purchase_qs = Purchase.objects.prefetch_related('lines')
        inst_qs = InstallmentContract.objects.select_related('schedule').prefetch_related('product_lines')
        if shop_id:
            sale_qs = sale_qs.filter(shop_id=shop_id)
            purchase_qs = purchase_qs.filter(shop_id=shop_id)
            inst_qs = inst_qs.filter(shop_id=shop_id)

        sale_fix = purchase_fix = inst_fix = 0

        for sale in sale_qs.filter(total__lte=0):
            total = sale_effective_total(sale)
            if total <= 0:
                continue
            due = sale_effective_due(sale, total)
            sale_fix += 1
            self.stdout.write(f'Sale #{sale.id}: total {sale.total} -> {total}, due -> {due}')
            if not dry:
                sale.total = total
                sale.due = due
                sale.save(update_fields=['total', 'due'])

        for purchase in purchase_qs.filter(total__lte=0):
            total = purchase_effective_total(purchase)
            if total <= 0:
                continue
            due = purchase_effective_due(purchase, total)
            purchase_fix += 1
            self.stdout.write(f'Purchase #{purchase.id}: total {purchase.total} -> {total}, due -> {due}')
            if not dry:
                purchase.total = total
                purchase.due = due
                purchase.save(update_fields=['total', 'due'])

        for contract in inst_qs:
            try:
                sched = contract.schedule
            except InstallmentSchedule.DoesNotExist:
                continue
            if sched.total_price > 0:
                continue
            total = installment_effective_total_price(contract)
            if total <= 0:
                continue
            down = Decimal(str(sched.down_payment or 0))
            due = max(total - down, Decimal('0'))
            inst_fix += 1
            self.stdout.write(
                f'Installment #{contract.id}: total_price {sched.total_price} -> {total}'
            )
            if not dry:
                sched.total_price = total
                if sched.due_amount <= 0 and due > 0:
                    sched.due_amount = due
                sched.save(update_fields=['total_price', 'due_amount'])

        mode = ' (dry-run)' if dry else ''
        self.stdout.write(self.style.SUCCESS(
            f'Done{mode}: sales={sale_fix}, purchases={purchase_fix}, installments={inst_fix}'
        ))
