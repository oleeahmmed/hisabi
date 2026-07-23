/**
 * কিস্তি বিক্রয় ফরম — print.js A4 print (masum_telecom4 reference)
 */
window.HKInstPrint = (() => {
  const DEFAULT_TERMS = [
    'নির্ধারিত মাসে কিস্তি পরিশোধ না করলে বকেয়া টাকার উপর প্রতি মাসে ১০% অতিরিক্ত চার্জ প্রযোজ্য হবে। (উপরোক্ত শর্তে আমি সম্মত। ক্রেতার স্বাক্ষর: .......................)',
    'কর্তৃপক্ষের অনুমতি ব্যতীত পণ্যের কোনো অভ্যন্তরীণ যন্ত্রাংশ পরিবর্তন, মডিফাই বা সিল নষ্ট করলে বা মোবাইল ফ্ল্যাশ করার চেষ্টা করলে ১,০০০ (এক হাজার) টাকা জরিমানা প্রযোজ্য হবে।',
    'সকল কিস্তি সম্পূর্ণ পরিশোধ না হওয়া পর্যন্ত পণ্যটির মূল মালিকানা দোকানের নিকট সংরক্ষিত থাকবে।',
    'পণ্যটি ক্রেতার নিকট হস্তান্তরের পর তা হারিয়ে গেলে, চুরি হলে বা বাহ্যিকভাবে ক্ষতিগ্রস্ত হলে তার সম্পূর্ণ দায়ভার ক্রেতার উপর বর্তাবে।',
    'ক্রেতা প্রদত্ত ঠিকানা বা মোবাইল নম্বর পরিবর্তন হলে তাৎক্ষণিকভাবে কর্তৃপক্ষকে অবহিত করতে হবে।',
    'উপরোক্ত সকল শর্ত মনোযোগ সহকারে পড়ে, বুঝে এবং সম্পূর্ণ সম্মতি প্রদান করে ক্রেতা পণ্যটি অক্ষত অবস্থায় গ্রহণ করেছেন।',
  ];

  let termsCache = DEFAULT_TERMS;
  let shopCache = null;

  function fmtDateBn(iso) {
    if (!iso) return '';
    const p = String(iso).slice(0, 10).split('-');
    return p.length === 3 ? `${p[2]}/${p[1]}/${p[0]}` : iso;
  }

  function setText(id, text) {
    const el = document.getElementById(id);
    if (el) el.textContent = text || '';
  }

  function esc(s) {
    return HKPage?._escHtml ? HKPage._escHtml(String(s || '')) : String(s || '');
  }

  async function loadMeta() {
    try {
      const [shop, termsRes] = await Promise.all([
        HK.get('store-setup/').catch(() => ({})),
        HK.get('installment-terms/?page_size=5').catch(() => ({})),
      ]);
      shopCache = shop || {};
      const termsRows = termsRes.results || termsRes || [];
      const def = termsRows.find(t => t.is_default) || termsRows[0];
      if (def?.terms_text?.length) termsCache = def.terms_text;
    } catch (_) {}
  }

  function shopBlock() {
    const s = shopCache || {};
    const name = s.store_name || document.querySelector('[data-brand-name]')?.textContent?.trim() || 'দোকান';
    return {
      name,
      address: s.address || '',
      proprietor: s.proprietor || '',
      phone: s.phone || s.mobile || '',
    };
  }

  function renderProductLines(lines) {
    const box = document.getElementById('ip_products');
    if (!box) return;
    if (!lines?.length) {
      box.innerHTML = '<div class="hk-inst-print-field"><span class="label">পণ্যের নাম:</span><span class="value"></span></div>';
      return;
    }
    if (lines.length === 1) {
      const l = lines[0];
      setText('ip_prod_name', l.product_name || l.name || '');
      setText('ip_prod_model', l.brand_model || l.model || '');
      setText('ip_prod_serial', l.serial_code || l.serial || '');
      setText('ip_prod_warranty', l.color_warranty || l.warranty || '');
      box.innerHTML = '';
      return;
    }
    box.innerHTML = lines.map((l, i) => {
      const nm = esc(l.product_name || l.name || 'পণ্য');
      const q = Number(l.qty || 0).toFixed(2);
      const extra = [l.brand_model || l.model, l.serial_code || l.serial].filter(Boolean).join(' · ');
      return `<div class="pl-item"><strong>${i + 1}.</strong> ${nm} — (${q})${extra ? ` · ${esc(extra)}` : ''} · মোট ${Number(l.total || 0).toFixed(2)}</div>`;
    }).join('');
    setText('ip_prod_name', lines.map(l => l.product_name || l.name).filter(Boolean).join(', '));
    setText('ip_prod_model', '');
    setText('ip_prod_serial', '');
    setText('ip_prod_warranty', '');
  }

  function renderTerms() {
    const ol = document.getElementById('ip_terms');
    if (!ol) return;
    ol.innerHTML = termsCache.map(t => `<li>${esc(t)}</li>`).join('');
  }

  function populate(data) {
    const shop = shopBlock();
    setText('ip_shop_name', shop.name);
    setText('ip_shop_addr', shop.address ? `ঠিকানা: ${shop.address}` : '');
    setText('ip_shop_prop', shop.proprietor ? `প্রোপাইটর: ${shop.proprietor}` : '');
    setText('ip_shop_phone', shop.phone ? `মোবাইল: ${shop.phone}` : '');

    setText('ip_form_title', data.form_type || 'কিস্তি বিক্রয় ফরম');
    setText('ip_member_no', data.member_no || '');
    setText('ip_date', fmtDateBn(data.contract_date));

    setText('ip_cust_name', data.cust_name || '');
    setText('ip_cust_father', data.cust_father || '');
    setText('ip_cust_mother', data.cust_mother || '');
    setText('ip_cust_address', data.cust_address || '');
    setText('ip_cust_nid', data.cust_nid || '');
    setText('ip_cust_phone', data.cust_phone || '');

    renderProductLines(data.products || []);

    setText('ip_total_price', data.total_price != null ? Number(data.total_price).toFixed(2) : '');
    setText('ip_down_payment', data.down_payment != null ? Number(data.down_payment).toFixed(2) : '');
    setText('ip_due_amount', data.due_amount != null ? Number(data.due_amount).toFixed(2) : '');
    setText('ip_total_installments', data.installment_count != null ? String(data.installment_count) : '');
    setText('ip_installment_amount', data.installment_amount != null ? Number(data.installment_amount).toFixed(2) : '');
    setText('ip_first_date', fmtDateBn(data.first_date));
    setText('ip_last_date', fmtDateBn(data.last_date));

    setText('ip_guar_name', data.guar_name || '');
    setText('ip_guar_address', data.guar_address || '');
    setText('ip_guar_phone', data.guar_phone || '');
    setText('ip_guar_relation', data.guar_relation || '');

    const img = document.getElementById('ip_photo');
    const ph = document.getElementById('ip_photo_ph');
    if (data.photoUrl) {
      img.src = data.photoUrl;
      img.style.display = 'block';
      img.classList.remove('hidden');
      if (ph) ph.style.display = 'none';
    } else {
      img.style.display = 'none';
      img.classList.add('hidden');
      img.removeAttribute('src');
      if (ph) ph.style.display = 'flex';
    }

    renderTerms();
  }

  function printDoc(title) {
    if (typeof printJS !== 'function') {
      HKPage?.toast?.('প্রিন্ট লাইব্রেরি লোড হয়নি', false);
      return;
    }
    printJS({
      printable: 'instPrintArea',
      type: 'html',
      scanStyles: false,
      honorColor: true,
      honorMarginPadding: true,
      css: [
        'https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&family=Noto+Sans+Bengali:wght@400;500;600;700&display=swap',
        `${location.origin}/static/ui/hk-inst-form-print.css?v=1`,
      ],
      documentTitle: title || 'Kisti_Form',
    });
  }

  function previewDoc() {
    const html = document.getElementById('instPrintArea')?.innerHTML || '';
    const win = window.open('', '_blank');
    if (!win) return;
    win.document.write('<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8"><title>প্রিভিউ</title>');
    win.document.write('<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&family=Noto+Sans+Bengali:wght@400;500;600;700&display=swap" rel="stylesheet">');
    win.document.write(`<link rel="stylesheet" href="${location.origin}/static/ui/hk-inst-form-print.css?v=1">`);
    win.document.write('</head><body>');
    win.document.write(html);
    win.document.write('</body></html>');
    win.document.close();
  }

  return { loadMeta, populate, printDoc, previewDoc, fmtDateBn };
})();
