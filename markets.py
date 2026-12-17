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
    "bh": {"name": "البحرين", "cur": "BHD", "cur_ar": "دينار بحريني", "dec": 3, "page": "bahrain.html"},
    "kw": {"name": "الكويت", "cur": "KWD", "cur_ar": "دينار كويتي", "dec": 3, "page": "kuwait.html"},
}
DUBAI = {"name": "دبي", "cur": "AED", "cur_ar": "درهم إماراتي", "dec": 2, "page": "uae.html",
         "hol": "ae"}
MK = dict(CC)
MK["dubai"] = DUBAI
SWITCH = [("sa", "السعودية", "gold-sa.html"), ("ae", "الإمارات", "gold-ae.html"),
          ("dubai", "دبي", "gold-dubai.html"), ("qa", "قطر", "gold-qa.html"),
          ("om", "عُمان", "gold-om.html"),
          ("bh", "البحرين", "gold-bh.html"), ("kw", "الكويت", "gold-kw.html")]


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


def money(v, c):
    return f"{fmt(v, c['dec'])} {c['cur_ar']}"


def gold_ts(gold):
    return gold.get("quote_time") or gold.get("fetched_at")


def intro_line(c, g, gold):
    """جملة افتتاحية مولّدة من نفس بيانات التسعيرة، وليست مكتوبة يدويًا."""
    p24 = money(g[24], c)
    p21 = money(g[21], c)
    ts = esc(stamp(gold_ts(gold)))
    if is_stale(gold):
        return (f'<p class="astro-lead">آخر تسعيرة متاحة لدينا لجرام الذهب في {esc(c["name"])} هي '
                f'<b>{p24}</b> لعيار 24 و<b>{p21}</b> لعيار 21، من تسعيرة {ts}. '
                f'وهذه ليست سعر اليوم، لأننا لم نتمكن من جلب تسعيرة أحدث، والأرقام المعروضة هي آخر سعر معروف.</p>')
    return (f'<p class="astro-lead">أسعار الذهب اليوم في {esc(c["name"])}: جرام عيار 24 بـ<b>{p24}</b> '
            f'وجرام عيار 21 بـ<b>{p21}</b>، بحسب تسعيرة {ts}. والأرقام محسوبة من سعر أونصة عالمي واحد '
            f'وسعر صرف {esc(c["cur_ar"])}، وهي إرشادية لا تشمل المصنعية ولا الضريبة.</p>')


def usd_line(c, rates, fx):
    return (f'<p class="astro-line">سعر الدولار في {esc(c["name"])} اليوم '
            f'<b>{fmt(rates[c["cur"]], c["dec"])} {esc(c["cur_ar"])}</b> للدولار الواحد، '
            f'والأسعار المرجعية محدَّثة {esc(stamp(fx.get("fetched_at")))}.</p>')


def faq_pairs(c, g, gold, rates):
    """أربعة أسئلة بإجابات من نفس الأرقام المعروضة، بلا أي رقم إضافي."""
    ts = esc(stamp(gold_ts(gold)))
    p21 = money(g[21], c)
    oz = gold["usd_oz"]
    rate = rates[c["cur"]]
    stale = " وهي ليست سعر اليوم لأننا لم نتمكن من جلب تسعيرة أحدث." if is_stale(gold) else ""
    return [
        (f"كم سعر جرام الذهب عيار 21 اليوم في {c['name']}؟",
         f"{p21}، محسوبًا من سعر الأونصة العالمي ({fmt(oz, 2)} دولار) وسعر صرف {c['cur_ar']}، وفق تسعيرة {ts}.{stale}"),
        (f"كم سعر أونصة الذهب اليوم بال{c['cur_ar']}؟",
         f"{money(oz * rate, c)} للأونصة، أي ما يعادل {fmt(oz, 2)} دولار للأونصة."),
        (f"كم سعر الدولار في {c['name']} اليوم؟",
         f"{fmt(rate, c['dec'])} {c['cur_ar']} للدولار الواحد، وهو سعر الصرف المرجعي المستخدم في كل الحسابات أعلاه."),
        ("هل سعر الذهب المعروض يشمل المصنعية والضريبة؟",
         "لا. الأسعار محسوبة من سعر الأونصة العالمي وسعر الصرف المعلن، ولا تشمل المصنعية ولا ضريبة القيمة المضافة "
         "ولا هامش التاجر، وسعر المحلات يزيد عليها."),
    ]


def page_faq(cc, data):
    """أسئلة الصفحة وأجوبتها من نفس أرقام prices.json — تُستخدم في الـHTML وفي FAQPage."""
    c = MK[cc]
    gold = (data or {}).get("gold") or {}
    rates = dict(((data or {}).get("fx") or {}).get("rates") or {})
    rates.setdefault("USD", 1.0)
    rate = rates.get(c["cur"])
    if not gold.get("usd_oz") or not rate:
        return []
    g = grams(gold["usd_oz"], rate)
    return faq_pairs(c, g, gold, rates)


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
    parts.append(f'<h1 class="astro-h1">أسعار الذهب اليوم في {esc(c["name"])}</h1>')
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
        parts.append(intro_line(c, g, gold))
        rows = "".join(
            f'<tr><td>عيار {k}</td><td>{fmt(g[k], c["dec"])} {esc(c["cur_ar"])}</td></tr>' for k in KARATS)
        parts.append(f'''<div class="hz">
<div class="hz-head"><h2>أسعار الذهب اليوم في {esc(c["name"])} بجميع العيارات</h2><span class="hz-energy">وقت التسعيرة: {esc(stamp(gold_ts(gold)))}</span></div>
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
            f'<td>{fmt(rate / rates[code], 4)}</td>'
            f'<td>{fmt(rates[code] / rate, 4)}</td></tr>'
            for code, ar, _ in FX_SHOW if code in rates)
        parts.append(f'''<div class="hz">
<div class="hz-head"><h2>سعر الدولار في {esc(c["name"])} اليوم</h2><span class="hz-energy">آخر تحديث: {esc(stamp(fx.get("fetched_at")))}</span></div>
{usd_line(c, rates, fx)}
<div class="tablewrap"><table class="atable"><thead><tr><th>العملة</th><th>1 وحدة = كم {esc(c["cur_ar"])}</th><th>1 {esc(c["cur_ar"])} = كم من العملة</th></tr></thead><tbody>{fxrows}</tbody></table></div>
<p class="astro-line">المصدر: {esc(fx.get("source", ""))} — أسعار مرجعية تُحدَّث مرة كل يوم.</p>
</div>''')
        opts = "".join(f'<option value="{k}">{esc(k)}</option>' for k, _, _ in FX_SHOW if k in rates)
        parts.append(f'''<div class="hz">
<div class="hz-head"><h2>محول سريع</h2></div>
<div class="conv">
<input id="amt" type="number" value="100" min="0" step="1" inputmode="decimal">
<select id="cur">{opts}</select>
<span class="conv-out"><b id="res">—</b> {esc(c["cur_ar"])}</span>
</div>
<p class="astro-line">اكتب المبلغ واختر العملة؛ التحويل يستخدم نفس الأسعار أعلاه.</p>
<script>(function(){{var r={json.dumps({k: rate / rates[k] for k, _, _ in FX_SHOW if k in rates})};
function go(){{var a=parseFloat(document.getElementById('amt').value||'0');
var c=document.getElementById('cur').value;
document.getElementById('res').textContent=(a*r[c]).toLocaleString('ar-EG',{{maximumFractionDigits:{c["dec"]}}});}}
document.getElementById('amt').addEventListener('input',go);document.getElementById('cur').addEventListener('change',go);go();}})();</script>
</div>''')

    # كتلة الحقائق المحلية شرط للبناء: لو فشلت، يفشل البناء كله ولا يُنشر شيء.
    import gold_facts as _gf
    parts.append(_gf.section(cc, c["name"]))

    _pairs = page_faq(cc, data)
    if _pairs:
        import faq as _faq
        parts.append(_faq._pairs_to_html(f"أسئلة شائعة عن أسعار الذهب في {c['name']}", _pairs))

    others = "".join(
        f'<li><a href="gold-{k}.html">الذهب والعملات في {esc(MK[k]["name"])}</a></li>' for k in MK if k != cc)
    # صفحات العطلات موجودة للدول الأربع فقط: ما نربطش لصفحة غير موجودة
    _hol_key = c.get("hol", cc)
    _hol_link = (f'<li><a href="holidays-{_hol_key}.html">المناسبات والرواتب والعطلات في {esc(c["name"])}</a></li>'
                 if _hol_key in ("sa", "ae", "qa", "om") else "")
    parts.append(f'''<div class="sec-title"><h2>روابط</h2></div>
<div class="cgrid"><div class="cbox"><h3>بقية الدول</h3><ul>{others}</ul></div>
<div class="cbox"><h3>من الموقع</h3><ul>
<li><a href="{c["page"]}">أخبار {esc(c["name"])}</a></li>
{_hol_link}
<li><a href="index.html">الصفحة الرئيسية</a></li></ul></div></div>''')
    return "".join(parts)


def head(cc, data):
    c = MK[cc]
    url = f"{SITE}/gold-{cc}.html"
    # كل صفحة ذهب تشير لنفسها: صفحة دبي لها نص مستقل عن دبي (سوق داخل سوق الإمارات)،
    # وربطها بـcanonical بصفحة الإمارات كان يمنع فهرستها مع إن محتواها غير مكرر.
    canon = url
    import seo_overrides as _seo
    _key = f"gold-{cc}"
    if _seo.has(_key):
        title = _seo.title(_key)
        desc = _seo.desc(_key)
    else:
        title = f"أسعار الذهب والعملات في {c['name']} اليوم | هلا بالخليج"
        desc = (f"سعر جرام الذهب في {c['name']} بعيارات 24 و22 و21 و18 و14 بالريال/الدرهم، "
                f"وسعر الأونصة، وأسعار العملات مقابل {c['cur_ar']}، مع وقت آخر تحديث.")
    gold = (data or {}).get("gold") or {}
    ld = {"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#page",
          "url": url, "name": title, "description": desc, "inLanguage": "ar",
          "isPartOf": {"@id": SITE + "/#website"},
          "publisher": {"@id": SITE + "/#organization"}}
    if canon != url:
        ld["mainEntityOfPage"] = canon
    if gold_ts(gold):
        ld["dateModified"] = gold_ts(gold)
    faq_ld = ""
    _pairs = page_faq(cc, data)
    if _pairs:
        import faq as _faq
        faq_ld = f'<script type="application/ld+json">{json.dumps(_faq.ld(url, _pairs), ensure_ascii=False, separators=(",", ":"))}</script>'

    extra = (
        f'<link rel="canonical" href="{esc(canon)}">'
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
        + faq_ld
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
