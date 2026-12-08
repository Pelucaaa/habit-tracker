# Habit tracker + Journal. Servidor local con Python estándar (no hay que instalar nada).
import json, sqlite3, os, sys, uuid, webbrowser, mimetypes, zipfile, threading, time, glob, socket, ipaddress, html, datetime
from urllib.request import urlopen, Request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(DIR, "datos.db")
IMG = os.path.join(DIR, "imagenes")
PORT = 8790  # 8765 lo usa Phonebox
ESTATICOS = {"sw.js": "text/javascript", "manifest.json": "application/manifest+json", "icon-192.png": "image/png", "icon-512.png": "image/png"}
COLECCIONES = {"trades", "dias", "config", "notas", "tareas", "objetivos", "finanzas", "muro"}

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

# ---------- Telegram: el bot "Mayordomo" te escribe tus tareas ----------
# El token y tu chat se guardan solo en telegram.json (en este PC, no se sube a GitHub).
TG = os.path.join(DIR, "telegram.json")
TG_LOCK = threading.Lock()
# días: 0 = lunes … 6 = domingo. tipo "noche" = lo que queda de hoy + mañana; "manana" = lo de hoy
TG_DEF = {"activo": True, "envios": [{"dias": [0, 1, 2, 3, 4], "hora": "20:00", "tipo": "noche"},
                                     {"dias": [5, 6], "hora": "09:00", "tipo": "manana"},
                                     {"dias": [5, 6], "hora": "19:00", "tipo": "noche"}]}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

def tg_leer():
    try:
        with open(TG, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def tg_guardar(cambios):
    with TG_LOCK:
        d = tg_leer(); d.update(cambios)
        with open(TG, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        return d

def tg_api(metodo, datos=None, timeout=15, token=None):
    token = token or tg_leer().get("token")
    if not token:
        raise RuntimeError("Falta el token del bot")
    req = Request(f"https://api.telegram.org/bot{token}/{metodo}", data=json.dumps(datos or {}).encode(), headers={"Content-Type": "application/json"})
    r = json.loads(urlopen(req, timeout=timeout).read())
    if not r.get("ok"):
        raise RuntimeError(r.get("description") or "Error de Telegram")
    return r["result"]

def tg_enviar(texto, chat=None):
    chat = chat or tg_leer().get("chat")
    if not chat:
        raise RuntimeError("Aún no has mandado /start al bot")
    return tg_api("sendMessage", {"chat_id": chat, "text": texto, "parse_mode": "HTML", "disable_web_page_preview": True})

def leer_todo():
    todo = {"tareas": [], "dias": {}, "config": {}, "objetivos": []}
    with db() as con:
        for col, data in con.execute("SELECT col, data FROM docs WHERE col IN ('tareas','dias','config','objetivos')"):
            d = json.loads(data)
            if col == "dias": todo["dias"][d.get("id")] = d
            elif col == "config": todo["config"] = d
            else: todo[col].append(d)
    return todo

def tg_cfg():
    t = leer_todo()["config"].get("telegram") or {}
    return {**TG_DEF, **t}

def fecha_txt(d):
    return f"{DIAS[d.weekday()]} {d.day} {MESES[d.month - 1]}"

def mensaje(tipo, ahora=None):
    ahora = ahora or datetime.datetime.now()
    hoy, man = ahora.date(), ahora.date() + datetime.timedelta(days=1)
    h, m_ = hoy.isoformat(), man.isoformat()
    lun = (hoy - datetime.timedelta(days=hoy.weekday())).isoformat()
    t = leer_todo(); e = html.escape
    tareas = t["tareas"]
    de = lambda f: [x for x in tareas if not x.get("semana") and x.get("fecha") == f]
    pend = lambda l: [x for x in l if not x.get("hecha") and not x.get("fallida")]
    atrasadas = [x for x in tareas if not x.get("semana") and (x.get("fecha") or "") < h and not x.get("hecha") and not x.get("fallida")]
    semana = pend([x for x in tareas if x.get("semana") == lun])
    lista = lambda l: "\n".join(f"• {e(x.get('texto', ''))}" for x in l)
    habs = [x for x in t["config"].get("habitos", []) if x.get("tipo") != "auto"]
    vals = (t["dias"].get(h) or {}).get("h", {})
    def hecho(x):
        v = vals.get(x.get("id"))
        if x.get("tipo") == "num":
            try: return v is not None and float(v) >= float(x.get("objetivo") or 0)
            except (TypeError, ValueError): return False
        return v is True
    hechos_h = [x for x in habs if hecho(x)]
    habtxt = (f"\n<b>Hábitos</b> ({len(hechos_h)}/{len(habs)})\n" + "\n".join(("✅ " if hecho(x) else "⬜ ") + e(x.get("nombre", "")) for x in sorted(habs, key=lambda x: not hecho(x)))) if habs else ""
    obj = lambda f: [o for o in t["objetivos"] if o.get("fecha") == f]
    out = []
    if tipo == "manana":
        out.append(f"☀️ <b>Buenos días.</b> Hoy, {fecha_txt(hoy)}:")
        hoyl = pend(de(h))
        out.append(f"\n<b>Tareas de hoy</b>\n{lista(hoyl)}" if hoyl else "\nNo tienes tareas apuntadas para hoy.")
        if atrasadas: out.append(f"\n<b>Pendientes de otros días</b>\n{lista(atrasadas)}")
        if semana: out.append(f"\n<b>Esta semana</b>\n{lista(semana)}")
        for o in obj(h): out.append(f"\n🎯 Hoy acaba: <b>{e(o.get('titulo', ''))}</b>")
        if habtxt: out.append(habtxt)
    else:
        out.append(f"🌙 <b>Resumen de hoy</b>, {fecha_txt(hoy)}")
        hoyl = pend(de(h)) + atrasadas
        hechas = [x for x in de(h) if x.get("hecha")]
        if hoyl: out.append(f"\n<b>Te queda por hacer</b>\n{lista(hoyl)}")
        elif hechas and len(hechas) == len(de(h)): out.append(f"\n✅ Has hecho todas las tareas de hoy ({len(hechas)}).")
        fall = [x for x in de(h) if x.get("fallida") and not x.get("hecha")]
        if fall: out.append(f"\n<b>Marcadas como no hechas</b>\n{lista(fall)}")
        if habtxt: out.append(habtxt)
        if semana: out.append(f"\n<b>Esta semana{' (acaba hoy)' if hoy.weekday() == 6 else ''}</b>\n{lista(semana)}")
        manl = pend(de(m_))
        out.append(f"\n📅 <b>Mañana</b>, {fecha_txt(man)}\n{lista(manl)}" if manl else f"\n📅 <b>Mañana</b>: nada apuntado.")
        for o in obj(m_): out.append(f"🎯 Mañana acaba: <b>{e(o.get('titulo', ''))}</b>")
    return "\n".join(out)

def tg_programados():
    """Cada medio minuto mira si toca enviar algo. Si el PC se enciende tarde, solo manda lo del día (hasta 4 h tarde)."""
    while True:
        try:
            st = tg_leer()
            if st.get("token") and st.get("chat"):
                c, ahora = tg_cfg(), datetime.datetime.now()
                if c.get("activo"):
                    enviados = st.get("enviados") or {}
                    for env in c.get("envios") or []:
                        try:
                            hh, mm = map(int, str(env.get("hora", "")).split(":"))
                        except ValueError:
                            continue
                        hora = ahora.replace(hour=hh, minute=mm, second=0, microsecond=0)
                        clave = f"{env.get('tipo')}-{hh:02d}:{mm:02d}"
                        if ahora.weekday() in (env.get("dias") or []) and hora <= ahora < hora + datetime.timedelta(hours=4) and enviados.get(clave) != ahora.date().isoformat():
                            enviados[clave] = ahora.date().isoformat()
                            tg_guardar({"enviados": enviados})
                            tg_enviar(mensaje(env.get("tipo")))
                            print(time.strftime("%Y-%m-%d %H:%M"), "Telegram: enviado", clave)
        except Exception as e:
            print("Telegram:", e)
        time.sleep(30)

def tg_escuchar():
    """Recoge /start (para saber a qué chat escribir) y los comandos /hoy y /resumen."""
    offset, listo = None, None
    while True:
        st = tg_leer()
        if not st.get("token"):
            time.sleep(20); continue
        try:
            if listo != st.get("token"):  # al arrancar: comprueba el bot y quita un posible webhook (si no, no llegan mensajes)
                yo = tg_api("getMe")
                tg_api("deleteWebhook")
                tg_guardar({"bot": yo.get("username"), "error": None})
                print(time.strftime("%Y-%m-%d %H:%M"), "Telegram: escuchando como @" + str(yo.get("username")))
                listo = st.get("token")
            for u in tg_api("getUpdates", {"timeout": 25, "offset": offset}, timeout=35):
                offset = u["update_id"] + 1
                msg = u.get("message") or {}
                chat, txt = (msg.get("chat") or {}).get("id"), (msg.get("text") or "").strip().lower()
                print(time.strftime("%Y-%m-%d %H:%M"), "Telegram: recibido", txt[:20])
                if not chat: continue
                mio = tg_leer().get("chat")
                if not mio and not txt.startswith("/start"):
                    txt = "/start"  # el primer mensaje que le escribas conecta el bot
                if txt.startswith("/start"):
                    if mio and mio != chat:
                        tg_enviar("Este bot ya está conectado con otra persona.", chat); continue
                    tg_guardar({"chat": chat})
                    tg_enviar("👋 Hola, soy tu <b>Mayordomo</b>. Ya estamos conectados.\nTe escribiré tus tareas a las horas que pongas en Configuración → Telegram.\n\nComandos: /hoy (lo de hoy) y /resumen (lo que te queda y lo de mañana).", chat)
                elif chat == mio and txt.startswith("/hoy"):
                    tg_enviar(mensaje("manana"))
                elif chat == mio and txt.startswith("/resumen"):
                    tg_enviar(mensaje("noche"))
        except Exception as e:
            print(time.strftime("%Y-%m-%d %H:%M"), "Telegram (escuchar):", repr(e))
            tg_guardar({"error": f"{type(e).__name__}: {e}"})
            time.sleep(30)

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
        except (ConnectionResetError, BrokenPipeError):
            self.close_connection = True

    def do_GET(self):
        if not self.permitido():
            return self.send_error(403)
        a, b, c = self.partes()
        if a in ESTATICOS and not b:
            with open(os.path.join(DIR, a), "rb") as f:
                return self.responder(f.read(), ESTATICOS[a])
        if a == "api" and b == "red":
            return self.responder(json.dumps({"ip": ip_local(), "puerto": PORT}))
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
        sys.stdout = sys.stderr = open(os.path.join(DIR, "registro.log"), "a", encoding="utf-8", buffering=1)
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
    db().close()
    threading.Thread(target=copias_semanales, daemon=True).start()
    threading.Thread(target=tg_programados, daemon=True).start()
    threading.Thread(target=tg_escuchar, daemon=True).start()
    print(time.strftime("%Y-%m-%d %H:%M"), f"App abierta en http://localhost:{PORT} · móvil: http://{ip_local()}:{PORT}")
    abrir()
    srv.serve_forever()
