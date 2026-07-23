"""ইউজার পারমিশন কোড — UI ও API একই লজিক।"""
from __future__ import annotations

# সাব-মেনু → parent (sidebar/staff_permissions এর সাথে মিল)
PERMISSION_PARENTS = {
    'service_request': 'home',
    'store_setup': 'home',
    'subscriptions': 'sms_billing',
    'project_setup': 'home',
    'staff_designation': 'task_mgmt',
    'staff_form': 'task_mgmt',
    'staff_permissions': 'task_mgmt',
    'area_form': 'stock',
    'unit_form': 'stock',
    'batch_form': 'stock',
    'category_form': 'stock',
    'vat_form': 'stock',
    'product_form': 'stock',
    'supplier_form': 'purchase',
    'purchase_form': 'purchase',
    'purchases': 'purchase',
    'purchase_due': 'purchase',
    'purchase_returns': 'purchase',
    'customer_form': 'sales',
    'sale_form': 'sales',
    'sales': 'sales',
    'sale_due': 'sales',
    'sale_returns': 'sales',
    'product_sample': 'sales',
    'sale_due_sms': 'sales',
    'installment_sale': 'installment',
    'installment_manage': 'installment',
    'installment_staff_customers': 'installment',
    'installment_today': 'installment',
    'installment_due_dates': 'installment',
    'installment_contract_report': 'installment',
    'installment_customer_report': 'installment',
    'installment_collect': 'installment',
    'installment_paid_report': 'installment',
    'installment_date_request': 'installment',
    'installment_profit_report': 'installment',
    'installments': 'installment',
    'installment_form': 'installment',
    'advance_collect': 'advance',
    'advances': 'advance',
    'advance_report': 'advance',
    'advance_fee_collect': 'advance',
    'advance_fees': 'advance',
    'bank_account': 'banks',
    'bank_accounts': 'banks',
    'bank_transaction': 'banks',
    'banks': 'banks',
    'lender_form': 'loan_manage',
    'loan_receive': 'loan_manage',
    'loan_manage': 'loan_manage',
    'debtor_form': 'credit_manage',
    'credit_give': 'credit_manage',
    'credit_manage': 'credit_manage',
    'sms_purchase': 'sms_billing',
    'sms_request': 'sms_billing',
    'billing': 'sms_billing',
    'expense_categories': 'expense',
    'expense_entry': 'expense',
    'income_expense_sectors': 'expense',
    'cash_deposit_categories': 'expense',
    'owner_transaction': 'expense',
    'owner_transaction_list': 'expense',
    'salary_report': 'expense',
    'opening_cash': 'expense',
    'expense_report': 'expense',
    'owner_transaction_report': 'expense',
    'report_income_expense': 'reports',
    'report_stock': 'reports',
    'report_stock_by_product': 'reports',
    'report_product_ledger': 'reports',
    'report_gross_profit': 'reports',
    'report_net_profit': 'reports',
    'report_ledger': 'reports',
    'report_product_purchase_sales': 'reports',
    'report_daily_account': 'reports',
    'report_stock_adjustment': 'reports',
    'report_product_sales': 'reports',
    'report_due_collection': 'reports',
    'report_user_sales': 'reports',
    'report_user_collection': 'reports',
}

# API router basename → permission code
VIEWSET_PERMISSION_CODES = {
    'staff-designation': 'staff_designation',
    'designation-permission': 'staff_permissions',
    'service-request': 'service_request',
    'area': 'area_form',
    'batch-master': 'batch_form',
    'vat-profile': 'vat_form',
    'product-barcode': 'product_form',
    'customer': 'customer_form',
    'supplier': 'supplier_form',
    'staff': 'staff_form',
    'guarantor': 'installment',
    'product-category': 'category_form',
    'unit': 'unit_form',
    'product': 'product_form',
    'stock-movement': 'stock',
    'purchase': 'purchase',
    'purchase-return': 'purchase',
    'supplier-payment': 'purchase',
    'sale': 'sales',
    'sale-return': 'sales',
    'due-collection': 'sales',
    'product-sample': 'product_sample',
    'expense-category': 'expense_categories',
    'expense': 'expense_entry',
    'income-expense-sector': 'income_expense_sectors',
    'income-expense-transaction': 'income_expense_sectors',
    'cash-deposit-category': 'cash_deposit_categories',
    'cash-deposit-entry': 'cash_deposit_categories',
    'owner-transaction': 'owner_transaction',
    'opening-cash-entry': 'opening_cash',
    'cash-account': 'expense_entry',
    'daily-sheet': 'expense_report',
    'profit-loss': 'reports',
    'installment-contract': 'installment',
    'installment-payment': 'installment',
    'installment-collection': 'installment',
    'installment-terms': 'installment',
    'staff-customer-assignment': 'installment_staff_customers',
    'installment-date-request': 'installment_date_request',
    'advance-transaction': 'advance_collect',
    'advance-fee-type': 'advance_fee_collect',
    'bank-account': 'banks',
    'bank-transaction': 'banks',
    'lender': 'lender_form',
    'loan-received': 'loan_receive',
    'debtor': 'debtor_form',
    'credit-given': 'credit_give',
    'sms-wallet': 'sms_purchase',
    'sms-request': 'sms_request',
    'subscription': 'subscriptions',
}

# Owner-only API (সাব-ইউজার লিখতে পারবে না)
OWNER_ONLY_VIEWSETS = {'subscription'}
OWNER_ONLY_API_PATHS = {
    'store-setup': {'PUT', 'PATCH'},
}
OWNER_ONLY_VIEWSET_ACTIONS = {
    ('sms-wallet', 'purchase'),
}


# লেগেসি পারমিশন কোড → বর্তমান কোড (মেনু সিমপ্লিফিকেশন)
PERMISSION_ALIASES = {
    'products': 'product_form',
    'barcode_form': 'product_form',
    'suppliers': 'supplier_form',
    'customers': 'customer_form',
    'sms_purchase': 'subscriptions',
    'sales': 'sale_form',
    'purchases': 'purchase_form',
}


def get_user_permission_context(user, tenant):
    """Returns dict: is_admin, is_owner, codes (set)."""
    if not user or not user.is_authenticated:
        return {'is_admin': False, 'is_owner': False, 'codes': set()}

    if user.is_superuser or user.is_staff:
        return {'is_admin': True, 'is_owner': True, 'codes': {'*'}}

    if tenant:
        from accounts.models import ShopUser
        if ShopUser.objects.filter(
            shop=tenant, user=user, is_owner=True, is_active=True,
        ).exists():
            return {'is_admin': True, 'is_owner': True, 'codes': {'*'}}

    codes = {'dashboard'}
    if tenant:
        from parties.models import DesignationPermission, Staff
        staff = Staff.objects.filter(
            shop=tenant, user=user, is_active=True,
        ).select_related('designation_ref').first()
        if staff and staff.designation_ref_id:
            perm_row = DesignationPermission.objects.filter(
                shop=tenant, designation=staff.designation_ref,
            ).first()
            if perm_row:
                codes.update(perm_row.permission_codes or [])

    # লেগেসি → নতুন কোড নরমালাইজ
    for old, new in PERMISSION_ALIASES.items():
        if old in codes:
            codes.add(new)

    return {'is_admin': False, 'is_owner': False, 'codes': codes}


def _has_code(codes: set, code: str) -> bool:
    if '*' in codes:
        return True
    # অ্যালিয়াস নরমালাইজ
    code = PERMISSION_ALIASES.get(code, code)
    if code in codes:
        return True
    parent = PERMISSION_PARENTS.get(code)
    return bool(parent and parent in codes)


def permission_allowed(ctx: dict, code: str, action: str = 'view') -> bool:
    """action: view | create | edit | delete"""
    if ctx.get('is_admin'):
        return True
    codes = ctx.get('codes') or set()
    if action == 'delete':
        if f'{code}.delete' in codes:
            return True
        if f'{code}_delete' in codes:
            return True
        return False
    if action in ('create', 'edit', 'update'):
        return _has_code(codes, code)
    return _has_code(codes, code)


def viewset_action_to_perm_action(http_method: str, view_action: str) -> str:
    if view_action == 'destroy' or http_method == 'DELETE':
        return 'delete'
    if view_action in ('create',) or http_method == 'POST':
        return 'create'
    if view_action in ('update', 'partial_update') or http_method in ('PUT', 'PATCH'):
        return 'edit'
    return 'view'


def resolve_viewset_permission(view) -> str | None:
    explicit = getattr(view, 'tenant_permission', None)
    if explicit:
        return explicit
    basename = getattr(view, 'basename', None)
    if basename:
        return VIEWSET_PERMISSION_CODES.get(basename)
    return None
