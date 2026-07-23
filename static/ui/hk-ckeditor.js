/**
 * Hisab Khata — CKEditor 5 Classic
 * <textarea data-ckeditor></textarea> → auto mount
 * HKEditor.mount(el) / mountAll() / sync(form) / setData(el, html)
 */
(function (global) {
  const CDN_JS = 'https://cdn.ckeditor.com/ckeditor5/41.4.2/classic/ckeditor.js';
  const editors = new WeakMap();
  let loadPromise = null;

  function ensureAssets() {
    if (global.ClassicEditor) return Promise.resolve(global.ClassicEditor);
    if (loadPromise) return loadPromise;
    loadPromise = new Promise((resolve, reject) => {
      const existing = document.querySelector('script[data-hk-ckeditor-js]');
      if (existing) {
        const done = () => (global.ClassicEditor ? resolve(global.ClassicEditor) : reject(new Error('CKEditor missing')));
        existing.addEventListener('load', done);
        existing.addEventListener('error', reject);
        if (global.ClassicEditor) done();
        return;
      }
      const s = document.createElement('script');
      s.src = CDN_JS;
      s.async = true;
      s.setAttribute('data-hk-ckeditor-js', '1');
      s.onload = () => resolve(global.ClassicEditor);
      s.onerror = () => reject(new Error('CKEditor 5 লোড ব্যর্থ'));
      document.head.appendChild(s);
    });
    return loadPromise;
  }

  function toolbarConfig(readonly) {
    if (readonly) return [];
    return [
      'heading', '|',
      'bold', 'italic', 'link', '|',
      'bulletedList', 'numberedList', 'blockQuote', '|',
      'undo', 'redo',
    ];
  }

  async function mount(el, opts = {}) {
    const textarea = typeof el === 'string' ? document.querySelector(el) : el;
    if (!textarea || textarea.tagName !== 'TEXTAREA') return null;
    if (editors.has(textarea)) return editors.get(textarea);

    const ClassicEditor = await ensureAssets();
    const readonly = !!(
      opts.readOnly
      || textarea.hasAttribute('readonly')
      || textarea.disabled
    );

    const editor = await ClassicEditor.create(textarea, {
      placeholder: textarea.getAttribute('placeholder') || '',
      toolbar: toolbarConfig(readonly),
      ...(opts.config || {}),
    });

    editors.set(textarea, editor);
    textarea.dataset.ckeditorReady = '1';

    if (readonly) {
      editor.enableReadOnlyMode('hk-readonly');
    }

    editor.model.document.on('change:data', () => {
      try { editor.updateSourceElement(); } catch (_) {}
    });

    return editor;
  }

  async function mountAll(root = document) {
    const nodes = [...root.querySelectorAll('textarea[data-ckeditor]:not([data-ck-lazy])')];
    // explicit root panel may include lazy fields (tab open)
    if (root !== document && root.querySelectorAll) {
      const lazyInRoot = [...root.querySelectorAll('textarea[data-ckeditor][data-ck-lazy]')];
      for (const ta of lazyInRoot) {
        if (!nodes.includes(ta)) nodes.push(ta);
      }
    }
    const out = [];
    for (const ta of nodes) {
      try {
        out.push(await mount(ta));
      } catch (e) {
        console.error('CKEditor mount failed', ta.name || ta.id, e);
      }
    }
    return out;
  }

  function get(el) {
    const textarea = typeof el === 'string' ? document.querySelector(el) : el;
    return textarea ? editors.get(textarea) : null;
  }

  function sync(formOrEl) {
    const root = formOrEl || document;
    if (!root.querySelectorAll) return;
    root.querySelectorAll('textarea[data-ckeditor]').forEach((ta) => {
      const ed = editors.get(ta);
      if (ed) {
        try { ed.updateSourceElement(); } catch (_) {}
      }
    });
  }

  async function setData(el, html) {
    const textarea = typeof el === 'string' ? document.querySelector(el) : el;
    if (!textarea) return;
    let ed = editors.get(textarea);
    if (!ed) ed = await mount(textarea);
    if (ed) {
      ed.setData(html == null ? '' : String(html));
      try { ed.updateSourceElement(); } catch (_) {}
    } else {
      textarea.value = html == null ? '' : String(html);
    }
  }

  function destroy(el) {
    const textarea = typeof el === 'string' ? document.querySelector(el) : el;
    const ed = textarea && editors.get(textarea);
    if (!ed) return;
    ed.destroy().catch(() => {});
    editors.delete(textarea);
    delete textarea.dataset.ckeditorReady;
  }

  global.HKEditor = { mount, mountAll, get, sync, setData, destroy, ensureAssets };

  function autoMount() {
    // data-ck-lazy = ট্যাব/প্যানেল ওপেন হলে ম্যানুয়ালি mount
    const nodes = document.querySelectorAll('textarea[data-ckeditor]:not([data-ck-lazy])');
    if (!nodes.length) return;
    mountAll().catch((e) => console.error(e));
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoMount);
  } else {
    autoMount();
  }
})(window);
