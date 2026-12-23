"""Motor 3D: revisión y render de un vídeo descrito en shots.js (ver DIRECCION_3D.md).
usage: python3 motor3d/render.py DIR LANG stills [t1 t2 ...]   # sin tiempos: 2 fotogramas por plano -> out3d_LANG/review_N.jpg
       python3 motor3d/render.py DIR LANG opening               # arranque distinto a los anteriores (opening_ok)
       python3 motor3d/render.py DIR LANG render [segundos]     # reanudable: repite la orden hasta que diga "ok": true
       python3 motor3d/render.py DIR LANG mux                   # solo sonido + unión (si cambias sfx)
El render guarda un mp4 por plano; un plano solo se rehace si cambian shots.js, el spec, la voz o el motor (borra su mp4 para forzarlo)."""
import base64, functools, glob, hashlib, io, json, os, re, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
D, LANG, MODE = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
OUT = os.path.join(D, f"out3d_{LANG}"); os.makedirs(OUT, exist_ok=True)
SPEC = json.load(open(os.path.join(D, f"spec_{LANG}.json"), encoding="utf-8"))
AUDIO = os.path.join(D, f"audio_{LANG}.mp3"); MP4 = os.path.join(D, SPEC["output_name"]); FPS = 30


class Hd(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}
    def log_message(self, *a): pass
    def end_headers(self): self.send_header("Cache-Control", "no-store"); super().end_headers()


class Page:
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        if not os.path.isdir(os.path.join(HERE, "node_modules", "three")):
            subprocess.check_call(["npm", "i", "--silent"], cwd=HERE)
        self.sv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Hd, directory=ROOT)); threading.Thread(target=self.sv.serve_forever, daemon=True).start()
        self.p = sync_playwright().start(); self.b = self.p.chromium.launch(); self.pg = self.b.new_page(); self.err = []
        self.pg.on("pageerror", lambda e: self.err.append(str(e)))
        self.pg.on("console", lambda m: self.err.append(m.text) if m.type == "error" and "favicon" not in m.text and "404" not in m.text else None)
        self.pg.goto(f"http://127.0.0.1:{self.sv.server_port}/motor3d/index.html?dir=/{os.path.relpath(D, ROOT)}&lang={LANG}")
        for _ in range(1200):
            if self.err: raise SystemExit("ERROR en shots/motor: " + "\n".join(self.err)[:1500])
            if self.pg.evaluate("!!window.ready"): break
            time.sleep(.1)
        else: raise SystemExit("la página no ha cargado en 2 minutos")
        self.dur = self.pg.evaluate("window.dur"); self.N = round(self.dur * FPS); self.cuts = [round(c * FPS) for c in self.pg.evaluate("window.cuts")] + [self.N]
        return self
    def frame(self, t, clean=False):
        d = self.pg.evaluate("([t,c])=>window.frame(t,.93,c)", [t, clean])
        if self.err: raise SystemExit(f"ERROR en t={t:.2f}: " + "\n".join(self.err)[:1500])
        return base64.b64decode(d.split(",")[1])
    def __exit__(self, *a): self.b.close(); self.p.stop(); self.sv.shutdown()


def sheet(items, path, cols=5, w=432):
    from PIL import Image, ImageDraw
    h = w * 16 // 9; rows = (len(items) + cols - 1) // cols; im = Image.new("RGB", (cols * (w + 4), rows * (h + 4)), "white"); d = ImageDraw.Draw(im)
    for i, (t, b, n) in enumerate(items):
        x, y = i % cols * (w + 4), i // cols * (h + 4); im.paste(Image.open(io.BytesIO(b)).resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + 118, y + 16), fill="black"); d.text((x + 3, y + 2), f"{n}  t={t:.2f}", fill="white")
    im.save(path, quality=88)


def opening(pg):
    sys.path.insert(0, os.path.join(ROOT, "tools")); import check_opening as CO; from PIL import Image
    class S0: start, end = 0, 1e9; prepare = staticmethod(lambda: None)
    return CO.run_opening(D, LANG, [S0], lambda i, fi: Image.open(io.BytesIO(pg.frame(fi / FPS + 1e-4, True))), pg.dur, FPS)


def sig():
    h = hashlib.sha1()
    for f in sorted(glob.glob(os.path.join(HERE, "*.js"))) + sorted(glob.glob(os.path.join(D, "shots*.js"))) + [os.path.join(D, f"spec_{LANG}.json"), os.path.join(D, f"timing_{LANG}.json")]: h.update(open(f, "rb").read())
    return h.hexdigest()


def mux(pg_sfx, dur):
    sys.path.insert(0, HERE); import sfx
    segs = sorted(glob.glob(os.path.join(OUT, "seg_*.mp4"))); segs = [s for s in segs if ".tmp" not in s]
    open(os.path.join(OUT, "list.txt"), "w").write("".join(f"file '{os.path.basename(s)}'\n" for s in segs))
    run = lambda *a: subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *a]); full = os.path.join(OUT, "full.mp4")
    run("-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"), "-c", "copy", full)
    wav = os.path.join(OUT, "mix.wav"); sfx.build(AUDIO, dur, pg_sfx, wav); m4a = os.path.join(OUT, "mix.m4a")
    run("-i", wav, "-af", "loudnorm=I=-14:TP=-1.2:LRA=7:linear=false", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", m4a)
    tmp = MP4[:-4] + ".tmp.mp4"; run("-i", full, "-i", m4a, "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", f"{dur:.3f}", "-movflags", "+faststart", tmp)
    if os.path.getsize(tmp) > 47e6:  # tope de 50 MB
        br = int(43e6 * 8 / dur / 1000 - 200); log = os.path.join(OUT, "2p")
        c = ["-vf", "hqdn3d=1.2:1.2:3:3", "-c:v", "libx264", "-preset", "medium", "-b:v", f"{br}k", "-maxrate", "12M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-passlogfile", log]
        run("-i", full, *c, "-pass", "1", "-an", "-f", "null", "-"); run("-i", full, "-i", m4a, "-map", "0:v", "-map", "1:a", *c, "-pass", "2", "-c:a", "copy", "-t", f"{dur:.3f}", "-movflags", "+faststart", tmp)
    os.replace(tmp, MP4)
    i = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames:format=duration,size", "-of", "json", MP4]))
    v = next(s for s in i["streams"] if s["codec_name"] == "h264"); mb = int(i["format"]["size"]) / 1e6; dd = float(i["format"]["duration"]); mind = float(SPEC.get("min_duration", 61))
    ok = (v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"]) == (1080, 1920, "yuv420p", "30/1") and any(s["codec_name"] == "aac" for s in i["streams"]) and mb < 50 and abs(dd - dur) < .15 and dd >= mind and abs(int(v["nb_frames"]) - dur * FPS) < 3
    print(json.dumps(dict(file=MP4, ok=bool(ok), size_mb=round(mb, 1), duration=dd, audio_duration=dur), ensure_ascii=False)); return ok


if __name__ == "__main__":
    with Page() as pg:
        if MODE == "stills":
            ts = [float(x) for x in sys.argv[4:]]; n = lambda t: max(i for i, c in enumerate(pg.cuts[:-1]) if c <= t * FPS + .01)
            if not ts: ts = [(a + (b - a) * k) / FPS for a, b in zip(pg.cuts, pg.cuts[1:]) for k in (.22, .85)]
            for f in glob.glob(os.path.join(OUT, "review_*.jpg")): os.remove(f)
            it = []; t0 = time.time()
            for t in ts: it.append((t, pg.frame(t), n(t)))
            for k in range(0, len(it), 20): sheet(it[k:k + 20], os.path.join(OUT, f"review_{k // 20 + 1}.jpg"))
            print(f"{len(ts)} fotogramas, {(time.time() - t0) / len(ts):.2f} s cada uno; {len(pg.cuts) - 1} planos, {pg.dur:.2f} s ->", *sorted(glob.glob(os.path.join(OUT, "review_*.jpg"))))
        elif MODE == "opening": sys.exit(1 if opening(pg) else 0)
        elif MODE == "mux": sys.exit(0 if mux(pg.pg.evaluate("window.sfx"), pg.dur) else 2)
        elif MODE == "render":
            lim = time.time() + (float(sys.argv[4]) if len(sys.argv) > 4 else 1e9); sf = os.path.join(OUT, "sig"); s = sig()
            if not (os.path.exists(sf) and open(sf).read() == s):
                if not SPEC.get("no_opening_check") and opening(pg): raise SystemExit("El arranque se parece a uno anterior: cámbialo antes de renderizar.")
                for f in glob.glob(os.path.join(OUT, "seg_*.mp4")): os.remove(f)
                open(sf, "w").write(s)
            for i, (a, b) in enumerate(zip(pg.cuts, pg.cuts[1:])):
                f = os.path.join(OUT, f"seg_{i:02d}.mp4")
                if os.path.exists(f): continue
                t0 = time.time(); tmp = f[:-4] + ".tmp.mp4"
                ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", tmp], stdin=subprocess.PIPE)
                for k in range(a, b):
                    if time.time() > lim:
                        ff.kill(); ff.wait(); left = (pg.N - a) / FPS; print(json.dumps(dict(ok=False, pendiente=f"plano {i} de {len(pg.cuts) - 1}, quedan ~{left:.0f} s de vídeo: repite la misma orden"), ensure_ascii=False)); sys.exit(3)
                    ff.stdin.write(pg.frame(k / FPS + 1e-4))
                ff.stdin.close()
                if ff.wait(): raise SystemExit(f"ffmpeg falló en el plano {i}")
                os.replace(tmp, f); print(f"plano {i}: {b - a} fotogramas en {time.time() - t0:.0f} s", flush=True)
            sys.exit(0 if mux(pg.pg.evaluate("window.sfx"), pg.dur) else 2)
