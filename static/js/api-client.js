/**
 * Hisab Khata API Client — Django HTML, React, Flutter সবাই একই API ব্যবহার করে।
 */
const HK = (() => {
    const base = document.body.dataset.apiBase || '/api/v1/';
    const TOKEN_KEY = 'hk_access';
    const REFRESH_KEY = 'hk_refresh';

    async function request(method, path, body) {
        const headers = { 'Content-Type': 'application/json' };
        const token = localStorage.getItem(TOKEN_KEY);
        if (token) headers['Authorization'] = `Bearer ${token}`;
        const opts = { method, headers, credentials: 'same-origin' };
        if (body) opts.body = JSON.stringify(body);
        const res = await fetch(base + path, opts);
        if (res.status === 401 && localStorage.getItem(REFRESH_KEY)) {
            const refreshed = await refreshToken();
            if (refreshed) return request(method, path, body);
        }
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || JSON.stringify(err) || res.statusText);
        }
        if (res.status === 204) return null;
        return res.json();
    }

    async function refreshToken() {
        const refresh = localStorage.getItem(REFRESH_KEY);
        if (!refresh) return false;
        try {
            const res = await fetch(base + 'auth/token/refresh/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh }),
            });
            if (!res.ok) return false;
            const data = await res.json();
            localStorage.setItem(TOKEN_KEY, data.access);
            return true;
        } catch { return false; }
    }

    async function renderList(path, elId, fields, headers) {
        const el = document.getElementById(elId);
        if (!HK.auth.isLoggedIn()) { window.location.href = '/login/'; return; }
        try {
            const data = await HK.get(path);
            const rows = data.results || data;
            if (!rows.length) { el.textContent = 'কোনো ডেটা নেই'; return; }
            let html = '<table><thead><tr>';
            headers.forEach(h => html += `<th>${h}</th>`);
            html += '</tr></thead><tbody>';
            rows.forEach(row => {
                html += '<tr>';
                fields.forEach(f => html += `<td>${row[f] ?? ''}</td>`);
                html += '</tr>';
            });
            html += '</tbody></table>';
            el.innerHTML = html;
        } catch (e) {
            el.innerHTML = `<div class="error">${e.message}</div>`;
        }
    }

    return {
        get: (path) => request('GET', path),
        post: (path, body) => request('POST', path, body),
        put: (path, body) => request('PUT', path, body),
        delete: (path) => request('DELETE', path),
        renderList,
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
                return data;
            },
            logout: () => {
                localStorage.removeItem(TOKEN_KEY);
                localStorage.removeItem(REFRESH_KEY);
                window.location.href = '/login/';
            },
        },
    };
})();

// Nav active + login state
document.addEventListener('DOMContentLoaded', () => {
    const login = document.getElementById('nav-login');
    if (login && HK.auth.isLoggedIn()) {
        login.textContent = 'লগআউট';
        login.href = '#';
        login.addEventListener('click', (e) => { e.preventDefault(); HK.auth.logout(); });
    }
    const page = document.body.dataset.page;
    document.querySelectorAll('.nav a').forEach(a => {
        if (a.getAttribute('href') === '/' + page + '/' || (page === 'home' && a.getAttribute('href') === '/')) {
            a.classList.add('active');
        }
    });
});
