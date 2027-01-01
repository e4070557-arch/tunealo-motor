"""Une tu directo de TikTok con el juego. Solo lee (likes, comentarios, regalos y seguidores): no pide contraseña ni publica nada."""
import asyncio, json, os, queue, socket, subprocess, sys, threading, time, webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
AQUI = os.path.dirname(os.path.abspath(__file__)); PUERTO = 8777
clientes, cierre, ultimo = set(), threading.Lock(), {"tipo": "estado", "texto": "Arrancando…"}

def manda(e):
    global ultimo
    if e["tipo"] == "estado": ultimo = e; print(e["texto"], flush=True)
    with cierre:
        for q in clientes:
            try: q.put_nowait(e)
            except queue.Full: pass

class Web(SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=os.path.join(AQUI, "juego"), **k)
    def log_message(s, *a): pass
    def end_headers(s): s.send_header("Cache-Control", "no-store"); super().end_headers()
    def guess_type(s, p): return "text/javascript" if str(p).endswith(".js") else super().guess_type(p)
    def do_GET(s):
        if s.path.rstrip("/") == "/m":
            s.send_response(302); s.send_header("Location", "/?movil=1"); return s.end_headers()
        if s.path != "/eventos": return super().do_GET()
        q = queue.Queue(2000); q.put(ultimo)
        with cierre: clientes.add(q)
        try:
            s.send_response(200); s.send_header("Content-Type", "text/event-stream"); s.end_headers()
            while True:
                try: t = "data: " + json.dumps(q.get(timeout=10), ensure_ascii=False) + "\n\n"
                except queue.Empty: t = ": sigo\n\n"
                s.wfile.write(t.encode()); s.wfile.flush()
        except OSError: pass
        finally:
            with cierre: clientes.discard(q)

def quien(u):
    if u is None: return {"nombre": "Alguien", "id": "?"}
    n = getattr(u, "nick_name", "") or getattr(u, "nickname", "") or getattr(u, "unique_id", "") or "Alguien"
    return {"nombre": n, "id": str(getattr(u, "unique_id", "") or n)}

rachas = {}
def regalo(e):
    """Un regalo en racha llega muchas veces con el total: solo cuenta lo nuevo."""
    g = e.gift; q = quien(e.user); total = max(1, int(getattr(e, "repeat_count", 1) or 1))
    monedas = int(getattr(g, "diamond_count", 0) or 1) if g else 1
    n = total
    if g is not None and getattr(g, "streakable", False):
        k = (q["id"], getattr(g, "id", 0), getattr(e, "group_id", 0)); n = total - rachas.get(k, 0)
        rachas[k] = max(total, rachas.get(k, 0))
        if getattr(e, "repeat_end", 0): rachas.pop(k, None) if not getattr(e, "group_id", 0) else None
        if len(rachas) > 3000: rachas.clear()
    return {"tipo": "regalo", "monedas": monedas, "n": n, **q} if n > 0 else None

async def tiktok(usuario):
    from TikTokLive import TikTokLiveClient
    from TikTokLive.events import CommentEvent, ConnectEvent, DisconnectEvent, FollowEvent, GiftEvent, LikeEvent, LiveEndEvent
    while True:
        c = TikTokLiveClient(unique_id="@" + usuario)
        @c.on(ConnectEvent)
        async def _(e): manda({"tipo": "estado", "texto": f"Conectado al directo de @{usuario}"})
        @c.on(LiveEndEvent)
        async def _(e): manda({"tipo": "estado", "texto": "El directo ha terminado"})
        @c.on(CommentEvent)
        async def _(e): manda({"tipo": "comentario", "texto": (e.comment or "")[:80], **quien(e.user)})
        @c.on(LikeEvent)
        async def _(e): manda({"tipo": "like", "n": int(e.count or 1), **quien(e.user)})
        @c.on(FollowEvent)
        async def _(e): manda({"tipo": "seguidor", **quien(e.user)})
        @c.on(GiftEvent)
        async def _(e):
            r = regalo(e)
            if r: print(f"  Da las gracias a {r['nombre']}: {r['n']} x {r['monedas']} monedas", flush=True)  # no cambia nada en el juego
        try: await c.connect()
        except Exception as x:
            n = type(x).__name__
            t = {"UserOfflineError": "Esperando a que empieces el directo", "UserNotFoundError": f"Esperando tu directo. TikTok aún no ve ninguno de @{usuario} (pasa si es el primero). Si no es tu usuario, borra usuario.txt", "SignatureRateLimitError": "Demasiados intentos seguidos: espero un poco"}.get(n, f"No he podido conectar ({n})")
            manda({"tipo": "estado", "texto": t + ". Lo intento otra vez en 30 segundos"})
        await asyncio.sleep(30)

def ips():
    """Direcciones de este PC en la red de casa, primero la que sale a internet."""
    L = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as q: q.connect(("192.168.1.1", 9)); L.append(q.getsockname()[0])
    except OSError: pass
    try: L += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError: pass
    L = [i for i in dict.fromkeys(L) if i.startswith(("192.168.", "10.", "172.")) and not i.startswith("192.168.56.")]
    return sorted(L, key=lambda i: not i.startswith("192.168.")) or ["(no encuentro la wifi)"]

def main():
    f = os.path.join(AQUI, "usuario.txt")
    if not os.path.exists(f):
        u = input("Tu usuario de TikTok, sin la @ (Intro para tudecides01011): ").strip().lstrip("@") or "tudecides01011"
        open(f, "w", encoding="utf-8").write(u)
    u = open(f, encoding="utf-8").read().strip().lstrip("@")
    movil = "movil" in sys.argv  # solo entonces se puede abrir desde otros aparatos de la misma wifi
    s = ThreadingHTTPServer(("0.0.0.0" if movil else "127.0.0.1", PUERTO), Web); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://localhost:{PUERTO}/"
    if movil: print("\nEn el navegador del móvil, con la misma wifi, escribe:\n" + "".join(f"\n     {ip}:{PUERTO}/m" for ip in ips()) + "\n\nSi Windows pregunta, permite el acceso en redes privadas.")
    elif "--sin-ventana" not in sys.argv:
        rutas = [(v, r) for r in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe") for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        nav = next((x for v, r in rutas if os.path.exists(x := os.path.join(os.environ.get(v, ""), r))), None)
        # Ventana vertical propia, con su perfil aparte: así sigue dibujando aunque otra ventana la tape.
        if nav: subprocess.Popen([nav, "--app=" + url, "--user-data-dir=" + os.path.join(AQUI, "perfil"), "--window-size=576,1010", "--window-position=0,0", "--no-first-run", "--no-default-browser-check", "--autoplay-policy=no-user-gesture-required",
                                  "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-features=CalculateNativeWinOcclusion"])
        else: webbrowser.open(url)
    print("" if movil else "Juego abierto en " + url, "\nNo cierres esta ventana mientras dure el directo.\n")
    try: asyncio.run(tiktok(u))
    except KeyboardInterrupt: pass

if __name__ == "__main__": main()
