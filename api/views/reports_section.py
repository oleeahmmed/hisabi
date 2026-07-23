from decimal import Decimal

from django.db.models import Sum
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import HasAPIPermission
from core.choices import PaymentType
from installments.models import InstallmentCollection, InstallmentContract, InstallmentSchedule
from inventory.models import BatchMaster, Product, StockBatch
from ledger.models import CashDepositEntry, Expense, IncomeExpenseSector, IncomeExpenseTransaction
from loans.models import CreditGiven, LoanReceived
from purchases.models import Purchase, PurchaseLine, SupplierPayment
from sales.models import DueCollection, Sale, SaleLine, SaleReturn


def _tenant(request):
    return getattr(request, 'tenant', None)


def _dates(request):
    return request.query_params.get('date_from'), request.query_params.get('date_to')


def _apply_dates(qs, date_field, date_from, date_to):
    if date_from:
        qs = qs.filter(**{f'{date_field}__gte': date_from})
    if date_to:
        qs = qs.filter(**{f'{date_field}__lte': date_to})
    return qs


class IncomeExpenseSectorReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        sector_id = request.query_params.get('sector')
        sectors = IncomeExpenseSector.objects.filter(shop=tenant, is_active=True)
        if sector_id and sector_id != 'all':
            sectors = sectors.filter(id=sector_id)

        rows = []
        total_deposit = total_expense = Decimal('0')
        for s in sectors:
            tx = IncomeExpenseTransaction.objects.filter(sector=s, shop=tenant)
            tx = _apply_dates(tx, 'date', date_from, date_to)
            dep = tx.filter(transaction_type='deposit').aggregate(v=Sum('amount'))['v'] or Decimal('0')
            exp = tx.filter(transaction_type='expense').aggregate(v=Sum('amount'))['v'] or Decimal('0')
            profit = dep - exp
            total_deposit += dep
            total_expense += exp
            rows.append({
                'id': s.id,
                'name': s.name,
                'total_deposit': dep,
                'total_expense': exp,
                'total_profit': profit,
            })

        return Response({
            'rows': rows,
            'total_deposit': total_deposit,
            'total_expense': total_expense,
            'total_profit': total_deposit - total_expense,
            'count': len(rows),
        })


class StockReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        category = request.query_params.get('category')
        product_id = request.query_params.get('product')
        batch_id = request.query_params.get('batch')
        stock_status = request.query_params.get('stock_status', 'in_stock')

        qs = Product.objects.filter(shop=tenant, is_active=True).select_related('category')
        if category and category != 'all':
            qs = qs.filter(category_id=category)
        if product_id and product_id != 'all':
            qs = qs.filter(id=product_id)
        if stock_status == 'in_stock':
            qs = qs.filter(current_stock__gt=0)
        elif stock_status == 'out_of_stock':
            qs = qs.filter(current_stock__lte=0)

        if batch_id and batch_id != 'all':
            product_ids = PurchaseLine.objects.filter(
                batch_id=batch_id,
                purchase__shop=tenant,
            ).values_list('product_id', flat=True).distinct()
            qs = qs.filter(id__in=product_ids)

        batch_map = {}
        if batch_id and batch_id != 'all':
            bm = BatchMaster.objects.filter(shop=tenant, id=batch_id).first()
            batch_name = bm.name if bm else 'পণ্যের ব্যাচ'
            for p in qs:
                batch_map[p.id] = batch_name
        else:
            for sb in StockBatch.objects.filter(product__in=qs).select_related('product'):
                batch_map.setdefault(sb.product_id, sb.batch_no)
            for pl in PurchaseLine.objects.filter(
                product__in=qs, batch__isnull=False, purchase__shop=tenant,
            ).select_related('batch'):
                batch_map.setdefault(pl.product_id, pl.batch.name)

        rows = []
        for p in qs.order_by('name'):
            stock = p.current_stock or Decimal('0')
            price = p.purchase_price or Decimal('0')
            rows.append({
                'product_id': p.id,
                'product_name': p.name,
                'current_stock': stock,
                'batch_name': batch_map.get(p.id, 'পণ্যের ব্যাচ'),
                'purchase_price': price,
                'stock_value': stock * price,
            })

        return Response({'rows': rows, 'count': len(rows)})


class StockByProductReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        product_id = request.query_params.get('product')
        stock_status = request.query_params.get('stock_status', 'in_stock')

        qs = Product.objects.filter(shop=tenant, is_active=True)
        if product_id and product_id != 'all':
            qs = qs.filter(id=product_id)
        if stock_status == 'in_stock':
            qs = qs.filter(current_stock__gt=0)
        elif stock_status == 'out_of_stock':
            qs = qs.filter(current_stock__lte=0)

        rows = [{
            'product_name': p.name,
            'current_stock': p.current_stock or Decimal('0'),
        } for p in qs.order_by('name')]
        return Response({'rows': rows, 'count': len(rows)})


class ProductLedgerReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        product_id = request.query_params.get('product')
        if not product_id:
            return Response({'error': 'পণ্য নির্বাচন করুন'}, status=400)

        product = Product.objects.filter(shop=tenant, id=product_id).first()
        if not product:
            return Response({'error': 'পণ্য পাওয়া যায়নি'}, status=404)

        plines = PurchaseLine.objects.filter(product=product, purchase__shop=tenant)
        plines = _apply_dates(plines, 'purchase__date', date_from, date_to)
        slines = SaleLine.objects.filter(product=product, sale__shop=tenant)
        slines = _apply_dates(slines, 'sale__date', date_from, date_to)

        total_purchase_qty = plines.aggregate(v=Sum('qty'))['v'] or Decimal('0')
        total_purchase_amount = plines.aggregate(v=Sum('total'))['v'] or Decimal('0')
        total_sale_qty = slines.aggregate(v=Sum('qty'))['v'] or Decimal('0')
        total_sale_amount = slines.aggregate(v=Sum('total'))['v'] or Decimal('0')

        previous_stock = product.current_stock - total_purchase_qty + total_sale_qty

        rows = []
        for pl in plines.select_related('purchase').order_by('purchase__date', 'id'):
            rows.append({
                'date': pl.purchase.date.isoformat(),
                'type': 'ক্রয়',
                'qty': pl.qty,
                'amount': pl.total,
                'description': pl.purchase.invoice_no or f'ক্রয় #{pl.purchase_id}',
            })
        for sl in slines.select_related('sale').order_by('sale__date', 'id'):
            rows.append({
                'date': sl.sale.date.isoformat(),
                'type': 'বিক্রয়',
                'qty': sl.qty,
                'amount': sl.total,
                'description': sl.sale.invoice_no or f'বিক্রয় #{sl.sale_id}',
            })
        rows.sort(key=lambda r: r['date'])

        return Response({
            'product_name': product.name,
            'total_purchase_qty': total_purchase_qty,
            'total_purchase_amount': total_purchase_amount,
            'total_sale_qty': total_sale_qty,
            'total_sale_amount': total_sale_amount,
            'previous_stock': previous_stock,
            'rows': rows,
            'count': len(rows),
        })


class GrossProfitReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)

        sales_qs = _apply_dates(Sale.objects.filter(shop=tenant), 'date', date_from, date_to)
        purchase_qs = _apply_dates(Purchase.objects.filter(shop=tenant), 'date', date_from, date_to)
        return_qs = _apply_dates(SaleReturn.objects.filter(shop=tenant), 'date', date_from, date_to)

        sales = sales_qs.aggregate(v=Sum('total'))['v'] or Decimal('0')
        purchase = purchase_qs.aggregate(v=Sum('total'))['v'] or Decimal('0')
        discount = sales_qs.aggregate(v=Sum('discount'))['v'] or Decimal('0')
        sales_return = return_qs.aggregate(v=Sum('total'))['v'] or Decimal('0')
        profit = sales - purchase - discount - sales_return

        categories = [
            {'key': 'sales', 'label': 'বিক্রয়', 'value': sales},
            {'key': 'purchase', 'label': 'ক্রয়', 'value': purchase},
            {'key': 'discount', 'label': 'ছাড়', 'value': discount},
            {'key': 'profit', 'label': 'মুনাফা', 'value': profit},
            {'key': 'delivery', 'label': 'ডেলিভারি চার্জ', 'value': Decimal('0')},
            {'key': 'sales_return', 'label': 'বিক্রয় ফেরত', 'value': sales_return},
            {'key': 'return_cost', 'label': 'বিক্রয় ফেরতের ক্রয় মূল্য', 'value': Decimal('0')},
            {'key': 'penalty', 'label': 'ফেরতের জরিমানা', 'value': Decimal('0')},
            {'key': 'total_profit', 'label': 'মোট মুনাফা', 'value': profit},
        ]
        return Response({'categories': categories, 'total_profit': profit})


class NetProfitReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)

        gross = GrossProfitReportView().get(request).data
        profit = Decimal(str(gross.get('total_profit', 0)))

        expense_qs = _apply_dates(Expense.objects.filter(shop=tenant), 'date', date_from, date_to)
        expenses = expense_qs.aggregate(v=Sum('amount'))['v'] or Decimal('0')
        sales = Decimal(str(next((c['value'] for c in gross['categories'] if c['key'] == 'sales'), 0)))
        purchase = Decimal(str(next((c['value'] for c in gross['categories'] if c['key'] == 'purchase'), 0)))
        discount = Decimal(str(next((c['value'] for c in gross['categories'] if c['key'] == 'discount'), 0)))
        sales_return = Decimal(str(next((c['value'] for c in gross['categories'] if c['key'] == 'sales_return'), 0)))
        net = profit - expenses

        categories = [
            {'key': 'sales', 'label': 'বিক্রয়', 'value': sales},
            {'key': 'purchase', 'label': 'ক্রয়', 'value': purchase},
            {'key': 'rent', 'label': 'ভাড়', 'value': Decimal('0')},
            {'key': 'profit', 'label': 'মুনাফা', 'value': profit},
            {'key': 'delivery', 'label': 'ডেলিভারি চার্জ', 'value': Decimal('0')},
            {'key': 'sales_return', 'label': 'বিক্রয় ফেরত', 'value': sales_return},
            {'key': 'return_cost', 'label': 'বিক্রয় ফেরতের ক্রয় মূল্য', 'value': Decimal('0')},
            {'key': 'penalty', 'label': 'ফেরতের জরিমানা', 'value': Decimal('0')},
            {'key': 'expense', 'label': 'খরচ', 'value': expenses},
            {'key': 'total_profit', 'label': 'মোট মুনাফা', 'value': net},
        ]
        return Response({'categories': categories, 'total_profit': net, 'total_expense': expenses})


class LedgerReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)

        collections = []
        total_collected = Decimal('0')

        inst_qs = _apply_dates(
            InstallmentCollection.objects.filter(shop=tenant).select_related(
                'contract', 'contract__customer', 'payment',
            ),
            'date', date_from, date_to,
        )
        for ic in inst_qs.order_by('date', 'id'):
            cust = ic.contract.customer
            label = f'{cust.name} {ic.contract.member_no or ic.contract_id}'
            collections.append({
                'date': ic.date.isoformat(),
                'type': 'কিস্তির বাকি গ্রহণ',
                'description': label,
                'amount': ic.amount,
            })
            total_collected += ic.amount

        down_qs = _apply_dates(
            InstallmentContract.objects.filter(shop=tenant).select_related('customer', 'schedule'),
            'contract_date', date_from, date_to,
        )
        for c in down_qs:
            down = getattr(c.schedule, 'down_payment', None) or Decimal('0')
            if down <= 0:
                continue
            collections.append({
                'date': c.contract_date.isoformat(),
                'type': 'কিস্তির ডাউনপেমেন্ট',
                'description': f'{c.customer.name} {c.member_no or c.id}',
                'amount': down,
            })
            total_collected += down

        due_qs = _apply_dates(
            DueCollection.objects.filter(shop=tenant).select_related('customer'),
            'date', date_from, date_to,
        )
        for dc in due_qs:
            collections.append({
                'date': dc.date.isoformat(),
                'type': 'বাকি গ্রহণ',
                'description': f'{dc.customer.name} {dc.customer.phone or ""}'.strip(),
                'amount': dc.amount,
            })
            total_collected += dc.amount

        collections.sort(key=lambda r: r['date'])

        expenses = []
        total_expense = Decimal('0')

        exp_qs = _apply_dates(Expense.objects.filter(shop=tenant).select_related('category'), 'date', date_from, date_to)
        for e in exp_qs.order_by('date', 'id'):
            expenses.append({
                'date': e.date.isoformat(),
                'type': e.category.name if e.category_id else 'খরচ',
                'description': e.description or 'N/A',
                'amount': e.amount,
            })
            total_expense += e.amount

        pur_qs = _apply_dates(
            Purchase.objects.filter(shop=tenant, payment_type=PaymentType.CASH),
            'date', date_from, date_to,
        )
        for p in pur_qs.order_by('date', 'id'):
            expenses.append({
                'date': p.date.isoformat(),
                'type': 'নগদ ক্রয়',
                'description': p.note or 'Opening Stock\nN/A',
                'amount': p.total,
            })
            total_expense += p.total

        expenses.sort(key=lambda r: r['date'])

        opening_cash = Decimal('0')
        if date_from:
            prev_col = Decimal('0')
            prev_exp = Decimal('0')
            prev_inst = InstallmentCollection.objects.filter(shop=tenant, date__lt=date_from).aggregate(v=Sum('amount'))['v'] or Decimal('0')
            prev_due = DueCollection.objects.filter(shop=tenant, date__lt=date_from).aggregate(v=Sum('amount'))['v'] or Decimal('0')
            prev_down = InstallmentSchedule.objects.filter(
                contract__shop=tenant, contract__contract_date__lt=date_from,
            ).aggregate(v=Sum('down_payment'))['v'] or Decimal('0')
            prev_col = prev_inst + prev_due + prev_down
            prev_exp += Expense.objects.filter(shop=tenant, date__lt=date_from).aggregate(v=Sum('amount'))['v'] or Decimal('0')
            prev_exp += Purchase.objects.filter(shop=tenant, payment_type=PaymentType.CASH, date__lt=date_from).aggregate(v=Sum('total'))['v'] or Decimal('0')
            opening_cash = prev_col - prev_exp

        return Response({
            'collections': collections,
            'expenses': expenses,
            'total_collected': total_collected,
            'opening_cash': opening_cash,
            'grand_total_collected': total_collected + opening_cash,
            'total_expense': total_expense,
            'current_balance': total_collected + opening_cash - total_expense,
        })


class ProductPurchaseSalesReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        customer = request.query_params.get('customer')
        product = request.query_params.get('product')
        include_purchase = request.query_params.get('include_purchase', 'true') == 'true'
        include_sale = request.query_params.get('include_sale', 'true') == 'true'
        rows = []

        if include_purchase:
            plines = PurchaseLine.objects.filter(purchase__shop=tenant).select_related(
                'purchase', 'product', 'batch', 'purchase__supplier',
            )
            plines = _apply_dates(plines, 'purchase__date', date_from, date_to)
            if product and product != 'all':
                plines = plines.filter(product_id=product)
            for pl in plines.order_by('purchase__date'):
                rows.append({
                    'date': pl.purchase.date.isoformat(),
                    'type': 'ক্রয়',
                    'product_name': pl.product.name,
                    'qty': pl.qty,
                    'unit_price': pl.unit_price,
                    'total': pl.total,
                    'party': pl.purchase.supplier.name if pl.purchase.supplier_id else '—',
                })

        if include_sale:
            slines = SaleLine.objects.filter(sale__shop=tenant).select_related(
                'sale', 'product', 'sale__customer', 'sale__staff',
            )
            slines = _apply_dates(slines, 'sale__date', date_from, date_to)
            if product and product != 'all':
                slines = slines.filter(product_id=product)
            if customer and customer != 'all':
                slines = slines.filter(sale__customer_id=customer)
            for sl in slines.order_by('sale__date'):
                rows.append({
                    'date': sl.sale.date.isoformat(),
                    'type': 'বিক্রয়',
                    'product_name': sl.product.name,
                    'qty': sl.qty,
                    'unit_price': sl.unit_price,
                    'total': sl.total,
                    'party': sl.sale.customer.name if sl.sale.customer_id else '—',
                })

        rows.sort(key=lambda r: r['date'])
        return Response({'rows': rows, 'count': len(rows)})


class DailyAccountReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)

        def _sum(qs, field='total'):
            return qs.aggregate(v=Sum(field))['v'] or Decimal('0')

        pur = _apply_dates(Purchase.objects.filter(shop=tenant), 'date', date_from, date_to)
        sal = _apply_dates(Sale.objects.filter(shop=tenant), 'date', date_from, date_to)

        purchase_cash = _sum(pur.filter(payment_type=PaymentType.CASH))
        purchase_credit = _sum(pur.filter(payment_type=PaymentType.CREDIT))
        sales_cash = _sum(sal.filter(payment_type=PaymentType.CASH))
        sales_credit = _sum(sal.filter(payment_type=PaymentType.CREDIT))

        # কিস্তি বিক্রয় — ডাউন = নগদ, বাকি = ক্রেডিট বিক্রয় (দৈনিক হিসাবে)
        inst_sched = InstallmentSchedule.objects.filter(contract__shop=tenant).select_related('contract')
        if date_from:
            inst_sched = inst_sched.filter(contract__contract_date__gte=date_from)
        if date_to:
            inst_sched = inst_sched.filter(contract__contract_date__lte=date_to)
        inst_agg = inst_sched.aggregate(
            down=Sum('down_payment'),
            due=Sum('due_amount'),
        )
        sales_cash += inst_agg['down'] or Decimal('0')
        sales_credit += inst_agg['due'] or Decimal('0')

        due_collection = _sum(_apply_dates(DueCollection.objects.filter(shop=tenant), 'date', date_from, date_to), 'amount')
        due_collection += _sum(_apply_dates(InstallmentCollection.objects.filter(shop=tenant), 'date', date_from, date_to), 'amount')
        due_payment = _sum(_apply_dates(SupplierPayment.objects.filter(shop=tenant), 'date', date_from, date_to), 'amount')
        daily_expense = _sum(_apply_dates(Expense.objects.filter(shop=tenant), 'date', date_from, date_to), 'amount')
        cash_deposit = _sum(_apply_dates(CashDepositEntry.objects.filter(shop=tenant), 'date', date_from, date_to), 'amount')
        loan_received = _sum(_apply_dates(LoanReceived.objects.filter(shop=tenant), 'date', date_from, date_to), 'amount')
        loan_given = Decimal('0')
        credit_given = _sum(_apply_dates(CreditGiven.objects.filter(shop=tenant), 'date', date_from, date_to), 'amount')

        tx = _apply_dates(IncomeExpenseTransaction.objects.filter(shop=tenant), 'date', date_from, date_to)
        sector_income = _sum(tx.filter(transaction_type='deposit'), 'amount')
        sector_expense = _sum(tx.filter(transaction_type='expense'), 'amount')

        return Response({
            'purchase': {
                'cash': purchase_cash,
                'credit': purchase_credit,
                'total': purchase_cash + purchase_credit,
            },
            'sales': {
                'cash': sales_cash,
                'credit': sales_credit,
                'total': sales_cash + sales_credit,
            },
            'due_collection': due_collection,
            'due_payment': due_payment,
            'daily_expense': daily_expense,
            'delivery_charge': Decimal('0'),
            'cash_deposit': cash_deposit,
            'loan_received': loan_received,
            'loan_given': loan_given,
            'credit_given': credit_given,
            'credit_received': Decimal('0'),
            'sector_income': sector_income,
            'sector_expense': sector_expense,
        })


class ProductSalesReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        product_id = request.query_params.get('product')

        slines = SaleLine.objects.filter(sale__shop=tenant).select_related(
            'sale', 'product', 'sale__staff',
        )
        slines = _apply_dates(slines, 'sale__date', date_from, date_to)
        if product_id and product_id != 'all':
            slines = slines.filter(product_id=product_id)

        batch_map = {}
        for pl in PurchaseLine.objects.filter(product__shop=tenant, batch__isnull=False).select_related('batch'):
            batch_map.setdefault(pl.product_id, pl.batch.name)

        rows = []
        for sl in slines.order_by('-sale__date', '-id'):
            purchase_cost = (sl.product.purchase_price or Decimal('0')) * sl.qty
            profit = sl.total - purchase_cost
            rows.append({
                'date': sl.sale.date.isoformat(),
                'product_name': sl.product.name,
                'batch_name': batch_map.get(sl.product_id, 'পণ্যের ব্যাচ'),
                'qty': sl.qty,
                'unit_price': sl.unit_price,
                'purchase_total': purchase_cost,
                'sale_total': sl.total,
                'profit': profit,
                'seller': sl.sale.staff.name if sl.sale.staff_id else '—',
            })

        return Response({'rows': rows, 'count': len(rows)})


class DueCollectionReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        staff_id = request.query_params.get('staff')
        rows = []

        inst = _apply_dates(
            InstallmentCollection.objects.filter(shop=tenant).select_related(
                'contract__customer', 'staff',
            ),
            'date', date_from, date_to,
        )
        if staff_id and staff_id != 'all':
            inst = inst.filter(staff_id=staff_id)
        for ic in inst.order_by('date', 'id'):
            c = ic.contract.customer
            rows.append({
                'date': ic.date.isoformat(),
                'type': 'কিস্তির বাকি গ্রহণ',
                'description': f'{c.name} {ic.contract.member_no or ic.contract_id}',
                'amount': ic.amount,
                'collector': ic.staff.name if ic.staff_id else '—',
            })

        due = _apply_dates(
            DueCollection.objects.filter(shop=tenant).select_related('customer', 'staff'),
            'date', date_from, date_to,
        )
        if staff_id and staff_id != 'all':
            due = due.filter(staff_id=staff_id)
        for dc in due.order_by('date', 'id'):
            rows.append({
                'date': dc.date.isoformat(),
                'type': 'বাকি গ্রহণ',
                'description': f'{dc.customer.name} {dc.customer.phone or ""}'.strip(),
                'amount': dc.amount,
                'collector': dc.staff.name if dc.staff_id else '—',
            })

        rows.sort(key=lambda r: r['date'])
        total = sum(r['amount'] for r in rows) if rows else Decimal('0')
        return Response({'rows': rows, 'total': total, 'count': len(rows)})


class UserSalesReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        staff_id = request.query_params.get('staff')
        if not staff_id or staff_id == 'all':
            return Response({'rows': [], 'count': 0})

        sales = _apply_dates(
            Sale.objects.filter(shop=tenant, staff_id=staff_id).select_related('customer'),
            'date', date_from, date_to,
        )
        rows = [{
            'date': s.date.isoformat(),
            'invoice_no': s.invoice_no or f'#{s.id}',
            'customer': s.customer.name if s.customer_id else '—',
            'total': s.total,
            'paid': s.paid,
            'due': s.due,
        } for s in sales.order_by('-date')]
        return Response({
            'rows': rows,
            'total_sales': sum(r['total'] for r in rows) if rows else Decimal('0'),
            'count': len(rows),
        })


class UserSalesSummaryView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        from parties.models import Staff

        staff_list = Staff.objects.filter(shop=tenant, is_active=True)
        rows = []
        for st in staff_list:
            sales = Sale.objects.filter(shop=tenant, staff=st)
            total_sales = sales.aggregate(v=Sum('total'))['v'] or Decimal('0')
            total_paid = sales.aggregate(v=Sum('paid'))['v'] or Decimal('0')
            total_due = sales.aggregate(v=Sum('due'))['v'] or Decimal('0')
            if total_sales > 0:
                rows.append({
                    'staff_id': st.id,
                    'staff_name': st.name,
                    'total_sales': total_sales,
                    'total_received': total_paid,
                    'total_due': total_due,
                })
        return Response({'rows': rows, 'count': len(rows)})


class UserCollectionReportView(APIView):
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        staff_id = request.query_params.get('staff')

        collections = []
        total_col = Decimal('0')

        for qs, model_staff in [
            (_apply_dates(InstallmentCollection.objects.filter(shop=tenant).select_related('staff'), 'date', date_from, date_to), 'staff'),
            (_apply_dates(DueCollection.objects.filter(shop=tenant).select_related('staff'), 'date', date_from, date_to), 'staff'),
        ]:
            if staff_id and staff_id != 'all':
                qs = qs.filter(**{f'{model_staff}_id': staff_id})
            for obj in qs:
                collections.append({
                    'date': obj.date.isoformat(),
                    'type': 'কিস্তি/বাকি গ্রহণ',
                    'amount': obj.amount,
                })
                total_col += obj.amount

        expenses = []
        total_exp = Decimal('0')
        exp_qs = _apply_dates(Expense.objects.filter(shop=tenant).select_related('staff'), 'date', date_from, date_to)
        if staff_id and staff_id != 'all':
            exp_qs = exp_qs.filter(staff_id=staff_id)
        for e in exp_qs:
            expenses.append({
                'date': e.date.isoformat(),
                'type': e.category.name if e.category_id else 'খরচ',
                'amount': e.amount,
            })
            total_exp += e.amount

        return Response({
            'collections': collections,
            'expenses': expenses,
            'total_collection': total_col,
            'total_expense': total_exp,
            'balance': total_col - total_exp,
        })
