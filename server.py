# Habit tracker + Journal. Servidor local con Python estándar (no hay que instalar nada).
import json, sqlite3, os, uuid, webbrowser, mimetypes, zipfile, threading, time, glob
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(DIR, "datos.db")
IMG = os.path.join(DIR, "imagenes")
PORT = 8765
COLECCIONES = {"trades", "dias", "config", "notas", "tareas", "objetivos", "finanzas", "muro"}

def db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS docs (col TEXT, id TEXT, data TEXT, PRIMARY KEY (col, id))")
    return con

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
    tmp = os.path.join(DIR, "copia-tmp.db")
    src, dst = sqlite3.connect(DB), sqlite3.connect(tmp)
    src.backup(dst)  # copia consistente aunque la app esté escribiendo
    src.close(); dst.close()
    ruta = os.path.join(carpeta, time.strftime("copia-%Y-%m-%d_%H%M.zip"))
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp, "datos.db")
        for f in glob.glob(os.path.join(IMG, "*")):
            z.write(f, os.path.join("imagenes", os.path.basename(f)))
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

class H(BaseHTTPRequestHandler):
    def responder(self, cuerpo, tipo="application/json; charset=utf-8", codigo=200):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo if isinstance(cuerpo, bytes) else cuerpo.encode("utf-8"))

    def partes(self):
        p = self.path.split("?")[0].strip("/").split("/")
        return p + [None] * (3 - len(p))

    def do_GET(self):
        a, b, c = self.partes()
        if a == "":
            with open(os.path.join(DIR, "index.html"), "rb") as f:
                return self.responder(f.read(), "text/html; charset=utf-8")
        if a == "manual":
            with open(os.path.join(DIR, "MANUAL.md"), "rb") as f:
                return self.responder(f.read(), "text/plain; charset=utf-8")
        if a == "img" and b and os.path.basename(b) == b:
            ruta = os.path.join(IMG, b)
            if os.path.isfile(ruta):
                with open(ruta, "rb") as f:
                    return self.responder(f.read(), mimetypes.guess_type(ruta)[0] or "application/octet-stream")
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
        a, b, c = self.partes()
        cuerpo = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if a == "api" and b == "copia":
            try:
                return self.responder(json.dumps({"ruta": hacer_copia()}, ensure_ascii=False))
            except Exception as e:
                return self.responder(json.dumps({"error": str(e)}, ensure_ascii=False), codigo=500)
        if a == "api" and b == "img":
            ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp"}.get(self.headers.get("Content-Type"))
            if not ext:
                return self.send_error(400, "Solo imágenes")
            os.makedirs(IMG, exist_ok=True)
            nombre = uuid.uuid4().hex + ext
            with open(os.path.join(IMG, nombre), "wb") as f:
                f.write(cuerpo)
            return self.responder(json.dumps({"url": "/img/" + nombre}))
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
        a, b, c = self.partes()
        if a == "api" and b in COLECCIONES and c:
            with db() as con:
                con.execute("DELETE FROM docs WHERE col=? AND id=?", (b, c))
            return self.responder("{}")
        self.send_error(404)

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    db().close()
    threading.Thread(target=copias_semanales, daemon=True).start()
    # shortcut: solo se abre en este PC; cambiar "127.0.0.1" por "0.0.0.0" para usarlo desde otro PC de la wifi
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(f"App abierta en http://localhost:{PORT}  (cierra esta ventana para apagarla)")
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open(f"http://localhost:{PORT}")
    srv.serve_forever()
