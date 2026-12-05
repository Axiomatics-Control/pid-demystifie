// Service worker du PID démystifié, version 1.1.2
// Hors ligne : tout est servi depuis le cache de la version installée.
// Mise à jour : la nouvelle version se télécharge en arrière-plan et attend
// que l'utilisateur appuie sur « Mettre à jour » (message SKIP_WAITING).
const CACHE = 'pid-1.1.2-21fb8ac3';
const FILES = ["./", "index.html", "manifest.webmanifest", "FB_PID_Pedago.scl", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png", "icons/favicon-32.png", "fonts/geist-400.woff2", "fonts/geist-500.woff2", "fonts/geist-600.woff2", "fonts/geist-700.woff2", "fonts/geist-mono-500.woff2", "fonts/geist-mono-600.woff2", "fonts/noto-sans-math.woff2"];
self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await caches.open(CACHE);
    await c.addAll(FILES.map(u => new Request(u, {cache: 'reload'})));
    // Installations de la 1.0.0 (sans bouton de mise à jour) : on passe directement à cette version.
    const old = await caches.keys();
    if (old.some(k => /^pid-[0-9a-f]{10}$/.test(k))) self.skipWaiting();
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('pid-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('message', e => { if (e.data === 'SKIP_WAITING') self.skipWaiting(); });
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || u.pathname.endsWith('/version.json')) return;
  if (u.pathname.endsWith('/manifest.webmanifest')) {
    e.respondWith(fetch(r).catch(() => caches.open(CACHE).then(c => c.match(r, {ignoreSearch: true}))));
    return;
  }
  e.respondWith(caches.open(CACHE)
    .then(c => c.match(r, {ignoreSearch: true}))
    .then(hit => hit || fetch(r)));
});
