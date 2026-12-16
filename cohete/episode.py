"""«Despega»: renderiza un capítulo (escenas 3D con el cohete por piezas, personajes 2D encima, voz Kokoro).

usage:
  python3 cohete/episode.py cohete/episodes/epNN es voice    # valida spec + arranque, voz -> audio_es.mp3, timing_es.json
  python3 cohete/episode.py cohete/episodes/epNN es stills   # out_es/review.jpg + opening_es.jpg ("opening_ok")
  python3 cohete/episode.py cohete/episodes/epNN es render   # vídeo final + comprobación ffprobe
Formato del spec y reglas del guion: cohete/SPEC.md
"""
import json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(0, HERE)
os.environ.setdefault("PYTHONHASHSEED", "0")
import numpy as np
import cv2
from PIL import Image, ImageDraw
import divul as DV
import rocket as RK
import props3d as P3
import lv
from lv import txt, pill, put, anim, card, ease, eout, eback, clamp, lerp, font, WHITE, YEL
from gl3d import Camera, Scene, T, S, RX, RY, RZ, chain, sphere, cylinder
from props3d import lathe, torus

W, H, FPS, RS = DV.W, DV.H, DV.FPS, DV.RS
SR = DV.SR
KINDS = ("beat", "context", "chosen", "options", "launch")
WORLDS = ("garaje", "patio", "club", "campo", "noche", "lab", "ciudad", "desierto", "nieve")
CAMS = ("orbit", "push", "crane", "pull", "low", "top", "drift", "close")
WHO = ("nico", "carmen", "paco", "lola")
POSES = tuple(lv.chars.ARMS)
EXPRS = tuple(lv.chars.EXPR)
ICONS = tuple(sorted(lv.ICONS))
FX = ("none", "sparks", "smoke", "confetti", "flash")
CLOSING = "Aprovecha ahora que hay pocos votos: tu voto puede decidir la historia."
GOAL = 100000.0

lv.chars.STYLES.update({
    "nico": dict(skin=(236, 194, 152), hair=(66, 42, 28), top=(236, 120, 36), inner=(44, 44, 52), pants=(48, 70, 112),
                 shoes=(36, 36, 40), hair_style="curly", freckles=True),
    "carmen": dict(skin=(236, 200, 172), hair=(238, 238, 238), top=(122, 72, 134), inner=(242, 232, 214),
                   pants=(70, 62, 82), shoes=(48, 40, 40), hair_style="bun", female=True, glasses=True, open=True),
    "paco": dict(skin=(226, 180, 140), hair=(200, 200, 196), top=(98, 112, 132), inner=(232, 226, 210),
                 pants=(86, 74, 60), shoes=(40, 32, 26), hair_style="flatcap", cap=(62, 86, 64), mustache=True, open=True),
    "lola": dict(skin=(214, 166, 128), hair=(150, 58, 30), top=(244, 196, 40), inner=(50, 52, 62), pants=(40, 44, 54),
                 shoes=(30, 30, 32), hair_style="long", female=True, open=True),
})


class Ctx:
    pass


X = Ctx()


# ======================================================================= setup / validation
def setup(d, lang):
    X.dir, X.lang = os.path.abspath(d), lang
    X.spec = json.load(open(os.path.join(X.dir, f"spec_{lang}.json"), encoding="utf-8"))
    X.out = os.path.join(X.dir, f"out_{lang}")
    os.makedirs(X.out, exist_ok=True)
    X.audio = os.path.join(X.dir, f"audio_{lang}.mp3")
    X.timing = os.path.join(X.dir, f"timing_{lang}.json")
    X.mp4 = os.path.join(X.dir, X.spec["output_name"])
    X.acc = DV.ACC.get(X.spec.get("accent", "naranja"), DV.ACC["naranja"])
    X.seed = int(X.spec["ep"])
    X.before = RK.make_state(X.spec["rocket"]["before"])
    X.after = RK.make_state(X.spec["rocket"]["after"])
    o = X.spec.get("options")
    if o:
        X.optA = RK.make_state(X.spec["rocket"]["after"] + [o["A_patch"]])
        X.optB = RK.make_state(X.spec["rocket"]["after"] + [o["B_patch"]])
    DV.X = X  # captions y utilidades de divul leen de aquí
    if os.path.exists(X.timing):
        tm = json.load(open(X.timing, encoding="utf-8"))
        X.dur, X.scn = tm["duration"], tm["scenes"]
        X.words = [tuple(w) for w in tm["words"]]
        X.caps = DV.build_caps()


def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def validate(spec):
    e = []
    sc = spec.get("scenes") or []
    kinds = [s.get("kind") for s in sc]
    if not 7 <= len(sc) <= 14:
        e.append(f"hay {len(sc)} escenas: tienen que ser entre 7 y 14")
    if sc and kinds[0] != "beat":
        e.append("la primera escena tiene que ser una «beat» (apertura en frío, distinta cada capítulo)")
    if "context" not in kinds[:3]:
        e.append("falta la escena «context» (premisa para quien llega nuevo) entre las 3 primeras")
    if kinds.count("context") > 1:
        e.append("solo puede haber una escena «context»")
    if spec["ep"] > 1 and "chosen" not in kinds:
        e.append("falta la escena «chosen» (la pieza que votasteis ayer)")
    if spec["ep"] == 1 and "chosen" in kinds:
        e.append("el capítulo 1 no tiene «chosen» (no hubo voto antes)")
    if spec.get("options") and kinds.count("options") != 1:
        e.append("tiene que haber exactamente una escena «options»")
    if not spec.get("options") and "options" in kinds:
        e.append("este capítulo no tiene voto: quita la escena «options»")
    if spec.get("test"):
        if kinds[-1] != "launch" or kinds.count("launch") != 1:
            e.append("este capítulo tiene lanzamiento de prueba: la última escena tiene que ser «launch» (y solo una)")
    elif "launch" in kinds:
        e.append("este capítulo no tiene lanzamiento de prueba: quita la escena «launch»")
    if "options" in kinds and "launch" in kinds and kinds.index("options") > kinds.index("launch"):
        e.append("«options» va antes de «launch»")
    if sc and sc[0].get("say"):
        first = DV.split_phrases(sc[0]["say"])[0]
        if len(first.split()) > 8:
            e.append(f"la primera frase tiene {len(first.split())} palabras (máximo 8): «{first}»")
    n = sum(len(s.get("say", "").split()) for s in sc)
    if not 165 <= n <= 190:
        e.append(f"el guion tiene {n} palabras: tiene que tener entre 165 y 190")
    allsay = " ".join(s.get("say", "") for s in sc)
    if spec.get("options"):
        o = spec["options"]
        osay = next((s.get("say", "") for s in sc if s.get("kind") == "options"), "")
        for w in (o["A"], o["B"]):
            if norm(w) not in norm(osay):
                e.append(f"la escena «options» tiene que decir la palabra para votar «{w}»")
        if CLOSING not in allsay:
            e.append(f"falta la frase de cierre exacta: «{CLOSING}»")
    if spec.get("winner"):
        csay = next((s.get("say", "") for s in sc if s.get("kind") == "chosen"), "")
        if norm(spec["winner"]["word"]) not in norm(csay):
            e.append(f"la escena «chosen» tiene que decir la pieza ganadora «{spec['winner']['word']}»")
    for i, s in enumerate(sc):
        k = s.get("kind")
        if k not in KINDS:
            e.append(f"escena {i}: kind «{k}» no existe ({', '.join(KINDS)})")
            continue
        if not s.get("say"):
            e.append(f"escena {i}: falta «say»")
        if s.get("world") and s["world"] not in WORLDS:
            e.append(f"escena {i}: world «{s['world']}» no existe ({', '.join(WORLDS)})")
        if s.get("cam") and s["cam"] not in CAMS:
            e.append(f"escena {i}: cam «{s['cam']}» no existe ({', '.join(CAMS)})")
        if s.get("fx") and s["fx"] not in FX:
            e.append(f"escena {i}: fx «{s['fx']}» no existe ({', '.join(FX)})")
        if s.get("icon") and s["icon"] not in ICONS:
            e.append(f"escena {i}: icon «{s['icon']}» no existe ({', '.join(ICONS)})")
        for c in s.get("chars", []):
            if c.get("who") not in WHO:
                e.append(f"escena {i}: who «{c.get('who')}» no existe ({', '.join(WHO)})")
            if c.get("pose") and c["pose"] not in POSES:
                e.append(f"escena {i}: pose «{c['pose']}» no existe ({', '.join(POSES)})")
            if c.get("expr") and c["expr"] not in EXPRS:
                e.append(f"escena {i}: expr «{c['expr']}» no existe ({', '.join(EXPRS)})")
        if len(s.get("chars", [])) > 3:
            e.append(f"escena {i}: máximo 3 personajes")
    if spec.get("test") and spec["test"].get("record") is not None:
        lsay = next((s.get("say", "") for s in sc if s.get("kind") == "launch"), "")
        if not re.search(r"despeg|ignici|lift|blast", norm(lsay)):
            e.append("la escena «launch» tiene que empezar con la cuenta atrás y decir «¡despega!»")
    return e


# ======================================================================= voice
def make_voice():
    import soundfile as sf
    from kokoro_onnx import Kokoro
    md = os.path.join(ROOT, "models")
    k = Kokoro(os.path.join(md, "kokoro-v1.0.onnx"), os.path.join(md, "voices-v1.0.bin"))
    out, t, scenes, words = [], 0.0, [], []
    allsc = X.spec["scenes"]
    for si, sc in enumerate(allsc):
        phs = []
        ps = DV.split_phrases(sc["say"])
        for pi, ph in enumerate(ps):
            say = re.sub(r"\b([A-ZÁÉÍÓÚÑ]{2,})\b", lambda m: m.group(1).lower(), ph)
            a, _ = k.create(say, voice=X.spec["voice"], speed=X.spec.get("speed", 1.0), lang=X.spec["kokoro_lang"])
            idx = np.where(np.abs(a) > 0.01)[0]
            a = a[max(0, idx[0] - 240): idx[-1] + 480].astype(np.float32)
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
            last = si == len(allsc) - 1 and pi == len(ps) - 1
            if not last:
                gap = 0.42 if ph.endswith(("?", ".", "…", "!")) else 0.25
                out.append(np.zeros(int(gap * SR), np.float32))
                t += gap
        scenes.append(dict(phrases=phs))
    tail = 2.2 if X.spec.get("test") else DV.TAIL
    out.append(np.zeros(int(tail * SR), np.float32))
    voice = np.concatenate(out)
    dur = len(voice) / SR
    starts = [0.0] + [max(0.0, s["phrases"][0][0] - 0.3) for s in scenes[1:]]
    for i, s in enumerate(scenes):
        s["start"] = round(starts[i], 3)
        s["end"] = round(starts[i + 1] if i + 1 < len(scenes) else dur, 3)
    # momento del despegue: la palabra «despega» (o similar) de la escena launch
    for i, sc in enumerate(allsc):
        if sc["kind"] == "launch":
            s = scenes[i]
            tl = None
            for w, a, b in words:
                if s["start"] <= a < s["end"] and re.search(r"despeg|ignici|lift|blast", norm(w)):
                    tl = a
                    break
            s["liftoff"] = round(tl if tl is not None else s["start"] + 2.2, 3)
            cnt = [a for w, a, b in words if s["start"] <= a < s["liftoff"] and re.fullmatch(r"(tres|dos|uno|three|two|one)", re.sub(r"[^a-z]", "", norm(w)))]
            s["count"] = cnt[-3:] if len(cnt) >= 3 else [s["liftoff"] - 2.1, s["liftoff"] - 1.4, s["liftoff"] - 0.7]
    mix = voice.copy()
    rng = np.random.default_rng(7)

    def add(sig, at):
        i0 = int(at * SR)
        n = min(len(sig), len(mix) - i0)
        if n > 0 and i0 >= 0:
            mix[i0:i0 + n] += sig[:n]
    nz = rng.normal(0, 1, int(0.45 * SR)).astype(np.float32)
    nz = np.convolve(nz, np.ones(30) / 30, "same")
    whoosh = (nz * np.sin(np.linspace(0, np.pi, len(nz))) ** 2 * 0.12).astype(np.float32)
    ding = DV.tone(1046.5, 0.9, 0.3, 0.10) + DV.tone(1568, 0.9, 0.2, 0.05)
    beep = DV.tone(880, 0.18, 0.08, 0.10)
    add(DV.tone(55, 1.2, 0.45, 0.28) + DV.tone(110, 1.2, 0.25, 0.09), 0.0)
    for i, s in enumerate(scenes):
        if i:
            add(whoosh, s["start"] - 0.1)
        kind = allsc[i]["kind"]
        if kind == "chosen":
            add(ding, s["start"] + (s["end"] - s["start"]) * 0.42)
        if kind == "launch":
            tl = s["liftoff"]
            for tc in s["count"]:
                add(beep, tc)
            n = int((s["end"] - tl) * SR)
            if n > 0:
                r = rng.normal(0, 1, n).astype(np.float32)
                r = np.convolve(r, np.ones(60) / 60, "same")
                tt = np.arange(n) / SR
                env = np.clip(tt / 0.25, 0, 1) * np.exp(-tt / 3.0)
                add((r * env * 0.9).astype(np.float32), tl)
                add(DV.tone(48, 3.0, 1.2, 0.25), tl)
            ta = s.get("apogee")
    peak = np.abs(mix).max()
    if peak > 0.95:
        mix *= 0.95 / peak
    wav = X.audio[:-4] + ".wav"
    sf.write(wav, mix, SR)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "44100", "-b:a", "192k", X.audio])
    os.remove(wav)
    json.dump(dict(duration=round(dur, 3), scenes=scenes, words=words), open(X.timing, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    lo, hi = 61.5, 68.0
    ok = lo <= dur <= hi
    print(json.dumps(dict(audio=X.audio, duration=round(dur, 2), words=sum(len(s["say"].split()) for s in allsc), duration_ok=ok), ensure_ascii=False))
    if not ok:
        print(f"La duración tiene que estar entre {lo} y {hi} s: " + ("alarga" if dur < lo else "acorta") + " el guion y repite voice.")
        sys.exit(1)


# ======================================================================= 3D: el cohete en escena
class Rocket:
    def __init__(self, sc, st, pad=True):
        self.st = st
        self.H, self.r = RK.dims(st)
        self.objs = []
        for g, m, em, al in RK.parts(st):
            c = m.data[:, :3].mean(0)
            o = sc.add(m, emissive=em, alpha=al, cast=al > 0.6)
            self.objs.append((g, o, em, c))
        self.pad = [sc.add(m, emissive=em, alpha=al) for m, em, al in RK.pad(st)] if pad else []
        self.pt = RK.pad_top(st) if pad else 0.0

    def at(self, x=0.0, y=None, z=0.0, yaw=0.0, tilt=0.0, scale=1.0, pop=None, glow=0.0, hide=False):
        """pop: (grupos, k) escala esas piezas desde su centro; glow: brillo extra de esas piezas."""
        y = self.pt if y is None else y
        base = chain(T(x, y, z), RZ(tilt), RY(yaw), S(scale))
        for g, o, em, c in self.objs:
            if hide:
                o.model = S(0)
                continue
            if pop and g in pop[0]:
                k = max(pop[1], 1e-3)
                o.model = chain(base, T(*c), S(k), T(*(-c)))
                o.emissive = min(1.0, em + glow)
            else:
                o.model = base
                o.emissive = em
        for o in self.pad:
            o.model = S(0) if hide else np.eye(4, dtype=np.float32)

    def pad_at(self, x, z):
        for o in self.pad:
            o.model = T(x, 0, z)


def flame_mesh():
    return lathe([(0.0, -1.0), (0.22, -0.65), (0.42, -0.2), (0.35, 0.0)], (1.0, 0.62, 0.18), 18)


def inner_flame():
    return lathe([(0.0, -0.6), (0.15, -0.35), (0.25, -0.05), (0.2, 0.0)], (1.0, 0.95, 0.7), 14)


def new_scene(world):
    sc, info = DV.new_scene(world)
    return sc, info


def frame_for(H, chars):
    return max(H, 1.9 if chars else H, 0.5)


def char_layout(n, H, r):
    """Posiciones x de los personajes a los lados del cohete."""
    off = max(r * 3.5, 0.3) + 0.35
    return [[-off], [-off, off], [-off - 0.6, off, off + 0.6]][n - 1] if n else []


def person(sc, who, pose, expr, x, z=0.35, look=1):
    spr = DV.person_spr(who, pose or "stand", expr or "neutral")
    if look < 0:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    sc.bill(spr, (x, 0.02, z), 1.75 if who != "carmen" else 1.62)


# ======================================================================= overlays
def hud(img, t):
    ep = X.spec["ep"]
    put(img, pill(f"{X.spec['series'].upper()}  ·  CAP {ep}/30", 32, X.acc, WHITE, w=800), W / 2, 196)
    rec = X.spec["record_before"]
    if X.spec.get("test"):
        ls = next((s for s, k in zip(X.scn, X.spec["scenes"]) if k["kind"] == "launch"), None)
        if ls and t >= ls.get("apogee", ls["end"]):
            rec = X.spec["test"]["record_after"]
    s = f"RÉCORD: {RK.fmt_alt(rec)}   ·   META: 100 km (ESPACIO)" if rec else "RÉCORD: —   ·   META: 100 km (ESPACIO)"
    put(img, txt(s, 26, (240, 240, 240), kind="mont", w=900), W / 2, 254, 1, 0.9)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, int(W * clamp(t / X.dur)), 7], fill=X.acc + (255,))


MILESTONES = [(1, "1 m"), (10, "10 m · farola"), (100, "100 m · rascacielos"), (1000, "1 km"),
              (10000, "10 km · aviones"), (100000, "100 km · ESPACIO")]


def gy(m, y0=1300, y1=660):
    """Posición vertical en el altímetro (escala logarítmica de 1 m a 100 km)."""
    k = clamp(math.log10(max(m, 1)) / 5.0)
    return y0 + (y1 - y0) * k


_GAUGE = {}


def gauge_base():
    if "g" not in _GAUGE:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        x = 930
        d.rounded_rectangle([x - 16, 640, x + 16, 1320], 16, fill=(20, 22, 30, 200))
        f = font("mont", 26, 800)
        for m, s in MILESTONES:
            y = gy(m)
            d.line([x - 30, y, x + 30, y], fill=(255, 255, 255, 230), width=3)
            col = YEL if m == 100000 else (255, 255, 255)
            w_ = f.getlength(s)
            d.rounded_rectangle([x - 46 - w_ - 16, y - 20, x - 40, y + 20], 12, fill=(20, 22, 30, 190))
            d.text((x - 46 - w_ - 8, y - 16), s, font=f, fill=col)
        _GAUGE["g"] = lay
    return _GAUGE["g"]


def gauge(img, t, t0, value, label, col=None):
    """Altímetro vertical: valor actual (o récord) marcado con una píldora."""
    a = clamp((t - t0) / 0.4)
    if a <= 0:
        return
    g = gauge_base()
    if a < 1:
        g = g.copy()
        g.putalpha(Image.eval(g.getchannel("A"), lambda v: int(v * a)))
    img.alpha_composite(g)
    d = ImageDraw.Draw(img)
    x = 930
    y = gy(value)
    d.rounded_rectangle([x - 16, y, x + 16, 1320], 16, fill=(col or X.acc) + (int(255 * a),))
    put(img, pill(label, 30, col or X.acc, WHITE), x - 20, y - 48, 1, a)


def chart(img, t, t0):
    """Gráfica de todas las pruebas de lanzamiento (escala logarítmica)."""
    a = clamp((t - t0) / 0.35)
    if a <= 0 or not X.spec.get("test"):
        return
    data = X.spec["test"]["chart"]
    n = len(data)
    cw, ch = 980, 640
    x0, y0 = (W - cw) / 2, 640
    lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, cw, ch], 34, fill=(16, 18, 28, 225))
    f = font("mont", 28, 850)
    f2 = font("mont", 22, 800)
    d.text((34, 24), "PRUEBAS DE LANZAMIENTO", font=f, fill=(255, 255, 255))
    top, bot = 120, ch - 70
    yg = bot - (bot - top) * 1.0
    for xx in range(40, cw - 40, 26):
        d.line([xx, yg, xx + 12, yg], fill=YEL, width=3)
    d.text((cw - 40 - f2.getlength("ESPACIO 100 km"), yg - 30), "ESPACIO 100 km", font=f2, fill=YEL)
    bw = min(110, (cw - 80) / max(n, 1) - 14)
    gx = 40 + ((cw - 80) - n * (bw + 14)) / 2
    grow = eout(clamp((t - t0 - 0.2) / 0.8))
    for k, dpt in enumerate(data):
        last = k == n - 1
        hgt = (bot - top) * clamp(math.log10(max(dpt["alt"], 1)) / 5.0) * (grow if last else 1)
        bx = gx + k * (bw + 14)
        col = X.acc if last else (120, 132, 156)
        d.rounded_rectangle([bx, bot - max(hgt, 6), bx + bw, bot], 10, fill=col)
        lab = RK.fmt_alt(dpt["alt"])
        fs = font("mont", 22 if n > 6 else 26, 850)
        d.text((bx + bw / 2 - fs.getlength(lab) / 2, bot - max(hgt, 6) - 34), lab, font=fs, fill=WHITE if not last else YEL)
        cl = f"C{dpt['ep']}"
        d.text((bx + bw / 2 - f2.getlength(cl) / 2, bot + 14), cl, font=f2, fill=(200, 206, 220))
    put(img, lay, W / 2, y0 + ch / 2 + 20 * (1 - eout(a)), 1, a)


# ======================================================================= scenes
DEF_CAM = {"beat": ("orbit", "push", "low", "drift", "crane", "pull"), "context": ("orbit", "crane"),
           "chosen": ("push", "orbit", "close"), "options": ("drift",), "launch": ("low",)}


class Shot:
    def __init__(self, i):
        self.i = i
        self.sp = X.spec["scenes"][i]
        tm = X.scn[i]
        self.start, self.end = tm["start"], tm["end"]
        self.tm = tm
        self.kind = self.sp["kind"]
        opts = DEF_CAM[self.kind]
        self.var = self.sp.get("cam") or opts[(X.seed * 3 + i) % len(opts)]
        self.built = False

    def prepare(self):
        if self.built:
            return
        k = self.kind
        if k == "launch":
            self.b_launch()
        else:
            w = self.sp.get("world") or {"options": "garaje", "chosen": "garaje", "context": "patio"}.get(k, "garaje")
            self.sc, self.info = new_scene(w)
            self.world = w
            pad = w in ("patio", "club", "campo", "noche", "desierto", "nieve")
            if k == "options":
                self.rA = Rocket(self.sc, X.optA, pad=False)
                self.rB = Rocket(self.sc, X.optB, pad=False)
            elif k == "chosen":
                self.r0 = Rocket(self.sc, X.before, pad=pad)
                self.r1 = Rocket(self.sc, X.after, pad=pad)
            else:
                st = X.before if self.sp.get("rocket") == "before" else X.after
                self.rk = Rocket(self.sc, st, pad=pad) if self.sp.get("rocket") != "none" else None
            if self.sp.get("fx") == "smoke":
                self.smoke = [self.sc.add(sphere(1.0, (0.85, 0.85, 0.86), 10, 8), model=S(0), alpha=0.5, cast=False) for _ in range(8)]
        self.built = True

    # ------------------------------------------------------------------ helpers
    def chars(self, u, H, r):
        cs = self.sp.get("chars", [])
        xs = char_layout(len(cs), H, r)
        for c, x in zip(cs, xs):
            x = c.get("x", x)
            look = c.get("look", 1 if x < 0 else -1)
            person(self.sc, c["who"], c.get("pose"), c.get("expr"), x, -0.2, look)
        return xs

    def cam(self, u, D, H, r, chars=False, var=None):
        F = frame_for(H, chars)
        var = var or self.var
        wide = 1.0 + (0.45 if chars and len(self.sp.get("chars", [])) > 1 else 0.0)
        if var == "close":
            ctr = (0, H * 0.6, 0)
            dist = max(H * 1.8, r * 17, 0.7)
            k = ease(clamp(u / max(D, 0.1)))
            a = -0.5 + 0.6 * k
            return Camera((dist * math.sin(a), H * 0.8, dist * math.cos(a)), ctr, 38)
        ctr = (0, F * 0.48, 0)
        dist = F * 2.5 * wide + 0.6
        return DV.cam_for("beat", u, D, ctr, dist, F * 0.22, X.seed + self.i, var)

    def fx3d(self, u, H):
        if self.sp.get("fx") == "smoke":
            for k, o in enumerate(self.smoke):
                p = ((u * 0.25 + k / 8) % 1.0)
                a = k * 2.4
                rr = 0.3 + 1.2 * p
                o.model = chain(T(rr * math.cos(a), 0.2 + p * 0.8, rr * math.sin(a)), S(0.25 + 0.6 * p))
                o.alpha = 0.5 * (1 - p)

    def fx2d(self, img, t, u):
        fx = self.sp.get("fx")
        if fx == "flash" and u < 0.5:
            a = int(255 * (1 - u / 0.5))
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, a)))
        if fx in ("confetti", "sparks"):
            rs = np.random.default_rng(self.i * 31 + 5)
            d = ImageDraw.Draw(img)
            n = 70 if fx == "confetti" else 40
            for k in range(n):
                x0, v, ph = rs.uniform(0, W), rs.uniform(250, 600), rs.uniform(0, 6.28)
                if fx == "confetti":
                    y = -40 + (u * v + rs.uniform(0, H)) % (H + 80)
                    x = x0 + 40 * math.sin(u * 3 + ph)
                    col = [(240, 70, 70), (250, 200, 40), (60, 140, 240), (80, 200, 110), (255, 255, 255)][k % 5]
                    d.rectangle([x, y, x + 16, y + 9], fill=col + (230,))
                else:
                    cx, cy = W / 2 + rs.uniform(-200, 200), 1000 + rs.uniform(-120, 120)
                    tt = (u * 1.6 + k / n) % 1.0
                    ang = rs.uniform(0, 6.28)
                    x = cx + math.cos(ang) * tt * 260
                    y = cy + math.sin(ang) * tt * 260 + 200 * tt * tt
                    d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 220, 120, int(255 * (1 - tt))))

    def texts(self, img, t):
        sp = self.sp
        if sp.get("big"):
            r = DV.A(t, self.start + 0.05, None, "stamp" if self.i == 0 else "pop", d=0.35)
            spr, k = DV.big(sp["big"], 112)
            put(img, spr, W / 2, 450, r[2] * k, r[3])
        if sp.get("label"):
            DV.label(img, t, self.start + 0.5, sp["label"], W / 2, 640 if sp.get("big") else 420, X.acc, WHITE, 46)
        if sp.get("icon"):
            r = anim(t, self.start + 0.35, None, "pop", d=0.35)
            if r:
                put(img, lv.icon(sp["icon"], 170), 870, 760 + r[1], r[2], r[3])

    # ------------------------------------------------------------------ frames
    def frame3d(self, t):
        u, D = t - self.start, self.end - self.start
        self.sc.bills = []
        self.sc.points = list(self.sc.base_points)
        return getattr(self, "f_" + self.kind)(u, D, t)

    def f_beat(self, u, D, t):
        rk = self.rk
        H, r = (rk.H, rk.r) if rk else (1.0, 0.1)
        if rk:
            spin = 0.25 * u if self.sp.get("spin") else 0.0
            rk.at(yaw=spin - 0.4)
        self.chars(u, H, r)
        self.fx3d(u, H)
        cam = self.cam(u, D, H, r, bool(self.sp.get("chars")))
        if self.info.get("dark"):
            self.sc.points.append(((1.5, H + 1.5, 2.0), (1.0, 0.9, 0.7), 8, max(3, H * 2)))

        def ov(img):
            self.fx2d(img, t, u)
            self.texts(img, t)
        return cam, ov

    def f_context(self, u, D, t):
        rk = self.rk
        rk.at(yaw=0.3 * u - 0.6)
        self.chars(u, rk.H, rk.r)
        cam = self.cam(u, D, rk.H, rk.r, bool(self.sp.get("chars")), var=self.var)
        ep = X.spec["ep"]
        rec = X.spec["record_before"]

        def ov(img):
            r = DV.A(t, self.start + 0.1, None, "pop", d=0.35)
            spr, k = DV.big(self.sp.get("big") or "MISIÓN: *100 KM*", 104)
            put(img, spr, W / 2 - 60, 420, r[2] * min(k, 860 / spr.width), r[3])
            gauge(img, t, self.start + 0.6, rec if rec else 1, f"RÉCORD {RK.fmt_alt(rec)}" if rec else "RÉCORD: 0 m")
            r2 = anim(t, self.start + 1.0, None, "up", d=0.4)
            if r2:
                put(img, pill(f"CAPÍTULO {ep} DE 30", 40, (24, 24, 32), WHITE), 330, 560 + r2[1], 1, r2[3])
            self.texts_extra(img, t)
        return cam, ov

    def texts_extra(self, img, t):
        if self.sp.get("label"):
            DV.label(img, t, self.start + 1.4, self.sp["label"], 330, 650, X.acc, WHITE, 38)

    def f_chosen(self, u, D, t):
        ts = D * 0.42
        w = X.spec["winner"]
        groups = list(w["groups"])
        if "paint" in groups and X.after["body"] != "botella":
            groups.append("body")
        if u < ts:
            self.r0.at(yaw=0.35 * u - 0.5)
            self.r1.at(hide=True)
        else:
            k = eback(clamp((u - ts) / 0.55))
            glow = 0.7 * math.exp(-(u - ts) * 2.5)
            self.r0.at(hide=True)
            self.r1.at(yaw=0.35 * u - 0.5, pop=(groups, k), glow=glow)
        rk = self.r1
        self.chars(u, rk.H, rk.r)
        cam = self.cam(u, D, rk.H, rk.r, bool(self.sp.get("chars")))
        if u >= ts:
            self.sc.points.append(((0.8, rk.H * 0.7, 1.2), (1.0, 0.9, 0.6), 10 * math.exp(-(u - ts) * 1.5), max(2, rk.H * 2)))

        def ov(img):
            r = DV.A(t, self.start + 0.1, None, "pop", d=0.35)
            put(img, pill(w["label"], 40, (24, 24, 32), WHITE), W / 2, 420 + r[1], r[2], r[3])
            if w["by"] == "votes":
                vs = f"{w['votes']['A']} – {w['votes']['B']} votos"
                put(img, txt(vs, 30, (240, 240, 240), kind="mont"), W / 2, 492, 1, r[3])
            r2 = anim(t, self.start + ts, None, "stamp", d=0.35)
            if r2:
                s = f"{w['part'].upper()}: *{w['word']}*"
                spr, k = DV.big(s, 96)
                put(img, spr, W / 2, 620, r2[2] * k, r2[3])
            if u >= ts and u - ts < 1.2:
                self.sp_fx = "sparks"
                self.fx2d_s(img, u - ts)
        return cam, ov

    def fx2d_s(self, img, uu):
        d = ImageDraw.Draw(img)
        rs = np.random.default_rng(3)
        for k in range(36):
            ang = rs.uniform(0, 6.28)
            sp = rs.uniform(300, 700)
            x = W / 2 + math.cos(ang) * sp * uu
            y = 1000 + math.sin(ang) * sp * uu + 300 * uu * uu
            a = int(255 * clamp(1 - uu / 1.2))
            d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 220, 110, a))

    def f_options(self, u, D, t):
        o = X.spec["options"]
        rr = max(self.rA.r, self.rB.r)
        Hm = max(self.rA.H, self.rB.H)
        gap = max(rr * 3.2 + 0.08, Hm * 0.22)
        e = eback(clamp((u - 0.2) / 0.5))
        self.rA.at(x=-gap, y=0.0, yaw=0.3 * u - 0.3, scale=max(e, 1e-3))
        e2 = eback(clamp((u - 0.45) / 0.5))
        self.rB.at(x=gap, y=0.0, yaw=-0.3 * u + 0.3, scale=max(e2, 1e-3))
        dist = max(Hm * 1.9, (gap + rr * 2.6) / 0.2047 * 1.25)
        k = ease(clamp(u / max(D, 0.1)))
        cam = Camera((0.15 * dist * (k - 0.5), Hm * 0.55, dist * (1.05 - 0.07 * k)), (0, Hm * 0.48, 0), 40)
        if self.info.get("dark"):
            self.sc.points.append(((0, Hm * 1.5, 2.0), (1.0, 0.9, 0.7), 10, max(3, Hm * 3)))
        pa = DV.R().project(cam, (-gap, Hm * 1.02 + 0.05, 0))
        pb = DV.R().project(cam, (gap, Hm * 1.02 + 0.05, 0))

        def ov(img):
            r = DV.A(t, self.start + 0.1, None, "pop", d=0.35)
            spr, kk = DV.big(f"¿{o['A']} O {o['B']}?", 104)
            put(img, spr, W / 2, 420, r[2] * kk, r[3])
            put(img, pill(o["part"].upper(), 36, (24, 24, 32), WHITE), W / 2, 540, r[2], r[3])
            for (px, py, _), word, col, tt in ((pa, o["A"], X.acc, 0.3), (pb, o["B"], (40, 110, 210), 0.55)):
                rr = anim(t, self.start + tt, None, "pop", d=0.35)
                if rr:
                    s = pill(word, 50, col, WHITE)
                    put(img, s, clamp(px / RS, s.width / 2 + 20, W - s.width / 2 - 20), clamp(py / RS - 60, 640, 1300) + rr[1], rr[2] * min(1, 480 / s.width), rr[3])
            r3 = anim(t, self.start + 1.3, None, "up", d=0.4)
            if r3:
                put(img, pill(f"ESCRIBE {o['A']} O {o['B']} EN COMENTARIOS", 36, (24, 24, 32), YEL, w=980), W / 2, 1640 + r3[1], 1, r3[3])
        return cam, ov

    # ------------------------------------------------------------------ launch
    def b_launch(self):
        tst = X.spec["test"]
        w = tst["world"]
        if tst.get("final") and tst.get("launch_time") == "noche":
            w = "noche"
        self.world = w
        self.sc, self.info = new_scene(w)
        self.rk = Rocket(self.sc, X.after, pad=True)
        self.fl = self.sc.add(flame_mesh(), model=S(0), emissive=1.0, alpha=0.9, cast=False)
        self.fl2 = self.sc.add(inner_flame(), model=S(0), emissive=1.0, cast=False)
        self.smoke = [self.sc.add(sphere(1.0, (0.88, 0.88, 0.9), 10, 8), model=S(0), alpha=0.55, cast=False) for _ in range(14)]
        # cielo
        self.sky = Scene()
        P3.world("campo")[1](self.sky)
        self.sky.fog = 0.0
        self.srk = Rocket(self.sky, X.after, pad=False)
        self.sfl = self.sky.add(flame_mesh(), model=S(0), emissive=1.0, alpha=0.9, cast=False)
        self.sfl2 = self.sky.add(inner_flame(), model=S(0), emissive=1.0, cast=False)
        self.clouds = [self.sky.add(P3.model("cloud")[0][0][0], model=S(0), emissive=0.25, alpha=0.85, cast=False) for _ in range(7)]
        self.trail = [self.sky.add(sphere(1.0, (0.92, 0.92, 0.94), 10, 8), model=S(0), alpha=0.4, cast=False) for _ in range(10)]
        self.earth = [self.sky.add(m, emissive=0.15, alpha=al, cast=False) for m, e_, al in P3.m_earth(None)[:1]]
        self.atmo = self.sky.add(sphere(1.0, (0.45, 0.7, 1.0), 40, 24), model=S(0), emissive=0.7, alpha=0.22, cast=False)
        self.stars = self.sky.add(P3.world("espacio")[0][0][0], model=S(0), emissive=1.0, cast=False)
        self.chute = None
        if X.after.get("chute"):
            col = tuple(X.after.get("chute_col") or (1.0, 0.55, 0.1))
            self.chute = self.sky.add(lathe([(0.0, 1.0), (0.6, 0.85), (0.95, 0.4), (1.0, 0.0)], col, 16), model=S(0), alpha=0.95, cast=False)
        self.tl = self.tm.get("liftoff", self.start + 2.2)
        dur_up = 1.8 if X.spec["test"]["alt"] < 30 else min(6.0, max(2.8, (self.end - self.tl) * 0.5))
        self.ta = self.tl + dur_up
        X.scn[self.i]["apogee"] = self.ta

    def alt_at(self, t):
        A = X.spec["test"]["alt"]
        if t <= self.tl:
            return 0.0
        k = clamp((t - self.tl) / (self.ta - self.tl))
        return A * (1 - (1 - k) ** 3)

    def f_launch(self, u, D, t):
        tst = X.spec["test"]
        rk = self.rk
        Hr, r = rk.H, rk.r
        A = tst["alt"]
        mishap = tst.get("mishap")
        alt = self.alt_at(t)
        tl, ta = self.tl, self.ta
        ground_phase = t < tl + 1.3 or A < 30
        flick = 0.85 + 0.15 * math.sin(t * 55) * math.sin(t * 23)
        fs = max(r * 2.2, 0.12)
        if ground_phase:
            sc = self.sc
            sc.bills = []
            sc.points = list(sc.base_points)
            y = rk.pt + (alt if A < 30 else min(alt, 60.0))
            tilt = 0.0
            xoff = 0.0
            if A < 30 and t > ta:
                tf = t - ta
                fall = 0.5 * 9.8 * tf * tf * (0.08 if X.after.get("chute") else 1.0)
                y = max(rk.r * 1.2, rk.pt + A - fall)
                xoff = min(1.0, tf * 0.8) * max(1.2, A * 0.25)
                tilt = min(1.45, tf * 2.2)
            if mishap == "tumble" and t > tl:
                tilt = 0.9 * clamp((t - tl) / 1.5)
            rk.at(x=xoff, y=y, yaw=(t - tl) * 8 if (mishap == "spin" and t > tl) else 0.0, tilt=tilt)
            for o in rk.pad:
                o.model = np.eye(4, dtype=np.float32)
            on = t > tl - 0.15
            if on and alt < A * 0.98:
                self.fl.model = chain(T(0, y, 0), RZ(tilt), S(fs, fs * 1.6 * flick, fs))
                self.fl2.model = chain(T(0, y, 0), RZ(tilt), S(fs, fs * 1.3 * flick, fs))
                sc.points.append(((0, y - 0.2, 0), (1.0, 0.7, 0.3), 12 * flick, max(3, Hr * 4)))
            else:
                self.fl.model = self.fl2.model = S(0)
            for k_, o in enumerate(self.smoke):
                if t < tl - 0.1:
                    o.model = S(0)
                    continue
                p = clamp((t - tl + 0.1) / 2.5 - k_ * 0.03)
                a = k_ * 2.4
                rr = (0.2 + 1.8 * p) * max(Hr, 0.6)
                o.model = chain(T(rr * math.cos(a) * 0.8, 0.15 + 0.3 * p * max(Hr, 0.6), rr * math.sin(a) * 0.6), S((0.2 + 0.6 * p) * max(Hr, 0.6)))
                o.alpha = 0.55 * (1 - 0.6 * p)
            self.chars_launch(Hr, r)
            F = max(Hr, 1.9)
            if A < 30:
                ty = max(Hr * 0.8, y + Hr * 0.5)
                dist = max(Hr * 4.0, 1.6) + y * 0.5
                cam = Camera((dist * 0.35, 0.25, dist), (0, ty, 0), 42)
            else:
                ty = F * 0.5 + max(0, y) * 0.7
                cam = Camera((F * 1.0, F * 0.25, F * 2.8), (0, ty, 0), 44)
            arr = DV.R().render(sc, cam)
        else:
            sc = self.sky
            sc.bills = []
            k = clamp(alt / GOAL) ** 0.5
            sc.bg_top = tuple(lerp(a_, b_, k) for a_, b_ in zip((0.30, 0.52, 0.88), (0.0, 0.0, 0.02)))
            sc.bg_bot = tuple(lerp(a_, b_, k) for a_, b_ in zip((0.80, 0.88, 0.98), (0.05, 0.1, 0.3)))
            sc.sky_col = tuple(lerp(a_, b_, k) for a_, b_ in zip((0.55, 0.62, 0.78), (0.18, 0.2, 0.28)))
            up = t < ta
            tilt = 0.0
            spin = 0.0
            if mishap == "tumble":
                tilt = 0.6 + 0.6 * clamp((t - tl) / 3)
            if mishap == "spin":
                spin = (t - tl) * 9
            if not up:
                tilt += 0.25 * math.sin((t - ta) * 0.8)
            self.srk.at(y=0.0, yaw=spin + 0.3 * (t - tl), tilt=tilt)
            if up:
                self.sfl.model = chain(RZ(tilt), S(fs, fs * 2.2 * flick, fs))
                self.sfl2.model = chain(RZ(tilt), S(fs, fs * 1.8 * flick, fs))
            else:
                self.sfl.model = self.sfl2.model = S(0)
            sp = (1.0 if up else 0.15) * max(Hr, 1)
            for k_, o in enumerate(self.trail):
                if not up and t - ta > 1.2:
                    o.model = S(0)
                    continue
                yy = -Hr * 0.2 - ((t * 4 * sp + k_ * 0.9) % 9.0) * max(Hr, 0.6) * 0.5
                s_ = (0.15 + 0.08 * k_) * max(Hr, 0.6) * 0.6
                o.model = chain(T(0.05 * math.sin(k_), yy, 0.0), S(s_))
                o.alpha = 0.35 * (1 - k_ / 10)
            show_clouds = alt < 12000
            for k_, o in enumerate(self.clouds):
                if not show_clouds:
                    o.model = S(0)
                    continue
                ph = k_ * 0.137
                yy = (((-alt * 0.02) * (1 + k_ * 0.1) + ph * 40) % 40) - 20
                xx = ((k_ * 37) % 11 - 5.5) * max(Hr, 1) * 1.2
                zz = -6 - (k_ % 3) * 4
                o.model = chain(T(xx, yy * max(Hr, 1), zz), S(3.0 * max(Hr, 1)))
            e_vis = clamp((alt - 8000) / 30000)
            R_ = 150.0
            drop = lerp(R_ * 1.0 + 2.0, R_ * 1.0 + 30 * max(Hr, 1), e_vis)
            if alt > 6000:
                m_ = chain(T(0, -drop - Hr * 2, -R_ * 0.25), RY(t * 0.02), S(R_))
                for o in self.earth:
                    o.model = m_
                self.atmo.model = chain(T(0, -drop - Hr * 2, -R_ * 0.25), S(R_ * 1.03))
                self.atmo.alpha = 0.25 * e_vis
            else:
                for o in self.earth:
                    o.model = S(0)
                self.atmo.model = S(0)
            self.stars.model = S(1.0) if alt > 30000 else S(0)
            if self.chute is not None and not up and t - ta > 0.8:
                kc = eback(clamp((t - ta - 0.8) / 0.6))
                cs = max(r * 6, 0.25) * kc
                self.chute.model = chain(T(0, Hr + cs * 1.2 + 0.2, 0), S(cs, cs * 0.7, cs))
            elif self.chute is not None:
                self.chute.model = S(0)
            F = max(Hr, 0.6)
            ang = 0.6 + 0.15 * (t - tl)
            cam = Camera((F * 1.6 * math.sin(ang), F * (1.2 + 0.6 * e_vis), F * 1.6 * math.cos(ang)), (0, F * 0.45, 0), 46)
            arr = DV.R().render(sc, cam)

        def ov(img):
            if t < tl:
                cnt = self.tm.get("count") or [tl - 2.1, tl - 1.4, tl - 0.7]
                cur = [k_ for k_, tc in enumerate(cnt) if t >= tc]
                if cur:
                    k_ = cur[-1]
                    ph = clamp((t - cnt[k_]) / 0.25)
                    put(img, txt(str(3 - k_), 260, YEL, kind="anton"), W / 2, 760, 1.3 - 0.3 * eout(ph), 1)
                put(img, pill("LANZAMIENTO DE PRUEBA", 40, (200, 46, 46), WHITE), W / 2, 420, 1, 1)
            else:
                if t < ta + 0.3:
                    put(img, txt(RK.fmt_alt(alt), 150, WHITE, kind="anton"), W / 2, 470, 1, 1)
                    gauge(img, t, tl, max(alt, 1), RK.fmt_alt(alt), (200, 46, 46))
                else:
                    r = DV.A(t, ta + 0.3, None, "stamp", d=0.35)
                    if tst["record"]:
                        s = "¡NUEVO RÉCORD!" if not tst.get("final") or A < GOAL else "¡EN EL ESPACIO!"
                        col = (34, 150, 90)
                    else:
                        s = "SIN RÉCORD"
                        col = (200, 46, 46)
                    put(img, pill(s, 46, col, WHITE), W / 2, 400 + r[1], r[2], r[3])
                    put(img, txt(tst["alt_text"], 110, YEL, kind="anton"), W / 2, 500, r[2], r[3])
                    chart(img, t, ta + 0.8)
        return arr, cam, ov

    def chars_launch(self, Hr, r):
        cs = self.sp.get("chars", [])
        off = max(Hr * 0.8, 1.2)
        for k_, c in enumerate(cs[:3]):
            x = [-off, off, -off - 0.8][k_]
            person(self.sc, c["who"], c.get("pose", "cheer"), c.get("expr", "surprised"), x, -0.8, 1 if x < 0 else -1)


SHOTS = {}


def shot(i):
    if i not in SHOTS:
        SHOTS[i] = Shot(i)
    s = SHOTS[i]
    s.prepare()
    return s


def picture(i, t):
    s = shot(i)
    if s.kind == "launch":
        arr, cam, ov = s.f_launch(t - s.start, s.end - s.start, t)
        return arr, ov
    s.sc.bills = []
    cam, ov = s.frame3d(t)
    arr = DV.R().render(s.sc, cam)
    return arr, ov


def render_frame(i, fi, bare=False):
    t = fi / FPS
    arr, ov = picture(i, t)
    if i > 0 and t < SHOTS[i].start + 0.3:
        pa, _ = picture(i - 1, t)
        a = ease((t - SHOTS[i].start) / 0.3)
        arr = cv2.addWeighted(pa, 1 - a, arr, a, 0)
    import look3d
    arr = look3d.post(arr, bloom=0.3, tilt=False)
    arr = cv2.resize(arr, (W, H), interpolation=cv2.INTER_LINEAR)
    arr = cv2.multiply(arr, DV.vignette(), scale=1 / 255)
    img = Image.fromarray(arr, "RGB").convert("RGBA")
    if bare:
        return img.convert("RGB")
    img.alpha_composite(DV.top_shade())
    ov(img)
    hud(img, t)
    DV.captions(img, t)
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
    return CO.run_opening(X.dir, X.lang, [SS(j) for j in range(len(X.scn))], lambda i, fi: render_frame(i, fi, bare=True), X.dur, FPS)


def _opening_child(args):
    setup(*args)
    return opening_check()


def stills():
    ts = []
    for k, s in enumerate(X.scn):
        a, b = s["start"], s["end"]
        if X.spec["scenes"][k]["kind"] == "launch":
            sh = shot(k)
            ts += [a + 0.5, sh.tl + 0.8, sh.tl + 2.5, min(b - 0.1, sh.ta + 2.0)]
        else:
            ts += [a + 0.5, a + (b - a) * 0.8]
    ts = [min(t, X.dur - 0.05) for t in ts][:30]
    cols = 6
    rows = math.ceil(len(ts) / cols)
    sheet = Image.new("RGB", (cols * 270, rows * 480))
    for k, t in enumerate(ts):
        im = render_frame(scene_index(t), int(t * FPS))
        sheet.paste(im.resize((270, 480), Image.LANCZOS), ((k % cols) * 270, (k // cols) * 480))
        ImageDraw.Draw(sheet).text(((k % cols) * 270 + 6, (k // cols) * 480 + 4), f"{t:.1f}s", fill=(255, 255, 0))
    p = os.path.join(X.out, "review.jpg")
    sheet.save(p, quality=86)
    print("review:", p)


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
    if i > 0:
        shot(i - 1)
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
        print("El arranque se parece al de un capítulo anterior: cámbialo antes de renderizar.")
        sys.exit(1)
    for f in os.listdir(X.out):
        if f.startswith("scene_") and f.endswith(".mp4"):
            os.remove(os.path.join(X.out, f))
    n = len(X.scn)
    order = sorted(range(n), key=lambda i: -(X.scn[i]["end"] - X.scn[i]["start"]))
    with ctx.Pool(int(os.environ.get("COHETE_PROCS", "2"))) as pool:
        for f in pool.imap_unordered(render_part, [(X.dir, X.lang, i) for i in order]):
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
    DV.check(X.mp4)


if __name__ == "__main__":
    d, lang, mode = sys.argv[1], sys.argv[2], sys.argv[3]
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
        sys.exit(1 if opening_check() else 0)
    elif mode == "render":
        render_all()
    elif mode == "check":
        DV.check(X.mp4)
