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
        '<link rel="stylesheet" href="calc.css">'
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
    '<div class="calc-card is-soon">'
    '<span class="calc-soon">قيد الإعداد</span>'
    '<h2>مكافأة نهاية الخدمة</h2>'
    '<p>مكافأة نهاية الخدمة حسب قانون العمل في كل دولة، مع خطوات الحساب والمعادلة المستخدمة.</p>'
    '<ul><li>السعودية والإمارات وقطر وعُمان والبحرين والكويت، كل دولة بقانونها</li>'
    '<li>فرق العقد محدد المدة وغير محدد المدة</li>'
    '<li>أثر سبب انتهاء الخدمة: استقالة أو إنهاء من صاحب العمل أو حالات أخرى</li></ul>'
    '</div>'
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
    '<div class="calc-card is-soon">'
    '<span class="calc-soon">قيد الإعداد</span>'
    '<h2>صافي الراتب</h2>'
    '<p>من الراتب الإجمالي إلى الصافي، مع تفصيل كل استقطاع بندًا بندًا وبيان الافتراضات.</p>'
    '<ul><li>الأساسي والبدلات والمكافآت الشهرية الثابتة</li>'
    '<li>التأمينات الاجتماعية وما يطبق قانونًا على الحالة</li>'
    '<li>لا نطبق ضريبة دخل خليجية موحدة ولا نظام تأمينات واحد على كل الدول</li></ul>'
    '</div>'
)

CARD_ZAKAT = (
    '<div class="calc-card is-soon">'
    '<span class="calc-soon">قيد الإعداد</span>'
    '<h2>حاسبة الزكاة</h2>'
    '<p>زكاة النقد والذهب والفضة والمدخرات والأموال المرجوة والديون، مع النصاب والحول.</p>'
    '<ul><li>اختيار نصاب الذهب أو الفضة صريحًا، لا مفروضًا</li>'
    '<li>سعر الذهب والفضة المستخدم مع وقت تحديثه</li>'
    '<li>المذهب والمرجع مذكوران، والمسائل الخلافية تُعرض خلافًا لا حكمًا واحدًا</li></ul>'
    '</div>'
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


def build_section(breaking):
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
    html = top + '<div class="wrap">' + section_body() + "</div>" + B.SHELL_FOOT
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
    extra += '<script src="calc-currency.js" defer></script>'
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    html = top + '<div class="wrap">' + currency_body() + "</div>" + B.SHELL_FOOT
    return "calc-currency.html", html


# ============================ نقطة الدخول ============================
def build(articles=None, breaking=""):
    pages = []
    for name, html in (build_section(breaking), build_currency(breaking)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(html)
        pages.append(name)
    return pages


if __name__ == "__main__":
    print(build([], ""))
