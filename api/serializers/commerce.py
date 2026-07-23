from decimal import Decimal

from django.db import transaction
from django.db.models import F
from rest_framework import serializers

from api.mixins import TenantModelSerializer
from inventory.models import Product
from purchases.models import (
    Purchase,
    PurchaseLine,
    PurchasePayment,
    PurchaseReturn,
    PurchaseReturnLine,
    SupplierPayment,
)
from sales.models import (
    DueCollection,
    ProductSample,
    Sale,
    SaleLine,
    SalePayment,
    SaleReturn,
    SaleReturnLine,
)


class PurchaseLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    batch_name = serializers.CharField(source='batch.name', read_only=True, default='')

    class Meta:
        model = PurchaseLine
        fields = '__all__'


class PurchaseLineWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseLine
        exclude = ['purchase']
        extra_kwargs = {'total': {'required': False}}


class PurchasePaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchasePayment
        fields = '__all__'


class PurchaseSerializer(TenantModelSerializer):
    lines = PurchaseLineWriteSerializer(many=True, required=False, write_only=True)
    line_items = PurchaseLineSerializer(source='lines', many=True, read_only=True)
    payments = PurchasePaymentSerializer(many=True, read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True, default='')

    class Meta:
        model = Purchase
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        total = Decimal(str(data.get('total') or 0))
        if total <= 0:
            line_sum = sum((l.total for l in instance.lines.all()), Decimal('0'))
            if line_sum > 0:
                data['total'] = str(line_sum)
                paid = Decimal(str(instance.paid or 0))
                data['due'] = str(max(line_sum - paid, Decimal('0')))
        return data

    @transaction.atomic
    def create(self, validated_data):
        lines_data = validated_data.pop('lines', [])
        validated_data.pop('total', None)
        validated_data.pop('due', None)
        purchase = super().create(validated_data)
        total = Decimal('0')
        for line in lines_data:
            qty = line['qty']
            unit_price = line.get('unit_price', 0)
            line_total = line.get('total') or qty * unit_price + line.get('vat_amount', 0)
            line['total'] = line_total
            product = line.get('product')
            PurchaseLine.objects.create(purchase=purchase, **line)
            total += line_total
            if isinstance(product, Product) and line.get('sale_price'):
                Product.objects.filter(pk=product.pk).update(sale_price=line['sale_price'])
        if lines_data and total <= 0:
            raise serializers.ValidationError({'lines': 'ক্রয়ের মোট পরিমাণ ০ এর বেশি হতে হবে।'})
        if lines_data:
            purchase.total = total
            purchase.due = max(total - purchase.paid, Decimal('0'))
            purchase.save(update_fields=['total', 'due'])
        supplier = purchase.supplier
        if supplier and purchase.payment_type == 'credit' and purchase.due > 0:
            from parties.models import Supplier
            Supplier.objects.filter(pk=supplier.pk).update(
                current_balance=F('current_balance') + purchase.due,
            )
        return purchase


class PurchaseReturnLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = PurchaseReturnLine
        fields = '__all__'


class PurchaseReturnSerializer(TenantModelSerializer):
    lines = PurchaseReturnLineSerializer(many=True, read_only=True)
    purchase_invoice = serializers.CharField(source='purchase.invoice_no', read_only=True, default='')

    class Meta:
        model = PurchaseReturn
        fields = '__all__'


class SupplierPaymentSerializer(TenantModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)

    class Meta:
        model = SupplierPayment
        fields = '__all__'

    @transaction.atomic
    def create(self, validated_data):
        payment = super().create(validated_data)
        if payment.supplier_id and payment.amount > 0:
            from parties.models import Supplier
            Supplier.objects.filter(pk=payment.supplier_id).update(
                current_balance=F('current_balance') - payment.amount,
            )
        return payment


class SaleLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    unit_name = serializers.CharField(source='product.unit.name', read_only=True, default='')

    class Meta:
        model = SaleLine
        fields = '__all__'


class SaleLineWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleLine
        exclude = ['sale']
        extra_kwargs = {'total': {'required': False}}


class SalePaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalePayment
        fields = '__all__'


class SaleSerializer(TenantModelSerializer):
    lines = SaleLineWriteSerializer(many=True, required=False, write_only=True)
    line_items = SaleLineSerializer(source='lines', many=True, read_only=True)
    payments = SalePaymentSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True, default='')

    class Meta:
        model = Sale
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        total = Decimal(str(data.get('total') or 0))
        if total <= 0:
            line_sum = sum((l.total for l in instance.lines.all()), Decimal('0'))
            if line_sum > 0:
                disc = Decimal(str(instance.discount or 0))
                total = max(line_sum - disc, Decimal('0'))
                data['total'] = str(total)
                paid = Decimal(str(instance.paid or 0))
                data['due'] = str(max(total - paid, Decimal('0')))
        return data

    @transaction.atomic
    def create(self, validated_data):
        lines_data = validated_data.pop('lines', [])
        validated_data.pop('total', None)
        validated_data.pop('due', None)
        discount = validated_data.get('discount') or Decimal('0')
        payment_type = validated_data.get('payment_type') or 'cash'
        paid = validated_data.get('paid') or Decimal('0')
        customer = validated_data.get('customer')
        line_total = Decimal('0')
        for line in lines_data:
            qty = line['qty']
            unit_price = line.get('unit_price', 0)
            vat = line.get('vat_amount', 0)
            line_sum = line.get('total') or qty * unit_price + vat
            line['total'] = line_sum
            line_total += line_sum
        if line_total <= 0:
            raise serializers.ValidationError({'lines': 'বিক্রয়ের মোট পরিমাণ ০ এর বেশি হতে হবে।'})
        net = max(line_total - discount, Decimal('0'))
        due = max(net - paid, Decimal('0'))
        if (payment_type == 'credit' or due > 0) and not customer:
            raise serializers.ValidationError({'customer': 'বাকি বিক্রয়ের জন্য ক্রেতা নির্বাচন আবশ্যক।'})
        sale = super().create(validated_data)
        for line in lines_data:
            SaleLine.objects.create(sale=sale, **line)
        sale.total = net
        sale.due = due
        sale.save(update_fields=['total', 'due'])
        return sale


class SaleReturnLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = SaleReturnLine
        fields = '__all__'


class SaleReturnSerializer(TenantModelSerializer):
    lines = SaleReturnLineSerializer(many=True, read_only=True)
    sale_invoice = serializers.CharField(source='sale.invoice_no', read_only=True, default='')

    class Meta:
        model = SaleReturn
        fields = '__all__'


class DueCollectionSerializer(TenantModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)

    class Meta:
        model = DueCollection
        fields = '__all__'

    @transaction.atomic
    def create(self, validated_data):
        collection = super().create(validated_data)
        remaining = collection.amount
        from sales.models import CreditSaleLedger
        for sale in Sale.objects.filter(customer=collection.customer, due__gt=0).order_by('date', 'id'):
            if remaining <= 0:
                break
            pay = min(sale.due, remaining)
            sale.paid += pay
            sale.due -= pay
            sale.save(update_fields=['paid', 'due'])
            ledger = CreditSaleLedger.objects.filter(sale=sale).first()
            if ledger:
                ledger.collected += pay
                ledger.remaining = max(ledger.remaining - pay, Decimal('0'))
                ledger.save(update_fields=['collected', 'remaining'])
            remaining -= pay
        return collection


class ProductSampleSerializer(TenantModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True, default='')

    class Meta:
        model = ProductSample
        fields = '__all__'

    @transaction.atomic
    def create(self, validated_data):
        sample = super().create(validated_data)
        if sample.product_id and sample.qty > 0:
            Product.objects.filter(pk=sample.product_id).update(
                current_stock=F('current_stock') - sample.qty,
            )
        return sample
