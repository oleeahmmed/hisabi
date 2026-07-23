/**
 * Hisab Khata — API client + UI helpers (ui/ clone compatible)
 */
const HK = (() => {
    const base = document.body?.dataset?.apiBase || '/api/v1/';
    const TOKEN_KEY = 'hk_access';
    const REFRESH_KEY = 'hk_refresh';

    const FIELD_LABELS = {
        shop: 'দোকান',
        mobile: 'মোবাইল নম্বর',
        phone: 'মোবাইল নম্বর',
        service_type: 'সার্ভিসের ধরন',
        description: 'বর্ণনা',
        name: 'নাম',
        email: 'ইমেইল',
        address: 'ঠিকানা',
        designation_ref: 'পদবি',
        category: 'ক্যাটাগরি',
        unit: 'ইউনিট',
        product: 'পণ্য',
        purchase_price: 'ক্রয় মূল্য',
        sale_price: 'বিক্রয় মূল্য',
        opening_stock: 'শুরুর মজুদ',
        non_field_errors: 'সমস্যা',
        detail: 'সমস্যা',
    };

    function formatApiError(err) {
        if (!err) return 'কোনো সমস্যা হয়েছে, আবার চেষ্টা করুন।';
        if (typeof err === 'string') return err;
        if (err.detail) return String(err.detail);
        const lines = [];
        Object.entries(err).forEach(([key, val]) => {
            const label = FIELD_LABELS[key] || key;
            const msgs = Array.isArray(val) ? val : [val];
            msgs.forEach((m) => {
                const text = typeof m === 'object' ? JSON.stringify(m) : String(m);
                lines.push(`${label}: ${text}`);
            });
        });
        return lines.length ? lines.join(' • ') : 'কোনো সমস্যা হয়েছে, আবার চেষ্টা করুন।';
    }

    async function request(method, path, body) {
        const headers = { 'Content-Type': 'application/json' };
        const token = localStorage.getItem(TOKEN_KEY);
        if (token) headers['Authorization'] = `Bearer ${token}`;
        const opts = { method, headers, credentials: 'same-origin' };
        if (body) opts.body = JSON.stringify(body);
        const res = await fetch(base + path, opts);
        if (res.status === 401 && localStorage.getItem(REFRESH_KEY)) {
            const ok = await refreshToken();
            if (ok) return request(method, path, body);
        }
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            if (err.code === 'subscription_expired' && !path.includes('subscription-status')) {
                try {
                    if (window.HKPage?.toast) {
                        HKPage.toast(err.detail || 'সাবস্ক্রিপশন মেয়াদ শেষ।', false);
                    }
                } catch (_) {}
            }
            throw new Error(formatApiError(err));
        }
        if (res.status === 204) return null;
        return res.json();
    }

    async function requestForm(method, path, formData) {
        if (formData && typeof formData.keys === 'function') {
            [...formData.keys()].forEach((key) => {
                const value = formData.get(key);
                if (value instanceof File && (!value.size || !(value.name || '').trim())) {
                    formData.delete(key);
                }
            });
        }
        const headers = {};
        const token = localStorage.getItem(TOKEN_KEY);
        if (token) headers['Authorization'] = `Bearer ${token}`;
        const opts = { method, headers, credentials: 'same-origin', body: formData };
        const res = await fetch(base + path, opts);
        if (res.status === 401 && localStorage.getItem(REFRESH_KEY)) {
            const ok = await refreshToken();
            if (ok) return requestForm(method, path, formData);
        }
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            if (err.code === 'subscription_expired' && !path.includes('subscription-status')) {
                try {
                    if (window.HKPage?.toast) {
                        HKPage.toast(err.detail || 'সাবস্ক্রিপশন মেয়াদ শেষ।', false);
                    }
                } catch (_) {}
            }
            throw new Error(formatApiError(err));
        }
        if (res.status === 204) return null;
        return res.json();
    }

    async function refreshToken() {
        try {
            const res = await fetch(base + 'auth/token/refresh/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh: localStorage.getItem(REFRESH_KEY) }),
            });
            if (!res.ok) return false;
            const data = await res.json();
            localStorage.setItem(TOKEN_KEY, data.access);
            return true;
        } catch { return false; }
    }

    /* ui/index.html Static Tables — Basic Table with Actions */
    async function renderList(path, elId, fields, headers, opts = {}) {
        const el = document.getElementById(elId);
        if (!el) return;
        if (!HK.auth.isLoggedIn()) { window.location.href = '/login/'; return; }
        const showActions = opts.actions !== false;
        try {
            const data = await HK.get(path);
            const rows = data.results || data;
            if (!rows.length) {
                el.innerHTML = '<p class="px-4 py-8 text-center text-sm text-muted-foreground sm:px-6">কোনো ডেটা নেই</p>';
                return;
            }
            let html = '<table class="w-full min-w-[720px] text-left text-sm"><thead><tr class="border-b border-border text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">';
            headers.forEach(h => html += `<th class="px-4 py-3 sm:px-5">${h}</th>`);
            if (showActions) html += '<th class="px-4 py-3 text-right sm:px-5">Actions</th>';
            html += '</tr></thead><tbody class="divide-y divide-border">';
            rows.forEach(row => {
                html += '<tr class="text-foreground transition-colors hover:bg-muted/35">';
                fields.forEach(f => {
                    let val = row[f] ?? '';
                    if (f === 'status' && val) {
                        const active = String(val).toLowerCase() === 'active' || val === 'সক্রিয়';
                        val = `<span class="inline-flex items-center rounded-md ${active ? 'bg-primary/15 text-primary' : 'bg-destructive/15 text-destructive'} px-2 py-0.5 text-xs font-medium">${row[f]}</span>`;
                    }
                    html += `<td class="px-4 py-3 sm:px-5">${val}</td>`;
                });
                if (showActions) {
                    html += `<td class="px-4 py-3 text-right sm:px-5">
                      <div class="inline-flex flex-wrap items-center justify-end gap-2">
                        <button type="button" class="inline-flex items-center justify-center rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground shadow-sm transition-opacity hover:opacity-90">Edit</button>
                        <button type="button" class="inline-flex items-center justify-center rounded-md bg-destructive px-3 py-1.5 text-xs font-medium text-destructive-foreground shadow-sm transition-opacity hover:opacity-90">Delete</button>
                      </div></td>`;
                }
                html += '</tr>';
            });
            html += '</tbody></table>';
            el.innerHTML = html;
        } catch (e) {
            el.innerHTML = `<div class="m-4 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">${e.message}</div>`;
        }
        if (window.lucide) lucide.createIcons();
    }

    async function loadUserProfile() {
        if (!HK.auth.isLoggedIn()) return;
        try {
            const me = await HK.get('auth/me/');
            const displayName = (me.first_name || me.username || 'ব্যবহারকারী').trim();
            const initials = (displayName.slice(0, 2) || 'HK').toUpperCase();
            const phone = (me.phone || '').trim();
            const sun = document.getElementById('sidebar-user-name');
            const sav = document.getElementById('sidebar-user-avatar');
            const tun = document.getElementById('topbar-user-name');
            const tua = document.getElementById('topbar-user-avatar');
            const tuw = document.getElementById('topbar-user-welcome');
            const tup = document.getElementById('topbar-user-phone');
            const psn = document.getElementById('hk-profile-sheet-name');
            const psp = document.getElementById('hk-profile-sheet-phone');
            const psa = document.getElementById('hk-profile-sheet-avatar');
            const mName = document.getElementById('mUserName');
            const mPhone = document.getElementById('mPhone');
            if (sun) sun.textContent = displayName;
            if (sav) sav.textContent = initials;
            if (tun) tun.textContent = displayName;
            if (tua) tua.textContent = initials;
            if (tuw) tuw.textContent = displayName;
            if (tup) tup.textContent = phone || 'মোবাইল যোগ করুন';
            if (psa) psa.textContent = initials;
            if (psn) psn.textContent = displayName;
            if (psp) psp.textContent = phone || 'মোবাইল যোগ করুন';
            if (mName && !mName.dataset.hkDashSet) mName.textContent = displayName;
            if (mPhone && !mPhone.dataset.hkDashSet) mPhone.textContent = phone || mPhone.textContent;
            window.HK_USER = me;
        } catch (_) {}
    }

    async function applyBrand(name, copyright, memberId) {
        const storeName = (name || '').trim() || 'দোকান';
        document.querySelectorAll('[data-brand-name]').forEach(el => { el.textContent = storeName; });
        document.querySelectorAll('[data-store-brand]').forEach(el => { el.textContent = storeName; });
        const sn = document.getElementById('sidebar-shop-name');
        const sm = document.getElementById('sidebar-member-id');
        const ts = document.getElementById('topbar-shop-info');
        const cp = document.getElementById('site-copyright');
        if (sn) sn.textContent = storeName;
        if (sm) sm.textContent = memberId || '';
        const shopLine = memberId ? `${storeName} · ${memberId}` : storeName;
        if (ts) ts.textContent = shopLine;
        const pss = document.getElementById('hk-profile-sheet-shop');
        if (pss) pss.textContent = shopLine;
        if (cp) cp.textContent = (copyright || '').trim() || `© ${storeName}`;
        try {
            document.title = document.title.replace(/^(দোকান ব্যবস্থাপনা|হিসাব খাতা(?:\s*Plus)?)/, storeName);
        } catch (_) {}
    }

    async function loadStoreProfile() {
        if (!HK.auth.isLoggedIn()) return;
        await loadUserProfile();
        try {
            const s = await HK.get('store-setup/');
            await applyBrand(s.store_name, s.copyright_text, s.member_id);
            window.HK_STORE = s;
        } catch (err) {
            await loadTenantProfile();
        }
    }

    async function loadTenantProfile() {
        if (!HK.auth.isLoggedIn()) return;
        try {
            const t = await HK.get('tenant/');
            await applyBrand(t.name, '', t.member_id);
        } catch (_) {}
    }

    async function loadPublicBrand() {
        try {
            const b = await HK.get('public-brand/');
            const name = b.platform_name || 'দোকান ব্যবস্থাপনা';
            document.querySelectorAll('[data-brand-name]').forEach(el => { el.textContent = name; });
            document.querySelectorAll('[data-platform-brand]').forEach(el => { el.textContent = name; });
            window.HK_BRAND = b;
            return b;
        } catch (_) {
            return null;
        }
    }

    const perms = {
        _data: null,
        async ensure() {
            if (this._data) return this._data;
            if (!localStorage.getItem(TOKEN_KEY)) return { is_admin: false, codes: [] };
            try {
                this._data = await request('GET', 'auth/permissions/');
            } catch {
                // Fail-open for shop owners — never lock UI behind a bad permissions fetch
                this._data = { is_admin: true, is_owner: true, codes: ['*'] };
            }
            return this._data;
        },
        can(code, action = 'view') {
            const d = this._data;
            if (!d) return false;
            if (d.is_admin || d.codes.includes('*')) return true;
            const codes = d.codes || [];
            if (action === 'delete') return codes.includes(`${code}.delete`) || codes.includes(`${code}_delete`);
            if (action === 'edit') return codes.includes(code) || codes.includes(`${code}.edit`);
            return codes.includes(code);
        },
        reset() { this._data = null; },
    };

    function formatMoney(v) {
        const n = Number(v || 0);
        try {
            return '৳' + n.toLocaleString('bn-BD', { maximumFractionDigits: 0 });
        } catch {
            return '৳' + Math.round(n);
        }
    }

    let walletOverview = null;

    async function refreshTopbarCredit() {
        const chip = document.getElementById('topbar-credit-chip');
        const balEl = document.getElementById('topbar-credit-balance');
        if (!chip || !balEl) return walletOverview;
        if (!HK.auth.isLoggedIn()) {
            chip.style.display = 'none';
            return null;
        }
        chip.style.display = '';
        try {
            walletOverview = await request('GET', 'wallet/');
            balEl.textContent = formatMoney(walletOverview.balance);
            document.dispatchEvent(new CustomEvent('hk-wallet-updated', { detail: walletOverview }));
        } catch (_) {
            balEl.textContent = '৳—';
        }
        if (window.lucide) lucide.createIcons();
        return walletOverview;
    }

    function closeCreditModal() {
        const modal = document.getElementById('creditModal');
        if (modal) modal.hidden = true;
    }

    async function loadCreditTutorial() {
        const form = document.getElementById('creditForm');
        const tutorialBox = document.getElementById('payTutorial');
        if (!form || !tutorialBox) return;
        const method = form.elements.payment_method?.value || 'bkash';
        const amount = form.elements.amount?.value || walletOverview?.plans?.[0]?.price_monthly || '';
        try {
            const t = await request('GET', 'payment-tutorial/?method=' + encodeURIComponent(method));
            if (amount) t.intro = (t.intro || '').replace(/\d+(\.\d+)?\s*টাকা/g, amount + ' টাকা');
            tutorialBox.hidden = false;
            tutorialBox.innerHTML = `
              <strong>${t.title || ''}</strong>
              <p style="margin:6px 0">${t.intro || ''}</p>
              <div>পেমেন্ট নম্বর: <span class="hk-pay-to">${t.pay_to || '—'}</span></div>
              <ol style="margin:8px 0 0 1.1rem">${(t.steps || []).map(s => `<li>${s}</li>`).join('')}</ol>
              ${t.cid_warning ? `<p style="margin-top:8px;color:hsl(var(--destructive))">${t.cid_warning}</p>` : ''}
            `;
        } catch (_) {
            tutorialBox.hidden = true;
            tutorialBox.innerHTML = '';
        }
    }

    function showCreditMsg(text, ok) {
        const msg = document.getElementById('creditMsg');
        if (msg) {
            msg.hidden = !text;
            msg.style.display = text ? '' : 'none';
            msg.textContent = text || '';
            msg.className = 'hk-msg' + (ok ? ' ok' : ' err');
        }
        if (text && window.HKPage?.toast) HKPage.toast(text, ok);
    }

    function readCreditForm(form) {
        const amountRaw = (form.elements.amount?.value || '').trim();
        const amount = Number(amountRaw);
        const paymentMethod = form.querySelector('input[name="payment_method"]:checked')?.value || 'bkash';
        const transactionReference = (form.elements.transaction_reference?.value || '').trim();
        const senderMobile = (form.elements.sender_mobile?.value || '').trim();
        return { amount, amountRaw, paymentMethod, transactionReference, senderMobile };
    }

    function validateCreditForm(data) {
        if (!data.amountRaw || Number.isNaN(data.amount) || data.amount <= 0) {
            return 'সঠিক পরিমাণ লিখুন।';
        }
        if (data.amount < 50) {
            return 'সর্বনিম্ন ৳৫০ ক্রেডিট যোগ করতে হবে।';
        }
        if (data.transactionReference.length < 4) {
            return 'ট্রানজেকশন আইডি কমপক্ষে ৪ অক্ষরের হতে হবে।';
        }
        if (data.senderMobile && !/^01[0-9]{9}$/.test(data.senderMobile)) {
            return 'সঠিক মোবাইল নম্বর লিখুন (যেমন: 017XXXXXXXX)।';
        }
        return '';
    }

    function initCreditModal() {
        const modal = document.getElementById('creditModal');
        const form = document.getElementById('creditForm');
        if (!modal || !form || form.dataset.hkBound) return;
        form.dataset.hkBound = '1';

        modal.querySelectorAll('[data-close]').forEach(el => {
            el.addEventListener('click', closeCreditModal);
        });

        form.querySelectorAll('input[name="payment_method"]').forEach(r => {
            r.addEventListener('change', loadCreditTutorial);
        });
        if (form.elements.amount) form.elements.amount.addEventListener('change', loadCreditTutorial);

        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = form.querySelector('button[type="submit"]');
            const data = readCreditForm(form);
            const validationError = validateCreditForm(data);
            if (validationError) {
                showCreditMsg(validationError, false);
                return;
            }

            const body = {
                amount: data.amount,
                payment_method: data.paymentMethod,
                transaction_reference: data.transactionReference,
                sender_mobile: data.senderMobile,
            };

            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.dataset.prevText = submitBtn.textContent;
                submitBtn.textContent = 'পাঠানো হচ্ছে…';
            }
            showCreditMsg('', true);

            try {
                await request('POST', 'credit-requests/', body);
                showCreditMsg('অনুরোধ পাঠানো হয়েছে! অ্যাডমিন Accept করলে ক্রেডিট যোগ হবে।', true);
                form.reset();
                const bkash = form.querySelector('input[name="payment_method"][value="bkash"]');
                if (bkash) bkash.checked = true;
                await loadCreditTutorial();
                refreshTopbarCredit();
                document.dispatchEvent(new CustomEvent('hk-credit-requested'));
                setTimeout(closeCreditModal, 1200);
            } catch (ex) {
                showCreditMsg(ex.message || 'অনুরোধ পাঠানো যায়নি।', false);
            } finally {
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.textContent = submitBtn.dataset.prevText || 'অনুরোধ পাঠান';
                }
            }
        });

        request('GET', 'billing-config/').then(cfg => {
            if (!cfg) return;
            const nagad = document.getElementById('optNagad');
            const rocket = document.getElementById('optRocket');
            if (nagad && !cfg.show_nagad) nagad.style.display = 'none';
            if (rocket && !cfg.show_rocket) rocket.style.display = 'none';
        }).catch(() => {});
    }

    async function openCreditModal() {
        const modal = document.getElementById('creditModal');
        if (!modal) {
            window.location.href = '/subscriptions/?tab=credit';
            return;
        }
        initCreditModal();
        showCreditMsg('', true);
        modal.hidden = false;
        await loadCreditTutorial();
        if (window.lucide) lucide.createIcons();
    }

    const wallet = {
        formatMoney,
        refresh: refreshTopbarCredit,
        openCreditModal,
        closeCreditModal,
        initCreditModal,
        getOverview: () => walletOverview,
    };

    return {
        get: (p) => request('GET', p),
        post: (p, b) => request('POST', p, b),
        put: (p, b) => request('PUT', p, b),
        patch: (p, b) => request('PATCH', p, b),
        postForm: (p, fd) => requestForm('POST', p, fd),
        putForm: (p, fd) => requestForm('PUT', p, fd),
        patchForm: (p, fd) => requestForm('PATCH', p, fd),
        delete: (p) => request('DELETE', p),
        formatApiError,
        perms,
        loadStoreProfile,
        loadPublicBrand,
        applyBrand,
        wallet,
        auth: {
            isLoggedIn: () => !!localStorage.getItem(TOKEN_KEY),
            login: async (username, password) => {
                const res = await fetch(base + 'auth/token/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password }),
                });
                if (!res.ok) throw new Error('লগইন ব্যর্থ');
                const data = await res.json();
                localStorage.setItem(TOKEN_KEY, data.access);
                localStorage.setItem(REFRESH_KEY, data.refresh);
                perms.reset();
                return data;
            },
            logout: () => {
                localStorage.removeItem(TOKEN_KEY);
                localStorage.removeItem(REFRESH_KEY);
                perms.reset();
                window.location.href = '/login/';
            },
        },
    };
})();

/** লগইন ছাড়া অ্যাপ পেজে ঢুকতে দেবে না; লগইন পেজে লগইন থাকবে না। */
function hkRequireAuth() {
    const path = (window.location.pathname || '/').replace(/\/+$/, '') || '/';
    const isPublic = path === '/' || path === '/login' || path === '/register' || document.body?.dataset?.guest === 'true';
    if (HK.auth.isLoggedIn()) {
        if (path === '/login' || path === '/register') window.location.replace('/dashboard/');
        return;
    }
    if (!isPublic) {
        const next = encodeURIComponent(window.location.pathname + window.location.search);
        window.location.replace(`/login/?next=${next}`);
    }
}

hkRequireAuth();

/** URL path — trailing slash ছাড়া (redirect তুলনার জন্য) */
function hkCurrentPath() {
    return (window.location.pathname || '/').replace(/\/+$/, '') || '/';
}

const HK_PATH = {
    dashboard: '/dashboard',
    subscriptions: '/subscriptions',
    profile: '/settings/profile',
    modules: '/settings/modules',
};

/** সাইডবার মেনু — পদবি অনুমতি কোড অনুযায়ী দেখানো/লুকানো */
const HK_NAV_OWNER_ONLY = new Set(['store_setup']);
const HK_NAV_SUPER_ONLY = new Set([
    'project_setup', 'admin_subscriptions', 'admin_credits',
    'admin_service_requests', 'admin_system_users', 'admin_shops', 'super_admin',
]);

const HK_NAV_PARENT_MODULE = {
    home: 'settings',
    task_mgmt: 'staff',
    stock: 'stock',
    purchase: 'purchase',
    sales: 'sales',
    installment: 'installment',
    advance: 'advance',
    banks: 'banks',
    loan_manage: 'loan',
    credit_manage: 'loan',
    sms_billing: 'billing',
    expense: 'expense',
    reports: 'reports',
};

/** সবসময় দেখাবে — core/billing/settings */
function hkIsAlwaysModule(mod) {
    return !mod || mod === 'core' || mod === 'billing' || mod === 'settings';
}

const HK_BOTTOM_NAV_MODULE = {
    dashboard: 'core',
    sale: 'sales',
    installment: 'installment',
    product: 'stock',
    purchase: 'purchase',
    inst_manage: 'installment',
    reports: 'reports',
    customer: 'sales',
    sale_due: 'sales',
    supplier: 'purchase',
    inst_today: 'installment',
    expense: 'expense',
    subscriptions: 'billing',
};

const HK_ALWAYS_VISIBLE_PAGES = new Set(['dashboard', 'user_profile', 'subscriptions', 'modules_setup']);
const HK_SUBSCRIPTION_ONLY_PAGES = new Set(['dashboard', 'user_profile', 'subscriptions', 'modules_setup']);

window.HK_SHOP_ACCESS = null;

function hkBuildNavParentMap() {
    const map = {};
    document.querySelectorAll('#sidebar [data-nav]').forEach(el => {
        const code = el.dataset.nav;
        const parent = el.dataset.navParent;
        if (code && parent) map[code] = parent;
    });
    return map;
}

function hkNavCanSee(code, codes, opts = {}) {
    if (!code) return false;
    if (HK_NAV_SUPER_ONLY.has(code)) return !!opts.isStaff;
    if (opts.isAdmin) return true;
    if (code === 'dashboard' || code === 'user_profile' || code === 'subscriptions' || code === 'modules_setup') return true;
    if (opts.isSubUser && HK_NAV_OWNER_ONLY.has(code)) return codes.has(code);
    if (codes.has(code)) return true;
    const parent = opts.parentMap?.[code];
    return parent ? codes.has(parent) : false;
}

function hkNavFinish() {
    document.documentElement.classList.remove('hk-nav-pending');
    document.documentElement.classList.add('hk-nav-ready');
    // Ensure sidebar nav is never left invisible
    const nav = document.getElementById('sidebar-nav');
    if (nav) {
        nav.style.opacity = '1';
        nav.style.pointerEvents = 'auto';
    }
}

async function hkLoadShopAccess() {
    if (!HK.auth.isLoggedIn()) return null;
    const isStaff = !!(window.HK_USER && (window.HK_USER.is_staff || window.HK_USER.is_superuser));
    if (isStaff) {
        window.HK_SHOP_ACCESS = {
            subscription_active: true,
            modules_configured: true,
            enabled_modules: ['*'],
            is_owner: true,
            is_staff: true,
        };
        return window.HK_SHOP_ACCESS;
    }
    try {
        const [sub, mods] = await Promise.all([
            HK.get('subscription-status/').catch(() => null),
            HK.get('shop-modules/').catch(() => null),
        ]);
        const modules = Array.isArray(mods?.enabled_modules) ? mods.enabled_modules : [];
        // API fail হলে fail-open — মেনু লুকাবো না
        const subKnown = !!(sub || mods);
        const subscriptionActive = subKnown
            ? !!(sub?.is_active || mods?.subscription_active)
            : true;
        window.HK_SHOP_ACCESS = {
            subscription_active: subscriptionActive,
            modules_configured: !!(mods && mods.modules_configured),
            enabled_modules: modules,
            is_owner: !!(mods && mods.is_owner),
            is_staff: false,
            subscription_message: (sub && sub.message) || '',
            _loaded: true,
        };
    } catch (_) {
        window.HK_SHOP_ACCESS = {
            subscription_active: true,
            modules_configured: false,
            enabled_modules: [],
            is_owner: true,
            is_staff: false,
            _loaded: false,
        };
    }
    return window.HK_SHOP_ACCESS;
}

function hkModuleEnabled(moduleKey, access) {
    if (hkIsAlwaysModule(moduleKey)) return true;
    if (!access) return false;
    const mods = access.enabled_modules || [];
    if (access.is_staff || mods.includes('*')) return true;
    return mods.includes(moduleKey);
}

function hkSetMenuVisible(el, show) {
    if (!el) return;
    if (show) {
        el.removeAttribute('hidden');
        el.classList.remove('hk-mod-off');
        el.classList.add('hk-mod-on');
        el.style.removeProperty('display');
    } else {
        el.classList.add('hk-mod-off');
        el.classList.remove('hk-mod-on');
        el.style.removeProperty('display');
    }
}

function hkFinishModuleNav() {
    document.documentElement.classList.remove('hk-nav-booting');
    document.documentElement.classList.add('hk-mods-ready');
    hkNavFinish();
}

/** Selected modules অনুযায়ী sidebar + dashboard + bottom-nav + profile links */
function hkApplyEnabledModules(enabledList) {
    const enabled = new Set(Array.isArray(enabledList) ? enabledList : []);
    const allowAll = enabled.has('*');

    const can = (mod) => {
        if (hkIsAlwaysModule(mod)) return true;
        if (allowAll) return true;
        return enabled.has(mod);
    };

    document.querySelectorAll('#sidebar-nav > ul > li').forEach((li) => {
        if (li.id === 'nav-super-admin') return;
        if (li.classList.contains('hk-nav-always')) {
            if (!li.classList.contains('hk-nav-modules-setup')) {
                li.classList.add('hk-mod-on');
                li.classList.remove('hk-mod-off');
                li.style.removeProperty('display');
            }
            return;
        }
        const btn = li.querySelector('.submenu-toggle[data-nav-parent]');
        if (!btn) {
            hkSetMenuVisible(li, true);
            return;
        }
        const parent = btn.dataset.navParent;
        if (parent === 'super_admin') return;
        const mod = HK_NAV_PARENT_MODULE[parent];
        hkSetMenuVisible(li, can(mod));
    });

    document.querySelectorAll('[data-dash-module]').forEach((el) => {
        hkSetMenuVisible(el, can(el.dataset.dashModule));
    });
    document.querySelectorAll('[data-bn-module]').forEach((el) => {
        hkSetMenuVisible(el, can(el.dataset.bnModule));
    });
    document.querySelectorAll('[data-module]').forEach((el) => {
        hkSetMenuVisible(el, can(el.dataset.module));
    });

    hkFinishModuleNav();
}

function hkShowCoreMenusOnly() {
    document.querySelectorAll('#sidebar-nav > ul > li').forEach((li) => {
        if (li.classList.contains('hk-nav-always') && !li.classList.contains('hk-nav-modules-setup')) {
            li.classList.add('hk-mod-on');
            li.classList.remove('hk-mod-off');
            li.style.removeProperty('display');
        } else if (li.id === 'nav-super-admin') {
            const staff = !!(window.HK_USER && (window.HK_USER.is_staff || window.HK_USER.is_superuser));
            hkSetMenuVisible(li, staff);
        } else {
            const btn = li.querySelector('.submenu-toggle[data-nav-parent]');
            const mod = btn ? HK_NAV_PARENT_MODULE[btn.dataset.navParent] : null;
            hkSetMenuVisible(li, hkIsAlwaysModule(mod));
        }
    });
    document.querySelectorAll('[data-dash-module]').forEach((el) => {
        hkSetMenuVisible(el, hkIsAlwaysModule(el.dataset.dashModule));
    });
    document.querySelectorAll('[data-bn-module]').forEach((el) => {
        hkSetMenuVisible(el, hkIsAlwaysModule(el.dataset.bnModule));
    });
    document.querySelectorAll('[data-module]').forEach((el) => {
        hkSetMenuVisible(el, hkIsAlwaysModule(el.dataset.module));
    });
    hkFinishModuleNav();
}

function hkApplySubscriptionAndModuleMenus(access) {
    // API না পেলে / staff — মেনু যেমন আছে তেমনই (fail-open)
    if (!access || access.is_staff) {
        hkApplyEnabledModules(['*']);
        return;
    }
    if (access._loaded === false) {
        hkApplyEnabledModules(['*']);
        return;
    }

    const path = hkCurrentPath();
    const page = document.body?.dataset?.page || '';
    const modPanel = document.getElementById('hk-module-setup-panel');
    const modPanelM = document.getElementById('hk-module-setup-panel-mobile');
    const modLinks = document.querySelectorAll('.hk-nav-modules-link');
    const enabledList = Array.isArray(access.enabled_modules) ? access.enabled_modules : [];
    const showModulesNav = !!(access.is_owner || access.is_staff);

    const setModulesNavVisible = (show) => {
        modLinks.forEach((el) => {
            if (show) {
                el.classList.remove('hidden');
                el.removeAttribute('hidden');
                el.style.removeProperty('display');
            } else {
                el.classList.add('hidden');
                el.setAttribute('hidden', '');
            }
        });
    };

    if (access.subscription_active === false) {
        document.body.classList.add('hk-sub-inactive');
        document.body.classList.remove('hk-modules-pending');
        hkShowCoreMenusOnly();
        if (modPanel) modPanel.hidden = true;
        if (modPanelM) modPanelM.hidden = true;
        setModulesNavVisible(false);
        const onboard = document.getElementById('hk-onboard-panel');
        const onboardM = document.getElementById('hk-onboard-panel-mobile');
        if (onboard) onboard.hidden = false;
        if (onboardM) onboardM.hidden = false;
        if (path !== HK_PATH.dashboard && path !== HK_PATH.subscriptions && path !== HK_PATH.profile && !HK_SUBSCRIPTION_ONLY_PAGES.has(page)) {
            window.location.replace('/subscriptions/');
        }
        return;
    }

    document.body.classList.remove('hk-sub-inactive');
    const needsSetup = access.is_owner && !access.modules_configured;

    if (modPanel) modPanel.hidden = !needsSetup;
    if (modPanelM) modPanelM.hidden = !needsSetup;
    // মেনু সেটআপ — sidebar + topbar/profile এ সবসময় (owner)
    setModulesNavVisible(showModulesNav);

    if (needsSetup || !access.modules_configured) {
        document.body.classList.add('hk-modules-pending');
        hkApplyEnabledModules(['*']);
        setModulesNavVisible(true);
        return;
    }

    document.body.classList.remove('hk-modules-pending');

    // শুধু নিশ্চিত selected list থাকলেই hide করো
    if (!enabledList.length) {
        hkApplyEnabledModules(['*']);
        setModulesNavVisible(showModulesNav);
        return;
    }

    console.log('[HK] Menus for modules:', enabledList);
    hkApplyEnabledModules(enabledList);
    setModulesNavVisible(showModulesNav);
}

function hkApplyNavPermissions(perms) {
    const isStaff = !!(window.HK_USER && (window.HK_USER.is_staff || window.HK_USER.is_superuser));
    const superNav = document.getElementById('nav-super-admin');
    if (superNav) hkSetMenuVisible(superNav, isStaff);

    const shopOwner = !!(window.HK_SHOP_ACCESS && window.HK_SHOP_ACCESS.is_owner);
    const codesList = (perms && perms.codes) || [];
    const isFullAccess = !perms
        || perms.is_admin
        || perms.is_owner
        || shopOwner
        || codesList.includes('*');

    // Owner/admin/full access: সাবমেনু সব দেখাও — কখনো খালি submenu হবে না
    if (isFullAccess || !perms.is_sub_user) {
        document.querySelectorAll('#sidebar ul[id^="sub-"] > li').forEach((li) => {
            li.style.removeProperty('display');
        });
        return;
    }

    const codes = new Set(codesList);
    if (!codes.size) {
        document.querySelectorAll('#sidebar ul[id^="sub-"] > li').forEach((li) => {
            li.style.removeProperty('display');
        });
        return;
    }

    const parentMap = hkBuildNavParentMap();
    const opts = { isAdmin: false, isSubUser: true, isStaff, parentMap };

    // শুধু সাব-ইউজার: submenu item অনুমতি অনুযায়ী
    document.querySelectorAll('#sidebar ul[id^="sub-"] [data-nav]').forEach((a) => {
        const li = a.closest('li');
        if (!li || li.classList.contains('hk-mod-off')) return;
        if (!hkNavCanSee(a.dataset.nav, codes, opts)) {
            li.style.display = 'none';
        } else {
            li.style.removeProperty('display');
        }
    });
}

/** Sidebar parent → submenu open/close (event delegation — নির্ভরযোগ্য) */
function hkWireSidebarSubmenus() {
    const nav = document.getElementById('sidebar-nav');
    if (!nav || nav.dataset.submenuWired === '1') return;
    nav.dataset.submenuWired = '1';

    nav.addEventListener('click', (e) => {
        const toggle = e.target.closest('.submenu-toggle');
        if (!toggle || !nav.contains(toggle)) return;
        e.preventDefault();
        e.stopPropagation();

        const id = toggle.getAttribute('data-target');
        const sub = id ? document.getElementById(id) : null;
        if (!sub) return;

        const willOpen = sub.classList.contains('hidden') || sub.hasAttribute('hidden');

        // একসাথে অন্য submenu বন্ধ (ঐচ্ছিক accordion)
        nav.querySelectorAll('ul[id^="sub-"]').forEach((ul) => {
            if (ul === sub) return;
            ul.classList.add('hidden');
            ul.setAttribute('hidden', '');
            const prev = ul.previousElementSibling;
            if (prev?.classList.contains('submenu-toggle')) {
                prev.setAttribute('aria-expanded', 'false');
                prev.classList.remove('nav-parent-active');
            }
        });

        if (willOpen) {
            sub.classList.remove('hidden');
            sub.removeAttribute('hidden');
            toggle.setAttribute('aria-expanded', 'true');
            toggle.classList.add('nav-parent-active');
        } else {
            sub.classList.add('hidden');
            sub.setAttribute('hidden', '');
            toggle.setAttribute('aria-expanded', 'false');
            toggle.classList.remove('nav-parent-active');
        }
    });
}

function hkGuardPageAccess(perms) {
    const page = document.body?.dataset?.page;
    if (!page) return;

    const isStaff = !!(window.HK_USER && (window.HK_USER.is_staff || window.HK_USER.is_superuser));
    if (HK_NAV_SUPER_ONLY.has(page) && !isStaff) {
        window.location.replace('/dashboard/');
        return;
    }

    const access = window.HK_SHOP_ACCESS;
    if (access && !access.is_staff && access.subscription_active === false && !HK_SUBSCRIPTION_ONLY_PAGES.has(page)) {
        window.location.replace('/subscriptions/');
    }
}

function hkHighlightNav() {
    const page = document.body?.dataset?.page;
    if (!page) return;
    document.querySelectorAll('#sidebar [data-nav]').forEach((a) => {
        a.classList.remove('nav-link-active', 'bg-primary/10', 'font-medium', 'text-primary', 'dark:bg-accent', 'dark:text-foreground');
        if (!a.classList.contains('nav-sub-link')) a.classList.add('text-muted-foreground');
    });
    document.querySelectorAll('#sidebar .submenu-toggle').forEach((btn) => {
        btn.classList.remove('nav-parent-active', 'nav-link-active');
        btn.setAttribute('aria-expanded', 'false');
    });
    document.querySelectorAll('#sidebar ul[id^="sub-"]').forEach((ul) => {
        ul.classList.add('hidden');
        ul.setAttribute('hidden', '');
    });
    document.querySelectorAll(`#sidebar [data-nav="${page}"]`).forEach((a) => {
        a.classList.add('nav-link-active', 'font-medium');
        a.classList.remove('text-muted-foreground');
        const sub = a.closest('ul[id^="sub-"]');
        if (sub) {
            sub.classList.remove('hidden');
            sub.removeAttribute('hidden');
            const toggle = sub.previousElementSibling;
            if (toggle?.classList.contains('submenu-toggle')) {
                toggle.classList.add('nav-parent-active');
                toggle.setAttribute('aria-expanded', 'true');
            }
        }
    });
}

// পেজ পার্স হওয়ার সাথে সাথে boot class — মেনু flash বন্ধ
document.documentElement.classList.add('hk-nav-booting');

document.addEventListener('DOMContentLoaded', () => {
    hkNavFinish();
    hkWireSidebarSubmenus();

    const logoutBtn = document.getElementById('btn-logout');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            HK.auth.logout();
        });
    }

    if (!HK.auth.isLoggedIn()) {
        document.documentElement.classList.remove('hk-nav-booting');
        return;
    }

    try { HK.loadStoreProfile(); } catch (_) {}
    try { HK.wallet.initCreditModal(); } catch (_) {}
    try { HK.wallet.refresh(); } catch (_) {}

    const creditAddBtn = document.getElementById('topbar-credit-add');
    if (creditAddBtn) {
        creditAddBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            try { HK.wallet.openCreditModal(); } catch (_) {}
        });
    }

    HK.get('auth/me/').catch(() => null).then((me) => {
        if (me) {
            window.HK_USER = me;
            if (me.is_staff || me.is_superuser) {
                const superNav = document.getElementById('nav-super-admin');
                if (superNav) hkSetMenuVisible(superNav, true);
                const top = document.getElementById('topbar-project-setup');
                if (top) top.classList.remove('hidden');
                document.querySelectorAll('[data-super-admin-only]').forEach((el) => {
                    el.classList.remove('hidden');
                });
            }
        }
        return Promise.all([
            hkLoadShopAccess().catch(() => null),
            HK.perms.ensure().catch(() => ({ is_admin: true, is_owner: true, codes: ['*'] })),
        ]);
    }).then(([access, p]) => {
        window.HK_SHOP_ACCESS = access || {
            subscription_active: true,
            modules_configured: false,
            enabled_modules: [],
            is_owner: true,
            _loaded: false,
        };
        const perms = p || { is_admin: true, is_owner: true, codes: ['*'] };

        console.log('[HK] Modules:', window.HK_SHOP_ACCESS.enabled_modules);

        hkApplySubscriptionAndModuleMenus(window.HK_SHOP_ACCESS);
        hkApplyNavPermissions(perms);
        hkHighlightNav();
        hkGuardPageAccess(perms);

        if (perms.is_sub_user && perms.staff_name) {
            const label = `${perms.staff_name}${perms.designation_name ? ' · ' + perms.designation_name : ''}`;
            const tun = document.getElementById('topbar-user-name');
            const tuw = document.getElementById('topbar-user-welcome');
            const psn = document.getElementById('hk-profile-sheet-name');
            if (tun) tun.textContent = label;
            if (tuw) tuw.textContent = label;
            if (psn) psn.textContent = label;
        }
    }).catch((err) => {
        console.error('[HK] Boot failed:', err);
        hkApplyEnabledModules(['*']);
    });
});
