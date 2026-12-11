import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import render as R
from render import (W, H, FPS, DUR, anton, mont, CYAN, RED, AMBER, YEL, WHITE, clamp, ease, gradient,
                    radial, text_layer, glow_text, paste_center, with_alpha, dissolve, Scene)
from chars import draw_char, place, STYLES

YF = 1235  # feet line
TXT = dict(tuesday="MARTES", bestfriend="SU MEJOR AMIGO", same="IGUAL QUE AYER", who="¿MARCOS?",
           years="7 años de mensajes", nomsg="No hay mensajes", lucia="LUCÍA", sister="SU HERMANA",
           q="¿QUÉ HACE DANIEL?", vote="¡VOTA EN COMENTARIOS!", tom="MAÑANA · EPISODIO 2",
           a_word="LUCÍA", a_sub=["Contárselo", "a su hermana"], b_word="SOLO", b_sub=["Investigar", "sin nadie"],
           cal_day="MARTES", cal_month="DICIEMBRE", stamp="OTRA VEZ", msgs=None)


class SD:
    """2x supersampled drawing surface."""
    def __init__(self, base=None):
        self.s = 2
        if base is None:
            self.im = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
        else:
            self.im = base.convert("RGBA").resize((W * 2, H * 2))
        self.d = ImageDraw.Draw(self.im)
    def _b(self, b):
        return [v * self.s for v in b]
    def rect(self, b, fill):
        self.d.rectangle(self._b(b), fill=fill)
    def rr(self, b, r, fill=None, outline=None, width=0):
        self.d.rounded_rectangle(self._b(b), r * self.s, fill=fill, outline=outline, width=width * self.s)
    def ell(self, b, fill=None, outline=None, width=0):
        self.d.ellipse(self._b(b), fill=fill, outline=outline, width=width * self.s)
    def poly(self, pts, fill):
        self.d.polygon([(x * self.s, y * self.s) for x, y in pts], fill=fill)
    def line(self, pts, fill, width):
        self.d.line([(x * self.s, y * self.s) for x, y in pts], fill=fill, width=width * self.s, joint="curve")
    def arc(self, b, a0, a1, fill, width):
        self.d.arc(self._b(b), a0, a1, fill=fill, width=width * self.s)
    def text(self, xy, txt, font, fill, anchor="mm"):
        self.d.text((xy[0] * self.s, xy[1] * self.s), txt, font=font, fill=fill, anchor=anchor)
    def done(self):
        return self.im.resize((W, H), Image.LANCZOS)


def blink(fi, k=0):
    return (fi + k * 37) % 89 < 3


# ---------------- backgrounds ----------------
def bedroom(mode="day"):
    if mode == "night":
        base = gradient((10, 14, 30), (6, 8, 18))
    else:
        base = gradient((58, 72, 98), (36, 46, 66))
    if mode == "red":
        base = radial(base, (540, 760), 900, (110, 20, 20), 0.55)
    s = SD(base)
    s.rect((0, 1180, W, H), (52, 40, 34))
    # window
    s.rr((650, 420, 980, 760), 8, fill=(30, 36, 52))
    if mode == "night":
        s.rect((670, 440, 960, 740), (16, 24, 52))
        s.ell((820, 480, 910, 570), fill=(236, 236, 220))
        s.ell((845, 470, 930, 555), fill=(16, 24, 52))
        rng = random.Random(2)
        for _ in range(14):
            x, y = rng.randint(680, 950), rng.randint(450, 730)
            s.ell((x - 3, y - 3, x + 3, y + 3), fill=(220, 220, 230))
    else:
        s.rect((670, 440, 960, 740), (196, 214, 232) if mode == "day" else (220, 150, 140))
        s.rect((670, 640, 960, 740), (170, 196, 222) if mode == "day" else (200, 120, 110))
    s.rect((805, 440, 825, 740), (30, 36, 52))
    s.rect((670, 580, 960, 598), (30, 36, 52))
    s.rr((620, 400, 690, 800), 20, fill=(150, 70, 60))
    s.rr((940, 400, 1010, 800), 20, fill=(150, 70, 60))
    # poster
    s.rr((90, 430, 300, 640), 6, fill=(200, 180, 120))
    s.rr((105, 445, 285, 625), 4, fill=(70, 110, 140))
    s.poly([(105, 625), (180, 520), (230, 580), (285, 500), (285, 625)], (40, 70, 90))
    # nightstand
    s.rr((70, 900, 300, 1130), 10, fill=(100, 70, 50))
    s.rect((90, 990, 280, 1000), (70, 48, 34))
    s.ell((175, 1035, 195, 1055), fill=(200, 170, 110))
    # bed
    s.rr((300, 640, 1000, 880), 44, fill=(112, 80, 60))
    s.rr((380, 720, 820, 860), 60, fill=(232, 232, 238))
    return s.done()


def blanket():
    s = SD()
    s.poly([(250, 850), (1050, 850), (1080, 1250), (220, 1250)], (64, 98, 150))
    s.rr((250, 838, 1050, 905), 26, fill=(222, 222, 228))
    for x in range(330, 1050, 120):
        s.line([(x, 905), (x - 20, 1250)], (56, 86, 134), 6)
    return s.done()


def kitchen(tint=False):
    base = gradient((70, 60, 54), (46, 40, 36))
    base = radial(base, (540, 700), 700, (120, 100, 70), 0.4)
    if tint:
        base = radial(base, (540, 760), 900, (110, 20, 20), 0.5)
    s = SD(base)
    for x0 in (40, 290, 540, 790):
        s.rr((x0, 400, x0 + 240, 600), 10, fill=(126, 94, 66))
        s.rr((x0 + 14, 414, x0 + 226, 586), 8, fill=(140, 106, 76))
        s.rr((x0 + 110, 560, x0 + 130, 575), 4, fill=(220, 200, 150))
    s.rr((380, 640, 700, 860), 8, fill=(40, 34, 30))
    s.rect((395, 655, 685, 845), (232, 214, 170))
    s.rect((530, 655, 550, 845), (40, 34, 30))
    for y in range(870, 1010, 34):
        s.line([(0, y), (W, y)], (88, 78, 70), 2)
    for x in range(0, W, 60):
        s.line([(x, 860), (x, 1010)], (88, 78, 70), 2)
    s.rect((0, 1000, W, 1040), (186, 176, 164))
    s.rect((0, 1040, W, 1180), (104, 78, 58))
    for x in range(0, W, 270):
        s.line([(x, 1040), (x, 1180)], (80, 60, 44), 4)
    s.rect((0, 1180, W, H), (60, 52, 48))
    # coffee maker
    s.rr((820, 840, 960, 1000), 12, fill=(40, 40, 46))
    s.rr((840, 930, 900, 1000), 6, fill=(30, 30, 30))
    return s.done()


def office():
    base = gradient((40, 50, 66), (26, 32, 44))
    s = SD(base)
    s.rr((40, 400, 1040, 860), 10, fill=(30, 36, 48))
    sky = gradient((150, 182, 212), (205, 216, 228)).crop((0, 0, 980, 440))
    s.im.paste(sky.resize((980 * 2, 440 * 2)), (60 * 2, 410 * 2))
    rng = random.Random(4)
    x = 60
    while x < 1030:
        bw = rng.randint(70, 140)
        bh = rng.randint(120, 330)
        col = rng.choice([(96, 112, 136), (84, 98, 120), (108, 124, 148)])
        s.rect((x, 850 - bh, min(x + bw, 1030), 850), col)
        for wy in range(850 - bh + 20, 840, 34):
            for wx in range(x + 14, min(x + bw, 1030) - 14, 28):
                if rng.random() < 0.6:
                    s.rect((wx, wy, wx + 12, wy + 16), (170, 186, 206))
        x += bw + rng.randint(4, 20)
    for mx in (300, 550, 800):
        s.rect((mx, 400, mx + 16, 860), (30, 36, 48))
    s.rect((0, 880, W, 1000), (70, 80, 98))
    for mx in (60, 330, 600, 870):
        s.rr((mx, 830, mx + 150, 890), 6, fill=(22, 26, 34))
    s.rect((0, 1000, W, 1180), (54, 60, 74))
    s.rect((0, 1180, W, H), (44, 46, 54))
    return s.done()


def metro_bg():
    base = gradient((78, 88, 104), (58, 66, 80))
    s = SD(base)
    s.rect((0, 500, W, 820), (16, 18, 24))
    for x in (0, 360, 720, 1080):
        s.rect((x - 16, 500, x + 16, 820), (78, 88, 104))
    s.rect((0, 820, W, 860), (88, 98, 114))
    s.rr((-20, 1000, 1100, 1120), 30, fill=(44, 74, 140))
    s.rr((-20, 940, 1100, 1010), 30, fill=(54, 86, 156))
    s.rect((0, 1150, W, H), (56, 58, 64))
    s.rect((0, 370, W, 386), (190, 190, 196))
    s.rect((100, 370, 116, 1150), (230, 196, 60))
    s.rect((964, 370, 980, 1150), (230, 196, 60))
    return s.done()


# ---------------- shared props ----------------
def clock_sprite(red=False):
    s = Image.new("RGBA", (260, 180), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 30, 240, 160), 26, fill=(30, 34, 44), outline=(60, 68, 86), width=5)
    d.rounded_rectangle((38, 48, 222, 142), 12, fill=(8, 10, 14))
    g = glow_text("7:14", anton(74), RED, 10)
    s.alpha_composite(g, (130 - g.width // 2, 95 - g.height // 2))
    return s


def ring_arcs(img, cx, cy, t0, t, base_r, col):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for k in range(3):
        ph = ((t - t0) * 2.2 + k / 3) % 1
        r = base_r + ph * 90
        a = int(255 * (1 - ph))
        od.arc((cx - r, cy - r, cx + r, cy + r), 205, 255, fill=col + (a,), width=8)
        od.arc((cx - r, cy - r, cx + r, cy + r), 285, 335, fill=col + (a,), width=8)
    img.alpha_composite(ov)


def tag_x2():
    return glow_text("× 2", anton(110), RED, 16)


def steam(img, x, y, lt, h=200, a0=150):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for k, bx in enumerate((x - 22, x + 4, x + 30)):
        pts = []
        for yy in range(int(y), int(y - h), -8):
            u = (y - yy) / h
            pts.append((bx + 16 * math.sin(yy / 30 + lt * 3.2 + k * 2) * (0.4 + u), yy))
        for j in range(len(pts) - 1):
            u = j / len(pts)
            d.line([pts[j], pts[j + 1]], fill=(220, 220, 220, int(a0 * (1 - u) * min(1, lt / 0.4))), width=9)
    img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(2)))


# ---------------- scenes ----------------
class Hook(Scene):
    def __init__(self, s, e, **h):
        super().__init__(s, e)
        self.h = dict(x2=1.5, tend=3.1, slide=3.3, marcos=3.4, wave_end=4.8, diss=4.9, diss_dur=1.3, surp=5.0, q=6.1)
        self.h.update(h)
    def prepare(self):
        self.bg = R.dark_bg().convert("RGBA")
        self.bg = radial(self.bg.convert("RGB"), (540, 760), 700, (30, 50, 80), 0.6).convert("RGBA")
        f = anton(270)
        self.t_w = text_layer(TXT["tuesday"], f, (235, 235, 240))
        self.t_r = text_layer(TXT["tuesday"], f, RED + (190,))
        self.t_c = text_layer(TXT["tuesday"], f, CYAN + (190,))
        self.x2 = tag_x2()
    def frame(self, lt, t, fi):
        h = self.h
        img = self.bg.copy()
        if lt < h["tend"] + 0.3:
            a = ease(lt / 0.3) * (1 - ease((lt - h["tend"]) / 0.3))
            g = 8 + (22 if fi % 17 in (0, 1) else 0)
            paste_center(img, self.t_r, 540 - g, 470, a * 0.9)
            paste_center(img, self.t_c, 540 + g, 470, a * 0.9)
            paste_center(img, self.t_w, 540, 470, a * 0.9)
        dx = 540 - 190 * ease((lt - h["slide"]) / 0.5)
        expr = "neutral"
        look = 0
        if lt > h["slide"] + 0.3:
            look = 1
            expr = "happy" if lt < h["surp"] else "surprised"
        place(img, draw_char("daniel", "stand", expr, 0.84, blink(fi), look), dx, YF, 0.84)
        if h["x2"] < lt < h["tend"] + 0.3:
            sc = 1 + 0.5 * (1 - ease((lt - h["x2"]) / 0.18))
            x2 = self.x2.resize((int(self.x2.width * sc), int(self.x2.height * sc)))
            paste_center(img, x2, 860, 760, ease((lt - h["x2"]) / 0.12) * (1 - ease((lt - h["tend"]) / 0.3)))
        if lt > h["marcos"]:
            m = draw_char("marcos", "wave" if lt < h["wave_end"] else "stand", "happy", 0.8, False, -1)
            amt = clamp((lt - h["diss"]) / h["diss_dur"])
            L = dissolve(m, amt, fi, strip=14)
            if L is not None:
                place(img, L, 760, YF, 0.8, ease((lt - h["marcos"]) / 0.4))
        if lt > h["q"]:
            q = glow_text("?", anton(220), (110, 120, 140), 20)
            paste_center(img, q, 760, 800, ease((lt - h["q"]) / 0.4) * 0.85)
        return img


class Bed(Scene):
    """Bedroom: alarm (again=False/True) or night."""
    def __init__(self, s, e, mode, ring_at=None):
        super().__init__(s, e); self.mode = mode; self.ring_at = ring_at
    def prepare(self):
        self.bg = bedroom("night" if self.mode == "night" else ("red" if self.mode == "again" else "day")).convert("RGBA")
        self.blanket = blanket()
        self.clock = clock_sprite()
        self.z = text_layer("Z", anton(80), (190, 200, 230))
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        ringing = self.ring_at is not None and t >= self.ring_at
        # Daniel in bed
        y_sleep, y_sit = 1402, 1185
        sc = 0.8
        pose, expr, yf = "stand", "sleep", y_sleep
        if self.mode == "alarm" and ringing:
            u = ease((t - self.ring_at - 0.3) / 0.5)
            yf = y_sleep - (y_sleep - y_sit) * u * 0.75
            expr = "sleepy" if u > 0.2 else "sleep"
        if self.mode == "again":
            if ringing:
                u = ease((t - self.ring_at - 0.1) / 0.3)
                yf = y_sleep - (y_sleep - y_sit) * u
                expr = "surprised" if u > 0.3 else "sleep"
                if t - self.ring_at > 0.9:
                    pose = "head"
            elif fi % 40 < 20 and lt > 0.5:
                expr = "worried"  # restless
        sp = draw_char("daniel", pose, expr, sc, blink(fi) if expr not in ("sleep",) else False, 0, -1, False)
        place(img, sp, 560, yf, sc)
        img.alpha_composite(self.blanket)
        # clock on nightstand
        cdx = int(math.sin(lt * 55) * 8) if ringing else 0
        if self.mode == "again" and not ringing and fi % 11 in (0, 1):
            cdx = random.Random(fi).randint(-20, 20)
        img.alpha_composite(self.clock, (185 - 130 + cdx, 815 - 95))
        if ringing:
            ring_arcs(img, 185 + cdx, 815, self.ring_at, t, 120, RED if self.mode == "again" else (255, 225, 200))
        if self.mode == "night":
            for k in range(3):
                ph = (lt * 0.45 + k / 3) % 1
                s = 0.5 + ph * 0.8
                z = self.z.resize((int(self.z.width * s), int(self.z.height * s)))
                paste_center(img, z, 660 + ph * 120, 680 - ph * 260, math.sin(ph * math.pi) * 0.9)
            ov = Image.new("RGBA", (W, H), (0, 0, 20, 70))
            img.alpha_composite(ov)
        if self.mode == "again" and not ringing and fi % 9 < 2:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 40, 40, 40)))
        return img


class Kitchen(Scene):
    def __init__(self, s, e, again=False, grim=0.75):
        super().__init__(s, e); self.again = again; self.grim = grim
    def prepare(self):
        self.bg = kitchen(self.again).convert("RGBA")
        self.tag = tag_x2() if self.again else None
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        steam(img, 885, 840, lt, 150, 110)
        sc = 0.84
        if self.again:
            expr = "worried"
        else:
            expr = "sleepy" if lt < self.grim else "grimace"
        sway = math.sin(lt * 2) * 4
        place(img, draw_char("daniel", "coffee", expr, sc, blink(fi) and expr != "grimace"), 520 + sway, YF, sc)
        hx, hy = 520 + sway + (58 - 26) * sc, YF + (-585 - 46) * sc
        steam(img, hx, hy, lt, 170)
        if self.tag:
            paste_center(img, self.tag, 870, 560, ease(lt / 0.15))
        return img


class Metro(Scene):
    def __init__(self, s, e, again=False):
        super().__init__(s, e); self.again = again
    def prepare(self):
        bg = metro_bg()
        if self.again:
            bg = radial(bg.convert("RGB"), (540, 760), 900, (110, 20, 20), 0.4)
        self.bg = bg.convert("RGBA")
        def dim(sp):
            a = sp.getchannel("A")
            rgb = Image.eval(sp.convert("RGB"), lambda v: int(v * 0.62))
            out = rgb.convert("RGBA"); out.putalpha(a)
            return out
        self.p1 = dim(draw_char("pax1", "phone", "neutral", 0.74))
        self.p2 = dim(draw_char("pax2", "strap", "sleepy", 0.76))
        self.tag = tag_x2() if self.again else None
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for k in range(6):
            x = (k * 260 - lt * 2200) % 1500 - 200
            d.rectangle((x, 600, x + 140, 616), fill=(255, 230, 170, 200))
            d.rectangle((x + 60, 700, x + 300, 706), fill=(255, 255, 255, 70))
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(3)))
        sway = math.sin(lt * 3) * 7
        place(img, self.p1, 190 + sway * 0.6, YF - 10, 0.74)
        place(img, self.p2, 880 + sway * 0.6, YF - 10, 0.76)
        sc = 0.82
        x = 520 + sway
        # strap
        d = ImageDraw.Draw(img)
        hx, hy = x + 132 * sc, YF - 985 * sc
        d.line((hx, 386, hx, hy - 30), fill=(60, 60, 66), width=8)
        d.ellipse((hx - 30, hy - 34, hx + 30, hy + 26), outline=(230, 230, 230), width=9)
        for sx in (300, 760):
            d.line((sx, 386, sx + sway * 0.4, 440), fill=(60, 60, 66), width=8)
            d.ellipse((sx - 26 + sway * 0.4, 440, sx + 26 + sway * 0.4, 492), outline=(230, 230, 230), width=8)
        expr = "worried" if self.again else "sleepy"
        place(img, draw_char("daniel", "strap", expr, sc, blink(fi)), x, YF, sc)
        if self.tag:
            paste_center(img, self.tag, 300, 560, ease(lt / 0.15))
        return img


class OfficeMeet(Scene):
    def prepare(self):
        self.bg = office().convert("RGBA")
        s = SD()
        s.rr((830, 560, 1020, 1180), 14, fill=(36, 42, 56), outline=(60, 70, 90), width=4)
        s.rr((855, 590, 995, 700), 10, fill=(10, 14, 20))
        s.rr((880, 790, 970, 830), 8, fill=(22, 26, 34))
        s.rect((915, 830, 935, 870), (70, 76, 90))
        s.rr((895, 930, 955, 1000), 8, fill=(236, 232, 222))
        s.rect((850, 1020, 1000, 1034), (22, 26, 34))
        self.machine = s.done()
        self.name = glow_text("MARCOS", anton(96), CYAN, 18)
        self.sub = text_layer(TXT["bestfriend"], mont(32, 700), WHITE, stroke=3)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.machine)
        d = ImageDraw.Draw(img)
        on = (fi // 15) % 2 == 0
        d.ellipse((866, 735, 886, 755), fill=(60, 220, 120) if on else (20, 60, 35))
        steam(img, 925, 925, lt, 100, 90)
        sc = 0.76
        walk_end = 1.9
        if lt < walk_end:
            x = -160 + (340 + 160) * (lt / walk_end)
            q = int(lt * 2.4 * 12) % 12
            sp = draw_char("daniel", "stand", "neutral", sc, False, 1, q)
        else:
            x = 340
            sp = draw_char("daniel", "stand", "happy" if lt < 5.5 else "neutral", sc, blink(fi), 1)
        mpose = "wave" if 1.2 < lt < 3.4 else "stand"
        place(img, draw_char("marcos", mpose, "happy", sc, blink(fi, 2), -1), 700, YF, sc)
        place(img, sp, x, YF, sc)
        a = ease((lt - 0.5) / 0.3)
        paste_center(img, self.name, 700, 430 - (1 - a) * 20, a)
        paste_center(img, self.sub, 700, 500, ease((lt - 1.4) / 0.3))
        return img


class CalendarS(Scene):
    def __init__(self, s, e, st_t=2.27):
        super().__init__(s, e); self.st_t = st_t
    def prepare(self):
        self.bg = bedroom("red").convert("RGBA")
        P = Image.new("RGBA", (460, 540), (0, 0, 0, 0))
        d = ImageDraw.Draw(P)
        d.rounded_rectangle((0, 20, 460, 540), 26, fill=(241, 237, 228))
        d.rounded_rectangle((0, 20, 460, 150), 26, fill=(214, 48, 40))
        d.rectangle((0, 110, 460, 150), fill=(214, 48, 40))
        d.text((230, 85), TXT["cal_day"], font=mont(58, 850), fill=WHITE, anchor="mm")
        d.text((230, 330), "1", font=anton(280), fill=(24, 24, 28), anchor="mm")
        d.text((230, 490), TXT["cal_month"], font=mont(44, 800), fill=(60, 60, 66), anchor="mm")
        for x in (110, 230, 350):
            d.ellipse((x - 16, 4, x + 16, 36), fill=(30, 30, 36))
        st = Image.new("RGBA", (620, 220), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((10, 10, 610, 210), 24, outline=RED, width=14)
        sd.text((310, 112), TXT["stamp"], font=anton(140), fill=RED, anchor="mm")
        stamp = st.rotate(12, expand=True, resample=Image.BICUBIC)
        self.page = P.resize((int(P.width * 0.78), int(P.height * 0.78)), Image.LANCZOS)
        self.stamp = stamp.resize((int(stamp.width * 0.72), int(stamp.height * 0.72)), Image.LANCZOS)
        self.wall = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(self.wall).rectangle((0, 1100, W, H), fill=(52, 40, 34))
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        st_t = self.st_t
        shake = int(math.sin(lt * 90) * 12) if st_t <= lt < st_t + 0.25 else 0
        cx, cy = 790, 640
        paste_center(img, self.page, cx + shake, cy)
        if lt < 0.9:
            u = ease(lt / 0.8)
            top = self.page.rotate(-28 * u, expand=True, resample=Image.BICUBIC)
            paste_center(img, top, cx + 200 * u, cy - 800 * u, 1 - u * 0.6)
        if lt >= st_t:
            u = ease((lt - st_t) / 0.15)
            s = 1.7 - 0.7 * u
            sp = self.stamp.resize((int(self.stamp.width * s), int(self.stamp.height * s)))
            paste_center(img, sp, cx, cy + 20, u)
        pose = "head" if lt > st_t + 0.1 else "stand"
        sc = 0.84
        place(img, draw_char("daniel", pose, "surprised" if lt > 0.6 else "worried", sc, blink(fi), 1), 300, YF, sc)
        return img


class RadioS(Scene):
    def __init__(self, s, e, badge_t=1.98):
        super().__init__(s, e); self.bt = badge_t
    def prepare(self):
        self.bg = kitchen(True).convert("RGBA")
        s = SD()
        s.line([(860, 840), (960, 700)], (160, 160, 170), 6)
        s.rr((640, 830, 990, 1005), 30, fill=(96, 62, 42), outline=(62, 40, 26), width=5)
        s.ell((665, 850, 815, 990), fill=(40, 28, 20))
        for yy in range(862, 985, 16):
            for xx in range(677, 805, 16):
                if (xx - 740) ** 2 + (yy - 920) ** 2 < 62 ** 2:
                    s.ell((xx - 4, yy - 4, xx + 4, yy + 4), fill=(20, 14, 10))
        s.rr((835, 860, 970, 930), 10, fill=(230, 210, 150))
        for k in range(9):
            x = 845 + k * 14
            s.line([(x, 895 if k % 2 else 885), (x, 925)], (80, 60, 40), 2)
        s.ell((850, 945, 890, 985), fill=(50, 34, 24))
        s.ell((915, 945, 955, 985), fill=(50, 34, 24))
        self.radio = s.done()
        b = Image.new("RGBA", (560, 100), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.rounded_rectangle((0, 0, 560, 100), 50, fill=RED)
        bd.text((280, 52), TXT["same"], font=mont(44, 850), fill=WHITE, anchor="mm")
        self.badge = b
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        img.alpha_composite(self.radio)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for k in range(3):
            ph = (lt * 1.6 + k / 3) % 1
            r = 200 + ph * 120
            a = int(200 * (1 - ph))
            od.arc((815 - r, 915 - r, 815 + r, 915 + r), 200, 250, fill=(255, 230, 190, a), width=8)
            od.arc((815 - r, 915 - r, 815 + r, 915 + r), 290, 340, fill=(255, 230, 190, a), width=8)
        img.alpha_composite(ov)
        sc = 0.84
        expr = "worried" if lt < self.bt else "surprised"
        place(img, draw_char("daniel", "stand", expr, sc, blink(fi), 1), 300, YF, sc)
        if lt > self.bt:
            u = ease((lt - self.bt) / 0.18)
            paste_center(img, self.badge, 700, 520 + (1 - u) * 30, u)
        return img


class EmptyDeskS(Scene):
    def __init__(self, s, e, times=(2.44, 3.56, 4.69, 5.35), head_t=4.8, surp_t=2.3):
        super().__init__(s, e); self.times = times; self.head_t = head_t; self.surp_t = surp_t
    def prepare(self):
        self.bg = office().convert("RGBA")
        s = SD()
        s.rect((430, 960, 1050, 1000), (70, 78, 96))
        s.rect((460, 1000, 490, 1180), (50, 56, 70))
        s.rect((990, 1000, 1020, 1180), (50, 56, 70))
        s.rr((440, 1000, 640, 1150), 8, fill=(60, 68, 84))
        self.desk = s.done()
        def lay():
            return SD()
        m = lay()
        m.rr((560, 680, 880, 910), 14, fill=(20, 24, 32))
        m.rect((578, 698, 862, 892), (50, 110, 170))
        m.rect((598, 725, 760, 742), (140, 190, 230))
        m.rect((598, 765, 820, 778), (100, 160, 210))
        m.rect((598, 800, 790, 813), (100, 160, 210))
        m.rect((700, 910, 740, 945), (20, 24, 32))
        m.rr((660, 940, 780, 962), 6, fill=(20, 24, 32))
        p = lay()
        p.rect((900, 830, 1020, 962), (176, 141, 87))
        p.rect((912, 842, 1008, 950), (200, 220, 235))
        for cx, col in ((938, (60, 88, 130)), (980, (200, 140, 50))):
            p.ell((cx - 14, 868, cx + 14, 896), fill=(70, 60, 60))
            p.rr((cx - 21, 900, cx + 21, 950), 14, fill=col)
        g = lay()
        g.ell((505, 890, 545, 930), outline=(225, 220, 210), width=10)
        g.rr((452, 870, 522, 962), 12, fill=(232, 228, 218))
        g.text((487, 918), "M", anton(80), (200, 60, 50))
        n = lay()
        n.rr((630, 1004, 860, 1060), 10, fill=(176, 141, 87))
        n.text((745, 1033), "MARCOS", anton(84), (40, 30, 20))
        self.items = list(zip([m.done(), p.done(), g.done(), n.done()], self.times))
        self.outl = []
        for it, _ in self.items:
            x0, y0, x1, y1 = it.getbbox()
            o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(o)
            for x in range(x0, x1, 22):
                od.line((x, y0, min(x + 11, x1), y0), fill=(140, 160, 190, 130), width=3)
                od.line((x, y1, min(x + 11, x1), y1), fill=(140, 160, 190, 130), width=3)
            for y in range(y0, y1, 22):
                od.line((x0, y, x0, min(y + 11, y1)), fill=(140, 160, 190, 130), width=3)
                od.line((x1, y, x1, min(y + 11, y1)), fill=(140, 160, 190, 130), width=3)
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
                img.alpha_composite(L)
        sc = 0.82
        pose = "head" if lt > self.head_t else "stand"
        expr = "worried" if lt < self.surp_t else "surprised"
        place(img, draw_char("daniel", pose, expr, sc, blink(fi), 1), 230, YF, sc)
        return img


class NobodyS(Scene):
    def __init__(self, s, e, nb_t=2.47):
        super().__init__(s, e); self.nb_t = nb_t
    def prepare(self):
        self.bg = office().convert("RGBA")
        b = Image.new("RGBA", (110, 130), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.ellipse((5, 5, 105, 105), fill=WHITE)
        bd.polygon([(40, 95), (70, 95), (50, 125)], fill=WHITE)
        bd.text((55, 56), "?", font=anton(70), fill=(20, 20, 26), anchor="mm")
        self.bubble = b
        self.title = glow_text(TXT["who"], anton(110), WHITE, 16)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        nb = lt >= self.nb_t
        sc = 0.7
        for i, (st, x) in enumerate((("cw1", 590), ("cw2", 780), ("cw3", 965))):
            dx = int(math.sin(lt * 14 + i) * 8) if nb and lt < 4.3 else 0
            look = (-1 if int(lt * 3 + i) % 2 else 1) if nb and lt < 4.3 else -1
            place(img, draw_char(st, "stand", "confused", sc, blink(fi, i + 1), look), x + dx, YF, sc)
            bt = 0.3 + i * 0.3
            if lt > bt:
                u = ease((lt - bt) / 0.15)
                paste_center(img, self.bubble, x + dx + 40, 560 - (1 - u) * 30, u)
        sc2 = 0.82
        place(img, draw_char("daniel", "shrug", "worried", sc2, blink(fi), 1), 250, YF, sc2)
        if not nb:
            paste_center(img, self.title, 540, 420, ease(lt / 0.25))
        else:
            L = dissolve(self.title, clamp((lt - self.nb_t) / 1.6) * 0.85, fi, strip=14)
            if L is not None:
                paste_center(img, L, 540, 420, 1 - clamp((lt - self.nb_t) / 1.6) * 0.6)
            u = ease((lt - self.nb_t) / 0.25)
            ImageDraw.Draw(img).line((300, 425, 300 + 480 * u, 415), fill=RED, width=14)
        return img


class PhoneS(Scene):
    MSGS = R.Phone.MSGS
    def __init__(self, s, e, gone=4.1, empty_t=4.86):
        super().__init__(s, e); self.gone = gone; self.empty_t = empty_t
    def prepare(self):
        if TXT.get("msgs"):
            self.MSGS = TXT["msgs"]
        self.bg = bedroom("night").convert("RGBA")
        self.blanket = blanket()
        sw, sh = 360, 620
        self.sw, self.sh = sw, sh
        f = mont(24, 600)
        chat, y = [], 0
        rng = random.Random(9)
        for k in range(3):
            for side, txt in self.MSGS:
                txt = "jaja" if txt == "😂" else txt
                tw = int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(txt, font=f))
                bw = tw + 40
                x0 = 16 if side == "l" else sw - 16 - bw
                b = Image.new("RGBA", (bw, 54), (0, 0, 0, 0))
                bd = ImageDraw.Draw(b)
                bd.rounded_rectangle((0, 0, bw, 54), 18, fill=(36, 44, 52) if side == "l" else (22, 92, 78))
                bd.text((20, 27), txt, font=f, fill=(235, 240, 240), anchor="lm")
                chat.append((b, x0, y, rng.random()))
                y += 70
        self.chat, self.chat_h = chat, y
        hd = Image.new("RGBA", (sw, 90), (24, 34, 40, 255))
        hdd = ImageDraw.Draw(hd)
        hdd.ellipse((18, 18, 70, 70), fill=CYAN)
        hdd.text((44, 46), "M", font=anton(32), fill=(20, 30, 40), anchor="mm")
        hdd.text((86, 32), "Marcos", font=mont(28, 750), fill=WHITE, anchor="lm")
        hdd.text((86, 64), TXT["years"], font=mont(19, 500), fill=(150, 165, 175), anchor="lm")
        self.head = hd
        self.empty = text_layer(TXT["nomsg"], mont(28, 600), (140, 150, 160))
        body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(body)
        bd.rounded_rectangle((620, 420, 1020, 1090), 56, fill=(12, 12, 14), outline=(70, 72, 80), width=7)
        g = body.filter(ImageFilter.GaussianBlur(30))
        glowc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glowc).rounded_rectangle((600, 400, 1040, 1110), 70, fill=(80, 180, 220, 70))
        self.phone = Image.alpha_composite(glowc.filter(ImageFilter.GaussianBlur(40)), body)
        mask = Image.new("L", (sw, sh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw, sh), 40, fill=255)
        self.mask = mask
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 20, 60))
        img.alpha_composite(ov)
        sc = 0.8
        expr = "neutral" if lt < self.gone else ("worried" if lt < self.gone + 0.5 else "surprised")
        place(img, draw_char("daniel", "phone", expr, sc, blink(fi), 0, -1, False), 330, 1185, sc)
        img.alpha_composite(self.blanket)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((190, 560, 470, 900), fill=(110, 210, 235, 40))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
        img.alpha_composite(self.phone)
        scr = Image.new("RGBA", (self.sw, self.sh), (11, 20, 26, 255))
        off = -self.chat_h + self.sh + 40 + lt * 150
        for b, x, y, r in self.chat:
            yy = int(y + off)
            if yy < 50 or yy > self.sh:
                continue
            amt = clamp((lt - self.gone - r * 0.5) / 0.25)
            L = b if amt == 0 else dissolve(b, amt, fi + int(r * 1000), strip=8)
            if L is not None:
                scr.alpha_composite(L, (x, yy))
        scr.alpha_composite(self.head, (0, 0))
        if lt > self.empty_t:
            paste_center(scr, self.empty, self.sw / 2, self.sh / 2 + 20, ease((lt - self.empty_t) / 0.3))
        img.paste(scr, (640, 445), self.mask)
        return img


class LuciaS(Scene):
    def __init__(self, s, e, bub=2.4, fr=3.0, sub_t=3.75, name_t=4.65):
        super().__init__(s, e); self.bub, self.fr, self.sub_t, self.name_t = bub, fr, sub_t, name_t
    def prepare(self):
        bg = gradient((24, 18, 16), (14, 10, 10))
        bg = radial(bg, (330, 800), 600, (60, 50, 60), 0.4)
        bg = radial(bg, (780, 660), 520, (130, 80, 24), 0.55)
        self.bg = bg.convert("RGBA")
        fw, fh = 400, 470
        fr = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fr)
        fd.rounded_rectangle((0, 0, fw, fh), 36, fill=(70, 44, 26))
        fd.rounded_rectangle((14, 14, fw - 14, fh - 14), 26, fill=(236, 196, 140))
        lu = draw_char("lucia", "stand", "happy", 0.95, False, 0)
        # bust: head + shoulders inside the frame
        inner = Image.new("RGBA", (fw - 28, fh - 28), (236, 196, 140, 255))
        inner.alpha_composite(lu, (int((fw - 28) / 2 - 380 * 0.95), int(40 - (1130 - 935) * 0.95)))
        m = Image.new("L", inner.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, inner.width, inner.height), 26, fill=255)
        fr.paste(inner, (14, 14), m)
        g = Image.new("RGBA", (fw + 160, fh + 160), (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle((80, 80, fw + 80, fh + 80), 40, fill=AMBER + (200,))
        g = g.filter(ImageFilter.GaussianBlur(30))
        g.alpha_composite(fr, (80, 80))
        self.frame_img = g
        self.name = glow_text(TXT["lucia"], anton(110), AMBER, 18)
        self.sub = text_layer(TXT["sister"], mont(34, 700), WHITE, stroke=3)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        sc = 0.84
        expr = "worried" if lt < self.fr else "thinking"
        place(img, draw_char("daniel", "think", expr, sc, blink(fi), 1 if lt > self.fr else 0), 280, YF, sc)
        d = ImageDraw.Draw(img)
        for k, (bx, by, r) in enumerate(((420, 560, 14), (470, 515, 20), (530, 470, 26))):
            if lt > self.bub + k * 0.2:
                d.ellipse((bx - r, by - r, bx + r, by + r), fill=(236, 220, 190))
        if lt > self.fr:
            u = ease((lt - self.fr) / 0.5)
            fsc = 0.85 + 0.15 * u
            fi_ = self.frame_img.resize((int(self.frame_img.width * fsc), int(self.frame_img.height * fsc)))
            paste_center(img, fi_, 790, 680, u)
        if lt > self.sub_t:
            paste_center(img, self.sub, 790, 1075, ease((lt - self.sub_t) / 0.25))
        if lt > self.name_t:
            u = ease((lt - self.name_t) / 0.2)
            paste_center(img, self.name, 790, 1000 - (1 - u) * 20, u)
        return img


class ChoiceS(Scene):
    def card(self, letter, word, sub, col):
        c = Image.new("RGBA", (330, 390), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, 330, 390), 32, fill=(int(col[0] * 0.18), int(col[1] * 0.18), int(col[2] * 0.18), 240),
                            outline=col, width=7)
        d.ellipse((125, 30, 205, 110), fill=col)
        d.text((165, 72), letter, font=anton(58), fill=(14, 14, 18), anchor="mm")
        fs = 96
        while fs > 40 and d.textlength(word, font=anton(fs)) > 290:
            fs -= 4
        d.text((165, 200), word, font=anton(fs), fill=col, anchor="mm")
        y = 292
        for line in sub:
            d.text((165, y), line, font=mont(26, 650), fill=WHITE, anchor="mm")
            y += 38
        g = Image.new("RGBA", (410, 470), (0, 0, 0, 0))
        g.alpha_composite(c, (40, 40))
        gl = g.filter(ImageFilter.GaussianBlur(20))
        gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.6)))
        return Image.alpha_composite(gl, g)
    def __init__(self, s, e, b_t=2.3, vote_t=5.73, tom_t=9.03, worry_t=5.0):
        super().__init__(s, e); self.b_t, self.vote_t, self.tom_t, self.worry_t = b_t, vote_t, tom_t, worry_t
    def prepare(self):
        bg = R.dark_bg()
        bg = radial(bg, (200, 700), 500, (90, 60, 20), 0.35)
        bg = radial(bg, (880, 700), 500, (30, 70, 100), 0.35)
        self.bg = bg.convert("RGBA")
        self.title = glow_text(TXT["q"], anton(100), WHITE, 14)
        self.vote = glow_text(TXT["vote"], anton(88), YEL, 14)
        self.tom = glow_text(TXT["tom"], anton(88), WHITE, 14)
        self.a = self.card("A", TXT["a_word"], TXT["a_sub"], AMBER)
        self.b = self.card("B", TXT["b_word"], TXT["b_sub"], CYAN)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        if lt < self.vote_t:
            paste_center(img, self.title, 540, 430, ease(lt / 0.3))
        elif lt < self.tom_t:
            sc = 1 + 0.06 * abs(math.sin(lt * 5))
            v = self.vote.resize((int(self.vote.width * sc), int(self.vote.height * sc)))
            paste_center(img, v, 540, 430, ease((lt - self.vote_t) / 0.2))
        else:
            paste_center(img, self.tom, 540, 430, ease((lt - self.tom_t) / 0.3))
        ua = ease(lt / 0.45)
        pa = 1 + (0.04 * max(0, math.sin(lt * 5)) if lt > self.b_t + 0.7 else 0)
        A = self.a.resize((int(self.a.width * pa), int(self.a.height * pa))) if pa != 1 else self.a
        paste_center(img, A, 215 - (1 - ua) * 500, 760, ua)
        if lt > self.b_t:
            ub = ease((lt - self.b_t) / 0.45)
            pb = 1 + (0.04 * max(0, -math.sin(lt * 5)) if lt > self.b_t + 0.7 else 0)
            B = self.b.resize((int(self.b.width * pb), int(self.b.height * pb))) if pb != 1 else self.b
            paste_center(img, B, 865 + (1 - ub) * 500, 760, ub)
        look = -1 if lt < self.b_t else (1 if lt < self.b_t + 1.3 else (-1 if int(lt * 1.2) % 2 else 1))
        expr = "thinking" if lt < self.worry_t else "worried"
        sc = 0.72
        place(img, draw_char("daniel", "think", expr, sc, blink(fi), look), 540, YF, sc)
        return img


SCENES = [
    Hook(0.0, 7.30), Bed(7.30, 10.78, "alarm", ring_at=8.78), Kitchen(10.78, 12.53), Metro(12.53, 14.19),
    OfficeMeet(14.19, 21.16), Bed(21.16, 23.84, "night"), Bed(23.84, 28.20, "again", ring_at=25.63),
    CalendarS(28.20, 31.60), Kitchen(31.60, 32.80, again=True), Metro(32.80, 34.14, again=True),
    RadioS(34.14, 38.01), EmptyDeskS(38.01, 44.05), NobodyS(44.05, 49.24), PhoneS(49.24, 55.72),
    LuciaS(55.72, 61.50), ChoiceS(61.50, DUR),
]
R.SCENES = SCENES
R.NOZOOM = (ChoiceS, PhoneS)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        prepared = set()
        for tt in [float(x) for x in sys.argv[2:]]:
            fi = int(tt * FPS)
            i = max(k for k, s in enumerate(SCENES) if s.start * FPS <= fi + 0.01)
            if i not in prepared:
                SCENES[i].prepare(); prepared.add(i)
            R.render_frame(i, fi).save(f"{OUT}/still_{tt:05.1f}.jpg", quality=88)
    elif mode == "scenes":
        from multiprocessing import Pool
        idx = [int(x) for x in sys.argv[2:]] or list(range(len(SCENES)))
        with Pool(2) as pool:
            for f in pool.imap_unordered(R.render_scene, idx):
                print("done", f, flush=True)


# ---------------------------------------------------------------- escenarios 3D (desde 12-2026)
import sys as _sys, os as _os2
_sys.path.append(_os2.path.join(_os2.path.dirname(_os2.path.abspath(__file__)), "..", "engine"))
import rooms3d as _RM
def bedroom(mode="day"):
    return _RM.still({"day": "bedroom_day", "night": "bedroom_night", "red": "bedroom_red"}[mode])
def kitchen(tint=False):
    return _RM.still("kitchen_red" if tint else "kitchen")
def office():
    return _RM.still("office")
def metro_bg():
    return _RM.still("metro")
