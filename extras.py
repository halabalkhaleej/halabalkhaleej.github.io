# -*- coding: utf-8 -*-
"""صفحات مساندة: «ماذا يحدث الآن؟» وأرشيف الأخبار بالبحث والتصفية."""
import json, os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")
AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
        "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
COUNTRIES = [("sa", "السعودية"), ("ae", "الإمارات"), ("qa", "قطر"), ("om", "عُمان"), ("gcc", "الخليج")]


def ar_date(iso):
    dt = datetime.fromisoformat(iso)
    return f"{dt.day} {AR_M[dt.month - 1]} {dt.year}"


def card(a):
    return (f'<a class="ncard" href="article-{a["slug"]}.html" data-c="{esc(a["country_key"])}" '
            f'data-s="{esc(a["section_key"])}" data-d="{a["published"][:10]}" '
            f'data-t="{esc(a["title"] + " " + a["dek"])}">'
            f'<img src="img/t/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="600" height="338">'
            f'<div class="nbody"><div class="chips small"><span class="chip country">{esc(a["country"])}</span>'
            f'<span class="chip">{esc(a["section"])}</span></div>'
            f'<h3>{esc(a["title"])}</h3><p>{esc(a["dek"])}</p>'
            f'<span class="ntime">{ar_date(a["published"])}</span></div></a>')


def shell(title, desc, path, body, breaking, ld=None):
    url = f"{SITE}/{path}"
    extra = (f'<link rel="canonical" href="{esc(url)}">'
             f'<meta property="og:type" content="website">'
             f'<meta property="og:site_name" content="هلا بالخليج">'
             f'<meta property="og:locale" content="ar_AR">'
             f'<meta property="og:url" content="{esc(url)}">'
             f'<meta property="og:title" content="{esc(title)}">'
             f'<meta property="og:description" content="{esc(desc)}">'
             f'<meta property="og:image" content="{SITE}/favicon.png">'
             f'<meta name="twitter:card" content="summary_large_image">'
             f'<meta name="twitter:title" content="{esc(title)}">'
             f'<meta name="twitter:description" content="{esc(desc)}">')
    if ld:
        extra += ('<script type="application/ld+json">'
                  + json.dumps(ld, ensure_ascii=False, separators=(",", ":")) + "</script>")
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    return top + '<div class="wrap">' + body + "</div>" + B.SHELL_FOOT


def now_body(articles):
    now = datetime.now(timezone.utc)
    recent = [a for a in articles
              if datetime.fromisoformat(a["published"]) >= now - timedelta(hours=36)]
    latest = articles[0]
    groups = ""
    for key, name in COUNTRIES:
        rows = [a for a in articles if a["country_key"] == key][:3]
        if not rows:
            continue
        items = "".join(f'<li><a href="article-{a["slug"]}.html">{esc(a["title"])}</a>'
                        f'<span class="ct">{esc(a["section"])} · {ar_date(a["published"])}</span></li>'
                        for a in rows)
        groups += f'<div class="cbox"><h3>{esc(name)}</h3><ul>{items}</ul></div>'
    feed = "".join(card(a) for a in recent[:9]) or "".join(card(a) for a in articles[:6])
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>ماذا يحدث الآن</span></p>
<h1 class="astro-h1">ماذا يحدث الآن في الخليج؟</h1>
<p class="astro-lead">آخر ما نُشر على الموقع في الساعات الماضية، وأهم ما يجري في كل دولة من الدول الأربع. الصفحة تتحدث مع كل بناء للموقع، وكل خبر هنا منشور بمصادره.</p>
<div class="hz"><div class="hz-head"><h2>أحدث خبر</h2><span class="hz-energy">آخر تحديث: {ar_date(latest["published"])}</span></div>
<p class="hz-main"><a href="article-{latest["slug"]}.html">{esc(latest["title"])}</a></p>
<p class="astro-line">{esc(latest["dek"])}</p></div>
<div class="sec-title"><h2>آخر {len(recent[:9]) if recent else 6} خبرًا</h2><span class="count">{len(articles)} خبرًا في الموقع</span></div>
<div class="newsgrid">{feed}</div>
<div class="sec-title"><h2>حسب الدولة</h2></div>
<div class="cgrid">{groups}</div>
<p class="more-links"><a href="archive.html">أرشيف كل الأخبار والبحث فيها</a> · <a href="index.html">الصفحة الرئيسية</a></p>'''


def archive_body(articles, page_no=1, per_page=24):
    cs = "".join(f'<option value="{k}">{esc(n)}</option>' for k, n in COUNTRIES)
    secs = sorted({(a["section_key"], a["section"]) for a in articles})
    ss = "".join(f'<option value="{k}">{esc(n)}</option>' for k, n in secs)
    total = len(articles)
    pages_total = max(1, (total + per_page - 1) // per_page)
    page_no = max(1, min(page_no, pages_total))
    start = (page_no - 1) * per_page
    chunk = articles[start:start + per_page]
    cards = "".join(card(a) for a in chunk)
    pager = []
    if pages_total > 1:
        prev_u = "archive.html" if page_no == 2 else f"archive-{page_no - 1}.html"
        next_u = f"archive-{page_no + 1}.html"
        if page_no > 1:
            pager.append(f'<a class="sw" href="{prev_u}">الأحدث</a>')
        pager.append(f'<span class="sw on">صفحة {page_no} من {pages_total}</span>')
        if page_no < pages_total:
            pager.append(f'<a class="sw" href="{next_u}">الأقدم</a>')
    pager_html = f'<div class="switchbar">{"".join(pager)}</div>' if pager else ""
    head_no = "" if page_no == 1 else f" — صفحة {page_no}"
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>الأرشيف</span></p>
<h1 class="astro-h1">أرشيف الأخبار{head_no}</h1>
<p class="astro-lead">كل ما نُشر على الموقع، مع البحث بالكلمة وتصفية النتائج حسب الدولة أو القسم. الأرشيف كامل ومفتوح، ولا يُحذف منه خبر منشور. إجمالي المنشور: {total} خبرًا في {pages_total} صفحة.</p>
{pager_html}
<div class="filters">
<input id="q" type="search" placeholder="ابحث بكلمة…" inputmode="search">
<select id="fc"><option value="">كل الدول</option>{cs}</select>
<select id="fs"><option value="">كل الأقسام</option>{ss}</select>
<select id="fd"><option value="">كل التواريخ</option></select>
<span id="cnt" class="fcount"></span>
</div>
<div class="newsgrid" id="grid">{cards}</div>
<p class="astro-line" id="empty" style="display:none">لا نتائج مطابقة. جرّب كلمة أخرى أو أزل التصفية.</p>
{pager_html}
<script>(function(){{
var grid=document.getElementById('grid'),q=document.getElementById('q'),fc=document.getElementById('fc'),
fs=document.getElementById('fs'),fd=document.getElementById('fd'),cnt=document.getElementById('cnt'),
empty=document.getElementById('empty'),cards=[].slice.call(grid.children);
var months=['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];
var seen={{}};cards.forEach(function(c){{var d=c.getAttribute('data-d');if(!seen[d]){{seen[d]=1;
var o=document.createElement('option');o.value=d;var p=d.split('-');o.textContent=parseInt(p[2])+' '+months[parseInt(p[1])-1]+' '+p[0];fd.appendChild(o);}}}});
function run(){{var t=(q.value||'').trim(),c=fc.value,s=fs.value,d=fd.value,n=0;
cards.forEach(function(el){{var ok=(!c||el.getAttribute('data-c')===c)&&(!s||el.getAttribute('data-s')===s)
&&(!d||el.getAttribute('data-d')===d)&&(!t||el.getAttribute('data-t').indexOf(t)>-1);
el.style.display=ok?'':'none';if(ok)n++;}});
cnt.textContent=n+' خبرًا';empty.style.display=n?'none':'block';}}
[q,fc,fs,fd].forEach(function(e){{e.addEventListener('input',run);e.addEventListener('change',run);}});run();}})();</script>'''


def build(articles, breaking=""):
    pages = []
    with open(os.path.join(HERE, "now.html"), "w", encoding="utf-8") as f:
        f.write(shell("ماذا يحدث الآن في الخليج — آخر الأخبار | هلا بالخليج",
                      "آخر ما نُشر عن السعودية والإمارات وقطر وعُمان في الساعات الماضية، وأهم ما يجري في كل دولة.",
                      "now.html", now_body(articles), breaking))
    pages.append("now.html")
    per_page = 24
    total_pages = max(1, (len(articles) + per_page - 1) // per_page)
    for pno in range(1, total_pages + 1):
        name = "archive.html" if pno == 1 else f"archive-{pno}.html"
        label = "أرشيف أخبار هلا بالخليج — بحث وتصفية" if pno == 1 else f"أرشيف أخبار هلا بالخليج — صفحة {pno}"
        if pno == 1:
            adesc = ("أرشيف هلا بالخليج: ابحث في كل خبر منشور بالكلمة أو الدولة أو القسم أو التاريخ، "
                     "مع تصفية فورية في الصفحة نفسها.")
        else:
            chunk = articles[(pno - 1) * per_page:pno * per_page]
            adesc = (f"صفحة {pno} من أرشيف هلا بالخليج: أخبار من {ar_date(chunk[-1]['published'])} "
                     f"إلى {ar_date(chunk[0]['published'])}، مع البحث والتصفية حسب الدولة والقسم والتاريخ.")
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(shell(label, adesc, name, archive_body(articles, pno, per_page), breaking))
        pages.append(name)
    return pages
