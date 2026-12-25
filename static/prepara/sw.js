// Apenas recursos públicos do Prepara. Nunca armazenar POST, relatórios ou dados do portal.
const prefix = 'prepara-estudo-';
const version = prefix + '4';
const shell = [
  '/prepara',
  '/static/prepara/manifest.webmanifest',
  '/static/mp/base.css',
  '/static/mp/nuno.css',
  '/static/mp/questao.css',
  '/static/mp/trilha.css',
  '/static/prepara/style.css',
  '/static/mp/app.js',
  '/static/mp/vivo.js',
  '/static/prepara/conteudo.js',
  '/static/prepara/planner.js',
  '/static/prepara/app.js',
  '/static/prepara.js',
  '/static/icones.svg',
  '/static/icone-nuno.png',
  '/static/fontes/montserrat-900i.woff2',
  '/static/fontes/plus-jakarta-sans.woff2',
];
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(version).then((cache) => cache.addAll(shell)));
});
self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys.filter((key) => key.startsWith(prefix) && key !== version).map((key) => caches.delete(key)),
      );
      await self.clients.claim();
    })(),
  );
});
self.addEventListener('fetch', (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (
    req.method !== 'GET' ||
    url.origin !== self.location.origin ||
    !shell.includes(url.pathname) ||
    url.search
  )
    return;
  // A sessão já instalada abre mesmo durante uma conexão lenta.
  const cache = caches.open(version);
  const refresh = fetch(req).then(async (response) => {
    if (response.ok && !response.redirected && !response.headers.get('cache-control')?.includes('no-store')) {
      const copy = response.clone();
      await cache.then((c) => c.put(req, copy)).catch(() => {});
    }
    return response;
  });
  event.waitUntil(
    refresh.then(
      () => {},
      () => {},
    ),
  );
  event.respondWith(cache.then((c) => c.match(req)).then((cached) => cached || refresh));
});
