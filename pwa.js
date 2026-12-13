/* هلا بالخليج — عميل PWA (مولّد آليًا) */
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
