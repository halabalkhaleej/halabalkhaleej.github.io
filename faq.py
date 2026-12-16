# -*- coding: utf-8 -*-
"""أسئلة شائعة لصفحات الدول والمدن + FAQPage schema.

كل إجابة مبنية على بيانات الموقع نفسها (prices.json، holidays.json، cities.json،
articles.json) أو على وصف ثابت موجود أصلًا في cities.json — مفيش إجابة مخترعة.
"""
import json
import math
import os
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import markets as MK

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("Africa/Cairo")

MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
          "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def _load(name):
    try:
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def ar_date(iso):
    try:
        d = date.fromisoformat(iso[:10])
    except Exception:
        return iso
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def gold_answer(key):
    """سعر جرام الذهب عيار 24 بعملة الدولة من نفس بيانات صفحات الذهب."""
    c = MK.CC.get(key)
    data = _load("prices.json") or {}
    gold = data.get("gold") or {}
    fx = data.get("fx") or {}
    rate = (fx.get("rates") or {}).get(c["cur"]) if c else None
    if not (c and gold.get("usd_oz") and rate):
        return None
    g = MK.grams(gold["usd_oz"], rate)
    val = MK.fmt(g[24], c["dec"])
    stamp = MK.stamp(gold.get("quote_time") or gold.get("fetched_at"))
    bdesc, bsrc, _fut = MK.quote_basis(gold)
    stale = ""
    if MK.is_stale(gold):
        stale = " هذه آخر تسعيرة متاحة لدينا وليست سعر اليوم لأن المصدر لم يُحدَّث."
    return (f"{val} {c['cur_ar']} لجرام عيار 24، محسوبًا من سعر الأونصة العالمي "
            f"{MK.fmt(gold['usd_oz'], 2)} دولار مضروبًا في سعر صرف {c['cur_ar']}. "
            f"أساس السعر: {bdesc}، والمصدر {bsrc}. وقت التسعيرة {stamp}.{stale} "
            f"الأرقام إرشادية ولا تشمل المصنعية أو الضريبة.")


def next_holiday(key, country_name=""):
    data = _load("holidays.json") or {}
    rows = (data.get("holidays") or {}).get(key) or []
    today = datetime.now(TZ).date()
    upcoming = []
    for h in rows:
        try:
            d = date.fromisoformat(h["date"])
        except Exception:
            continue
        if d >= today:
            upcoming.append((d, h))
    if not upcoming:
        return None
    upcoming.sort(key=lambda x: x[0])
    d, h = upcoming[0]
    status = "مؤكد" if h.get("status") == "confirmed" else "متوقع ولم يُعلن رسميًا بعد"
    where = f" في {country_name}" if country_name else ""
    if h.get("end"):
        when = f" من {ar_date(h['date'])} إلى {ar_date(h['end'])}"
    else:
        when = f": {ar_date(h['date'])}"
    return f"{h['name']}{where}{when} — {status}."


def _n_news(n):
    """صيغة عربية صحيحة لعدد الأخبار."""
    if n == 1:
        return "خبر واحد"
    if n == 2:
        return "خبران"
    if 3 <= n <= 10:
        return f"{n} أخبار"
    return f"{n} خبرًا"


def news_count(articles, key):
    rows = [a for a in articles if a.get("country_key") == key]
    if not rows:
        return None
    sections = {}
    for a in rows:
        sections[a["section"]] = sections.get(a["section"], 0) + 1
    top = max(sections.items(), key=lambda kv: kv[1])
    return (f"{_n_news(len(rows))} في الموقع حتى الآن، وأكثر الأقسام تغطية "
            f"قسم {top[0]} وفيه {_n_news(top[1])}.")


def _city_rows():
    return _load("cities.json") or []


def _km(a, b):
    r = 6371.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp = p2 - p1
    dl = math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def _blob(a):
    parts = [a.get("title", ""), a.get("dek", "")]
    body = a.get("body")
    if isinstance(body, list):
        parts += [str(x) for x in body]
    elif body:
        parts.append(str(body))
    return " ".join(parts)


def _pairs_to_html(title, pairs):
    boxes = "".join(f'<div class="cbox"><h3>{q}</h3><p>{a}</p></div>' for q, a in pairs)
    return (f'<div class="sec-title"><h2>{title}</h2></div>'
            f'<div class="cgrid">{boxes}</div>')


def country(key, country_name, articles):
    """(html, pairs) لصفحة دولة."""
    pairs = []
    g = gold_answer(key)
    if g:
        pairs.append((f"كم سعر جرام الذهب عيار 24 اليوم في {country_name}؟", g))
    h = next_holiday(key, country_name)
    if h:
        pairs.append((f"ما أقرب عطلة أو مناسبة رسمية في {country_name}؟", h))
    cities = [c for c in _city_rows() if c.get("country") == key]
    if cities:
        names = "، ".join(c["name"] for c in cities)
        pairs.append((f"ما المدن التي تغطيها صفحات الموقع في {country_name}؟",
                      f"{names}. لكل مدينة صفحة بأخبار الدولة وخدماتها وأسعار الذهب والمناسبات."))
    n = news_count(articles, key)
    if n:
        pairs.append((f"كم عدد الأخبار المنشورة عن {country_name} في الموقع؟", n))
    if not pairs:
        return "", []
    return _pairs_to_html(f"أسئلة شائعة عن {country_name}", pairs), pairs


def city(slug, articles):
    """(html, pairs) لصفحة مدينة — كل إجابة خاصة بالمدينة نفسها."""
    rows = _city_rows()
    c = next((x for x in rows if x.get("slug") == slug), None)
    if not c:
        return "", []
    name = c["name"]
    pairs = []
    pairs.append((f"أين تقع {name}؟",
                  f"{c['desc']}. إحداثيات مركز المدينة التقريبي "
                  f"{c['lat']:.2f} شمالًا و{c['lon']:.2f} شرقًا."))
    others = [x for x in rows if x["slug"] != slug]
    near = sorted(others, key=lambda x: _km((c["lat"], c["lon"]), (x["lat"], x["lon"])))[:2]
    if near:
        txt = "، ".join(f"{x['name']} (نحو {_km((c['lat'], c['lon']), (x['lat'], x['lon'])):.0f} كم)" for x in near)
        pairs.append((f"ما أقرب المدن إلى {name}؟", f"{txt}، بقياس المسافة على خط مستقيم بين مراكز المدن."))
    local = [a for a in articles if a.get("country_key") == c.get("country") and name in _blob(a)]
    if local:
        pairs.append((f"كم خبرًا منشورًا يخص {name}؟",
                      f"{_n_news(len(local))} في الموقع حتى الآن، وهي معروضة في قسم «أخبار تخص {name}» أعلى الصفحة."))
    else:
        pairs.append((f"كم خبرًا منشورًا يخص {name}؟",
                      f"لا يوجد حتى الآن خبر منشور يخص {name} وحدها؛ الصفحة تعرض أخبار الدولة "
                      f"وخدمات المدينة، وتُحدَّث تلقائيًا عند نشر أي خبر يذكرها."))
    return _pairs_to_html(f"أسئلة شائعة عن {name}", pairs), pairs


def ld(url, pairs):
    """عقدة FAQPage جاهزة للدمج في @graph."""
    return {
        "@type": "FAQPage",
        "@id": url + "#faq",
        "url": url,
        "inLanguage": "ar",
        "isPartOf": {"@id": "https://halabalkhaleej.github.io/#website"},
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs
        ],
    }
