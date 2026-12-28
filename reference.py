# -*- coding: utf-8 -*-
"""الصفحات المرجعية الدائمة (دليل/جدول/حاسبة) في «هلا بالخليج».

صنف محتوى مستقل عن الأخبار: لا يخضع لقاعدة 72 ساعة ولا لمصدرين مستقلين،
بل لبوابة `gates.check_reference`. الصفحات تُبنى كـ`ref-<slug>.html`
وتدخل sitemap.xml العادي، ولا تدخل news-sitemap.xml أبدًا.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "reference_pages.json")
DEFAULT_RECHECK = {"gov": 90, "jobs": 120, "prices": 30}
COUNTRY_NAMES = {"gcc": "الخليج", "ae": "الإمارات", "sa": "السعودية", "qa": "قطر",
                 "kw": "الكويت", "bh": "البحرين", "om": "عُمان"}
COUNTRY_ORDER = ["ae", "sa", "qa", "kw", "bh", "om"]
# موضوعات الدليل بترتيب العرض: الموضوع أولاً ثم الدولة
HUB_TOPICS = [("gov", "الرسوم والإقامة"), ("jobs", "الرواتب والعمل")]
AREA_TOPIC = {"gov": "gov", "jobs": "jobs", "prices": "gov"}
# مفتاح الموضوع الفرعي داخل الدليل: يُستخدم في تجميع «صفحات ذات صلة» وفي عناوين البوابة.
# ترتيب القائمة هو ترتيب العرض في البوابة.
TOPIC_KEY_LABELS = [("gratuity", "مكافأة نهاية الخدمة"), ("salary-dates", "مواعيد الرواتب"),
                    ("leave", "الإجازات"), ("overtime", "العمل الإضافي"),
                    ("residency", "الإقامة"), ("fees", "الرسوم"),
                    ("notice", "مدة الإخطار"), ("probation", "فترة الاختبار"),
                    ("deductions", "الخصومات"), ("dismissal", "الفصل والتعويض")]
TOPIC_KEY_SET = dict(TOPIC_KEY_LABELS)


def derive_topic_key(slug):
    """مفتاح الموضوع من الـslug عندما لا يحمله الملف صراحةً (توافق رجعي)."""
    s = slug or ""
    if s.endswith("end-of-service-gratuity"):
        return "gratuity"
    if s.endswith("salary-dates"):
        return "salary-dates"
    if s.endswith("annual-leave") or s.endswith("sick-leave"):
        return "leave"
    if s.endswith("overtime"):
        return "overtime"
    if "-residency-" in s:
        return "residency"
    if s.endswith("-fees"):
        return "fees"
    if "-notice-" in s:
        return "notice"
    if "-probation-" in s:
        return "probation"
    if "-deduction" in s:
        return "deductions"
    if "dismissal" in s:
        return "dismissal"
    return ""


def page_topic_key(page):
    tk = page.get("topic_key") or derive_topic_key(page.get("slug"))
    return tk if tk in TOPIC_KEY_SET else ""
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def load_pages():
    if not os.path.exists(PAGES):
        return []
    try:
        data = json.load(open(PAGES, encoding="utf-8"))
    except Exception:
        return []
    return data if isinstance(data, list) else []


def ref_url(slug):
    return f"ref-{slug}.html"


def ar_date(iso):
    try:
        y, m, d = (int(x) for x in iso[:10].split("-"))
        return f"{d} {AR_MONTHS[m - 1]} {y}"
    except Exception:
        return iso or ""


def recheck_days(page):
    d = page.get("recheck_days")
    if isinstance(d, int) and d > 0:
        return d
    return DEFAULT_RECHECK.get(page.get("area_key"), 180)


def page_topic(page):
    """موضوع الدليل مشتق من area_key: gov للرسوم والإقامة، jobs للرواتب والعمل."""
    return AREA_TOPIC.get(page.get("area_key"), page.get("area_key") or "")


def related(page, pages, n=3):
    """صفحات ذات صلة: الروابط الصريحة (related_slugs) أولًا، ثم الموضوع الفرعي، ثم الموضوع، ثم البلد."""
    slug = page.get("slug")
    topic = page_topic(page)
    tk = page_topic_key(page)
    ck = page.get("country_key")
    others = [p for p in pages if p.get("slug") != slug]
    out = []
    explicit = page.get("related_slugs") or []
    if explicit:
        by_slug = {p.get("slug"): p for p in others}
        for s_ in explicit:
            if s_ in by_slug and by_slug[s_] not in out:
                out.append(by_slug[s_])
        n = max(n, len(out))
    def take(pred):
        for p in others:
            if p in out:
                continue
            if pred(p):
                out.append(p)
                if len(out) >= n:
                    return
    if tk:
        take(lambda p: p.get("country_key") == ck and page_topic_key(p) == tk)
        take(lambda p: page_topic_key(p) == tk)
    take(lambda p: p.get("country_key") == ck and page_topic(p) == topic)
    take(lambda p: page_topic(p) == topic)
    take(lambda p: p.get("country_key") == ck)
    take(lambda p: True)
    return out[:n]




def related_articles(page, articles, n=3):
    """أحدث المقالات المنشورة المرتبطة بالصفحة المرجعية: نفس البلد أولًا ثم أخبار الخليج."""
    if not articles:
        return []
    ck = page.get("country_key")
    same = [a for a in articles if a.get("country_key") == ck]
    gcc = [a for a in articles if a.get("country_key") == "gcc"]
    out = []
    for a in same + gcc + list(articles):
        if a in out:
            continue
        out.append(a)
        if len(out) >= n:
            break
    return out


LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
SAFE_HREF = re.compile(r"^(ref-[a-z0-9\-]+\.html|[a-z0-9\-]+\.html|https?://[^\s]+)$")


def _rich(text, esc):
    """نص فقرة مع روابط داخلية بصيغة [نص](رابط)؛ الروابط غير الآمنة تُترك نصًا."""
    parts = LINK_RE.split(str(text))
    out = []
    i = 0
    while i < len(parts):
        out.append(esc(parts[i]))
        if i + 2 < len(parts):
            label, href = parts[i + 1], parts[i + 2]
            if SAFE_HREF.match(href.strip()):
                out.append('<a href="%s">%s</a>' % (esc(href.strip()), esc(label)))
            else:
                out.append(esc("[" + label + "](" + href + ")"))
        i += 3
    return "".join(out)


def _table_html(t, esc, ref_url):
    def _cell(text, href=None):
        html = _rich(text, esc)
        if href:
            html = f'<a href="{esc(href)}">{html}</a>'
        return f"<td>{html}</td>"

    _links = t.get("row_links") or []
    rows = ""
    for _i, r in enumerate(t.get("rows") or []):
        _href = None
        if _i < len(_links) and _links[_i]:
            _href = ref_url(_links[_i])
        rows += "<tr>" + "".join(_cell(c, _href if _j == 0 else None) for _j, c in enumerate(r)) + "</tr>"
    head = "".join(f"<th>{esc(h)}</th>" for h in (t.get("headers") or []))
    cap = f'<caption>{esc(t.get("caption", ""))}</caption>' if t.get("caption") else ""
    return ('<div class="tablewrap"><table class="atable">' + cap +
            f'<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>')


def render(page, shell_top, shell_foot, esc, site_url, breaking="", articles=None):
    slug = page["slug"]
    url = f"{site_url}/{ref_url(slug)}"
    title = page["title"]
    desc = page.get("dek") or page.get("answer_short") or ""
    lc = (page.get("last_checked") or "")[:10]
    days = recheck_days(page)

    body = []
    body.append('<div class="wrap"><article class="art">')
    body.append('<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <a href="services.html">دليل الخدمات</a></p>')
    body.append(f'<h1>{esc(title)}</h1>')
    body.append(f'<p class="meta">صفحة مرجعية · آخر تحقق: {ar_date(lc)} · '
                f'تُراجع كل {days} يومًا · المصادر الرسمية أسفل الصفحة</p>')

    body.append('<div class="answerbox"><h2>إجابة قصيرة</h2>'
                f'<p>{esc(page.get("answer_short", ""))}</p></div>')

    tt = page.get("top_table")
    if tt:
        if tt.get("h2"):
            body.append(f'<h2>{esc(tt["h2"])}</h2>')
        if tt.get("intro"):
            body.append(f'<p>{_rich(tt["intro"], esc)}</p>')
        body.append(_table_html(tt, esc, ref_url))

    for sec in page.get("sections") or []:
        body.append(f'<h2>{esc(sec.get("h2", ""))}</h2>')
        for p in sec.get("paras") or []:
            body.append(f'<p>{_rich(p, esc)}</p>')
        t = sec.get("table")
        if t:
            body.append(_table_html(t, esc, ref_url))

    if page.get("competitor_gap"):
        body.append('<h2>ما تضيفه هذه الصفحة</h2>'
                    f'<p class="note">{esc(page["competitor_gap"])}</p>')

    items = []
    for s in page.get("sources") or []:
        badge = ' <b>· مصدر رسمي</b>' if s.get("official") else ""
        items.append(f'<li><a href="{esc(s.get("url", ""))}" rel="nofollow noopener" target="_blank">'
                     f'{esc(s.get("name", ""))}</a>{badge}<br>'
                     f'<span class="srcdate">{esc(s.get("date", ""))}</span>'
                     + (f'<br><span class="srcdate">{esc(s.get("verified", ""))}</span>'
                        if s.get("verified") else "")
                     + "</li>")
    body.append('<h2>المصادر الرسمية</h2><ul class="sources">' + "".join(items) + "</ul>")
    body.append('<p class="note">هذه صفحة مرجعية دائمة: كل رقم فيها مسنود إلى مصدر رسمي مذكور، '
                'وتاريخ آخر تحقق ظاهر أعلاه. راجع <a href="editorial.html">سياسة التحرير</a>.</p>')
    rel = page.get("_related") or []
    if rel:
        items = "".join(
            f'<li><a href="{esc(ref_url(r["slug"]))}">{esc(r.get("question") or r.get("title", ""))}</a>'
            f'<br><span class="srcdate">{esc(COUNTRY_NAMES.get(r.get("country_key"), ""))}'
            f' · آخر تحقق {esc(ar_date((r.get("last_checked") or "")[:10]))}</span></li>'
            for r in rel)
        body.append('<div class="relbox"><h2>صفحات ذات صلة</h2><ul>' + items + '</ul>'
                    '<p class="astro-line"><a href="services.html">كل صفحات دليل الخدمات</a></p></div>')
    _arts = related_articles(page, articles or [], 3)
    if _arts:
        _items = "".join(
            f'<li><a href="article-{esc(a["slug"])}.html">{esc(a["title"])}</a></li>' for a in _arts)
        body.append('<div class="relbox"><h2>أخبار مرتبطة</h2><ul>' + _items + '</ul></div>')
    body.append('<p class="backlink"><a href="index.html">← عودة إلى الرئيسية</a></p>')
    body.append("</article></div>")

    faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [{
            "@type": "Question",
            "name": page.get("question", title),
            "acceptedAnswer": {"@type": "Answer", "text": page.get("answer_short", "")},
        }],
    }
    graph = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": url + "#page",
        "url": url,
        "name": title,
        "description": desc,
        "inLanguage": "ar",
        "dateModified": lc,
        "isPartOf": {"@id": site_url + "/#website"},
        "publisher": {"@type": "Organization", "name": "هلا بالخليج", "url": site_url + "/"},
    }
    extra = ('<link rel="canonical" href="' + url + '">'
             '<meta property="og:type" content="article">'
             '<meta property="og:title" content="' + esc(title) + '">'
             '<meta property="og:description" content="' + esc(desc) + '">'
             '<meta property="og:url" content="' + url + '">'
             '<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False) + '</script>'
             '<script type="application/ld+json">' + json.dumps(faq, ensure_ascii=False) + '</script>')
    top = shell_top.format(title=esc(title), desc=esc(desc), ga_tag="", extra_head=extra,
                           breaking=breaking)
    return top + "".join(body) + shell_foot


def render_all(shell_top, shell_foot, esc, site_url, breaking="", articles=None):
    """يبني كل الصفحات المقبولة. يعيد قائمة الصفحات المبنية."""
    import gates
    pages = load_pages()
    if not pages:
        return []
    kept, blocked = gates.filter_reference_pages(pages)
    for p in kept:
        p["_related"] = related(p, kept)
    for p in kept:
        html = render(p, shell_top, shell_foot, esc, site_url, breaking, articles)
        with open(os.path.join(HERE, ref_url(p["slug"])), "w", encoding="utf-8") as f:
            f.write(html)
    if blocked:
        print("بوابة الصفحات المرجعية: رُفض %d صفحة" % len(blocked))
        for p, why in blocked:
            print("  - %s: %s" % (p.get("slug", "?"), why))
    render_hub(kept, shell_top, shell_foot, esc, site_url, breaking)
    print("صفحات مرجعية مبنية: %d" % len(kept))
    return kept


def render_hub(pages, shell_top, shell_foot, esc, site_url, breaking=""):
    """صفحة قسم «دليل الخدمات»: موضوع ثم دولة، بلا أقسام فارغة."""
    if not pages:
        return None
    url = site_url + "/services.html"
    newest = max((p.get("last_checked") or "")[:10] for p in pages)
    body = ['<div class="wrap"><article class="art">',
            '<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ دليل الخدمات</p>',
            '<h1>دليل الخدمات</h1>',
            '<p class="lead">صفحات مرجعية دائمة لخدمات ومواعيد تهمّ القارئ في الخليج: '
            'كل صفحة تجيب عن سؤال محدد برقم رسمي وتاريخ آخر تحقق، وتُراجع كل 90 يومًا.</p>',
            f'<p class="meta">صفحات مرجعية · {len(pages)} صفحة · آخر تحديث للمجموعة '
            f'{esc(ar_date(newest))}</p>']
    items = []
    for tkey, tlabel in HUB_TOPICS:
        tpages = [p for p in pages if page_topic(p) == tkey]
        if not tpages:
            continue
        body.append(f'<h2>{esc(tlabel)}</h2>')
        _groups = []
        if tkey == "jobs":
            for _tk, _tl in TOPIC_KEY_LABELS:
                _gp = [p for p in tpages if page_topic_key(p) == _tk]
                if _gp:
                    _groups.append((_tl, _gp))
            _rest = [p for p in tpages if not page_topic_key(p)]
            if _rest:
                _groups.append(("", _rest))
        else:
            _groups.append(("", tpages))
        _gcc = [p for p in tpages if p.get("country_key") == "gcc"]
        if _gcc:
            body.append(f'<h3 class="gccblock">{esc(COUNTRY_NAMES["gcc"])}</h3><ul class="dirlist">')
            for p in sorted(_gcc, key=lambda x: (x.get("last_checked") or ""), reverse=True):
                q = p.get("question") or p.get("title", "")
                line = (p.get("answer_short") or p.get("dek") or "").strip()
                if len(line) > 150:
                    line = line[:147].rstrip() + "…"
                body.append(
                    f'<li><a href="{esc(ref_url(p["slug"]))}">{esc(q)}</a>'
                    f'<br><span class="srcdate">{esc(line)}</span>'
                    f'<br><span class="srcdate">آخر تحقق {esc(ar_date((p.get("last_checked") or "")[:10]))}</span></li>')
                items.append({"@type": "ListItem", "position": len(items) + 1,
                              "url": f'{site_url}/{ref_url(p["slug"])}', "name": q})
            body.append('</ul>')
        for _glabel, _gpages in _groups:
            _gpages = [p for p in _gpages if p.get("country_key") != "gcc"]
            if not _gpages:
                continue
            if _glabel:
                body.append(f'<h3 class="subtopic">{esc(_glabel)}</h3>')
            for ck in COUNTRY_ORDER:
                cpages = [p for p in _gpages if p.get("country_key") == ck]
                if not cpages:
                    continue
                cpages.sort(key=lambda p: (p.get("last_checked") or ""), reverse=True)
                _aid = f'{(page_topic_key(_gpages[0]) or "all")}-{ck}' if _glabel else ck
                body.append(f'<h4 id="{_aid}">{esc(COUNTRY_NAMES.get(ck, ck))}</h4><ul class="dirlist">')
                for p in cpages:
                    q = p.get("question") or p.get("title", "")
                    line = (p.get("answer_short") or p.get("dek") or "").strip()
                    if len(line) > 150:
                        line = line[:147].rstrip() + "…"
                    body.append(
                        f'<li><a href="{esc(ref_url(p["slug"]))}">{esc(q)}</a>'
                        f'<br><span class="srcdate">{esc(line)}</span>'
                        f'<br><span class="srcdate">آخر تحقق {esc(ar_date((p.get("last_checked") or "")[:10]))}</span></li>')
                    items.append({"@type": "ListItem", "position": len(items) + 1,
                                  "url": f'{site_url}/{ref_url(p["slug"])}', "name": q})
                body.append('</ul>')
    body.append('<p class="note">لا نعرض هنا بلدًا أو موضوعًا بلا صفحات منشورة، ولا ننشئ صفحات «قريبًا». '
                'كل صفحة تحمل مصادرها الرسمية وتاريخ آخر تحقق ظاهرًا.</p>')
    body.append('</article></div>')
    graph = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": url + "#page",
        "url": url,
        "name": "دليل الخدمات — هلا بالخليج",
        "description": "صفحات مرجعية دائمة للخدمات والمواعيد في دول الخليج، كل صفحة بمصدر رسمي وتاريخ تحقق.",
        "inLanguage": "ar",
        "dateModified": newest,
        "isPartOf": {"@id": site_url + "/#website"},
        "publisher": {"@id": site_url + "/#organization"},
        "mainEntity": {"@type": "ItemList", "numberOfItems": len(items),
                       "itemListElement": items},
    }
    extra = ('<link rel="canonical" href="' + url + '">'
             '<meta property="og:type" content="website">'
             '<meta property="og:title" content="دليل الخدمات — هلا بالخليج">'
             '<meta property="og:description" content="صفحات مرجعية دائمة للخدمات والمواعيد في دول الخليج.">'
             '<meta property="og:url" content="' + url + '">'
             '<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False) + '</script>')
    top = shell_top.format(title="دليل الخدمات — هلا بالخليج",
                           desc="صفحات مرجعية دائمة للخدمات والمواعيد في دول الخليج، بمصادر رسمية وتاريخ تحقق.",
                           ga_tag="", extra_head=extra, breaking=breaking)
    with open(os.path.join(HERE, "services.html"), "w", encoding="utf-8") as f:
        f.write(top + "".join(body) + shell_foot)
    return {"url": url, "last_modified": newest}
