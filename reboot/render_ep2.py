import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import render as R
import render2 as R2
from render import (W, H, FPS, anton, mont, CYAN, RED, AMBER, YEL, WHITE, clamp, ease, gradient, radial,
                    text_layer, glow_text, paste_center, with_alpha, dissolve, Scene)
from render2 import SD, YF, blink, Bed, Hook, ChoiceS, clock_sprite, tag_x2
from chars import draw_char, place

DUR = 66.429
R.DUR = DUR

CAVEAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Caveat.ttf")
_cf = {}
def caveat(size, w=700):
    k = (size, w)
    if k not in _cf:
        f = ImageFont.truetype(CAVEAT, size)
        try:
            f.set_variation_by_axes([w])
        except Exception:
            pass
        _cf[k] = f
    return _cf[k]

INK = (36, 48, 96)
T2 = dict(marcos="MARCOS", chose="VOSOTROS ELEGISTEIS", a1="LUCÍA", a1s=["Contárselo", "a su hermana"],
          b1="SOLO", b1s=["Investigar", "sin nadie"], sister="LA HERMANA DE MARCOS", lucia="LUCÍA",
          knock="TOC  TOC", door="3ºB", calling="Llamando", calls="Llamadas", nonum1="Número no",
          nonum2="disponible", mother="SU MADRE", gap="UN HUECO", hand="LA LETRA DE MARCOS",
          note1="Ya ha empezado.", note1_size=78, note2="No duermas.", note2_size=104,
          luq="¿LUCÍA?", ep3="EPISODIO 3 · MAÑANA")

PH = [
    (0.00, 0.92, "7:14."),
    (1.41, 2.03, "Martes,"),
    (2.30, 3.16, "1 de diciembre."),
    (3.70, 4.80, "Por tercera vez."),
    (5.35, 7.44, "Daniel está atrapado en el mismo día."),
    (7.94, 8.99, "Cada vez que se duerme,"),
    (9.29, 10.40, "todo vuelve a empezar…"),
    (11.00, 12.15, "y alguien desaparece."),
    (12.73, 14.70, "Primero fue Marcos, su mejor amigo."),
    (15.27, 16.48, "Ya nadie le recuerda."),
    (17.04, 18.70, "Vosotros elegisteis que hablara con Lucía,"),
    (18.80, 20.48, "la hermana de Marcos."),
    (20.94, 22.69, "Daniel llamó a su puerta a las ocho."),
    (23.24, 25.12, "Lucía abrió con los ojos rojos."),
    (25.59, 26.41, "No había dormido."),
    (26.89, 28.64, "Ella sí recordaba a Marcos."),
    (29.08, 30.85, "Le había llamado cuarenta veces."),
    (31.35, 32.63, "El número ya no existía."),
    (33.12, 34.95, "Su madre no sabía de quién le hablaba."),
    (35.42, 38.71, "En las fotos familiares, había un hueco donde antes estaba él."),
    (39.22, 40.60, "Pero Lucía guardaba algo."),
    (41.11, 42.79, "Un sobre que apareció en su buzón."),
    (43.33, 44.43, "Con el nombre de Daniel."),
    (44.89, 46.11, "Con la letra de Marcos."),
    (46.54, 47.75, "Dentro había una llave…"),
    (48.23, 48.92, "y una nota:"),
    (49.47, 50.48, "«Ya ha empezado."),
    (50.96, 51.79, "No duermas.»"),
    (52.39, 55.43, "¿Daniel debe usar la llave para entrar en el piso de Marcos…"),
    (55.72, 58.73, "o quedarse despierto toda la noche para romper el bucle?"),
    (59.19, 62.15, "Escribe Llave o Despierto en los comentarios."),
    (62.58, 63.92, "Porque si Daniel se duerme…"),
    (64.45, 66.43, "mañana puede faltar Lucía."),
]
R.build_caps(PH, DUR)

R.HUD_T = text_layer("REINICIO", anton(70), WHITE, stroke=4)
HUD_SUB = text_layer("EPISODIO 2  ·  BUCLE 3", mont(28, 700), RED, stroke=3)
def draw_hud(img, t):
    paste_center(img, R.HUD_T, W / 2, 255)
    a = 1.0 if t > 1.0 or int(t * 12) % 2 == 0 else 0.0
    paste_center(img, HUD_SUB, W / 2, 322, a)
R.draw_hud = draw_hud


# ---------------- backgrounds ----------------
def living():
    base = gradient((74, 96, 94), (48, 64, 64))
    base = radial(base, (960, 640), 520, (160, 120, 60), 0.35)
    s = SD(base)
    s.rr((60, 430, 380, 780), 8, fill=(40, 52, 54))
    s.rect((78, 448, 362, 762), (204, 218, 228))
    s.rect((212, 448, 228, 762), (40, 52, 54))
    s.rect((78, 598, 362, 612), (40, 52, 54))
    s.rr((30, 410, 100, 820), 20, fill=(176, 120, 80))
    s.rr((340, 410, 410, 820), 20, fill=(176, 120, 80))
    for (x0, y0, x1, y1, c) in ((480, 460, 600, 560, (200, 160, 110)), (630, 480, 720, 590, (110, 150, 170))):
        s.rr((x0, y0, x1, y1), 4, fill=(60, 44, 34))
        s.rect((x0 + 10, y0 + 10, x1 - 10, y1 - 10), c)
    s.rr((440, 880, 1060, 1060), 40, fill=(150, 92, 72))
    s.rr((420, 1000, 1080, 1130), 30, fill=(172, 106, 84))
    s.rr((400, 960, 470, 1140), 26, fill=(160, 98, 78))
    s.rr((1030, 960, 1100, 1140), 26, fill=(160, 98, 78))
    s.rect((975, 640, 987, 1180), (60, 50, 44))
    s.poly([(930, 640), (1030, 640), (1010, 560), (950, 560)], (240, 226, 196))
    s.rect((0, 1180, W, H), (100, 72, 52))
    s.ell((180, 1150, 920, 1270), fill=(124, 62, 62))
    return s.done()


def corridor():
    base = gradient((128, 116, 102), (98, 88, 78))
    base = radial(base, (330, 420), 480, (220, 200, 160), 0.35)
    s = SD(base)
    s.rect((0, 900, W, 1180), (86, 72, 62))
    s.rect((0, 892, W, 904), (70, 58, 50))
    for x in range(0, W, 90):
        for y in range(1180, H, 90):
            c = (70, 68, 72) if ((x // 90) + (y // 90)) % 2 else (150, 146, 140)
            s.rect((x, y, x + 90, y + 90), c)
    s.ell((280, 380, 380, 420), fill=(250, 240, 210))
    s.rr((590, 440, 930, 1185), 6, fill=(90, 64, 48))
    s.rect((625, 475, 895, 1180), (40, 30, 26))
    s.rr((955, 600, 1035, 640), 6, fill=(196, 160, 80))
    s.text((995, 620), T2["door"], anton(56), (60, 40, 20))
    s.rr((640, 1168, 880, 1196), 6, fill=(110, 80, 60))
    return s.done()


def door_panel(width):
    width = max(30, int(width))
    p = Image.new("RGBA", (width, 705), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, width, 705), fill=(146, 100, 66))
    if width > 120:
        m = int(width * 0.12)
        d.rectangle((m, 40, width - m, 300), outline=(120, 80, 50), width=6)
        d.rectangle((m, 360, width - m, 660), outline=(120, 80, 50), width=6)
        d.ellipse((22, 340, 46, 364), fill=(210, 176, 90))
    else:
        d.rectangle((0, 0, 10, 705), fill=(110, 74, 48))
    return p


def lobby():
    base = gradient((92, 100, 112), (66, 72, 82))
    s = SD(base)
    for r in range(4):
        for c in range(3):
            x0, y0 = 70 + c * 150, 470 + r * 110
            s.rr((x0, y0, x0 + 140, y0 + 100), 6, fill=(150, 156, 166))
            s.rr((x0 + 30, y0 + 20, x0 + 110, y0 + 34), 4, fill=(60, 64, 72))
            s.rr((x0 + 50, y0 + 60, x0 + 90, y0 + 80), 3, fill=(230, 226, 210))
    s.rect((0, 1000, W, 1180), (78, 84, 96))
    for x in range(0, W, 90):
        for y in range(1180, H, 90):
            c = (60, 62, 70) if ((x // 90) + (y // 90)) % 2 else (130, 134, 140)
            s.rect((x, y, x + 90, y + 90), c)
    return s.done()


# ---------------- props ----------------
def envelope(w=600, h=380, name=True, opened=False):
    pad = int(h * 0.6) if opened else 0
    im = Image.new("RGBA", (w, h + pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if opened:
        d.polygon([(0, pad), (w, pad), (w / 2, 0)], fill=(226, 214, 186))
    d.rectangle((0, pad, w, pad + h), fill=(242, 232, 208), outline=(200, 186, 156), width=4)
    if not opened:
        d.line([(0, pad), (w / 2, pad + h * 0.52), (w, pad)], fill=(206, 192, 162), width=5)
    else:
        d.line([(0, pad + h), (w / 2, pad + h * 0.48), (w, pad + h)], fill=(214, 200, 170), width=4)
    d.rectangle((w - 110, pad + 26, w - 30, pad + 116), fill=(200, 70, 60))
    d.rectangle((w - 102, pad + 34, w - 38, pad + 108), outline=(250, 230, 220), width=3)
    if name:
        d.text((w / 2, pad + h * 0.66), "Daniel", font=caveat(int(h * 0.34)), fill=INK, anchor="mm")
    return im


def key_sprite():
    im = Image.new("RGBA", (360, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gold, dark = (226, 184, 82), (150, 112, 40)
    d.ellipse((10, 20, 130, 140), outline=dark, width=30)
    d.ellipse((14, 24, 126, 136), outline=gold, width=22)
    d.rounded_rectangle((118, 66, 340, 94), 8, fill=gold, outline=dark, width=3)
    for x in (250, 290, 320):
        d.rectangle((x, 92, x + 18, 128), fill=gold, outline=dark, width=3)
    g = im.filter(ImageFilter.GaussianBlur(14))
    g.putalpha(g.getchannel("A").point(lambda v: int(v * 0.7)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(g)
    out.alpha_composite(im)
    return out


def loop_ring(img, cx, cy, r, ang, col, w=20, alpha=1.0):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = int(255 * alpha)
    for off in (0, 180):
        a0 = ang + off
        a1 = a0 + 140
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a1, fill=col + (a,), width=w)
        t = math.radians(a1)
        px, py = cx + r * math.cos(t), cy + r * math.sin(t)
        tx, ty = -math.sin(t), math.cos(t)
        nx, ny = math.cos(t), math.sin(t)
        tip = (px + tx * 44, py + ty * 44)
        b1 = (px + nx * 30, py + ny * 30)
        b2 = (px - nx * 30, py - ny * 30)
        d.polygon([tip, b1, b2], fill=col + (a,))
    g = ov.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(g)
    img.alpha_composite(ov)


# ---------------- scenes ----------------
class WakeS(Bed):
    def __init__(self, s, e):
        super().__init__(s, e, "again", ring_at=s + 0.05)
    def prepare(self):
        super().prepare()
        self.x3 = glow_text("× 3", anton(170), RED, 20)
    def frame(self, lt, t, fi):
        img = super().frame(lt, t, fi)
        if lt > 3.70:
            u = ease((lt - 3.70) / 0.15)
            sc = 1.5 - 0.5 * u
            x = self.x3.resize((int(self.x3.width * sc), int(self.x3.height * sc)))
            paste_center(img, x, 820, 560, u)
        return img


class LoopS(Scene):
    def prepare(self):
        bg = R.dark_bg()
        self.bg = radial(bg, (540, 760), 650, (24, 50, 80), 0.6).convert("RGBA")
        self.clock = clock_sprite()
        self.ghost = R.person(820, 700, 0.62, (60, 66, 80), (150, 160, 180), glow=False)
        self.z = text_layer("Z", anton(70), (190, 200, 230))
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        extra = 0 if lt < 3.94 else 600 * (min(lt, 5.65) - 3.94)
        ang = (40 * lt + extra) % 360
        dark = 2.6 < lt < 3.94
        loop_ring(img, 540, 760, 360, ang, CYAN if lt < 5.65 else RED, 18)
        if dark:
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 20, 90)))
        expr = "sleep" if dark else ("surprised" if lt > 5.65 else "worried")
        sc = 0.8
        dx = 540 if lt < 5.65 else 540 - 160 * ease((lt - 5.65) / 0.4)
        place(img, draw_char("daniel", "stand", expr, sc, blink(fi) and not dark, 1 if lt > 5.9 else 0), dx, YF, sc)
        if dark:
            for k in range(3):
                ph = ((lt - 2.6) * 0.8 + k / 3) % 1
                s = 0.5 + ph * 0.7
                z = self.z.resize((int(self.z.width * s), int(self.z.height * s)))
                paste_center(img, z, 640 + ph * 100, 560 - ph * 200, math.sin(ph * math.pi) * 0.9)
        if 3.94 < lt < 5.8:
            a = ease((lt - 3.94) / 0.2) * (1 - ease((lt - 5.5) / 0.3))
            img.alpha_composite(with_alpha(self.clock, a), (540 - 130, 420 - 95))
        if lt > 5.65:
            a = ease((lt - 5.65) / 0.3)
            amt = clamp((lt - 6.3) / 1.0)
            L = dissolve(self.ghost, amt, fi)
            if L is not None:
                img.alpha_composite(with_alpha(L, a))
            if lt > 7.0:
                q = glow_text("?", anton(200), (110, 120, 140), 20)
                paste_center(img, q, 820, 820, ease((lt - 7.0) / 0.3) * 0.85)
        return img


class MarcosRecap(Hook):
    def __init__(self, s, e):
        super().__init__(s, e, tend=-2, x2=99, slide=-5, marcos=0.0, wave_end=1.6, diss=2.54, diss_dur=1.0,
                         surp=2.6, q=3.6)
    def prepare(self):
        super().prepare()
        self.name = glow_text(T2["marcos"], anton(90), CYAN, 16)
    def frame(self, lt, t, fi):
        img = super().frame(lt, t, fi)
        a = ease(lt / 0.3) * (1 - clamp((lt - 2.54) / 0.6))
        if a > 0:
            paste_center(img, self.name, 760, 470, a)
        return img


class VotedS(Scene):
    def prepare(self):
        bg = R.dark_bg()
        bg = radial(bg, (540, 760), 600, (100, 66, 20), 0.45)
        self.bg = bg.convert("RGBA")
        if T2.get("chosen", "a") == "b":
            self.a = ChoiceS.card(None, "B", T2["b1"], T2["b1s"], CYAN)
            self.b = ChoiceS.card(None, "A", T2["a1"], T2["a1s"], AMBER)
        else:
            self.a = ChoiceS.card(None, "A", T2["a1"], T2["a1s"], AMBER)
            self.b = ChoiceS.card(None, "B", T2["b1"], T2["b1s"], CYAN)
        self.title = glow_text(T2["chose"], anton(96), WHITE, 14)
        chk = Image.new("RGBA", (130, 130), (0, 0, 0, 0))
        d = ImageDraw.Draw(chk)
        d.ellipse((0, 0, 130, 130), fill=(60, 190, 100))
        d.line([(34, 68), (56, 92), (98, 40)], fill=WHITE, width=16, joint="curve")
        self.chk = chk
        self.sub = text_layer(T2["sister"], mont(40, 800), AMBER, stroke=4)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        paste_center(img, self.title, 540, 430, ease(lt / 0.3))
        u = ease((lt - 0.5) / 0.5)
        bx = 865 + 500 * ease((lt - 0.4) / 0.5)
        paste_center(img, self.b, bx, 760, 1 - ease((lt - 0.4) / 0.4) * 0.8)
        ax = 215 + (540 - 215) * u
        sc = 1 + 0.18 * u + 0.03 * math.sin(lt * 5) * u
        A = self.a.resize((int(self.a.width * sc), int(self.a.height * sc)))
        paste_center(img, A, ax, 760)
        if lt > 1.0:
            v = ease((lt - 1.0) / 0.15)
            s2 = 1.6 - 0.6 * v
            c = self.chk.resize((int(130 * s2), int(130 * s2)))
            paste_center(img, c, ax + 170, 560, v)
        if lt > 1.76:
            paste_center(img, self.sub, 540, 1090, ease((lt - 1.76) / 0.25))
        return img


class DoorS(Scene):
    def prepare(self):
        self.bg = corridor().convert("RGBA")
        self.name = glow_text(T2["lucia"], anton(84), AMBER, 16)
        self.knock = glow_text(T2["knock"], anton(64), WHITE, 10)
        warm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(warm).rectangle((625, 475, 895, 1180), fill=(120, 84, 54, 255))
        self.inside = radial(Image.new("RGB", (W, H), (40, 30, 26)), (760, 700), 300, (200, 150, 90), 0.6).convert("RGBA")
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rectangle((625, 475, 895, 1180), fill=255)
        self.inside.putalpha(m)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        open_t = 2.3
        u = ease((lt - open_t) / 0.45)
        if u > 0:
            img.alpha_composite(self.inside)
            place(img, draw_char("lucia", "stand", "tired", 0.78, blink(fi, 2), -1), 760, YF, 0.78, ease((lt - open_t) / 0.3))
        pw = 270 - 220 * u
        img.alpha_composite(door_panel(pw), (int(895 - pw), 475))
        sc = 0.8
        walk_end = 1.1
        if lt < walk_end:
            x = -150 + (330 + 150) * (lt / walk_end)
            sp = draw_char("daniel", "stand", "worried", sc, False, 1, int(lt * 2.4 * 12) % 12)
        else:
            x = 330
            pose = "wave" if 1.15 < lt < 1.9 else "stand"
            sp = draw_char("daniel", pose, "worried" if lt < open_t + 0.3 else "surprised", sc, blink(fi), 1)
        place(img, sp, x, YF, sc)
        if 1.15 < lt < 2.2:
            jig = int(math.sin(lt * 30) * 5)
            paste_center(img, self.knock, 620 + jig, 720, 1 - clamp((lt - 1.9) / 0.3))
        if lt > open_t + 0.4:
            v = ease((lt - open_t - 0.4) / 0.25)
            paste_center(img, self.name, 760, 450 - (1 - v) * 16, v)
        return img


class LuciaPhoneS(Scene):
    def prepare(self):
        self.bg = living().convert("RGBA")
        body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(body)
        bd.rounded_rectangle((620, 420, 1020, 1090), 56, fill=(12, 12, 14), outline=(70, 72, 80), width=7)
        glowc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glowc).rounded_rectangle((600, 400, 1040, 1110), 70, fill=(80, 180, 220, 70))
        self.phone = Image.alpha_composite(glowc.filter(ImageFilter.GaussianBlur(40)), body)
        self.mask = Image.new("L", (360, 620), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle((0, 0, 360, 620), 40, fill=255)
    def screen(self, lt):
        sw, sh = 360, 620
        scr = Image.new("RGBA", (sw, sh), (14, 22, 30, 255))
        d = ImageDraw.Draw(scr)
        dead = lt > 4.46
        if not dead:
            for k in range(2):
                ph = (lt * 0.9 + k / 2) % 1
                r = 80 + ph * 70
                d.ellipse((180 - r, 200 - r, 180 + r, 200 + r), outline=(127, 211, 255, int(200 * (1 - ph))), width=4)
        d.ellipse((100, 120, 260, 280), fill=(90, 96, 104) if dead else CYAN)
        d.text((180, 202), "M", font=anton(90), fill=(20, 30, 40), anchor="mm")
        if dead:
            d.line([(120, 140), (240, 260)], fill=RED, width=14)
            d.line([(240, 140), (120, 260)], fill=RED, width=14)
        d.text((180, 330), "Marcos", font=mont(40, 800), fill=WHITE, anchor="mm")
        if lt < 2.19:
            dots = "." * (1 + int(lt * 3) % 3)
            d.text((180, 385), T2["calling"] + dots, font=mont(26, 600), fill=(160, 175, 185), anchor="mm")
        elif not dead:
            n = 1 + int(39 * clamp((lt - 2.19) / 1.6))
            d.text((180, 385), T2["calls"], font=mont(26, 600), fill=(160, 175, 185), anchor="mm")
            d.text((180, 455), str(n), font=anton(96), fill=AMBER, anchor="mm")
        else:
            d.text((180, 385), T2["nonum1"], font=mont(30, 800), fill=RED, anchor="mm")
            d.text((180, 425), T2["nonum2"], font=mont(30, 800), fill=RED, anchor="mm")
        d.ellipse((140, 520, 220, 600), fill=(220, 60, 60))
        d.rounded_rectangle((158, 552, 202, 568), 8, fill=WHITE)
        return scr
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        sc = 0.8
        expr = "tired" if lt < 4.46 else "sad"
        place(img, draw_char("lucia", "phone", expr, sc, blink(fi, 2), 0), 320, YF, sc)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((180, 520, 460, 880), fill=(110, 210, 235, 40))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
        img.alpha_composite(self.phone)
        img.paste(self.screen(lt), (640, 445), self.mask)
        return img


class MotherS(Scene):
    def prepare(self):
        self.bg = living().convert("RGBA")
        b = Image.new("RGBA", (110, 130), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.ellipse((5, 5, 105, 105), fill=WHITE)
        bd.polygon([(40, 95), (70, 95), (50, 125)], fill=WHITE)
        bd.text((55, 56), "?", font=anton(70), fill=(20, 20, 26), anchor="mm")
        self.bubble = b
        self.label = text_layer(T2["mother"], mont(36, 800), (220, 190, 240), stroke=4)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        sc = 0.8
        place(img, draw_char("lucia", "stand", "sad", sc, blink(fi, 2), 1), 300, YF, sc)
        pose = "shrug" if lt > 0.6 else "stand"
        place(img, draw_char("madre", pose, "confused", 0.78, blink(fi, 3), -1), 770, YF, 0.78)
        paste_center(img, self.label, 770, 470, ease(lt / 0.3))
        if lt > 0.8:
            u = ease((lt - 0.8) / 0.15)
            paste_center(img, self.bubble, 860, 560 - (1 - u) * 30, u)
        return img


class PhotoS(Scene):
    def prepare(self):
        self.bg = living().convert("RGBA")
        self.bg.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 90)))
        pw, ph = 660, 520
        self.pw, self.ph = pw, ph
        base = gradient((150, 200, 230), (244, 222, 176)).crop((0, 0, pw, ph)).convert("RGBA")
        base = gradient((150, 200, 230), (244, 222, 176)).resize((pw, ph)).convert("RGBA")
        d = ImageDraw.Draw(base)
        d.rectangle((0, int(ph * 0.72), pw, ph), fill=(232, 210, 160))
        sc = 0.5
        place(base, draw_char("lucia", "stand", "happy", sc, False, 1, -1, False), 150, 640, sc)
        place(base, draw_char("madre", "stand", "happy", sc, False, 0, -1, False), 330, 640, sc)
        self.base = base
        mk = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        place(mk, draw_char("marcos", "stand", "happy", sc, False, -1, -1, False), 515, 640, sc)
        self.marcos = mk
        ghost = Image.new("RGBA", (pw, ph), (255, 255, 255, 0))
        ghost.putalpha(mk.getchannel("A").point(lambda v: int(v * 0.35)))
        edge = mk.getchannel("A").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
        eg = Image.new("RGBA", (pw, ph), (255, 255, 255, 0))
        eg.putalpha(edge)
        self.ghost = Image.alpha_composite(ghost, eg)
        fr = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
        ImageDraw.Draw(fr).rounded_rectangle((0, 0, pw + 60, ph + 60), 14, fill=(120, 84, 54))
        ImageDraw.Draw(fr).rounded_rectangle((12, 12, pw + 48, ph + 48), 8, fill=(90, 62, 40))
        self.frame_img = fr
        self.tag = text_layer(T2["gap"], mont(40, 850), WHITE, stroke=5)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        photo = self.base.copy()
        amt = clamp((lt - 1.3) / 1.0)
        if amt > 0.4:
            photo.alpha_composite(with_alpha(self.ghost, ease((amt - 0.4) / 0.6)))
        L = dissolve(self.marcos, amt, fi, strip=10)
        if L is not None:
            photo.alpha_composite(L)
        z = 1.0 + 0.04 * (lt / 3.8)
        fr = self.frame_img.copy()
        fr.alpha_composite(photo, (30, 30))
        fr = fr.resize((int(fr.width * z), int(fr.height * z)))
        paste_center(img, fr, 540, 760)
        if lt > 2.4:
            v = ease((lt - 2.4) / 0.25)
            paste_center(img, self.tag, 540 + 175 * z, 1080, v)
        return img


class EnvelopeS(Scene):
    def prepare(self):
        self.bg = lobby().convert("RGBA")
        self.env = envelope(600, 380)
        self.tag = text_layer(T2["hand"], mont(40, 850), CYAN, stroke=5)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        sc = 0.78
        place(img, draw_char("lucia", "stand", "tired", sc, blink(fi, 2), -1), 860, YF, sc, 1 - 0.5 * ease((lt - 2.0) / 0.5))
        bx, by = 70 + 150, 470 + 110  # mailbox row 1 col 1
        open_t = 1.89
        if lt > open_t:
            u = ease((lt - open_t) / 0.6)
            sz = 0.25 + 0.75 * u
            e = self.env.resize((int(600 * sz), int(380 * sz)))
            if u < 1:
                e = e.rotate(-12 * (1 - u), expand=True, resample=Image.BICUBIC)
            cx = (bx + 70) + (500 - (bx + 70)) * u
            cy = (by + 50) + (780 - (by + 50)) * u
            paste_center(img, e, cx, cy)
        else:
            d = ImageDraw.Draw(img)
            if lt > 1.4:
                d.rectangle((bx + 10, by + 40, bx + 130, by + 60), fill=(242, 232, 208))
        if lt > 4.11:
            d = ImageDraw.Draw(img)
            u = ease((lt - 4.11) / 0.4)
            d.line((330, 875, 330 + 340 * u, 875), fill=AMBER, width=8)
        if lt > 5.67:
            v = ease((lt - 5.67) / 0.25)
            paste_center(img, self.tag, 500, 1060, v)
            d = ImageDraw.Draw(img)
            d.polygon([(480, 1010), (520, 1010), (500, 975)], fill=CYAN + (int(255 * v),))
        return img


class KeyNoteS(Scene):
    def prepare(self):
        bg = gradient((40, 30, 24), (24, 18, 14))
        bg = radial(bg, (700, 760), 600, (140, 100, 60), 0.45)
        self.bg = bg.convert("RGBA")
        self.env = envelope(420, 266, name=True, opened=True)
        self.key = key_sprite()
        n = Image.new("RGBA", (500, 360), (0, 0, 0, 0))
        d = ImageDraw.Draw(n)
        d.rectangle((0, 0, 500, 360), fill=(250, 248, 238))
        for y in range(60, 360, 52):
            d.line((20, y, 480, y), fill=(200, 214, 236), width=2)
        self.note = n
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        sc = 0.8
        place(img, draw_char("daniel", "stand", "surprised" if lt > 0.3 else "worried", sc, blink(fi), 1), 220, YF, sc)
        paste_center(img, self.env, 760, 1010)
        ku = ease(lt / 0.7)
        k = self.key.rotate(-20 + 30 * ku, expand=True, resample=Image.BICUBIC)
        kx = 760 + (650 - 760) * ku
        ky = 1000 + (1110 - 1000) * ku
        if lt > 0.0:
            paste_center(img, k, kx, ky - 60 * math.sin(ku * math.pi), ku)
        if lt > 1.69:
            u = ease((lt - 1.69) / 0.35)
            note = self.note.copy()
            d = ImageDraw.Draw(note)
            if lt > 2.93:
                txt = T2["note1"]
                n = int(len(txt) * clamp((lt - 2.93) / 0.8))
                d.text((40, 120), txt[:n], font=caveat(T2["note1_size"]), fill=INK, anchor="ls")
            if lt > 4.42:
                txt = T2["note2"]
                n = int(len(txt) * clamp((lt - 4.42) / 0.6))
                d.text((40, 250), txt[:n], font=caveat(T2["note2_size"]), fill=(190, 30, 30), anchor="ls")
                if n == len(txt):
                    d.line((40, 270, 40 + 360 * ease((lt - 5.05) / 0.3), 270), fill=(190, 30, 30), width=7)
            nh = max(2, int(360 * u))
            note = note.resize((500, nh))
            note = note.rotate(-4, expand=True, resample=Image.BICUBIC)
            sh = Image.new("RGBA", (note.width + 40, note.height + 40), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rectangle((20, 26, note.width + 20, note.height + 26), fill=(0, 0, 0, 120))
            sh = sh.filter(ImageFilter.GaussianBlur(12))
            paste_center(img, sh, 700, 660)
            paste_center(img, note, 700, 650)
        return img


class ThreatS(Scene):
    def prepare(self):
        bg = gradient((10, 12, 22), (4, 5, 10))
        bg = radial(bg, (780, 760), 560, (120, 20, 20), 0.5)
        self.bg = bg.convert("RGBA")
        self.q = glow_text(T2["luq"], anton(120), RED, 18)
        self.ep = text_layer(T2["ep3"], anton(60), WHITE, stroke=4)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        sc = 0.8
        expr = "sleepy" if lt < 0.9 else "sleep"
        place(img, draw_char("daniel", "stand", expr, sc, False, 0), 270, YF, sc)
        lu = draw_char("lucia", "stand", "sad", sc, blink(fi, 2), -1)
        if lt > 1.87:
            amt = 0.15 + 0.45 * abs(math.sin((lt - 1.87) * 7)) * ease((lt - 1.87) / 0.6)
            if fi % 7 in (0, 1):
                amt = min(0.9, amt + 0.3)
            L = dissolve(lu, amt, fi, strip=12)
            if L is not None:
                place(img, L, 790, YF, sc, 1 - 0.3 * amt)
            paste_center(img, self.q, 790, 440, ease((lt - 1.87) / 0.25))
        else:
            place(img, lu, 790, YF, sc)
        if lt > 2.9:
            paste_center(img, self.ep, 540, 1110, ease((lt - 2.9) / 0.3))
        return img


R2.TXT.update(dict(q="¿QUÉ HACE DANIEL?", vote="¡VOTA EN COMENTARIOS!", tom="",
                   a_word="LLAVE", a_sub=["Entrar en el", "piso de Marcos"],
                   b_word="DESPIERTO", b_sub=["No dormir en", "toda la noche"]))

SCENES = [
    WakeS(0.0, 5.35),
    LoopS(5.35, 12.73),
    MarcosRecap(12.73, 17.04),
    VotedS(17.04, 20.94),
    DoorS(20.94, 26.89),
    LuciaPhoneS(26.89, 33.12),
    MotherS(33.12, 35.42),
    PhotoS(35.42, 39.22),
    EnvelopeS(39.22, 46.54),
    KeyNoteS(46.54, 52.39),
    ChoiceS(52.39, 62.58, b_t=3.33, vote_t=6.8, tom_t=999, worry_t=6.0),
    ThreatS(62.58, DUR),
]
def wire():
    R.SCENES = SCENES
    R.NOZOOM = (ChoiceS, LuciaPhoneS, VotedS)

if __name__ == "__main__":
    wire()
    mode = sys.argv[1]
    if mode == "stills":
        prepared = set()
        for tt in [float(x) for x in sys.argv[2:]]:
            fi = int(tt * FPS)
            i = max(k for k, s in enumerate(SCENES) if s.start * FPS <= fi + 0.01)
            if i not in prepared:
                SCENES[i].prepare(); prepared.add(i)
            R.render_frame(i, fi).save(f"{R.OUT}/still_{tt:05.1f}.jpg", quality=88)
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
def corridor():
    return _RM.still("corridor")
def living():
    return _RM.still("living")
def lobby():
    return _RM.still("lobby")
