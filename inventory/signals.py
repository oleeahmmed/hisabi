from decimal import Decimal

from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver

from core.choices import StockMovementType
from inventory.models import Product, StockMovement


def _record_stock_movement(shop, product, movement_type, qty, reference_type, reference_id, date):
    StockMovement.objects.create(
        shop=shop,
        product=product,
        movement_type=movement_type,
        qty=qty,
        date=date,
        reference_type=reference_type,
        reference_id=reference_id,
    )
    delta = qty if movement_type == StockMovementType.IN else -qty
    Product.objects.filter(pk=product.pk).update(current_stock=F('current_stock') + delta)


@receiver(post_save, sender='purchases.PurchaseLine')
def purchase_line_stock_in(sender, instance, created, **kwargs):
    if created and instance.product_id:
        _record_stock_movement(
            shop=instance.purchase.shop,
            product=instance.product,
            movement_type=StockMovementType.IN,
            qty=instance.qty,
            reference_type='purchase',
            reference_id=instance.purchase_id,
            date=instance.purchase.date,
        )


@receiver(post_save, sender='sales.SaleLine')
def sale_line_stock_out(sender, instance, created, **kwargs):
    if created and instance.product_id:
        _record_stock_movement(
            shop=instance.sale.shop,
            product=instance.product,
            movement_type=StockMovementType.OUT,
            qty=instance.qty,
            reference_type='sale',
            reference_id=instance.sale_id,
            date=instance.sale.date,
        )


@receiver(post_save, sender='installments.InstallmentProductLine')
def installment_line_stock_out(sender, instance, created, **kwargs):
    if created and instance.product_id:
        _record_stock_movement(
            shop=instance.contract.shop,
            product=instance.product,
            movement_type=StockMovementType.OUT,
            qty=instance.qty,
            reference_type='installment',
            reference_id=instance.contract_id,
            date=instance.contract.contract_date,
        )


def restore_installment_line_stock(line):
    """কিস্তি লাইন মুছে/বদলালে স্টক ফেরত।"""
    if not line.product_id:
        return
    _record_stock_movement(
        shop=line.contract.shop,
        product=line.product,
        movement_type=StockMovementType.IN,
        qty=line.qty,
        reference_type='installment_reversal',
        reference_id=line.contract_id,
        date=line.contract.contract_date,
    )


@receiver(post_save, sender='sales.DueCollection')
def due_collection_update_customer(sender, instance, created, **kwargs):
    if created:
        from parties.models import Customer
        Customer.objects.filter(pk=instance.customer_id).update(
            current_due=F('current_due') - instance.amount
        )


@receiver(post_save, sender='sales.Sale')
def sale_update_customer_due(sender, instance, created, **kwargs):
    if created and instance.customer_id and instance.due > 0:
        from sales.models import CreditSaleLedger
        CreditSaleLedger.objects.create(
            shop=instance.shop,
            customer_id=instance.customer_id,
            sale=instance,
            due_amount=instance.due,
            remaining=instance.due,
            created_by=instance.created_by,
        )
        from parties.models import Customer
        Customer.objects.filter(pk=instance.customer_id).update(
            current_due=F('current_due') + instance.due
        )
