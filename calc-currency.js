/* ============================================================
   حاسبات الخليج · محوّل العملات (calc-currency.js)
   كل الحساب داخل المتصفح. لا يُرسَل المبلغ ولا أي بيانات مالية
   إلى أي جهة؛ الطلب الوحيد على الشبكة هو جدول أسعار العملات.
   المصدر الأساسي: ExchangeRate-API (open.er-api.com) · مجاني بلا مفتاح.
   المصدر الاحتياطي: FloatRates.
   قائمة العملات ومعرّفاتها تأتي من الصفحة نفسها (خيارات القوائم)،
   حتى لا تتكرر القائمة في مكانين.
   ============================================================ */
(function () {
  'use strict';

  var D = {
    primary: { name: 'ExchangeRate-API', host: 'open.er-api.com', endpoint: 'https://open.er-api.com/v6/latest/USD' },
    backup: { name: 'FloatRates', host: 'floatrates.com', endpoint: 'https://www.floatrates.com/daily/usd.json' },
    cacheKey: 'hala_calc_rates_v1',
    cacheMinutes: 30,
    staleHours: 24,
    fetchTimeoutMs: 8000,
    tableOrder: ['SAR', 'AED', 'QAR', 'KWD', 'BHD', 'OMR', 'EGP', 'USD', 'EUR', 'GBP', 'INR', 'PKR', 'PHP']
  };

  var el = {
    amount: document.getElementById('calc-amount'),
    from: document.getElementById('calc-from'),
    to: document.getElementById('calc-to'),
    swap: document.getElementById('calc-swap'),
    calc: document.getElementById('calc-do'),
    copy: document.getElementById('calc-copy'),
    amountErr: document.getElementById('calc-amount-err'),
    big: document.getElementById('calc-big'),
    sub: document.getElementById('calc-sub'),
    meta: document.getElementById('calc-meta'),
    flag: document.getElementById('calc-flag'),
    table: document.getElementById('calc-table'),
    tableCap: document.getElementById('calc-table-cap')
  };
  if (!el.amount || !el.from || !el.to) { return; }

  /* ما يبنيه الخادم يبقى بديلًا ظاهرًا إن تعذّر كل شيء */
  var staticTable = el.table ? el.table.innerHTML : '';
  var staticCap = el.tableCap ? el.tableCap.innerHTML : '';

  var NAMES = {};
  [el.from, el.to].forEach(function (sel) {
    Array.prototype.forEach.call(sel.options, function (o) {
      if (!o.value) { return; }
      NAMES[o.value] = o.text.replace(/\s*[·–·-]\s*[A-Z]{3}\s*$/, '').trim();
    });
  });

  var state = { rates: null, sourceName: '', sourceHost: '', lastUpdate: null, fetchedAt: null, live: false };

  var LATIN = { '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4', '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9',
                '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4', '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9' };

  /* ---------- أدوات ---------- */
  function toLatin(s) { return String(s).replace(/[٠-٩۰-۹]/g, function (d) { return LATIN[d]; }); }

  function parseAmount(raw) {
    var s = toLatin(raw).replace(/,/g, '').replace(/[^\d.]/g, '');
    if (s === '' || s === '.') { return null; }
    var n = parseFloat(s);
    if (!isFinite(n) || n <= 0 || n > 1e12) { return null; }
    return n;
  }

  function fmt(n, maxFrac) {
    if (!isFinite(n)) { return '–'; }
    try { return new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: maxFrac }).format(n); }
    catch (e) { return n.toFixed(Math.min(maxFrac, 2)); }
  }

  function rateFrac(r) {
    if (!isFinite(r) || r === 0) { return 2; }
    var a = Math.abs(r);
    if (a >= 1000) { return 2; }
    if (a >= 1) { return 4; }
    if (a >= 0.01) { return 5; }
    return 7;
  }
  function fmtRate(r) { return fmt(r, rateFrac(r)); }

  function fmtDate(d, utc) {
    if (!(d instanceof Date) || isNaN(d.getTime())) { return '·'; }
    try {
      var o = { dateStyle: 'long', timeStyle: 'short', numberingSystem: 'latn' };
      if (utc) { o.timeZone = 'UTC'; }
      return new Intl.DateTimeFormat('ar', o).format(d);
    } catch (e) {
      return d.toISOString().replace('T', ' ').slice(0, 16) + (utc ? ' UTC' : '');
    }
  }

  function ageHours(d) { return (d instanceof Date) ? (Date.now() - d.getTime()) / 3600000 : Infinity; }
  function nameOf(code) { return NAMES[code] || code; }

  function parseDate(s) {
    if (!s) { return null; }
    var d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
  }

  /* ---------- التخزين المؤقت ---------- */
  function readCache() {
    try {
      var raw = window.localStorage.getItem(D.cacheKey);
      if (!raw) { return null; }
      var c = JSON.parse(raw);
      if (!c || !c.rates || !c.rates.USD) { return null; }
      return { rates: c.rates, sourceName: c.sourceName || '', sourceHost: c.sourceHost || '',
               lastUpdate: parseDate(c.lastUpdate), fetchedAt: parseDate(c.fetchedAt) };
    } catch (e) { return null; }
  }

  function writeCache(p) {
    try {
      window.localStorage.setItem(D.cacheKey, JSON.stringify({
        rates: p.rates, sourceName: p.sourceName, sourceHost: p.sourceHost,
        lastUpdate: p.lastUpdate ? p.lastUpdate.toISOString() : null,
        fetchedAt: p.fetchedAt ? p.fetchedAt.toISOString() : null
      }));
    } catch (e) { /* التخزين غير متاح: نكمل بلا حفظ */ }
  }

  /* ---------- الجلب ---------- */
  function fetchJSON(url) {
    var ctrl = ('AbortController' in window) ? new AbortController() : null;
    var timer = null;
    var opts = { cache: 'no-store', headers: { 'Accept': 'application/json' } };
    if (ctrl) {
      opts.signal = ctrl.signal;
      timer = setTimeout(function () { ctrl.abort(); }, D.fetchTimeoutMs);
    }
    return fetch(url, opts).then(function (r) {
      if (timer) { clearTimeout(timer); }
      if (!r.ok) { throw new Error('HTTP ' + r.status); }
      return r.json();
    }, function (e) {
      if (timer) { clearTimeout(timer); }
      throw e;
    });
  }

  function parsePrimary(j) {
    if (!j || j.result !== 'success' || !j.rates || typeof j.rates.USD !== 'number') {
      throw new Error('unexpected payload');
    }
    return { rates: j.rates, lastUpdate: parseDate(j.time_last_update_utc),
             sourceName: D.primary.name, sourceHost: D.primary.host };
  }

  function parseBackup(j) {
    var rates = { USD: 1 }, newest = null;
    Object.keys(j || {}).forEach(function (k) {
      var row = j[k];
      if (!row || !row.code) { return; }
      var v = parseFloat(row.rate);
      if (!isFinite(v) || v <= 0) { return; }
      rates[String(row.code).toUpperCase()] = v;
      var d = parseDate(row.date);
      if (d && (!newest || d > newest)) { newest = d; }
    });
    if (Object.keys(rates).length < 10) { throw new Error('unexpected payload'); }
    return { rates: rates, lastUpdate: newest, sourceName: D.backup.name, sourceHost: D.backup.host };
  }

  function setBusy(b) {
    if (!el.calc) { return; }
    el.calc.disabled = b;
    el.calc.textContent = b ? 'جارٍ التحديث…' : 'احسب';
  }

  function showFlag(kind, text) {
    if (!el.flag) { return; }
    el.flag.className = 'calc-flag show ' + kind;
    el.flag.textContent = text;
  }
  function hideFlag() {
    if (!el.flag) { return; }
    el.flag.className = 'calc-flag';
    el.flag.textContent = '';
  }

  function loadRates(force) {
    var cached = readCache();
    var fresh = cached && cached.fetchedAt && ageHours(cached.fetchedAt) * 60 < D.cacheMinutes;

    if (cached && fresh && !force) { apply(cached, true); return Promise.resolve(); }

    setBusy(true);
    return fetchJSON(D.primary.endpoint)
      .then(parsePrimary)
      .catch(function () { return fetchJSON(D.backup.endpoint).then(parseBackup); })
      .then(function (p) {
        p.fetchedAt = new Date();
        writeCache(p);
        apply(p, true);
      })
      .catch(function () {
        if (cached) { apply(cached, false); return; }
        /* لا سعر محفوظ: نُبقي ما بناه الخادم ظاهرًا، ونعلن الحالة بصراحة */
        state.rates = null;
        state.live = false;
        state.sourceName = '';
        state.lastUpdate = null;
        showFlag('bad', 'لا تتوفر أسعار محدَّثة الآن: تعذّر الوصول إلى مصدر الأسعار ولا يوجد سعر محفوظ على هذا الجهاز. الجدول أسفل الصفحة يعرض أسعار آخر تحديث ناجح وقت بناء الصفحة، وتاريخها مذكور معها. جرّب زر «احسب» بعد قليل.');
      })
      .then(function () { setBusy(false); });
  }

  function apply(p, isLive) {
    state.rates = p.rates;
    state.sourceName = p.sourceName;
    state.sourceHost = p.sourceHost;
    state.lastUpdate = p.lastUpdate;
    state.fetchedAt = p.fetchedAt || new Date();
    state.live = !!isLive;

    if (!isLive) {
      showFlag('warn', 'تعذّر تحديث الأسعار الآن، فالأسعار المعروضة محفوظة من آخر جلب ناجح بتاريخ ' +
        fmtDate(state.lastUpdate, false) + ' وليست محدَّثة. لا تعتمدها سعرًا حاليًا.');
    } else if (ageHours(state.lastUpdate) > D.staleHours) {
      showFlag('warn', 'آخر تحديث أعلنه المصدر أقدم من ' + D.staleHours + ' ساعة، فقد يكون السعر متأخرًا. تحقّق من البنك قبل أي تحويل فعلي.');
    } else {
      hideFlag();
    }
    renderResult();
    renderTable();
  }

  /* ---------- الحساب والعرض ---------- */
  function pairRate(from, to) {
    if (!state.rates) { return null; }
    if (from === to) { return 1; }
    var rf = state.rates[from], rt = state.rates[to];
    if (!isFinite(rf) || !isFinite(rt) || rf === 0) { return null; }
    return rt / rf;
  }

  function currentAmount() {
    var n = parseAmount(el.amount.value);
    if (n === null) {
      el.amount.setAttribute('aria-invalid', 'true');
      if (el.amountErr) { el.amountErr.classList.add('show'); }
      return null;
    }
    el.amount.removeAttribute('aria-invalid');
    if (el.amountErr) { el.amountErr.classList.remove('show'); }
    return n;
  }

  function renderResult() {
    var from = el.from.value, to = el.to.value;
    var amount = currentAmount();
    var rate = pairRate(from, to);

    if (amount === null) {
      el.big.textContent = '–';
      el.sub.textContent = 'أدخل مبلغًا صحيحًا أكبر من صفر.';
    } else if (rate === null) {
      el.big.textContent = '–';
      el.sub.textContent = 'لا يتوفر سعر صرف لهذا الزوج الآن.';
    } else {
      el.big.innerHTML = fmt(amount, 2) + ' <span class="unit">' + nameOf(from) + '</span> = ' +
        fmt(amount * rate, rateFrac(rate)) + ' <span class="unit">' + nameOf(to) + '</span>';
      el.sub.innerHTML = '1 ' + nameOf(from) + ' = <b>' + fmtRate(rate) + '</b> ' + nameOf(to) +
        ' · 1 ' + nameOf(to) + ' = <b>' + fmtRate(1 / rate) + '</b> ' + nameOf(from);
    }

    var parts = [];
    if (state.sourceName) {
      parts.push('المصدر: <b>' + state.sourceName + '</b> <span class="ltr">(' + state.sourceHost + ')</span>');
      parts.push('آخر تحديث للأسعار عند المصدر: <b>' + fmtDate(state.lastUpdate, false) + '</b> بتوقيتك · <span class="ltr">' + fmtDate(state.lastUpdate, true) + ' UTC</span>');
      if (state.fetchedAt) { parts.push('جُلب في: ' + fmtDate(state.fetchedAt, false) + ' بتوقيتك'); }
      parts.push('السعر استرشادي ويختلف عن أسعار البنوك ومحلات الصرافة.');
    } else {
      parts.push('لا توجد أسعار معروضة الآن.');
    }
    el.meta.innerHTML = parts.join('<br>');
  }

  function restoreStaticTable() {
    if (el.table && staticTable) { el.table.innerHTML = staticTable; }
    if (el.tableCap && staticCap) { el.tableCap.innerHTML = staticCap; }
  }

  function renderTable() {
    if (!el.table) { return; }
    if (!state.rates) { restoreStaticTable(); return; }

    var base = el.from.value;
    var rows = [];
    D.tableOrder.forEach(function (code) {
      if (code === base) { return; }
      var r = pairRate(base, code);
      if (r === null) { return; }
      rows.push('<tr><td>' + nameOf(code) + ' <span class="code">' + code + '</span></td>' +
        '<td class="num">' + fmtRate(r) + '</td><td class="num">' + fmtRate(1 / r) + '</td></tr>');
    });
    if (!rows.length) { restoreStaticTable(); return; }

    el.table.innerHTML =
      '<thead><tr><th>العملة</th><th>1 ' + nameOf(base) + ' =</th><th>1 وحدة = ' + nameOf(base) + '</th></tr></thead>' +
      '<tbody>' + rows.join('') + '</tbody>';

    if (el.tableCap) {
      el.tableCap.innerHTML = 'أسعار مقابل ' + nameOf(base) + ' (' + base + ') · المصدر: ' +
        state.sourceName + '، آخر تحديث ' + fmtDate(state.lastUpdate, false) +
        (state.live ? '' : ' · <b>غير محدَّثة</b>');
    }
  }

  /* ---------- النسخ ---------- */
  function copyResult() {
    var from = el.from.value, to = el.to.value;
    var amount = parseAmount(el.amount.value);
    var rate = pairRate(from, to);
    if (amount === null || rate === null) { return; }

    var text = fmt(amount, 2) + ' ' + from + ' = ' + fmt(amount * rate, rateFrac(rate)) + ' ' + to + '\n' +
      '1 ' + from + ' = ' + fmtRate(rate) + ' ' + to + '\n' +
      'المصدر: ' + state.sourceName + ' · آخر تحديث ' + fmtDate(state.lastUpdate, false) + ' بتوقيتك (' +
      fmtDate(state.lastUpdate, true) + ' UTC)' + (state.live ? '' : ' · غير محدَّثة') + '\n' +
      'سعر استرشادي · حاسبات الخليج، هلا بالخليج';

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
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      done(ok);
    } catch (e) { done(false); }
  }

  /* ---------- التهيئة ---------- */
  function afterChange(scroll) {
    renderResult();
    renderTable();
    if (scroll && window.innerWidth < 900) {
      var r = document.querySelector('.calc-result');
      if (r && r.scrollIntoView) { r.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    }
  }

  function bind() {
    el.amount.addEventListener('input', function () { renderResult(); });
    el.from.addEventListener('change', function () { afterChange(false); });
    el.to.addEventListener('change', function () { renderResult(); });
    el.swap.addEventListener('click', function () {
      var a = el.from.value;
      el.from.value = el.to.value;
      el.to.value = a;
      afterChange(false);
    });
    el.calc.addEventListener('click', function () {
      loadRates(true).then(function () { afterChange(true); });
    });
    if (el.copy) { el.copy.addEventListener('click', copyResult); }
  }

  function init() {
    bind();
    var cached = readCache();
    if (cached) { apply(cached, false); }
    loadRates(false);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
