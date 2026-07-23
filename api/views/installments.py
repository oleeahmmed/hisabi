from decimal import Decimal

from django.db.models import F, Q, Sum
from rest_framework.decorators import action
from rest_framework.response import Response

from api.serializers.installments import (
    InstallmentCollectionSerializer,
    InstallmentContractSerializer,
    InstallmentContractWriteSerializer,
    InstallmentDateRequestSerializer,
    InstallmentPaymentSerializer,
    InstallmentTermsSerializer,
    StaffCustomerAssignmentSerializer,
)
from api.viewsets import TenantModelViewSet
from installments.models import (
    InstallmentCollection,
    InstallmentContract,
    InstallmentDateRequest,
    InstallmentPayment,
    InstallmentTerms,
    StaffCustomerAssignment,
)


class InstallmentContractViewSet(TenantModelViewSet):
    queryset = InstallmentContract.objects.select_related(
        'customer', 'customer__area', 'guarantor', 'assigned_staff', 'product_info', 'schedule',
    ).prefetch_related('payments', 'product_lines')
    filterset_fields = ['status', 'form_type', 'contract_date', 'assigned_staff']
    search_fields = ['member_no', 'receipt_no', 'customer__name', 'customer__phone']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get('has_due') == 'true':
            qs = qs.filter(
                payments__paid_amount__lt=F('payments__due_amount'),
            ).distinct()
        area = self.request.query_params.get('area')
        if area:
            qs = qs.filter(customer__area_id=area)
        customer = self.request.query_params.get('customer')
        if customer:
            qs = qs.filter(customer_id=customer)
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(contract_date__gte=date_from)
        if date_to:
            qs = qs.filter(contract_date__lte=date_to)
        return qs

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return InstallmentContractWriteSerializer
        return InstallmentContractSerializer

    @action(detail=False, methods=['get'])
    def due_summary(self, request):
        qs = self.filter_queryset(self.get_queryset()).filter(status='active')
        total = Decimal('0')
        for c in qs:
            for p in c.payments.all():
                total += max(p.due_amount - p.paid_amount, Decimal('0'))
        return Response({'total_due': total, 'contract_count': qs.count()})


class InstallmentPaymentViewSet(TenantModelViewSet):
    queryset = InstallmentPayment.objects.select_related(
        'contract', 'contract__customer', 'contract__customer__area',
        'contract__schedule', 'collected_by',
    )
    serializer_class = InstallmentPaymentSerializer
    filterset_fields = ['status', 'due_date', 'contract']
    search_fields = ['contract__customer__name', 'contract__customer__phone', 'contract__receipt_no']
    http_method_names = ['get', 'head', 'options', 'patch']

    def get_queryset(self):
        qs = super().get_queryset()
        unpaid = self.request.query_params.get('unpaid')
        if unpaid == 'true':
            qs = qs.filter(paid_amount__lt=F('due_amount'))
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(due_date__gte=date_from)
        if date_to:
            qs = qs.filter(due_date__lte=date_to)
        due_date = self.request.query_params.get('due_date')
        if due_date:
            qs = qs.filter(due_date=due_date)
        area = self.request.query_params.get('area')
        if area:
            qs = qs.filter(contract__customer__area_id=area)
        staff = self.request.query_params.get('staff')
        if staff:
            qs = qs.filter(
                Q(collected_by_id=staff) | Q(contract__assigned_staff_id=staff)
            )
        inst_type = self.request.query_params.get('installment_type')
        if inst_type:
            qs = qs.filter(contract__schedule__installment_type=inst_type)
        paid_only = self.request.query_params.get('paid_only')
        if paid_only == 'true':
            qs = qs.filter(status=InstallmentPayment.PaymentStatus.PAID)
        paid_from = self.request.query_params.get('paid_from')
        paid_to = self.request.query_params.get('paid_to')
        if paid_from:
            qs = qs.filter(paid_date__gte=paid_from)
        if paid_to:
            qs = qs.filter(paid_date__lte=paid_to)
        return qs.order_by('due_date', 'installment_no')

    @action(detail=False, methods=['get'])
    def due_total(self, request):
        qs = self.filter_queryset(self.get_queryset().filter(paid_amount__lt=F('due_amount')))
        total = sum(max(p.due_amount - p.paid_amount, Decimal('0')) for p in qs)
        return Response({'total': total, 'count': qs.count()})


class InstallmentCollectionViewSet(TenantModelViewSet):
    queryset = InstallmentCollection.objects.select_related(
        'contract', 'contract__customer', 'payment', 'staff',
    )
    serializer_class = InstallmentCollectionSerializer
    filterset_fields = ['date', 'contract', 'staff']
    search_fields = ['receipt_no', 'contract__customer__name']

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        customer = self.request.query_params.get('customer')
        if customer:
            qs = qs.filter(contract__customer_id=customer)
        contract = self.request.query_params.get('contract')
        if contract:
            qs = qs.filter(contract_id=contract)
        return qs

    @action(detail=False, methods=['get'])
    def profit_summary(self, request):
        qs = self.filter_queryset(self.get_queryset())
        total_profit = qs.aggregate(s=Sum('profit_amount'))['s'] or Decimal('0')
        total_collected = qs.aggregate(s=Sum('amount'))['s'] or Decimal('0')
        return Response({'total_profit': total_profit, 'total_collected': total_collected})


class InstallmentTermsViewSet(TenantModelViewSet):
    queryset = InstallmentTerms.objects.all()
    serializer_class = InstallmentTermsSerializer


class StaffCustomerAssignmentViewSet(TenantModelViewSet):
    queryset = StaffCustomerAssignment.objects.select_related('staff', 'customer')
    serializer_class = StaffCustomerAssignmentSerializer
    filterset_fields = ['staff', 'customer']

    @action(detail=False, methods=['post'])
    def bulk_assign(self, request):
        from parties.models import Customer, Staff

        staff_id = request.data.get('staff')
        customer_ids = request.data.get('customer_ids') or []
        if isinstance(customer_ids, str):
            customer_ids = [customer_ids]
        try:
            customer_ids = [int(x) for x in customer_ids if x not in (None, '')]
        except (TypeError, ValueError):
            return Response({'detail': 'ক্রেতা তালিকা সঠিক নয়'}, status=400)

        if not staff_id:
            return Response({'detail': 'স্টাফ নির্বাচন করুন'}, status=400)
        if not customer_ids:
            return Response({'detail': 'অন্তত একজন ক্রেতা নির্বাচন করুন'}, status=400)

        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({'detail': 'দোকান পাওয়া যায়নি'}, status=400)

        if not Staff.objects.filter(pk=staff_id, shop=tenant).exists():
            return Response({'detail': 'নির্বাচিত স্টাফ এই দোকানে নেই'}, status=400)

        valid_customers = set(
            Customer.objects.filter(shop=tenant, pk__in=customer_ids).values_list('pk', flat=True)
        )
        if not valid_customers:
            return Response({'detail': 'নির্বাচিত ক্রেতা এই দোকানে নেই'}, status=400)

        created = 0
        for cid in customer_ids:
            if cid not in valid_customers:
                continue
            _, was_created = StaffCustomerAssignment.objects.get_or_create(
                shop=tenant,
                staff_id=staff_id,
                customer_id=cid,
                defaults={'created_by': request.user},
            )
            if was_created:
                created += 1
        return Response({'assigned': created, 'total_selected': len(valid_customers)})


class InstallmentDateRequestViewSet(TenantModelViewSet):
    queryset = InstallmentDateRequest.objects.select_related('customer')
    serializer_class = InstallmentDateRequestSerializer
    filterset_fields = ['date', 'customer']
    search_fields = ['customer__name', 'description']
