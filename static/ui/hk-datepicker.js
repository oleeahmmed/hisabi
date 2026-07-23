/** Hisab Khata — date picker with month/year dropdowns */
(function () {
  const BN_MONTHS = [
    'জানুয়ারি', 'ফেব্রুয়ারি', 'মার্চ', 'এপ্রিল', 'মে', 'জুন',
    'জুলাই', 'আগস্ট', 'সেপ্টেম্বর', 'অক্টোবর', 'নভেম্বর', 'ডিসেম্বর',
  ];
  const BN_WEEK = ['রবি', 'সোম', 'মঙ্গল', 'বুধ', 'বৃহ', 'শুক্র', 'শনি'];

  let openPopup = null;
  let openInput = null;

  function pad(n) {
    return String(n).padStart(2, '0');
  }

  function toISO(d) {
    if (!(d instanceof Date) || Number.isNaN(d.getTime())) return '';
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function parseISO(s) {
    if (!s || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return null;
    const [y, m, d] = s.split('-').map(Number);
    const dt = new Date(y, m - 1, d);
    if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d) return null;
    return dt;
  }

  function fmtDisplay(iso) {
    const d = parseISO(iso);
    if (!d) return '';
    return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()}`;
  }

  function closePopup() {
    if (openPopup) {
      openPopup.remove();
      openPopup = null;
    }
    openInput = null;
  }

  function daysInMonth(y, m) {
    return new Date(y, m + 1, 0).getDate();
  }

  function buildPopup(input, wrap) {
    closePopup();
    const selected = parseISO(input.value) || new Date();
    let viewY = selected.getFullYear();
    let viewM = selected.getMonth();

    const pop = document.createElement('div');
    pop.className = 'hk-dp-popup';
    pop.setAttribute('role', 'dialog');
    pop.setAttribute('aria-label', 'তারিখ নির্বাচন');

    const render = () => {
      const selIso = input.value;
      const todayIso = toISO(new Date());
      const firstDow = new Date(viewY, viewM, 1).getDay();
      const dim = daysInMonth(viewY, viewM);

      let yearOpts = '';
      const yStart = viewY - 80;
      const yEnd = viewY + 20;
      for (let y = yEnd; y >= yStart; y--) {
        yearOpts += `<option value="${y}"${y === viewY ? ' selected' : ''}>${y}</option>`;
      }
      let monthOpts = '';
      BN_MONTHS.forEach((name, i) => {
        monthOpts += `<option value="${i}"${i === viewM ? ' selected' : ''}>${name}</option>`;
      });

      let cells = '';
      for (let i = 0; i < firstDow; i++) cells += '<span class="hk-dp-day is-empty"></span>';
      for (let day = 1; day <= dim; day++) {
        const iso = `${viewY}-${pad(viewM + 1)}-${pad(day)}`;
        const cls = [
          'hk-dp-day',
          iso === selIso ? 'is-selected' : '',
          iso === todayIso ? 'is-today' : '',
        ].filter(Boolean).join(' ');
        cells += `<button type="button" class="${cls}" data-iso="${iso}">${day}</button>`;
      }

      pop.innerHTML = `
        <div class="hk-dp-head">
          <button type="button" class="hk-dp-nav" data-nav="-1" aria-label="আগের মাস">‹</button>
          <div class="hk-dp-selects">
            <select class="hk-dp-month" aria-label="মাস">${monthOpts}</select>
            <select class="hk-dp-year" aria-label="বছর">${yearOpts}</select>
          </div>
          <button type="button" class="hk-dp-nav" data-nav="1" aria-label="পরের মাস">›</button>
        </div>
        <div class="hk-dp-week">${BN_WEEK.map((w) => `<span>${w}</span>`).join('')}</div>
        <div class="hk-dp-grid">${cells}</div>
        <div class="hk-dp-foot">
          <button type="button" class="hk-dp-foot-btn" data-act="today">আজ</button>
          <button type="button" class="hk-dp-foot-btn" data-act="clear">মুছুন</button>
        </div>
      `;

      pop.querySelector('[data-nav="-1"]').onclick = () => {
        viewM -= 1;
        if (viewM < 0) { viewM = 11; viewY -= 1; }
        render();
      };
      pop.querySelector('[data-nav="1"]').onclick = () => {
        viewM += 1;
        if (viewM > 11) { viewM = 0; viewY += 1; }
        render();
      };
      pop.querySelector('.hk-dp-month').onchange = (e) => {
        viewM = Number(e.target.value);
        render();
      };
      pop.querySelector('.hk-dp-year').onchange = (e) => {
        viewY = Number(e.target.value);
        render();
      };
      pop.querySelectorAll('.hk-dp-day[data-iso]').forEach((btn) => {
        btn.onclick = () => {
          input.value = btn.dataset.iso;
          input.dispatchEvent(new Event('input', { bubbles: true }));
          input.dispatchEvent(new Event('change', { bubbles: true }));
          syncDisplay(input);
          closePopup();
        };
      });
      pop.querySelector('[data-act="today"]').onclick = () => {
        input.value = todayIso;
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        syncDisplay(input);
        closePopup();
      };
      pop.querySelector('[data-act="clear"]').onclick = () => {
        if (!input.required) {
          input.value = '';
          input.dispatchEvent(new Event('input', { bubbles: true }));
          input.dispatchEvent(new Event('change', { bubbles: true }));
          syncDisplay(input);
        }
        closePopup();
      };
    };

    render();
    document.body.appendChild(pop);
    openPopup = pop;
    openInput = input;
    positionPopup(pop, wrap);
  }

  function positionPopup(pop, wrap) {
    const rect = wrap.getBoundingClientRect();
    const pw = Math.max(288, pop.offsetWidth || 288);
    const ph = pop.offsetHeight || 320;
    let top = rect.bottom + 6 + window.scrollY;
    let left = rect.left + window.scrollX;
    if (left + pw > window.scrollX + window.innerWidth - 8) {
      left = window.scrollX + window.innerWidth - pw - 8;
    }
    if (left < 8) left = 8;
    if (rect.bottom + ph > window.innerHeight - 8 && rect.top > ph + 12) {
      top = rect.top + window.scrollY - ph - 6;
    }
    pop.style.top = `${top}px`;
    pop.style.left = `${left}px`;
  }

  function syncDisplay(input) {
    const wrap = input.closest('.hk-dp');
    const display = wrap?.querySelector('.hk-dp-display');
    if (!display) return;
    const iso = input.value;
    display.value = iso ? fmtDisplay(iso) : '';
    display.placeholder = input.getAttribute('placeholder') || 'দিন/মাস/বছর';
  }

  function enhanceInput(input) {
    if (!input || input.dataset.hkDp === '1') return;
    if (input.type !== 'date' && !input.classList.contains('hk-filter-date')) return;

    input.dataset.hkDp = '1';
    if (input.type !== 'date') input.type = 'date';

    const wrap = document.createElement('div');
    wrap.className = 'hk-dp';
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);
    input.classList.add('hk-dp-native');

    const display = document.createElement('input');
    display.type = 'text';
    display.className = 'hk-dp-display';
    display.readOnly = true;
    display.setAttribute('aria-label', input.getAttribute('aria-label') || input.title || 'তারিখ');
    if (input.id) display.setAttribute('aria-controls', input.id);
    display.tabIndex = 0;
    wrap.appendChild(display);

    const ico = document.createElement('button');
    ico.type = 'button';
    ico.className = 'hk-dp-ico';
    ico.setAttribute('aria-label', 'ক্যালেন্ডার খুলুন');
    ico.innerHTML = '<i data-lucide="calendar"></i>';
    wrap.appendChild(ico);

    syncDisplay(input);

    const open = (e) => {
      e?.preventDefault?.();
      if (input.disabled || input.readOnly) return;
      if (openInput === input && openPopup) {
        closePopup();
        return;
      }
      buildPopup(input, wrap);
      if (window.lucide) lucide.createIcons({ nodes: [openPopup] });
    };

    display.addEventListener('click', open);
    display.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') open(e);
    });
    ico.addEventListener('click', open);
    input.addEventListener('change', () => syncDisplay(input));
    input.addEventListener('input', () => syncDisplay(input));

    if (window.lucide) lucide.createIcons({ nodes: [wrap] });
  }

  function enhance(root) {
    const scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll('input[type="date"], input.hk-filter-date').forEach(enhanceInput);
  }

  document.addEventListener('mousedown', (e) => {
    if (!openPopup) return;
    if (openPopup.contains(e.target)) return;
    if (openInput?.closest('.hk-dp')?.contains(e.target)) return;
    closePopup();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closePopup();
  });
  window.addEventListener('resize', closePopup);
  window.addEventListener('scroll', () => {
    if (openPopup && openInput) {
      const wrap = openInput.closest('.hk-dp');
      if (wrap) positionPopup(openPopup, wrap);
    }
  }, true);

  let t = null;
  const mo = new MutationObserver(() => {
    clearTimeout(t);
    t = setTimeout(() => enhance(document), 80);
  });

  document.addEventListener('DOMContentLoaded', () => {
    enhance(document);
    mo.observe(document.body, { childList: true, subtree: true });
  });

  window.HKDatePicker = { enhance, enhanceInput, close: closePopup, fmtDisplay, toISO, parseISO };
})();
