// Draagkracht PWA Service Worker
// Versienummer — bij elke deploy ophogen zodat oude caches worden opgeruimd
const CACHE_VERSION = 'v1';
const STATIC_CACHE = `draagkracht-static-${CACHE_VERSION}`;
const API_CACHE = `draagkracht-api-${CACHE_VERSION}`;

// App shell: alle assets die nodig zijn om de UI te tonen
const APP_SHELL_URLS = [
  '/periode',
  '/dashboard',
  '/templates',
  '/categorieen',
  '/instellingen',
  '/backup',
  '/static/css/app.css',
  '/static/js/app.js',
  '/static/js/period.js',
  '/static/js/dashboard.js',
  '/static/js/templates.js',
  '/static/manifest.json',
];

// CDN assets — apart gecachet zodat een CDN-storing de install niet blokkeert
const CDN_URLS = [
  'https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css',
  'https://cdn.jsdelivr.net/npm/chart.js@4',
];


// ── INSTALL: precache de app shell ──────────────────────────────────────────
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE).then(async (cache) => {
      // Lokale assets altijd precachen (falen = install mislukt)
      await cache.addAll(APP_SHELL_URLS);

      // CDN assets proberen te cachen (falen = niet fataal)
      await Promise.allSettled(
        CDN_URLS.map(url =>
          fetch(url, { mode: 'cors' })
            .then(res => res.ok ? cache.put(url, res) : null)
            .catch(() => console.warn('CDN precache mislukt:', url))
        )
      );
    })
  );
  // Sla wachttijd over, activeer direct
  self.skipWaiting();
});


// ── ACTIVATE: ruim oude caches op ───────────────────────────────────────────
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys
          .filter((key) => key !== STATIC_CACHE && key !== API_CACHE)
          .map((key) => caches.delete(key))
      );
    })
  );
  // Neem direct controle over alle open tabs
  self.clients.claim();
});


// ── FETCH: routing per request type ─────────────────────────────────────────
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);

  // Alleen GET requests cachen
  if (event.request.method !== 'GET') return;

  // API requests: network-first, met cache fallback
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(networkFirstWithCache(event.request, API_CACHE));
    return;
  }

  // Static assets + CDN + HTML pagina's: cache-first, met network fallback
  event.respondWith(cacheFirstWithNetwork(event.request, STATIC_CACHE));
});


// ── Strategie: network-first (voor API) ─────────────────────────────────────
async function networkFirstWithCache(request, cacheName) {
  try {
    const response = await fetch(request);
    // Alleen succesvolle responses cachen
    if (response.ok) {
      const cache = await caches.open(cacheName);
      cache.put(request, response.clone());
    }
    return response;
  } catch (err) {
    // Netwerk mislukt: probeer cache
    const cached = await caches.match(request);
    if (cached) return cached;
    // Geen cache beschikbaar: return offline JSON response
    return new Response(
      JSON.stringify({ detail: 'Geen internetverbinding. Probeer het later opnieuw.' }),
      {
        status: 503,
        headers: { 'Content-Type': 'application/json' },
      }
    );
  }
}


// ── Strategie: cache-first (voor static assets) ────────────────────────────
async function cacheFirstWithNetwork(request, cacheName) {
  const cached = await caches.match(request);
  if (cached) return cached;

  try {
    const response = await fetch(request);
    // Cache succesvolle responses voor toekomstig gebruik
    if (response.ok) {
      const cache = await caches.open(cacheName);
      cache.put(request, response.clone());
    }
    return response;
  } catch (err) {
    // Offline en niet gecachet: toon minimale offline pagina
    if (request.mode === 'navigate') {
      return new Response(
        `<!DOCTYPE html>
<html lang="nl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Offline – Draagkracht</title>
  <style>
    body { font-family: system-ui, sans-serif; display: flex; align-items: center;
           justify-content: center; min-height: 100vh; margin: 0; background: #f5f6f8;
           color: #1e3a5f; text-align: center; }
    .offline { max-width: 400px; padding: 2rem; }
    h1 { font-size: 3rem; margin: 0; }
    p { font-size: 1.1rem; color: #666; }
    button { background: #1e3a5f; color: white; border: none; padding: 0.75rem 1.5rem;
             border-radius: 8px; font-size: 1rem; cursor: pointer; margin-top: 1rem; }
  </style>
</head>
<body>
  <div class="offline">
    <h1>📡</h1>
    <h2>Je bent offline</h2>
    <p>Controleer je internetverbinding en probeer het opnieuw.</p>
    <button onclick="location.reload()">Opnieuw proberen</button>
  </div>
</body>
</html>`,
        {
          status: 503,
          headers: { 'Content-Type': 'text/html; charset=utf-8' },
        }
      );
    }
    // Niet-navigatie request (CSS/JS die niet gecachet is): lege 503
    return new Response('Offline', { status: 503 });
  }
}
