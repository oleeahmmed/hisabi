"""দোকান মালিক যে মডিউল চায় শুধু সেগুলো মেনুতে দেখানোর কনফিগ।"""

# sidebar data-nav-parent → module key
NAV_PARENT_TO_MODULE = {
    'home': 'settings',
    'task_mgmt': 'staff',
    'stock': 'stock',
    'purchase': 'purchase',
    'sales': 'sales',
    'installment': 'installment',
    'advance': 'advance',
    'banks': 'banks',
    'loan_manage': 'loan',
    'credit_manage': 'loan',
    'sms_billing': 'billing',
    'expense': 'expense',
    'reports': 'reports',
}

DEFAULT_ENABLED_MODULES = [
    'installment',
    'purchase',
    'sales',
    'stock',
    'reports',
    'expense',
    'billing',
    'settings',
]

MODULE_CATALOG = [
    {
        'key': 'installment',
        'label': 'কিস্তি',
        'description': 'কিস্তিতে বিক্রয়, আদায়, চুক্তি ও রিপোর্ট',
        'icon': 'clipboard-list',
    },
    {
        'key': 'purchase',
        'label': 'ক্রয়',
        'description': 'সরবরাহকারী থেকে ক্রয় ও বাকি পরিশোধ',
        'icon': 'truck',
    },
    {
        'key': 'sales',
        'label': 'বিক্রয়',
        'description': 'বিক্রয়, ক্রেতা, বাকি আদায়',
        'icon': 'shopping-cart',
    },
    {
        'key': 'stock',
        'label': 'পণ্য মজুদ',
        'description': 'পণ্য, ক্যাটাগরি, স্টক ও ব্যাচ',
        'icon': 'package',
    },
    {
        'key': 'reports',
        'label': 'রিপোর্ট',
        'description': 'লাভ-ক্ষতি, স্টক, লেজার ও হিসাব',
        'icon': 'bar-chart-3',
    },
    {
        'key': 'expense',
        'label': 'খরচ ও হিসাব',
        'description': 'দৈনিক খরচ, আয়-ব্যয়, মালিক লেনদেন',
        'icon': 'wallet',
    },
    {
        'key': 'staff',
        'label': 'স্টাফ',
        'description': 'পদবি, স্টাফ ও কাজের অনুমতি',
        'icon': 'users-round',
    },
    {
        'key': 'loan',
        'label': 'ঋণ ও কর্জ',
        'description': 'ঋণ গ্রহণ/প্রদান ও ব্যবস্থাপনা',
        'icon': 'hand-coins',
    },
    {
        'key': 'advance',
        'label': 'অগ্রিম মূল্য',
        'description': 'অগ্রিম কালেকশন ও ফি',
        'icon': 'banknote',
    },
    {
        'key': 'banks',
        'label': 'ব্যাংক',
        'description': 'ব্যাংক একাউন্ট ও লেনদেন',
        'icon': 'landmark',
    },
]

MODULE_PRESETS = [
    {
        'key': 'installment_shop',
        'label': 'কিস্তি ব্যবসা',
        'icon': 'store',
        'modules': ['installment', 'purchase', 'sales', 'stock', 'reports', 'expense', 'billing', 'settings'],
    },
    {
        'key': 'retail_shop',
        'label': 'সাধারণ দোকান',
        'icon': 'shopping-bag',
        'modules': ['sales', 'purchase', 'stock', 'reports', 'expense', 'billing', 'settings'],
    },
    {
        'key': 'full',
        'label': 'সব মডিউল',
        'icon': 'layout-grid',
        'modules': [m['key'] for m in MODULE_CATALOG] + ['billing', 'settings'],
    },
]


def normalize_modules(modules):
    allowed = {m['key'] for m in MODULE_CATALOG} | {'billing', 'settings'}
    seen = set()
    out = []
    for key in modules or []:
        if key not in allowed or key in seen:
            continue
        seen.add(key)
        out.append(key)
    if 'billing' not in seen:
        out.append('billing')
    if 'settings' not in seen:
        out.append('settings')
    return out


def module_for_nav_parent(parent_code):
    return NAV_PARENT_TO_MODULE.get(parent_code or '')


def is_nav_parent_enabled(parent_code, enabled_modules):
    mod = module_for_nav_parent(parent_code)
    if not mod:
        return True
    return mod in (enabled_modules or [])
