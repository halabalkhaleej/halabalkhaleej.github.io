# -*- coding: utf-8 -*-
"""صفحات الأقسام: الاقتصاد والأعمال، المواصلات والطرق، الصحة والحياة اليومية، المجتمع والتراث."""
import json, os

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL

SECTIONS = [
    {
        "key": "economy", "name": "الاقتصاد والأعمال", "file": "section-economy.html",
        "members": ["economy", "markets", "industry", "energy"],
        "lead": "الاقتصاد والأعمال في السعودية والإمارات وقطر وعُمان: الاستثمار، الموازنات، الأسواق، الصناعة والطاقة، بأرقام منشورة ومصادر مذكورة في كل خبر.",
        "official": [
            ("وزارة المالية — السعودية", "https://www.mof.gov.sa/"),
            ("الهيئة العامة للإحصاء — السعودية", "https://www.stats.gov.sa/"),
        ],
    },
    {
        "key": "services", "name": "البنية والخدمات", "file": "section-services.html",
        "members": ["transport", "infra", "environment", "health", "consumer"],
        "lead": "المواصلات والطرق، والبنية التحتية، والبيئة، والصحة، وحماية المستهلك في دول الخليج: ما تعلنه الجهات الرسمية عن المشروعات والمراحل والتنبيهات، في صفحة واحدة بدل أقسام مفرّقة.",
        "official": [
            ("وزارة النقل والخدمات اللوجستية — السعودية", "https://www.mot.gov.sa/"),
            ("وزارة الطاقة والبنية التحتية — الإمارات", "https://www.moei.gov.ae/"),
            ("هيئة الطرق والمواصلات — دبي", "https://www.rta.ae/"),
            ("وزارة البيئة والمياه والزراعة — السعودية", "https://www.mewa.gov.sa/"),
            ("وزارة الصحة — السعودية", "https://www.moh.gov.sa/"),
            ("الهيئة العامة للغذاء والدواء — السعودية", "https://www.sfda.gov.sa/"),
        ],
    },
    {
        "key": "transport", "retired": True, "name": "المواصلات والطرق", "file": "section-transport.html",
        "members": ["transport", "infra"],
        "lead": "مشاريع النقل والطرق والسكك الحديدية والموانئ في دول الخليج، مع ما تعلنه الجهات الرسمية عن المواعيد والمراحل.",
        "official": [
            ("وزارة النقل والخدمات اللوجستية — السعودية", "https://www.mot.gov.sa/"),
            ("وزارة الطاقة والبنية التحتية — الإمارات", "https://www.moei.gov.ae/"),
            ("هيئة الطرق والمواصلات — دبي", "https://www.rta.ae/"),
            ("هيئة الأشغال العامة «أشغال» — قطر", "https://www.ashghal.gov.qa/"),
            ("الهيئة الخليجية للسكك الحديدية", "https://www.gcc-ra.org/"),
        ],
    },
    {
        "key": "health", "retired": True, "name": "الصحة والحياة اليومية", "file": "section-health.html",
        "members": ["health"],
        "lead": "إرشادات وتنبيهات صحية رسمية تخص المقيمين في دول الخليج، منشورة كما وردت عن الجهة التي أصدرتها.",
        "official": [
            ("وزارة الصحة — السعودية", "https://www.moh.gov.sa/"),
            ("وزارة الصحة ووقاية المجتمع — الإمارات", "https://www.mohap.gov.ae/"),
            ("هيئة الصحة بدبي", "https://www.dha.gov.ae/"),
            ("وزارة الصحة العامة — قطر", "https://www.moph.gov.qa/"),
            ("وزارة الصحة — عُمان", "https://www.moh.gov.om/"),
        ],
    },
    {
        "key": "heritage", "name": "المجتمع والتراث", "file": "section-heritage.html",
        "members": ["heritage", "society", "tourism"],
        "lead": "التراث والآثار والمجتمع في دول الخليج: اكتشافات أثرية، مواقع تاريخية، وقضايا مجتمعية موثقة بمصادر رسمية ودراسات منشورة.",
        "official": [
            ("وكالة الأنباء السعودية (واس)", "https://www.spa.gov.sa/"),
        ],
    },
    {
        "key": "consumer", "retired": True, "name": "دليل المستهلك والأسعار", "file": "section-consumer.html",
        "members": ["consumer"],
        "lead": "ما يحتاجه المشتري في السعودية والإمارات وقطر وعُمان: قرارات حماية المستهلك، الضمان، الشروط المجحفة، وتحذيرات المنتجات. أسعار الذهب والعملات لها صفحاتها المستقلة ونربطها من هنا.",
        "official": [
            ("الهيئة العامة للغذاء والدواء — السعودية", "https://www.sfda.gov.sa/"),
            ("وزارة التجارة والصناعة — قطر", "https://www.moci.gov.qa/"),
        ],
    },
    {
        "key": "education", "retired": True, "name": "المنح والدراسة", "file": "section-education.html",
        "members": ["education"],
        "lead": "المنح والدراسة في الخليج: بوابات التقديم الرسمية للجامعات، وكل ما ننشره عن مواعيد التقديم لا يُكتب إلا بعد تأكيده من الجهة نفسها.",
        "official": [
            ("جامعة الملك فهد للبترول والمعادن — السعودية", "https://www.kfupm.edu.sa/"),
            ("جامعة الملك عبدالله للعلوم والتقنية (كاوست)", "https://www.kaust.edu.sa/"),
            ("جامعة حمد بن خليفة — قطر", "https://www.hbku.edu.qa/"),
        ],
        "guide": "<b>لا ننشر موعد تقديم قبل أن تعلنه الجهة نفسها.</b> الصفحة دي بتجمع بوابات التقديم الرسمية للجامعات في الخليج، وكل منحة أو موعد نتحقق منه بمصدر رسمي ينزل كخبر مستقل في القسم. المواعيد المتداولة على مواقع غير رسمية مش بنعيد نشرها.",
    },
    {
        "key": "environment", "retired": True, "name": "البيئة والاستدامة", "file": "section-environment.html",
        "members": ["environment"],
        "lead": "البيئة والاستدامة في الخليج: المحميات والحياة البرية، الطاقة المتجددة، وجودة الهواء، وما تعلنه الجهات الرسمية عن مشاريعها البيئية.",
        "official": [
            ("وزارة البيئة والمياه والزراعة — السعودية", "https://www.mewa.gov.sa/"),
            ("وزارة التغير المناخي والبيئة — الإمارات", "https://www.moccae.gov.ae/"),
        ],
    },
    {
        "key": "history", "retired": True, "name": "تاريخ وحضارة الخليج", "file": "section-history.html",
        "members": ["heritage", "tourism"],
        "lead": "تاريخ وحضارة دول الخليج: اكتشافات أثرية، مواقع تاريخية، ومدن لها صفحاتها المستقلة على الموقع.",
        "official": [
            ("وكالة الأنباء السعودية (واس)", "https://www.spa.gov.sa/"),
        ],
    },
    {
        "key": "daily", "retired": True, "name": "الحياة اليومية والمطبخ الخليجي", "file": "section-daily.html",
        "members": ["daily"],
        "lead": "الحياة اليومية في الخليج: العادات والمناسبات والمطبخ الشعبي. القسم بيتبني من مصادر موثقة، وكل ما ينشر فيه لازم يكون له مصدر منشور.",
        "official": [
            ("مؤسسة كتارا للثقافة والفنون — قطر", "https://www.katara.net/"),
        ],
        "guide": "<b>القسم ده بيبدأ بمصادر رسمية.</b> المطبخ والعادات بتتنشر لما يكون فيه مصدر منشور يوثقها، مش من الذاكرة. لحد ما تتجمع مادة موثقة، الصفحة بتوصلك بالمصادر الثقافية الرسمية وصفحات المدن والتراث على الموقع.",
    },
]

COUNTRIES = [("sa", "السعودية"), ("ae", "الإمارات"), ("qa", "قطر"), ("om", "عُمان"), ("gcc", "الخليج")]


def card(a):
    return (f'<a class="ncard" data-country="{a["country_key"]}" href="article-{a["slug"]}.html">'
            f'<img src="img/t/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="600" height="338">'
            f'<div class="nbody"><div class="chips small"><span class="chip country">{esc(a["country"])}</span>'
            f'<span class="chip">{esc(a["section"])}</span></div>'
            f'<h3>{esc(a["title"])}</h3><p>{esc(a["dek"])}</p>'
            f'<span class="ntime">{B.ar_date(a["published"])} — {B.ar_time(a["published"])}</span></div></a>')


def rows_for(sec, articles):
    return [a for a in articles if a.get("section_key") in sec["members"]]


def filter_bar(rows):
    keys = []
    for k, n in COUNTRIES:
        if any(a["country_key"] == k for a in rows):
            keys.append((k, n))
    out = ['<div class="switchbar" id="secfilter">',
           f'<a class="sw on" href="#" data-f="all">الكل ({len(rows)})</a>']
    for k, n in keys:
        c = sum(1 for a in rows if a["country_key"] == k)
        out.append(f'<a class="sw" href="#" data-f="{k}">{esc(n)} ({c})</a>')
    out.append("</div>")
    return "".join(out)


FILTER_JS = """<script>
(function(){
  var bar=document.getElementById('secfilter'); if(!bar) return;
  var cards=document.querySelectorAll('#secgrid .ncard');
  bar.addEventListener('click',function(e){
    var t=e.target.closest('.sw'); if(!t) return; e.preventDefault();
    bar.querySelectorAll('.sw').forEach(function(b){b.classList.remove('on');});
    t.classList.add('on');
    var f=t.getAttribute('data-f'), n=0;
    cards.forEach(function(c){
      var show=(f==='all'||c.getAttribute('data-country')===f);
      c.style.display=show?'':'none'; if(show) n++;
    });
    var cnt=document.getElementById('seccount'); if(cnt) cnt.textContent=n;
  });
})();
</script>"""


def stub_body(sec, articles):
    """صفحة قسم مسحوب من الفهرس: تبقى حية بلا 404، وتوجّه القارئ إلى الصفحة الجامعة."""
    tgt = next((x for x in SECTIONS if not x.get("retired") and sec["key"] in x.get("members", [])), None)
    if tgt:
        line = (f'هذا القسم أُدمج في <a href="{tgt["file"]}">{esc(tgt["name"])}</a> '
                f'حتى لا يبقى قسم بصفحة واحدة. الأخبار المنشورة فيه معروضة هناك كاملة.')
    else:
        line = 'لم يُنشر في هذا القسم أي خبر حتى الآن، ولن تُنشر فيه أخبار من أجل ملء الصفحة.'
    return (f'<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <a href="sections.html">الأقسام</a> ‹ '
            f'<span>{esc(sec["name"])}</span></p>'
            f'<h1 class="astro-h1">{esc(sec["name"])}</h1>'
            f'<div class="astro-note">{line}</div>'
            f'<p class="astro-line"><a href="sections.html">كل أقسام الموقع</a></p>')



SEC_REF_AREA = {"economy": "jobs", "services": "gov", "calc": "jobs"}


def refs_block(sec, refs, n=6):
    """أهم الصفحات المرجعية في القسم: تُختار من موضوع القسم، والمقارنات الخليجية أولًا."""
    area = SEC_REF_AREA.get(sec.get("key"))
    if not area or not refs:
        return ""
    pool = [p for p in refs if p.get("area_key") == area]
    if not pool:
        return ""
    pool.sort(key=lambda p: (0 if p.get("country_key") == "gcc" else 1,
                             (p.get("last_checked") or ""), p.get("slug")))
    picked = pool[:n]
    items = "".join(
        f'<li><a href="ref-{esc(p["slug"])}.html">{esc(p.get("question") or p.get("title", ""))}</a></li>'
        for p in picked)
    return ('<div class="sec-title"><h2>صفحات مرجعية في هذا القسم</h2></div>'
            '<div class="cgrid"><div class="cbox"><h3>الدليل المرجعي</h3><ul>' + items +
            '</ul></div><div class="cbox"><h3>الدليل كاملًا</h3><ul><li><a href="services.html">'
            'كل صفحات دليل الخدمات</a></li></ul></div></div>')

def section_body(sec, articles, refs=None):
    rows = rows_for(sec, articles)
    if rows:
        cards = "".join(card(a) for a in rows)
    elif sec.get("guide"):
        cards = f'<div class="astro-note">{sec["guide"]}</div>'
    else:
        cards = '<p class="astro-line">لا توجد أخبار منشورة في هذا القسم بعد.</p>'
    offs = "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener nofollow">{esc(n)}</a></li>'
                   for n, u in sec["official"])
    others = "".join(f'<li><a href="{s["file"]}">{esc(s["name"])}</a></li>'
                     for s in SECTIONS if s["key"] != sec["key"] and not s.get("retired"))
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <a href="sections.html">الأقسام</a> ‹ <span>{esc(sec["name"])}</span></p>
<h1 class="astro-h1">{esc(sec["name"])}</h1>
<p class="astro-lead">{esc(sec["lead"])}</p>
<div class="astro-note"><b>عن القسم:</b> {esc(sec.get("about") or sec["lead"])} الصفحة تعرض ما نُشر في هذا القسم فعلًا، مرتبًا من الأحدث، ويمكن تصفيته حسب الدولة. ولو لم يكن في القسم أخبار كافية بعد، نعرض الجهات الرسمية التي نتابعها فيه بدلًا من صفحات فارغة.</div>
{filter_bar(rows) if rows else ""}
{('<div class="sec-title"><h2>آخر ما نُشر</h2><span class="count" id="seccount">' + str(len(rows)) + ' خبرًا</span></div>') if rows else '<div class="sec-title"><h2>عن هذا القسم</h2></div>'}
<div class="newsgrid" id="secgrid">{cards}</div>
<div class="sec-title"><h2>روابط رسمية</h2></div>
<div class="cgrid"><div class="cbox"><h3>الجهات الرسمية</h3><ul>{offs}</ul></div>
<div class="cbox"><h3>أقسام أخرى</h3><ul>{others}</ul></div>
<div class="cbox"><h3>من الموقع</h3><ul><li><a href="cities.html">مدن الخليج</a></li><li><a href="gold-sa.html">أسعار الذهب والعملات</a></li><li><a href="holidays-sa.html">المناسبات والعطلات</a></li><li><a href="archive.html">أرشيف الأخبار</a></li></ul></div></div>
{refs_block(sec, refs or [])}
{FILTER_JS}'''


def index_body(articles):
    blocks = []
    for s in SECTIONS:
        if s.get("retired"):
            continue
        n = len(rows_for(s, articles))
        blocks.append(f'<div class="cbox"><h3><a href="{s["file"]}">{esc(s["name"])}</a></h3>'
                      f'<p>{esc(s["lead"])}</p><p class="astro-line">{n} خبرًا منشورًا</p></div>')
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>الأقسام</span></p>
<h1 class="astro-h1">أقسام الموقع</h1>
<p class="astro-lead">أقسام تغطي ما يهم القارئ في السعودية والإمارات وقطر وعُمان والبحرين والكويت، وكل قسم يعرض ما نُشر فيه فعلًا، مع روابط الجهات الرسمية في كل ملف.</p>
<div class="cgrid">{''.join(blocks)}</div>
<div class="cgrid"><div class="cbox"><h3>الدول</h3><ul><li><a href="saudi.html">السعودية</a></li><li><a href="uae.html">الإمارات</a></li><li><a href="qatar.html">قطر</a></li><li><a href="oman.html">عُمان</a></li><li><a href="bahrain.html">البحرين</a></li><li><a href="kuwait.html">الكويت</a></li></ul></div></div>
<div class="cgrid"><div class="cbox"><h3>ملفات أخرى</h3><ul><li><a href="astro.html">الفلك والأبراج</a></li><li><a href="gold-sa.html">الذهب والعملات</a></li><li><a href="holidays-sa.html">المناسبات والعطلات</a></li><li><a href="cities.html">مدن الخليج</a></li><li><a href="now.html">ماذا يحدث الآن</a></li><li><a href="services.html">دليل الخدمات</a></li></ul></div></div>
<h2>أربع طرق للوصول إلى ما تريد</h2>
<ul class="ticks">
<li><strong>صفحة الدولة:</strong> إن كان اهتمامك بدولة واحدة، فصفحتها تجمع أخبارها كلها بغض النظر عن القسم.</li>
<li><strong>صفحة القسم:</strong> إن كان اهتمامك بموضوع واحد في الدول الست، كالاقتصاد أو البنية والخدمات.</li>
<li><strong>الأرشيف:</strong> للبحث بكلمة أو تصفية النتائج بالدولة والقسم والتاريخ في <a href="archive.html">أرشيف الأخبار</a>.</li>
<li><strong>دليل الخدمات:</strong> للأسئلة المرجعية عن الأنظمة والأجور والإجازات والرسوم في <a href="services.html">الصفحات المرجعية</a>.</li>
</ul>
<p class="astro-line">الأقسام هنا موضوعية لا جغرافية: الخبر الواحد يظهر في قسمه وفي صفحة دولته معًا، ولا يُنسخ نصه مرتين.</p>'''


def page(name, title, desc, body, breaking, noindex=False):
    url = f"{SITE}/{name}"
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "@id": url + "#page",
          "url": url, "name": title, "description": desc, "inLanguage": "ar",
          "isPartOf": {"@id": SITE + "/#website"},
          "publisher": {"@id": SITE + "/#organization"}}
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "الأقسام", "item": SITE + "/sections.html"},
        {"@type": "ListItem", "position": 3, "name": title.split("|")[0].strip(), "item": url}]}
    extra = (
        f'<link rel="canonical" href="{esc(url)}">'
        + ('<meta name="robots" content="noindex, follow">' if noindex else '')
        + f'<meta property="og:type" content="website">'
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
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking, extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
        f.write(top + '<div class="wrap">' + body + "</div>" + B.SHELL_FOOT)
    return name


def build(articles, breaking="", refs=None):
    pages = []
    for s in SECTIONS:
        n = len(rows_for(s, articles))
        if s.get("retired"):
            pages.append(page(s["file"], f"{s['name']} | هلا بالخليج", s["lead"],
                              stub_body(s, articles), breaking, noindex=True))
            continue
        # قسم بأقل من 5 أخبار: مقدمة تحريرية حقيقية + استبعاد مؤقت من الفهرس
        pages.append(page(s["file"], f"{s['name']} | هلا بالخليج", s["lead"],
                          section_body(s, articles, refs), breaking, noindex=(n < 5)))
    pages.append(page("sections.html", "أقسام موقع هلا بالخليج — الأخبار والخدمات", 
                      "أقسام موقع هلا بالخليج: الاقتصاد والأعمال، المواصلات والطرق، الصحة والحياة اليومية، المجتمع والتراث، البيئة، التعليم، المستهلك، والتاريخ.",
                      index_body(articles), breaking))
    return pages
