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
# المستودع نفسه قد يحمل docs/ (نسخة نظيفة من GitHub بلا مجلد العمل)،
# فنقرأ منه أولاً حتى تعمل البوابات والبيانات في أي نسخة.
_DOCS_CANDIDATES = [os.path.join(HERE, "docs"), os.path.join(WORK, "docs")]
DOCS = next((d for d in _DOCS_CANDIDATES if os.path.isdir(d)), _DOCS_CANDIDATES[0])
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

OFFICIAL_PATH = os.path.join(HERE, "official_domains.json")


def _official_domains():
    """النطاقات الرسمية من الملف: كل قائمة بلد + القوائم الدولية. الوسم official مشتق منها، لا يكتبه المحرر."""
    try:
        data = json.load(open(OFFICIAL_PATH, encoding="utf-8"))
    except Exception:
        return set()
    out = set()
    for k, v in data.items():
        if isinstance(v, list) and k not in ("verified_live", "maritime", "official_x"):
            out.update(x.strip().lower() for x in v if isinstance(x, str))
    return out


def _maritime_domains():
    """نطاقات رسمية مقصورة على الحوادث البحرية (قرار main، 30 ديسمبر): UKMTO فقط."""
    try:
        data = json.load(open(OFFICIAL_PATH, encoding="utf-8"))
    except Exception:
        return set()
    return {x.strip().lower() for x in (data.get("maritime") or []) if isinstance(x, str)}


def _official_x_accounts():
    """حسابات حكومية موثّقة على منصة إكس (قرار main، 2 يناير 2027): رابط x.com رسمي فقط لمعرّف في هذه القائمة."""
    try:
        data = json.load(open(OFFICIAL_PATH, encoding="utf-8"))
    except Exception:
        return set()
    return {x.strip().lower().lstrip("@") for x in (data.get("official_x") or []) if isinstance(x, str)}


OFFICIAL_DOMAINS = _official_domains()
MARITIME_DOMAINS = _maritime_domains()
OFFICIAL_X = _official_x_accounts()

# كلمات تجعل المقال «حادثًا بحريًا» فتُقبل النطاقات البحرية الرسمية فيه
MARITIME_WORDS = ("ناقلة", "ناقلات", "سفينة", "سفن", "ملاحة", "مضيق", "خليج عمان",
                  "ميناء", "شحن بحري", "البحرية", "بحار", "غرق", "عبور السفن")


def is_maritime_article(article):
    txt = " ".join([article.get("title", ""), article.get("lead", ""), article.get("dek", "")] +
                   list(article.get("details") or []) + list(article.get("background") or []))
    return any(w in txt for w in MARITIME_WORDS)


def _is_official(src, maritime=False):
    """المصدر رسمي إذا كان نطاقه في القائمة الرسمية (أو نطاقًا فرعيًا منها).

    النطاقات البحرية (UKMTO) تُحسب رسمية فقط داخل مقال حادث بحري.
    """
    d = _domain(src.get("url"))
    if not d:
        return False
    if d in ("x.com", "twitter.com", "www.x.com", "mobile.x.com", "mobile.twitter.com"):
        m = re.search(r"(?:x|twitter)\.com/([A-Za-z0-9_]+)", str(src.get("url") or ""))
        return bool(m) and m.group(1).lower() in OFFICIAL_X
    if maritime and any(d == x or d.endswith("." + x) for x in MARITIME_DOMAINS):
        return True
    return any(d == x or d.endswith("." + x) for x in OFFICIAL_DOMAINS)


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
    # صفة «رسمي» تُشتق من نطاق الرابط، ولا تُقبل من وسم المحرر
    _maritime = is_maritime_article(article)
    off = [s for s in srcs if _is_official(s, _maritime)]
    for s in srcs:
        if s.get("official") and not _is_official(s, _maritime):
            bad.append(f"مصدر موسوم رسميًا ونطاقه ليس في قائمة النطاقات الرسمية: {_domain(s.get('url')) or 'بلا نطاق'}")
    if official_nature and not off:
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
        official = off
        independent = [s for s in srcs if not _is_official(s, _maritime)]
        if not official:
            bad.append("خبر حساس بلا مصدر رسمي مسمّى")
        if not independent:
            bad.append("خبر حساس بلا مصدر ثانٍ مستقل")
    elif not off:
        # خبر غير حساس وغير رسمي: مصدران مستقلان كافيان، ويُسجّل تنبيه للمراجعة فقط
        article.setdefault("_soft_warnings", []).append("بلا مصدر رسمي مسمّى (خبر غير رسمي الطبيعة)")

    # 4) لا أرقام مخترعة: الرقم البارز لازم يكون موجودًا في نص المقال
    stat = article.get("stat", "")
    cap = article.get("stat_caption") or ""
    digits = re.findall(r"\d[\d.,]*", stat)
    if stat and not digits:
        bad.append("stat بلا رقم: بطاقة الخبر تحمل رقمًا فقط، أو تُترك فارغة")
    for d in digits:
        if d not in body:
            bad.append(f"رقم في stat غير موجود في النص: {d}")
    if len(cap.split()) > 8:
        bad.append("stat_caption أطول من 8 كلمات")
    # 4ج) عبارة البطاقة يجب أن تصف موضوع الخبر نفسه (قرار 16 ديسمبر):
    #     تشترك في جذر مع العنوان أو المقدمة، أو تحمل رقمًا صريحًا في العبارة نفسها.
    def _roots(txt):
        out = set()
        for w in re.findall(r"[\u0600-\u06FF]{4,}", txt or ""):
            w = re.sub(r"^ال", "", w)
            if len(w) >= 4:
                out.add(w[:4])
        return out
    if cap:
        if stat and not cap:
            bad.append("stat_caption مطلوب مع stat")
        _subj = _roots(article.get("title", "")) | _roots(article.get("lead", ""))
        if _roots(cap) and not (_roots(cap) & _subj) and not re.search(r"\d", cap):
            bad.append("stat_caption لا تصف موضوع الخبر: لا تشترك مع العنوان أو المقدمة ولا تحمل رقمًا")

    # 4د) أخبار «إطلاق منصة/مبادرة» تحتاج عنصر قيمة صريحًا (قرار main، 26 ديسمبر):
    #     رقم أو قرار أو أثر ملموس ينتفع به القارئ، مكتوب في حقل value_add.
    LAUNCH_VERBS = ("يطلق", "تطلق", "يدشن", "تدشن", "إطلاق", "تدشين", "يعلن عن منصة", "تعلن عن منصة")
    if any(w in (title + " " + article.get("lead", "")) for w in LAUNCH_VERBS):
        va = (article.get("value_add") or "").strip()
        if len(va.split()) < 5:
            bad.append("خبر إطلاق بلا عنصر قيمة (value_add): رقم أو قرار أو أثر ملموس")

    # 4ب) سجل فجوة المنافس (خطة التوسع، 16 ديسمبر): أربعة حقول إلزامية لكل مقال جديد
    cg = article.get("competitor_gap") or {}
    if not isinstance(cg, dict):
        bad.append("سجل فجوة المنافس بصيغة غير صالحة")
    else:
        for k, label in (("leaders", "الصفحات المتصدرة"), ("they_say", "ما تقوله"),
                         ("missing", "ما ينقصها"), ("open_questions", "أسئلة بلا جواب"),
                         ("our_edge", "مصدرنا الأدق")):
            v = cg.get(k)
            if isinstance(v, str):
                v = v.strip()
            if not v:
                bad.append(f"سجل فجوة المنافس ناقص: {label}")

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


DAILY_CAP = 16         # سقف الحرب (قرار main، 2 يناير 2027 14:40): 16 لنهار التصعيد فقط لمقالَي السفارة الأمريكية وحصيلة الرياض، ويعود 14 ثم 8 لما يهدأ التصعيد
DAILY_SOFT = 6         # فوق 6 يحتاج سببًا مسجلًا في docs/daily_reasons.json
QUEUE_FILE = os.path.join(DOCS, "held_queue.json")
REJECTED_FILE = os.path.join(DOCS, "rejected.json")   # سجل الرفض الكامل (قرار main، 27 ديسمبر): لا يُحذف منه شيء


def _day(iso):
    return (iso or "")[:10]


def _daily_reasons():
    try:
        return json.load(open(os.path.join(DOCS, "daily_reasons.json"), encoding="utf-8"))
    except Exception:
        return {}


def _enforce_daily_cap(articles):
    """سقف عددي (قرار main، 26 ديسمبر): 8 كحد أقصى، وما زاد يذهب لقائمة انتظار لبكرة.

    يعيد (المقالات المسموح بها، قائمة (مقال، سبب) المحجوزة).
    المقالات المنشورة سابقًا لا تُمس. الترتيب: الأقدم نشرًا أولًا.
    """
    _release_queued(articles, datetime_now_iso())
    manifest = load_manifest()
    known = set(manifest.get("published", []))
    counts = {}
    for a in articles:
        if a.get("slug") in known:
            counts[_day(a.get("published"))] = counts.get(_day(a.get("published")), 0) + 1
    reasons = _daily_reasons()
    order = sorted(range(len(articles)), key=lambda i: articles[i].get("published", ""))
    allowed = [False] * len(articles)
    queued = []
    for i in order:
        a = articles[i]
        if a.get("slug") in known:
            allowed[i] = True
            continue
        d = _day(a.get("published"))
        if counts.get(d, 0) >= DAILY_CAP:
            queued.append((a, "سقف اليوم (%d) مكتمل — يُنشر غدًا" % DAILY_CAP))
            continue
        if counts.get(d, 0) >= DAILY_SOFT and not reasons.get(d):
            queued.append((a, "فوق المعدل (%d) بلا سبب مسجل في daily_reasons.json" % DAILY_SOFT))
            continue
        counts[d] = counts.get(d, 0) + 1
        allowed[i] = True
    if queued:
        try:
            prev = json.load(open(QUEUE_FILE, encoding="utf-8"))
        except Exception:
            prev = []
        have = {x.get("slug") for x in prev}
        for a, why in queued:
            if a.get("slug") not in have:
                prev.append({"slug": a.get("slug"), "title": a.get("title", ""),
                             "queued_at": datetime_now_iso(), "reason": why})
        os.makedirs(DOCS, exist_ok=True)
        json.dump(prev, open(QUEUE_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return [a for a, ok in zip(articles, allowed) if ok], queued


def datetime_now_iso():
    from datetime import datetime, timezone, timedelta
    return datetime.now(timezone(timedelta(hours=2))).isoformat()


def _log_rejected(article, why, now_iso):
    """يسجل كل مقال مرفوض في docs/rejected.json مع السبب والتاريخ.

    السقف اليومي يعدّ المنشور فقط؛ هذا الملف هو سجل الرفض الكامل للتقرير والمراجعة.
    """
    try:
        data = json.load(open(REJECTED_FILE, encoding="utf-8"))
        if not isinstance(data, list):
            data = []
    except Exception:
        data = []
    slug = article.get("slug", "")
    for row in data:
        if row.get("slug") == slug and row.get("reasons") == why:
            row["last_seen"] = now_iso
            row["count"] = int(row.get("count", 1)) + 1
            break
    else:
        data.append({
            "slug": slug,
            "title": article.get("title", ""),
            "country_key": article.get("country_key", ""),
            "published_field": article.get("published", ""),
            "reasons": why,
            "first_seen": now_iso,
            "last_seen": now_iso,
            "count": 1,
        })
    try:
        os.makedirs(DOCS, exist_ok=True)
        json.dump(data, open(REJECTED_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        print("  تعذّر تسجيل الرفض في rejected.json: %s" % e)


def _prune_rejected(known):
    """يحذف من سجل الرفض كل مقال نُشر لاحقًا، حتى لا يعدّ التقرير رفضًا لمقال ظاهر."""
    try:
        data = json.load(open(REJECTED_FILE, encoding="utf-8"))
        if not isinstance(data, list):
            return
        keep = [r for r in data if r.get("slug") not in known]
        if len(keep) != len(data):
            json.dump(keep, open(REJECTED_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        print("  تعذّر تنقية rejected.json: %s" % e)


def _release_queued(articles, now_iso):
    """يحرّر المقالات المحجوزة بسقف أمس: يعيد تأريخها إلى اليوم لتُنشر، ويفرّغها من القائمة.

    بلا هذه الخطوة يبقى المقال المحجوز بتاريخ الأمس فيُحجز كل بناء ولا يُنشر أبدًا.
    """
    if not os.path.exists(QUEUE_FILE):
        return
    try:
        q = json.load(open(QUEUE_FILE, encoding="utf-8"))
    except Exception:
        return
    if not isinstance(q, list) or not q:
        return
    by = {a.get("slug"): a for a in articles}
    today = now_iso[:10]
    keep = []
    changed = False
    for row in q:
        a = by.get(row.get("slug"))
        if a is None:
            keep.append(row)
            continue
        if (a.get("published") or "")[:10] < today:
            a["published"] = now_iso
            a["updated"] = now_iso
            changed = True
            print("  حُرّر من قائمة الانتظار: %s" % a.get("slug"))
        else:
            keep.append(row)
    if changed or len(keep) != len(q):
        try:
            json.dump(keep, open(QUEUE_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        except Exception as e:
            print("  تعذّر تحديث قائمة الانتظار: %s" % e)


def filter_articles(articles):
    """يرجع (المقالات المسموح ببنائها، قائمة المرفوضة).

    الترتيب مهم (إصلاح 27 ديسمبر): تُفحص البوابات أولًا لكل مقال جديد، ثم يُطبَّق
    السقف اليومي على ما اجتاز فقط — كي لا يستهلك المقال المرفوض خانة من السقف.
    """
    manifest = load_manifest()
    known = set(manifest.get("published", []))
    stopped = os.path.exists(STOP_FLAG)
    from datetime import datetime, timezone, timedelta
    now_iso = datetime.now(timezone(timedelta(hours=2))).isoformat()

    kept, blocked = [], []
    for a in articles:
        if a.get("slug") in known:
            kept.append(a)                     # منشور سابقًا: لا يُسحب ولا يُحذف

    fresh = [a for a in articles if a.get("slug") not in known]
    fresh.sort(key=lambda a: a.get("published", ""))
    passed = []
    for a in fresh:
        if stopped:
            blocked.append((a, "النشر الآلي متوقف (PUBLISH_STOP)"))
            continue
        reasons = check(a, kept, now_iso)
        if reasons:
            blocked.append((a, "; ".join(reasons)))
        else:
            passed.append(a)

    # السقف اليومي على ما اجتاز البوابات فقط
    candidates = kept + passed
    capped, queued = _enforce_daily_cap(candidates)
    if queued:
        print("سقف النشر اليومي: حُجز %d مقالًا لقائمة الانتظار" % len(queued))
        for a, why in queued:
            print("  - %s: %s" % (a.get("slug", "?"), why))
    kept = capped

    for a in kept:
        slug = a.get("slug", "")
        if slug in known:
            continue
        known.add(slug)
        log({"slug": slug, "title": a.get("title", ""),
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
        _log_rejected(a, why, now_iso)

    manifest["published"] = sorted(known)
    _prune_rejected(known)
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


# ---------------------------------------------------------------------------
# بوابة الصفحات المرجعية (صنف محتوى ثانٍ، لا يخضع لقواعد الخبر)
# الصفحة المرجعية (دليل/جدول/حاسبة/مقارنة) عمرها شهور، فلا معنى لقاعدة 72 ساعة
# ولا لمصدرين مستقلين. قواعدها من خطة التوسع (16 ديسمبر 2026):
#   1) مصدر رسمي واحد على الأقل قابل للفتح، مع رقم القرار أو المادة.
#   2) تاريخ «آخر تحقق» ظاهر.
#   3) لا رقم بلا مصدر بجواره.
#   4) إن انقضى موعد إعادة التحقق تُوسم الصفحة بأنها تحتاج تحديثًا.
#   5) لا تُبنى الصفحة إن لم يوجد مصدر رسمي.
# ---------------------------------------------------------------------------

REFERENCE_MANIFEST = os.path.join(DOCS, "reference_slugs.json")
REFERENCE_FILE = os.path.join(HERE, "reference_pages.json")
DEFAULT_RECHECK_DAYS = 180


def _iso_date(v):
    return bool(re.match(r"^\d{4}-\d{2}-\d{2}", (v or "").strip()))


def check_reference(page, now_iso):
    """يعيد قائمة أسباب الرفض لصفحة مرجعية بالبنية الفعلية لملفات التوسع."""
    bad = []
    if page.get("type") != "reference":
        bad.append("type لازم يكون reference")
    for k in ("slug", "country_key", "area_key", "title", "dek", "answer_short",
              "sections", "sources", "last_checked", "competitor_gap"):
        if page.get(k) in (None, "", [], {}):
            bad.append(f"حقل ناقص: {k}")
    if not isinstance(page.get("sections"), list) or len(page.get("sections") or []) < 2:
        bad.append("أقسام أقل من اثنين")

    srcs = page.get("sources") or []
    official = [s for s in srcs if s.get("official")]
    if not official:
        bad.append("صفحة مرجعية بلا مصدر رسمي")
    for s in srcs:
        if not s.get("url"):
            bad.append("مصدر بلا رابط")
            break
    # المصدر الرسمي لازم يحمل رقم قرار/مرسوم/مادة أو رمز خدمة قابل للتحقق
    ref_re = re.compile(r"(قرار|مرسوم|المادة|قانون|رمز)[\s\S]{0,40}?[0-9\u0660-\u0669]")
    if official and not any(ref_re.search(" ".join(str(s.get(f, "")) for f in ("name", "decision", "verified", "date")))
                            for s in official):
        bad.append("المصدر الرسمي بلا رقم قرار أو مادة أو رمز خدمة")

    lv = (page.get("last_checked") or "").strip()
    if lv and not _iso_date(lv):
        bad.append("تاريخ آخر تحقق غير صالح")
    if lv and _iso_date(lv) and now_iso and lv > now_iso[:10]:
        bad.append("تاريخ آخر تحقق في المستقبل")

    days = page.get("recheck_days") or DEFAULT_RECHECK_DAYS
    if not isinstance(days, int) or days <= 0:
        bad.append("recheck_days غير صالح")
    elif lv and _iso_date(lv) and now_iso:
        from datetime import date
        try:
            age = (date.fromisoformat(now_iso[:10]) - date.fromisoformat(lv[:10])).days
            if age > days:
                bad.append(f"تحتاج إعادة تحقق (آخر تحقق قبل {age} يومًا، الموعد كل {days})")
        except Exception:
            bad.append("تعذّر حساب عمر آخر تحقق")

    # لو الصفحة فيها قائمة أرقام صريحة، كل رقم لازم يكون مسنودًا لمصدر منها
    known = {s.get("name") for s in srcs}
    for i, f in enumerate(page.get("figures") or []):
        if not isinstance(f, dict):
            bad.append(f"رقم {i + 1} بصيغة غير صالحة")
            continue
        if f.get("value") in (None, ""):
            bad.append(f"رقم {i + 1} بلا قيمة")
        if f.get("source") not in known:
            bad.append(f"رقم {i + 1} بلا مصدر من قائمة المصادر")
        if f.get("estimated") and not f.get("estimate_note"):
            bad.append(f"رقم {i + 1} تقديري بلا وسم يوضح ذلك")
    return bad


def load_reference_manifest():
    if os.path.exists(REFERENCE_MANIFEST):
        try:
            return json.load(open(REFERENCE_MANIFEST, encoding="utf-8"))
        except Exception:
            pass
    return {"published": [], "blocked": {}}


def save_reference_manifest(m):
    os.makedirs(DOCS, exist_ok=True)
    json.dump(m, open(REFERENCE_MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _ref_official_notes(page):
    """تنبيه فقط (لا رفض): مصدر موسوم رسميًا ونطاقه ليس في قائمة النطاقات الرسمية."""
    out = []
    for s in page.get("sources") or []:
        if s.get("official") and not _is_official(s):
            out.append("مصدر موسوم رسميًا ونطاقه ليس في القائمة: %s" % (_domain(s.get("url")) or "بلا نطاق"))
    return out


def filter_reference_pages(pages, now_iso=None):
    """يرجع (المقبولة، المرفوضة) للصفحات المرجعية بقواعدها الخاصة."""
    from datetime import datetime, timezone, timedelta
    now_iso = now_iso or datetime.now(timezone(timedelta(hours=2))).isoformat()
    man = load_reference_manifest()
    known = set(man.get("published", []))
    kept, blocked = [], []
    for p in pages:
        if p.get("slug") in known:
            kept.append(p)
            continue
        reasons = check_reference(p, now_iso)
        if reasons:
            blocked.append((p, "; ".join(reasons)))
        else:
            kept.append(p)
            known.add(p["slug"])
    man["published"] = sorted(known)
    man["blocked"] = {p.get("slug", ""): why for p, why in blocked}
    man["last_run"] = now_iso
    save_reference_manifest(man)
    notes = 0
    for p in kept:
        for n in _ref_official_notes(p):
            print("  تنبيه مصدر مرجعي: %s — %s" % (p.get("slug", "?"), n))
            notes += 1
    if notes:
        print("بوابة المرجعي: %d تنبيه نطاق رسمي (لا رفض)" % notes)
    return kept, blocked


def main():
    import sys
    pages = []
    if os.path.exists(REFERENCE_FILE):
        pages = json.load(open(REFERENCE_FILE, encoding="utf-8"))
    kept, blocked = filter_reference_pages(pages)
    print(f"صفحات مرجعية: {len(kept)} مقبولة، {len(blocked)} مرفوضة")
    for p, why in blocked:
        print(f"  - {p.get('slug', '?')}: {why}")
    return 0 if not blocked else 1


if __name__ == "__main__":
    raise SystemExit(main())
