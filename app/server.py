# Habit tracker + Journal. Servidor local con Python estándar (no hay que instalar nada).
import json, sqlite3, os, sys, uuid, webbrowser, mimetypes, zipfile, threading, time, glob, socket, ipaddress, gzip, hashlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

APP = os.path.dirname(os.path.abspath(__file__))  # código
DIR = os.path.dirname(APP)  # carpeta principal
DATOS = os.path.join(DIR, "datos")
DB = os.path.join(DATOS, "datos.db")
IMG = os.path.join(DIR, "imagenes")
TIPOS_IMG = ("trades", "muro", "modelos", "portadas")  # subcarpetas de imagenes
PORT = 8790  # 8765 lo usa Phonebox
ESTATICOS = {"sw.js": "text/javascript", "manifest.json": "application/manifest+json", "icon-192.png": "image/png", "icon-512.png": "image/png"}
COLECCIONES = {"trades", "dias", "config", "notas", "tareas", "objetivos", "finanzas", "muro", "rutinas"}

def db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS docs (col TEXT, id TEXT, data TEXT, PRIMARY KEY (col, id))")
    con.execute("CREATE TABLE IF NOT EXISTS borrados (col TEXT, id TEXT, m INTEGER, PRIMARY KEY (col, id))")
    return con

def aplicar(con, c):
    """Sincronización: gana el cambio más reciente (campo m, en ms)."""
    col, id_, m = c.get("col"), str(c.get("id") or ""), int(c.get("m") or 0)
    if col not in COLECCIONES or not id_:
        return
    fila = con.execute("SELECT data FROM docs WHERE col=? AND id=?", (col, id_)).fetchone()
    borr = con.execute("SELECT m FROM borrados WHERE col=? AND id=?", (col, id_)).fetchone()
    actual = max(int(json.loads(fila[0]).get("_m") or 0) if fila else 0, borr[0] if borr else 0)
    if m < actual:
        return
    if c.get("doc") is None:
        con.execute("DELETE FROM docs WHERE col=? AND id=?", (col, id_))
        con.execute("INSERT OR REPLACE INTO borrados VALUES (?,?,?)", (col, id_, m))
    else:
        doc = dict(c["doc"], id=id_, _m=m)
        con.execute("INSERT OR REPLACE INTO docs VALUES (?,?,?)", (col, id_, json.dumps(doc, ensure_ascii=False)))
        con.execute("DELETE FROM borrados WHERE col=? AND id=?", (col, id_))

def ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # no envía nada, solo elige la tarjeta de red
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None

COPIAS_MAX = 8

def carpeta_copias():
    with db() as con:
        fila = con.execute("SELECT data FROM docs WHERE col='config' AND id='main'").fetchone()
    carpeta = ((json.loads(fila[0]).get("copias") or {}).get("carpeta") or "").strip() if fila else ""
    return os.path.expanduser(carpeta) or os.path.join(DIR, "copias")

def ultima_copia(carpeta):
    zips = sorted(glob.glob(os.path.join(carpeta, "copia-*.zip")), key=os.path.getmtime)
    return zips[-1] if zips else None

def hacer_copia():
    carpeta = carpeta_copias()
    os.makedirs(carpeta, exist_ok=True)
    tmp = os.path.join(DATOS, "copia-tmp.db")
    src, dst = sqlite3.connect(DB), sqlite3.connect(tmp)
    src.backup(dst)  # copia consistente aunque la app esté escribiendo
    src.close(); dst.close()
    ruta = os.path.join(carpeta, time.strftime("copia-%Y-%m-%d_%H%M.zip"))
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp, "datos.db")
        for f in glob.glob(os.path.join(IMG, "**", "*"), recursive=True):
            if os.path.isfile(f):
                z.write(f, os.path.relpath(f, DIR))
    os.remove(tmp)
    for viejo in sorted(glob.glob(os.path.join(carpeta, "copia-*.zip")), key=os.path.getmtime)[:-COPIAS_MAX]:
        os.remove(viejo)
    return ruta

def copias_semanales():
    while True:
        try:
            u = ultima_copia(carpeta_copias())
            if not u or time.time() - os.path.getmtime(u) > 7 * 86400:
                print("Copia de seguridad guardada en", hacer_copia())
        except Exception as e:
            print("No se pudo hacer la copia de seguridad:", e)
        time.sleep(3600)

# Telegram: todo el bot está en mayordomo.py
from mayordomo import tg_leer, tg_guardar, tg_api, tg_enviar, mensaje, tg_programados, tg_escuchar
import mayordomo

def vigilar_cambios(srv):
    """Si se actualiza server.py o mayordomo.py, la app se reinicia sola (ya no hace falta cerrarla y abrirla)."""
    archivos = [os.path.join(APP, f) for f in ("server.py", "mayordomo.py")]
    marca = lambda: [os.path.getmtime(f) if os.path.exists(f) else 0 for f in archivos]
    antes = marca()
    while True:
        time.sleep(10)
        if marca() != antes:
            time.sleep(3)  # por si aún se está copiando
            print(time.strftime("%Y-%m-%d %H:%M"), "Código actualizado: reinicio la app")
            srv.reiniciar = True
            srv.shutdown()  # el hilo principal sale de serve_forever y abre la nueva versión
            return

def reiniciar(srv):
    srv.server_close()  # libera el puerto antes de abrir la nueva
    import subprocess
    subprocess.Popen([sys.executable, os.path.join(APP, "server.py")], cwd=DIR, env=dict(os.environ, NO_BROWSER="1"),
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    os._exit(0)

class H(BaseHTTPRequestHandler):
    def responder(self, cuerpo, tipo="application/json; charset=utf-8", codigo=200, cache="no-store"):
        if not isinstance(cuerpo, bytes):
            cuerpo = cuerpo.encode("utf-8")
        marca = f'"{hashlib.md5(cuerpo).hexdigest()}"' if cache == "no-cache" else None  # si no ha cambiado, no se vuelve a mandar
        if marca and self.headers.get("If-None-Match") == marca:
            codigo, cuerpo = 304, b""
        comprimir = len(cuerpo) > 1000 and not tipo.startswith("image/") and "gzip" in (self.headers.get("Accept-Encoding") or "")
        if comprimir:
            cuerpo = gzip.compress(cuerpo, 5)
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", cache)
        if marca:
            self.send_header("ETag", marca)
        if comprimir:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.cors()
        self.end_headers()
        self.wfile.write(cuerpo)

    def cors(self):
        # Si el PC cambia de IP, el móvil puede seguir con la app abierta en la IP antigua:
        # se le deja hablar con la nueva. Solo para la propia app en una IP de casa (nunca para webs de internet).
        o = self.headers.get("Origin") or ""
        try:
            host, puerto = o.split("://", 1)[1].rsplit(":", 1)
            ok = o.startswith("http://") and puerto == str(PORT) and ipaddress.ip_address(host).is_private
        except (IndexError, ValueError):
            ok = False
        if ok:
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        if not self.permitido():
            return self.send_error(403)
        self.send_response(204); self.cors(); self.end_headers()

    def partes(self):
        p = self.path.split("?")[0].strip("/").split("/")
        return (p + [None] * 3)[:3]

    def permitido(self):
        # solo este PC y aparatos de la wifi de casa (IPs privadas)
        try:
            ip = ipaddress.ip_address(self.client_address[0])
            return ip.is_private or ip.is_loopback
        except ValueError:
            return False

    def handle_one_request(self):
        try:
            return super().handle_one_request()
        except ConnectionError:  # el navegador cerró antes de terminar
            self.close_connection = True

    def do_GET(self):
        if not self.permitido():
            return self.send_error(403)
        a, b, c = self.partes()
        if a in ESTATICOS and not b:
            with open(os.path.join(APP, a), "rb") as f:
                return self.responder(f.read(), ESTATICOS[a], cache="no-cache")
        if a == "api" and b == "red":
            return self.responder(json.dumps({"ip": ip_local(), "puerto": PORT}))
        if a == "":
            with open(os.path.join(APP, "index.html"), "rb") as f:
                return self.responder(f.read(), "text/html; charset=utf-8", cache="no-cache")
        if a == "manual":
            with open(os.path.join(DIR, "MANUAL.md"), "rb") as f:
                return self.responder(f.read(), "text/plain; charset=utf-8", cache="no-cache")
        if a == "img" and b:
            if b in TIPOS_IMG and c:
                rutas = [os.path.join(IMG, b, os.path.basename(c))]
            else:  # dirección antigua sin subcarpeta (p. ej. guardada en el móvil)
                rutas = [os.path.join(IMG, t, os.path.basename(b)) for t in ("",) + TIPOS_IMG]
            ruta = next((r for r in rutas if os.path.isfile(r)), None)
            if ruta:
                with open(ruta, "rb") as f:
                    return self.responder(f.read(), mimetypes.guess_type(ruta)[0] or "application/octet-stream", cache="public, max-age=31536000, immutable")  # cada imagen tiene su nombre: no cambia
        if a == "api" and b == "telegram":
            st = tg_leer()
            return self.responder(json.dumps({"token": bool(st.get("token")), "chat": bool(st.get("chat")), "bot": st.get("bot"), "error": st.get("error")}, ensure_ascii=False))
        if a == "api" and b == "copia":
            u = ultima_copia(carpeta_copias())
            return self.responder(json.dumps({"carpeta": carpeta_copias(), "ultima": os.path.getmtime(u) if u else None}))
        if a == "api" and b == "todo":
            with db() as con:
                todo = {k: [] for k in COLECCIONES}
                for col, data in con.execute("SELECT col, data FROM docs"):
                    todo[col].append(json.loads(data))
            return self.responder(json.dumps(todo, ensure_ascii=False))
        self.send_error(404)

    def do_POST(self):
        if not self.permitido():
            return self.send_error(403)
        a, b, c = self.partes()
        cuerpo = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if a == "api" and b == "sync":
            try:
                cambios = json.loads(cuerpo).get("cambios") or []
            except Exception:
                return self.send_error(400)
            with db() as con:
                for ch in cambios:
                    aplicar(con, ch)
            return self.responder(json.dumps({"ok": len(cambios)}))
        if a == "api" and b == "apagar":
            if not ipaddress.ip_address(self.client_address[0]).is_loopback:
                return self.send_error(403, "Solo desde el PC")
            self.responder("{}")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if a == "api" and b == "telegram":
            try:
                datos = json.loads(cuerpo or b"{}")
                if c == "token":
                    tok = str(datos.get("token") or "").strip()
                    yo = tg_api("getMe", token=tok)  # comprueba que el token vale
                    tg_guardar({"token": tok, "bot": yo.get("username"), "chat": None})
                elif c == "prueba":
                    tg_enviar(mensaje(datos.get("tipo") or "noche"))
                elif c == "desconectar":
                    tg_guardar({"chat": None})
                else:
                    return self.send_error(404)
                st = tg_leer()
                return self.responder(json.dumps({"ok": True, "token": bool(st.get("token")), "chat": bool(st.get("chat")), "bot": st.get("bot"), "error": st.get("error")}, ensure_ascii=False))
            except Exception as e:
                return self.responder(json.dumps({"error": str(e)}, ensure_ascii=False), codigo=400)
        if a == "api" and b == "copia":
            try:
                return self.responder(json.dumps({"ruta": hacer_copia()}, ensure_ascii=False))
            except Exception as e:
                return self.responder(json.dumps({"error": str(e)}, ensure_ascii=False), codigo=500)
        if a == "api" and b == "img":
            ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp"}.get(self.headers.get("Content-Type"))
            if not ext:
                return self.send_error(400, "Solo imágenes")
            tipo = self.path.partition("?tipo=")[2]
            if tipo not in TIPOS_IMG:
                tipo = "trades"
            os.makedirs(os.path.join(IMG, tipo), exist_ok=True)
            nombre = uuid.uuid4().hex + ext
            with open(os.path.join(IMG, tipo, nombre), "wb") as f:
                f.write(cuerpo)
            return self.responder(json.dumps({"url": f"/img/{tipo}/{nombre}"}))
        if a == "api" and b in COLECCIONES:
            try:
                doc = json.loads(cuerpo)
                assert isinstance(doc, dict)
            except Exception:
                return self.send_error(400)
            doc["id"] = str(doc.get("id") or uuid.uuid4().hex)
            with db() as con:
                con.execute("INSERT OR REPLACE INTO docs VALUES (?,?,?)", (b, doc["id"], json.dumps(doc, ensure_ascii=False)))
            return self.responder(json.dumps(doc, ensure_ascii=False))
        self.send_error(404)

    def do_DELETE(self):
        if not self.permitido():
            return self.send_error(403)
        a, b, c = self.partes()
        if a == "api" and b in COLECCIONES and c:
            with db() as con:
                con.execute("DELETE FROM docs WHERE col=? AND id=?", (b, c))
            return self.responder("{}")
        self.send_error(404)

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    if sys.stdout is None:  # abierta sin ventana (pythonw): los mensajes van a registro.log
        sys.stdout = sys.stderr = open(os.path.join(DATOS, "registro.log"), "a", encoding="utf-8", buffering=1)
    abrir = lambda: os.environ.get("NO_BROWSER") or webbrowser.open(f"http://localhost:{PORT}")
    try:
        socket.create_connection(("127.0.0.1", PORT), timeout=1).close()
        ocupado = True
    except OSError:
        ocupado = False
    if ocupado:
        try:  # ¿es esta app ya abierta o es otro programa?
            from urllib.request import urlopen
            nuestra = "puerto" in json.loads(urlopen(f"http://127.0.0.1:{PORT}/api/red", timeout=2).read())
        except Exception:
            nuestra = False
        if nuestra:
            abrir()  # ya estaba abierta: solo abre el navegador
            sys.exit()
        aviso = f"El puerto {PORT} lo está usando otro programa. Ciérralo o cambia PORT en server.py."
        print(aviso)
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, aviso, "Mi espacio", 0x30)
        sys.exit(1)
    ThreadingHTTPServer.allow_reuse_address = os.name != "nt"  # en Windows evita abrir dos a la vez
    try:
        # 0.0.0.0 = también la wifi de casa (para el móvil); fuera de la red privada se rechaza
        srv = ThreadingHTTPServer(("0.0.0.0", PORT), H)
    except OSError as e:
        print("No se pudo abrir el puerto", PORT, e)
        raise
    os.makedirs(DATOS, exist_ok=True)  # recién descargada no hay carpeta de datos
    db().close()
    threading.Thread(target=copias_semanales, daemon=True).start()
    mayordomo.HACER_COPIA = hacer_copia  # para el comando "copia" del bot
    threading.Thread(target=tg_programados, daemon=True).start()
    threading.Thread(target=tg_escuchar, daemon=True).start()
    threading.Thread(target=vigilar_cambios, args=(srv,), daemon=True).start()
    print(time.strftime("%Y-%m-%d %H:%M"), f"App abierta en http://localhost:{PORT} · móvil: http://{ip_local()}:{PORT}")
    abrir()
    srv.reiniciar = False
    srv.serve_forever()
    if srv.reiniciar:
        reiniciar(srv)
