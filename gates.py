# -*- coding: utf-8 -*-
"""بوابات النشر في «هلا بالخليج».

كل مقال جديد يمر على هذه الفحوص قبل أن يُبنى ويُنشر. المقالات المنشورة سابقًا
مسجّلة في docs/published_slugs.json ولا تُحذف ولا تُسحب من الموقع؛ البوابات
تحكم الجديد فقط.

الاستخدام من build.py:
    import gates
    kept, blocked = gates.filter_articles(articles)
مقال لم يجتز البوابات لا يُبنى ولا يظهر في الموقع، ويُسجّل سبب استبعاده.
"""

import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)                     # /downloads/work/hala
DOCS = os.path.join(WORK, "docs")
MANIFEST = os.path.join(DOCS, "published_slugs.json")
LOG = os.path.join(DOCS, "verification_log.jsonl")
STOP_FLAG = os.path.join(DOCS, "PUBLISH_STOP")

# الأخبار الحساسة: وفيات وحوادث وكوارث وصحة وأمن. تحتاج تحققًا أشد
SENSITIVE_SECTIONS = {"security", "health"}
# كلمات الخسائر البشرية: تستوجب مصدرًا رسميًا دائمًا، أينما وردت
CASUALTY_WORDS = ("وفاة", "وفيات", "قتيل", "قتلى", "مصرع", "مصرعين", "إصابة", "إصابات",
                  "ضحايا", "غرق", "انفجار", "حريق", "كارثة", "زلزال", "فيضان", "انهيار")

SENSITIVE_WORDS = ("وفاة", "وفيات", "قتيل", "قتلى", "مصرع", "مصرعين", "إصابة", "إصابات",
                   "حريق", "انفجار", "هجوم", "قصف", "غرق", "إنقاذ", "جريمة", "ضبط",
                   "كارثة", "زلزال", "فيضان", "انهيار", "اعتراض", "صاروخ", "مسيّرة")

# عبارات تدل على أن الخبر «رسمي الطبيعة»: بيان جهة حكومية أو قرار أو مرسوم.
# الخبر الرسمي يحتاج مصدرًا رسميًا مسمّى، ولو كان مصدره صحفًا فقط فلا يُنشر.
OFFICIAL_MARKERS = ("وزارة", "وزير", "هيئة", "مجلس الوزراء", "مجلس الشورى", "مرسوم",
                    "قرار وزاري", "قرار أميري", "أميري", "ديوان", "سلطاني", "بلدية",
                    "أمانة", "محافظة", "شرطة", "الدفاع المدني", "النيابة", "محكمة",
                    "البنك المركزي", "مصرف المركزي", "الهيئة العامة", "جهاز", "هيئة تنظيم",
                    "بيان رسمي", "الجريدة الرسمية", "الرسمية")

def _domain(url):
    m = re.search(r"https?://([^/]+)", url or "")
    if not m:
        return ""
    d = m.group(1).lower()
    return d[4:] if d.startswith("www.") else d

MIN_WORDS = 120
DUP_THRESHOLD = 0.55          # تشابه العناوين + أول الكلمات
STALE_HOURS = 72              # خبر أقدم من 3 أيام لا يُنشر كجديد


def _norm(t):
    t = unicodedata.normalize("NFKD", t or "")
    t = re.sub(r"[\u064B-\u0652\u0640]", "", t)          # تشكيل وتطويل
    t = re.sub(r"[^\w\u0600-\u06FF ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def _tokens(t):
    return set(w for w in _norm(t).split() if len(w) > 2)


def _jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def _words(a):
    body = " ".join([a.get("lead", "")] + a.get("details", []) + a.get("background", []) + a.get("impact", []))
    return len(_norm(body).split())


def load_manifest():
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"published": [], "blocked": {}}


def save_manifest(m):
    os.makedirs(DOCS, exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)


def log(entry):
    os.makedirs(DOCS, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def check(article, published, now_iso):
    """يعيد قائمة أسباب الرفض. قائمة فاضية = اجتاز كل البوابات."""
    bad = []
    slug = article.get("slug", "")
    title = article.get("title", "")
    body = " ".join([article.get("lead", "")] + article.get("details", []) +
                    article.get("background", []) + article.get("impact", []))

    # 1) اكتمال الحقول الأساسية
    for k in ("slug", "title", "dek", "lead", "country_key", "section", "sources",
              "published", "updated", "image_alt", "detected_at"):
        if not article.get(k):
            bad.append(f"حقل ناقص: {k}")

    # 2) المصادر: اثنان على الأقل، بروابط، وواحد رسمي على الأقل إن وُجد
    srcs = article.get("sources") or []
    if len(srcs) < 2:
        bad.append(f"مصادر أقل من اثنين ({len(srcs)})")
    if any(not s.get("url") for s in srcs):
        bad.append("مصدر بلا رابط")
    if any(not s.get("date") for s in srcs):
        bad.append("مصدر بلا تاريخ")

    # 2ب) الاستقلال: مصدران مختلفان فعلاً، لا نقلتان من المصدر نفسه
    doms = {_domain(s.get("url")) for s in srcs if s.get("url")}
    doms.discard("")
    if len(srcs) >= 2 and len(doms) < 2:
        bad.append("المصادر ليست مستقلة (نفس النطاق)")

    # 2ج) الخبر الرسمي الطبيعة يحتاج مصدرًا رسميًا مسمّى
    official_nature = any(w in (title + " " + article.get("lead", "")) for w in OFFICIAL_MARKERS)
    if official_nature and not any(s.get("official") for s in srcs):
        bad.append("خبر رسمي بلا مصدر رسمي مسمّى")

    # 3) الحساسية: وفيات/حوادث/صحة/أمن تحتاج مصدرًا رسميًا + مصدرًا ثانيًا مستقلًا
    # كلمات الحساسية تُفحص بعد استبعاد العبارات الاصطلاحية التي تحتوي الجذر نفسه
    # («الضبطية القضائية» صفة وظيفية لموظفي الرقابة، وليست خبر جريمة)
    def _strip(t):
        for phrase in ("الضبطية القضائية", "الضبطية", "ضبطية", "جريمة مخلة بالشرف"):
            t = t.replace(phrase, " ")
        return t
    scan = _strip(title + " " + body)
    title_scan = _strip(title)
    # الحساسية: قسم أمني/صحي، أو أي كلمة خسائر بشرية في المتن، أو كلمة أمنية في العنوان.
    # الكلمات الأمنية في متن خبر اقتصادي/تنظيمي لا تجعله خبر حادث.
    is_sensitive = (article.get("section_key") in SENSITIVE_SECTIONS
                    or any(w in scan for w in CASUALTY_WORDS)
                    or any(w in title_scan for w in SENSITIVE_WORDS))
    if is_sensitive:
        official = [s for s in srcs if s.get("official")]
        independent = [s for s in srcs if not s.get("official")]
        if not official:
            bad.append("خبر حساس بلا مصدر رسمي مسمّى")
        if not independent:
            bad.append("خبر حساس بلا مصدر ثانٍ مستقل")
    elif not any(s.get("official") for s in srcs):
        # خبر غير حساس وغير رسمي: مصدران مستقلان كافيان، ويُسجّل تنبيه للمراجعة فقط
        article.setdefault("_soft_warnings", []).append("بلا مصدر رسمي مسمّى (خبر غير رسمي الطبيعة)")

    # 4) لا أرقام مخترعة: الرقم البارز لازم يكون موجودًا في نص المقال
    stat = article.get("stat", "")
    digits = re.findall(r"\d[\d.,]*", stat)
    for d in digits:
        if d not in body:
            bad.append(f"رقم في stat غير موجود في النص: {d}")
    if len((article.get("stat_caption") or "").split()) > 8:
        bad.append("stat_caption أطول من 8 كلمات")

    # 5) اللغة والعنوان
    if ":" in title:
        bad.append("العنوان فيه نقطتان")
    if re.search(r"[A-Za-z]", title):
        bad.append("العنوان فيه حروف لاتينية")
    if _words(article) < MIN_WORDS:
        bad.append(f"نص قصير ({_words(article)} كلمة)")
    if re.search(r"\s{2,}", body.replace("\n", " ")):
        bad.append("مسافات مزدوجة في النص")

    # 6) التاريخ: ليس قديمًا، والتحديث ليس قبل النشر
    pub, upd = article.get("published", ""), article.get("updated", "")
    if pub and upd and upd < pub:
        bad.append("updated قبل published")
    if pub and now_iso and pub < now_iso[:10]:
        from datetime import datetime, timedelta
        try:
            d = datetime.fromisoformat(pub)
            if datetime.now(d.tzinfo) - d > timedelta(hours=STALE_HOURS):
                bad.append("الخبر أقدم من 72 ساعة")
        except Exception:
            bad.append("تاريخ نشر غير صالح")

    # 7) التكرار: لا نعيد الخبر نفسه بصياغة مختلفة
    t_new = _tokens(title + " " + article.get("lead", ""))
    for p in published:
        if p.get("slug") == slug:
            continue
        if _jaccard(t_new, _tokens(p.get("title", "") + " " + p.get("lead", ""))) >= DUP_THRESHOLD:
            bad.append(f"تشابه كبير مع مقال منشور: {p.get('slug')}")
            break

    return bad


def filter_articles(articles):
    """يرجع (المقالات المسموح ببنائها، قائمة المرفوضة)."""
    manifest = load_manifest()
    known = set(manifest.get("published", []))
    stopped = os.path.exists(STOP_FLAG)
    from datetime import datetime, timezone, timedelta
    now_iso = datetime.now(timezone(timedelta(hours=2))).isoformat()

    kept, blocked = [], []
    for a in articles:
        if a.get("slug") in known:
            kept.append(a)                     # منشور سابقًا: لا يُسحب ولا يُحذف
            continue
        if stopped:
            blocked.append((a, "النشر الآلي متوقف (PUBLISH_STOP)"))
            continue
        reasons = check(a, kept, now_iso)
        if reasons:
            blocked.append((a, "; ".join(reasons)))
        else:
            kept.append(a)
            known.add(a["slug"])
            log({"slug": a["slug"], "title": a.get("title", ""),
                 "detected": a.get("detected_at", ""), "published": a.get("published", ""),
                 "checked_at": now_iso, "result": "published",
                 "sources": [{"name": s.get("name"), "url": s.get("url"),
                              "official": bool(s.get("official"))} for s in a.get("sources", [])]})

    for a in kept:
        for w in (a.get("_soft_warnings") or []):
            print("  تنبيه مصدر: %s — %s" % (a.get("slug", "?"), w))
            log({"slug": a.get("slug", ""), "title": a.get("title", ""),
                 "checked_at": now_iso, "result": "published_with_note", "note": w})
        a.pop("_soft_warnings", None)

    for a, why in blocked:
        log({"slug": a.get("slug", ""), "title": a.get("title", ""),
             "checked_at": now_iso, "result": "blocked", "reasons": why})

    manifest["published"] = sorted(known)
    manifest["blocked"] = {a.get("slug", ""): why for a, why in blocked}
    manifest["last_run"] = now_iso
    manifest["stopped"] = stopped
    save_manifest(manifest)

    if blocked:
        print("بوابات النشر: رُفض %d مقالًا" % len(blocked))
        for a, why in blocked:
            print("  - %s: %s" % (a.get("slug", "?"), why))
    if stopped:
        print("بوابات النشر: النشر الآلي متوقف — الملف docs/PUBLISH_STOP موجود")
    return kept, blocked
