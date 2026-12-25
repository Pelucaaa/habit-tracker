// Mi espacio: permite abrir la app sin conexión (móvil fuera de casa). Los datos van aparte (localStorage + sincronización).
const CACHE = "mi-espacio-v2";
const BASE = ["/", "/manual", "/manifest.json", "/icon-192.png", "/icon-512.png"];
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(BASE)).catch(() => {})); });
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k != CACHE).map(k => caches.delete(k)))).then(() => clients.claim())));

const conTiempo = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(no, ms))]);
async function guardar(req, res) { if (res && (res.ok || res.type == "opaque")) (await caches.open(CACHE)).put(req, res.clone()); return res; }

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method != "GET" || url.pathname.startsWith("/api/")) return; // los datos nunca se cachean aquí
  if (url.origin == location.origin && url.pathname.startsWith("/img/")) {
    // imágenes: primero la copia guardada
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(res => guardar(e.request, res))));
  } else if (url.origin == location.origin) {
    // la app: primero la versión del PC (en casa responde al momento); si en 1,2 s no contesta (fuera de casa), la guardada
    const key = url.pathname == "/" ? "/" : e.request;
    const red = fetch(e.request).then(res => guardar(key, res));
    e.respondWith(conTiempo(red, 1200).catch(() => caches.match(key).then(c => c || red)));
  } else if (/fonts\.(googleapis|gstatic)\.com/.test(url.host)) {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(res => guardar(e.request, res))));
  }
});
