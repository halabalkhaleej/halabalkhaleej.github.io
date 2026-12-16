# -*- coding: utf-8 -*-
"""PWA: مانيفست، أيقونات، شاشات افتتاحية، service worker، وسكربت العميل.

كل الملفات بتتولد وقت البناء من نفس هوية الموقع (أسود وذهبي)، وما فيهاش أي خدمة مدفوعة.
"""
import hashlib
import json
import os
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
SPLASH = os.path.join(IMG, "splash")

BG = (10, 10, 10)
CARD = (20, 20, 20)
GOLD = (201, 162, 39)
GOLD2 = (226, 199, 126)
WHITE = (242, 242, 242)
FONT_BLACK = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Black.ttf"
FONT_REG = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Regular.ttf"

NAME = "هلا بالخليج"
SHORT = "هلا بالخليج"


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _mark(size, pad_ratio=0.22):
    """علامة الموقع: قوس ذهبي ونقطة فوقه وخط قاعدة — نفس شكل الشعار في الهيدر."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(size * 0.22)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=(11, 11, 11, 255),
                        outline=(201, 162, 39, 130), width=max(2, size // 170))
    w = max(4, int(size * 0.062))
    left, right = int(size * 0.28), int(size * 0.72)
    top, mid = int(size * 0.34), int(size * 0.62)
    # القوس (نصف دائرة) + رجلان
    d.arc([left, top, right, top + (right - left)], start=180, end=360, fill=GOLD, width=w)
    d.line([(left + w // 2, top + (right - left) // 2), (left + w // 2, mid)], fill=GOLD, width=w)
    d.line([(right - w // 2, top + (right - left) // 2), (right - w // 2, mid)], fill=GOLD, width=w)
    # خط القاعدة
    d.line([(int(size * 0.22), mid), (int(size * 0.78), mid)], fill=GOLD2, width=max(3, w - 2))
    # نقطة فوق القوس
    cx = size // 2
    d.ellipse([cx - size // 34, int(size * 0.20), cx + size // 34, int(size * 0.20) + size // 17], fill=GOLD2)
    return im


def icons():
    os.makedirs(IMG, exist_ok=True)
    out = []
    for size in (192, 512):
        im = Image.new("RGBA", (size, size), (11, 11, 11, 255))
        im.alpha_composite(_mark(size))
        p = os.path.join(IMG, f"icon-{size}.png")
        im.convert("RGB").save(p, "PNG", optimize=True)
        out.append(p)
    # maskable: هامش آمن 20% حوالين العلامة
    for size in (512,):
        im = Image.new("RGBA", (size, size), (11, 11, 11, 255))
        inner = _mark(int(size * 0.72))
        off = (size - inner.size[0]) // 2
        im.alpha_composite(inner, (off, off))
        p = os.path.join(IMG, f"icon-maskable-{size}.png")
        im.convert("RGB").save(p, "PNG", optimize=True)
        out.append(p)
    # أيقونة آيفون (180) بخلفية صلبة لأن iOS ما بيدعمش الشفافية
    im = Image.new("RGBA", (180, 180), (11, 11, 11, 255))
    im.alpha_composite(_mark(180))
    im.convert("RGB").save(os.path.join(IMG, "icon-180.png"), "PNG", optimize=True)
    return out


SPLASH_SIZES = [
    (1170, 2532), (1179, 2556), (1284, 2778), (1290, 2796), (1242, 2688),
    (1125, 2436), (828, 1792), (750, 1334), (1536, 2048), (1668, 2388),
]


def splash():
    os.makedirs(SPLASH, exist_ok=True)
    out = []
    for w, h in SPLASH_SIZES:
        im = Image.new("RGB", (w, h), BG)
        d = ImageDraw.Draw(im)
        for i in range(h):
            pass
        mark = _mark(int(w * 0.34))
        mx = (w - mark.size[0]) // 2
        my = int(h * 0.36)
        im.paste(mark, (mx, my), mark)
        f = _font(FONT_BLACK, max(28, int(w * 0.060)))
        ty = my + mark.size[1] + int(h * 0.040)
        d.text((w / 2, ty), NAME, font=f, fill=WHITE, anchor="ma",
               direction="rtl", language="ar")
        f2 = _font(FONT_REG, max(16, int(w * 0.028)))
        d.text((w / 2, ty + int(w * 0.085)), "نبض الخليج، أخبارك أول بأول", font=f2,
               fill=GOLD2, anchor="ma", direction="rtl", language="ar")
        name = f"splash-{w}x{h}.png"
        im.save(os.path.join(SPLASH, name), "PNG", optimize=True)
        out.append(name)
    return out


def manifest():
    data = {
        "name": NAME,
        "short_name": SHORT,
        "description": "أخبار السعودية والإمارات وقطر وعُمان، وأسعار الذهب والعملات، ودليل يومي.",
        "lang": "ar",
        "dir": "rtl",
        "start_url": "./index.html",
        "scope": "./",
        "id": "./",
        "display": "standalone",
        "display_override": ["standalone", "minimal-ui"],
        "orientation": "portrait",
        "background_color": "#0A0A0A",
        "theme_color": "#0A0A0A",
        "categories": ["news", "magazines"],
        "icons": [
            {"src": "img/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "img/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "img/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [
            {"name": "آخر الأخبار", "url": "./index.html#news"},
            {"name": "الذهب والعملات", "url": "./gold-sa.html"},
            {"name": "بحث", "url": "./search.html"},
            {"name": "المفضلة", "url": "./favourites.html"},
        ],
    }
    with open(os.path.join(HERE, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def head_tags():
    """الوسوم اللي بتتحقن في <head> كل صفحة."""
    sp = []
    for w, h in SPLASH_SIZES:
        sp.append(
            f'<link rel="apple-touch-startup-image" media="(device-width:{w // 3}px) and '
            f'(device-height:{h // 3}px) and (-webkit-device-pixel-ratio:3)" '
            f'href="img/splash/splash-{w}x{h}.png">')
    return (
        '<link rel="manifest" href="manifest.webmanifest">\n'
        '<meta name="theme-color" content="#0A0A0A">\n'
        '<meta name="mobile-web-app-capable" content="yes">\n'
        '<meta name="apple-mobile-web-app-capable" content="yes">\n'
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
        f'<meta name="apple-mobile-web-app-title" content="{NAME}">\n'
        '<link rel="apple-touch-icon" href="img/icon-180.png">\n'
        + "\n".join(sp) + "\n"
    )


def version():
    """إصدار الكاش: بيتغير مع كل بناء فيه ملفات معدّلة."""
    h = hashlib.sha1()
    for fn in ("style.css", "pwa.js", "index.html", "articles.json"):
        p = os.path.join(HERE, fn)
        try:
            with open(p, "rb") as f:
                h.update(f.read())
        except Exception:
            pass
    return datetime.now(timezone.utc).strftime("%Y%m%d%H%M") + "-" + h.hexdigest()[:8]


SW = """/* هلا بالخليج — service worker (مولّد آليًا، لا يُعدّل يدويًا) */
const VERSION = '%(ver)s';
const SHELL = 'hala-shell-' + VERSION;
const RUNTIME = 'hala-runtime-' + VERSION;
const SAVED = 'hala-saved-v1';
const SHELL_FILES = ['./', './index.html', './offline.html', './style.css', './pwa.js',
  './manifest.webmanifest', './img/icon-192.png', './img/icon-512.png', './search-index.json'];

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    const c = await caches.open(SHELL);
    for (const f of SHELL_FILES) {
      try { await c.add(new Request(f, {cache: 'reload'})); } catch (err) {}
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.map((k) => {
      if (k === SHELL || k === RUNTIME || k === SAVED) return null;
      return caches.delete(k);  // كاشات نسخ قديمة
    }));
    await self.clients.claim();
  })());
});

function isHTML(req) {
  return req.mode === 'navigate' || (req.headers.get('accept') || '').includes('text/html');
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  // الصفحات: الشبكة أولًا حتى ما يتقدّمش للمستخدم موقع قديم بعد النشر
  if (isHTML(req)) {
    e.respondWith((async () => {
      try {
        const fresh = await fetch(req, {cache: 'no-store'});
        const c = await caches.open(RUNTIME);
        c.put(req, fresh.clone());
        return fresh;
      } catch (err) {
        const hit = await caches.match(req, {ignoreSearch: true});
        if (hit) return hit;
        const saved = await caches.open(SAVED);
        const s = await saved.match(req, {ignoreSearch: true});
        if (s) return s;
        const off = await caches.match('./offline.html');
        return off || new Response('أنت غير متصل بالإنترنت', {status: 503,
          headers: {'Content-Type': 'text/plain; charset=utf-8'}});
      }
    })());
    return;
  }

  // الأكواد والأنماط والبيانات: الشبكة أولًا حتى ما تظهرش نسخة قديمة بعد النشر
  const isCode = /\.(css|js|json|webmanifest)$/.test(url.pathname);
  if (isCode) {
    e.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        if (fresh && fresh.ok) {
          const c = await caches.open(RUNTIME);
          c.put(req, fresh.clone());
        }
        return fresh;
      } catch (err) {
        return (await caches.match(req)) || new Response('', {status: 504});
      }
    })());
    return;
  }

  // الصور: كاش فوري مع تحديث في الخلفية
  e.respondWith((async () => {
    const cached = await caches.match(req);
    const network = fetch(req).then(async (res) => {
      if (res && res.ok) {
        const c = await caches.open(RUNTIME);
        c.put(req, res.clone());
      }
      return res;
    }).catch(() => null);
    return cached || (await network) || new Response('', {status: 504});
  })());
});

self.addEventListener('message', (e) => {
  const d = e.data || {};
  if (d.type === 'SAVE_URLS') {
    e.waitUntil((async () => {
      const c = await caches.open(SAVED);
      for (const u of d.urls || []) {
        try { await c.add(new Request(u, {cache: 'reload'})); } catch (err) {}
      }
      if (e.source) e.source.postMessage({type: 'SAVED', urls: d.urls || []});
    })());
  }
  if (d.type === 'REMOVE_URL') {
    e.waitUntil((async () => {
      const c = await caches.open(SAVED);
      await c.delete(d.url, {ignoreSearch: true});
    })());
  }
  if (d.type === 'SKIP_WAITING') self.skipWaiting();
  if (d.type === 'CLEAN') {
    e.waitUntil((async () => {
      const keys = await caches.keys();
      await Promise.all(keys.map((k) => {
        if (k === SHELL || k === RUNTIME || k === SAVED) return null;
        if (k.indexOf('hala-shell-') === 0 || k.indexOf('hala-runtime-') === 0) return caches.delete(k);
        return null;
      }));
    })());
  }
});
"""


def service_worker():
    ver = version()
    with open(os.path.join(HERE, "sw.js"), "w", encoding="utf-8") as f:
        f.write(SW % {"ver": ver})
    return ver


CLIENT_JS = r"""/* هلا بالخليج — عميل PWA (مولّد آليًا) */
(function () {
  var KEY_THEME = 'hala_theme', KEY_FS = 'hala_fs', KEY_SAVED = 'hala_saved';
  var root = document.documentElement;

  function ls(k, d) { try { return localStorage.getItem(k) || d; } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function saved() { try { return JSON.parse(ls(KEY_SAVED, '[]')); } catch (e) { return []; } }
  function saveSaved(v) { lsSet(KEY_SAVED, JSON.stringify(v)); }

  // ---------- المظهر وحجم الخط
  function applyTheme() {
    var t = ls(KEY_THEME, 'dark');
    root.setAttribute('data-theme', t);
    var m = document.querySelector('meta[name=theme-color]');
    if (m) m.setAttribute('content', t === 'light' ? '#F7F5F0' : '#0A0A0A');
  }
  function applyFs() {
    var f = ls(KEY_FS, '1');
    root.style.setProperty('--hala-zoom', f);
  }
  applyTheme(); applyFs();

  function buildPanel() {
    if (document.getElementById('halapwa')) return;
    var wrap = document.createElement('div');
    wrap.id = 'halapwa';
    wrap.className = 'pwa-panel';
    wrap.setAttribute('hidden', '');
    wrap.innerHTML =
      '<div class="pwa-card" role="dialog" aria-label="إعدادات التطبيق">' +
      '<h3>إعدادات التطبيق</h3>' +
      '<div class="pwa-row"><span>المظهر</span><span class="pwa-seg">' +
      '<button type="button" data-theme="dark">داكن</button>' +
      '<button type="button" data-theme="light">فاتح</button></span></div>' +
      '<div class="pwa-row"><span>حجم الخط</span><span class="pwa-seg">' +
      '<button type="button" data-fs="0.92">صغير</button>' +
      '<button type="button" data-fs="1">عادي</button>' +
      '<button type="button" data-fs="1.12">كبير</button></span></div>' +
      '<p class="pwa-note">الإعدادات محفوظة على جهازك فقط.</p>' +
      '<button type="button" class="pwa-close">إغلاق</button></div>';
    document.body.appendChild(wrap);
    wrap.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t === wrap || t.className === 'pwa-close') { wrap.setAttribute('hidden', ''); return; }
      if (t.dataset && t.dataset.theme) { lsSet(KEY_THEME, t.dataset.theme); applyTheme(); paintSeg(); }
      if (t.dataset && t.dataset.fs) { lsSet(KEY_FS, t.dataset.fs); applyFs(); paintSeg(); }
      if (t.dataset && t.dataset.copy) {
        var url = t.dataset.copy, done = function () { t.textContent = 'تم النسخ ✓'; };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(done).catch(function () {});
        }
      }
    });
    function paintSeg() {
      wrap.querySelectorAll('[data-theme]').forEach(function (b) {
        b.classList.toggle('on', b.dataset.theme === ls(KEY_THEME, 'dark'));
      });
      wrap.querySelectorAll('[data-fs]').forEach(function (b) {
        b.classList.toggle('on', b.dataset.fs === ls(KEY_FS, '1'));
      });
    }
    wrap.__paint = paintSeg;
  }

  function openPanel() {
    buildPanel();
    var w = document.getElementById('halapwa');
    w.__paint();
    w.removeAttribute('hidden');
  }

  // ---------- التثبيت
  var deferred = null;
  var UA = navigator.userAgent || '';

  function isIOS() {
    return /iPad|iPhone|iPod/.test(UA) ||
      (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  }
  function isAndroid() { return /Android/i.test(UA); }
  function isInApp() {
    return /; wv\)|FBAN|FBAV|FB_IAB|Instagram|Line\/|TikTok|Snapchat|MicroMessenger|GSA\//i.test(UA);
  }
  function installed() {
    return window.matchMedia('(display-mode: standalone)').matches ||
      window.navigator.standalone === true;
  }
  function installBtns() {
    return [].slice.call(document.querySelectorAll('[data-install]'));
  }
  function markInstalled() {
    installBtns().forEach(function (b) {
      b.classList.add('is-installed');
      b.textContent = 'التطبيق مثبّت على جهازك ✓';
      b.setAttribute('aria-disabled', 'true');
    });
    document.body.classList.add('pwa-standalone');
  }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferred = e;
  });
  window.addEventListener('appinstalled', function () {
    deferred = null;
    markInstalled();
  });

  var G_SHARE = '<svg viewBox="0 0 24 24" width="21" height="21" aria-hidden="true"><path d="M12 3v11M8 7l4-4 4 4M6 12v7h12v-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var G_PLUS = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="4" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 8.5v7M8.5 12h7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  var G_BACK = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var G_BOOK = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M6 4h12v16l-6-4-6 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>';

  function sheet(inner) {
    buildPanel();
    var w = document.getElementById('halapwa');
    w.innerHTML = '<div class="pwa-card pwa-sheet" role="dialog" aria-modal="true" aria-label="تثبيت التطبيق">' + inner +
      '<button type="button" class="pwa-close">إغلاق</button></div>';
    w.removeAttribute('hidden');
  }

  function iosSheet() {
    sheet('<h3>تثبيت «هلا بالخليج» على الآيفون</h3>' +
      '<div class="pwa-illus">' +
      '<div class="pwa-mock"><div class="pwa-mockbar"><span class="pwa-glyph">' + G_BACK + '</span>' +
      '<span class="pwa-glyph hl">' + G_SHARE + '</span><span class="pwa-glyph">' + G_BOOK + '</span></div>' +
      '<span class="pwa-cap">١ — زر المشاركة في شريط سفاري تحت</span></div>' +
      '<div class="pwa-mock"><div class="pwa-rowitem">نسخ الرابط</div>' +
      '<div class="pwa-rowitem hl">' + G_PLUS + ' إضافة إلى الشاشة الرئيسية</div>' +
      '<div class="pwa-rowitem">إضافة إلى المفضلة</div>' +
      '<span class="pwa-cap">٢ — اختار «إضافة إلى الشاشة الرئيسية» وبعدها «إضافة»</span></div>' +
      '</div>' +
      '<p class="pwa-note">آيفون ما بيدعمش تثبيت بضغطة واحدة من الموقع. الخطوات دي بتتعمل مرة واحدة من سفاري، وبعدها الأيقونة تفضل على الشاشة الرئيسية. لو الموقع مفتوح من جوه تطبيق تاني، اختار «فتح في سفاري» الأول.</p>');
  }

  function androidSheet() {
    sheet('<h3>تثبيت «هلا بالخليج» على أندرويد</h3>' +
      '<div class="pwa-illus"><div class="pwa-mock">' +
      '<div class="pwa-rowitem">سجل التصفح</div>' +
      '<div class="pwa-rowitem hl">' + G_PLUS + ' تثبيت التطبيق</div>' +
      '<div class="pwa-rowitem">الإعدادات</div>' +
      '<span class="pwa-cap">من قائمة النقاط الثلاث ⋮ أعلى كروم</span></div></div>' +
      '<p class="pwa-note">لو ظهرت نافذة التثبيت من المتصفح، اضغط «تثبيت». ولو النافذة ما ظهرتش، يبقى التثبيت من قائمة المتصفح زي ما هو موضح.</p>');
  }

  function desktopSheet() {
    sheet('<h3>تثبيت «هلا بالخليج» على الكمبيوتر</h3>' +
      '<div class="pwa-illus"><div class="pwa-mock">' +
      '<div class="pwa-rowitem">نسخ الرابط</div>' +
      '<div class="pwa-rowitem hl">' + G_PLUS + ' تثبيت هلا بالخليج</div>' +
      '<span class="pwa-cap">من قائمة ⋮ في كروم أو إيدج، أو أيقونة التثبيت في شريط العنوان</span></div></div>' +
      '<p class="pwa-note">التطبيق بيفتح في نافذة مستقلة زي أي برنامج، والمقالات المحفوظة بتفتح من غير إنترنت.</p>');
  }

  function inAppSheet() {
    sheet('<h3>افتح الموقع في المتصفح الأول</h3>' +
      '<p class="pwa-note" style="margin-top:0">إنت فاتح الموقع من جوه تطبيق تاني (إنستجرام أو فيسبوك أو غيره). المتصفح اللي جوه التطبيقات ما بيدعمش تثبيت التطبيقات، فلازم تفتح الموقع في كروم أو سفاري.</p>' +
      '<div class="pwa-illus"><div class="pwa-mock">' +
      '<div class="pwa-rowitem hl">' + G_SHARE + ' فتح في المتصفح / Open in Chrome</div>' +
      '<span class="pwa-cap">من قائمة التطبيق اللي إنت فيه، أو انسخ العنوان تحت</span></div></div>' +
      '<button type="button" class="pwa-copy" data-copy="' + (location.origin || 'https://halabalkhaleej.github.io') + '">انسخ عنوان الموقع</button>');
  }

  function doPrompt() {
    var d = deferred;
    if (!d) { return false; }
    deferred = null;
    d.prompt();
    d.userChoice.then(function (r) {
      if (r && r.outcome === 'accepted') markInstalled();
    }).catch(function () {});
    return true;
  }

  function startInstall() {
    // كل فرع لازم يشتغل جوه ضغطة المستخدم نفسها: prompt() ما بيشتغلش من setTimeout
    if (installed()) { markInstalled(); return; }
    if (isInApp()) { inAppSheet(); return; }
    if (doPrompt()) { return; }
    if (isIOS()) { iosSheet(); return; }
    if (isAndroid()) { androidSheet(); return; }
    desktopSheet();
  }

  document.addEventListener('click', function (ev) {
    var t = ev.target;
    if (!t) return;
    var hit = t.closest ? t.closest('[data-install]') : null;
    if (hit) { ev.preventDefault(); startInstall(); return; }
    if (t.id === 'setbtn') { openPanel(); }
  });

  // ---------- الحفظ للقراءة دون إنترنت
  function articleURL() { return location.pathname.split('/').pop(); }

  function paintSaveBtn() {
    var b = document.getElementById('savebtn');
    if (!b) return;
    var on = saved().some(function (x) { return x.u === articleURL(); });
    b.textContent = on ? '✓ محفوظ للقراءة دون إنترنت' : '⤓ حفظ للقراءة دون إنترنت';
    b.classList.toggle('on', on);
  }

  document.addEventListener('click', function (ev) {
    var b = ev.target;
    if (!b || b.id !== 'savebtn') return;
    var u = articleURL();
    var list = saved();
    var i = -1;
    list.forEach(function (x, k) { if (x.u === u) i = k; });
    if (i >= 0) {
      list.splice(i, 1);
      if (navigator.serviceWorker && navigator.serviceWorker.controller) {
        navigator.serviceWorker.controller.postMessage({type: 'REMOVE_URL', url: u});
      }
      saveSaved(list); paintSaveBtn(); return;
    }
    var title = (document.querySelector('h1') || {}).textContent || document.title;
    var img = (document.querySelector('article img, .artimg, img') || {}).src || '';
    list.unshift({u: u, t: title.trim(), d: new Date().toISOString().slice(0, 10)});
    saveSaved(list);
    paintSaveBtn();
    if (navigator.serviceWorker && navigator.serviceWorker.controller) {
      var urls = [u].concat(img && img.indexOf(location.origin) === 0 ? [img] : []);
      navigator.serviceWorker.controller.postMessage({type: 'SAVE_URLS', urls: urls});
    }
  });

  // ---------- قائمة المحفوظات (صفحة المفضلة)
  function paintSavedList() {
    var box = document.getElementById('offlinelist');
    if (!box) return;
    var list = saved();
    if (!list.length) {
      box.innerHTML = '<li class="pwa-empty">ما فيش مقالات محفوظة للقراءة دون إنترنت بعد. افتح أي خبر واضغط «حفظ للقراءة دون إنترنت».</li>';
      return;
    }
    box.innerHTML = list.map(function (x) {
      return '<li><a href="' + x.u + '">' + x.t + '</a> <span class="pwa-date">' + x.d + '</span></li>';
    }).join('');
  }

  // ---------- تسجيل الـservice worker
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('sw.js').then(function (reg) {
        reg.addEventListener('updatefound', function () {
          var nw = reg.installing;
          if (!nw) return;
          nw.addEventListener('statechange', function () {
            if (nw.state === 'installed' && navigator.serviceWorker.controller) {
              nw.postMessage({type: 'SKIP_WAITING'});
            }
          });
        });
      }).catch(function () {});
      navigator.serviceWorker.addEventListener('message', function (e) {
        if (e.data && e.data.type === 'SAVED') paintSaveBtn();
      });
      navigator.serviceWorker.ready.then(function () {
        if (navigator.serviceWorker.controller) {
          navigator.serviceWorker.controller.postMessage({type: 'CLEAN'});
        }
      });
    });
  }

  function offlineBar(on) {
    var el = document.getElementById('offlinebar');
    if (on && !el) {
      el = document.createElement('div');
      el.id = 'offlinebar';
      el.className = 'offlinebar';
      el.textContent = 'أنت غير متصل بالإنترنت — الصفحات المحفوظة بتفتح عادي.';
      document.body.insertBefore(el, document.body.firstChild);
    } else if (!on && el) {
      el.remove();
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    offlineBar(!navigator.onLine);
    window.addEventListener('offline', function () { offlineBar(true); });
    window.addEventListener('online', function () { offlineBar(false); });
    if (installed()) markInstalled();
    paintSaveBtn();
    paintSavedList();
    window.addEventListener('online', function () {
      var n = document.getElementById('offlinebar');
      if (n) n.setAttribute('hidden', '');
    });
  });
})();
"""


OFFLINE_BODY = """<p class="crumbs"><a href="index.html">الرئيسية</a> ‹ <span>دون إنترنت</span></p>
<h1 class="astro-h1">أنت غير متصل بالإنترنت</h1>
<p class="astro-lead">الصفحة اللي بتحاول تفتحها مش محفوظة على جهازك. الصفحات اللي زرتها قبل كده، والمقالات اللي حفظتها للقراءة دون إنترنت، بتفتح عادي من غير شبكة.</p>
<div class="cgrid">
<div class="cbox"><h3>جرّب</h3><ul>
<li><a href="favourites.html">المفضلة والمحفوظات</a></li>
<li><a href="index.html">الصفحة الرئيسية</a></li>
<li><a href="gold-sa.html">أسعار الذهب والعملات</a></li>
</ul></div>
<div class="cbox"><h3>إزاي تحفظ خبرًا للقراءة دون إنترنت</h3><p>افتح الخبر وأنت متصل، واضغط «حفظ للقراءة دون إنترنت». الخبر وصورته هيتخزنوا على جهازك ويفتحوا من غير شبكة.</p></div>
</div>"""


def client_js():
    with open(os.path.join(HERE, "pwa.js"), "w", encoding="utf-8") as f:
        f.write(CLIENT_JS)


def build():
    icons()
    splash()
    manifest()
    client_js()
    ver = service_worker()
    return ver
