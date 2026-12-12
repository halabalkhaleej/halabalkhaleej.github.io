/* ============================================================
   حاسبات الخليج — صافي الراتب (calc-salary.js)
   الحساب كله داخل المتصفح. لا يُرسَل أي مبلغ.
   قواعد كل دولة في calc-salary-<code>.json، وكل نسبة فيها تحمل
   مصدرها وتاريخ قراءتها والسنة التي تنطبق عليها.
   ============================================================ */
(function () {
  'use strict';

  var CODES = ['sa', 'ae', 'qa', 'om'];
  var cache = {};
  var current = 'sa';

  var el = {
    tabs: document.getElementById('sal-tabs'),
    form: document.getElementById('sal-form'),
    big: document.getElementById('sal-big'),
    unit: document.getElementById('sal-unit'),
    steps: document.getElementById('sal-steps'),
    note: document.getElementById('sal-note'),
    flag: document.getElementById('sal-flag'),
    copy: null,
    law: document.getElementById('sal-law'),
    meta: document.getElementById('sal-meta')
  };
  if (!el.tabs || !el.form) { return; }

  var LATIN = { '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4', '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9' };
  function toLatin(s) { return String(s).replace(/[٠-٩]/g, function (d) { return LATIN[d]; }); }
  function num(raw) {
    var s = toLatin(raw).replace(/,/g, '').replace(/[^\d.]/g, '');
    if (s === '' || s === '.') { return null; }
    var n = parseFloat(s);
    if (!isFinite(n) || n < 0 || n > 1e9) { return null; }
    return n;
  }
  function fmt(v, dec) {
    if (!isFinite(v)) { return '–'; }
    dec = (dec === undefined) ? 2 : dec;
    try { return new Intl.NumberFormat('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }).format(v); }
    catch (e) { return v.toFixed(dec); }
  }
  function esc(s) {
    return String(s === undefined || s === null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function loadRules(code) {
    if (cache[code]) { return Promise.resolve(cache[code]); }
    return fetch('calc-salary-' + code + '.json', { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) { throw new Error('HTTP ' + r.status); } return r.json(); })
      .then(function (j) { cache[code] = j; return j; });
  }

  /* ---------- النموذج ---------- */
  function renderForm(r) {
    var curAr = esc(r.currency_ar);
    var cats = '<option value="">اختر الفئة…</option>' + (r.categories || []).map(function (c) {
      return '<option value="' + esc(c.id) + '">' + esc(c.label_ar) + '</option>';
    }).join('');
    el.form.innerHTML =
      '<h2>بيانات الراتب في ' + esc(r.name_ar) + '</h2>' +
      '<div class="calc-field"><label for="sal-cat">فئة العامل</label>' +
      '<select id="sal-cat">' + cats + '</select>' +
      '<span class="hint">الفئة تحدد هل تُستقطع منك اشتراكات تأمينات أم لا.</span></div>' +
      '<div class="calc-row">' +
      '<div class="calc-field"><label for="sal-basic">الراتب الأساسي</label>' +
      '<input id="sal-basic" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
      '<span class="hint">' + curAr + ' شهريًا</span></div>' +
      '<div class="calc-field"><label for="sal-allow">البدلات</label>' +
      '<input id="sal-allow" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
      '<span class="hint">سكن ونقل وغيرها</span></div>' +
      '</div>' +
      '<div class="calc-row">' +
      '<div class="calc-field"><label for="sal-bonus">مكافآت شهرية ثابتة</label>' +
      '<input id="sal-bonus" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
      '<span class="hint">اتركها صفرًا إن لم توجد</span></div>' +
      '<div class="calc-field"><label for="sal-other">استقطاعات أخرى</label>' +
      '<input id="sal-other" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
      '<span class="hint">قروض أو تأمين صحي أو غياب</span></div>' +
      '</div>' +
      '<label class="calc-check"><input type="checkbox" id="sal-override">' +
      '<span>الأجر الخاضع للاشتراك مختلف عن الإجمالي (أدخله يدويًا)</span></label>' +
      '<div class="calc-field" id="sal-base-wrap" style="display:none">' +
      '<label for="sal-base">الأجر الخاضع للاشتراك</label>' +
      '<input id="sal-base" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
      '<span class="hint">كما يظهر في قسيمة الراتب أو في حساب التأمينات</span></div>' +
      '<div class="calc-actions">' +
      '<button class="calc-btn" id="sal-do" type="button">احسب الصافي</button>' +
      '<button class="calc-btn-ghost" id="sal-copy" type="button">نسخ النتيجة</button>' +
      '</div>';
    el.copy = document.getElementById('sal-copy');

    var ids = ['sal-cat', 'sal-basic', 'sal-allow', 'sal-bonus', 'sal-other', 'sal-base'];
    ids.forEach(function (id) {
      var n = document.getElementById(id);
      if (n) { n.addEventListener('input', function () { run(); }); n.addEventListener('change', function () { run(); }); }
    });
    var ov = document.getElementById('sal-override');
    if (ov) {
      ov.addEventListener('change', function () {
        document.getElementById('sal-base-wrap').style.display = ov.checked ? 'block' : 'none';
        run();
      });
    }
    document.getElementById('sal-do').addEventListener('click', run);
    if (el.copy) { el.copy.addEventListener('click', copyResult); }
  }

  function readInput(r) {
    var catId = (document.getElementById('sal-cat') || {}).value;
    var cat = null;
    (r.categories || []).forEach(function (c) { if (c.id === catId) { cat = c; } });
    var basic = num((document.getElementById('sal-basic') || {}).value) || 0;
    var allow = num((document.getElementById('sal-allow') || {}).value) || 0;
    var bonus = num((document.getElementById('sal-bonus') || {}).value) || 0;
    var other = num((document.getElementById('sal-other') || {}).value) || 0;
    var ov = document.getElementById('sal-override');
    var baseOverride = null;
    if (ov && ov.checked) {
      var b = num((document.getElementById('sal-base') || {}).value);
      if (b !== null) { baseOverride = b; }
    }
    return { cat: cat, basic: basic, allow: allow, bonus: bonus, other: other, baseOverride: baseOverride };
  }

  /* ---------- الحساب ---------- */
  function compute(r, input) {
    var gross = input.basic + input.allow + input.bonus;
    var base = (input.baseOverride !== null) ? input.baseOverride : gross;
    if (r.cap_wage && base > r.cap_wage) { base = r.cap_wage; }
    var rate = input.cat ? input.cat.employee_rate : 0;
    var erate = input.cat ? input.cat.employer_rate : 0;
    var contrib = base * rate / 100;
    var employer = base * erate / 100;
    var tax = gross * (r.income_tax_rate || 0) / 100;
    var net = gross - contrib - tax - input.other;
    return {
      gross: gross, base: base, rate: rate, erate: erate,
      contrib: contrib, employer: employer, tax: tax, other: input.other, net: net
    };
  }

  function setFlag(kind, html) {
    if (!el.flag) { return; }
    if (!html) { el.flag.className = 'calc-flag'; el.flag.innerHTML = ''; return; }
    el.flag.className = 'calc-flag show ' + kind;
    el.flag.innerHTML = html;
  }

  function run() {
    var r = cache[current];
    if (!r) { return; }
    var input = readInput(r);
    if (!input.cat) {
      el.big.textContent = '–';
      el.unit.textContent = '';
      el.steps.innerHTML = '';
      setFlag('warn', 'اختر فئة العامل أولًا: هي التي تحدد هل تُستقطع منك اشتراكات تأمينات أم لا.');
      return;
    }
    var res = compute(r, input);
    var cur = r.currency;

    if (res.gross <= 0) {
      el.big.textContent = '–';
      el.unit.textContent = '';
      el.steps.innerHTML = '';
      setFlag('warn', 'أدخل الراتب الأساسي على الأقل.');
      return;
    }

    el.big.textContent = fmt(res.net);
    el.unit.textContent = r.currency_ar + ' (' + cur + ')';

    var rows = [];
    rows.push({ label: 'الراتب الإجمالي', detail: 'أساسي ' + fmt(input.basic) + ' + بدلات ' + fmt(input.allow) + ' + مكافآت ' + fmt(input.bonus), value: res.gross });
    rows.push({ label: 'الأجر الخاضع للاشتراك', detail: fmt(res.base) + ' ' + cur + (r.cap_wage && res.base === r.cap_wage ? ' (بعد تطبيق سقف ' + fmt(r.cap_wage, 0) + ')' : ''), value: null });
    rows.push({
      label: 'التأمينات الاجتماعية: حصتك',
      detail: fmt(res.rate, res.rate % 1 === 0 ? 0 : 1) + '% × ' + fmt(res.base) + ' = ' + fmt(res.contrib) + ' ' + cur,
      value: -res.contrib
    });
    if (res.tax > 0) {
      rows.push({ label: 'ضريبة الدخل', detail: fmt(r.income_tax_rate, 1) + '%', value: -res.tax });
    }
    if (input.other > 0) {
      rows.push({ label: 'استقطاعات أخرى', detail: 'ما أدخلته', value: -input.other });
    }
    rows.push({ label: 'الصافي', detail: 'الإجمالي ناقص الاستقطاعات', value: res.net });

    el.steps.innerHTML = rows.map(function (s) {
      var v = (s.value === null) ? '' : '<span class="amt">' + (s.value < 0 ? '−' : '') + fmt(Math.abs(s.value)) + '</span>';
      return '<li><span class="lbl">' + esc(s.label) + v + '</span><span class="dtl">' + esc(s.detail) + '</span></li>';
    }).join('');

    var notes = [];
    if (res.employer > 0) {
      notes.push('على صاحب العمل ' + fmt(res.employer) + ' ' + cur + ' عنك، ولا تُخصم من راتبك.');
    }
    notes.push('النسبة المطبقة ' + fmt(res.rate, 1) + '% وهي النسبة المنشورة لهذه السنة (' + r.rates_as_of + '). النسب تتغير بالسنوات، والصفحة تعرض تاريخ آخر قراءة لها.');
    (r.assumptions_ar || []).forEach(function (x) { notes.push(x); });
    (r.limitations_ar || []).forEach(function (x) { notes.push(x); });
    el.note.innerHTML = notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('');

    setFlag('', '');
    if (res.net < 0) { setFlag('warn', 'الاستقطاعات أكبر من الإجمالي. راجع الأرقام المدخلة.'); }
  }

  function copyResult() {
    var r = cache[current];
    if (!r) { return; }
    var input = readInput(r);
    var res = compute(r, input);
    if (res.gross <= 0) { return; }
    var lines = [
      'صافي الراتب التقديري في ' + r.name_ar + ': ' + fmt(res.net) + ' ' + r.currency,
      'الإجمالي: ' + fmt(res.gross) + ' ' + r.currency,
      'التأمينات (حصتي): ' + fmt(res.contrib) + ' ' + r.currency + ' بنسبة ' + fmt(res.rate, 1) + '%',
      'استقطاعات أخرى: ' + fmt(res.other) + ' ' + r.currency,
      'السند: ' + r.law.title_ar + ' · ' + r.law.instrument_ar,
      'المصدر: ' + (r.sources && r.sources[0] ? r.sources[0].url : '') + ' · قُرئ في ' + r.reviewed,
      'تقديري · حاسبات الخليج، هلا بالخليج'
    ];
    var text = lines.join('\n');
    function done(ok) {
      if (!el.copy) { return; }
      var old = el.copy.textContent;
      el.copy.textContent = ok ? 'تم النسخ' : 'تعذّر النسخ';
      setTimeout(function () { el.copy.textContent = old; }, 1800);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      return;
    }
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta); done(ok);
    } catch (e) { done(false); }
  }

  function selectCountry(code) {
    current = code;
    Array.prototype.forEach.call(el.tabs.querySelectorAll('[data-country]'), function (b) {
      b.classList.toggle('on', b.getAttribute('data-country') === code);
      b.setAttribute('aria-pressed', b.getAttribute('data-country') === code ? 'true' : 'false');
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-salary-section]'), function (d) {
      if (d.getAttribute('data-salary-section') === code) { d.setAttribute('open', ''); }
    });
    el.big.textContent = '–'; el.unit.textContent = ''; el.steps.innerHTML = ''; el.note.innerHTML = '';
    setFlag('', '');
    el.form.innerHTML = '<h2>جارٍ تحميل قواعد ' + code.toUpperCase() + '…</h2>';
    loadRules(code).then(function (r) {
      renderForm(r);
      if (el.law) {
        el.law.innerHTML = 'السند: ' + esc(r.law.title_ar) + ' · ' + esc(r.law.instrument_ar) +
          ' · <a href="' + esc(r.law.url) + '" rel="noopener" target="_blank">' + esc(r.law.url_label_ar || 'المصدر') + '</a>';
      }
      if (el.meta) { el.meta.textContent = 'آخر قراءة للنسب: ' + r.reviewed + ' · النسبة المنشورة بتاريخ: ' + r.rates_as_of; }
      run();
    }).catch(function () {
      el.form.innerHTML = '<h2>تعذّر تحميل قواعد هذه الدولة</h2><p class="hint">أعد تحميل الصفحة، وإن تكرر فالقواعد منشورة نصًا أسفل الصفحة مع مصادرها.</p>';
    });
  }

  function init() {
    el.tabs.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-country]') : null;
      if (!b) { return; }
      selectCountry(b.getAttribute('data-country'));
    });
    selectCountry(current);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
