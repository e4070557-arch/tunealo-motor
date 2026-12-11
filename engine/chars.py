"""Flat-vector character rig drawn with PIL at 2x supersampling."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
import importlib.util as _ilu, os as _os
_sp = _ilu.spec_from_file_location('look3d', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'engine', 'look3d.py'))
L3D = _ilu.module_from_spec(_sp); _sp.loader.exec_module(L3D)

SS = 2
CWU, CHU = 760, 1200      # canvas size in character units
OX, OY = 380, 1130        # origin (feet centre) inside canvas

def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))

STYLES = {
    "daniel": dict(skin=(238, 194, 158), hair=(54, 36, 24), top=(52, 88, 132), inner=(236, 236, 230),
                   pants=(38, 44, 62), shoes=(236, 236, 236), hair_style="daniel", open=True),
    "marcos": dict(skin=(170, 114, 80), hair=(26, 20, 18), top=(210, 140, 48), inner=(240, 236, 226),
                   pants=(70, 62, 52), shoes=(62, 42, 30), hair_style="curly", beard=True, glasses=True),
    "lucia": dict(skin=(244, 206, 176), hair=(132, 58, 30), top=(62, 124, 92), inner=(232, 226, 214),
                  pants=(36, 36, 46), shoes=(30, 30, 30), hair_style="long", open=True, female=True),
    "cw1": dict(skin=(226, 184, 150), hair=(40, 40, 44), top=(112, 118, 130), inner=(230, 230, 230),
                pants=(50, 52, 60), shoes=(30, 30, 34), hair_style="neat"),
    "cw2": dict(skin=(196, 146, 110), hair=(70, 40, 30), top=(132, 62, 72), inner=(230, 230, 230),
                pants=(44, 44, 52), shoes=(30, 30, 34), hair_style="bun", female=True),
    "cw3": dict(skin=(232, 196, 164), hair=(150, 150, 150), top=(52, 112, 112), inner=(230, 230, 230),
                pants=(48, 50, 58), shoes=(30, 30, 34), hair_style="bald", glasses=True),
    "madre": dict(skin=(206, 160, 124), hair=(176, 176, 180), top=(122, 82, 132), inner=(230, 226, 214),
                  pants=(60, 56, 70), shoes=(40, 34, 34), hair_style="bun", female=True, glasses=True),
    "pax1": dict(skin=(214, 170, 136), hair=(30, 26, 24), top=(90, 72, 110), inner=(220, 220, 220),
                 pants=(40, 40, 48), shoes=(30, 30, 30), hair_style="neat"),
    "pax2": dict(skin=(240, 210, 182), hair=(210, 170, 90), top=(150, 90, 50), inner=(220, 220, 220),
                 pants=(40, 40, 48), shoes=(30, 30, 30), hair_style="long", female=True),
}

# ---- CHATARRA / JUNKER cast ----
STYLES.update({
    "leo": dict(skin=(241, 196, 140), hair=(70, 42, 26), top=(246, 246, 242), inner=(246, 246, 242),
                pants=(46, 92, 170), shoes=(40, 40, 48), hair_style="cap_back", cap=(226, 58, 64),
                overalls=(46, 92, 170), freckles=True),
    "bruno": dict(skin=(226, 186, 150), hair=(24, 22, 26), top=(112, 116, 128), inner=(244, 244, 246),
                  pants=(96, 100, 112), shoes=(20, 20, 22), hair_style="neat", open=True, shades=True),
    "marta": dict(skin=(214, 168, 132), hair=(58, 34, 26), top=(40, 122, 88), inner=(240, 232, 214),
                  pants=(40, 44, 52), shoes=(30, 26, 26), hair_style="bun", female=True),
    "abuelo": dict(skin=(232, 190, 150), hair=(236, 236, 232), top=(138, 112, 82), inner=(238, 228, 206),
                   pants=(96, 80, 62), shoes=(52, 40, 32), hair_style="flatcap", cap=(104, 88, 70),
                   mustache=True, glasses=True, open=True),
})

DARK = (28, 22, 24)

ARMS = {
    "stand": ([(-100, -670), (-136, -530), (-140, -402)], [(100, -670), (136, -530), (140, -402)]),
    "coffee": ([(-100, -670), (-136, -530), (-140, -402)], [(100, -670), (150, -540), (58, -585)]),
    "phone": ([(-100, -670), (-140, -545), (-38, -575)], [(100, -670), (140, -545), (38, -575)]),
    "strap": ([(-100, -670), (-136, -530), (-140, -402)], [(100, -670), (168, -820), (132, -985)]),
    "wave": ([(-100, -670), (-136, -530), (-140, -402)], [(100, -670), (205, -745), (220, -885)]),
    "shrug": ([(-100, -670), (-195, -565), (-268, -615)], [(100, -670), (195, -565), (268, -615)]),
    "head": ([(-100, -670), (-205, -770), (-98, -885)], [(100, -670), (205, -770), (98, -885)]),
    "think": ([(-100, -670), (-125, -525), (30, -505)], [(100, -670), (150, -545), (48, -700)]),
    "hips": ([(-100, -670), (-200, -560), (-118, -452)], [(100, -670), (200, -560), (118, -452)]),
    "point": ([(-100, -670), (-136, -530), (-140, -402)], [(100, -670), (225, -650), (350, -640)]),
    "hold": ([(-100, -670), (-150, -545), (-60, -560)], [(100, -670), (150, -545), (60, -560)]),
    "cheer": ([(-100, -670), (-200, -780), (-235, -920)], [(100, -670), (200, -780), (235, -920)]),
}

# brow (outer_dy, inner_dy) for screen-left eye; right eye may differ
EXPR = {
    "neutral": dict(brow=(0, 0), eyes="dot", mouth="smile_small"),
    "happy": dict(brow=(-6, -6), eyes="happy", mouth="smile_big"),
    "sleep": dict(brow=(6, 6), eyes="closed", mouth="flat_small"),
    "sleepy": dict(brow=(5, 5), eyes="half", mouth="flat"),
    "grimace": dict(brow=(-2, 12), eyes="squint", mouth="wavy"),
    "surprised": dict(brow=(-18, -20), eyes="wide", mouth="o"),
    "worried": dict(brow=(4, -16), eyes="dot", mouth="frown"),
    "confused": dict(brow=(-16, -16), brow_r=(4, 6), eyes="dot", mouth="side"),
    "thinking": dict(brow=(-12, -12), brow_r=(2, 4), eyes="dot", mouth="flat", ly=-5),
    "tired": dict(brow=(4, -12), eyes="half", mouth="frown", rims=True),
    "sad": dict(brow=(4, -16), eyes="dot", mouth="frown", rims=True),
}


@lru_cache(maxsize=1024)
def _draw_char_flat(style, pose="stand", expr="neutral", scale=1.0, blink=False, look=0, walkq=-1,
              shadow=True, prop=None):
    st = STYLES[style]
    f = scale * SS
    im = Image.new("RGBA", (int(CWU * f), int(CHU * f)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    bob = 0.0
    sw = 0.0
    if walkq >= 0:
        ph = walkq / 12 * 2 * math.pi
        sw = math.sin(ph)
        bob = -abs(math.cos(ph)) * 10

    def P(x, y, b=True):
        return ((OX + x) * f, (OY + y + (bob if b else 0)) * f)

    def E(box, col, b=True):
        x0, y0 = P(box[0], box[1], b); x1, y1 = P(box[2], box[3], b)
        d.ellipse((x0, y0, x1, y1), fill=col)

    def R(box, r, col, outline=None, width=0, b=True):
        x0, y0 = P(box[0], box[1], b); x1, y1 = P(box[2], box[3], b)
        d.rounded_rectangle((x0, y0, x1, y1), r * f, fill=col, outline=outline, width=int(width * f))

    def Poly(pts, col, b=True):
        d.polygon([P(x, y, b) for x, y in pts], fill=col)

    def Ln(pts, w, col, b=True, caps=True):
        pp = [P(x, y, b) for x, y in pts]
        d.line(pp, fill=col, width=max(1, int(w * f)), joint="curve")
        if caps:
            r = w * f / 2
            for x, y in (pp[0], pp[-1]):
                d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    def Arc(box, a0, a1, col, w):
        x0, y0 = P(box[0], box[1]); x1, y1 = P(box[2], box[3])
        d.arc((x0, y0, x1, y1), a0, a1, fill=col, width=max(1, int(w * f)))

    skin, hair, top = st["skin"], st["hair"], st["top"]
    skin_d = mix(skin, (90, 50, 40), 0.25)
    top_d = mix(top, (0, 0, 0), 0.25)
    female = st.get("female", False)
    hs = st["hair_style"]

    if shadow:
        x0, y0 = P(-130, -18, False); x1, y1 = P(130, 16, False)
        d.ellipse((x0, y0, x1, y1), fill=(0, 0, 0, 90))

    # back hair
    if hs == "long":
        R((-120, -915, 120, -555), 95, hair)
    if hs == "bun":
        E((-40, -985, 40, -905), hair)
    if hs == "cap_back":
        for (x, y, r) in ((-88, -800, 30), (88, -800, 30), (-70, -850, 32), (70, -850, 32)):
            E((x - r, y - r, x + r, y + r), hair)
    if hs == "curly":
        for a in range(150, 395, 18):
            ra = math.radians(a)
            cx, cy = math.cos(ra) * 92, -805 + math.sin(ra) * 108
            E((cx - 36, cy - 36, cx + 36, cy + 36), hair)

    # legs
    fa = -55 + 48 * sw
    fb = 55 - 48 * sw
    Ln([(-46, -400), (fa, -20)], 76, st["pants"], caps=False)
    Ln([(46, -400), (fb, -20)], 76, st["pants"], caps=False)
    E((fa - 50, -40, fa + 40, 6), st["shoes"], b=False)
    E((fb - 40, -40, fb + 50, 6), st["shoes"], b=False)

    # torso
    tw = 100 if female else 114
    R((-tw, -702, tw, -382), 56, top)
    if st.get("open"):
        Poly([(-40, -695), (40, -695), (34, -400), (-34, -400)], st["inner"])
        Ln([(-40, -695), (-30, -400)], 8, top_d, caps=False)
        Ln([(40, -695), (30, -400)], 8, top_d, caps=False)
        Poly([(-40, -700), (-6, -640), (-62, -650)], top_d)
        Poly([(40, -700), (6, -640), (62, -650)], top_d)
    else:
        Poly([(-30, -700), (0, -660), (30, -700)], st["inner"])
        R((-tw, -420, tw, -382), 18, top_d)

    if st.get("overalls"):
        ov = st["overalls"]
        ov_d = mix(ov, (0, 0, 0), 0.25)
        R((-tw + 6, -520, tw - 6, -382), 30, ov)
        R((-70, -640, 70, -500), 18, ov)
        Ln([(-58, -630), (-78, -700)], 22, ov, caps=False)
        Ln([(58, -630), (78, -700)], 22, ov, caps=False)
        E((-60, -642, -40, -622), (242, 200, 76))
        E((40, -642, 60, -622), (242, 200, 76))
        R((-34, -610, 34, -560), 8, ov_d)
        E((40, -470, 70, -440), (0, 0, 0, 60))

    # neck, ears, face
    R((-26, -730, 26, -686), 10, skin_d)
    E((-102, -812, -70, -760), skin_d)
    E((70, -812, 102, -760), skin_d)
    if hs == "daniel":
        E((-96, -922, 96, -770), hair)
    elif hs in ("neat", "bun"):
        E((-93, -920, 93, -790), hair)
    elif hs in ("long",):
        E((-100, -928, 100, -780), hair)
    elif hs == "curly":
        E((-96, -935, 96, -790), hair)
    elif hs == "flatcap":
        R((-92, -830, -76, -770), 6, hair)
        R((76, -830, 92, -770), 6, hair)
    E((-86, -893, 86, -688), skin)
    if hs == "daniel":
        R((-90, -826, -76, -768), 6, hair)
        R((76, -826, 90, -768), 6, hair)
    if hs == "bald":
        R((-92, -836, -78, -770), 6, hair)
        R((78, -836, 92, -770), 6, hair)

    if st.get("beard"):
        Poly([(-85, -795), (-82, -745), (-56, -700), (0, -682), (56, -700), (82, -745), (85, -795),
              (62, -762), (30, -748), (0, -752), (-30, -748), (-62, -762)], hair)
        E((-28, -752, 28, -712), skin)

    # face
    ex_ = EXPR[expr]
    lx = look * 9
    ly = ex_.get("ly", 0)
    eyes = "closed" if blink and ex_["eyes"] in ("dot", "wide", "half") else ex_["eyes"]
    cheek = mix(skin, (232, 120, 110), 0.35)
    E((-66, -762, -40, -742), cheek)
    E((40, -762, 66, -742), cheek)
    for side in (-1, 1):
        ex, ey = 32 * side, -786
        if eyes == "dot":
            E((ex - 9 + lx, ey - 13 + ly, ex + 9 + lx, ey + 13 + ly), DARK)
            E((ex - 3 + lx, ey - 9 + ly, ex + 2 + lx, ey - 4 + ly), (255, 255, 255))
        elif eyes == "wide":
            E((ex - 17, ey - 19, ex + 17, ey + 19), DARK)
            E((ex - 14, ey - 16, ex + 14, ey + 16), (255, 255, 255))
            E((ex - 7 + lx, ey - 7, ex + 7 + lx, ey + 7), DARK)
        elif eyes == "closed":
            Arc((ex - 16, ey - 12, ex + 16, ey + 10), 15, 165, DARK, 6)
        elif eyes == "happy":
            Arc((ex - 16, ey - 6, ex + 16, ey + 16), 195, 345, DARK, 6)
        elif eyes == "half":
            x0, y0 = P(ex - 11 + lx, ey - 12); x1, y1 = P(ex + 11 + lx, ey + 12)
            d.chord((x0, y0, x1, y1), 0, 180, fill=DARK)
            Ln([(ex - 14, ey), (ex + 14, ey)], 5, DARK)
        if ex_.get("rims"):
            Arc((ex - 16, ey + 2, ex + 16, ey + 22), 20, 160, (205, 80, 80), 5)
        if eyes == "squint":
            Ln([(ex - 12 * side, ey - 9), (ex + 8 * side, ey), (ex - 12 * side, ey + 9)], 6, DARK)
        # brows
        bo, bi = ex_["brow"] if side == -1 else ex_.get("brow_r", ex_["brow"])
        outer, inner = (ex - 22 * (-side) * -1, ex + 0) if False else (32 * side + 22 * side, 32 * side - 20 * side)
        Ln([(outer, -824 + bo), (inner, -826 + bi)], 8, hair if hs != "bald" else (120, 120, 120))
    # nose
    Ln([(2, -778), (8, -756), (-2, -752)], 5, skin_d, caps=True)
    # mouth
    m = ex_["mouth"]
    if m == "smile_small":
        Arc((-22, -752, 22, -722), 20, 160, DARK, 6)
    elif m == "smile_big":
        x0, y0 = P(-34, -752); x1, y1 = P(34, -706)
        d.chord((x0, y0, x1, y1), 0, 180, fill=(128, 42, 44))
    elif m == "flat_small":
        Ln([(-12, -730), (12, -730)], 5, DARK)
    elif m == "flat":
        Ln([(-18, -730), (18, -730)], 6, DARK)
    elif m == "wavy":
        Ln([(-24, -728), (-12, -736), (0, -728), (12, -736), (24, -728)], 5, DARK)
    elif m == "o":
        E((-14, -750, 14, -712), (110, 36, 38))
    elif m == "frown":
        Arc((-22, -730, 22, -704), 200, 340, DARK, 6)
    elif m == "side":
        Ln([(-8, -728), (20, -736)], 5, DARK)

    if st.get("freckles"):
        for fx in (-52, -42, 42, 52):
            E((fx - 3, -752 - (fx % 3), fx + 3, -746 - (fx % 3)), mix(skin, (150, 80, 40), 0.45))
    if st.get("mustache"):
        Poly([(-44, -742), (-26, -760), (0, -754), (26, -760), (44, -742), (22, -748), (0, -744), (-22, -748)],
             st["hair"])

    # front hair
    if hs == "daniel":
        Poly([(-90, -800), (-95, -852), (-76, -896), (-40, -924), (6, -934), (52, -920), (84, -892),
              (96, -842), (90, -800), (72, -842), (46, -860), (24, -842), (0, -864), (-26, -846),
              (-52, -866), (-74, -838)], hair)
    elif hs in ("neat", "bun"):
        Poly([(-90, -808), (-92, -868), (-52, -916), (52, -916), (92, -868), (90, -808), (64, -852),
              (-64, -852)], hair)
    elif hs == "long":
        Poly([(-94, -790), (-92, -872), (-52, -920), (20, -930), (82, -896), (98, -830), (94, -770),
              (62, -850), (10, -874), (-40, -862), (-80, -824)], hair)
    elif hs == "curly":
        for x in range(-72, 80, 36):
            E((x - 30, -900, x + 30, -840), hair)
    elif hs == "cap_back":
        cap = st["cap"]
        cap_d = mix(cap, (0, 0, 0), 0.22)
        Poly([(-30, -872), (-14, -842), (0, -868), (16, -844), (30, -870)], hair)
        x0, y0 = P(-94, -960); x1, y1 = P(94, -800)
        d.chord((x0, y0, x1, y1), 180, 360, fill=cap)
        R((-96, -890, 96, -864), 10, cap_d)
        Poly([(-90, -892), (-160, -878), (-160, -862), (-90, -866)], cap_d)
        R((-16, -884, 16, -866), 6, (240, 240, 236))
    elif hs == "flatcap":
        cap = st["cap"]
        x0, y0 = P(-96, -950); x1, y1 = P(96, -820)
        d.chord((x0, y0, x1, y1), 180, 360, fill=cap)
        Poly([(-96, -886), (96, -886), (112, -860), (-60, -856)], mix(cap, (0, 0, 0), 0.2))
    if st.get("glasses"):
        for side in (-1, 1):
            ex = 32 * side
            R((ex - 27, -806, ex + 27, -766), 10, None, outline=(30, 30, 34), width=5)
        Ln([(-5, -790), (5, -790)], 5, (30, 30, 34), caps=False)
    if st.get("shades"):
        for side in (-1, 1):
            ex = 32 * side
            R((ex - 30, -808, ex + 30, -764), 12, (22, 24, 30))
            R((ex - 20, -802, ex - 6, -794), 4, (90, 96, 110))
        Ln([(-6, -792), (6, -792)], 6, (22, 24, 30), caps=False)

    # props behind hands
    arms = ARMS.get(pose, ARMS["stand"])
    A, B = [list(p) for p in arms]
    if walkq >= 0:
        A = [(-100, -670), (-136 - 18 * sw, -530), (-140 - 46 * sw, -404)]
        B = [(100, -670), (136 + 18 * sw, -530), (140 + 46 * sw, -404)]
    if pose == "phone":
        R((-46, -660, 46, -500), 14, (22, 22, 26))
        R((-38, -650, 38, -512), 8, (110, 210, 235))
    for arm in (A, B):
        Ln(arm, 58, top)
        hx, hy = arm[-1]
        E((hx - 30, hy - 30, hx + 30, hy + 30), skin)
    if pose == "coffee" or prop == "mug":
        hx, hy = B[-1]
        x0 = hx - 52
        R((x0 - 4, hy - 46, x0 + 54, hy + 34), 10, (236, 232, 222))
        R((x0 - 4, hy - 14, x0 + 54, hy + 2), 0, (200, 60, 50))
        E((hx - 26, hy - 26, hx + 26, hy + 26), skin)

    return im.resize((int(CWU * scale), int(CHU * scale)), Image.LANCZOS)


def place(img, sprite, x, yfeet, scale, alpha=1.0):
    from render import with_alpha
    if alpha <= 0:
        return
    s = sprite if alpha >= 1 else with_alpha(sprite, alpha)
    px, py = int(x - OX * scale), int(yfeet - OY * scale)
    cx, cy = max(0, -px), max(0, -py)
    rx = min(s.width, img.width - px)
    ry = min(s.height, img.height - py)
    if rx <= cx or ry <= cy:
        return
    if cx or cy or rx < s.width or ry < s.height:
        s = s.crop((cx, cy, rx, ry))
    img.alpha_composite(s, (px + cx, py + cy))


@lru_cache(maxsize=1024)
def draw_char(style, pose="stand", expr="neutral", scale=1.0, blink=False, look=0, walkq=-1, shadow=True, prop=None):
    """Personaje con volumen (aspecto 3D): el dibujo plano + iluminación de look3d.shade."""
    return L3D.shade(_draw_char_flat(style, pose, expr, scale, blink, look, walkq, shadow, prop))
