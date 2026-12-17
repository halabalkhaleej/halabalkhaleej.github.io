# -*- coding: utf-8 -*-
"""خريطة الخليج التفاعلية: حدود الدول الأربع + مدنها، SVG مدمج بدون أي خدمة خارجية."""
import json, os

import build as B
import cities as C

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL

W, H = 760, 620
LON0, LON1 = 34.0, 60.5
LAT0, LAT1 = 15.0, 33.0
LAT_MID = (LAT0 + LAT1) / 2
import math
KX = math.cos(math.radians(LAT_MID))
SPAN_X = (LON1 - LON0) * KX
SPAN_Y = (LAT1 - LAT0)
SCALE = min(W / SPAN_X, H / SPAN_Y)
PAD_X = (W - SPAN_X * SCALE) / 2
PAD_Y = (H - SPAN_Y * SCALE) / 2


def xy(lon, lat):
    x = PAD_X + (lon - LON0) * KX * SCALE
    y = PAD_Y + (LAT1 - lat) * SCALE
    return x, y


def rings(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [poly[0] for poly in geom["coordinates"]]


def path_for(geom, prec=2):
    parts = []
    for ring in rings(geom):
        pts = []
        last = None
        for lon, lat in ring:
            p = (round(lon, prec), round(lat, prec))
            if p == last:
                continue
            last = p
            x, y = xy(lon, lat)
            pts.append(f"{x:.1f},{y:.1f}")
        if len(pts) < 3:
            continue
        parts.append("M" + "L".join(pts) + "Z")
    return "".join(parts)


CLABEL = {"SAU": (44.5, 23.5), "ARE": (54.6, 23.2), "QAT": (51.15, 25.1), "OMN": (56.2, 21.0)}
COUNTRY_LINK = {"SAU": ("saudi.html", "السعودية"), "ARE": ("uae.html", "الإمارات"),
                "QAT": ("qatar.html", "قطر"), "OMN": ("oman.html", "عُمان")}


def build_svg(articles):
    data = json.load(open(os.path.join(HERE, "data", "gulf.geojson"), encoding="utf-8"))
    svg = [f'<svg id="gulfmap" viewBox="0 0 {W} {H}" role="img" aria-label="خريطة الخليج: السعودية والإمارات وقطر وعُمان ومدنها" xmlns="http://www.w3.org/2000/svg">']
    svg.append('<rect width="100%" height="100%" fill="#0B0B0B"/>')
    # شبكة خفيفة
    for lon in range(36, 60, 4):
        x, _ = xy(lon, LAT0)
        svg.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{H}" stroke="#1b1b1b" stroke-width="1"/>')
    for lat in range(16, 33, 4):
        _, y = xy(LON0, lat)
        svg.append(f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y:.1f}" stroke="#1b1b1b" stroke-width="1"/>')
    for f in data:
        code = f["code"]
        href, name = COUNTRY_LINK.get(code, ("index.html", f["name"]))
        svg.append(f'<a href="{href}"><path class="ctry" data-name="{esc(name)}" d="{path_for(f["geom"])}" '
                   f'fill="#161616" stroke="#C9A227" stroke-width="1.2" fill-rule="evenodd"></path></a>')
        # اسم الدولة عند نقطة داخلية مختارة
        cx, cy = CLABEL.get(code, (45.0, 24.0))
        x, y = xy(cx, cy)
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="#6b6b6b" font-size="15" text-anchor="middle" '
                   f'pointer-events="none">{esc(name)}</text>')
    # المدن: تسميات مع تفادي التراكب
    placed = []
    FS = 10.5
    # مدن صغيرة قريبة جدًا من بعضها في الإمارات: النقطة موجودة والتسمية عند المرور بالماوس
    NO_LABEL = {"ajman", "umm-al-quwain", "fujairah", "ras-al-khaimah", "sharjah"}

    def fits(box):
        for b in placed:
            if not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]):
                return False
        return True

    for slug, cname, key, desc, lat, lon in C.CITIES:
        x, y = xy(lon, lat)
        w = len(cname) * FS * 0.62
        cands = []
        for d in (7, 13, 20, 28, 36, 44):
            cands += [(-d, 3.5, "end"), (d, 3.5, "start"), (-d, -8, "end"), (d, -8, "start"),
                      (-d, 12, "end"), (d, 12, "start"), (0, -d + 4, "middle"), (0, d + 4, "middle")]
        tx = ty = None
        anchor = "end"
        for dx, dy, an in cands:
            lx = x + dx
            if an == "end":
                box = (lx - w, y + dy - 9, lx, y + dy + 3)
            elif an == "start":
                box = (lx, y + dy - 9, lx + w, y + dy + 3)
            else:
                box = (lx - w / 2, y + dy - 9, lx + w / 2, y + dy + 3)
            if fits(box):
                tx, ty, anchor = lx, y + dy, an
                placed.append(box)
                break
        if slug in NO_LABEL:
            tx = ty = None
        if tx is None:
            tx = None
        label = (f'<text x="{tx:.1f}" y="{ty:.1f}" fill="#DADADA" font-size="{FS}" text-anchor="{anchor}" '
                 f'paint-order="stroke" stroke="#0B0B0B" stroke-width="2.4">{esc(cname)}</text>') if tx is not None else ""
        svg.append(f'<a href="{C.city_url(slug)}"><g class="citydot" data-name="{esc(cname)}" data-url="{C.city_url(slug)}">'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="transparent"></circle>'
                   f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="#C9A227" stroke="#0B0B0B" stroke-width="1.2"></circle>'
                   f'{label}</g></a>')
    svg.append("</svg>")
    return "".join(svg)


JS = """<script>
(function(){
  var map=document.getElementById('gulfmap'); if(!map) return;
  var tip=document.getElementById('maptip');
  function show(e,name){
    if(!tip||!name) return;
    tip.textContent=name; tip.style.opacity='1';
    var r=map.getBoundingClientRect();
    tip.style.left=(e.clientX-r.left+12)+'px';
    tip.style.top=(e.clientY-r.top+12)+'px';
  }
  map.addEventListener('mousemove',function(e){
    var t=e.target.closest('[data-name]');
    show(e, t?t.getAttribute('data-name'):'');
  });
  map.addEventListener('mouseleave',function(){ if(tip) tip.style.opacity='0'; });
  var list=document.querySelectorAll('#citylist a');
  list.forEach(function(a){
    a.addEventListener('mouseenter',function(){
      var g=map.querySelector('.citydot[data-url="'+a.getAttribute('href')+'"] circle.dot');
      if(g){ g.setAttribute('r','6'); }
    });
    a.addEventListener('mouseleave',function(){
      var g=map.querySelector('.citydot[data-url="'+a.getAttribute('href')+'"] circle.dot');
      if(g){ g.setAttribute('r','3.4'); }
    });
  });
})();
</script>"""


CAPITALS = [("sa", "الرياض", "saudi.html", "أخبار السعودية"), ("ae", "أبوظبي", "uae.html", "أخبار الإمارات"),
            ("qa", "الدوحة", "qatar.html", "أخبار قطر"), ("om", "مسقط", "oman.html", "أخبار عُمان")]


def body(articles):
    table_rows = "".join(
        f'<tr><td>{esc(nm)}</td><td>{esc(cap)}</td><td>{len(C.BY_COUNTRY[k])}</td>'
        f'<td><a href="{pg}">{esc(lbl)}</a></td></tr>' for k, cap, pg, lbl in CAPITALS
        for nm in [C.CC[k]["name"]])
    counts = {}
    for a in articles:
        counts[a["country_key"]] = counts.get(a["country_key"], 0) + 1
    lists = []
    for key, meta in C.CC.items():
        items = "".join(f'<li><a href="{C.city_url(s)}">{esc(n)}</a></li>' for s, n, k, *_ in C.BY_COUNTRY[key])
        lists.append(f'<div class="cbox"><h3><a href="{meta["page"]}">{esc(meta["name"])}</a></h3>'
                     f'<p class="astro-line">{counts.get(key, 0)} خبرًا منشورًا · '
                     f'<a href="gold-{key}.html">الذهب والعملات</a> · <a href="holidays-{key}.html">العطلات</a></p>'
                     f'<ul>{items}</ul></div>')
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>خريطة الخليج</span></p>
<h1 class="astro-h1">خريطة الخليج</h1>
<p class="astro-lead">خريطة السعودية والإمارات وقطر وعُمان مع مدنها الرئيسية. اضغط على أي مدينة للوصول إلى صفحتها، أو على اسم الدولة لصفحة أخبارها.</p>
<div class="mapwrap">{build_svg(articles)}<div id="maptip" class="maptip"></div></div>
<p class="astro-line">الحدود مرسومة من بيانات خرائط مفتوحة (Natural Earth)، والمدن معلّمة بإحداثيات مركز كل مدينة تقريبًا. الخريطة لا تعرض بيانات حية ولا تتصل بأي خدمة خارجية.</p>
<h2>ماذا تعرض الخريطة</h2>
<div class="tablewrap"><table class="atable"><thead><tr><th>الدولة</th><th>العاصمة</th><th>مدن على الخريطة</th><th>صفحة الأخبار</th></tr></thead><tbody>{table_rows}</tbody></table></div>
<p>مرّر المؤشر على أي نقطة ليظهر اسم المدينة، واضغط عليها لفتح صفحتها؛ وعلى الجوال اضغط النقطة مباشرة. هذه الخريطة ترسم السعودية والإمارات وقطر وعُمان، أما البحرين والكويت فلهما صفحتا أخبار مستقلتان: <a href="bahrain.html">البحرين</a> و<a href="kuwait.html">الكويت</a>.</p>
<div class="sec-title"><h2>مدن الخليج</h2></div>
<div class="cgrid" id="citylist">{''.join(lists)}</div>
{JS}'''


def build(articles, breaking=""):
    url = f"{SITE}/map.html"
    title = "خريطة الخليج التفاعلية — السعودية والإمارات وقطر وعُمان | هلا بالخليج"
    desc = "خريطة تفاعلية لدول الخليج الأربع مع مدنها الرئيسية، وروابط لصفحة كل مدينة وأخبار كل دولة."
    ld = {"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#page", "url": url,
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
    with open(os.path.join(HERE, "map.html"), "w", encoding="utf-8") as f:
        f.write(top + '<div class="wrap">' + body(articles) + "</div>" + B.SHELL_FOOT)
    return ["map.html"]
