/* The build plugin substitutes the version and the complete asset list. */
const CACHE = "dancefloor-shell-__BUILD_VERSION__";
const ASSETS = __PRECACHE_ASSETS__;
const ASSET_SET = new Set(ASSETS);
const INDEX = "/index.html";

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(ASSETS.map((url) => new Request(url, { cache: "reload", credentials: "omit" })));
  })());
});

// Do not take over a running game without a deliberate user action.
self.addEventListener("message", (event) => {
  if (event.data?.type === "SKIP_WAITING") event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const older = (await caches.keys()).filter(
      (name) => name.startsWith("dancefloor-shell-") && name !== CACHE,
    );
    // Retain one prior version for older tabs' lazy-loaded chunks.
    for (const name of older.slice(0, -1)) await caches.delete(name);
    await self.clients.claim();
  })());
});

function isAppRoute(path) {
  // All server-side API, admin, static, media and unknown file paths are bypassed.
  return path === "/" || /^\/(?:connexion|inscription|recherche|profil|mentions-legales|cgu|confidentialite|contact)\/?$/.test(path)
    || /^\/listes\/[^/]+(?:\/(?:jouer|editer))?\/?$/.test(path)
    || /^\/utilisateurs\/[^/]+\/?$/.test(path);
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (request.mode === "navigate" && isAppRoute(url.pathname)) {
    // Serve the same version of HTML and JS until the next worker activates.
    event.respondWith((async () => {
      const cache = await caches.open(CACHE);
      return (await cache.match(INDEX)) || fetch(request);
    })());
    return;
  }

  if (ASSET_SET.has(url.pathname)) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE);
      return (await cache.match(url.pathname)) || fetch(request);
    })());
  }
  else if (url.pathname.startsWith("/assets/")) {
    event.respondWith((async () => {
      for (const name of await caches.keys()) {
        if (!name.startsWith("dancefloor-shell-")) continue;
        const response = await (await caches.open(name)).match(url.pathname);
        if (response) return response;
      }
      return fetch(request);
    })());
  }
  // No generic runtime caching. Never cache API, auth, media, or admin responses.
});
