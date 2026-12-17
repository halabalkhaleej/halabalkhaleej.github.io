# -*- coding: utf-8 -*-
"""إشعار IndexNow (Bing وYandex ومحركات تشارك البروتوكول) بعناوين المقالات الجديدة.

يعمل بعد كل بناء وبعد كل نشر، ولا يوقف أيًا منهما:
كل خطأ يُطبع في سطر واحد ويعود الكود صفرًا، فالبناء ينشر حتى لو الإشعار فشل.

الملفات:
  KEY.txt                 ملف المفتاح في جذر الموقع (IndexNow يتطلبه)
  .indexnow_state.json    ما أُرسل سابقًا (عنوان ← وقت آخر تحديث) لمنع التكرار
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

KEY = "7d1e32af172ceada97271d96caa3a03d"
HOST = "halabalkhaleej.github.io"
SITE_URL = "https://halabalkhaleej.github.io"
ENDPOINT = "https://api.indexnow.org/indexnow"
UA = "HalaBalkhaleejBot/1.0 (news site; brasulastore@gmail.com)"

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, ".indexnow_state.json")
TIMEOUT = 8


def _load_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_state(state):
    try:
        with open(STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=0)
    except Exception:
        pass


def _alive(url):
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


def _submit(urls):
    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": f"{SITE_URL}/{KEY}.txt",
        "urlList": urls,
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": UA,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(400).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(400).decode("utf-8", "replace")


def _extra_pages():
    """صفحات غير المقالات: الدليل المرجعي وصفحات المدن. تُشعر أيضًا لأنها صفحات فهرسة."""
    out = []
    try:
        refs = json.load(open(os.path.join(HERE, "reference_pages.json"), encoding="utf-8"))
        for r in refs:
            slug = r.get("slug")
            if slug:
                out.append((f"{SITE_URL}/ref-{slug}.html",
                            str(r.get("last_checked") or r.get("updated") or "static")))
    except Exception:
        pass
    try:
        cities = json.load(open(os.path.join(HERE, "cities.json"), encoding="utf-8"))
        for c in cities:
            if c.get("url"):
                out.append((f"{SITE_URL}/{c['url']}", "city"))
    except Exception:
        pass
    return out


def pending(articles):
    state = _load_state()
    out = []
    for a in articles:
        slug = (a or {}).get("slug")
        if not slug:
            continue
        stamp = str(a.get("updated") or a.get("published") or "")
        url = f"{SITE_URL}/article-{slug}.html"
        if state.get(url) == stamp:
            continue
        out.append((url, stamp))
    for url, stamp in _extra_pages():
        if state.get(url) != stamp:
            out.append((url, stamp))
    return out


def main(articles=None, wait_seconds=0):
    try:
        if articles is None:
            with open(os.path.join(HERE, "articles.json"), encoding="utf-8") as f:
                articles = json.load(f)
        todo = pending(articles)
        if not todo:
            print("indexnow: لا عناوين جديدة")
            return 0

        # لا نُشعر بعنوان قبل أن يصبح منشورًا فعلًا، وإلا يجيب المحرك 404
        deadline = time.time() + max(0, wait_seconds)
        live = []
        for url, stamp in todo:
            while True:
                if _alive(url):
                    live.append((url, stamp))
                    break
                if time.time() >= deadline:
                    break
                time.sleep(5)
        if not live:
            return 0  # لم يُنشر بعد؛ الدورة القادمة تُرسله

        status, body = _submit([u for u, _ in live])
        if 200 <= status < 300:
            state = _load_state()
            for u, s in live:
                state[u] = s
            _save_state(state)
            print(f"indexnow: أُرسل {len(live)} عنوانًا — استجابة {status} {body.strip()[:100]}".rstrip())
        else:
            print(f"indexnow: رُفض الإشعار — استجابة {status} {body.strip()[:100]}".rstrip())
        return 0
    except Exception as e:  # لا نوقف البناء أو النشر أبدًا
        print("indexnow: تعذر الإشعار —", repr(e)[:140])
        return 0


if __name__ == "__main__":
    wait = 0
    if "--wait" in sys.argv:
        try:
            wait = int(sys.argv[sys.argv.index("--wait") + 1])
        except Exception:
            wait = 60
    main(wait_seconds=wait)
