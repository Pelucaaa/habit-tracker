// Mi espacio: permite abrir la app sin conexión (móvil fuera de casa). Los datos van aparte (localStorage + sincronización).
const CACHE = "mi-espacio-v1";
const BASE = ["/", "/manual", "/manifest.json", "/icon-192.png", "/icon-512.png"];
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(BASE)).catch(() => {})); });
self.addEventListener("activate", e => e.waitUntil(clients.claim()));

const conTiempo = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(no, ms))]);
async function guardar(req, res) { if (res && (res.ok || res.type == "opaque")) (await caches.open(CACHE)).put(req, res.clone()); return res; }

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method != "GET" || url.pathname.startsWith("/api/")) return; // los datos nunca se cachean aquí
  if (url.origin == location.origin && url.pathname.startsWith("/img/")) {
    // imágenes: primero la copia guardada
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(res => guardar(e.request, res))));
  } else if (url.origin == location.origin) {
    // la app: primero la versión nueva del PC; si no hay conexión en 3 s, la guardada
    const key = url.pathname == "/" ? "/" : e.request;
    e.respondWith(conTiempo(fetch(e.request), 3000).then(res => guardar(key, res)).catch(() => caches.match(key)));
  } else if (/fonts\.(googleapis|gstatic)\.com/.test(url.host)) {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(res => guardar(e.request, res))));
  }
});
