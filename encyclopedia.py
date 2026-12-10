# -*- coding: utf-8 -*-
"""موسوعة الخليج + خلاصة RSS."""
import json, os, html
from datetime import datetime
from zoneinfo import ZoneInfo

import build as B
import cities as C

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")

COUNTRIES = [
    {"key": "sa", "name": "السعودية", "official": "المملكة العربية السعودية",
     "capital": "الرياض", "currency": "الريال السعودي", "page": "saudi.html",
     "admin": "مناطق إدارية، ومقر الحكومة في الرياض",
     "links": [("وزارة المالية", "https://www.mof.gov.sa/"),
               ("الهيئة العامة للإحصاء", "https://www.stats.gov.sa/"),
               ("وكالة الأنباء السعودية", "https://www.spa.gov.sa/")]},
    {"key": "ae", "name": "الإمارات", "official": "دولة الإمارات العربية المتحدة",
     "capital": "أبوظبي", "currency": "الدرهم الإماراتي", "page": "uae.html",
     "admin": "اتحاد من سبع إمارات، لكل إمارة حكومتها المحلية",
     "links": [("وزارة الطاقة والبنية التحتية", "https://www.moei.gov.ae/"),
               ("وزارة التغير المناخي والبيئة", "https://www.moccae.gov.ae/"),
               ("وكالة أنباء الإمارات", "https://www.wam.ae/")]},
    {"key": "qa", "name": "قطر", "official": "دولة قطر",
     "capital": "الدوحة", "currency": "الريال القطري", "page": "qatar.html",
     "admin": "بلديات، ومقر الحكومة في الدوحة",
     "links": [("وزارة التجارة والصناعة", "https://www.moci.gov.qa/"),
               ("وزارة الصحة العامة", "https://www.moph.gov.qa/")]},
    {"key": "om", "name": "عُمان", "official": "سلطنة عُمان",
     "capital": "مسقط", "currency": "الريال العُماني", "page": "oman.html",
     "admin": "محافظات، ومقر الحكومة في مسقط",
     "links": [("وزارة الصحة", "https://www.moh.gov.om/")]},
]


def body(articles):
    by_key = {}
    for a in articles:
        by_key.setdefault(a["country_key"], []).append(a)
    cards = []
    for c in COUNTRIES:
        rows = by_key.get(c["key"], [])
        city_items = "".join(f'<li><a href="{C.city_url(s)}">{esc(n)}</a></li>'
                             for s, n, k, *_ in C.BY_COUNTRY[c["key"]])
        links = "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener nofollow">{esc(n)}</a></li>'
                        for n, u in c["links"])
        cards.append(f'''<div class="cbox enccard" id="{c["key"]}">
<h3>{esc(c["name"])}</h3>
<p><b>الاسم الرسمي:</b> {esc(c["official"])}</p>
<p><b>العاصمة:</b> {esc(c["capital"])} · <b>العملة:</b> {esc(c["currency"])}</p>
<p><b>التنظيم الإداري:</b> {esc(c["admin"])}</p>
<p>{len(rows)} خبرًا منشورًا · {len(C.BY_COUNTRY[c["key"]])} مدينة لها صفحة</p>
<ul>{city_items}</ul>
<p class="astro-line"><a href="{c["page"]}">أخبار {esc(c["name"])}</a> · <a href="gold-{c["key"]}.html">الذهب والعملات</a> · <a href="holidays-{c["key"]}.html">العطلات</a></p>
<h4>جهات رسمية</h4><ul>{links}</ul>
</div>''')
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>موسوعة الخليج</span></p>
<h1 class="astro-h1">موسوعة الخليج</h1>
<p class="astro-lead">مدخل لكل دولة من دول الخليج الأربع ولمدنها: الاسم الرسمي والعاصمة والعملة والتنظيم الإداري، وروابط الجهات الرسمية وصفحات المدن والأخبار. الموسوعة تتوسع مع كل ما يُنشر على الموقع.</p>
<div class="astro-note"><b>عن الأرقام:</b> لا نعرض عدد سكان ولا مساحة ولا إحصاءات في هذه الصفحة إلا عندما تكون منشورة من جهاز إحصاء رسمي في الدولة. ما لم يصلنا مصدر رسمي، نكتفي بالوصف الإداري والجغرافي بدل تقدير رقم.</div>
<div class="cgrid">{''.join(cards)}</div>
<div class="sec-title"><h2>كل المدن</h2></div>
<p><a href="cities.html">صفحة المدن</a> فيها 21 مدينة على الدول الأربع، ولكل مدينة صفحة مستقلة بأخبار دولتها وخدماتها. <a href="map.html">خريطة الخليج</a> تعرضها على الخريطة.</p>
<div class="sec-title"><h2>مواقع تاريخية وأثرية</h2></div>
<p>المواقع الأثرية والاكتشافات تُنشر في <a href="section-history.html">قسم تاريخ وحضارة الخليج</a> بمصادر رسمية ودراسات منشورة، ولا تُكتب من الذاكرة.</p>'''


def build(articles, breaking=""):
    url = f"{SITE}/encyclopedia.html"
    title = "موسوعة الخليج — الدول والمدن | هلا بالخليج"
    desc = "مدخل لكل دولة خليجية ومدنها: الاسم الرسمي والعاصمة والعملة والتنظيم الإداري وجهاتها الرسمية."
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "@id": url + "#page", "url": url,
          "name": title, "description": desc, "inLanguage": "ar",
          "isPartOf": {"@id": SITE + "/#website"}, "publisher": {"@id": SITE + "/#organization"}}
    extra = (f'<link rel="canonical" href="{esc(url)}">'
             f'<meta property="og:type" content="website"><meta property="og:site_name" content="هلا بالخليج">'
             f'<meta property="og:locale" content="ar_AR"><meta property="og:url" content="{esc(url)}">'
             f'<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">'
             f'<meta property="og:image" content="{SITE}/favicon.png">'
             f'<meta name="twitter:card" content="summary_large_image">'
             f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(",", ":"))}</script>')
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking, extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    with open(os.path.join(HERE, "encyclopedia.html"), "w", encoding="utf-8") as f:
        f.write(top + '<div class="wrap">' + body(articles) + "</div>" + B.SHELL_FOOT)
    return ["encyclopedia.html"]


def build_feed(articles, limit=30):
    """خلاصة RSS كاملة للموقع — الطريقة الوحيدة المجانية للتنبيه بالأخبار بدون خدمة مدفوعة."""
    items = []
    for a in articles[:limit]:
        dt = datetime.fromisoformat(a["published"])
        link = f"{SITE}/article-{a['slug']}.html"
        items.append(
            "<item>"
            f"<title>{html.escape(a['title'])}</title>"
            f"<link>{link}</link>"
            f"<guid isPermaLink=\"true\">{link}</guid>"
            f"<pubDate>{dt.strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate>"
            f"<category>{html.escape(a['country'])}</category>"
            f"<description>{html.escape(a['dek'])}</description>"
            "</item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<rss version="2.0"><channel>'
            "<title>هلا بالخليج</title>"
            f"<link>{SITE}/</link>"
            "<description>أخبار السعودية والإمارات وقطر وعُمان، كل خبر بمصدره وتاريخه.</description>"
            "<language>ar</language>"
            f"<lastBuildDate>{datetime.now(TZ).strftime('%a, %d %b %Y %H:%M:%S %z')}</lastBuildDate>"
            + "".join(items) + "</channel></rss>")
    with open(os.path.join(HERE, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(feed)
    return "feed.xml"
