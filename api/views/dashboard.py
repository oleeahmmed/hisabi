from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from api.effective_totals import sale_effective_due, sale_effective_total
from api.permissions import HasAPIPermission
from installments.models import InstallmentContract
from inventory.models import Product
from parties.models import Customer, Supplier
from purchases.models import Purchase
from sales.models import Sale


class ShopDashboardView(APIView):
    """Shop-owner home — counts, money, trend chart, recent tables."""

    permission_classes = [HasAPIPermission]
    required_permission = 'dashboard'

    def get(self, request):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({'detail': 'দোকান পাওয়া যায়নি'}, status=400)

        today = timezone.localdate()
        month_start = today.replace(day=1)
        yesterday = today - timedelta(days=1)
        prev_month_end = month_start - timedelta(days=1)
        prev_month_start = prev_month_end.replace(day=1)

        try:
            days = int(request.query_params.get('days') or 7)
        except (TypeError, ValueError):
            days = 7
        if days not in (7, 30, 90):
            days = 7
        range_start = today - timedelta(days=days - 1)

        sales_qs = Sale.objects.filter(shop=tenant)
        purchase_qs = Purchase.objects.filter(shop=tenant)
        products_qs = Product.objects.filter(shop=tenant, is_active=True)
        customers_qs = Customer.objects.filter(shop=tenant, is_active=True)
        suppliers_qs = Supplier.objects.filter(shop=tenant, is_active=True)

        sales_today = sales_qs.filter(date=today).aggregate(
            total=Sum('total'), paid=Sum('paid'), due=Sum('due'), count=Count('id'),
        )
        sales_yesterday = sales_qs.filter(date=yesterday).aggregate(
            total=Sum('total'), count=Count('id'),
        )
        sales_month = sales_qs.filter(date__gte=month_start).aggregate(
            total=Sum('total'), paid=Sum('paid'), due=Sum('due'), count=Count('id'),
        )
        sales_prev_month = sales_qs.filter(
            date__gte=prev_month_start, date__lte=prev_month_end,
        ).aggregate(total=Sum('total'), paid=Sum('paid'), count=Count('id'))
        purchase_month = purchase_qs.filter(date__gte=month_start).aggregate(
            total=Sum('total'), count=Count('id'),
        )

        customer_due = customers_qs.aggregate(v=Sum('current_due'))['v'] or Decimal('0')
        supplier_due = suppliers_qs.aggregate(v=Sum('current_balance'))['v'] or Decimal('0')
        if supplier_due == 0:
            supplier_due = purchase_qs.filter(due__gt=0).aggregate(v=Sum('due'))['v'] or Decimal('0')

        low_stock = products_qs.filter(current_stock__lte=5).count()
        out_stock = products_qs.filter(current_stock__lte=0).count()
        installment_open = InstallmentContract.objects.filter(shop=tenant).count()
        customers_count = customers_qs.count()
        products_count = products_qs.count()

        # Customers created this month vs previous (if created_at exists)
        customers_month = 0
        customers_prev_month = 0
        if hasattr(Customer, 'created_at'):
            customers_month = customers_qs.filter(created_at__date__gte=month_start).count()
            customers_prev_month = customers_qs.filter(
                created_at__date__gte=prev_month_start,
                created_at__date__lte=prev_month_end,
            ).count()

        sales_by_day = {
            r['d']: r
            for r in sales_qs.filter(date__gte=range_start)
            .annotate(d=TruncDate('date'))
            .values('d')
            .annotate(total=Sum('total'), count=Count('id'))
        }
        purchase_by_day = {
            r['d']: r
            for r in purchase_qs.filter(date__gte=range_start)
            .annotate(d=TruncDate('date'))
            .values('d')
            .annotate(total=Sum('total'), count=Count('id'))
        }
        chart_labels = []
        chart_sales = []
        chart_purchases = []
        for i in range(days):
            day = range_start + timedelta(days=i)
            if days <= 7:
                chart_labels.append(day.strftime('%d/%m'))
            elif days <= 30:
                chart_labels.append(day.strftime('%d %b'))
            else:
                chart_labels.append(day.strftime('%d/%m'))
            chart_sales.append(float(sales_by_day.get(day, {}).get('total') or 0))
            chart_purchases.append(float(purchase_by_day.get(day, {}).get('total') or 0))

        recent_sales = list(
            sales_qs.select_related('customer')
            .prefetch_related('lines')
            .order_by('-date', '-id')[:8]
        )
        recent_sales_payload = []
        for sale in recent_sales:
            eff_total = sale_effective_total(sale)
            recent_sales_payload.append({
                'id': sale.id,
                'date': sale.date.isoformat() if sale.date else None,
                'invoice_no': sale.invoice_no,
                'total': float(eff_total),
                'paid': float(sale.paid or 0),
                'due': float(sale_effective_due(sale, eff_total)),
                'payment_type': sale.payment_type,
                'customer_name': (sale.customer.name if sale.customer_id else None) or 'Walk In',
            })

        low_stock_rows = list(
            products_qs.filter(current_stock__lte=10)
            .order_by('current_stock', 'name')[:8]
            .values('id', 'name', 'current_stock', 'sale_price', 'purchase_price')
        )
        for row in low_stock_rows:
            row['current_stock'] = float(row['current_stock'] or 0)
            row['sale_price'] = float(row['sale_price'] or 0)
            row['purchase_price'] = float(row['purchase_price'] or 0)
            row['status'] = 'ফুরিয়ে গেছে' if row['current_stock'] <= 0 else 'কম স্টক'

        due_customers = list(
            customers_qs.filter(current_due__gt=0)
            .order_by('-current_due')[:8]
            .values('id', 'name', 'phone', 'current_due', 'area__name')
        )
        for row in due_customers:
            row['area_name'] = row.pop('area__name') or '—'
            row['current_due'] = float(row['current_due'] or 0)

        def money(v):
            return float(v or 0)

        def pct_change(current, previous):
            cur = float(current or 0)
            prev = float(previous or 0)
            if prev == 0:
                if cur == 0:
                    return 0.0
                return 100.0
            return round(((cur - prev) / abs(prev)) * 100, 1)

        today_total = money(sales_today['total'])
        yesterday_total = money(sales_yesterday['total'])
        month_total = money(sales_month['total'])
        prev_month_total = money(sales_prev_month['total'])
        range_sales = sum(chart_sales)
        range_purchases = sum(chart_purchases)

        return Response({
            'shop': {
                'name': getattr(tenant, 'name', '') or '',
            },
            'counts': {
                'customers': customers_count,
                'products': products_count,
                'suppliers': suppliers_qs.count(),
                'sales_total': sales_qs.count(),
                'purchases_total': purchase_qs.count(),
                'installments': installment_open,
                'low_stock': low_stock,
                'out_of_stock': out_stock,
            },
            'today': {
                'sales_total': today_total,
                'sales_paid': money(sales_today['paid']),
                'sales_due': money(sales_today['due']),
                'sales_count': sales_today['count'] or 0,
            },
            'month': {
                'sales_total': month_total,
                'sales_paid': money(sales_month['paid']),
                'sales_due': money(sales_month['due']),
                'sales_count': sales_month['count'] or 0,
                'purchase_total': money(purchase_month['total']),
                'purchase_count': purchase_month['count'] or 0,
            },
            'dues': {
                'customer': money(customer_due),
                'supplier': money(supplier_due),
            },
            'trends': {
                'today_vs_yesterday': pct_change(today_total, yesterday_total),
                'month_vs_prev': pct_change(month_total, prev_month_total),
                'customers_month': customers_month,
                'customers_month_vs_prev': pct_change(customers_month, customers_prev_month),
                'collection_rate': round((money(sales_month['paid']) / month_total) * 100, 1) if month_total else 0.0,
                'collection_vs_prev': pct_change(
                    money(sales_month['paid']),
                    money(sales_prev_month['paid']),
                ),
            },
            'chart': {
                'days': days,
                'labels': chart_labels,
                'sales': chart_sales,
                'purchases': chart_purchases,
                'sales_total': range_sales,
                'purchases_total': range_purchases,
            },
            'recent_sales': recent_sales_payload,
            'low_stock_products': low_stock_rows,
            'due_customers': due_customers,
        })
