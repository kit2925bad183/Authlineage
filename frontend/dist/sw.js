const CACHE_NAME = "authlineage-pwa-v1.0.0-rc1";
const STATIC_ASSETS = [
  "/",
  "/index.html",
  "/favicon.svg",
  "/logo.svg",
  "/logo-symbol.svg",
  "/logo-dark.svg",
  "/pwa-192x192.svg",
  "/pwa-512x512.svg",
  "/manifest.webmanifest",
  "/offline.html"
];

// Install Event: Cache Core App Shell
self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(STATIC_ASSETS);
    }).then(() => self.skipWaiting())
  );
});

// Activate Event: Clean Stale Caches
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          if (key !== CACHE_NAME) {
            return caches.delete(key);
          }
        })
      );
    }).then(() => self.clients.claim())
  );
});

// Fetch Event: Stale-While-Revalidate for Static Assets, Exclude /api/ Completely
self.addEventListener("fetch", (event) => {
  const requestUrl = new URL(event.request.url);

  // CRITICAL SECURITY RULE: Never intercept, mock, or cache API requests
  if (requestUrl.pathname.startsWith("/api")) {
    return;
  }

  // Handle navigation requests (HTML pages)
  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request).catch(() => {
        return caches.match("/offline.html");
      })
    );
    return;
  }

  // Handle static assets
  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      if (cachedResponse) {
        // Fetch update in background
        fetch(event.request).then((networkResponse) => {
          if (networkResponse && networkResponse.status === 200) {
            caches.open(CACHE_NAME).then((cache) => {
              cache.put(event.request, networkResponse);
            });
          }
        }).catch(() => {});
        return cachedResponse;
      }
      return fetch(event.request);
    })
  );
});
