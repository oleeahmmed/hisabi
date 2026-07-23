import calendar
import re
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import F
from rest_framework import serializers

from api.mixins import TenantModelSerializer
from installments.models import (
    InstallmentCollection,
    InstallmentContract,
    InstallmentDateRequest,
    InstallmentPayment,
    InstallmentProduct,
    InstallmentProductLine,
    InstallmentSchedule,
    InstallmentTerms,
    StaffCustomerAssignment,
)
from inventory.models import Product


def _apply_collection_to_payments(start_payment, amount, collection_date, staff=None):
    """Apply collected amount across installments, rolling excess to later dues."""
    remaining = Decimal(amount)
    contract = start_payment.contract
    payments = list(
        contract.payments.filter(installment_no__gte=start_payment.installment_no).order_by('installment_no')
    )
    if not payments:
        payments = [start_payment]

    for payment in payments:
        if remaining <= 0:
            break
        due_rem = max(payment.due_amount - payment.paid_amount, Decimal('0'))
        if due_rem <= 0:
            continue
        apply = min(remaining, due_rem)
        payment.paid_amount += apply
        remaining -= apply
        payment.paid_date = collection_date
        if payment.paid_amount >= payment.due_amount:
            payment.status = InstallmentPayment.PaymentStatus.PAID
        elif payment.paid_amount > 0:
            payment.status = InstallmentPayment.PaymentStatus.PARTIAL
        if staff:
            payment.collected_by = staff
        payment.save()

    if remaining > 0:
        last = payments[-1]
        last.paid_amount += remaining
        last.paid_date = collection_date
        if last.paid_amount >= last.due_amount:
            last.status = InstallmentPayment.PaymentStatus.PAID
        elif last.paid_amount > 0:
            last.status = InstallmentPayment.PaymentStatus.PARTIAL
        if staff:
            last.collected_by = staff
        last.save()


def _add_months(base: date, months: int) -> date:
    month = base.month - 1 + months
    year = base.year + month // 12
    month = month % 12 + 1
    day = min(base.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _adjust_customer_due(customer_id, delta):
    """ক্রেতার current_due আপডেট — কিস্তি বাকি হিসাবে যোগ/বিয়োগ।"""
    if not customer_id or not delta:
        return
    from parties.models import Customer
    Customer.objects.filter(pk=customer_id).update(
        current_due=F('current_due') + Decimal(str(delta))
    )


def _schedule_due(schedule):
    if not schedule:
        return Decimal('0')
    return Decimal(str(schedule.due_amount or 0))


def _contract_schedule(contract):
    try:
        return contract.schedule
    except InstallmentSchedule.DoesNotExist:
        return None


def _generate_payments(contract, schedule):
    """Create installment payment rows from schedule (last row absorbs rounding)."""
    first = schedule.first_date
    count = schedule.installment_count
    amount = schedule.installment_amount
    total_due = Decimal(str(schedule.due_amount or 0))
    inst_type = schedule.installment_type
    allocated = Decimal('0')
    due = first
    for i in range(count):
        if inst_type == InstallmentSchedule.InstallmentType.WEEKLY:
            due = first + timedelta(weeks=i)
        elif inst_type == InstallmentSchedule.InstallmentType.DAILY:
            due = first + timedelta(days=i)
        else:
            due = _add_months(first, i)
        if i == count - 1:
            row_amt = max(total_due - allocated, Decimal('0'))
        else:
            row_amt = amount
            allocated += amount
        InstallmentPayment.objects.create(
            contract=contract,
            installment_no=i + 1,
            due_date=due,
            due_amount=row_amt,
        )
    schedule.last_date = due
    schedule.save(update_fields=['last_date'])


class InstallmentProductLineSerializer(serializers.ModelSerializer):
    product_name_display = serializers.CharField(source='product.name', read_only=True, default='')

    class Meta:
        model = InstallmentProductLine
        fields = '__all__'


class InstallmentProductLineWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstallmentProductLine
        exclude = ['contract']
        extra_kwargs = {'total': {'required': False}}


class InstallmentScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstallmentSchedule
        fields = '__all__'


class InstallmentPaymentSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='contract.customer.name', read_only=True)
    customer_phone = serializers.CharField(source='contract.customer.phone', read_only=True)
    customer_address = serializers.CharField(source='contract.customer.address', read_only=True)
    customer_info = serializers.SerializerMethodField()
    area_name = serializers.CharField(source='contract.customer.area.name', read_only=True, default='')
    receipt_no = serializers.CharField(source='contract.receipt_no', read_only=True, default='')
    guarantor_info = serializers.CharField(source='contract.customer.guarantor_info', read_only=True, default='')
    installment_type = serializers.CharField(source='contract.schedule.installment_type', read_only=True, default='')
    remaining = serializers.SerializerMethodField()
    last_paid_date = serializers.SerializerMethodField()

    class Meta:
        model = InstallmentPayment
        fields = '__all__'

    def get_customer_info(self, obj):
        c = obj.contract.customer
        parts = [f'{c.name} {c.member_no or ""}'.strip()]
        if c.address:
            parts.append(f'ঠিকানা: {c.address}')
        if c.guarantor_info:
            parts.append(f'জামানতকারী: {c.guarantor_info}')
        return ' '.join(parts)

    def get_remaining(self, obj):
        return max(obj.due_amount - obj.paid_amount, Decimal('0'))

    def get_last_paid_date(self, obj):
        return obj.paid_date


class InstallmentProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstallmentProduct
        fields = '__all__'


class InstallmentContractSerializer(TenantModelSerializer):
    product_info = InstallmentProductSerializer(read_only=True)
    product_lines = InstallmentProductLineSerializer(many=True, read_only=True)
    schedule = InstallmentScheduleSerializer(read_only=True)
    payments = InstallmentPaymentSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    customer_phone = serializers.CharField(source='customer.phone', read_only=True)
    customer_address = serializers.CharField(source='customer.address', read_only=True)
    area_name = serializers.CharField(source='customer.area.name', read_only=True, default='')
    customer_info = serializers.SerializerMethodField()
    remaining_due = serializers.SerializerMethodField()
    staff_name = serializers.CharField(source='assigned_staff.name', read_only=True, default='')
    total_price = serializers.DecimalField(
        source='schedule.total_price', read_only=True, max_digits=14, decimal_places=2, default=Decimal('0'),
    )
    down_payment = serializers.DecimalField(
        source='schedule.down_payment', read_only=True, max_digits=14, decimal_places=2, default=Decimal('0'),
    )
    installment_count = serializers.IntegerField(source='schedule.installment_count', read_only=True, default=0)
    installment_amount = serializers.DecimalField(
        source='schedule.installment_amount', read_only=True, max_digits=14, decimal_places=2, default=Decimal('0'),
    )

    class Meta:
        model = InstallmentContract
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        total = Decimal(str(data.get('total_price') or 0))
        if total <= 0:
            line_sum = sum((pl.total for pl in instance.product_lines.all()), Decimal('0'))
            if line_sum > 0:
                data['total_price'] = str(line_sum)
        if Decimal(str(data.get('remaining_due') or 0)) <= 0:
            rem = self.get_remaining_due(instance)
            if rem > 0:
                data['remaining_due'] = str(rem)
        return data

    def get_customer_info(self, obj):
        c = obj.customer
        parts = [f'ক্রেতার নাম: {c.name} {c.member_no or ""}'.strip()]
        if c.address:
            parts.append(f'ঠিকানা: {c.address}')
        return ' '.join(parts)

    def get_remaining_due(self, obj):
        total = Decimal('0')
        for p in obj.payments.all():
            total += max(p.due_amount - p.paid_amount, Decimal('0'))
        return total


class InstallmentContractWriteSerializer(TenantModelSerializer):
    product_name = serializers.CharField(write_only=True, required=False)
    brand_model = serializers.CharField(write_only=True, required=False)
    serial_code = serializers.CharField(write_only=True, required=False)
    color_warranty = serializers.CharField(write_only=True, required=False)
    total_price = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    down_payment = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    due_amount = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    installment_count = serializers.IntegerField(write_only=True, required=False)
    installment_amount = serializers.DecimalField(max_digits=14, decimal_places=2, write_only=True, required=False)
    installment_type = serializers.CharField(write_only=True, required=False, default='monthly')
    first_date = serializers.DateField(write_only=True, required=False)
    last_date = serializers.DateField(write_only=True, required=False)
    lines = InstallmentProductLineWriteSerializer(many=True, required=False, write_only=True)

    _SCHEDULE_KEYS = (
        'total_price', 'down_payment', 'due_amount', 'installment_count',
        'installment_amount', 'installment_type', 'first_date', 'last_date',
    )
    _PRODUCT_KEYS = ('product_name', 'brand_model', 'serial_code', 'color_warranty')

    class Meta:
        model = InstallmentContract
        fields = '__all__'

    def _pop_schedule_fields(self, validated_data):
        schedule_fields = {}
        for key in self._SCHEDULE_KEYS:
            if key in validated_data:
                schedule_fields[key] = validated_data.pop(key)
        return schedule_fields

    def _pop_product_fields(self, validated_data):
        product_fields = {}
        for key in self._PRODUCT_KEYS:
            if key in validated_data:
                product_fields[key] = validated_data.pop(key)
        return product_fields

    @staticmethod
    def _validate_schedule_fields(schedule_fields, line_total):
        total = schedule_fields.get('total_price')
        if total is None:
            total = line_total
        if not isinstance(total, Decimal):
            total = Decimal(str(total or 0))
        if total <= 0:
            raise serializers.ValidationError({'total_price': 'মোট মূল্য ০ এর বেশি হতে হবে।'})

        count = int(schedule_fields.get('installment_count') or 0)
        if count < 1:
            raise serializers.ValidationError({'installment_count': 'কিস্তি সংখ্যা অন্তত ১ হতে হবে।'})

        down = schedule_fields.get('down_payment') or Decimal('0')
        if not isinstance(down, Decimal):
            down = Decimal(str(down))
        due = schedule_fields.get('due_amount')
        if due is None:
            due = max(total - down, Decimal('0'))
        elif not isinstance(due, Decimal):
            due = Decimal(str(due))
        if due <= 0:
            raise serializers.ValidationError({'due_amount': 'বাকি টাকা ০ এর বেশি হতে হবে।'})

        inst_amt = schedule_fields.get('installment_amount')
        if inst_amt is None and count:
            inst_amt = (due / count).quantize(Decimal('0.01'))
        elif inst_amt is not None and not isinstance(inst_amt, Decimal):
            inst_amt = Decimal(str(inst_amt))
        if not inst_amt or inst_amt <= 0:
            raise serializers.ValidationError({'installment_amount': 'প্রতি কিস্তির পরিমাণ ০ এর বেশি হতে হবে।'})

        if not schedule_fields.get('first_date'):
            raise serializers.ValidationError({'first_date': 'প্রথম কিস্তির তারিখ দিন।'})

    def _create_lines(self, contract, lines_data):
        line_total = Decimal('0')
        for line in lines_data:
            qty = line.get('qty', 1)
            price = line.get('unit_price', 0)
            vat = line.get('vat_amount', 0)
            line_total_val = line.get('total') or qty * price + vat
            line['total'] = line_total_val
            pname = line.pop('product_name', None)
            product = line.get('product')
            if isinstance(product, Product):
                pname = pname or product.name
            InstallmentProductLine.objects.create(
                contract=contract,
                product_name=pname or 'পণ্য',
                **line,
            )
            line_total += line_total_val
        return line_total

    def _apply_schedule(self, contract, schedule_fields, line_total):
        self._finalize_schedule_fields(schedule_fields, line_total)
        self._validate_schedule_fields(schedule_fields, line_total)

        first = schedule_fields['first_date']
        count = schedule_fields['installment_count']
        inst_type = schedule_fields.get('installment_type', InstallmentSchedule.InstallmentType.MONTHLY)
        if not schedule_fields.get('last_date'):
            if inst_type == InstallmentSchedule.InstallmentType.WEEKLY:
                schedule_fields['last_date'] = first + timedelta(weeks=count - 1)
            elif inst_type == InstallmentSchedule.InstallmentType.DAILY:
                schedule_fields['last_date'] = first + timedelta(days=count - 1)
            else:
                schedule_fields['last_date'] = _add_months(first, count - 1)

        schedule = InstallmentSchedule.objects.create(contract=contract, **schedule_fields)
        _generate_payments(contract, schedule)
        return schedule

    @transaction.atomic
    def create(self, validated_data):
        lines_data = validated_data.pop('lines', [])
        product_fields = self._pop_product_fields(validated_data)
        schedule_fields = self._pop_schedule_fields(validated_data)

        if not validated_data.get('receipt_no'):
            from django.utils import timezone
            validated_data['receipt_no'] = timezone.localtime().strftime('%d%m%Y-%H%M%S')

        contract = super().create(validated_data)
        line_total = self._create_lines(contract, lines_data) if lines_data else Decimal('0')

        if lines_data and not product_fields.get('product_name'):
            product_fields['product_name'] = ', '.join(
                InstallmentProductLine.objects.filter(contract=contract).values_list('product_name', flat=True)
            )
        if product_fields:
            InstallmentProduct.objects.create(contract=contract, **product_fields)

        if schedule_fields or line_total > 0:
            if not schedule_fields:
                schedule_fields = {}
            schedule = self._apply_schedule(contract, schedule_fields, line_total)
            # বাকি অংশ ক্রেতার হিসাবে যোগ (ডাউন বাদে) — ড্যাশবোর্ড/বাকি তালিকায় দেখায়
            _adjust_customer_due(contract.customer_id, _schedule_due(schedule))

        return contract

    @transaction.atomic
    def update(self, instance, validated_data):
        lines_data = validated_data.pop('lines', None)
        product_fields = self._pop_product_fields(validated_data)
        schedule_fields = self._pop_schedule_fields(validated_data)

        has_payments = instance.payments.filter(paid_amount__gt=0).exists()
        if has_payments and (lines_data is not None or schedule_fields):
            raise serializers.ValidationError(
                'কিস্তি গ্রহণ শুরু হলে টাকার হিসাব বা পণ্য লাইন পরিবর্তন করা যাবে না।'
            )

        old_due = _schedule_due(_contract_schedule(instance))
        old_customer_id = instance.customer_id
        contract = super().update(instance, validated_data)

        if lines_data is not None and not has_payments:
            from inventory.signals import restore_installment_line_stock
            for old in list(contract.product_lines.select_related('product', 'contract')):
                restore_installment_line_stock(old)
            contract.product_lines.all().delete()
            line_total = self._create_lines(contract, lines_data)
        else:
            line_total = sum(
                (pl.total for pl in contract.product_lines.all()),
                Decimal('0'),
            )

        if product_fields:
            InstallmentProduct.objects.update_or_create(contract=contract, defaults=product_fields)

        if schedule_fields and not has_payments:
            contract.payments.all().delete()
            if hasattr(contract, 'schedule') and contract.schedule:
                contract.schedule.delete()
            schedule = self._apply_schedule(contract, schedule_fields, line_total)
            new_due = _schedule_due(schedule)
            # পুরনো বাকি সরাও, নতুন বাকি বসাও (ক্রেতা বদলালেও ঠিক)
            if old_customer_id:
                _adjust_customer_due(old_customer_id, -old_due)
            _adjust_customer_due(contract.customer_id, new_due)
        elif old_customer_id and contract.customer_id != old_customer_id and not has_payments:
            # শুধু ক্রেতা বদলেছে — বাকি নতুন ক্রেতায় সরান
            _adjust_customer_due(old_customer_id, -old_due)
            _adjust_customer_due(contract.customer_id, old_due)

        return contract

    @staticmethod
    def _finalize_schedule_fields(schedule_fields, line_total):
        """Ensure schedule totals exist before DB insert (line_total may be 0)."""
        posted_total = schedule_fields.get('total_price')
        if posted_total is None:
            schedule_fields['total_price'] = line_total
        elif not posted_total and line_total:
            schedule_fields['total_price'] = line_total

        total = schedule_fields.get('total_price')
        if total is None:
            schedule_fields['total_price'] = Decimal('0')
            total = Decimal('0')
        elif not isinstance(total, Decimal):
            schedule_fields['total_price'] = Decimal(str(total))
            total = schedule_fields['total_price']

        if schedule_fields.get('down_payment') is None:
            schedule_fields['down_payment'] = Decimal('0')

        if schedule_fields.get('due_amount') is None:
            down = schedule_fields.get('down_payment') or Decimal('0')
            schedule_fields['due_amount'] = max(total - down, Decimal('0'))
        elif not schedule_fields.get('due_amount') and total:
            down = schedule_fields.get('down_payment') or Decimal('0')
            schedule_fields['due_amount'] = max(total - down, Decimal('0'))

        if schedule_fields.get('installment_amount') is None and schedule_fields.get('installment_count'):
            count = schedule_fields['installment_count']
            due = schedule_fields.get('due_amount') or Decimal('0')
            if count and due:
                schedule_fields['installment_amount'] = (due / count).quantize(Decimal('0.01'))
            else:
                schedule_fields['installment_amount'] = Decimal('0')


class InstallmentCollectionSerializer(TenantModelSerializer):
    customer_name = serializers.CharField(source='contract.customer.name', read_only=True)
    contract_receipt = serializers.CharField(source='contract.receipt_no', read_only=True, default='')
    staff_name = serializers.CharField(source='staff.name', read_only=True, default='')
    discount_amount = serializers.SerializerMethodField()
    received_amount = serializers.SerializerMethodField()

    class Meta:
        model = InstallmentCollection
        fields = '__all__'

    def get_discount_amount(self, obj):
        note = obj.note or ''
        m = re.search(r'ছাড়:\s*([\d.]+)', note)
        return Decimal(m.group(1)) if m else Decimal('0')

    def get_received_amount(self, obj):
        return obj.amount + self.get_discount_amount(obj)

    @transaction.atomic
    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated and not validated_data.get('staff'):
            staff_qs = getattr(request.user, 'staff_profiles', None)
            if staff_qs is not None:
                tenant = validated_data.get('shop') or getattr(request, 'tenant', None)
                prof = staff_qs.filter(shop=tenant).first() if tenant else staff_qs.first()
                if prof:
                    validated_data['staff'] = prof
        payment = validated_data['payment']
        amount = validated_data['amount']
        if amount <= 0:
            raise serializers.ValidationError({'amount': 'টাকা গ্রহণের পরিমাণ ০ এর বেশি হতে হবে'})
        collection = super().create(validated_data)
        _apply_collection_to_payments(
            payment,
            amount,
            collection.date,
            collection.staff,
        )
        # কিস্তি গ্রহণ → ক্রেতার বাকি হিসাব কমাও
        _adjust_customer_due(collection.contract.customer_id, -Decimal(str(amount)))
        return collection


class InstallmentTermsSerializer(TenantModelSerializer):
    class Meta:
        model = InstallmentTerms
        fields = '__all__'


class StaffCustomerAssignmentSerializer(TenantModelSerializer):
    staff_name = serializers.CharField(source='staff.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    customer_phone = serializers.CharField(source='customer.phone', read_only=True)
    customer_address = serializers.CharField(source='customer.address', read_only=True)

    class Meta:
        model = StaffCustomerAssignment
        fields = '__all__'


class InstallmentDateRequestSerializer(TenantModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)

    class Meta:
        model = InstallmentDateRequest
        fields = '__all__'
