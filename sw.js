// Service worker : l'application fonctionne hors ligne, et se met à jour en arrière-plan.
const VERSION = 'pid-4a3f98ec86';
const FILES = ["./", "index.html", "manifest.webmanifest", "FB_PID_Pedago.scl", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png", "icons/favicon-32.png", "fonts/geist-400.woff2", "fonts/geist-500.woff2", "fonts/geist-600.woff2", "fonts/geist-700.woff2", "fonts/geist-mono-500.woff2", "fonts/geist-mono-600.woff2", "fonts/noto-sans-math.woff2"];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  e.respondWith(caches.open(VERSION).then(c => c.match(r, {ignoreSearch: true}).then(hit => {
    const net = fetch(r).then(res => { if (res.ok) c.put(r, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  })));
});
