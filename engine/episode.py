"""Tunealo / Junker - generic daily episode, built on the "A o B" engine (render.py + chars.py).

usage:
  python3 engine/episode.py EP_DIR LANG voice          # Kokoro narration -> audio_LANG.mp3 + timing_LANG.json
  python3 engine/episode.py EP_DIR LANG stills         # contact sheet for review -> EP_DIR/out_LANG/review.jpg
  python3 engine/episode.py EP_DIR LANG render         # all scenes + final mp4 + ffprobe check
EP_DIR/spec_LANG.json is written by tools/prepare_day.py (car, options, winner, hud) and completed
by the writer (phrases + scenes). See README.md for the spec format.
"""
import json, math, os, re, subprocess, sys
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
EP_DIR, LANG, MODE = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
os.environ["AOB_OUT"] = os.path.join(EP_DIR, f"out_{LANG}")
os.makedirs(os.environ["AOB_OUT"], exist_ok=True)

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import render as R
from render import (W, H, FPS, anton, mont, AMBER, YEL, WHITE, clamp, ease, gradient, radial,
                    text_layer, glow_text, paste_center, Scene)
from chars import draw_char, place
import car as C

SPEC = json.load(open(os.path.join(EP_DIR, f"spec_{LANG}.json"), encoding="utf-8"))
BLUE, INK, PINK = (64, 140, 255), (32, 56, 138), (254, 44, 85)
GREEN = (46, 204, 113)
AUDIO = os.path.join(EP_DIR, f"audio_{LANG}.mp3")
TIMING = os.path.join(EP_DIR, f"timing_{LANG}.json")
OUT_MP4 = os.path.join(EP_DIR, SPEC["output_name"])


@lru_cache(maxsize=8)
def caveat(size):
    return ImageFont.truetype(os.path.join(HERE, "fonts", "Caveat.ttf"), size)


def blink(fi, k=0):
    return (fi + k * 37) % 89 < 3

# ======================================================================= voice


def make_voice():
    import soundfile as sf
    from kokoro_onnx import Kokoro
    model_dir = os.environ.get("KOKORO_DIR", os.path.join(HERE, "..", "models"))
    k = Kokoro(os.path.join(model_dir, "kokoro-v1.0.onnx"), os.path.join(model_dir, "voices-v1.0.bin"))
    SR = 24000
    out, ph, words, t = [], [], [], 0.0
    lines = SPEC["phrases"]
    for i, line in enumerate(lines):
        say = re.sub(r"\b([A-ZÁÉÍÓÚÑ]{2,})\b", lambda m: m.group(1).lower(), line)
        a, sr = k.create(say, voice=SPEC["voice"], speed=SPEC.get("speed", 1.0), lang=SPEC["kokoro_lang"])
        idx = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, idx[0] - 240): idx[-1] + 480] if len(idx) else a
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
        gap = 0.55 if line.rstrip().endswith(("…", ".", "?", ":", "!")) else 0.3
        if i < len(lines) - 1:
            out.append(np.zeros(int(gap * SR), dtype=a.dtype))
            t += gap
    out.append(np.zeros(int(0.4 * SR), dtype=out[0].dtype))
    audio = np.concatenate(out)
    wav = AUDIO[:-4] + ".wav"
    sf.write(wav, audio, SR)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "44100", "-b:a", "192k", AUDIO])
    os.remove(wav)
    # check: every phrase boundary must be a real pause (engine workflow: silencedetect)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", AUDIO, "-af", "silencedetect=noise=-35dB:d=0.22",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    sil = [float(x) for x in re.findall(r"silence_(?:start|end): ([0-9.]+)", log)]
    pairs = list(zip(sil[0::2], sil[1::2]))
    miss = [i for i in range(1, len(ph)) if not any(abs(s - ph[i - 1][1]) < 0.3 and abs(e - ph[i][0]) < 0.3 for s, e in pairs)]
    json.dump(dict(phrases=ph, words=words, duration=round(len(audio) / SR, 3), boundaries_without_pause=miss),
              open(TIMING, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"voice: {AUDIO} {len(audio) / SR:.2f}s, {len(ph)} phrases, boundaries without pause: {miss}")

# ======================================================================= timing helpers


def load_timing():
    tm = json.load(open(TIMING, encoding="utf-8"))
    return tm["phrases"], tm["words"]


PH, WORDS, DUR = None, None, None


def T(at, word=None):
    """Time of phrase `at` (index), optionally of its `word`-th word."""
    p = max(0, min(at, len(PH) - 1))
    if word is None:
        return PH[p][0]
    toks = PH[p][2].split()
    if isinstance(word, str):
        key = re.sub(r"[^\w]", "", word).lower()
        hits = [i for i, w in enumerate(toks) if re.sub(r"[^\w]", "", w).lower() == key]
        word = hits[0] if hits else 0
    base = sum(len(x[2].split()) for x in PH[:p])
    return WORDS[min(base + word, len(WORDS) - 1)][1]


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
    sub = text_layer(SPEC["hud"], mont(28, 700), AMBER, stroke=3)

    def draw_hud(img, t):
        paste_center(img, title, W / 2, 255)
        paste_center(img, sub, W / 2, 322)
    R.draw_hud = draw_hud

# ======================================================================= world + sets
BGX, BGW, FLOOR = -260, 1600, 1235
CARX, CARY, CARS = 560, 1240, 0.9
SS = 2


class WD:
    def __init__(self, w, h, ox=0, base=(0, 0, 0, 0)):
        self.ox = ox
        self.im = Image.new("RGBA", (w * SS, h * SS), base)
        self.d = ImageDraw.Draw(self.im)

    def P(self, x, y):
        return ((x - self.ox) * SS, y * SS)

    def B(self, b):
        x0, y0 = self.P(b[0], b[1]); x1, y1 = self.P(b[2], b[3])
        return (x0, y0, x1, y1)

    def _go(self, fill, fn):
        if len(fill) == 4 and fill[3] < 255:
            lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
            fn(ImageDraw.Draw(lay))
            self.im.alpha_composite(lay)
            self.d = ImageDraw.Draw(self.im)
        else:
            fn(self.d)

    def rect(self, b, fill):
        self._go(fill, lambda d: d.rectangle(self.B(b), fill=fill))

    def rr(self, b, r, fill):
        self._go(fill, lambda d: d.rounded_rectangle(self.B(b), r * SS, fill=fill))

    def ell(self, b, fill):
        self._go(fill, lambda d: d.ellipse(self.B(b), fill=fill))

    def poly(self, pts, fill):
        self._go(fill, lambda d: d.polygon([self.P(x, y) for x, y in pts], fill=fill))

    def line(self, pts, fill, width):
        self._go(fill, lambda d: d.line([self.P(x, y) for x, y in pts], fill=fill, width=width * SS, joint="curve"))

    def text(self, xy, txt, font, fill):
        self.d.text(self.P(*xy), txt, font=font, fill=fill, anchor="mm")

    def vgrad(self, y0, y1, top, bot, x0=None, x1=None):
        x0 = self.ox if x0 is None else x0
        x1 = self.ox + self.im.width / SS if x1 is None else x1
        for y in range(int(y0), int(y1), 8):
            k = (y - y0) / max(1, (y1 - y0))
            self.rect((x0, y, x1, y + 8), tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))


@lru_cache(maxsize=6)
def set_bg(kind, sign):
    s = WD(BGW, H, BGX)
    if kind == "workshop":
        top, bot = (40, 58, 80), (54, 80, 104)
        s.vgrad(0, FLOOR, top, bot)
        for row in range(FLOOR // 60):
            off = 60 if row % 2 else 0
            k = (row * 60 + 30) / FLOOR
            bc = tuple(int(top[i] * (1 - k) + bot[i] * k) + 9 for i in range(3))
            for col in range(-1, BGW // 120 + 2):
                x = BGX + col * 120 + off
                s.rr((x + 6, row * 60 + 6, x + 114, row * 60 + 54), 6, bc)
        s.rr((140, 560, 500, 660), 16, (242, 179, 61))
        s.text((320, 612), sign, anton(70), (27, 27, 36))
        px, py, pw, ph = BGX + 100, FLOOR - 560, 560, 300
        s.rr((px, py, px + pw, py + ph), 14, (185, 139, 88))
        for i in range(pw // 36):
            for j in range(ph // 36):
                cx, cy = px + 20 + i * 36, py + 20 + j * 36
                s.ell((cx - 3, cy - 3, cx + 3, cy + 3), (120, 88, 52))
        s.line([(px + 70, py + 60), (px + 70, py + 230)], (154, 163, 173), 18)
        s.ell((px + 48, py + 32, px + 92, py + 76), (154, 163, 173))
        s.line([(px + 150, py + 90), (px + 150, py + 245)], (138, 90, 43), 16)
        s.rr((px + 115, py + 60, px + 185, py + 94), 6, (94, 101, 110))
        s.line([(px + 230, py + 70), (px + 230, py + 170)], (192, 57, 43), 22)
        s.line([(px + 230, py + 170), (px + 230, py + 250)], (154, 163, 173), 8)
        s.rr((px + 300, py + 120, px + 420, py + 150), 8, (230, 120, 40))
        s.ell((px + 450, py + 70, px + 530, py + 150), (60, 64, 72))
        s.ell((px + 470, py + 90, px + 510, py + 130), (185, 139, 88))
        gx, gw, gy = 620, 640, FLOOR - 600
        s.rr((gx, gy, gx + gw, FLOOR), 6, (126, 140, 153))
        for k in range(1, 8):
            s.rect((gx + 8, gy + k * 75 - 3, gx + gw - 8, gy + k * 75 + 3), (95, 108, 120))
        lx = 540
        s.line([(lx, 0), (lx, 330)], (17, 17, 17), 5)
        s.poly([(lx - 60, 380), (lx - 30, 325), (lx + 30, 325), (lx + 60, 380)], (62, 74, 86))
        s.ell((lx - 22, 366, lx + 22, 396), (255, 240, 190))
        cone = Image.new("RGBA", s.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(cone).polygon([s.P(lx - 60, 380), s.P(lx + 60, 380), s.P(lx + 460, FLOOR + 200),
                                      s.P(lx - 460, FLOOR + 200)], fill=(255, 240, 180, 34))
        s.im.alpha_composite(cone.filter(ImageFilter.GaussianBlur(30)))
        s.d = ImageDraw.Draw(s.im)
        s.vgrad(FLOOR, H, (88, 94, 104), (52, 56, 64))
        s.rect((BGX, FLOOR - 3, BGX + BGW, FLOOR + 5), (40, 42, 48))
        for k in range(3):
            s.rr((1150, FLOOR - 62 - k * 56, 1310, FLOOR - 4 - k * 56), 26, (35, 37, 43))
            s.rr((1185, FLOOR - 46 - k * 56, 1275, FLOOR - 20 - k * 56), 12, (22, 22, 26))
    elif kind in ("street", "night"):
        night = kind == "night"
        s.vgrad(0, FLOOR, (24, 30, 64) if night else (120, 186, 236), (60, 50, 90) if night else (214, 232, 246))
        if not night:
            for (cx, cy, r) in ((1100, 420, 70),):
                s.ell((cx - r, cy - r, cx + r, cy + r), (255, 236, 160))
        else:
            for i in range(40):
                x, y = BGX + (i * 397) % BGW, 80 + (i * 131) % 600
                s.ell((x - 2, y - 2, x + 2, y + 2), (255, 255, 255))
        bcol = [(70, 82, 110), (92, 104, 132), (60, 70, 96)] if not night else [(30, 34, 54), (40, 44, 66), (24, 28, 44)]
        x = BGX
        i = 0
        while x < BGX + BGW:
            w = 160 + (i * 53) % 120
            h = 380 + (i * 97) % 420
            col = bcol[i % 3]
            s.rect((x, FLOOR - 40 - h, x + w - 8, FLOOR - 40), col)
            for wy in range(FLOOR - 40 - h + 30, FLOOR - 80, 70):
                for wx in range(int(x) + 20, int(x + w - 30), 50):
                    lit = ((wx + wy + i) % 3 == 0)
                    s.rect((wx, wy, wx + 26, wy + 36), (255, 220, 140) if (night and lit) else
                           ((190, 214, 236) if not night else (50, 56, 80)))
            x += w
            i += 1
        s.rect((BGX, FLOOR - 40, BGX + BGW, FLOOR + 10), (150, 150, 156) if not night else (70, 70, 80))
        s.vgrad(FLOOR + 10, H, (64, 66, 74) if not night else (34, 36, 44), (40, 42, 48) if not night else (18, 18, 24))
        for k in range(-1, BGW // 200 + 2):
            x0 = BGX + k * 200 + 40
            s.rect((x0, FLOOR + 170, x0 + 110, FLOOR + 186), (236, 236, 220))
    elif kind == "auction":
        s.vgrad(0, FLOOR, (70, 20, 30), (40, 10, 18))
        for k in range(-1, BGW // 90 + 2):
            x0 = BGX + k * 90
            s.rect((x0, 0, x0 + 44, FLOOR), (110, 26, 40))
        s.rr((100, 470, 980, 580), 18, (212, 175, 55))
        s.text((540, 527), "SUBASTA · AUCTION", anton(70), (40, 20, 10))
        s.vgrad(FLOOR, H, (120, 84, 50), (70, 48, 30))
        for lx in (220, 860):
            cone = Image.new("RGBA", s.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(cone).polygon([s.P(lx - 20, 0), s.P(lx + 20, 0), s.P(560 + 380, FLOOR + 120),
                                          s.P(560 - 380, FLOOR + 120)], fill=(255, 240, 200, 40))
            s.im.alpha_composite(cone.filter(ImageFilter.GaussianBlur(30)))
        s.d = ImageDraw.Draw(s.im)
        for k in range(14):
            x = BGX + 60 + k * 120
            s.ell((x - 34, FLOOR + 380, x + 34, FLOOR + 448), (24, 16, 18))
            s.rr((x - 54, FLOOR + 430, x + 54, FLOOR + 600), 40, (24, 16, 18))
    return s.im


class Cam:
    def __init__(self, fx=545, fy=990, z=1.08):
        self.fx, self.fy, self.z = fx, fy, z

    def pt(self, wx, wy):
        return 540 + (wx - self.fx) * self.z, 960 + (wy - self.fy) * self.z


def cam_lerp(a, b, k):
    k = ease(k) if 0 < k < 1 else clamp(k)
    return Cam(a.fx + (b.fx - a.fx) * k, a.fy + (b.fy - a.fy) * k, a.z + (b.z - a.z) * k)


def region_cam(name):
    cx, cy, hw = C.REGIONS.get(name, C.REGIONS["whole"])
    z = 1080 / (2 * hw * CARS * 1.12)
    return Cam(CARX + cx * CARS, CARY + cy * CARS, max(1.0, min(z, 2.6)))


CAMS = dict(wide=Cam(), left=Cam(330, 1000, 1.5), right=Cam(760, 1000, 1.4), push=Cam(560, 1010, 1.2))


def get_cam(name):
    return CAMS[name] if name in CAMS else region_cam(name)


def world(cam, t, fi, bg="workshop", car=None, chars=(), extra=None, dark=0.0, flies=False, car_alpha=1.0):
    if bg in ("workshop", "street", "night", "auction"):
        import rooms3d as RM        # escenarios 3D con luz real; la Cam 2D se traduce a una cámara 3D equivalente
        img = RM.world(bg, cam.fx, cam.fy, cam.z, SPEC.get("sign", "TALLER"))
    else:
        src = set_bg(bg, SPEC.get("sign", "TALLER"))
        x0 = (cam.fx - 540 / cam.z - BGX) * SS
        y0 = (cam.fy - 960 / cam.z) * SS
        img = src.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + W / cam.z * SS, y0 + H / cam.z * SS))
    if extra:
        extra(img, cam)
    if car is not None:
        gx, gy = cam.pt(CARX, CARY)
        sc = round(CARS * cam.z, 2)
        full = dict(C.BASE); full.update(car)
        if full["smoke"]:
            C.smoke(img, gx, gy, sc, t)
        C.place_car(img, full, gx, gy, sc, t)
    if flies:
        d = ImageDraw.Draw(img)
        for k in range(3):
            a = t * (2.5 + k) + k * 2
            x, y = cam.pt(560 + 160 * math.cos(a) + k * 40, 860 + 50 * math.sin(a * 1.7))
            r = 7 * cam.z
            d.ellipse((x - r, y - r, x + r, y + r), fill=(20, 20, 24))
    for ch in chars:
        sx, sy = cam.pt(ch.get("x", 170), FLOOR + 8)
        s2 = round(ch.get("s", 0.6) * cam.z, 2)
        place(img, draw_char(ch["who"], ch.get("pose", "stand"), ch.get("expr", "neutral"), s2, blink(fi, len(ch["who"])),
                             ch.get("look", 0), ch.get("walkq", -1)), sx, sy, s2)
    if dark:
        img.alpha_composite(Image.new("RGBA", (W, H), (4, 6, 14, int(255 * dark))))
    return img

# ======================================================================= props


def pill(txt, font, fg, bg, pad=(34, 16)):
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), txt, font=font)
    w, h = bb[2] - bb[0] + pad[0] * 2, bb[3] - bb[1] + pad[1] * 2
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((20, 26, 20 + w, 26 + h), 24, fill=(0, 0, 0, 90))
    dd.rounded_rectangle((20, 20, 20 + w, 20 + h), 24, fill=bg)
    dd.text((20 + pad[0] - bb[0], 20 + pad[1] - bb[1]), txt, font=font, fill=fg)
    return im


def fit_font(txt, maxw, start, fn=anton, minsize=34):
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    s = start
    while s > minsize and d.textlength(txt, font=fn(s)) > maxw:
        s -= 4
    return fn(s)


def popk(t, t0, dur=0.3):
    if t < t0:
        return 0.0
    x = clamp((t - t0) / dur)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def paste_scaled(img, layer, cx, cy, k, alpha=1.0):
    if k <= 0.01:
        return
    l = layer if abs(k - 1) < 0.01 else layer.resize((max(1, int(layer.width * k)), max(1, int(layer.height * k))))
    paste_center(img, l, cx, cy, alpha)


def rotated(layer, deg):
    return layer.rotate(deg, expand=True, resample=Image.BICUBIC)


def stamp_card(big, small, col):
    bigl = text_layer(big, fit_font(big, 760, 150), WHITE, stroke=8, stroke_fill=tuple(int(c * 0.35) for c in col))
    lbl = text_layer(small, fit_font(small, 760, 48, minsize=30), (20, 20, 24)) if small else None
    w, h = max(bigl.width, lbl.width if lbl else 0) + 40, bigl.height + (70 if small else 30)
    card = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((20, 28, 20 + w, 28 + h), 30, fill=(0, 0, 0, 100))
    cd.rounded_rectangle((20, 20, 20 + w, 20 + h), 30, fill=col)
    if lbl:
        card.alpha_composite(lbl, ((card.width - lbl.width) // 2, 14))
    card.alpha_composite(bigl, ((card.width - bigl.width) // 2, 60 if small else 20))
    return rotated(card, 4)


@lru_cache(maxsize=4)
def polaroid(year="1979"):
    ph = Image.new("RGBA", (580, 560), (0, 0, 0, 0))
    ph.paste(gradient((201, 168, 119), (142, 110, 70)).resize((580, 560)), (0, 0))
    ImageDraw.Draw(ph).rectangle((0, 420, 580, 560), fill=(122, 92, 56))
    C.place_car(ph, C.CLASSIC, 330, 500, 0.5, 0, shake=False)
    place(ph, draw_char("abuelo", "stand", "happy", 0.42, False, 0), 95, 520, 0.42)
    sep = ImageOps.colorize(ImageOps.grayscale(ph.convert("RGB")), (60, 38, 18), (246, 226, 190))
    card = Image.new("RGBA", (660, 760), (251, 248, 240, 255))
    card.paste(sep, (40, 40))
    ImageDraw.Draw(card).text((330, 680), year, font=caveat(84), fill=(58, 58, 72), anchor="mm")
    out = Image.new("RGBA", (740, 840), (0, 0, 0, 0))
    sh = Image.new("RGBA", (740, 840), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((50, 60, 710, 820), fill=(0, 0, 0, 120))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(card, (40, 40))
    return out


def paper(text, t, t0, sig=None, w=820, h=560, words_per_s=3.2):
    """Handwritten note that writes itself from t0."""
    n = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(n)
    d.rectangle((0, 0, w, h), fill=(255, 248, 220))
    for y in range(120, h, 80):
        d.line((24, y, w - 24, y), fill=(200, 214, 236), width=3)
    d.line((90, 0, 90, h), fill=(230, 150, 150), width=3)
    f = caveat(80)
    x, y = 120, 104
    ws = text.split()
    shown = len(ws) if t0 is None else int(clamp((t - t0) * words_per_s / len(ws)) * len(ws) + 0.999)
    for wtxt in ws[:shown]:
        ww = d.textlength(wtxt + " ", font=f)
        if x + ww > w - 30:
            x, y = 120, y + 96
        d.text((x, y), wtxt, font=f, fill=INK, anchor="ls")
        x += ww
    if sig and shown >= len(ws):
        d.text((w - 40, h - 36), sig, font=caveat(64), fill=INK, anchor="rs")
    return n


@lru_cache(maxsize=2)
def key7():
    im = Image.new("RGBA", (520, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gold, dark = (214, 170, 60), (150, 110, 30)
    d.ellipse((20, 40, 200, 220), fill=gold)
    d.ellipse((70, 90, 150, 170), fill=(0, 0, 0, 0))
    d.rectangle((180, 112, 460, 148), fill=gold)
    for x in (380, 420):
        d.rectangle((x, 148, x + 24, 196), fill=gold)
    d.line((30, 130, 10, 30), fill=dark, width=6)
    d.rounded_rectangle((0, 0, 90, 70), 12, fill=(250, 244, 226))
    d.text((45, 37), "7", font=anton(52), fill=(30, 30, 36), anchor="mm")
    return rotated(im, 12)


@lru_cache(maxsize=4)
def locker7(num="7"):
    """Old metal workshop locker with a stencilled number and a padlock (prop «locker»)."""
    im = Image.new("RGBA", (380, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    body, edge, shade = (92, 110, 100), (52, 62, 58), (74, 90, 82)
    d.rounded_rectangle((10, 10, 370, 690), 18, fill=edge)
    d.rounded_rectangle((22, 22, 358, 678), 12, fill=body)
    d.rectangle((22, 640, 358, 678), fill=shade)
    for i in range(5):
        y = 70 + i * 26
        d.rounded_rectangle((110, y, 270, y + 12), 6, fill=edge)
    d.ellipse((100, 230, 280, 410), fill=(236, 232, 218))
    d.ellipse((112, 242, 268, 398), outline=edge, width=4)
    d.text((190, 322), num, font=anton(150), fill=(200, 48, 48), anchor="mm")
    d.rounded_rectangle((300, 420, 328, 540), 10, fill=(170, 176, 172))
    d.arc((292, 520, 336, 572), 180, 360, fill=(170, 176, 172), width=8)
    d.rounded_rectangle((288, 548, 340, 604), 8, fill=(214, 170, 60))
    d.ellipse((308, 566, 320, 578), fill=(90, 66, 20))
    for (x, y, r) in ((60, 600, 14), (300, 150, 10), (80, 470, 9), (250, 620, 12)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 92, 52, 170))
    return im


@lru_cache(maxsize=2)
def shelf_unit():
    """Wooden shelf with tins and boxes that slides away to reveal what is behind (option «shelf» of «locker»)."""
    im = Image.new("RGBA", (440, 760), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wood, dark = (150, 104, 62), (98, 66, 38)
    d.rectangle((0, 0, 26, 760), fill=dark)
    d.rectangle((414, 0, 440, 760), fill=dark)
    for y in (40, 260, 480, 700):
        d.rectangle((0, y, 440, y + 26), fill=wood)
    cols = [(196, 64, 52), (60, 110, 170), (210, 170, 60), (90, 140, 90), (120, 120, 130)]
    for row, y in enumerate((40, 260, 480, 700)):
        x = 40
        for j in range(4 if row < 3 else 0):
            w, h = 70 + (j * 23 + row * 17) % 40, 90 + (j * 31 + row * 13) % 90
            d.rounded_rectangle((x, y - h, x + w, y), 8, fill=cols[(j + row) % 5])
            x += w + 18
    return im


@lru_cache(maxsize=8)
def phone_card(text, sub=""):
    ph = Image.new("RGBA", (440, 780), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, 440, 780), 60, fill=(18, 19, 24))
    d.rounded_rectangle((22, 22, 418, 758), 44, fill=(244, 246, 250))
    d.rounded_rectangle((170, 34, 270, 52), 9, fill=(18, 19, 24))
    f = fit_font(text, 360, 92, minsize=36)
    d.text((220, 330), text, font=f, fill=(27, 27, 36), anchor="mm")
    if sub:
        d.text((220, 430), sub, font=mont(36, 700), fill=(107, 114, 128), anchor="mm")
    return rotated(ph, -4)


def rain(img, t, k=1.0):
    d = ImageDraw.Draw(img)
    for i in range(90):
        x = (i * 137 + t * 900 * (1 + i % 3) * 0.3) % W
        y = (i * 211 + t * 1600) % (H - 500) + 380
        d.line((x, y, x - 6, y + 34), fill=(180, 210, 240, int(160 * k)), width=3)


def draw_prop(img, p, t, lt):
    t0 = T(p["at"], p.get("word")) if "at" in p else None
    k = popk(t, t0) if t0 is not None else 1.0
    if k <= 0:
        return
    typ = p["type"]
    x, y = p.get("x", 540), p.get("y", 620)
    if typ == "badge":
        paste_scaled(img, rotated(pill(p["text"], anton(64), (27, 27, 36), tuple(p.get("color", AMBER))), p.get("rot", -3)), x, y, k)
    elif typ == "stamp":
        paste_scaled(img, stamp_card(p["text"], p.get("small", ""), tuple(p.get("color", GREEN))), x, y, k)
    elif typ == "banner":
        paste_scaled(img, rotated(pill(p["text"], fit_font(p["text"], 760, 60), WHITE, (226, 58, 64), pad=(28, 12)), 5), x, y, k)
    elif typ in ("note", "letter"):
        n = paper(p["text"], t, t0, p.get("sig"))
        mk = ease((t - (t0 or 0)) / 0.6) if t0 is not None else 1
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(110 * mk))))
        paste_scaled(img, rotated(n, 3 - math.sin(lt * 0.8)), x, y + 200 * (1 - mk), 0.5 + 0.55 * mk)
    elif typ == "polaroid":
        paste_scaled(img, rotated(polaroid(p.get("year", "1979")), 4 - lt), x, y, k * p.get("s", 0.95))
    elif typ == "key":
        paste_scaled(img, key7(), x, y + 10 * math.sin(lt * 3), k * p.get("s", 1.0))
    elif typ == "locker":
        s = p.get("s", 1.0)
        paste_scaled(img, locker7(str(p.get("num", "7"))), x, y, k * s)
        if p.get("shelf"):
            u = ease((t - (t0 or 0) - p.get("shelf_delay", 0.15)) / 0.8)
            paste_scaled(img, shelf_unit(), x + p.get("shelf_dir", -1) * int(400 * s * u), y + 20 * s, s)
    elif typ == "phone":
        paste_scaled(img, phone_card(p["text"], p.get("sub", "")), x, y, k * p.get("s", 1.0))
    elif typ == "question":
        paste_scaled(img, glow_text("?", anton(300), YEL, 24), x, y, k * (1 + 0.05 * math.sin(lt * 5)))
    elif typ == "exclaim":
        paste_scaled(img, glow_text("!", anton(300), (255, 80, 80), 24), x, y, k * (1 + 0.05 * math.sin(lt * 7)))
    elif typ == "money":
        paste_scaled(img, glow_text(p["text"], fit_font(p["text"], 900, 200), (120, 230, 140), 20), x, y, k)
    elif typ == "plate":
        pl = Image.new("RGBA", (560, 160), (0, 0, 0, 0))
        dd = ImageDraw.Draw(pl)
        dd.rounded_rectangle((0, 0, 560, 160), 16, fill=(250, 250, 246))
        dd.rounded_rectangle((8, 8, 552, 152), 12, outline=(20, 30, 80), width=6)
        dd.text((280, 82), p["text"], font=anton(110), fill=(20, 30, 80), anchor="mm")
        paste_scaled(img, rotated(pl, -3), x, y, k)
    elif typ == "rain":
        rain(img, t)
    elif typ == "flash":
        a = max(0.0, 1 - (t - (t0 or 0)) / 0.25) if t0 is not None and t >= t0 else 0
        if a > 0:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(220 * a))))
    elif typ == "smokecloud":
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(ov)
        u = clamp((t - (t0 or 0)) / 1.2)
        for i in range(14):
            r = 80 + 140 * u + (i % 4) * 30
            cx = x + math.cos(i * 1.7) * 240 * u
            cy = y + math.sin(i * 2.3) * 160 * u
            dd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(36, 36, 40, int(230 * (1 - 0.4 * u))))
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(6)))


# ======================================================================= scenes
def S_car(name):
    return SPEC["car"][name]


class IntroS(Scene):
    """Day + budget badges over a scene. Never the first scene (tools/check_opening.py): it goes after the cold open.
    Optional: bg, cam_from/cam (named cams; default slow zoom-out), car (before/after), x/look (Leo), day_at/day_word,
    day_xy, money_xy."""
    def prepare(self):
        self.bday = rotated(pill(SPEC["badges"]["day"], anton(66), (27, 27, 36), (250, 250, 250)), 3)
        self.bmoney = rotated(pill(SPEC["badges"]["money"], anton(66), (27, 27, 36), (120, 230, 140)), -3)

    def frame(self, lt, t, fi):
        o = self.o
        k = lt / max(0.1, self.end - self.start)
        if "cam" in o or "cam_from" in o:
            cam = cam_lerp(get_cam(o.get("cam_from", o.get("cam", "wide"))), get_cam(o.get("cam", "wide")), k)
        else:
            cam = cam_lerp(Cam(560, 1000, 1.32), Cam(545, 990, 1.08), k)
        car = S_car(o.get("car", "before"))
        leo = dict(who="leo", x=o.get("x", 170), pose=o.get("pose", "hips"), expr=o.get("expr", "neutral"), s=0.6,
                   look=o.get("look", 1))
        img = world(cam, t, fi, bg=o.get("bg", "workshop"), car=car, chars=[leo], flies=car.get("rust", False))
        dx, dy = o.get("day_xy", (330, 520))
        mx, my = o.get("money_xy", (720, 640))
        t_day = T(o["day_at"], o.get("day_word")) if "day_at" in o else self.start + 0.2
        paste_scaled(img, self.bday, dx, dy, popk(t, t_day))
        paste_scaled(img, self.bmoney, mx, my, popk(t, T(o.get("money_at", 1), o.get("money_word"))))
        return img


class RecapS(Scene):
    """Before / after: day 1 vs today."""
    def prepare(self):
        L = SPEC["labels"]
        self.l1 = pill(L["day1"], anton(54), (27, 27, 36), (250, 250, 250), pad=(24, 10))
        self.l2 = pill(L["today"], anton(54), (27, 27, 36), AMBER, pad=(24, 10))

    def frame(self, lt, t, fi):
        img = world(Cam(), t, fi, dark=0.65)
        d = ImageDraw.Draw(img)
        for i, (st, lbl, yc) in enumerate(((C.BASE, self.l1, 640), (S_car("before"), self.l2, 1020))):
            k = popk(t, self.start + 0.1 + i * 0.25)
            if k <= 0:
                continue
            card = Image.new("RGBA", (900, 340), (0, 0, 0, 0))
            cd = ImageDraw.Draw(card)
            cd.rounded_rectangle((0, 0, 900, 340), 30, fill=(20, 24, 34, 235), outline=(250, 250, 250) if i == 0 else AMBER, width=6)
            C.place_car(card, st, 470, 300, 0.75, t)
            card.alpha_composite(lbl, (10, 6))
            paste_scaled(img, card, 520, yc, k)
        return img


class ChosenS(Scene):
    """'You chose X' / 'Leo chose X': the car turns from before into after."""
    def prepare(self):
        wn = SPEC["winner"]
        self.stamp = stamp_card(wn["word"], wn["label"], AMBER if wn.get("letter") == "A" else BLUE)

    def frame(self, lt, t, fi):
        o = self.o
        cam = get_cam(o.get("cam", "wide"))
        tw = T(o.get("swap_at", self.at), o.get("swap_word")) + o.get("swap_delay", 0.9)
        before, after = S_car("before"), S_car("after")
        img = world(cam, t, fi, car=before)
        if t > tw:
            u = clamp((t - tw) / 0.6)
            aft = world(cam, t, fi, car=after)
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).rectangle((0, 0, int(W * u), H), fill=255)
            img.paste(aft, (0, 0), mask)
            if u < 1:
                d = ImageDraw.Draw(img)
                x = int(W * u)
                d.rectangle((x - 6, 400, x + 6, 1300), fill=(255, 255, 255))
            dd = ImageDraw.Draw(img)
            for i in range(10):
                ph = (t * 1.3 + i / 10) % 1
                sx = 120 + (i * 97) % 840
                sy = 760 + (i * 53) % 420 - 60 * ph
                r = 26 * (1 - abs(ph - 0.5) * 2)
                dd.polygon([(sx, sy - r), (sx + r * 0.25, sy - r * 0.25), (sx + r, sy), (sx + r * 0.25, sy + r * 0.25),
                            (sx, sy + r), (sx - r * 0.25, sy + r * 0.25), (sx - r, sy), (sx - r * 0.25, sy - r * 0.25)], fill=WHITE)
        paste_scaled(img, self.stamp, 540, 560, popk(t, self.start + 0.15))
        return img


class BeatS(Scene):
    """Free story beat: background, camera, car, characters and props from the spec."""
    def frame(self, lt, t, fi):
        o = self.o
        c1 = get_cam(o.get("cam", "wide"))
        cam = cam_lerp(get_cam(o["cam_from"]), c1, lt / o.get("cam_time", 0.8)) if o.get("cam_from") else c1
        if o.get("cam_to"):
            tt = T(o["cam_to_at"]) if "cam_to_at" in o else self.start + 1.5
            if t > tt:
                cam = cam_lerp(c1, get_cam(o["cam_to"]), (t - tt) / 0.7)
        car = None if o.get("car", "after") == "none" else S_car(o.get("car", "after"))
        if car is not None and o.get("car_patch"):
            car = dict(car); car.update(o["car_patch"])
        chars = []
        for ch in o.get("chars", []):
            ch = dict(ch)
            if "enter_at" in ch:
                te = T(ch["enter_at"])
                k = ease((t - te + 0.15) / 0.5) if t > te - 0.15 else 0
                if k <= 0:
                    continue
                side = -1 if ch.get("from", "left") == "left" else 1
                tx = ch.get("x", 170)
                ch["x"] = tx + side * 420 * (1 - k)
                if k < 1:
                    ch["walkq"] = int(lt * 2.4 * 12) % 12
                    ch["look"] = -side
            if "pose_at" in ch and t >= T(ch["pose_at"]):
                ch["pose"], ch["expr"] = ch.get("pose2", ch.get("pose")), ch.get("expr2", ch.get("expr"))
            chars.append(ch)
        img = world(cam, t, fi, bg=o.get("bg", "workshop"), car=car, chars=chars, dark=o.get("dark", 0.0),
                    flies=bool(car and car.get("rust")))
        for p in o.get("props", []):
            draw_prop(img, p, t, lt)
        return img


class InteriorS(Scene):
    """Inside the car: dashboard + glovebox (opens at `open_at`)."""
    def prepare(self):
        bg = gradient((36, 54, 74), (18, 26, 36))
        s = WD(W, H, 0)
        s.im.paste(bg.resize((W * SS, H * SS)), (0, 0))
        s.d = ImageDraw.Draw(s.im)
        s.rect((0, 380, W, 470), (59, 47, 37))
        s.rr((60, 470, 1020, 990), 10, (150, 190, 214, 50))
        s.poly([(-20, 1000), (300, 935), (780, 935), (1100, 1000), (1100, H), (-20, H)], (90, 70, 52))
        s.ell((-110, 950, 350, 1410), (30, 30, 34))
        s.ell((-50, 1010, 290, 1350), (90, 70, 52))
        s.line([(120, 1180), (330, 1180)], (30, 30, 34), 40)
        s.ell((60, 1120, 180, 1240), (42, 42, 48))
        s.rr((560, 1080, 980, 1280), 16, (26, 20, 15))
        self.bg = s.im.resize((W, H), Image.LANCZOS)

    def frame(self, lt, t, fi):
        img = self.bg.copy()
        o = self.o
        op = T(o["open_at"]) if "open_at" in o else self.start + 0.3
        ok = ease((t - op) / 0.5)
        h = max(1, int(200 * abs(math.cos(ok * math.radians(100)))))
        lid = Image.new("RGBA", (420, h), (107, 84, 64, 255))
        img.alpha_composite(lid, (560, 1280 - h) if ok < 0.5 else (560, 1280))
        for p in o.get("props", []):
            draw_prop(img, p, t, lt)
        return img


def option_panel(w, h, col, letter, word, st, zoom, t):
    p = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 34, fill=(int(col[0] * 0.18), int(col[1] * 0.18), int(col[2] * 0.18), 245),
                        outline=col, width=8)
    gl = p.filter(ImageFilter.GaussianBlur(20))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.6)))
    out = Image.alpha_composite(gl, p)
    inner = Image.new("RGBA", (w - 16, h - 16), (0, 0, 0, 0))
    if zoom == "wheel":
        ws = C.wheel_sprite(st, int(min(w, h) * 0.74)).rotate(-t * 50, resample=Image.BICUBIC)
        inner.alpha_composite(ws, (int((w - 16) / 2 - ws.width / 2), int((h - 16) * 0.48 - ws.height / 2)))
    else:
        cx, cy, hw = C.REGIONS.get(zoom, C.REGIONS["whole"])
        sc = round(min((w - 16) / (2 * hw * 1.08), 1.4), 2)
        sc = min(sc, (h - 16) * 0.8 / 380) if zoom in ("whole", "side", "underside") else sc
        C.place_car(inner, st, (w - 16) / 2 - cx * sc, (h - 16) * (0.78 if zoom in ("whole", "side", "underside") else 0.52) - (cy * sc if zoom not in ("whole", "side", "underside") else 0), sc, t)
    m = Image.new("L", inner.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 16, h - 16), 28, fill=255)
    out.paste(inner, (38, 38), Image.composite(inner.getchannel("A"), Image.new("L", inner.size, 0), m))
    dd = ImageDraw.Draw(out)
    dd.ellipse((48, 48, 136, 136), fill=col)
    dd.text((92, 94), letter, font=anton(58), fill=(14, 14, 18), anchor="mm")
    f = fit_font(word, w - 120, 84, minsize=40)
    tw = dd.textlength(word, font=f)
    cx = 30 + w / 2
    dd.rounded_rectangle((cx - tw / 2 - 28, 30 + h - 48, cx + tw / 2 + 28, 30 + h + 48), 22, fill=col)
    dd.text((cx, 30 + h), word, font=f, fill=(14, 14, 18), anchor="mm")
    return out


class OptionsS(Scene):
    def frame(self, lt, t, fi):
        o, op = self.o, SPEC["options"]
        thinking = t > self.start + 0.3
        img = world(Cam(), t, fi, car=S_car("after"),
                    chars=[dict(who="leo", x=180, pose="think" if thinking else "stand",
                                expr="thinking" if thinking else "neutral", s=0.6, look=1)])
        ta, tb = T(o.get("a_at", self.at), o.get("a_word")), T(o.get("b_at", self.at), o.get("b_word", 0) if "b_at" not in o else o.get("b_word"))
        if "b_at" not in o and "b_word" not in o:
            tb = ta + 1.2
        if t > ta:
            img.alpha_composite(Image.new("RGBA", (W, H), (4, 6, 14, int(160 * ease((t - ta) / 0.3)))))
            paste_scaled(img, option_panel(840, 330, AMBER, "A", op["A"], op["A_state"], op["zoom"], t), 520, 610, popk(t, ta))
        if t > tb:
            paste_scaled(img, option_panel(840, 330, BLUE, "B", op["B"], op["B_state"], op["zoom"], t), 520, 1010, popk(t, tb))
        return img


class VoteS(Scene):
    def prepare(self):
        self.vote = glow_text(SPEC["labels"]["vote"], fit_font(SPEC["labels"]["vote"], 900, 88), YEL, 14)

    def frame(self, lt, t, fi):
        op = SPEC["options"]
        img = world(Cam(), t, fi, car=S_car("after"), dark=0.72)
        paste_scaled(img, self.vote, 520, 470, popk(t, self.start) * (1 + 0.05 * abs(math.sin(lt * 5))))
        for i, (col, letter) in enumerate(((AMBER, "A"), (BLUE, "B"))):
            k = popk(t, self.start + 0.1 + i * 0.15)
            word = op[letter]
            for (w0, s0, e0) in WORDS:
                if re.sub(r"[^\wÁÉÍÓÚÑ]", "", w0.upper()) == word and s0 <= t <= e0 + 0.5:
                    k *= 1 + 0.08 * math.sin((t - s0) / (e0 + 0.5 - s0) * math.pi)
            paste_scaled(img, option_panel(410, 540, col, letter, word, op[letter + "_state"], op["zoom"], t), 290 + i * 450, 860, k)
        return img


class EndS(Scene):
    def prepare(self):
        op = SPEC["options"]
        self.minis = []
        for col, letter in ((AMBER, "A"), (BLUE, "B")):
            im = pill(op[letter], anton(56), (14, 14, 18), col, pad=(28, 14))
            out = Image.new("RGBA", (im.width + 90, im.height), (0, 0, 0, 0))
            out.alpha_composite(im, (90, 0))
            d = ImageDraw.Draw(out)
            cy = 20 + (im.height - 40) / 2
            d.rounded_rectangle((40, cy - 36, 120, cy + 36), 36, fill=col)
            d.ellipse((46, cy - 30, 106, cy + 30), fill=WHITE)
            d.text((76, cy + 2), letter, font=anton(46), fill=(14, 14, 18), anchor="mm")
            self.minis.append(out)

    def frame(self, lt, t, fi):
        o = self.o
        cam = cam_lerp(Cam(), Cam(560, 1010, 1.18), lt / 4)
        img = world(cam, t, fi, bg=o.get("bg", "workshop"), car=S_car("after"))
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse((0, 730, 1120, 1390), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(90))
        dark = Image.new("RGBA", (W, H), (4, 4, 10, 225))
        dark.putalpha(Image.eval(mask, lambda v: int(225 * (1 - v / 255))))
        img.alpha_composite(dark)
        for p in o.get("props", [dict(type="question", x=790, y=610)]):
            draw_prop(img, dict(p, at=p.get("at", self.at)), t, lt)
        for i, m in enumerate(self.minis):
            paste_scaled(img, m, 290 + i * 430, 1205, popk(t, self.start + 0.2 + i * 0.1))
        return img


TYPES = dict(intro=IntroS, recap=RecapS, chosen=ChosenS, beat=BeatS, interior=InteriorS,
             options=OptionsS, vote=VoteS, end=EndS)
NOZOOM_T = (RecapS, OptionsS, VoteS, EndS, InteriorS)


def build_scenes():
    scs = SPEC["scenes"]
    times = []
    for i, s in enumerate(scs):
        if i == 0:
            times.append(0.0)
        else:
            a = s["at"]
            prev_end = PH[a - 1][1]
            times.append(round((prev_end + PH[a][0]) / 2 * FPS) / FPS)
    times.append(math.ceil(DUR * FPS) / FPS)
    out = []
    for i, s in enumerate(scs):
        sc = TYPES[s["type"]](times[i], times[i + 1])
        sc.o, sc.at = s, s["at"]
        out.append(sc)
    return out


def wire():
    global PH, WORDS, DUR
    PH, WORDS = load_timing()
    DUR = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                         "csv=p=0", AUDIO]).strip())
    R.DUR = DUR
    setup_text()
    scenes = build_scenes()
    R.SCENES = scenes
    R.NOZOOM = NOZOOM_T
    return scenes


def stills(scenes):
    out = os.environ["AOB_OUT"]
    shots = []
    for i, sc in enumerate(scenes):
        sc.prepare()
        for frac in (0.35, 0.9):
            fi = int((sc.start + (sc.end - sc.start) * frac) * FPS)
            p = f"{out}/still_{i:02d}_{int(frac * 100)}.jpg"
            R.render_frame(i, fi).save(p, quality=88)
            shots.append(p)
    cols, w = 6, 300
    h = w * 16 // 9
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (17, 17, 17))
    for k, p in enumerate(shots):
        sheet.paste(Image.open(p).resize((w, h), Image.LANCZOS), ((k % cols) * w, (k // cols) * h))
    sheet.save(f"{out}/review.jpg", quality=88)
    print(f"{out}/review.jpg")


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
    # la comprobación del arranque abre OpenGL (escenarios 3D): en un proceso aparte, para no heredar EGL por fork
    with Pool(1) as p0:
        bad = p0.apply(_opening_child)
    if bad:
        print("El arranque (texto o imagen) se parece a uno anterior: cámbialo antes de renderizar.")
        sys.exit(1)
    out = os.environ["AOB_OUT"]
    for f in os.listdir(out):
        if f.startswith("scene_") and f.endswith(".mp4"):
            os.remove(os.path.join(out, f))
    with Pool(int(os.environ.get("AOB_PROCS", "2"))) as pool:
        for f in pool.imap_unordered(R.render_scene, range(len(scenes))):
            print("done", f, flush=True)
    names = sorted(f for f in os.listdir(out) if f.startswith("scene_") and f.endswith(".mp4") and ".tmp" not in f)
    assert len(names) == len(scenes), names
    with open(os.path.join(out, "list.txt"), "w") as fh:
        for n in names:
            fh.write(f"file '{n}'\n")
    vo = os.path.join(out, "video_only.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                           os.path.join(out, "list.txt"), "-c", "copy", vo])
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
