"""Divulgación: una noticia o descubrimiento científico contado en ~65 s con escenas 3D (hueco de las 21:00).

usage:
  python3 engine/divul.py DIR LANG voice    # comprueba el spec y el arranque, voz Kokoro + efectos -> audio_LANG.mp3, timing_LANG.json
  python3 engine/divul.py DIR LANG stills   # hoja de revisión DIR/out_LANG/review.jpg + regla de arranque (opening_ok)
  python3 engine/divul.py DIR LANG render   # vídeo final DIR/<output_name> + comprobación ffprobe
  python3 engine/divul.py - - catalog       # todos los objetos 3D en /tmp/divul_catalog.jpg
  python3 engine/divul.py - - worlds        # todos los mundos en /tmp/divul_worlds.jpg
El formato del spec está en DIVULGACION.md.
"""
import json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
os.environ.setdefault("PYTHONHASHSEED", "0")
import numpy as np
import cv2
from PIL import Image, ImageDraw
from gl3d import Renderer, Scene, Camera, T, S, RX, RY, RZ, chain
import look3d
import props3d as P3
import lv
from lv import txt, pill, put, anim, card, glow, ease, eout, eback, clamp, lerp, font, WHITE, YEL

W, H, FPS = 1080, 1920, 30
lv.W, lv.H = W, H
RS = 0.75                       # escala del render 3D (se reescala a 1080x1920)
RW, RH = int(W * RS), int(H * RS)
SR = 44100  # igual que tts.SR
KINDS = ("hook", "object", "place", "compare", "number", "list", "people", "timeline", "question")
CAMS = ("orbit", "push", "crane", "pull", "low", "top", "drift")
ACC = {"rojo": (200, 46, 46), "naranja": (232, 140, 36), "azul": (40, 110, 210), "verde": (34, 150, 90),
       "morado": (124, 70, 190), "turquesa": (20, 150, 160), "amarillo": (232, 186, 40)}
TAIL = 1.6                      # segundos finales tras la última frase

lv.chars.STYLES.update({
    "cientifica": dict(skin=(236, 196, 164), hair=(70, 42, 30), top=(246, 246, 248), inner=(120, 160, 210),
                       pants=(44, 52, 70), shoes=(40, 40, 44), hair_style="bun", female=True, open=True, glasses=True),
    "cientifico": dict(skin=(214, 170, 136), hair=(36, 30, 28), top=(246, 246, 248), inner=(150, 70, 70),
                       pants=(50, 50, 60), shoes=(30, 30, 34), hair_style="neat", open=True, beard=True),
    "exploradora": dict(skin=(226, 182, 146), hair=(120, 70, 36), top=(186, 160, 110), inner=(240, 232, 214),
                        pants=(110, 96, 70), shoes=(70, 50, 34), hair_style="long", female=True, open=True),
    "explorador": dict(skin=(196, 146, 110), hair=(40, 30, 26), top=(80, 120, 96), inner=(236, 236, 226),
                       pants=(96, 86, 66), shoes=(60, 44, 30), hair_style="curly"),
    "mayor": dict(skin=(232, 196, 164), hair=(220, 220, 222), top=(52, 70, 110), inner=(230, 230, 230),
                  pants=(48, 50, 58), shoes=(30, 30, 34), hair_style="bald", glasses=True, open=True),
})
WHO = tuple(k for k in ("cientifica", "cientifico", "exploradora", "explorador", "mayor"))


# ======================================================================= spec / timing
class Ctx:
    pass


X = Ctx()


def setup(d, lang):
    X.dir, X.lang = os.path.abspath(d), lang
    X.spec = json.load(open(os.path.join(X.dir, f"spec_{lang}.json"), encoding="utf-8"))
    X.out = os.path.join(X.dir, f"out_{lang}")
    os.makedirs(X.out, exist_ok=True)
    X.audio = os.path.join(X.dir, f"audio_{lang}.mp3")
    X.timing = os.path.join(X.dir, f"timing_{lang}.json")
    X.mp4 = os.path.join(X.dir, X.spec["output_name"])
    X.acc = tuple(X.spec.get("accent_rgb") or ACC.get(X.spec.get("accent", "naranja"), ACC["naranja"]))
    X.seed = int(X.spec.get("episode", 1))
    if os.path.exists(X.timing):
        tm = json.load(open(X.timing, encoding="utf-8"))
        X.tm = tm
        X.dur = tm["duration"]
        X.words = [tuple(w) for w in tm["words"]]
        X.scn = tm["scenes"]
        X.caps = build_caps()


def split_phrases(say):
    parts = re.split(r"(?<=[.!?…])\s+", say.strip())
    return [p.strip() for p in parts if p.strip()]


def word_count(spec):
    return sum(len(sc["say"].split()) for sc in spec["scenes"])


def validate(spec):
    """Errores de estructura del spec (se comprueban antes de generar la voz)."""
    e = []
    for k in ("output_name", "voice", "kicker", "source", "episode", "scenes", "topic"):
        if k not in spec:
            e.append(f"falta el campo «{k}»")
    sc = spec.get("scenes") or []
    if not 6 <= len(sc) <= 11:
        e.append(f"hay {len(sc)} escenas: tienen que ser entre 6 y 11")
    if sc and sc[0].get("kind") != "hook":
        e.append("la primera escena tiene que ser kind «hook»")
    if sc and sc[-1].get("kind") != "question":
        e.append("la última escena tiene que ser kind «question»")
    if sc:
        first = split_phrases(sc[0].get("say", ""))[0] if sc[0].get("say") else ""
        if len(first.split()) > 8:
            e.append(f"la primera frase tiene {len(first.split())} palabras (máximo 8): «{first}»")
    n = word_count(spec) if sc and all("say" in s for s in sc) else 0
    if not 170 <= n <= 195:
        e.append(f"el guion tiene {n} palabras: tiene que tener entre 170 y 195")
    for i, s in enumerate(sc):
        k = s.get("kind")
        if k not in KINDS:
            e.append(f"escena {i}: kind «{k}» no existe ({', '.join(KINDS)})")
            continue
        if not s.get("say"):
            e.append(f"escena {i}: falta «say»")
        w = s.get("world", "campo")
        if w not in P3.WORLDS:
            e.append(f"escena {i}: world «{w}» no existe ({', '.join(P3.WORLDS)})")
        if s.get("cam") and s["cam"] not in CAMS:
            e.append(f"escena {i}: cam «{s['cam']}» no existe ({', '.join(CAMS)})")
        objs = []
        if k in ("hook", "object", "question", "number", "people", "place") and s.get("obj"):
            objs.append(s["obj"])
        if k in ("hook", "object", "question") and not s.get("obj"):
            e.append(f"escena {i}: falta «obj»")
        for it in s.get("items", []) + s.get("points", []):
            if it.get("obj"):
                objs.append(it["obj"])
        if k in ("compare", "list") and not 2 <= len(s.get("items", [])) <= 3:
            e.append(f"escena {i}: «items» necesita 2 o 3 elementos")
        if k == "compare":
            for it in s.get("items", []):
                if not isinstance(it.get("size"), (int, float)) or it["size"] <= 0:
                    e.append(f"escena {i}: cada item de compare necesita «size» (metros, número > 0)")
        if k == "timeline" and not 2 <= len(s.get("points", [])) <= 4:
            e.append(f"escena {i}: «points» necesita entre 2 y 4 elementos")
        if k == "number" and not s.get("value"):
            e.append(f"escena {i}: falta «value»")
        if k == "people" and not s.get("quote"):
            e.append(f"escena {i}: falta «quote»")
        if k == "place" and not s.get("place"):
            e.append(f"escena {i}: falta «place»")
        for who in s.get("who", []):
            if who not in WHO:
                e.append(f"escena {i}: who «{who}» no existe ({', '.join(WHO)})")
        for o in objs:
            if o not in P3.MODELS and not (k == "compare" and o == "person"):
                e.append(f"escena {i}: obj «{o}» no existe (mira la lista en DIVULGACION.md)")
    return e


# ======================================================================= voice
def tone(freq, dur, decay, amp):
    t = np.arange(int(dur * SR)) / SR
    return (amp * np.sin(2 * np.pi * freq * t) * np.exp(-t / decay)).astype(np.float32)


def elem_times(t0, t1, n, lead=0.35):
    """Momento en que aparece cada uno de n elementos (etiquetas, items...) dentro de una escena."""
    if n <= 0:
        return []
    span = max(0.6, (t1 - t0) - lead - 1.2)
    return [t0 + lead + span * k / max(1, n) for k in range(n)]


def make_voice():
    import soundfile as sf
    import tts
    k = tts.load()
    klang = X.spec.get("kokoro_lang", "es" if X.lang == "es" else "en-us")
    out, t, scenes, words = [], 0.0, [], []
    for si, sc in enumerate(X.spec["scenes"]):
        phs = []
        for pi, ph in enumerate(split_phrases(sc["say"])):
            say = re.sub(r"\b([A-ZÁÉÍÓÚÑ]{2,})\b", lambda m: m.group(1).lower(), ph)
            a, _ = k.create(say, voice=X.spec["voice"], speed=X.spec.get("speed", 1.0), lang=klang)
            idx = np.where(np.abs(a) > 0.01)[0]
            a = a[max(0, idx[0] - int(0.01 * SR)): idx[-1] + int(0.02 * SR)].astype(np.float32)
            d = len(a) / SR
            phs.append([round(t, 3), round(t + d, 3), ph])
            ws = ph.split()
            wts = [len(re.sub(r"[^\w]", "", w)) + 2 for w in ws]
            acc = t
            for w, wt in zip(ws, wts):
                dd = d * wt / sum(wts)
                words.append([w, round(acc, 3), round(acc + dd * 0.95, 3)])
                acc += dd
            out.append(a)
            t += d
            gap = 0.42 if ph.endswith(("?", ".", "…", "!")) else 0.25
            last = si == len(X.spec["scenes"]) - 1 and pi == len(split_phrases(sc["say"])) - 1
            if not last:
                out.append(np.zeros(int(gap * SR), np.float32))
                t += gap
        scenes.append(dict(phrases=phs))
    out.append(np.zeros(int(TAIL * SR), np.float32))
    voice = np.concatenate(out)
    dur = len(voice) / SR
    starts = [0.0] + [max(0.0, s["phrases"][0][0] - 0.3) for s in scenes[1:]]
    for i, s in enumerate(scenes):
        s["start"] = round(starts[i], 3)
        s["end"] = round(starts[i + 1] if i + 1 < len(scenes) else dur, 3)
    mix = voice.copy()
    rng = np.random.default_rng(5)

    def add(sig, at):
        i0 = int(at * SR)
        n = min(len(sig), len(mix) - i0)
        if n > 0 and i0 >= 0:
            mix[i0:i0 + n] += sig[:n]
    nz = rng.normal(0, 1, int(0.45 * SR)).astype(np.float32)
    nz = np.convolve(nz, np.ones(55) / 55, "same")
    whoosh = (nz * np.sin(np.linspace(0, np.pi, len(nz))) ** 2 * 0.13).astype(np.float32)
    pop = tone(880, 0.12, 0.03, 0.07) + tone(1320, 0.12, 0.02, 0.04)
    boom = tone(55, 1.2, 0.45, 0.30) + tone(110, 1.2, 0.25, 0.10)
    ding = tone(1046.5, 0.9, 0.3, 0.11) + tone(1568, 0.9, 0.2, 0.05)
    add(boom, 0.0)
    for i, s in enumerate(scenes):
        if i:
            add(whoosh, s["start"] - 0.1)
        sp = X.spec["scenes"][i]
        n = len(sp.get("labels", [])) + len(sp.get("items", [])) + len(sp.get("points", []))
        for tt in elem_times(s["start"], s["end"], n):
            add(pop, tt)
    add(ding, scenes[-1]["start"] + 0.2)
    peak = np.abs(mix).max()
    if peak > 0.95:
        mix *= 0.95 / peak
    wav = X.audio[:-4] + ".wav"
    sf.write(wav, mix, SR)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "44100", "-b:a", "192k", X.audio])
    os.remove(wav)
    json.dump(dict(duration=round(dur, 3), scenes=scenes, words=words), open(X.timing, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    lo, hi = X.spec.get("min_s", 61.5), X.spec.get("max_s", 70.0)
    ok = lo <= dur <= hi
    print(json.dumps(dict(audio=X.audio, duration=round(dur, 2), words=word_count(X.spec), duration_ok=ok), ensure_ascii=False))
    if not ok:
        print(f"La duración tiene que estar entre {lo} y {hi} s: " + ("alarga" if dur < lo else "acorta") + " el guion y repite voice.")
        sys.exit(1)


# ======================================================================= captions & HUD
def build_caps():
    out, cur = [], []
    for w in X.words:
        if cur and (len(" ".join(x[0] for x in cur + [w])) > 18 or w[1] - cur[-1][2] > 0.35):
            out.append(cur); cur = []
        cur.append(w)
        if w[0][-1] in ".:,?!;":
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    res = []
    for i, ch in enumerate(out):
        nxt = out[i + 1][0][1] if i + 1 < len(out) else X.dur
        res.append((ch[0][1], min(nxt, ch[-1][2] + 0.45), [(w.upper(), a, b) for w, a, b in ch]))
    return res


def captions(img, t):
    cur = None
    for c in X.caps:
        if c[0] <= t < c[1]:
            cur = c
    if not cur:
        return
    f = font("mont", 66, 850)
    sp = f.getlength(" ")
    total = sum(f.getlength(w) for w, _, _ in cur[2]) + sp * (len(cur[2]) - 1)
    lay = Image.new("RGBA", (int(total) + 60, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = 30
    for w, ws, we in cur[2]:
        d.text((x, 26), w, font=f, fill=YEL if ws <= t < we + 0.08 else WHITE, stroke_width=9, stroke_fill=(10, 10, 16))
        x += f.getlength(w) + sp
    p = ease((t - cur[0]) / 0.12)
    put(img, lay, W / 2, 1450, min(1.0, 980 / lay.width) * (0.9 + 0.1 * p), 1)


_TOP = None


def top_shade():
    global _TOP
    if _TOP is None:
        a = np.zeros((H, W, 4), np.uint8)
        y = np.arange(H, dtype=np.float32)
        al = np.clip(1 - y / 760, 0, 1) ** 1.6 * 150 + np.clip((y - 1250) / 670, 0, 1) ** 1.5 * 120
        a[..., 3] = al[:, None].astype(np.uint8)
        _TOP = Image.fromarray(a, "RGBA")
    return _TOP


def hud(img, t):
    put(img, pill(X.spec["kicker"].upper(), 30, X.acc, WHITE, w=800), W / 2, 196)
    put(img, txt(X.spec["source"], 24, (240, 240, 240), kind="mont", w=600), W / 2, 252, 1, 0.85)
    # barra de progreso fina arriba
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, int(W * clamp(t / X.dur)), 7], fill=X.acc + (255,))


def big(s, size=118, maxw=980):
    spr = txt(s.upper() if s == s.lower() else s, size, WHITE, kind="anton", hl=YEL)
    return spr, min(1.0, maxw / spr.width)


def A(*a, **k):
    return anim(*a, **k) or (0, 0, 0.3, 0.0)


def label(img, t, t0, s, x, y, col=(24, 24, 32), fg=WHITE, size=42, t1=None):
    r = anim(t, t0, t1, "pop", d=0.35)
    if r:
        spr = pill(s.upper(), size, col, fg, w=850)
        sc = min(1.0, 980 / spr.width)
        put(img, spr, clamp(x, spr.width * sc / 2 + 20, W - spr.width * sc / 2 - 20), clamp(y, 330, 1330) + r[1], r[2] * sc, r[3])


# ======================================================================= 3D scene building
_R = None


def R():
    global _R
    if _R is None or _R[0] != os.getpid():
        _R = (os.getpid(), Renderer(RW, RH, samples=4, shadow_res=2048))
    return _R[1]


class Hero:
    """Objeto de la biblioteca colocado en la escena: varias partes con la misma matriz."""
    def __init__(self, sc, name, size, tint=None):
        parts, dims = P3.model(name, tint)
        self.name, self.size, self.dims = name, size, dims
        self.objs = [sc.add(m, emissive=em, alpha=al, cast=al > 0.6) for m, em, al in parts]
        self.alpha0 = [al for _, _, al in parts]
        self.float = name in P3.FLOAT
        self.h = dims[1] * size

    def place(self, m):
        for o in self.objs:
            o.model = m

    def at(self, x, y, z, yaw=0.0, s=1.0, extra=None):
        base = chain(T(x, y, z), RY(yaw), S(self.size * s))
        if extra is not None:
            base = chain(T(x, y, z), extra, RY(yaw), S(self.size * s))
        self.place(base)

    def hide(self):
        self.place(S(0))

    def fade(self, a):
        for o, a0 in zip(self.objs, self.alpha0):
            o.alpha = a0 * a


def new_scene(world):
    parts, env, info = P3.world(world)
    sc = Scene()
    env(sc)
    sc.shadow_box = 14
    for m, kw in parts:
        sc.add(m, **kw)
    sc.base_points = list(sc.points)
    return sc, info


def lift_y(hero, info):
    """Altura de apoyo: en el espacio los objetos flotan centrados; en el resto se apoyan (o flotan un poco)."""
    if info.get("float"):
        return -hero.h / 2
    if hero.float:
        return 0.35 * hero.size
    if info.get("water") and hero.name in ("whale", "fish", "ship", "iceberg"):
        return -hero.h * 0.25
    return 0.0


def cam_for(kind, u, D, ctr, dist, hgt, seed, var):
    """Movimientos de cámara: centro ctr, distancia y altura base."""
    cx, cy, cz = ctr
    a0 = 0.5 * ((seed * 0.6180339) % 1 - 0.5)
    k = ease(clamp(u / max(D, 0.1)))
    if var == "orbit":
        a = a0 - 0.35 + 0.7 * k
        return Camera((cx + dist * math.sin(a), cy + hgt, cz + dist * math.cos(a)), (cx, cy, cz), 40)
    if var == "push":
        dd = dist * (1.35 - 0.4 * k)
        return Camera((cx + dd * math.sin(a0), cy + hgt * (1.1 - 0.2 * k), cz + dd * math.cos(a0)), (cx, cy, cz), 40)
    if var == "pull":
        dd = dist * (0.9 + 0.4 * k)
        return Camera((cx + dd * math.sin(a0 + 0.2), cy + hgt * (0.8 + 0.4 * k), cz + dd * math.cos(a0 + 0.2)), (cx, cy, cz), 40)
    if var == "crane":
        a = a0 + 0.25 * k
        return Camera((cx + dist * math.sin(a), cy + hgt * (0.2 + 1.3 * k), cz + dist * math.cos(a)), (cx, cy + 0.1 * hgt * k, cz), 40)
    if var == "low":
        a = a0 + 0.5 - 0.6 * k
        return Camera((cx + dist * 0.9 * math.sin(a), cy - 0.25 * hgt + 0.15, cz + dist * 0.9 * math.cos(a)), (cx, cy + 0.25 * hgt, cz), 42)
    if var == "top":
        a = a0 + 0.4 * k
        return Camera((cx + dist * 0.6 * math.sin(a), cy + dist * 0.95, cz + dist * 0.6 * math.cos(a)), (cx, cy, cz), 40)
    # drift: lateral
    x = -0.35 * dist + 0.7 * dist * k
    return Camera((cx + x, cy + hgt, cz + dist), (cx + x * 0.3, cy, cz), 40)


DEF_CAM = {"hook": ("push", "low", "crane", "orbit"), "object": ("orbit", "crane", "low", "pull"),
           "place": ("top", "crane"), "compare": ("drift", "pull"), "number": ("orbit", "push"),
           "list": ("drift", "orbit"), "people": ("push", "drift"), "timeline": ("drift",), "question": ("orbit", "pull", "low")}


class Shot:
    """Una escena del vídeo: construye su mundo 3D y pinta cada fotograma."""
    def __init__(self, i):
        self.i = i
        self.sp = X.spec["scenes"][i]
        tm = X.scn[i]
        self.start, self.end = tm["start"], tm["end"]
        self.phr = tm["phrases"]
        self.kind = self.sp["kind"]
        opts = DEF_CAM[self.kind]
        self.var = self.sp.get("cam") or opts[(X.seed + i) % len(opts)]
        self.built = False

    def prepare(self):
        if self.built:
            return
        sp = self.sp
        self.sc, self.info = new_scene(sp.get("world", "campo"))
        getattr(self, "b_" + self.kind)()
        self.built = True

    # ------------------------------------------------------------ builders
    def b_hook(self):
        self.hero = Hero(self.sc, self.sp["obj"], self.sp.get("size", 3.2), self.sp.get("tint"))

    b_object = b_hook
    b_question = b_hook

    def b_place(self):
        sp = self.sp
        self.pin = Hero(self.sc, "pin", 1.6)
        self.ring = self.sc.add(P3.torus(1.0, 0.06, X.acc and tuple(v / 255 for v in X.acc), 40, 5), model=S(0), emissive=1.0, cast=False)
        self.hero = Hero(self.sc, sp["obj"], sp.get("size", 2.2), sp.get("tint")) if sp.get("obj") else None

    def b_compare(self):
        sp = self.sp
        items = sp["items"]
        mx = max(it["size"] for it in items)
        k = 4.2 / mx
        self.items = []
        for it in items:
            if it.get("obj") == "person" or not it.get("obj"):
                self.items.append(("person", it["size"] * k, it))
            else:
                self.items.append((Hero(self.sc, it["obj"], it["size"] * k, it.get("tint")), it["size"] * k, it))

    def b_number(self):
        sp = self.sp
        self.hero = Hero(self.sc, sp["obj"], sp.get("size", 2.4), sp.get("tint")) if sp.get("obj") else None
        # swarm: N copias pequeñas del objeto detrás (grupos de animales, etc.)
        self.swarm = [Hero(self.sc, sp["obj"], sp.get("size", 2.4) * 0.62, sp.get("tint")) for _ in range(min(24, sp.get("swarm", 0)))] if sp.get("obj") else []
        self.bars = []
        for k, v in enumerate(sp.get("bars", [])):
            col = tuple(v_ / 255 for v_ in X.acc) if k == len(sp["bars"]) - 1 else (0.75, 0.77, 0.82)
            self.bars.append(self.sc.add(P3.box((1.0, 1.0, 1.0), col, (0, 0.5, 0)), model=S(0), emissive=0.15))

    def b_list(self):
        self.peds, self.items = [], []
        for it in self.sp["items"]:
            self.peds.append(Hero(self.sc, "pedestal", 1.7))
            self.items.append(Hero(self.sc, it["obj"], it.get("size", 1.7), it.get("tint")) if it.get("obj") else None)

    def b_people(self):
        sp = self.sp
        self.hero = Hero(self.sc, sp["obj"], sp.get("size", 1.6), sp.get("tint")) if sp.get("obj") else None
        self.table = self.sc.add(P3.box((2.4, 0.12, 1.2), (0.85, 0.86, 0.88), (0, 1.0, 0)) +
                                 P3.box((0.12, 1.0, 0.12), (0.4, 0.42, 0.46), (-1.0, 0.5, -0.45)) +
                                 P3.box((0.12, 1.0, 0.12), (0.4, 0.42, 0.46), (1.0, 0.5, -0.45)) +
                                 P3.box((0.12, 1.0, 0.12), (0.4, 0.42, 0.46), (-1.0, 0.5, 0.45)) +
                                 P3.box((0.12, 1.0, 0.12), (0.4, 0.42, 0.46), (1.0, 0.5, 0.45)), model=S(0)) if self.hero else None

    def b_timeline(self):
        pts = self.sp["points"]
        self.peds, self.items = [], []
        for p in pts:
            self.peds.append(Hero(self.sc, "pedestal", 1.6))
            self.items.append(Hero(self.sc, p["obj"], p.get("size", 1.6), p.get("tint")) if p.get("obj") else None)
        n = len(pts)
        self.xs = [-(n - 1) * 3.2 + 6.4 * k for k in range(n)]
        self.line = self.sc.add(P3.box((1.0, 0.04, 0.12), tuple(v / 255 for v in X.acc), (0, 0.03, 0)), model=S(0), emissive=0.9, cast=False)

    # ------------------------------------------------------------ per-frame
    def frame3d(self, t):
        u = t - self.start
        D = self.end - self.start
        sc = self.sc
        sc.points = list(sc.base_points)
        sc.bills = []
        cam, ov = getattr(self, "f_" + self.kind)(u, D, t)
        arr = R().render(sc, cam)
        return arr, cam, ov

    def labels_at(self, n):
        return elem_times(self.start, self.end, n)

    def _hero_anim(self, h, u, x=0.0, z=0.0, intro="rise", spin=None):
        info = self.info
        y = lift_y(h, info)
        spin = self.sp.get("anim", "spin") if spin is None else spin
        yaw = 0.35 * u if spin == "spin" else 0.15 * math.sin(u * 0.6)
        if h.name in P3.FLAT:       # pantallas: nunca enseñan el canto ni la parte de atrás
            yaw = 0.5 + 0.22 * math.sin(u * 0.7)
        bob = 0.08 * h.size * math.sin(u * 1.6) if (h.float or info.get("float")) else 0.0
        e = 1.0
        if intro == "rise":
            e = eback(clamp(u / 0.6))
        elif intro == "drop":
            e = 1.0
            y += 6 * (1 - eout(clamp(u / 0.5)))
        if spin == "pulse":
            e *= 1 + 0.05 * math.sin(u * 5)
        h.at(x, y + bob, z, yaw - 0.5, max(e, 1e-3))
        return y

    def f_hook(self, u, D, t):
        h = self.hero
        y = self._hero_anim(h, u, intro="none")
        ctr = (0, y + h.h * 0.55, 0)
        dist = max(h.size * 2.6, 3.0) * self.sp.get("dist", 1.0)
        cam = cam_for("hook", u + 1.2, D + 1.2, ctr, dist, h.size * 0.35, X.seed, self.var)
        p = 0.5 + 0.5 * math.sin(u * 3)
        if not self.info.get("nolight"):
            self.sc.points.append(((h.size * 0.8, y + h.h + 1.0, h.size * 1.2), (1.0, 0.85, 0.6), (4 + 3 * p) if self.info.get('dark') else (8 + 6 * p), h.size * 2))
        sp = self.sp
        tt = self.labels_at(1)[0] if sp.get("tag") else None

        def ov(img):
            if sp.get("big"):
                r = A(t, self.start + 0.05, None, "stamp", d=0.35)
                spr, k = big(sp["big"], 124)
                put(img, spr, W / 2, 470, r[2] * k, r[3])
            if sp.get("tag") and tt is not None:
                r2 = anim(t, max(self.start + 0.6, tt), None, "up", d=0.4)
                if r2:
                    spr = pill(sp["tag"].upper(), 48, X.acc, WHITE, w=900)
                    put(img, spr, W / 2, 700 + r2[1], min(1, 980 / spr.width), r2[3])
        return cam, ov

    def f_object(self, u, D, t, question=False):
        h = self.hero
        y = self._hero_anim(h, u)
        ctr = (0, y + h.h * 0.5, 0)
        dist = max(h.size * 2.5, 3.0) * self.sp.get("dist", 1.0)
        cam = cam_for(self.kind, u, D, ctr, dist, h.size * 0.45, X.seed + self.i, self.var)
        if self.info.get("dark"):
            self.sc.points.append(((h.size, y + h.h + 1.5, h.size * 1.5), (1.0, 0.92, 0.78), 8, h.size * 2.5))
        sp = self.sp
        labs = sp.get("labels", [])[:3]
        tl = self.labels_at(len(labs))

        def ov(img):
            if sp.get("title"):
                spr, k = big(sp["title"], 96)
                r = A(t, self.start + 0.1, None, "pop", d=0.35)
                put(img, spr, W / 2, 400, r[2] * k, r[3])
                y0 = 560
            else:
                y0 = 400
            for j, (s, tj) in enumerate(zip(labs, tl)):
                label(img, t, tj, s, W / 2, y0 + 100 * j, (24, 24, 32) if j else X.acc, WHITE, 44)
        return cam, ov

    def f_question(self, u, D, t):
        cam, _ = self.f_object(u, D, t)
        sp = self.sp

        def ov(img):
            r = A(t, self.start + 0.1, None, "pop", d=0.4)
            spr, k = big(sp.get("big", ""), 104)
            if sp.get("big"):
                put(img, spr, W / 2, 470, r[2] * k, r[3])
            opts = sp.get("options", [])[:3]
            if opts:
                t0 = self.start + 0.8
                xs = [W / 2] if len(opts) == 1 else ([300, 780] if len(opts) == 2 else [200, 540, 880])
                for j, (o, x) in enumerate(zip(opts, xs)):
                    rr = anim(t, t0 + 0.25 * j, None, "pop", d=0.35)
                    if rr:
                        s = pill(o.upper(), 40, X.acc if j % 2 == 0 else (40, 110, 210), WHITE, w=850)
                        put(img, s, x, 1250 + rr[1], rr[2] * min(1, (980 / len(opts) - 20) / s.width), rr[3])
            r2 = anim(t, self.start + 1.4, None, "up", d=0.4)
            if r2:
                cta = sp.get("cta") or ("COMÉNTALO ABAJO" if X.lang == "es" else "TELL ME IN THE COMMENTS")
                put(img, pill(cta.upper(), 44, (24, 24, 32), YEL, w=900), W / 2, 1640 + r2[1], 1, r2[3])
        return cam, ov

    def f_place(self, u, D, t):
        sp = self.sp
        drop = eout(clamp((u - 0.25) / 0.55))
        self.pin.at(0, 7 * (1 - drop), 0, u * 1.2, 1.0)
        rr = clamp((u - 0.8) / 1.2)
        self.ring.model = chain(T(0, 0.05, 0), S(0.5 + 3.5 * rr)) if 0 < rr < 1 else S(0)
        self.ring.alpha = 1 - rr
        if self.hero:
            self._hero_anim(self.hero, max(0, u - 0.9), x=2.8, z=-1.5, spin="still")
            if u < 0.9:
                self.hero.hide()
        cam = cam_for("place", u, D, (0.6, 1.0, 0), 11.0, 4.0, X.seed + self.i, self.var)
        tl = self.labels_at(2)

        def ov(img):
            x, y, _ = R().project(cam, (0, 1.7 + 7 * (1 - drop), 0))
            x, y = x / RS, y / RS
            label(img, t, self.start + 0.7, sp["place"], x, y - 90, X.acc, WHITE, 48)
            if sp.get("tag"):
                label(img, t, tl[1] if len(tl) > 1 else self.start + 1.2, sp["tag"], W / 2, 400, (24, 24, 32), WHITE, 44)
        return cam, ov

    def f_compare(self, u, D, t):
        items = self.items
        gap = 0.6
        yaw = 0.55
        def wid(h, s):
            if h == "person":
                return 0.45 * s
            return s * (h.dims[0] * math.cos(yaw) + h.dims[2] * math.sin(yaw))
        widths = [wid(h, s) for h, s, _ in items]
        tot = sum(widths) + gap * (len(items) - 1)
        x = -tot / 2
        xs = []
        tl = self.labels_at(len(items))
        for (h, s, it), w, tj in zip(items, widths, tl):
            cx = x + w / 2
            xs.append(cx)
            x += w + gap
            e = eback(clamp((t - tj + 0.2) / 0.5))
            if h == "person":
                if e > 0:
                    self.sc.bill(person_spr("explorador" if self.i % 2 else "cientifica", "stand", "surprised"), (cx, 0.02, 0.4), s * max(e, 0.01))
            else:
                if e <= 0:
                    h.hide()
                else:
                    h.at(cx, lift_y(h, self.info) if not h.float else 0.0, 0, -yaw, max(e, 1e-3))
        hs = [s * (h.dims[1] if h != "person" else 1.0) for h, s, _ in items]
        tall = max(hs)
        self.sc.shadow_box = max(14, tot * 0.8)
        half = tot / 2 + 0.8
        dist = max(half / 0.2047, tall * 1.6) + 1.0
        ctr = (0, tall * 0.5, 0)
        k = ease(clamp(u / max(D, 0.1)))
        cam = Camera((0.3 * dist * (k - 0.5) * 0.3, tall * 0.55 + 0.6, dist * (1.08 - 0.08 * k)), ctr, 40)

        def ov(img):
            if self.sp.get("title"):
                spr, kk = big(self.sp["title"], 92)
                r = A(t, self.start + 0.1, None, "pop", d=0.35)
                put(img, spr, W / 2, 400, r[2] * kk, r[3])
            for j, ((h, s, it), cx, hh, tj) in enumerate(zip(items, xs, hs, tl)):
                px, py, _ = R().project(cam, (cx, hh + 0.2, 0))
                label(img, t, tj, it.get("label", ""), px / RS, max(py / RS - 50, 560 + 70 * (j % 2)), (24, 24, 32) if j < len(items) - 1 else X.acc, WHITE, 36)
        return cam, ov

    def f_number(self, u, D, t):
        sp = self.sp
        if self.hero:
            self._hero_anim(self.hero, u, x=0, z=-1.0 if self.bars else 0)
        for k, h in enumerate(self.swarm):
            g = 0.6180339 * (k + 1) % 1
            e = eback(clamp((u - 0.4 - 0.12 * k) / 0.5))
            x = -3.6 + 7.2 * ((k * 0.381966 + 0.2) % 1) + 0.35 * (u - 2) * (0.6 + g)
            y = -0.9 + 3.6 * g + 0.10 * math.sin(u * 1.4 + k * 2)
            h.at(x, y, -1.6 - 5.5 * ((k * 0.7548776 + 0.1) % 1), 0.10 + 0.12 * math.sin(u * 2.2 + k * 1.7), max(e, 1e-3))
        bars = sp.get("bars", [])
        n = len(bars)
        if n:
            mx = max(b["v"] for b in bars)
            for k, (b, o) in enumerate(zip(bars, self.bars)):
                e = eout(clamp((u - 0.3 - 0.25 * k) / 0.9))
                hgt = max(0.02, 3.6 * b["v"] / mx * e)
                o.model = chain(T(-(n - 1) * 0.8 + 1.6 * k, 0, 1.2), S(1.0, hgt, 1.0))
        ctr = (0, 1.6, 0.5)
        cam = cam_for("number", u, D, ctr, 9.0, 1.8, X.seed + self.i, self.var)

        def ov(img):
            val = str(sp["value"])
            m = re.fullmatch(r"([^\d]*)(\d{1,3}(?:[.,]\d{3})*|\d+)([^\d]*)", val)
            num = int(m.group(2).replace(".", "").replace(",", "")) if m else 0
            if m and sp.get("count", True) and num >= 10:
                digits = m.group(2)
                sep = "." if "." in digits else ("," if "," in digits else "")
                k = eout(clamp((t - self.start - 0.2) / 1.4))
                cur = int(round(num * k))
                s = f"{cur:,}".replace(",", sep) if sep else str(cur)
                val = m.group(1) + s + m.group(3)
            r = A(t, self.start + 0.1, None, "pop", d=0.35)
            spr = txt(val, 230, YEL, kind="anton")
            put(img, spr, W / 2, 560, r[2] * min(1, 1000 / spr.width), r[3])
            if sp.get("sub"):
                r2 = anim(t, self.start + 0.6, None, "up", d=0.4)
                if r2:
                    s2 = txt(sp["sub"].upper(), 60, WHITE, kind="anton")
                    put(img, s2, W / 2, 760 + r2[1], min(1, 980 / s2.width), r2[3])
            for k, b in enumerate(bars):
                px, py, _ = R().project(cam, (-(n - 1) * 0.8 + 1.6 * k, 0.0, 1.9))
                label(img, t, self.start + 0.5 + 0.25 * k, b.get("label", ""), px / RS, py / RS + 50, (24, 24, 32), WHITE, 30)
        return cam, ov

    def follow(self, xs, tl, t, dist, hgt, ty):
        """Cámara que pasa de un elemento al siguiente cuando aparece."""
        idx = max(0, sum(1 for tj in tl if t >= tj - 0.25) - 1)
        x0 = xs[idx - 1] if idx else xs[0]
        k = ease(clamp((t - (tl[idx] - 0.25)) / 0.7)) if idx else 1.0
        cx = lerp(x0, xs[idx], k)
        sway = 0.6 * math.sin((t - self.start) * 0.5)
        return Camera((cx + 1.2 + sway, hgt, dist), (cx, ty, 0), 40)

    def f_list(self, u, D, t):
        items = self.sp["items"]
        n = len(items)
        xs = [-(n - 1) * 2.4 + 4.8 * k for k in range(n)]
        tl = self.labels_at(n)
        tops = []
        for k, (ped, h, tj) in enumerate(zip(self.peds, self.items, tl)):
            e = eback(clamp((t - tj + 0.15) / 0.5))
            ped.at(xs[k], 0, 0, 0, 1.0)
            top = 0.9
            if h:
                if e <= 0:
                    h.hide()
                else:
                    h.at(xs[k], 0.9 + (0.1 * h.size if h.float else 0), 0, 0.4 * (u - (tj - self.start)) - 0.4, max(e, 1e-3))
                top = 0.9 + h.h + (0.1 * h.size if h.float else 0)
            tops.append(top)
            if self.info.get("dark") and e > 0:
                self.sc.points.append(((xs[k], 4.5, 2.0), (1.0, 0.9, 0.7), 10 * min(e, 1), 4.0))
        cam = self.follow(xs, tl, t, 6.8, 2.6, 1.5)

        def ov(img):
            if self.sp.get("title"):
                spr, k = big(self.sp["title"], 92)
                r = A(t, self.start + 0.1, None, "pop", d=0.35)
                put(img, spr, W / 2, 400, r[2] * k, r[3])
            for k, (it, tj) in enumerate(zip(items, tl)):
                px, py, _ = R().project(cam, (xs[k], tops[k] + 0.25, 0))
                label(img, t, tj, f"{k + 1} · " + it.get("label", ""), px / RS, max(py / RS - 40, 560), X.acc if k == n - 1 else (24, 24, 32), WHITE, 40)
        return cam, ov

    def f_people(self, u, D, t):
        sp = self.sp
        who = sp.get("who") or ["cientifica"]
        if self.hero:
            self.table.model = np.eye(4, dtype=np.float32)
            self.hero.at(0, 1.06, 0, 0.18 * math.sin(u * 0.7) if self.hero.name in P3.FLAT else 0.3 * u, 1.0)
        happy = t > self.start + D * 0.55
        xs = [-1.55, 1.55] if len(who) > 1 else [-1.5]
        for k, (w_, x) in enumerate(zip(who[:2], xs)):
            expr = "happy" if happy else ("thinking" if k == 0 else "neutral")
            pose = "point" if (k == 0 and not happy) else ("cheer" if happy and k == 1 else "stand")
            self.sc.bill(person_spr(w_, pose, expr), (x, 0.02, 0.3), 1.85)
        cam = cam_for("people", u, D, (0, 1.4, 0), 7.5 * sp.get("dist", 1.0), 0.9, X.seed + self.i, self.var)

        def ov(img):
            r = A(t, self.start + 0.3, None, "up", d=0.45)
            if r:
                q = sp["quote"]
                f = txt(q, 76, (200, 40, 40), kind="anton", shadow=False)
                k = min(1.0, 860 / f.width)
                cw, ch = 960, int(f.height * k + (110 if sp.get("attrib") else 70))
                put(img, card(cw, ch, (248, 242, 228), r=30), W / 2, 520 + r[1], 1, r[3])
                put(img, f, W / 2, 520 - (24 if sp.get("attrib") else 0) + r[1], k, r[3])
                if sp.get("attrib"):
                    a = txt(sp["attrib"], 34, (70, 60, 50), kind="mont", w=700, shadow=False)
                    put(img, a, W / 2, 520 + ch / 2 - 46 + r[1], min(1, 860 / a.width), r[3])
        return cam, ov

    def f_timeline(self, u, D, t):
        pts = self.sp["points"]
        n = len(pts)
        tl = self.labels_at(n)
        span = self.xs[-1] - self.xs[0]
        self.line.model = chain(T(self.xs[0] - 1, 0, 1.4), S(span + 2, 1, 1), T(0.5, 0, 0))
        for k, (ped, h, tj) in enumerate(zip(self.peds, self.items, tl)):
            e = eback(clamp((t - tj + 0.15) / 0.5))
            ped.at(self.xs[k], 0, 0, 0, max(1e-3, min(1, e * 1.5)) if e > 0 else 1e-3)
            if h:
                if e <= 0:
                    h.hide()
                else:
                    h.at(self.xs[k], 0.82, 0, 0.5 * u, max(e, 1e-3))
        cam = self.follow(self.xs, tl, t, 7.4, 2.8, 1.4)
        tops = [0.82 + (h.h if h else 0) for h in self.items]

        def ov(img):
            if self.sp.get("title"):
                spr, kk = big(self.sp["title"], 92)
                r = A(t, self.start + 0.1, None, "pop", d=0.35)
                put(img, spr, W / 2, 400, r[2] * kk, r[3])
            for j, (p, tj) in enumerate(zip(pts, tl)):
                px, py, z = R().project(cam, (self.xs[j], tops[j] + 0.3, 0))
                px, py = px / RS, max(py / RS - 130, 560)
                if -300 < px < W + 300:
                    label(img, t, tj, p["when"], px, py, X.acc, WHITE, 52)
                    if p.get("label"):
                        label(img, t, tj + 0.15, p["label"], px, py + 90, (24, 24, 32), WHITE, 34)
        return cam, ov


_PS = {}


def person_spr(style, pose, expr):
    k = (style, pose, expr)
    if k not in _PS:
        im = lv.chars.draw_char(style, pose=pose, expr=expr, scale=0.9, shadow=False)
        bb = im.getbbox()
        _PS[k] = im.crop((bb[0], bb[1], bb[2], int(lv.chars.OY * 0.9) + 4))
    return _PS[k]


_VIG = None


def vignette():
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = (1 - 0.34 * np.clip(np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2) - 0.45, 0, 1))
        _VIG = cv2.merge([(v * 255).astype(np.uint8)] * 3)
    return _VIG


SHOTS = {}


def shot(i):
    if i not in SHOTS:
        SHOTS[i] = Shot(i)
    s = SHOTS[i]
    s.prepare()
    return s


def picture(i, t):
    """Solo la imagen 3D (sin textos)."""
    arr, cam, ov = shot(i).frame3d(t)
    return arr, ov


def render_frame(i, fi, bare=False):
    t = fi / FPS
    arr, ov = picture(i, t)
    if i > 0 and t < SHOTS[i].start + 0.35:
        pa, _ = picture(i - 1, t)
        a = ease((t - SHOTS[i].start) / 0.35)
        arr = cv2.addWeighted(pa, 1 - a, arr, a, 0)
        ov_prev = None
    arr = look3d.post(arr, bloom=0.3, tilt=False)
    arr = cv2.resize(arr, (W, H), interpolation=cv2.INTER_LINEAR)
    arr = cv2.multiply(arr, vignette(), scale=1 / 255)
    img = Image.fromarray(arr, "RGB").convert("RGBA")
    if bare:
        return img.convert("RGB")
    img.alpha_composite(top_shade())
    ov(img)
    hud(img, t)
    captions(img, t)
    return img.convert("RGB")


def scene_index(t):
    k = 0
    for j, s in enumerate(X.scn):
        if t >= s["start"]:
            k = j
    return k


# ======================================================================= modes
def opening_check():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import check_opening as CO

    class SS:
        def __init__(self, j):
            self.start, self.end, self.j = X.scn[j]["start"], X.scn[j]["end"], j

        def prepare(self):
            shot(self.j)
    scenes = [SS(j) for j in range(len(X.scn))]
    return CO.run_opening(X.dir, X.lang, scenes, lambda i, fi: render_frame(i, fi, bare=True), X.dur, FPS)


def _opening_child(args):
    setup(*args)
    return opening_check()


def stills():
    ts = []
    for s in X.scn:
        a, b = s["start"], s["end"]
        ts += [a + 0.5, a + (b - a) * 0.8]
    ts = [min(t, X.dur - 0.05) for t in ts][:24]
    cols = 6
    rows = math.ceil(len(ts) / cols)
    sheet = Image.new("RGB", (cols * 270, rows * 480))
    for k, t in enumerate(ts):
        im = render_frame(scene_index(t), int(t * FPS))
        sheet.paste(im.resize((270, 480), Image.LANCZOS), ((k % cols) * 270, (k // cols) * 480))
        ImageDraw.Draw(sheet).text(((k % cols) * 270 + 6, (k // cols) * 480 + 4), f"{t:.1f}s", fill=(255, 255, 0))
    path = os.path.join(X.out, "review.jpg")
    sheet.save(path, quality=86)
    print("review:", path)


def render_part(args):
    d, lang, i = args
    setup(d, lang)
    s = X.scn[i]
    f0, f1 = int(round(s["start"] * FPS)), int(round(s["end"] * FPS))
    if i == len(X.scn) - 1:
        f1 = int(math.ceil(X.dur * FPS))
    path = os.path.join(X.out, f"scene_{i:02d}.mp4")
    tmp = path[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                          "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(np.asarray(render_frame(i, f)).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg falló en la escena {i}")
    os.replace(tmp, path)
    return path


def render_all():
    from multiprocessing import get_context
    ctx = get_context("spawn")
    with ctx.Pool(1) as pool:
        probs = pool.apply(_opening_child, ((X.dir, X.lang),))
    if probs:
        print("El arranque (texto o imagen) se parece a uno anterior: cámbialo antes de renderizar.")
        sys.exit(1)
    for f in os.listdir(X.out):
        if f.startswith("scene_") and f.endswith(".mp4"):
            os.remove(os.path.join(X.out, f))
    n = len(X.scn)
    with ctx.Pool(int(os.environ.get("DIVUL_PROCS", "2"))) as pool:
        for f in pool.imap_unordered(render_part, [(X.dir, X.lang, i) for i in range(n)]):
            print("done", os.path.basename(f), flush=True)
    with open(os.path.join(X.out, "list.txt"), "w") as fh:
        for i in range(n):
            fh.write(f"file 'scene_{i:02d}.mp4'\n")
    vo = os.path.join(X.out, "video_only.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                           os.path.join(X.out, "list.txt"), "-c", "copy", vo])
    tmp = X.mp4[:-4] + ".tmp.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", X.audio, "-map", "0:v", "-map", "1:a",
                           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-t", f"{X.dur:.3f}",
                           "-movflags", "+faststart", tmp])
    os.replace(tmp, X.mp4)
    check(X.mp4)


def check(path):
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                               "stream=codec_name,pix_fmt,width,height,r_frame_rate:format=duration,size",
                                               "-of", "json", path]))
    v = [s for s in info["streams"] if s["codec_name"] == "h264"][0]
    a = [s for s in info["streams"] if s["codec_name"] == "aac"]
    size_mb = int(info["format"]["size"]) / 1e6
    dur = float(info["format"]["duration"])
    ok = (v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"]) == (1080, 1920, "yuv420p", "30/1") and a \
        and size_mb < 50 and abs(dur - X.dur) < 0.15 and dur > 61
    print(json.dumps(dict(file=path, ok=bool(ok), size_mb=round(size_mb, 1), duration=dur, audio_duration=X.dur)))
    if not ok:
        sys.exit(2)


def catalog():
    names = list(P3.MODELS)
    cols = 8
    rows = math.ceil(len(names) / cols)
    tile = 240
    sheet = Image.new("RGB", (cols * tile, rows * tile), (30, 30, 36))
    r = Renderer(480, 480, samples=4, shadow_res=1024)
    for k, n in enumerate(names):
        sc, info = new_scene("lab")
        h = Hero(sc, n, 2.0)
        y = 0.35 * 2.0 if h.float else 0.0
        h.at(0, y, 0, -0.6)
        cam = Camera((2.6, y + 1.6 + h.h * 0.3, 3.6), (0, y + h.h * 0.5, 0), 40)
        im = Image.fromarray(r.render(sc, cam)).resize((tile, tile), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 4), n, fill=(255, 40, 40))
        sheet.paste(im, ((k % cols) * tile, (k // cols) * tile))
    sheet.save("/tmp/divul_catalog.jpg", quality=88)
    print("/tmp/divul_catalog.jpg")


def worlds():
    names = list(P3.WORLDS)
    sheet = Image.new("RGB", (len(names) * 216, 384))
    r = Renderer(432, 768, samples=4, shadow_res=1024)
    for k, n in enumerate(names):
        sc, info = new_scene(n)
        h = Hero(sc, "dino" if not info.get("float") else "planet", 3.0)
        h.at(0, lift_y(h, info), 0, -0.5)
        cam = cam_for("object", 0, 1, (0, 1.2 if not info.get("float") else 0, 0), 8.0, 1.6, 1, "orbit")
        im = Image.fromarray(r.render(sc, cam)).resize((216, 384), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 4), n, fill=(255, 255, 0))
        sheet.paste(im, (k * 216, 0))
    sheet.save("/tmp/divul_worlds.jpg", quality=88)
    print("/tmp/divul_worlds.jpg")


if __name__ == "__main__":
    d, lang, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    if mode == "catalog":
        catalog(); sys.exit(0)
    if mode == "worlds":
        worlds(); sys.exit(0)
    setup(d, lang)
    if mode == "voice":
        errs = validate(X.spec)
        if errs:
            print(json.dumps(dict(spec_ok=False, problems=errs), ensure_ascii=False, indent=1))
            sys.exit(1)
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import check_opening as CO
        CO.gate_voice(X.dir, X.lang)
        make_voice()
    elif mode == "stills":
        stills()
        probs = opening_check()
        sys.exit(1 if probs else 0)
    elif mode == "render":
        render_all()
    elif mode == "check":
        check(X.mp4)
