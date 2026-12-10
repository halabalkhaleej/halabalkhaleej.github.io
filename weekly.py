# -*- coding: utf-8 -*-
"""ملخص أسبوع الخليج: تجميع حقيقي لكل ما نُشر خلال الأسبوع، محسوب من articles.json."""
import json, os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")
AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
        "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
CN = {"sa": "السعودية", "ae": "الإمارات", "qa": "قطر", "om": "عُمان", "gcc": "الخليج"}


def parse(p):
    return datetime.fromisoformat(p).astimezone(TZ)


def dstr(dt):
    return f"{dt.day} {AR_M[dt.month - 1]}"


def week_start(dt):
    # الأسبوع يبدأ السبت في الخليج
    off = (dt.weekday() + 2) % 7
    return (dt - timedelta(days=off)).replace(hour=0, minute=0, second=0, microsecond=0)


def group_weeks(articles):
    weeks = {}
    for a in articles:
        dt = parse(a["published"])
        ws = week_start(dt)
        weeks.setdefault(ws, []).append(a)
    for ws in weeks:
        weeks[ws].sort(key=lambda a: a["published"], reverse=True)
    return dict(sorted(weeks.items(), reverse=True))


def card(a):
    return (f'<a class="ncard" href="article-{a["slug"]}.html">'
            f'<img src="img/t/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="600" height="338">'
            f'<div class="nbody"><div class="chips small"><span class="chip country">{esc(a["country"])}</span>'
            f'<span class="chip">{esc(a["section"])}</span></div>'
            f'<h3>{esc(a["title"])}</h3><p>{esc(a["dek"])}</p>'
            f'<span class="ntime">{B.ar_date(a["published"])} — {B.ar_time(a["published"])}</span></div></a>')


def week_block(ws, rows, current=False):
    we = ws + timedelta(days=6)
    label = f"{dstr(ws)} – {dstr(we)} {we.year}"
    counts = {}
    for a in rows:
        counts[a["country_key"]] = counts.get(a["country_key"], 0) + 1
    chips = "".join(f'<span class="chip">{esc(CN.get(k, k))}: {v}</span>' for k, v in counts.items())
    lead = rows[0]
    rest = rows[1:7]
    return f'''<div class="sec-title" id="w{ws.strftime('%Y%m%d')}"><h2>{"هذا الأسبوع — " if current else ""}{esc(label)}</h2><span class="count">{len(rows)} خبرًا</span></div>
<div class="chips small">{chips}</div>
<p class="astro-lead">أبرز ما نُشر: {esc(lead["title"])}</p>
<div class="newsgrid">{card(lead)}{"".join(card(a) for a in rest)}</div>'''


def body(articles):
    weeks = group_weeks(articles)
    keys = list(weeks.keys())
    current = keys[0] if keys else None
    blocks = []
    for i, ws in enumerate(keys[:6]):
        blocks.append(week_block(ws, weeks[ws], current=(ws == current)))
    nav = "".join(f'<li><a href="#w{ws.strftime("%Y%m%d")}">{dstr(ws)} – {dstr(ws + timedelta(days=6))}</a></li>'
                  for ws in keys[:6])
    total = sum(len(v) for v in weeks.values())
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>ملخص أسبوع الخليج</span></p>
<h1 class="astro-h1">ملخص أسبوع الخليج</h1>
<p class="astro-lead">كل ما نُشر على الموقع مجمّعًا بالأسبوع، من الأحدث إلى الأقدم، مع عدد الأخبار لكل دولة. الأرقام محسوبة من المقالات المنشورة فعلًا، لا تقديرات.</p>
<div class="cgrid"><div class="cbox"><h3>الأرقام</h3><p>{total} خبرًا منشورًا على الموقع، منها {len(weeks.get(current, []))} خلال هذا الأسبوع.</p>
<p class="astro-line">يتجدد الملخص تلقائيًا مع كل بناء للموقع.</p></div>
<div class="cbox"><h3>الأسابيع</h3><ul>{nav}</ul></div></div>
{"".join(blocks)}'''


def build(articles, breaking=""):
    url = f"{SITE}/weekly.html"
    title = "ملخص أسبوع الخليج | هلا بالخليج"
    desc = "ملخص أسبوعي لكل ما نُشر عن السعودية والإمارات وقطر وعُمان، محسوب من الأخبار المنشورة فعلًا."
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
    with open(os.path.join(HERE, "weekly.html"), "w", encoding="utf-8") as f:
        f.write(top + '<div class="wrap">' + body(articles) + "</div>" + B.SHELL_FOOT)
    return ["weekly.html"]
