# -*- coding: utf-8 -*-
"""صفحة تصحيح الأخطاء: سجل كل تعديل جوهري على خبر منشور."""
import json, os
from datetime import datetime
from zoneinfo import ZoneInfo

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")
AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
        "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def load():
    p = os.path.join(HERE, "corrections.json")
    if not os.path.exists(p):
        return []
    return json.load(open(p, encoding="utf-8")).get("entries", [])


def ar_date(iso):
    dt = datetime.strptime(iso[:10], "%Y-%m-%d")
    return f"{dt.day} {AR_M[dt.month - 1]} {dt.year}"


def build(breaking=""):
    rows = ""
    for e in sorted(load(), key=lambda x: x["date"], reverse=True):
        rows += (f'<tr><td>{esc(ar_date(e["date"]))}</td>'
                 f'<td><a href="article-{esc(e["slug"])}.html">{esc(e["title"])}</a></td>'
                 f'<td>{esc(e["what"])}</td><td>{esc(e["reason"])}</td></tr>')
    if not rows:
        rows = ('<tr><td colspan="4">لا توجد تصحيحات مسجلة حتى الآن. '
                'أي تصحيح مستقبلي يُسجل هنا بتاريخه وسببه.</td></tr>')
    body = f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>تصحيح الأخطاء</span></p>
<h1 class="astro-h1">تصحيح الأخطاء والتحديثات</h1>
<p class="astro-lead">كل تصحيح أو تعديل جوهري على خبر منشور يُسجل في هذه الصفحة بتاريخه وسببه، ويبقى ظاهرًا. الخبر لا يُحذف، والتعديل لا يُخفى.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>التاريخ</th><th>الخبر</th><th>ما تغيّر</th><th>السبب</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>سياستنا في التصحيح</h2>
<ul class="ticks">
<li>الخطأ في رقم أو اسم أو تصريح يُصحح فور التحقق، ويُسجل هنا بالتاريخ.</li>
<li>الخبر الذي يتغير فيه مضمون جوهري يُحدَّث ويُكتب في أعلاه «آخر تحديث» بالتاريخ والوقت.</li>
<li>لا نحذف خبرًا منشورًا. إن ثبت بطلانه، يُصحح أو يُنبَّه عليه في مكانه مع ذكر السبب.</li>
<li>التصحيح لا يغيّر المصدر ولا يضيف معلومة لم ترد فيه.</li>
</ul>
<h2>كيف تبلّغنا عن خطأ</h2>
<ul class="ticks">
<li>أرسل رابط الخبر نفسه، والجملة أو الرقم الذي تراه غير دقيق، والمصدر الصحيح إن كان لديك.</li>
<li>البريد: <a href="mailto:halabalkhaleej@proton.me">halabalkhaleej@proton.me</a>، وما نستقبله بالتفصيل في <a href="contact.html">اتصل بنا</a>.</li>
<li>التصحيح يُسجل هنا بتاريخه ويبقى ظاهرًا حتى بعد تعديل الخبر، ولا يُحذف من السجل.</li>
</ul>
<h2>ما لا يُعد تصحيحًا</h2>
<p>تغيير رأي أو إضافة تفسير لا يرد في المصدر ليس تصحيحًا، ولا يُعدَّل الخبر بسببه. وإذا كان الاعتراض على معلومة وردت في المصدر الرسمي نفسه، فالتصحيح يأتي من الجهة المصدر، ونحن ننقل ما تنشره ونذكر تاريخه.</p>
<p class="astro-line">آخر تحديث لهذه الصفحة: {esc(ar_date(datetime.now(TZ).date().isoformat()))}.</p>'''
    url = f"{SITE}/corrections.html"
    title = "تصحيح الأخطاء والتحديثات | هلا بالخليج"
    desc = ("سجل تصحيحات هلا بالخليج: كل تعديل جوهري على خبر منشور بتاريخه وسببه، "
            "وكيف تبلّغ عن خطأ في خبر أو رقم أو اسم لنراجعه ونصححه وننشر التصحيح.")
    extra = (f'<link rel="canonical" href="{esc(url)}">'
             f'<meta property="og:type" content="website">'
             f'<meta property="og:site_name" content="هلا بالخليج">'
             f'<meta property="og:locale" content="ar_AR">'
             f'<meta property="og:url" content="{esc(url)}">'
             f'<meta property="og:title" content="{esc(title)}">'
             f'<meta property="og:description" content="{esc(desc)}">'
             f'<meta property="og:image" content="{SITE}/favicon.png">'
             f'<meta name="twitter:card" content="summary_large_image">')
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking,
                             extra_head=extra, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    with open(os.path.join(HERE, "corrections.html"), "w", encoding="utf-8") as f:
        f.write(top + '<div class="wrap">' + body + "</div>" + B.SHELL_FOOT)
    return ["corrections.html"]
