"""দোকান ক্রেডিট ওয়ালেট — টপআপ / ডেবিট।"""
from decimal import Decimal

from django.db import transaction
from django.db.models import F

from accounts.models import ShopWallet, WalletLedger


def get_or_create_wallet(shop):
    wallet, _ = ShopWallet.objects.get_or_create(shop=shop, defaults={'balance': Decimal('0')})
    return wallet


def _locked_wallet(shop):
    get_or_create_wallet(shop)
    return ShopWallet.objects.select_for_update().get(shop=shop)


@transaction.atomic
def credit_wallet(shop, amount, entry_type=WalletLedger.EntryType.CREDIT_TOPUP,
                  reference='', note='', user=None):
    amount = Decimal(str(amount))
    if amount <= 0:
        raise ValueError('পরিমাণ ভুল')
    wallet = _locked_wallet(shop)
    wallet.balance = F('balance') + amount
    wallet.save(update_fields=['balance', 'updated_at'])
    wallet.refresh_from_db()
    WalletLedger.objects.create(
        shop=shop,
        entry_type=entry_type,
        amount=amount,
        balance_after=wallet.balance,
        reference=reference or '',
        note=note or '',
        created_by=user,
    )
    return wallet


@transaction.atomic
def debit_wallet(shop, amount, entry_type, reference='', note='', user=None):
    amount = Decimal(str(amount))
    if amount <= 0:
        raise ValueError('পরিমাণ ভুল')
    wallet = _locked_wallet(shop)
    if wallet.balance < amount:
        raise ValueError(
            f'ক্রেডিট অপর্যাপ্ত। প্রয়োজন ৳{amount}, আছে ৳{wallet.balance}। '
            'আগে Add Credit করুন।'
        )
    wallet.balance = F('balance') - amount
    wallet.save(update_fields=['balance', 'updated_at'])
    wallet.refresh_from_db()
    WalletLedger.objects.create(
        shop=shop,
        entry_type=entry_type,
        amount=-amount,
        balance_after=wallet.balance,
        reference=reference or '',
        note=note or '',
        created_by=user,
    )
    return wallet
