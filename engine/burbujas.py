"""Vídeo satisfactorio de la bola que se multiplica (motor «burbujas», desde el 25-12-2026; sustituye a multiball.py).

Bolas blandas y ligeras que se hinchan y EXPLOTAN como pompas al dividirse, con luz 3D. Física y dibujo en burbujas.c.

  ARENA=reloj THEME=candy python3 engine/burbujas.py DIR auto SEMILLA   # elige variante -> sim.json + events.txt + audio.wav
  python3 engine/burbujas.py DIR stills LANG [t…]                       # hoja de fotogramas -> out_LANG/review.jpg
  python3 engine/burbujas.py DIR render LANG [SEGUNDOS]                 # por tramos; repetir hasta "ok": true

Textos por variables: MB_TITLE_ES, MB_SUB_ES, MB_END1_ES, MB_NAME_ES (y _EN), como en multiball.py.
"""
import json, math, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
W, H, FPS, SR = 1080, 1920, 30, 44100
SRC, BIN = os.path.join(HERE, "burbujas.c"), "/tmp/burbujas_bin"
ARENAS = ["poly", "blade", "pegs", "pincers", "ring", "reloj", "molino"]

TEXT = {"es": dict(title="¿HASTA CUÁNTAS LLEGARÁ?", unit="BOLAS", one="BOLA", end1="¿LO VES OTRA VEZ?", end2="SÍGUENOS · TÚ DECIDES",
                   name="MULTIPLICA_01_es.mp4"),
        "en": dict(title="HOW MANY WILL IT REACH?", unit="BALLS", one="BALL", end1="WATCH IT AGAIN?", end2="FOLLOW · YOU DECIDE",
                   name="MULTIPLY_01_en.mp4")}
SUBS = {"ring": ("TOCA LOS PINCHOS, EXPLOTA Y SALEN DOS ENFRENTE", "HIT THE SPIKES: IT POPS AND TWO APPEAR ACROSS"),
        "poly": ("TOCA LOS PINCHOS, EXPLOTA Y SALEN DOS ENFRENTE", "HIT THE SPIKES: IT POPS AND TWO APPEAR ACROSS"),
        "blade": ("TOCA LA SIERRA, EXPLOTA Y SALEN DOS ENFRENTE", "HIT THE SAW: IT POPS AND TWO APPEAR ACROSS"),
        "pegs": ("TOCA UN PIVOTE, EXPLOTA Y SALEN DOS ENFRENTE", "HIT A PEG: IT POPS AND TWO APPEAR ACROSS"),
        "pincers": ("LA PILLAN LAS PINZAS Y SALEN DOS ENFRENTE", "CAUGHT BY THE PINCERS: TWO APPEAR ACROSS"),
        "reloj": ("AL SALIR DEL TUBO EXPLOTA Y SALEN DOS", "OUT OF THE TUBE, IT POPS INTO TWO"),
        "molino": ("ENTRA POR EL AZUL, SALE DOBLE POR EL NARANJA", "IN THROUGH BLUE, OUT DOUBLED THROUGH ORANGE")}

# BT/BB fondo arriba/abajo · RC aro · OC piezas · HC lo que hace explotar · EA/EB reflejos · GLOW luz del aro · acc color del texto
THEMES = {
    "neon": dict(BT=(.10, .12, .34), BB=(.04, .05, .18), RC=(.20, .75, 1), OC=(.62, .66, .85), HC=(1, .22, .42), EA=(.45, .60, 1), EB=(.12, .06, .32), GLOW=.75, acc=(120, 220, 255), key=0),
    "sunset": dict(BT=(.98, .56, .42), BB=(.62, .22, .48), RC=(1, .90, .74), OC=(1, .88, .78), HC=(.36, .10, .86), EA=(1, .82, .72), EB=(.62, .22, .42), GLOW=.18, acc=(255, 236, 190), key=3),
    "ocean": dict(BT=(.16, .62, .78), BB=(.04, .26, .50), RC=(.92, 1, .98), OC=(.88, .97, 1), HC=(1, .44, .30), EA=(.72, .95, 1), EB=(.05, .30, .48), GLOW=.20, acc=(200, 255, 246), key=-2),
    "candy": dict(BT=(1, .72, .82), BB=(.86, .52, .86), RC=(1, .97, 1), OC=(1, .95, .98), HC=(.93, .16, .46), EA=(1, .90, .96), EB=(.80, .50, .80), GLOW=.15, acc=(255, 250, 205), key=5),
    "forest": dict(BT=(.44, .70, .50), BB=(.10, .36, .32), RC=(1, .93, .72), OC=(.97, .90, .74), HC=(.95, .36, .20), EA=(.86, 1, .84), EB=(.10, .30, .24), GLOW=.20, acc=(244, 255, 176), key=-4),
    "space": dict(BT=(.24, .13, .46), BB=(.07, .04, .20), RC=(.86, .52, 1), OC=(.74, .68, .94), HC=(1, .32, .62), EA=(.68, .52, 1), EB=(.14, .05, .32), GLOW=.65, acc=(226, 200, 255), key=2),
    "retro": dict(BT=(.96, .80, .56), BB=(.80, .48, .34), RC=(.12, .46, .47), OC=(.16, .42, .44), HC=(.86, .22, .15), EA=(1, .93, .80), EB=(.60, .36, .26), GLOW=.08, acc=(255, 246, 214), key=-5),
}


def build():
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(SRC):
        tmp = BIN + str(os.getpid())
        subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-w", SRC, "-o", tmp, "-lm"])
        os.replace(tmp, BIN)


def args(pp, theme=None):
    a = [f"{k}={v}" for k, v in pp.items()]
    if theme:
        a += [f"{k}=" + (",".join(map(str, v)) if isinstance(v, tuple) else str(v)) for k, v in THEMES[theme].items() if k.isupper()]
    return a


def sim(pp):
    r = subprocess.run([BIN, "sim", *args(pp)], capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise SystemExit(r.stderr)
    t1, tc, dur, n, gap = r.stdout.split()
    return float(t1), float(tc), float(dur), int(n), float(gap)


def variant(rng, arena):
    """Una variante al azar del escenario: forma, ritmo y tamaño."""
    cap = int(rng.choice([300, 400, 500]))
    pp = dict(ARENA=arena, CAP=cap, BR=round({300: 20.5, 400: 18, 500: 16.2}[cap] * (.9 if arena in ("poly", "reloj") else 1), 2), HUE0=round(float(rng.uniform()), 3))
    pick = lambda *a: rng.choice(a).item()
    if arena == "ring": pp.update(NCRUSH=pick(1, 2), SPAN=round(float(rng.uniform(.7, 1.0)), 3))
    if arena == "poly": pp.update(NSIDES=pick(5, 6, 8)); pp["SPIKED"] = 1 if pp["NSIDES"] == 5 else pick(1, 2)
    if arena == "blade": pp.update(NBLADE=pick(1, 2))
    if arena == "pegs": pp.update(NPEG=pick(1, 2, 3), PEGR=round(float(rng.uniform(36, 52)), 1), PRING=round(float(rng.uniform(.8, 1)), 3))
    if arena == "pincers": pp.update(NPINZ=pick(1, 2), PER=round(float(rng.uniform(1.6, 2.6)), 2), AMAX=round(float(rng.uniform(.9, 1.4)), 3))
    if arena == "reloj": pp.update(NHAND=pick(1, 1, 2), GATE=round(float(rng.uniform(1.08, 1.32)), 3), HOOKR=round(float(rng.uniform(.45, .58)), 3))
    if arena == "molino": pp.update(NSAIL=pick(3, 4), PORTA=round(float(rng.uniform(2.4, 2.9)), 3), PORTB=round(float(rng.uniform(-.9, -.35)), 3), PORTR=round(float(rng.uniform(46, 56)), 1))
    return pp


RANGO = {"ring": (.12, .7), "poly": (.12, .7), "blade": (.12, 1.0), "pegs": (.15, 1.2), "pincers": (.12, .8), "reloj": (.7, 2.0), "molino": (.4, 1.15)}


def auto(out, seed):
    """Busca una partida que explote pronto (0,5-3,5 s) y llegue a la meta a los 55,6-61 s (vídeo de 62-67,5 s)."""
    build(); os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(seed)
    arena = os.environ.get("ARENA") or str(rng.choice(ARENAS))
    theme = os.environ.get("THEME") or str(rng.choice(list(THEMES)))
    assert arena in ARENAS and theme in THEMES, (arena, theme)
    best = None
    for ronda in range(14):
        base = variant(rng, arena); lo, hi = RANGO[arena]; cands = []
        for _ in range(40):
            c = dict(base, SEED=int(rng.integers(1, 9999)), OMEGA=round(float(rng.uniform(lo, hi)), 3), KICK=round(float(rng.uniform(480, 700))))
            if arena not in ("reloj", "molino"): c.update(variant(rng, arena), G=round(float(rng.uniform(220, 600))))
            cands.append(c)
        with ThreadPoolExecutor(os.cpu_count()) as ex:
            res = list(ex.map(sim, cands))
        for pp, (t1, tc, dur, n, gap) in zip(cands, res):
            if tc < 0 or not 55.6 <= tc <= 61 or not .4 <= t1 <= 4.2: continue
            sc = abs(t1 - 1.4) + .1 * abs(tc - 57) + .5 * max(0, gap - 3)  # gap: el rato más largo sin explosiones
            if best is None or sc < best[0]: best = (sc, pp, t1, tc, dur, gap)
        print(f"ronda {ronda}: {sum(r[1] > 0 for r in res)}/40 llegan; mejor {best and [round(x, 1) for x in best[2:]]}", flush=True)
        if best and ronda >= 2 and best[0] <= (2.2 if ronda < 6 else 4): break
    if not best: raise SystemExit("no se ha encontrado ninguna variante: prueba otra semilla")
    _, pp, t1, tc, dur, gap = best
    ev = os.path.join(out, "events.txt")
    subprocess.check_call([BIN, "log", *args(pp), f"OUT={ev}"], stdout=subprocess.DEVNULL)
    json.dump(dict(seed=pp["SEED"], params=pp, theme=theme, t1=t1, t_cap=tc, dur=dur, nframes=round(dur * FPS)), open(os.path.join(out, "sim.json"), "w"), indent=1)
    audio(out)
    print(json.dumps(dict(arena=arena, theme=theme, meta=pp["CAP"], primera=t1, t_cap=tc, dur=dur, mayor_pausa=gap)))


def events(out):
    p, f, b, n, x, sp = [], [], [], [], None, []
    for l in open(os.path.join(out, "events.txt")):
        k, *v = l.split()
        if k == "n": n.append(int(v[1]))
        elif k == "p": p.append((float(v[0]), float(v[1]), int(v[2])))
        elif k == "f": f.append((float(v[0]), float(v[1]), int(v[2])))
        elif k == "b": b.append((float(v[0]), float(v[1]), float(v[2])))
        elif k == "s": sp.append((float(v[0]), float(v[1])))
        elif k == "x": x = float(v[0])
    events.sp = sp
    return p, f, b, n, x


# ======================================================================= sonido
def pop(f0, dur, amp, rng, click=1.0):
    """Pompa que revienta: chasquido de la película + «blop» cuyo tono sube de golpe."""
    n = int(dur * 5.5 * SR); t = np.arange(n) / SR
    fr = f0 * (1 + .95 * (1 - np.exp(-t / (dur * .55)))); ph = 2 * np.pi * np.cumsum(fr) / SR
    env = np.minimum(1, t / .0012) * np.exp(-t / dur)
    s = env * (np.sin(ph) + .22 * np.sin(2 * ph + .4) + .07 * np.sin(3 * ph))
    s += .55 * np.exp(-t / .012) * np.minimum(1, t / .0008) * np.sin(2 * np.pi * np.cumsum(150 + 130 * np.exp(-t / .008)) / SR)
    m = int(.016 * SR); nz = rng.normal(0, 1, m); nz = np.diff(nz, prepend=0) * np.exp(-np.arange(m) / SR / .0028)
    s[:m] += click * .16 * nz
    return amp * s


def audio(out):
    meta = json.load(open(os.path.join(out, "sim.json"))); p, f, b, _, x = events(out); rng = np.random.default_rng(5)
    key = THEMES[meta["theme"]]["key"]; dur = meta["dur"]; N = int((dur + 1) * SR); mix = np.zeros((N, 2)); wet = np.zeros((N, 2))
    note = lambda k: 262 * 2 ** ((key + 12 * (k // 5) + [0, 2, 4, 7, 9][k % 5]) / 12)

    def put(s, t, xx, w=.25):
        i = int(t * SR); s = s[:max(0, N - i)]; a = (np.clip(xx / 520, -1, 1) * .55 + 1) * np.pi / 4; g = np.array([np.cos(a), np.sin(a)]) * 1.41
        mix[i:i + len(s)] += s[:, None] * g; wet[i:i + len(s)] += w * s[:, None] * g
    # una pompa por explosión; a medida que hay más bolas suena más aguda y más corta, como un crepitar
    last = -1; cap = meta["params"]["CAP"]
    for t, xx, n in p:
        lv = math.log2(max(2, n)) / math.log2(cap); gap = t - last; last = t
        k = int(5.5 * lv + rng.integers(-1, 3)); a = .50 - .24 * lv
        if gap < .02: a *= .55
        put(pop(note(max(0, k)), .075 - .040 * lv, a, rng, .8 + .8 * lv), t, xx, .30)
    for t, xx in events.sp:   # las dos nuevas se inflan enfrente: dos «blip» redondos y suaves
        lv = math.log2(max(2, 1 + sum(q[0] <= t for q in p))) / math.log2(cap)
        for j in (0, 1): put(pop(note(int(2 + 5.5 * lv) + 2 * j) * .75, .055 - .02 * lv, .20 - .12 * lv, rng, .15), t + .05 * j, xx, .5)
    for t, xx, v in b:   # rebotes: toque de goma, muy suave
        tt = np.arange(int(.09 * SR)) / SR; put(min(.10, v / 6500) * np.sin(2 * np.pi * (170 * tt + 1.1 * (1 - np.exp(-tt / .012)))) * np.exp(-tt / .022) * np.minimum(1, tt / .002), t, xx, .2)
    if x:   # final: soplo + cascada de pompas que sube de tono
        nz = rng.normal(0, 1, int(1.1 * SR)); tt = np.arange(len(nz)) / SR; k = np.ones(60) / 60; put(.9 * np.convolve(nz, k, "same") * np.minimum(1, tt / .02) * np.exp(-tt / .28), x, 0, .5)
        put(.5 * np.sin(2 * np.pi * (46 * tt + 2.4 * (1 - np.exp(-tt / .05)))) * np.exp(-tt / .30) * np.minimum(1, tt / .004), x, 0, .2)
        tot = max(1, len(f)); prev = -1
        for i, (t, xx, _) in enumerate(f):
            if t - prev < .0035: continue
            prev = t; q = i / tot; put(pop(note(int(1 + 7 * q + rng.integers(0, 3))), .036 + .02 * (q > .985), .23 + .10 * (q > .96), rng, 1.5), t, xx, .4)
        for j, kk in enumerate((5, 7, 9, 10, 12)):   # acorde suave de campanitas al terminar
            tt = np.arange(int(3 * SR)) / SR; fr = note(kk); put(.075 * (np.sin(2 * np.pi * fr * tt) + .25 * np.sin(2 * np.pi * 2.76 * fr * tt) * np.exp(-tt / .15)) * np.exp(-tt / .9) * np.minimum(1, tt / .004), (f[-1][0] if f else x) + .10 + .09 * j, (j - 2) * 160, .7)
    # colchón cálido muy bajo que crece con la cuenta
    tt = np.arange(N) / SR; sw = np.clip(tt / meta["t_cap"], 0, 1) ** 1.5 * (np.clip((x - tt) / .15, 0, 1) if x else 1)
    for i, (kk, d) in enumerate(((-10, 0), (-7, .3), (-5, -.3), (-3, .2))):
        fr = note(kk + 5) / 2 * 2 ** (d / 1200 * 12); lfo = .75 + .25 * np.sin(2 * np.pi * (.07 + .03 * i) * tt + i)
        for ch in (0, 1): mix[:, ch] += (.010 + .020 * sw) * lfo * np.sin(2 * np.pi * fr * (1 + (.0015 if ch else -.0015)) * tt + i)
    # sala pequeña
    L = int(.7 * SR); e = np.exp(-np.arange(L) / SR / .13); from_ = np.random.default_rng(3); n2 = 1 << math.ceil(math.log2(N + L))
    for ch in (0, 1):
        ir = from_.normal(0, 1, L) * e; ir = np.convolve(ir, np.ones(5) / 5, "same"); ir[:int(.006 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
        mix[:, ch] += .75 * np.fft.irfft(np.fft.rfft(wet[:, ch], n2) * np.fft.rfft(ir, n2), n2)[:N]
    mix = np.tanh(mix * 1.25)[:int(round(dur * SR))]; g = np.clip((dur - np.arange(len(mix)) / SR) / .6, 0, 1); mix *= g[:, None]
    import soundfile as sf
    sf.write(os.path.join(out, "audio.wav"), (mix / max(1e-6, np.abs(mix).max()) * .9).astype(np.float32), SR)


# ======================================================================= rótulos
class Hud:
    def __init__(self, out, lang):
        from PIL import Image, ImageDraw, ImageFont
        self.I, self.D = Image, ImageDraw
        self.meta = meta = json.load(open(os.path.join(out, "sim.json"))); L = dict(TEXT[lang]); u = lang.upper()
        L["sub"] = SUBS[meta["params"]["ARENA"]][lang == "en"]
        for k in ("title", "sub", "end1"): L[k] = os.environ.get(f"MB_{k.upper()}_{u}", L[k])
        self.L = L; self.p, self.f, _, self.n, self.x = events(out); self.tp = np.array([q[0] for q in self.p]); self.cap = meta["params"]["CAP"]
        fonts = "/usr/share/fonts/truetype/google-fonts/ofl"
        import glob
        lil = glob.glob(os.path.join(HERE, "fonts", "LilitaOne*.ttf")) + glob.glob(f"{fonts}/lilitaone/*.ttf")
        self.ff = lil[0] if lil else f"{fonts}/anton/Anton-Regular.ttf"
        self.F = lambda s: ImageFont.truetype(self.ff, int(s)); self.acc = THEMES[meta["theme"]]["acc"]; self.cache = {}
        self.title = self.fit(L["title"], 88, 960, (255, 255, 255)); self.sub = self.fit(L["sub"], 42, 960, self.acc)
        self.e1 = self.fit(L["end1"], 92, 960, (255, 255, 255)); self.e2 = self.fit(L["end2"], 48, 900, self.acc)

    def text(self, s, size, col):
        k = (s, int(size), col)
        if k not in self.cache:
            if len(self.cache) > 400: self.cache.clear()
            f = self.F(size); st = max(3, int(size * .085)); x0, y0, x1, y1 = f.getbbox(s, stroke_width=st); sh = max(2, int(size * .07))
            im = self.I.new("RGBA", (x1 - x0 + 8, y1 - y0 + 8 + sh), (0, 0, 0, 0)); d = self.D.Draw(im)
            d.text((4 - x0, 4 - y0 + sh), s, font=f, fill=(20, 12, 36, 255), stroke_width=st, stroke_fill=(20, 12, 36, 255))
            d.text((4 - x0, 4 - y0), s, font=f, fill=col + (255,), stroke_width=st, stroke_fill=(20, 12, 36, 255)); self.cache[k] = np.asarray(im)
        return self.cache[k]

    def fit(self, s, size, mx, col):
        while self.text(s, size, col).shape[1] > mx: size -= 2
        return self.text(s, size, col)

    def put(self, a, im, cx, cy, al=1.0, k=1.0):
        import cv2
        if al <= 0: return
        if abs(k - 1) > .004: im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR)
        h, w = im.shape[:2]; x, y = int(cx - w / 2), int(cy - h / 2); x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0: return
        q = im[y0 - y:y1 - y, x0 - x:x1 - x]; m = q[..., 3:].astype(np.float32) * (al / 255); r = a[y0:y1, x0:x1]; r[:] = (r * (1 - m) + q[..., :3] * m).astype(np.uint8)

    def draw(self, a, fi):
        t = fi / FPS; n = self.n[min(fi, len(self.n) - 1)]; x = self.x; fin = x is not None and t >= x
        out = 1 - min(1, max(0, (t - x - .1) / .3)) if fin else 1
        self.put(a, self.title, W / 2, 232, out if fin else 1); self.put(a, self.sub, W / 2, 318, out if fin else 1)
        i = np.searchsorted(self.tp, t) - 1; dt = t - self.tp[i] if i >= 0 else 9; pk = 1 + .16 * math.exp(-dt * 9) * math.cos(dt * 22)
        yel = (255, 214, 64)
        if not fin:
            self.put(a, self.text(f"{n}", 150, yel if n > 1 else (255, 255, 255)), W / 2, 1468, 1, pk)
            u = self.text(self.L["one"] if n == 1 else self.L["unit"], 48, (255, 255, 255)); self.put(a, u, W / 2, 1572)
        else:
            tl = (self.f[-1][0] if self.f else x) - .5; e = lambda s, d=.45: (lambda q: 1 + 2.7 * (q - 1) ** 3 + 1.7 * (q - 1) ** 2)(min(1, max(0, (t - s) / d)))
            q = min(1, max(0, (t - x - .1) / .6)); q = q * q * (3 - 2 * q); wob = 1 + .012 * math.sin(t * 5)
            self.put(a, self.text(f"{n}", 300, yel), W / 2, 1468 - 640 * q, 1, (.5 + .5 * q) * wob * pk); self.put(a, self.text(self.L["unit"], 96, (255, 255, 255)), W / 2, 1572 - 540 * q, 1, .5 + .5 * q)
            k = e(tl + .7);
            if t > tl + .7: self.put(a, self.e1, W / 2, 1235, min(1, k), max(.05, k))
            k = e(tl + 1.1)
            if t > tl + 1.1: self.put(a, self.e2, W / 2, 1335, min(1, k), max(.05, k))
        return a


def frames(meta, f0, f1, step=1, spp=4):
    p = subprocess.Popen([BIN, "draw", *args(meta["params"], meta["theme"]), f"F0={f0}", f"F1={f1}", f"STEP={step}", f"SPP={spp}"], stdout=subprocess.PIPE, bufsize=W * H * 3)
    try:
        while True:
            b = p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
    finally:
        p.stdout.close(); p.wait()


def stills(out, lang, ts):
    import cv2
    build(); od = os.path.join(out, f"out_{lang}"); os.makedirs(od, exist_ok=True); h = Hud(out, lang); m = h.meta; ims = []
    if not ts: ts = [0, m["t1"] - .03, m["t1"] + .12, m["t1"] + .4, 12, 25, 38, 48, m["t_cap"] - .5, h.x + .15, h.x + 1.4, m["dur"] - 1]
    for t in ts:
        fi = min(m["nframes"] - 2, int(t * FPS)); a = next(frames(m, fi, fi + 1)); h.draw(a, fi); cv2.imwrite(os.path.join(od, f"f_{t:.2f}.png"), a[..., ::-1])
        s = cv2.resize(a, (432, 768), interpolation=cv2.INTER_AREA); cv2.putText(s, f"{t:.2f}", (6, 760), 0, .5, (255, 255, 255), 1); ims.append(s)
    while len(ims) % 6 and len(ims) > 6: ims.append(np.zeros_like(ims[0]))
    c = min(6, len(ims)); g = np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)]); cv2.imwrite(os.path.join(od, "review.jpg"), g[..., ::-1], [1, 90]); print(os.path.join(od, "review.jpg"))


def render(out, lang, budget):
    build(); t0 = time.time(); od = os.path.join(out, f"out_{lang}"); os.makedirs(od, exist_ok=True); h = Hud(out, lang); m = h.meta; nf = m["nframes"]; SEG = 150; parts = []
    import hashlib
    sig = hashlib.md5((json.dumps(m) + json.dumps(h.L) + open(SRC).read() + open(__file__).read()).encode()).hexdigest()[:10]
    for f0 in range(0, nf, SEG):
        f1 = min(nf, f0 + SEG); p = os.path.join(od, f"seg_{sig}_{f0:05d}.mp4"); parts.append(p)
        if os.path.exists(p): continue
        if time.time() - t0 > budget: print(json.dumps(dict(ok=False, pendiente=f"fotograma {f0} de {nf}: repite la misma orden"))); return
        tmp = p[:-4] + "_tmp.mp4"; ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-maxrate", "6M", "-bufsize", "9M", "-pix_fmt", "yuv420p", "-video_track_timescale", "15360", tmp], stdin=subprocess.PIPE); k = 0
        for i, a in enumerate(frames(m, f0, f1)): ff.stdin.write(h.draw(a, f0 + i).tobytes()); k += 1
        ff.stdin.close()
        if ff.wait() or k != f1 - f0: raise SystemExit(f"tramo {f0}: {k} fotogramas de {f1 - f0}")
        os.replace(tmp, p); print(f"tramo {f0 // SEG + 1}/{math.ceil(nf / SEG)} a los {time.time() - t0:.0f} s", flush=True)
    lst = os.path.join(od, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts)); name = os.environ.get(f"MB_NAME_{lang.upper()}", h.L["name"]); fin = os.path.join(out, name)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(out, "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=44100", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(m["dur"]), fin])
    j = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height,pix_fmt,r_frame_rate", "-of", "json", fin])); v = [s for s in j["streams"] if s.get("width")][0]; d, mb = float(j["format"]["duration"]), int(j["format"]["size"]) / 1e6
    ok = v["width"] == W and v["height"] == H and v["pix_fmt"] == "yuv420p" and v["r_frame_rate"] == "30/1" and 61 < d < 75 and mb < 50 and len(j["streams"]) == 2
    print(json.dumps(dict(file=fin, ok=ok, duration=round(d, 2), size_mb=round(mb, 1))))


if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    out, cmd, r = sys.argv[1], sys.argv[2], sys.argv[3:]
    if cmd == "auto": auto(out, int(r[0]))
    elif cmd == "audio": audio(out)
    elif cmd == "stills": stills(out, r[0], [float(x) for x in r[1:]])
    elif cmd == "render": render(out, r[0], float(r[1]) if len(r) > 1 else 460)
    else: raise SystemExit(__doc__)
