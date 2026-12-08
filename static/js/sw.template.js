/* Taittiriya service worker: the site works offline.
   Pages: network first, falling back to the copy kept from the last visit.
   CSS, JS, fonts, icons: cache first. "Save for offline" (reader.js) sends a
   list of pages to keep. VERSION changes with every build. */
const VERSION = '__VERSION__';
const BASE = '__BASE__';
const STATIC = 'tt-static-' + VERSION, PAGES = 'tt-pages', FONTS = 'tt-fonts';
const CORE = __CORE__;

self.addEventListener('install', ev => {
  ev.waitUntil(caches.open(STATIC).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', ev => {
  ev.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k.startsWith('tt-static-') && k !== STATIC).map(k => caches.delete(k))
  )).then(() => self.clients.claim()));
});

function networkFirst(req) {
  return fetch(req).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(PAGES).then(c => c.put(req, copy)); }
    return res;
  }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match(BASE + 'offline/')));
}
function cacheFirst(req, name) {
  return caches.match(req).then(hit => hit || fetch(req).then(res => {
    if (res.ok || res.type === 'opaque') { const copy = res.clone(); caches.open(name).then(c => c.put(req, copy)); }
    return res;
  }));
}

self.addEventListener('fetch', ev => {
  const req = ev.request, url = new URL(req.url);
  if (req.method !== 'GET') return;
  if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    ev.respondWith(cacheFirst(req, FONTS)); return;
  }
  if (url.origin !== location.origin || !url.pathname.startsWith(BASE)) return;
  if (req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/ps.html') || url.pathname.endsWith('/pada.html') || url.pathname.includes('/pagefind/')) {
    ev.respondWith(networkFirst(req)); return;
  }
  ev.respondWith(cacheFirst(req, STATIC));
});

/* reader.js: {type:'save', urls:[...]} -> progress messages {done, total} */
self.addEventListener('message', ev => {
  if (!ev.data || ev.data.type !== 'save') return;
  const urls = ev.data.urls, port = ev.ports[0];
  let done = 0, failed = 0, i = 0;
  const report = () => { if (port && (done % 5 === 0 || done === urls.length)) port.postMessage({ done, total: urls.length, failed }); };
  ev.waitUntil(caches.open(PAGES).then(c => {
    const worker = () => {
      if (i >= urls.length) return Promise.resolve();
      const u = urls[i++];
      return c.match(u).then(hit => hit || c.add(u)).catch(() => { failed++; })
        .then(() => { done++; report(); return worker(); });
    };
    return Promise.all([worker(), worker(), worker(), worker()]);
  }));
});
