# -*- coding: utf-8 -*-
"""أسعار الذهب والعملات لكل دولة، من prices.json (يُحدّثه tools/prices_fetch.py)."""
import json, os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")
OZ_G = 31.1034768
KARATS = [24, 22, 21, 18, 14]
CC = {
    "sa": {"name": "السعودية", "cur": "SAR", "cur_ar": "ريال سعودي", "dec": 2, "page": "saudi.html"},
    "ae": {"name": "الإمارات", "cur": "AED", "cur_ar": "درهم إماراتي", "dec": 2, "page": "uae.html"},
    "qa": {"name": "قطر", "cur": "QAR", "cur_ar": "ريال قطري", "dec": 2, "page": "qatar.html"},
    "om": {"name": "عُمان", "cur": "OMR", "cur_ar": "ريال عُماني", "dec": 3, "page": "oman.html"},
}
DUBAI = {"name": "دبي", "cur": "AED", "cur_ar": "درهم إماراتي", "dec": 2, "page": "uae.html",
         "hol": "ae"}
MK = dict(CC)
MK["dubai"] = DUBAI
SWITCH = [("sa", "السعودية", "gold-sa.html"), ("ae", "الإمارات", "gold-ae.html"),
          ("dubai", "دبي", "gold-dubai.html"), ("qa", "قطر", "gold-qa.html"),
          ("om", "عُمان", "gold-om.html")]


def switch_bar(cur, prefix):
    out = []
    for k, n, _ in SWITCH:
        href = f"{prefix}-{k}.html" if k != "dubai" or prefix == "gold" else f"{prefix}-ae.html"
        cls = "sw on" if k == cur else "sw"
        out.append(f'<a class="{cls}" href="{href}">{esc(n)}</a>')
    return '<div class="switchbar">' + "".join(out) + "</div>"


FX_SHOW = [("USD", "دولار أميركي", 1), ("EUR", "يورو", 1), ("GBP", "جنيه إسترليني", 1),
           ("EGP", "جنيه مصري", 1), ("INR", "روبية هندية", 1), ("KWD", "دينار كويتي", 1),
           ("BHD", "دينار بحريني", 1), ("JOD", "دينار أردني", 1), ("TRY", "ليرة تركية", 1)]


def quote_basis(gold):
    """(وصف أساس السعر, اسم المصدر, هل هو تقدير من العقود الآجلة)"""
    src = gold.get("source") or ""
    sym = (gold.get("symbol") or "").upper()
    if "GC=F" in src or "GC=F" in sym or "Yahoo" in src:
        return ("تقدير مشتق من عقود الذهب الآجلة في بورصة كومكس، وليس سعرًا فوريًا",
                "Yahoo Finance — عقود كومكس الآجلة GC=F", True)
    if "Gold-API" in src or "XAU" in sym:
        return ("سعر فوري (spot) للأونصة بالدولار", "Gold-API — XAU/USD", False)
    return ("سعر أونصة بالدولار كما ورد من المصدر", src or "غير محدد", False)


def quote_age_hours(gold):
    q = gold.get("quote_time") or ""
    try:
        dt = datetime.fromisoformat(q.replace("Z", "+00:00"))
    except Exception:
        return None
    return (datetime.now(TZ) - dt).total_seconds() / 3600.0


def is_stale(gold, hours=8):
    a = quote_age_hours(gold)
    return a is not None and a > hours


def load():
    p = os.path.join(HERE, "prices.json")
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def stamp(iso):
    if not iso:
        return "غير متاح"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(TZ)
    except Exception:
        return "غير متاح"
    months = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
              "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
    return f"{dt.day} {months[dt.month - 1]} {dt.year} — {dt.hour:02d}:{dt.minute:02d} بتوقيت القاهرة"


def fmt(v, dec=2):
    return f"{v:,.{dec}f}"


def grams(usd_oz, rate):
    base = usd_oz / OZ_G * rate
    return {k: base * k / 24.0 for k in KARATS}


def body(cc, data):
    c = MK[cc]
    gold = (data or {}).get("gold") or {}
    fx = (data or {}).get("fx") or {}
    rates = dict(fx.get("rates") or {})
    if rates:
        rates.setdefault("USD", 1.0)
    rate = rates.get(c["cur"])
    parts = []
    parts.append(f'<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <a href="{c["page"]}">أخبار {esc(c["name"])}</a> ‹ <span>الذهب والعملات</span></p>')
    parts.append(f'<h1 class="astro-h1">أسعار الذهب والعملات في {esc(c["name"])}</h1>')
    parts.append(switch_bar(cc, "gold"))
    if cc == "dubai":
        parts.append('<p class="astro-line">سوق دبي جزء من سوق الإمارات، ولا يوجد سعر محلي منفصل لذهب دبي منشور من مصدر نراجعه. '
                     'الأرقام هنا محسوبة بنفس طريقة صفحة الإمارات: سعر الأونصة العالمي مضروبًا في سعر صرف الدرهم، '
                     'وهي إرشادية ولا تشمل المصنعية ولا الضريبة.</p>')

    if gold.get("usd_oz") and rate:
        g = grams(gold["usd_oz"], rate)
        basis_desc, basis_src, _is_fut = quote_basis(gold)
        if is_stale(gold):
            stale_note = (f'<div class="astro-note"><b>تنبيه:</b> آخر تسعيرة متاحة لدينا من '
                          f'{esc(stamp(gold.get("quote_time") or gold.get("fetched_at")))}، ولم نتمكن من جلب تسعيرة أحدث. '
                          f'الأرقام المعروضة هي آخر سعر معروف وليست سعر اليوم.</div>')
        else:
            stale_note = ""
        rows = "".join(
            f'<tr><td>عيار {k}</td><td>{fmt(g[k], c["dec"])} {esc(c["cur_ar"])}</td></tr>' for k in KARATS)
        parts.append(f'''<div class="hz">
<div class="hz-head"><h2>سعر جرام الذهب</h2><span class="hz-energy">وقت التسعيرة: {esc(stamp(gold.get("quote_time") or gold.get("fetched_at")))}</span></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>العيار</th><th>سعر الجرام</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="astro-line">سعر الأونصة العالمي: <b>{fmt(gold["usd_oz"], 2)} دولار</b> ({esc(gold.get("symbol", "XAU/USD"))}) · ما يعادله: <b>{fmt(gold["usd_oz"] * rate, c["dec"])} {esc(c["cur_ar"])}</b></p>
<p class="astro-line">أساس السعر: {esc(basis_desc)} · المصدر: {esc(basis_src)}</p>
{stale_note}
</div>''')
        parts.append('''<div class="astro-note"><b>عن الأسعار:</b> الأسعار إرشادية ومحسوبة من سعر الأونصة العالمي وسعر الصرف المعلن، وليست سعر السوق المحلي.
سعر المحلات يزيد عليها المصنعية والضريبة وهامش التاجر، وقد تختلف من محل لآخر ومن مدينة لأخرى.
لا تتوفر لدينا أسعار شراء وبيع منفصلة من المصدر، ولذلك لا نعرضها.
وقت التسعيرة المذكور أعلاه هو وقت آخر تحديث للسعر من المصدر نفسه، وليس وقت بناء الصفحة.</div>''')
    else:
        parts.append('''<div class="astro-note"><b>تعذر تحديث أسعار الذهب الآن.</b> لم نتمكن من الوصول إلى مصدر السعر في آخر محاولة،
ولذلك لا نعرض رقمًا قديمًا كأنه سعر حالي. ستُحدَّث الصفحة تلقائيًا في المحاولة القادمة.</div>''')

    if rates:
        fxrows = "".join(
            f'<tr><td>{esc(ar)} ({esc(code)})</td>'
            f'<td>{fmt(rates[code] / rate, 4)}</td>'
            f'<td>{fmt(rate / rates[code], 4)}</td></tr>'
            for code, ar, _ in FX_SHOW if code in rates)
        parts.append(f'''<div class="hz">
<div class="hz-head"><h2>أسعار العملات مقابل {esc(c["cur_ar"])}</h2><span class="hz-energy">آخر تحديث: {esc(stamp(fx.get("fetched_at")))}</span></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>العملة</th><th>1 وحدة = كم {esc(c["cur_ar"])}</th><th>1 {esc(c["cur_ar"])} = كم من العملة</th></tr></thead><tbody>{fxrows}</tbody></table></div>
<p class="astro-line">المصدر: {esc(fx.get("source", ""))} — أسعار مرجعية تُحدَّث مرة كل يوم.</p>
</div>''')
        opts = "".join(f'<option value="{rates[k]}">{esc(k)}</option>' for k, _, _ in FX_SHOW if k in rates)
        parts.append(f'''<div class="hz">
<div class="hz-head"><h2>محول سريع</h2></div>
<div class="conv">
<input id="amt" type="number" value="100" min="0" step="1" inputmode="decimal">
<select id="cur">{opts}</select>
<span class="conv-out"><b id="res">—</b> {esc(c["cur_ar"])}</span>
</div>
<p class="astro-line">اكتب المبلغ واختر العملة؛ التحويل يستخدم نفس الأسعار أعلاه.</p>
<script>(function(){{var r={json.dumps({k: rates[k] for k,_,_ in FX_SHOW if k in rates})};
function go(){{var a=parseFloat(document.getElementById('amt').value||'0');
var c=document.getElementById('cur').value;
document.getElementById('res').textContent=(a*r[c]).toLocaleString('ar-EG',{{maximumFractionDigits:{c["dec"]}}});}}
document.getElementById('amt').addEventListener('input',go);document.getElementById('cur').addEventListener('change',go);go();}})();</script>
</div>''')

    others = "".join(
        f'<li><a href="gold-{k}.html">الذهب والعملات في {esc(MK[k]["name"])}</a></li>' for k in MK if k != cc)
    parts.append(f'''<div class="sec-title"><h2>روابط</h2></div>
<div class="cgrid"><div class="cbox"><h3>بقية الدول</h3><ul>{others}</ul></div>
<div class="cbox"><h3>من الموقع</h3><ul>
<li><a href="{c["page"]}">أخبار {esc(c["name"])}</a></li>
<li><a href="holidays-{c.get("hol", cc)}.html">المناسبات والرواتب والعطلات في {esc(c["name"])}</a></li>
<li><a href="index.html">الصفحة الرئيسية</a></li></ul></div></div>''')
    return "".join(parts)


def head(cc, data):
    c = MK[cc]
    url = f"{SITE}/gold-{cc}.html"
    title = f"أسعار الذهب والعملات في {c['name']} اليوم | هلا بالخليج"
    desc = (f"سعر جرام الذهب في {c['name']} بعيارات 24 و22 و21 و18 و14 بالريال/الدرهم، "
            f"وسعر الأونصة، وأسعار العملات مقابل {c['cur_ar']}، مع وقت آخر تحديث.")
    ld = {"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#page",
          "url": url, "name": title, "description": desc, "inLanguage": "ar",
          "isPartOf": {"@id": SITE + "/#website"},
          "publisher": {"@id": SITE + "/#organization"}}
    extra = (
        f'<link rel="canonical" href="{esc(url)}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:site_name" content="هلا بالخليج">'
        f'<meta property="og:locale" content="ar_AR">'
        f'<meta property="og:url" content="{esc(url)}">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:image" content="{SITE}/favicon.png">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{esc(title)}">'
        f'<meta name="twitter:description" content="{esc(desc)}">'
        f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(",", ":"))}</script>'
    )
    return title, desc, extra


def build(breaking=""):
    data = load()
    pages = []
    for cc in MK:
        title, desc, extra = head(cc, data)
        top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                                 extra_head=extra, ga_tag=B.GA_TAG)
        top += B.ad_slot("leaderboard")
        html = top + '<div class="wrap">' + body(cc, data) + "</div>" + B.SHELL_FOOT
        name = f"gold-{cc}.html"
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(html)
        pages.append(name)
    return pages
