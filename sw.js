/* هلا بالخليج — service worker (مولّد آليًا، لا يُعدّل يدويًا) */
const VERSION = '202612120425-93b15cfd';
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
