# -*- coding: utf-8 -*-
"""صفحات المناسبات والرواتب والعطلات لكل دولة."""
import json, os
from datetime import date, datetime
from zoneinfo import ZoneInfo

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")
with open(os.path.join(HERE, "holidays.json"), encoding="utf-8") as _f:
    DATA = json.load(_f)
H = DATA["holidays"]
SRC = DATA["source"]
AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
        "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
AR_D = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
CC = {
 "sa": {"name": "السعودية", "page": "saudi.html", "cur": "الريال السعودي"},
 "ae": {"name": "الإمارات", "page": "uae.html", "cur": "الدرهم الإماراتي"},
 "qa": {"name": "قطر", "page": "qatar.html", "cur": "الريال القطري"},
 "om": {"name": "عُمان", "page": "oman.html", "cur": "الريال العُماني"},
}


def d(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def ar(dt):
    return f"{AR_D[dt.weekday()]} {dt.day} {AR_M[dt.month - 1]} {dt.year}"


def today():
    return datetime.now(TZ).date()


def badge(st):
    if st == "confirmed":
        return '<span class="bd bd-ok">مؤكد</span>'
    return '<span class="bd bd-exp">متوقع</span>'


SWITCH = [("sa", "السعودية"), ("ae", "الإمارات"), ("qa", "قطر"), ("om", "عُمان")]


def switch_bar(cur):
    out = []
    for k, n in SWITCH:
        cls = "sw on" if k == cur else "sw"
        out.append(f'<a class="{cls}" href="holidays-{k}.html">{esc(n)}</a>')
    return '<div class="switchbar">' + "".join(out) + "</div>"


def body(cc):
    c = CC[cc]
    t = today()
    rows_all = sorted(H[cc], key=lambda x: x["date"])
    fut = [x for x in rows_all if d(x["date"]) >= t]
    cards = ""
    for x in fut[:5]:
        dd = d(x["date"])
        left = (dd - t).days
        when = "اليوم" if left == 0 else ("غدًا" if left == 1 else f"بعد {left} يومًا")
        span = f' — {d(x["end"]).day} {AR_M[d(x["end"]).month-1]}' if x.get("end") else ""
        cards += (f'<div class="acard"><div class="ac-head"><span class="ac-name">{esc(x["name"])}</span>'
                  f'{badge(x["status"])}</div><p class="ac-dates">{esc(ar(dd))}{esc(span)}</p>'
                  f'<p class="sc-today">{esc(when)}</p></div>')
    if not cards:
        cards = '<p class="astro-line">لا توجد مناسبات مسجلة قادمة في الجدول الحالي.</p>'

    def table(year):
        rs = ""
        for x in rows_all:
            if not x["date"].startswith(str(year)):
                continue
            span = (f'من {esc(ar(d(x["date"])))} إلى {esc(ar(d(x["end"])))}'
                    if x.get("end") else esc(ar(d(x["date"]))))
            past = '<span class="bd bd-past">انتهت</span>' if d(x.get("end") or x["date"]) < t else ""
            rs += (f'<tr><td>{span}</td><td>{esc(x["name"])}</td><td>{esc(x["kind"])}</td>'
                   f'<td>{badge(x["status"])} {past}</td></tr>')
        return rs

    _lg = (DATA.get("legal") or {}).get(cc) or {}
    legal_html = ""
    if _lg:
        _parts = [f'<h2>{esc(_lg.get("title", "الأساس القانوني"))}</h2>']
        for _it in (_lg.get("items") or []):
            _parts.append(f'<p>{_it["text"]}</p>')
            if _it.get("url"):
                _parts.append(f'<p class="astro-line">المصدر: <a href="{esc(_it["url"])}" target="_blank" rel="noopener nofollow">{esc(_it["source"])}</a> · {esc(_it["date"])}</p>')
        if _lg.get("gap"):
            _parts.append(f'<p class="astro-note">{_lg["gap"]}</p>')
        legal_html = "".join(_parts)

    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <a href="{c["page"]}">أخبار {esc(c["name"])}</a> ‹ <span>المناسبات والعطلات</span></p>
<h1 class="astro-h1">المناسبات والرواتب والعطلات في {esc(c["name"])}</h1>
{switch_bar(cc)}
<p class="astro-lead">العطلات الرسمية والوطنية والدينية والمناسبات المهمة في {esc(c["name"])}، مع العد التنازلي لأقرب مناسبة، وتوضيح لكل تاريخ: هل هو مؤكد رسميًا أم متوقع.</p>
<div class="sec-title"><h2>أقرب المناسبات</h2></div>
<div class="agrid">{cards}</div>
<div class="sec-title"><h2>جدول 2026</h2></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>التاريخ</th><th>المناسبة</th><th>النوع</th><th>الحالة</th></tr></thead><tbody>{table(2026)}</tbody></table></div>
<div class="sec-title"><h2>جدول 2027</h2></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>التاريخ</th><th>المناسبة</th><th>النوع</th><th>الحالة</th></tr></thead><tbody>{table(2027)}</tbody></table></div>
{legal_html}
<h2>مواعيد صرف الرواتب</h2>
<p>مواعيد صرف رواتب القطاع الحكومي في {esc(c["name"])} لها صفحة مستقلة مبنية على إعلان الجهة المختصة في كل دولة، بتاريخه ومصدره: <a href="ref-{cc}-salary-dates.html">مواعيد صرف الرواتب في {esc(c["name"])}</a>.</p>
<h2>عن هذه الصفحة</h2>
<p>التواريخ المنشورة مأخوذة من تقويم العطلات والمناسبات لعامي 2026 و2027، والمصدر مذكور أدناه. المناسبات الدينية تعتمد على التقويم الهجري وتُعلن رسميًا في كل دولة، ولذلك تظهر بحالة «متوقع» حتى يصدر الإعلان الرسمي. المناسبات الوطنية الثابتة تظهر بحالة «مؤكد».</p>
<p class="astro-line">آخر تحديث للصفحة: {esc(ar(t))}.</p>
<h2>المصادر</h2>
<ul class="sources"><li><a href="{esc(SRC["url"])}" target="_blank" rel="noopener nofollow">{esc(SRC["name"])}</a></li></ul>
<div class="sec-title"><h2>روابط</h2></div>
<div class="cgrid"><div class="cbox"><h3>بقية الدول</h3><ul>{"".join(f'<li><a href="holidays-{k}.html">المناسبات والعطلات في {esc(CC[k]["name"])}</a></li>' for k in CC if k != cc)}</ul></div>
<div class="cbox"><h3>من الموقع</h3><ul><li><a href="gold-{cc}.html">أسعار الذهب والعملات في {esc(c["name"])}</a></li><li><a href="{c["page"]}">أخبار {esc(c["name"])}</a></li><li><a href="index.html">الصفحة الرئيسية</a></li></ul></div></div>'''


def build(breaking=""):
    pages = []
    for cc in CC:
        c = CC[cc]
        url = f"{SITE}/holidays-{cc}.html"
        import seo_overrides as _seo
        _key = f"holidays-{cc}"
        if _seo.has(_key):
            title = _seo.title(_key)
            desc = _seo.desc(_key)
        else:
            title = f"المناسبات والعطلات الرسمية في {c['name']} 2026 و2027 | هلا بالخليج"
            desc = (f"العطلات الرسمية والوطنية والدينية في {c['name']} لعامي 2026 و2027، "
                    f"مع العد التنازلي لأقرب مناسبة وتوضيح المؤكد من المتوقع ومصدر كل تاريخ.")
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
        top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                                 extra_head=extra, ga_tag=B.GA_TAG)
        top += B.ad_slot("leaderboard")
        name = f"holidays-{cc}.html"
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(top + '<div class="wrap">' + body(cc) + "</div>" + B.SHELL_FOOT)
        pages.append(name)
    return pages
