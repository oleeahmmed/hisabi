from decimal import Decimal

from django.db.models import F, Sum
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import HasAPIPermission
from installments.models import InstallmentCollection, InstallmentContract, InstallmentSchedule
from parties.models import Customer, Supplier
from purchases.models import Purchase
from sales.models import Sale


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


class InstallmentProfitReportView(APIView):
    """কিস্তি লাভ রিপোর্ট - Date range সহ"""
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        staff_id = request.query_params.get('staff')
        customer_id = request.query_params.get('customer')
        
        # Installment Collection based profit
        collections = InstallmentCollection.objects.filter(shop=tenant).select_related(
            'contract', 'contract__customer', 'staff', 'payment'
        )
        collections = _apply_dates(collections, 'date', date_from, date_to)
        
        if staff_id and staff_id != 'all':
            collections = collections.filter(staff_id=staff_id)
        if customer_id and customer_id != 'all':
            collections = collections.filter(contract__customer_id=customer_id)
        
        total_collected = Decimal('0')
        total_profit = Decimal('0')
        total_late_charge = Decimal('0')
        
        rows = []
        for col in collections.order_by('date', 'id'):
            total_collected += col.amount
            total_profit += col.profit_amount or Decimal('0')
            late_charge = col.payment.late_charge if col.payment_id else Decimal('0')
            total_late_charge += late_charge
            
            rows.append({
                'date': col.date.isoformat(),
                'contract_id': col.contract_id,
                'customer_name': col.contract.customer.name,
                'member_no': col.contract.member_no or f'#{col.contract_id}',
                'amount': col.amount,
                'profit': col.profit_amount or Decimal('0'),
                'late_charge': late_charge,
                'staff': col.staff.name if col.staff_id else '—',
                'installment_no': col.payment.installment_no if col.payment_id else 0,
            })
        
        # Down payment based profit (as per BUSINESS_ANALYSIS.md)
        contracts = InstallmentContract.objects.filter(shop=tenant, status='active').select_related(
            'customer', 'schedule'
        )
        contracts = _apply_dates(contracts, 'contract_date', date_from, date_to)
        
        if customer_id and customer_id != 'all':
            contracts = contracts.filter(customer_id=customer_id)
        
        down_profit = Decimal('0')
        for contract in contracts:
            schedule = contract.schedule
            if not schedule:
                continue
            
            down_payment = schedule.down_payment or Decimal('0')
            if down_payment > 0:
                # Approximate profit from down payment (assume 10% of total price as profit)
                total_price = schedule.total_price or Decimal('0')
                if total_price > 0:
                    profit_rate = Decimal('0.10')  # 10% profit assumption
                    down_profit += down_payment * profit_rate
        
        return Response({
            'rows': rows,
            'count': len(rows),
            'total_collected': total_collected,
            'total_profit': total_profit,
            'total_late_charge': total_late_charge,
            'down_payment_profit': down_profit,
            'grand_profit': total_profit + down_profit + total_late_charge,
        })


class PurchaseDueReportView(APIView):
    """ক্রয় বাকি রিপোর্ট"""
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        date_from, date_to = _dates(request)
        supplier_id = request.query_params.get('supplier')
        
        purchases = Purchase.objects.filter(shop=tenant, due__gt=0).select_related('supplier')
        purchases = _apply_dates(purchases, 'date', date_from, date_to)
        
        if supplier_id and supplier_id != 'all':
            purchases = purchases.filter(supplier_id=supplier_id)
        
        rows = []
        total_due = Decimal('0')
        total_amount = Decimal('0')
        total_paid = Decimal('0')
        
        for p in purchases.order_by('-date', '-id'):
            total_due += p.due or Decimal('0')
            total_amount += p.total or Decimal('0')
            total_paid += p.paid or Decimal('0')
            
            rows.append({
                'date': p.date.isoformat(),
                'invoice_no': p.invoice_no or f'#{p.id}',
                'supplier': p.supplier.name if p.supplier_id else '—',
                'total': p.total,
                'paid': p.paid,
                'due': p.due,
                'payment_type': p.get_payment_type_display(),
            })
        
        return Response({
            'rows': rows,
            'count': len(rows),
            'total_amount': total_amount,
            'total_paid': total_paid,
            'total_due': total_due,
        })


class CustomerLedgerReportView(APIView):
    """ক্রেতা লেজার রিপোর্ট"""
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        customer_id = request.query_params.get('customer')
        date_from, date_to = _dates(request)
        
        if not customer_id or customer_id == 'all':
            return Response({'error': 'ক্রেতা নির্বাচন করুন'}, status=400)
        
        customer = Customer.objects.filter(shop=tenant, id=customer_id).first()
        if not customer:
            return Response({'error': 'ক্রেতা পাওয়া যায়নি'}, status=404)
        
        # Sales by customer
        sales = Sale.objects.filter(shop=tenant, customer=customer).select_related('staff')
        sales = _apply_dates(sales, 'date', date_from, date_to)
        
        # Installment contracts
        contracts = InstallmentContract.objects.filter(shop=tenant, customer=customer).select_related('schedule')
        contracts = _apply_dates(contracts, 'contract_date', date_from, date_to)
        
        # Due collections
        from sales.models import DueCollection
        collections = DueCollection.objects.filter(shop=tenant, customer=customer)
        collections = _apply_dates(collections, 'date', date_from, date_to)
        
        # Installment collections
        inst_collections = InstallmentCollection.objects.filter(
            shop=tenant, contract__customer=customer
        ).select_related('payment')
        inst_collections = _apply_dates(inst_collections, 'date', date_from, date_to)
        
        transactions = []
        
        # Add sales
        for s in sales:
            transactions.append({
                'date': s.date.isoformat(),
                'type': 'বিক্রয়',
                'description': f'Invoice: {s.invoice_no or f"#{s.id}"}',
                'debit': s.due or Decimal('0'),
                'credit': Decimal('0'),
                'balance': Decimal('0'),  # Will calculate below
            })
        
        # Add installment contracts
        for c in contracts:
            schedule = c.schedule
            total = schedule.total_price if schedule else Decimal('0')
            down = schedule.down_payment if schedule else Decimal('0')
            transactions.append({
                'date': c.contract_date.isoformat(),
                'type': 'কিস্তি চুক্তি',
                'description': f'চুক্তি: {c.member_no or f"#{c.id}"}',
                'debit': total - down,
                'credit': down,
                'balance': Decimal('0'),
            })
        
        # Add collections
        for col in collections:
            transactions.append({
                'date': col.date.isoformat(),
                'type': 'বাকি আদায়',
                'description': f'কালেকশন #{col.id}',
                'debit': Decimal('0'),
                'credit': col.amount,
                'balance': Decimal('0'),
            })
        
        # Add installment collections
        for ic in inst_collections:
            transactions.append({
                'date': ic.date.isoformat(),
                'type': 'কিস্তি আদায়',
                'description': f'কিস্তি নং: {ic.payment.installment_no if ic.payment_id else "—"}',
                'debit': Decimal('0'),
                'credit': ic.amount,
                'balance': Decimal('0'),
            })
        
        # Sort by date
        transactions.sort(key=lambda x: x['date'])
        
        # Calculate running balance
        balance = customer.opening_due or Decimal('0')
        for t in transactions:
            balance += t['debit'] - t['credit']
            t['balance'] = balance
        
        return Response({
            'customer': {
                'id': customer.id,
                'name': customer.name,
                'phone': customer.phone,
                'area': customer.area.name if customer.area_id else '—',
                'opening_due': customer.opening_due or Decimal('0'),
            },
            'transactions': transactions,
            'current_due': balance,
            'count': len(transactions),
        })


class SupplierLedgerReportView(APIView):
    """সরবরাহকারী লেজার রিপোর্ট"""
    permission_classes = [HasAPIPermission]
    required_permission = 'reports'

    def get(self, request):
        tenant = _tenant(request)
        supplier_id = request.query_params.get('supplier')
        date_from, date_to = _dates(request)
        
        if not supplier_id or supplier_id == 'all':
            return Response({'error': 'সরবরাহকারী নির্বাচন করুন'}, status=400)
        
        supplier = Supplier.objects.filter(shop=tenant, id=supplier_id).first()
        if not supplier:
            return Response({'error': 'সরবরাহকারী পাওয়া যায়নি'}, status=404)
        
        # Purchases from supplier
        purchases = Purchase.objects.filter(shop=tenant, supplier=supplier)
        purchases = _apply_dates(purchases, 'date', date_from, date_to)
        
        # Payments to supplier
        from purchases.models import SupplierPayment
        payments = SupplierPayment.objects.filter(shop=tenant, supplier=supplier)
        payments = _apply_dates(payments, 'date', date_from, date_to)
        
        transactions = []
        
        # Add purchases (increases our liability)
        for p in purchases:
            transactions.append({
                'date': p.date.isoformat(),
                'type': 'ক্রয়',
                'description': f'Invoice: {p.invoice_no or f"#{p.id}"}',
                'debit': p.due or Decimal('0'),
                'credit': Decimal('0'),
                'balance': Decimal('0'),
            })
        
        # Add payments (decreases liability)
        for pay in payments:
            transactions.append({
                'date': pay.date.isoformat(),
                'type': 'পরিশোধ',
                'description': f'পেমেন্ট #{pay.id}',
                'debit': Decimal('0'),
                'credit': pay.amount,
                'balance': Decimal('0'),
            })
        
        # Sort by date
        transactions.sort(key=lambda x: x['date'])
        
        # Calculate running balance
        balance = supplier.opening_balance or Decimal('0')
        for t in transactions:
            balance += t['debit'] - t['credit']
            t['balance'] = balance
        
        return Response({
            'supplier': {
                'id': supplier.id,
                'name': supplier.name,
                'phone': supplier.phone or '—',
                'opening_balance': supplier.opening_balance or Decimal('0'),
            },
            'transactions': transactions,
            'current_balance': balance,
            'count': len(transactions),
        })
