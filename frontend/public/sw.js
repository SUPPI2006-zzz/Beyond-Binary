const CACHE_NAME = 'beyond-binary-v6-shell';
const SHELL_ASSETS = [
  '/',
  '/offline.html',
  '/manifest.webmanifest',
  '/icons/icon.svg',
  '/icons/icon-maskable.svg',
];

const PUBLIC_CACHEABLE_API_PREFIXES = [
  '/api/skills',
  '/api/roles',
  '/api/journey/modules',
  '/api/journey/games',
  '/api/journey/experiments',
  '/api/issuer/public-keys',
];

const NEVER_CACHE_API_PREFIXES = [
  '/api/assessments',
  '/api/auth',
  '/api/admin',
  '/api/privacy',
  '/api/recruiters',
  '/api/placement',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  if (url.pathname.startsWith('/api/')) {
    const blocked = NEVER_CACHE_API_PREFIXES.some((p) => url.pathname.startsWith(p));
    const cacheable = !blocked && PUBLIC_CACHEABLE_API_PREFIXES.some((p) => url.pathname.startsWith(p));
    event.respondWith(
      fetch(req)
        .then((resp) => {
          if (resp.ok && cacheable) {
            const clone = resp.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, clone)).catch(() => {});
          }
          return resp;
        })
        .catch(() => (cacheable ? caches.match(req) : new Response(JSON.stringify({ error: { message: 'Offline' } }), { status: 503, headers: { 'Content-Type': 'application/json' } })))
    );
    return;
  }

  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req).catch(() => caches.match(req).then((c) => c || caches.match('/offline.html')))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => cached || fetch(req).catch(() => caches.match('/offline.html')))
  );
});
