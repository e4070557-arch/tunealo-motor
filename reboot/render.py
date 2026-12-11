import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import importlib.util as _ilu, os as _os
_sp = _ilu.spec_from_file_location('look3d', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'engine', 'look3d.py'))
L3D = _ilu.module_from_spec(_sp); _sp.loader.exec_module(L3D)

W, H, FPS = 1080, 1920, 30
DUR = 72.594
OUT = os.environ.get("AOB_OUT", "/tmp/reboot_out")

ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"

_fc = {}
def anton(size):
    k = ("a", size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(ANTON, size)
    return _fc[k]

def mont(size, w=800):
    k = ("m", size, w)
    if k not in _fc:
        f = ImageFont.truetype(MONT, size)
        try:
            f.set_variation_by_axes([w])
        except Exception:
            pass
        _fc[k] = f
    return _fc[k]

CYAN = (127, 211, 255)
RED = (255, 59, 48)
AMBER = (255, 179, 71)
YEL = (255, 225, 77)
WHITE = (245, 245, 245)

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3

def gradient(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    a = np.array(top, float)[None, None, :]
    b = np.array(bottom, float)[None, None, :]
    g = a * (1 - t) + b * t
    g = np.repeat(g, W, axis=1)
    return Image.fromarray(g.astype(np.uint8), "RGB")

def radial(base, center, radius, color, strength):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / radius
    m = np.clip(1 - d, 0, 1) ** 2 * strength
    arr = np.asarray(base).astype(float)
    arr = arr * (1 - m[..., None]) + np.array(color, float)[None, None, :] * m[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")

# vignette + grain
_yy, _xx = np.mgrid[0:H, 0:W]
_d = np.sqrt(((_xx - W / 2) / (W * 0.75)) ** 2 + ((_yy - H / 2) / (H * 0.62)) ** 2)
VIG = np.clip(1.15 - _d * 0.75, 0.35, 1.0)[..., None].astype(np.float32)
_rng = np.random.default_rng(7)
GRAIN = [(_rng.normal(0, 3.5, (H // 2, W // 2))).astype(np.float32)]
GRAIN = [np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None] for g in GRAIN]

def text_layer(txt, font, fill, stroke=0, stroke_fill=(0, 0, 0), pad=40):
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), txt, font=font, fill=fill,
                            stroke_width=stroke, stroke_fill=stroke_fill)
    return im

def glow_text(txt, font, fill, glow_r=18, glow_a=1.0):
    t = text_layer(txt, font, fill, pad=glow_r * 3)
    g = t.filter(ImageFilter.GaussianBlur(glow_r))
    if glow_a != 1.0:
        a = g.getchannel("A").point(lambda v: int(v * glow_a))
        g.putalpha(a)
    out = Image.alpha_composite(g, t)
    out = Image.alpha_composite(out, g) if glow_a > 1 else out
    return out

def paste_center(img, layer, cx, cy, alpha=1.0):
    if alpha <= 0:
        return
    if alpha < 1:
        layer = layer.copy()
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
    img.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))

def with_alpha(layer, alpha):
    if alpha >= 1:
        return layer
    l = layer.copy()
    l.putalpha(l.getchannel("A").point(lambda v: int(v * max(0, alpha))))
    return l

def person(cx, cy, s, fill, rim, female=False, glow=True):
    """Silhouette on a full-frame RGBA layer with rim light and glow."""
    def shape(d, ox, col):
        if female:
            d.ellipse((cx - 92 * s + ox, cy - 95 * s, cx + 92 * s + ox, cy + 150 * s), fill=col)
            d.rounded_rectangle((cx - 100 * s + ox, cy - 20 * s, cx + 100 * s + ox, cy + 200 * s), 60 * s, fill=col)
        d.ellipse((cx - 72 * s + ox, cy - 82 * s, cx + 72 * s + ox, cy + 82 * s), fill=col)
        d.rectangle((cx - 30 * s + ox, cy + 60 * s, cx + 30 * s + ox, cy + 120 * s), fill=col)
        d.rounded_rectangle((cx - 175 * s + ox, cy + 105 * s, cx + 175 * s + ox, cy + 620 * s), int(140 * s), fill=col)
    rimL = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shape(ImageDraw.Draw(rimL), -7, rim + (255,))
    shape(ImageDraw.Draw(rimL), 7, rim + (255,))
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shape(ImageDraw.Draw(body), 0, fill + (255,))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if glow:
        g = rimL.filter(ImageFilter.GaussianBlur(40))
        g.putalpha(g.getchannel("A").point(lambda v: int(v * 0.55)))
        out = Image.alpha_composite(out, g)
    out = Image.alpha_composite(out, rimL)
    out = Image.alpha_composite(out, body)
    # fade the lower torso so it reads as a bust, not a capsule
    ys = np.arange(H)[:, None]
    f0, f1 = cy + 300 * s, cy + 560 * s
    m = np.clip(1 - (ys - f0) / (f1 - f0), 0, 1)
    a = np.asarray(out.getchannel("A")).astype(np.float32) * m
    out.putalpha(Image.fromarray(a.astype(np.uint8), "L"))
    return out

def dissolve(layer, amt, seed, strip=22, bbox=None):
    """Glitch-dissolve an RGBA layer: amt 0 = intact, 1 = gone."""
    if amt <= 0:
        return layer
    if amt >= 1:
        return None
    rng = random.Random(seed)
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = bbox or layer.getbbox() or (0, 0, 1, 1)
    out.alpha_composite(layer.crop((0, 0, layer.width, y0)), (0, 0))
    y = y0
    while y < y1:
        h = strip
        pr = rng.random()
        if pr > amt:
            sh = int((rng.random() * 2 - 1) * amt * 160)
            piece = layer.crop((0, y, layer.width, y + h))
            a = 1 - amt * 0.7
            piece = with_alpha(piece, a)
            if sh >= 0:
                if sh < layer.width:
                    out.alpha_composite(piece.crop((0, 0, layer.width - sh, h)), (sh, y))
            elif -sh < piece.width:
                out.alpha_composite(piece.crop((-sh, 0, piece.width, h)), (0, y))
        y += h
    return out

# ---------------- captions ----------------
PHRASES = [
    (0.00, 2.97, "Daniel ha vivido el mismo martes dos veces."),
    (3.37, 4.35, "Y la segunda vez,"),
    (4.73, 6.39, "alguien había desaparecido."),
    (7.30, 8.31, "Todo empezó normal."),
    (8.78, 10.32, "La alarma a las 7:14."),
    (10.78, 12.14, "El café quemado de siempre."),
    (12.53, 13.63, "El metro lleno."),
    (14.19, 19.35, "En la oficina, Marcos, su mejor amigo desde el colegio, le esperaba junto a la máquina de café,"),
    (19.66, 20.56, "como cada mañana."),
    (21.16, 23.30, "Esa noche, Daniel se durmió pronto."),
    (23.84, 25.04, "Y a las 7:14…"),
    (25.63, 27.24, "la alarma volvió a sonar."),
    (28.20, 28.84, "Martes,"),
    (29.11, 29.98, "1 de diciembre."),
    (30.47, 31.08, "Otra vez."),
    (31.60, 32.37, "El mismo café."),
    (32.80, 33.66, "El mismo metro."),
    (34.14, 35.84, "Las mismas noticias en la radio,"),
    (36.12, 37.44, "palabra por palabra."),
    (38.01, 39.98, "Pero la mesa de Marcos estaba vacía."),
    (40.45, 41.21, "Sin ordenador."),
    (41.57, 42.33, "Sin fotos."),
    (42.70, 43.44, "Sin su taza."),
    (44.05, 46.06, "Daniel preguntó por él a todo el mundo."),
    (46.52, 48.62, "Nadie había oído nunca ese nombre."),
    (49.24, 52.84, "Esa noche buscó en su móvil siete años de mensajes con Marcos."),
    (53.34, 53.80, "El chat"),
    (54.10, 54.94, "estaba vacío."),
    (55.72, 58.91, "Solo queda una persona que conocía a Marcos tanto como él:"),
    (59.47, 60.02, "su hermana,"),
    (60.37, 60.80, "Lucía."),
    (61.50, 63.54, "¿Daniel debe contárselo a Lucía…"),
    (63.80, 64.79, "o investigar solo,"),
    (65.09, 66.53, "por si ella también lo ha olvidado?"),
    (67.23, 70.07, "Escribe Lucía o Solo en los comentarios."),
    (70.53, 72.59, "Mañana, la historia continúa."),
]
CAP_FONT = mont(66, 850)
CAP_MAXW = 900
CAP_LH = 84
CAP_Y = 1360

def _chunks(words):
    # split long phrases into chunks of max ~3 lines
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) > 34:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out

CAPS = []  # (start, end, words, word_times)
def build_caps(phrases, dur):
    CAPS.clear()
    for i, (s, e, txt) in enumerate(phrases):
        _cap_one(phrases, i, s, e, txt, dur)

def _cap_one(PHRASES, i, s, e, txt, DUR):
    nxt = PHRASES[i + 1][0] if i + 1 < len(PHRASES) else DUR
    words = txt.upper().split()
    lens = [len(w) + 1 for w in words]
    tot = sum(lens)
    times, acc = [], 0
    for L in lens:
        times.append(s + (e - s) * acc / tot)
        acc += L
    chunks = _chunks(words)
    idx = 0
    for ci, ch in enumerate(chunks):
        cs = times[idx]
        ce = times[idx + len(ch)] if idx + len(ch) < len(words) else min(nxt, e + 0.6)
        CAPS.append((cs, ce, ch, times[idx: idx + len(ch)]))
        idx += len(ch)

build_caps(PHRASES, DUR)

def draw_caption(img, t):
    cur = None
    for c in CAPS:
        if c[0] - 0.03 <= t < c[1]:
            cur = c
    if not cur:
        return
    s, e, words, wt = cur
    d = ImageDraw.Draw(img)
    space = d.textlength(" ", font=CAP_FONT)
    lines, line, lw = [], [], 0
    for i, w in enumerate(words):
        wl = d.textlength(w, font=CAP_FONT)
        if line and lw + space + wl > CAP_MAXW:
            lines.append((line, lw)); line, lw = [], 0
        line.append((i, w, wl)); lw += (space if lw else 0) + wl
    if line:
        lines.append((line, lw))
    pop = ease((t - s) / 0.12)
    y0 = CAP_Y - (len(lines) * CAP_LH) / 2 + (1 - pop) * 18
    active = max([i for i, tt in enumerate(wt) if tt <= t] or [0])
    for li, (ln, lw) in enumerate(lines):
        x = W / 2 - lw / 2
        y = y0 + li * CAP_LH
        for i, w, wl in ln:
            col = YEL if i == active else WHITE
            d.text((x, y), w, font=CAP_FONT, fill=col, stroke_width=9, stroke_fill=(0, 0, 0))
            x += wl + space

HUD_T = text_layer("REINICIO", anton(70), WHITE, stroke=4)
HUD_1 = text_layer("EPISODIO 1  ·  BUCLE 1", mont(28, 700), CYAN, stroke=3)
HUD_2 = text_layer("EPISODIO 1  ·  BUCLE 2", mont(28, 700), RED, stroke=3)

def draw_hud(img, t):
    paste_center(img, HUD_T, W / 2, 255)
    if t < 23.84:
        paste_center(img, HUD_1, W / 2, 322)
    else:
        a = 1.0 if t > 24.6 or int(t * 12) % 2 == 0 else 0.0
        paste_center(img, HUD_2, W / 2, 322, a)

# ---------------- scenes ----------------
class Scene:
    def __init__(self, start, end):
        self.start, self.end = start, end
    def prepare(self):
        pass
    def frame(self, lt, t, fi):
        raise NotImplementedError

def dark_bg():
    return gradient((6, 8, 14), (14, 19, 30))

class Hook(Scene):
    def prepare(self):
        self.bg = dark_bg().convert("RGBA")
        f = anton(250)
        self.white = text_layer("MARTES", f, WHITE)
        self.red = text_layer("MARTES", f, RED + (200,))
        self.cyan = text_layer("MARTES", f, CYAN + (200,))
        self.x2 = glow_text("× 2", anton(220), RED, 22)
        self.p = person(540, 620, 1.0, (16, 20, 28), (150, 170, 200))
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        if lt < 3.3:
            a = ease(lt / 0.3) * (1 - ease((lt - 3.0) / 0.3))
            g = 8 + (24 if (fi % 17 in (0, 1)) else 0)
            paste_center(img, self.red, 540 - g, 640, a)
            paste_center(img, self.cyan, 540 + g, 640, a)
            paste_center(img, self.white, 540, 640, a)
            if lt > 1.5:
                sc = 1 + 0.5 * (1 - ease((lt - 1.5) / 0.18))
                x2 = self.x2.resize((int(self.x2.width * sc), int(self.x2.height * sc)))
                paste_center(img, x2, 540, 900, ease((lt - 1.5) / 0.12) * (1 - ease((lt - 3.0) / 0.3)))
        else:
            a = ease((lt - 3.3) / 0.5)
            amt = clamp((lt - 4.9) / 1.4)
            layer = dissolve(self.p, amt, fi)
            if layer is not None:
                img.alpha_composite(with_alpha(layer, a))
            if lt > 6.2:
                q = glow_text("?", anton(200), (90, 100, 120), 20)
                paste_center(img, q, 540, 780, ease((lt - 6.2) / 0.4) * 0.8)
        return img

class Alarm(Scene):
    def __init__(self, s, e, ring_at, again=False):
        super().__init__(s, e); self.ring_at = ring_at; self.again = again
    def prepare(self):
        bg = dark_bg()
        if self.again:
            bg = radial(bg, (540, 720), 700, (90, 10, 10), 0.6)
        self.bg = bg.convert("RGBA")
        body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(body)
        d.rounded_rectangle((230, 520, 850, 920), 70, fill=(28, 33, 45), outline=(52, 62, 80), width=8)
        d.rounded_rectangle((290, 580, 790, 860), 30, fill=(8, 10, 14))
        d.rounded_rectangle((300, 910, 360, 960), 14, fill=(28, 33, 45))
        d.rounded_rectangle((720, 910, 780, 960), 14, fill=(28, 33, 45))
        d.rounded_rectangle((470, 490, 610, 525), 12, fill=(60, 70, 90))
        self.body = body
        f = anton(230)
        self.d7 = glow_text("7", f, RED, 22)
        self.d14 = glow_text("14", f, RED, 22)
        self.col = glow_text(":", f, RED, 22)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        ringing = t >= self.ring_at
        dx = int(math.sin(lt * 55) * 12) if ringing else 0
        dy = int(math.cos(lt * 47) * 5) if ringing else 0
        if self.again and not ringing and fi % 11 in (0, 1, 2):
            dx = random.Random(fi).randint(-30, 30)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.alpha_composite(self.body, (0, 0))
        paste_center(layer, self.d7, 410, 722)
        if int(lt * 2) % 2 == 0:
            paste_center(layer, self.col, 505, 712)
        paste_center(layer, self.d14, 640, 722)
        img.alpha_composite(layer, (dx, dy))
        if ringing:
            d = ImageDraw.Draw(img)
            for k in range(3):
                ph = ((t - self.ring_at) * 2.2 + k / 3) % 1
                r = 300 + ph * 160
                a = int(255 * (1 - ph))
                col = (RED if self.again else (255, 220, 200)) + (a,)
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                od = ImageDraw.Draw(ov)
                od.arc((540 - r + dx, 720 - r, 540 + r + dx, 720 + r), 200, 250, fill=col, width=12)
                od.arc((540 - r + dx, 720 - r, 540 + r + dx, 720 + r), 290, 340, fill=col, width=12)
                img.alpha_composite(ov)
        if self.again and lt < 1.6 and fi % 9 < 2:
            ov = Image.new("RGBA", (W, H), (255, 40, 40, 40))
            img.alpha_composite(ov)
        return img

class Coffee(Scene):
    def __init__(self, s, e, again=False):
        super().__init__(s, e); self.again = again
    def prepare(self):
        bg = dark_bg()
        bg = radial(bg, (540, 760), 650, (60, 40, 25), 0.7)
        if self.again:
            bg = radial(bg, (540, 760), 800, (90, 10, 10), 0.35)
        self.bg = bg.convert("RGBA")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rectangle((0, 960, W, 1000), fill=(32, 26, 22))
        d.ellipse((340, 930, 740, 990), fill=(20, 16, 14))
        d.ellipse((610, 700, 790, 880), outline=(225, 220, 210), width=34)
        d.rounded_rectangle((380, 620, 700, 960), 40, fill=(232, 228, 218))
        d.ellipse((380, 595, 700, 660), fill=(232, 228, 218))
        d.ellipse((400, 605, 680, 652), fill=(48, 26, 12))
        d.rounded_rectangle((380, 760, 700, 790), 0, fill=(200, 60, 50))
        self.mug = L
        self.tag = glow_text("× 2", anton(110), RED, 16) if self.again else None
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.mug)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for k, bx in enumerate((470, 540, 610)):
            pts = []
            for y in range(590, 330, -8):
                u = (590 - y) / 260
                x = bx + 28 * math.sin(y / 38 + lt * 3.2 + k * 2) * (0.4 + u)
                pts.append((x, y))
            for j in range(len(pts) - 1):
                u = j / len(pts)
                a = int(150 * (1 - u) * min(1, lt / 0.4))
                d.line([pts[j], pts[j + 1]], fill=(200, 200, 200, a), width=12)
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(3)))
        if self.tag:
            paste_center(img, self.tag, 800, 520, ease(lt / 0.15))
        return img

class Metro(Scene):
    def __init__(self, s, e, again=False):
        super().__init__(s, e); self.again = again
    def prepare(self):
        bg = dark_bg()
        if self.again:
            bg = radial(bg, (540, 760), 800, (90, 10, 10), 0.35)
        self.bg = bg.convert("RGBA")
        per = 290
        n = 5
        self.period = per * n
        strip = Image.new("RGBA", (W + self.period + per, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(strip)
        d.rectangle((0, 20, strip.width, 500), fill=(40, 48, 64))
        d.rectangle((0, 420, strip.width, 445), fill=(200, 45, 45))
        rng = random.Random(3)
        heads = []
        for i in range(n):
            heads.append([(rng.randint(30, 200), rng.uniform(0.75, 1.0)) for _ in range(rng.randint(2, 3))])
        for i in range(strip.width // per + 1):
            x = i * per + 30
            d.rounded_rectangle((x, 90, x + 230, 360), 24, fill=(232, 214, 160))
            for hx, s in heads[i % n]:
                cx = x + hx
                d.ellipse((cx - 30 * s, 190 - 30 * s + 40, cx + 30 * s, 190 + 30 * s + 40), fill=(30, 30, 38))
                d.rounded_rectangle((cx - 55 * s, 270, cx + 55 * s, 360), 30, fill=(30, 30, 38))
            d.rectangle((x - 8, 90, x - 2, 360), fill=(28, 34, 46))
        self.strip = strip
        self.tag = glow_text("× 2", anton(110), RED, 16) if self.again else None
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1000, W, 1040), fill=(230, 200, 40))
        d.rectangle((0, 1040, W, 1200), fill=(22, 24, 30))
        off = int(lt * 1500) % self.period
        crop = self.strip.crop((off, 0, off + W, 520))
        img.alpha_composite(crop, (0, 470))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        rng = random.Random(fi)
        for _ in range(10):
            y = rng.randint(480, 990)
            x = rng.randint(-200, W)
            od.line((x, y, x + rng.randint(150, 400), y), fill=(255, 255, 255, 60), width=3)
        img.alpha_composite(ov)
        if self.tag:
            paste_center(img, self.tag, 800, 420, ease(lt / 0.15))
        return img

class Office(Scene):
    def prepare(self):
        bg = gradient((8, 12, 20), (18, 26, 40))
        bg = radial(bg, (640, 700), 600, (30, 70, 100), 0.5)
        self.bg = bg.convert("RGBA")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rectangle((0, 1060, W, 1200), fill=(16, 20, 28))
        d.rounded_rectangle((120, 470, 380, 1060), 20, fill=(34, 41, 55), outline=(55, 66, 86), width=5)
        d.rounded_rectangle((150, 510, 350, 640), 12, fill=(10, 14, 20))
        d.rounded_rectangle((185, 720, 315, 760), 10, fill=(22, 26, 34))
        d.rectangle((235, 760, 265, 800), fill=(60, 66, 80))
        d.rounded_rectangle((210, 860, 290, 940), 10, fill=(230, 226, 216))
        d.rectangle((150, 960, 350, 975), fill=(22, 26, 34))
        self.machine = L
        self.marcos = person(700, 640, 0.95, (12, 15, 22), CYAN)
        self.name = glow_text("MARCOS", anton(96), CYAN, 18)
        self.sub = text_layer("SU MEJOR AMIGO", mont(32, 700), WHITE, stroke=3)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.machine)
        d = ImageDraw.Draw(img)
        on = (fi // 15) % 2 == 0
        d.ellipse((170, 670, 190, 690), fill=(60, 220, 120) if on else (20, 60, 35))
        d.ellipse((205, 670, 225, 690), fill=(255, 170, 40))
        breath = int(math.sin(lt * 2.2) * 4)
        img.alpha_composite(self.marcos, (0, breath))
        a = ease((lt - 0.5) / 0.3)
        paste_center(img, self.name, 700, 425 - (1 - a) * 20, a)
        paste_center(img, self.sub, 700, 500, ease((lt - 1.4) / 0.3))
        return img

class Night(Scene):
    def prepare(self):
        bg = gradient((4, 6, 14), (10, 14, 30))
        self.bg = bg.convert("RGBA")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rectangle((290, 440, 790, 960), fill=(14, 22, 48))
        moon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        md = ImageDraw.Draw(moon)
        md.ellipse((560, 510, 700, 650), fill=(235, 235, 220, 255))
        g = moon.filter(ImageFilter.GaussianBlur(30))
        L = Image.alpha_composite(L, g)
        L = Image.alpha_composite(L, moon)
        d = ImageDraw.Draw(L)
        d.ellipse((600, 500, 730, 630), fill=(14, 22, 48))
        d.rectangle((280, 430, 800, 970), outline=(40, 46, 62), width=22)
        d.rectangle((530, 440, 550, 960), fill=(40, 46, 62))
        d.rectangle((290, 690, 790, 710), fill=(40, 46, 62))
        d.rectangle((0, 1030, W, 1200), fill=(18, 20, 30))
        d.rounded_rectangle((120, 960, 960, 1060), 30, fill=(30, 36, 56))
        d.rounded_rectangle((150, 920, 380, 990), 30, fill=(200, 205, 220))
        self.win = L
        rng = random.Random(5)
        self.stars = [(rng.randint(300, 780), rng.randint(450, 950), rng.random() * 6) for _ in range(22)]
        self.z = text_layer("Z", anton(80), (180, 190, 220))
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.win)
        d = ImageDraw.Draw(img)
        for x, y, ph in self.stars:
            if 530 <= x <= 550 or 690 <= y <= 710 or (560 < x < 700 and 510 < y < 650):
                continue
            b = int(140 + 110 * math.sin(lt * 3 + ph))
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(b, b, b))
        for k in range(3):
            ph = (lt * 0.45 + k / 3) % 1
            sc = 0.5 + ph * 0.8
            z = self.z.resize((int(self.z.width * sc), int(self.z.height * sc)))
            paste_center(img, z, 300 + ph * 140, 900 - ph * 330, math.sin(ph * math.pi) * 0.9)
        return img

class Calendar(Scene):
    def prepare(self):
        bg = dark_bg()
        bg = radial(bg, (540, 720), 700, (70, 10, 10), 0.5)
        self.bg = bg.convert("RGBA")
        P = Image.new("RGBA", (460, 540), (0, 0, 0, 0))
        d = ImageDraw.Draw(P)
        d.rounded_rectangle((0, 20, 460, 540), 26, fill=(241, 237, 228))
        d.rounded_rectangle((0, 20, 460, 150), 26, fill=(214, 48, 40))
        d.rectangle((0, 110, 460, 150), fill=(214, 48, 40))
        d.text((230, 85), "MARTES", font=mont(58, 850), fill=WHITE, anchor="mm")
        d.text((230, 330), "1", font=anton(280), fill=(24, 24, 28), anchor="mm")
        d.text((230, 490), "DICIEMBRE", font=mont(44, 800), fill=(60, 60, 66), anchor="mm")
        for x in (110, 230, 350):
            d.ellipse((x - 16, 4, x + 16, 36), fill=(30, 30, 36))
        self.page = P
        st = Image.new("RGBA", (620, 220), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((10, 10, 610, 210), 24, outline=RED, width=14)
        sd.text((310, 112), "OTRA VEZ", font=anton(140), fill=RED, anchor="mm")
        self.stamp = st.rotate(12, expand=True, resample=Image.BICUBIC)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        shake = 0
        st_t = 2.27
        if st_t <= lt < st_t + 0.25:
            shake = int(math.sin(lt * 90) * 14)
        paste_center(img, self.page, 540 + shake, 740)
        if lt < 0.9:
            u = ease(lt / 0.8)
            top = self.page.rotate(-28 * u, expand=True, resample=Image.BICUBIC)
            paste_center(img, top, 540 + 260 * u, 740 - 900 * u, 1 - u * 0.6)
        if lt >= st_t:
            u = ease((lt - st_t) / 0.15)
            sc = 1.7 - 0.7 * u
            s = self.stamp.resize((int(self.stamp.width * sc), int(self.stamp.height * sc)))
            paste_center(img, s, 540, 760, u)
        return img

class Radio(Scene):
    def prepare(self):
        bg = dark_bg()
        bg = radial(bg, (540, 760), 650, (60, 40, 25), 0.6)
        bg = radial(bg, (540, 760), 800, (90, 10, 10), 0.3)
        self.bg = bg.convert("RGBA")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.line((720, 560, 860, 380), fill=(150, 150, 160), width=8)
        d.rounded_rectangle((210, 560, 870, 980), 50, fill=(92, 60, 40), outline=(60, 38, 24), width=8)
        d.ellipse((260, 620, 560, 920), fill=(40, 28, 20))
        for yy in range(640, 910, 26):
            for xx in range(280, 545, 26):
                if (xx - 410) ** 2 + (yy - 770) ** 2 < 135 ** 2:
                    d.ellipse((xx - 6, yy - 6, xx + 6, yy + 6), fill=(20, 14, 10))
        d.rounded_rectangle((600, 630, 820, 760), 16, fill=(230, 210, 150))
        for k in range(12):
            x = 615 + k * 17
            d.line((x, 690 if k % 2 else 675, x, 745), fill=(80, 60, 40), width=3)
        d.ellipse((620, 810, 700, 890), fill=(50, 34, 24))
        d.ellipse((730, 810, 810, 890), fill=(50, 34, 24))
        self.radio = L
        b = Image.new("RGBA", (560, 100), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.rounded_rectangle((0, 0, 560, 100), 50, fill=RED)
        bd.text((280, 52), "IGUAL QUE AYER", font=mont(44, 850), fill=WHITE, anchor="mm")
        self.badge = b
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.radio)
        d = ImageDraw.Draw(img)
        nx = 640 + (math.sin(lt * 0.8) * 0.5 + 0.5) * 150
        d.line((nx, 640, nx, 750), fill=RED, width=5)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for k in range(3):
            ph = (lt * 1.6 + k / 3) % 1
            r = 360 + ph * 160
            a = int(200 * (1 - ph))
            od.arc((540 - r, 770 - r, 540 + r, 770 + r), 150, 210, fill=(255, 230, 190, a), width=10)
            od.arc((540 - r, 770 - r, 540 + r, 770 + r), 330, 30, fill=(255, 230, 190, a), width=10)
        img.alpha_composite(ov)
        if lt > 1.98:
            u = ease((lt - 1.98) / 0.18)
            paste_center(img, self.badge, 540, 470 + (1 - u) * 30, u)
        return img

class EmptyDesk(Scene):
    def prepare(self):
        bg = gradient((8, 12, 20), (18, 26, 40))
        bg = radial(bg, (540, 780), 600, (30, 60, 90), 0.4)
        self.bg = bg.convert("RGBA")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rectangle((0, 1080, W, 1200), fill=(16, 20, 28))
        d.rectangle((150, 880, 930, 920), fill=(46, 52, 66))
        d.rectangle((180, 920, 210, 1080), fill=(36, 42, 54))
        d.rectangle((870, 920, 900, 1080), fill=(36, 42, 54))
        self.desk = L
        def lay():
            return Image.new("RGBA", (W, H), (0, 0, 0, 0))
        mon = lay(); d = ImageDraw.Draw(mon)
        d.rounded_rectangle((330, 560, 710, 820), 16, fill=(20, 24, 32))
        d.rectangle((350, 580, 690, 800), fill=(50, 110, 170))
        d.rectangle((370, 610, 560, 630), fill=(140, 190, 230))
        d.rectangle((370, 650, 640, 665), fill=(100, 160, 210))
        d.rectangle((370, 685, 600, 700), fill=(100, 160, 210))
        d.rectangle((495, 820, 545, 860), fill=(20, 24, 32))
        d.rounded_rectangle((440, 855, 600, 880), 8, fill=(20, 24, 32))
        ph = lay(); d = ImageDraw.Draw(ph)
        d.rectangle((745, 720, 875, 880), fill=(176, 141, 87))
        d.rectangle((760, 735, 860, 865), fill=(200, 220, 235))
        for cx in (790, 832):
            d.ellipse((cx - 16, 765, cx + 16, 797), fill=(60, 70, 90))
            d.rounded_rectangle((cx - 24, 800, cx + 24, 865), 18, fill=(60, 70, 90))
        mug = lay(); d = ImageDraw.Draw(mug)
        d.ellipse((265, 800, 315, 850), outline=(225, 220, 210), width=12)
        d.rounded_rectangle((200, 780, 285, 880), 14, fill=(232, 228, 218))
        d.text((242, 830), "M", font=anton(44), fill=(200, 60, 50), anchor="mm")
        plate = lay(); d = ImageDraw.Draw(plate)
        d.rounded_rectangle((420, 925, 660, 990), 10, fill=(176, 141, 87))
        d.text((540, 958), "MARCOS", font=anton(44), fill=(40, 30, 20), anchor="mm")
        self.items = [(mon, 2.44), (ph, 3.56), (mug, 4.69), (plate, 5.35)]
        self.outl = []
        for it, _ in self.items:
            bb = it.getbbox()
            o = lay(); od = ImageDraw.Draw(o)
            x0, y0, x1, y1 = bb
            for x in range(x0, x1, 24):
                od.line((x, y0, min(x + 12, x1), y0), fill=(120, 140, 170, 110), width=3)
                od.line((x, y1, min(x + 12, x1), y1), fill=(120, 140, 170, 110), width=3)
            for y in range(y0, y1, 24):
                od.line((x0, y, x0, min(y + 12, y1)), fill=(120, 140, 170, 110), width=3)
                od.line((x1, y, x1, min(y + 12, y1)), fill=(120, 140, 170, 110), width=3)
            self.outl.append(o)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.desk)
        for k, (it, at) in enumerate(self.items):
            amt = clamp((lt - at) / 0.35)
            if amt > 0.5:
                img.alpha_composite(with_alpha(self.outl[k], ease((amt - 0.5) / 0.5)))
            L = dissolve(it, amt, fi * 7 + k)
            if L is not None:
                if amt == 0 and fi % 23 == k:
                    L = with_alpha(L, 0.6)
                img.alpha_composite(L)
        return img

class Nobody(Scene):
    def prepare(self):
        bg = gradient((8, 10, 16), (16, 20, 30))
        self.bg = bg.convert("RGBA")
        self.ppl = []
        for i, x in enumerate((150, 345, 540, 735, 930)):
            s = 0.6 if i != 2 else 0.66
            self.ppl.append((person(x, 760, s, (22, 27, 38), (90, 104, 130), female=(i in (1, 4)), glow=False), x))
        b = Image.new("RGBA", (110, 130), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.ellipse((5, 5, 105, 105), fill=WHITE)
        bd.polygon([(40, 95), (70, 95), (50, 125)], fill=WHITE)
        bd.text((55, 56), "?", font=anton(70), fill=(20, 20, 26), anchor="mm")
        self.bubble = b
        self.title = glow_text("¿MARCOS?", anton(120), WHITE, 16)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        nb = lt >= 2.47
        for i, (p, x) in enumerate(self.ppl):
            dx = int(math.sin(lt * 14 + i) * 10) if nb and lt < 4.2 else 0
            img.alpha_composite(p, (dx, 0))
            bt = 0.2 + i * 0.28
            if lt > bt:
                u = ease((lt - bt) / 0.15)
                paste_center(img, self.bubble, x + dx, 610 - (1 - u) * 30, u)
        if not nb:
            paste_center(img, self.title, 540, 450, ease(lt / 0.25))
        else:
            L = dissolve(self.title, clamp((lt - 2.47) / 1.6) * 0.85, fi, strip=14)
            if L is not None:
                paste_center(img, L, 540, 450, 1 - clamp((lt - 2.47) / 1.6) * 0.6)
            u = ease((lt - 2.47) / 0.25)
            d = ImageDraw.Draw(img)
            d.line((300, 455, 300 + 480 * u, 445), fill=RED, width=14)
        return img

class Phone(Scene):
    MSGS = [("l", "¿café a las 9?"), ("r", "voy"), ("l", "guárdame sitio"), ("r", "jajaja"),
            ("l", "¿partido el sábado?"), ("r", "obvio"), ("l", "feliz cumple tío"), ("r", "te debo una"),
            ("l", "¿has visto esto?"), ("r", "llego tarde"), ("l", "eres un crack"), ("r", "mañana hablamos"),
            ("l", "¿cena el viernes?"), ("r", "dale"), ("l", "como en el cole"), ("r", "😂")]
    def prepare(self):
        bg = dark_bg()
        bg = radial(bg, (540, 730), 600, (25, 60, 70), 0.5)
        self.bg = bg.convert("RGBA")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rounded_rectangle((290, 400, 790, 1220), 70, fill=(12, 12, 14), outline=(60, 62, 70), width=8)
        self.phone = L
        sw, sh = 450, 780
        self.sw, self.sh = sw, sh
        f = mont(28, 600)
        chat = []
        y = 0
        rng = random.Random(9)
        for k in range(3):
            for side, txt in self.MSGS:
                if txt == "😂":
                    txt = "jaja"
                tw = int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(txt, font=f))
                bw = tw + 48
                x0 = 20 if side == "l" else sw - 20 - bw
                b = Image.new("RGBA", (bw, 64), (0, 0, 0, 0))
                bd = ImageDraw.Draw(b)
                col = (36, 44, 52) if side == "l" else (22, 92, 78)
                bd.rounded_rectangle((0, 0, bw, 64), 22, fill=col)
                bd.text((24, 32), txt, font=f, fill=(235, 240, 240), anchor="lm")
                chat.append((b, x0, y, rng.random()))
                y += 82
        self.chat = chat
        self.chat_h = y
        hd = Image.new("RGBA", (sw, 100), (24, 34, 40, 255))
        hdd = ImageDraw.Draw(hd)
        hdd.ellipse((22, 22, 78, 78), fill=CYAN)
        hdd.text((50, 52), "M", font=anton(36), fill=(20, 30, 40), anchor="mm")
        hdd.text((98, 36), "Marcos", font=mont(32, 750), fill=WHITE, anchor="lm")
        hdd.text((98, 72), "7 años de mensajes", font=mont(22, 500), fill=(150, 165, 175), anchor="lm")
        self.head = hd
        self.empty = text_layer("No hay mensajes", mont(32, 600), (140, 150, 160))
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.phone)
        scr = Image.new("RGBA", (self.sw, self.sh), (11, 20, 26, 255))
        off = -self.chat_h + self.sh + 60 + lt * 170
        gone_at = 4.1
        for b, x, y, r in self.chat:
            yy = int(y + off)
            if yy < 60 or yy > self.sh:
                continue
            amt = clamp((lt - gone_at - r * 0.5) / 0.25)
            L = b if amt == 0 else dissolve(b, amt, fi + int(r * 1000), strip=8)
            if L is not None:
                scr.alpha_composite(L, (x, yy))
        scr.alpha_composite(self.head, (0, 0))
        if lt > 4.86:
            paste_center(scr, self.empty, self.sw / 2, self.sh / 2 + 20, ease((lt - 4.86) / 0.3))
        mask = Image.new("L", (self.sw, self.sh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, self.sw, self.sh), 46, fill=255)
        img.paste(scr, (315, 420), mask)
        return img

class Lucia(Scene):
    def prepare(self):
        bg = gradient((10, 7, 6), (22, 14, 10))
        bg = radial(bg, (540, 720), 650, (120, 70, 20), 0.55)
        self.bg = bg.convert("RGBA")
        self.p = person(540, 740, 1.0, (14, 10, 8), AMBER, female=True)
        self.name = glow_text("LUCÍA", anton(120), AMBER, 20)
        self.sub = text_layer("SU HERMANA", mont(34, 700), WHITE, stroke=3)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        a = ease(lt / 1.4)
        img.alpha_composite(with_alpha(self.p, a), (0, int((1 - a) * 30)))
        if lt > 3.75:
            paste_center(img, self.sub, 540, 560, ease((lt - 3.75) / 0.25))
        if lt > 4.65:
            u = ease((lt - 4.65) / 0.2)
            paste_center(img, self.name, 540, 480 - (1 - u) * 20, u)
        return img

class Choice(Scene):
    def card(self, letter, word, sub, col):
        c = Image.new("RGBA", (400, 440), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, 400, 440), 36, fill=(int(col[0] * 0.18), int(col[1] * 0.18), int(col[2] * 0.18), 235),
                            outline=col, width=8)
        d.ellipse((150, 36, 250, 136), fill=col)
        d.text((200, 88), letter, font=anton(70), fill=(14, 14, 18), anchor="mm")
        d.text((200, 230), word, font=anton(110), fill=col, anchor="mm")
        y = 330
        for line in sub:
            d.text((200, y), line, font=mont(30, 650), fill=WHITE, anchor="mm")
            y += 42
        g = Image.new("RGBA", (480, 520), (0, 0, 0, 0))
        g.alpha_composite(c, (40, 40))
        gl = g.filter(ImageFilter.GaussianBlur(22))
        gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.6)))
        return Image.alpha_composite(gl, g)
    def prepare(self):
        self.bg = dark_bg().convert("RGBA")
        self.title = glow_text("¿QUÉ HACE DANIEL?", anton(104), WHITE, 14)
        self.a = self.card("A", "LUCÍA", ["Contárselo", "a su hermana"], AMBER)
        self.b = self.card("B", "SOLO", ["Investigar", "sin nadie"], CYAN)
        vs = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        vd = ImageDraw.Draw(vs)
        vd.ellipse((0, 0, 120, 120), fill=(240, 240, 240))
        vd.text((60, 62), "O", font=anton(64), fill=(14, 14, 18), anchor="mm")
        self.vs = vs
        self.cta = text_layer("ESCRIBE EN COMENTARIOS", mont(46, 850), YEL, stroke=6)
        self.tom = text_layer("MAÑANA · EPISODIO 2", anton(70), WHITE, stroke=5)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        paste_center(img, self.title, 540, 440, ease(lt / 0.3))
        ua = ease(lt / 0.45)
        pa = 1 + (0.04 * max(0, math.sin(lt * 5)) if lt > 3 else 0)
        A = self.a.resize((int(self.a.width * pa), int(self.a.height * pa))) if pa != 1 else self.a
        paste_center(img, A, 300 - (1 - ua) * 600, 790, ua)
        if lt > 2.3:
            ub = ease((lt - 2.3) / 0.45)
            pb = 1 + (0.04 * max(0, -math.sin(lt * 5)) if lt > 3 else 0)
            B = self.b.resize((int(self.b.width * pb), int(self.b.height * pb))) if pb != 1 else self.b
            paste_center(img, B, 780 + (1 - ub) * 600, 790, ub)
        if lt > 2.6:
            paste_center(img, self.vs, 540, 790, ease((lt - 2.6) / 0.2))
        if 5.73 < lt < 9.03:
            u = ease((lt - 5.73) / 0.25)
            paste_center(img, self.cta, 540, 1110, u)
            d = ImageDraw.Draw(img)
            by = 1165 + abs(math.sin(lt * 6)) * 16
            d.polygon([(510, by), (570, by), (540, by + 34)], fill=YEL + (int(255 * u),))
        if lt >= 9.03:
            paste_center(img, self.tom, 540, 1120, ease((lt - 9.03) / 0.3))
        return img

SCENES = [
    Hook(0.0, 7.30), Alarm(7.30, 10.78, ring_at=8.78), Coffee(10.78, 12.53), Metro(12.53, 14.19),
    Office(14.19, 21.16), Night(21.16, 23.84), Alarm(23.84, 28.20, ring_at=25.63, again=True),
    Calendar(28.20, 31.60), Coffee(31.60, 32.80, again=True), Metro(32.80, 34.14, again=True),
    Radio(34.14, 38.01), EmptyDesk(38.01, 44.05), Nobody(44.05, 49.24), Phone(49.24, 55.72),
    Lucia(55.72, 61.50), Choice(61.50, DUR),
]
NOZOOM = (Choice, Phone)

def finish(img, t, fi, sc, lt, dur):
    # camera push on scene layer
    if not isinstance(sc, NOZOOM):
        z = 1.0 + 0.05 * clamp(lt / max(dur, 0.1))
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) / 2, (H - ch) / 2 - 40 * (z - 1) * 10
        img = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    else:
        img = img.convert("RGB")
    img = img.convert("RGB") if img.mode != "RGB" else img
    # quick fade in from black at scene start
    arr = L3D.post(np.asarray(img)).astype(np.float32)   # aspecto 3D: tilt-shift, bloom y gradación
    fin = clamp(lt / 0.12)
    arr = arr * VIG * (0.35 + 0.65 * fin)
    arr += GRAIN[fi % len(GRAIN)]
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    draw_hud(img, t)
    draw_caption(img, t)
    if t > DUR - 0.5:
        a = clamp((t - (DUR - 0.5)) / 0.5)
        img = Image.blend(img, Image.new("RGBA", (W, H), (0, 0, 0, 255)), a)
    return img.convert("RGB")

def _live_bg(sc, sc_i, lt):
    """Escenario 3D con cámara viva: si el fondo de la escena es un escenario 3D sin retocar, se re-renderiza en cada
    fotograma con un travelling suave (lo que dibuja la escena encima no cambia)."""
    if not hasattr(sc, "_live"):
        bg = getattr(sc, "bg", None)
        if bg is None:
            return
        sc._live = None
        name = bg.info.get("room3d") if hasattr(bg, "info") else None
        if name:
            import rooms3d as _RM
            if np.array_equal(np.asarray(bg.convert("RGB")), np.asarray(_RM.still(name).convert("RGB"))):
                sc._live = _RM.live(name, sc_i)
    if sc._live is not None:
        sc.bg = sc._live(lt, sc.end - sc.start)


def render_frame(sc_i, fi):
    sc = SCENES[sc_i]
    t = fi / FPS
    lt = max(0.0, t - sc.start)
    _live_bg(sc, sc_i, lt)
    img = sc.frame(lt, t, fi)
    return finish(img, t, fi, sc, lt, sc.end - sc.start)

def scene_frames(i):
    sc = SCENES[i]
    return range(round(sc.start * FPS), round(sc.end * FPS))

def render_scene(i):
    sc = SCENES[i]
    sc.prepare()
    tmp = f"{OUT}/scene_{i:02d}.tmp.mp4"
    final = f"{OUT}/scene_{i:02d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp],
                         stdin=subprocess.PIPE)
    for fi in scene_frames(i):
        p.stdin.write(render_frame(i, fi).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, final)
    return final

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        for tt in [float(x) for x in sys.argv[2:]]:
            fi = int(tt * FPS)
            i = max(k for k, s in enumerate(SCENES) if s.start * FPS <= fi + 0.01)
            if not getattr(SCENES[i], "_prep", False):
                SCENES[i].prepare(); SCENES[i]._prep = True
            render_frame(i, fi).save(f"{OUT}/still_{tt:05.1f}.jpg", quality=88)
    elif mode == "scenes":
        from multiprocessing import Pool
        idx = [int(x) for x in sys.argv[2:]] or list(range(len(SCENES)))
        with Pool(2) as pool:
            for f in pool.imap_unordered(render_scene, idx):
                print("done", f, flush=True)


# ---------------------------------------------------------------- plató 3D para las escenas oscuras (desde 12-2026)
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
def dark_bg():
    import rooms3d as _RM
    im = _RM.still("dark").convert("RGB")
    im.info["room3d"] = "dark"
    return im
