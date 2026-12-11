import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter
import render as R
import render2 as R2
import render_ep2 as E
from render import (W, H, FPS, anton, mont, CYAN, RED, AMBER, YEL, WHITE, clamp, ease, gradient, radial,
                    text_layer, glow_text, paste_center, with_alpha, dissolve, Scene)
from render2 import SD, YF, blink, Bed, ChoiceS, blanket, bedroom
from chars import draw_char, place
from render_ep2 import caveat, INK, door_panel, key_sprite

DUR = 64.60
R.DUR = DUR

L = dict(loopn="× 4", hud="EPISODIO 3  ·  BUCLE 4", lucia="LUCÍA", remembers="LE RECUERDA",
         date_small="1 dic.", date_big="Martes, 1 dic.", days="DÍAS",
         note=["Cada persona", "que me recuerda", "me mantiene aquí", "un poco más."],
         rule1="1 SEGUIDOR", rule2="= 1 RECUERDO", goal="META", follow="+ SEGUIR", back="¿VUELVE?",
         ep_next="EPISODIO 4 · MAÑANA", hall="3ºB")

PH = [
    (0.00, 0.91, "7:14."), (1.31, 2.98, "Martes, 1 de diciembre."), (3.50, 4.56, "Por cuarta vez."),
    (5.08, 7.13, "Daniel vive atrapado en el mismo día."), (7.69, 8.76, "Cada vez que se duerme,"),
    (9.05, 10.16, "todo vuelve a empezar…"), (10.78, 12.17, "y alguien desaparece."),
    (12.74, 14.66, "Primero fue Marcos, su mejor amigo."), (15.10, 16.82, "Solo su hermana Lucía le recuerda."),
    (17.35, 18.88, "Esta vez decidió el bucle:"), (19.32, 21.27, "Daniel usó la llave que dejó Marcos."),
    (21.75, 23.04, "El piso estaba vacío."), (23.52, 25.26, "Como si nunca hubiera vivido nadie."),
    (25.73, 27.35, "Solo una habitación cerrada."), (27.80, 28.24, "Dentro,"), (28.53, 29.76, "cientos de notas."),
    (30.19, 31.48, "Todas con la misma fecha:"), (31.90, 32.52, "martes,"), (32.74, 33.62, "1 de diciembre."),
    (34.14, 36.75, "Marcos llevaba en el bucle mucho más tiempo que Daniel."),
    (37.27, 38.54, "La última nota decía:"),
    (38.97, 42.26, "«Cada persona que me recuerda me mantiene aquí un poco más.»"),
    (42.73, 46.23, "Cada nuevo seguidor de este canal es alguien que recuerda a Marcos."),
    (46.70, 47.75, "Si llegamos a cien…"), (48.23, 48.85, "quizá vuelva."),
    (49.36, 51.12, "¿Daniel debe leer las notas…"), (51.40, 53.59, "o correr a ver si Lucía sigue existiendo?"),
    (54.07, 56.75, "Escribe Notas o Lucía en los comentarios."), (57.08, 58.81, "Aprovecha ahora que hay pocos votos:"),
    (59.09, 61.00, "tu voto puede decidir la historia."), (61.42, 62.40, "Porque esta noche…"),
    (62.81, 64.33, "Daniel tendrá que dormir."),
]

E.T2.update(dict(chose="DECIDIÓ EL BUCLE", a1="LLAVE", a1s=["Entrar en el", "piso de Marcos"],
                 b1="DESPIERTO", b1s=["No dormir en", "toda la noche"], sister="LA LLAVE DE MARCOS"))
R2.TXT.update(dict(q="¿QUÉ HACE DANIEL?", vote="¡VOTA EN COMENTARIOS!", tom="¡TU VOTO DECIDE!",
                   a_word="NOTAS", a_sub=["Leer todas", "las notas"],
                   b_word="LUCÍA", b_sub=["Ver si sigue", "existiendo"]))


def setup_text():
    R.build_caps(PH, DUR)
    R.HUD_T = text_layer("REINICIO", anton(70), WHITE, stroke=4)
    sub = text_layer(L["hud"], mont(28, 700), RED, stroke=3)
    def draw_hud(img, t):
        paste_center(img, R.HUD_T, W / 2, 255)
        a = 1.0 if t > 1.0 or int(t * 12) % 2 == 0 else 0.0
        paste_center(img, sub, W / 2, 322, a)
    R.draw_hud = draw_hud


# ---------------- backgrounds ----------------
def empty_flat():
    base = gradient((78, 80, 88), (52, 54, 60))
    s = SD(base)
    for (x0, y0, x1, y1) in ((90, 470, 330, 640), (420, 450, 560, 600), (700, 520, 980, 700), (140, 760, 420, 1000)):
        s.rect((x0, y0, x1, y1), (94, 96, 104))
    s.rect((0, 1160, W, 1185), (40, 40, 44))
    s.rect((0, 1185, W, H), (70, 66, 62))
    for x in range(0, W, 140):
        s.line([(x, 1185), (x - 60, H)], (60, 56, 52), 3)
    return s.done()


def bulb(img, lt, x=540, top=380, length=150):
    ang = math.sin(lt * 1.8) * 0.12
    bx = x + math.sin(ang) * length
    by = top + math.cos(ang) * length
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.ellipse((bx - 260, by - 200, bx + 260, by + 320), fill=(255, 220, 150, 40))
    ov = ov.filter(ImageFilter.GaussianBlur(60))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    d.line((x, top - 30, bx, by), fill=(30, 30, 30), width=4)
    d.rectangle((bx - 9, by - 6, bx + 9, by + 8), fill=(60, 60, 60))
    d.ellipse((bx - 20, by + 4, bx + 20, by + 50), fill=(255, 236, 180))


def dust(img, lt, n=40, seed=3):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x0, y0, sp, ph = rng.uniform(0, W), rng.uniform(380, 1180), rng.uniform(8, 25), rng.uniform(0, 6)
        x = (x0 + math.sin(lt * 0.7 + ph) * 30) % W
        y = 380 + ((y0 - 380 + lt * sp) % 800)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(220, 210, 190))


def clock_txt(txt):
    s = Image.new("RGBA", (260, 180), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 30, 240, 160), 26, fill=(30, 34, 44), outline=(60, 68, 86), width=5)
    d.rounded_rectangle((38, 48, 222, 142), 12, fill=(8, 10, 14))
    g = glow_text(txt, anton(74), RED, 10)
    s.alpha_composite(g, (130 - g.width // 2, 95 - g.height // 2))
    return s


# ---------------- scenes ----------------
class Wake4(E.WakeS):
    def prepare(self):
        super().prepare()
        self.x3 = glow_text(L["loopn"], anton(170), RED, 20)
    def frame(self, lt, t, fi):
        return super().frame(lt - 0.2, t, fi) if False else self._f(lt, t, fi)
    def _f(self, lt, t, fi):
        img = Bed.frame(self, lt, t, fi)
        if lt > 3.50:
            u = ease((lt - 3.50) / 0.15)
            sc = 1.5 - 0.5 * u
            x = self.x3.resize((int(self.x3.width * sc), int(self.x3.height * sc)))
            paste_center(img, x, 820, 560, u)
        return img


class RecapLucia(E.MarcosRecap):
    def __init__(self, s, e):
        super().__init__(s, e)
        self.h.update(dict(diss=1.4, diss_dur=0.8, surp=99, q=99))
    def prepare(self):
        super().prepare()
        self.lname = glow_text(L["lucia"], anton(90), AMBER, 16)
        self.lsub = text_layer(L["remembers"], mont(34, 800), WHITE, stroke=4)
    def frame(self, lt, t, fi):
        img = super().frame(lt, t, fi)
        if lt > 2.3:
            a = ease((lt - 2.3) / 0.4)
            place(img, draw_char("lucia", "stand", "sad", 0.8, blink(fi, 2), -1), 760, YF, 0.8, a)
            paste_center(img, self.lname, 760, 450, a)
            paste_center(img, self.lsub, 760, 525, ease((lt - 2.6) / 0.3))
        return img


class FlatS(Scene):
    def prepare(self):
        self.bg = empty_flat().convert("RGBA")
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        bulb(img, lt)
        dust(img, lt)
        sc = 0.82
        if lt < 1.3:
            x = -150 + (420 + 150) * (lt / 1.3)
            sp = draw_char("daniel", "stand", "worried", sc, False, 1, int(lt * 2.4 * 12) % 12)
        else:
            x = 420
            look = 0 if lt < 1.8 else (-1 if int(lt * 1.3) % 2 else 1)
            sp = draw_char("daniel", "stand", "worried" if lt < 2.0 else "surprised", sc, blink(fi), look)
        place(img, sp, x, YF, sc)
        return img


class ClosedRoomS(Scene):
    def prepare(self):
        bg = empty_flat()
        s = SD(bg)
        s.rr((560, 450, 900, 1185), 6, fill=(70, 56, 46))
        self.bg = s.done().convert("RGBA")
        self.panel = door_panel(270)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        bulb(img, lt, x=300)
        img.alpha_composite(self.panel, (595, 480))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fl = 0.7 + 0.3 * math.sin(lt * 9) * (1 if fi % 13 else 0.2)
        ImageDraw.Draw(ov).rectangle((600, 1170, 860, 1186), fill=(255, 230, 160, int(230 * fl)))
        ImageDraw.Draw(ov).ellipse((560, 1150, 900, 1240), fill=(255, 220, 150, int(90 * fl)))
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(6)))
        dust(img, lt, 25)
        sc = 0.82
        x = 330 + 60 * ease(lt / 1.2)
        place(img, draw_char("daniel", "stand", "worried", sc, blink(fi), 1), x, YF, sc)
        return img


def note_sprite(rng, date_txt):
    w, h = rng.randint(70, 100), rng.randint(70, 100)
    col = rng.choice([(250, 236, 140), (250, 246, 232), (255, 206, 176), (206, 232, 250)])
    n = Image.new("RGBA", (w, h), col + (255,))
    d = ImageDraw.Draw(n)
    d.rectangle((0, 0, w - 1, h - 1), outline=tuple(int(c * 0.85) for c in col), width=2)
    d.text((w / 2, 20), date_txt, font=caveat(22), fill=INK, anchor="mm")
    for y in range(38, h - 8, 12):
        d.line((8, y, w - 8 - rng.randint(0, 24), y), fill=(110, 110, 140), width=2)
    return n.rotate(rng.uniform(-14, 14), expand=True, resample=Image.BICUBIC)


class NotesS(Scene):
    def prepare(self):
        bg = empty_flat().convert("RGB")
        bg = radial(bg, (540, 700), 650, (120, 100, 60), 0.3)
        self.bg = bg.convert("RGBA")
        rng = random.Random(11)
        self.notes = []
        for i in range(230):
            sp = note_sprite(rng, L["date_small"])
            x, y = rng.uniform(40, 1040), rng.uniform(420, 1140)
            self.notes.append((sp, x, y, rng.uniform(0.6, 2.2)))
        big = Image.new("RGBA", (520, 360), (250, 236, 140, 255))
        d = ImageDraw.Draw(big)
        d.rectangle((0, 0, 519, 359), outline=(210, 196, 110), width=4)
        d.text((260, 130), L["date_big"], font=caveat(86), fill=INK, anchor="mm")
        for y in range(210, 340, 34):
            d.line((40, y, 470, y), fill=(110, 110, 140), width=4)
        self.big = big.rotate(-5, expand=True, resample=Image.BICUBIC)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        for sp, x, y, at in self.notes:
            if lt > at:
                paste_center(img, sp, x, y, ease((lt - at) / 0.12))
        bulb(img, lt)
        sc = 0.82
        place(img, draw_char("daniel", "stand", "surprised" if lt > 0.8 else "worried", sc, blink(fi), 1), 220, YF, sc)
        if lt > 2.39:
            u = ease((lt - 2.39) / 0.35)
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(110 * u))))
            s = 0.4 + 0.6 * u
            b = self.big.resize((int(self.big.width * s), int(self.big.height * s)))
            pulse = 1 + 0.04 * math.sin(lt * 6) if lt > 4.1 else 1
            if pulse != 1:
                b = b.resize((int(b.width * pulse), int(b.height * pulse)))
            paste_center(img, b, 620, 720, u)
        return img


class TallyS(Scene):
    def prepare(self):
        bg = empty_flat().convert("RGB")
        self.bg = radial(bg, (540, 700), 650, (90, 20, 20), 0.35).convert("RGBA")
        rng = random.Random(5)
        self.groups = []
        for gy in range(430, 1100, 78):
            for gx in range(60, 1020, 92):
                self.groups.append((gx + rng.randint(-6, 6), gy + rng.randint(-6, 6), rng.random()))
        rng.shuffle(self.groups)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        prog = clamp(lt / 2.2)
        nshow = int(len(self.groups) * ease(prog))
        for gx, gy, r in self.groups[:nshow]:
            for k in range(4):
                x = gx + k * 13
                d.line((x, gy, x + 2, gy + 52), fill=(30, 26, 26), width=5)
            d.line((gx - 8, gy + 44, gx + 52, gy + 8), fill=(30, 26, 26), width=5)
        bulb(img, lt)
        n = int(312 * ease(prog))
        num = glow_text(str(n), anton(220), RED, 22)
        paste_center(img, num, 640, 700)
        paste_center(img, glow_text(L["days"], anton(90), WHITE, 12), 640, 860, ease(lt / 0.3))
        sc = 0.82
        place(img, draw_char("daniel", "head" if lt > 1.0 else "stand", "surprised", sc, blink(fi), 1), 230, YF, sc)
        return img


class LastNoteS(Scene):
    def prepare(self):
        bg = gradient((40, 30, 24), (24, 18, 14))
        self.bg = radial(bg, (640, 700), 600, (140, 100, 60), 0.45).convert("RGBA")
        n = Image.new("RGBA", (620, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(n)
        d.rectangle((0, 0, 620, 520), fill=(250, 246, 232))
        for y in range(90, 520, 80):
            d.line((24, y, 596, y), fill=(200, 214, 236), width=3)
        d.rectangle((280, -10, 340, 30), fill=(230, 200, 120))
        self.paper = n
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        sc = 0.8
        place(img, draw_char("daniel", "stand", "surprised" if lt > 1.7 else "worried", sc, blink(fi), 1), 190, YF, sc)
        u = ease(lt / 0.4)
        note = self.paper.copy()
        d = ImageDraw.Draw(note)
        lines = L["note"]
        total = sum(len(x) for x in lines)
        shown = int(total * clamp((lt - 1.7) / 3.0))
        y = 76
        for ln in lines:
            k = max(0, min(len(ln), shown))
            d.text((34, y), ln[:k], font=caveat(64), fill=INK, anchor="ls")
            shown -= len(ln)
            y += 80
        if lt > 4.9:
            d.line((34, y - 70, 34 + 400 * ease((lt - 4.9) / 0.3), y - 70), fill=(190, 30, 30), width=6)
        note = note.rotate(3, expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", (note.width + 40, note.height + 40), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((20, 28, note.width + 20, note.height + 28), fill=(0, 0, 0, 120))
        paste_center(img, sh.filter(ImageFilter.GaussianBlur(14)), 660, 760, u)
        paste_center(img, note, 660, 740 + (1 - u) * 40, u)
        return img


class FollowersS(Scene):
    def prepare(self):
        bg = R.dark_bg()
        self.bg = radial(bg, (540, 760), 650, (24, 60, 90), 0.6).convert("RGBA")
        self.m = draw_char("marcos", "stand", "neutral", 0.8, False, 0)
        self.r1 = glow_text(L["rule1"], anton(86), WHITE, 14)
        self.r2 = glow_text(L["rule2"], anton(86), CYAN, 14)
        self.c100 = glow_text("100", anton(150), YEL, 20)
        self.back = glow_text(L["back"], anton(100), CYAN, 18)
        ic = Image.new("RGBA", (90, 110), (0, 0, 0, 0))
        d = ImageDraw.Draw(ic)
        d.ellipse((27, 6, 63, 42), fill=WHITE)
        d.rounded_rectangle((12, 48, 78, 100), 26, fill=WHITE)
        self.icon = ic
        self.plus = text_layer("+1", anton(40), YEL, stroke=4)
        fb = Image.new("RGBA", (300, 90), (0, 0, 0, 0))
        ImageDraw.Draw(fb).rounded_rectangle((0, 0, 300, 90), 20, fill=(254, 44, 85))
        ImageDraw.Draw(fb).text((150, 47), L["follow"], font=mont(40, 850), fill=WHITE, anchor="mm")
        self.fbtn = fb
        rng = random.Random(8)
        self.spots = []
        for k in range(18):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(330, 430)
            self.spots.append((540 + math.cos(a) * r * 0.95, 820 + math.sin(a) * r * 0.45, 0.4 + k * 0.17))
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        n = sum(1 for _, _, at in self.spots if lt > at)
        flash = 5.5 < lt < 5.9
        alpha = 1.0 if flash else 0.18 + 0.025 * n
        if fi % 9 == 0 and not flash:
            alpha *= 0.5
        place(img, self.m, 540, YF - 40, 0.8, alpha)
        for x, y, at in self.spots:
            if lt > at:
                u = ease((lt - at) / 0.2)
                paste_center(img, self.icon, x, y, u)
                if lt - at < 0.8:
                    paste_center(img, self.plus, x + 40, y - 50 - (lt - at) * 40, 1 - (lt - at) / 0.8)
        if lt < 5.5:
            paste_center(img, self.r1, 540, 420, ease(lt / 0.3))
            paste_center(img, self.r2, 540, 515, ease((lt - 0.3) / 0.3))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((150, 1080, 930, 1120), 20, fill=(40, 46, 60))
        fill = 0.08 + 0.12 * clamp(lt / 3.9) if lt < 3.97 else 0.2 + 0.8 * ease((lt - 3.97) / 0.8)
        d.rounded_rectangle((150, 1080, 150 + 780 * fill, 1120), 20, fill=YEL)
        d.text((150, 1050), L["goal"] + ": 100", font=mont(30, 800), fill=WHITE, anchor="lm")
        if lt > 3.97:
            paste_center(img, self.c100, 870, 980, ease((lt - 3.97) / 0.2))
        if lt > 5.5:
            paste_center(img, self.back, 540, 460, ease((lt - 5.5) / 0.15))
        sc = 1 + 0.06 * abs(math.sin(lt * 4))
        fb = self.fbtn.resize((int(300 * sc), int(90 * sc)))
        paste_center(img, fb, 260, 980, ease((lt - 0.8) / 0.3))
        return img


class SleepS(Scene):
    def prepare(self):
        self.bg = bedroom("night").convert("RGBA")
        self.blanket = blanket()
        self.clock = clock_txt("23:59")
        self.z = text_layer("Z", anton(80), (190, 200, 230))
        self.ep = text_layer(L["ep_next"], anton(60), WHITE, stroke=4)
    def frame(self, lt, t, fi):
        img = self.bg.copy()
        u = ease((lt - 1.5) / 1.0)
        yf = 1185 + (1402 - 1185) * u
        expr = "sleepy" if lt < 1.4 else ("tired" if u < 0.5 else "sleep")
        place(img, draw_char("daniel", "stand", expr, 0.8, False, 0, -1, False), 560, yf, 0.8)
        img.alpha_composite(self.blanket)
        img.alpha_composite(self.clock, (185 - 130, 815 - 95))
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 20, 80)))
        if u > 0.6:
            for k in range(3):
                ph = (lt * 0.5 + k / 3) % 1
                s = 0.5 + ph * 0.8
                z = self.z.resize((int(self.z.width * s), int(self.z.height * s)))
                paste_center(img, z, 660 + ph * 120, 680 - ph * 260, math.sin(ph * math.pi) * 0.9)
        if lt > 2.3:
            paste_center(img, self.ep, 540, 1110, ease((lt - 2.3) / 0.3))
        return img


SCENES = [
    Wake4(0.0, 5.08),
    E.LoopS(5.08, 12.74),
    RecapLucia(12.74, 17.35),
    E.VotedS(17.35, 21.75),
    FlatS(21.75, 25.73),
    ClosedRoomS(25.73, 27.80),
    NotesS(27.80, 34.14),
    TallyS(34.14, 37.27),
    LastNoteS(37.27, 42.73),
    FollowersS(42.73, 49.36),
    ChoiceS(49.36, 61.42, b_t=2.04, vote_t=4.71, tom_t=7.72, worry_t=5.0),
    SleepS(61.42, DUR),
]

def wire():
    setup_text()
    R.SCENES = SCENES
    R.NOZOOM = (ChoiceS, E.VotedS, FollowersS)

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
def empty_flat():
    return _RM.still("empty_flat")
