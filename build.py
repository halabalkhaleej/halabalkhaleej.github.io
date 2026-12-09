#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build هلا بالخليج static site: article pages, homepage, article images.

Reads articles.json (list of articles, newest first is not required; we sort),
writes article-<slug>.html, img/<slug>.jpg and index.html.
"""
import json, os, math, html
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(HERE, "img")
SITE_URL = "https://halabalkhaleej.github.io"

STATIC_PAGES = ["about.html", "contact.html", "editorial.html", "privacy.html",
                "terms.html", "corrections.html", "disclaimer.html"]

# Google Analytics 4 + Search Console verification, injected into every generated page.
GA_TAG = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-Y61G8ESKR6"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-Y61G8ESKR6');</script>
<meta name='google-site-verification' content='A2PQcYmTbsro0hBmKK4HEa07rz4zurg2R3YtWi9ZWsA' />
"""

GOLD = (201, 162, 39, 255)
GOLD2 = (226, 199, 126, 255)
WHITE = (242, 242, 242, 255)
GRAY = (156, 156, 156, 255)
FONT_BLACK = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Black.ttf"
FONT_REG = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Regular.ttf"
FONT_REG_ALT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def ar_date(iso):
    d = datetime.fromisoformat(iso)
    return f"{d.day} {AR_MONTHS[d.month - 1]} {d.year}"


def ar_time(iso):
    d = datetime.fromisoformat(iso)
    h = d.hour % 12 or 12
    ap = "ص" if d.hour < 12 else "م"
    return f"{h}:{d.minute:02d} {ap}"


def font(path, size):
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)


def draw_mark(d, cx, cy, s, color=GOLD, accent=GOLD2):
    sw = max(1, int(s * 0.09))
    w = s * 0.62
    h = s * 0.72
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - h / 2, cy + h / 2
    r = w / 2
    d.arc([x0, y0, x1, y0 + 2 * r], start=180, end=360, fill=color, width=sw)
    d.line([x0 + sw / 2, y0 + r, x0 + sw / 2, y1], fill=color, width=sw)
    d.line([x1 - sw / 2, y0 + r, x1 - sw / 2, y1], fill=color, width=sw)
    dr = max(1, s * 0.055)
    d.ellipse([cx - dr, y0 - dr * 3.2, cx + dr, y0 - dr * 1.2], fill=accent)
    pts = []
    ww = s * 0.95
    n = 40
    for i in range(n + 1):
        t = i / n
        pts.append((cx - ww / 2 + ww * t, y1 + s * 0.22 + math.sin(t * math.pi * 2) * s * 0.055))
    d.line(pts, fill=accent, width=sw, joint="curve")


def wrap_rtl(d, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=fnt, direction="rtl", language="ar") <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def build_image(article, out_path):
    W, H = 1200, 675
    im = Image.new("RGB", (W, H), (10, 10, 10))
    d = ImageDraw.Draw(im)
    # soft gold glow top-left + vignette
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(10 + 8 * (1 - t)), int(10 + 6 * (1 - t)), int(9 + 3 * (1 - t))))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-260, -380, 760, 340], fill=(201, 162, 39, 46))
    gd.ellipse([W - 520, H - 420, W + 240, H + 220], fill=(201, 162, 39, 26))
    im = Image.alpha_composite(im.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(im)

    # frame + gold rule
    d.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 255, 20), width=1)
    d.rectangle([0, 0, W, 7], fill=(201, 162, 39))

    # chips (top right, RTL)
    f_chip = font(FONT_BLACK, 26)
    chips = [article["country"], article["section"]]
    x = W - 60
    for c in chips:
        tw = d.textlength(c, font=f_chip, direction="rtl", language="ar")
        pad = 22
        d.rounded_rectangle([x - tw - pad * 2, 52, x, 52 + 52], radius=10,
                            fill=(20, 20, 20), outline=(201, 162, 39, 140), width=2)
        d.text((x - pad, 52 + 26), c, font=f_chip, fill=GOLD2, anchor="rm",
               direction="rtl", language="ar")
        x -= tw + pad * 2 + 14

    # headline
    f_title = font(FONT_BLACK, 52)
    img_title = article["title"].replace(".", "\u066b").replace("%", "\u066a")
    for _bad, _good in (("\u00ab", ""), ("\u00bb", ""), ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " "), (":", "\u060c")):
        img_title = img_title.replace(_bad, _good)
    lines = wrap_rtl(d, img_title, f_title, W - 120)[:4]
    y = 190
    for ln in lines:
        d.text((W - 60, y), ln, font=f_title, fill=WHITE, anchor="ra",
               direction="rtl", language="ar")
        y += 76

    # scrim + wordmark bottom
    scrim_h = int(H * 0.20)
    top = H - scrim_h
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for yy in range(top, H):
        a = int(235 * ((yy - top) / scrim_h) ** 1.4)
        od.line([(0, yy), (W, yy)], fill=(0, 0, 0, a))
    od.line([(0, top), (W, top)], fill=(201, 162, 39, 110), width=2)
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)

    my = H - 46
    f1 = font(FONT_BLACK, 34)
    f2 = font(FONT_REG_ALT, 19)
    ww = d.textlength("هلا بالخليج", font=f1, direction="rtl", language="ar")
    d.text((W - 40, my - 14), "هلا بالخليج", font=f1, fill=WHITE, anchor="rm",
           direction="rtl", language="ar")
    d.text((W - 40, my + 26), "halabalkhaleej.github.io", font=f2, fill=(200, 200, 200), anchor="rm")
    draw_mark(d, W - 40 - ww - 56, my - 20, 46)

    # date bottom-left
    f3 = font(FONT_REG, 22)
    d.text((44, my + 2), ar_date(article["published"]), font=f3, fill=(205, 205, 205), anchor="lm", direction="rtl", language="ar")

    im.save(out_path, quality=90, optimize=True)
    return out_path


SHELL_TOP = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="icon" href="favicon.png">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
{ga_tag}
{extra_head}
</head>
<body>
<div class="top"><div class="wrap"><span class="tag">نبض الخليج.. أخبارك أول بأول</span>
<span><a href="about.html">من نحن</a> · <a href="editorial.html">سياسة التحرير</a> · <a href="contact.html">اتصل بنا</a> · <a href="privacy.html">سياسة الخصوصية</a> · <a href="terms.html">شروط الاستخدام</a></span></div></div>
<header class="mast"><div class="wrap">
<div class="brand"><div class="mark"></div><div><h1><a href="index.html">هلا بالخليج</a></h1><p>نبض الخليج.. أخبارك أول بأول</p></div></div>
</div></header>
<div class="breaking"><div class="wrap"><span class="pill">عاجل</span><span class="ticker">{breaking}</span></div></div>
<nav><div class="wrap"><ul><li><a href="index.html">الرئيسية</a></li><li><a href="index.html#sa">السعودية</a></li><li><a href="index.html#ae">الإمارات</a></li><li><a href="index.html#qa">قطر</a></li><li><a href="index.html#om">عُمان</a></li><li><a href="index.html#news">آخر الأخبار</a></li><li><a href="index.html#sections">الأقسام</a></li></ul></div></nav>
"""

SHELL_FOOT = """<footer><div class="wrap">
<div class="cols">
<div><h4>هلا بالخليج</h4><p style="font-size:13.5px;margin:0">منصة إخبارية عربية تغطي السعودية والإمارات وقطر وسلطنة عُمان، بمحتوى أصلي ومصادر معلنة وتاريخ واضح لكل خبر.</p></div>
<div><h4>الأقسام</h4><ul><li><a href="index.html#sections">السعودية</a></li><li><a href="index.html#sections">الإمارات</a></li><li><a href="index.html#sections">قطر</a></li><li><a href="index.html#sections">عُمان</a></li><li><a href="index.html#sections">الاقتصاد</a></li><li><a href="editorial.html">سياسة التحرير</a></li></ul></div>
<div><h4>الموقع</h4><ul><li><a href="about.html">من نحن</a></li><li><a href="contact.html">اتصل بنا</a></li><li><a href="privacy.html">سياسة الخصوصية</a></li><li><a href="editorial.html">سياسة التحرير</a></li><li><a href="corrections.html">تصحيح الأخطاء</a></li><li><a href="terms.html">شروط الاستخدام</a></li><li><a href="disclaimer.html">إخلاء المسؤولية</a></li></ul></div>
</div>
<div class="bottom"><span>© 2026 هلا بالخليج — جميع الحقوق محفوظة</span><span>نبض الخليج.. أخبارك أول بأول</span></div>
</div></footer>
</body></html>
"""


def esc(t):
    return html.escape(t, quote=True)


def render_article(a, breaking, related):
    src_items = []
    for s in a["sources"]:
        badge = '<span class="badge">مصدر رسمي</span>' if s.get("official") else ""
        src_items.append(
            f'<li><a href="{esc(s["url"])}" target="_blank" rel="noopener nofollow">{esc(s["name"])}</a>{badge}'
            f'<span class="srcdate">نُشر في {esc(s["date"])}</span></li>'
        )
    body = []
    body.append(f'<p class="lead">{esc(a["lead"])}</p>')
    for h2, key in (("التفاصيل", "details"), ("الخلفية", "background"), ("أثر الخبر", "impact")):
        paras = a.get(key) or []
        if not paras:
            continue
        body.append(f'<h2>{h2}</h2>')
        for p in paras:
            body.append(f"<p>{esc(p)}</p>")

    rel = "".join(
        f'<li><a href="article-{r["slug"]}.html">{esc(r["title"])}</a></li>' for r in related
    )
    extra = f'<meta property="og:title" content="{esc(a["title"])}"><meta property="og:image" content="{SITE_URL}/img/{a["slug"]}.jpg">'
    top = SHELL_TOP.format(
        title=esc(a["title"]) + " — هلا بالخليج",
        desc=esc(a["dek"]),
        breaking=breaking,
        extra_head=extra,
        ga_tag=GA_TAG,
    )
    art = f"""<div class="wrap">
<article class="art">
<div class="chips"><span class="chip country">{esc(a["country"])}</span><span class="chip">{esc(a["section"])}</span></div>
<h1>{esc(a["title"])}</h1>
<p class="byline">بقلم <b>{esc(a["persona"])}</b> · محرر افتراضي – هلا بالخليج · قسم {esc(a["section"])}</p>
<p class="meta">نُشر: {ar_date(a["published"])} — {ar_time(a["published"])} بتوقيت القاهرة · آخر تحديث: {ar_date(a["updated"])} — {ar_time(a["updated"])}</p>
<figure class="hero"><img src="img/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" width="1200" height="675"><figcaption>{esc(a["image_alt"])}</figcaption></figure>
{''.join(body)}
<h2>المصادر</h2>
<ul class="sources">{''.join(src_items)}</ul>
<p class="note">هذا الخبر مبني على المصادر المذكورة أعلاه فقط. أي رقم أو تصريح لم يرد في المصادر لا ينشر على الموقع. راجع <a href="editorial.html">سياسة التحرير</a>.</p>
<div class="relbox"><h3>اقرأ أيضًا</h3><ul>{rel}</ul></div>
<p class="backlink"><a href="index.html">← عودة إلى الرئيسية</a></p>
</article>
</div>
"""
    return top + art + SHELL_FOOT


def render_home(articles, breaking):
    cards = []
    for a in articles:
        cards.append(f"""<a class="ncard" href="article-{a["slug"]}.html">
<img src="img/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="1200" height="675">
<div class="nbody"><div class="chips small"><span class="chip country">{esc(a["country"])}</span><span class="chip">{esc(a["section"])}</span></div>
<h3>{esc(a["title"])}</h3><p>{esc(a["dek"])}</p>
<span class="ntime">{ar_date(a["published"])} — {ar_time(a["published"])}</span></div></a>""")

    def by_country(key):
        rows = [a for a in articles if a["country_key"] == key]
        if not rows:
            return ""
        items = "".join(
            f'<li><a href="article-{a["slug"]}.html">{esc(a["title"])}</a>'
            f'<span class="ct">{esc(a["section"])} · {ar_date(a["published"])}</span></li>' for a in rows
        )
        return f'<div class="cbox"><h3>{esc(rows[0]["country"])}</h3><ul>{items}</ul></div>'

    country_boxes = "".join(by_country(k) for k in ("sa", "ae", "qa", "om"))

    top = SHELL_TOP.format(
        title="هلا بالخليج — نبض الخليج.. أخبارك أول بأول",
        desc="هلا بالخليج — منصة إخبارية عربية تغطي السعودية والإمارات وقطر وسلطنة عُمان: أخبار رسمية واقتصاد وسياحة ومجتمع وتقنية، كل خبر بمصدرين وتاريخ نشر.",
        breaking=breaking,
        extra_head="",
        ga_tag=GA_TAG,
    )
    body = f"""<div class="wrap">
<div class="intro"><h2>نبض الخليج.. أخبارك أول بأول</h2>
<p>تغطية مستمرة للسعودية والإمارات وقطر وسلطنة عُمان: الأخبار الرسمية والقرارات، الاقتصاد والاستثمار، البنية التحتية والخدمات، السياحة والمجتمع، التقنية. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.</p></div>
<div class="sec-title" id="news"><h2>آخر الأخبار</h2><span class="count">{len(articles)} خبرًا</span></div>
<div class="newsgrid">{''.join(cards)}</div>
<div class="sec-title" id="sections"><h2>حسب الدولة</h2></div>
<div class="cgrid" id="sa">{country_boxes}</div>
</div>
"""
    # ids for nav anchors
    body = body.replace('<div class="cbox"><h3>الإمارات', '<div class="cbox" id="ae"><h3>الإمارات')
    body = body.replace('<div class="cbox"><h3>قطر', '<div class="cbox" id="qa"><h3>قطر')
    body = body.replace('<div class="cbox"><h3>عُمان', '<div class="cbox" id="om"><h3>عُمان')
    body = body.replace('<div class="cbox" id="sa"><h3>السعودية', '<div class="cbox" id="sa"><h3>السعودية')
    body = body.replace('<div class="cbox"><h3>السعودية', '<div class="cbox" id="sa"><h3>السعودية')
    return top + body + SHELL_FOOT


def main():
    with open(os.path.join(HERE, "articles.json"), encoding="utf-8") as f:
        articles = json.load(f)
    articles.sort(key=lambda a: a["published"], reverse=True)
    os.makedirs(IMG_DIR, exist_ok=True)

    latest = articles[0]
    breaking = f'<a href="article-{latest["slug"]}.html">{esc(latest["title"])}</a>'

    for a in articles:
        build_image(a, os.path.join(IMG_DIR, a["slug"] + ".jpg"))
        related = [x for x in articles if x["slug"] != a["slug"]][:3]
        with open(os.path.join(HERE, f'article-{a["slug"]}.html'), "w", encoding="utf-8") as f:
            f.write(render_article(a, breaking, related))

    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_home(articles, breaking))

    # sitemap
    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/{p}" for p in STATIC_PAGES]
    urls += [f'{SITE_URL}/article-{a["slug"]}.html' for a in articles]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"<url><loc>{u}</loc></url>")
    sm.append("</urlset>")
    with open(os.path.join(HERE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm))

    print(f"built {len(articles)} articles")


if __name__ == "__main__":
    main()
