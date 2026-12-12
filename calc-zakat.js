/* ============================================================
   حاسبات الخليج — حاسبة الزكاة (calc-zakat.js)
   الحساب كله داخل المتصفح. لا يُرسَل أي مبلغ.
   الأسعار: Gold-API للذهب والفضة (نفس مصدر صفحات الذهب)،
   وExchangeRate-API للتحويل. كل سعر يُعرض مع وقت تحديثه.
   القواعد والخلافات في calc-zakat.json.
   ============================================================ */
(function () {
  'use strict';

  var D = null;
  var el = {
    form: document.getElementById('zk-form'),
    big: document.getElementById('zk-big'),
    unit: document.getElementById('zk-unit'),
    steps: document.getElementById('zk-steps'),
    note: document.getElementById('zk-note'),
    flag: document.getElementById('zk-flag'),
    copy: null,
    meta: document.getElementById('zk-meta'),
    prices: document.getElementById('zk-prices')
  };
  if (!el.form) { return; }

  var state = { goldOz: null, goldAt: null, silverOz: null, silverAt: null, fx: null, fxAt: null, fxSource: '', err: '' };

  var LATIN = { '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4', '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9' };
  function toLatin(s) { return String(s).replace(/[٠-٩]/g, function (d) { return LATIN[d]; }); }
  function num(raw) {
    var s = toLatin(raw || '').replace(/,/g, '').replace(/[^\d.]/g, '');
    if (s === '' || s === '.') { return 0; }
    var n = parseFloat(s);
    return (isFinite(n) && n >= 0) ? n : 0;
  }
  function fmt(v, dec) {
    if (!isFinite(v)) { return '–'; }
    dec = (dec === undefined) ? 2 : dec;
    try { return new Intl.NumberFormat('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }).format(v); }
    catch (e) { return v.toFixed(dec); }
  }
  function esc(s) {
    return String(s === undefined || s === null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function fmtDate(iso) {
    if (!iso) { return 'غير معروف'; }
    var d = new Date(iso);
    if (isNaN(d.getTime())) { return 'غير معروف'; }
    try {
      return new Intl.DateTimeFormat('ar', { dateStyle: 'long', timeStyle: 'short', numberingSystem: 'latn' }).format(d);
    } catch (e) { return d.toISOString().slice(0, 16).replace('T', ' '); }
  }
  function getJSON(url) {
    var ctrl = ('AbortController' in window) ? new AbortController() : null;
    var opts = { cache: 'no-store' };
    if (ctrl) { opts.signal = ctrl.signal; setTimeout(function () { ctrl.abort(); }, 9000); }
    return fetch(url, opts).then(function (r) { if (!r.ok) { throw new Error('HTTP ' + r.status); } return r.json(); });
  }

  /* ---------- النموذج ---------- */
  function renderForm() {
    var curOpts = D.currencies.map(function (c) {
      return '<option value="' + esc(c.code) + '">' + esc(c.ar) + ' (' + esc(c.code) + ')</option>';
    }).join('');
    var karatOpts = (D.karats || [24]).map(function (k) {
      return '<option value="' + k + '"' + (k === 24 ? '' : '') + '>عيار ' + k + '</option>';
    }).join('');
    el.form.innerHTML =
      '<h2>بيانات المال</h2>' +
      '<div class="calc-field"><label for="zk-cur">العملة</label><select id="zk-cur">' + curOpts + '</select>' +
      '<span class="hint">تُحوّل بها أسعار الذهب والفضة إلى عملتك</span></div>' +
      '<div class="calc-row">' +
      '<div class="calc-field"><label for="zk-cash">النقد والحسابات البنكية</label>' +
      '<input id="zk-cash" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0"></div>' +
      '<div class="calc-field"><label for="zk-save">المدخرات والودائع</label>' +
      '<input id="zk-save" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0"></div>' +
      '</div>' +
      '<div class="calc-row">' +
      '<div class="calc-field"><label for="zk-rec">أموال لك عند الناس (مرجوة)</label>' +
      '<input id="zk-rec" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0"></div>' +
      '<div class="calc-field"><label for="zk-debt">ديون عليك حالة</label>' +
      '<input id="zk-debt" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0"></div>' +
      '</div>' +
      '<div class="calc-row">' +
      '<div class="calc-field"><label for="zk-gold">وزن الذهب (جرام)</label>' +
      '<input id="zk-gold" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0"></div>' +
      '<div class="calc-field"><label for="zk-karat">عيار الذهب</label><select id="zk-karat">' + karatOpts + '</select></div>' +
      '</div>' +
      '<div class="calc-field"><label for="zk-silver">وزن الفضة (جرام)</label>' +
      '<input id="zk-silver" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0"></div>' +
      '<div class="calc-field"><label for="zk-nisab">النصاب الذي تعتمده</label>' +
      '<select id="zk-nisab"><option value="silver">نصاب الفضة (595 جرامًا)</option>' +
      '<option value="gold">نصاب الذهب (85 جرامًا)</option></select>' +
      '<span class="hint">الاثنان معروفان، والاختيار لك كما في المسائل الخلافية أدناه.</span></div>' +
      '<label class="calc-check"><input type="checkbox" id="zk-hawl"><span>حال على المال حول قمري كامل وهو بالغ النصاب</span></label>' +
      '<div class="calc-actions">' +
      '<button class="calc-btn" id="zk-do" type="button">احسب الزكاة</button>' +
      '<button class="calc-btn-ghost" id="zk-copy" type="button">نسخ النتيجة</button>' +
      '</div>';
    el.copy = document.getElementById('zk-copy');
    ['zk-cur', 'zk-cash', 'zk-save', 'zk-rec', 'zk-debt', 'zk-gold', 'zk-karat', 'zk-silver', 'zk-nisab', 'zk-hawl'].forEach(function (id) {
      var n = document.getElementById(id);
      if (n) { n.addEventListener('input', run); n.addEventListener('change', run); }
    });
    document.getElementById('zk-do').addEventListener('click', run);
    if (el.copy) { el.copy.addEventListener('click', copyResult); }
  }

  /* ---------- الأسعار ---------- */
  function loadPrices() {
    return Promise.all([
      getJSON(D.metals.gold_endpoint).catch(function () { return null; }),
      getJSON(D.metals.silver_endpoint).catch(function () { return null; }),
      getJSON(D.fx.endpoint).catch(function () { return null; })
    ]).then(function (res) {
      var g = res[0], s = res[1], f = res[2];
      if (g && isFinite(g.price)) { state.goldOz = g.price; state.goldAt = g.updatedAt; }
      if (s && isFinite(s.price)) { state.silverOz = s.price; state.silverAt = s.updatedAt; }
      if (f && f.rates) { state.fx = f.rates; state.fxAt = f.time_last_update_utc; state.fxSource = D.fx.source; }
      renderPrices();
      run();
    });
  }

  function renderPrices() {
    if (!el.prices) { return; }
    var oz = D.metals.ounce_grams;
    var parts = [];
    if (state.goldOz) {
      parts.push('الذهب: <b>' + fmt(state.goldOz) + '</b> دولار للأونصة، أي <b>' + fmt(state.goldOz / oz) + '</b> دولار للجرام · آخر تحديث ' + esc(fmtDate(state.goldAt)));
    }
    if (state.silverOz) {
      parts.push('الفضة: <b>' + fmt(state.silverOz) + '</b> دولار للأونصة، أي <b>' + fmt(state.silverOz / oz, 3) + '</b> دولار للجرام · آخر تحديث ' + esc(fmtDate(state.silverAt)));
    }
    if (state.fx) {
      parts.push('سعر الصرف: ' + esc(state.fxSource) + ' · آخر تحديث ' + esc(fmtDate(state.fxAt)));
    }
    if (!parts.length) { parts.push('تعذّر جلب الأسعار الآن. لن تُعرض نتيجة بدون سعر، لأن النصاب لا يُحسب بدونه.'); }
    el.prices.innerHTML = parts.map(function (p) { return '<li>' + p + '</li>'; }).join('');
  }

  /* ---------- الحساب ---------- */
  function run() {
    if (!D) { return; }
    var cur = (document.getElementById('zk-cur') || {}).value || 'SAR';
    var rate = state.fx ? state.fx[cur] : null;
    var oz = D.metals.ounce_grams;

    var cash = num((document.getElementById('zk-cash') || {}).value);
    var save = num((document.getElementById('zk-save') || {}).value);
    var rec = num((document.getElementById('zk-rec') || {}).value);
    var debt = num((document.getElementById('zk-debt') || {}).value);
    var goldG = num((document.getElementById('zk-gold') || {}).value);
    var karat = parseFloat((document.getElementById('zk-karat') || {}).value || '24');
    var silverG = num((document.getElementById('zk-silver') || {}).value);
    var basis = (document.getElementById('zk-nisab') || {}).value || 'silver';
    var hawl = !!(document.getElementById('zk-hawl') || {}).checked;

    if (!state.goldOz || !state.silverOz || !rate) {
      el.big.textContent = '–';
      el.unit.textContent = '';
      el.steps.innerHTML = '';
      setFlag('warn', 'لا تُعرض نتيجة بدون سعر معدن وسعر صرف. أعد المحاولة بعد قليل، أو راجع سعر الذهب في صفحة الذهب.');
      return;
    }

    var goldGramCur = state.goldOz / oz * rate;
    var silverGramCur = state.silverOz / oz * rate;
    var goldValue = goldG * goldGramCur * (karat / 24);
    var silverValue = silverG * silverGramCur;
    var assets = cash + save + rec + goldValue + silverValue;
    var base = assets - debt;
    if (base < 0) { base = 0; }

    var nisabValue = (basis === 'gold')
      ? D.nisab.gold_grams * goldGramCur
      : D.nisab.silver_grams * silverGramCur;
    var otherNisab = (basis === 'gold')
      ? D.nisab.silver_grams * silverGramCur
      : D.nisab.gold_grams * goldGramCur;

    var reached = base >= nisabValue;
    var due = (reached && hawl) ? base * D.rate_percent / 100 : 0;

    var rows = [];
    rows.push({ label: 'قيمة الذهب', detail: fmt(goldG, 3) + ' جرام × ' + fmt(goldGramCur) + ' (' + karat + ') = ' + fmt(goldValue), value: goldValue });
    rows.push({ label: 'قيمة الفضة', detail: fmt(silverG, 3) + ' جرام × ' + fmt(silverGramCur, 3) + ' = ' + fmt(silverValue), value: silverValue });
    rows.push({ label: 'مجموع الأموال الزكوية', detail: 'نقد ومدخرات وأموال مرجوة وذهب وفضة', value: assets });
    if (debt > 0) { rows.push({ label: 'الديون الحالة', detail: 'تُخصم من المجموع', value: -debt }); }
    rows.push({ label: 'الوعاء الزكوي', detail: 'ما يُحسب عليه النصاب', value: base });
    rows.push({
      label: 'النصاب المعتمد',
      detail: (basis === 'gold' ? D.nisab.gold_grams + ' جرامًا ذهبًا' : D.nisab.silver_grams + ' جرامًا فضة') +
        ' = ' + fmt(nisabValue) + ' ' + cur + ' · والنصاب الآخر = ' + fmt(otherNisab) + ' ' + cur,
      value: nisabValue
    });
    rows.push({ label: 'هل بلغ المال النصاب؟', detail: reached ? 'نعم، الوعاء أكبر من النصاب' : 'لا، الوعاء أقل من النصاب', value: null });
    rows.push({ label: 'النسبة', detail: D.rate_percent + '% من الوعاء الزكوي', value: null });
    if (reached) {
      rows.push({
        label: hawl ? 'الزكاة المستحقة' : 'الزكاة عند اكتمال الحول',
        detail: hawl ? 'بلغ النصاب وحال عليه الحول' : 'لم يحل الحول بعد، فالمبلغ غير واجب الآن',
        value: base * D.rate_percent / 100
      });
    }

    el.big.textContent = fmt(due);
    el.unit.textContent = (D.currencies.filter(function (c) { return c.code === cur; })[0] || {}).ar + ' (' + cur + ')';
    el.steps.innerHTML = rows.map(function (s) {
      var v = (s.value === null) ? '' : '<span class="amt">' + (s.value < 0 ? '−' : '') + fmt(Math.abs(s.value)) + '</span>';
      return '<li><span class="lbl">' + esc(s.label) + v + '</span><span class="dtl">' + esc(s.detail) + '</span></li>';
    }).join('');

    var notes = [];
    if (!reached) {
      notes.push('مالك أقل من النصاب، فلا زكاة فيه الآن. أعد الحساب إن زاد مالك.');
    } else if (!hawl) {
      notes.push('المال بلغ النصاب لكن الحول لم يكتمل، فالمبلغ المعروض هو ما سيستحق عند اكتماله، وليس واجبًا الآن.');
    } else {
      notes.push('الزكاة ربع العشر (2.5%) من الوعاء الزكوي بعد خصم الديون الحالة.');
    }
    notes.push('سعر المعدن المستخدم هو سعر اللحظة المذكور أعلاه، وليس سعر المصنعية.');
    (D.assumptions_ar || []).forEach(function (x) { notes.push(x); });
    (D.limitations_ar || []).forEach(function (x) { notes.push(x); });
    el.note.innerHTML = notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('');
    setFlag('', '');
    if (el.meta) {
      el.meta.textContent = 'آخر مراجعة للقواعد: ' + D.reviewed + ' · أسعار الذهب والفضة: ' + fmtDate(state.goldAt);
    }
  }

  function setFlag(kind, html) {
    if (!el.flag) { return; }
    if (!html) { el.flag.className = 'calc-flag'; el.flag.innerHTML = ''; return; }
    el.flag.className = 'calc-flag show ' + kind;
    el.flag.innerHTML = html;
  }

  function copyResult() {
    var cur = (document.getElementById('zk-cur') || {}).value || 'SAR';
    var text = 'الزكاة التقديرية: ' + el.big.textContent + ' ' + cur + '\n' +
      (el.steps.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 400) + '\n' +
      'أسعار: ' + D.metals.source + ' · ' + fmtDate(state.goldAt) + '\n' +
      'تقديري · حاسبات الخليج، هلا بالخليج';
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

  function init() {
    getJSON('calc-zakat.json').then(function (j) {
      D = j;
      renderForm();
      return loadPrices();
    }).catch(function () {
      el.form.innerHTML = '<h2>تعذّر تحميل قواعد الحاسبة</h2><p class="hint">أعد تحميل الصفحة، والقواعد منشورة نصًا أسفل الصفحة.</p>';
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
