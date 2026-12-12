# -*- coding: utf-8 -*-
"""صفحات الخصائص: البحث داخل الموقع، المفضلة، مقارنة الذهب والعملات، دليلك اليوم، موسوعة الخليج."""
import json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
esc = B.esc
SITE = B.SITE_URL
TZ = ZoneInfo("Africa/Cairo")


def head(title, desc, url, ld_type="WebPage", extra_ld=None, date_modified=None):
    ld = {"@context": "https://schema.org", "@type": ld_type, "@id": url + "#page", "url": url,
          "name": title, "description": desc, "inLanguage": "ar",
          "isPartOf": {"@id": SITE + "/#website"}, "publisher": {"@id": SITE + "/#organization"}}
    if date_modified:
        ld["dateModified"] = date_modified
    out = (f'<link rel="canonical" href="{esc(url)}">'
           f'<meta property="og:type" content="website"><meta property="og:site_name" content="هلا بالخليج">'
           f'<meta property="og:locale" content="ar_AR"><meta property="og:url" content="{esc(url)}">'
           f'<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">'
           f'<meta property="og:image" content="{SITE}/favicon.png">'
           f'<meta name="twitter:card" content="summary_large_image">'
           f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(",", ":"))}</script>')
    if extra_ld:
        out += f'<script type="application/ld+json">{json.dumps(extra_ld, ensure_ascii=False, separators=(",", ":"))}</script>'
    return out


def write_page(name, title, desc, body, breaking, extra_head=None, ld_type="WebPage", extra_ld=None,
               date_modified=None):
    url = f"{SITE}/{name}"
    eh = head(title, desc, url, ld_type, extra_ld, date_modified) + (extra_head or "")
    top = B.SHELL_TOP.format(title=title, desc=desc, breaking=breaking, extra_head=eh, ga_tag=B.GA_TAG)
    top += B.ad_slot("leaderboard")
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
        f.write(top + '<div class="wrap">' + body + "</div>" + B.SHELL_FOOT)
    return name


# ---------------------------------------------------------------- فهرس البحث
def build_index():
    """يقرأ كل صفحات الموقع المبنية ويستخرج عنوانها ووصفها لملف بحث واحد."""
    rows = []
    skip = {"search.html", "favourites.html"}
    for fn in sorted(os.listdir(HERE)):
        if not fn.endswith(".html") or fn in skip:
            continue
        try:
            h = open(os.path.join(HERE, fn), encoding="utf-8").read()
        except Exception:
            continue
        t = re.search(r"<title>(.*?)</title>", h, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', h, re.S)
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
        if not t:
            continue
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t.group(1))).strip()
        desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", d.group(1))).strip() if d else ""
        head1 = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else ""
        kind = "article" if fn.startswith("article-") else ("city" if fn.startswith("city-") else "page")
        cc = ""
        m2 = re.match(r"article-(sa|ae|qa|om|bh|kw|gcc)-", fn)
        if m2:
            cc = m2.group(1)
        rows.append({"u": fn, "t": title, "h": head1, "d": desc[:220], "k": kind, "c": cc})
    with open(os.path.join(HERE, "search-index.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))
    return rows


SEARCH_JS = """<script>
(function(){
  var box=document.getElementById('q'), out=document.getElementById('results'), cnt=document.getElementById('rcount');
  var data=null, kind='all', country='all';
  var qp=new URLSearchParams(location.search).get('q'); if(qp){box.value=qp;}
  fetch('search-index.json').then(function(r){return r.json();}).then(function(d){data=d; render();});
  function norm(s){return (s||'').toLowerCase().replace(/[\\u064B-\\u065F\\u0670]/g,'').replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه');}
  function render(){
    if(!data) return;
    var q=norm(box.value.trim()), rows=data;
    if(kind!=='all') rows=rows.filter(function(r){return r.k===kind;});
    if(country!=='all') rows=rows.filter(function(r){return r.c===country;});
    if(q){ rows=rows.map(function(r){
        var s=norm(r.t+' '+r.h+' '+r.d), i=s.indexOf(q);
        return {r:r, score: i<0?-1:(r.t&&norm(r.t).indexOf(q)===0?100:(i<0?0:50-i/50))};
      }).filter(function(x){return x.score>=0;}).sort(function(a,b){return b.score-a.score;}).map(function(x){return x.r;});
    }
    var total=rows.length;
    rows=rows.slice(0,60);
    cnt.textContent=total;
    out.innerHTML=rows.map(function(r){
      return '<a class="ncard plain" href="'+r.u+'"><div class="nbody"><h3>'+r.t.replace(/ \\| هلا بالخليج$/,'')+'</h3><p>'+(r.d||'')+'</p><span class="ntime">'+r.u+'</span></div></a>';
    }).join('') || '<p class="astro-line">لا توجد نتائج مطابقة. جرّب كلمة أخرى.</p>';
  }
  box.addEventListener('input', render);
  document.querySelectorAll('#kinds .sw').forEach(function(b){
    b.addEventListener('click',function(e){
      e.preventDefault();
      document.querySelectorAll('#kinds .sw').forEach(function(x){x.classList.remove('on');});
      b.classList.add('on'); kind=b.getAttribute('data-k'); render();
    });
  });
  document.querySelectorAll('#countries .sw').forEach(function(b){
    b.addEventListener('click',function(e){
      e.preventDefault();
      document.querySelectorAll('#countries .sw').forEach(function(x){x.classList.remove('on');});
      b.classList.add('on'); country=b.getAttribute('data-c'); render();
    });
  });
})();
</script>"""


def search_body(rows):
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>بحث</span></p>
<h1 class="astro-h1">البحث في الموقع</h1>
<p class="astro-lead">اكتب كلمة أو اسم مدينة أو موضوع، والبحث يشمل كل صفحات الموقع: الأخبار، المدن، الذهب والعملات، العطلات، الفلك والأبراج، والأقسام. البحث يعمل داخل متصفحك بدون أي خدمة خارجية.</p>
<div class="searchbox"><input id="q" type="search" placeholder="ابحث… مثال: الرياض، الذهب، عطلات، هرمز" autocomplete="off" aria-label="بحث في الموقع"></div>
<div class="switchbar" id="kinds"><a class="sw on" href="#" data-k="all">الكل</a><a class="sw" href="#" data-k="article">أخبار</a><a class="sw" href="#" data-k="city">مدن</a><a class="sw" href="#" data-k="page">صفحات</a></div>
<div class="switchbar" id="countries"><a class="sw on" href="#" data-c="all">كل الدول</a><a class="sw" href="#" data-c="sa">السعودية</a><a class="sw" href="#" data-c="ae">الإمارات</a><a class="sw" href="#" data-c="qa">قطر</a><a class="sw" href="#" data-c="om">عُمان</a><a class="sw" href="#" data-c="bh">البحرين</a><a class="sw" href="#" data-c="kw">الكويت</a><a class="sw" href="#" data-c="gcc">الخليج</a></div>
<div class="sec-title"><h2>النتائج</h2><span class="count" id="rcount">{len(rows)}</span></div>
<div class="newsgrid" id="results"></div>
{SEARCH_JS}'''


# ---------------------------------------------------------------- المفضلة
FAV_JS = """<script>
(function(){
  var KEY='hala_favs';
  function get(){try{return JSON.parse(localStorage.getItem(KEY)||'[]');}catch(e){return [];}}
  function set(v){localStorage.setItem(KEY, JSON.stringify(v));}
  var btn=document.getElementById('favbtn');
  if(btn){
    var url=btn.getAttribute('data-u'), title=btn.getAttribute('data-t');
    function paint(){
      var on=get().some(function(x){return x.u===url;});
      btn.textContent=on?'★ محفوظ في المفضلة':'☆ أضف إلى المفضلة';
      btn.classList.toggle('on',on);
    }
    btn.addEventListener('click',function(){
      var v=get(), i=-1;
      v.forEach(function(x,k){if(x.u===url) i=k;});
      if(i>=0){v.splice(i,1);} else {v.unshift({u:url,t:title,d:new Date().toISOString().slice(0,10)});}
      set(v); paint();
    });
    paint();
  }
  var list=document.getElementById('favlist');
  if(list){
    function render(){
      var v=get();
      document.getElementById('favcount').textContent=v.length;
      list.innerHTML=v.length?v.map(function(x){
        return '<li><a href="'+x.u+'">'+x.t+'</a> <span class="srcdate">حُفظ في '+x.d+'</span> <a href="#" class="favdel" data-u="'+x.u+'">حذف</a></li>';
      }).join(''):'<li>لا توجد مقالات محفوظة بعد. افتح أي خبر واضغط «أضف إلى المفضلة».</li>';
      list.querySelectorAll('.favdel').forEach(function(a){
        a.addEventListener('click',function(e){
          e.preventDefault();
          var u=a.getAttribute('data-u');
          set(get().filter(function(x){return x.u!==u;}));
          render();
        });
      });
    }
    render();
  }
})();
</script>"""


def fav_body():
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>المفضلة</span></p>
<h1 class="astro-h1">مقالاتي المحفوظة</h1>
<p class="astro-lead">المفضلة محفوظة في متصفحك أنت فقط، على هذا الجهاز. لا نرسلها إلى أي خادم ولا نعرف ما تحفظه، ولو مسحت بيانات المتصفح تمسح معها.</p>
<div class="sec-title"><h2>المحفوظات</h2><span class="count" id="favcount">0</span></div>
<div class="cgrid"><div class="cbox"><ul id="favlist"><li>…</li></ul></div></div>
<div class="sec-title"><h2>محفوظ للقراءة دون إنترنت</h2></div>
<div class="cgrid"><div class="cbox"><ul id="offlinelist"><li class="pwa-empty">…</li></ul></div></div>
<p class="astro-line">الحفظ للقراءة دون إنترنت بيخزّن الخبر وصورته على جهازك، ويفتح من غير شبكة. المحفوظات والمفضلة على الجهاز ده فقط، ومش بتترفع لأي خادم.</p>
{FAV_JS}'''


# ---------------------------------------------------------------- مقارنة الذهب والعملات
def compare_body():
    with open(os.path.join(HERE, "prices.json"), encoding="utf-8") as f:
        p = json.load(f)
    gold_d = p.get("gold") or {}
    import markets as _mk
    _basis_desc, _basis_src, _ = _mk.quote_basis(gold_d)
    _stamp = _mk.stamp
    _stale_note = (f'<div class="astro-note"><b>تنبيه:</b> آخر تسعيرة متاحة لدينا من '
                   f'{esc(_mk.stamp(gold_d.get("quote_time") or gold_d.get("fetched_at")))}، ولم نتمكن من جلب تسعيرة أحدث. '
                   f'الأرقام المعروضة هي آخر سعر معروف وليست سعر اليوم.</div>') if _mk.is_stale(gold_d) else ""
    oz = gold_d.get("usd_oz")
    fx = (p.get("fx") or {}).get("rates") or {}
    ts = gold_d.get("quote_time") or gold_d.get("fetched_at") or ""
    rows = []
    gold = {"sa": ("السعودية", "SAR", 2), "ae": ("الإمارات", "AED", 2),
            "qa": ("قطر", "QAR", 2), "om": ("عُمان", "OMR", 3),
            "bh": ("البحرين", "BHD", 3), "kw": ("الكويت", "KWD", 3)}
    per_gram = {}
    for k, (name, cur, dec) in gold.items():
        r = fx.get(cur)
        if not oz or not r:
            continue
        per_gram[k] = oz / 31.1034768 * r
    if per_gram:
        best = min(per_gram, key=lambda k: per_gram[k])
        for k, (name, cur, dec) in gold.items():
            if k not in per_gram:
                continue
            g24 = per_gram[k]
            cells = "".join(
                f"<td>{g24 * kar / 24:,.{dec}f}</td>" for kar in (24, 22, 21, 18, 14))
            rows.append(f'<tr><td><a href="gold-{k}.html">{esc(name)}</a></td><td>{cur}</td>{cells}</tr>')
        lowest = (f'<p class="astro-line">أقل سعر للجرام عيار 24 بين الدول الست الآن: '
                  f'<b>{esc(gold[best][0])}</b>. الفرق بين الدول يأتي من سعر صرف عملتها مقابل الدولار، '
                  f'لأن سعر الأونصة العالمي واحد للجميع.</p>')
    else:
        lowest = '<p class="astro-line">تعذّر حساب المقارنة الآن لعدم توفر سعر الأونصة أو أسعار الصرف.</p>'
    fx_rows = ""
    for cur, label in (("EUR", "يورو"), ("GBP", "جنيه إسترليني"), ("EGP", "جنيه مصري")):
        if cur not in fx:
            continue
        cells = []
        for k, (name, c, dec) in gold.items():
            rate = fx.get(c)
            cells.append(f"<td>{(rate / fx[cur]):,.{dec}f}</td>" if rate and fx.get(cur) else "<td>—</td>")
        fx_rows += f'<tr><td>{esc(label)}</td>{"".join(cells)}</tr>'
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <a href="gold-sa.html">الذهب والعملات</a> ‹ <span>مقارنة الدول الست</span></p>
<h1 class="astro-h1">مقارنة أسعار الذهب والعملات بين الدول الست</h1>
<p class="astro-lead">سعر جرام الذهب بالعملة المحلية في السعودية والإمارات وقطر وعُمان والبحرين والكويت، محسوبًا من سعر أونصة عالمي واحد وسعر صرف كل عملة. الأرقام إرشادية ولا تشمل المصنعية ولا الضريبة.</p>
<p class="astro-line">المقارنة بالريال السعودي والدرهم الإماراتي والريال القطري والريال العُماني والدينار البحريني والدينار الكويتي، وأسعار كل عملة مقابل الدولار في الجدول الثاني.</p>
<p class="astro-line">سعر الأونصة المستخدم: {oz:,.2f} دولار — وقت التسعيرة: {esc(_stamp(ts))}</p>
<p class="astro-line">أساس السعر: {esc(_basis_desc)} · المصدر: {esc(_basis_src)}</p>
{_stale_note}
<div class="sec-title"><h2>سعر الجرام بالعملة المحلية</h2></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>الدولة</th><th>العملة</th><th>عيار 24</th><th>عيار 22</th><th>عيار 21</th><th>عيار 18</th><th>عيار 14</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
{lowest}
<div class="sec-title"><h2>العملات مقابل الدولار</h2></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>العملة</th>{"".join(f"<th>{esc(n)} ({c})</th>" for n, c, _d in gold.values())}</tr></thead><tbody>{fx_rows}</tbody></table></div>
<p class="astro-line">كل خلية تعني: كم من عملة الدولة يعادل وحدة واحدة من عملة العمود. مثال: 1 يورو = الرقم المكتوب بعملة كل دولة في الجدول.</p>
<p class="astro-line">المصدر: سعر أونصة الذهب العالمي وأسعار الصرف اليومية من مزوّدين مجانيين بدون مفتاح، ونفس البيانات التي تُبنى منها صفحات الذهب. الصفحة تتحدث مع كل بناء بعد تحديث الأسعار.</p>
<div class="cgrid"><div class="cbox"><h3>تفاصيل كل دولة</h3><ul><li><a href="gold-sa.html">الذهب في السعودية</a></li><li><a href="gold-ae.html">الذهب في الإمارات</a></li><li><a href="gold-dubai.html">الذهب في دبي</a></li><li><a href="gold-qa.html">الذهب في قطر</a></li><li><a href="gold-om.html">الذهب في عُمان</a></li></ul></div></div>'''


def build(articles, breaking=""):
    pages = []
    rows = build_index()
    pages.append(write_page("search.html", "البحث في موقع هلا بالخليج",
                            "ابحث في كل صفحات الموقع: الأخبار والمدن الـ21 والذهب والعملات والعطلات والفلك والأبراج، بالنتائج مرتبة بالأحدث.",
                            search_body(rows), breaking))
    pages.append(write_page("favourites.html", "مقالاتي المحفوظة | هلا بالخليج",
                            "المفضلة: احفظ أي مقال أو صفحة في متصفحك على هذا الجهاز، وارجع إليها في أي وقت بدون حساب ولا تسجيل دخول.",
                            fav_body(), breaking))
    pages.append(write_page("daily.html", "دليلك اليوم — الذهب والمناسبات وآخر الأخبار | هلا بالخليج",
                            "أهم المعلومات اليومية في صفحة واحدة: أسعار الذهب في دول الخليج الست، أقرب مناسبة، آخر الأخبار، وحظك اليوم.",
                            daily_body(articles), breaking))
    try:
        _pr = json.load(open(os.path.join(HERE, "prices.json"), encoding="utf-8"))
        _gld = _pr.get("gold") or {}
        _dm = _gld.get("quote_time") or _gld.get("fetched_at")
    except Exception:
        _dm = None
    pages.append(write_page("gold-compare.html", "مقارنة أسعار الذهب والعملات بين السعودية والإمارات وقطر وعُمان والبحرين والكويت | هلا بالخليج",
                            "سعر جرام الذهب بالعملة المحلية في دول الخليج الست وأسعار عملاتها مقابل الدولار.",
                            compare_body(), breaking, date_modified=_dm))
    return pages


# ---------------------------------------------------------------- دليلك اليوم
AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
        "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
AR_D = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
CN = {"sa": "السعودية", "ae": "الإمارات", "qa": "قطر", "om": "عُمان",
      "bh": "البحرين", "kw": "الكويت"}
CUR = {"sa": "SAR", "ae": "AED", "qa": "QAR", "om": "OMR", "bh": "BHD", "kw": "KWD"}


def daily_body(articles):
    now = datetime.now(TZ)
    today = now.date()
    with open(os.path.join(HERE, "prices.json"), encoding="utf-8") as f:
        p = json.load(f)
    _gd = p.get("gold") or {}
    oz = _gd.get("usd_oz")
    import markets as _mk2
    _b2, _src2, _ = _mk2.quote_basis(_gd)
    _basis2 = _b2
    _stamp2 = _mk2.stamp(_gd.get("quote_time") or _gd.get("fetched_at"))
    _stale2 = (f'<div class="astro-note"><b>تنبيه:</b> آخر تسعيرة متاحة لدينا من {esc(_stamp2)}، '
               f'ولم نتمكن من جلب تسعيرة أحدث. الأرقام المعروضة هي آخر سعر معروف وليست سعر اليوم.</div>') if _mk2.is_stale(_gd) else ""
    rates = (p.get("fx") or {}).get("rates") or {}
    gold_cells = ""
    if oz:
        for k, name in CN.items():
            r = rates.get(CUR[k])
            if not r:
                continue
            g24 = oz / 31.1034768 * r
            _dec = 3 if CUR[k] in ("OMR", "BHD", "KWD") else 2
            gold_cells += (f'<tr><td><a href="gold-{k}.html">{esc(name)}</a></td>'
                           f'<td>{g24:,.{_dec}f}</td><td>{g24 * 21 / 24:,.{_dec}f}</td><td>{CUR[k]}</td></tr>')
    with open(os.path.join(HERE, "holidays.json"), encoding="utf-8") as f:
        hol = json.load(f)["holidays"]
    occ = []
    for k, name in CN.items():
        fut = [x for x in hol.get(k, []) if datetime.strptime(x["date"], "%Y-%m-%d").date() >= today]
        if not fut:
            continue
        nxt = min(fut, key=lambda x: x["date"])
        d = datetime.strptime(nxt["date"], "%Y-%m-%d").date()
        occ.append(f'<li><a href="holidays-{k}.html">{esc(name)}</a> — {esc(nxt["name"])}: '
                   f'{d.day} {AR_M[d.month - 1]} (بعد {(d - today).days} يومًا) — '
                   f'{"مؤكد" if nxt["status"] == "confirmed" else "متوقع"}</li>')
    news = "".join(
        f'<li><a href="article-{a["slug"]}.html">{esc(a["title"])}</a> '
        f'<span class="srcdate">{esc(a["country"])} · {esc(a["section"])}</span></li>'
        for a in articles[:8])
    hfile = f"horoscope-{today.isoformat()}.html"
    astro = (f'<li><a href="{hfile}">حظك اليوم لكل الأبراج — {today.day} {AR_M[today.month - 1]}</a></li>'
             if os.path.exists(os.path.join(HERE, hfile)) else '<li><a href="astro.html">قسم الفلك والأبراج</a></li>')
    return f'''<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>دليلك اليوم</span></p>
<h1 class="astro-h1">دليلك اليوم</h1>
<p class="astro-lead">أهم المعلومات اليومية في صفحة واحدة: أسعار الذهب بالعملة المحلية في دول الخليج الست، أقرب مناسبة رسمية، آخر الأخبار، وحظك اليوم. كل رقم هنا يأتي من نفس المصادر المنشورة في صفحاته.</p>
<p class="astro-line">{AR_D[now.weekday()]} {today.day} {AR_M[today.month - 1]} {today.year} — آخر بناء {now.strftime("%H:%M")} بتوقيت القاهرة.</p>
<div class="sec-title"><h2>الذهب اليوم</h2></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>الدولة</th><th>جرام 24</th><th>جرام 21</th><th>العملة</th></tr></thead><tbody>{gold_cells or '<tr><td colspan="4">تعذّر حساب الأسعار الآن.</td></tr>'}</tbody></table></div>
<p class="astro-line">سعر الأونصة العالمي المستخدم: {oz:,.2f} دولار — وقت التسعيرة: {esc(_stamp2)} · أساس السعر: {esc(_basis2)} · المصدر: {esc(_src2)}. <a href="gold-compare.html">مقارنة الدول الست كاملة</a>.</p>
{_stale2}
<div class="cgrid">
<div class="cbox"><h3>أقرب المناسبات</h3><ul>{''.join(occ) or '<li>لا مناسبات مسجلة قادمة.</li>'}</ul><p class="astro-line"><a href="holidays-sa.html">جدول العطلات الكامل</a></p></div>
<div class="cbox"><h3>آخر الأخبار</h3><ul>{news}</ul></div>
<div class="cbox"><h3>كل يوم</h3><ul>{astro}<li><a href="now.html">ماذا يحدث الآن</a></li><li><a href="weekly.html">ملخص الأسبوع</a></li><li><a href="map.html">خريطة الخليج</a></li><li><a href="search.html">ابحث في الموقع</a></li></ul></div>
</div>'''
