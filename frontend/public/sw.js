const CACHE_NAME = "campuseye-shell-v2";
const APP_SHELL = ["/", "/manifest.webmanifest"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  // API calls must report their actual network result. Returning the cached
  // HTML shell here would turn a connection error into a false successful API response.
  if (url.pathname === "/api" || url.pathname.startsWith("/api/")) return;
  const navigation = request.mode === "navigate";
  const staticAsset = ["script", "style", "image", "font", "manifest"].includes(request.destination);
  if (!navigation && !staticAsset) return;

  event.respondWith(
    fetch(request).then((response) => {
      if (response.ok) {
        const copy = response.clone();
        event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)));
      }
      return response;
    }).catch(async () => {
      const cached = await caches.match(request);
      if (cached) return cached;
      // Only a page navigation can use the offline document. Missing scripts,
      // styles and other assets must never receive HTML in their place.
      return navigation ? (await caches.match("/")) || Response.error() : Response.error();
    })
  );
});
