from django.db import models


class PaymentType(models.TextChoices):
    CASH = 'cash', 'নগদ'
    CREDIT = 'credit', 'বাকি'


class PaymentMethod(models.TextChoices):
    CASH = 'cash', 'নগদ'
    BANK = 'bank', 'ব্যাংক'
    MOBILE = 'mobile', 'মোবাইল ব্যাংকিং'


class StockMovementType(models.TextChoices):
    IN = 'in', 'প্রবেশ'
    OUT = 'out', 'প্রস্থান'
    ADJUST = 'adjust', 'সমন্বয়'


class PartyType(models.TextChoices):
    CUSTOMER = 'customer', 'ক্রেতা'
    SUPPLIER = 'supplier', 'সরবরাহকারী'


class LoanDirection(models.TextChoices):
    GIVEN = 'given', 'প্রদত্ত ঋণ'
    TAKEN = 'taken', 'গৃহীত ঋণ'


class ContractStatus(models.TextChoices):
    ACTIVE = 'active', 'সক্রিয়'
    CLOSED = 'closed', 'বন্ধ'
    DEFAULTED = 'defaulted', 'বকেয়া'
