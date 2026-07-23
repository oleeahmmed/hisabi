/**
 * কিস্তিতে পণ্য বিক্রয় — চুক্তি-ফর্ম ডিজাইন + formset একাধিক পণ্য
 */
(() => {
  const BD_PHONE = /^01[0-9]{9}$/;
  const DEFAULT_TERMS = [
    'নির্ধারিত মাসে কিস্তি পরিশোধ না করলে বকেয়া টাকার উপর প্রতি মাসে ১০% অতিরিক্ত চার্জ প্রযোজ্য হবে। (উপরোক্ত শর্তে আমি সম্মত। ক্রেতার স্বাক্ষর: .......................)',
    'কর্তৃপক্ষের অনুমতি ব্যতীত পণ্যের কোনো অভ্যন্তরীণ যন্ত্রাংশ পরিবর্তন, মডিফাই বা সিল নষ্ট করলে বা মোবাইল ফ্ল্যাশ করার চেষ্টা করলে ১,০০০ (এক হাজার) টাকা জরিমানা প্রযোজ্য হবে।',
    'সকল কিস্তি সম্পূর্ণ পরিশোধ না হওয়া পর্যন্ত পণ্যটির মূল মালিকানা দোকানের নিকট সংরক্ষিত থাকবে।',
    'পণ্যটি ক্রেতার নিকট হস্তান্তরের পর তা হারিয়ে গেলে, চুরি হলে বা বাহ্যিকভাবে ক্ষতিগ্রস্ত হলে তার সম্পূর্ণ দায়ভার ক্রেতার উপর বর্তাবে।',
    'ক্রেতা প্রদত্ত ঠিকানা বা মোবাইল নম্বর পরিবর্তন হলে তাৎক্ষণিকভাবে কর্তৃপক্ষকে অবহিত করতে হবে।',
    'উপরোক্ত সকল শর্ত মনোযোগ সহকারে পড়ে, বুঝে এবং সম্পূর্ণ সম্মতি প্রদান করে ক্রেতা পণ্যটি অক্ষত অবস্থায় গ্রহণ করেছেন।',
  ];

  let products = [];
  let customerAc = null;
  let lineFormset = null;
  let photoDataUrl = '';
  let photoFile = null;
  let customersCache = [];

  const toast = (t, ok) => HKPage.toast(t, ok);
  const $ = (id) => document.getElementById(id);

  function showMsg(text, ok) {
    const el = $('hkMsg');
    if (!el) return;
    if (!text) {
      el.style.display = 'none';
      el.textContent = '';
      el.className = 'hk-msg';
      return;
    }
    el.style.display = 'block';
    el.className = `hk-msg ${ok === false ? 'err' : 'ok'}`;
    el.textContent = text;
  }

  function productOptions(sel = '') {
    let h = '<option value="">পণ্য নির্বাচন</option>';
    products.forEach((p) => {
      h += `<option value="${p.id}" data-stock="${p.stock}" data-price="${p.price}" data-name="${HKPage._escHtml(p.name)}"${String(p.id) === String(sel) ? ' selected' : ''}>${HKPage._escHtml(p.name)} — (মজুত ${p.stock})</option>`;
    });
    return h;
  }

  function addMonths(base, months) {
    const d = new Date(base);
    const day = d.getDate();
    d.setMonth(d.getMonth() + months);
    if (d.getDate() !== day) d.setDate(0);
    return d.toISOString().slice(0, 10);
  }

  function calcLastDate() {
    const first = $('firstDate').value;
    const count = parseInt($('instCount').value, 10) || 0;
    const type = $('instType').value;
    const el = $('lastDate');
    if (!first || count < 1) { el.value = ''; return; }
    if (type === 'weekly') {
      const d = new Date(first);
      d.setDate(d.getDate() + (count - 1) * 7);
      el.value = d.toISOString().slice(0, 10);
    } else if (type === 'daily') {
      const d = new Date(first);
      d.setDate(d.getDate() + (count - 1));
      el.value = d.toISOString().slice(0, 10);
    } else {
      el.value = addMonths(first, count - 1);
    }
  }

  function applyProductChange(root, opt) {
    const stock = root.querySelector('.ln-stock');
    const price = root.querySelector('.ln-price');
    if (stock) stock.textContent = opt?.dataset.stock ?? '—';
    if (price && opt?.dataset.price && (!price.value || Number(price.value) === 0)) {
      price.value = opt.dataset.price;
    }
  }

  function calcRowRoot(root) {
    const qty = parseFloat(root.querySelector('.ln-qty')?.value) || 0;
    const price = parseFloat(root.querySelector('.ln-price')?.value) || 0;
    const vat = parseFloat(root.querySelector('.ln-vat')?.value) || 0;
    const sub = qty * price + vat;
    const subEl = root.querySelector('.ln-subtotal');
    if (subEl) subEl.textContent = sub.toFixed(2);
    return sub;
  }

  function calcInst() {
    let total = 0;
    (lineFormset?.readLineRoots?.() || lineFormset?.activeRoots?.() || []).forEach((root) => {
      total += calcRowRoot(root);
    });
    $('grandTotal').textContent = total.toFixed(2);
    const down = parseFloat($('downPay').value) || 0;
    const count = parseInt($('instCount').value, 10) || 0;
    const due = Math.max(total - down, 0);
    const per = count > 0 && due > 0 ? due / count : 0;
    $('dueAmt').value = due.toFixed(2);
    $('instAmt').value = per > 0 ? per.toFixed(2) : '0.00';
    if ($('dueAmtDisp')) $('dueAmtDisp').textContent = due.toLocaleString('bn-BD');
    if ($('instAmtDisp')) $('instAmtDisp').textContent = per > 0 ? per.toLocaleString('bn-BD') : '০';
    if ($('railGrand')) $('railGrand').textContent = total.toLocaleString('bn-BD');
    if ($('railDown')) $('railDown').textContent = down.toLocaleString('bn-BD');
    calcLastDate();
    return { total, down, due, per, count };
  }

  function collectLines() {
    const lines = [];
    const roots = HKPage.collectFormsetLineRoots(lineFormset);
    roots.forEach((root) => {
      const sel = root.querySelector('.ln-product');
      const productId = sel?.value;
      if (!productId) return;
      const opt = sel.selectedOptions?.[0];
      const qty = Number(root.querySelector('.ln-qty')?.value);
      const unit_price = Number(root.querySelector('.ln-price')?.value);
      const vat_amount = Number(root.querySelector('.ln-vat')?.value || 0);
      if (!qty || qty <= 0 || !unit_price || unit_price <= 0) return;
      lines.push({
        product: Number(productId),
        product_name: opt?.dataset.name || opt?.textContent?.split('—')[0]?.trim() || 'পণ্য',
        brand_model: (root.querySelector('.ln-brand')?.value || '').trim(),
        serial_code: (root.querySelector('.ln-serial')?.value || '').trim(),
        color_warranty: (root.querySelector('.ln-warranty')?.value || '').trim(),
        qty,
        unit_price,
        vat_amount,
        total: qty * unit_price + vat_amount,
      });
    });
    return lines;
  }

  function fillCustomerFromSelect() {
    const sel = $('custSelect');
    const opt = sel.selectedOptions[0];
    if (!opt?.value) return;
    $('custName').value = opt.dataset.name || '';
    $('custPhone').value = opt.dataset.phone || '';
    $('custFather').value = opt.dataset.father || '';
    $('custMother').value = opt.dataset.mother || '';
    $('custAddress').value = opt.dataset.address || '';
    $('custNid').value = opt.dataset.nid || '';
    if (opt.dataset.member) $('memberNo').value = opt.dataset.member;
  }

  function loadPhoto(input) {
    const file = input.files?.[0];
    if (!file) return;
    if (!file.type.startsWith('image/')) { toast('শুধু ছবি ফাইল', false); return; }
    if (file.size > 5 * 1024 * 1024) { toast('ছবি ৫MB এর কম হতে হবে', false); return; }
    photoFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
      photoDataUrl = e.target.result;
      const img = $('customerPhoto');
      img.src = photoDataUrl;
      img.classList.remove('hidden');
      $('uploadPlaceholder').classList.add('hidden');
    };
    reader.readAsDataURL(file);
  }

  function renderTerms(list) {
    const ol = $('termsList');
    if (!ol) return;
    const terms = (list && list.length) ? list : DEFAULT_TERMS;
    ol.innerHTML = terms.map((t) => `<li>${HKPage._escHtml(t)}</li>`).join('');
  }

  function validateForm() {
    if (!$('instDate').value) { toast('তারিখ দিন', false); return false; }
    if (!$('custName').value.trim()) { toast('ক্রেতার নাম দিন', false); return false; }
    const ph = $('custPhone').value.trim();
    if (!ph || !BD_PHONE.test(ph)) { toast('সঠিক ১১ সংখ্যার মোবাইল দিন', false); return false; }
    const lines = collectLines();
    if (!lines.length) { toast('অন্তত একটি পণ্য যুক্ত করুন', false); return false; }
    const { total, down, count } = calcInst();
    if (total <= 0) { toast('মোট মূল্য ০ এর বেশি', false); return false; }
    if (down >= total) { toast('ডাউন পেমেন্ট মোটের চেয়ে কম হতে হবে', false); return false; }
    if (count < 1) { toast('কিস্তি সংখ্যা দিন', false); return false; }
    if (!$('firstDate').value) { toast('প্রথম কিস্তির তারিখ দিন', false); return false; }
    const gp = $('guarPhone').value.trim();
    if (gp && !BD_PHONE.test(gp)) { toast('জামিনদারের সঠিক মোবাইল দিন', false); return false; }
    return true;
  }

  function collectPrintData() {
    const lines = collectLines();
    const { total, down, due, per, count } = calcInst();
    return {
      form_type: $('formType').value,
      member_no: $('memberNo').value.trim(),
      contract_date: $('instDate').value,
      cust_name: $('custName').value.trim(),
      cust_father: $('custFather').value.trim(),
      cust_mother: $('custMother').value.trim(),
      cust_address: $('custAddress').value.trim(),
      cust_nid: $('custNid').value.trim(),
      cust_phone: $('custPhone').value.trim(),
      products: lines.map((l) => ({
        product_name: l.product_name,
        brand_model: l.brand_model,
        serial_code: l.serial_code,
        color_warranty: l.color_warranty,
        qty: l.qty,
        total: l.total,
      })),
      total_price: total,
      down_payment: down,
      due_amount: due,
      installment_count: count,
      installment_amount: per,
      first_date: $('firstDate').value,
      last_date: $('lastDate').value,
      guar_name: $('guarName').value.trim(),
      guar_address: $('guarAddress').value.trim(),
      guar_phone: $('guarPhone').value.trim(),
      guar_relation: $('guarRelation').value.trim(),
      photoUrl: photoDataUrl,
    };
  }

  function guarInfoStr() {
    return [
      $('guarName').value.trim(),
      $('guarPhone').value.trim(),
      $('guarAddress').value.trim(),
      $('guarRelation').value.trim(),
    ].filter(Boolean).join(' · ');
  }

  async function ensureCustomer() {
    HKPage.commitAutocompleteSelect($('custSelect'));
    let customerId = $('custSelect').value ? Number($('custSelect').value) : null;
    const body = {
      name: $('custName').value.trim(),
      phone: $('custPhone').value.trim(),
      father_name: $('custFather').value.trim(),
      mother_name: $('custMother').value.trim(),
      address: $('custAddress').value.trim(),
      nid: $('custNid').value.trim(),
      member_no: $('memberNo').value.trim(),
    };
    const gi = guarInfoStr();
    if (gi) body.guarantor_info = gi;

    if (!customerId) {
      const cust = await HK.post('customers/', body);
      customerId = cust.id;
    } else {
      try { await HK.patch(`customers/${customerId}/`, body); } catch (_) {}
    }
    return customerId;
  }

  async function uploadContractPhoto(contractId) {
    if (!photoFile || !contractId) return;
    const fd = new FormData();
    fd.append('photo', photoFile);
    try { await HK.patchForm(`installment-contracts/${contractId}/`, fd); } catch (_) {}
  }

  function initLineFormset() {
    lineFormset = HKPage.createDualLineFormset({
      deskBody: '#lineRowsDesk',
      tableOnly: true,
      minRows: 1,
      onChange: calcInst,
      renderDesk: (n) => `
        <td class="ln-no">${n}</td>
        <td><select class="ln-product" required>${productOptions()}</select></td>
        <td class="ln-stock">—</td>
        <td><input type="text" class="ln-brand" maxlength="100" placeholder="মডেল"></td>
        <td><input type="text" class="ln-serial" maxlength="30" placeholder="IMEI"></td>
        <td><input type="text" class="ln-warranty" maxlength="100" value="১ বছরের ওয়ারেন্টি"></td>
        <td><input type="number" class="ln-qty" step="0.001" min="0" placeholder="0"></td>
        <td><input type="number" class="ln-price" step="0.01" min="0" value="0.00"></td>
        <td><input type="number" class="ln-vat" step="0.01" min="0" value="0"></td>
        <td class="ln-subtotal">0.00</td>
        <td style="text-align:center"><button type="button" class="hk-line-remove ln-remove" aria-label="মুছুন">×</button></td>`,
      bindRow(row) {
        const root = row.deskEl;
        root.querySelector('.ln-product')?.addEventListener('change', (e) => {
          applyProductChange(root, e.target.selectedOptions?.[0]);
          calcRowRoot(root);
          calcInst();
        });
        root.querySelectorAll('.ln-qty,.ln-price,.ln-vat').forEach((el) => {
          el.addEventListener('input', () => {
            calcRowRoot(root);
            calcInst();
          });
        });
      },
      afterAdd(row) {
        const sel = row.deskEl.querySelector('.ln-product');
        if (sel) HKPage.mountLineProductAc(sel, { newItemHref: '/products/new/', newItemLabel: '+ নতুন পণ্য' });
      },
    });
  }

  function setLineValues(root, line) {
    const sel = root.querySelector('.ln-product');
    if (sel && line.product) {
      HKPage.setAutocompleteSelectValue(sel, String(line.product), line.product_name || '', { silent: true });
      applyProductChange(root, sel.selectedOptions?.[0]);
    }
    const brand = root.querySelector('.ln-brand');
    const serial = root.querySelector('.ln-serial');
    const warranty = root.querySelector('.ln-warranty');
    const qty = root.querySelector('.ln-qty');
    const price = root.querySelector('.ln-price');
    const vat = root.querySelector('.ln-vat');
    if (brand) brand.value = line.brand_model || '';
    if (serial) serial.value = line.serial_code || '';
    if (warranty) warranty.value = line.color_warranty || '১ বছরের ওয়ারেন্টি';
    if (qty) qty.value = line.qty ?? '';
    if (price) price.value = line.unit_price ?? '';
    if (vat) vat.value = line.vat_amount ?? 0;
    calcRowRoot(root);
  }

  async function loadOptions() {
    const [cust, prod, staff, termsRes] = await Promise.all([
      HK.get('customers/?page_size=500'),
      HK.get('products/?page_size=500'),
      HK.get('staff/?page_size=200'),
      HK.get('installment-terms/?page_size=5').catch(() => ({})),
    ]);
    customersCache = cust.results || cust;
    products = (prod.results || prod).map((p) => ({
      id: p.id, name: p.name, stock: p.current_stock, price: p.sale_price || 0,
    }));

    initLineFormset();
    lineFormset.addRow();

    const custSelect = $('custSelect');
    custSelect.innerHTML = '<option value="">নতুন ক্রেতা — নিচে নাম/মোবাইল দিন</option>';
    customersCache.forEach((x) => {
      const o = document.createElement('option');
      o.value = x.id;
      o.textContent = `${x.name}${x.phone ? ` · ${x.phone}` : ''}`;
      o.dataset.name = x.name || '';
      o.dataset.phone = x.phone || '';
      o.dataset.father = x.father_name || '';
      o.dataset.mother = x.mother_name || '';
      o.dataset.address = x.address || '';
      o.dataset.nid = x.nid || '';
      o.dataset.member = x.member_no || '';
      custSelect.appendChild(o);
    });
    customerAc = HKPage.mountAutocompleteSelect(custSelect, {
      placeholder: 'ক্রেতা খুঁজুন…',
      sheetTitle: 'ক্রেতা নির্বাচন',
      newItemHref: '/customers/new/',
      newItemLabel: '+ নতুন ক্রেতা',
    });
    custSelect.addEventListener('change', fillCustomerFromSelect);

    const staffSel = $('staffSelect');
    staffSel.innerHTML = '<option value="">নির্বাচন করুন</option>';
    (staff.results || staff).forEach((x) => {
      const o = document.createElement('option');
      o.value = x.id;
      o.textContent = x.name;
      staffSel.appendChild(o);
    });

    const termsRows = termsRes.results || termsRes || [];
    const def = termsRows.find((t) => t.is_default) || termsRows[0];
    renderTerms(def?.terms_text?.length ? def.terms_text : DEFAULT_TERMS);

    await HKInstPrint.loadMeta();
  }

  async function loadContractForEdit(id) {
    const c = await HK.get(`installment-contracts/${id}/`);
    $('editContractId').value = c.id;
    $('formType').value = c.form_type || $('formType').value;
    $('memberNo').value = c.member_no || '';
    $('instDate').value = c.contract_date || '';
    HKPage.setAutocompleteSelectValue($('custSelect'), String(c.customer), c.customer_name || '');
    $('staffSelect').value = c.assigned_staff || '';
    $('custName').value = c.customer_name || '';
    $('custPhone').value = c.customer_phone || '';
    $('custAddress').value = c.customer_address || '';
    if (c.customer) {
      try {
        const cu = await HK.get(`customers/${c.customer}/`);
        $('custFather').value = cu.father_name || '';
        $('custMother').value = cu.mother_name || '';
        $('custNid').value = cu.nid || '';
        if (cu.guarantor_info) {
          const gp = cu.guarantor_info.split(' · ');
          $('guarName').value = gp[0] || '';
          $('guarPhone').value = gp[1] || '';
          $('guarAddress').value = gp[2] || '';
          $('guarRelation').value = gp[3] || '';
        }
      } catch (_) {}
    }
    if (c.photo) {
      const url = c.photo.startsWith('http') ? c.photo : `/media/${c.photo}`;
      photoDataUrl = url;
      $('customerPhoto').src = url;
      $('customerPhoto').classList.remove('hidden');
      $('uploadPlaceholder').classList.add('hidden');
    }
    const info = c.product_info || {};
    const sched = c.schedule || {};
    $('downPay').value = sched.down_payment ?? 0;
    $('instCount').value = sched.installment_count || '';
    $('instType').value = sched.installment_type || 'monthly';
    $('firstDate').value = sched.first_date || '';
    $('lastDate').value = sched.last_date || '';

    const productLines = (c.product_lines || []).map((pl) => ({
      product: pl.product,
      product_name: pl.product_name || 'পণ্য',
      brand_model: info.brand_model || '',
      serial_code: info.serial_code || '',
      color_warranty: info.color_warranty || '১ বছরের ওয়ারেন্টি',
      qty: pl.qty,
      unit_price: pl.unit_price,
      vat_amount: pl.vat_amount || 0,
    }));

    lineFormset.clear();
    if (!productLines.length) {
      lineFormset.addRow();
    } else {
      productLines.forEach((line) => {
        const row = lineFormset.addRow();
        if (row?.deskEl) setLineValues(row.deskEl, line);
      });
    }
    calcInst();
    if ($('formTitle')) $('formTitle').textContent = `চুক্তি সম্পাদনা #${c.receipt_no || c.id}`;
    const btnSave = $('btnSave');
    if (btnSave) {
      btnSave.innerHTML = '<i data-lucide="save" class="h-4 w-4"></i> আপডেট করুন';
      if (window.lucide) lucide.createIcons({ nodes: [btnSave] });
    }
    showMsg('চুক্তি লোড হয়েছে — পরিবর্তন করে আপডেট করুন', true);
  }

  async function saveForm(e) {
    e.preventDefault();
    if (!validateForm()) return;
    const lines = collectLines();
    const { total, down, due, per, count } = calcInst();
    const btnSave = $('btnSave');
    btnSave.disabled = true;
    showMsg('সংরক্ষণ হচ্ছে…', true);
    try {
      const customerId = await ensureCustomer();
      const firstLine = lines[0] || {};
      const payload = {
        customer: customerId,
        assigned_staff: $('staffSelect').value ? Number($('staffSelect').value) : null,
        member_no: $('memberNo').value.trim(),
        form_type: $('formType').value,
        contract_date: $('instDate').value,
        product_name: lines.map((l) => l.product_name).join(', '),
        brand_model: firstLine.brand_model || '',
        serial_code: firstLine.serial_code || '',
        color_warranty: firstLine.color_warranty || '',
        total_price: total,
        down_payment: down,
        due_amount: due,
        installment_count: count,
        installment_amount: Number(per.toFixed(2)),
        installment_type: $('instType').value,
        first_date: $('firstDate').value,
        last_date: $('lastDate').value,
        lines: lines.map((l) => ({
          product: l.product,
          product_name: l.product_name,
          qty: l.qty,
          unit_price: l.unit_price,
          vat_amount: l.vat_amount,
          total: l.total,
        })),
      };
      const editId = $('editContractId').value;
      const res = editId
        ? await HK.patch(`installment-contracts/${editId}/`, payload)
        : await HK.post('installment-contracts/', payload);
      await uploadContractPhoto(res.id);
      toast(`চুক্তি #${res.id} (${res.receipt_no || ''}) সংরক্ষণ হয়েছে!`, true);
      showMsg(`চুক্তি #${res.id} (${res.receipt_no || ''}) সফলভাবে সংরক্ষণ হয়েছে!`, true);
      if (!editId) {
        HKInstPrint.populate(collectPrintData());
        HKInstPrint.printDoc(`Kisti_${res.receipt_no || res.id}`);
      }
    } catch (ex) {
      toast(ex.message || 'সংরক্ষণ ব্যর্থ', false);
      showMsg(ex.message || 'সংরক্ষণ ব্যর্থ', false);
    } finally {
      btnSave.disabled = false;
    }
  }

  $('btnAddRow')?.addEventListener('click', () => lineFormset?.addRow());
  $('btnPrint')?.addEventListener('click', () => {
    if (!validateForm()) return;
    HKInstPrint.populate(collectPrintData());
    HKInstPrint.printDoc(`Kisti_${$('custName').value || 'Form'}`);
  });
  $('btnPreview')?.addEventListener('click', () => {
    if (!validateForm()) return;
    HKInstPrint.populate(collectPrintData());
    HKInstPrint.previewDoc();
  });
  $('photoCam')?.addEventListener('change', (e) => loadPhoto(e.target));
  $('photoGal')?.addEventListener('change', (e) => loadPhoto(e.target));
  ['downPay', 'instCount', 'instType', 'firstDate'].forEach((id) => {
    $(id)?.addEventListener('input', calcInst);
    $(id)?.addEventListener('change', calcInst);
  });
  $('instSaleForm')?.addEventListener('submit', saveForm);

  if (!HK.auth.isLoggedIn()) window.location.href = '/login/';
  else {
    const qs = new URLSearchParams(location.search);
    if (qs.get('records') === '1') {
      window.location.replace('/installments/');
    } else {
      $('instDate').valueAsDate = new Date();
      $('firstDate').valueAsDate = new Date();
      loadOptions().then(() => {
        const id = qs.get('id') || qs.get('edit');
        if (id) loadContractForEdit(id).catch((ex) => toast(ex.message, false));
      }).catch((ex) => toast(ex.message, false));
    }
  }
})();
