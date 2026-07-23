from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from api.mixins import CreatedAtDateFilterMixin
from api.permissions import HasTenantPermission, IsStaffUser, IsTenantMember
from api.serializers.setup import (
    AreaSerializer,
    BatchMasterSerializer,
    DesignationPermissionSerializer,
    ProductBarcodeSerializer,
    ServiceRequestSerializer,
    StaffDesignationSerializer,
    VATProfileSerializer,
)
from api.viewsets import TenantModelViewSet
from inventory.models import Area, BatchMaster, ProductBarcode, VATProfile
from parties.models import DesignationPermission, ServiceRequest, StaffDesignation


class StaffDesignationViewSet(TenantModelViewSet):
    queryset = StaffDesignation.objects.all()
    serializer_class = StaffDesignationSerializer
    search_fields = ['name']

    def perform_create(self, serializer):
        extra = {}
        tenant = getattr(self.request, 'tenant', None)
        if tenant and 'shop' in serializer.fields:
            extra['shop'] = tenant
        if self.request.user.is_authenticated:
            extra['created_by'] = self.request.user
            extra['created_by_phone'] = self.request.user.username or ''
        serializer.save(**extra)


class DesignationPermissionViewSet(TenantModelViewSet):
    queryset = DesignationPermission.objects.select_related('designation')
    serializer_class = DesignationPermissionSerializer

    def perform_create(self, serializer):
        tenant = getattr(self.request, 'tenant', None)
        designation = serializer.validated_data['designation']
        if tenant and designation.shop_id != tenant.pk:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'designation': 'এই পদবি বর্তমান দোকানের নয়।'})
        codes = serializer.validated_data.get('permission_codes', [])
        if tenant:
            obj, _ = DesignationPermission.objects.update_or_create(
                shop=tenant,
                designation=designation,
                defaults={'permission_codes': codes},
            )
            serializer.instance = obj
        else:
            serializer.save()


class ServiceRequestViewSet(viewsets.ModelViewSet):
    """
    দোকান মালিক: নিজের দোকানের অনুরোধ তৈরি/দেখা।
    সুপার অ্যাডমিন: সব দোকান + স্ট্যাটাস/মন্তব্য (solve/reject)।
    """
    serializer_class = ServiceRequestSerializer
    filterset_fields = ['status', 'service_type']
    search_fields = ['mobile', 'service_type', 'description', 'status', 'shop__name', 'shop__member_id']
    http_method_names = ['get', 'post', 'head', 'options']

    def get_permissions(self):
        if self.action in ('solve', 'reject', 'set_status'):
            return [IsStaffUser()]
        if self.action == 'create':
            return [IsTenantMember(), HasTenantPermission()]
        return [IsTenantMember()]

    def get_queryset(self):
        qs = ServiceRequest.objects.select_related('shop').order_by('-created_at')
        user = self.request.user
        if user.is_staff or user.is_superuser:
            st = self.request.query_params.get('status')
            if st:
                qs = qs.filter(status=st)
            q = self.request.query_params.get('q')
            if q:
                qs = qs.filter(
                    Q(shop__name__icontains=q)
                    | Q(shop__member_id__icontains=q)
                    | Q(mobile__icontains=q)
                    | Q(service_type__icontains=q)
                    | Q(description__icontains=q)
                )
        else:
            tenant = getattr(self.request, 'tenant', None)
            qs = qs.filter(shop=tenant) if tenant else qs.none()
            st = self.request.query_params.get('status')
            if st:
                qs = qs.filter(status=st)
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)
        return qs

    def create(self, request, *args, **kwargs):
        if request.user.is_staff or request.user.is_superuser:
            return Response(
                {'detail': 'সুপার অ্যাডমিন দোকানের পক্ষে অনুরোধ জমা দেবেন না। সার্ভিস কিউতে পর্যালোচনা করুন।'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        extra = {}
        tenant = getattr(self.request, 'tenant', None)
        if tenant:
            extra['shop'] = tenant
        if self.request.user.is_authenticated:
            extra['created_by'] = self.request.user
        # মালিক কখনো স্ট্যাটাস/মন্তব্য সেট করতে পারবে না
        serializer.save(
            status=ServiceRequest.Status.PENDING,
            admin_comment='',
            **extra,
        )

    @action(detail=True, methods=['post'], url_path='solve')
    def solve(self, request, pk=None):
        req = self.get_object()
        comment = (request.data.get('admin_comment') or '').strip()
        req.status = ServiceRequest.Status.SOLVED
        req.admin_comment = comment or req.admin_comment or 'সমাধান হয়েছে'
        req.save(update_fields=['status', 'admin_comment'])
        return Response({
            'detail': 'সমাধান হিসেবে চিহ্নিত।',
            'request': self.get_serializer(req).data,
        })

    @action(detail=True, methods=['post'], url_path='reject')
    def reject(self, request, pk=None):
        req = self.get_object()
        comment = (request.data.get('admin_comment') or '').strip()
        if not comment:
            return Response({'detail': 'প্রত্যাখ্যানের মন্তব্য লিখুন।'}, status=status.HTTP_400_BAD_REQUEST)
        req.status = ServiceRequest.Status.REJECTED
        req.admin_comment = comment
        req.save(update_fields=['status', 'admin_comment'])
        return Response({
            'detail': 'প্রত্যাখ্যান হয়েছে।',
            'request': self.get_serializer(req).data,
        })

    @action(detail=True, methods=['post'], url_path='set-status')
    def set_status(self, request, pk=None):
        """সুপার: স্ট্যাটাস + মন্তব্য একসাথে আপডেট।"""
        req = self.get_object()
        new_status = (request.data.get('status') or '').strip()
        valid = {c.value for c in ServiceRequest.Status}
        if new_status not in valid:
            return Response(
                {'detail': 'সঠিক স্ট্যাটাস বাছুন (pending/solved/rejected)।'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        comment = request.data.get('admin_comment')
        if comment is not None:
            req.admin_comment = str(comment).strip()
        if new_status == ServiceRequest.Status.REJECTED and not req.admin_comment:
            return Response({'detail': 'প্রত্যাখ্যানের মন্তব্য লিখুন।'}, status=status.HTTP_400_BAD_REQUEST)
        req.status = new_status
        req.save(update_fields=['status', 'admin_comment'])
        return Response({
            'detail': 'স্ট্যাটাস আপডেট হয়েছে।',
            'request': self.get_serializer(req).data,
        })


class AreaViewSet(TenantModelViewSet):
    queryset = Area.objects.all()
    serializer_class = AreaSerializer
    search_fields = ['name']
    filterset_fields = ['is_active']


class BatchMasterViewSet(TenantModelViewSet):
    queryset = BatchMaster.objects.all()
    serializer_class = BatchMasterSerializer
    search_fields = ['name']
    filterset_fields = ['is_active']


class VATProfileViewSet(TenantModelViewSet):
    queryset = VATProfile.objects.all()
    serializer_class = VATProfileSerializer
    search_fields = ['name']


class ProductBarcodeViewSet(TenantModelViewSet):
    queryset = ProductBarcode.objects.select_related('product')
    serializer_class = ProductBarcodeSerializer
    search_fields = ['barcode', 'product__name']
    filterset_fields = ['is_active', 'product']
