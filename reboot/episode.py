"""Reinicio (ES) / Reboot (EN) - daily episode from a spec, on the "A o B" engine.

usage:
  python3 reboot/episode.py EP_DIR LANG voice     # Kokoro narration -> audio_LANG.mp3 + timing_LANG.json
  python3 reboot/episode.py EP_DIR LANG stills    # contact sheet -> EP_DIR/out_LANG/review.jpg
  python3 reboot/episode.py EP_DIR LANG render    # all scenes + final mp4 + ffprobe check
Spec format: see reboot/SPEC.md. Scene types: see TYPES below.
"""
import json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
EP_DIR, LANG, MODE = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
OUTD = os.path.join(EP_DIR, f"out_{LANG}")
os.environ["AOB_OUT"] = OUTD
os.makedirs(OUTD, exist_ok=True)

import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import render as R
R.OUT = OUTD
import render2 as R2
import render_ep2 as E2
import render_ep3 as E3
from render import (W, H, FPS, anton, mont, CYAN, RED, AMBER, YEL, WHITE, clamp, ease, gradient, radial,
                    text_layer, glow_text, paste_center, with_alpha, dissolve, Scene)
from render2 import SD, YF, blink
from chars import draw_char, place, STYLES

SPEC = json.load(open(os.path.join(EP_DIR, f"spec_{LANG}.json"), encoding="utf-8"))
AUDIO = os.path.join(EP_DIR, f"audio_{LANG}.mp3")
TIMING = os.path.join(EP_DIR, f"timing_{LANG}.json")
OUT_MP4 = os.path.join(EP_DIR, SPEC["output_name"])
COLORS = dict(red=RED, cyan=CYAN, amber=AMBER, yellow=YEL, white=WHITE, green=(60, 190, 100),
              purple=(200, 160, 240), grey=(150, 160, 175))


def col(c, default=WHITE):
    if isinstance(c, (list, tuple)):
        return tuple(c)
    return COLORS.get(c, default)

# ======================================================================= voice


def make_voice():
    import soundfile as sf
    import tts
    k = tts.load()
    SR = tts.SR
    out, ph, words, t = [], [], [], 0.0
    lines = SPEC["phrases"]
    for i, line in enumerate(lines):
        say = re.sub(r"\b([A-ZÁÉÍÓÚÑ]{2,})\b", lambda m: m.group(1).lower(), line)
        say = say.replace("«", "").replace("»", "").replace("“", "").replace("”", "")
        a, sr = k.create(say, voice=SPEC["voice"], speed=SPEC.get("speed", 1.0), lang=SPEC["kokoro_lang"])
        idx = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, idx[0] - int(0.01 * SR)): idx[-1] + int(0.02 * SR)] if len(idx) else a
        dur = len(a) / SR
        start = t
        out.append(a)
        t += dur
        ph.append([round(start, 3), round(t, 3), line])
        ws = line.split()
        wts = [len(re.sub(r"[^\w]", "", w)) + 2 for w in ws]
        acc = start
        for w, wt in zip(ws, wts):
            d = dur * wt / sum(wts)
            words.append([w, round(acc, 3), round(acc + d, 3)])
            acc += d
        gap = 0.55 if line.rstrip().endswith(("…", ".", "?", ":", "!", "»", "”")) else 0.3
        if i < len(lines) - 1:
            out.append(np.zeros(int(gap * SR), dtype=a.dtype))
            t += gap
    out.append(np.zeros(int(0.5 * SR), dtype=out[0].dtype))
    audio = np.concatenate(out)
    wav = AUDIO[:-4] + ".wav"
    sf.write(wav, audio, SR)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "44100", "-b:a", "192k", AUDIO])
    os.remove(wav)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", AUDIO, "-af", "silencedetect=noise=-35dB:d=0.22",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    sil = [float(x) for x in re.findall(r"silence_(?:start|end): ([0-9.]+)", log)]
    pairs = list(zip(sil[0::2], sil[1::2]))
    miss = [i for i in range(1, len(ph)) if not any(abs(s - ph[i - 1][1]) < 0.3 and abs(e - ph[i][0]) < 0.3 for s, e in pairs)]
    dur = round(len(audio) / SR, 3)
    json.dump(dict(phrases=ph, words=words, duration=dur, boundaries_without_pause=miss),
              open(TIMING, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"voice: {AUDIO} {dur:.2f}s, {len(ph)} phrases, boundaries without pause: {miss}")
    if dur < 61.5:
        print("WARNING: under 61.5 s - lengthen the script (add one or two phrases) and run voice again")

# ======================================================================= timing


PH, WORDS, DUR = None, None, None


def T(at, word=None, off=0.0):
    """Absolute time of phrase `at`, optionally its `word` (index or text), plus `off` seconds."""
    p = max(0, min(int(at), len(PH) - 1))
    if word is None:
        return PH[p][0] + off
    toks = PH[p][2].split()
    if isinstance(word, str):
        key = re.sub(r"[^\w]", "", word).lower()
        hits = [i for i, w in enumerate(toks) if re.sub(r"[^\w]", "", w).lower() == key]
        word = hits[0] if hits else 0
    base = sum(len(x[2].split()) for x in PH[:p])
    return WORDS[min(base + int(word), len(WORDS) - 1)][1] + off


def when(v, sc_start):
    """Event reference -> absolute seconds. int = phrase index; [phrase, word] or [phrase, word, offset];
    a string "+1.5" = seconds after the scene starts."""
    if v is None:
        return None
    if isinstance(v, str) and v.startswith("+"):
        return sc_start + float(v[1:])
    if isinstance(v, (int, float)):
        return T(v)
    v = list(v) + [None, 0.0][len(v) - 1:] if len(v) < 3 else v
    return T(v[0], v[1], v[2] or 0.0)


def setup_text():
    R.CAPS.clear()
    wi = 0
    for i, (s, e, txt) in enumerate(PH):
        n = len(txt.split())
        wt = [w[1] for w in WORDS[wi:wi + n]]
        wi += n
        nxt = PH[i + 1][0] if i + 1 < len(PH) else DUR
        words = txt.upper().split()
        idx = 0
        for ch in R._chunks(words):
            cs = wt[idx]
            ce = wt[idx + len(ch)] if idx + len(ch) < len(words) else min(nxt, e + 0.6)
            R.CAPS.append((cs, ce, ch, wt[idx: idx + len(ch)]))
            idx += len(ch)
    title = text_layer(SPEC["title"], anton(70), WHITE, stroke=4)
    sub = text_layer(SPEC["hud"], mont(28, 700), col(SPEC.get("hud_color", "red")), stroke=3)

    def draw_hud(img, t):
        paste_center(img, title, W / 2, 255)
        a = 1.0 if t > 1.0 or int(t * 12) % 2 == 0 else 0.0
        paste_center(img, sub, W / 2, 322, a)
    R.draw_hud = draw_hud


def apply_texts(d):
    for k, v in (d or {}).items():
        for dct in (R2.TXT, E2.T2, E3.L):
            dct[k] = v

# ======================================================================= extra backgrounds


def street(night=True):
    base = gradient((10, 14, 30), (22, 26, 44)) if night else gradient((120, 150, 190), (190, 200, 210))
    s = SD(base)
    rng = random.Random(21)
    x = -20
    while x < W:
        bw, bh = rng.randint(140, 260), rng.randint(380, 700)
        c = (30, 34, 48) if night else (120, 120, 130)
        s.rect((x, 1180 - bh, x + bw, 1180), c)
        for wy in range(1180 - bh + 30, 1150, 60):
            for wx in range(x + 20, x + bw - 30, 50):
                if rng.random() < (0.35 if night else 0.6):
                    s.rect((wx, wy, wx + 26, wy + 34), (230, 200, 120) if night else (170, 190, 210))
        x += bw + rng.randint(10, 30)
    s.rect((0, 1180, W, H), (40, 42, 48))
    s.rect((0, 1176, W, 1186), (90, 90, 96))
    s.rect((860, 640, 874, 1180), (50, 52, 60))
    s.rr((820, 620, 920, 650), 10, fill=(60, 62, 70))
    img = s.done()
    if night:
        img = radial(img.convert("RGB"), (868, 700), 420, (255, 220, 150), 0.35)
    return img


def station():
    base = gradient((24, 26, 34), (12, 13, 18))
    s = SD(base)
    for x in (80, 380, 680, 980):
        s.rect((x, 380, x + 40, 1180), (46, 48, 56))
        s.poly([(x - 60, 380), (x + 100, 380), (x + 20, 460)], (46, 48, 56))
    s.rect((0, 1080, W, 1180), (70, 70, 74))
    s.rect((0, 1078, W, 1090), (220, 190, 60))
    s.rect((0, 1180, W, H), (20, 20, 24))
    for x in range(0, W, 90):
        s.rect((x, 1200, x + 60, 1214), (60, 50, 40))
    s.rect((0, 1230, W, 1240), (120, 120, 130))
    s.rr((380, 470, 700, 570), 10, fill=(18, 18, 20), outline=(90, 90, 96), width=4)
    s.text((540, 520), "3:33", anton(120), (255, 70, 50))
    return radial(s.done().convert("RGB"), (540, 520), 300, (120, 30, 20), 0.35)


def dark(c):
    base = R.dark_bg()
    return radial(base, (540, 760), 650, c, 0.55)


import rooms3d as _RM
def street(night=True):
    return _RM.still("street" if night else "street_day")
def station():
    return _RM.still("station")


def get_bg(name):
    m = {
        "bedroom_day": lambda: R2.bedroom("day"), "bedroom_night": lambda: R2.bedroom("night"),
        "bedroom_red": lambda: R2.bedroom("red"), "kitchen": lambda: R2.kitchen(False),
        "kitchen_red": lambda: R2.kitchen(True), "office": R2.office, "metro": R2.metro_bg,
        "corridor": E2.corridor, "living": E2.living, "lobby": E2.lobby, "empty_flat": E3.empty_flat,
        "street": lambda: street(True), "street_day": lambda: street(False), "station": station,
        "dark": lambda: _RM.still("dark"), "dark_red": lambda: _RM.still("dark_red"),
        "dark_warm": lambda: _RM.still("dark_warm"),
    }
    return m[name]().convert("RGBA")

# ======================================================================= generic beat


class BeatS(Scene):
    """Free scene: background + characters + props, all times as event references."""
    def prepare(self):
        o = self.o
        self.bg = get_bg(o.get("bg", "dark"))
        self.blanket = R2.blanket() if o.get("blanket") else None
        self.chars = []
        for c in o.get("chars", []):
            c = dict(c)
            for k in ("appear_at", "vanish_at", "glitch_at", "enter_at", "exit_at"):
                c[k] = when(c.get(k), self.start)
            c["changes"] = sorted([dict(ch, t=when(ch["at"], self.start)) for ch in c.get("changes", [])],
                                  key=lambda x: x["t"])
            self.chars.append(c)
        self.props = []
        for p in o.get("props", []):
            p = dict(p)
            p["t"] = when(p.get("at"), self.start) if p.get("at") is not None else self.start
            for k in ("write_at", "ring_at", "until"):
                if k in p:
                    p[k] = when(p[k], self.start)
            self.props.append(p)
        self.cache = {}

    def layer(self, key, fn):
        if key not in self.cache:
            self.cache[key] = fn()
        return self.cache[key]

    def draw_char(self, img, c, lt, t, fi, k):
        st = dict(pose=c.get("pose", "stand"), expr=c.get("expr", "neutral"), look=c.get("look", 0))
        for ch in c["changes"]:
            if t >= ch["t"]:
                st.update({kk: ch[kk] for kk in ("pose", "expr", "look") if kk in ch})
        s = c.get("s", 0.8)
        x, y = c.get("x", 540), c.get("y", YF)
        alpha = 1.0
        walkq = -1
        if c.get("enter_at") is not None:
            dur = c.get("enter_dur", 1.2)
            x0 = c.get("from", -160 if x < 540 else W + 160)
            u = clamp((t - c["enter_at"]) / dur)
            if u < 1:
                x = x0 + (x - x0) * u
                walkq = int(t * 2.4 * 12) % 12
                st["look"] = 1 if x0 < c.get("x", 540) else -1
            if t < c["enter_at"]:
                return
        if c.get("exit_at") is not None and t > c["exit_at"]:
            dur = c.get("exit_dur", 1.2)
            x1 = c.get("to", W + 160)
            u = clamp((t - c["exit_at"]) / dur)
            x = x + (x1 - x) * u
            walkq = int(t * 2.4 * 12) % 12 if u < 1 else -1
            st["look"] = 1 if x1 > c.get("x", 540) else -1
        if c.get("appear_at") is not None:
            if t < c["appear_at"]:
                return
            alpha *= ease((t - c["appear_at"]) / 0.4)
        sp = draw_char(c["who"], st["pose"], st["expr"], s, blink(fi, k) and st["expr"] not in ("sleep",),
                       st["look"], walkq, c.get("shadow", True))
        if c.get("ghost"):
            alpha *= c["ghost"]
        if c.get("vanish_at") is not None and t > c["vanish_at"]:
            sp = dissolve(sp, clamp((t - c["vanish_at"]) / 1.0), fi + k, strip=12)
            if sp is None:
                return
        if c.get("glitch_at") is not None and t > c["glitch_at"]:
            amt = 0.15 + 0.45 * abs(math.sin((t - c["glitch_at"]) * 7))
            if fi % 7 in (0, 1):
                amt = min(0.9, amt + 0.3)
            sp = dissolve(sp, amt, fi + k, strip=12)
            if sp is None:
                return
            alpha *= 1 - 0.3 * amt
        place(img, sp, x, y, s, alpha)
        if c.get("label"):
            lab = self.layer(("lab", k), lambda: glow_text(c["label"], anton(c.get("label_size", 84)),
                                                            col(c.get("label_color", "cyan")), 16))
            la = alpha if c.get("label_at") is None else ease((t - when(c["label_at"], self.start)) / 0.3) * alpha
            if la > 0:
                paste_center(img, lab, x, c.get("label_y", y - 930 * s - 50), la)

    def draw_prop(self, img, p, lt, t, fi, k):
        if t < p["t"]:
            return
        if p.get("until") is not None and t > p["until"]:
            return
        u = ease((t - p["t"]) / 0.25)
        kind, x, y = p["kind"], p.get("x", 540), p.get("y", 700)
        if kind == "label":
            L = self.layer(("p", k), lambda: glow_text(p["text"], anton(p.get("size", 90)), col(p.get("color", "white")), 16))
            paste_center(img, L, x, y - (1 - u) * 16, u)
        elif kind == "text":
            L = self.layer(("p", k), lambda: text_layer(p["text"], mont(p.get("size", 38), 800), col(p.get("color", "white")), stroke=4))
            paste_center(img, L, x, y, u)
        elif kind == "pill":
            def mk():
                f = mont(p.get("size", 42), 850)
                tw = int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(p["text"], font=f))
                b = Image.new("RGBA", (tw + 80, 96), (0, 0, 0, 0))
                bd = ImageDraw.Draw(b)
                bd.rounded_rectangle((0, 0, tw + 80, 96), 48, fill=col(p.get("color", "red")))
                bd.text(((tw + 80) / 2, 50), p["text"], font=f, fill=WHITE, anchor="mm")
                return b
            paste_center(img, self.layer(("p", k), mk), x, y + (1 - u) * 30, u)
        elif kind == "big":
            L = self.layer(("p", k), lambda: glow_text(p["text"], anton(p.get("size", 170)), col(p.get("color", "red")), 20))
            sc = 1.5 - 0.5 * ease((t - p["t"]) / 0.15)
            paste_center(img, L.resize((int(L.width * sc), int(L.height * sc))), x, y, u)
        elif kind in ("question", "exclaim"):
            def mk():
                b = Image.new("RGBA", (110, 130), (0, 0, 0, 0))
                bd = ImageDraw.Draw(b)
                bd.ellipse((5, 5, 105, 105), fill=WHITE)
                bd.polygon([(40, 95), (70, 95), (50, 125)], fill=WHITE)
                bd.text((55, 56), "?" if kind == "question" else "!", font=anton(70), fill=(20, 20, 26), anchor="mm")
                return b
            paste_center(img, self.layer(("p", k), mk), x, y - (1 - u) * 30, u)
        elif kind == "clock":
            L = self.layer(("p", k), lambda: E3.clock_txt(p.get("text", "7:14")))
            ring = p.get("ring_at")
            dx = int(math.sin(lt * 55) * 8) if ring is not None and t >= ring else 0
            img.alpha_composite(with_alpha(L, u), (int(x - 130 + dx), int(y - 95)))
            if ring is not None and t >= ring:
                R2.ring_arcs(img, x + dx, y, ring, t, 120, col(p.get("color", "red")))
        elif kind == "note":
            w, h = p.get("w", 560), p.get("h", 120 + 80 * len(p["lines"]))
            n = Image.new("RGBA", (w, h), (250, 246, 232, 255))
            d = ImageDraw.Draw(n)
            for yy in range(90, h, 80):
                d.line((20, yy, w - 20, yy), fill=(200, 214, 236), width=3)
            total = sum(len(l) for l in p["lines"])
            wa = p.get("write_at", p["t"] + 0.3)
            shown = int(total * clamp((t - wa) / max(0.5, total / 16)))
            yy = 78
            for i, ln in enumerate(p["lines"]):
                kk = max(0, min(len(ln), shown))
                red = p.get("red_last") and i == len(p["lines"]) - 1
                d.text((30, yy), ln[:kk], font=E2.caveat(p.get("size", 62)), fill=(190, 30, 30) if red else E2.INK, anchor="ls")
                if p.get("strike") and not red and kk == len(ln) and ln:
                    tw = d.textlength(ln, font=E2.caveat(p.get("size", 62)))
                    d.line((22, yy - p.get("size", 62) * 0.28, 38 + tw, yy - p.get("size", 62) * 0.22), fill=E2.INK, width=6)
                shown -= len(ln)
                yy += 80
            n = n.rotate(p.get("rot", 3), expand=True, resample=Image.BICUBIC)
            paste_center(img, n, x, y + (1 - u) * 40, u)
        elif kind == "envelope":
            L = self.layer(("p", k), lambda: E2.envelope(int(600 * p.get("s", 0.8)), int(380 * p.get("s", 0.8)),
                                                         name=bool(p.get("name", True)), opened=p.get("opened", False)))
            paste_center(img, L, x, y, u)
        elif kind == "key":
            L = self.layer(("p", k), E2.key_sprite)
            paste_center(img, L.rotate(math.sin(lt * 2) * 6, expand=True, resample=Image.BICUBIC), x, y, u)
        elif kind == "stamp":
            def mk():
                st = Image.new("RGBA", (620, 220), (0, 0, 0, 0))
                sd = ImageDraw.Draw(st)
                c = col(p.get("color", "red"))
                sd.rounded_rectangle((10, 10, 610, 210), 24, outline=c, width=14)
                f = anton(140)
                while sd.textlength(p["text"], font=f) > 560 and f.size > 60:
                    f = anton(f.size - 10)
                sd.text((310, 112), p["text"], font=f, fill=c, anchor="mm")
                return st.rotate(12, expand=True, resample=Image.BICUBIC).resize((int(640 * 0.75), int(330 * 0.75)))
            L = self.layer(("p", k), mk)
            sc = 1.6 - 0.6 * ease((t - p["t"]) / 0.15)
            paste_center(img, L.resize((int(L.width * sc), int(L.height * sc))), x, y, u)
        elif kind == "phone":
            def mk():
                ph = Image.new("RGBA", (400, 680), (0, 0, 0, 0))
                d = ImageDraw.Draw(ph)
                d.rounded_rectangle((0, 0, 400, 680), 56, fill=(12, 12, 14), outline=(70, 72, 80), width=7)
                d.rounded_rectangle((20, 24, 380, 656), 40, fill=(14, 22, 30))
                d.text((200, 110), p.get("title", ""), font=mont(36, 800), fill=WHITE, anchor="mm")
                yy = 200
                for ln in p.get("lines", []):
                    d.text((200, yy), ln, font=mont(28, 700), fill=col(p.get("color", "white")), anchor="mm")
                    yy += 50
                return ph
            paste_center(img, self.layer(("p", k), mk), x, y, u)
        elif kind == "zzz":
            z = self.layer(("z",), lambda: text_layer("Z", anton(80), (190, 200, 230)))
            for kk in range(3):
                ph = (lt * 0.45 + kk / 3) % 1
                s = 0.5 + ph * 0.8
                zz = z.resize((int(z.width * s), int(z.height * s)))
                paste_center(img, zz, x + ph * 120, y - ph * 260, math.sin(ph * math.pi) * 0.9 * u)
        elif kind == "flash":
            a = 1 - clamp((t - p["t"]) / 0.4)
            if a > 0:
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * a))))
        elif kind == "loop":
            E2.loop_ring(img, x, y, p.get("r", 360), (lt * p.get("speed", 40)) % 360, col(p.get("color", "cyan")), 18, u)
        elif kind == "mirror":
            # standing mirror; "reflect": [{who, dx, s, pose, expr, look, ghost, vanish_at, glitch_at}]
            mw, mh = int(p.get("w", 340)), int(p.get("h", 760))

            def mk_glass():
                g = Image.new("RGBA", (mw, mh), (0, 0, 0, 255))
                gd = ImageDraw.Draw(g)
                for yy in range(mh):
                    v = yy / max(1, mh - 1)
                    gd.line((0, yy, mw, yy), fill=(int(176 - 50 * v), int(194 - 52 * v), int(208 - 48 * v), 255))
                return g

            def mk_frame():
                fr = Image.new("RGBA", (mw + 48, mh + 48), (0, 0, 0, 0))
                fd = ImageDraw.Draw(fr)
                fd.rounded_rectangle((0, 0, mw + 47, mh + 47), 30, fill=(122, 92, 60, 255), outline=(40, 28, 18, 255), width=6)
                fd.rounded_rectangle((14, 14, mw + 33, mh + 33), 20, fill=(70, 50, 32, 255))
                m = Image.new("L", (mw, mh), 0)
                ImageDraw.Draw(m).rounded_rectangle((0, 0, mw - 1, mh - 1), 16, fill=255)
                shine = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
                sd = ImageDraw.Draw(shine)
                sd.polygon([(int(mw * 0.12), 0), (int(mw * 0.32), 0), (int(mw * -0.1), int(mh * 0.45)), (int(mw * -0.3), int(mh * 0.45))],
                           fill=(255, 255, 255, 46))
                sd.polygon([(int(mw * 0.95), int(mh * 0.5)), (int(mw * 1.05), int(mh * 0.5)), (int(mw * 0.6), mh), (int(mw * 0.5), mh)],
                           fill=(255, 255, 255, 30))
                return fr, m, shine

            glass0 = self.layer(("mg", k), mk_glass)
            fr, mask, shine = self.layer(("mf", k), mk_frame)
            glass = glass0.copy()
            for j, r in enumerate(p.get("reflect", [])):
                rs = r.get("s", 0.55)
                sp = draw_char(r["who"], r.get("pose", "stand"), r.get("expr", "neutral"), rs,
                               blink(fi, k + j), r.get("look", 0), -1, False)
                ra = r.get("ghost", 0.85)
                va = when(r.get("vanish_at"), self.start)
                if va is not None and t > va:
                    sp = dissolve(sp, clamp((t - va) / 1.2), fi + k + j, strip=10)
                    if sp is None:
                        continue
                ga = when(r.get("glitch_at"), self.start)
                if ga is not None and t > ga:
                    amt = 0.2 + 0.4 * abs(math.sin((t - ga) * 6))
                    sp = dissolve(sp, amt, fi + k + j, strip=10)
                    if sp is None:
                        continue
                place(glass, sp, mw / 2 + r.get("dx", 0), mh - r.get("foot", 26), rs, ra)
            glass.alpha_composite(Image.new("RGBA", (mw, mh), (190, 215, 235, 38)))
            glass.alpha_composite(shine)
            out = fr.copy()
            out.paste(glass, (24, 24), mask)
            paste_center(img, out, x, y, u)
        elif kind == "coat":
            # coat stand with Lucía's green coat hanging; x,y = centre; "s" scale; "sway": True moves it gently
            def mk():
                cw, ch = 420, 900
                b = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                d = ImageDraw.Draw(b)
                wood, dark = (110, 78, 50, 255), (58, 40, 26, 255)
                d.rectangle((cw // 2 - 11, 40, cw // 2 + 11, ch - 40), fill=wood, outline=dark, width=3)
                d.ellipse((cw // 2 - 120, ch - 60, cw // 2 + 120, ch - 20), fill=wood, outline=dark, width=4)
                for sx in (-1, 1):
                    d.line((cw // 2, 70, cw // 2 + sx * 70, 30), fill=dark, width=10)
                d.ellipse((cw // 2 - 20, 22, cw // 2 + 20, 62), fill=wood, outline=dark, width=3)
                g = tuple(STYLES["lucia"]["top"]) + (255,)
                gd = tuple(int(v * 0.62) for v in STYLES["lucia"]["top"]) + (255,)
                cx, top = cw // 2, 92
                d.polygon([(cx - 70, top + 30), (cx + 70, top + 30), (cx + 150, top + 560), (cx - 150, top + 560)],
                          fill=g, outline=gd)
                for sx in (-1, 1):
                    d.polygon([(cx + sx * 70, top + 30), (cx + sx * 118, top + 60), (cx + sx * 160, top + 440),
                               (cx + sx * 112, top + 450), (cx + sx * 86, top + 150)], fill=g, outline=gd)
                    d.polygon([(cx + sx * 6, top + 18), (cx + sx * 64, top + 26), (cx + sx * 40, top + 190)],
                              fill=gd)
                d.line((cx, top + 60, cx, top + 560), fill=gd, width=5)
                d.rectangle((cx - 132, top + 300, cx + 132, top + 330), fill=gd)
                for yy in (top + 140, top + 230, top + 400, top + 480):
                    d.ellipse((cx + 14, yy - 10, cx + 34, yy + 10), fill=(236, 214, 150, 255))
                d.rectangle((cx - 120, top + 380, cx - 50, top + 395), fill=gd)
                return b
            L = self.layer(("p", k), mk)
            sc = p.get("s", 1.0)
            if sc != 1.0:
                L = L.resize((int(L.width * sc), int(L.height * sc)))
            if p.get("sway"):
                L = L.rotate(math.sin(lt * 1.6) * 1.5, center=(L.width / 2, 0), resample=Image.BICUBIC)
            paste_center(img, L, x, y, u)
        elif kind == "idcard":
            # work ID card on a lanyard; "name" fades out from "erase_at" (absolute ref); "blank": True = no name,
            # no photo from the start; "s" scale; "header" text on the blue band
            cw, ch = 560, 360

            def mk(with_name, with_photo):
                b = Image.new("RGBA", (cw, ch + 150), (0, 0, 0, 0))
                d = ImageDraw.Draw(b)
                d.line((cw // 2 - 60, 0, cw // 2, 150), fill=(40, 90, 170, 255), width=14)
                d.line((cw // 2 + 60, 0, cw // 2, 150), fill=(40, 90, 170, 255), width=14)
                d.rounded_rectangle((cw // 2 - 34, 130, cw // 2 + 34, 170), 8, fill=(160, 165, 175, 255))
                d.rounded_rectangle((0, 150, cw, 150 + ch), 30, fill=(246, 246, 242, 255), outline=(60, 64, 72, 255), width=6)
                d.rounded_rectangle((0, 150, cw, 240), 30, fill=(40, 90, 170, 255))
                d.rectangle((3, 210, cw - 3, 240), fill=(40, 90, 170, 255))
                d.text((cw // 2, 196), p.get("header", "ACCESO PERSONAL"), font=mont(34, 850), fill=WHITE, anchor="mm")
                d.rounded_rectangle((34, 268, 194, 478), 14, fill=(214, 218, 226, 255), outline=(150, 156, 168, 255), width=4)
                if with_photo:
                    d.ellipse((84, 296, 144, 356), fill=(120, 128, 142, 255))
                    d.rounded_rectangle((60, 364, 168, 478), 40, fill=(52, 92, 170, 255))
                for yy in (400, 446):
                    d.line((226, yy, cw - 40, yy), fill=(200, 204, 212, 255), width=4)
                if with_name:
                    f = anton(p.get("size", 84))
                    d.text((226, 340), p.get("name", "DANIEL"), font=f, fill=(24, 26, 32, 255), anchor="lm")
                    d.text((228, 424), p.get("sub", ""), font=mont(28, 700), fill=(90, 96, 110, 255), anchor="lm")
                return b

            blank = bool(p.get("blank"))
            full = self.layer(("p", k, "full"), lambda: mk(not blank, not blank))
            empty = self.layer(("p", k, "empty"), lambda: mk(False, False))
            ea = when(p.get("erase_at"), self.start)
            a = clamp((t - ea) / p.get("erase_dur", 1.0)) if ea is not None else (1.0 if blank else 0.0)
            L = full.copy()
            if a > 0:
                L = Image.blend(full, empty, a) if a < 1 else empty.copy()
                if 0 < a < 1 and fi % 5 in (0, 1):
                    L = L.transform(L.size, Image.AFFINE, (1, 0, -10, 0, 1, 0))
            sc = p.get("s", 1.0)
            if sc != 1.0:
                L = L.resize((int(L.width * sc), int(L.height * sc)))
            L = L.rotate(math.sin(lt * 1.4) * 2.5 + p.get("rot", 0), center=(L.width / 2, 0), resample=Image.BICUBIC)
            paste_center(img, L, x, y, u)
        elif kind == "pocketwatch":
            # Marcos's grandfather's gold pocket watch, stopped at 7:14. x,y = centre of the dial; "s" scale;
            # "crack_at": moment the glass cracks (shake + cracks); "glow": colour of the halo
            pw = 460
            C = pw / 2

            def mk():
                q = 2
                b = Image.new("RGBA", (pw * q, (pw + 150) * q), (0, 0, 0, 0))
                d = ImageDraw.Draw(b)
                el = lambda cx, cy, r, **kw: d.ellipse(((cx - r) * q, (cy - r) * q, (cx + r) * q, (cy + r) * q), **kw)
                gold, dk, lt_ = (214, 168, 70, 255), (112, 76, 24, 255), (250, 222, 140, 255)
                cy = C + 150
                for j in range(5):
                    el(C + (j % 2) * 10 - 5, 14 + j * 21, 13, outline=gold, width=6 * q)
                el(C, 128, 34, outline=dk, width=14 * q)
                el(C, 128, 32, outline=gold, width=9 * q)
                d.rounded_rectangle(((C - 24) * q, 146 * q, (C + 24) * q, 186 * q), 8 * q, fill=gold, outline=dk, width=3 * q)
                el(C, cy, 206, fill=dk)
                el(C, cy, 201, fill=gold)
                el(C, cy, 184, fill=lt_)
                el(C, cy, 176, fill=dk)
                el(C, cy, 171, fill=(248, 240, 216, 255))
                for m in range(60):
                    a = math.radians(m * 6 - 90)
                    r0 = 146 if m % 5 == 0 else 158
                    d.line(((C + math.cos(a) * r0) * q, (cy + math.sin(a) * r0) * q, (C + math.cos(a) * 165) * q,
                            (cy + math.sin(a) * 165) * q), fill=(50, 38, 26, 255), width=(7 if m % 5 == 0 else 2) * q)
                for m, tx in ((0, "12"), (15, "3"), (30, "6"), (45, "9")):
                    a = math.radians(m * 6 - 90)
                    d.text(((C + math.cos(a) * 116) * q, (cy + math.sin(a) * 116) * q), tx, font=anton(46 * q),
                           fill=(50, 38, 26, 255), anchor="mm")
                for deg, ln, wd in (((7 + 14 / 60) * 30, 88, 15), (14 * 6, 134, 9)):
                    a = math.radians(deg - 90)
                    d.line(((C - math.cos(a) * 22) * q, (cy - math.sin(a) * 22) * q, (C + math.cos(a) * ln) * q,
                            (cy + math.sin(a) * ln) * q), fill=(24, 20, 18, 255), width=wd * q)
                el(C, cy, 13, fill=(170, 40, 34, 255))
                return b.resize((pw, pw + 150), Image.LANCZOS)

            def mk_cracks():
                b = Image.new("RGBA", (pw, pw + 150), (0, 0, 0, 0))
                d = ImageDraw.Draw(b)
                rng = random.Random(5)
                ox, oy = C + 34, C + 150 - 30
                for j in range(9):
                    a = j * 2 * math.pi / 9 + rng.uniform(-0.2, 0.2)
                    x0, y0 = ox, oy
                    for st in range(4):
                        a2 = a + rng.uniform(-0.45, 0.45)
                        x1, y1 = x0 + math.cos(a2) * 46, y0 + math.sin(a2) * 46
                        if math.hypot(x1 - C, y1 - C - 150) > 168:
                            break
                        d.line((x0, y0, x1, y1), fill=(20, 24, 34, 255), width=7)
                        d.line((x0 + 2, y0 + 2, x1 + 2, y1 + 2), fill=(255, 255, 255, 255), width=3)
                        x0, y0 = x1, y1
                return b

            def mk_glow():
                g = Image.new("L", (900, 900), 0)
                ImageDraw.Draw(g).ellipse((170, 170, 730, 730), fill=150)
                g = g.filter(ImageFilter.GaussianBlur(80))
                out = Image.new("RGBA", (900, 900), tuple(col(p.get("glow", "amber")))[:3] + (0,))
                out.putalpha(g)
                return out

            sc = p.get("s", 1.0)
            ca = when(p.get("crack_at"), self.start)
            body = self.layer(("p", k), mk)
            jx = 0
            if ca is not None and t >= ca:
                body = body.copy()
                body.alpha_composite(self.layer(("pc", k), mk_cracks))
                jx = math.sin(lt * 90) * 14 * (1 - clamp((t - ca) / 0.5))
            gl = self.layer(("pg", k), mk_glow)
            paste_center(img, gl.resize((int(900 * sc), int(900 * sc))), x, y, u * (0.75 + 0.25 * math.sin(lt * 3)))
            body = body.resize((int(pw * sc), int((pw + 150) * sc)), Image.LANCZOS)
            body = body.rotate(math.sin(lt * 1.8) * 4, center=(body.width / 2, 0), resample=Image.BICUBIC, expand=False)
            paste_center(img, body, x + jx, y - 75 * sc, u)
        elif kind == "notes_wall":
            notes = self.layer(("nw",), lambda: [(E3.note_sprite(random.Random(i * 7 + 3), p.get("date", "1 dic.")),
                                                  random.Random(i).uniform(40, 1040), random.Random(i + 99).uniform(420, 1140))
                                                 for i in range(p.get("n", 160))])
            for i, (sp, nx, ny) in enumerate(notes):
                at = p["t"] + (i / len(notes)) * p.get("dur", 1.5)
                if t > at:
                    paste_center(img, sp, nx, ny, ease((t - at) / 0.12))

    def frame(self, lt, t, fi):
        o = self.o
        img = self.bg.copy()
        if o.get("bulb"):
            E3.bulb(img, lt, x=o.get("bulb_x", 540))
        if o.get("dust"):
            E3.dust(img, lt)
        back = [p for p in self.props if p.get("layer") == "back"]
        front = [p for p in self.props if p.get("layer") != "back"]
        for k, p in enumerate(back):
            self.draw_prop(img, p, lt, t, fi, 100 + k)
        for k, c in enumerate(self.chars):
            self.draw_char(img, c, lt, t, fi, k)
        if self.blanket is not None:
            img.alpha_composite(self.blanket)
        if o.get("dim"):
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 20, int(255 * o["dim"]))))
        for k, p in enumerate(front):
            self.draw_prop(img, p, lt, t, fi, 200 + k)
        return img

# ======================================================================= followers -> memories


class MemoriesS(Scene):
    """Follower counter as story mechanic: every follower is one memory of Marcos."""
    def prepare(self):
        o = self.o
        self.count, self.goal = int(o.get("count", 0)), int(o.get("goal", 100))
        self.goal_t = when(o.get("goal_at"), self.start)
        bg = R.dark_bg()
        self.bg = radial(bg, (540, 760), 650, (24, 60, 90), 0.6).convert("RGBA")
        self.m = draw_char(o.get("who", "marcos"), "stand", "neutral", 0.8, False, 0)
        self.r1 = glow_text(o.get("rule1", "1 SEGUIDOR"), anton(86), WHITE, 14)
        self.r2 = glow_text(o.get("rule2", "= 1 RECUERDO"), anton(86), CYAN, 14)
        self.num = glow_text(f"{self.count}/{self.goal}", anton(120), YEL, 18)
        ic = Image.new("RGBA", (90, 110), (0, 0, 0, 0))
        d = ImageDraw.Draw(ic)
        d.ellipse((27, 6, 63, 42), fill=WHITE)
        d.rounded_rectangle((12, 48, 78, 100), 26, fill=WHITE)
        self.icon = ic
        self.plus = text_layer("+1", anton(40), YEL, stroke=4)
        fb = Image.new("RGBA", (300, 90), (0, 0, 0, 0))
        ImageDraw.Draw(fb).rounded_rectangle((0, 0, 300, 90), 20, fill=(254, 44, 85))
        ImageDraw.Draw(fb).text((150, 47), o.get("follow", "+ SEGUIR"), font=mont(40, 850), fill=WHITE, anchor="mm")
        self.fbtn = fb
        rng = random.Random(8)
        n = max(3, min(18, self.count))
        dur = self.end - self.start
        self.spots = []
        for k in range(n):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(330, 430)
            self.spots.append((540 + math.cos(a) * r * 0.95, 820 + math.sin(a) * r * 0.45, 0.4 + k * (dur * 0.45 / n)))

    def frame(self, lt, t, fi):
        img = self.bg.copy()
        ratio = clamp(self.count / max(1, self.goal))
        shown = sum(1 for _, _, at in self.spots if lt > at)
        alpha = 0.15 + 0.6 * ratio * (shown / max(1, len(self.spots)))
        if fi % 9 == 0:
            alpha *= 0.5
        place(img, self.m, 540, YF - 40, 0.8, alpha)
        for x, y, at in self.spots:
            if lt > at:
                paste_center(img, self.icon, x, y, ease((lt - at) / 0.2))
                if lt - at < 0.8:
                    paste_center(img, self.plus, x + 40, y - 50 - (lt - at) * 40, 1 - (lt - at) / 0.8)
        paste_center(img, self.r1, 540, 420, ease(lt / 0.3))
        paste_center(img, self.r2, 540, 515, ease((lt - 0.3) / 0.3))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((150, 1080, 930, 1120), 20, fill=(40, 46, 60))
        fill = max(0.02, ratio * ease(lt / 2.0))
        if self.goal_t is not None and t > self.goal_t:
            fill = fill + (1 - fill) * 0.15 * abs(math.sin((t - self.goal_t) * 4))
        d.rounded_rectangle((150, 1080, 150 + 780 * fill, 1120), 20, fill=YEL)
        paste_center(img, self.num, 780, 1000, ease((lt - 0.6) / 0.3))
        sc = 1 + 0.06 * abs(math.sin(lt * 4))
        fb = self.fbtn.resize((int(300 * sc), int(90 * sc)))
        paste_center(img, fb, 280, 1000, ease((lt - 0.8) / 0.3))
        return img

# ======================================================================= ready-made scenes (episodes 1-3)


class WakeN(R2.Bed):
    def __init__(self, s, e, badge_t, badge):
        super().__init__(s, e, "again", ring_at=s + 0.05)
        self.badge_t, self.badge = badge_t, badge

    def prepare(self):
        super().prepare()
        self.bl = glow_text(self.badge, anton(170), RED, 20)

    def frame(self, lt, t, fi):
        img = super().frame(lt, t, fi)
        if self.badge_t is not None and t > self.badge_t:
            u = ease((t - self.badge_t) / 0.15)
            sc = 1.5 - 0.5 * u
            paste_center(img, self.bl.resize((int(self.bl.width * sc), int(self.bl.height * sc))), 820, 560, u)
        return img


class RecapS(R2.Hook):
    """Daniel + Marcos waving; Marcos vanishes; optionally Lucia appears (or a '?')."""
    def __init__(self, s, e, vanish, lucia=None, name="MARCOS"):
        dur = e - s
        super().__init__(s, e, tend=-2, x2=99, slide=-5, marcos=0.0, wave_end=min(1.6, vanish * 0.8),
                         diss=vanish, diss_dur=0.9, surp=vanish + 0.1 if lucia is None else 99,
                         q=vanish + 1.0 if lucia is None else 99)
        self.lucia, self.mname = lucia, name

    def prepare(self):
        super().prepare()
        self.name = glow_text(self.mname, anton(90), CYAN, 16)
        self.lname = glow_text(E3.L["lucia"], anton(90), AMBER, 16)
        self.lsub = text_layer(E3.L["remembers"], mont(34, 800), WHITE, stroke=4)

    def frame(self, lt, t, fi):
        img = super().frame(lt, t, fi)
        a = ease(lt / 0.3) * (1 - clamp((lt - self.h["diss"]) / 0.6))
        if a > 0:
            paste_center(img, self.name, 760, 470, a)
        if self.lucia is not None and lt > self.lucia:
            a = ease((lt - self.lucia) / 0.4)
            place(img, draw_char("lucia", "stand", "sad", 0.8, blink(fi, 2), -1), 760, YF, 0.8, a)
            paste_center(img, self.lname, 760, 450, a)
            paste_center(img, self.lsub, 760, 525, ease((lt - self.lucia - 0.3) / 0.3))
        return img


class Wrap(Scene):
    """Wraps a scene: per-scene text overrides and, for ready-made scenes, a time warp so that
    their built-in moments (ref events) land on the spec's events."""
    def __init__(self, s, e, inner, text=None, anchors=None):
        super().__init__(s, e)
        self.inner, self.text, self.anchors = inner, text or {}, anchors

    def prepare(self):
        apply_texts(self.text)
        self.inner.prepare()

    def frame(self, lt, t, fi):
        apply_texts(self.text)
        if self.anchors:
            x = lt
            for (a0, b0), (a1, b1) in zip(self.anchors, self.anchors[1:]):
                if x <= a1:
                    r = b0 + (b1 - b0) * (x - a0) / max(1e-6, a1 - a0)
                    break
            else:
                r = self.anchors[-1][1]
            return self.inner.frame(r, r, fi)
        return self.inner.frame(lt, t, fi)


class WrapFlat(Wrap):
    pass


# type -> (class, reference duration, {event: reference time}) for time-warped ready-made scenes
WARPED = {
    "loop": (E2.LoopS, 7.38, dict(sleep_at=2.6, spin_at=3.94, vanish_at=5.65)),
    "voted": (E2.VotedS, 3.9, dict(check_at=1.0, sub_at=1.76)),
    "door": (E2.DoorS, 5.95, dict(knock_at=1.15, open_at=2.3)),
    "lucia_phone": (E2.LuciaPhoneS, 6.23, dict(count_at=2.19, dead_at=4.46)),
    "mother": (E2.MotherS, 2.3, {}),
    "photo": (E2.PhotoS, 3.8, dict(vanish_at=1.3, tag_at=2.4)),
    "envelope": (E2.EnvelopeS, 7.32, dict(out_at=1.89, name_at=4.11, hand_at=5.67)),
    "keynote": (E2.KeyNoteS, 5.85, dict(note_at=1.69, line1_at=2.93, line2_at=4.42)),
    "threat": (E2.ThreatS, 3.85, dict(glitch_at=1.87, next_at=2.9)),
    "flat": (E3.FlatS, 3.98, {}),
    "closed_room": (E3.ClosedRoomS, 2.07, {}),
    "notes": (E3.NotesS, 6.34, dict(big_at=2.39)),
    "tally": (E3.TallyS, 3.13, {}),
    "last_note": (E3.LastNoteS, 5.46, dict(write_at=1.7)),
    "sleep": (E3.SleepS, 3.18, dict(sink_at=1.5, next_at=2.3)),
    "office_meet": (R2.OfficeMeet, 6.97, {}),
}
FLAT = {"voted", "lucia_phone", "choice", "phone_chat", "memories"}


def make_scene(o, s, e):
    typ = o["type"]
    rel = lambda k, d=None: (when(o[k], s) - s) if o.get(k) is not None else d
    ab = lambda k: when(o[k], s) if o.get(k) is not None else None
    if typ in WARPED:
        cls, ref, evs = WARPED[typ]
        inner = cls(0.0, ref)
        anchors = [(0.0, 0.0)]
        for k, rv in sorted(evs.items(), key=lambda kv: kv[1]):
            if o.get(k) is not None:
                a = when(o[k], s) - s
                if a > anchors[-1][0] + 0.05 and rv > anchors[-1][1]:
                    anchors.append((a, rv))
        if e - s > anchors[-1][0] + 0.05:
            anchors.append((e - s, ref))
        else:
            anchors[-1] = (e - s, ref)
        return inner, anchors
    if typ == "beat":
        sc = BeatS(s, e); sc.o = o; return sc, None
    if typ == "memories":
        sc = MemoriesS(s, e); sc.o = o; return sc, None
    if typ == "wake":
        return WakeN(s, e, ab("badge_at"), o.get("badge", "× 2")), None
    if typ == "hook":
        x2, m, v = rel("x2_at", 1.5), rel("marcos_at", 3.4), rel("vanish_at", 4.9)
        return R2.Hook(s, e, x2=x2, tend=m - 0.35, slide=m - 0.15, marcos=m, wave_end=m + 1.0, diss=v,
                       diss_dur=1.1, surp=v + 0.05, q=v + 1.15), None
    if typ == "recap":
        return RecapS(s, e, rel("vanish_at", 1.4), rel("lucia_at")), None
    if typ in ("alarm", "night", "again"):
        return R2.Bed(s, e, typ, ring_at=ab("ring_at")), None
    if typ == "kitchen":
        return R2.Kitchen(s, e, again=o.get("again", False), grim=rel("grim_at", 0.75)), None
    if typ == "metro":
        return R2.Metro(s, e, again=o.get("again", False)), None
    if typ == "calendar":
        return R2.CalendarS(s, e, st_t=rel("stamp_at", 2.27)), None
    if typ == "radio":
        return R2.RadioS(s, e, badge_t=rel("badge_at", 1.98)), None
    if typ == "empty_desk":
        items = o.get("items_at", [])
        times = tuple((when(x, s) - s) for x in items) if len(items) == 4 else (2.44, 3.56, 4.69, 5.35)
        return R2.EmptyDeskS(s, e, times=times, head_t=rel("head_at", 4.8), surp_t=rel("surp_at", 2.3)), None
    if typ == "nobody":
        return R2.NobodyS(s, e, nb_t=rel("nb_at", 2.47)), None
    if typ == "phone_chat":
        return R2.PhoneS(s, e, gone=rel("gone_at", 4.1), empty_t=rel("empty_at", 4.86)), None
    if typ == "lucia_frame":
        return R2.LuciaS(s, e, bub=rel("bub_at", 2.4), fr=rel("frame_at", 3.0), sub_t=rel("sub_at", 3.75),
                         name_t=rel("name_at", 4.65)), None
    if typ == "choice":
        return R2.ChoiceS(s, e, b_t=rel("b_at", 2.3), vote_t=rel("vote_at", 5.73), tom_t=rel("tom_at", 999),
                          worry_t=rel("worry_at", 5.0)), None
    raise SystemExit(f"unknown scene type {typ}")


def build_scenes():
    scs = SPEC["scenes"]
    times = []
    for i, s in enumerate(scs):
        if i == 0:
            times.append(0.0)
        else:
            a = s["at"]
            times.append(round((PH[a - 1][1] + PH[a][0]) / 2 * FPS) / FPS)
    times.append(math.ceil(DUR * FPS) / FPS)
    out = []
    for i, o in enumerate(scs):
        s, e = times[i], times[i + 1]
        inner, anchors = make_scene(o, s, e)
        cls = WrapFlat if o["type"] in FLAT else Wrap
        out.append(cls(s, e, inner, o.get("text"), anchors))
    return out


def wire():
    global PH, WORDS, DUR
    tm = json.load(open(TIMING, encoding="utf-8"))
    PH, WORDS = tm["phrases"], tm["words"]
    DUR = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                         "csv=p=0", AUDIO]).strip())
    R.DUR = DUR
    apply_texts(SPEC.get("texts"))
    setup_text()
    scenes = build_scenes()
    R.SCENES = scenes
    R.NOZOOM = (WrapFlat,)
    return scenes


def stills(scenes):
    shots = []
    for i, sc in enumerate(scenes):
        sc.prepare()
        for frac in (0.35, 0.9):
            fi = int((sc.start + (sc.end - sc.start) * frac) * FPS)
            p = f"{OUTD}/still_{i:02d}_{int(frac * 100)}.jpg"
            R.render_frame(i, fi).save(p, quality=88)
            shots.append(p)
    cols, w = 6, 300
    h = w * 16 // 9
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (17, 17, 17))
    for k, p in enumerate(shots):
        sheet.paste(Image.open(p).resize((w, h), Image.LANCZOS), ((k % cols) * w, (k // cols) * h))
    sheet.save(f"{OUTD}/review.jpg", quality=88)
    print(f"{OUTD}/review.jpg")


def opening(scenes):
    sys.path.insert(0, os.path.join(HERE, "..", "tools"))
    import check_opening as CO
    return CO.run_opening(EP_DIR, LANG, scenes, R.render_frame, DUR, FPS)


_SCN = None
def _opening_child():
    return bool(opening(_SCN))


def render_all(scenes):
    from multiprocessing import Pool
    global _SCN
    _SCN = scenes
    # la comprobación del arranque renderiza fotogramas 3D: se hace en un proceso aparte para que este proceso no abra
    # OpenGL antes de repartir el render (un contexto EGL heredado por fork se bloquea)
    with Pool(1) as p0:
        bad = p0.apply(_opening_child)
    if bad:
        print("El arranque (texto o imagen) se parece a uno anterior: cámbialo antes de renderizar.")
        sys.exit(1)
    for f in os.listdir(OUTD):
        if f.startswith("scene_") and f.endswith(".mp4"):
            os.remove(os.path.join(OUTD, f))
    with Pool(int(os.environ.get("AOB_PROCS", "2"))) as pool:
        for f in pool.imap_unordered(R.render_scene, range(len(scenes))):
            print("done", f, flush=True)
    names = sorted(f for f in os.listdir(OUTD) if f.startswith("scene_") and f.endswith(".mp4") and ".tmp" not in f)
    assert len(names) == len(scenes), names
    with open(os.path.join(OUTD, "list.txt"), "w") as fh:
        for n in names:
            fh.write(f"file '{n}'\n")
    vo = os.path.join(OUTD, "video_only.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                           os.path.join(OUTD, "list.txt"), "-c", "copy", vo])
    tmp = OUT_MP4[:-4] + ".tmp.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", AUDIO, "-map", "0:v", "-map", "1:a",
                           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-t", f"{DUR:.3f}",
                           "-movflags", "+faststart", tmp])
    os.replace(tmp, OUT_MP4)
    check(OUT_MP4)


def check(path):
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                               "stream=codec_name,pix_fmt,width,height,r_frame_rate:format=duration,size",
                                               "-of", "json", path]))
    v = [s for s in info["streams"] if s["codec_name"] == "h264"][0]
    a = [s for s in info["streams"] if s["codec_name"] == "aac"]
    size_mb = int(info["format"]["size"]) / 1e6
    dur = float(info["format"]["duration"])
    ok = (v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"]) == (1080, 1920, "yuv420p", "30/1") and a \
        and size_mb < 50 and abs(dur - DUR) < 0.1 and dur >= 61
    print(json.dumps(dict(file=path, ok=bool(ok), size_mb=round(size_mb, 1), duration=dur, audio_duration=DUR,
                          note="" if dur >= 61 else "under 61 s: lengthen the script")))
    if not ok:
        sys.exit(2)


if __name__ == "__main__":
    if MODE == "voice":
        sys.path.insert(0, os.path.join(HERE, "..", "tools"))
        import check_opening as CO
        CO.gate_voice(EP_DIR, LANG)
        make_voice()
    else:
        scenes = wire()
        if MODE == "stills":
            stills(scenes)
            opening(scenes)
        elif MODE == "opening":
            sys.exit(1 if opening(scenes) else 0)
        elif MODE == "render":
            render_all(scenes)
        elif MODE == "check":
            check(OUT_MP4)
