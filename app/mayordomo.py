# Mayordomo: el bot de Telegram de la app. Viene apagado: se enciende en Configuración → Avisos.
# Te escribe tus tareas y avisos, y le puedes escribir para apuntar cosas (tareas, hábitos, trades, gastos…).
# El token y tu chat se guardan solo en telegram.json (en este PC, no se sube a GitHub).
import json, os, threading, time, html, datetime, uuid, re, unicodedata, sqlite3
from urllib.request import urlopen, Request

DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # carpeta principal
DB = os.path.join(DIR, "datos", "datos.db")
TG = os.path.join(DIR, "datos", "telegram.json")
LOCK = threading.Lock()
# días: 0 = lunes … 6 = domingo. tipo "noche" = lo que queda de hoy + mañana; "manana" = lo de hoy
TG_DEF = {"activo": False, "envios": [{"dias": [0, 1, 2, 3, 4], "hora": "20:00", "tipo": "noche"},
                                     {"dias": [5, 6], "hora": "09:00", "tipo": "manana"},
                                     {"dias": [5, 6], "hora": "19:00", "tipo": "noche"}]}
ALERTAS_DEF = {"aperturas": True, "riesgo": True, "objetivos": True, "semanal": True}
RIESGO_DEF = {"limite": 2, "perdidas": 2, "cooldown": 20, "maxTrades": 2}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
e = html.escape
HACER_COPIA = None  # server.py pone aquí su función de copia de seguridad

# ---------- archivo telegram.json ----------
def tg_leer():
    try:
        with open(TG, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def tg_guardar(cambios):
    with LOCK:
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

def tg_enviar(texto, chat=None, botones=None):
    chat = chat or tg_leer().get("chat")
    if not chat:
        raise RuntimeError("Aún no le has escrito al bot")
    if isinstance(texto, tuple): texto, botones = texto
    datos = {"chat_id": chat, "text": texto, "parse_mode": "HTML", "disable_web_page_preview": True}
    if botones: datos["reply_markup"] = botones
    return tg_api("sendMessage", datos)

# ---------- datos de la app ----------
def con():
    return sqlite3.connect(DB)

def leer_todo():
    t = {"tareas": [], "dias": {}, "config": {}, "objetivos": [], "trades": [], "finanzas": []}
    with con() as c:
        for col, data in c.execute("SELECT col, data FROM docs WHERE col IN ('tareas','dias','config','objetivos','trades','finanzas')"):
            d = json.loads(data)
            if col == "dias": t["dias"][d.get("id")] = d
            elif col == "config": t["config"] = d
            else: t[col].append(d)
    global _T; _T = t
    return t
_T = None

def guardar_doc(col, doc):
    """Guarda como si lo hubieras hecho en la app: el móvil y el PC lo ven al sincronizar."""
    doc = dict(doc)
    doc["id"] = str(doc.get("id") or uuid.uuid4().hex[:12])
    doc["_m"] = int(time.time() * 1000)
    with con() as c:
        c.execute("INSERT OR REPLACE INTO docs VALUES (?,?,?)", (col, doc["id"], json.dumps(doc, ensure_ascii=False)))
        c.execute("DELETE FROM borrados WHERE col=? AND id=?", (col, doc["id"]))
    return doc

def tg_cfg(t=None):
    c = (t or leer_todo())["config"].get("telegram") or {}
    c = {**TG_DEF, **c}
    c["alertas"] = {**ALERTAS_DEF, **(c.get("alertas") or {})}
    return c

def riesgo(t):
    return {**RIESGO_DEF, **(t["config"].get("riesgo") or {})}

def hoy_dt(): return datetime.datetime.now()
def iso(d): return d.isoformat()
def lunes(d): return d - datetime.timedelta(days=d.weekday())
def fecha_txt(d): return f"{DIAS[d.weekday()]} {d.day} {MESES[d.month - 1]}"

def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")

def num(x):
    try: return float(str(x).replace(",", "."))
    except (TypeError, ValueError): return None

def fmt_r(r): return f"{'+' if r > 0 else ''}{round(r, 2):g}R"

# ---------- hábitos ----------
def habitos(t): return [x for x in t["config"].get("habitos", []) if x.get("tipo") != "auto"]

def hab_hecho(h, v):
    if h.get("tipo") == "num":
        if h.get("max"):  # "no pasar de la meta"
            return v is not None and v != "" and (num(v) or 0) <= (num(h.get("objetivo")) or 0)
        return v is not None and (num(v) or 0) >= (num(h.get("objetivo")) or 0)
    if h.get("tipo") == "tiempo":  # minutos; objetivo en horas (opcional)
        return (num(v) or 0) > 0 and (num(v) or 0) >= 60 * (num(h.get("objetivo")) or 0)
    return v is True

def minutos(txt):
    """Minutos a partir de lo que escribes: 2, 2.5, 2h, 1h30, 1:30, 90 min, media hora, 2 horas y media. None si no es un tiempo."""
    s = sin_acentos(str(txt)).strip()
    if s in ("media hora", "media"): return 30
    m = re.fullmatch(r"(?:una\s+)?hora y media", s)
    if m: return 90
    m = re.fullmatch(r"(\d+)\s*(?:h|horas?)\s*y\s*media", s)
    if m: return int(m.group(1)) * 60 + 30
    m = re.fullmatch(r"(\d+)\s*(?:h|horas?|:)\s*(?:y\s*)?(\d{1,2})\s*(?:m|min|minutos?)?", s)
    if m: return int(m.group(1)) * 60 + int(m.group(2))
    m = re.fullmatch(r"(\d+)\s*(?:m|min|mins|minutos?)", s)
    if m: return int(m.group(1))
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(?:h|hs|horas?)?", s)
    return round(60 * num(m.group(1).replace(",", "."))) if m else None

def fmt_min(v):
    v = int(num(v) or 0); h, m = divmod(v, 60)
    return (f"{h} h" if h else "") + (" " if h and m else "") + (f"{m} min" if m or not h else "")

def hab_valor(h, v):  # "7 h", "20 pág", "1 h 30 min"; vacío si no hay nada apuntado
    if isinstance(v, bool) or not isinstance(v, (int, float)): return ""
    if h.get("tipo") == "tiempo": return fmt_min(v) if v else ""
    return f"{v:g} {h.get('unidad') or ''}".strip() if h.get("tipo") == "num" else ""

def hab_dia(t, fecha):
    return (t["dias"].get(fecha) or {}).get("h", {})

def descansa(h, fecha):  # hábitos "Solo L-V": el finde no cuentan; temporales: fuera de sus fechas
    d = datetime.date.fromisoformat(fecha) if isinstance(fecha, str) else fecha
    if (h.get("desde") and iso(d) < h["desde"]) or (h.get("hasta") and iso(d) > h["hasta"]): return True
    if h.get("dias"): return d.weekday() not in h["dias"]  # días concretos (0 = lunes)
    return bool(h.get("laborable")) and d.weekday() >= 5

def semanal(h): return h.get("tipo") == "si" and (num(h.get("semana")) or 0) > 0

def hechos_semana(t, h, fecha):
    L = lunes(datetime.date.fromisoformat(fecha) if isinstance(fecha, str) else fecha)
    return sum(1 for i in range(7) if hab_hecho(h, hab_dia(t, iso(L + datetime.timedelta(days=i))).get(h["id"])))

def racha(t, h):
    if semanal(h):  # semanas seguidas cumpliendo la meta
        meta, d, n = num(h["semana"]), hoy_dt().date(), 0
        if hechos_semana(t, h, d) < meta: d -= datetime.timedelta(days=7)
        while n < 60 and hechos_semana(t, h, d) >= meta:
            n += 1; d -= datetime.timedelta(days=7)
        return n
    d, n = hoy_dt().date(), 0
    if not hab_hecho(h, hab_dia(t, iso(d)).get(h["id"])): d -= datetime.timedelta(days=1)
    for _ in range(400):
        if h.get("desde") and iso(d) < h["desde"]: break  # antes de empezar no hay racha (y sin esto no acababa nunca)
        if descansa(h, d): d -= datetime.timedelta(days=1); continue
        if not hab_hecho(h, hab_dia(t, iso(d)).get(h["id"])): break
        n += 1; d -= datetime.timedelta(days=1)
    return n

# ---------- estilo de los mensajes: título, secciones y listas limpias ----------
def cab(icono, titulo, sub=""):
    return f"{icono} <b>{titulo}</b>" + (f"\n<i>{sub}</i>" if sub else "")

def sec(titulo, extra=""):
    return f"\n<b>{titulo}</b>" + (f"  ·  <i>{extra}</i>" if extra else "")

def hacer_tarea(x):
    """Igual que en la app: el día que tocaba queda como no hecha y se ve el día en que se hizo."""
    x, h = dict(x, hecha=True), iso(hoy_dt().date()); x.pop("fallida", None)
    if x.get("semana"): x["hechaEl"] = h
    elif (x.get("fecha") or h) < h: x["saltos"] = sorted({*(x.get("saltos") or []), x["fecha"]}); x["fecha"] = h
    return x

def paso_hecho(t, texto):
    """Igual que en la app: si la tarea es un paso de un objetivo, el paso también queda hecho."""
    k = (texto or "").strip().lower()
    for o in t["objetivos"]:
        ps = o.get("pasos") or []
        if any(not p.get("hecho") and p.get("t", "").strip().lower() == k for p in ps):
            guardar_doc("objetivos", {**o, "pasos": [{**p, "hecho": True} if p.get("t", "").strip().lower() == k else p for p in ps]})

def fila_tarea(x):
    ic = "✅" if x.get("hecha") else "✖️" if x.get("fallida") else "⬜"
    txt = e(x.get("texto", ""))
    return f"{ic} <s>{txt}</s>" if x.get("hecha") else f"{ic} {txt}"

def barra(p, n=10):
    p = max(0, min(100, p)); k = round(p * n / 100)
    return "▰" * k + "▱" * (n - k)

def habitos_txt(t, fecha):
    hs, vals = [h for h in habitos(t) if not descansa(h, fecha)], hab_dia(t, fecha)
    if not hs: return ""
    ok = [h for h in hs if hab_hecho(h, vals.get(h["id"]))]
    cuentan = [h for h in hs if not semanal(h) or h in ok]  # los semanales no cuentan como fallo los días de descanso
    filas = []
    for h in sorted(hs, key=lambda h: (not hab_hecho(h, vals.get(h["id"])), semanal(h))):
        v = vals.get(h["id"])
        extra = f"  <i>{e(hab_valor(h, v))}</i>" if hab_valor(h, v) else ""
        if semanal(h): extra = f"  <i>{hechos_semana(t, h, fecha)}/{num(h['semana']):g} esta semana</i>"
        ic = "✅ " if hab_hecho(h, v) else "◻️ " if semanal(h) else "⬜ "
        filas.append(ic + e(h.get("nombre", "")) + extra)
    return sec("Hábitos", f"{len(ok)}/{len(cuentan)}") + "\n" + "\n".join(filas)

# ---------- objetivos ----------
def pct_obj(o):
    act = num(o.get("actual")) or 0
    if o.get("limite"): return 100 if o.get("hecho") else 0
    if o.get("diario") or o.get("racha"):
        h = next((x for x in (_T or {}).get("config", {}).get("habitos", []) if x.get("id") == o.get("habito")), None)
        if not h: return 0
        if o.get("racha"):
            return 100 if o.get("logrado") else min(100, round(100 * racha(_T, h) / (num(o["racha"]) or 1)))
        a, b = datetime.date.fromisoformat(o["desde"]), datetime.date.fromisoformat(o["hasta"])
        ds = [a + datetime.timedelta(days=i) for i in range((b - a).days + 1)]
        ok = sum(1 for d in ds if d <= hoy_dt().date() and hab_hecho(h, hab_dia(_T, iso(d)).get(h["id"])))
        return round(100 * ok / len(ds)) if ds else 0
    if o.get("escalones"):
        esc = [num(x) or 0 for x in o["escalones"]]
        sig = next((x for x in esc if act < x), None)
        return 100 if sig is None else max(0, min(100, round(100 * act / (sig or 1))))
    if o.get("pasos") is not None:
        p = o["pasos"]
        return round(100 * sum(1 for x in p if x.get("hecho")) / len(p)) if p else 0
    return max(0, min(100, round(100 * act / (num(o.get("meta")) or 1))))

# ---------- mensajes ----------
def mensaje(tipo, ahora=None):
    ahora = ahora or hoy_dt()
    hoy, man = ahora.date(), ahora.date() + datetime.timedelta(days=1)
    h, m_ = iso(hoy), iso(man)
    lun = iso(lunes(hoy))
    t = leer_todo()
    if tipo == "semana": return resumen_semana(t, hoy)
    tareas = t["tareas"]
    de = lambda f: [x for x in tareas if not x.get("semana") and x.get("fecha") == f]
    pend = lambda l: [x for x in l if not x.get("hecha") and not x.get("fallida")]
    atrasadas = [x for x in tareas if not x.get("semana") and (x.get("fecha") or "") < h and not x.get("hecha") and not x.get("fallida")]
    semana = [x for x in tareas if x.get("semana") == lun]
    lista = lambda l: "\n".join(fila_tarea(x) for x in sorted(l, key=lambda x: bool(x.get("hecha"))))
    obj = lambda f: [o for o in t["objetivos"] if o.get("fecha") == f]
    out = []
    if tipo == "manana":
        out.append(cab("☀️", "Buenos días", fecha_txt(hoy).capitalize()))
        hoyl = de(h)
        out.append(sec("Tareas de hoy", f"{sum(1 for x in hoyl if x.get('hecha'))}/{len(hoyl)}") + "\n" + lista(hoyl) if hoyl else sec("Tareas de hoy") + "\n<i>Nada apuntado.</i>")
        if atrasadas: out.append(sec("Pendientes de otros días") + "\n" + lista(atrasadas))
        if pend(semana): out.append(sec("Esta semana", f"{len(semana) - len(pend(semana))}/{len(semana)}") + "\n" + lista(pend(semana)))
        for o in obj(h): out.append(f"\n🎯 Hoy acaba <b>{e(o.get('titulo', ''))}</b>\n{barra(pct_obj(o))} {pct_obj(o)}%")
        out.append(habitos_txt(t, h))
    else:
        out.append(cab("🌙", "Resumen del día", fecha_txt(hoy).capitalize()))
        hoyl = de(h) + atrasadas
        if hoyl:
            hechas = sum(1 for x in hoyl if x.get("hecha"))
            out.append(sec("Tareas", f"{hechas}/{len(hoyl)}") + "\n" + lista(hoyl) + ("\n<i>¡Todo hecho!</i>" if hechas == len(hoyl) else ""))
        out.append(habitos_txt(t, h))
        if pend(semana): out.append(sec("Esta semana" + (" (acaba hoy)" if hoy.weekday() == 6 else ""), f"{len(semana) - len(pend(semana))}/{len(semana)}") + "\n" + lista(pend(semana)))
        manl = pend(de(m_))
        out.append(sec("Mañana", fecha_txt(man)) + "\n" + (lista(manl) if manl else "<i>Nada apuntado.</i>"))
        for o in obj(m_): out.append(f"🎯 Mañana acaba <b>{e(o.get('titulo', ''))}</b> · {pct_obj(o)}%")
    return "\n".join(x for x in out if x)

def trades_entre(t, desde, hasta):
    return sorted([x for x in t["trades"] if desde <= (x.get("fecha") or "")[:10] <= hasta], key=lambda x: x.get("creado") or x.get("fecha") or "")

def resumen_semana(t, hoy):
    L = lunes(hoy); dias = [iso(L + datetime.timedelta(days=i)) for i in range(7)]; D = L + datetime.timedelta(days=6)
    out = [cab("📊", "Tu semana", f"Del {L.day} {MESES[L.month - 1]} al {D.day} {MESES[D.month - 1]}")]
    ts = trades_entre(t, dias[0], dias[-1])
    if ts:
        r = sum(num(x.get("r")) or 0 for x in ts); g = sum(1 for x in ts if (num(x.get("r")) or 0) > 0)
        out.append(sec("Trading") + f"\n{len(ts)} trade{'s' if len(ts) != 1 else ''}  ·  <b>{fmt_r(r)}</b>  ·  acierto {round(100 * g / len(ts))}%")
    else:
        out.append(sec("Trading") + "\n<i>Sin trades esta semana.</i>")
    hs = habitos(t)
    if hs:
        tope = min(7, (hoy - L).days + 1)
        filas = []
        for h in hs:
            n = sum(1 for d in dias if d <= iso(hoy) and hab_hecho(h, hab_dia(t, d).get(h["id"])))
            if semanal(h):
                m = num(h["semana"]); filas.append(f"<code>{barra(100 * min(n, m) / m, 7)}</code> {e(h['nombre'])}  <i>{n}/{m:g}{' ✓' if n >= m else ''}</i>"); continue
            tp = sum(1 for d in dias[:tope] if not descansa(h, d)) or 1
            filas.append(f"<code>{barra(100 * min(n, tp) / tp, 7)}</code> {e(h['nombre'])}  <i>{n}/{tp}</i>")
        out.append(sec("Hábitos") + "\n" + "\n".join(filas))
    ta = [x for x in t["tareas"] if (x.get("semana") == dias[0]) or (not x.get("semana") and (x.get("fecha") or "") in dias)]
    if ta: out.append(sec("Tareas") + f"\n{sum(1 for x in ta if x.get('hecha'))} de {len(ta)} hechas")
    fin = [x for x in t["finanzas"] if (x.get("fecha") or "") in dias]
    if fin:
        gas = sum(abs(num(x.get("cantidad")) or 0) for x in fin if x.get("tipo") == "Gasto")
        ing = sum(abs(num(x.get("cantidad")) or 0) for x in fin if x.get("tipo") == "Ingreso")
        out.append(sec("Dinero") + f"\nGastos {gas:g} €  ·  Ingresos {ing:g} €")
    return "\n".join(out)

def objetivos_txt(t):
    os_ = [o for o in t["objetivos"] if pct_obj(o) < 100 and not (o.get("diario") and o.get("hasta", "") < iso(hoy_dt().date()))]
    if not os_: return cab("🎯", "Objetivos") + "\n\n<i>No tienes objetivos abiertos.</i>"
    hoy = hoy_dt().date(); filas = []
    for o in sorted(os_, key=lambda o: o.get("fecha") or "9999"):
        falta = ""
        if o.get("fecha"):
            n = (datetime.date.fromisoformat(o["fecha"]) - hoy).days
            falta = f"  ·  <i>{'vencido' if n < 0 else 'acaba hoy' if n == 0 else f'quedan {n} día' + ('s' if n != 1 else '')}</i>"
        p = pct_obj(o)
        filas.append(f"<b>{e(o.get('titulo', ''))}</b>{falta}\n<code>{barra(p)}</code> {p}%")
    return cab("🎯", "Tus objetivos") + "\n\n" + "\n\n".join(filas)

def racha_txt(t):
    hs = habitos(t)
    if not hs: return "No tienes hábitos."
    filas = []
    for x in sorted(hs, key=lambda x: -racha(t, x)):
        n = racha(t, x)
        u = ("semana" if n == 1 else "semanas") if semanal(x) else ("día" if n == 1 else "días")
        filas.append(f"{'🔥' if n >= 3 else '▫️'} {e(x['nombre'])}  <b>{n}</b> {u}")
    return cab("🔥", "Rachas") + "\n\n" + "\n".join(filas)

def dia_txt(t, fecha):
    """Todo lo de un día: trading, hábitos, tareas, objetivos, nota y dinero."""
    f = datetime.date.fromisoformat(fecha); d = t["dias"].get(fecha) or {}
    out = [cab("📅", fecha_txt(f).capitalize() + ("" if f.year == hoy_dt().year else f" {f.year}"), "Todo lo de ese día")]
    # trading
    ts = trades_entre(t, fecha, fecha); plan = d.get("plan") or {}
    if ts:
        r = sum(num(x.get("r")) or 0 for x in ts)
        filas = []
        for x in ts:
            rr = num(x.get("r")) or 0
            ic = "🟢" if rr > 0 else "🔴" if rr < 0 else "⚪"
            hora = (x.get("fecha") or "")[11:16]
            par = re.sub(r".*\((\w+)\).*", r"\1", x.get("par") or "")
            extra = " · ".join(v for v in [x.get("dir"), x.get("setup"), (f"nota {x['nota']}" if x.get("nota") else "")] if v)
            filas.append(f"{ic} <code>{hora}</code> {e(par)} <b>{fmt_r(rr)}</b>" + (f"  <i>{e(extra)}</i>" if extra else ""))
            if x.get("errores"): filas.append(f"      <i>Errores: {e(', '.join(x['errores']))}</i>")
        out.append(sec("Trading", f"{len(ts)} trade{'s' if len(ts) != 1 else ''} · {fmt_r(r)}") + "\n" + "\n".join(filas))
    elif d.get("noOpero"):
        out.append(sec("Trading") + f"\n🧘 No operaste: <i>{e(d['noOpero'].get('motivo', ''))}</i>")
    elif f.weekday() < 5:
        out.append(sec("Trading") + "\n<i>Sin trades.</i>")
    if plan:
        partes = [plan.get("bias"), plan.get("noticias") if plan.get("noticias") not in (None, "", "Sin noticias") else None,
                  f"DOL {plan['dol']}" if plan.get("dol") else None]
        out.append(f"<i>Plan: {e(' · '.join(p for p in partes if p))}</i>")
    out.append(habitos_txt(t, fecha))
    ta = [x for x in t["tareas"] if not x.get("semana") and x.get("fecha") == fecha]
    if ta: out.append(sec("Tareas", f"{sum(1 for x in ta if x.get('hecha'))}/{len(ta)}") + "\n" + "\n".join(fila_tarea(x) for x in ta))
    for o in [o for o in t["objetivos"] if o.get("fecha") == fecha]:
        out.append(f"\n🎯 Acababa <b>{e(o.get('titulo', ''))}</b> · {pct_obj(o)}%")
    if d.get("nota"): out.append(sec("Nota") + f"\n<blockquote>{e(d['nota'])}</blockquote>")
    fin = [x for x in t["finanzas"] if x.get("fecha") == fecha]
    if fin:
        filas = [f"{'➖' if x.get('tipo') == 'Gasto' else '➕'} {abs(num(x.get('cantidad')) or 0):g} €  {e(x.get('concepto') or '')}" for x in fin]
        out.append(sec("Dinero") + "\n" + "\n".join(filas))
    if len([x for x in out if x]) <= 1 or (len(out) == 2 and "Sin trades" in out[1] and not habitos(t)):
        out.append("\n<i>No hay nada apuntado ese día.</i>")
    return "\n".join(x for x in out if x)

# ---------- horas de mercado (sin depender de zoneinfo, que en Windows no viene) ----------
def _domingo(anio, mes, n):  # n-ésimo domingo del mes (n=-1: el último)
    d = datetime.date(anio, mes, 1)
    dom = [d + datetime.timedelta(days=i) for i in range(31) if (d + datetime.timedelta(days=i)).month == mes and (d + datetime.timedelta(days=i)).weekday() == 6]
    return dom[n]

def hora_local(fecha, hh, mm, zona):
    """Pasa una hora de Londres o Nueva York a la hora de este PC."""
    if zona == "NY":
        off = -4 if (_domingo(fecha.year, 3, 1) <= fecha < _domingo(fecha.year, 11, 0)) else -5
    else:
        off = 1 if (_domingo(fecha.year, 3, -1) <= fecha < _domingo(fecha.year, 10, -1)) else 0
    utc = datetime.datetime(fecha.year, fecha.month, fecha.day, hh, mm, tzinfo=datetime.timezone.utc) - datetime.timedelta(hours=off)
    return datetime.datetime.fromtimestamp(utc.timestamp())

# ---------- avisos automáticos ----------
def enviar_una_vez(clave, texto, estado):
    env = estado.setdefault("enviados", {})
    if env.get(clave): return
    env[clave] = iso(hoy_dt().date())
    # limpia claves viejas (más de 10 días)
    lim = iso(hoy_dt().date() - datetime.timedelta(days=10))
    estado["enviados"] = {k: v for k, v in env.items() if v >= lim}
    tg_guardar({"enviados": estado["enviados"]})
    tg_enviar(texto)
    print(time.strftime("%Y-%m-%d %H:%M"), "Telegram: enviado", clave)

def estado_trading(t, fecha):
    R = riesgo(t)
    ts = trades_entre(t, fecha, fecha)
    r = sum(num(x.get("r")) or 0 for x in ts)
    seguidas = 0
    for x in reversed(ts):
        if (num(x.get("r")) or 0) < 0: seguidas += 1
        else: break
    return ts, r, seguidas, R

def avisos(t, c, st, ahora):
    hoy = ahora.date(); h = iso(hoy)
    dia = t["dias"].get(h) or {}
    al = c["alertas"]
    # aperturas (lunes a viernes)
    if al.get("aperturas") and hoy.weekday() < 5 and not dia.get("noOpero"):
        plan = dia.get("plan") or {}
        ny = hora_local(hoy, 9, 30, "NY"); prep = hora_local(hoy, 8, 30, "NY")
        if prep <= ahora < prep + datetime.timedelta(minutes=30):
            enviar_una_vez(f"ny830-{h}", f"🇺🇸 8:30 NY (<b>{prep:%H:%M}</b>): noticias y apertura de sesión. NY AM abre a las {ny:%H:%M}.", st)
        if ny <= ahora < ny + datetime.timedelta(minutes=30):
            if plan.get("noticias") in ("FOMC", "Bank holiday"):
                enviar_una_vez(f"ny-{h}", f"🇺🇸 Hoy hay <b>{e(plan['noticias'])}</b>: no se opera.", st)
            else:
                falta = "" if plan else "\nAún no has hecho el plan del día."
                enviar_una_vez(f"ny-{h}", f"🇺🇸 Abre NY AM (<b>{ny:%H:%M}</b>). Bias, DOL y key levels.{falta}", st)
    # riesgo
    if al.get("riesgo"):
        ts, r, seguidas, R = estado_trading(t, h)
        if ts and r <= -abs(num(R["limite"]) or 2):
            enviar_una_vez(f"stop-{h}", f"🛑 Has llegado al límite diario ({fmt_r(r)}). Hoy se acabó: cierra la plataforma.", st)
        elif seguidas >= (num(R["perdidas"]) or 2):
            ult = ts[-1]; base = max(ult.get("fecha") or "", (ult.get("creado") or "")[:16])
            try: fin = datetime.datetime.fromisoformat(base[:16]) + datetime.timedelta(minutes=num(R["cooldown"]) or 20)
            except ValueError: fin = ahora + datetime.timedelta(minutes=num(R["cooldown"]) or 20)
            if ahora < fin:
                enviar_una_vez(f"cool-{h}-{len(ts)}", f"⏸ {seguidas} pérdidas seguidas. Pausa hasta las <b>{fin:%H:%M}</b>. Levántate y respira.", st)
        if ts and R.get("maxTrades") and len(ts) >= (num(R["maxTrades"]) or 99) and r > -abs(num(R["limite"]) or 2):
            enviar_una_vez(f"max-{h}", f"✋ Ya llevas {len(ts)} trades hoy (tu máximo). Hoy ya no operas más.", st)
    # objetivos que se acercan (a las 10:00)
    if al.get("objetivos") and ahora.hour >= 10:
        for o in t["objetivos"]:
            if not o.get("fecha") or pct_obj(o) >= 100: continue
            n = (datetime.date.fromisoformat(o["fecha"]) - hoy).days
            if n in (7, 3, 1, 0):
                cuando = "hoy" if n == 0 else "mañana" if n == 1 else f"en {n} días"
                enviar_una_vez(f"obj-{o.get('id')}-{n}", f"🎯 <b>{e(o.get('titulo', ''))}</b> acaba {cuando}. Llevas un {pct_obj(o)}%.", st)
    # resumen de la semana (domingo, 20:30)
    if al.get("semanal") and hoy.weekday() == 6 and ahora.hour * 60 + ahora.minute >= 20 * 60 + 30:
        enviar_una_vez(f"semana-{h}", resumen_semana(t, hoy), st)
    # recordatorios
    recs = st.get("recordatorios") or []
    vencidos = [x for x in recs if x["cuando"] <= ahora.isoformat(timespec="minutes")]
    if vencidos:
        tg_guardar({"recordatorios": [x for x in recs if x not in vencidos]})
        for x in vencidos: tg_enviar(f"⏰ <b>Recordatorio</b>: {e(x['texto'])}")

def tg_programados():
    """Cada medio minuto mira si toca enviar algo. Si el PC se enciende tarde, solo manda lo del día (hasta 4 h tarde)."""
    while True:
        try:
            st = tg_leer()
            if st.get("token") and st.get("chat"):
                t = leer_todo(); c, ahora = tg_cfg(t), hoy_dt()
                if c.get("activo"):
                    for env in c.get("envios") or []:
                        try: hh, mm = map(int, str(env.get("hora", "")).split(":"))
                        except ValueError: continue
                        hora = ahora.replace(hour=hh, minute=mm, second=0, microsecond=0)
                        if ahora.weekday() in (env.get("dias") or []) and hora <= ahora < hora + datetime.timedelta(hours=4):
                            enviar_una_vez(f"{env.get('tipo')}-{hh:02d}:{mm:02d}-{iso(ahora.date())}", mensaje(env.get("tipo")), st)
                    avisos(t, c, st, ahora)
        except Exception as ex:
            print(time.strftime("%Y-%m-%d %H:%M"), "Telegram:", repr(ex))
        time.sleep(30)

# ---------- lo que le escribes al bot ----------
COMANDOS = [("menu", "Menú con botones"), ("hoy", "Tu día: tareas, hábitos y trading"),
            ("habito", "Marcar hábito · /habito lectura"), ("tarea", "Nueva tarea · /tarea mañana llamar"),
            ("hecha", "Tachar una tarea (sin texto: botones)"), ("trade", "Apuntar trade · /trade nq +1.5"),
            ("gasto", "Apuntar gasto · /gasto 12 cena"), ("ingreso", "Apuntar ingreso · /ingreso 300 cliente"),
            ("recordar", "Recordatorio · /recordar 18:00 llamar"), ("resumen", "Resumen del día, semana, objetivos y rachas")]
VOLVER = [{"text": "↩️ Menú", "callback_data": "menu"}]
BOTONES = {"inline_keyboard": [[{"text": "📋 Mi día", "callback_data": "hoy"}, {"text": "✅ Hábitos", "callback_data": "habito"}],
                               [{"text": "📝 Tareas", "callback_data": "menu tareas"}, {"text": "📈 Trading", "callback_data": "menu trading"}],
                               [{"text": "💶 Dinero", "callback_data": "menu dinero"}, {"text": "📊 Resúmenes", "callback_data": "resumen"}],
                               [{"text": "⚙️ Más", "callback_data": "menu mas"}]]}
BOTONES_RES = {"inline_keyboard": [[{"text": "📊 Semana", "callback_data": "semana"}, {"text": "🎯 Objetivos", "callback_data": "objetivos"}],
                                   [{"text": "🔥 Rachas", "callback_data": "racha"}, {"text": "📅 Ver un día", "callback_data": "dia"}]]}
BOTONES_MAS = {"inline_keyboard": [[{"text": "📝 Nota del día", "callback_data": "nota"}, {"text": "⏰ Recordatorios", "callback_data": "recordar"}],
                                   [{"text": "🧘 Hoy no opero", "callback_data": "noopero"}, {"text": "💾 Copia", "callback_data": "copia"}],
                                   [{"text": "❓ Chuleta", "callback_data": "chuleta"}], VOLVER]}

AYUDA = """❓ <b>Chuleta</b>
<i>Escríbeme normal, con o sin barra.</i>

<b>📝 Tareas</b>
<code>tarea comprar pan</code> · hoy
<code>tarea mañana llamar</code> · <code>tarea viernes …</code> · <code>tarea 15 diciembre …</code>
<code>tarea semana grabar vídeo</code> · para esta semana
<code>hecha comprar</code> · la tacha (o <code>hecha</code> solo: botones)

<b>✅ Hábitos</b>
<code>habito lectura</code> · <code>habito dormir 7.5</code> · <code>dormí 7 horas</code>
<code>habito</code> solo: botones

<b>📈 Trading</b>
<code>trade nq +1.5</code> · <code>trade es -1 corto B</code>
<code>no opero noticias</code>

<b>💶 Dinero</b>
<code>gasto 12 cena</code> · <code>ingreso 300 cliente</code>

<b>⚙️ Otros</b>
<code>recordar 18:00 llamar</code> · <code>recordar en 30 min …</code> · <code>recordar mañana 10:00 …</code>
<code>nota dormí mal</code> · nota del día
<code>dia 7 diciembre</code> · <code>ayer</code> · todo lo de un día
<code>semana</code> · <code>objetivos</code> · <code>rachas</code> · <code>copia</code>"""

def hechos_hoy(t, h):
    hs = [x for x in habitos(t) if not descansa(x, h)]; vals = hab_dia(t, h)
    return sum(1 for x in hs if hab_hecho(x, vals.get(x["id"]))), len(hs)

def tareas_abiertas(t, h):
    lun = iso(lunes(datetime.date.fromisoformat(h)))
    return [x for x in t["tareas"] if not x.get("hecha") and not x.get("fallida")
            and ((x.get("semana") == lun) or (not x.get("semana") and (x.get("fecha") or "") <= h))]

def linea_trading(t, h):
    if (t["dias"].get(h) or {}).get("noOpero"): return "🧘 Hoy no operas"
    ts, rd, seguidas, R = estado_trading(t, h)
    if rd <= -abs(num(R["limite"]) or 2): est = "🛑 límite alcanzado"
    elif seguidas >= (num(R["perdidas"]) or 2): est = "⏸ toca pausa"
    elif R.get("maxTrades") and len(ts) >= (num(R["maxTrades"]) or 99): est = "✋ máximo de trades"
    else: est = "🟢 puedes operar"
    return f"{len(ts)} trade{'s' if len(ts) != 1 else ''} · <b>{fmt_r(rd) if ts else '0R'}</b> · {est}"

def menu_txt(cual, t):
    hoy = hoy_dt().date(); h = iso(hoy)
    if cual == "tareas":
        ab = tareas_abiertas(t, h)
        txt = cab("📝", "Tareas pendientes", f"{len(ab)} abierta" + ("s" if len(ab) != 1 else "")) + "\n\n"
        txt += ("Toca una para tacharla." if ab else "<i>Nada pendiente. 👌</i>") + "\n\nNueva: <code>tarea mañana llamar al gestor</code>"
        bot = [[{"text": "⬜ " + x.get("texto", "")[:40] + (" · semana" if x.get("semana") else " · atrasada" if (x.get("fecha") or h) < h else ""),
                 "callback_data": "tareaok " + str(x["id"])}] for x in ab[:10]]
        return txt, {"inline_keyboard": bot + [VOLVER]}
    if cual == "trading":
        lun = iso(lunes(hoy)); ts = trades_entre(t, lun, h)
        rs = sum(num(x.get("r")) or 0 for x in ts); g = sum(1 for x in ts if (num(x.get("r")) or 0) > 0)
        txt = cab("📈", "Trading", fecha_txt(hoy).capitalize()) + sec("Hoy") + "\n" + linea_trading(t, h)
        txt += sec("Semana") + "\n" + (f"{len(ts)} trades · <b>{fmt_r(rs)}</b> · {round(100 * g / len(ts))}% ganados" if ts else "<i>Sin trades.</i>")
        txt += "\n\nApuntar: <code>trade nq +1.5</code> · <code>trade es -1 corto B</code>"
        return txt, {"inline_keyboard": [[{"text": "🧘 Hoy no opero", "callback_data": "noopero"}], VOLVER]}
    if cual == "dinero":
        mes = h[:7]; ms = [x for x in t["finanzas"] if (x.get("fecha") or "")[:7] == mes]
        gas = sum(num(x.get("cantidad")) or 0 for x in ms if x.get("tipo") == "Gasto")
        ing = sum(num(x.get("cantidad")) or 0 for x in ms if x.get("tipo") == "Ingreso")
        txt = cab("💶", "Dinero", MESES_L[hoy.month - 1].capitalize()) + "\n\n"
        txt += f"💰 Ingresos  <b>{ing:,.2f} €</b>\n💸 Gastos  <b>{gas:,.2f} €</b>\n⚖️ Balance  <b>{ing - gas:+,.2f} €</b>"
        ult = sorted(ms, key=lambda x: x.get("fecha") or "", reverse=True)[:5]
        if ult: txt += sec("Últimos") + "\n" + "\n".join(f"{'💸' if x.get('tipo') == 'Gasto' else '💰'} {num(x.get('cantidad')) or 0:g} € · {e(x.get('concepto', ''))}" for x in ult)
        txt += "\n\nApuntar: <code>gasto 12 cena</code> · <code>ingreso 300 cliente</code>"
        return txt, {"inline_keyboard": [VOLVER]}
    if cual == "mas":
        return cab("⚙️", "Más cosas"), BOTONES_MAS
    hh, nh = hechos_hoy(t, h); ab = tareas_abiertas(t, h)
    txt = cab("🤵", "Mayordomo", fecha_txt(hoy).capitalize()) + "\n\n"
    txt += f"✅ Hábitos  <b>{hh}/{nh}</b>\n📝 Tareas pendientes  <b>{len(ab)}</b>\n📈 {linea_trading(t, h)}"
    txt += "\n\n<i>Toca un botón o escríbeme normal, por ejemplo</i> <code>tarea mañana llamar</code>"
    return txt, BOTONES

def buscar(lista, texto, campo):
    q = sin_acentos(texto).strip()
    if not q: return None
    if q.isdigit() and 0 < int(q) <= len(lista): return lista[int(q) - 1]
    exacto = [x for x in lista if sin_acentos(x.get(campo, "")) == q]
    if exacto: return exacto[0]
    parte = [x for x in lista if q in sin_acentos(x.get(campo, "")) or sin_acentos(x.get(campo, "")) in q]
    if parte: return parte[0]
    pal = [x for x in lista if any(w in sin_acentos(x.get(campo, "")).split() for w in q.split() if len(w) > 2)]
    return pal[0] if pal else None

MESES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
def sacar_fecha(txt, pasado=False):
    """Busca una fecha en el texto ("mañana", "el viernes", "8 de diciembre", "8/12", "esta semana") y la quita.
    Devuelve (fecha, es_semana, resto)."""
    hoy = hoy_dt().date(); a = sin_acentos(txt)
    def quitar(m): return (txt[:m.start()] + txt[m.end():]).replace("  ", " ").strip(" ,:")
    m = re.search(r"\b(?:para )?(?:esta )?semana\b", a)
    if m: return iso(lunes(hoy)), True, quitar(m)
    if pasado:
        m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", a)
        if m: return m.group(0), False, ""
        m = re.search(r"\b(anteayer|ayer)\b", a)
        if m: return iso(hoy - datetime.timedelta(days=2 if m.group(1) == "anteayer" else 1)), False, quitar(m)
        m = re.fullmatch(r"\s*(?:el )?(\d{1,2})\s*", a)
        if m:
            d = int(m.group(1)); f = hoy.replace(day=1)
            try:
                x = f.replace(day=d)
                if x > hoy: x = (f - datetime.timedelta(days=1)).replace(day=d)
                return iso(x), False, ""
            except ValueError: pass
    m = re.search(r"\b(?:para )?pasado manana\b", a)
    if m: return iso(hoy + datetime.timedelta(days=2)), False, quitar(m)
    m = re.search(r"\b(?:para )?(manana|hoy)\b", a)
    if m: return iso(hoy + datetime.timedelta(days=1 if m.group(1) == "manana" else 0)), False, quitar(m)
    m = re.search(r"\b(?:para )?(?:el )?(\d{1,2}) (?:de )?(" + "|".join(MESES_L) + r")(?: (?:de |del )?(\d{4}))?\b", a)
    if m:
        d, mes = int(m.group(1)), MESES_L.index(m.group(2)) + 1
        if m.group(3): anio = int(m.group(3))
        elif pasado: anio = hoy.year - (1 if (mes, d) > (hoy.month, hoy.day) else 0)
        else: anio = hoy.year + (1 if (mes, d) < (hoy.month, hoy.day) else 0)
        try: return iso(datetime.date(anio, mes, d)), False, quitar(m)
        except ValueError: pass
    m = re.search(r"\b(?:para )?(?:el )?(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b", a)
    if m:
        d, mes = int(m.group(1)), int(m.group(2))
        anio = int(m.group(3)) % 100 + 2000 if m.group(3) else hoy.year + (0 if pasado and (mes, d) <= (hoy.month, hoy.day) else -1 if pasado else 1 if (mes, d) < (hoy.month, hoy.day) else 0)
        try: return iso(datetime.date(anio, mes, d)), False, quitar(m)
        except ValueError: pass
    m = re.search(r"\b(?:para )?(?:el )?(lunes|martes|miercoles|jueves|viernes|sabado|domingo)\b", a)
    if m:
        w = [sin_acentos(x) for x in DIAS].index(m.group(1))
        if pasado: return iso(hoy - datetime.timedelta(days=(hoy.weekday() - w) % 7 or 7)), False, quitar(m)
        n = (w - hoy.weekday()) % 7 or 7
        return iso(hoy + datetime.timedelta(days=n)), False, quitar(m)
    return iso(hoy), False, txt.strip()

PATRONES = [  # (orden, expresión). Acepta "/tarea", "tarea", "añade tarea", "apunta la tarea"…
    ("start", r"(start|hola|buenas|hey)\b.*"),
    ("menu", r"(?:menu|opciones|\?)\s*(\w*)"),
    ("ayuda", r"(ayuda|help|comandos|chuleta)"),
    ("tareaok", r"tareaok\s+(\S+)"),
    ("hecho", r"(?:marca(?:r)? )?(?:el )?habitos?\b\s*(.*)"),
    ("dia", r"(?:tengo dudas (?:del|de)\s*|que (?:paso|hice) (?:el\s*)?|como fue (?:el\s*)?|ver (?:el\s*)?)?(?:dia|fecha)\b\s*(.*)"),
    ("dia", r"(?:que (?:paso|hice)|como fue)\s+(.+)"),
    ("dia", r"(ayer|anteayer)"),
    ("copia", r"(?:haz (?:una )?|hacer (?:una )?)?copia(?: de seguridad)?|backup"),
    ("tarea", r"(?:a[nñ]ade|apunta|nueva|crea|pon)?\s*(?:una |la )?tarea:?\s*(.*)"),
    ("hecha", r"(?:he hecho la tarea|tarea hecha|hecha|termine|acabe)\b\s*(.*)"),
    ("hecho", r"(?:he hecho|hecho|marca|marcar|cumplido|ya)\b\s*(.*)"),
    ("gasto", r"(?:a[nñ]ade |apunta )?(?:gasto|gaste|he gastado|pague)\b\s*(?:de\s+)?(.*)"),
    ("ingreso", r"(?:a[nñ]ade |apunta )?(?:ingreso|cobre|he cobrado|ingrese)\b\s*(?:de\s+)?(.*)"),
    ("trade", r"(?:a[nñ]ade |apunta )?(?:el )?trade\b\s*(.*)"),
    ("recordar", r"(?:recuerdame|recordar|recordatorio|avisame)\b\s*(.*)"),
    ("nota", r"(?:nota|apunta nota)\b\s*:?\s*(.*)"),
    ("noopero", r"(?:hoy )?no ?opero\b\s*(.*)"),
    ("tareas", r"tareas|pendientes"), ("trading", r"trading|trades"), ("dinero", r"dinero|finanzas|gastos"),
    ("hoy", r"(?:que tengo )?hoy\??"),
    ("resumen", r"resumen"),
    ("semana", r"(?:resumen (?:de la )?)?semana(?:l)?"),
    ("objetivos", r"objetivos?"),
    ("racha", r"rachas?"),
]

def interpretar(texto):
    limpio = sin_acentos(texto).strip().lstrip("/").strip()
    limpio = re.sub(r"@\w+", "", limpio).strip()
    original = re.sub(r"^/", "", texto.strip())
    for orden, pat in PATRONES:
        m = re.fullmatch(pat, limpio, flags=re.S)
        if m:
            arg = m.group(1) if m.groups() else ""
            # recupera el texto original (con mayúsculas y acentos) del argumento
            if arg:
                n = len(arg); arg = original[len(original) - n:] if len(original) >= n else arg
            return orden, (arg or "").strip()
    return None, limpio

def responder(texto):
    orden, arg = interpretar(texto)
    t0 = None
    if orden is None:
        n = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*\w*\s*", sin_acentos(texto))
        esp = tg_leer().get("espera") or {}
        if (n or minutos(texto) is not None) and esp.get("hab"):  # respuesta a "¿cuánto?"
            t0 = leer_todo(); hs = habitos(t0)
            hb = next((x for x in hs if x["id"] == esp["hab"]), None)
            if hb and hb.get("tipo") == "tiempo": orden, arg = "hecho", f"{hs.index(hb) + 1} {texto.strip()}"
            elif hb and n: orden, arg = "hecho", f"{hs.index(hb) + 1} {n.group(1)}"
        else:  # "dormí 7 horas", "dormir 7.5", "ejercicio"
            t0 = leer_todo(); a = sin_acentos(texto)
            raiz = lambda w: w[:5] if len(w) > 5 else w
            for i, x in enumerate(habitos(t0)):
                pal = [raiz(w) for w in sin_acentos(x["nombre"]).split() if len(w) > 3]
                if pal and all(p in a for p in pal[:2]):
                    m = re.search(r"\d.*|(?:media hora|(?:una )?hora y media)$" if x.get("tipo") == "tiempo" else r"\d+(?:[.,]\d+)?", a)
                    orden, arg = "hecho", f"{i + 1} {m.group(0)}" if m else str(i + 1)
                    break
    t = leer_todo(); hoy = hoy_dt().date(); h = iso(hoy)
    if orden == "start" or orden == "menu": return menu_txt(arg if orden == "menu" else "", t)
    if orden in ("tareas", "trading", "dinero"): return menu_txt(orden, t)
    if orden is None:
        return "🤔 No te he entendido.\n<i>Prueba con</i> <code>tarea …</code>, <code>habito …</code>, <code>trade …</code> <i>o mira la chuleta.</i>", {"inline_keyboard": [[{"text": "📋 Menú", "callback_data": "menu"}, {"text": "❓ Chuleta", "callback_data": "chuleta"}]]}
    if orden == "ayuda":
        return AYUDA, {"inline_keyboard": [VOLVER]}
    if orden == "tarea" and not arg.strip(): return menu_txt("tareas", t)
    if orden == "trade" and not arg.strip(): return menu_txt("trading", t)
    if orden in ("gasto", "ingreso") and not arg.strip(): return menu_txt("dinero", t)
    if orden == "hecha" and not arg.strip(): return menu_txt("tareas", t)
    if orden == "tareaok":
        x = next((x for x in t["tareas"] if str(x.get("id")) == arg.strip()), None)
        if not x: return "Esa tarea ya no existe."
        if not x.get("hecha"):
            x = hacer_tarea(x)
            if not x.get("semana"): x["fecha"] = h
            paso_hecho(t, x.get("texto")); guardar_doc("tareas", x); t["tareas"] = [x if str(y.get("id")) == arg.strip() else y for y in t["tareas"]]
        n = len(tareas_abiertas(t, h))
        return f"✅ Tachada: <s>{e(x.get('texto', ''))}</s>\n<i>{'¡No te queda nada! 🎉' if not n else f'Te quedan {n}.'}</i>", {"inline_keyboard": [[{"text": "📝 Ver pendientes", "callback_data": "menu tareas"}]]}
    if orden == "recordar" and not arg.strip():
        ahora = hoy_dt().isoformat(timespec="minutes")
        recs = sorted([r for r in tg_leer().get("recordatorios") or [] if r.get("cuando", "") > ahora], key=lambda r: r["cuando"])
        filas = "\n".join(f"⏰ {fecha_txt(datetime.date.fromisoformat(r['cuando'][:10]))} · <b>{r['cuando'][11:16]}</b> · {e(r.get('texto', ''))}" for r in recs[:10])
        return cab("⏰", "Recordatorios") + "\n\n" + (filas or "<i>No tienes ninguno pendiente.</i>") + "\n\nNuevo: <code>recordar 18:00 llamar</code> · <code>recordar en 30 min …</code>"
    PISTAS = {"nota": "Escribe la nota: <code>/nota dormí mal</code>"}
    if orden in PISTAS and not arg.strip(): return PISTAS[orden]
    if orden == "hecho" and not arg.strip(): orden = "habitos"
    if orden == "habitos":
        hs, vals = habitos(t), hab_dia(t, h)
        def etiqueta(x):
            v = vals.get(x["id"]); extra = f" ({hab_valor(x, v)})" if hab_valor(x, v) else ""
            return ("✅ " if hab_hecho(x, v) else "⬜ ") + x["nombre"] + extra
        hh, nh = hechos_hoy(t, h)
        return cab("✅", "Hábitos de hoy", f"{hh}/{nh} hechos") + "\n\nToca uno para marcarlo.", {"inline_keyboard": [[{"text": etiqueta(x), "callback_data": "hecho " + str(i + 1)}] for i, x in enumerate(hs)]}
    if orden == "copia":
        if not HACER_COPIA: return "No puedo hacer la copia ahora mismo. Hazla en la app: Configuración → Copia de seguridad."
        try: ruta = HACER_COPIA()
        except Exception as ex: return f"❌ No se pudo hacer la copia: {e(str(ex))}\nRevisa que la carpeta de copias de Configuración exista."
        mb = os.path.getsize(ruta) / 1e6
        return f"💾 Copia de seguridad hecha ({mb:.1f} MB).\nGuardada en: <code>{e(ruta)}</code>"
    if orden == "hoy":
        txt = mensaje("manana")
        if hoy_dt().hour >= 13: txt = txt.replace("☀️ <b>Buenos días</b>", "📋 <b>Tu día</b>", 1)
        return txt + "\n" + sec("Trading") + "\n" + linea_trading(t, h), {"inline_keyboard": [[{"text": "✅ Marcar hábitos", "callback_data": "habito"}, {"text": "📝 Tachar tareas", "callback_data": "menu tareas"}]]}
    if orden == "resumen": return mensaje("noche"), BOTONES_RES
    if orden == "semana": return resumen_semana(t, hoy)
    if orden == "objetivos": return objetivos_txt(t)
    if orden == "racha": return racha_txt(t)
    if orden == "dia":
        if not arg.strip():
            dias = [hoy - datetime.timedelta(days=i) for i in range(1, 7)]
            botones = [[{"text": ("Ayer" if i == 0 else fecha_txt(x).capitalize()), "callback_data": "dia " + iso(x)} for i, x in enumerate(dias[k:k + 2], start=k)] for k in range(0, 6, 2)]
            return "📅 ¿Qué día quieres ver?\nToca uno o escríbelo: <code>dia 7 de diciembre</code>, <code>dia 3/11</code>, <code>ayer</code>…", {"inline_keyboard": botones}
        fecha = sacar_fecha(arg, pasado=True)[0]
        return dia_txt(t, fecha)
    if orden == "tarea":
        fecha, es_sem, txt = sacar_fecha(arg)
        if not txt: return "¿Qué tarea? Escríbelo así: <code>tarea mañana llamar al gestor</code>"
        txt = txt[0].upper() + txt[1:]
        doc = {"texto": txt, "hecha": False, "fecha": h if es_sem else fecha}
        if es_sem: doc["semana"] = fecha
        guardar_doc("tareas", doc)
        f = datetime.date.fromisoformat(fecha)
        cuando = "esta semana" if es_sem else "hoy" if fecha == h else "mañana" if f == hoy + datetime.timedelta(days=1) else "el " + fecha_txt(f)
        return f"✅ Tarea apuntada para <b>{cuando}</b>: {e(txt)}"
    if orden == "hecha":
        abiertas = [x for x in t["tareas"] if not x.get("hecha")]
        x = buscar(abiertas, arg, "texto")
        if not x:
            # quizá era un hábito
            if buscar(habitos(t), arg, "nombre"): return responder("hecho " + arg)
            return "No encuentro esa tarea entre las pendientes."
        x = hacer_tarea(x)
        if not x.get("semana"): x["fecha"] = h
        guardar_doc("tareas", x); paso_hecho(t, x.get("texto"))
        return f"✅ Tarea hecha: <b>{e(x.get('texto', ''))}</b>"
    if orden == "hecho":
        m = re.match(r"(.+?)\s+(\d+(?:[.,]\d+)?)\s*\w*$", arg)
        nombre, valor = (m.group(1), num(m.group(2))) if m else (arg, None)
        mt = re.match(r"(.+?)\s+(\d.*|media hora|(?:una )?hora y media)$", arg, re.S | re.I)
        ht = buscar(habitos(t), mt.group(1), "nombre") if mt else None
        if ht and ht.get("tipo") == "tiempo": nombre, valor = mt.group(1), minutos(mt.group(2))  # en la app el tiempo va en minutos
        hb = buscar(habitos(t), nombre, "nombre") or buscar(habitos(t), arg, "nombre")
        if not hb:
            if buscar([x for x in t["tareas"] if not x.get("hecha")], arg, "texto"): return responder("hecha " + arg)
            nombres = "\n".join(f"{i + 1}. {e(x['nombre'])}" for i, x in enumerate(habitos(t)))
            return f"No encuentro ese hábito. Tus hábitos:\n{nombres}\n\nEscribe por ejemplo <code>habito 1</code>."
        d = dict(t["dias"].get(h) or {"id": h, "h": {}, "nota": ""}); d["h"] = dict(d.get("h") or {})
        if hb.get("tipo") == "tiempo":
            i = habitos(t).index(hb) + 1
            if valor is None or valor > 1440:
                lleva = hab_valor(hb, d["h"].get(hb["id"]))
                tg_guardar({"espera": {"hab": hb["id"], "dia": h}})
                return ((f"Hoy llevas <b>{lleva}</b> de {e(hb['nombre'])}. ¿Cuántas horas en total?" if lleva else f"¿Cuántas horas de <b>{e(hb['nombre'])}</b> hoy?")
                        + "\nToca o escríbelo: <code>2.5</code>, <code>1h30</code>, <code>45 min</code>.",
                        {"inline_keyboard": [[{"text": x.replace(".", ",") + " h", "callback_data": f"hecho {i} {x}"} for x in fila] for fila in (("0.5", "1", "1.5", "2"), ("2.5", "3", "4", "5"))]})
            tg_guardar({"espera": None})
            d["h"][hb["id"]] = valor
            guardar_doc("dias", d); t["dias"][h] = d
            meta = num(hb.get("objetivo")) or 0
            if not hab_hecho(hb, valor): pie = f" apuntado (tu meta es {fmt_min(60 * meta)})." if meta else " apuntado."
            else: pie = f". 🔥 Racha: {racha(t, hb)}"
            return f"{'✅' if hab_hecho(hb, valor) else '📝'} <b>{e(hb['nombre'])}</b>: {fmt_min(valor)}{pie}\n" + habitos_txt(t, h)
        if hb.get("tipo") == "num":
            if valor is None:
                i = habitos(t).index(hb) + 1; obj = num(hb.get("objetivo")) or 1
                opciones = sorted({max(0, obj + k) for k in (-2, -1, 0, 1, 2)}) if obj >= 3 else [obj, obj + 1, obj + 2]
                tg_guardar({"espera": {"hab": hb["id"], "dia": h}})
                return (f"¿Cuánto de <b>{e(hb['nombre'])}</b>{' (' + e(hb.get('unidad')) + ')' if hb.get('unidad') else ''}? Toca o escribe el número.",
                        {"inline_keyboard": [[{"text": f"{v:g}", "callback_data": f"hecho {i} {v:g}"} for v in opciones]]})
            tg_guardar({"espera": None})
            d["h"][hb["id"]] = valor
        else:
            d["h"][hb["id"]] = True
        guardar_doc("dias", d); t["dias"][h] = d
        if hb.get("tipo") == "num" and not hab_hecho(hb, valor):
            return f"📝 <b>{e(hb['nombre'])}</b>: {valor:g} {e(hb.get('unidad', ''))} apuntado (tu objetivo es {num(hb.get('objetivo')) or 0:g}).\n" + habitos_txt(t, h)
        if semanal(hb):
            return f"✅ <b>{e(hb['nombre'])}</b> marcado: {hechos_semana(t, hb, h)}/{num(hb['semana']):g} esta semana.\n" + habitos_txt(t, h)
        return f"✅ <b>{e(hb['nombre'])}</b> marcado. 🔥 Racha: {racha(t, hb)}\n" + habitos_txt(t, h)
    if orden in ("gasto", "ingreso"):
        m = re.match(r"(\d+(?:[.,]\d+)?)\s*(?:€|eur|euros)?\s*(?:en |de |por )?(.*)", arg, re.S | re.I)
        if not m: return f"Escríbelo así: <code>{orden} 12 cena</code>"
        cant, concepto = num(m.group(1)), m.group(2).strip() or orden.capitalize()
        guardar_doc("finanzas", {"fecha": h, "tipo": "Gasto" if orden == "gasto" else "Ingreso", "concepto": concepto, "categoria": "", "cantidad": cant})
        return f"{'💸' if orden == 'gasto' else '💰'} {orden.capitalize()} apuntado: <b>{cant:g} €</b> · {e(concepto)}"
    if orden == "trade":
        a = sin_acentos(arg)
        m = re.search(r"([+-]?\d+(?:[.,]\d+)?)\s*r?\b", a)
        if not m: return "Escríbelo así: <code>trade nq +1.5</code> o <code>trade es -1 corto</code>"
        r = num(m.group(1))
        pares = t["config"].get("pares") or ["Nasdaq (NQ)", "S&P 500 (ES)"]
        par = next((p for p in pares if ("es" in a.split() or "sp" in a or "s&p" in a) and ("S&P" in p or "ES" in p)), None) \
            or next((p for p in pares if "NQ" in p or "Nasdaq" in p), pares[0])
        nota = next((x.upper() for x in a.split() if x in ("a", "b", "c")), "")
        ahora = hoy_dt()
        doc = {"fecha": ahora.strftime("%Y-%m-%dT%H:%M"), "r": r, "par": par, "dir": "Corto" if "corto" in a or "short" in a else "Largo",
               "setup": "", "sesion": "", "conf": [], "post": [], "errores": [], "desc": "Apuntado desde Telegram. Complétalo en la app.", "img": "",
               "nota": nota, "creado": datetime.datetime.utcnow().isoformat(timespec="milliseconds") + "Z", "telegram": True}
        guardar_doc("trades", doc); t["trades"].append(doc)
        ts, rd, seguidas, R = estado_trading(t, h)
        extra = ""
        if rd <= -abs(num(R["limite"]) or 2): extra = "\n🛑 Límite diario alcanzado. Hoy se acabó."
        elif seguidas >= (num(R["perdidas"]) or 2): extra = f"\n⏸ {seguidas} pérdidas seguidas: pausa de {num(R['cooldown']) or 20:g} min."
        elif R.get("maxTrades") and len(ts) >= (num(R["maxTrades"]) or 99): extra = "\n✋ Has llegado a tu máximo de trades de hoy."
        return f"📈 Trade apuntado: <b>{e(par)}</b> {fmt_r(r)}{' · ' + nota if nota else ''}\nHoy: {len(ts)} trade{'s' if len(ts) != 1 else ''} · {fmt_r(rd)}{extra}"
    if orden == "noopero":
        d = dict(t["dias"].get(h) or {"id": h, "h": {}, "nota": ""})
        d["noOpero"] = {"motivo": arg.strip().capitalize() or "Hoy no opero", "texto": ""}
        guardar_doc("dias", d)
        return "🧘 Apuntado: hoy no operas. Cuenta para tu racha."
    if orden == "nota":
        txt = re.sub(r"(?i)^(de )?hoy\s*:?\s*", "", arg).strip()
        d = dict(t["dias"].get(h) or {"id": h, "h": {}, "nota": ""})
        d["nota"] = ((d.get("nota") or "").rstrip() + "\n" + txt).strip()
        guardar_doc("dias", d)
        return "📝 Nota del día guardada."
    if orden == "recordar":
        ahora = hoy_dt(); txt = arg; cuando = None
        m = re.match(r"(?i)en\s+(\d+)\s*(min|minutos?|h|horas?)\s+(?:que\s+)?(.+)", txt, re.S)
        if m:
            n = int(m.group(1)); cuando = ahora + (datetime.timedelta(hours=n) if m.group(2).lower().startswith("h") else datetime.timedelta(minutes=n)); txt = m.group(3)
        else:
            m = re.match(r"(?i)(mañana|manana)?\s*(?:a las\s+)?(\d{1,2})(?:[:.h](\d{2}))?\s+(?:que\s+)?(.+)", txt, re.S)
            if m:
                base = ahora.date() + datetime.timedelta(days=1 if m.group(1) else 0)
                cuando = datetime.datetime.combine(base, datetime.time(int(m.group(2)) % 24, int(m.group(3) or 0)))
                if cuando <= ahora and not m.group(1): cuando += datetime.timedelta(days=1)
                txt = m.group(4)
        if not cuando: return "Dime cuándo: <code>recuérdame 18:00 llamar</code> o <code>recuérdame en 30 min sacar la ropa</code>"
        recs = tg_leer().get("recordatorios") or []
        recs.append({"cuando": cuando.isoformat(timespec="minutes"), "texto": txt.strip()})
        tg_guardar({"recordatorios": recs})
        dia = "hoy" if cuando.date() == ahora.date() else "mañana" if cuando.date() == ahora.date() + datetime.timedelta(days=1) else fecha_txt(cuando.date())
        return f"⏰ Te lo recuerdo {dia} a las <b>{cuando:%H:%M}</b>: {e(txt.strip())}\n(El PC tiene que estar encendido con la app abierta.)"
    return AYUDA

def tg_escuchar():
    """Lee lo que le escribes al bot y contesta. El primer mensaje que le mandes conecta el bot con tu chat."""
    offset, listo = None, None
    while True:
        try:
            st = tg_leer()
            if not st.get("token") or not tg_cfg()["activo"]:  # apagado en Configuración → Avisos: ni se conecta
                time.sleep(20); continue
            if listo != st.get("token"):  # al arrancar: comprueba el bot y quita un posible webhook (si no, no llegan mensajes)
                yo = tg_api("getMe")
                tg_api("deleteWebhook")
                tg_guardar({"bot": yo.get("username"), "error": None})
                try: tg_api("setMyCommands", {"commands": [{"command": c, "description": d} for c, d in COMANDOS]})  # el menú "/" de Telegram
                except Exception as ex: print("Telegram (comandos):", repr(ex))
                print(time.strftime("%Y-%m-%d %H:%M"), "Telegram: escuchando como @" + str(yo.get("username")))
                listo = st.get("token")
            for u in tg_api("getUpdates", {"timeout": 25, "offset": offset}, timeout=35):
                offset = u["update_id"] + 1
                cb = u.get("callback_query")
                if cb:  # botón pulsado
                    try: tg_api("answerCallbackQuery", {"callback_query_id": cb["id"]})
                    except Exception: pass
                    msg = dict(cb.get("message") or {}, text=cb.get("data") or "")
                else:
                    msg = u.get("message") or {}
                chat, txt = (msg.get("chat") or {}).get("id"), (msg.get("text") or "").strip()
                if not chat or not txt: continue
                mio = tg_leer().get("chat")
                if mio and mio != chat:
                    tg_enviar("Este bot ya está conectado con otra persona.", chat); continue
                if not mio:
                    tg_guardar({"chat": chat})
                    tg_enviar("👋 Hola, soy tu <b>Mayordomo</b>. Ya estamos conectados.\nEscribe /menu para ver todo lo que puedo hacer.", chat); continue
                try:
                    r = responder(txt)
                    if cb and txt.startswith("menu") and msg.get("message_id"):  # moverse por el menú sin llenar el chat
                        tx, bt = r if isinstance(r, tuple) else (r, None)
                        d = {"chat_id": chat, "message_id": msg["message_id"], "text": tx, "parse_mode": "HTML", "disable_web_page_preview": True}
                        if bt: d["reply_markup"] = bt
                        try: tg_api("editMessageText", d); continue
                        except Exception: pass
                    tg_enviar(r)
                except Exception as ex:
                    print(time.strftime("%Y-%m-%d %H:%M"), "Telegram (respuesta):", repr(ex))
                    tg_enviar("Algo ha fallado al apuntarlo. Prueba otra vez o hazlo en la app.")
        except Exception as ex:
            print(time.strftime("%Y-%m-%d %H:%M"), "Telegram (escuchar):", repr(ex))
            tg_guardar({"error": f"{type(ex).__name__}: {ex}"})
            time.sleep(30)
