/* ============================================================
   حاسبات الخليج — مكافأة نهاية الخدمة (calc-eos.js)
   الحساب كله داخل المتصفح. لا يُرسَل أي مبلغ ولا أي بيانات.
   قواعد كل دولة تُقرأ من ملف JSON مستقل: calc-eos-<code>.json
   وكل قاعدة في تلك الملفات تحمل رقم المادة ورابط المصدر وتاريخ المراجعة.
   ============================================================ */
(function () {
  'use strict';

  var CODES = ['sa', 'ae', 'qa', 'om', 'bh', 'kw'];
  var cache = {};
  var current = 'sa';

  var el = {
    tabs: document.getElementById('eos-tabs'),
    form: document.getElementById('eos-form'),
    big: document.getElementById('eos-big'),
    unit: document.getElementById('eos-unit'),
    steps: document.getElementById('eos-steps'),
    note: document.getElementById('eos-note'),
    flag: document.getElementById('eos-flag'),
    copy: document.getElementById('eos-copy'),
    calc: document.getElementById('eos-do'),
    meta: document.getElementById('eos-meta'),
    law: document.getElementById('eos-law')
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
    try {
      return new Intl.NumberFormat('en-US', {
        minimumFractionDigits: dec === undefined ? 2 : dec,
        maximumFractionDigits: dec === undefined ? 2 : dec
      }).format(v);
    } catch (e) { return v.toFixed(dec === undefined ? 2 : dec); }
  }

  var MONTHS_AR = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
                   'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];

  function arDate(iso) {
    if (!iso || iso.indexOf('-') < 0) { return ''; }
    var p = iso.split('-');
    var y = parseInt(p[0], 10), m = parseInt(p[1], 10), d = parseInt(p[2], 10);
    if (!y || !m || !d) { return ''; }
    return d + ' ' + MONTHS_AR[m - 1] + ' ' + y;
  }

  function esc(s) {
    return String(s === undefined || s === null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* ---------- تحميل قواعد الدولة ---------- */
  function loadRules(code) {
    if (cache[code]) { return Promise.resolve(cache[code]); }
    return fetch('calc-eos-' + code + '.json', { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) { throw new Error('HTTP ' + r.status); } return r.json(); })
      .then(function (j) { cache[code] = j; return j; });
  }

  /* ---------- المدة ---------- */
  function service(startStr, endStr) {
    var a = new Date(startStr + 'T00:00:00');
    var b = new Date(endStr + 'T00:00:00');
    if (isNaN(a.getTime()) || isNaN(b.getTime()) || b <= a) { return null; }
    var y = b.getFullYear() - a.getFullYear();
    var m = b.getMonth() - a.getMonth();
    var d = b.getDate() - a.getDate();
    var months = y * 12 + m;
    if (d < 0) {
      months -= 1;
      var prev = new Date(b.getFullYear(), b.getMonth(), 0).getDate();
      d += prev;
    }
    if (months < 0) { months = 0; d = Math.round((b - a) / 86400000); }
    var years = (months + d / 30) / 12;
    return { months: months, days: d, years: years };
  }

  function durationText(s) {
    var yrs = Math.floor(s.months / 12);
    var remMonths = s.months % 12;
    var out = [];
    if (yrs > 0) { out.push(yrs + (yrs === 1 ? ' سنة' : ' سنوات')); }
    if (remMonths > 0) { out.push(remMonths + (remMonths === 1 ? ' شهر' : ' أشهر')); }
    if (!out.length) { out.push('أقل من شهر'); }
    if (s.days > 0) { out.push(s.days + (s.days === 1 ? ' يوم' : ' أيام')); }
    return out.join(' و');
  }

  /* ---------- الحساب ---------- */
  function tierAmount(tiers, years, wage, daysPerMonth) {
    var rows = [], total = 0, prev = 0;
    for (var i = 0; i < tiers.length; i++) {
      var t = tiers[i];
      var upTo = (t.up_to_years === null || t.up_to_years === undefined) ? years : t.up_to_years;
      var span = Math.max(0, Math.min(years, upTo) - prev);
      if (span > 0) {
        var part = span * (t.days_per_year / daysPerMonth) * wage;
        total += part;
        var top = Math.min(years, upTo);
        rows.push({
          label: prev === 0 ? ('أول ' + fmt(top, 2) + ' سنة') : ('من ' + fmt(prev, 2) + ' إلى ' + fmt(top, 2) + ' سنة'),
          detail: fmt(span, 4) + ' سنة × ' + t.days_per_year + ' يومًا ÷ ' + daysPerMonth + ' × ' + fmt(wage) + ' = ' + fmt(part),
          value: part
        });
      }
      prev = upTo;
      if (years <= prev) { break; }
    }
    return { total: total, rows: rows };
  }

  function factorFor(reason, years) {
    if (!reason) { return { factor: 1, note: '' }; }
    if (reason.kind === 'tiered') {
      var prev = 0;
      for (var i = 0; i < reason.tiers.length; i++) {
        var t = reason.tiers[i];
        var upTo = (t.up_to_years === null || t.up_to_years === undefined) ? Infinity : t.up_to_years;
        if (years <= upTo) {
          var fv = t.frac ? (t.frac[0] / t.frac[1]) : t.factor;
          return { factor: fv, note: 'شريحة ' + (t.up_to_years === null ? 'ما فوق' : 'حتى ' + t.up_to_years + ' سنة') };
        }
        prev = upTo;
      }
      return { factor: reason.tiers[reason.tiers.length - 1].factor, note: '' };
    }
    if (reason.frac) { return { factor: reason.frac[0] / reason.frac[1], note: '' }; }
    return { factor: reason.factor === undefined ? 1 : reason.factor, note: '' };
  }

  function compute(rules, input) {
    var res = { total: null, steps: [], warnings: [], blocked: null, zeroed: null };
    var s = service(input.start, input.end);
    if (!s) {
      res.warnings.push('أدخل تاريخ بداية وتاريخ نهاية صحيحين، على أن تكون النهاية بعد البداية.');
      return res;
    }
    var cur = rules.currency;
    res.service = s;
    res.steps.push({
      label: 'مدة الخدمة',
      detail: durationText(s) + ' = ' + fmt(s.years, 4) + ' سنة (الشهر 30 يومًا)',
      value: null
    });

    if (input.wage === null || input.wage <= 0) {
      res.warnings.push('أدخل الأجر الذي يُحسب عليه في هذه الدولة.');
      return res;
    }

    var minM = (rules.calc && rules.calc.min_service_months) || 0;
    if (s.months < minM) {
      res.zeroed = 'مدة الخدمة أقل من الحد الأدنى الذي يشترطه القانون (' + minM + ' شهرًا)، فلا تستحق مكافأة.';
      res.total = 0;
      return res;
    }

    var tiers = null, daysPerMonth = (rules.calc && rules.calc.days_per_month) || 30, capMonths = null, capArticle = '';
    if (rules.calc.model === 'days_per_year_variants') {
      var v = null;
      for (var i = 0; i < rules.calc.variants.length; i++) {
        if (rules.calc.variants[i].id === input.variant) { v = rules.calc.variants[i]; }
      }
      if (!v) { v = rules.calc.variants[0]; }
      tiers = v.tiers;
      capMonths = v.cap_months_of_wage;
      capArticle = v.cap_article || '';
      res.steps.push({ label: 'طريقة الأجر', detail: v.label_ar + (v.cap_note_ar ? ' · ' + v.cap_note_ar : ''), value: null });
    } else {
      tiers = rules.calc.tiers;
      capMonths = rules.calc.cap_months_of_wage;
      capArticle = rules.calc.cap_article || '';
    }

    if (input.agreedDays && input.agreedDays > 0) {
      tiers = [{ up_to_years: null, days_per_year: input.agreedDays, article: 'المادة 54' }];
      res.steps.push({ label: 'المعدل المتفق عليه', detail: input.agreedDays + ' يومًا عن كل سنة خدمة (لا يقل عن 21 يومًا)', value: null });
    }

    var calc = tierAmount(tiers, s.years, input.wage, daysPerMonth);
    res.steps.push({ label: 'الأجر المعتمد', detail: fmt(input.wage) + ' ' + cur + ' شهريًا', value: input.wage });
    calc.rows.forEach(function (r) { res.steps.push(r); });
    var gross = calc.total;

    if (capMonths) {
      var capValue = capMonths * input.wage;
      if (gross > capValue) {
        res.steps.push({
          label: 'تطبيق السقف',
          detail: 'السقف ' + capMonths + ' شهرًا من الأجر (' + (capArticle || '') + ') = ' + fmt(capValue) + ' ' + cur,
          value: capValue
        });
        gross = capValue;
      } else {
        res.steps.push({ label: 'السقف', detail: 'لم يبلغ السقف (' + capMonths + ' شهرًا)', value: null });
      }
    }

    var f = factorFor(input.reason, s.years);
    if (f.factor !== 1) {
      var after = gross * f.factor;
      res.steps.push({
        label: 'أثر سبب انتهاء الخدمة',
        detail: (input.reason ? input.reason.label_ar : '') + (f.note ? ' · ' + f.note : '') +
          ' · المعامل ' + fmt(f.factor * 100, 2) + '%',
        value: after
      });
      gross = after;
    } else if (input.reason) {
      res.steps.push({ label: 'أثر سبب انتهاء الخدمة', detail: input.reason.label_ar + ' · المكافأة كاملة', value: null });
    }

    res.total = gross;
    return res;
  }

  /* ---------- النموذج ---------- */
  function field(html) { return html; }

  function wageFields(rules) {
    var cur = rules.currency, curAr = rules.currency_ar;
    if (rules.base_wage.includes_allowances) {
      return field(
        '<div class="calc-row">' +
        '<div class="calc-field"><label for="eos-basic">الأجر الأساسي الشهري</label>' +
        '<input id="eos-basic" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
        '<span class="hint">' + esc(curAr) + '</span></div>' +
        '<div class="calc-field"><label for="eos-allow">البدلات والزيادات المنتظمة</label>' +
        '<input id="eos-allow" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
        '<span class="hint">اتركها صفرًا إن لم توجد</span></div>' +
        '</div>' +
        '<p class="hint" style="margin:-6px 0 14px">' + esc(rules.base_wage.rule_ar) +
        (rules.base_wage.excluded_ar ? ' ' + esc(rules.base_wage.excluded_ar) : '') + '</p>'
      );
    }
    return field(
      '<div class="calc-field"><label for="eos-basic">' + esc(rules.base_wage.label_ar) + ' الشهري</label>' +
      '<input id="eos-basic" type="number" inputmode="decimal" min="0" step="any" dir="ltr" placeholder="0">' +
      '<span class="hint">' + esc(curAr) + ' · ' + esc(rules.base_wage.rule_ar) + '</span></div>' +
      (rules.base_wage.excluded_ar
        ? '<p class="hint" style="margin:-6px 0 14px">' + esc(rules.base_wage.excluded_ar) + '</p>' : '')
    );
  }

  function variantField(rules) {
    if (!rules.calc || rules.calc.model !== 'days_per_year_variants') { return ''; }
    var opts = rules.calc.variants.map(function (v) {
      return '<option value="' + esc(v.id) + '">' + esc(v.label_ar) + '</option>';
    }).join('');
    return field(
      '<div class="calc-field"><label for="eos-variant">' + esc(rules.calc.variant_field_ar || 'طريقة الأجر') + '</label>' +
      '<select id="eos-variant">' + opts + '</select>' +
      '<span class="hint">المكافأة تختلف بحسب طريقة دفع الأجر في هذا القانون.</span></div>'
    );
  }

  function reasonField(rules) {
    if (!rules.reason_input) { return ''; }
    var opts = (rules.reasons || []).map(function (r) {
      return '<option value="' + esc(r.id) + '">' + esc(r.label_ar) + '</option>';
    }).join('');
    return field(
      '<div class="calc-field"><label for="eos-reason">سبب انتهاء الخدمة</label>' +
      '<select id="eos-reason">' + opts + '</select>' +
      '<span class="hint">في هذا القانون يغيّر السبب مقدار المكافأة.</span></div>'
    );
  }

  function gatesField(rules) {
    if (!rules.gates || !rules.gates.length) { return ''; }
    var rows = rules.gates.map(function (g) {
      return '<label class="calc-check"><input type="checkbox" data-gate="' + esc(g.id) + '">' +
        '<span>' + esc(g.label_ar) + '</span></label>';
    }).join('');
    return field('<div class="calc-field"><label>حالات تغيّر الحكم</label>' + rows + '</div>');
  }

  function agreedField(rules) {
    var a = rules.calc && rules.calc.agreed_rate;
    if (!a || !a.enabled) { return ''; }
    return field(
      '<div class="calc-field"><label for="eos-agreed">' + esc(a.label_ar) + '</label>' +
      '<input id="eos-agreed" type="number" inputmode="numeric" min="' + a.min_days + '" max="' + a.max_days +
      '" step="1" dir="ltr" placeholder="' + a.min_days + '">' +
      '<span class="hint">' + esc(a.hint_ar) + '</span></div>'
    );
  }

  function dateFields() {
    var today = new Date();
    var iso = today.toISOString().slice(0, 10);
    return field(
      '<div class="calc-row">' +
      '<div class="calc-field"><label for="eos-start">تاريخ بداية الخدمة</label>' +
      '<input id="eos-start" type="date" dir="ltr" max="' + iso + '">' +
      '<span class="hint" id="eos-start-echo"></span></div>' +
      '<div class="calc-field"><label for="eos-end">تاريخ نهاية الخدمة</label>' +
      '<input id="eos-end" type="date" dir="ltr" max="' + iso + '" value="' + iso + '">' +
      '<span class="hint" id="eos-end-echo"></span></div>' +
      '</div>'
    );
  }

  function renderForm(rules) {
    el.form.innerHTML =
      '<h2>بيانات الحساب في ' + esc(rules.name_ar) + '</h2>' +
      wageFields(rules) +
      variantField(rules) +
      dateFields() +
      reasonField(rules) +
      gatesField(rules) +
      agreedField(rules) +
      '<div class="calc-actions">' +
      '<button class="calc-btn" id="eos-do" type="button">احسب المكافأة</button>' +
      '<button class="calc-btn-ghost" id="eos-copy" type="button">نسخ النتيجة</button>' +
      '</div>';
    el.calc = document.getElementById('eos-do');
    el.copy = document.getElementById('eos-copy');
    el.calc.addEventListener('click', function () { run(true); });
    if (el.copy) { el.copy.addEventListener('click', copyResult); }
    function echoDates() {
      [['eos-start', 'eos-start-echo'], ['eos-end', 'eos-end-echo']].forEach(function (pair) {
        var inp = document.getElementById(pair[0]);
        var out = document.getElementById(pair[1]);
        if (!inp || !out) { return; }
        out.textContent = inp.value ? ('التاريخ كما فهمه المتصفح: ' + arDate(inp.value)) : '';
      });
    }
    ['eos-start', 'eos-end'].forEach(function (id) {
      var n = document.getElementById(id);
      if (n) { n.addEventListener('change', echoDates); n.addEventListener('input', echoDates); }
    });
    echoDates();
    ['eos-basic', 'eos-allow', 'eos-start', 'eos-end', 'eos-reason', 'eos-variant', 'eos-agreed'].forEach(function (id) {
      var n = document.getElementById(id);
      if (n) { n.addEventListener('input', function () { run(false); }); n.addEventListener('change', function () { run(false); }); }
    });
    Array.prototype.forEach.call(el.form.querySelectorAll('[data-gate]'), function (c) {
      c.addEventListener('change', function () { run(false); });
    });
  }

  function readInput(rules) {
    var basic = document.getElementById('eos-basic');
    var allow = document.getElementById('eos-allow');
    var wage = null;
    if (basic) {
      var b = num(basic.value);
      if (b !== null) {
        wage = b;
        if (allow && rules.base_wage.includes_allowances) {
          var a = num(allow.value);
          wage = b + (a === null ? 0 : a);
        }
      }
    }
    var gates = {};
    Array.prototype.forEach.call(el.form.querySelectorAll('[data-gate]'), function (c) {
      gates[c.getAttribute('data-gate')] = c.checked;
    });
    var reasonId = null;
    var rs = document.getElementById('eos-reason');
    if (rs) { reasonId = rs.value; }
    var reason = null;
    if (reasonId) {
      (rules.reasons || []).forEach(function (r) { if (r.id === reasonId) { reason = r; } });
    }
    var variant = null;
    var vs = document.getElementById('eos-variant');
    if (vs) { variant = vs.value; }
    var agreed = null;
    var ag = document.getElementById('eos-agreed');
    if (ag && ag.value !== '') {
      var v = num(ag.value);
      if (v !== null && v >= (rules.calc.agreed_rate.min_days)) { agreed = v; }
    }
    return {
      wage: wage,
      start: (document.getElementById('eos-start') || {}).value || '',
      end: (document.getElementById('eos-end') || {}).value || '',
      reason: reason,
      reasonId: reasonId,
      variant: variant,
      gates: gates,
      agreedDays: agreed
    };
  }

  /* ---------- العرض ---------- */
  function gateBlocked(rules, input) {
    var list = rules.gates || [];
    for (var i = 0; i < list.length; i++) {
      var g = list[i];
      if (input.gates[g.id] && g.effect === 'block') { return g; }
    }
    return null;
  }

  function gateZero(rules, input) {
    var list = rules.gates || [];
    for (var i = 0; i < list.length; i++) {
      var g = list[i];
      if (input.gates[g.id] && g.effect === 'zero') { return g; }
    }
    return null;
  }

  function setFlag(kind, html) {
    if (!el.flag) { return; }
    if (!html) { el.flag.className = 'calc-flag'; el.flag.innerHTML = ''; return; }
    el.flag.className = 'calc-flag show ' + kind;
    el.flag.innerHTML = html;
  }

  function run(scroll) {
    var rules = cache[current];
    if (!rules) { return; }
    var input = readInput(rules);

    var blocked = gateBlocked(rules, input);
    if (blocked) {
      el.big.textContent = '–';
      el.unit.textContent = '';
      el.steps.innerHTML = '';
      if (el.note) { el.note.innerHTML = ''; }
      setFlag('warn', '<b>' + esc(blocked.label_ar) + '</b><br>' + esc(blocked.note_ar || '') +
        (blocked.article ? '<br>السند: ' + esc(blocked.article) : '') +
        (blocked.source_url ? ' · <a href="' + esc(blocked.source_url) + '" rel="noopener" target="_blank">المصدر</a>' : ''));
      if (scroll) { scrollToResult(); }
      return;
    }

    var zero = gateZero(rules, input);
    var res = compute(rules, input);

    if (zero && res.total !== null) {
      res.steps.push({ label: 'حالة تُسقط المكافأة', detail: zero.label_ar, value: 0 });
      res.total = 0;
      res.zeroNote = zero;
    }

    if (res.total === null) {
      el.big.textContent = '–';
      el.unit.textContent = '';
      el.steps.innerHTML = '';
      setFlag('warn', res.warnings.join('<br>') || 'أكمل البيانات.');
      if (scroll) { scrollToResult(); }
      return;
    }

    el.big.textContent = fmt(res.total);
    el.unit.textContent = rules.currency_ar + ' (' + rules.currency + ')';

    var html = res.steps.map(function (s) {
      return '<li><span class="lbl">' + esc(s.label) + '</span>' +
        '<span class="dtl">' + esc(s.detail) + '</span></li>';
    }).join('');
    el.steps.innerHTML = html;

    var notes = [];
    if (res.zeroed) { notes.push(res.zeroed); }
    if (res.zeroNote) { notes.push(res.zeroNote.note_ar || ''); }
    if (!rules.reason_input && rules.reason_note_ar) { notes.push(rules.reason_note_ar); }
    (rules.limitations_ar || []).forEach(function (l) { notes.push(l); });
    el.note.innerHTML = notes.filter(Boolean).map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('');

    setFlag('', '');
    if (res.warnings.length) { setFlag('warn', res.warnings.join('<br>')); }
    if (scroll) { scrollToResult(); }
  }

  function scrollToResult() {
    if (window.innerWidth < 900) {
      var r = document.querySelector('.calc-result');
      if (r && r.scrollIntoView) { r.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    }
  }

  function copyResult() {
    var rules = cache[current];
    if (!rules) { return; }
    var input = readInput(rules);
    var res = compute(rules, input);
    if (!res || res.total === null) { return; }
    var lines = ['مكافأة نهاية الخدمة التقديرية في ' + rules.name_ar + ': ' + fmt(res.total) + ' ' + rules.currency];
    res.steps.forEach(function (s) { if (s.value !== null) { lines.push(s.label + ': ' + fmt(s.value) + ' ' + rules.currency); } });
    lines.push('السند: ' + (rules.law.articles || []).join(' · '));
    lines.push('المصدر: ' + (rules.sources && rules.sources[0] ? rules.sources[0].url : ''));
    lines.push('تقديري · حاسبات الخليج، هلا بالخليج · مراجعة ' + rules.reviewed);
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
    Array.prototype.forEach.call(document.querySelectorAll('[data-country-section]'), function (d) {
      if (d.getAttribute('data-country-section') === code) { d.setAttribute('open', ''); }
    });
    el.big.textContent = '–';
    el.unit.textContent = '';
    el.steps.innerHTML = '';
    el.note.innerHTML = '';
    setFlag('', '');
    el.form.innerHTML = '<h2>جارٍ تحميل قواعد ' + code.toUpperCase() + '…</h2>';
    loadRules(code).then(function (rules) {
      renderForm(rules);
      run(false);
      if (el.law) {
        el.law.innerHTML = 'السند: ' + esc(rules.law.title_ar) + ' · ' + esc((rules.law.articles || []).join(' · ')) +
          ' · <a href="' + esc(rules.law.url) + '" rel="noopener" target="_blank">' + esc(rules.law.url_label_ar || 'المصدر') + '</a>';
      }
      if (el.meta) {
        el.meta.textContent = 'آخر مراجعة لقواعد هذه الدولة: ' + rules.reviewed;
      }
    }).catch(function () {
      el.form.innerHTML = '<h2>تعذّر تحميل قواعد هذه الدولة</h2>' +
        '<p class="hint">ملف القواعد لم يصل. أعد تحميل الصفحة، وإن تكرر فالقواعد منشورة نصًا أسفل الصفحة مع مصادرها.</p>';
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
