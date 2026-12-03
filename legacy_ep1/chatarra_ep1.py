"""CHATARRA / JUNKER - episode 1, built on the "A o B" engine (render.py + chars.py).
usage: python3 chatarra_ep1.py es stills 1.0 4.5 ...
       python3 chatarra_ep1.py es scenes
       python3 chatarra_ep1.py es final
"""
import math, os, random, subprocess, sys, importlib
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render as R
from render import (W, H, FPS, anton, mont, AMBER, YEL, WHITE, RED, clamp, ease, gradient, radial,
                    text_layer, glow_text, paste_center, with_alpha, Scene)
from chars import draw_char, place
import car as C

LANG = sys.argv[1] if len(sys.argv) > 1 else "es"
BLUE = (64, 140, 255)
INK = (32, 56, 138)
PINK = (254, 44, 85)

# ---------------------------------------------------------------- texts per language
TXT = {
    "es": dict(
        audio="ep1_es.mp3", words="words_es", ph="ph_es",
        title="CHATARRA", hud="EPISODIO 1  ·  DÍA 1/30  ·  0 $", sign="TALLER",
        rust="ÓXIDO", green="VERDE", brown="MARRÓN", days30="30 DÍAS", auction="SUBASTA",
        closing="CIERRA EN 30 DÍAS", goal_lbl="OBJETIVO", goal="10.000 $", zero="0 $",
        follow="+ SEGUIR", followers="seguidores", follower1="seguidor", rule1="1 SEGUIDOR", rule2="= 1 $",
        note_sig="— El abuelo", a_word="PINTURA", b_word="LLANTAS", vote="¡VOTA EN COMENTARIOS!",
        tom="MAÑANA · EPISODIO 2",
        # word indices (in words_xx) that trigger events
        ev=dict(leo=10, d30=12, auction=18, green=25, brown=28, exhaust=37, goal=65, money=71,
                each=85, dollar=91, finds=102, optA=132, optB=136, a_said=141, b_said=143),
        note=(115, 124),
        # first phrase (index in PH) of every scene
        cuts=[0, 2, 5, 7, 8, 10, 13, 16, 19, 22, 25],
    ),
    "en": dict(
        audio="ep1_en.mp3", words="words_en", ph="ph_en",
        title="JUNKER", hud="EPISODE 1  ·  DAY 1/30  ·  $0", sign="GARAGE",
        rust="RUST", green="GREEN", brown="BROWN", days30="30 DAYS", auction="AUCTION",
        closing="CLOSING IN 30 DAYS", goal_lbl="GOAL", goal="$10,000", zero="$0",
        follow="+ FOLLOW", followers="followers", follower1="follower", rule1="1 FOLLOWER", rule2="= $1",
        note_sig="— Grandpa", a_word="PAINT", b_word="RIMS", vote="VOTE IN THE COMMENTS!",
        tom="TOMORROW · EPISODE 2",
        ev=dict(leo=8, d30=10, auction=17, green=23, brown=26, exhaust=35, goal=57, money=63, each=77,
                dollar=83, finds=94, optA=124, optB=130, a_said=134, b_said=136),
        note=(107, 116),
        cuts=[0, 2, 5, 7, 8, 10, 13, 16, 19, 22, 25],
    ),
}
T = TXT[LANG]
os.chdir(HERE)
WORDS = importlib.import_module(T["words"]).W
PH = importlib.import_module(T["ph"]).PH
AUDIO = os.path.join(HERE, T["audio"])
DUR = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", AUDIO]).strip())
EV = {k: WORDS[i][1] for k, i in T["ev"].items()}
R.DUR = DUR
R.OUT = os.path.join(HERE, f"out_ep1_{LANG}")
os.makedirs(R.OUT, exist_ok=True)


@lru_cache(maxsize=8)
def caveat(size):
    return ImageFont.truetype(os.path.join(HERE, "fonts", "Caveat.ttf"), size)


def blink(fi, k=0):
    return (fi + k * 37) % 89 < 3

# ---------------------------------------------------------------- captions + header (engine systems)


def setup_text():
    """Engine captions (render.CAPS / draw_caption). Phrases come from silencedetect tramos;
    word highlight times come from the transcript of the same audio."""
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
    assert wi == len(WORDS)
    title = text_layer(T["title"], anton(70), WHITE, stroke=4)
    sub = text_layer(T["hud"], mont(28, 700), AMBER, stroke=3)

    def draw_hud(img, t):
        paste_center(img, title, W / 2, 255)
        paste_center(img, sub, W / 2, 322)
    R.draw_hud = draw_hud

# ---------------------------------------------------------------- world: workshop set + camera
BGX, BGW, FLOOR = -260, 1600, 1235
CARX, CARY, CARS = 560, 1240, 0.9
SS = 2


class WD:
    """2x drawing surface in world coordinates (x offset BGX)."""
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


@lru_cache(maxsize=2)
def workshop2x(sign):
    """Workshop interior, world coords x in [BGX, BGX+BGW], y in [0, H], kept at 2x for camera moves."""
    s = WD(BGW, H, BGX)
    top, bot = (40, 58, 80), (54, 80, 104)
    for y in range(0, FLOOR, 8):
        k = y / FLOOR
        s.rect((BGX, y, BGX + BGW, y + 8), tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))
    for row in range(FLOOR // 60):
        off = 60 if row % 2 else 0
        k = (row * 60 + 30) / FLOOR
        bc = tuple(int(top[i] * (1 - k) + bot[i] * k) + 9 for i in range(3))
        for col in range(-1, BGW // 120 + 2):
            x = BGX + col * 120 + off
            s.rr((x + 6, row * 60 + 6, x + 114, row * 60 + 54), 6, bc)
    # sign
    s.rr((140, 560, 500, 660), 16, (242, 179, 61))
    s.text((320, 612), sign, anton(70), (27, 27, 36))
    # pegboard + tools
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
    # garage door
    gx, gw, gy = 620, 640, FLOOR - 600
    s.rr((gx, gy, gx + gw, FLOOR), 6, (126, 140, 153))
    for k in range(1, 8):
        s.rect((gx + 8, gy + k * 75 - 3, gx + gw - 8, gy + k * 75 + 3), (95, 108, 120))
    s.rr((gx + gw / 2 - 50, FLOOR - 60, gx + gw / 2 + 50, FLOOR - 40), 6, (70, 80, 90))
    # lamp
    lx = 540
    s.line([(lx, 0), (lx, 330)], (17, 17, 17), 5)
    s.poly([(lx - 60, 380), (lx - 30, 325), (lx + 30, 325), (lx + 60, 380)], (62, 74, 86))
    s.ell((lx - 22, 366, lx + 22, 396), (255, 240, 190))
    cone = Image.new("RGBA", s.im.size, (0, 0, 0, 0))
    ImageDraw.Draw(cone).polygon([s.P(lx - 60, 380), s.P(lx + 60, 380), s.P(lx + 460, FLOOR + 200),
                                  s.P(lx - 460, FLOOR + 200)], fill=(255, 240, 180, 34))
    s.im.alpha_composite(cone.filter(ImageFilter.GaussianBlur(30)))
    s.d = ImageDraw.Draw(s.im)
    # floor
    for y in range(FLOOR, H, 8):
        k = (y - FLOOR) / (H - FLOOR)
        s.rect((BGX, y, BGX + BGW, y + 8), tuple(int(a * (1 - k) + b * k) for a, b in zip((88, 94, 104), (52, 56, 64))))
    s.rect((BGX, FLOOR - 3, BGX + BGW, FLOOR + 5), (40, 42, 48))
    s.ell((200, FLOOR + 110, 480, FLOOR + 170), (0, 0, 0, 50))
    # tyre stack
    for k in range(3):
        s.rr((1150, FLOOR - 62 - k * 56, 1310, FLOOR - 4 - k * 56), 26, (35, 37, 43))
        s.rr((1185, FLOOR - 46 - k * 56, 1275, FLOOR - 20 - k * 56), 12, (22, 22, 26))
    return s.im


class Cam:
    def __init__(self, fx=545, fy=990, z=1.08):
        self.fx, self.fy, self.z = fx, fy, z

    def pt(self, wx, wy):
        return 540 + (wx - self.fx) * self.z, 960 + (wy - self.fy) * self.z


def cam_lerp(a, b, k):
    k = ease(k) if 0 < k < 1 else clamp(k)
    return Cam(a.fx + (b.fx - a.fx) * k, a.fy + (b.fy - a.fy) * k, a.z + (b.z - a.z) * k)


def world(cam, t, fi, state="ugly", leo=None, extra=None, dark=0.0, flies=False):
    bg = workshop2x(T["sign"])
    x0 = (cam.fx - 540 / cam.z - BGX) * SS
    y0 = (cam.fy - 960 / cam.z) * SS
    x1 = x0 + W / cam.z * SS
    y1 = y0 + H / cam.z * SS
    img = bg.resize((W, H), Image.BILINEAR, box=(x0, y0, x1, y1))
    if extra:
        extra(img, cam)
    gx, gy = cam.pt(CARX, CARY)
    sc = round(CARS * cam.z, 2)
    if C.STATES[state].get("smoke"):
        C.smoke(img, gx, gy, sc, t)
    C.place_car(img, state, gx, gy, sc, t)
    if flies:
        d = ImageDraw.Draw(img)
        for k in range(3):
            a = t * (2.5 + k) + k * 2
            x, y = cam.pt(560 + 160 * math.cos(a) + k * 40, 860 + 50 * math.sin(a * 1.7))
            r = 7 * cam.z
            d.ellipse((x - r, y - r, x + r, y + r), fill=(20, 20, 24))
            wr = r * (0.6 + 0.4 * abs(math.sin(t * 40)))
            d.ellipse((x - r - wr, y - r - wr * 0.7, x - r + wr, y - r + wr * 0.3), fill=(255, 255, 255, 170))
            d.ellipse((x + r - wr, y - r - wr * 0.7, x + r + wr, y - r + wr * 0.3), fill=(255, 255, 255, 170))
    if leo:
        x, pose, expr, s_ = leo.get("x", 170), leo.get("pose", "stand"), leo.get("expr", "neutral"), leo.get("s", 0.6)
        sx, sy = cam.pt(x, FLOOR + 8)
        s2 = round(s_ * cam.z, 2)
        place(img, draw_char("leo", pose, expr, s2, blink(fi), leo.get("look", 0), leo.get("walkq", -1)), sx, sy, s2)
    if dark:
        img.alpha_composite(Image.new("RGBA", (W, H), (4, 6, 14, int(255 * dark))))
    return img

# ---------------------------------------------------------------- props


def pill(txt, font, fg, bg, pad=(34, 16), icon=None):
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), txt, font=font)
    iw = 90 if icon else 0
    w, h = bb[2] - bb[0] + pad[0] * 2 + iw, bb[3] - bb[1] + pad[1] * 2
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((20, 26, 20 + w, 26 + h), 24, fill=(0, 0, 0, 90))
    dd.rounded_rectangle((20, 20, 20 + w, 20 + h), 24, fill=bg)
    dd.text((20 + pad[0] + iw - bb[0], 20 + pad[1] - bb[1]), txt, font=font, fill=fg)
    if icon:
        icon(dd, 20 + pad[0] + 34, 20 + h / 2)
    return im


def ic_calendar(d, x, y):
    d.rounded_rectangle((x - 32, y - 30, x + 32, y + 32), 8, fill=(250, 250, 250))
    d.rounded_rectangle((x - 32, y - 30, x + 32, y - 10), 8, fill=(226, 58, 64))
    d.text((x, y + 12), "30", font=anton(30), fill=(30, 30, 36), anchor="mm")


def ic_gavel(d, x, y):
    d.line((x - 20, y + 30, x + 14, y - 4), fill=(138, 90, 43), width=12)
    d.polygon([(x - 6, y - 40), (x + 34, y), (x + 20, y + 14), (x - 20, y - 26)], fill=(110, 70, 34))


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


def tag_pointer(img, x, y, tx, ty, k, layer, col):
    if k <= 0:
        return
    d = ImageDraw.Draw(img)
    u = clamp(k)
    ex, ey = x + (tx - x) * u, y + (ty - y) * u
    d.line((x, y, ex, ey), fill=(20, 20, 24), width=12)
    d.line((x, y, ex, ey), fill=col, width=6)
    d.ellipse((tx - 12 * u, ty - 12 * u, tx + 12 * u, ty + 12 * u), fill=col)
    paste_scaled(img, layer, x, y, k)


@lru_cache(maxsize=4)
def polaroid():
    """Old photo: grandpa next to the car when it was new (sepia)."""
    ph = Image.new("RGBA", (580, 560), (0, 0, 0, 0))
    g = gradient((201, 168, 119), (142, 110, 70)).resize((580, 560))
    ph.paste(g, (0, 0))
    d = ImageDraw.Draw(ph)
    d.rectangle((0, 420, 580, 560), fill=(122, 92, 56))
    C.place_car(ph, "classic", 330, 500, 0.5, 0, shake=False)
    place(ph, draw_char("abuelo", "stand", "happy", 0.42, False, 0), 95, 520, 0.42)
    sep = ImageOps.colorize(ImageOps.grayscale(ph.convert("RGB")), (60, 38, 18), (246, 226, 190))
    card = Image.new("RGBA", (660, 760), (251, 248, 240, 255))
    card.paste(sep, (40, 40))
    cd = ImageDraw.Draw(card)
    cd.text((330, 680), "1979", font=caveat(84), fill=(58, 58, 72), anchor="mm")
    out = Image.new("RGBA", (740, 840), (0, 0, 0, 0))
    sh = Image.new("RGBA", (740, 840), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((50, 60, 710, 820), fill=(0, 0, 0, 120))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(card, (40, 40))
    return out


def rotated(layer, deg):
    return layer.rotate(deg, expand=True, resample=Image.BICUBIC)

# ---------------------------------------------------------------- scenes


class HookS(Scene):
    def prepare(self):
        self.b30 = pill(T["days30"], anton(66), (27, 27, 36), (250, 250, 250), icon=ic_calendar)
        self.bauc = pill(T["auction"], anton(66), (27, 27, 36), AMBER, icon=ic_gavel)

    def frame(self, lt, t, fi):
        cam = cam_lerp(Cam(560, 1000, 1.35), Cam(545, 990, 1.08), lt / (self.end - self.start))
        leo = None
        if t > EV["leo"] - 0.15:
            k = ease((t - EV["leo"] + 0.15) / 0.5)
            walking = k < 1
            leo = dict(x=-150 + 320 * k, pose="stand" if walking else "hips", expr="neutral", s=0.6,
                       walkq=int(lt * 2.4 * 12) % 12 if walking else -1, look=1 if walking else 0)
        img = world(cam, t, fi, leo=leo, flies=True)
        paste_scaled(img, rotated(self.b30, 3), 330, 520, popk(t, EV["d30"]))
        paste_scaled(img, rotated(self.bauc, -3), 700, 650, popk(t, EV["auction"]))
        return img


class DoorsS(Scene):
    def prepare(self):
        self.t_rust = pill(T["rust"], anton(56), (27, 27, 36), (255, 138, 76))
        self.t_green = pill(T["green"], anton(56), (27, 27, 36), (155, 211, 106))
        self.t_brown = pill(T["brown"], anton(56), (27, 27, 36), (217, 160, 102))

    def frame(self, lt, t, fi):
        cam = cam_lerp(Cam(545, 990, 1.08), Cam(500, 1090, 1.75), lt / 0.7)
        img = world(cam, t, fi)

        def cw(lx, ly):
            return cam.pt(CARX + lx * CARS, CARY + ly * CARS)
        if t > EV["green"]:
            k = 0.5 + 0.5 * math.sin((t - EV["green"]) * 10)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            pts = [cw(x, y) for x, y in C.FRONT_DOOR]
            od.polygon(pts, fill=(255, 255, 160, int(70 * k)))
            od.line(pts + [pts[0]], fill=YEL, width=10, joint="curve")
            img.alpha_composite(ov)
        rx, ry = cw(90, -85)
        tag_pointer(img, rx - 230, ry + 120, rx, ry, popk(t, self.start + 0.3), self.t_rust, (255, 138, 76))
        if t > EV["green"]:
            gx, gy = cw(115, -270)
            tag_pointer(img, gx + 90, gy - 260, gx, gy, popk(t, EV["green"]), self.t_green, (155, 211, 106))
        if t > EV["brown"]:
            bx, by = cw(-90, -270)
            tag_pointer(img, bx - 110, by - 260, bx, by, popk(t, EV["brown"]), self.t_brown, (217, 160, 102))
        return img


class WreckS(Scene):
    def frame(self, lt, t, fi):
        head = Cam(CARX + 400 * CARS, CARY - 150 * CARS, 2.3)
        head2 = Cam(CARX + 390 * CARS, CARY - 140 * CARS, 2.5)
        tail = Cam(CARX - 470 * CARS, CARY - 120 * CARS, 2.1)
        if t < EV["exhaust"] - 0.2:
            cam = cam_lerp(Cam(500, 1090, 1.75), head, lt / 0.6) if lt < 0.6 else cam_lerp(head, head2, (lt - 0.6) / 2)
        else:
            cam = cam_lerp(head2, tail, (t - EV["exhaust"] + 0.2) / 0.6)
        return world(cam, t, fi)


class PhotoS(Scene):
    def frame(self, lt, t, fi):
        img = world(Cam(), t, fi, dark=0.55)
        u = ease(lt / 0.45)
        p = rotated(polaroid(), 4 - 1.5 * lt)
        paste_scaled(img, p, 540, -400 + 1260 * u, 0.95 + 0.03 * lt)
        return img


class ClosingS(Scene):
    def prepare(self):
        self.banner = rotated(pill(T["closing"], anton(50), WHITE, (226, 58, 64), pad=(28, 12)), 6)
        st = Image.new("RGBA", (10, 10))
        big = text_layer(T["goal"], anton(150), WHITE, stroke=8, stroke_fill=(20, 60, 30))
        lbl = text_layer(T["goal_lbl"], anton(48), (20, 40, 24))
        w, h = big.width + 40, big.height + 70
        card = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((20, 28, 20 + w, 28 + h), 30, fill=(0, 0, 0, 100))
        cd.rounded_rectangle((20, 20, 20 + w, 20 + h), 30, fill=(46, 204, 113))
        card.alpha_composite(lbl, ((card.width - lbl.width) // 2, 14))
        card.alpha_composite(big, ((card.width - big.width) // 2, 60))
        self.stamp = rotated(card, 4)

    def frame(self, lt, t, fi):
        cam = cam_lerp(Cam(660, 930, 1.3), Cam(560, 995, 1.08), lt / 1.0)

        def extra(img, cam):
            bx, by = cam.pt(700, 830)
            paste_scaled(img, self.banner, bx, by, cam.z / 1.08)
        img = world(cam, t, fi, leo=dict(x=180, pose="stand", expr="worried", s=0.6, look=1), extra=extra)
        paste_scaled(img, self.stamp, 520, 560, popk(t, EV["goal"], 0.4))
        return img


class BrokeS(Scene):
    def prepare(self):
        self.zero = glow_text(T["zero"], anton(200), (255, 80, 80), 20)

    def frame(self, lt, t, fi):
        img = world(Cam(320, 1000, 1.5), t, fi, dark=0.45)
        sh = t > EV["money"]
        sc = 0.75
        place(img, draw_char("leo", "shrug" if sh else "stand", "sad" if sh else "worried", sc, blink(fi), 0),
              540, 1290, sc)
        if sh:
            k = ease((t - EV["money"]) / 0.3)
            d = ImageDraw.Draw(img)
            for side in (-1, 1):
                x = 540 + side * 92 * sc
                y = 1290 - 420 * sc
                d.rounded_rectangle((x - 28, y, x + 28, y + 70 * k), 12, fill=(246, 246, 242))
            mt = t - EV["money"]
            mx, my = 640 + 110 * math.sin(mt * 2.5) + 50 * mt, 900 - 150 * mt
            flap = 0.6 + 0.5 * math.sin(mt * 30)
            for side in (-1, 1):
                d.ellipse((mx + side * 34 - 26, my - 26 * flap, mx + side * 34 + 26, my + 26 * flap), fill=(216, 205, 184))
            d.ellipse((mx - 9, my - 18, mx + 9, my + 18), fill=(140, 123, 99))
        paste_scaled(img, self.zero, 540, 470, popk(t, self.start + 0.15))
        return img


class DealS(Scene):
    def prepare(self):
        r1 = text_layer(T["rule1"] + " ", anton(84), WHITE, stroke=5, pad=0)
        r2 = text_layer(T["rule2"], anton(84), YEL, stroke=5, pad=0)
        rule = Image.new("RGBA", (r1.width + r2.width + 40, max(r1.height, r2.height) + 40), (0, 0, 0, 0))
        rule.alpha_composite(r1, (20, 20))
        rule.alpha_composite(r2, (20 + r1.width, 20))
        self.rule = rule
        fb = Image.new("RGBA", (300, 96), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fb)
        fd.rounded_rectangle((0, 0, 300, 96), 22, fill=PINK)
        fd.text((150, 50), T["follow"], font=mont(40, 850), fill=WHITE, anchor="mm")
        self.fbtn = fb
        self.plus = text_layer("+1 $" if LANG == "es" else "+$1", anton(46), YEL, stroke=4)
        av = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
        ImageDraw.Draw(av).ellipse((0, 0, 180, 180), fill=(43, 61, 82))
        C.place_car(av, "ugly", 90, 118, 0.15, 0, shake=False)
        self.avatar = av

    def phone(self, img, t, k):
        ph = Image.new("RGBA", (440, 780), (0, 0, 0, 0))
        d = ImageDraw.Draw(ph)
        d.rounded_rectangle((0, 0, 440, 780), 60, fill=(18, 19, 24))
        d.rounded_rectangle((22, 22, 418, 758), 44, fill=(244, 246, 250))
        d.rounded_rectangle((170, 34, 270, 52), 9, fill=(18, 19, 24))
        ph.alpha_composite(self.avatar, (130, 90))
        n = 1 if t > EV["each"] + 0.05 else 0
        d.text((220, 360), str(n), font=anton(110), fill=(27, 27, 36), anchor="mm")
        d.text((220, 440), T["follower1"] if n == 1 else T["followers"], font=mont(40, 700),
               fill=(107, 114, 128), anchor="mm")
        press = 0.9 if EV["each"] < t < EV["each"] + 0.25 else 1.0
        fb = self.fbtn.resize((int(300 * press), int(96 * press)))
        ph.alpha_composite(fb, (220 - fb.width // 2, 580 - fb.height // 2))
        if t > EV["each"] - 0.5:
            hk = ease((t - EV["each"] + 0.5) / 0.5)
            hx, hy = 420 - 190 * hk, 900 - 290 * hk
            d.rounded_rectangle((hx - 16, hy - 90, hx + 16, hy - 10), 16, fill=(241, 196, 140))
            d.ellipse((hx - 34, hy - 34, hx + 34, hy + 34), fill=(241, 196, 140))
        paste_scaled(img, rotated(ph, -4), 720, 920, k)

    def frame(self, lt, t, fi):
        img = world(Cam(420, 1000, 1.25), t, fi, dark=0.5)
        sc = 0.82
        pose = "point" if lt > 0.3 else "stand"
        place(img, draw_char("leo", pose, "happy", sc, blink(fi), 1), 250, 1300, sc)
        self.phone(img, t, popk(t, self.start + 0.1))
        if EV["each"] + 0.05 < t < EV["each"] + 1.25:
            u = (t - EV["each"] - 0.05) / 1.2
            paste_center(img, self.plus, 840, 820 - 120 * ease(u), 1 - u ** 2)
        paste_scaled(img, self.rule, 540, 440, popk(t, EV["dollar"]))
        return img


class NoteS(Scene):
    def prepare(self):
        bg = gradient((36, 54, 74), (18, 26, 36))
        s = WD(W, H, 0)
        s.im.paste(bg.resize((W * SS, H * SS)), (0, 0))
        s.d = ImageDraw.Draw(s.im)
        s.rect((0, 380, W, 470), (59, 47, 37))
        s.rr((60, 470, 1020, 990), 10, (150, 190, 214, 50))
        for a in range(0, 360, 40):
            s.line([(820, 620), (820 + 90 * math.cos(math.radians(a)), 620 + 90 * math.sin(math.radians(a)))],
                   (255, 255, 255, 120), 3)
        s.poly([(-20, 1000), (300, 935), (780, 935), (1100, 1000), (1100, H), (-20, H)], (90, 70, 52))
        s.ell((-110, 950, 350, 1410), (30, 30, 34))
        s.ell((-50, 1010, 290, 1350), (90, 70, 52))
        s.line([(120, 1180), (330, 1180)], (30, 30, 34), 40)
        s.ell((60, 1120, 180, 1240), (42, 42, 48))
        s.rr((560, 1080, 980, 1280), 16, (26, 20, 15))
        for k, (jx, jc) in enumerate(((600, (232, 224, 200)), (690, (242, 179, 61)), (850, (232, 224, 200)))):
            s.rr((jx, 1150 + k * 10, jx + 90, 1210 + k * 10), 6, jc)
        self.bg = s.im.resize((W, H), Image.LANCZOS)
        lid = Image.new("RGBA", (420, 200), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lid)
        ld.rounded_rectangle((0, 0, 420, 200), 16, fill=(107, 84, 64))
        ld.rounded_rectangle((160, 30, 260, 56), 10, fill=(58, 45, 34))
        self.lid = lid

    def note(self, t):
        n = Image.new("RGBA", (820, 580), (0, 0, 0, 0))
        d = ImageDraw.Draw(n)
        d.rectangle((0, 0, 820, 580), fill=(255, 248, 220))
        for y in range(120, 580, 80):
            d.line((24, y, 796, y), fill=(200, 214, 236), width=3)
        d.line((90, 0, 90, 580), fill=(230, 150, 150), width=3)
        a, b = T["note"]
        f = caveat(86)
        x, y = 120, 104
        for i in range(a, b):
            w0, s0, e0 = WORDS[i]
            if t < s0 - 0.05:
                break
            wt = w0.replace("…", "")
            if i == a:
                wt = wt[0].upper() + wt[1:]
            ww = d.textlength(wt + " ", font=f)
            if x + ww > 790:
                x, y = 120, y + 100
            d.text((x, y), wt, font=f, fill=INK, anchor="ls")
            x += ww
        if t > WORDS[b - 1][2]:
            sa = clamp((t - WORDS[b - 1][2]) / 0.3)
            d.text((780, 540), T["note_sig"], font=caveat(70), fill=INK + (int(255 * sa),), anchor="rs")
        return n

    def frame(self, lt, t, fi):
        img = self.bg.copy()
        ok = ease((lt - 0.2) / 0.5)
        h = max(1, int(200 * abs(math.cos(ok * math.radians(100)))))
        lid = self.lid.resize((420, h))
        img.alpha_composite(lid, (560, 1280 - h) if ok < 0.5 else (560, 1280))
        if t > EV["finds"]:
            mk = ease((t - EV["finds"]) / 0.9)
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(110 * mk))))
            n = rotated(self.note(t), 3 - 1.0 * math.sin(lt * 0.8))
            paste_scaled(img, n, 770 + (540 - 770) * mk, 1180 + (800 - 1180) * mk, 0.2 + 0.85 * mk)
        return img


def option_panel(w, h, col, letter, word, t, wheel=False, state="painted"):
    p = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 34, fill=(int(col[0] * 0.18), int(col[1] * 0.18), int(col[2] * 0.18), 245),
                        outline=col, width=8)
    gl = p.filter(ImageFilter.GaussianBlur(20))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.6)))
    out = Image.alpha_composite(gl, p)
    cx, cy = 30 + w / 2, 30 + h * 0.5
    if wheel:
        ws = C.wheel_sprite("rims", int(min(w, h) * 0.78))
        ws = ws.rotate(-t * 50, resample=Image.BICUBIC)
        out.alpha_composite(ws, (int(cx - ws.width / 2), int(cy - ws.height / 2 - 10)))
        dd = ImageDraw.Draw(out)
        for sx, sy, ph in ((cx + ws.width * 0.32, cy - ws.height * 0.32, 0), (cx - ws.width * 0.3, cy + ws.height * 0.2, 1.7)):
            k = 0.5 + 0.5 * math.sin(t * 6 + ph)
            r = 30 * k
            dd.polygon([(sx, sy - r), (sx + r * 0.25, sy - r * 0.25), (sx + r, sy), (sx + r * 0.25, sy + r * 0.25),
                        (sx, sy + r), (sx - r * 0.25, sy + r * 0.25), (sx - r, sy), (sx - r * 0.25, sy - r * 0.25)],
                       fill=WHITE)
    else:
        sc = round(min(w / 1050, h / 470) * 0.92, 2)
        C.place_car(out, state, cx + 10 * sc, 30 + h * 0.78, sc, t)
    dd = ImageDraw.Draw(out)
    dd.ellipse((48, 48, 136, 136), fill=col)
    dd.text((92, 94), letter, font=anton(58), fill=(14, 14, 18), anchor="mm")
    fs = 84
    while fs > 40 and dd.textlength(word, font=anton(fs)) > w - 120:
        fs -= 4
    tw = dd.textlength(word, font=anton(fs))
    dd.rounded_rectangle((cx - tw / 2 - 28, 30 + h - 48, cx + tw / 2 + 28, 30 + h + 48), 22, fill=col)
    dd.text((cx, 30 + h), word, font=anton(fs), fill=(14, 14, 18), anchor="mm")
    return out


class OptionsS(Scene):
    def frame(self, lt, t, fi):
        thinking = t > self.start + 0.3
        img = world(Cam(), t, fi, leo=dict(x=180, pose="think" if thinking else "stand",
                                           expr="thinking" if thinking else "neutral", s=0.6, look=1))
        if t > EV["optA"]:
            img.alpha_composite(Image.new("RGBA", (W, H), (4, 6, 14, int(160 * ease((t - EV["optA"]) / 0.3)))))
            paste_scaled(img, option_panel(840, 330, AMBER, "A", T["a_word"], t), 520, 610, popk(t, EV["optA"]))
        if t > EV["optB"]:
            paste_scaled(img, option_panel(840, 330, BLUE, "B", T["b_word"], t, wheel=True), 520, 1010,
                         popk(t, EV["optB"]))
        return img


class VoteS(Scene):
    def prepare(self):
        self.vote = glow_text(T["vote"], anton(88), YEL, 14)

    def frame(self, lt, t, fi):
        img = world(Cam(), t, fi, dark=0.72)
        sc = 1 + 0.05 * abs(math.sin(lt * 5))
        paste_scaled(img, self.vote, 520, 470, popk(t, self.start) * sc)
        for i, (col, letter, word, wheel, said) in enumerate(((AMBER, "A", T["a_word"], False, EV["a_said"]),
                                                              (BLUE, "B", T["b_word"], True, EV["b_said"]))):
            k = popk(t, self.start + 0.1 + i * 0.15)
            if said <= t <= said + 0.5:
                k *= 1 + 0.08 * math.sin((t - said) / 0.5 * math.pi)
            paste_scaled(img, option_panel(410, 540, col, letter, word, t, wheel=wheel), 290 + i * 450, 860, k)
        return img


class EndS(Scene):
    def prepare(self):
        self.q = glow_text("?", anton(300), YEL, 24)
        self.tom = glow_text(T["tom"], anton(64), WHITE, 12)
        self.minis = []
        for col, letter, word in ((AMBER, "A", T["a_word"]), (BLUE, "B", T["b_word"])):
            im = pill(word, anton(56), (14, 14, 18), col, pad=(28, 14))
            pad_ = 90
            out = Image.new("RGBA", (im.width + pad_, im.height), (0, 0, 0, 0))
            out.alpha_composite(im, (pad_, 0))
            d = ImageDraw.Draw(out)
            cy = 20 + (im.height - 40) / 2
            d.rounded_rectangle((pad_ + 20 - 70, cy - 36, pad_ + 20 + 30, cy + 36), 36, fill=col)
            d.ellipse((pad_ - 44, cy - 30, pad_ + 16, cy + 30), fill=WHITE)
            d.text((pad_ - 14, cy + 2), letter, font=anton(46), fill=(14, 14, 18), anchor="mm")
            self.minis.append(out)

    def frame(self, lt, t, fi):
        cam = cam_lerp(Cam(), Cam(560, 1010, 1.18), lt / 4)
        img = world(cam, t, fi)
        ov = radial(Image.new("RGB", (W, H), (4, 4, 10)), (560, 1060), 620, (0, 0, 0), 0.0)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse((560 - 560, 1060 - 330, 560 + 560, 1060 + 330), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(90))
        dark = Image.new("RGBA", (W, H), (4, 4, 10, 225))
        dark.putalpha(Image.eval(mask, lambda v: int(225 * (1 - v / 255))))
        img.alpha_composite(dark)
        paste_scaled(img, rotated(polaroid(), 10), 250, 600, 0.4 * popk(t, self.start + 0.3))
        paste_scaled(img, self.q, 790, 610, popk(t, self.start + 0.6) * (1 + 0.05 * math.sin(lt * 5)))
        for i, m in enumerate(self.minis):
            paste_scaled(img, m, 290 + i * 430, 1205, popk(t, self.start + 0.2 + i * 0.1))
        return img


SCENE_CLASSES = [HookS, DoorsS, WreckS, PhotoS, ClosingS, BrokeS, DealS, NoteS, OptionsS, VoteS, EndS]
NOZOOM = (DealS, NoteS, OptionsS, VoteS, EndS)


def build_scenes():
    cuts = T["cuts"]
    times = [0.0]
    for ci in cuts[1:]:
        prev_end, start = PH[ci - 1][1], PH[ci][0]
        times.append(round((prev_end + start) / 2 * FPS) / FPS)
    end = math.ceil(DUR * FPS) / FPS
    times.append(end)
    return [cls(times[i], times[i + 1]) for i, cls in enumerate(SCENE_CLASSES)]


SCENES = build_scenes()


def scene_frames(i):
    sc = SCENES[i]
    return range(round(sc.start * FPS), round(sc.end * FPS))


def wire():
    setup_text()
    R.SCENES = SCENES
    R.NOZOOM = NOZOOM
    R.scene_frames = scene_frames


def final():
    names = sorted(f for f in os.listdir(R.OUT) if f.startswith("scene_") and f.endswith(".mp4") and ".tmp" not in f)
    assert len(names) == len(SCENES), names
    with open(os.path.join(R.OUT, "list.txt"), "w") as fh:
        for n in names:
            fh.write(f"file '{n}'\n")
    vo = os.path.join(R.OUT, "video_only.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                           os.path.join(R.OUT, "list.txt"), "-c", "copy", vo])
    out = os.path.join(HERE, f"CHATARRA_ep1_{LANG}.mp4" if LANG == "es" else f"JUNKER_ep1_{LANG}.mp4")
    tmp = out[:-4] + ".tmp.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", AUDIO, "-map", "0:v", "-map", "1:a",
                           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-t", f"{DUR:.3f}",
                           "-movflags", "+faststart", tmp])
    os.replace(tmp, out)
    print(out)


if __name__ == "__main__":
    wire()
    mode = sys.argv[2]
    if mode == "stills":
        prepared = set()
        for tt in [float(x) for x in sys.argv[3:]]:
            fi = int(tt * FPS)
            i = max(k for k, s in enumerate(SCENES) if s.start * FPS <= fi + 0.01)
            if i not in prepared:
                SCENES[i].prepare(); prepared.add(i)
            R.render_frame(i, fi).save(f"{R.OUT}/still_{tt:05.2f}.jpg", quality=90)
    elif mode == "scenes":
        from multiprocessing import Pool
        idx = [int(x) for x in sys.argv[3:]] or list(range(len(SCENES)))
        with Pool(2) as pool:
            for f in pool.imap_unordered(R.render_scene, idx):
                print("done", f, flush=True)
    elif mode == "final":
        final()
    elif mode == "list":
        for s in SCENES:
            print(type(s).__name__, s.start, s.end)
