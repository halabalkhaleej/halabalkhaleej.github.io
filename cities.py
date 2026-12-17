# -*- coding: utf-8 -*-
"""صفحات المدن الرئيسية في الدول الأربع + صفحة فهرس المدن."""
import json, os
from datetime import datetime
from zoneinfo import ZoneInfo

import build as B
import faq as _faq

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")

CC = {
    "sa": {"name": "السعودية", "page": "saudi.html", "cur": "الريال السعودي"},
    "ae": {"name": "الإمارات", "page": "uae.html", "cur": "الدرهم الإماراتي"},
    "qa": {"name": "قطر", "page": "qatar.html", "cur": "الريال القطري"},
    "om": {"name": "عُمان", "page": "oman.html", "cur": "الريال العُماني"},
}
ORDER = ["sa", "ae", "qa", "om"]

# (slug, name, country_key, descriptor, lat, lon)
CITIES = [
    ("riyadh", "الرياض", "sa", "عاصمة السعودية ومركز منطقة الرياض في وسط البلاد", 24.71, 46.68),
    ("jeddah", "جدة", "sa", "المدينة الساحلية على البحر الأحمر وبوابة مكة المكرمة", 21.49, 39.19),
    ("makkah", "مكة المكرمة", "sa", "المدينة المقدسة في منطقة مكة المكرمة غرب السعودية", 21.42, 39.83),
    ("madinah", "المدينة المنورة", "sa", "مدينة المسجد النبوي في منطقة المدينة المنورة", 24.47, 39.61),
    ("dammam", "الدمام", "sa", "مركز المنطقة الشرقية على ساحل الخليج العربي", 26.43, 50.10),
    ("abha", "أبها", "sa", "مركز منطقة عسير في جنوب غرب السعودية", 18.22, 42.51),
    ("dubai", "دبي", "ae", "أكبر مدن الإمارات وعاصمة إمارة دبي", 25.20, 55.27),
    ("abu-dhabi", "أبوظبي", "ae", "عاصمة الإمارات ومقر الحكومة الاتحادية", 24.45, 54.38),
    ("sharjah", "الشارقة", "ae", "عاصمة إمارة الشارقة على الخليج العربي", 25.35, 55.42),
    ("ajman", "عجمان", "ae", "أصغر الإمارات السبع مساحةً وعاصمة إمارة عجمان", 25.41, 55.44),
    ("ras-al-khaimah", "رأس الخيمة", "ae", "عاصمة إمارة رأس الخيمة في أقصى شمال الإمارات", 25.79, 55.94),
    ("fujairah", "الفجيرة", "ae", "عاصمة إمارة الفجيرة على خليج عُمان", 25.13, 56.33),
    ("umm-al-quwain", "أم القيوين", "ae", "عاصمة إمارة أم القيوين على الخليج العربي", 25.56, 55.55),
    ("doha", "الدوحة", "qa", "عاصمة قطر وأكبر مدنها على الخليج العربي", 25.29, 51.53),
    ("al-wakrah", "الوكرة", "qa", "مدينة ساحلية جنوب الدوحة في بلدية الوكرة", 25.17, 51.60),
    ("al-khor", "الخور", "qa", "مدينة ساحلية شمال قطر في بلدية الخور والذخيرة", 25.68, 51.50),
    ("al-rayyan", "الريان", "qa", "مدينة في بلدية الريان غرب الدوحة", 25.29, 51.42),
    ("muscat", "مسقط", "om", "عاصمة عُمان وأكبر مدنها على خليج عُمان", 23.59, 58.41),
    ("salalah", "صلالة", "om", "عاصمة محافظة ظفار في جنوب عُمان", 17.02, 54.09),
    ("sohar", "صحار", "om", "مدينة ساحلية في محافظة شمال الباطنة", 24.35, 56.71),
    ("nizwa", "نزوى", "om", "مدينة داخلية في محافظة الداخلية", 22.93, 57.53),
]

BY_COUNTRY = {k: [c for c in CITIES if c[2] == k] for k in ORDER}


def city_url(slug):
    return f"city-{slug}.html"


def ar_now():
    return datetime.now(TZ)


def card(a):
    return (f'<a class="ncard" href="article-{a["slug"]}.html">'
            f'<img src="img/t/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="600" height="338">'
            f'<div class="nbody"><div class="chips small"><span class="chip country">{esc(a["country"])}</span>'
            f'<span class="chip">{esc(a["section"])}</span></div>'
            f'<h3>{esc(a["title"])}</h3><p>{esc(a["dek"])}</p>'
            f'<span class="ntime">{B.ar_date(a["published"])} — {B.ar_time(a["published"])}</span></div></a>')


def city_switch(key, cur=None):
    out = []
    for s, n, k, _, _, _ in BY_COUNTRY[key]:
        cls = "sw on" if s == cur else "sw"
        out.append(f'<a class="{cls}" href="{city_url(s)}">{esc(n)}</a>')
    return '<div class="switchbar">' + "".join(out) + "</div>"


def country_switch(cur):
    out = []
    for k in ORDER:
        cls = "sw on" if k == cur else "sw"
        out.append(f'<a class="{cls}" href="#{k}">{esc(CC[k]["name"])}</a>')
    return '<div class="switchbar">' + "".join(out) + "</div>"



CLIMATE = {}
try:
    with open(os.path.join(HERE, "cities_climate.json"), encoding="utf-8") as _cf:
        CLIMATE = json.load(_cf)
except Exception:
    CLIMATE = {}

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
             "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def climate_block(slug, name):
    """مناخ المدينة: متوسط أعلى وأدنى حرارة لكل شهر من بيانات ERA5 عبر Open-Meteo."""
    d = CLIMATE.get(slug)
    if not d:
        return ""
    m = d["months"]
    cells = "".join(
        f'<tr><td>{AR_MONTHS[int(k) - 1]}</td><td>{m[k][0]:.0f}°</td><td>{m[k][1]:.0f}°</td></tr>'
        for k in sorted(m, key=int))
    highs = {k: m[k][0] for k in m}
    best = [AR_MONTHS[int(k) - 1] for k in sorted(highs, key=int) if highs[k] <= 33]
    best_txt = ("أشهر ألطف جوًا بحسب نفس البيانات: " + "، ".join(best)) if best else ""
    return f'''<div class="sec-title"><h2>مناخ {esc(name)} على مدار السنة</h2></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>الشهر</th><th>متوسط أعلى حرارة</th><th>متوسط أدنى حرارة</th></tr></thead><tbody>{cells}</tbody></table></div>
<p class="astro-line">المصدر: Open-Meteo (بيانات ERA5)، متوسط يومي لكل شهر خلال {d["period"]} عند إحداثيات {d["lat"]:.2f} شمالًا و{d["lon"]:.2f} شرقًا. الأرقام متوسطات مناخية وليست توقعات، وقد يختلف الطقس الفعلي في أي يوم. {esc(best_txt)}</p>'''



# ---------- محتوى تعميق صفحات المدن (cities_content.json) ----------
_CONTENT = {"data": None}


def _content_all():
    """يقرأ محتوى المدن مرة واحدة لكل بناء. لو الملف مش موجود، الصفحات تفضل زي ما هي."""
    if _CONTENT["data"] is None:
        try:
            with open(os.path.join(HERE, "cities_content.json"), encoding="utf-8") as f:
                raw = json.load(f)
            items = raw if isinstance(raw, list) else [raw]
            _CONTENT["data"] = {x.get("slug"): x for x in items if isinstance(x, dict) and x.get("slug")}
        except Exception:
            _CONTENT["data"] = {}
    return _CONTENT["data"]


def content_pairs(slug):
    """أزواج الأسئلة والأجوبة الجاهزة من الملف (تُدمج في FAQPage schema مع أسئلة الموقع)."""
    d = _content_all().get(slug) or {}
    return [(f.get("q", ""), f.get("a", "")) for f in (d.get("faq") or []) if f.get("q") and f.get("a")]


def content_block(slug):
    """intro + أقسام + جداول + أسئلة + مصادر داخل صفحة المدينة، بنفس ستايل الصفحة."""
    d = _content_all().get(slug)
    if not d:
        return ""
    out = []
    intro = (d.get("intro") or "").strip()
    if intro:
        out.append('<div class="sec-title"><h2>عن المدينة</h2></div>')
        out.append(f'<p class="astro-lead">{esc(intro)}</p>')
    for sec in (d.get("sections") or []):
        h2 = (sec.get("h2") or "").strip()
        if not h2:
            continue
        out.append(f'<div class="sec-title"><h2>{esc(h2)}</h2></div>')
        for p in (sec.get("paras") or []):
            out.append(f'<p>{esc(p)}</p>')
        t = sec.get("table")
        if t and t.get("rows"):
            head = "".join(f'<th>{esc(h)}</th>' for h in (t.get("headers") or []))
            body = "".join("<tr>" + "".join(f'<td>{esc(c)}</td>' for c in row) + "</tr>"
                           for row in t["rows"])
            cap = f'<caption>{esc(t.get("caption", ""))}</caption>' if t.get("caption") else ""
            out.append(f'<div class="tablewrap"><table class="atable">{cap}'
                       f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        links = sec.get("links") or []
        if links:
            items = "".join(f'<li><a href="{esc(l.get("url", "#"))}">{esc(l.get("text") or l.get("name") or l.get("url", ""))}</a></li>'
                            for l in links if l.get("url"))
            if items:
                out.append(f'<ul>{items}</ul>')
    pairs = content_pairs(slug)
    if pairs:
        out.append(_faq._pairs_to_html("أسئلة شائعة عن المدينة", pairs))
    src = d.get("sources") or []
    if src:
        items = "".join(
            f'<li><a href="{esc(s.get("url", ""))}" target="_blank" rel="noopener nofollow">{esc(s.get("name", ""))}</a></li>'
            for s in src if s.get("url"))
        out.append('<div class="sec-title"><h2>مصادر الصفحة</h2></div>'
                   f'<ul class="sources">{items}</ul>')
    return "".join(out)



BRAND_SUFFIX = " | هلا بالخليج"


def _fit_title(t, limit=65):
    """عنوان تحت حد العرض في البحث: يقصّ الذيل عند آخر مسافة ويحتفظ باسم الموقع."""
    if len(t) <= limit:
        return t
    core = t
    brand = ""
    if BRAND_SUFFIX in t:
        core, _, _ = t.rpartition(BRAND_SUFFIX)
        core = core.strip()
        brand = BRAND_SUFFIX
    room = limit - len(brand)
    if room < 20:
        return t[:limit].rstrip()
    cut = core[:room]
    if " " in cut:
        cut = cut[:cut.rfind(" ")]
    cut = cut.rstrip(" —-،")
    # لو القصّ ساب عبارة مقطوعة، ارجع لآخر فاصل طبيعي (فاصلة أو شرطة) بشرط يفضل معنى كامل
    if cut and len(cut) < len(core):
        for sep in (" — ", "، ", "،"):
            i = cut.rfind(sep)
            if i >= 25:
                cut = cut[:i].rstrip(" —-،")
                break
    return (cut + brand).strip()

def city_body(slug, articles, faq_html=""):
    c = next(x for x in CITIES if x[0] == slug)
    _, name, key, desc, lat, lon = c
    cc = CC[key]
    def _blob(a):
        parts = [a.get("title", ""), a.get("dek", "")]
        body = a.get("body")
        if isinstance(body, list):
            parts += [str(x) for x in body]
        elif body:
            parts.append(str(body))
        return " ".join(parts)

    local = [a for a in articles if a["country_key"] == key and name in _blob(a)][:3]
    if local:
        solo = " solo" if len(local) < 3 else ""
        city_news_block = ('<div class="sec-title"><h2>أخبار تخص ' + esc(name) + '</h2></div>'
                           '<div class="newsgrid' + solo + '">' + "".join(card(a) for a in local) + '</div>')
    else:
        city_news_block = ''
    rows = [a for a in articles if a["country_key"] == key][:4]
    news = "".join(card(a) for a in rows) or '<p class="astro-line">لا توجد أخبار منشورة عن هذه الدولة بعد.</p>'
    climate_html = climate_block(slug, name)
    import city_facts as _cf
    _fact = _cf.block(slug)
    others = "".join(f'<li><a href="{city_url(s)}">{esc(n)}</a></li>'
                     for s, n, k, *_ in BY_COUNTRY[key] if s != slug)
    otherc = "".join(f'<li><a href="{cc2["page"]}">أخبار {esc(cc2["name"])}</a></li>'
                     for k2, cc2 in CC.items() if k2 != key)
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <a href="{cc["page"]}">أخبار {esc(cc["name"])}</a> ‹ <a href="cities.html">المدن</a> ‹ <span>{esc(name)}</span></p>
<h1 class="astro-h1">أخبار {esc(name)} اليوم</h1>
{city_switch(key, slug)}
<p class="astro-lead">{esc(name)} — {esc(desc)}. هنا آخر أخبار {esc(cc["name"])} وخدمات المدينة من الموقع.</p>
{_fact}
{content_block(slug)}
<div class="sec-title"><h2>خدمات {esc(name)}</h2></div>
<div class="cgrid">
<div class="cbox"><h3>أسعار الذهب والعملات</h3><p>الأسعار في {esc(cc["name"])} بالعملة المحلية، مع سعر الأونصة العالمي وتاريخ آخر تحديث.</p><ul><li><a href="gold-{key}.html">أسعار الذهب والعملات في {esc(cc["name"])}</a></li></ul></div>
<div class="cbox"><h3>المناسبات والعطلات</h3><p>العطلات الرسمية والمناسبات القادمة في {esc(cc["name"])}، مؤكدة ومتوقعة.</p><ul><li><a href="holidays-{key}.html">المناسبات والعطلات في {esc(cc["name"])}</a></li></ul></div>
<div class="cbox"><h3>تغطية الدولة</h3><p>كل ما نُشر عن {esc(cc["name"])} في صفحة واحدة.</p><ul><li><a href="{cc["page"]}">أخبار {esc(cc["name"])}</a></li></ul></div>
</div>
{climate_html}
{city_news_block}
<div class="sec-title"><h2>آخر أخبار {esc(cc["name"])}</h2></div>
<div class="newsgrid">{news}</div>
<div class="sec-title"><h2>روابط</h2></div>
<div class="cgrid">
<div class="cbox"><h3>مدن {esc(cc["name"])}</h3><ul>{others}</ul></div>
<div class="cbox"><h3>دول أخرى</h3><ul>{otherc}</ul></div>
<div class="cbox"><h3>من الموقع</h3><ul><li><a href="cities.html">كل المدن</a></li><li><a href="index.html">الصفحة الرئيسية</a></li><li><a href="now.html">ماذا يحدث الآن</a></li></ul></div>
</div>
{faq_html}
<p class="astro-line">الموقع الجغرافي التقريبي لمركز المدينة: {lat:.2f} شمالًا، {lon:.2f} شرقًا. تُستخدم الإحداثيات لوسم المدينة على خريطة الخليج.</p>'''


def index_body():
    blocks = []
    for k in ORDER:
        cc = CC[k]
        items = "".join(f'<li><a href="{city_url(s)}">{esc(n)}</a> — <span>{esc(d)}</span></li>'
                        for s, n, _, d, _, _ in BY_COUNTRY[k])
        blocks.append(f'<div class="cbox" id="{k}"><h3>مدن {esc(cc["name"])}</h3><ul>{items}</ul>'
                      f'<p class="astro-line"><a href="{cc["page"]}">صفحة {esc(cc["name"])}</a> · '
                      f'<a href="gold-{k}.html">الذهب والعملات</a> · '
                      f'<a href="holidays-{k}.html">العطلات والمناسبات</a></p></div>')
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>المدن</span></p>
<h1 class="astro-h1">مدن الخليج</h1>
{country_switch("sa")}
<p class="astro-lead">صفحة لكل مدينة رئيسية في السعودية والإمارات وقطر وعُمان: آخر أخبار الدولة، وأسعار الذهب والعملات، والمناسبات والعطلات، وروابط مدن الدولة نفسها.</p>
<div class="cgrid">{''.join(blocks)}</div>'''


def page(name, title, desc, body, breaking, ld_type="WebPage", extra_ld=None):
    url = f"{SITE}/{name}"
    ld = {"@context": "https://schema.org", "@type": ld_type, "@id": url + "#page",
          "url": url, "name": title, "description": desc, "inLanguage": "ar",
          "isPartOf": {"@id": SITE + "/#website"},
          "publisher": {"@id": SITE + "/#organization"}}
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList",
             "itemListElement": [
                 {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
                 {"@type": "ListItem", "position": 2, "name": "المدن", "item": SITE + "/cities.html"},
                 {"@type": "ListItem", "position": 3, "name": title.split("|")[0].strip(), "item": url}]}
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
        f'<script type="application/ld+json">{json.dumps(crumb, ensure_ascii=False, separators=(",", ":"))}</script>'
    )
    for node in (extra_ld or []):
        extra += ('<script type="application/ld+json">'
                  + json.dumps({"@context": "https://schema.org", **node},
                               ensure_ascii=False, separators=(",", ":"))
                  + "</script>")
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
        f.write(top + '<div class="wrap">' + body + "</div>" + B.SHELL_FOOT)
    return name


def build(articles, breaking=""):
    pages = []
    for s, n, k, d_, _, _ in CITIES:
        cc = CC[k]
        import seo_overrides as _seo
        _key = f"city-{s}"
        _cd = _content_all().get(s) or {}
        if _cd.get("meta_title") and _cd.get("meta_desc"):
            city_title = _fit_title(_cd["meta_title"].strip())
            city_desc = _cd["meta_desc"].strip()
        elif _seo.has(_key):
            city_title = _seo.title(_key)
            city_desc = _seo.desc(_key)
        else:
            city_title = f"أخبار {n} اليوم — الذهب والمناسبات | هلا بالخليج"
            city_desc = (f"آخر أخبار {cc['name']} وخدمات مدينة {n}: {d_}، "
                         f"مع أسعار الذهب بال{cc['cur']} والمناسبات والعطلات القادمة.")
        faq_html, faq_pairs = _faq.city(s, articles)
        _extra_pairs = content_pairs(s)
        if _extra_pairs:
            faq_pairs = list(faq_pairs) + _extra_pairs
        ld_nodes = [_faq.ld(f"{SITE}/{city_url(s)}", faq_pairs)] if faq_pairs else []
        pages.append(page(city_url(s), city_title,
                          city_desc, city_body(s, articles, faq_html), breaking,
                          extra_ld=ld_nodes))
    pages.append(page("cities.html", "مدن الخليج — السعودية والإمارات وقطر وعُمان | هلا بالخليج",
                      "صفحات المدن الرئيسية في السعودية والإمارات وقطر وعُمان مع أخبار كل دولة "
                      "وخدماتها من أسعار الذهب والعملات والعطلات.",
                      index_body(), breaking))
    # بيانات المدن للخريطة
    data = [{"slug": s, "name": n, "country": k, "country_name": CC[k]["name"],
             "desc": d_, "lat": lat, "lon": lon, "url": city_url(s)}
            for s, n, k, d_, lat, lon in CITIES]
    with open(os.path.join(HERE, "cities.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return pages
