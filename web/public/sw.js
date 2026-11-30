/* Service worker Postdoc Immuno Europe : hors-ligne + notifications push. */
const VERSION = "v4-postdoc";
const SHELL = `shell-${VERSION}`;
const DATA = `data-${VERSION}`;

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(SHELL).then((c) => c.addAll(["./", "./index.html", "./manifest.webmanifest", "./icons/icon.svg", "./icons/icon-192.png"]).catch(() => undefined)),
  );
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => ![SHELL, DATA].includes(k)).map((k) => caches.delete(k)))).then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // tuiles OSM, Supabase : pas de cache
  if (url.pathname.includes("/api/")) return;
  // données : réseau d'abord, cache en secours (consultation hors connexion)
  if (url.pathname.includes("/data/") || url.pathname.endsWith("config.json")) {
    e.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(DATA).then((c) => c.put(url.pathname, copy));
          }
          return res;
        })
        .catch(() => caches.match(url.pathname, { cacheName: DATA }).then((r) => r || new Response(JSON.stringify({ error: "hors connexion" }), { status: 503, headers: { "Content-Type": "application/json" } }))),
    );
    return;
  }
  // application : cache d'abord, mise à jour en arrière-plan
  e.respondWith(
    caches.match(req).then((hit) => {
      const net = fetch(req)
        .then((res) => {
          if (res.ok && (url.pathname.match(/\.(js|css|svg|png|webmanifest|html)$/) || url.pathname.endsWith("/"))) {
            const copy = res.clone();
            caches.open(SHELL).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(() => hit || caches.match("./index.html"));
      return hit || net;
    }),
  );
});

self.addEventListener("push", (e) => {
  let d = { title: "Postdoc Immuno Europe", body: "Nouvel emploi postdoctoral", url: "#/nouveautes" };
  try { d = { ...d, ...e.data.json() }; } catch { /* texte brut */ }
  e.waitUntil(self.registration.showNotification(d.title, { body: d.body, icon: "./icons/icon-192.png", badge: "./icons/icon-192.png", data: { url: d.url }, tag: d.url }));
});

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const target = new URL("./" + (e.notification.data?.url || ""), self.registration.scope).href;
  e.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
      for (const c of list) if ("focus" in c) { c.navigate(target); return c.focus(); }
      return self.clients.openWindow(target);
    }),
  );
});
