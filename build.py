#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build هلا بالخليج static site: article pages, homepage, article images.

Reads articles.json (list of articles, newest first is not required; we sort),
writes article-<slug>.html, img/<slug>.jpg and index.html.
"""
import json
import math, os, html, re
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import gates  # قائمة النطاقات الرسمية: صفة «رسمي» تُشتق من الرابط لا من وسم المحرر

HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(HERE, "img")
# سجل lastmod: docs/ داخل المستودع لو موجود (نسخة نظيفة)، وإلا مجلد العمل
_WORK = os.path.dirname(HERE)
WORK_DOCS = next((d for d in (os.path.join(HERE, "docs"), os.path.join(_WORK, "docs"))
                  if os.path.isdir(d)), os.path.join(_WORK, "docs"))
SITE_URL = "https://halabalkhaleej.github.io"
SITE_NAME = "هلا بالخليج"
ORG_ID = SITE_URL + "/#organization"

# حقول بيانات الصورة التي يطلبها جوجل في ImageObject.
# قاعدة المستخدم: لا ننسب صورة لم نصنعها إلى الموقع، ولا نخترع ترخيصًا أو رابط ترخيص.
# الرسوم التعبيرية يرسمها مولّد الموقع برمجيًا (PIL) ولا يأتي من أداة ذكاء اصطناعي خارجية،
# فلا يوجد ترخيص أداة نذكره؛ ولذلك لا نضع license ولا acquireLicensePage لها.
ILLUS_RIGHTS = {
    "creator": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL + "/"},
    "copyrightNotice": "© هلا بالخليج",
}
LOGO_RIGHTS = dict(ILLUS_RIGHTS, creditText="شعار هلا بالخليج")

# ===== مفاتيح الإعلانات =====
# ADS_ENABLED هو المفتاح الوحيد: False = مفيش أي كود إعلانات في أي صفحة.
# لما أدسنس يوافق: حط ADS_CLIENT = "ca-pub-..." و ADS_ENABLED = True وخلاص.
ADS_ENABLED = False
ADS_CLIENT = ""
ADS_SLOTS = {
    "leaderboard": "",
    "infeed": "",
    "article": "",
}


def ad_slot(kind):
    """صندوق إعلان محجوز المساحة. بيرجع نص فاضي لو المفتاح مقفول."""
    if not ADS_ENABLED:
        return ""
    ph = "" if ADS_CLIENT else " ad-ph"
    if ADS_CLIENT:
        inner = (
            f'<ins class="adsbygoogle" style="display:block" '
            f'data-ad-client="{ADS_CLIENT}" data-ad-slot="{ADS_SLOTS.get(kind, "")}" '
            f'data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script>'
        )
    else:
        inner = '<span class="adph">مساحة إعلان — ' + kind + '</span>'
    return ('<div class="adslot ad-' + kind + ph + '" data-ad="' + kind + '">'
            '<span class="adlabel">إعلان</span>' + inner + '</div>')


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


# ---------------------------------------------------------------------------
# Featured-image generator: one illustrative (non-photographic) graphic per
# article. Draws a topic motif, the article's key figure, the headline, the
# country/section chips and a corner watermark (logo + name + URL).
# ---------------------------------------------------------------------------

IMG_W, IMG_H = 1200, 675
CHAR = (22, 22, 22)


def img_clean(t):
    """Noto Kufi Arabic has no Latin punctuation at all: map to Arabic forms."""
    t = (t or "").replace(".", "\u066b").replace("%", "\u066a")
    for bad, good in (("\u00ab", ""), ("\u00bb", ""), ("\u2013", "-"), ("\u2014", "-"),
                      ("\u00a0", " "), (":", "\u060c"), (",", "\u060c"), ("+", ""),
                      ("\u00b7", ""), ("?", "\u061f")):
        t = t.replace(bad, good)
    # The font has no Latin letters either: they render as empty boxes.
    t = "".join(ch for ch in t if not ("a" <= ch.lower() <= "z"))
    return " ".join(t.split())


def m_market(im, d, x0, y0, x1, y1):
    base = y1 - 18
    n = 5
    bw = (x1 - x0 - 40) / (n * 1.6)
    hs = [0.28, 0.42, 0.38, 0.66, 0.86]
    for i, hh in enumerate(hs):
        bx = x0 + 20 + i * bw * 1.6
        top = base - (y1 - y0 - 70) * hh
        d.rounded_rectangle([bx, top, bx + bw, base], radius=6,
                            fill=GOLD if i == n - 1 else (60, 52, 30))
        d.rounded_rectangle([bx, top, bx + bw, base], radius=6, outline=GOLD2, width=2)
    pts = [(x0 + 20 + i * bw * 1.6 + bw / 2, base - (y1 - y0 - 70) * hh - 26) for i, hh in enumerate(hs)]
    d.line(pts, fill=WHITE, width=4, joint="curve")
    ax, ay = pts[-1]
    d.polygon([(ax + 2, ay - 16), (ax + 20, ay + 6), (ax - 14, ay + 8)], fill=WHITE)
    d.line([x0 + 10, base + 8, x1 - 10, base + 8], fill=(90, 90, 90), width=2)


def m_water(im, d, x0, y0, x1, y1):
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2 - 30
    for k, r in enumerate((150, 115, 80)):
        d.arc([cx - r, cy - r * 0.75, cx + r, cy + r * 0.75], start=15, end=165,
              fill=GOLD if k == 0 else (120, 98, 40), width=6 if k == 0 else 4)
    m = Image.new("L", (300, 300), 0)
    md = ImageDraw.Draw(m)
    md.ellipse([150 - 44, 160 - 44, 150 + 44, 160 + 44], fill=255)
    md.polygon([(150 - 34, 156), (150 + 34, 156), (150, 46)], fill=255)
    edge = m.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
    box = (int(cx) - 150, int(cy) - 60, int(cx) + 150, int(cy) + 240)
    im.paste((40, 36, 22), box, m)
    im.paste(GOLD2, box, edge)
    d = ImageDraw.Draw(im)
    d.line([cx - 12, cy + 34, cx - 12, cy + 66], fill=WHITE, width=4)
    for i in range(3):
        yy = y1 - 52 + i * 16
        d.arc([x0 + 20, yy, x1 - 20, yy + 60], start=200, end=340, fill=(120, 98, 40), width=3)


def m_diplomacy(im, d, x0, y0, x1, y1):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d.rounded_rectangle([x0 + 16, y0 + 34, cx - 24, cy + 16], radius=18, outline=GOLD2, width=4)
    d.polygon([(x0 + 30, cy + 10), (x0 + 70, cy + 10), (x0 + 36, cy + 56)], fill=GOLD2)
    d.rounded_rectangle([cx + 24, cy - 16, x1 - 16, y1 - 44], radius=18, outline=GOLD, width=4)
    d.polygon([(x1 - 30, y1 - 50), (x1 - 70, y1 - 50), (x1 - 36, y1 - 96)], fill=GOLD)
    d.arc([cx - 56, cy - 86, cx + 56, cy + 26], start=200, end=340, fill=WHITE, width=4)
    for i in range(3):
        d.ellipse([cx - 4 + i * 20, cy - 22, cx + 4 + i * 20, cy - 14], fill=WHITE)


def m_industry(im, d, x0, y0, x1, y1):
    base = y1 - 24
    d.rectangle([x0 + 18, base - 150, x0 + 144, base], fill=(45, 40, 26), outline=GOLD2, width=3)
    d.rectangle([x0 + 34, base - 210, x0 + 68, base - 150], fill=(45, 40, 26), outline=GOLD2, width=3)
    d.polygon([(x0 + 144, base - 150), (x0 + 144, base - 96), (x0 + 228, base - 150)],
              fill=(45, 40, 26), outline=GOLD2)
    cx, cy, r = x1 - 92, y0 + 100, 60
    for a in range(0, 360, 45):
        rad = math.radians(a)
        d.line([cx + r * 0.78 * math.cos(rad), cy + r * 0.78 * math.sin(rad),
                cx + r * 1.12 * math.cos(rad), cy + r * 1.12 * math.sin(rad)], fill=GOLD, width=10)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD2, width=6)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(60, 52, 30), outline=GOLD2, width=3)


def m_logistics(im, d, x0, y0, x1, y1):
    base = y1 - 20
    mx = x0 + 90
    d.line([mx, base, mx, y0 + 20], fill=GOLD2, width=6)
    d.line([mx - 40, y0 + 20, x1 - 30, y0 + 20], fill=GOLD2, width=6)
    d.line([x1 - 60, y0 + 20, x1 - 60, y0 + 74], fill=GOLD, width=3)
    d.rectangle([x1 - 96, y0 + 74, x1 - 24, y0 + 118], outline=GOLD, width=3, fill=(45, 40, 26))
    for i in range(3):
        for j in range(3 - i):
            bx = x0 + 150 + j * 92
            by = base - 42 - i * 44
            d.rectangle([bx, by, bx + 84, by + 38], outline=GOLD2, width=2,
                        fill=(60, 52, 30) if (i + j) % 2 else (45, 40, 26))


def m_tourism(im, d, x0, y0, x1, y1):
    base = y1 - 26
    sx, sy = x1 - 96, y0 + 84
    d.ellipse([sx - 40, sy - 40, sx + 40, sy + 40], fill=(201, 162, 39))
    for a in range(0, 360, 30):
        rad = math.radians(a)
        d.line([sx + 52 * math.cos(rad), sy + 52 * math.sin(rad),
                sx + 72 * math.cos(rad), sy + 72 * math.sin(rad)], fill=GOLD2, width=4)
    tx = x0 + 108
    trunk = [(tx, base), (tx - 8, base - 70), (tx + 6, base - 130), (tx + 2, base - 176)]
    d.line(trunk, fill=GOLD2, width=11, joint="curve")
    crown = (tx + 2, base - 176)
    for dx, dy, bow in ((-96, -6, -40), (-74, -46, -26), (-30, -70, -10),
                        (44, -66, 12), (86, -34, 26), (96, 8, 34)):
        pts = []
        for i in range(13):
            t = i / 12.0
            px = crown[0] + dx * t
            py = crown[1] + dy * t + bow * (t * t - t)
            pts.append((px, py))
        d.line(pts, fill=GOLD, width=5, joint="curve")
        d.ellipse([pts[-1][0] - 5, pts[-1][1] - 5, pts[-1][0] + 5, pts[-1][1] + 5], fill=GOLD2)
    d.line([x0 + 10, base + 8, x1 - 10, base + 8], fill=(90, 90, 90), width=3)


def m_globe(im, d, x0, y0, x1, y1):
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2 - 8, 116
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(34, 32, 24), outline=GOLD, width=5)
    d.arc([cx - r, cy - r * 0.42, cx + r, cy + r * 0.42], start=0, end=360, fill=(120, 98, 40), width=2)
    d.arc([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], start=0, end=360, fill=(120, 98, 40), width=2)
    for px, py in ((-52, -30), (36, -52), (48, 26), (-14, 52)):
        d.ellipse([cx + px - 11, cy + py - 11, cx + px + 11, cy + py + 11], fill=GOLD)
        d.arc([cx + px - 18, cy + py - 30, cx + px + 18, cy + py + 6], start=200, end=340, fill=GOLD2, width=3)


def m_crypto(im, d, x0, y0, x1, y1):
    cx, cy, r = (x0 + x1) / 2 - 6, (y0 + y1) / 2 - 14, 100
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(45, 40, 26), outline=GOLD, width=7)
    d.ellipse([cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18], outline=(120, 98, 40), width=2)
    nodes = [(-40, -34), (12, -52), (44, -4), (6, 30), (-44, 22), (0, -6)]
    for i in range(len(nodes) - 1):
        d.line([cx + nodes[i][0], cy + nodes[i][1], cx + nodes[i + 1][0], cy + nodes[i + 1][1]],
               fill=GOLD2, width=3)
    d.line([cx + nodes[-1][0], cy + nodes[-1][1], cx + nodes[0][0], cy + nodes[0][1]], fill=GOLD2, width=3)
    d.line([cx + nodes[0][0], cy + nodes[0][1], cx + nodes[2][0], cy + nodes[2][1]], fill=GOLD2, width=3)
    for nx, ny in nodes:
        d.ellipse([cx + nx - 9, cy + ny - 9, cx + nx + 9, cy + ny + 9], fill=GOLD)
    d.arc([cx - r - 26, cy - r - 26, cx + r + 26, cy + r + 26], start=300, end=360, fill=GOLD2, width=4)
    d.arc([cx - r - 26, cy - r - 26, cx + r + 26, cy + r + 26], start=0, end=20, fill=GOLD2, width=4)


def m_flags(im, d, x0, y0, x1, y1):
    base = y1 - 26
    for px, fw, col, top in ((x0 + 62, 108, GOLD, y0 + 26), (x1 - 176, 118, GOLD2, y0 + 46)):
        d.line([px, base, px, top], fill=(150, 150, 150), width=6)
        d.ellipse([px - 6, top - 8, px + 6, top + 4], fill=(150, 150, 150))
        pts = [(px, top), (px + fw, top + 12), (px + fw, top + 66), (px, top + 54)]
        d.polygon(pts, fill=(45, 40, 26), outline=col)
        d.line([px + 8, top + 22, px + fw - 10, top + 32], fill=col, width=4)
        d.line([px + 8, top + 40, px + fw - 10, top + 50], fill=col, width=2)
    d.arc([(x0 + x1) / 2 - 74, base - 128, (x0 + x1) / 2 + 74, base - 16],
          start=200, end=340, fill=WHITE, width=4)
    d.line([x0 + 10, base + 8, x1 - 10, base + 8], fill=(90, 90, 90), width=3)


def m_app(im, d, x0, y0, x1, y1):
    cx = (x0 + x1) / 2
    w, h = 156, 214
    d.rounded_rectangle([cx - w / 2, y0 + 12, cx + w / 2, y0 + 12 + h], radius=26,
                        fill=(30, 30, 30), outline=GOLD2, width=4)
    d.rounded_rectangle([cx - w / 2 + 14, y0 + 44, cx + w / 2 - 14, y0 + 12 + h - 34],
                        radius=10, fill=(18, 18, 18), outline=(120, 98, 40), width=2)
    d.line([cx - 20, y0 + 128, cx - 4, y0 + 148], fill=GOLD, width=8)
    d.line([cx - 4, y0 + 148, cx + 26, y0 + 100], fill=GOLD, width=8)
    d.rounded_rectangle([cx - 26, y0 + 22, cx + 26, y0 + 32], radius=5, fill=(90, 90, 90))
    for i in range(3):
        d.arc([cx + w / 2 - 8, y0 + 52 + i * 30, cx + w / 2 + 56 - i * 14, y0 + 104 + i * 30],
              start=300, end=20, fill=GOLD, width=3)


def m_security(im, d, x0, y0, x1, y1):
    cx = (x0 + x1) / 2
    cy = y0 + (y1 - y0) * 0.52
    hw, hh = 76, 100
    pts = [(cx, cy - hh), (cx + hw, cy - hh * 0.62), (cx + hw, cy + hh * 0.18),
           (cx, cy + hh), (cx - hw, cy + hh * 0.18), (cx - hw, cy - hh * 0.62)]
    d.polygon(pts, fill=(45, 40, 26), outline=GOLD2)
    d.line(pts + [pts[0]], fill=GOLD2, width=5, joint="curve")
    d.ellipse([cx - 30, cy - 36, cx + 30, cy + 24], outline=GOLD, width=4)
    d.line([cx - 13, cy - 4, cx, cy + 12], fill=WHITE, width=6)
    d.line([cx, cy + 12, cx + 19, cy - 20], fill=WHITE, width=6)
    for r in (126, 146):
        d.arc([cx - r, cy - r, cx + r, cy + r], start=212, end=328, fill=(120, 98, 40), width=3)


def m_vessel(im, d, x0, y0, x1, y1):
    cx = (x0 + x1) / 2
    hull_y = y1 - 96
    d.polygon([(cx - 150, hull_y), (cx + 150, hull_y), (cx + 108, hull_y + 62), (cx - 108, hull_y + 62)],
              fill=(45, 40, 26), outline=GOLD2)
    d.line([cx - 150, hull_y, cx + 150, hull_y], fill=GOLD2, width=5)
    d.rounded_rectangle([cx - 34, hull_y - 74, cx + 34, hull_y], radius=8, fill=(45, 40, 26),
                        outline=GOLD2, width=3)
    d.ellipse([cx - 108, hull_y - 52, cx - 30, hull_y - 4], fill=(45, 40, 26), outline=GOLD)
    d.line([cx - 150, hull_y - 30, cx - 150, hull_y], fill=GOLD, width=4)
    for i in range(3):
        yy = hull_y + 76 + i * 16
        d.arc([x0 + 10, yy, x1 - 10, yy + 56], start=200, end=340, fill=(120, 98, 40), width=3)


def m_statement(im, d, x0, y0, x1, y1):
    cx = (x0 + x1) / 2 - 20
    pw, ph = 196, 226
    d.rounded_rectangle([cx - pw / 2, y0 + 12, cx + pw / 2, y0 + 12 + ph], radius=14,
                        fill=(30, 30, 30), outline=GOLD2, width=4)
    for i, wfrac in enumerate((0.82, 0.68, 0.78, 0.54, 0.72)):
        yy = y0 + 50 + i * 34
        d.rounded_rectangle([cx - pw / 2 + 22, yy, cx - pw / 2 + 22 + (pw - 44) * wfrac, yy + 12],
                            radius=6, fill=(120, 98, 40) if i else GOLD)
    sx, sy = cx - pw / 2 + 6, y0 + 12 + ph - 6
    d.ellipse([sx - 34, sy - 34, sx + 34, sy + 34], fill=(45, 40, 26), outline=GOLD, width=4)
    d.line([sx - 12, sy + 2, sx - 2, sy + 14], fill=GOLD2, width=5)
    d.line([sx - 2, sy + 14, sx + 16, sy - 12], fill=GOLD2, width=5)


MOTIFS = {
    "market": m_market, "water": m_water, "diplomacy": m_diplomacy,
    "industry": m_industry, "logistics": m_logistics, "tourism": m_tourism,
    "globe": m_globe, "crypto": m_crypto, "flags": m_flags, "app": m_app,
    "security": m_security, "vessel": m_vessel, "statement": m_statement,
}
SECTION_MOTIF = {
    "economy": "market", "markets": "crypto", "tourism": "tourism",
    "infrastructure": "water", "society": "globe", "diplomacy": "diplomacy",
    "industry": "industry", "security": "security",
    "heritage": "tourism", "transport": "logistics", "health": "statement",
}


def build_photo_image(article, out_path):
    """صورة حقيقية مرخّصة بمقاس 1200x675 مع إطار ذهبي وعلامة الموقع."""
    W, H = IMG_W, IMG_H
    src = os.path.join(HERE, article["photo"]["file"])
    ph = Image.open(src).convert("RGB")
    sw, sh = ph.size
    target = W / H
    if sw / sh > target:
        nh = sh
        nw = int(sh * target)
        left = (sw - nw) // 2
        top = 0
    else:
        nw = sw
        nh = int(sw / target)
        left = 0
        top = int((sh - nh) * 0.30)
    im = ph.crop((left, top, left + nw, top + nh)).resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im)

    d.rectangle([0, 0, W - 1, H - 1], outline=GOLD, width=3)
    d.rectangle([0, 0, W, 7], fill=GOLD)

    sc = 130
    top = H - sc
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for yy in range(top, H):
        od.line([(0, yy), (W, yy)], fill=(0, 0, 0, int(232 * ((yy - top) / sc) ** 1.25)))
    od.line([(0, top), (W, top)], fill=GOLD, width=2)
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)

    my = H - 46
    f1 = font(FONT_BLACK, 30)
    f2 = font(FONT_REG_ALT, 18)
    ww = d.textlength("هلا بالخليج", font=f1, direction="rtl", language="ar")
    d.text((W - 40, my - 12), "هلا بالخليج", font=f1, fill=WHITE, anchor="rm", direction="rtl", language="ar")
    d.text((W - 40, my + 22), "halabalkhaleej.github.io", font=f2, fill=(210, 210, 210), anchor="rm")
    draw_mark(d, W - 40 - ww - 50, my - 16, 42)
    d.text((46, my), "صورة حقيقية", font=font(FONT_REG, 19), fill=GOLD2, anchor="lm",
           direction="rtl", language="ar")

    im.save(out_path, quality=90, optimize=True)
    return out_path


def build_image(article, out_path):
    W, H = IMG_W, IMG_H
    im = Image.new("RGB", (W, H), (10, 10, 10))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(12 + 8 * (1 - t)), int(12 + 6 * (1 - t)), int(11 + 3 * (1 - t))))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W - 620, -420, W + 240, 300], fill=(201, 162, 39, 40))
    gd.ellipse([-300, H - 380, 520, H + 220], fill=(201, 162, 39, 22))
    im = Image.alpha_composite(im.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 7], fill=GOLD)

    px0, py0, px1, py1 = 46, 118, 500, 520
    d.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=CHAR, outline=GOLD, width=2)
    motif = article.get("visual") or SECTION_MOTIF.get(article.get("section_key", ""), "market")
    draw_motif = MOTIFS.get(motif, m_market)
    draw_motif(im, d, px0 + 26, py0 + 24, px1 - 26, py1 - 150)
    d = ImageDraw.Draw(im)

    stat = img_clean(article.get("stat", ""))
    cap = img_clean(article.get("stat_caption", ""))
    if stat:
        inner = (px1 - px0) - 60
        size = 62
        while size > 26:
            f_big = font(FONT_BLACK, size)
            if d.textlength(stat, font=f_big, direction="rtl", language="ar") <= inner:
                break
            size -= 2
        d.text(((px0 + px1) / 2, py1 - 84), stat, font=f_big, fill=GOLD2, anchor="mm",
               direction="rtl", language="ar")
    if cap:
        f_cap = font(FONT_REG, 21)
        d.text(((px0 + px1) / 2, py1 - 34), cap, font=f_cap, fill=GRAY, anchor="mm",
               direction="rtl", language="ar")

    f_chip = font(FONT_BLACK, 26)
    x = W - 46
    for c in (article["country"], article["section"]):
        tw = d.textlength(c, font=f_chip, direction="rtl", language="ar")
        pad = 22
        d.rounded_rectangle([x - tw - pad * 2, 40, x, 92], radius=10, fill=(20, 20, 20),
                            outline=GOLD, width=2)
        d.text((x - pad, 66), c, font=f_chip, fill=GOLD2, anchor="rm", direction="rtl", language="ar")
        x -= tw + pad * 2 + 14

    # العنوان: التفاف على حدود الكلمات فقط. لو كلمة واحدة أعرض من المتاح
    # نصغّر الخط تدريجياً حتى تدخل كاملة بدل ما تتقطع أو تخرج عن الإطار.
    title_txt = img_clean(article["title"])
    max_title_w = W - 46 - (px1 + 46)
    size = 44
    while size > 28:
        f_try = font(FONT_BLACK, size)
        longest = max((d.textlength(w, font=f_try, direction="rtl", language="ar")
                       for w in title_txt.split()), default=0)
        if longest <= max_title_w:
            break
        size -= 2
    f_title = font(FONT_BLACK, size)
    lines = wrap_rtl(d, title_txt, f_title, max_title_w)[:5]
    y = 168
    for ln in lines:
        d.text((W - 46, y), ln, font=f_title, fill=WHITE, anchor="ra", direction="rtl", language="ar")
        y += int(size * 1.41)

    sc = 130
    top = H - sc
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for yy in range(top, H):
        od.line([(0, yy), (W, yy)], fill=(0, 0, 0, int(225 * ((yy - top) / sc) ** 1.3)))
    od.line([(0, top), (W, top)], fill=GOLD, width=2)
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)

    my = H - 46
    f1 = font(FONT_BLACK, 30)
    f2 = font(FONT_REG_ALT, 18)
    ww = d.textlength("هلا بالخليج", font=f1, direction="rtl", language="ar")
    d.text((W - 40, my - 12), "هلا بالخليج", font=f1, fill=WHITE, anchor="rm", direction="rtl", language="ar")
    d.text((W - 40, my + 22), "halabalkhaleej.github.io", font=f2, fill=(205, 205, 205), anchor="rm")
    draw_mark(d, W - 40 - ww - 50, my - 16, 42)
    d.text((46, my), "تصميم تعبيري", font=font(FONT_REG, 19), fill=GRAY, anchor="lm",
           direction="rtl", language="ar")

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
<link rel="alternate" type="application/rss+xml" title="هلا بالخليج — RSS" href="feed.xml">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap" rel="stylesheet">
<link rel="preconnect" href="https://www.googletagmanager.com"><link rel="dns-prefetch" href="https://www.googletagmanager.com"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="dns-prefetch" href="https://fonts.gstatic.com"><link rel="dns-prefetch" href="https://translate.google.com"><link rel="stylesheet" href="style.css">
{ga_tag}
{extra_head}
</head>
<body>
<div class="top"><div class="wrap"><span class="tag">نبض الخليج.. أخبارك أول بأول</span>
<span class="toplinks"><a href="about.html">من نحن</a><a href="editorial.html">سياسة التحرير</a><a href="contact.html">اتصل بنا</a><a href="privacy.html">سياسة الخصوصية</a><a href="terms.html">شروط الاستخدام</a></span></div></div>
<header class="mast"><div class="wrap">
<div class="brand"><div class="mark"></div><div><div class="brandname"><a href="index.html"><span class="notranslate" translate="no">هلا بالخليج</span></a></div><p>نبض الخليج.. أخبارك أول بأول</p></div></div>
<div class="langbox" id="langbox"><button class="langbtn pwabtn appbtn-hd" id="installbtn" type="button" data-install>حمّل تطبيق هلا بالخليج</button><button class="langbtn pwabtn" id="setbtn" type="button" aria-label="إعدادات التطبيق">⚙ الإعدادات</button><button class="langbtn" id="langbtn" type="button" onclick="halaToggleLang()">English</button></div>
</div></header>
<div class="breaking"><div class="wrap"><span class="pill">عاجل</span><span class="ticker">{breaking}</span></div></div>
<nav id="mainnav"><div class="wrap"><button class="navtoggle" id="navtoggle" type="button" aria-expanded="false" aria-controls="navlist">☰ القائمة</button><ul id="navlist"><li class="navapp"><button class="navinstall" id="installbtn-nav" type="button" data-install>حمّل تطبيق هلا بالخليج</button></li><li><a href="index.html">الرئيسية</a></li><li><a href="saudi.html">السعودية</a></li><li><a href="uae.html">الإمارات</a></li><li><a href="qatar.html">قطر</a></li><li><a href="oman.html">عُمان</a></li><li><a href="bahrain.html">البحرين</a></li><li><a href="kuwait.html">الكويت</a></li><li><a href="astro.html">الفلك والأبراج</a></li><li><a href="index.html#news">آخر الأخبار</a></li><li><a href="sections.html">الأقسام</a></li><li><a href="services.html">الدليل</a></li><li><a href="section-calc.html">حاسبات الخليج</a></li></ul></div></nav>
"""

import pwa as _pwa

# وسوم PWA (مانيفست، أيقونات، شاشات افتتاحية) + سكربت العميل — بتتحقن في كل صفحة
SHELL_TOP = SHELL_TOP.replace("{extra_head}", "{extra_head}\n" + _pwa.head_tags() +
                              '<script src="pwa.js" defer></script>')

SHELL_FOOT = """<footer><div class="wrap">
<div class="cols">
<div><h4><span class="notranslate" translate="no">هلا بالخليج</span></h4><p style="font-size:13.5px;margin:0">منصة إخبارية عربية تغطي السعودية والإمارات وقطر وسلطنة عُمان والبحرين والكويت، بمحتوى أصلي ومصادر معلنة وتاريخ واضح لكل خبر.</p></div>
<div><h4>الأقسام</h4><ul><li><a href="saudi.html">السعودية</a></li><li><a href="uae.html">الإمارات</a></li><li><a href="qatar.html">قطر</a></li><li><a href="oman.html">عُمان</a></li><li><a href="astro.html">الفلك والأبراج</a></li><li><a href="gold-sa.html">الذهب والعملات</a></li><li><a href="holidays-sa.html">العطلات والمناسبات</a></li><li><a href="cities.html">مدن الخليج</a></li><li><a href="map.html">خريطة الخليج</a></li><li><a href="encyclopedia.html">موسوعة الخليج</a></li><li><a href="services.html">دليل الخدمات</a></li><li><a href="feed.xml">RSS</a></li><li><a href="daily.html">دليلك اليوم</a></li><li><a href="search.html">بحث</a></li><li><a href="favourites.html">المفضلة</a></li><li><a href="weekly.html">ملخص الأسبوع</a></li><li><a href="now.html">ماذا يحدث الآن</a></li><li><a href="archive.html">أرشيف الأخبار</a></li><li><a href="corrections.html">تصحيح الأخطاء</a></li><li><a href="sections.html">الأقسام</a></li><li><a href="editorial.html">سياسة التحرير</a></li></ul></div>
<div><h4>الموقع</h4><ul><li><a href="about.html">من نحن</a></li><li><a href="contact.html">اتصل بنا</a></li><li><a href="mailto:halabalkhaleej@proton.me">البريد</a></li><li><a href="privacy.html">سياسة الخصوصية</a></li><li><a href="editorial.html">سياسة التحرير</a></li><li><a href="corrections.html">تصحيح الأخطاء</a></li><li><a href="terms.html">شروط الاستخدام</a></li><li><a href="disclaimer.html">إخلاء المسؤولية</a></li></ul></div>
</div>
<div class="bottom"><span>© 2026&nbsp;<span class="notranslate" translate="no">&nbsp;هلا بالخليج&nbsp;</span>&nbsp;— جميع الحقوق محفوظة</span><span>نبض الخليج.. أخبارك أول بأول</span></div>
</div></footer>
<script>
(function(){
  var nav=document.getElementById('mainnav'), btn=document.getElementById('navtoggle');
  if(!nav||!btn) return;
  btn.addEventListener('click', function(){
    var open=nav.classList.toggle('open');
    btn.setAttribute('aria-expanded', open?'true':'false');
    btn.textContent = open ? '✕ إغلاق' : '☰ القائمة';
  });
  nav.addEventListener('click', function(e){
    if(e.target.closest('a') && nav.classList.contains('open')){
      nav.classList.remove('open'); btn.setAttribute('aria-expanded','false'); btn.textContent='☰ القائمة';
    }
  });
  document.addEventListener('keydown', function(e){
    if(e.key==='Escape' && nav.classList.contains('open')){
      nav.classList.remove('open'); btn.setAttribute('aria-expanded','false'); btn.textContent='☰ القائمة';
    }
  });
})();
</script>
<div id="google_translate_element" class="gtrans"></div>
<script>
(function(){
  function curLang(){
    var m = document.cookie.match(/(?:^|;\s*)googtrans=([^;]+)/);
    if(!m){ return 'ar'; }
    var parts = decodeURIComponent(m[1]).split('/');
    return parts[parts.length-1] === 'en' ? 'en' : 'ar';
  }
  function isProxy(){ return location.hostname.indexOf('translate.goog') > -1; }
  function paint(){
    var box = document.getElementById('langbox');
    var b = document.getElementById('langbtn');
    if(isProxy()){ if(box){ box.style.display = 'none'; } return; }
    var l = curLang();
    if(b){
      b.textContent = (l === 'en') ? 'عربي' : 'English';
      b.setAttribute('aria-label', (l === 'en') ? 'العودة إلى العربية' : 'Translate this page to English');
    }
    document.documentElement.setAttribute('lang', l);
    document.documentElement.setAttribute('dir', (l === 'en') ? 'ltr' : 'rtl');
  }
  window.googleTranslateElementInit = function(){
    try{
      new google.translate.TranslateElement({pageLanguage:'ar', includedLanguages:'en', autoDisplay:false}, 'google_translate_element');
      window.__halaGT = true;
    }catch(e){}
    paint();
  };
  window.halaToggleLang = function(){
    if(curLang() === 'en'){
      document.cookie = 'googtrans=;path=/;expires=Thu, 01 Jan 1970 00:00:00 GMT';
    }else{
      document.cookie = 'googtrans=/ar/en;path=/';
    }
    location.reload();
  };
  if(document.readyState !== 'loading'){ paint(); } else { document.addEventListener('DOMContentLoaded', paint); }
  window.addEventListener('load', function(){
    setTimeout(function(){
      if(!isProxy() && curLang() === 'en' && !window.__halaGT){
        location.replace('https://' + location.hostname.replace(/\./g,'-') + '.translate.goog' + location.pathname + '?_x_tr_sl=ar&_x_tr_tl=en&_x_tr_hl=en');
      }
    }, 3500);
  });
})();
</script>
<script src="https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit" async></script>
</body></html>
"""


def esc(t):
    return html.escape(t, quote=True)


NT_TERMS = [
    "مجلس التعاون الخليجي", "مجلس التعاون", "محمد بن راشد", "ستاندرد آند بورز", "أم سلال",
    "أنتخب", "وستنغهاوس", "سنتكوم", "هرمز", "قرقاش", "تميم", "هولندا", "الرياض", "جدة",
    "حائل", "مسقط", "الدقم", "أبوظبي", "الدوحة", "الكويت", "إيران", "العراق", "الصين",
    "الحوثيون", "الحوثي", "ناقلات", "السعودية", "الإمارات", "قطر", "عُمان", "عمان",
    "الخليج", "السعودي", "الإماراتي", "القطري", "العُماني", "القطرية", "العُمانية",
    "الخليجية", "الأمم المتحدة",
]
_NT_RE = re.compile("(" + "|".join(re.escape(t) for t in sorted(NT_TERMS, key=len, reverse=True)) + ")")


def nt(text):
    """يغلّف أسماء الأعلام بوسم notranslate حتى لا تترجم في النسخة الإنجليزية."""
    return _NT_RE.sub(lambda m: f'<span class="notranslate" translate="no">{m.group(1)}</span>', text)


_TRAIL_STOP = set("""من في على إلى عن مع أن إن التي الذي الذين ما لا و أو ثم قد كما بعد قبل
خلال بين لدى نحو ضد حتى منذ هو هي هم بن آل أبو هذا هذه تلك عند حول دون سوى غير""".split())


def _clean_cut(t, room):
    """يقص عند علامة وقف طبيعية أو عند حد كلمة، ولا ينتهي بنقاط حذف ولا بكلمة
    وظيفية معلّقة (من/في/بن/التي…) ولا داخل كلمة أو اسم."""
    t = " ".join(str(t).split())
    if len(t) <= room:
        return t
    win = t[:room + 1]
    best = -1
    for b in ("، ", ": ", "؛ ", " – ", ".. ", ". "):
        p = win.rfind(b)
        if p > best and p >= int(room * 0.45):
            best = p
    if best > 0:
        return win[:best].rstrip(" ،:؛–.")
    cut = win[:win.rfind(" ")] if " " in win else win
    words = cut.split()
    # تفضيل القطع قبل جملة معطوفة تبدأ بـ«و» — أقرب إلى جملة كاملة
    if len(words) > 4:
        for j in range(len(words) - 1, 2, -1):
            w = words[j]
            if w.startswith("و") and len(w) > 4 and j >= int(len(words) * 0.55):
                words = words[:j]
                break
    # لا ننتهي برقم معلّق ولا بكلمة وظيفية تحتاج تكملة
    while words and (words[-1] in _TRAIL_STOP or re.fullmatch(r"[\d.,%]+", words[-1])):
        words.pop()
    out = " ".join(words).rstrip(" ،:؛–.,")
    return out or cut


def seo_title(text, brand=" — هلا بالخليج", limit=65, wide=72):
    """عنوان وسم title: العنوان كاملًا إن أمكن، وإلا العنوان وحده بلا علامة الموقع،
    وإلا قصّ نظيف عند حد كلمة أو علامة وقف — بلا نقاط حذف أبدًا.
    عنوان الصفحة الظاهر (h1) لا يتغيّر."""
    t = " ".join(str(text).strip().split())
    if len(t) + len(brand) <= limit:
        return t + brand
    if len(t) <= wide:
        return t
    return _clean_cut(t, wide)


def seo_desc(text, limit=158):
    """وصف الميتا: قصّ نظيف عند حد جملة أو كلمة، بلا نقاط حذف."""
    return _clean_cut(" ".join(str(text).split()), limit)


def tag_title(a):
    """عنوان وسم title: التجاوز الصريح (seo_title) يُستخدم كما هو حرفياً،
    وإلا يُولَّد من العنوان بالقالب."""
    ov = (a.get("seo_title") or "").strip()
    return ov if ov else seo_title(a["title"])


def tag_desc(a):
    """وصف الميتا: التجاوز الصريح (seo_desc) يُستخدم كما هو حرفياً، وإلا يُولَّد من الـdek."""
    ov = (a.get("seo_desc") or "").strip()
    return ov if ov else seo_desc(a["dek"])


CTX_NAMES = {"sa": "السعودية", "ae": "الإمارات", "qa": "قطر", "om": "عُمان", "kw": "الكويت", "bh": "البحرين"}
CTX_CUR = {"sa": "الريال السعودي", "ae": "الدرهم الإماراتي", "qa": "الريال القطري",
           "om": "الريال العُماني", "kw": "الدينار الكويتي", "bh": "الدينار البحريني"}
CTX_HOL = ("sa", "ae", "qa", "om")      # صفحات العطلات المتاحة
CTX_SAL = ("sa", "ae", "qa", "om")      # بيانات حاسبة الراتب المتاحة


def context_links(a):
    """روابط سياقية داخل متن الخبر حسب بلد الخبر وقسمه، بنص البحث الذي يكتبه القارئ."""
    cc = a.get("country_key", "")
    name = CTX_NAMES.get(cc)
    if not name:
        # أخبار الخليج المجمّعة: روابط خليجية عامة بدل صفحات بلد واحد
        if cc != "gcc":
            return ""
        items = [("gold-compare.html", "مقارنة أسعار الذهب في دول الخليج"),
                 ("calc-currency.html", "أسعار العملات في دول الخليج اليوم")]
        if a.get("section_key") in ("economy", "markets"):
            items.append(("calc-zakat.html", "حاسبة الزكاة"))
        links = " · ".join(f'<a href="{u}">{esc(t)}</a>' for u, t in items)
        return f'<p class="reltopics"><b>خدمات وأسعار مرتبطة:</b> {links}</p>'

    items = [(f"gold-{cc}.html", f"سعر الذهب في {name} اليوم"),
             ("calc-currency.html", f"سعر الدولار مقابل {CTX_CUR[cc]} اليوم")]
    if cc in CTX_HOL:
        items.append((f"holidays-{cc}.html", f"العطلات الرسمية في {name} 2026"))
    if a.get("section_key") in ("economy", "markets"):
        items.append(("calc-end-of-service.html", f"حاسبة نهاية الخدمة في {name}"))
        if cc in CTX_SAL:
            items.append(("calc-net-salary.html", f"حاسبة الراتب الصافي في {name}"))
        items.append(("calc-zakat.html", "حاسبة الزكاة"))
    links = " · ".join(f'<a href="{u}">{esc(t)}</a>' for u, t in items)
    return f'<p class="reltopics"><b>خدمات وأسعار مرتبطة:</b> {links}</p>'


# ---------- الربط الداخلي: المقالات <-> الصفحات المرجعية ----------
REF_JOBS_SECTIONS = {"economy", "markets", "industry", "transport", "society", "health", "education"}
REF_GOV_SECTIONS = {"security", "diplomacy", "tourism", "heritage"}
_REF_CACHE = {"pages": None}


def load_ref_pages():
    """الصفحات المرجعية المقبولة، تُقرأ مرة واحدة لكل بناء."""
    if _REF_CACHE["pages"] is None:
        try:
            import reference as _r
            import gates as _g
            pages = _r.load_pages()
            kept, _ = _g.filter_reference_pages(pages)
            _REF_CACHE["pages"] = kept or []
        except Exception:
            _REF_CACHE["pages"] = []
    return _REF_CACHE["pages"]


def ref_score(a, p):
    """أهمية صفحة مرجعية لمقال: نفس البلد أولًا، ثم الموضوع، ثم المقارنات الخليجية."""
    s = 0
    ck = a.get("country_key", "")
    if p.get("country_key") == ck:
        s += 4
    elif p.get("country_key") == "gcc":
        s += 2
    area = p.get("area_key")
    sk = a.get("section_key", "")
    if sk in REF_JOBS_SECTIONS and area == "jobs":
        s += 2
    if sk in REF_GOV_SECTIONS and area == "gov":
        s += 2
    topics = a.get("topics") or []
    if "gulf-economy" in topics and area == "jobs":
        s += 1
    if "gulf-security" in topics and area == "gov":
        s += 1
    return s


def refs_for_article(a, pages, n=3):
    if not pages:
        return []
    scored = sorted(pages, key=lambda p: (-ref_score(a, p), (p.get("last_checked") or ""), p.get("slug")))
    return scored[:n]


def ref_link_block(a, pages, n=3):
    """بلوك «صفحات مرجعية مرتبطة» داخل صفحة المقال، بنفس ستايل بلوك «اقرأ أيضًا»."""
    picked = refs_for_article(a, pages, n)
    if not picked:
        return ""
    items = "".join(
        f'<li><a href="ref-{esc(p["slug"])}.html">{esc(p.get("question") or p.get("title", ""))}</a></li>'
        for p in picked
    )
    return f'<div class="relbox"><h3>صفحات مرجعية مرتبطة</h3><ul>{items}</ul></div>'


def render_article(a, breaking, related, ref_pages=None):
    fav_btn = ('<p class="favwrap"><button id="favbtn" class="favbtn" data-u="article-' + a["slug"] +
               '.html" data-t="' + esc(a["title"]) + '">☆ أضف إلى المفضلة</button>'
               '<button id="savebtn" class="favbtn savebtn" type="button">⤓ حفظ للقراءة دون إنترنت</button></p>')
    src_items = []
    for s in a["sources"]:
        badge = '<span class="badge">مصدر رسمي</span>' if gates._is_official(s) else ""
        src_items.append(
            f'<li><a href="{esc(s["url"])}" target="_blank" rel="noopener nofollow">{esc(s["name"])}</a>{badge}'
            f'<span class="srcdate">نُشر في {esc(s["date"])}</span></li>'
        )
    body = []
    body.append(f'<p class="lead">{esc(a["lead"])}</p>')
    _pcount = 0
    _ctx_done = False
    inline_done = False
    mid_done = False
    for h2, key in (("التفاصيل", "details"), ("الخلفية", "background"), ("أثر الخبر", "impact")):
        paras = a.get(key) or []
        if not paras:
            continue
        if key != "details" and not inline_done:
            body.append(ad_slot("article-inline"))
            inline_done = True
        body.append(f'<h2>{h2}</h2>')
        for i, p in enumerate(paras):
            body.append(f"<p>{esc(p)}</p>")
            _pcount += 1
            if _pcount == 2 and not _ctx_done:
                _ctx = context_links(a)
                if _ctx:
                    body.append(_ctx)
                _ib = a.get("_inbody") or []
                if _ib:
                    _ccname = CTX_NAMES.get(a.get("country_key", ""), "الخليج")
                    _iblinks = " · ".join(
                        f'<a href="article-{esc(sl)}.html">{esc(ti)}</a>' for sl, ti in _ib)
                    body.append(f'<p class="reltopics"><b>اقرأ أيضًا في {_ccname}:</b> {_iblinks}</p>')
                _ctx_done = True
            if key == "details" and i == 1:
                body.append(ad_slot("article-inline"))
                inline_done = True
            if not mid_done and ((key == "background" and i == 0) or (key == "impact" and i == 1)):
                body.append(ad_slot("article-mid"))
                mid_done = True
    if not inline_done:
        body.append(ad_slot("article-inline"))

    rel_topics = ""
    if a.get("topics"):
        rel_topics = (
            '<p class="reltopics">ملفات مرتبطة: ' + topic_chips(a) + "</p>"
        )
    rel = "".join(
        f'<li><a href="article-{r["slug"]}.html">{esc(r["title"])}</a></li>' for r in related
    )
    page_url = f'{SITE_URL}/article-{a["slug"]}.html'
    img_url = f'{SITE_URL}/img/{a["slug"]}.jpg'
    image_obj = {"@type": "ImageObject", "url": img_url, "width": 1200, "height": 675}
    if a.get("photo"):
        ph = a["photo"]
        # صورة مرخّصة: المنشئ هو المصوّر، والحقوق والترخيص من ملف المصدر نفسه
        image_obj["creator"] = {"@type": "Person", "name": ph["author"]}
        image_obj["creditText"] = ph["author"]
        image_obj["copyrightNotice"] = "© " + ph["author"]
        if ph.get("license_url"):
            image_obj["license"] = ph["license_url"]
        if ph.get("page"):
            image_obj["acquireLicensePage"] = ph["page"]
        image_obj["contentUrl"] = img_url
    else:
        # رسم تعبيري يرسمه مولّد الموقع برمجيًا: لا مصوّر ولا ترخيص خارجي
        image_obj.update(ILLUS_RIGHTS)
        image_obj["creditText"] = "رسم توضيحي برمجي من إعداد هلا بالخليج"

    ld = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "url": page_url,
        "headline": a["title"],
        "description": tag_desc(a),
        "image": [image_obj],
        "datePublished": a["published"],
        "dateModified": a["updated"],
        "inLanguage": "ar",
        "articleSection": a["section"],
        "about": [
            {"@type": "Thing", "name": TOPICS[t]["label"],
             "url": f"{SITE_URL}/" + topic_url(t)}
            for t in a.get("topics", []) if t in TOPICS
        ],
        "isAccessibleForFree": True,
        "author": [{
            "@type": "Organization",
            "name": "هلا بالخليج",
            "url": f"{SITE_URL}/editorial.html",
        }],
        "publisher": {"@id": ORG_ID},
        "isPartOf": {"@id": SITE_URL + "/#website"},
    }
    _art = {k: v for k, v in ld.items() if k != "@context"}
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": [ORG_NODE, _art]},
                         ensure_ascii=False, separators=(",", ":"))
    extra = (
        f'<link rel="canonical" href="{esc(page_url)}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:site_name" content="هلا بالخليج">'
        f'<meta property="og:locale" content="ar_AR">'
        f'<meta property="og:url" content="{esc(page_url)}">'
        f'<meta property="og:title" content="{esc(a["title"])}">'
        f'<meta property="og:description" content="{esc(tag_desc(a))}">'
        f'<meta property="og:image" content="{esc(img_url)}">'
        f'<meta property="og:image:width" content="1200">'
        f'<meta property="og:image:height" content="675">'
        f'<meta property="og:image:alt" content="{esc(a["image_alt"])}">'
        f'<meta property="article:published_time" content="{esc(a["published"])}">'
        f'<meta property="article:modified_time" content="{esc(a["updated"])}">'
        f'<meta property="article:section" content="{esc(a["section"])}">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{esc(a["title"])}">'
        f'<meta name="twitter:description" content="{esc(tag_desc(a))}">'
        f'<meta name="twitter:image" content="{esc(img_url)}">'
        f'<meta name="twitter:image:alt" content="{esc(a["image_alt"])}">'
        f'<script type="application/ld+json">{ld_json}</script>'
    )
    top = SHELL_TOP.format(
        title=esc(tag_title(a)),
        desc=esc(tag_desc(a)),
        breaking=breaking,
        extra_head=extra,
        ga_tag=GA_TAG,
    )
    top += ad_slot("leaderboard")
    if a.get("photo"):
        ph = a["photo"]
        # العمل المنشور معدّل (قص وإطار وعلامة مائية): CC BY و CC BY-SA يفرضان
        # بيان التعديل، وتراخيص المشاركة بالمثل تفرض نشر النسخة المعدّلة بنفس الترخيص
        _sa = (" · النسخة المعدّلة منشورة بنفس الترخيص"
               if "sa" in ph["license"].lower() else "")
        fig_caption = (
            esc(a["image_alt"]) + " — الصورة: "
            f'<a href="{esc(ph["page"])}" target="_blank" rel="noopener nofollow">{esc(ph["author"])}</a>'
            f' · <a href="{esc(ph["license_url"])}" target="_blank" rel="noopener nofollow">{esc(ph["license"])}</a>'
            f' · ويكيميديا كومنز · معدّلة: قص وإطار' + _sa
        )
    else:
        # رسم تعبيري من إنتاج الموقع: النسبة لنا صريحة على الصفحة
        _alt = a["image_alt"]
        if _alt.startswith("تصميم تعبيري عن "):
            _alt = _alt[len("تصميم تعبيري عن "):]
        fig_caption = esc(_alt) + " — تصميم: هلا بالخليج"

    if a["country_key"] in COUNTRIES:
        country_chip = (f'<a class="chip country" href="{COUNTRIES[a["country_key"]]["file"]}">'
                        f'{esc(a["country"])}</a>')
    else:
        country_chip = f'<span class="chip country">{esc(a["country"])}</span>'

    _sk = a.get("section_key", "")
    sec_href = (f"section-{_sk}.html" if os.path.exists(os.path.join(HERE, f"section-{_sk}.html"))
                else "sections.html")
    art = f"""<div class="wrap">
<article class="art">
<div class="chips">{country_chip}<span class="chip">{esc(a["section"])}</span></div>
<h1>{esc(a["title"])}</h1>
<p class="byline"><span class="notranslate" translate="no"><a href="about.html">هلا بالخليج</a> · قسم <a href="{sec_href}">{esc(a["section"])}</a></span></p>
<p class="meta">نُشر: {ar_date(a["published"])} — {ar_time(a["published"])} بتوقيت القاهرة · آخر تحديث: {ar_date(a["updated"])} — {ar_time(a["updated"])}</p>
<div class="topics"><b>ملفات:</b> {topic_chips(a)}</div>
{ad_slot("article-top")}
<figure class="hero"><img src="img/t/{a["slug"]}.jpg" loading="eager" fetchpriority="high" alt="{esc(a["image_alt"])}" width="600" height="338"><figcaption>{fig_caption}</figcaption></figure>
{''.join(body)}
<h2>المصادر</h2>
<ul class="sources">{''.join(src_items)}</ul>
<p class="note">هذا الخبر مبني على المصادر المذكورة أعلاه فقط. أي رقم أو تصريح لم يرد في المصادر لا ينشر على الموقع. راجع <a href="editorial.html">سياسة التحرير</a>.</p>
{ad_slot("article-end")}
<div class="relbox"><h3>اقرأ أيضًا</h3><ul>{rel}</ul>{rel_topics}</div>
{ref_link_block(a, ref_pages or [])}
{fav_btn}
<p class="backlink"><a href="index.html">← عودة إلى الرئيسية</a></p>
</article>

</div>
"""
    return top + art + FAV_SCRIPT + SHELL_FOOT


FAV_SCRIPT = """<script>(function(){var K='hala_favs';function g(){try{return JSON.parse(localStorage.getItem(K)||'[]')}catch(e){return[]}}var b=document.getElementById('favbtn');if(!b)return;var u=b.getAttribute('data-u'),t=b.getAttribute('data-t');function p(){var on=g().some(function(x){return x.u===u});b.textContent=on?'★ محفوظ في المفضلة':'☆ أضف إلى المفضلة';b.classList.toggle('on',on)}b.addEventListener('click',function(){var v=g(),i=-1;v.forEach(function(x,k){if(x.u===u)i=k});if(i>=0){v.splice(i,1)}else{v.unshift({u:u,t:t,d:new Date().toISOString().slice(0,10)})}localStorage.setItem(K,JSON.stringify(v));p()});p();})();</script>"""

HOME_DESC = ("أخبار الخليج اليوم من هلا بالخليج: تغطية السعودية والإمارات وقطر وعُمان والبحرين والكويت، "
             "بمصدرين مستقلين على الأقل وتاريخ نشر واضح لكل خبر، مع أسعار الذهب والعملات المحدَّثة.")


ORG_NODE = {
    "@type": ["NewsMediaOrganization", "Organization"],
    "@id": ORG_ID,
    "name": "هلا بالخليج",
    "alternateName": "Hala Balkhaleej",
    "url": SITE_URL + "/",
    "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/favicon.png", "width": 1200, "height": 1200, **LOGO_RIGHTS},
    "description": HOME_DESC,
    "disambiguatingDescription": "«هلا بالخليج» موقع إخباري عربي مستقل ينشر أخبار دول الخليج الست، وليس له أي صلة أو شراكة أو تبعية لأي عمل أو شركة أو حساب آخر يحمل الاسم نفسه.",
    "foundingDate": "2026-12",
    "sameAs": ["https://www.youtube.com/@halabalkhaleej"],
    "areaServed": [
        {"@type": "Country", "name": "المملكة العربية السعودية"},
        {"@type": "Country", "name": "الإمارات العربية المتحدة"},
        {"@type": "Country", "name": "دولة قطر"},
        {"@type": "Country", "name": "سلطنة عُمان"},
        {"@type": "Country", "name": "مملكة البحرين"},
        {"@type": "Country", "name": "دولة الكويت"},
    ],
    "knowsAbout": [
        "أخبار السعودية", "أخبار الإمارات", "أخبار قطر", "أخبار سلطنة عُمان",
        "أخبار البحرين", "أخبار الكويت", "الاقتصاد الخليجي", "أسعار الذهب والعملات",
        "الطاقة والنفط", "المواصلات والبنية التحتية", "الخدمات الحكومية",
        "الصحة", "التعليم", "السياحة والسفر", "المجتمع",
    ],
    "publishingPrinciples": f"{SITE_URL}/editorial.html",
    "knowsLanguage": ["ar"],
    "contactPoint": [{
        "@type": "ContactPoint",
        "contactType": "editorial",
        "email": "halabalkhaleej@proton.me",
        "url": f"{SITE_URL}/contact.html",
        "availableLanguage": ["ar"],
    }],
}


def home_head():
    graph = [
        {
            "@type": "WebSite",
            "@id": SITE_URL + "/#website",
            "url": SITE_URL + "/",
            "name": "هلا بالخليج",
            "alternateName": "Hala Balkhaleej",
            "description": HOME_DESC,
            "inLanguage": "ar",
            "publisher": {"@id": SITE_URL + "/#organization"},
        },
        ORG_NODE,
    ]
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph},
                         ensure_ascii=False, separators=(",", ":"))
    img = f"{SITE_URL}/favicon.png"
    return (
        f'<link rel="canonical" href="{SITE_URL}/">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:site_name" content="هلا بالخليج">'
        f'<meta property="og:locale" content="ar_AR">'
        f'<meta property="og:url" content="{SITE_URL}/">'
        f'<meta property="og:title" content="هلا بالخليج — نبض الخليج.. أخبارك أول بأول">'
        f'<meta property="og:description" content="{esc(HOME_DESC)}">'
        f'<meta property="og:image" content="{img}">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="هلا بالخليج — نبض الخليج.. أخبارك أول بأول">'
        f'<meta name="twitter:description" content="{esc(HOME_DESC)}">'
        f'<meta name="twitter:image" content="{img}">'
        f'<script type="application/ld+json">{ld_json}</script>'
    )


def render_home(articles, breaking):
    cards = []
    for a in articles:
        cards.append(f"""<a class="ncard" href="article-{a["slug"]}.html">
<img src="img/t/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="600" height="338">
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
        desc=HOME_DESC,
        breaking=breaking,
        extra_head=home_head(),
        ga_tag=GA_TAG,
    )
    top += ad_slot("leaderboard")
    body = f"""<div class="wrap">
<div class="intro"><h1>أخبار الخليج اليوم — السعودية والإمارات وقطر وعُمان والبحرين والكويت</h1>
<p>تغطية مستمرة لدول الخليج الست: الأخبار الرسمية والقرارات، الاقتصاد والاستثمار، البنية التحتية والخدمات، السياحة والمجتمع، التقنية. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.</p></div>
<a class="homestrip" href="horoscope-{__import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("Africa/Cairo")).date().isoformat()}.html"><b>حظك اليوم</b> — توقعات الأبراج الاثني عشر لهذا اليوم في الحب والعمل والمال. اضغط للقراءة</a>
<div class="sec-title" id="news"><h2>آخر الأخبار</h2><span class="count">{len(articles)} خبرًا</span></div>
<div class="newsgrid">{''.join(cards[:3])}{ad_slot("infeed")}{''.join(cards[3:])}</div>
<p class="astro-line"><b>دليل الخليج المرجعي:</b> <a href="ref-gcc-end-of-service-comparison.html">مكافأة نهاية الخدمة في الخليج</a> · <a href="ref-gcc-gratuity-on-resignation.html">المكافأة عند الاستقالة</a> · <a href="ref-gcc-notice-period-comparison.html">مدة الإشعار عند الإنهاء</a> · <a href="ref-gcc-salary-payment-rules.html">مواعيد دفع الرواتب</a> · <a href="ref-gcc-annual-leave-comparison.html">الإجازة السنوية</a> · <a href="ref-gcc-sick-leave-comparison.html">الإجازة المرضية</a> · <a href="services.html">الدليل كاملًا</a></p>
<div class="sec-title" id="sections"><h2>حسب الدولة</h2></div>
<div class="cgrid" id="sa">{country_boxes}</div>
<p class="astro-line"><a href="cities.html"><b>مدن الخليج</b></a> — 21 صفحة مدينة في السعودية والإمارات وقطر وعُمان · <a href="map.html">خريطة الخليج</a> · <a href="sections.html">كل الأقسام</a></p>
<div class="sec-title" id="services"><h2>أسعار الذهب والعملات وحاسبات الخليج</h2></div>
<div class="cgrid">
<div class="cbox"><h3>الذهب والعملات في دول الخليج</h3><ul>
<li><a href="gold-sa.html">أسعار الذهب اليوم في السعودية</a></li>
<li><a href="gold-ae.html">أسعار الذهب اليوم في الإمارات</a></li>
<li><a href="gold-qa.html">أسعار الذهب اليوم في قطر</a></li>
<li><a href="gold-om.html">أسعار الذهب اليوم في عُمان</a></li>
<li><a href="gold-bh.html">أسعار الذهب اليوم في البحرين</a></li>
<li><a href="gold-kw.html">أسعار الذهب اليوم في الكويت</a></li>
<li><a href="gold-dubai.html">أسعار الذهب اليوم في دبي</a></li>
<li><a href="gold-compare.html">مقارنة أسعار الذهب بين الدول الست</a></li>
</ul></div>
<div class="cbox"><h3>حاسبات الخليج</h3><ul>
<li><a href="calc-end-of-service.html">حاسبة نهاية الخدمة ومكافأة نهاية الخدمة</a></li>
<li><a href="calc-net-salary.html">حاسبة صافي الراتب بعد التأمينات</a></li>
<li><a href="calc-zakat.html">حاسبة الزكاة على المال والذهب</a></li>
<li><a href="calc-currency.html">محوّل العملات الخليجية</a></li>
<li><a href="section-calc.html">كل حاسبات الخليج</a></li>
</ul></div>
<div class="cbox"><h3>أخبار الدول</h3><ul>
<li><a href="saudi.html">أخبار السعودية اليوم</a></li>
<li><a href="uae.html">أخبار الإمارات اليوم</a></li>
<li><a href="qatar.html">أخبار قطر اليوم</a></li>
<li><a href="oman.html">أخبار عُمان اليوم</a></li>
<li><a href="bahrain.html">أخبار البحرين اليوم</a></li>
<li><a href="kuwait.html">أخبار الكويت اليوم</a></li>
</ul></div>
</div>
<div class="sec-title" id="app"><h2>تطبيق هلا بالخليج</h2></div>
<div class="appsec">
<img class="appicon" src="img/icon-192.png" alt="أيقونة تطبيق هلا بالخليج" width="96" height="96" loading="lazy">
<div class="apptxt">
<h3>الأخبار على شاشة جهازك، وتفتح حتى من غير إنترنت</h3>
<p>تطبيق هلا بالخليج تطبيق ويب مجاني: بيتثبت من المتصفح نفسه من غير أي ملف تنزيل، وبيفتح بأيقونة الموقع زي أي تطبيق تاني، والمقالات اللي بتحفظها بتفضل مقروءة وانت مش متصل.</p>
<p class="appnote">أندرويد في كروم: ضغطة واحدة على الزر وهتظهر نافذة التثبيت. آيفون في سفاري: من زر المشاركة اختار «إضافة إلى الشاشة الرئيسية». الشرح المصور بيظهر لوحده لو التثبيت محتاج خطوات يدوية.</p>
<p class="appbtns"><button class="appbtn" type="button" id="installbtn-home" data-install>حمّل تطبيق هلا بالخليج</button><a class="applink" href="favourites.html">المقالات المحفوظة للقراءة دون إنترنت</a></p>
</div>
</div>
{ad_slot("footer")}
</div>
"""
    # ids for nav anchors
    body = body.replace('<div class="cbox"><h3>الإمارات', '<div class="cbox" id="ae"><h3>الإمارات')
    body = body.replace('<div class="cbox"><h3>قطر', '<div class="cbox" id="qa"><h3>قطر')
    body = body.replace('<div class="cbox"><h3>عُمان', '<div class="cbox" id="om"><h3>عُمان')
    body = body.replace('<div class="cbox" id="sa"><h3>السعودية', '<div class="cbox" id="sa"><h3>السعودية')
    body = body.replace('<div class="cbox"><h3>السعودية', '<div class="cbox" id="sa"><h3>السعودية')
    top = top.replace("<body>", '<body class="gl">', 1)  # طبقة زجاجية للرئيسية فقط لحد الموافقة
    return top + body + SHELL_FOOT


COUNTRIES = {
    "sa": {
        "file": "saudi.html",
        "name": "السعودية",
        "title": "أخبار السعودية اليوم — آخر أخبار المملكة | هلا بالخليج",
        "ogtitle": "أخبار السعودية اليوم — آخر أخبار المملكة",
        "desc": "آخر أخبار السعودية اليوم من الرياض وجدة والمنطقة الشرقية: قرارات رسمية وأنظمة، اقتصاد واستثمار وطاقة، بنية تحتية وخدمات، وتعليم ومجتمع، بمصادر معلنة وتاريخ واضح لكل خبر.",
        "stand": "كل ما يخص المملكة في مكان واحد: القرارات الرسمية والأنظمة الجديدة، الاقتصاد والطاقة والاستثمار، المشروعات والبنية التحتية، والخدمات والتعليم والمجتمع. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.",
    },
    "ae": {
        "file": "uae.html",
        "name": "الإمارات",
        "title": "أخبار الإمارات اليوم — آخر أخبار أبوظبي ودبي | هلا بالخليج",
        "ogtitle": "أخبار الإمارات اليوم — آخر أخبار أبوظبي ودبي",
        "desc": "آخر أخبار الإمارات اليوم من أبوظبي ودبي والشارقة: قرارات ومراسيم اتحادية، اقتصاد وأسواق وطاقة، بنية تحتية وخدمات، وسياحة ومجتمع، بمصادر معلنة وتاريخ واضح لكل خبر.",
        "stand": "تغطية مستمرة للإمارات: المراسيم والقرارات الاتحادية والمحلية، الاقتصاد والأسواق والاستثمار، الطاقة والمياه والبنية التحتية، والسياحة والمجتمع والخدمات. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.",
    },
    "qa": {
        "file": "qatar.html",
        "name": "قطر",
        "title": "أخبار قطر اليوم — آخر أخبار الدوحة | هلا بالخليج",
        "ogtitle": "أخبار قطر اليوم — آخر أخبار الدوحة",
        "desc": "آخر أخبار قطر اليوم من الدوحة: قرارات أميرية وموازنة واقتصاد وطاقة، دبلوماسية ووساطة، بنية تحتية وخدمات ومجتمع، بمصادر معلنة وتاريخ واضح لكل خبر.",
        "stand": "أخبار قطر كما تُعلن: القرارات الأميرية والموازنة والسياسات المالية، الطاقة والاستثمار، الدبلوماسية والوساطة، والبنية التحتية والخدمات والمجتمع. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.",
    },
    "om": {
        "file": "oman.html",
        "name": "عُمان",
        "title": "أخبار عُمان اليوم — آخر أخبار مسقط وصلالة | هلا بالخليج",
        "ogtitle": "أخبار عُمان اليوم — آخر أخبار مسقط وصلالة",
        "desc": "كل ما أُعلن في عُمان اليوم في صفحة واحدة: المراسيم والقرارات الرسمية، الطاقة والموانئ والمناطق الحرة، ومشروعات رؤية 2040، بمصدرين مستقلين وتاريخ لكل خبر.",
        "stand": "تغطية عُمان يومًا بيوم: المراسيم والقرارات الرسمية، الاقتصاد والطاقة والصناعة والموانئ والمناطق الحرة، رؤية عُمان 2040 ومشروعاتها، والخدمات والتعليم والمجتمع. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.",
    },
    "bh": {
        "file": "bahrain.html",
        "name": "البحرين",
        "title": "أخبار البحرين اليوم — آخر أخبار المنامة | هلا بالخليج",
        "ogtitle": "أخبار البحرين اليوم — آخر أخبار المنامة",
        "desc": "آخر أخبار البحرين اليوم من المنامة والمحرق والرفاع: أوامر ملكية وقرارات رسمية، اقتصاد ومالية ومصارف، بنية تحتية وخدمات، ومجتمع، بمصادر معلنة وتاريخ واضح لكل خبر.",
        "stand": "تغطية البحرين كما تُعلن: الأوامر الملكية والقرارات الرسمية، الاقتصاد والمالية والمصارف، البنية التحتية والمواصلات والخدمات، والمجتمع. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.",
        "holidays": False,
        "cities": False,
    },
    "kw": {
        "file": "kuwait.html",
        "name": "الكويت",
        "title": "أخبار الكويت اليوم — آخر أخبار مدينة الكويت | هلا بالخليج",
        "ogtitle": "أخبار الكويت اليوم — آخر أخبار مدينة الكويت",
        "desc": "آخر أخبار الكويت اليوم من مدينة الكويت وحولي والفروانية والأحمدي: مراسيم وقرارات رسمية، نفط واقتصاد ومالية عامة، بنية تحتية وخدمات، ومجتمع، بمصادر معلنة وتاريخ واضح لكل خبر.",
        "stand": "تغطية الكويت يومًا بيوم: المراسيم والقرارات الرسمية ومجلس الأمة، النفط والاقتصاد والمالية العامة، البنية التحتية والخدمات، والمجتمع والتعليم. كل خبر بمصدرين مستقلين على الأقل، وباسم المصدر وتاريخ نشره.",
        "holidays": False,
        "cities": False,
    },
}
COUNTRY_ORDER = ["sa", "ae", "qa", "om", "bh", "kw"]

with open(os.path.join(HERE, "topics.json"), encoding="utf-8") as _f:
    TOPICS = json.load(_f)


def topic_url(slug):
    return f"topic-{slug}.html"


def topic_chips(a, sep=" · "):
    out = []
    for t in a.get("topics", []):
        if t in TOPICS:
            out.append(f'<a href="{topic_url(t)}">{esc(TOPICS[t]["label"])}</a>')
    return sep.join(out)


def inbody_links(a, articles, exclude, n=3):
    """روابط مقالات من نفس الدولة داخل متن الخبر — مسارات اكتشاف غير معتمدة على الرئيسية."""
    cc = a.get("country_key", "")
    if not cc:
        return []
    skip = {x["slug"] for x in exclude} | {a["slug"]}
    pool = [x for x in articles
            if x.get("country_key") == cc and x["slug"] not in skip]
    pool.sort(key=lambda x: (x.get("section_key") == a.get("section_key"), x["published"]),
              reverse=True)
    return [(x["slug"], x["title"]) for x in pool[:n]]


def related_for(a, articles, n=3):
    """أقرب المقالات: نفس الملف أولاً، ثم نفس القسم، ثم نفس الدولة."""
    scored = []
    mine = set(a.get("topics", []))
    for x in articles:
        if x["slug"] == a["slug"]:
            continue
        score = 4 * len(mine & set(x.get("topics", [])))
        if x["section_key"] == a["section_key"]:
            score += 2
        if x["country_key"] == a["country_key"]:
            score += 1
        scored.append((score, x["published"], x))
    scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
    return [t[2] for t in scored[:n]]



def country_head(key, rows):
    c = COUNTRIES[key]
    url = f"{SITE_URL}/{c['file']}"
    items = [
        {"@type": "ListItem", "position": i + 1,
         "url": f"{SITE_URL}/article-{a['slug']}.html", "name": a["title"]}
        for i, a in enumerate(rows)
    ]
    graph = [
        {
            "@type": "WebSite",
            "@id": SITE_URL + "/#website",
            "url": SITE_URL + "/",
            "name": "هلا بالخليج",
            "alternateName": "Hala Balkhaleej",
            "inLanguage": "ar",
            "publisher": {"@id": SITE_URL + "/#organization"},
        },
        ORG_NODE,
        {
            "@type": "CollectionPage",
            "@id": url + "#page",
            "url": url,
            "name": c["ogtitle"],
            "description": c["desc"],
            "inLanguage": "ar",
            "isPartOf": {"@id": SITE_URL + "/#website"},
            "publisher": {"@id": SITE_URL + "/#organization"},
            "about": {"@type": "Place", "name": c["name"]},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(items),
                "itemListElement": items,
            },
        },
    ]
    try:
        import faq as _faq
        _pairs = _faq.country(key, c["name"], rows)[1]
        if _pairs:
            graph.append(_faq.ld(url, _pairs))
    except Exception as exc:
        print("faq(country schema) skipped:", key, exc)
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph},
                         ensure_ascii=False, separators=(",", ":"))
    img = f"{SITE_URL}/favicon.png"
    return (
        f'<link rel="canonical" href="{url}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:site_name" content="هلا بالخليج">'
        f'<meta property="og:locale" content="ar_AR">'
        f'<meta property="og:url" content="{url}">'
        f'<meta property="og:title" content="{esc(c["ogtitle"])}">'
        f'<meta property="og:description" content="{esc(c["desc"])}">'
        f'<meta property="og:image" content="{img}">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{esc(c["ogtitle"])}">'
        f'<meta name="twitter:description" content="{esc(c["desc"])}">'
        f'<meta name="twitter:image" content="{img}">'
        f'<script type="application/ld+json">{ld_json}</script>'
    )


def topic_head(slug, rows):
    t = TOPICS[slug]
    url = f"{SITE_URL}/" + topic_url(slug)
    graph = [
        {
            "@type": "CollectionPage",
            "@id": url + "#page",
            "url": url,
            "name": t["label"],
            "description": t["desc"],
            "inLanguage": "ar",
            "isPartOf": {"@id": SITE_URL + "/#website"},
            "publisher": {"@id": SITE_URL + "/#organization"},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(rows),
                "itemListElement": [
                    {"@type": "ListItem", "position": i + 1,
                     "url": f'{SITE_URL}/article-{r["slug"]}.html',
                     "name": r["title"]}
                    for i, r in enumerate(rows)
                ],
            },
        }
    ]
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph},
                         ensure_ascii=False, separators=(",", ":"))
    title = esc(seo_title(f'{t["label"]} — آخر الأخبار والملفات'))
    img = f'{SITE_URL}/img/{rows[0]["slug"]}.jpg' if rows else f"{SITE_URL}/favicon.png"
    return (
        f'<link rel="canonical" href="{esc(url)}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:site_name" content="هلا بالخليج">'
        f'<meta property="og:locale" content="ar_AR">'
        f'<meta property="og:url" content="{esc(url)}">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(seo_desc(t["desc"]))}">'
        f'<meta property="og:image" content="{img}">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{esc(title)}">'
        f'<meta name="twitter:description" content="{esc(seo_desc(t["desc"]))}">'
        f'<meta name="twitter:image" content="{img}">'
        f'<script type="application/ld+json">{ld_json}</script>'
    )


def render_topic(articles, slug, breaking):
    t = TOPICS[slug]
    rows = [a for a in articles if slug in a.get("topics", [])]
    cards = []
    for a in rows:
        cards.append(f"""<a class="ncard" href="article-{a["slug"]}.html">
<img src="img/t/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="600" height="338">
<div class="nbody"><div class="chips small"><span class="chip country">{esc(a["country"])}</span><span class="chip">{esc(a["section"])}</span></div>
<h3>{esc(a["title"])}</h3><p>{esc(a["dek"])}</p>
<span class="ntime">{ar_date(a["published"])} — {ar_time(a["published"])}</span></div></a>""")

    others = "".join(
        f'<li><a href="{topic_url(k)}">{esc(TOPICS[k]["label"])}</a> <span class="ct">{len([x for x in articles if k in x.get("topics", [])])} خبرًا</span></li>'
        for k in TOPICS if k != slug and any(k in x.get("topics", []) for x in articles)
    )

    top = SHELL_TOP.format(
        title=esc(seo_title(f'{t["label"]} — آخر الأخبار والملفات', limit=65)),
        desc=esc(seo_desc(t["desc"])),
        breaking=breaking,
        extra_head=topic_head(slug, rows),
        ga_tag=GA_TAG,
    )
    top += ad_slot("leaderboard")
    body = f"""<div class="wrap">
<div class="intro"><h1>{esc(t["label"])} — آخر الأخبار والملفات</h1>
<p>{esc(t["desc"])}</p></div>
<div class="sec-title" id="news"><h2>كل أخبار الملف</h2><span class="count">{len(rows)} خبرًا</span></div>
<div class="newsgrid">{''.join(cards[:3])}{ad_slot("infeed")}{''.join(cards[3:])}</div>
<div class="sec-title" id="about"><h2>عن هذا الملف</h2></div>
<div class="cgrid"><div class="cbox"><h3>كيف نتابع {esc(t["label"])}</h3><ul>
<li>كل خبر في الملف بمصدرين مستقلين على الأقل، وأولوية للمصدر الرسمي، وتاريخ النشر ظاهر معه.</li>
<li>لا نضيف خبرًا غير مؤكد لملف ناقص؛ عدد الأخبار يزيد فقط عندما يحدث جديد موثّق.</li>
<li>الملف مفتوح ويُحدَّث كلما صدر جديد، وما يُنشر يبقى في <a href="archive.html">الأرشيف</a>.</li>
</ul></div><div class="cbox"><h3>الوصول السريع</h3><ul>
<li><a href="sections.html">كل الأقسام</a></li>
<li><a href="services.html">دليل الخدمات والصفحات المرجعية</a></li>
<li><a href="now.html">ماذا يحدث الآن</a></li>
<li><a href="archive.html">أرشيف الأخبار بالبحث</a></li>
</ul></div></div>
<div class="sec-title" id="sections"><h2>ملفات أخرى</h2></div>
<div class="cgrid"><div class="cbox"><h3>ملفات الأخبار</h3><ul>{others}</ul></div></div>
{ad_slot("footer")}
</div>
"""
    return top + body + SHELL_FOOT


def render_country(articles, key, breaking):
    c = COUNTRIES[key]
    c_key = key
    rows = [a for a in articles if a["country_key"] == key]
    cards = []
    for a in rows:
        cards.append(f"""<a class="ncard" href="article-{a["slug"]}.html">
<img src="img/t/{a["slug"]}.jpg" alt="{esc(a["image_alt"])}" loading="lazy" width="600" height="338">
<div class="nbody"><div class="chips small"><span class="chip country">{esc(a["country"])}</span><span class="chip">{esc(a["section"])}</span></div>
<h3>{esc(a["title"])}</h3><p>{esc(a["dek"])}</p>
<span class="ntime">{ar_date(a["published"])} — {ar_time(a["published"])}</span></div></a>""")

    others = "".join(
        f'<li><a href="{COUNTRIES[k]["file"]}">أخبار {COUNTRIES[k]["name"]}</a></li>'
        for k in COUNTRY_ORDER if k != key
    )
    tk = [k for k in TOPICS if any(k in a.get("topics", []) for a in rows)]
    country_topics = (
        '<p class="topics"><b>ملفات:</b> ' +
        " · ".join(f'<a href="{topic_url(k)}">{esc(TOPICS[k]["label"])}</a>' for k in tk) +
        "</p>"
    ) if tk else ""
    _serv = [f'<a href="gold-{key}.html">أسعار الذهب والعملات</a>']
    if c.get("holidays", True):
        _serv.append(f'<a href="holidays-{key}.html">المناسبات والعطلات والرواتب</a>')
    if c.get("cities", True):
        _serv.append(f'<a href="cities.html#{key}">مدن {esc(c["name"])}</a>')
    country_topics += '<p class="topics"><b>خدمات:</b> ' + " · ".join(_serv) + '</p>'
    # روابط داخلية: صفحة الذهب + الحاسبات المتاحة لهذه الدولة + دولتان مجاورتان
    _gold = f'<a href="gold-{key}.html">أسعار الذهب والعملات في {esc(c["name"])}</a>'
    _calc = f'<a href="calc-end-of-service.html">حاسبة نهاية الخدمة</a>'
    if key in ("sa", "ae", "qa", "om"):
        _calc += f' · <a href="calc-net-salary.html">حاسبة صافي الراتب</a>'
    _neigh = [k for k in COUNTRY_ORDER if k != key][:2]
    _neigh_links = " · ".join(f'<a href="{COUNTRIES[k]["file"]}">أخبار {esc(COUNTRIES[k]["name"])}</a>' for k in _neigh)
    country_topics += (f'<p class="topics"><b>اقرأ أيضًا:</b> {_gold} · {_calc} · {_neigh_links}</p>') 

    _ch = country_head(key, rows)
    if len(rows) < 5:
        # صفحة دولة بأقل من 5 أخبار موثّقة: تبقى متاحة للقارئ لكن خارج الفهرس
        _ch += '<meta name="robots" content="noindex, follow">'
    top = SHELL_TOP.format(
        title=c["title"],
        desc=c["desc"],
        breaking=breaking,
        extra_head=_ch,
        ga_tag=GA_TAG,
    )
    top += ad_slot("leaderboard")
    try:
        import faq as _faq
        faq_html = _faq.country(key, c["name"], rows)[0]
    except Exception as exc:
        print("faq(country html) skipped:", key, exc)
        faq_html = ""
    body = f"""<div class="wrap">
<div class="intro"><h1>أخبار {esc(c["name"])} اليوم</h1>
<p>{esc(c["stand"])}</p>{country_topics}
<p class="astro-line"><a href="services.html#{key}">صفحات دليل الخدمات عن {esc(c["name"])}</a></p></div>
<div class="sec-title" id="news"><h2>آخر أخبار {esc(c["name"])}</h2><span class="count">{len(rows)} خبرًا</span></div>
<div class="newsgrid">{''.join(cards[:3])}{ad_slot("infeed")}{''.join(cards[3:])}</div>
<div class="sec-title" id="sections"><h2>بقية الدول</h2></div>
<div class="cgrid"><div class="cbox"><h3>تغطية بقية الدول</h3><ul>{others}</ul></div></div>
{faq_html}
{cities_line(c_key)}
{ad_slot("footer")}
</div>
"""
    return top + body + SHELL_FOOT


def cities_line(key):
    """سطر روابط لمدن الدولة من cities.json — يربط صفحات الدول بالمدن."""
    import json as _json
    path = os.path.join(HERE, "cities.json")
    try:
        data = _json.load(open(path, encoding="utf-8"))
    except Exception:
        return ""
    rows = [c for c in data if c.get("country") == key]
    if not rows:
        return ""
    links = " · ".join(f'<a href="city-{esc(c["slug"])}.html">{esc(c["name"])}</a>' for c in rows)
    return f'<p class="astro-line"><b>مدن {esc(COUNTRIES[key]["name"])}:</b> {links}</p>'


TAG_OVERRIDE_PAGES = set()


def normalize_seo():
    """تمريرة أخيرة على كل صفحات HTML: تضبط وسم العنوان والوصف والميتاداتا
    المشتركة وJSON-LD بدون أي تغيير في الشكل أو المحتوى الظاهر."""
    import glob
    import re as _re

    brand_h1 = ('<h1><a href="index.html">هلا بالخليج</a></h1>')
    brand_div = ('<div class="brandname"><a href="index.html">هلا بالخليج</a></div>')

    def _trim(text, limit):
        return _clean_cut(text, limit)

    fixed = 0
    for path in sorted(glob.glob(os.path.join(HERE, "*.html"))):
        html = open(path, encoding="utf-8").read()
        orig = html

        # 1) اسم الموقع في الهيدر: مش H1 (H1 واحد لكل صفحة)
        if brand_h1 in html:
            html = html.replace(brand_h1, brand_div)

        skip_tags = os.path.basename(path) in TAG_OVERRIDE_PAGES
        # صفحات قائمة تغيير العناوين (17 ديسمبر): عنوانها نهائي ولا يُقص
        try:
            import seo_overrides as _so
            _seo_key = os.path.basename(path)[:-5]
            if _so.has(_seo_key):
                skip_tags = True
        except Exception:
            pass

        # 2) وسم العنوان: قص عند 65 حرفًا (يُستثنى ما له تجاوز صريح في articles.json)
        m = None if skip_tags else _re.search(r"<title>(.*?)</title>", html, _re.S)
        if m:
            cur = m.group(1).strip()
            new = cur
            if len(cur) > 65:
                if " — هلا بالخليج" in cur:
                    body, _, _b = cur.rpartition(" — هلا بالخليج")
                    new = _trim(body, 65 - len(" — هلا بالخليج")) + " — هلا بالخليج"
                else:
                    new = _trim(cur, 65)
            if new != cur:
                html = html[:m.start(1)] + esc(new) + html[m.end(1):]

        # 3) وصف الميتا: قص عند 158 حرفًا (وصف الصفحة الظاهر لا يتغير)
        def _fix_desc(mo):
            val = mo.group(2)
            new = _trim(val, 158)
            return mo.group(1) + esc(new) + mo.group(3)

        if not skip_tags:
            html = _re.sub(r'(<meta name="description" content=")(.*?)(">)', _fix_desc, html, flags=_re.S)
            html = _re.sub(r'(<meta property="og:description" content=")(.*?)(">)', _fix_desc, html, flags=_re.S)
            html = _re.sub(r'(<meta name="twitter:description" content=")(.*?)(">)', _fix_desc, html, flags=_re.S)

        # 4) وسم العنوان وOG الناقصان في الصفحات الثابتة + JSON-LD
        title_m = _re.search(r"<title>(.*?)</title>", html, _re.S)
        desc_m = _re.search(r'<meta name="description" content="(.*?)"', html, _re.S)
        canon_m = _re.search(r'<link rel="canonical" href="(.*?)"', html, _re.S)
        page_title = title_m.group(1).strip() if title_m else SITE_NAME
        page_desc = desc_m.group(1).strip() if desc_m else HOME_DESC
        page_url = canon_m.group(1).strip() if canon_m else SITE_URL + "/"

        add = []
        if 'property="og:type"' not in html:
            add.append('<meta property="og:type" content="website">')
        if 'property="og:site_name"' not in html:
            add.append(f'<meta property="og:site_name" content="{esc(SITE_NAME)}">')
        if 'property="og:locale"' not in html:
            add.append('<meta property="og:locale" content="ar_AR">')
        if 'property="og:url"' not in html:
            add.append(f'<meta property="og:url" content="{esc(page_url)}">')
        if 'property="og:title"' not in html:
            add.append(f'<meta property="og:title" content="{esc(page_title)}">')
        if 'property="og:description"' not in html:
            add.append(f'<meta property="og:description" content="{esc(page_desc)}">')
        if 'name="twitter:card"' not in html:
            add.append('<meta name="twitter:card" content="summary_large_image">')
        if 'name="twitter:title"' not in html:
            add.append(f'<meta name="twitter:title" content="{esc(page_title)}">')
        if 'name="twitter:description"' not in html:
            add.append(f'<meta name="twitter:description" content="{esc(page_desc)}">')
        if 'application/ld+json' not in html:
            ld = {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "@id": page_url + "#webpage",
                "url": page_url,
                "name": page_title,
                "description": page_desc,
                "inLanguage": "ar",
                "isPartOf": {"@id": SITE_URL + "/#website"},
                "publisher": {"@id": SITE_URL + "/#organization"},
            }
            add.append('<script type="application/ld+json">'
                       + json.dumps(ld, ensure_ascii=False, separators=(",", ":"))
                       + "</script>")
        if add:
            html = html.replace("</head>", "".join(add) + "</head>", 1)

        if html != orig:
            open(path, "w", encoding="utf-8").write(html)
            fixed += 1
    print(f"seo normalization touched {fixed} pages")


def main():
    with open(os.path.join(HERE, "articles.json"), encoding="utf-8") as f:
        articles = json.load(f)
    articles.sort(key=lambda a: a["published"], reverse=True)
    # بوابات النشر: المقال الجديد لا يُبنى إلا إذا اجتاز الفحوص (gates.py)
    import gates as _gates
    articles, _blocked = _gates.filter_articles(articles)
    if not articles:
        raise SystemExit("بوابات النشر رفضت كل المقالات — لا بناء")
    os.makedirs(IMG_DIR, exist_ok=True)
    import thumbs as _thumbs

    latest = articles[0]
    breaking = f'<a href="article-{latest["slug"]}.html">{esc(latest["title"])}</a>'
    ref_pages = load_ref_pages()

    for a in articles:
        if a.get("photo"):
            build_photo_image(a, os.path.join(IMG_DIR, a["slug"] + ".jpg"))
        else:
            build_image(a, os.path.join(IMG_DIR, a["slug"] + ".jpg"))
        related = related_for(a, articles)
        a["_inbody"] = inbody_links(a, articles, related)
        with open(os.path.join(HERE, f'article-{a["slug"]}.html'), "w", encoding="utf-8") as f:
            f.write(render_article(a, breaking, related, ref_pages))

    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_home(articles, breaking))

    for key in COUNTRY_ORDER:
        with open(os.path.join(HERE, COUNTRIES[key]["file"]), "w", encoding="utf-8") as f:
            f.write(render_country(articles, key, breaking))

    topic_slugs = [k for k in TOPICS if any(k in a.get("topics", []) for a in articles)]
    for k in topic_slugs:
        with open(os.path.join(HERE, topic_url(k)), "w", encoding="utf-8") as f:
            f.write(render_topic(articles, k, breaking))

    import astro as _astro
    import markets as _markets
    import holidays as _holidays
    astro_pages = _astro.build(articles, breaking)
    astro_pages += _markets.build(breaking)
    astro_pages += _holidays.build(breaking)
    import extras as _extras
    astro_pages += _extras.build(articles, breaking)
    import corrections as _corr
    astro_pages += _corr.build(breaking)
    import cities as _cities
    astro_pages += _cities.build(articles, breaking)
    import sections as _sections
    astro_pages += _sections.build(articles, breaking, ref_pages)
    import mapgulf as _map
    astro_pages += _map.build(articles, breaking)
    import weekly as _weekly
    astro_pages += _weekly.build(articles, breaking)
    import calc as _calc
    astro_pages += _calc.build(articles, breaking, ref_pages)
    import feat as _feat
    astro_pages += _feat.build(articles, breaking)
    import encyclopedia as _enc
    astro_pages += _enc.build(articles, breaking)
    _enc.build_feed(articles)

    # PWA: أيقونات + شاشات افتتاحية + مانيفست + service worker + صفحة عدم الاتصال
    try:
        _ver = _pwa.build()
        top = SHELL_TOP.format(title="أنت غير متصل بالإنترنت | هلا بالخليج",
                               desc="صفحة بديلة تظهر عند انقطاع الإنترنت: المقالات المحفوظة والصفحات التي زرتها تفتح من غير شبكة.",
                               breaking=breaking,
                               extra_head=('<link rel="canonical" href="' + SITE_URL + '/offline.html">'
                                           '<meta name="robots" content="noindex, follow">'),
                               ga_tag=GA_TAG)
        with open(os.path.join(HERE, "offline.html"), "w", encoding="utf-8") as f:
            f.write(top + '<div class="wrap">' + _pwa.OFFLINE_BODY + "</div>" + SHELL_FOOT)
        print("pwa", _ver)
    except Exception as _e:
        print("pwa FAILED", _e)

    # صفحة 404: GitHub Pages بيقدّم 404.html تلقائيًا لأي مسار غير موجود
    _nf = (
        '<div class="wrap"><div class="cbox" style="max-width:720px;margin:28px auto">'
        '<h1 style="margin:0 0 10px">الصفحة غير موجودة</h1>'
        '<p style="margin:0 0 14px">الرابط اللي فتحته مش موجود أو اتغيّر. '
        'تقدر ترجع للصفحة الرئيسية أو تدخل على القسم اللي بتدور عليه من الروابط اللي تحت.</p>'
        '<p style="margin:0 0 18px"><a class="btn" href="index.html" '
        'style="display:inline-block;padding:12px 18px;border-radius:999px;'
        'background:#c8a13a;color:#111;font-weight:700;text-decoration:none">الصفحة الرئيسية</a></p>'
        '<h4 style="margin:0 0 8px">الأقسام</h4>'
        '<ul style="line-height:2;margin:0 0 16px">'
        '<li><a href="saudi.html">السعودية</a></li>'
        '<li><a href="uae.html">الإمارات</a></li>'
        '<li><a href="qatar.html">قطر</a></li>'
        '<li><a href="oman.html">عُمان</a></li>'
        '<li><a href="bahrain.html">البحرين</a></li>'
        '<li><a href="kuwait.html">الكويت</a></li>'
        '</ul>'
        '<h4 style="margin:0 0 8px">روابط سريعة</h4>'
        '<ul style="line-height:2;margin:0">'
        '<li><a href="archive.html">أرشيف الأخبار</a></li>'
        '<li><a href="search.html">ابحث في الموقع</a></li>'
        '<li><a href="gold-sa.html">الذهب والعملات</a></li>'
        '<li><a href="sections.html">كل الأقسام</a></li>'
        '<li><a href="contact.html">اتصل بنا</a></li>'
        '</ul></div></div>'
    )
    _top404 = SHELL_TOP.format(
        title="الصفحة غير موجودة | هلا بالخليج",
        desc="الصفحة المطلوبة غير موجودة على هلا بالخليج. روابط الأقسام والصفحة الرئيسية من هنا.",
        breaking=breaking,
        extra_head='<meta name="robots" content="noindex, follow">',
        ga_tag=GA_TAG,
    )
    with open(os.path.join(HERE, "404.html"), "w", encoding="utf-8") as f:
        f.write(_top404 + _nf + SHELL_FOOT)
    print("built 404.html")

    # noindex, follow للأرشيف وصفحات حظك اليوم السابقة (قرار محمود 18 ديسمبر 2026).
    # الصفحات تفضل حية بنفس الروابط؛ الوسم يمنع فهرستها فقط. صفحة اليوم لا تُوسم.
    import glob as _glob
    from zoneinfo import ZoneInfo as _ZI
    _today_page = "horoscope-%s.html" % datetime.now(_ZI("Africa/Cairo")).date().isoformat()
    _stamp = '<meta name="robots" content="noindex, follow">'
    _stamped = []
    for _f in sorted(_glob.glob(os.path.join(HERE, "archive*.html"))) + \
            sorted(_glob.glob(os.path.join(HERE, "horoscope-*.html"))):
        _b = os.path.basename(_f)
        if _b == _today_page:
            continue
        _t = open(_f, encoding="utf-8").read()
        if _stamp in _t or "</head>" not in _t:
            continue
        open(_f, "w", encoding="utf-8").write(_t.replace("</head>", _stamp + "</head>", 1))
        _stamped.append(_b)
    print("noindex stamped: %d pages" % len(_stamped))

    # الصفحات المرجعية الدائمة (صنف مستقل عن الأخبار)
    # الصفحات المرجعية شرط للبناء: أي فشل هنا يوقف البناء ولا يُنشر موقع ناقص الدليل.
    import reference as _ref
    _refpages = _ref.render_all(SHELL_TOP, SHELL_FOOT, esc, SITE_URL, breaking, articles)

    # sitemap
    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/{p}" for p in STATIC_PAGES]
    for _k in COUNTRY_ORDER:
        _cf = COUNTRIES[_k]["file"]
        try:
            if 'content="noindex' in open(os.path.join(HERE, _cf), encoding="utf-8").read():
                continue
        except Exception:
            pass
        urls.append(f"{SITE_URL}/{_cf}")
    urls += [f'{SITE_URL}/article-{a["slug"]}.html' for a in articles]
    urls += [f"{SITE_URL}/" + topic_url(k) for k in topic_slugs]
    urls += [f'{SITE_URL}/ref-{p["slug"]}.html' for p in (_refpages or [])]
    if _refpages:
        urls.append(f"{SITE_URL}/services.html")
    # صفحات معلّمة noindex ما تدخلش الـsitemap (تعارض بيظهر في Search Console كخطأ)
    _noindex = set()
    for _p in astro_pages:
        try:
            if 'content="noindex' in open(os.path.join(HERE, _p), encoding="utf-8").read():
                _noindex.add(_p)
        except Exception:
            pass
    urls += [f"{SITE_URL}/{p}" for p in astro_pages if p not in _noindex]
    # صفحات داخلية بلا قيمة في البحث (البحث والمفضلة): تفضل حية ومتاحة،
    # لكن ما تنعرضش في خرائط الموقع
    _out_of_sitemap = {f"{SITE_URL}/search.html", f"{SITE_URL}/favourites.html"}
    # صفحات العناصر الأربع: محتواها داخل compatibility.html وcanonical بتاعها يشير إليه،
    # فتُخرج من الخريطة (قرار محمود 18 ديسمبر) وتبقى حية 200 بنفس الروابط.
    _out_of_sitemap |= {f"{SITE_URL}/element-{_e['slug']}.html" for _e in _astro.ELEMENTS}
    seen = set()
    uniq = []
    for u in urls:
        if u in seen or u in _out_of_sitemap:
            continue
        seen.add(u)
        uniq.append(u)
    today = datetime.now().strftime("%Y-%m-%d")
    # lastmod لا يتغيّر إلا لو محتوى الصفحة اتغيّر فعلًا.
    # المقالات: تاريخ التحديث المسجّل في المقال. الصفحات المرجعية: آخر تحقق.
    # الباقي: بصمة محتوى الملف، ولو البصمة زي ما هي يفضل التاريخ القديم.
    _lm = {f'{SITE_URL}/article-{a["slug"]}.html': (a.get("updated") or a.get("published") or today)[:10]
           for a in articles}
    for _p in (_refpages or []):
        _lm[f'{SITE_URL}/ref-{_p["slug"]}.html'] = (_p.get("last_checked") or today)[:10]
    # صفحات البلد والملف والمدينة: تاريخ آخر خبر يدخل في الصفحة، لا تاريخ البناء.
    def _max_upd(items):
        ds = [(x.get("updated") or x.get("published") or "")[:10] for x in items]
        ds = [d for d in ds if d]
        return max(ds) if ds else None
    for _k in COUNTRY_ORDER:
        _d = _max_upd([a for a in articles if a.get("country_key") == _k])
        if _d:
            _lm[f'{SITE_URL}/{COUNTRIES[_k]["file"]}'] = _d
    for _k in topic_slugs:
        _d = _max_upd([a for a in articles if _k in (a.get("topics") or [])])
        if _d:
            _lm[f'{SITE_URL}/' + topic_url(_k)] = _d
    try:
        import cities as _cities
        for _c in getattr(_cities, "CITIES", []):
            _d = _max_upd([a for a in articles if a.get("country_key") == _c[2]])
            if _d:
                _lm[f'{SITE_URL}/city-{_c[0]}.html'] = _d
    except Exception:
        pass
    # صفحات الأبراج والعناصر: تاريخ محتوى ملف الفلك، لا يوم إعادة التوليد.
    try:
        import datetime as _dt
        _astro_stamp = _dt.datetime.fromtimestamp(
            os.path.getmtime(os.path.join(HERE, "astro.json"))).strftime("%Y-%m-%d")
    except Exception:
        _astro_stamp = None
    if _astro_stamp:
        for _p in astro_pages:
            if _p.startswith(("burj-", "element-")):
                _lm[f"{SITE_URL}/{_p}"] = _astro_stamp
    if _refpages:
        _lm[f"{SITE_URL}/services.html"] = max((_p.get("last_checked") or today)[:10] for _p in _refpages)

    import hashlib
    _stamp_path = os.path.join(WORK_DOCS, "sitemap_lastmod.json")
    try:
        _stamp = json.load(open(_stamp_path, encoding="utf-8"))
    except Exception:
        _stamp = {}
    def _hash_file(rel):
        try:
            with open(os.path.join(HERE, rel), "rb") as fh:
                return hashlib.md5(fh.read()).hexdigest()
        except Exception:
            return ""
    _new_stamp = {}
    for u in uniq:
        if u in _lm:
            _new_stamp[u] = {"d": _lm[u], "h": ""}
            continue
        rel = u[len(SITE_URL) + 1:] or "index.html"
        h = _hash_file(rel)
        prev = _stamp.get(u) or {}
        if h and prev.get("h") == h and prev.get("d"):
            d = prev["d"]
        else:
            d = today
        _lm[u] = d
        _new_stamp[u] = {"d": d, "h": h}
    try:
        os.makedirs(WORK_DOCS, exist_ok=True)
        json.dump(_new_stamp, open(_stamp_path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=0, sort_keys=True)
    except Exception as _e:
        print("تعذّر حفظ سجل lastmod:", _e)

    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in uniq:
        sm.append(f"<url><loc>{u}</loc><lastmod>{_lm.get(u, today)}</lastmod></url>")
    sm.append("</urlset>")
    with open(os.path.join(HERE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm))

    # خريطة أخبار Google News: تُولَّد من نفس بيانات المقالات، آخر ٤٨ ساعة فقط،
    # وتُعاد كتابتها مع كل بناء حتى لا تبقى فيها مقالات قديمة.
    try:
        from datetime import datetime as _dtm, timedelta as _td, timezone as _tz
        _cut = _dtm.now(_tz.utc) - _td(hours=48)
        def _pdt(a):
            s = a.get("published") or a.get("updated") or ""
            try:
                return _dtm.fromisoformat(s)
            except Exception:
                return None
        _recent = []
        for a in articles:
            d = _pdt(a)
            if d is None:
                continue
            if d.tzinfo is None:
                d = d.replace(tzinfo=_tz.utc)
            if d >= _cut:
                _recent.append((d, a))
        _recent.sort(key=lambda x: x[0], reverse=True)
        _recent = _recent[:1000]
        ns = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
              'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
        for d, a in _recent:
            ns.append(
                "<url><loc>%s/article-%s.html</loc><news:news>"
                "<news:publication><news:name>هلا بالخليج</news:name>"
                "<news:language>ar</news:language></news:publication>"
                "<news:publication_date>%s</news:publication_date>"
                "<news:title>%s</news:title></news:news></url>"
                % (SITE_URL, a["slug"], d.astimezone(_tz.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   a["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")))
        ns.append("</urlset>")
        with open(os.path.join(HERE, "news-sitemap.xml"), "w", encoding="utf-8") as f:
            f.write("\n".join(ns))
        print("news-sitemap: %d مقالًا في آخر ٤٨ ساعة" % len(_recent))
    except Exception as _e:
        print("تعذّر توليد news-sitemap:", _e)

    # خرائط الموقع: ملف واحد مسطّح /sitemap.xml فقط (لا فهرس ولا ملف تجريبي)

    # news-sitemap.xml أُزيل بقرار المالك: خريطة واحدة فقط (sitemap.xml).
    # يعود الملف يوم يُسجَّل الموقع في Google News.

    # الصور المصغّرة تتولد بعد تركيب صور المقالات، وإلا المقال الجديد يطلع بلا صورة في القوائم
    _thumbs.build_all()
    TAG_OVERRIDE_PAGES.clear()
    for _a in articles:
        if (_a.get("seo_title") or _a.get("seo_desc")):
            TAG_OVERRIDE_PAGES.add(f'article-{_a["slug"]}.html')
    # الصفحات المرجعية: عنوانها يُستخدم كما هو (لا قص على 65 حرفًا)
    try:
        import reference as _ref
        for _p in _ref.load_pages():
            TAG_OVERRIDE_PAGES.add(f'ref-{_p["slug"]}.html')
    except Exception:
        pass
    normalize_seo()
    print(f"built {len(articles)} articles, sitemap {len(uniq)} urls")


if __name__ == "__main__":
    main()
