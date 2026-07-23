"""ক্রেডিট অনুরোধ অনুমোদন — API ও Django admin উভয় জায়গায় একই লজিক।"""
from django.db import transaction
from django.utils import timezone

from accounts.models import CreditAddRequest, WalletLedger
from core.subscription_utils import apply_subscription_renewal
from core.wallet_utils import credit_wallet, debit_wallet, get_or_create_wallet


def credit_request_already_credited(req):
    return WalletLedger.objects.filter(
        shop=req.shop,
        entry_type=WalletLedger.EntryType.CREDIT_TOPUP,
        reference=req.transaction_reference,
        amount=req.amount,
    ).exists()


def try_auto_renew_after_credit(shop, user=None):
    """ক্রেডিট আসার পর মেয়াদ শেষ/শেষের কাছাকাছি হলে অটো রিনিউ (পরের ১ মাস)।"""
    if not shop.auto_renew or not shop.auto_renew_plan_id:
        return
    today = timezone.localdate()
    paid_until = shop.paid_until
    if paid_until and paid_until > today and (paid_until - today).days > 3:
        return
    plan = shop.auto_renew_plan
    if not plan or not plan.is_active:
        return
    price = plan.price_monthly
    wallet = get_or_create_wallet(shop)
    if wallet.balance < price:
        return
    try:
        with transaction.atomic():
            debit_wallet(
                shop, price,
                entry_type=WalletLedger.EntryType.AUTO_RENEW,
                reference=f'plan:{plan.id}',
                note=f'অটো রিনিউ — পরের ১ মাস ({plan.name})',
                user=user,
            )
            apply_subscription_renewal(shop, plan, months=1)
    except ValueError:
        pass


@transaction.atomic
def approve_credit_request(req, user=None, admin_comment=''):
    """
    Pending (বা admin-এ approved কিন্তু wallet-এ যোগ হয়নি) অনুরোধে ক্রেডিট যোগ।
    Idempotent — একই অনুরোধে দ্বিতীয়বার wallet debit/credit হবে না।
    """
    comment = (admin_comment or 'পেমেন্ট যাচাইকৃত').strip()

    if req.status == CreditAddRequest.Status.REJECTED:
        raise ValueError('প্রত্যাখ্যাত অনুরোধ অনুমোদন করা যাবে না।')

    if credit_request_already_credited(req):
        req.status = CreditAddRequest.Status.APPROVED
        if user:
            req.reviewed_by = user
        if not req.reviewed_at:
            req.reviewed_at = timezone.now()
        if comment:
            req.admin_comment = comment
        req.save(update_fields=[
            'status', 'reviewed_by', 'reviewed_at', 'admin_comment', 'updated_at',
        ])
        return get_or_create_wallet(req.shop), req

    if req.status not in (
        CreditAddRequest.Status.PENDING,
        CreditAddRequest.Status.APPROVED,
    ):
        raise ValueError('এই অনুরোধ অনুমোদন করা যাবে না।')

    credit_wallet(
        req.shop,
        req.amount,
        entry_type=WalletLedger.EntryType.CREDIT_TOPUP,
        reference=req.transaction_reference,
        note=f'{req.get_payment_method_display()} টপআপ',
        user=user,
    )
    try_auto_renew_after_credit(req.shop, user)

    req.status = CreditAddRequest.Status.APPROVED
    req.admin_comment = comment
    req.reviewed_by = user
    req.reviewed_at = timezone.now()
    req.save(update_fields=[
        'status', 'admin_comment', 'reviewed_by', 'reviewed_at', 'updated_at',
    ])
    return get_or_create_wallet(req.shop), req


@transaction.atomic
def reject_credit_request(req, user=None, admin_comment=''):
    if req.status != CreditAddRequest.Status.PENDING:
        raise ValueError('ইতিমধ্যে প্রক্রিয়াকৃত।')
    comment = (admin_comment or '').strip()
    if not comment:
        raise ValueError('প্রত্যাখ্যানের কারণ লিখুন।')
    req.status = CreditAddRequest.Status.REJECTED
    req.admin_comment = comment
    req.reviewed_by = user
    req.reviewed_at = timezone.now()
    req.save(update_fields=[
        'status', 'admin_comment', 'reviewed_by', 'reviewed_at', 'updated_at',
    ])
    return req
