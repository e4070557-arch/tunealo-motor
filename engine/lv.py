"""Utilidades 2D compartidas (texto, píldoras, tarjetas, iconos, animaciones). Usado por divul.py."""
import math, json, random, functools, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chars

W, H, FPS = 1920, 1080, 30
HERE = os.path.dirname(os.path.abspath(__file__))
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
CAVEAT = os.path.join(HERE, "fonts", "Caveat.ttf")

WHITE = (245, 245, 250); CREAM = (250, 240, 220); YEL = (255, 225, 77)
ORANGE = (240, 128, 36); CYAN = (90, 205, 245); RED = (240, 84, 84)
GREEN = (90, 210, 140); GREY = (150, 156, 180); DARK = (22, 24, 38)
PINK = (240, 160, 182); GOLD = (232, 186, 72); PAPER = (238, 224, 192)
INK = (40, 36, 60); NAVY = (30, 36, 60)

# ---------------------------------------------------------------- timing
def load_timing(path):
    d = json.load(open(path))
    return [(s["start"], s["end"]) for s in d["sentences"]], d

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)

def eout(x):
    x = clamp(x); return 1 - (1 - x) ** 3

def eback(x):
    x = clamp(x); c = 1.7; y = x - 1
    return 1 + (c + 1) * y ** 3 + c * y ** 2

def lerp(a, b, t):
    return a + (b - a) * t

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

# ---------------------------------------------------------------- fonts / text
@functools.lru_cache(None)
def font(kind, size, w=800):
    if kind == "anton":
        return ImageFont.truetype(ANTON, size)
    if kind == "caveat":
        return ImageFont.truetype(CAVEAT, size)
    f = ImageFont.truetype(MONT, size)
    try:
        f.set_variation_by_axes([w])
    except Exception:
        pass
    return f

_tc = {}
def txt(s, size, col=WHITE, kind="anton", hl=YEL, w=800, shadow=True, lh=1.12, align="c"):
    """Text sprite; *words* between asterisks use the highlight colour; \n splits lines."""
    key = (s, size, col, kind, hl, w, shadow, lh, align)
    if key in _tc:
        return _tc[key]
    f = font(kind, size, w)
    lines = s.split("\n")

    def segs(line):
        out, on = [], False
        for p in line.split("*"):
            if p:
                out.append((p, hl if on else col))
            on = not on
        return out

    asc, desc = f.getmetrics()
    lhp = int((asc + desc) * lh)
    widths = [sum(f.getlength(p) for p, _ in segs(l)) for l in lines]
    mw = max(widths) if widths else 1
    pad = int(size * 0.2)
    im = Image.new("RGBA", (int(mw) + 2 * pad, lhp * (len(lines) - 1) + asc + desc + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = pad + ((mw - widths[i]) / 2 if align == "c" else 0 if align == "l" else mw - widths[i])
        y = pad + i * lhp
        for p, c in segs(l):
            d.text((x, y), p, font=f, fill=c)
            x += f.getlength(p)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        a = im.getchannel("A").filter(ImageFilter.GaussianBlur(max(2, size * 0.06)))
        sh.putalpha(a.point(lambda v: int(v * 0.65)))
        out = Image.new("RGBA", (im.width + 8, im.height + 8), (0, 0, 0, 0))
        out.alpha_composite(sh, (5, 7)); out.alpha_composite(im, (0, 0))
        im = out
    _tc[key] = im
    return im

# ---------------------------------------------------------------- compositing
_luts = {}
def _lut(a):
    q = int(a * 64)
    if q not in _luts:
        _luts[q] = [int(v * q / 64) for v in range(256)]
    return _luts[q]

def with_alpha(spr, a):
    if a >= 0.995:
        return spr
    spr = spr.copy()
    spr.putalpha(spr.getchannel("A").point(_lut(a)))
    return spr

def put(img, spr, cx, cy, scale=1.0, alpha=1.0, anchor="c", rot=0.0):
    if spr is None or alpha <= 0.01 or scale <= 0.01:
        return
    if rot:
        spr = spr.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 0.004:
        spr = spr.resize((max(1, int(spr.width * scale)), max(1, int(spr.height * scale))), Image.BILINEAR)
    spr = with_alpha(spr, alpha)
    w, h = spr.size
    if anchor == "c":
        x, y = cx - w / 2, cy - h / 2
    elif anchor == "b":
        x, y = cx - w / 2, cy - h
    elif anchor == "l":
        x, y = cx, cy - h / 2
    elif anchor == "r":
        x, y = cx - w, cy - h / 2
    else:  # tl
        x, y = cx, cy
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(img.width, x + w), min(img.height, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    if (x0, y0, x1, y1) != (x, y, x + w, y + h):
        spr = spr.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    img.alpha_composite(spr, (x0, y0))

def anim(t, t0, t1=None, kind="pop", d=0.45, dout=0.3):
    if t < t0:
        return None
    p = clamp((t - t0) / d)
    dx = dy = 0.0; s = 1.0; a = 1.0
    if kind == "pop":
        s = 0.3 + 0.7 * eback(p); a = ease(p * 1.8)
    elif kind == "fade":
        a = ease(p)
    elif kind == "up":
        dy = 60 * (1 - eout(p)); a = ease(p * 1.4)
    elif kind == "down":
        dy = -60 * (1 - eout(p)); a = ease(p * 1.4)
    elif kind == "left":
        dx = -90 * (1 - eout(p)); a = ease(p * 1.4)
    elif kind == "right":
        dx = 90 * (1 - eout(p)); a = ease(p * 1.4)
    elif kind == "drop":
        dy = -420 * (1 - eback(p)); a = ease(p * 3)
    elif kind == "stamp":
        s = 1 + 1.4 * (1 - eout(p)); a = ease(p * 2.5)
    if t1 is not None and t > t1:
        q = clamp((t - t1) / dout)
        if q >= 1:
            return None
        a *= 1 - ease(q)
    return dx, dy, s, a

class El:
    """Animated sprite element. spr / x / y may be callables of t."""
    def __init__(self, spr, x, y, t0, t1=None, kind="pop", d=0.45, anchor="c", bob=0.0,
                 sc=1.0, rot=0.0, zoom=0.0, dout=0.3):
        if sc != 1.0 and not callable(spr):
            spr = spr.resize((int(spr.width * sc), int(spr.height * sc)), Image.LANCZOS); sc = 1.0
        self.spr, self.x, self.y, self.t0, self.t1 = spr, x, y, t0, t1
        self.kind, self.d, self.anchor, self.bob, self.sc = kind, d, anchor, bob, sc
        self.rot, self.zoom, self.dout = rot, zoom, dout

    def draw(self, img, t):
        r = anim(t, self.t0, self.t1, self.kind, self.d, self.dout)
        if not r:
            return
        dx, dy, s, a = r
        spr = self.spr(t) if callable(self.spr) else self.spr
        x = self.x(t) if callable(self.x) else self.x
        y = self.y(t) if callable(self.y) else self.y
        if self.bob:
            y += self.bob * math.sin((t - self.t0) * 1.9 + self.t0)
        s *= self.sc * (1 + self.zoom * (t - self.t0))
        rot = self.rot(t) if callable(self.rot) else self.rot
        put(img, spr, x + dx, y + dy, s, a, self.anchor, rot)

# ---------------------------------------------------------------- vector drawing helper
class D:
    def __init__(self, d, k, im):
        self.d, self.k, self.im = d, k, im
    def _b(self, b):
        return [v * self.k for v in b]
    def ell(self, b, fill=None, ol=None, w=0):
        self.d.ellipse(self._b(b), fill=fill, outline=ol, width=max(0, int(w * self.k)))
    def rect(self, b, fill=None, r=0, ol=None, w=0):
        self.d.rounded_rectangle(self._b(b), radius=r * self.k, fill=fill, outline=ol, width=max(0, int(w * self.k)))
    def poly(self, pts, fill=None):
        self.d.polygon([(x * self.k, y * self.k) for x, y in pts], fill=fill)
    def line(self, pts, fill, w, caps=True):
        p = [(x * self.k, y * self.k) for x, y in pts]
        self.d.line(p, fill=fill, width=int(w * self.k), joint="curve")
        if caps:
            r = w * self.k / 2
            for x, y in (p[0], p[-1]):
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
    def arc(self, b, a0, a1, fill, w):
        self.d.arc(self._b(b), a0, a1, fill=fill, width=int(w * self.k))
    def pie(self, b, a0, a1, fill):
        self.d.pieslice(self._b(b), a0, a1, fill=fill)
    def text(self, xy, s, size, fill, kind="mont", w=800, anchor="mm"):
        self.d.text((xy[0] * self.k, xy[1] * self.k), s, font=font(kind, max(1, int(size * self.k)), w),
                    fill=fill, anchor=anchor)

def mk(w, h, fn, ss=3, unit=None):
    """Supersampled sprite. fn(D) draws in units where the width spans `unit` (default w)."""
    unit = unit or w
    im = Image.new("RGBA", (int(w * ss), int(h * ss)), (0, 0, 0, 0))
    fn(D(ImageDraw.Draw(im), w * ss / unit, im))
    return im.resize((int(w), int(h)), Image.LANCZOS)

# ---------------------------------------------------------------- icons (unit box 100 x 100*h/w)
def _cake(g, c):
    g.ell((8, 84, 92, 96), fill=(222, 226, 240))
    g.rect((16, 56, 84, 88), fill=(236, 140, 168), r=5)
    g.rect((14, 50, 86, 62), fill=CREAM, r=6)
    for x in (24, 44, 64, 78):
        g.ell((x - 4, 56, x + 4, 68), fill=CREAM)
    g.rect((28, 30, 72, 54), fill=(250, 186, 206), r=5)
    g.rect((26, 26, 74, 36), fill=CREAM, r=6)
    g.rect((47, 12, 53, 30), fill=CYAN, r=2)
    g.ell((45, 1, 55, 15), fill=YEL)
    for x, y, cc in ((30, 72, YEL), (50, 78, CYAN), (68, 70, GREEN), (40, 42, YEL), (60, 44, CYAN)):
        g.ell((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=cc)

def _feet(g, c):
    col = c or CREAM
    for ox, oy in ((0, 30), (42, 0)):
        g.ell((14 + ox, 30 + oy, 42 + ox, 70 + oy), fill=col)
        for i, (tx, r) in enumerate(((16, 5.5), (25, 4.5), (33, 4), (40, 3.5))):
            g.ell((tx + ox - r, 22 + oy - r + i * 1.5, tx + ox + r, 22 + oy + r + i * 1.5), fill=col)

def _brain(g, c):
    p, dk = (240, 160, 182), (206, 112, 142)
    g.rect((60, 68, 72, 99), fill=(214, 128, 150), r=4)
    g.ell((60, 58, 90, 86), fill=(222, 134, 160))
    for b in ((4, 28, 42, 70), (18, 8, 60, 50), (46, 8, 88, 50), (58, 28, 97, 68), (20, 38, 80, 78), (8, 18, 90, 72)):
        g.ell(b, fill=p)
    g.arc((30, 30, 70, 70), 200, 330, dk, 2.6)
    g.arc((14, 34, 40, 60), 170, 300, dk, 2.6)
    g.arc((52, 14, 80, 42), 190, 320, dk, 2.6)
    g.arc((64, 40, 90, 64), 250, 20, dk, 2.6)
    g.arc((22, 14, 46, 38), 200, 330, dk, 2.6)
    g.arc((40, 50, 70, 74), 10, 150, dk, 2.6)
    g.arc((8, 46, 30, 68), 60, 200, dk, 2.6)
    if c:
        hippo(g, c)

def hippo(g, c, w=5.0):
    g.line([(42, 56), (48, 62), (56, 63), (62, 58), (61, 52)], c, w)
    g.ell((38, 52, 46, 60), fill=c)

def _rec(g, c):
    g.rect((2, 18, 98, 82), fill=(30, 30, 40), r=14)
    g.ell((10, 34, 40, 66), fill=RED)
    g.text((70, 50), "REC", 22, WHITE, kind="mont", w=900)

def _kid(g, c):
    skin, hair, shirt = c
    g.ell((14, 70, 86, 120), fill=shirt)
    g.ell((18, 10, 82, 76), fill=skin)
    g.pie((14, 4, 86, 64), 180, 360, fill=hair)
    g.ell((34, 40, 42, 48), fill=INK); g.ell((58, 40, 66, 48), fill=INK)
    g.arc((38, 46, 62, 64), 20, 160, INK, 3)
    g.ell((22, 50, 32, 58), fill=(240, 150, 150)); g.ell((68, 50, 78, 58), fill=(240, 150, 150))

def _elephant(g, c):
    col = (156, 166, 196)
    for x in (34, 50, 66, 80):
        g.rect((x - 5, 62, x + 5, 92), fill=col, r=3)
    g.ell((26, 30, 94, 80), fill=col)
    g.line([(94, 50), (99, 62)], col, 3)
    g.ell((6, 22, 46, 62), fill=col)
    g.line([(12, 52), (6, 70), (12, 86), (18, 88)], col, 9)
    g.ell((22, 20, 52, 62), fill=(184, 192, 218))
    g.ell((14, 34, 20, 40), fill=INK)

def _blocks(g, c):
    for b, col, l in (((6, 54, 46, 94), RED, "A"), ((54, 54, 94, 94), CYAN, "B"), ((30, 12, 70, 52), YEL, "C")):
        g.rect(b, fill=col, r=5)
        g.text(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2 + 1), l, 28, WHITE if col != YEL else INK, kind="anton")

def _calendar(g, c):
    g.rect((8, 14, 92, 94), fill=WHITE, r=8)
    g.rect((8, 14, 92, 40), fill=RED, r=8)
    g.rect((8, 30, 92, 40), fill=RED)
    for x in (28, 50, 72):
        g.rect((x - 3, 6, x + 3, 22), fill=(80, 84, 104), r=3)
    if c:
        g.text((50, 68), str(c), 40, INK, kind="anton")

def _bulb(g, c):
    lit = bool(c)
    g.ell((20, 4, 80, 64), fill=YEL if lit else (96, 100, 126))
    g.poly([(34, 52), (66, 52), (62, 70), (38, 70)], fill=YEL if lit else (96, 100, 126))
    if lit:
        g.ell((32, 14, 48, 30), fill=(255, 246, 190))
    g.rect((36, 68, 64, 88), fill=(176, 182, 202), r=4)
    for y in (74, 81):
        g.line([(36, y), (64, y)], (130, 136, 160), 2, caps=False)
    g.rect((44, 88, 56, 95), fill=(130, 136, 160), r=3)

def _check(g, c):
    g.line([(16, 54), (40, 78), (86, 24)], c or GREEN, 14)

def _cross(g, c):
    g.line([(20, 20), (80, 80)], c or RED, 15); g.line([(80, 20), (20, 80)], c or RED, 15)

def _baby(g, c):
    skin = (247, 206, 172)
    g.ell((16, 66, 84, 130), fill=(150, 200, 240))
    g.ell((12, 8, 88, 82), fill=skin)
    g.arc((40, -2, 56, 16), 200, 520, (150, 96, 50), 3)
    shut = c == "sleep"
    if shut or c == "happy":
        g.arc((28, 38, 44, 50), 200, 340, INK, 3); g.arc((56, 38, 72, 50), 200, 340, INK, 3)
    else:
        g.ell((31, 38, 41, 50), fill=INK); g.ell((59, 38, 69, 50), fill=INK)
        g.ell((34, 40, 38, 44), fill=WHITE); g.ell((62, 40, 66, 44), fill=WHITE)
    g.ell((18, 50, 32, 62), fill=(246, 150, 150)); g.ell((68, 50, 82, 62), fill=(246, 150, 150))
    if c == "o":
        g.ell((44, 58, 56, 70), fill=(150, 50, 60))
    else:
        g.pie((40, 52, 60, 70), 0, 180, fill=(190, 70, 80))

def _apple(g, c):
    g.ell((10, 22, 56, 92), fill=RED); g.ell((44, 22, 90, 92), fill=RED)
    g.line([(50, 26), (54, 8)], (110, 70, 40), 5)
    g.ell((54, 8, 80, 24), fill=GREEN)

def _ball(g, c):
    g.ell((8, 8, 92, 92), fill=CYAN)
    g.arc((-30, 8, 54, 92), 300, 60, WHITE, 6); g.arc((46, 8, 130, 92), 120, 240, WHITE, 6)
    g.line([(8, 50), (92, 50)], YEL, 6, caps=False)

def _star(g, c):
    pts = []
    for i in range(10):
        r = 46 if i % 2 == 0 else 20
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((50 + r * math.cos(a), 52 + r * math.sin(a)))
    g.poly(pts, fill=c or YEL)

def _duck(g, c):
    g.ell((10, 44, 86, 92), fill=YEL)
    g.ell((50, 10, 88, 50), fill=YEL)
    g.poly([(86, 28), (99, 34), (86, 40)], fill=ORANGE)
    g.ell((70, 22, 76, 28), fill=INK)
    g.ell((24, 56, 56, 78), fill=(240, 200, 60))

def _mouse(g, c):
    col = c or (180, 184, 204)
    g.line([(84, 76), (95, 70), (99, 56), (94, 46)], (236, 150, 170), 3)
    g.ell((26, 40, 90, 88), fill=col)
    g.ell((4, 40, 48, 78), fill=col)
    g.ell((14, 18, 38, 44), fill=col); g.ell((18, 22, 34, 40), fill=(240, 170, 186))
    g.ell((30, 16, 56, 44), fill=col); g.ell((34, 20, 52, 40), fill=(240, 170, 186))
    g.ell((14, 52, 20, 58), fill=INK)
    g.ell((1, 58, 8, 65), fill=(236, 130, 150))
    for x in (40, 72):
        g.ell((x - 6, 84, x + 6, 92), fill=(236, 150, 170))

def _guinea(g, c):
    br, wh = (180, 110, 62), CREAM
    g.ell((10, 30, 96, 92), fill=br)
    g.ell((48, 32, 96, 84), fill=wh)
    g.ell((66, 30, 96, 66), fill=br)
    g.ell((4, 40, 50, 86), fill=br)
    g.ell((24, 30, 40, 46), fill=(150, 86, 50))
    g.ell((14, 54, 21, 61), fill=INK)
    g.ell((3, 64, 9, 70), fill=(150, 70, 70))
    for x in (30, 70):
        g.ell((x - 6, 86, x + 6, 94), fill=(236, 170, 150))

def _cone(g, c):
    g.rect((8, 84, 92, 96), fill=(60, 60, 70), r=3)
    g.poly([(50, 4), (80, 86), (20, 86)], fill=ORANGE)
    g.poly([(40, 32), (60, 32), (65, 46), (35, 46)], fill=WHITE)
    g.poly([(31, 58), (69, 58), (74, 72), (26, 72)], fill=WHITE)

def _trash(g, c):
    g.rect((20, 26, 80, 96), fill=(120, 126, 150), r=6)
    g.rect((12, 16, 88, 28), fill=(150, 156, 180), r=4)
    g.rect((40, 8, 60, 18), fill=(150, 156, 180), r=3)
    for x in (36, 50, 64):
        g.line([(x, 38), (x, 86)], (90, 96, 120), 4)

def _chest(g, c):
    g.rect((8, 46, 92, 92), fill=(150, 92, 52), r=6)
    g.rect((8, 22, 92, 50), fill=(176, 108, 62), r=14)
    for x in (20, 80):
        g.rect((x - 4, 22, x + 4, 92), fill=GOLD, r=2)
    g.rect((8, 46, 92, 52), fill=(120, 72, 40))
    g.rect((40, 40, 60, 64), fill=GOLD, r=4)
    g.ell((46, 46, 54, 54), fill=INK); g.rect((48, 50, 52, 60), fill=INK)

def _key(g, c):
    col = c or GOLD
    g.ell((4, 30, 44, 70), ol=col, w=9)
    g.rect((40, 45, 96, 55), fill=col, r=3)
    g.rect((72, 53, 78, 68), fill=col); g.rect((84, 53, 90, 72), fill=col)

def _lock(g, c):
    g.arc((24, 4, 76, 60), 180, 360, (176, 182, 202), 9)
    g.line([(28.5, 32), (28.5, 44)], (176, 182, 202), 9, caps=False)
    g.line([(71.5, 32), (71.5, 44)], (176, 182, 202), 9, caps=False)
    g.rect((14, 40, 86, 94), fill=c or GOLD, r=10)
    g.ell((44, 56, 56, 68), fill=INK); g.rect((47, 62, 53, 80), fill=INK)

def _warn(g, c):
    g.poly([(50, 6), (96, 90), (4, 90)], fill=YEL)
    g.text((50, 62), "!", 50, INK, kind="anton")

def _person(g, c):
    col = c or GREY
    g.ell((30, 4, 70, 44), fill=col)
    g.rect((14, 50, 86, 120), fill=col, r=30)

def _nz(g, c):
    col = c or (110, 196, 150)
    g.poly([(56, 2), (60, 12), (61, 22), (70, 28), (82, 30), (76, 38), (69, 44), (63, 51), (57, 47), (53, 39),
            (48, 30), (51, 20), (52, 10)], fill=col)
    g.poly([(52, 52), (58, 56), (52, 64), (44, 74), (34, 84), (22, 94), (10, 96), (8, 90), (16, 82), (26, 72),
            (36, 62), (46, 55)], fill=col)
    g.ell((15, 95, 21, 100), fill=col)

def _hourglass(g, c):
    g.rect((14, 4, 86, 12), fill=GOLD, r=3); g.rect((14, 88, 86, 96), fill=GOLD, r=3)
    g.poly([(22, 12), (78, 12), (54, 50), (78, 88), (22, 88), (46, 50)], fill=(190, 220, 250))
    g.poly([(32, 20), (68, 20), (52, 44), (48, 44)], fill=YEL)
    g.poly([(50, 62), (70, 86), (30, 86)], fill=YEL)

def _moon(g, c):
    g.ell((10, 10, 90, 90), fill=YEL)
    g.ell((34, 0, 108, 74), fill=(0, 0, 0, 0))

def _cloud(g, c):
    col = c or WHITE
    for b in ((6, 40, 46, 80), (26, 20, 70, 64), (52, 32, 92, 76), (20, 50, 80, 84)):
        g.ell(b, fill=col)

def _book(g, c):
    col = c or RED
    g.rect((10, 4, 90, 96), fill=col, r=5)
    g.rect((10, 4, 24, 96), fill=mix(col, (0, 0, 0), 0.25), r=5)
    g.rect((36, 20, 80, 30), fill=CREAM, r=3)

def _bell(g, c):
    g.pie((14, 14, 86, 100), 180, 360, fill=c or WHITE)
    g.rect((14, 56, 86, 76), fill=c or WHITE)
    g.rect((6, 72, 94, 82), fill=c or WHITE, r=4)
    g.ell((42, 80, 58, 96), fill=c or WHITE)
    g.ell((44, 6, 56, 18), fill=c or WHITE)

ICONS = dict(cake=_cake, feet=_feet, brain=_brain, rec=_rec, kid=_kid, elephant=_elephant, blocks=_blocks,
             calendar=_calendar, bulb=_bulb, check=_check, cross=_cross, baby=_baby, apple=_apple, ball=_ball,
             star=_star, duck=_duck, mouse=_mouse, guinea=_guinea, cone=_cone, trash=_trash, chest=_chest,
             key=_key, lock=_lock, warn=_warn, person=_person, nz=_nz, hourglass=_hourglass, moon=_moon,
             cloud=_cloud, book=_book, bell=_bell)
TALL = {"kid": 1.2, "baby": 1.3, "person": 1.2, "nz": 1.0}

_ic = {}
def icon(name, size, c=None):
    key = (name, size, c)
    if key not in _ic:
        hk = TALL.get(name, 1.0)
        _ic[key] = mk(size, int(size * hk), lambda g: ICONS[name](g, c), unit=100)
    return _ic[key]

# ---------------------------------------------------------------- shapes
_shc = {}
def card(w, h, fill=CREAM, r=24, ol=None, ow=0, shadow=True):
    key = ("card", w, h, fill, r, ol, ow, shadow)
    if key in _shc:
        return _shc[key]
    pad = 30 if shadow else 0
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        s = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle([pad, pad + 10, pad + w, pad + h + 10], r, fill=(0, 0, 0, 120))
        im.alpha_composite(s.filter(ImageFilter.GaussianBlur(14)))
    body = mk(w, h, lambda g: g.rect((0, 0, w - 1, h - 1), fill=fill, r=r, ol=ol, w=ow), ss=2)
    im.alpha_composite(body, (pad, pad))
    _shc[key] = im
    return im

def pill(text, size=40, bg=ORANGE, fg=WHITE, kind="mont", w=800, padx=None):
    key = ("pill", text, size, bg, fg, kind, w)
    if key in _shc:
        return _shc[key]
    f = font(kind, size, w)
    tw = f.getlength(text); asc, desc = f.getmetrics()
    padx = padx or int(size * 0.7)
    bw, bh = int(tw + 2 * padx), int(size * 1.7)
    im = mk(bw, bh, lambda g: g.rect((0, 0, bw - 1, bh - 1), fill=bg, r=bh / 2), ss=2)
    d = ImageDraw.Draw(im)
    d.text((bw / 2, bh / 2), text, font=f, fill=fg, anchor="mm")
    _shc[key] = im
    return im

def bubble(w, h, fill=WHITE, tail="bl", r=40):
    key = ("bub", w, h, fill, tail, r)
    if key in _shc:
        return _shc[key]
    th = 50
    def f(g):
        g.rect((0, 0, w - 1, h - 1), fill=fill, r=r)
        if tail == "bl":
            g.poly([(w * 0.18, h - 10), (w * 0.34, h - 10), (w * 0.12, h + th - 2)], fill=fill)
        elif tail == "br":
            g.poly([(w * 0.66, h - 10), (w * 0.82, h - 10), (w * 0.88, h + th - 2)], fill=fill)
        elif tail == "l":
            g.poly([(10, h * 0.4), (10, h * 0.62), (-th + 52, h * 0.7)], fill=fill)
    im = mk(w + 0, h + th, f, ss=2)
    _shc[key] = im
    return im

def thought(w, h, fill=WHITE):
    key = ("th", w, h, fill)
    if key in _shc:
        return _shc[key]
    def f(g):
        g.ell((w * 0.02, h * 0.1, w * 0.98, h * 0.8), fill=fill)
        for (cx, cy, r) in ((0.15, 0.25, 0.16), (0.4, 0.1, 0.18), (0.68, 0.12, 0.17), (0.88, 0.32, 0.13),
                            (0.82, 0.62, 0.15), (0.5, 0.72, 0.16), (0.18, 0.6, 0.15)):
            g.ell((w * (cx - r), h * (cy - r) * 1.0, w * (cx + r), h * (cy + r)), fill=fill)
        g.ell((w * 0.06, h * 0.86, w * 0.13, h * 0.93), fill=fill)
        g.ell((w * 0.0, h * 0.95, w * 0.04, h * 0.99), fill=fill)
    im = mk(w, h, f, ss=2)
    _shc[key] = im
    return im

def glow(r, col, strength=0.8):
    key = ("glow", r, col, strength)
    if key not in _shc:
        n = 2 * r
        yy, xx = np.mgrid[0:n, 0:n]
        d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
        a = np.clip(1 - d, 0, 1) ** 2 * 255 * strength
        arr = np.zeros((n, n, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = col
        arr[..., 3] = a.astype(np.uint8)
        _shc[key] = Image.fromarray(arr, "RGBA")
    return _shc[key]

# ---------------------------------------------------------------- photo / polaroid
_photo = {}
def polaroid(h, lang="es"):
    key = (h, lang)
    if key not in _photo:
        im = Image.open(f"/home/claude/thumb/photo_{lang}.png").convert("RGBA")
        _photo[key] = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    return _photo[key]

def dissolve(spr, p, seed=1, tile=20, spread=(260, 520)):
    """Fragments fly up-right and fade as p goes 0..1 (left edge first)."""
    w, h = spr.size
    if p <= 0:
        return spr, 0
    m = 560
    out = Image.new("RGBA", (w + m, h + m // 2), (0, 0, 0, 0))
    rnd = random.Random(seed)
    oy = m // 2
    for ty in range(0, h, tile):
        for tx in range(0, w, tile):
            r1, r2, r3 = rnd.random(), rnd.random(), rnd.random()
            delay = (1 - tx / w) * 0.45 + r1 * 0.15
            q = clamp((p - delay) / 0.4)
            if q >= 1:
                continue
            piece = spr.crop((tx, ty, min(w, tx + tile), min(h, ty + tile)))
            if q > 0:
                piece = with_alpha(piece, 1 - q)
            dx = q * (spread[0] + r2 * spread[1])
            dy = -q * (40 + r3 * 220)
            out.alpha_composite(piece, (int(tx + dx), int(ty + dy + oy)))
    return out, oy

# ---------------------------------------------------------------- characters
chars.STYLES["host"] = dict(skin=(236, 190, 152), hair=(60, 38, 26), top=(240, 128, 36), inner=(250, 240, 220),
                            pants=(40, 44, 62), shoes=(240, 240, 240), hair_style="daniel", open=True)
chars.STYLES["mama"] = dict(skin=(236, 196, 164), hair=(96, 54, 30), top=(64, 150, 160), inner=(240, 236, 226),
                            pants=(50, 50, 70), shoes=(40, 40, 40), hair_style="long", open=True, female=True)
chars.STYLES["nino"] = dict(skin=(242, 204, 172), hair=(130, 76, 34), top=(230, 92, 92), inner=(250, 240, 220),
                            pants=(60, 80, 140), shoes=(240, 240, 240), hair_style="daniel")
chars.STYLES["maori"] = dict(skin=(176, 120, 86), hair=(28, 22, 20), top=(60, 120, 170), inner=(240, 236, 226),
                             pants=(50, 50, 70), shoes=(40, 40, 40), hair_style="long", open=True, female=True)
chars.ARMS["present"] = ([(-100, -670), (-136, -530), (-140, -402)], [(100, -670), (220, -560), (360, -600)])

class Char:
    """Character element: poses = [(t, pose, expr), ...]."""
    def __init__(self, style, x, yfeet, s, t0, poses, t1=None, kind="up", look=0):
        self.style, self.x, self.y, self.s, self.t0, self.t1 = style, x, yfeet, s, t0, t1
        self.poses, self.kind, self.look = poses, kind, look

    def draw(self, img, t):
        r = anim(t, self.t0, self.t1, self.kind, 0.5)
        if not r:
            return
        dx, dy, sc, a = r
        pose, expr = self.poses[0][1], self.poses[0][2]
        for (tt, p, e) in self.poses:
            if t >= tt:
                pose, expr = p, e
        blink = ((t + self.x * 0.001) % 3.7) < 0.13
        spr = chars.draw_char(self.style, pose=pose, expr=expr, scale=self.s, blink=blink, look=self.look,
                              shadow=False)
        bob = 5 * math.sin(t * 1.7 + self.x)
        x = self.x + dx - chars.OX * self.s
        y = self.y + dy + bob - chars.OY * self.s
        put(img, spr, x, y, 1.0, a, "tl")

def head(style, size, expr="happy"):
    key = ("head", style, size, expr)
    if key not in _shc:
        s = chars.draw_char(style, pose="stand", expr=expr, scale=0.6, shadow=False)
        cx = chars.OX * 0.6
        crop = s.crop((int(cx - 112), 92, int(cx + 112), 316))
        _shc[key] = crop.resize((size, size), Image.LANCZOS)
    return _shc[key]

# ---------------------------------------------------------------- background
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W * 0.5) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.8)) ** 2)
    t = np.clip(d, 0, 1)[..., None]
    c0 = np.array([36, 42, 70], np.float32); c1 = np.array([12, 13, 24], np.float32)
    arr = c0 * (1 - t) + c1 * t
    arr += np.random.default_rng(3).normal(0, 1.6, arr.shape)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

PARTS = [(random.Random(i).random() * W, random.Random(i + 99).random() * H, 1.5 + random.Random(i + 7).random() * 3,
          8 + random.Random(i + 3).random() * 22, random.Random(i + 5).random() * 6.28) for i in range(46)]

def particles(img, t):
    d = ImageDraw.Draw(img)
    for x, y, r, sp, ph in PARTS:
        yy = (y - t * sp) % (H + 40) - 20
        xx = x + 18 * math.sin(t * 0.3 + ph)
        a = 0.18 + 0.14 * math.sin(t * 0.8 + ph)
        col = mix((26, 30, 50), (170, 200, 255), a)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=col)
