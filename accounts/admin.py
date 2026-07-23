from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.credit_services import (
    approve_credit_request,
    credit_request_already_credited,
    reject_credit_request,
)
from .models import (
    BusinessType,
    CreditAddRequest,
    LoginSession,
    Permission,
    Role,
    ShopSubscription,
    ShopUser,
    ShopWallet,
    SubscriptionPlan,
    SubscriptionRenewalRequest,
    User,
    WalletLedger,
)


@admin.register(BusinessType)
class BusinessTypeAdmin(admin.ModelAdmin):
    list_display = ('code', 'name_bn', 'name_en', 'is_active')
    search_fields = ('code', 'name_bn', 'name_en')
    list_filter = ('is_active',)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'phone', 'member_id', 'default_shop', 'is_staff', 'is_active')
    search_fields = ('username', 'phone', 'member_id', 'first_name', 'last_name')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('হিসাব খাতা', {'fields': ('phone', 'member_id', 'default_shop')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('হিসাব খাতা', {'fields': ('phone', 'member_id', 'default_shop')}),
    )


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('codename', 'name_bn', 'module')
    list_filter = ('module',)
    search_fields = ('codename', 'name_bn')


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'shop')
    list_filter = ('shop',)
    filter_horizontal = ('permissions',)


@admin.register(ShopUser)
class ShopUserAdmin(admin.ModelAdmin):
    list_display = ('user', 'shop', 'role', 'is_owner', 'can_collect', 'can_sell', 'is_active')
    list_filter = ('shop', 'is_owner', 'is_active')


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_monthly', 'max_users', 'sms_quota', 'is_active')


@admin.register(ShopSubscription)
class ShopSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('shop', 'plan', 'start_date', 'end_date', 'payment_status')
    list_filter = ('payment_status', 'plan')


@admin.register(SubscriptionRenewalRequest)
class SubscriptionRenewalRequestAdmin(admin.ModelAdmin):
    list_display = (
        'shop', 'plan', 'payment_method', 'amount', 'transaction_reference',
        'status', 'created_at',
    )
    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('transaction_reference', 'shop__name', 'shop__member_id')
    readonly_fields = ('reviewed_at', 'created_at', 'updated_at')


@admin.register(ShopWallet)
class ShopWalletAdmin(admin.ModelAdmin):
    list_display = ('shop', 'balance', 'updated_at')
    search_fields = ('shop__name', 'shop__member_id')


@admin.action(description='অনুমোদন + ওয়ালেটে ক্রেডিট যোগ')
def admin_approve_credit_requests(modeladmin, request, queryset):
    ok = 0
    for req in queryset:
        try:
            wallet, _ = approve_credit_request(
                req,
                user=request.user,
                admin_comment=req.admin_comment or 'অ্যাডমিন প্যানেল থেকে অনুমোদিত',
            )
            ok += 1
        except ValueError as e:
            modeladmin.message_user(request, f'#{req.pk}: {e}', level=messages.ERROR)
    if ok:
        modeladmin.message_user(request, f'{ok}টি অনুরোধে ক্রেডিট যোগ হয়েছে।', level=messages.SUCCESS)


@admin.action(description='ওয়ালেটে ক্রেডিট প্রয়োগ (approved কিন্তু wallet-এ নেই)')
def admin_apply_wallet_credit(modeladmin, request, queryset):
    ok = 0
    for req in queryset.filter(status=CreditAddRequest.Status.APPROVED):
        if credit_request_already_credited(req):
            continue
        try:
            approve_credit_request(
                req,
                user=request.user,
                admin_comment=req.admin_comment or 'ওয়ালেট সিঙ্ক',
            )
            ok += 1
        except ValueError as e:
            modeladmin.message_user(request, f'#{req.pk}: {e}', level=messages.ERROR)
    if ok:
        modeladmin.message_user(request, f'{ok}টি অনুরোধে ক্রেডিট যোগ হয়েছে।', level=messages.SUCCESS)


@admin.register(CreditAddRequest)
class CreditAddRequestAdmin(admin.ModelAdmin):
    list_display = (
        'shop', 'payment_method', 'amount', 'transaction_reference',
        'status', 'reviewed_at', 'created_at',
    )
    list_filter = ('status', 'payment_method')
    search_fields = ('transaction_reference', 'shop__name', 'shop__member_id')
    readonly_fields = ('reviewed_by', 'reviewed_at', 'created_at', 'updated_at')
    actions = [admin_approve_credit_requests, admin_apply_wallet_credit]

    def save_model(self, request, obj, form, change):
        old_status = None
        if change and obj.pk:
            old_status = CreditAddRequest.objects.filter(pk=obj.pk).values_list('status', flat=True).first()

        if obj.status == CreditAddRequest.Status.APPROVED:
            needs_credit = (
                old_status == CreditAddRequest.Status.PENDING
                or not credit_request_already_credited(obj)
            )
            if needs_credit:
                try:
                    wallet, _ = approve_credit_request(
                        obj,
                        user=request.user,
                        admin_comment=obj.admin_comment or 'অ্যাডমিন প্যানেল থেকে অনুমোদিত',
                    )
                    self.message_user(
                        request,
                        f'ক্রেডিট যোগ হয়েছে। ওয়ালেট ব্যালেন্স: ৳{wallet.balance}',
                        level=messages.SUCCESS,
                    )
                    return
                except ValueError as e:
                    self.message_user(request, str(e), level=messages.ERROR)
                    return

        if (
            obj.status == CreditAddRequest.Status.REJECTED
            and old_status == CreditAddRequest.Status.PENDING
        ):
            try:
                reject_credit_request(
                    obj,
                    user=request.user,
                    admin_comment=obj.admin_comment or 'অ্যাডমিন প্যানেল থেকে প্রত্যাখ্যাত',
                )
                self.message_user(request, 'অনুরোধ প্রত্যাখ্যান করা হয়েছে।', level=messages.SUCCESS)
                return
            except ValueError as e:
                self.message_user(request, str(e), level=messages.ERROR)
                return

        super().save_model(request, obj, form, change)


@admin.register(WalletLedger)
class WalletLedgerAdmin(admin.ModelAdmin):
    list_display = ('shop', 'entry_type', 'amount', 'balance_after', 'created_at')
    list_filter = ('entry_type',)


@admin.register(LoginSession)
class LoginSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'ip_address', 'device', 'logged_in_at')
    list_filter = ('logged_in_at',)
