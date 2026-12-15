const key = "civic-shell-913-3";
self.addEventListener("install", (e) =>
  e.waitUntil(
    (async () => {
      const cache = await caches.open(key);
      const page = await fetch("/", { cache: "reload" });
      const html = await page.clone().text();
      await cache.addAll(
        [...html.matchAll(/"(\/assets\/[^"]+)"/g)].map((x) => x[1]),
      );
      await cache.put("/", page);
      await self.skipWaiting();
    })(),
  ),
);
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (
    url.origin === location.origin &&
    e.request.method === "GET" &&
    (url.pathname === "/" || url.pathname.startsWith("/assets/"))
  )
    e.respondWith(
      fetch(e.request).catch(async () =>
        (await caches.open(key)).match(e.request),
      ),
    );
});
