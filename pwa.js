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
  var standalone = window.matchMedia('(display-mode: standalone)').matches ||
    window.navigator.standalone === true;

  function isIOS() {
    return /iPad|iPhone|iPod/.test(navigator.userAgent) && !window.MSStream;
  }
  function isSafari() {
    return isIOS() && /Safari/.test(navigator.userAgent) && !/CriOS|FxiOS|EdgiOS/.test(navigator.userAgent);
  }
  function showInstall() {
    var b = document.getElementById('installbtn');
    if (!b || standalone) return;
    b.removeAttribute('hidden');
  }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferred = e;
    showInstall();
  });
  window.addEventListener('appinstalled', function () {
    var b = document.getElementById('installbtn');
    if (b) b.setAttribute('hidden', '');
    deferred = null;
  });

  function iosSheet() {
    buildPanel();
    var w = document.getElementById('halapwa');
    w.innerHTML = '<div class="pwa-card" role="dialog" aria-label="تثبيت التطبيق">' +
      '<h3>تثبيت «هلا بالخليج» على الآيفون</h3>' +
      '<ol class="pwa-steps"><li>افتح الموقع في متصفح سفاري.</li>' +
      '<li>اضغط زر المشاركة (المربع مع السهم لأعلى).</li>' +
      '<li>اختر «إضافة إلى الشاشة الرئيسية».</li>' +
      '<li>اضغط «إضافة» — هيظهر التطبيق بأيقونته.</li></ol>' +
      '<p class="pwa-note">التثبيت على الآيفون يدوي من سفاري، ولا يمكن لأي موقع تشغيله بضغطة واحدة.</p>' +
      '<button type="button" class="pwa-close">إغلاق</button></div>';
    w.removeAttribute('hidden');
  }

  function androidSheet() {
    buildPanel();
    var w = document.getElementById('halapwa');
    w.innerHTML = '<div class="pwa-card" role="dialog" aria-label="تثبيت التطبيق">' +
      '<h3>تثبيت «هلا بالخليج» على أندرويد</h3>' +
      '<ol class="pwa-steps"><li>افتح الموقع في كروم.</li>' +
      '<li>اضغط قائمة النقاط الثلاث أعلى المتصفح.</li>' +
      '<li>اختر «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية».</li></ol>' +
      '<p class="pwa-note">لو الزر ما ظهرش تلقائيًا، استخدم قائمة المتصفح.</p>' +
      '<button type="button" class="pwa-close">إغلاق</button></div>';
    w.removeAttribute('hidden');
  }

  document.addEventListener('click', function (ev) {
    var t = ev.target;
    if (!t || !t.id) return;
    if (t.id === 'installbtn') {
      if (deferred) {
        deferred.prompt();
        deferred.userChoice.then(function () { deferred = null; });
      } else if (isIOS()) { iosSheet(); }
      else { androidSheet(); }
    }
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
    if (standalone) document.body.classList.add('pwa-standalone');
    if (isIOS() && isSafari()) showInstall();
    paintSaveBtn();
    paintSavedList();
    window.addEventListener('online', function () {
      var n = document.getElementById('offlinebar');
      if (n) n.setAttribute('hidden', '');
    });
  });
})();
