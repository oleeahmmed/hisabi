"""Effective totals when header total is 0 but line rows exist."""
from decimal import Decimal


def _dec(v):
    if v is None:
        return Decimal('0')
    if isinstance(v, Decimal):
        return v
    return Decimal(str(v))


def sale_effective_total(sale):
    total = _dec(getattr(sale, 'total', 0))
    if total > 0:
        return total
    lines = getattr(sale, 'lines', None)
    if lines is None:
        return total
    line_sum = sum((_dec(l.total) for l in lines.all()), Decimal('0'))
    if line_sum <= 0:
        return total
    discount = _dec(getattr(sale, 'discount', 0))
    return max(line_sum - discount, Decimal('0'))


def sale_effective_due(sale, total=None):
    total = _dec(total) if total is not None else sale_effective_total(sale)
    paid = _dec(getattr(sale, 'paid', 0))
    return max(total - paid, Decimal('0'))


def purchase_effective_total(purchase):
    total = _dec(getattr(purchase, 'total', 0))
    if total > 0:
        return total
    lines = getattr(purchase, 'lines', None)
    if lines is None:
        return total
    line_sum = sum((_dec(l.total) for l in lines.all()), Decimal('0'))
    return line_sum if line_sum > 0 else total


def purchase_effective_due(purchase, total=None):
    total = _dec(total) if total is not None else purchase_effective_total(purchase)
    paid = _dec(getattr(purchase, 'paid', 0))
    return max(total - paid, Decimal('0'))


def installment_effective_total_price(contract):
    try:
        sched = contract.schedule
        total = _dec(sched.total_price)
        if total > 0:
            return total
    except Exception:
        pass
    lines = getattr(contract, 'product_lines', None)
    if lines is None:
        return Decimal('0')
    line_sum = sum((_dec(pl.total) for pl in lines.all()), Decimal('0'))
    return line_sum if line_sum > 0 else Decimal('0')
