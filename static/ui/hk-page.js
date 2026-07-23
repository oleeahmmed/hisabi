/** মুছে ফেলুন বাটন — পরে লাগলে `true` করুন */
const HK_SHOW_RESET_BUTTON = false;

/** Hisab Khata — page helpers + ui/index.html style data table */
const HKPage = {
  _tables: {},
  _formSaveHandlers: new WeakMap(),

  async loadTenantCid() {
    try {
      const s = await HK.get('store-setup/');
      document.querySelectorAll('[data-cid-field]').forEach(el => { el.value = s.member_id || ''; });
    } catch (_) {
      try {
        const t = await HK.get('tenant/');
        document.querySelectorAll('[data-cid-field]').forEach(el => { el.value = t.member_id || ''; });
      } catch (__) {}
    }
  },

  msg(el, text, ok) {
    if (text) this.toast(text, ok);
    if (!el) return;
    el.style.display = 'none';
  },

  _escHtml(s) {
    const d = document.createElement('div');
    d.textContent = s ?? '';
    return d.innerHTML;
  },

  _ensureToastStack() {
    let stack = document.getElementById('hk-toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.id = 'hk-toast-stack';
      stack.className = 'hk-toast-stack';
      stack.setAttribute('aria-live', 'polite');
      document.body.appendChild(stack);
    }
    return stack;
  },

  toast(text, ok = true, opts = {}) {
    if (!text) return null;
    const stack = this._ensureToastStack();
    const duration = opts.duration ?? (ok ? 4500 : 6500);
    const title = opts.title ?? (ok ? 'সফল হয়েছে' : 'কিছু ভুল হয়েছে');
    const icon = ok ? 'circle-check' : 'circle-alert';

    const toast = document.createElement('div');
    toast.className = `hk-toast hk-toast-${ok ? 'success' : 'error'}`;
    toast.innerHTML = `
      <span class="hk-toast-icon-wrap" aria-hidden="true">
        <i data-lucide="${icon}" class="hk-toast-icon"></i>
      </span>
      <div class="hk-toast-content">
        <p class="hk-toast-title">${this._escHtml(title)}</p>
        <p class="hk-toast-text">${this._escHtml(text)}</p>
      </div>
      <button type="button" class="hk-toast-close" aria-label="বন্ধ করুন">
        <i data-lucide="x" class="h-4 w-4"></i>
      </button>
      <span class="hk-toast-progress" style="animation-duration:${duration}ms"></span>`;

    const dismiss = () => {
      if (toast.dataset.closing) return;
      toast.dataset.closing = '1';
      toast.classList.add('hk-toast-leave');
      setTimeout(() => toast.remove(), 320);
    };

    toast.querySelector('.hk-toast-close').addEventListener('click', dismiss);
    let timer = setTimeout(dismiss, duration);
    toast.addEventListener('mouseenter', () => { clearTimeout(timer); });
    toast.addEventListener('mouseleave', () => {
      timer = setTimeout(dismiss, 1800);
    });

    stack.prepend(toast);
    if (window.lucide) lucide.createIcons({ nodes: [toast] });
    requestAnimationFrame(() => toast.classList.add('hk-toast-show'));
    return toast;
  },

  formData(form) {
    if (window.HKEditor) HKEditor.sync(form);
    const fd = new FormData(form);
    const body = {};
    fd.forEach((v, k) => {
      if (v === '') return;
      const el = form.elements[k];
      if (el?.type === 'file') return;
      body[k] = v;
    });
    return body;
  },

  _formEl(actionsEl) {
    if (!actionsEl) return null;
    if (actionsEl.tagName === 'FORM') return actionsEl;
    return actionsEl.closest('form');
  },

  _resolveFormEl(actionsEl, opts = {}) {
    if (opts.formEl) {
      return typeof opts.formEl === 'string' ? document.querySelector(opts.formEl) : opts.formEl;
    }
    if (opts.formId) return document.getElementById(opts.formId);
    let form = this._formEl(actionsEl);
    if (!form && actionsEl) {
      form = actionsEl.closest('.hk-form-box')?.querySelector('form')
        || actionsEl.closest('.hk-classic')?.querySelector('form#hkForm, form[id]');
    }
    if (!form && typeof opts.actionsEl === 'string') {
      const m = opts.actionsEl.match(/#([\w-]+)/);
      if (m) form = document.getElementById(m[1]);
    }
    // External save buttons use form="..." — resolve from that
    if (!form && actionsEl) {
      const linked = actionsEl.querySelector('[form]');
      const fid = linked?.getAttribute('form');
      if (fid) form = document.getElementById(fid);
    }
    return form;
  },

  _ensureFormId(form) {
    if (!form) return '';
    if (!form.id) {
      form.id = `hkForm_${Math.random().toString(36).slice(2, 9)}`;
    }
    return form.id;
  },

  _getFormSubmitBtn(form) {
    if (!form) return null;
    const formId = this._ensureFormId(form);
    // Prefer explicit save markers (works after type=button conversion)
    const candidates = [
      ...document.querySelectorAll(
        `button[form="${formId}"][data-hk-save], button[form="${formId}"].hk-btn-primary-save, button[form="${formId}"][type="submit"], input[form="${formId}"][type="submit"]`,
      ),
      ...form.querySelectorAll('button[data-hk-save], button.hk-btn-primary-save, [type="submit"]'),
      ...document.querySelectorAll(`button[form="${formId}"]`),
    ];
    for (const btn of candidates) {
      if (!btn || btn.disabled || btn.hidden) continue;
      if (btn.type === 'reset' || btn.getAttribute('type') === 'reset') continue;
      if (btn.tagName === 'A') continue;
      // skip outline/cancel-ish if a clearer save exists later — first matching primary/submit wins
      const cls = btn.className || '';
      if (cls.includes('hk-btn-outline') && !cls.includes('hk-btn-primary') && candidates.some(b => b !== btn && (b.type === 'submit' || b.dataset.hkSave === '1' || (b.className || '').includes('hk-btn-primary')))) {
        continue;
      }
      return btn;
    }
    return null;
  },

  ensureFormEditId(form) {
    if (!form) return null;
    this._ensureFormId(form);
    let el = form.querySelector('input[name="id"]');
    if (!el) {
      el = document.createElement('input');
      el.type = 'hidden';
      el.name = 'id';
      el.id = 'editId';
      form.insertBefore(el, form.firstElementChild);
    }
    if (!form.dataset.hkEditResetWired) {
      form.addEventListener('reset', () => {
        setTimeout(() => this.clearFormEditId(form), 0);
      });
      form.dataset.hkEditResetWired = '1';
    }
    return el;
  },

  bindFormSave(form, apiPath, msgEl, opts = {}) {
    if (!form || !apiPath) return;
    this.ensureFormEditId(form);
    const runSave = async (e) => {
      if (e) {
        e.preventDefault();
        e.stopPropagation();
      }
      try {
        if (typeof opts.onSubmit === 'function') {
          await opts.onSubmit(form, e);
          return;
        }
        await this.submitForm(form, apiPath, msgEl, opts);
      } catch (err) {
        this.msg(msgEl, err.message || 'সংরক্ষণ ব্যর্থ', false);
      }
    };
    this._formSaveHandlers.set(form, runSave);
    if (form.dataset.hkSaveWired !== '1') {
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        e.stopPropagation();
        runSave(e);
      });
      form.dataset.hkSaveWired = '1';
    }
    this.attachFormSaveButton(form);
  },

  attachFormSaveButton(form) {
    const runSave = this._formSaveHandlers.get(form);
    if (!runSave || !form) return;
    this._ensureFormId(form);
    const box = form.closest('.hk-form-box');
    // বাইরে চলে যাওয়া ফুটার থাকলে ফর্মের ভিতরে ফিরিয়ে আনুন
    [box?.querySelector(':scope > .hk-actions-foot'), box?.querySelector(':scope > .hk-actions')]
      .filter(Boolean)
      .forEach(bar => {
        if (!form.contains(bar) && bar.querySelector('[type="submit"], [data-hk-save], .hk-btn-blue, .hk-btn-primary')) {
          form.appendChild(bar);
        }
      });
    const actionBars = [
      ...form.querySelectorAll('.hk-actions, .hk-actions-foot'),
    ];
    actionBars.forEach(bar => {
      bar.querySelectorAll('button, input[type="submit"], input[type="reset"]').forEach(btn => {
        if (btn.tagName === 'A') return;
        btn.removeAttribute('form');
        if (btn.type !== 'reset' && btn.getAttribute('type') !== 'reset') {
          if (btn.type === 'submit' || btn.getAttribute('type') === 'submit'
              || btn.dataset.hkSave === '1'
              || (btn.className || '').includes('hk-btn-blue')
              || (btn.className || '').includes('hk-btn-primary')
              || (btn.className || '').includes('hk-btn-edit-save')) {
            btn.setAttribute('data-hk-save', '1');
            if (btn.tagName === 'BUTTON' && btn.getAttribute('type') === 'button') {
              btn.type = 'submit';
            }
          }
        }
      });
    });

    const btn = this._getFormSubmitBtn(form);
    if (!btn) return;
    // বাটন ফর্মের ভিতরেই থাকবে
    if (!form.contains(btn) && btn.closest('.hk-actions, .hk-actions-foot')) {
      const bar = btn.closest('.hk-actions, .hk-actions-foot');
      if (bar && !form.contains(bar)) form.appendChild(bar);
    }
    btn.removeAttribute('form');
    btn.setAttribute('data-hk-save', '1');
    if (btn.tagName === 'BUTTON' && btn.getAttribute('type') === 'button') {
      btn.type = 'submit';
    }
    // Single assignment — avoids duplicate listeners after edit-mode label swaps
    btn.onclick = (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (typeof form.reportValidity === 'function' && !form.reportValidity()) return;
      runSave(e);
    };
  },

  clearFormEditId(form) {
    if (!form) return;
    const idEl = form.querySelector('input[name="id"]');
    if (idEl) idEl.value = '';
    delete form.dataset.hkEditId;
    this.setFormEditMode(form, false);
  },

  setFormEditMode(form, editing) {
    const submitBtn = this._getFormSubmitBtn(form);
    if (!submitBtn) return;
    if (!submitBtn.dataset.hkOrigLabel) {
      submitBtn.dataset.hkOrigLabel = submitBtn.textContent.replace(/\s+/g, ' ').trim();
      submitBtn.dataset.hkOrigHtml = submitBtn.innerHTML.trim();
    }
    if (editing) {
      const icon = submitBtn.querySelector('i, svg');
      submitBtn.textContent = '';
      if (icon) {
        submitBtn.appendChild(icon.cloneNode(true));
        submitBtn.append(document.createTextNode(' সম্পাদনা'));
      } else {
        submitBtn.insertAdjacentHTML('afterbegin', '<i data-lucide="check"></i> ');
        submitBtn.append(document.createTextNode('সম্পাদনা'));
      }
      submitBtn.classList.add('hk-btn-edit-save');
      submitBtn.setAttribute('data-hk-save', '1');
      if (window.lucide) lucide.createIcons({ nodes: [submitBtn] });
    } else {
      submitBtn.innerHTML = submitBtn.dataset.hkOrigHtml || submitBtn.dataset.hkOrigLabel || 'সংরক্ষণ করুন';
      submitBtn.classList.remove('hk-btn-edit-save');
      submitBtn.setAttribute('data-hk-save', '1');
      if (window.lucide) lucide.createIcons({ nodes: [submitBtn] });
    }
    this.attachFormSaveButton(form);
  },

  fillFormFromRecord(form, record, opts = {}) {
    if (!form || !record) return;
    const idEl = this.ensureFormEditId(form);
    if (record.id != null) idEl.value = record.id;
    const skip = new Set(opts.skipFields || ['id']);
    Object.keys(record).forEach(key => {
      if (skip.has(key)) return;
      const el = form.elements[key];
      if (!el) return;
      const val = record[key];
      if (el.type === 'checkbox') {
        el.checked = !!val;
      } else if (el.tagName === 'SELECT' && typeof val === 'boolean') {
        el.value = val ? 'true' : 'false';
      } else if (val != null && val !== '') {
        el.value = val;
      }
    });
    this.setFormEditMode(form, true);
  },

  async submitForm(form, apiPath, msgEl, opts = {}) {
    if (!HK.auth.isLoggedIn()) { window.location.href = '/login/'; return; }
    if (form?.dataset?.hkSubmitting === '1') return;
    if (form?.querySelector('input[type="file"]') && opts.multipart !== false) {
      return this.submitFormMultipart(form, apiPath, msgEl, opts);
    }
    if (form) form.dataset.hkSubmitting = '1';
    const body = this.formData(form);
    const idEl = form.querySelector('input[name="id"]');
    const editId = (idEl && idEl.value) || body.id || form.dataset.hkEditId || '';
    if (body.id) delete body.id;
    Object.keys(body).forEach(k => {
      if (opts.numbers?.includes(k) && body[k]) body[k] = Number(body[k]);
      if (opts.booleans?.includes(k)) body[k] = body[k] === 'true' || body[k] === '1' || body[k] === true;
    });
    const base = apiPath.endsWith('/') ? apiPath : `${apiPath}/`;
    try {
      const res = editId
        ? await HK.patch(`${base}${editId}/`, body)
        : await HK.post(base, body);
      this.msg(msgEl, opts.success || (editId ? 'সম্পাদনা সম্পন্ন হয়েছে!' : 'সংরক্ষণ হয়েছে!'), true);
      if (opts.reloadTable) opts.reloadTable();
      if (opts.reset) {
        form.reset();
        this.clearFormEditId(form);
      }
      return res;
    } catch (e) {
      this.msg(msgEl, e.message, false);
      throw e;
    } finally {
      if (form) delete form.dataset.hkSubmitting;
    }
  },

  async submitFormMultipart(form, apiPath, msgEl, opts = {}) {
    if (!HK.auth.isLoggedIn()) { window.location.href = '/login/'; return; }
    if (form?.dataset?.hkSubmitting === '1') return;
    if (form) form.dataset.hkSubmitting = '1';
    const fd = new FormData(form);
    const idEl = form.querySelector('input[name="id"]');
    const editId = (idEl && idEl.value) || form.dataset.hkEditId || '';
    fd.delete('id');
    form.querySelectorAll('input[type="file"]').forEach(input => {
      if (!input.name || input.files?.length) return;
      fd.delete(input.name);
    });
    if (!fd.get('area')) fd.delete('area');
    const base = apiPath.endsWith('/') ? apiPath : `${apiPath}/`;
    try {
      const res = editId
        ? await HK.patchForm(`${base}${editId}/`, fd)
        : await HK.postForm(base, fd);
      this.msg(msgEl, opts.success || (editId ? 'সম্পাদনা সম্পন্ন হয়েছে!' : 'সংরক্ষণ হয়েছে!'), true);
      if (opts.reloadTable) opts.reloadTable();
      if (opts.reset) {
        form.reset();
        this.clearFormEditId(form);
      }
      return res;
    } catch (e) {
      this.msg(msgEl, e.message, false);
      throw e;
    } finally {
      if (form) delete form.dataset.hkSubmitting;
    }
  },

  fmtDate(d) {
    if (!d) return '';
    return new Date(d).toLocaleDateString('bn-BD');
  },

  fmtStatus(val) {
    const v = String(val || '').toLowerCase();
    const map = {
      pending: ['অপেক্ষমাণ', 'hk-dt-badge-muted'],
      solved: ['সমাধান', 'hk-dt-badge-ok'],
      active: ['সক্রিয়', 'hk-dt-badge-ok'],
      paid: ['পরিশোধিত', 'hk-dt-badge-ok'],
      rejected: ['প্রত্যাখ্যাত', 'hk-dt-badge-warn'],
      expired: ['মেয়াদোত্তীর্ণ', 'hk-dt-badge-warn'],
    };
    const [label, cls] = map[v] || [val, 'hk-dt-badge-muted'];
    return `<span class="hk-dt-badge ${cls}">${label}</span>`;
  },

  bnNum(n) {
    try { return Number(n).toLocaleString('bn-BD'); } catch { return n; }
  },

  /** Local YYYY-MM-DD — toISOString() UTC ব্যবহার করবেন না (BD timezone এ রেকর্ড হারায়) */
  localDateStr(d = new Date()) {
    const dt = d instanceof Date ? d : new Date(d);
    const y = dt.getFullYear();
    const m = String(dt.getMonth() + 1).padStart(2, '0');
    const day = String(dt.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  },

  _defaultDateRange(monthStart = true) {
    const today = new Date();
    const from = monthStart
      ? new Date(today.getFullYear(), today.getMonth(), 1)
      : new Date(today);
    return {
      from: this.localDateStr(from),
      to: this.localDateStr(today),
    };
  },

  /** ফর্ম হেডার + ফুটার বাটন স্টাইল (ছবির মতো) */
  _ensureFormSubtitle(titleEl) {
    if (!titleEl || titleEl.querySelector('.hk-form-subtitle')) return;
    const raw = titleEl.textContent?.trim();
    if (raw && !titleEl.querySelector('.hk-form-title-text')) {
      const wrap = document.createElement('span');
      wrap.className = 'hk-form-title-text';
      wrap.textContent = raw;
      titleEl.textContent = '';
      titleEl.appendChild(wrap);
    }
    const sub = document.createElement('p');
    sub.className = 'hk-form-subtitle';
    sub.textContent = 'সকল * চিহ্নিত ফিল্ড আবশ্যক';
    titleEl.appendChild(sub);
  },

  _styleFormFooter(actionsEl) {
    if (!actionsEl || actionsEl.dataset.hkFootStyled === '1') return;
    actionsEl.querySelectorAll('[type="submit"]').forEach(btn => {
      btn.classList.add('hk-btn-primary-save');
      if (!btn.querySelector('svg, i')) {
        btn.insertAdjacentHTML('afterbegin', '<i data-lucide="check"></i> ');
      }
      if (btn.textContent.trim() === 'সংরক্ষণ') btn.textContent = 'সংরক্ষণ করুন';
    });
    actionsEl.querySelectorAll('[type="reset"]').forEach(btn => {
      if (!HK_SHOW_RESET_BUTTON) {
        btn.hidden = true;
        btn.setAttribute('aria-hidden', 'true');
        btn.tabIndex = -1;
        return;
      }
      btn.classList.remove('hk-btn-red');
      btn.classList.add('hk-btn-outline-danger');
      if (!btn.querySelector('svg, i')) {
        btn.insertAdjacentHTML('afterbegin', '<i data-lucide="trash-2"></i> ');
      }
    });
    actionsEl.dataset.hkFootStyled = '1';
    actionsEl.querySelectorAll('button[onclick*="location.reload"], .hk-btn-reload').forEach(btn => {
      btn.remove();
    });
    if (window.lucide) lucide.createIcons({ nodes: [actionsEl] });
  },

  setupFormHead(actionsEl, opts = {}) {
    if (!actionsEl || actionsEl.classList.contains('hk-actions-center')) {
      return { headActionsEl: null, footActionsEl: actionsEl };
    }
    if (actionsEl.classList.contains('hk-form-head-actions')) {
      return { headActionsEl: actionsEl, footActionsEl: null };
    }

    const anchor = typeof opts.anchorEl === 'string'
      ? document.querySelector(opts.anchorEl)
      : opts.anchorEl;
    const formBox = actionsEl.closest('.hk-form-box')
      || (anchor?.classList?.contains('hk-form-box') ? anchor : null)
      || anchor?.querySelector?.(':scope > .hk-form-box')
      || actionsEl.closest('form')?.querySelector(':scope > .hk-form-box');
    const titleInBox = formBox?.querySelector(':scope > .hk-form-title')
      || formBox?.querySelector(':scope > .hk-form-head .hk-form-title');
    const classic = actionsEl.closest('.hk-classic') || anchor?.closest?.('.hk-classic');
    const formEl = actionsEl.closest('form')
      || (anchor?.tagName === 'FORM' ? anchor : anchor?.querySelector?.('form'));
    const needsHead = !!(formBox || opts.forRecordsPanel);

    let head = formBox?.querySelector(':scope > .hk-form-head')
      || classic?.querySelector(':scope > .hk-form-head');

    if (needsHead) {
      if (formBox && titleInBox && !titleInBox.closest('.hk-form-head')) {
        if (!head) {
          head = document.createElement('div');
          head.className = 'hk-form-head';
          formBox.insertBefore(head, titleInBox);
          head.appendChild(titleInBox);
          this._ensureFormSubtitle(titleInBox);
        }
      } else if (formBox && !head) {
        head = document.createElement('div');
        head.className = 'hk-form-head';
        const titleDiv = document.createElement('div');
        titleDiv.className = 'hk-form-title';
        const titleText = opts.title
          || formBox.querySelector('.hk-form-title')?.textContent?.trim()
          || document.querySelector('#topbar-breadcrumb .hk-bc-current')?.textContent?.trim()
          || classic?.querySelector('.hk-bc-current')?.textContent?.trim()
          || document.title;
        titleDiv.innerHTML = `<span class="hk-form-title-text">${this._escHtml(titleText)}</span>`;
        this._ensureFormSubtitle(titleDiv);
        head.appendChild(titleDiv);
        formBox.insertBefore(head, formBox.firstElementChild);
      } else if (classic && !head) {
        if (!head) {
          head = document.createElement('div');
          head.className = 'hk-form-head hk-form-head-page';
          const titleDiv = document.createElement('div');
          titleDiv.className = 'hk-form-title';
          titleDiv.textContent = opts.title
            || document.querySelector('#topbar-breadcrumb .hk-bc-current')?.textContent?.trim()
            || classic.querySelector('.hk-bc-current')?.textContent?.trim()
            || classic.querySelector('.hk-form-title')?.textContent?.trim()
            || document.title;
          head.appendChild(titleDiv);
          this._ensureFormSubtitle(titleDiv);
          const insertBefore = formEl || classic.querySelector('.hk-form-box');
          if (insertBefore?.parentNode) insertBefore.parentNode.insertBefore(head, insertBefore);
          else classic.prepend(head);
        }
      }
    }

    let headActionsEl = head?.querySelector(':scope > .hk-form-head-actions');
    if (head && !headActionsEl) {
      headActionsEl = document.createElement('div');
      headActionsEl.className = 'hk-actions hk-form-head-actions';
      head.appendChild(headActionsEl);
    }

    if (actionsEl.dataset.hkHeadSplit !== '1') {
      actionsEl.classList.add('hk-actions-foot');
      actionsEl.dataset.hkHeadSplit = '1';
      this._styleFormFooter(actionsEl);
      this._placeFooterInCard(actionsEl, formEl, formBox);
    }

    return { headActionsEl, footActionsEl: actionsEl };
  },

  /** ফুটার বাটন সবসময় <form> এর ভিতরে রাখুন — বাইরে submit/edit/reset নয় */
  _placeFooterInCard(actionsEl, formEl, formBox) {
    if (!actionsEl || actionsEl.dataset.hkFootPlaced === '1') return;
    if (formEl) {
      this._ensureFormId(formEl);
      // ইতিমধ্যে ফর্মের বাইরে থাকলে ভিতরে আনুন; কখনো formBox-এ সরাবেন না
      if (!formEl.contains(actionsEl)) {
        formEl.appendChild(actionsEl);
      }
      actionsEl.querySelectorAll('button, input[type="submit"], input[type="reset"]').forEach(btn => {
        if (btn.tagName === 'A') return;
        // ভিতরে থাকলে form= অ্যাট্রিবিউট লাগে না — ভুল লিংক এড়াতে খালি রাখুন
        btn.removeAttribute('form');
        if (btn.type === 'submit' || btn.getAttribute('type') === 'submit'
            || (btn.className || '').includes('hk-btn-blue')
            || (btn.className || '').includes('hk-btn-primary')) {
          if (btn.type !== 'reset' && btn.getAttribute('type') !== 'reset') {
            btn.setAttribute('data-hk-save', '1');
          }
        }
      });
    } else if (formBox) {
      formBox.appendChild(actionsEl);
    }
    actionsEl.dataset.hkFootPlaced = '1';
    if (formEl) this.attachFormSaveButton(formEl);
  },

  _blurFormInputs(formEl, opts = {}) {
    const except = opts.except;
    const panel = opts.recordsPanel;
    if (!formEl) return;
    const blurEl = (el) => {
      if (!el || el === except) return;
      if (panel && panel.contains(el)) return;
      if (el.matches?.('input, select, textarea, [contenteditable="true"]')) {
        try { el.blur(); } catch (_) {}
      }
    };
    formEl.querySelectorAll('input, select, textarea, [contenteditable="true"]').forEach(blurEl);
    blurEl(document.activeElement);
  },

  /** পেজের breadcrumb টপবারে স্থানান্তর */
  mountBreadcrumbInTopbar() {
    const slot = document.getElementById('topbar-breadcrumb');
    if (!slot) return;
    const bc = document.querySelector('main .hk-breadcrumb');
    if (!bc) return;
    bc.classList.add('hk-breadcrumb-topbar');
    slot.appendChild(bc);
    slot.classList.remove('hidden');
    slot.classList.add('flex');
    if (window.lucide) lucide.createIcons({ nodes: [slot] });
  },

  initAllFormHeaders() {
    if (!HK_SHOW_RESET_BUTTON) {
      document.querySelectorAll('.hk-classic [type="reset"]').forEach(btn => {
        btn.hidden = true;
        btn.setAttribute('aria-hidden', 'true');
        btn.tabIndex = -1;
      });
    }

    document.querySelectorAll('.hk-form-box > .hk-form-title').forEach(titleEl => {
      const box = titleEl.closest('.hk-form-box');
      if (box?.querySelector(':scope > .hk-form-head')) return;
      const head = document.createElement('div');
      head.className = 'hk-form-head';
      box.insertBefore(head, titleEl);
      head.appendChild(titleEl);
      this._ensureFormSubtitle(titleEl);
      const headActions = document.createElement('div');
      headActions.className = 'hk-actions hk-form-head-actions';
      head.appendChild(headActions);
    });

    const seen = new Set();
    document.querySelectorAll('form .hk-actions, .hk-form-box > .hk-form-body .hk-actions').forEach(el => {
      if (seen.has(el)) return;
      seen.add(el);
      if (el.classList.contains('hk-actions-center')) return;
      if (el.classList.contains('hk-form-head-actions')) return;
      if (!el.querySelector('[type="submit"], [type="reset"]')) return;
      this.setupFormHead(el);
    });
  },

  /** @deprecated — setupFormHead ব্যবহার করুন */
  moveActionsToHeader(actionsEl, opts = {}) {
    return this.setupFormHead(actionsEl, { ...opts, forRecordsPanel: true }).footActionsEl;
  },

  _loadScriptOnce(src) {
    this._scriptCache = this._scriptCache || {};
    if (this._scriptCache[src]) return this._scriptCache[src];
    this._scriptCache[src] = new Promise((resolve, reject) => {
      if (document.querySelector(`script[src="${src}"]`)) {
        resolve();
        return;
      }
      const s = document.createElement('script');
      s.src = src;
      s.async = true;
      s.onload = () => resolve();
      s.onerror = () => reject(new Error('লাইব্রেরি লোড হয়নি'));
      document.head.appendChild(s);
    });
    return this._scriptCache[src];
  },

  async ensureExportLibs(kind) {
    if (kind === 'excel') {
      if (!window.XLSX) {
        await this._loadScriptOnce('https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js');
      }
    }
  },

  async fetchAllExportRows(apiPath, queryParams = {}) {
    const base = (apiPath || '').replace(/\?.*$/, '').replace(/\/?$/, '/');
    const all = [];
    let page = 1;
    while (page <= 40) {
      const qp = new URLSearchParams({ ...queryParams, page: String(page), page_size: '100' });
      const data = await HK.get(`${base}?${qp.toString()}`);
      const rows = Array.isArray(data) ? data : (data.results || []);
      all.push(...rows);
      if (!data.next || !rows.length) break;
      page += 1;
    }
    return all;
  },

  _exportCols(columns) {
    return (columns || []).filter((c) => c && c.key && c.key !== 'actions' && !c.noExport);
  },

  _exportCell(row, col) {
    if (typeof col.exportValue === 'function') return col.exportValue(row);
    if (typeof col.render === 'function') {
      const v = col.render(row);
      if (typeof v === 'string' && v.includes('<')) {
        const d = document.createElement('div');
        d.innerHTML = v;
        return (d.textContent || '').trim();
      }
      return v == null ? '' : String(v);
    }
    const raw = row[col.key];
    if (raw == null) return '';
    if (typeof raw === 'boolean') return raw ? 'সক্রিয়' : 'নিষ্ক্রিয়';
    return String(raw);
  },

  _downloadBlob(blob, filename) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      URL.revokeObjectURL(a.href);
      a.remove();
    }, 800);
  },

  async exportRecords(format, opts = {}) {
    const cols = this._exportCols(opts.columns);
    if (!cols.length) {
      this.toast('এক্সপোর্টের কলাম নেই', false);
      return;
    }
    const title = opts.title || 'রেকর্ড';
    const fileBase = (opts.fileName || 'export').replace(/[^\w\-অ-৺]+/g, '_');
    let rows = [];
    try {
      this.toast('এক্সপোর্ট প্রস্তুত হচ্ছে…', true, { duration: 1800 });
      rows = await this.fetchAllExportRows(opts.apiPath, opts.queryParams || {});
    } catch (e) {
      this.toast(e.message || 'ডেটা লোড ব্যর্থ', false);
      return;
    }
    if (!rows.length) {
      this.toast('এক্সপোর্ট করার মতো ডেটা নেই', false);
      return;
    }

    const headers = cols.map((c) => c.label || c.key);
    const matrix = rows.map((r) => cols.map((c) => this._exportCell(r, c)));

    if (format === 'csv') {
      const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
      const csv = [headers.map(esc).join(',')].concat(matrix.map((r) => r.map(esc).join(','))).join('\n');
      this._downloadBlob(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' }), `${fileBase}.csv`);
      this.toast('CSV ডাউনলোড হয়েছে', true);
      return;
    }

    if (format === 'json') {
      const payload = rows.map((r) => {
        const o = {};
        cols.forEach((c) => { o[c.key] = this._exportCell(r, c); });
        return o;
      });
      this._downloadBlob(
        new Blob([JSON.stringify({ title, count: payload.length, rows: payload }, null, 2)], { type: 'application/json' }),
        `${fileBase}.json`,
      );
      this.toast('JSON ডাউনলোড হয়েছে', true);
      return;
    }

    if (format === 'excel') {
      try {
        await this.ensureExportLibs('excel');
        const wb = window.XLSX.utils.book_new();
        const aoa = [headers].concat(matrix);
        const ws = window.XLSX.utils.aoa_to_sheet(aoa);
        ws['!cols'] = headers.map((h, i) => ({
          wch: Math.min(36, Math.max(10, String(h).length + 2, ...matrix.map((r) => String(r[i] ?? '').length + 1))),
        }));
        window.XLSX.utils.book_append_sheet(wb, ws, 'Data');
        window.XLSX.writeFile(wb, `${fileBase}.xlsx`);
        this.toast('Excel ডাউনলোড হয়েছে', true);
      } catch (e) {
        this.toast(e.message || 'Excel এক্সপোর্ট ব্যর্থ', false);
      }
    }
  },

  /** Toggle panel below form card: filters + optional summary + data table (lazy load). */
  mountFormRecordsPanel(opts = {}) {
    const self = this;
    const actionsEl = typeof opts.actionsEl === 'string'
      ? document.querySelector(opts.actionsEl)
      : opts.actionsEl;
    if (!actionsEl) return null;

    const formEl = this._resolveFormEl(actionsEl, opts);
    if (formEl) this.ensureFormEditId(formEl);

    const { headActionsEl } = this.setupFormHead(actionsEl, {
      title: opts.title || opts.formTitle,
      forRecordsPanel: true,
      anchorEl: opts.anchorEl,
    });
    const anchor = typeof opts.anchorEl === 'string'
      ? document.querySelector(opts.anchorEl)
      : opts.anchorEl;
    const formBox = actionsEl.closest('.hk-form-box')
      || (anchor?.classList?.contains('hk-form-box') ? anchor : null)
      || anchor?.querySelector?.(':scope > .hk-form-box');
    const headerActions = headActionsEl
      || formBox?.querySelector(':scope > .hk-form-head .hk-form-head-actions')
      || actionsEl;
    const getFormEl = () => this._resolveFormEl(actionsEl, opts) || formEl;

    const userOnEdit = opts.onEdit;
    const wrappedOnEdit = async (id) => {
      const targetForm = getFormEl();
      if (targetForm && !opts.readOnlyEdit) {
        const idEl = this.ensureFormEditId(targetForm);
        idEl.value = String(id);
        targetForm.dataset.hkEditId = String(id);
      }
      try {
        if (userOnEdit) await userOnEdit(id);
        else {
          const base = (opts.apiPath || '').replace(/\/?$/, '/');
          const record = await HK.get(`${base}${id}/`);
          this.fillFormFromRecord(getFormEl(), record, opts.edit || {});
        }
      } catch (e) {
        this.toast(e.message, false);
        return;
      }
      const formAfter = getFormEl();
      if (formAfter && opts.readOnlyEdit) {
        const idEl = formAfter.querySelector('input[name="id"]');
        if (idEl) idEl.value = '';
        delete formAfter.dataset.hkEditId;
        this.setFormEditMode(formAfter, false);
        this.attachFormSaveButton(formAfter);
      } else if (formAfter) {
        const idEl = this.ensureFormEditId(formAfter);
        if (!idEl.value) idEl.value = String(id);
        formAfter.dataset.hkEditId = String(id);
        this.setFormEditMode(formAfter, true);
        this.attachFormSaveButton(formAfter);
      }
      window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    const anchorEl = opts.anchorEl
      ? (typeof opts.anchorEl === 'string' ? document.querySelector(opts.anchorEl) : opts.anchorEl)
      : actionsEl.closest('.hk-form-box') || actionsEl.closest('form')?.parentElement;
    if (!anchorEl) return null;

    const panelId = opts.panelId || `hkRecordsPanel_${Math.random().toString(36).slice(2, 9)}`;
    const tableHostId = opts.tableHostId || `${panelId}_table`;
    const filters = opts.filters || {};
    const dateCfg = typeof filters.dates === 'object' && filters.dates ? filters.dates : null;
    const range = (dateCfg?.from && dateCfg?.to)
      ? { from: dateCfg.from, to: dateCfg.to }
      : this._defaultDateRange(dateCfg?.monthStart !== false);

    let isOpen = false;
    let tableMounted = false;
    let pendingReload = false;
    let tbl = null;

    const toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.className = 'hk-btn hk-btn-outline hk-records-toggle';
    const toggleLabel = opts.toggleLabel || opts.title || 'সব রেকর্ড';
    toggleBtn.innerHTML = `<i data-lucide="list"></i><span>${this._escHtml(toggleLabel)}</span>`;
    toggleBtn.setAttribute('aria-expanded', 'false');
    toggleBtn.setAttribute('aria-controls', panelId);
    const existingToggle = headerActions.querySelector('.hk-records-toggle');
    if (existingToggle) existingToggle.remove();
    headerActions.appendChild(toggleBtn);
    if (window.lucide) lucide.createIcons({ nodes: [toggleBtn] });

    const panel = document.createElement('div');
    panel.id = panelId;
    panel.className = `hk-records-panel hk-form-box${opts.wide !== false ? ' wide' : ''}`;
    panel.setAttribute('role', 'region');
    panel.setAttribute('aria-label', opts.title || 'সকল রেকর্ড');

    const filterGroups = [];
    if (filters.dates) {
      filterGroups.push(self._filterGroupHtml('তারিখ', `
        <input type="date" class="hk-filter-input hk-filter-date" data-fr="date_from" value="${range.from}" title="শুরুর তারিখ">
        <span class="hk-filter-sep">—</span>
        <input type="date" class="hk-filter-input hk-filter-date" data-fr="date_to" value="${range.to}" title="শেষ তারিখ">`));
    }
    if (filters.status) {
      const statusParam = filters.status === true ? 'status' : (filters.status.param || 'status');
      const statusMode = filters.status === true ? 'expense' : (filters.status.mode || 'expense');
      let statusSelect = '';
      if (statusMode === 'is_active') {
        statusSelect = `
          <select class="hk-filter-select" data-fr="is_active">
            <option value="" selected>সকল</option>
            <option value="true">সক্রিয়</option>
            <option value="false">নিষ্ক্রিয়</option>
          </select>`;
      } else if (statusMode === 'expense') {
        statusSelect = `
          <select class="hk-filter-select" data-fr="${statusParam}">
            <option value="" selected>সকল</option>
            <option value="active">সক্রিয়</option>
            <option value="inactive">নিষ্ক্রিয়</option>
          </select>`;
      } else {
        statusSelect = `
          <select class="hk-filter-select" data-fr="${statusParam}">
            <option value="">সকল</option>
            <option value="true">সক্রিয়</option>
            <option value="false">নিষ্ক্রিয়</option>
          </select>`;
      }
      filterGroups.push(self._filterGroupHtml('স্ট্যাটাস', statusSelect));
    }
    if (filters.area) {
      filterGroups.push(self._filterGroupHtml('এলাকা',
        `<select class="hk-filter-select" data-fr="area"><option value="">সকল এলাকা</option></select>`));
    }
    if (filters.category) {
      filterGroups.push(self._filterGroupHtml('খাত',
        `<select class="hk-filter-select" data-fr="${filters.category.param || 'category'}"><option value="">সকল খাত</option></select>`));
    }
    (filters.custom || []).forEach(f => {
      const param = self._escHtml(f.param || '');
      const fid = f.id ? self._escHtml(f.id) : '';
      if (f.type === 'date') {
        const val = f.value != null ? self._escHtml(String(f.value)) : '';
        filterGroups.push(self._filterGroupHtml(f.label || f.param,
          `<input type="date" class="hk-filter-input hk-filter-date" data-fr="${param}"${fid ? ` id="${fid}"` : ''} value="${val}" title="${self._escHtml(f.label || f.param || '')}">`));
        return;
      }
      if (f.type === 'date_range') {
        const fromP = self._escHtml(f.fromParam || 'date_from');
        const toP = self._escHtml(f.toParam || 'date_to');
        const fromV = f.from != null ? self._escHtml(String(f.from)) : '';
        const toV = f.to != null ? self._escHtml(String(f.to)) : '';
        filterGroups.push(self._filterGroupHtml(f.label || 'তারিখ', `
          <input type="date" class="hk-filter-input hk-filter-date" data-fr="${fromP}" value="${fromV}" title="শুরুর তারিখ">
          <span class="hk-filter-sep">—</span>
          <input type="date" class="hk-filter-input hk-filter-date" data-fr="${toP}" value="${toV}" title="শেষ তারিখ">`));
        return;
      }
      let optsHtml = (f.options || []).map(o => {
        const selected = (f.value != null && String(f.value) === String(o.value)) || o.selected
          ? ' selected' : '';
        return `<option value="${self._escHtml(o.value)}"${selected}>${self._escHtml(o.label)}</option>`;
      }).join('');
      if (!optsHtml && f.api) {
        optsHtml = `<option value="">${self._escHtml(f.placeholder || 'সকল')}</option>`;
      }
      filterGroups.push(self._filterGroupHtml(f.label || f.param,
        `<select class="hk-filter-select" data-fr="${param}"${fid ? ` id="${fid}"` : ''}>${optsHtml}</select>`));
    });
    let filterActions = '';
    if (filterGroups.length) {
      filterActions += `<button type="button" class="hk-btn hk-btn-filter hk-btn-sm" data-fr-apply><i data-lucide="sliders-horizontal"></i><span>ফিল্টার করুন</span></button>`;
    }
    if (opts.print) {
      filterActions += `<button type="button" class="hk-btn hk-btn-print hk-btn-sm" data-fr-print><i data-lucide="printer"></i><span>প্রিন্ট</span></button>`;
    }
    const filterHtml = filterGroups.length
      ? `${filterGroups.join('')}<div class="hk-filter-actions">${filterActions}</div>`
      : '';

    let summaryHtml = '';
    if (opts.summary?.fields?.length) {
      summaryHtml = `<div class="hk-report-summary hk-records-summary"><div class="hk-report-summary-left">`;
      opts.summary.fields.forEach(f => {
        summaryHtml += `<p>${self._escHtml(f.label)}: <strong id="${panelId}_sum_${f.id}">0</strong></p>`;
      });
      summaryHtml += '</div></div>';
    }

    const exportEnabled = opts.export !== false;
    const exportMenuHtml = exportEnabled ? `
      <div class="hk-export-wrap relative">
        <button type="button" class="hk-btn hk-btn-outline hk-btn-sm hk-export-toggle" aria-haspopup="true" aria-expanded="false">
          <i data-lucide="download"></i><span>এক্সপোর্ট</span>
          <i data-lucide="chevron-down" class="h-3.5 w-3.5 opacity-70"></i>
        </button>
        <div class="hk-export-menu" hidden role="menu">
          <button type="button" class="hk-export-item" data-export="csv" role="menuitem"><i data-lucide="file-spreadsheet"></i> CSV</button>
          <button type="button" class="hk-export-item" data-export="excel" role="menuitem"><i data-lucide="table"></i> Excel</button>
          <button type="button" class="hk-export-item" data-export="json" role="menuitem"><i data-lucide="file-code"></i> JSON</button>
        </div>
      </div>` : '';

    panel.innerHTML = `
      <div class="hk-form-head hk-records-panel-head">
        <div class="hk-form-title">
          <span class="hk-form-title-text">${self._escHtml(opts.title || 'সকল রেকর্ড')}</span>
          <p class="hk-form-subtitle">${exportEnabled ? 'তালিকা দেখুন বা এক্সপোর্ট করুন' : 'সকল * চিহ্নিত ফিল্ড আবশ্যক'}</p>
        </div>
        <div class="hk-actions hk-form-head-actions hk-records-head-actions">${exportMenuHtml}</div>
      </div>
      <div class="hk-form-body hk-records-body">
        ${filterHtml ? `<div id="${panelId}_filters" class="hk-records-filters-wrap" hidden><div class="hk-filter-bar hk-records-filters">${filterHtml}</div></div>` : ''}
        ${summaryHtml}
        <div id="${tableHostId}"></div>
        ${opts.totalRow ? `<p id="${opts.totalRow.id || `${panelId}_total`}" class="hk-dt-total-row">${opts.totalRow.label || 'সর্বমোট'}: 0.00</p>` : ''}
      </div>`;

    const wireRecordsFilterToggle = () => {
      const host = document.getElementById(tableHostId);
      if (!host) return;
      const filtersWrap = filterHtml ? panel.querySelector('.hk-records-filters-wrap') : null;
      // মোবাইল/ডেস্কটপ: সার্চ+ফিল্টার সব এক সারি স্ক্রলযোগ্য
      self.ensureToolbarOneRow(host, filtersWrap);
    };

    anchorEl.insertAdjacentElement('afterend', panel);

    const buildQueryParams = () => {
      const qp = { ...(opts.queryParams || {}) };
      const applyDatesToList = opts.applyDatesToList !== false && filters.dates;
      panel.querySelectorAll('[data-fr]').forEach(el => {
        const key = el.dataset.fr;
        if (!key) return;
        if (!applyDatesToList && (key === 'date_from' || key === 'date_to')) return;
        const v = el.value;
        if (v != null && v !== '') qp[key] = v;
        else delete qp[key];
      });
      return qp;
    };

    const buildAmountQueryParams = () => {
      const qp = buildQueryParams();
      if (filters.dates && opts.applyDatesToList === false) {
        panel.querySelectorAll('[data-fr="date_from"], [data-fr="date_to"]').forEach(el => {
          if (el.value) qp[el.dataset.fr] = el.value;
        });
      }
      return qp;
    };

    const loadSummary = async () => {
      if (!opts.summary?.api) return;
      try {
        const qp = buildAmountQueryParams();
        const q = new URLSearchParams(qp).toString();
        const url = opts.summary.api.includes('?') ? opts.summary.api : `${opts.summary.api}?${q}`;
        const d = await HK.get(url);
        (opts.summary.fields || []).forEach(f => {
          const el = document.getElementById(`${panelId}_sum_${f.id}`);
          if (!el) return;
          let val = d[f.key] ?? 0;
          if (f.format === 'money') val = Number(val).toFixed(2);
          else if (f.format === 'number') val = self.bnNum(val);
          el.textContent = val;
        });
      } catch (_) {}
    };

    const ensureTable = () => {
      if (tableMounted) return tbl;
      const mountOpts = {
        apiPath: opts.apiPath,
        columns: opts.columns || [],
        perm: opts.perm || document.body?.dataset?.page || '',
        pageSize: opts.pageSize || 25,
        actions: opts.actions !== false,
        highlightFirst: opts.highlightFirst !== false,
        onEdit: wrappedOnEdit,
        onDelete: opts.onDelete || null,
        queryParams: buildQueryParams(),
        autoLoad: false,
        empty: opts.empty || 'কোনো ডেটা নেই',
        onLoaded: (rows, data) => {
          if (opts.summary) loadSummary();
          if (opts.totalRow?.onLoaded) opts.totalRow.onLoaded(rows, data);
          if (typeof opts.onLoaded === 'function') opts.onLoaded(rows, data);
        },
        ...(opts.tableOpts || {}),
      };
      tbl = self.mountDataTable(tableHostId, {
        ...mountOpts,
        filtersInline: true,
        searchAlwaysVisible: true,
      });
      tableMounted = true;
      wireRecordsFilterToggle();
      if (typeof opts.onTableMounted === 'function') opts.onTableMounted(tbl, panel);
      return tbl;
    };

    const api = {
      panel,
      tableHostId,
      panelId,
      buildQueryParams,
      buildAmountQueryParams,
      applyFilters() {
        const t = ensureTable();
        t.state.queryParams = buildQueryParams();
        t.state.page = 1;
        t.reload();
        if (opts.summary) loadSummary();
        if (typeof opts.onFilter === 'function') opts.onFilter(t, api);
      },
      reload() {
        if (!tableMounted) {
          pendingReload = true;
          return;
        }
        pendingReload = false;
        tbl.reload();
        if (opts.summary) loadSummary();
        if (opts.totalRow?.onLoaded) opts.totalRow.onLoaded();
      },
      open() {
        if (isOpen) return;
        isOpen = true;
        panel.classList.add('is-open');
        toggleBtn.classList.add('is-active');
        toggleBtn.setAttribute('aria-expanded', 'true');
        const shouldLoad = pendingReload || !tableMounted;
        const t = ensureTable();
        t.state.queryParams = buildQueryParams();
        if (shouldLoad) {
          t.reload();
          pendingReload = false;
        }
        if (opts.summary) loadSummary();
        if (window.lucide) lucide.createIcons({ nodes: [panel] });
        window.requestAnimationFrame(() => {
          self._blurFormInputs(getFormEl(), { except: toggleBtn, recordsPanel: panel });
        });
      },
      close() {
        isOpen = false;
        panel.classList.remove('is-open');
        toggleBtn.classList.remove('is-active');
        toggleBtn.setAttribute('aria-expanded', 'false');
      },
      toggle() { return isOpen ? api.close() : api.open(); },
      isOpen: () => isOpen,
      get table() { return tbl; },
    };

    toggleBtn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      api.toggle();
    });

    const applyBtn = panel.querySelector('[data-fr-apply]');
    if (applyBtn) applyBtn.addEventListener('click', () => {
      api.applyFilters();
      const wrap = panel.querySelector('.hk-records-filters-wrap');
      const frBtn = panel.querySelector('.hk-fr-toggle');
      if (wrap && !wrap.hidden) {
        wrap.hidden = true;
        frBtn?.classList.remove('is-active');
        frBtn?.setAttribute('aria-expanded', 'false');
      }
    });

    const printBtn = panel.querySelector('[data-fr-print]');
    if (printBtn) printBtn.addEventListener('click', () => window.print());

    if (exportEnabled) {
      const exportWrap = panel.querySelector('.hk-export-wrap');
      const exportToggle = panel.querySelector('.hk-export-toggle');
      const exportMenu = panel.querySelector('.hk-export-menu');
      const closeExport = () => {
        if (!exportMenu) return;
        exportMenu.hidden = true;
        exportToggle?.setAttribute('aria-expanded', 'false');
      };
      exportToggle?.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        const open = exportMenu.hidden;
        exportMenu.hidden = !open;
        exportToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        if (window.lucide) lucide.createIcons({ nodes: [exportWrap] });
      });
      exportMenu?.querySelectorAll('[data-export]').forEach((btn) => {
        btn.addEventListener('click', async (e) => {
          e.preventDefault();
          e.stopPropagation();
          closeExport();
          const fmt = btn.getAttribute('data-export');
          await self.exportRecords(fmt, {
            apiPath: opts.apiPath,
            columns: opts.columns,
            title: opts.title || 'সকল রেকর্ড',
            fileName: opts.exportFileName || opts.perm || 'records',
            queryParams: buildQueryParams(),
          });
        });
      });
      document.addEventListener('click', (e) => {
        if (!exportWrap?.contains(e.target)) closeExport();
      });
    }

    if (filters.area) {
      HK.get('areas/?page_size=500').then(areas => {
        const sel = panel.querySelector('[data-fr="area"]');
        if (!sel) return;
        (areas.results || areas).forEach(a => {
          const o = document.createElement('option');
          o.value = a.id;
          o.textContent = a.name;
          sel.appendChild(o);
        });
      }).catch(() => {});
    }
    if (filters.category?.api) {
      HK.get(`${filters.category.api}?page_size=500`).then(cats => {
        const param = filters.category.param || 'category';
        const sel = panel.querySelector(`[data-fr="${param}"]`);
        if (!sel) return;
        (cats.results || cats).forEach(c => {
          const o = document.createElement('option');
          o.value = c.id;
          o.textContent = c.name;
          sel.appendChild(o);
        });
      }).catch(() => {});
    }
    (filters.custom || []).forEach((f) => {
      if (!f.api || f.type === 'date') return;
      const url = f.api.includes('?') ? f.api : `${f.api}?page_size=500`;
      HK.get(url).then((data) => {
        const sel = panel.querySelector(`[data-fr="${f.param}"]`);
        if (!sel) return;
        (data.results || data).forEach((item) => {
          const o = document.createElement('option');
          o.value = item.id;
          o.textContent = typeof f.mapLabel === 'function'
            ? f.mapLabel(item)
            : (item.name || String(item.id));
          sel.appendChild(o);
        });
        if (f.value != null && f.value !== '') sel.value = String(f.value);
      }).catch(() => {});
    });

    if (opts.apiPath && opts.bindSubmit !== false) {
      const saveForm = getFormEl();
      const msgEl = opts.msgEl || saveForm?.querySelector('.hk-msg') || document.getElementById('hkMsg');
      if (saveForm) {
        self._ensureFormId(saveForm);
        // ফুটার বাটন ফর্মের বাইরে চলে গেলে ভিতরে ফেরান
        const foot = actionsEl.closest('.hk-form-box')?.querySelector('.hk-actions-foot') || actionsEl;
        if (foot && !saveForm.contains(foot)) {
          saveForm.appendChild(foot);
        }
        if (foot) {
          foot.querySelectorAll('button, input[type="submit"]').forEach(btn => {
            if (btn.type === 'reset' || btn.getAttribute('type') === 'reset' || btn.tagName === 'A') return;
            btn.removeAttribute('form');
            btn.setAttribute('data-hk-save', '1');
          });
        }
        self.bindFormSave(saveForm, opts.apiPath, msgEl, {
          reloadTable: () => api.reload(),
          reset: opts.submitReset !== false,
          ...(opts.submitOpts || {}),
        });
      }
    }

    if (opts.startOpen) {
      queueMicrotask(() => api.open());
    }

    return api;
  },

  _filterGroupHtml(label, fieldsHtml) {
    if (!fieldsHtml) return '';
    const lbl = label ? `<span class="hk-filter-group-label">${this._escHtml(label)}</span>` : '';
    return `<div class="hk-filter-group">${lbl}<div class="hk-filter-group-fields">${fieldsHtml}</div></div>`;
  },

  /**
   * টেবিল টুলবারে «ফিল্টার» বাটন + কলাপসিবল ফিল্টার রো।
   * filtersWrap: .hk-records-filters-wrap (hidden by default preferred)
   */
  wireTableFilterToggle(host, filtersWrap, opts = {}) {
    if (!host || !filtersWrap) return null;
    let toolbar = host.querySelector('.hk-dt-toolbar');
    if (!toolbar) {
      let dt = host.querySelector('.hk-dt');
      if (!dt) {
        const existing = host.innerHTML;
        host.innerHTML = `<section class="hk-dt"><div class="hk-dt-toolbar"></div><div class="hk-dt-scroll" data-dt-body>${existing}</div></section>`;
        dt = host.querySelector('.hk-dt');
      } else if (!dt.querySelector('.hk-dt-toolbar')) {
        dt.insertAdjacentHTML('afterbegin', '<div class="hk-dt-toolbar"></div>');
      }
      toolbar = host.querySelector('.hk-dt-toolbar');
    }
    if (!toolbar || toolbar.dataset.frWired === '1') return null;

    const dt = host.querySelector('.hk-dt');
    const body = host.querySelector('[data-dt-body]');
    if (dt && body && filtersWrap.parentElement !== dt) {
      dt.insertBefore(filtersWrap, body);
    }

    if (!filtersWrap.classList.contains('hk-records-filters-wrap')) {
      filtersWrap.classList.add('hk-records-filters-wrap');
    }
    const bar = filtersWrap.querySelector('.hk-filter-bar');
    if (bar && !bar.classList.contains('hk-records-filters')) {
      bar.classList.add('hk-records-filters');
    }

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'hk-btn hk-btn-outline hk-btn-sm hk-fr-toggle';
    btn.setAttribute('aria-expanded', 'false');
    const wrapId = filtersWrap.id || `hkFilters_${Math.random().toString(36).slice(2, 8)}`;
    if (!filtersWrap.id) filtersWrap.id = wrapId;
    btn.setAttribute('aria-controls', wrapId);
    btn.innerHTML = '<i data-lucide="sliders-horizontal"></i><span>ফিল্টার</span>';

    let start = toolbar.querySelector('.hk-dt-toolbar-start');
    if (!start) {
      start = document.createElement('div');
      start.className = 'hk-dt-toolbar-start';
      toolbar.insertBefore(start, toolbar.firstChild);
    }
    start.appendChild(btn);

    if (opts.startHidden !== false) filtersWrap.hidden = true;

    btn.addEventListener('click', () => {
      const show = filtersWrap.hidden;
      filtersWrap.hidden = !show;
      btn.classList.toggle('is-active', show);
      btn.setAttribute('aria-expanded', String(show));
    });

    toolbar.dataset.frWired = '1';
    if (window.lucide) lucide.createIcons({ nodes: [btn] });
    return btn;
  },

  /**
   * সার্চ + পেজসাইজ + ফিল্টার সব এক হরিজন্টাল স্ক্রল সারিতে।
   */
  ensureToolbarOneRow(host, filtersWrap = null) {
    if (!host) return null;
    const toolbar = host.querySelector('.hk-dt-toolbar');
    if (!toolbar) return null;

    toolbar.classList.add('hk-dt-toolbar-flat', 'hk-dt-toolbar-scroll');
    toolbar.querySelector('.hk-search-toggle')?.remove();
    toolbar.querySelector('.hk-fr-toggle')?.remove();

    const searchWrap = toolbar.querySelector('.hk-dt-search-wrap');
    if (searchWrap) searchWrap.hidden = false;

    let pagesizeWrap = toolbar.querySelector('.hk-dt-pagesize-wrap');
    const existingRow = toolbar.querySelector('.hk-dt-toolbar-row');

    const row = document.createElement('div');
    row.className = 'hk-dt-toolbar-row hk-dt-toolbar-one-row';

    if (searchWrap) row.appendChild(searchWrap);
    if (pagesizeWrap) {
      pagesizeWrap.classList.add('hk-dt-pagesize-compact');
      row.appendChild(pagesizeWrap);
    } else if (existingRow) {
      pagesizeWrap = existingRow.querySelector('.hk-dt-pagesize-wrap');
      if (pagesizeWrap) {
        pagesizeWrap.classList.add('hk-dt-pagesize-compact');
        row.appendChild(pagesizeWrap);
      }
    }

    // toolbar-start এর ভিতরের বাকি আইটেম
    toolbar.querySelectorAll('.hk-dt-toolbar-start > *').forEach((el) => {
      if (!row.contains(el)) row.appendChild(el);
    });

    if (filtersWrap) {
      const bar = filtersWrap.querySelector('.hk-filter-bar') || filtersWrap;
      bar.classList.add('hk-dt-inline-filters');
      const groups = [...bar.querySelectorAll(':scope > .hk-filter-group')];
      const actions = bar.querySelector(':scope > .hk-filter-actions');
      const fields = bar.querySelector(':scope > .hk-dt-filters-fields');
      const btns = bar.querySelector(':scope > .hk-dt-filters-btns');
      const beforeEls = [...bar.querySelectorAll(':scope > [data-toolbar-end="before"], :scope > [data-toolbar-start]')];
      const afterEls = [...bar.querySelectorAll(':scope > [data-toolbar-end="after"]')];

      beforeEls.forEach((el) => row.appendChild(el));
      if (fields) row.appendChild(fields);
      else if (groups.length) groups.forEach((g) => row.appendChild(g));
      else {
        /* পুরনো flat ফিল্টার মার্কআপ — loose কন্ট্রোলগুলো টুলবারে তুলুন */
        const loose = document.createElement('div');
        loose.className = 'hk-dt-filters-fields';
        [...bar.children].forEach((el) => {
          if (
            el === actions || el === btns
            || el.hasAttribute('data-toolbar-start')
            || el.hasAttribute('data-toolbar-end')
            || el.classList.contains('hk-report-summary')
          ) return;
          if (el.matches('button, a.hk-btn') && !el.classList.contains('hk-filter-input')) {
            return;
          }
          loose.appendChild(el);
        });
        if (loose.children.length) row.appendChild(loose);
        const looseBtns = document.createElement('div');
        looseBtns.className = 'hk-dt-filters-btns';
        [...bar.querySelectorAll(':scope > button, :scope > a.hk-btn')].forEach((el) => {
          if (el.hasAttribute('data-toolbar-start') || el.hasAttribute('data-toolbar-end')) return;
          looseBtns.appendChild(el);
        });
        if (looseBtns.children.length && !btns && !actions) row.appendChild(looseBtns);
      }
      if (btns) row.appendChild(btns);
      else if (actions) {
        actions.classList.add('hk-dt-filters-btns');
        row.appendChild(actions);
      }
      afterEls.forEach((el) => row.appendChild(el));
      if (filtersWrap.parentElement && filtersWrap !== bar) filtersWrap.remove();
    }

    toolbar.innerHTML = '';
    toolbar.appendChild(row);
    toolbar.dataset.frInline = '1';
    if (window.lucide) lucide.createIcons({ nodes: [toolbar] });
    return row;
  },

  /**
   * ফিল্টার অপশন টুলবারে ইনলাইন — সবসময় দৃশ্যমান, কলাপ্স বাটন নেই।
   */
  wireInlineTableFilters(host, filtersWrap) {
    return this.ensureToolbarOneRow(host, filtersWrap);
  },

  /** টেবিল টুলবারে «অনুসন্ধান» বাটন — ক্লিক করলে সার্চ ইনপুট দেখায় */
  wireTableSearchToggle(host, opts = {}) {
    if (!host) return null;
    const toolbar = host.querySelector('.hk-dt-toolbar');
    const searchWrap = host.querySelector('.hk-dt-search-wrap');
    const searchEl = host.querySelector('.hk-dt-search');
    const toggleBtn = host.querySelector('.hk-search-toggle');
    if (!toolbar || !searchWrap || !searchEl || !toggleBtn || toolbar.dataset.searchWired === '1') return null;

    if (opts.startHidden !== false) searchWrap.hidden = true;

    const wrapId = searchWrap.id || `hkSearch_${Math.random().toString(36).slice(2, 8)}`;
    if (!searchWrap.id) searchWrap.id = wrapId;
    toggleBtn.setAttribute('aria-controls', wrapId);

    toggleBtn.addEventListener('click', () => {
      const show = searchWrap.hidden;
      searchWrap.hidden = !show;
      toggleBtn.classList.toggle('is-active', show);
      toggleBtn.setAttribute('aria-expanded', String(show));
      if (show) window.setTimeout(() => searchEl.focus(), 50);
    });

    toolbar.dataset.searchWired = '1';
    if (window.lucide) lucide.createIcons({ nodes: [toggleBtn] });
    return toggleBtn;
  },

  /** ui/index.html Basic Table + search + pagination + permission-gated actions */
  mountDataTable(hostId, opts = {}) {
    const host = document.getElementById(hostId);
    if (!host) return null;

    const state = {
      apiPath: opts.apiPath || '',
      columns: opts.columns || [],
      page: 1,
      pageSize: opts.pageSize || 25,
      search: '',
      total: 0,
      perm: opts.perm || document.body?.dataset?.page || '',
      title: opts.title || '',
      empty: opts.empty || 'কোনো ডেটা নেই',
      highlightFirst: opts.highlightFirst !== false,
      actions: opts.actions !== false,
      allowDelete: opts.allowDelete !== false,
      editLabel: opts.editLabel || '',
      onEdit: opts.onEdit || null,
      onDelete: opts.onDelete || null,
      queryParams: opts.queryParams || {},
      onLoaded: opts.onLoaded || null,
    };

    host.className = 'hk-dt-host';
    const flatToolbar = opts.filtersInline && opts.searchAlwaysVisible;
    const searchToggleHtml = flatToolbar ? '' : `
            <button type="button" class="hk-btn hk-btn-outline hk-btn-sm hk-search-toggle" aria-expanded="false">
              <i data-lucide="search"></i><span>অনুসন্ধান</span>
            </button>`;
    const searchWrapAttr = flatToolbar || opts.searchAlwaysVisible ? '' : ' hidden';
    host.innerHTML = `
      <section class="hk-dt">
        <div class="hk-dt-toolbar${flatToolbar ? ' hk-dt-toolbar-flat' : ''}">
          <div class="hk-dt-toolbar-start">${searchToggleHtml}
            <div class="hk-dt-search-wrap"${searchWrapAttr}>
              <input type="search" class="hk-dt-search" placeholder="খুঁজুন…" autocomplete="off" />
            </div>
          </div>
          <div class="hk-dt-pagesize-wrap">
            <select class="hk-dt-pagesize" aria-label="প্রতি পৃষ্ঠায় এন্ট্রি">
              <option value="10">10</option>
              <option value="25" selected>25</option>
              <option value="50">50</option>
              <option value="100">100</option>
            </select>
            <span class="hk-dt-pagesize-hint">টা এন্ট্রি দেখাও</span>
          </div>
        </div>
        <div class="hk-dt-scroll" data-dt-body><p class="hk-dt-empty">লোড হচ্ছে…</p></div>
        <div class="hk-dt-footer">
          <span class="hk-dt-info"></span>
          <nav class="hk-dt-pager" aria-label="Pagination"></nav>
        </div>
      </section>`;

    const searchEl = host.querySelector('.hk-dt-search');
    const sizeEl = host.querySelector('.hk-dt-pagesize');
    if (sizeEl) {
      const ps = String(state.pageSize);
      [...sizeEl.options].forEach(o => { o.selected = o.value === ps; });
    }
    let searchTimer;

    const reload = () => this._fetchDataTable(hostId, state);
    const searchToggle = host.querySelector('.hk-search-toggle');
    const searchWrap = host.querySelector('.hk-dt-search-wrap');
    if (opts.searchAlwaysVisible) {
      if (searchWrap) searchWrap.hidden = false;
      if (searchToggle) searchToggle.hidden = true;
      if (opts.searchPlaceholder) searchEl.placeholder = opts.searchPlaceholder;
    } else {
      this.wireTableSearchToggle(host, { startHidden: opts.searchStartOpen === true ? false : true });
    }
    searchEl.addEventListener('input', () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => { state.search = searchEl.value.trim(); state.page = 1; reload(); }, 350);
    });
    sizeEl.addEventListener('change', () => { state.pageSize = Number(sizeEl.value); state.page = 1; reload(); });

    let filtersWrap = null;
    if (opts.filtersEl) {
      filtersWrap = typeof opts.filtersEl === 'string'
        ? document.querySelector(opts.filtersEl)
        : opts.filtersEl;
    } else if (opts.filtersHtml) {
      filtersWrap = document.createElement('div');
      filtersWrap.className = 'hk-records-filters-wrap';
      filtersWrap.hidden = true;
      filtersWrap.innerHTML = `<div class="hk-filter-bar hk-records-filters">${opts.filtersHtml}</div>`;
    }
    if (filtersWrap) {
      if (opts.filtersInline) {
        this.wireInlineTableFilters(host, filtersWrap);
      } else {
        this.wireTableFilterToggle(host, filtersWrap, { startHidden: opts.filtersStartOpen !== true });
      }
    } else if (opts.filtersInline || opts.searchAlwaysVisible) {
      /* ফিল্টার না থাকলেও সার্চ+এন্ট্রি এক সারিতে */
      this.ensureToolbarOneRow(host);
    }

    this._tables[hostId] = { state, reload };
    if (opts.autoLoad !== false) reload();
    return { reload, state };
  },

  async _fetchDataTable(hostId, state) {
    const host = document.getElementById(hostId);
    if (!host || !HK.auth.isLoggedIn()) return;
    const bodyEl = host.querySelector('[data-dt-body]');
    const infoEl = host.querySelector('.hk-dt-info');
    const pagerEl = host.querySelector('.hk-dt-pager');

    let url = `${state.apiPath}?page=${state.page}&page_size=${state.pageSize}`;
    if (state.search) url += `&search=${encodeURIComponent(state.search)}`;
    Object.entries(state.queryParams || {}).forEach(([k, v]) => {
      if (v != null && v !== '') url += `&${encodeURIComponent(k)}=${encodeURIComponent(v)}`;
    });

    try {
      await HK.perms.ensure();
      const data = await HK.get(url);
      const rows = data.results || data;
      state.total = data.count ?? rows.length;
      this._renderDataTableBody(bodyEl, rows, state, hostId);
      this._renderDataTablePager(pagerEl, infoEl, state, hostId);
      if (typeof state.onLoaded === 'function') state.onLoaded(rows, data);
      if (window.lucide) lucide.createIcons();
    } catch (e) {
      bodyEl.innerHTML = `<p class="hk-dt-empty hk-msg err" style="margin:1rem">${e.message}</p>`;
    }
  },

  _renderDataTableBody(el, rows, state, hostId) {
    if (!rows.length) {
      el.innerHTML = `<p class="hk-dt-empty">${state.empty}</p>`;
      return;
    }

    const canEdit = state.actions && (state.onEdit || HK.perms.can(state.perm, 'edit'));
    const canDelete = state.actions && state.allowDelete !== false && HK.perms.can(state.perm, 'delete');
    const showActions = canEdit || canDelete;

    let html = '<table class="hk-dt-table"><thead><tr>';
    state.columns.forEach(c => { html += `<th>${c.label}</th>`; });
    if (showActions) html += '<th style="text-align:right">অ্যাকশন</th>';
    html += '</tr></thead><tbody>';

    rows.forEach((row, i) => {
      html += `<tr class="${i === 0 && state.highlightFirst ? 'hk-row-hi' : ''}">`;
      state.columns.forEach(c => {
        let v = row[c.key] ?? '';
        if (c.render) v = c.render(row);
        else if (c.key === 'status' || c.type === 'status') v = this.fmtStatus(row[c.key]);
        html += `<td data-label="${this._escHtml(c.label)}"><span class="hk-dt-cell-val">${v}</span></td>`;
      });
      if (showActions) {
        html += `<td class="hk-dt-actions-cell" data-label="অ্যাকশন"><div class="hk-dt-actions">`;
        if (canEdit) html += `<button type="button" class="hk-dt-btn hk-dt-btn-edit" data-act="edit" data-id="${row.id}">${state.editLabel || 'সম্পাদনা'}</button>`;
        if (canDelete) html += `<button type="button" class="hk-dt-btn hk-dt-btn-del" data-act="del" data-id="${row.id}">মুছুন</button>`;
        html += '</div></td>';
      }
      html += '</tr>';
    });
    html += '</tbody></table>';
    el.innerHTML = html;

    el.querySelectorAll('[data-act]').forEach(btn => {
      btn.addEventListener('click', async () => {
        const id = btn.dataset.id;
        if (btn.dataset.act === 'del') {
          if (!confirm('মুছে ফেলতে চান?')) return;
          try {
            await HK.delete(`${state.apiPath}${id}/`);
            HKPage._tables[hostId]?.reload?.();
          } catch (ex) { alert(ex.message); }
        } else if (state.onEdit) {
          state.onEdit(id);
        }
      });
    });
  },

  _renderDataTablePager(pagerEl, infoEl, state, hostId) {
    const total = state.total;
    const start = total ? (state.page - 1) * state.pageSize + 1 : 0;
    const end = Math.min(state.page * state.pageSize, total);
    const pages = Math.max(1, Math.ceil(total / state.pageSize));

    infoEl.textContent = total
      ? `${this.bnNum(total)} টা এন্ট্রির মধ্যে ${this.bnNum(start)} থেকে ${this.bnNum(end)} পর্যন্ত দেখানো হচ্ছে`
      : 'কোনো এন্ট্রি নেই';

    let html = `<button type="button" class="hk-dt-page" data-p="prev" ${state.page <= 1 ? 'disabled' : ''}>আগেরটা</button>`;
    const window = 5;
    let from = Math.max(1, state.page - 2);
    let to = Math.min(pages, from + window - 1);
    from = Math.max(1, to - window + 1);
    for (let p = from; p <= to; p++) {
      html += `<button type="button" class="hk-dt-page${p === state.page ? ' active' : ''}" data-p="${p}">${this.bnNum(p)}</button>`;
    }
    html += `<button type="button" class="hk-dt-page" data-p="next" ${state.page >= pages ? 'disabled' : ''}>পরবর্তীটা</button>`;
    pagerEl.innerHTML = html;

    pagerEl.querySelectorAll('.hk-dt-page').forEach(btn => {
      btn.addEventListener('click', () => {
        const p = btn.dataset.p;
        if (p === 'prev' && state.page > 1) state.page--;
        else if (p === 'next' && state.page < pages) state.page++;
        else if (p !== 'prev' && p !== 'next') state.page = Number(p);
        const entry = this._tables[hostId];
        if (entry?.localMode && entry.applyPage) entry.applyPage();
        else this._fetchDataTable(hostId, state);
      });
    });
  },

  /** Custom API / static rows — same toolbar, search, filter, pagination */
  mountLocalDataTable(hostId, opts = {}) {
    const host = document.getElementById(hostId);
    if (!host) return null;

    const tbl = this.mountDataTable(hostId, {
      columns: opts.columns || [],
      pageSize: opts.pageSize || 25,
      empty: opts.empty || 'কোনো ডেটা নেই',
      filtersEl: opts.filtersEl,
      filtersStartOpen: opts.filtersStartOpen,
      filtersInline: opts.filtersInline,
      searchAlwaysVisible: opts.searchAlwaysVisible,
      searchPlaceholder: opts.searchPlaceholder,
      perm: opts.perm || document.body?.dataset?.page || '',
      actions: false,
      autoLoad: false,
      apiPath: '_local',
      highlightFirst: opts.highlightFirst !== false,
      queryParams: opts.queryParams || {},
    });
    const state = tbl.state;
    let allRows = [];

    const applyPage = () => {
      const search = (state.search || '').trim().toLowerCase();
      const filtered = !search
        ? [...allRows]
        : allRows.filter((row) => state.columns.some((c) => {
          let text = '';
          if (c.render) {
            const el = document.createElement('div');
            el.innerHTML = String(c.render(row));
            text = el.textContent || '';
          } else {
            text = String(row[c.key] ?? '');
          }
          return text.toLowerCase().includes(search);
        }));
      state.total = filtered.length;
      const start = (state.page - 1) * state.pageSize;
      const pageRows = filtered.slice(start, start + state.pageSize);
      this._renderDataTableBody(host.querySelector('[data-dt-body]'), pageRows, state, hostId);
      this._renderDataTablePager(
        host.querySelector('.hk-dt-pager'),
        host.querySelector('.hk-dt-info'),
        state,
        hostId,
      );
      if (typeof opts.onLoaded === 'function') opts.onLoaded(filtered, { rows: allRows });
      if (window.lucide) lucide.createIcons();
    };

    const reload = async () => {
      const bodyEl = host.querySelector('[data-dt-body]');
      if (!bodyEl || typeof opts.fetchRows !== 'function') {
        applyPage();
        return;
      }
      bodyEl.innerHTML = '<p class="hk-dt-empty">লোড হচ্ছে…</p>';
      try {
        await HK.perms.ensure();
        const data = await opts.fetchRows(state.queryParams || {});
        if (Array.isArray(data)) allRows = data;
        else {
          allRows = data.rows || [];
          if (typeof opts.onSummary === 'function') opts.onSummary(data);
        }
        state.page = 1;
        applyPage();
      } catch (e) {
        bodyEl.innerHTML = `<p class="hk-dt-empty hk-msg err" style="margin:1rem">${e.message}</p>`;
      }
    };

    const entry = this._tables[hostId];
    if (entry) {
      entry.localMode = true;
      entry.applyPage = applyPage;
      entry.reload = reload;
    }

    const searchEl = host.querySelector('.hk-dt-search');
    const sizeEl = host.querySelector('.hk-dt-pagesize');
    if (searchEl) {
      const freshSearch = searchEl.cloneNode(true);
      searchEl.replaceWith(freshSearch);
      let searchTimer;
      freshSearch.addEventListener('input', () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
          state.search = freshSearch.value.trim();
          state.page = 1;
          applyPage();
        }, 350);
      });
    }
    if (sizeEl) {
      sizeEl.onchange = () => {
        state.pageSize = Number(sizeEl.value);
        state.page = 1;
        applyPage();
      };
    }

    tbl.reload = reload;
    if (opts.autoLoad !== false) reload();
    return { reload, state, applyPage };
  },

  /** backward compatible */
  loadTable(apiPath, elId, columns, opts = {}) {
    return this.mountDataTable(elId, { apiPath, columns, ...opts });
  },

  /** ui/ directory-style entity cards (profile / shop / plan) with delegated actions */
  mountEntityCards(hostId, opts = {}) {
    const host = document.getElementById(hostId);
    if (!host) return null;

    const state = {
      apiPath: opts.apiPath || '',
      mapItem: opts.mapItem || null,
      onAction: opts.onAction || null,
      empty: opts.empty || 'কোনো ডেটা নেই',
      pageSize: opts.pageSize || 100,
      queryParams: opts.queryParams || {},
      search: '',
      searchParam: opts.searchParam || 'search',
      rows: [],
      toolbar: opts.toolbar !== false,
    };

    host.classList.add('hk-entity-host');
    host.innerHTML = `
      ${state.toolbar ? `<div class="hk-entity-toolbar">
        <div class="hk-entity-search-wrap">
          <label class="hk-entity-search-label" for="hk-entity-search-${hostId}">অনুসন্ধান</label>
          <input type="search" id="hk-entity-search-${hostId}" class="hk-entity-search" placeholder="নাম, মোবাইল, কোড…" />
        </div>
        <button type="button" class="hk-btn hk-btn-blue hk-entity-refresh">Apply</button>
      </div>` : ''}
      <div class="hk-plan-grid hk-entity-grid" data-entity-grid></div>`;

    const grid = host.querySelector('[data-entity-grid]');
    const searchEl = host.querySelector('.hk-entity-search');
    let searchTimer;

    const initials = (name) => {
      const t = String(name || '—').trim();
      return (t.slice(0, 2) || '—').toUpperCase();
    };

    const escapeHtml = (s) => String(s ?? '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

    const render = (rows) => {
      state.rows = rows || [];
      if (!state.rows.length) {
        grid.innerHTML = `<p class="hk-form-hint" style="margin:0;grid-column:1/-1">${escapeHtml(state.empty)}</p>`;
        return;
      }
      grid.innerHTML = state.rows.map((row) => {
        const item = state.mapItem ? state.mapItem(row) : row;
        if (!item) return '';
        const id = item.id ?? row.id;
        const active = item.badgeOn !== false && item.inactive !== true;
        const avatarHtml = item.avatarUrl
          ? `<img class="hk-plan-avatar hk-plan-avatar-img" src="${escapeHtml(item.avatarUrl)}" alt="" width="64" height="64">`
          : `<div class="hk-plan-avatar" aria-hidden="true">${escapeHtml(item.avatar || initials(item.title))}</div>`;
        const actions = (item.actions || []).map(a => `
          <li><button type="button" class="hk-plan-act${a.danger ? ' is-danger' : ''}" data-entity-action="${escapeHtml(a.key)}" data-id="${escapeHtml(id)}">
            ${a.icon ? `<i data-lucide="${escapeHtml(a.icon)}"></i>` : ''}${escapeHtml(a.label)}
          </button></li>`).join('');
        const stats = (item.stats || []).slice(0, 3).map(s => `
          <div>
            <p class="hk-plan-stat-label">${escapeHtml(s.label)}</p>
            <p class="hk-plan-stat-val${s.accent || s.price ? ' is-accent' : ''}">${escapeHtml(s.value)}</p>
          </div>`).join('');
        const cta = item.cta
          ? `<button type="button" class="hk-plan-card-cta" data-entity-action="${escapeHtml(item.cta.key || 'edit')}" data-id="${escapeHtml(id)}">${escapeHtml(item.cta.label || 'View Profile')}</button>`
          : '';
        return `
        <article class="hk-plan-card hk-entity-card${!active ? ' is-inactive' : ''}" data-id="${escapeHtml(id)}">
          <div class="hk-plan-card-top">
            ${avatarHtml}
            <div class="hk-plan-card-head">
              <div class="hk-plan-card-title-row">
                <h3 class="hk-plan-card-name">${escapeHtml(item.title || '—')}</h3>
                ${item.meta ? `<span class="hk-plan-card-billing">${escapeHtml(item.meta)}</span>` : ''}
              </div>
              ${item.subtitle ? `<p class="hk-plan-card-sub">${escapeHtml(item.subtitle)}</p>` : ''}
              ${item.badge ? `<span class="hk-plan-badge ${active ? 'is-on' : 'is-off'}">${escapeHtml(item.badge)}</span>` : ''}
            </div>
          </div>
          ${actions ? `<ul class="hk-plan-card-actions">${actions}</ul>` : ''}
          ${item.desc ? `<p class="hk-plan-card-desc">${escapeHtml(item.desc)}</p>` : '<p class="hk-plan-card-desc" style="opacity:0;margin:0.75rem 0 0;min-height:1.25rem" aria-hidden="true">&nbsp;</p>'}
          ${cta}
          ${stats ? `<div class="hk-plan-card-stats">${stats}</div>` : ''}
        </article>`;
      }).join('');
      if (window.lucide) lucide.createIcons();
    };

    const reload = async () => {
      if (!state.apiPath) { render([]); return; }
      grid.innerHTML = '<p class="hk-form-hint" style="margin:0;grid-column:1/-1">লোড হচ্ছে…</p>';
      try {
        let url = `${state.apiPath}${state.apiPath.includes('?') ? '&' : '?'}page_size=${state.pageSize}`;
        if (state.search) {
          url += `&${encodeURIComponent(state.searchParam)}=${encodeURIComponent(state.search)}`;
        }
        Object.entries(state.queryParams || {}).forEach(([k, v]) => {
          if (v != null && v !== '') url += `&${encodeURIComponent(k)}=${encodeURIComponent(v)}`;
        });
        const data = await HK.get(url.replace(/\?&/, '?'));
        const rows = Array.isArray(data) ? data : (data.results || []);
        render(rows);
        if (typeof opts.onLoaded === 'function') opts.onLoaded(rows);
      } catch (e) {
        grid.innerHTML = `<p class="hk-msg err" style="margin:0;grid-column:1/-1">${escapeHtml(e.message)}</p>`;
      }
    };

    // Event delegation — Edit/actions always work after re-render
    grid.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-entity-action]');
      if (!btn) return;
      e.preventDefault();
      e.stopPropagation();
      const key = btn.getAttribute('data-entity-action');
      const id = btn.getAttribute('data-id');
      const row = state.rows.find(r => String(r.id) === String(id));
      if (typeof state.onAction === 'function') state.onAction(key, id, row, e);
    });

    if (searchEl) {
      searchEl.addEventListener('input', () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
          state.search = searchEl.value.trim();
          reload();
        }, 350);
      });
    }
    const refreshBtn = host.querySelector('.hk-entity-refresh');
    if (refreshBtn) refreshBtn.addEventListener('click', () => reload());

    const api = {
      reload,
      state,
      setQueryParams(qp) { state.queryParams = qp || {}; return api; },
      render,
    };
    this._tables = this._tables || {};
    this._tables[hostId] = api;
    if (opts.autoLoad !== false) reload();
    return api;
  },

  isMobileUi() {
    return window.matchMedia('(max-width: 1023px)').matches;
  },

  _ensureAcSheet() {
    if (document.getElementById('hk-ac-sheet-root')) return;
    const root = document.createElement('div');
    root.id = 'hk-ac-sheet-root';
    root.hidden = true;
    root.innerHTML = `
      <div class="hk-ac-sheet-backdrop" id="hk-ac-sheet-backdrop"></div>
      <div class="hk-ac-sheet" role="dialog" aria-label="নির্বাচন">
        <div class="hk-ac-sheet-handle" aria-hidden="true"></div>
        <p class="hk-ac-sheet-title" id="hk-ac-sheet-title">নির্বাচন করুন</p>
        <input type="search" class="hk-ac-sheet-search" id="hk-ac-sheet-search" placeholder="খুঁজুন…" autocomplete="off" />
        <div class="hk-ac-sheet-list" id="hk-ac-sheet-list"></div>
        <div class="hk-ac-sheet-footer" id="hk-ac-sheet-footer" hidden></div>
      </div>`;
    document.body.appendChild(root);
    const close = () => {
      root.hidden = true;
      document.body.style.overflow = '';
      HKPage._acSheetActive = null;
    };
    root.querySelector('#hk-ac-sheet-backdrop').addEventListener('click', close);
    const search = root.querySelector('#hk-ac-sheet-search');
    search.addEventListener('input', () => {
      if (HKPage._acSheetActive) HKPage._acSheetActive.renderSheet(search.value);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !root.hidden) close();
    });
  },

  /** <select> → searchable autocomplete; mobile = bottom sheet, desktop = fixed dropdown */
  mountAutocompleteSelect(selectEl, opts = {}) {
    if (!selectEl) return null;
    if (selectEl._hkAcApi) return selectEl._hkAcApi;

    const placeholder = opts.placeholder || 'খুঁজুন…';
    const sheetTitle = opts.sheetTitle || placeholder;
    const maxItems = opts.maxItems || 20;
    const emptyText = opts.emptyText || 'কিছু পাওয়া যায়নি';
    const picker = opts.picker || 'auto';
    const newItemHref = opts.newItemHref || '';
    const newItemLabel = opts.newItemLabel || '+ নতুন যোগ করুন';
    const useSheet = () => picker === 'sheet' || (picker === 'auto' && this.isMobileUi());

    this._ensureAcSheet();

    const wrap = document.createElement('div');
    wrap.className = 'hk-ac';
    selectEl.classList.add('hk-ac-native');
    selectEl.parentNode.insertBefore(wrap, selectEl);
    wrap.appendChild(selectEl);

    const input = document.createElement('input');
    input.type = 'text';
    input.className = 'hk-ac-input';
    input.placeholder = placeholder;
    input.autocomplete = 'off';
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-expanded', 'false');
    wrap.insertBefore(input, selectEl);

    const panel = document.createElement('div');
    panel.className = 'hk-ac-panel';
    panel.hidden = true;
    wrap.insertBefore(panel, selectEl);

    let items = [];
    let panelOpen = false;

    function readItems() {
      items = Array.from(selectEl.options)
        .filter((o) => o.value !== '')
        .map((o) => ({
          value: o.value,
          label: o.textContent.trim(),
          search: o.textContent.trim().toLowerCase(),
        }));
    }

    function filteredItems(q) {
      const query = (q || '').trim().toLowerCase();
      return (query ? items.filter((i) => i.search.includes(query)) : items).slice(0, maxItems);
    }

    function setValue(val, label, opts = {}) {
      const nextVal = val || '';
      const nextLabel = label || (nextVal ? (items.find((i) => i.value === String(nextVal))?.label || '') : '');
      const same = String(selectEl.value) === String(nextVal) && input.value === nextLabel;
      selectEl.value = nextVal;
      input.value = nextLabel;
      closePanel();
      closeSheet();
      if (!opts.silent && !same) {
        selectEl.dispatchEvent(new Event('change', { bubbles: true }));
      }
    }

    function fillList(host, list, onPick) {
      host.innerHTML = '';
      if (!list.length) {
        const empty = document.createElement('div');
        empty.className = 'hk-ac-empty';
        empty.textContent = emptyText;
        host.appendChild(empty);
        return;
      }
      list.forEach((it) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'hk-ac-item';
        btn.textContent = it.label;
        btn.addEventListener('click', () => onPick(it));
        host.appendChild(btn);
      });
    }

    function positionPanel() {
      const rect = input.getBoundingClientRect();
      const width = Math.min(Math.max(rect.width, 220), window.innerWidth - 16);
      let left = Math.min(Math.max(8, rect.left), window.innerWidth - width - 8);
      panel.style.position = 'fixed';
      panel.style.left = `${left}px`;
      panel.style.width = `${width}px`;
      panel.style.right = 'auto';
      panel.style.zIndex = '80';
      const below = window.innerHeight - rect.bottom;
      if (below < 180 && rect.top > below) {
        panel.style.top = 'auto';
        panel.style.bottom = `${window.innerHeight - rect.top + 4}px`;
      } else {
        panel.style.top = `${rect.bottom + 4}px`;
        panel.style.bottom = 'auto';
      }
    }

    function openPanel(q) {
      if (useSheet()) return openSheet(q);
      readItems();
      if (!panel.parentElement || panel.parentElement !== document.body) {
        document.body.appendChild(panel);
      }
      fillList(panel, filteredItems(q), (it) => setValue(it.value, it.label));
      panel.hidden = false;
      panelOpen = true;
      input.setAttribute('aria-expanded', 'true');
      positionPanel();
    }

    function closePanel() {
      panel.hidden = true;
      panelOpen = false;
      input.setAttribute('aria-expanded', 'false');
      if (panel.parentElement === document.body) wrap.appendChild(panel);
    }

    function openSheet(q) {
      readItems();
      const root = document.getElementById('hk-ac-sheet-root');
      const search = document.getElementById('hk-ac-sheet-search');
      const title = document.getElementById('hk-ac-sheet-title');
      const list = document.getElementById('hk-ac-sheet-list');
      const footer = document.getElementById('hk-ac-sheet-footer');
      if (!root || !search || !list) return;
      title.textContent = sheetTitle;
      search.value = q || input.value || '';
      if (footer) {
        if (newItemHref) {
          footer.hidden = false;
          footer.innerHTML = `<a href="${newItemHref}" class="hk-btn hk-btn-blue hk-btn-sm hk-ac-sheet-new">${newItemLabel}</a>`;
        } else {
          footer.hidden = true;
          footer.innerHTML = '';
        }
      }
      api.renderSheet = (query) => {
        fillList(list, filteredItems(query), (it) => setValue(it.value, it.label));
      };
      api.renderSheet(search.value);
      HKPage._acSheetActive = api;
      root.hidden = false;
      document.body.style.overflow = 'hidden';
      window.setTimeout(() => search.focus(), 50);
    }

    function closeSheet() {
      const root = document.getElementById('hk-ac-sheet-root');
      if (root) root.hidden = true;
      if (HKPage._acSheetActive === api) {
        HKPage._acSheetActive = null;
        document.body.style.overflow = '';
      }
    }

    input.addEventListener('focus', () => openPanel(input.value));
    input.addEventListener('click', () => {
      if (useSheet()) openSheet(input.value);
      else if (!panelOpen) openPanel(input.value);
    });
    input.addEventListener('input', () => {
      selectEl.value = '';
      if (useSheet()) {
        openSheet(input.value);
      } else {
        readItems();
        fillList(panel, filteredItems(input.value), (it) => setValue(it.value, it.label));
        if (!panelOpen) openPanel(input.value);
        else positionPanel();
      }
    });
    input.addEventListener('blur', () => {
      if (!useSheet()) window.setTimeout(closePanel, 160);
    });
    panel.addEventListener('mousedown', (e) => e.preventDefault());

    const onDocClick = (e) => {
      if (!wrap.contains(e.target) && !panel.contains(e.target)) closePanel();
    };
    document.addEventListener('click', onDocClick);
    const onReflow = () => { if (panelOpen) positionPanel(); };
    window.addEventListener('resize', onReflow);
    window.addEventListener('scroll', onReflow, true);

    readItems();
    const initOpt = selectEl.selectedOptions[0];
    if (initOpt && initOpt.value) input.value = initOpt.textContent.trim();

    const api = {
      renderSheet() {},
      refresh() {
        readItems();
        const opt = selectEl.selectedOptions[0];
        input.value = opt && opt.value ? opt.textContent.trim() : '';
      },
      setValue(val, label, opts) {
        readItems();
        setValue(val, label, opts);
      },
      clear(opts) {
        setValue('', '', opts);
      },
      destroy() {
        document.removeEventListener('click', onDocClick);
        window.removeEventListener('resize', onReflow);
        window.removeEventListener('scroll', onReflow, true);
      },
    };
    selectEl._hkAcApi = api;
    return api;
  },

  /** Commit typed autocomplete label to hidden <select> before submit. */
  commitAutocompleteSelect(selectEl) {
    if (!selectEl) return false;
    if (selectEl.value) return true;
    const input = selectEl.closest('.hk-ac')?.querySelector('.hk-ac-input');
    const label = (input?.value || '').trim();
    if (!label) return false;
    const options = Array.from(selectEl.options).filter((o) => o.value);
    const q = label.toLowerCase();
    let hit = options.find((o) => o.textContent.trim() === label)
      || options.find((o) => o.textContent.trim().toLowerCase() === q);
    if (!hit) {
      const partial = options.filter((o) => {
        const t = o.textContent.trim().toLowerCase();
        const name = t.split('—')[0].trim();
        return t.includes(q) || name.includes(q) || q.includes(name);
      });
      if (partial.length === 1) hit = partial[0];
      else if (partial.length > 1) {
        hit = partial.find((o) => o.textContent.trim().toLowerCase().startsWith(q)) || partial[0];
      }
    }
    if (hit) {
      this.setAutocompleteSelectValue(selectEl, hit.value, hit.textContent.trim(), { silent: true });
      return true;
    }
    return false;
  },

  /** Set native <select> + visible autocomplete input (works even if _hkAcApi.setValue is missing). */
  setAutocompleteSelectValue(selectEl, value, label, opts = {}) {
    if (!selectEl) return;
    const val = value != null && value !== '' ? String(value) : '';
    const lbl = (label || '').trim();
    if (selectEl._hkAcApi?.setValue) {
      selectEl._hkAcApi.setValue(val, lbl, opts);
      return;
    }
    const same = String(selectEl.value) === val;
    selectEl.value = val;
    const input = selectEl.closest('.hk-ac')?.querySelector('.hk-ac-input');
    if (input) {
      input.value = lbl || selectEl.selectedOptions[0]?.textContent?.trim() || '';
    }
    if (!opts.silent && !same) {
      selectEl.dispatchEvent(new Event('change', { bubbles: true }));
    }
  },

  /**
   * Line formset — table rows (desk). Mobile cards optional.
   * mobHost না থাকলে / opts.tableOnly=true হলে সব স্ক্রিনে একই টেবিল।
   */
  createDualLineFormset(opts = {}) {
    const deskBody = opts.deskBody instanceof HTMLElement ? opts.deskBody : document.querySelector(opts.deskBody);
    const mobHost = opts.mobHost instanceof HTMLElement ? opts.mobHost : (opts.mobHost ? document.querySelector(opts.mobHost) : null);
    if (!deskBody) return null;
    const tableOnly = opts.tableOnly === true || !mobHost || !opts.renderMob;

    const bp = opts.breakpoint || 1024;
    const mq = window.matchMedia(`(min-width: ${bp}px)`);
    const rows = [];

    function isDesk() {
      return tableOnly ? true : mq.matches;
    }

    function syncControls(fromRoot, toRoot) {
      if (!fromRoot || !toRoot) return;
      fromRoot.querySelectorAll('input, select, textarea').forEach((fromEl) => {
        if (fromEl.type === 'file') return;
        if (fromEl.classList.contains('hk-ac-input')) return;
        const cls = Array.from(fromEl.classList).find((c) => c.startsWith('ln-'));
        let toEl = cls ? toRoot.querySelector(`.${cls}`) : null;
        if (!toEl && fromEl.name) toEl = toRoot.querySelector(`[name="${fromEl.name}"]`);
        if (!toEl) return;
        toEl.value = fromEl.value;
        if (toEl.tagName === 'SELECT' && toEl.classList.contains('hk-ac-native')) {
          const label = fromEl.selectedOptions?.[0]?.textContent?.trim()
            || fromEl.closest('.hk-ac')?.querySelector('.hk-ac-input')?.value
            || '';
          HKPage.setAutocompleteSelectValue(toEl, fromEl.value, label, { silent: true });
        }
      });
    }

    function setDisabled(row) {
      if (tableOnly) {
        row.deskEl.querySelectorAll('input, select, textarea').forEach((el) => { el.disabled = false; });
        return;
      }
      const desk = isDesk();
      row.deskEl.querySelectorAll('input, select, textarea').forEach((el) => { el.disabled = !desk; });
      row.mobEl?.querySelectorAll('input, select, textarea').forEach((el) => { el.disabled = desk; });
    }

    function rowHasLineData(root) {
      if (!root) return false;
      const product = root.querySelector('.ln-product, .ln-prod')?.value;
      const qty = root.querySelector('.ln-qty')?.value;
      const price = root.querySelector('.ln-price')?.value;
      if (product) return true;
      if (qty && Number(qty) > 0) return true;
      if (price && Number(price) > 0) return true;
      return false;
    }

    function rowDataScore(root) {
      if (!root) return 0;
      let s = 0;
      if (root.querySelector('.ln-product, .ln-prod')?.value) s += 4;
      if (Number(root.querySelector('.ln-qty')?.value) > 0) s += 2;
      if (Number(root.querySelector('.ln-price')?.value) > 0) s += 2;
      return s;
    }

    function commitAutocompleteInRoot(root) {
      if (!root) return;
      root.querySelectorAll('select.hk-ac-native').forEach((sel) => {
        if (sel.value) return;
        const input = sel.closest('.hk-ac')?.querySelector('.hk-ac-input');
        const label = (input?.value || '').trim();
        if (!label) return;
        const options = Array.from(sel.options).filter((o) => o.value);
        const q = label.toLowerCase();
        let hit = options.find((o) => o.textContent.trim() === label);
        if (!hit) hit = options.find((o) => o.textContent.trim().toLowerCase() === q);
        if (!hit) {
          const partial = options.filter((o) => {
            const t = o.textContent.trim().toLowerCase();
            const name = t.split('—')[0].trim();
            return t.includes(q) || name.includes(q) || q.includes(name);
          });
          if (partial.length === 1) hit = partial[0];
          else if (partial.length > 1) {
            hit = partial.find((o) => o.textContent.trim().toLowerCase().startsWith(q)) || partial[0];
          }
        }
        if (hit) {
          HKPage.setAutocompleteSelectValue(sel, hit.value, hit.textContent.trim(), { silent: true });
        }
      });
    }

    function syncRow(row, preferDesk) {
      if (tableOnly || !row.mobEl) {
        setDisabled(row);
        return;
      }
      const desk = preferDesk === undefined ? isDesk() : !!preferDesk;
      const active = desk ? row.deskEl : row.mobEl;
      const passive = desk ? row.mobEl : row.deskEl;
      if (rowHasLineData(active) || !rowHasLineData(passive)) {
        syncControls(active, passive);
      } else {
        syncControls(passive, active);
      }
      setDisabled(row);
    }

    function syncAll() {
      rows.forEach((row) => syncRow(row));
    }

    function renumber() {
      rows.forEach((row, i) => {
        const no = String(i + 1);
        row.deskEl.querySelectorAll('.ln-no').forEach((el) => { el.textContent = no; });
        row.mobEl?.querySelectorAll('.ln-no').forEach((el) => { el.textContent = no; });
      });
    }

    function removeRow(row) {
      const min = opts.minRows || 1;
      if (rows.length <= min) return false;
      row.deskEl.remove();
      row.mobEl?.remove();
      const idx = rows.indexOf(row);
      if (idx >= 0) rows.splice(idx, 1);
      renumber();
      if (opts.onChange) opts.onChange();
      return true;
    }

    function addRow(data = {}) {
      const idx = rows.length + 1;
      const deskEl = document.createElement('tr');
      deskEl.innerHTML = opts.renderDesk(idx, data);
      deskBody.appendChild(deskEl);
      let mobEl = null;
      if (!tableOnly) {
        mobEl = document.createElement('article');
        mobEl.className = 'hk-line-card';
        mobEl.innerHTML = opts.renderMob(idx, data);
        mobHost.appendChild(mobEl);
      }
      const row = { deskEl, mobEl, data };
      rows.push(row);

      const onRemove = (e) => {
        e.preventDefault();
        removeRow(row);
      };
      deskEl.querySelectorAll('.ln-remove').forEach((btn) => btn.addEventListener('click', onRemove));
      mobEl?.querySelectorAll('.ln-remove').forEach((btn) => btn.addEventListener('click', onRemove));

      if (opts.bindRow) opts.bindRow(row, api);
      syncRow(row, true);
      if (opts.afterAdd) opts.afterAdd(row, api);
      if (opts.onChange) opts.onChange();
      return row;
    }

    function clear() {
      while (rows.length) {
        const row = rows.pop();
        row.deskEl.remove();
        row.mobEl?.remove();
      }
    }

    const api = {
      rows: () => rows,
      isDesk,
      tableOnly,
      addRow,
      clear,
      renumber,
      syncAll,
      syncPair(row, fromRoot) {
        if (tableOnly || !row.mobEl) return;
        const toRoot = fromRoot === row.deskEl ? row.mobEl : row.deskEl;
        syncControls(fromRoot, toRoot);
      },
      activeRoots() {
        return rows.map((row) => row.deskEl);
      },
      readLineRoots() {
        if (tableOnly) return rows.map((row) => row.deskEl);
        return rows.map((row) => {
          const desk = row.deskEl;
          const mob = row.mobEl;
          const deskScore = rowDataScore(desk);
          const mobScore = rowDataScore(mob);
          if (deskScore >= mobScore) return deskScore > 0 ? desk : (mobScore > 0 ? mob : desk);
          return mobScore > 0 ? mob : (deskScore > 0 ? desk : desk);
        });
      },
      prepareSubmit() {
        rows.forEach((row) => {
          commitAutocompleteInRoot(row.deskEl);
          if (!tableOnly) commitAutocompleteInRoot(row.mobEl);
          if (!tableOnly && row.mobEl) {
            const active = isDesk() ? row.deskEl : row.mobEl;
            const passive = isDesk() ? row.mobEl : row.deskEl;
            if (rowDataScore(active) >= rowDataScore(passive)) {
              syncControls(active, passive);
            } else {
              syncControls(passive, active);
            }
          }
          row.deskEl.querySelectorAll('input, select, textarea').forEach((el) => { el.disabled = false; });
          row.mobEl?.querySelectorAll('input, select, textarea').forEach((el) => { el.disabled = false; });
        });
      },
    };

    if (!tableOnly) mq.addEventListener('change', syncAll);
    return api;
  },

  mountLineProductAc(selectEl, opts = {}) {
    return this.mountAutocompleteSelect(selectEl, {
      placeholder: opts.placeholder || 'পণ্য খুঁজুন…',
      sheetTitle: opts.sheetTitle || 'পণ্য নির্বাচন',
      emptyText: opts.emptyText || 'কোনো পণ্য পাওয়া যায়নি',
      picker: 'auto',
      maxItems: opts.maxItems || 100,
      ...opts,
    });
  },

  /** Collect line row roots after prepareSubmit (fixes desk/mobile + autocomplete). */
  collectFormsetLineRoots(formset) {
    if (!formset) return [];
    if (typeof formset.prepareSubmit === 'function') formset.prepareSubmit();
    if (typeof formset.readLineRoots === 'function') return formset.readLineRoots();
    if (typeof formset.activeRoots === 'function') return formset.activeRoots();
    return [];
  },

  /** Row qty × price + vat (sale/purchase line forms). */
  lineTotalFromRoot(root) {
    if (!root) return 0;
    const qty = Number(root.querySelector('.ln-qty')?.value) || 0;
    const price = Number(root.querySelector('.ln-price')?.value) || 0;
    const vat = Number(root.querySelector('.ln-vat')?.value) || 0;
    return qty * price + vat;
  },

  /** Header total with fallback from line rows (list/API records). */
  recordAmount(record, opts = {}) {
    const totalKey = opts.totalKey || 'total';
    const linesKey = opts.linesKey || 'line_items';
    const altLines = opts.altLinesKey || 'lines';
    const scheduleKey = opts.scheduleKey || 'schedule';
    const scheduleField = opts.scheduleField || 'total_price';
    const direct = Number(record?.[totalKey] ?? record?.[scheduleField] ?? 0);
    if (direct > 0) return direct;
    const sched = record?.[scheduleKey];
    if (sched && Number(sched[scheduleField]) > 0) return Number(sched[scheduleField]);
    const lines = record?.[linesKey] || record?.[altLines] || record?.product_lines || [];
    if (!lines.length) return 0;
    return lines.reduce((s, l) => s + Number(l.total || 0), 0);
  },

  fmtRecordAmount(record, opts = {}) {
    return Number(this.recordAmount(record, opts)).toFixed(2);
  },

  _instCollectState: null,

  _paymentRemaining(p) {
    return Math.max(Number(p.due_amount || 0) - Number(p.paid_amount || 0), 0);
  },

  _contractRemaining(c) {
    return (c.payments || []).reduce((s, p) => s + this._paymentRemaining(p), 0);
  },

  _firstUnpaidPayment(c) {
    return (c.payments || []).find(p => this._paymentRemaining(p) > 0) || null;
  },

  initInstallmentCollectModal(opts = {}) {
    const modal = document.getElementById('instCollectModal');
    const form = document.getElementById('instCollectForm');
    if (!modal || !form || modal.dataset.wired === '1') return this._instCollectState;

    const self = this;
    const msg = document.getElementById('collectMsg');
    const receiptSel = document.getElementById('collectReceipt');
    const contractCache = new Map();
    let onSaved = null;

    const close = () => { modal.hidden = true; };

    modal.querySelectorAll('[data-collect-close]').forEach(el => {
      el.addEventListener('click', close);
    });

    const fillFromContract = (contract) => {
      if (!contract) return;
      const pay = self._firstUnpaidPayment(contract);
      document.getElementById('collectContractId').value = contract.id;
      document.getElementById('collectPaymentId').value = pay ? pay.id : '';
      const instRem = pay ? self._paymentRemaining(pay) : 0;
      const totalRem = self._contractRemaining(contract);
      document.getElementById('collectInstAmt').value = pay ? Number(pay.due_amount).toFixed(2) : '0.00';
      document.getElementById('collectTotalDue').value = totalRem.toFixed(2);
      document.getElementById('collectDueBanner').textContent =
        `সর্বমোট পাওনা: ${totalRem.toFixed(2)}`;
      const amtEl = document.getElementById('collectAmount');
      if (!amtEl.value || Number(amtEl.value) === 0) {
        amtEl.value = instRem > 0 ? instRem.toFixed(2) : '';
      }
    };

    const loadContract = async (id) => {
      if (contractCache.has(id)) return contractCache.get(id);
      const c = await HK.get(`installment-contracts/${id}/`);
      contractCache.set(String(id), c);
      return c;
    };

    const syncReceiptOptions = async (contracts, selectedId) => {
      receiptSel.innerHTML = '<option value="">রশিদ নির্বাচন করুন</option>';
      contracts.forEach(c => {
        const o = document.createElement('option');
        o.value = c.id;
        o.textContent = c.receipt_no || `চুক্তি #${c.id}`;
        if (String(c.id) === String(selectedId)) o.selected = true;
        receiptSel.appendChild(o);
      });
    };

    const open = async (contractId, openOpts = {}) => {
      onSaved = openOpts.onSaved || opts.onSaved || null;
      contractCache.clear();
      form.reset();
      document.getElementById('collectDiscount').value = '0.00';
      document.getElementById('collectDate').value = new Date().toISOString().slice(0, 10);
      document.getElementById('collectAmount').value = '';
      self.msg(msg, '', true);

      try {
        const contract = await loadContract(contractId);
        const customerId = contract.customer;
        let contracts = [contract];
        if (customerId) {
          const list = await HK.get(`installment-contracts/?customer=${customerId}&has_due=true&page_size=100`);
          const rows = list.results || list;
          if (rows.length) {
            contracts = rows;
            rows.forEach(c => {
              if (!contractCache.has(String(c.id))) contractCache.set(String(c.id), c);
            });
          }
        }
        contractCache.set(String(contractId), contract);

        const phone = contract.customer_phone ? ` (${contract.customer_phone})` : '';
        const member = contract.member_no ? ` ${contract.member_no}` : '';
        document.getElementById('collectCustInfo').textContent =
          `ক্রেতার নাম: ${contract.customer_name || '—'}${member}${phone}`;

        await syncReceiptOptions(contracts, contractId);
        fillFromContract(contract);
        receiptSel.value = String(contractId);

        HK.get('sms-wallet/balance/').then(d => {
          document.getElementById('collectSmsBal').textContent =
            String(d.balance ?? d.sms_balance ?? 0);
        }).catch(() => {
          document.getElementById('collectSmsBal').textContent = '—';
        });

        modal.hidden = false;
        if (window.lucide) lucide.createIcons({ nodes: [modal] });
      } catch (ex) {
        self.toast(ex.message, false);
      }
    };

    receiptSel.addEventListener('change', async () => {
      const id = receiptSel.value;
      if (!id) return;
      try {
        const c = await loadContract(id);
        document.getElementById('collectAmount').value = '';
        fillFromContract(c);
      } catch (ex) { self.toast(ex.message, false); }
    });

    form.addEventListener('submit', async e => {
      e.preventDefault();
      const fd = self.formData(form);
      const contractId = Number(fd.contract_id || receiptSel.value);
      const paymentId = Number(fd.payment_id);
      const receive = Number(fd.amount);
      const discount = Number(fd.discount || 0);
      const net = receive - discount;

      if (!contractId || !paymentId) {
        self.msg(msg, 'রশিদ নির্বাচন করুন', false);
        return;
      }
      if (!receive || receive <= 0) {
        self.msg(msg, 'টাকা গ্রহণের পরিমাণ দিন', false);
        return;
      }
      if (net <= 0) {
        self.msg(msg, 'ছাড়ের পরিমাণ টাকা গ্রহণের চেয়ে বেশি', false);
        return;
      }

      const contract = contractCache.get(String(contractId)) || await loadContract(contractId);

      let note = fd.note || '';
      if (discount > 0) {
        note = note ? `${note} | ছাড়: ${discount.toFixed(2)}` : `ছাড়: ${discount.toFixed(2)}`;
      }

      try {
        await HK.post('installment-collections/', {
          contract: contractId,
          payment: paymentId,
          amount: net,
          date: fd.date,
          receipt_no: contract.receipt_no || '',
          note,
        });
        if (fd.send_sms) self.toast('SMS পাঠানো হয়েছে', true);
        self.toast('টাকা গ্রহণ হয়েছে!', true);
        close();
        if (typeof onSaved === 'function') onSaved();
      } catch (ex) {
        self.msg(msg, ex.message, false);
      }
    });

    modal.dataset.wired = '1';
    this._instCollectState = { open, close };
    return this._instCollectState;
  },

  openInstallmentCollect(contractId, opts = {}) {
    const api = this.initInstallmentCollectModal(opts);
    if (api) api.open(contractId, opts);
  },
};

document.addEventListener('DOMContentLoaded', () => {
  HKPage.mountBreadcrumbInTopbar();
  HKPage.loadTenantCid();
});
