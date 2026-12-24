// Only for copies on a web server: keeps the game on this computer after the first visit, so that it starts without internet too.
// It gives what it has at once and looks for a newer version behind the scenes; that one is there the next time.
const NAME = 'headlights', FILES = ['./', 'headlights.html'];
self.addEventListener('install', (e) => e.waitUntil(caches.open(NAME).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== self.location.origin) return;
  e.respondWith((async () => {
    const box = await caches.open(NAME), have = await box.match(e.request, { ignoreSearch: true }), fresh = fetch(e.request).then((r) => { if (r.ok && r.status === 200) box.put(e.request, r.clone()); return r; });
    if (!have) return fresh; e.waitUntil(fresh.catch(() => {})); return have;
  })());
});
