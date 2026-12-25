"""Multi-question "¿Qué prefieres? / Would you rather?" poll video on the A o B engine.

usage:
  python3 engine/wyr.py POLL_DIR LANG voice    # Kokoro voice + SFX -> audio_LANG.mp3 + timing_LANG.json
  python3 engine/wyr.py POLL_DIR LANG stills   # contact sheet -> POLL_DIR/out_LANG/review.jpg
  python3 engine/wyr.py POLL_DIR LANG render   # scenes + final mp4 + ffprobe check
POLL_DIR/spec_LANG.json: title, q_label, or, fake_note, intro{say,cap,big,small,emoji,layout: cards|stack|split|spotlight|rings|bands|burst},
questions[{q, A{emoji,label,sub}, B{...}, pa (percent for A), r_say, r_cap}], outro[{say,cap}], end_*.
"""
import json, os, re, subprocess, sys
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
POLL, LANG, MODE = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
os.environ["AOB_OUT"] = os.path.join(POLL, f"out_{LANG}")
os.makedirs(os.environ["AOB_OUT"], exist_ok=True)

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import render as R
from render import W, H, FPS, anton, mont, AMBER, YEL, WHITE, clamp, ease, gradient, radial, text_layer, glow_text, paste_center, Scene

SPEC = json.load(open(os.path.join(POLL, f"spec_{LANG}.json"), encoding="utf-8"))
import themes
TH = themes.get(SPEC.get("theme"))
AMBER, BLUE = tuple(TH["A"]), tuple(TH["B"])
ACCENT = tuple(TH["accent"])
AUDIO = os.path.join(POLL, f"audio_{LANG}.mp3")
TIMING = os.path.join(POLL, f"timing_{LANG}.json")
OUT_MP4 = os.path.join(POLL, SPEC["output_name"])
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
TIMER = 2.8          # silent countdown between question and reveal
TICKS = (0.25, 1.10, 1.95)

# ======================================================================= voice


def segments():
    s = [dict(kind="intro", say=SPEC["intro"]["say"], cap=SPEC["intro"]["cap"], gap=0.6)]
    for i, q in enumerate(SPEC["questions"]):
        s.append(dict(kind="q", n=i, say=q["q"], cap=q["q"].upper(), gap=TIMER))
        s.append(dict(kind="r", n=i, say=q["r_say"], cap=q["r_cap"], gap=0.75))
    for k, o in enumerate(SPEC["outro"]):
        s.append(dict(kind="outro", n=k, say=o["say"], cap=o["cap"], gap=0.45))
    return s


def tone(freq, dur, decay, amp, sr=44100):
    t = np.arange(int(dur * sr)) / sr
    return (amp * np.sin(2 * np.pi * freq * t) * np.exp(-t / decay)).astype(np.float32)


def make_voice():
    import soundfile as sf
    import tts
    k = tts.load()
    SR = tts.SR
    segs = segments()
    out, t = [], 0.0
    for i, sg in enumerate(segs):
        a, _ = k.create(sg["say"], voice=SPEC["voice"], speed=SPEC.get("speed", 1.0), lang=SPEC["kokoro_lang"])
        idx = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, idx[0] - int(0.01 * SR)): idx[-1] + int(0.02 * SR)].astype(np.float32)
        sg["start"], sg["end"] = round(t, 3), round(t + len(a) / SR, 3)
        out.append(a)
        t += len(a) / SR
        if i < len(segs) - 1:
            out.append(np.zeros(int(sg["gap"] * SR), np.float32))
            t += sg["gap"]
    out.append(np.zeros(int(0.6 * SR), np.float32))
    voice = np.concatenate(out)
    dur = len(voice) / SR
    # silencedetect on the clean voice: each phrase boundary must be a real pause
    wv = os.path.join(POLL, f"voice_{LANG}.wav")
    sf.write(wv, voice, SR)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", wv, "-af", "silencedetect=noise=-35dB:d=0.22", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    sil = [float(x) for x in re.findall(r"silence_(?:start|end): ([0-9.]+)", log)]
    pairs = list(zip(sil[0::2], sil[1::2]))
    miss = [i for i in range(1, len(segs)) if not any(abs(s - segs[i - 1]["end"]) < 0.3 and abs(e - segs[i]["start"]) < 0.3 for s, e in pairs)]
    os.remove(wv)
    # sfx: whoosh on each question, 3 ticks in the countdown, ding on reveal
    mix = voice.copy()
    rng = np.random.default_rng(3)

    def add(sig, at):
        i0 = int(at * SR)
        n = min(len(sig), len(mix) - i0)
        if n > 0:
            mix[i0:i0 + n] += sig[:n]
    nz = rng.normal(0, 1, int(0.35 * SR)).astype(np.float32)
    nz = np.convolve(nz, np.ones(44) / 44, "same")
    env = np.sin(np.linspace(0, np.pi, len(nz))) ** 2
    whoosh = (nz * env * 0.16).astype(np.float32)
    tick = tone(themes.note(TH, 1900), 0.07, 0.012, 0.22) + tone(themes.note(TH, 950), 0.07, 0.02, 0.12)
    ding = tone(themes.note(TH, 1046.5), 0.9, 0.28, 0.16) + tone(themes.note(TH, 1568), 0.9, 0.2, 0.08) + tone(themes.note(TH, 2093), 0.9, 0.12, 0.04)
    for sg in segs:
        if sg["kind"] == "q":
            add(whoosh, max(0, sg["start"] - 0.15))
            for tk in TICKS:
                add(tick, sg["end"] + tk)
        if sg["kind"] == "r":
            add(ding, max(0, sg["start"] - 0.12))
    peak = np.abs(mix).max()
    if peak > 0.95:
        mix *= 0.95 / peak
    wav = AUDIO[:-4] + ".wav"
    sf.write(wav, mix, SR)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "44100", "-b:a", "192k", AUDIO])
    os.remove(wav)
    json.dump(dict(segments=segs, duration=round(dur, 3), boundaries_without_pause=miss),
              open(TIMING, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"voice {AUDIO}: {dur:.2f}s, boundaries without pause: {miss}" + ("  WARNING: under 61 s, add a question" if dur < 61 else ""))

# ======================================================================= drawing helpers


@lru_cache(maxsize=64)
def emoji(ch, size):
    f = ImageFont.truetype(EMOJI_FONT, 109)
    im = Image.new("RGBA", (180, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    k = size / max(im.size)
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)


def tfont(size):
    return themes.title_font(TH, size)


def fit(txt, maxw, start, fn=None, minsize=40):
    fn = fn or tfont
    s = start
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    while s > minsize and d.textlength(txt, font=fn(s)) > maxw:
        s -= 2
    return fn(s)


def scaled(layer, k):
    if abs(k - 1) < 0.01:
        return layer
    return layer.resize((max(1, int(layer.width * k)), max(1, int(layer.height * k))), Image.BILINEAR)


def alpha(layer, a):
    if a >= 1:
        return layer
    l = layer.copy()
    l.putalpha(l.getchannel("A").point(lambda v: int(v * max(0, a))))
    return l


def popk(t, t0, d=0.32):
    x = clamp((t - t0) / d)
    if x <= 0:
        return 0.0
    return 1 + 0.18 * np.sin(x * np.pi) if x < 1 else 1.0


PW, PH_ = 880, 380
PX = 60                         # left edge (keeps right UI column clear)
AY, BY = 610, 1050               # panel centres
ORY = (AY + BY) // 2
TF = SPEC.get("mode") == "tf"      # true/false quiz: statement card on top, smaller answer panels
if TF:
    PH_, AY, BY = 210, 900, 1130
    ORY = (AY + BY) // 2


class Panel:
    def __init__(self, opt, col, letter):
        self.col = col
        self.base = Image.new("RGBA", (PW, PH_), (0, 0, 0, 0))
        d = ImageDraw.Draw(self.base)
        dark = tuple(int(c * 0.22 + 14) for c in col)
        d.rounded_rectangle((0, 0, PW - 1, PH_ - 1), 46, fill=dark + (255,))
        self.border = Image.new("RGBA", (PW, PH_), (0, 0, 0, 0))
        ImageDraw.Draw(self.border).rounded_rectangle((3, 3, PW - 4, PH_ - 4), 44, outline=col + (255,), width=8)
        self.mask = Image.new("L", (PW, PH_), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle((0, 0, PW - 1, PH_ - 1), 46, fill=255)
        self.emoji = emoji(opt["emoji"], min(200, int(PH_ * 0.62)))
        lab = opt["label"]
        f = fit(lab, 520, 96)
        self.label = text_layer(lab, f, WHITE, stroke=5, pad=10)
        self.sub = text_layer(opt["sub"], mont(40, 800), col, stroke=4, pad=10) if opt.get("sub") else None
        b = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        ImageDraw.Draw(b).ellipse((0, 0, 95, 95), fill=col + (255,))
        tl = text_layer(letter, anton(64), (20, 20, 28), pad=0)
        b.alpha_composite(tl, ((96 - tl.width) // 2, (96 - tl.height) // 2 - 4))
        self.badge = b
        self.crown = emoji("✅" if TF else "🏆", 96)
        g = Image.new("RGBA", (PW + 120, PH_ + 120), (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle((60, 60, PW + 59, PH_ + 59), 50, outline=col + (255,), width=18)
        self.glow = g.filter(ImageFilter.GaussianBlur(20))

    def draw(self, pct, fill_k, num_k, win_k, lose_k):
        im = self.base.copy()
        if fill_k > 0:
            w = int(PW * pct / 100 * fill_k)
            bar = Image.new("RGBA", (PW, PH_), (0, 0, 0, 0))
            ImageDraw.Draw(bar).rectangle((0, 0, w, PH_), fill=self.col + (150,))
            bar.putalpha(Image.fromarray(np.minimum(np.asarray(bar.getchannel("A")), np.asarray(self.mask))))
            im.alpha_composite(bar)
        cx, cy = 190, PH_ // 2
        if num_k < 1:          # emoji until the reveal
            e = scaled(self.emoji, 1 - 0.5 * num_k)
            im.alpha_composite(alpha(e, 1 - clamp(num_k * 3.5)), (int(cx - e.width / 2), int(cy - e.height / 2)))
        if num_k > 0:
            v = int(round(pct * ease(num_k)))
            nl = text_layer(f"{v}%", anton(108), WHITE, stroke=6, pad=6)
            nl = scaled(nl, 0.6 + 0.4 * ease(num_k))
            im.alpha_composite(alpha(nl, min(1, num_k * 2)), (int(cx - nl.width / 2), int(cy - nl.height / 2)))
        tx = 330 + 520 // 2
        if self.sub:
            im.alpha_composite(self.label, (int(tx - self.label.width / 2), int(cy - 30 - self.label.height / 2)))
            im.alpha_composite(self.sub, (int(tx - self.sub.width / 2), int(cy + 62 - self.sub.height / 2)))
        else:
            im.alpha_composite(self.label, (int(tx - self.label.width / 2), int(cy - self.label.height / 2)))
        im.alpha_composite(self.border)
        if lose_k > 0:
            sh = Image.new("RGBA", (PW, PH_), (0, 0, 0, int(120 * lose_k)))
            sh.putalpha(Image.fromarray((np.asarray(self.mask) * (0.47 * lose_k)).astype(np.uint8)))
            im.alpha_composite(sh)
        return im


def make_bg():
    return themes.background(TH, (0.25, (AY - 40) / H), (0.8, (BY + 60) / H)), themes.pattern(TH)


BG, MARKS = None, None


def background(t):
    img = BG.copy()
    off = int((t * 22) % 400)
    img.alpha_composite(MARKS.crop((0, off, W, off + H)))
    return img


def or_badge(t, q):
    """OR circle, becomes a 3-2-1 countdown ring during the timer."""
    r = 74
    lay = Image.new("RGBA", (2 * r + 40, 2 * r + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = r + 20
    d.ellipse((c - r, c - r, c + r, c + r), fill=(245, 245, 245, 255), outline=(20, 20, 28, 255), width=8)
    te, rs = q["end"], q["rs"]
    if te <= t < rs:
        k = clamp((t - te) / (rs - te))
        d.arc((c - r + 10, c - r + 10, c + r - 10, c + r - 10), -90, -90 + 360 * (1 - k), fill=(255, 59, 48, 255), width=12)
        n = 3 - sum(1 for tk in TICKS if t >= te + tk) + 1
        n = max(1, min(3, n))
        last = max([te + tk for tk in TICKS if t >= te + tk] or [te])
        txt = text_layer(str(n), anton(84), (20, 20, 28), pad=0)
        txt = scaled(txt, popk(t, last, 0.25) or 1)
    else:
        txt = text_layer(SPEC["or"], mont(64 if len(SPEC["or"]) < 2 else 50, 900), (20, 20, 28), pad=0)
    lay.alpha_composite(txt, (int(c - txt.width / 2), int(c - txt.height / 2 - 6)))
    return lay

# ======================================================================= timing + text


SEGS, DUR = None, None


def chunks(words, limit=24):
    out, cur = [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > limit:
            out.append(cur); cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


def setup_text():
    R.CAPS.clear()
    for i, sg in enumerate(SEGS):
        s, e = sg["start"], sg["end"]
        if TF and sg["kind"] == "q":
            continue
        nxt = SEGS[i + 1]["start"] if i + 1 < len(SEGS) else DUR
        words = sg["cap"].split()
        lens = [len(w) + 1 for w in words]
        acc, wt = 0, []
        for L in lens:
            wt.append(s + (e - s) * acc / sum(lens)); acc += L
        idx = 0
        for ch in chunks(words):
            cs = wt[idx]
            ce = wt[idx + len(ch)] if idx + len(ch) < len(words) else min(nxt, e + 0.5)
            R.CAPS.append((cs, ce, ch, wt[idx: idx + len(ch)]))
            idx += len(ch)
    title = text_layer(SPEC["title"], fit(SPEC["title"], 960, 70), WHITE, stroke=4)
    subs = [text_layer(SPEC["q_label"].format(n=i + 1), mont(28, 700), ACCENT, stroke=3) for i in range(len(SPEC["questions"]))]
    note = text_layer(SPEC["fake_note"], mont(22, 600), (200, 200, 210), stroke=2)
    qs = [sg for sg in SEGS if sg["kind"] == "q"]
    out0 = [sg for sg in SEGS if sg["kind"] == "outro"][0]["start"]

    def draw_hud(img, t):
        paste_center(img, title, W / 2, 255)
        cur = [i for i, q in enumerate(qs) if q["start"] - 0.05 <= t]
        if cur and t < out0:
            i = cur[-1]
            paste_center(img, subs[i], W / 2, 322)
            if t >= qs[i]["rs"]:
                paste_center(img, note, W / 2, 362, 0.8)
    R.draw_hud = draw_hud


def load():
    global SEGS, DUR, BG, MARKS
    tm = json.load(open(TIMING, encoding="utf-8"))
    SEGS, DUR = tm["segments"], tm["duration"]
    for i, sg in enumerate(SEGS):
        if sg["kind"] == "q":
            sg["rs"] = SEGS[i + 1]["start"]
    R.DUR = DUR
    BG, MARKS = make_bg()
    setup_text()

# ======================================================================= scenes


class Intro(Scene):
    def prepare(self):
        I = SPEC["intro"]
        self.think = emoji(SPEC["intro"].get("emoji", "🤔"), 300)
        self.big = glow_text(I["big"], fit(I["big"], 900, 140), YEL, glow_r=22)
        self.small = text_layer(I["small"], fit(I["small"], 900, 50, lambda s: mont(s, 850)), WHITE, stroke=5)
        self.cards = []
        for col, L in ((AMBER, "A"), (BLUE, "B")):
            c = Image.new("RGBA", (220, 280), (0, 0, 0, 0))
            ImageDraw.Draw(c).rounded_rectangle((0, 0, 219, 279), 34, fill=col + (255,), outline=(255, 255, 255, 255), width=6)
            tl = text_layer(L, anton(170), (20, 20, 28), pad=0)
            c.alpha_composite(tl, ((220 - tl.width) // 2, (280 - tl.height) // 2 - 10))
            self.cards.append(c)

    def frame(self, lt, t, fi):
        lay = SPEC["intro"].get("layout", "cards")
        if lay != "cards":
            return getattr(self, "f_" + lay)(lt, t)
        img = background(t)
        k = ease(lt / 0.5)
        for j, c in enumerate(self.cards):
            sgn = -1 if j == 0 else 1
            ang = sgn * (14 + 4 * np.sin(t * 2.2 + j))
            cc = c.rotate(ang, expand=True, resample=Image.BICUBIC)
            x = W / 2 + sgn * (330 * k + 10)
            paste_center(img, cc, x - 40 * (j == 1) * 0, 700 + 10 * np.sin(t * 3 + j), k)
        e = scaled(self.think, popk(lt, 0.1, 0.4) or 0.01)
        paste_center(img, e, W / 2, 690 + 12 * np.sin(t * 2.5))
        paste_center(img, scaled(self.big, popk(t, SEGS[0]["start"] + 0.9, 0.35) or 0.01), W / 2, 1000)
        sk = clamp((t - (SEGS[0]["start"] + 1.6)) / 0.3)
        paste_center(img, self.small, W / 2, 1120 + 20 * (1 - ease(sk)), sk)
        return img

    # ---- other intro layouts (spec intro.layout), so two openings never look the same
    def f_stack(self, lt, t):
        """Big text first, at the top; huge bouncing emoji in the middle; small A/B cards rising from the bottom."""
        img = background(t)
        paste_center(img, scaled(self.big, popk(lt, 0.05, 0.35) or 0.01), W / 2, 520)
        sk = clamp((t - (SEGS[0]["start"] + 1.2)) / 0.3)
        paste_center(img, self.small, W / 2, 615 - 20 * (1 - ease(sk)), sk)
        e = scaled(self.think, 1.25 * (popk(lt, 0.35, 0.45) or 0.01))
        paste_center(img, e, W / 2, 900 - 26 * abs(np.sin(t * 3.4)))
        k = ease(clamp((lt - 0.6) / 0.5))
        for j, c in enumerate(self.cards):
            cc = scaled(c, 0.6)
            paste_center(img, cc, W / 2 + (-1 if j == 0 else 1) * 230, 1195 + 260 * (1 - k), k)
        return img

    def f_split(self, lt, t):
        """Screen split diagonally in the A and B colours, the big text on a dark band in the middle."""
        img = background(t)
        k = ease(lt / 0.45)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        off = int(70 * np.sin(t * 1.3))
        d.polygon([(0, 400), (int(W * 0.62 * k) + off, 400), (int(W * 0.38 * k) - off, 1290), (0, 1290)], fill=AMBER + (215,))
        d.polygon([(W, 400), (W - int(W * 0.38 * k) + off, 400), (W - int(W * 0.62 * k) - off, 1290), (W, 1290)], fill=BLUE + (215,))
        img.alpha_composite(layer)
        band = Image.new("RGBA", (W, 230), (12, 12, 20, 225))
        paste_center(img, band, W / 2, 850, clamp((lt - 0.2) / 0.3))
        for j, L in enumerate(("A", "B")):
            tl = text_layer(L, anton(210), (20, 20, 28), pad=0)
            paste_center(img, tl, (230 if j == 0 else W - 230), 560 + 8 * np.sin(t * 3 + j), k)
        paste_center(img, scaled(self.big, popk(t, SEGS[0]["start"] + 0.5, 0.35) or 0.01), W / 2, 840)
        e = scaled(self.think, 0.7 * (popk(lt, 0.9, 0.4) or 0.01))
        paste_center(img, e, W / 2, 1110 + 10 * np.sin(t * 2.5))
        sk = clamp((t - (SEGS[0]["start"] + 1.4)) / 0.3)
        paste_center(img, self.small, W / 2, 940, sk)
        return img

    def f_rings(self, lt, t):
        """Concentric rings in the A/B colours ripple out from the emoji; big text on top, small text below."""
        img = background(t)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cx, cy = W / 2, 860
        for i in range(4, -1, -1):
            k = ease(clamp((lt - 0.07 * i) / 0.5))
            r = (100 + 58 * i) * k + 8 * np.sin(t * 3 + i)
            if r < 12:
                continue
            col = AMBER if i % 2 == 0 else BLUE
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col + (230,), width=30)
        img.alpha_composite(layer)
        e = scaled(self.think, 0.7 * (popk(lt, 0.15, 0.4) or 0.01))
        paste_center(img, e, cx, cy + 8 * np.sin(t * 2.5))
        paste_center(img, scaled(self.big, popk(t, SEGS[0]["start"] + 0.3, 0.35) or 0.01), W / 2, 440)
        sk = clamp((t - (SEGS[0]["start"] + 1.3)) / 0.3)
        paste_center(img, self.small, W / 2, 1250 + 20 * (1 - ease(sk)), sk)
        return img

    def f_bands(self, lt, t):
        """Two horizontal bands: A slides in from the left at the top, B from the right at the bottom; the big text
        sits on the dark strip between them and the emoji rides on the A band (added 23-12-2026)."""
        img = background(t)
        ka = ease(clamp(lt / 0.45))
        kb = ease(clamp((lt - 0.15) / 0.45))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        wob = int(10 * np.sin(t * 2.4))
        d.rounded_rectangle((int(-60 + (W + 20) * (ka - 1)), 430 + wob, int(-60 + (W + 20) * ka) - 40, 760 + wob), 60,
                            fill=AMBER + (230,))
        d.rounded_rectangle((int(W + 60 - (W + 20) * kb) + 40, 970 - wob, int(W + 60 + (W + 20) * (1 - kb)), 1290 - wob), 60,
                            fill=BLUE + (230,))
        img.alpha_composite(layer)
        for j, L in enumerate(("A", "B")):
            tl = text_layer(L, anton(230), (20, 20, 28), pad=0)
            x = 190 + (W + 20) * (ka - 1) if j == 0 else W - 190 + (W + 20) * (1 - kb)
            paste_center(img, tl, x, (595 + wob) if j == 0 else (1130 - wob), ka if j == 0 else kb)
        e = scaled(self.think, 0.85 * (popk(lt, 0.5, 0.4) or 0.01))
        paste_center(img, e, W / 2 + 130, 595 + wob + 8 * np.sin(t * 3))
        paste_center(img, scaled(self.big, popk(t, SEGS[0]["start"] + 0.4, 0.35) or 0.01), W / 2, 865)
        sk = clamp((t - (SEGS[0]["start"] + 1.3)) / 0.3)
        paste_center(img, self.small, W / 2 - 50, 1130 - wob, sk)
        return img

    def f_burst(self, lt, t):
        """Comic sunburst: rays in the A/B colours turn around the centre, the emoji on a white disc and the big text on a
        tilted white strip that slams in below (added 25-12-2026)."""
        img = background(t)
        k = ease(clamp(lt / 0.5))
        cx, cy = W / 2, 700
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        n, R = 16, 1500 * k
        for i in range(n):
            a0, a1 = 2 * np.pi * i / n + 0.28 * t, 2 * np.pi * (i + 1) / n + 0.28 * t
            d.polygon([(cx, cy), (cx + R * np.cos(a0), cy + R * np.sin(a0)), (cx + R * np.cos(a1), cy + R * np.sin(a1))],
                      fill=(AMBER if i % 2 == 0 else BLUE) + (225,))
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rectangle((0, 390, W, 1300), fill=255)
        img.paste(Image.alpha_composite(img, layer), (0, 0), mask)
        d = ImageDraw.Draw(img)
        r = 215 * (popk(lt, 0.1, 0.4) or 0.01) + 8 * np.sin(t * 4)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 250, 252, 255), outline=(20, 20, 28, 255), width=14)
        paste_center(img, scaled(self.think, 0.85 * (popk(lt, 0.3, 0.4) or 0.01)), cx, cy + 8 * np.sin(t * 3))
        I = SPEC["intro"]
        bk = popk(t, SEGS[0]["start"] + 0.35, 0.35) or 0.01
        strip = Image.new("RGBA", (980, 210), (0, 0, 0, 0))
        ImageDraw.Draw(strip).rounded_rectangle((8, 8, 971, 201), 34, fill=(250, 250, 252, 255), outline=(20, 20, 28, 255), width=12)
        tl = text_layer(I["big"], fit(I["big"], 880, 130), (20, 20, 28), pad=4)
        strip.alpha_composite(tl, (int(490 - tl.width / 2), int(105 - tl.height / 2)))
        paste_center(img, scaled(strip.rotate(4, expand=True, resample=Image.BICUBIC), bk), W / 2, 1040)
        sk = clamp((t - (SEGS[0]["start"] + 1.2)) / 0.3)
        if sk > 0:
            sm = text_layer(I["small"], fit(I["small"], 760, 58), (255, 255, 255), pad=4)
            pl = Image.new("RGBA", (sm.width + 70, sm.height + 34), (0, 0, 0, 0))
            ImageDraw.Draw(pl).rounded_rectangle((0, 0, pl.width - 1, pl.height - 1), 30, fill=(20, 20, 28, 255))
            pl.alpha_composite(sm, (35, 17))
            paste_center(img, pl, W / 2, 1215 + 20 * (1 - ease(sk)), sk)
        return img

    def f_spotlight(self, lt, t):
        """Dark stage: the emoji zooms in from far away under a spotlight, the big text types itself below."""
        img = background(t)
        dark = Image.new("RGBA", (W, H), (0, 0, 0, 175))
        hole = Image.new("L", (W, H), 175)
        r = int(240 + 40 * np.sin(t * 2))
        ImageDraw.Draw(hole).ellipse((W / 2 - r, 760 - r, W / 2 + r, 760 + r), fill=0)
        dark.putalpha(hole.filter(ImageFilter.GaussianBlur(40)))
        img.alpha_composite(dark)
        z = 0.15 + 1.25 * ease(clamp(lt / 1.1))
        paste_center(img, scaled(self.think, z), W / 2, 760)
        I = SPEC["intro"]
        n = int(len(I["big"]) * clamp((t - (SEGS[0]["start"] + 0.4)) / 1.0))
        if n:
            part = I["big"][:n]
            paste_center(img, glow_text(part, fit(I["big"], 900, 120), YEL, glow_r=18), W / 2, 1080)
        sk = clamp((t - (SEGS[0]["start"] + 1.6)) / 0.3)
        paste_center(img, self.small, W / 2, 1200, sk)
        return img


def statement_card(txt):
    f = mont(54, 850)
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    words, lines, cur = txt.upper().split(), [], ""
    for w in words:
        if cur and d.textlength(cur + " " + w, font=f) > 800:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    lh = 70
    h = max(260, lh * len(lines) + 90)
    card = Image.new("RGBA", (920, h), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle((0, 0, 919, h - 1), 40, fill=(245, 245, 250, 255), outline=(255, 214, 10, 255), width=8)
    y = (h - lh * len(lines)) / 2
    for ln in lines:
        tl = text_layer(ln, f, (20, 20, 30), pad=4)
        card.alpha_composite(tl, (int(460 - tl.width / 2), int(y + lh / 2 - tl.height / 2)))
        y += lh
    return card


class Question(Scene):
    def __init__(self, start, end, n):
        super().__init__(start, end)
        self.n = n

    def prepare(self):
        q = SPEC["questions"][self.n]
        self.seg = [s for s in SEGS if s["kind"] == "q" and s["n"] == self.n][0]
        self.A, self.B = Panel(q["A"], AMBER, "A"), Panel(q["B"], BLUE, "B")
        self.pa = q["pa"]
        self.win = q.get("answer") or ("A" if self.pa > 50 else "B")
        self.card = statement_card(q["statement"]) if TF else None
        txt = q["q"]
        cut = txt.find("…")
        frac = (cut + 1) / len(txt) if cut > 0 else 0.5
        s, e = self.seg["start"], self.seg["end"]
        self.tA = s + 0.05
        self.tB = s + (e - s) * frac
        if TF:
            self.tA, self.tB = e - 0.2, e - 0.05

    def frame(self, lt, t, fi):
        img = background(t)
        rs = self.seg["rs"]
        fill_k = clamp((t - rs) / 0.9)
        num_k = clamp((t - rs) / 0.9)
        dec = clamp((t - rs - 0.95) / 0.3)
        win = self.win
        timer = self.seg["end"] <= t < rs
        if self.card is not None:
            ck = popk(t, self.seg["start"], 0.35)
            if ck:
                paste_center(img, scaled(self.card, ck), W / 2, 590)
        shake = 3 * np.sin(t * 40) if timer else 0
        for P, L, y, t0, sgn in ((self.A, "A", AY, self.tA, -1), (self.B, "B", BY, self.tB, 1)):
            k = ease((t - t0) / 0.35)
            if k <= 0:
                continue
            pct = self.pa if L == "A" else 100 - self.pa
            won = L == win
            pim = P.draw(pct, fill_k, num_k, dec if won else 0, 0 if won else dec)
            if won and dec > 0:
                s = 1 + 0.04 * ease(dec)
                pim = scaled(pim, s)
                paste_center(img, P.glow, PX + PW / 2, y, dec * (0.75 + 0.25 * np.sin(t * 6)))
            x = PX + PW / 2 + sgn * (1 - k) * 1100 + (shake if L == "A" else -shake)
            paste_center(img, pim, x, y)
            bk = popk(t, t0 + 0.2, 0.3)
            if bk:
                paste_center(img, scaled(P.badge, bk), x - PW / 2 * (pim.width / PW) + 30, y - PH_ / 2 * (pim.height / PH_) + 30)
            if won and dec > 0:
                paste_center(img, scaled(P.crown, popk(t, rs + 0.95, 0.35) or 0.01), x + PW / 2 - 40, y - PH_ / 2 + 10)
        ok = popk(t, self.tA + 0.15, 0.3)
        if ok:
            paste_center(img, scaled(or_badge(t, self.seg | {"rs": rs}), ok), PX + PW / 2, ORY)
        return img


class Outro(Scene):
    def prepare(self):
        self.big = glow_text(SPEC["end_big"], fit(SPEC["end_big"], 900, 120), YEL, glow_r=20)
        self.cta = text_layer(SPEC["end_cta"], fit(SPEC["end_cta"], 760, 74), WHITE, stroke=5, pad=10)
        self.fol = text_layer(SPEC["end_follow"], mont(40, 800), ACCENT, stroke=4)
        self.nums = []
        n = len(SPEC["questions"]) + 1               # chips 0..N
        labs = ["A", "B"] if len(SPEC["questions"]) == 1 else [str(i) for i in range(n)]  # TikTok corto: chips A/B
        self.cs = 130 if n <= 6 else 112                # chip size
        self.sp = 148 if n <= 6 else 124                # chip spacing (fits 1080 wide)
        for i in range(n):
            col = AMBER if i % 2 == 0 else BLUE
            cs = self.cs
            c = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
            ImageDraw.Draw(c).ellipse((0, 0, cs - 1, cs - 1), fill=col + (255,), outline=(255, 255, 255, 255), width=6)
            tl = text_layer(labs[i], anton(int(80 * cs / 130)), (20, 20, 28), pad=0)
            c.alpha_composite(tl, ((cs - tl.width) // 2, (cs - tl.height) // 2 - 6))
            self.nums.append(c)

    def frame(self, lt, t, fi):
        img = background(t)
        paste_center(img, scaled(self.big, popk(lt, 0.05, 0.4) or 0.01), W / 2, 560)
        for i, c in enumerate(self.nums):
            k = popk(lt, 0.35 + i * 0.12, 0.3)
            if k:
                x = W / 2 + (i - (len(self.nums) - 1) / 2) * self.sp
                paste_center(img, scaled(c, k), x, 790 + 8 * np.sin(t * 4 + i))
        ck = popk(lt, 1.2, 0.35)
        if ck:
            pill = Image.new("RGBA", (self.cta.width + 60, self.cta.height + 30), (0, 0, 0, 0))
            ImageDraw.Draw(pill).rounded_rectangle((0, 0, pill.width - 1, pill.height - 1), 40, fill=(254, 44, 85, 255))
            pill.alpha_composite(self.cta, (30, 15))
            pulse = 1 + 0.04 * np.sin(t * 7)
            paste_center(img, scaled(pill, ck * pulse), W / 2, 1000)
        fk = clamp((lt - 1.8) / 0.3)
        paste_center(img, self.fol, W / 2, 1130, fk)
        return img


def wire():
    load()
    qs = [s for s in SEGS if s["kind"] == "q"]
    o0 = [s for s in SEGS if s["kind"] == "outro"][0]["start"]
    sc = [Intro(0.0, qs[0]["start"] - 0.2)]
    for i, q in enumerate(qs):
        end = qs[i + 1]["start"] - 0.2 if i + 1 < len(qs) else o0 - 0.1
        sc.append(Question(sc[-1].end, end, i))
    sc.append(Outro(sc[-1].end, DUR))
    R.SCENES[:] = sc
    R.NOZOOM = (Scene,)
    return sc


def stills(scenes):
    out = os.environ["AOB_OUT"]
    times = []
    for i, sc in enumerate(scenes):
        sc.prepare()
        if isinstance(sc, Question):
            s = sc.seg
            times += [(i, s["start"] + 0.8), (i, s["end"] + 1.3), (i, s["rs"] + 0.5), (i, min(sc.end - 0.1, s["rs"] + 1.8))]
        else:
            times += [(i, sc.start + (sc.end - sc.start) * 0.85)]
    shots = []
    for i, tt in times:
        p = f"{out}/still_{tt:06.2f}.jpg"
        R.render_frame(i, int(tt * FPS)).save(p, quality=88)
        shots.append(p)
    cols, w = 6, 300
    h = w * 16 // 9
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (17, 17, 17))
    for k, p in enumerate(shots):
        sheet.paste(Image.open(p).resize((w, h), Image.LANCZOS), ((k % cols) * w, (k // cols) * h))
    sheet.save(f"{out}/review.jpg", quality=88)
    print(f"{out}/review.jpg", shots)


def opening(scenes):
    sys.path.insert(0, os.path.join(HERE, "..", "tools"))
    import check_opening as CO
    return CO.run_opening(POLL, LANG, scenes, R.render_frame, DUR, FPS)


def render_all(scenes):
    from multiprocessing import Pool
    if opening(scenes):
        print("El arranque (texto o imagen) se parece a uno anterior: cámbialo antes de renderizar.")
        sys.exit(1)
    out = os.environ["AOB_OUT"]
    for f in os.listdir(out):
        if f.startswith("scene_") and f.endswith(".mp4"):
            os.remove(os.path.join(out, f))
    with Pool(int(os.environ.get("AOB_PROCS", "3"))) as pool:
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
                                               "stream=codec_name,pix_fmt,width,height,r_frame_rate,bit_rate:format=duration,size",
                                               "-of", "json", path]))
    v = [s for s in info["streams"] if s["codec_name"] == "h264"][0]
    a = [s for s in info["streams"] if s["codec_name"] == "aac"]
    size_mb = int(info["format"]["size"]) / 1e6
    dur = float(info["format"]["duration"])
    ok = (v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"]) == (1080, 1920, "yuv420p", "30/1") and a \
        and size_mb < 50 and abs(dur - DUR) < 0.1
    print(json.dumps(dict(file=path, ok=bool(ok), size_mb=round(size_mb, 1), duration=dur, audio_duration=DUR)))
    if not ok:
        sys.exit(2)


if __name__ == "__main__":
    if MODE == "voice":
        sys.path.insert(0, os.path.join(HERE, "..", "tools"))
        import check_opening as CO
        CO.gate_voice(POLL, LANG)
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
            load(); check(OUT_MP4)
