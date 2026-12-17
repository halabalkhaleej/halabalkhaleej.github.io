# -*- coding: utf-8 -*-
"""حاسبات الخليج – احسبها صح (calc.py)

يُنتج:
  section-calc.html     صفحة القسم: أربع بطاقات
  calc-currency.html    محوّل العملات (أول حاسبة جاهزة)

قواعد ثابتة في هذا القسم:
- التحويل يجري داخل المتصفح. لا يُرسَل المبلغ ولا أي بيانات مالية إلى أي جهة؛
  الطلب الوحيد على الشبكة هو جدول أسعار العملات من مصدر مجاني معلن.
- كل رقم مالي يظهر مع اسم مصدره ووقت آخر تحديث له، ولا يُعرض سعر قديم كأنه حالي.
- كل صفحة تقول إن النتيجة تقديرية ولا تُغني عن الجهة الرسمية.

الوضع: توضع هذه الوحدة بجوار build.py (أو داخل مجلد site/) وتُسجَّل في build.py:
    import calc as _calc
    pages += _calc.build(articles, breaking)
"""
import hashlib
import json
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import build as B

_MODDIR = os.path.dirname(os.path.abspath(__file__))
# سواء وُضعت الوحدة بجوار build.py أو داخل مجلد site/، تُكتب الصفحات في جذر الموقع
HERE = _MODDIR  # الصفحات تُكتب في نفس مجلد الوحدة (site/)، حسب عقد المولّد

SITE = B.SITE_URL
esc = B.esc

TZ_RIYADH = ZoneInfo("Asia/Riyadh")
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
          "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

# تاريخ آخر مراجعة للمصادر والأسعار المستخدمة في بناء الصفحة
REVIEWED = "2026-12-12"

# ---------- العملات: مصدر واحد للقوائم في الصفحة ----------
# (الرمز، الاسم العربي، المجموعة)
CURRENCIES = [
    ("SAR", "ريال سعودي", "gulf"),
    ("AED", "درهم إماراتي", "gulf"),
    ("QAR", "ريال قطري", "gulf"),
    ("KWD", "دينار كويتي", "gulf"),
    ("BHD", "دينار بحريني", "gulf"),
    ("OMR", "ريال عماني", "gulf"),
    ("USD", "دولار أمريكي", "other"),
    ("EUR", "يورو", "other"),
    ("GBP", "جنيه إسترليني", "other"),
    ("EGP", "جنيه مصري", "other"),
    ("JOD", "دينار أردني", "other"),
    ("TRY", "ليرة تركية", "other"),
    ("INR", "روبية هندية", "other"),
    ("PKR", "روبية باكستانية", "other"),
    ("BDT", "تاكا بنغلاديشية", "other"),
    ("LKR", "روبية سريلانكية", "other"),
    ("PHP", "بيزو فلبيني", "other"),
    ("IDR", "روبية إندونيسية", "other"),
    ("CNY", "يوان صيني", "other"),
    ("JPY", "ين ياباني", "other"),
    ("CHF", "فرنك سويسري", "other"),
    ("CAD", "دولار كندي", "other"),
    ("AUD", "دولار أسترالي", "other"),
    ("SEK", "كرونة سويدية", "other"),
]
GROUP_AR = {"gulf": "عملات الخليج", "other": "عملات أخرى"}
NAME_AR = {code: ar for code, ar, _ in CURRENCIES}

# العملات التي تُعرض في الجدول المضمّن عند البناء (تغطيها أسعار prices.json)
STATIC_ORDER = ["SAR", "AED", "QAR", "KWD", "BHD", "OMR", "EGP", "EUR", "GBP"]

DEFAULT_AMOUNT = 100
DEFAULT_FROM = "USD"
DEFAULT_TO = "SAR"


# ============================ أدوات ============================
def ar_stamp(value, tz=TZ_RIYADH, label=""):
    """يحوّل وقتًا من المصدر إلى نص عربي مقروء. يرجع '' إذا تعذّر التحليل."""
    if not value:
        return ""
    dt = None
    if isinstance(value, datetime):
        dt = value
    else:
        s = str(value).strip()
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            dt = None
        if dt is None:
            for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z"):
                try:
                    dt = datetime.strptime(s, fmt)
                    break
                except Exception:
                    continue
    if dt is None:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    local = dt.astimezone(tz)
    text = f"{local.day} {MONTHS[local.month - 1]} {local.year} · {local.hour:02d}:{local.minute:02d}"
    return (text + " " + label).strip()


def num(v, dec=2):
    try:
        return f"{float(v):,.{dec}f}"
    except Exception:
        return "–"


def rate_dec(r):
    """عدد المنازل المناسب لحجم السعر، مثل ما تفعله الواجهة."""
    a = abs(r)
    if a >= 1000:
        return 2
    if a >= 1:
        return 4
    if a >= 0.01:
        return 5
    return 7


def ld_script(obj):
    return ('<script type="application/ld+json">'
            + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "</script>")



def _asset_ver():
    """بصمة قصيرة لملفات القسم: تغييرها في الرابط يمنع تقديم نسخة قديمة بعد النشر."""
    h = hashlib.md5()
    for fn in ("calc.css", "calc-currency.js", "calc-eos.js", "calc-salary.js", "calc-zakat.js"):
        try:
            with open(os.path.join(_MODDIR, fn), "rb") as f:
                h.update(f.read())
        except Exception:
            pass
    return h.hexdigest()[:8]


def page_head(url, title, desc, ld_nodes):
    """وسوم الرأس الخاصة بالصفحة: canonical وog وtwitter وبيانات منظمة."""
    extra = (
        f'<link rel="canonical" href="{esc(url)}">'
        '<meta property="og:type" content="website">'
        '<meta property="og:site_name" content="هلا بالخليج">'
        '<meta property="og:locale" content="ar_AR">'
        f'<meta property="og:url" content="{esc(url)}">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:image" content="{SITE}/favicon.png">'
        '<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{esc(title)}">'
        f'<meta name="twitter:description" content="{esc(desc)}">'
        f'<link rel="stylesheet" href="calc.css?v={_asset_ver()}">'
    )
    for node in ld_nodes:
        extra += ld_script(node)
    return extra


def web_page_node(url, title, desc):
    return {"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#page",
            "url": url, "name": title, "description": desc, "inLanguage": "ar",
            "isPartOf": {"@id": SITE + "/#website"},
            "publisher": {"@id": SITE + "/#organization"}}


def breadcrumb_node(url, items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": name, "item": href}
                for i, (name, href) in enumerate(items)
            ]}


def disclaimer():
    return ('<div class="calc-disclaimer"><b>تنبيه:</b> نتائج حاسبات الخليج تقديرية '
            'للاستخدام الشخصي، وليست استشارة قانونية أو مالية أو ضريبية، ولا تُغني عن '
            'الجهة الرسمية المختصة أو عن مستشار مؤهل. اعتمد الرقم الرسمي عند التقاضي '
            'أو التسوية أو الإقرار.</div>')


def ar_date_only(iso):
    """تاريخ ميلادي بالعربية بلا وقت: «12 ديسمبر 2026»."""
    try:
        d = datetime.strptime(str(iso)[:10], "%Y-%m-%d")
    except Exception:
        return str(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def reviewed_badge():
    return ('<span class="calc-review">آخر مراجعة للمصادر: '
            + esc(ar_date_only(REVIEWED)) + '</span>')


# ======================= أسعار مضمّنة عند البناء =======================
def load_prices():
    path = os.path.join(HERE, "prices.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def static_fx():
    """أسعار آخر تحديث ناجح وقت البناء من prices.json (يحدّثه tools/prices_fetch.py)."""
    fx = (load_prices() or {}).get("fx") or {}
    rates = dict(fx.get("rates") or {})
    base = fx.get("base") or "USD"
    if not rates:
        return None
    # prices.json قد لا يضم عملة الأساس نفسها؛ سعرها دائمًا 1
    rates.setdefault(base, 1.0)
    return {"rates": rates, "base": base, "updated": fx.get("updated") or fx.get("fetched_at"),
            "source": fx.get("source") or "", "source_url": fx.get("source_url") or ""}


def static_table(fx):
    """جدول العملات المضمّن في HTML: يظهر بلا جافاسكربت، وتستبدله الواجهة بأسعار محدَّثة.

    هيكل الجدول يُكتب دائمًا حتى لو غابت الأسعار، لأن الواجهة تحتاج عنصرًا تحقن فيه
    الأسعار الحالية (calc-table) وتحتاج سطر المصدر (calc-table-cap).
    """
    base = (fx or {}).get("base") or "USD"
    rates = (fx or {}).get("rates") or {}
    rows = []
    for code in STATIC_ORDER:
        if code == base or code not in rates:
            continue
        r = rates[code] / rates[base]
        rows.append(
            f'<tr><td>{esc(NAME_AR.get(code, code))} <span class="code">{esc(code)}</span></td>'
            f'<td class="num">{num(r, rate_dec(r))}</td>'
            f'<td class="num">{num(1 / r, rate_dec(1 / r))}</td></tr>')

    if rows:
        when = ar_stamp(fx["updated"], label="بتوقيت مكة المكرمة") or "غير معروف"
        cap = (f'أسعار مقابل {esc(NAME_AR.get(base, base))} ({esc(base)}) · المصدر: '
               f'{esc(fx["source"] or "غير معروف")}، آخر تحديث {esc(when)}')
        body = "".join(rows)
    else:
        cap = "لا تتوفر أسعار مضمّنة في هذه النسخة؛ ستظهر عند تحميل الصفحة إن أمكن الوصول إلى المصدر."
        body = '<tr><td colspan="3">لا تتوفر أسعار مضمّنة الآن.</td></tr>'

    return (
        '<div class="tablewrap"><table class="atable" id="calc-table">'
        '<thead><tr><th>العملة</th>'
        f'<th>1 {esc(NAME_AR.get(base, base))} =</th>'
        f'<th>1 وحدة = {esc(NAME_AR.get(base, base))}</th></tr></thead>'
        f'<tbody>{body}</tbody></table></div>'
        f'<p class="astro-line" id="calc-table-cap">{cap}</p>')


def static_result(fx):
    """نتيجة مبدئية مبنية عند البناء، تستبدلها الواجهة بسعر محدَّث عند التحميل."""
    if not fx:
        return ('<div class="calc-big" id="calc-big">–</div>'
                '<p class="calc-sub" id="calc-sub">شغّل جافاسكربت لعرض السعر الحالي.</p>'
                '<div class="calc-meta" id="calc-meta">لا تتوفر أسعار مضمّنة في هذه النسخة.</div>')
    base, rates = fx["base"], fx["rates"]
    r = rates[DEFAULT_TO] / rates[base]
    out = DEFAULT_AMOUNT * r
    when = ar_stamp(fx["updated"], label="بتوقيت مكة المكرمة") or "غير معروف"
    return (
        f'<div class="calc-big" id="calc-big">{num(DEFAULT_AMOUNT)} '
        f'<span class="unit">{esc(NAME_AR[DEFAULT_FROM])}</span> = {num(out, rate_dec(r))} '
        f'<span class="unit">{esc(NAME_AR[DEFAULT_TO])}</span></div>'
        f'<p class="calc-sub" id="calc-sub">1 {esc(NAME_AR[DEFAULT_FROM])} = '
        f'<b>{num(r, rate_dec(r))}</b> {esc(NAME_AR[DEFAULT_TO])} · 1 {esc(NAME_AR[DEFAULT_TO])} = '
        f'<b>{num(1 / r, rate_dec(1 / r))}</b> {esc(NAME_AR[DEFAULT_FROM])}</p>'
        f'<div class="calc-meta" id="calc-meta">المصدر: <b>{esc(fx["source"] or "غير معروف")}</b>'
        f'<br>آخر تحديث للأسعار عند المصدر: <b>{esc(when)}</b>'
        '<br>هذه قيمة محسوبة عند بناء الصفحة؛ تُستبدل تلقائيًا بسعر محدَّث عند تحميلها.'
        '<br>السعر استرشادي ويختلف عن أسعار البنوك ومحلات الصرافة.</div>')


# ============================ صفحة القسم ============================
CARD_EOS = (
    '<a class="calc-card" href="calc-end-of-service.html">'
    '<span class="calc-live">متاح الآن</span>'
    '<h2>مكافأة نهاية الخدمة</h2>'
    '<p>مكافأة نهاية الخدمة حسب قانون العمل في كل دولة، مع خطوات الحساب والمعادلة ورقم المادة.</p>'
    '<ul><li>السعودية والإمارات وقطر وعُمان والبحرين والكويت، كل دولة بقانونها</li>'
    '<li>سقف المكافأة وأثر الاستقالة أو الإنهاء حيث يختلف بها المبلغ</li>'
    '<li>حالات لا يعطي فيها القانون رقمًا، مذكورة حيث تظهر النتيجة</li></ul>'
    '<span class="go">افتح الحاسبة</span>'
    '</a>'
)

CARD_CURRENCY = (
    '<a class="calc-card" href="calc-currency.html">'
    '<span class="calc-live">متاح الآن</span>'
    '<h2>محوّل العملات</h2>'
    '<p>تحويل بين عملات الخليج الست والدولار واليورو والجنيه المصري وغيرها، بسعر محدَّث '
    'مع اسم المصدر ووقت آخر تحديث.</p>'
    '<ul><li>الريال السعودي والدرهم والريال القطري والدينار الكويتي والبحريني والريال العماني</li>'
    '<li>سعر استرشادي مع تنبيه صريح لفرق البنوك والصرافة</li>'
    '<li>لا يُرسَل المبلغ ولا أي بيانات مالية إلى أي جهة</li></ul>'
    '<span class="go">افتح الحاسبة</span>'
    '</a>'
)

CARD_SALARY = (
    '<a class="calc-card" href="calc-net-salary.html">'
    '<span class="calc-live">متاح الآن</span>'
    '<h2>صافي الراتب</h2>'
    '<p>من الراتب الإجمالي إلى الصافي، مع تفصيل كل استقطاع بندًا بندًا وبيان النسبة ومصدرها.</p>'
    '<ul><li>السعودية والإمارات وقطر وعُمان، كل دولة بنظامها وفئة العامل فيها</li>'
    '<li>لا نطبق ضريبة دخل خليجية موحدة ولا نظام تأمينات واحد على الجميع</li>'
    '<li>كل نسبة مع مصدرها الرسمي وتاريخ قراءتها والسنة التي تنطبق عليها</li></ul>'
    '<span class="go">افتح الحاسبة</span>'
    '</a>'
)

CARD_ZAKAT = (
    '<a class="calc-card" href="calc-zakat.html">'
    '<span class="calc-live">متاح الآن</span>'
    '<h2>حاسبة الزكاة</h2>'
    '<p>زكاة النقد والمدخرات والذهب والفضة والأموال المرجوة، مع النصاب بالذهب أو الفضة وسعر المعدن ووقته.</p>'
    '<ul><li>اختيار نصاب الذهب أو الفضة صريحًا، لا مفروضًا</li>'
    '<li>سعر الذهب والفضة مع وقت تحديثه، والحول كشرط معلن</li>'
    '<li>المسائل الخلافية بأسمائها وأصحاب كل قول، لا حكم واحد مفروض</li></ul>'
    '<span class="go">افتح الحاسبة</span>'
    '</a>'
)


def section_body():
    return (
        '<section class="calc-hero">'
        '<p class="calc-crumb"><a href="index.html">الرئيسية</a> › حاسبات الخليج</p>'
        '<h1>حاسبات الخليج – احسبها صح</h1>'
        '<p>حاسبات تعمل داخل متصفحك، بلا تسجيل وبلا إرسال أي بيانات مالية: مكافأة نهاية الخدمة، '
        'تحويل العملات، صافي الراتب، والزكاة. لكل حاسبة مصادرها الرسمية وتاريخ آخر مراجعة ظاهر '
        'على صفحتها، والنتيجة تقديرية لا تُغني عن الجهة الرسمية.</p>'
        '</section>'
        '<div class="calc-cards">'
        + CARD_EOS + CARD_CURRENCY + CARD_SALARY + CARD_ZAKAT +
        '</div>'
        '<div class="calc-notes">'
        '<h2>كيف نضمن الدقة</h2>'
        '<ul>'
        '<li>كل قاعدة قانونية أو مالية مسندة إلى مصدرها الرسمي: وزارة عمل أو مؤسسة تأمينات أو '
        'بنك مركزي أو جهة زكاة، مع الرابط داخل الصفحة.</li>'
        '<li>تاريخ آخر مراجعة ظاهر على كل حاسبة، والأسعار تظهر دائمًا مع وقت تحديثها من المصدر.</li>'
        '<li>الحساب يجري داخل المتصفح؛ لا يُرسَل أي مبلغ أو بيانات مالية إلى أي خادم.</li>'
        '<li>حين لا يغطي القانون حالة معينة، أو لا يتوفر مصدر رسمي محدَّث، نقول ذلك صراحة بدل '
        'إخراج رقم غير موثوق.</li>'
        '</ul>'
        + reviewed_badge() +
        '</div>'
        + disclaimer()
    )




def _refs_block(refs, n=6):
    """روابط الصفحات المرجعية داخل قسم الحاسبات: المقارنات الخليجية أولًا."""
    pool = [p for p in (refs or []) if p.get("area_key") == "jobs"]
    if not pool:
        return ""
    pool.sort(key=lambda p: (0 if p.get("country_key") == "gcc" else 1,
                             (p.get("last_checked") or ""), p.get("slug")))
    items = "".join(
        f'<li><a href="ref-{B.esc(p["slug"])}.html">{B.esc(p.get("question") or p.get("title", ""))}</a></li>'
        for p in pool[:n])
    return ('<div class="calc-notes"><h2>صفحات مرجعية في هذا القسم</h2><ul>' + items + '</ul>'
            '<p class="astro-line"><a href="services.html">كل صفحات دليل الخدمات</a></p></div>')


def build_section(breaking, refs=None):
    url = f"{SITE}/section-calc.html"
    title = "حاسبات الخليج – احسبها صح | هلا بالخليج"
    desc = ("حاسبات عربية مجانية تعمل داخل المتصفح: محوّل العملات الخليجية، مكافأة نهاية الخدمة، "
            "صافي الراتب، وحاسبة الزكاة، ولكل حاسبة مصادرها الرسمية وتاريخ مراجعة واضح.")
    extra = page_head(url, title, desc, [
        web_page_node(url, title, desc),
        breadcrumb_node(url, [("الرئيسية", SITE + "/"), ("حاسبات الخليج", url)]),
    ])
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    html = top + '<div class="wrap">' + section_body() + _refs_block(refs) + "</div>" + B.SHELL_FOOT
    return "section-calc.html", html


# ============================ محوّل العملات ============================
def currency_options(selected):
    out = []
    for group in ("gulf", "other"):
        out.append(f'<optgroup label="{esc(GROUP_AR[group])}">')
        for code, ar, g in CURRENCIES:
            if g != group:
                continue
            sel = " selected" if code == selected else ""
            out.append(f'<option value="{esc(code)}"{sel}>{esc(ar)} · {esc(code)}</option>')
        out.append('</optgroup>')
    return "".join(out)


def currency_body():
    fx = static_fx()
    hz_when = ('آخر تحديث: ' + ar_stamp(fx["updated"], label="بتوقيت مكة المكرمة"))
    if not fx or not hz_when.endswith('بتوقيت مكة المكرمة'):
        hz_when = 'المصدر والوقت يظهران أسفل الجدول'
    return (
        '<section class="calc-hero">'
        '<p class="calc-crumb"><a href="index.html">الرئيسية</a> › '
        '<a href="section-calc.html">حاسبات الخليج</a> › محوّل العملات</p>'
        '<h1>محوّل العملات الخليجية</h1>'
        '<p>حوّل بين الريال السعودي والدرهم الإماراتي والريال القطري والدينار الكويتي '
        'والبحريني والريال العماني، ومعها الدولار واليورو والجنيه المصري وغيرها. '
        'السعر من مصدر مجاني معلن ويظهر معه وقت آخر تحديث، وهو سعر استرشادي يختلف عن '
        'أسعار البنوك ومحلات الصرافة.</p>'
        '</section>'

        '<div class="calc-grid">'

        # ---------- نموذج الإدخال ----------
        '<div class="calc-panel">'
        '<h2>بيانات التحويل</h2>'
        '<div class="calc-field">'
        '<label for="calc-amount">المبلغ</label>'
        f'<input id="calc-amount" type="number" inputmode="decimal" min="0" step="any" '
        f'value="{DEFAULT_AMOUNT}" dir="ltr" autocomplete="off">'
        '<span class="err" id="calc-amount-err">أدخل مبلغًا صحيحًا أكبر من صفر.</span>'
        '</div>'
        '<div class="calc-row">'
        '<div class="calc-field"><label for="calc-from">من عملة</label>'
        f'<select id="calc-from">{currency_options(DEFAULT_FROM)}</select></div>'
        '<div class="calc-field"><label for="calc-to">إلى عملة</label>'
        f'<select id="calc-to">{currency_options(DEFAULT_TO)}</select></div>'
        '</div>'
        '<button class="calc-swap" id="calc-swap" type="button">⇄ تبديل العملتين</button>'
        '<div class="calc-actions">'
        '<button class="calc-btn" id="calc-do" type="button">احسب</button>'
        '<button class="calc-btn-ghost" id="calc-copy" type="button">نسخ النتيجة</button>'
        '</div>'
        '<p class="astro-line">يتحدّث الناتج أثناء الكتابة. وزر «احسب» يجلب أحدث سعر من المصدر '
        'ويحدّث الجدول أسفل الصفحة.</p>'
        '<noscript><div class="astro-note">التحويل التلقائي يحتاج جافاسكربت. يمكنك استخدام '
        'الجدول أسفل الصفحة، وهو أسعار آخر تحديث ناجح وقت بناء الصفحة.</div></noscript>'
        '</div>'

        # ---------- لوحة النتيجة ----------
        '<div class="calc-result" aria-live="polite">'
        '<div class="head"><h2>النتيجة</h2></div>'
        + static_result(fx) +
        '<div class="calc-flag" id="calc-flag"></div>'
        '</div>'

        '</div>'  # calc-grid

        # ---------- جدول الأسعار ----------
        '<div class="hz">'
        '<div class="hz-head"><h2>أسعار العملات اليوم</h2>'
        f'<span class="hz-energy">{hz_when}</span></div>'
        + static_table(fx) +
        '</div>'

        # ---------- الشرح والمصادر ----------
        '<div class="calc-notes">'
        '<h2>كيف يعمل المحوّل</h2>'
        '<p>نجلب جدول أسعار العملات مقابل الدولار الأمريكي من مصدر مجاني معلن، ثم نحسب أي زوج '
        'بقسمة سعر العملة المطلوبة على سعر عملة البداية. هذا هو نفس أسلوب البنوك في احتساب '
        'الأسعار المتقاطعة، والفرق بيننا وبينها في الهوامش والعمولات لا في طريقة الضرب.</p>'
        '<h3>لماذا يختلف السعر عن البنك أو محلات الصرافة؟</h3>'
        '<p>السعر المعروض هنا سعر سوق وسيط بين البنوك. البنك أو شركة الصرافة تضيف هامش ربح '
        'وعمولة تحويل، وقد تستخدم سعر شراء أو بيع مختلفًا. لذلك اعتبر الرقم تقديرًا لمعرفة '
        'حجم المبلغ، لا وعدًا بسعر تنفيذ.</p>'
        '<h3>متى يُحدَّث السعر؟</h3>'
        '<p>عند فتح الصفحة أو الضغط على «احسب» نجلب أحدث جدول من المصدر ونعرض وقت تحديثه كما '
        'يعلنه المصدر نفسه، لا وقت زيارة الصفحة. يُخزَّن آخر جدول في متصفحك لمدة قصيرة '
        'لتقليل الطلبات، وإن تعذّر التحديث نعرض آخر سعر محفوظ ونكتب بجانبه أنه غير محدَّث، '
        'ولا نقدّمه على أنه سعر حالي.</p>'
        '<h3>الخصوصية</h3>'
        '<p>المبلغ الذي تكتبه يبقى في متصفحك ولا يُرسَل إلى أي جهة، ولا نحتفظ به. الطلب '
        'الوحيد على الشبكة هو جلب جدول أسعار العملات.</p>'
        '<h3>المصادر</h3>'
        '<ul class="calc-src">'
        '<li>المصدر الأساسي: ExchangeRate-API · '
        '<a class="ltr" href="https://open.er-api.com/v6/latest/USD" rel="nofollow noopener" '
        'target="_blank">open.er-api.com/v6/latest/USD</a> '
        '(<a href="https://www.exchangerate-api.com/docs/free" rel="nofollow noopener" '
        'target="_blank">توثيق الخدمة</a>)</li>'
        '<li>المصدر الاحتياطي عند تعذّر الأول: FloatRates · '
        '<a class="ltr" href="https://www.floatrates.com/daily/usd.json" rel="nofollow noopener" '
        'target="_blank">floatrates.com/daily/usd.json</a></li>'
        '<li>لا نستخدم أي واجهة مدفوعة أو بمفتاح خاص.</li>'
        '</ul>'
        + reviewed_badge() +
        '</div>'
        + disclaimer()

        # ---------- روابط داخلية ----------
        + '<div class="sec-title"><h2>من الموقع</h2></div>'
        '<div class="cgrid">'
        '<div class="cbox"><h3>أخبار الدول</h3><ul>'
        '<li><a href="saudi.html">أخبار السعودية</a></li>'
        '<li><a href="uae.html">أخبار الإمارات</a></li>'
        '<li><a href="qatar.html">أخبار قطر</a></li>'
        '<li><a href="oman.html">أخبار عُمان</a></li>'
        '</ul></div>'
        '<div class="cbox"><h3>الذهب والعملات</h3><ul>'
        '<li><a href="gold-sa.html">الذهب والعملات في السعودية</a></li>'
        '<li><a href="gold-ae.html">الذهب والعملات في الإمارات</a></li>'
        '<li><a href="gold-qa.html">الذهب والعملات في قطر</a></li>'
        '<li><a href="gold-om.html">الذهب والعملات في عُمان</a></li>'
        '</ul></div>'
        '<div class="cbox"><h3>حاسبات الخليج</h3><ul>'
        '<li><a href="section-calc.html">كل الحاسبات</a></li>'
        '<li><a href="calc-currency.html">محوّل العملات</a></li>'
        '</ul></div>'
        '<div class="cbox"><h3>الموقع</h3><ul>'
        '<li><a href="index.html">الصفحة الرئيسية</a></li>'
        '<li><a href="sections.html">الأقسام</a></li>'
        '</ul></div>'
        '</div>'
    )


def build_currency(breaking):
    url = f"{SITE}/calc-currency.html"
    title = "محوّل العملات الخليجية وسعر الصرف اليوم | حاسبات الخليج"
    desc = ("حوّل بين الريال السعودي والدرهم الإماراتي والريال القطري والدينار الكويتي والبحريني "
            "والريال العماني والدولار واليورو والجنيه المصري، بسعر محدَّث مع اسم المصدر ووقت "
            "آخر تحديث.")
    app = {"@context": "https://schema.org", "@type": "WebApplication",
           "name": "محوّل العملات الخليجية", "url": url,
           "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
           "inLanguage": "ar", "isPartOf": {"@id": SITE + "/#website"},
           "publisher": {"@id": SITE + "/#organization"},
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
           "description": desc}
    extra = page_head(url, title, desc, [
        web_page_node(url, title, desc),
        breadcrumb_node(url, [("الرئيسية", SITE + "/"),
                              ("حاسبات الخليج", SITE + "/section-calc.html"),
                              ("محوّل العملات", url)]),
        app,
    ])
    extra += f'<script src="calc-currency.js?v={_asset_ver()}" defer></script>'
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    html = top + '<div class="wrap">' + currency_body() + "</div>" + B.SHELL_FOOT
    return "calc-currency.html", html


# ======================= مكافأة نهاية الخدمة =======================
# الصفحة تقرأ قواعد كل دولة من calc-eos-<code>.json وتعرضها نصًا مع مصدرها.
CODES = ["sa", "ae", "qa", "om", "bh", "kw"]

FACTOR_AR = {1: "المكافأة كاملة", 0.666667: "الثلثان", 0.5: "النصف", 0.333333: "الثلث", 0: "لا شيء"}


def load_rule(code):
    path = os.path.join(HERE, "calc-eos-%s.json" % code)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def rules_all():
    out = []
    for c in CODES:
        try:
            out.append(load_rule(c))
        except Exception:
            continue
    return out


def _tiers_line(tiers):
    parts, prev = [], 0
    for t in tiers:
        d = t.get("days_per_year")
        up = t.get("up_to_years")
        if up is None:
            parts.append(f"{d} يومًا عن كل سنة خدمة" if prev == 0 else f"{d} يومًا عن كل سنة بعد السنة {prev}")
        else:
            parts.append(f"{d} يومًا عن كل سنة في أول {up} سنوات" if prev == 0
                         else f"{d} يومًا عن كل سنة من السنة {prev} إلى {up}")
            prev = up
    return "، و".join(parts)


def _cap_text(obj):
    bits = []
    cap = obj.get("cap_months_of_wage")
    if cap:
        bits.append(f"بحد أقصى {cap} شهرًا من الأجر")
    return (" · " + " · ".join(bits)) if bits else ""


def formula_text(r):
    calc = r["calc"]
    if calc.get("model") == "days_per_year_variants":
        rows = []
        for v in calc["variants"]:
            rows.append(f'<b>{esc(v["label_ar"])}:</b> {_tiers_line(v["tiers"])}{_cap_text(v)}')
        text = "<br>".join(rows)
    else:
        text = _tiers_line(calc["tiers"]) + _cap_text(calc)
    if calc.get("min_service_months"):
        text += f'<br>ولا استحقاق قبل إتمام {calc["min_service_months"]} شهر خدمة.'
    if calc.get("pro_rata_fractions"):
        text += "<br>وتُحسب كسور السنة بنسبة المدة المقضاة."
    if calc.get("service_note_ar"):
        text += f'<br>{esc(calc["service_note_ar"])}'
    if calc.get("agreed_rate", {}).get("enabled"):
        a = calc["agreed_rate"]
        text += (f'<br>{esc(a["hint_ar"])}')
    return text


def _factor_words(f):
    for k, v in FACTOR_AR.items():
        if abs(float(f) - k) < 0.001:
            return v
    return f"{float(f) * 100:.2f}%"


def reasons_html(r):
    if not r.get("reason_input"):
        return f'<p>{esc(r.get("reason_note_ar", ""))}</p>'
    rows = []
    for reason in r.get("reasons", []):
        if reason.get("kind") == "tiered":
            prev = 0
            bits = []
            for t in reason["tiers"]:
                up = t.get("up_to_years")
                if up is None:
                    bits.append(f'ما فوق {prev} سنة: {_factor_words(t["factor"])}')
                else:
                    bits.append(f'حتى {up} سنة: {_factor_words(t["factor"])}')
                    prev = up
            detail = " · ".join(bits)
        else:
            detail = _factor_words(reason.get("factor", 1))
        rows.append(f'<tr><td>{esc(reason["label_ar"])}</td><td>{detail}</td>'
                    f'<td>{esc(reason.get("article", ""))}</td></tr>')
    return ('<div class="tablewrap"><table class="atable"><thead><tr><th>سبب انتهاء الخدمة</th>'
            '<th>أثر السبب على المكافأة</th><th>المادة</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def gates_html(r):
    gates = r.get("gates") or []
    if not gates:
        return ""
    items = []
    for g in gates:
        items.append(f'<li><b>{esc(g["label_ar"])}</b>: {esc(g.get("note_ar", ""))}'
                     + (f' ({esc(g.get("article", ""))})' if g.get("article") else "") + "</li>")
    return "<h3>حالات لا تعطيها هذه الحاسبة رقمًا</h3><ul>" + "".join(items) + "</ul>"


def sources_html(r):
    items = []
    for s in r.get("sources", []):
        items.append(f'<li><a href="{esc(s["url"])}" rel="nofollow noopener" target="_blank">'
                     f'{esc(s["label_ar"])}</a> — روجعت في {esc(s["reviewed"])}</li>')
    return "<ul class=\"calc-src\">" + "".join(items) + "</ul>"


def country_section(r):
    code = r["id"]
    limits = "".join(f"<li>{esc(x)}</li>" for x in r.get("limitations_ar", []))
    upcoming = ""
    if r.get("upcoming"):
        u = r["upcoming"]
        upcoming = (f'<h3>{esc(u["label_ar"])}</h3><p>{esc(u["note_ar"])} '
                    f'<a href="{esc(u["source_url"])}" rel="nofollow noopener" target="_blank">المصدر</a></p>')
    mech = ""
    if r.get("mechanism"):
        m = r["mechanism"]
        mech = (f'<h3>{esc(m["label_ar"])}</h3><p>{esc(m["note_ar"])} '
                f'<a href="{esc(m["source_url"])}" rel="nofollow noopener" target="_blank">المصدر</a></p>')
    return (
        f'<details class="calc-country" data-country-section="{code}" id="eos-{code}">'
        f'<summary>مكافأة نهاية الخدمة في {esc(r["name_ar"])}</summary>'
        f'<h3>السند القانوني</h3><p>{esc(r["law"]["title_ar"])} · {esc(r["law"]["instrument_ar"])} '
        f'<a href="{esc(r["law"]["url"])}" rel="nofollow noopener" target="_blank">'
        f'{esc(r["law"].get("url_label_ar", "المصدر"))}</a></p>'
        f'<h3>أساس الحساب</h3><p>{esc(r["base_wage"]["rule_ar"])} '
        f'{esc(r["base_wage"].get("excluded_ar", ""))}</p>'
        f'<h3>المعادلة</h3><p>{formula_text(r)}</p>'
        f'<h3>أثر سبب انتهاء الخدمة</h3>{reasons_html(r)}'
        f'{mech}{upcoming}'
        f'{gates_html(r)}'
        f'<h3>ما لا تحسبه هذه الحاسبة</h3><ul>{limits}</ul>'
        f'<h3>المصادر</h3>{sources_html(r)}'
        f'<p class="calc-src">{esc(r["law"].get("verified_how_ar", ""))}</p>'
        f'</details>'
    )


def eos_body(rules):
    tabs = "".join(
        f'<button type="button" class="calc-tab{" on" if r["id"] == "sa" else ""}" '
        f'data-country="{r["id"]}" aria-pressed="{"true" if r["id"] == "sa" else "false"}">'
        f'{esc(r["name_ar"])}</button>' for r in rules)
    sections = "".join(country_section(r) for r in rules)
    reviewed = rules[0]["reviewed"] if rules else ""
    return (
        '<section class="calc-hero">'
        '<p class="calc-crumb"><a href="index.html">الرئيسية</a> › '
        '<a href="section-calc.html">حاسبات الخليج</a> › مكافأة نهاية الخدمة</p>'
        '<h1>حاسبة مكافأة نهاية الخدمة في دول الخليج</h1>'
        '<p>اختر الدولة، وأدخل أجرك وتاريخ بداية الخدمة ونهايتها، فتحصل على مكافأة تقديرية '
        'مع خطوات الحساب والمعادلة ورقم المادة التي بُنيت عليها. كل دولة بقانونها: لا نطبّق '
        'قانون دولة على أخرى، وحين لا يعطي القانون رقمًا للحالة نقول ذلك بدل أن نخمّن.</p>'
        '</section>'

        '<div class="calc-tabs" id="eos-tabs" role="group" aria-label="اختر الدولة">' + tabs + '</div>'

        '<div class="calc-grid notranslate" translate="no">'
        '<div class="calc-panel" id="eos-form">'
        '<h2>بيانات الحساب</h2>'
        '<noscript><div class="astro-note">الحساب التفاعلي يحتاج جافاسكربت. قواعد كل دولة '
        'ومعادلتها ومصادرها منشورة نصًا أسفل الصفحة.</div></noscript>'
        '</div>'
        '<div class="calc-result" aria-live="polite">'
        '<div class="head"><h2>المكافأة التقديرية</h2></div>'
        '<div class="calc-big"><span id="eos-big">–</span> <span class="unit" id="eos-unit"></span></div>'
        '<ol class="calc-steps" id="eos-steps"></ol>'
        '<div class="calc-flag" id="eos-flag"></div>'
        '<ul class="calc-limits" id="eos-note"></ul>'
        '<p class="calc-law" id="eos-law"></p>'
        '<p class="calc-meta" id="eos-meta"></p>'
        '</div>'
        '</div>'

        '<div class="calc-notes">'
        '<h2>كيف تُقرأ النتيجة</h2>'
        '<p>الرقم تقديري محسوب على القانون المكتوب في الصفحة، وعلى الأجر والمدة اللذين تدخلهما. '
        'وهو لا يشمل تعويضات أخرى قد تستحق عند الإنهاء، ولا خصومات قد تكون عليك، ولا يغني عن '
        'حساب الجهة الرسمية أو حكم قضائي.</p>'
        '<h3>قواعد بنينا عليها</h3>'
        '<ul>'
        '<li>لا ننقل قاعدة من دولة إلى أخرى، ولا نطبّق ضريبة أو استقطاعًا غير منصوص عليه.</li>'
        '<li>كل رقم يظهر معه رقم المادة ورابط المصدر وتاريخ آخر مراجعة، داخل الصفحة لا في حاشية.</li>'
        '<li>الشهر 30 يومًا في تحويل المدة إلى سنوات، وكسور السنة تُحسب بنسبة المدة.</li>'
        '<li>إذا لم نستطع التحقق من نص رسمي محدَّث، لا نعرض رقمًا، ونقول ما ينقص.</li>'
        '</ul>'
        f'<span class="calc-review">آخر مراجعة لقواعد الدول: {esc(reviewed)}</span>'
        '</div>'

        '<div class="sec-title"><h2>قواعد كل دولة ومصادرها</h2></div>'
        '<div class="calc-country-list">' + sections + '</div>'
        + disclaimer()
    )


def build_eos(breaking=""):
    rules = rules_all()
    if not rules:
        return None
    url = f"{SITE}/calc-end-of-service.html"
    title = "حاسبة مكافأة نهاية الخدمة في السعودية والإمارات وقطر وعُمان والبحرين والكويت | حاسبات الخليج"
    desc = ("احسب مكافأة نهاية الخدمة حسب قانون كل دولة: المعادلة، وسقف المكافأة، وأثر الاستقالة "
            "أو الإنهاء، مع رقم المادة ورابط المصدر الرسمي وتاريخ المراجعة.")
    app = {"@context": "https://schema.org", "@type": "WebApplication",
           "name": "حاسبة مكافأة نهاية الخدمة", "url": url,
           "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
           "inLanguage": "ar", "isPartOf": {"@id": SITE + "/#website"},
           "publisher": {"@id": SITE + "/#organization"},
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
           "description": desc}
    extra = page_head(url, title, desc, [
        web_page_node(url, title, desc),
        breadcrumb_node(url, [("الرئيسية", SITE + "/"),
                              ("حاسبات الخليج", SITE + "/section-calc.html"),
                              ("مكافأة نهاية الخدمة", url)]),
        app,
    ])
    extra += f'<script src="calc-eos.js?v={_asset_ver()}" defer></script>'
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    html = top + '<div class="wrap">' + eos_body(rules) + "</div>" + B.SHELL_FOOT
    return "calc-end-of-service.html", html


# =========================== صافي الراتب ===========================
SALARY_CODES = ["sa", "ae", "qa", "om"]
SALARY_REVIEWED = "2026-12-12"


def salary_rules():
    out = []
    for c in SALARY_CODES:
        try:
            with open(os.path.join(HERE, "calc-salary-%s.json" % c), encoding="utf-8") as f:
                out.append(json.load(f))
        except Exception:
            continue
    return out


def salary_rates_table(r):
    rows = []
    for c in r.get("categories", []):
        rows.append(
            f'<tr><td>{esc(c["label_ar"])}</td>'
            f'<td class="num">{esc(str(c.get("employee_rate", 0)))}%</td>'
            f'<td class="num">{esc(str(c.get("employer_rate", 0)))}%</td>'
            f'<td>{esc(c.get("employee_note_ar", ""))}</td></tr>')
    return ('<div class="tablewrap"><table class="atable"><thead><tr><th>فئة العامل</th>'
            '<th class="num">حصتك</th><th class="num">حصة صاحب العمل</th><th>ملاحظة</th>'
            '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')


def salary_schedule_table(r):
    """جدول النسب المتعاقبة بالسنوات، حتى يرى القارئ أن النسبة ما زالت تتدرج."""
    rows = r.get("schedule") or []
    if not rows:
        return ""
    out = []
    for row in rows:
        out.append(f'<tr><td class="num">{esc(row["from"])}</td>'
                   f'<td class="num">{esc(str(row["employee"]))}%</td>'
                   f'<td class="num">{esc(str(row["employer"]))}%</td></tr>')
    return ('<h3>جدول النسب بالسنة</h3><div class="tablewrap"><table class="atable"><thead><tr>'
            '<th class="num">يبدأ من</th><th class="num">حصة العامل</th><th class="num">حصة صاحب العمل</th>'
            '</tr></thead><tbody>' + "".join(out) + '</tbody></table></div>'
            '<p class="calc-src">النسبة تتدرج في كل يوليو حتى 2028، فمن يقرأ قسيمة راتبه بعد التحديث سيجد رقمًا مختلفًا.</p>')


def salary_tax_note(r):
    """سطر ضريبة الدخل بتاريخه، وما هو معلن مستقبلًا دون تقدير."""
    tax = r.get("income_tax") or {}
    if not tax:
        return ""
    out = f'<p><b>ضريبة الدخل:</b> {esc(tax.get("note_ar", ""))}</p>'
    up = tax.get("upcoming")
    if up:
        out += ('<div class="astro-note"><b>' + esc(up["title_ar"]) + '</b> · ' + esc(up["instrument_ar"]) +
                ' · ' + esc(up["starts"]) + '<br>' + esc(up["note_ar"]) +
                ' <a href="' + esc(up["source_url"]) + '" rel="nofollow noopener" target="_blank">هيئة الضرائب العُمانية</a>' +
                ' · قُرئ في ' + esc(up["read_on"]) + '</div>')
    return out


def salary_section(r):
    code = r["id"]
    limits = "".join(f"<li>{esc(x)}</li>" for x in r.get("limitations_ar", []))
    assum = "".join(f"<li>{esc(x)}</li>" for x in r.get("assumptions_ar", []))
    return (
        f'<details class="calc-country" data-salary-section="{code}" id="sal-{code}">'
        f'<summary>صافي الراتب في {esc(r["name_ar"])}</summary>'
        f'<h3>السند والنسب</h3>'
        f'<p>{esc(r["law"]["title_ar"])} · {esc(r["law"]["instrument_ar"])} '
        f'<a href="{esc(r["law"]["url"])}" rel="nofollow noopener" target="_blank">'
        f'{esc(r["law"].get("url_label_ar", "المصدر"))}</a></p>'
        f'<p>{esc(r.get("rates_note_ar", ""))}</p>'
        f'{salary_tax_note(r)}'
        f'{salary_schedule_table(r)}'
        f'{salary_rates_table(r)}'
        f'<h3>الافتراضات</h3><ul>{assum}</ul>'
        f'<h3>ما لا تحسبه هذه الصفحة</h3><ul>{limits}</ul>'
        f'<h3>المصادر</h3>{sources_html(r)}'
        f'<p class="calc-src">{esc(r["law"].get("verified_how_ar", ""))}</p>'
        f'</details>'
    )


def salary_body(rules):
    tabs = "".join(
        f'<button type="button" class="calc-tab{" on" if r["id"] == "sa" else ""}" '
        f'data-country="{r["id"]}" aria-pressed="{"true" if r["id"] == "sa" else "false"}">'
        f'{esc(r["name_ar"])}</button>' for r in rules)
    sections = "".join(salary_section(r) for r in rules)
    return (
        '<section class="calc-hero">'
        '<p class="calc-crumb"><a href="index.html">الرئيسية</a> › '
        '<a href="section-calc.html">حاسبات الخليج</a> › صافي الراتب</p>'
        '<h1>حاسبة صافي الراتب في دول الخليج</h1>'
        '<p>من الراتب الإجمالي إلى الصافي، مع كل استقطاع بندًا بندًا والنسبة التي جاء منها. '
        'لكل دولة نظامها: لا نطبّق ضريبة دخل خليجية موحدة ولا نظام تأمينات واحد على الجميع، '
        'والنسبة تختلف بحسب فئة العامل وبالسنة، فكل نسبة في الصفحة مذكورة مع مصدرها وتاريخها.</p>'
        '</section>'

        '<div class="calc-tabs" id="sal-tabs" role="group" aria-label="اختر الدولة">' + tabs + '</div>'

        '<div class="calc-grid notranslate" translate="no">'
        '<div class="calc-panel" id="sal-form">'
        '<h2>بيانات الراتب</h2>'
        '<noscript><div class="astro-note">الحساب يحتاج جافاسكربت. النسب والمصادر منشورة نصًا أسفل الصفحة.</div></noscript>'
        '</div>'
        '<div class="calc-result" aria-live="polite">'
        '<div class="head"><h2>الصافي التقديري</h2></div>'
        '<div class="calc-big"><span id="sal-big">–</span> <span class="unit" id="sal-unit"></span></div>'
        '<ol class="calc-steps" id="sal-steps"></ol>'
        '<div class="calc-flag" id="sal-flag"></div>'
        '<ul class="calc-limits" id="sal-note"></ul>'
        '<p class="calc-law" id="sal-law"></p>'
        '<p class="calc-meta" id="sal-meta"></p>'
        '</div>'
        '</div>'

        '<div class="calc-notes">'
        '<h2>كيف تُقرأ النتيجة</h2>'
        '<p>الرقم تقديري، مبني على الأجر الذي تدخله وعلى النسبة المنشورة للفئة التي تختارها. '
        'وهو لا يشمل استقطاعات لم تذكرها، ولا يغني عن قسيمة الراتب أو حساب جهة التأمينات.</p>'
        '<h3>قواعد بنينا عليها</h3>'
        '<ul>'
        f'<li>لا توجد ضريبة دخل على الأفراد في الدول الأربع <b>حتى تاريخ مراجعة النسب ({esc(SALARY_REVIEWED)})</b>، '
        'والصفحة تقول ذلك بدل أن تفترض ضريبة. ويُستثنى من ذلك عُمان: صدر قانون ضريبة الدخل على الأفراد '
        'بالمرسوم السلطاني 56/2025 ويبدأ العمل به في مطلع 2028، والحاسبة لا تحسبه ولا تقدّر نسبه.</li>'
        '<li>الاشتراك يُخصم من فئة العامل المشمولة وحدها؛ فالمقيم في الإمارات وقطر وعُمان لا تُخصم منه اشتراكات معاشات، وغير السعودي في السعودية لا تُخصم منه.</li>'
        '<li>كل نسبة تحمل تاريخ نشرها وتاريخ قراءتها، لأن النسب تتغير بالسنوات.</li>'
        '<li>حصة صاحب العمل تظهر كمعلومة ولا تُخصم من راتبك.</li>'
        '</ul>'
        '</div>'

        '<div class="calc-notes"><h2>دولتان خارج الصفحة الآن</h2>'
        '<p>الكويت والبحرين لا تحسبهما هذه الصفحة، وليس لأنهما بلا نظام، بل لأنني لم أقرأ جدول النسب '
        'للسنة الحالية من مصدره الرسمي: جدول المؤسسة العامة للتأمينات الاجتماعية في الكويت لم يظهر في '
        'القسم الذي وصلت إليه، وجدول الهيئة العامة للتأمين الاجتماعي في البحرين يتغير سنويًا ولم أحصل على '
        'نسخته النافذة. أفضل من رقم غير متحقق: لا رقم. وستُضافان حين يُقرأ الجدولان من مصدرهما.</p></div>'
        '<div class="sec-title"><h2>النسب ومصادرها لكل دولة</h2></div>'
        '<div class="calc-country-list">' + sections + '</div>'
        + disclaimer()
    )


def build_salary(breaking=""):
    rules = salary_rules()
    if not rules:
        return None
    url = f"{SITE}/calc-net-salary.html"
    title = "حاسبة صافي الراتب في السعودية والإمارات وقطر وعُمان | حاسبات الخليج"
    desc = ("احسب صافي راتبك بعد التأمينات الاجتماعية والاستقطاعات، مع تفصيل كل بند والنسبة "
            "التي جاء منها ومصدرها الرسمي وتاريخ قراءتها.")
    app = {"@context": "https://schema.org", "@type": "WebApplication",
           "name": "حاسبة صافي الراتب", "url": url,
           "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
           "inLanguage": "ar", "isPartOf": {"@id": SITE + "/#website"},
           "publisher": {"@id": SITE + "/#organization"},
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
           "description": desc}
    extra = page_head(url, title, desc, [
        web_page_node(url, title, desc),
        breadcrumb_node(url, [("الرئيسية", SITE + "/"),
                              ("حاسبات الخليج", SITE + "/section-calc.html"),
                              ("صافي الراتب", url)]),
        app,
    ])
    extra += f'<script src="calc-salary.js?v={_asset_ver()}" defer></script>'
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    html = top + '<div class="wrap">' + salary_body(rules) + "</div>" + B.SHELL_FOOT
    return "calc-net-salary.html", html


# ============================== الزكاة ==============================
def zakat_rules():
    try:
        with open(os.path.join(HERE, "calc-zakat.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def zakat_contested(r):
    out = []
    for c in r.get("contested", []):
        pos = "".join(f"<li>{esc(x)}</li>" for x in c.get("positions_ar", []))
        out.append(f'<div class="zk-point"><h3>{esc(c["title_ar"])}</h3><ul>{pos}</ul>'
                   f'<p class="calc-src">{esc(c.get("note_ar", ""))}</p></div>')
    return "".join(out)


def zakat_body(r):
    limits = "".join(f"<li>{esc(x)}</li>" for x in r.get("limitations_ar", []))
    assum = "".join(f"<li>{esc(x)}</li>" for x in r.get("assumptions_ar", []))
    return (
        '<section class="calc-hero">'
        '<p class="calc-crumb"><a href="index.html">الرئيسية</a> › '
        '<a href="section-calc.html">حاسبات الخليج</a> › الزكاة</p>'
        '<h1>حاسبة الزكاة</h1>'
        '<p>احسب الوعاء الزكوي والنصاب والزكاة المستحقة، بسعر ذهب وفضة محدَّث يظهر معه وقت تحديثه. '
        'النصاب بالذهب أو بالفضة اختيار صريح لك، والحول شرط معلن، والمسائل الخلافية معروضة '
        'بأسمائها وأصحاب كل قول، لا محسومة برأي واحد.</p>'
        '</section>'
        '<div class="calc-grid notranslate" translate="no">'
        '<div class="calc-panel" id="zk-form"><h2>بيانات المال</h2>'
        '<noscript><div class="astro-note">الحساب يحتاج جافاسكربت. القواعد والنصاب والمصادر منشورة نصًا أسفل الصفحة.</div></noscript>'
        '</div>'
        '<div class="calc-result" aria-live="polite">'
        '<div class="head"><h2>الزكاة التقديرية</h2></div>'
        '<div class="calc-big"><span id="zk-big">–</span> <span class="unit" id="zk-unit"></span></div>'
        '<ol class="calc-steps" id="zk-steps"></ol>'
        '<div class="calc-flag" id="zk-flag"></div>'
        '<ul class="calc-limits" id="zk-note"></ul>'
        '<p class="calc-law" id="zk-meta"></p>'
        '</div>'
        '</div>'
        '<div class="hz"><div class="hz-head"><h2>الأسعار المستخدمة</h2>'
        '<span class="hz-energy">وقت التحديث مع كل سعر</span></div>'
        '<ul class="calc-src" id="zk-prices"><li>جارٍ جلب أسعار الذهب والفضة…</li></ul>'
        '<p class="astro-line">المصدر: Gold-API لسعر الأونصة بالدولار، وExchangeRate-API لسعر الصرف. '
        'السعر لحظة الحساب، وسعر المصنعية غير داخل فيه.</p></div>'
        '<div class="calc-notes"><h2>كيف تُحسب</h2>'
        f'<p>الزكاة ربع العشر، أي {r["rate_percent"]}% من الوعاء الزكوي. والوعاء = النقد والمدخرات '
        'والأموال المرجوة وقيمة الذهب والفضة، ناقص الديون الحالة التي عليك. والنصاب '
        f'{r["nisab"]["gold_grams"]} جرامًا من الذهب أو {r["nisab"]["silver_grams"]} جرامًا من الفضة، '
        'ويُقارن به الوعاء، ولا زكاة قبل اكتمال الحول.</p>'
        f'<h3>الافتراضات</h3><ul>{assum}</ul>'
        f'<h3>ما لا تحسبه هذه الحاسبة</h3><ul>{limits}</ul>'
        f'<span class="calc-review">آخر مراجعة للقواعد: {esc(r["reviewed"])}</span></div>'
        '<div class="sec-title"><h2>المسائل الخلافية، كما هي</h2></div>'
        '<div class="calc-notes">' + zakat_contested(r) +
        '<p class="calc-src">الحاسبة لا تفتي ولا تختار عنك في هذه المسائل؛ تعرض الاثنين حيث يمكن الحساب، '
        'وتترك الباقي لجهة تثق بعلمها.</p>'
        '<h3>جهات الزكاة الرسمية في الخليج</h3>' + sources_html(r) + '</div>'
        + disclaimer()
    )


def build_zakat(breaking=""):
    r = zakat_rules()
    if not r:
        return None
    url = f"{SITE}/calc-zakat.html"
    title = "حاسبة الزكاة: النصاب والوعاء والمستحق بسعر الذهب والفضة اليوم | حاسبات الخليج"
    desc = ("احسب زكاة النقد والمدخرات والذهب والفضة والأموال المرجوة، مع النصاب بالذهب أو الفضة، "
            "وسعر المعدن ووقت تحديثه، وشرط الحول، والمسائل الخلافية معروضة بأسمائها.")
    app = {"@context": "https://schema.org", "@type": "WebApplication",
           "name": "حاسبة الزكاة", "url": url,
           "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
           "inLanguage": "ar", "isPartOf": {"@id": SITE + "/#website"},
           "publisher": {"@id": SITE + "/#organization"},
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
           "description": desc}
    extra = page_head(url, title, desc, [
        web_page_node(url, title, desc),
        breadcrumb_node(url, [("الرئيسية", SITE + "/"),
                              ("حاسبات الخليج", SITE + "/section-calc.html"),
                              ("الزكاة", url)]),
        app,
    ])
    extra += f'<script src="calc-zakat.js?v={_asset_ver()}" defer></script>'
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    html = top + '<div class="wrap">' + zakat_body(r) + "</div>" + B.SHELL_FOOT
    return "calc-zakat.html", html


# ============================ نقطة الدخول ============================
def build(articles=None, breaking="", refs=None):
    pages = []
    built = [build_section(breaking, refs), build_currency(breaking), build_eos(breaking),
             build_salary(breaking),
             build_zakat(breaking)]
    for item in built:
        if not item:
            continue
        name, html = item
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(html)
        pages.append(name)
    return pages


if __name__ == "__main__":
    print(build([], ""))
