"""The series car, drawn flat with PIL at 2x like chars.py.

A car is a plain dict of parts (see BASE). Every vote in bible.json is a small patch
to that dict, so the same car evolves identically across renders and languages.
"""
import math, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from chars import mix

SS = 2
CWU, CHU = 1240, 560      # canvas in car units
OX, OY = 640, 470         # ground point under the car centre inside canvas

PRIMER = (150, 152, 150)

# Day-1 car. Keys are the parts the bible can change.
BASE = dict(
    body=(139, 107, 74), front_door=(110, 139, 61), rear_door=(122, 90, 60),
    finish="rusty",          # rusty | primer | gloss | matte
    rust=True, dents=True, smoke=True, hubcap_missing=True,
    rims="steel_rusty",      # steel_rusty | steel | chrome | black | classic
    tires="normal",          # normal | wide | slim
    stance="high",           # high | low
    headlight="hanging",     # hanging | round | led | ok
    glass="cracked",         # cracked | clear | tinted
    bumper="crooked",        # crooked | sporty | classic | ok
    spoiler="none",          # none | small | big
    decal="none",            # none | stripes | flames
    exhaust="smoky",         # smoky | single | double
    neon="none",             # none | blue | pink
    seats="none",            # none | leather | fabric
    scoop=False, mirrors="body", plate="", roof="body", number=False,
    calipers="none", fog="none", rack=False, grille="none", engine="none",
    emblem="none", louvers=False, skirts=False, scratch=False,
)

CLASSIC = dict(BASE, body=(233, 220, 192), front_door=(233, 220, 192), rear_door=(233, 220, 192),
               finish="gloss", rust=False, dents=False, smoke=False, rims="classic",
               hubcap_missing=False, headlight="ok", glass="clear", bumper="classic", exhaust="single",
               number=True)


def make_state(patches=()):
    st = dict(BASE)
    for p in patches:
        st.update({k: (tuple(v) if isinstance(v, list) else v) for k, v in p.items()})
    return st


def norm(st):
    full = dict(BASE)
    full.update(st)
    return tuple(sorted((k, tuple(v) if isinstance(v, list) else v) for k, v in full.items()))


BODY = [(-440, -55), (-445, -205), (-420, -228), (-340, -345), (120, -350), (150, -340),
        (265, -232), (425, -212), (445, -190), (448, -60), (430, -45), (-425, -45)]
REAR_DOOR = [(-190, -60), (-190, -235), (-150, -330), (10, -332), (10, -60)]
FRONT_DOOR = [(18, -60), (18, -332), (130, -332), (215, -235), (215, -60)]
WIN = [[(-395, -225), (-325, -320), (-205, -320), (-205, -225)],
       [(-175, -235), (-140, -315), (-5, -317), (-5, -235)],
       [(30, -235), (30, -317), (125, -317), (198, -240)]]
WHEELS = (-270, 285)
WHEEL_Y = -70
EXHAUST = (-470, -62)
HEADLIGHT = (432, -178)
# close-up regions in car units: (cx, cy, half-width)
REGIONS = dict(front=(370, -160, 190), rear=(-390, -170, 190), wheel=(285, -90, 150),
               door=(100, -190, 210), roof=(-110, -320, 280), whole=(0, -190, 540),
               glass=(-100, -270, 320), underside=(0, -60, 540), side=(0, -150, 480))


def _font(size):
    for p in ("/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


@lru_cache(maxsize=512)
def _sprite_flat(key, scale=1.0, swing=0):
    st = dict(key)
    f = scale * SS
    im = Image.new("RGBA", (int(CWU * f), int(CHU * f)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    low = 18 if st["stance"] == "low" else 0

    def P(x, y, lift=True):
        return ((OX + x) * f, (OY + y + (low if lift else 0)) * f)

    def Poly(pts, col, lift=True):
        d.polygon([P(x, y, lift) for x, y in pts], fill=col)

    def E(cx, cy, r, col, ry=None, lift=True):
        ry = r if ry is None else ry
        x0, y0 = P(cx - r, cy - ry, lift); x1, y1 = P(cx + r, cy + ry, lift)
        d.ellipse((x0, y0, x1, y1), fill=col)

    def R(box, r, col, lift=True):
        x0, y0 = P(box[0], box[1], lift); x1, y1 = P(box[2], box[3], lift)
        d.rounded_rectangle((x0, y0, x1, y1), r * f, fill=col)

    def Ln(pts, w, col, lift=True):
        pp = [P(x, y, lift) for x, y in pts]
        d.line(pp, fill=col, width=max(1, int(w * f)), joint="curve")
        r = w * f / 2
        for x, y in (pp[0], pp[-1]):
            d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    body = tuple(st["body"])
    fdoor, rdoor = tuple(st["front_door"]), tuple(st["rear_door"])
    seam = mix(body, (0, 0, 0), 0.35)
    chrome = (214, 220, 228)

    if st["neon"] != "none":
        col = (70, 160, 255) if st["neon"] == "blue" else (255, 80, 200)
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        x0, y0 = P(-470, -40, False); x1, y1 = P(470, 20, False)
        gd.ellipse((x0, y0, x1, y1), fill=col + (220,))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26 * f)))
        d = ImageDraw.Draw(im)
    else:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        x0, y0 = P(-500, -44, False); x1, y1 = P(500, 24, False)
        ImageDraw.Draw(sh).ellipse((x0, y0, x1, y1), fill=(0, 0, 0, 80))
        im.alpha_composite(sh)
        d = ImageDraw.Draw(im)

    if st["exhaust"] == "double":
        R((-490, -80, -420, -64), 7, chrome)
        R((-490, -60, -420, -44), 7, chrome)
    elif st["exhaust"] == "single":
        R((-490, -72, -418, -52), 8, chrome)
    else:
        R((-478, -72, -418, -50), 8, (90, 94, 102))

    if st["spoiler"] == "big":
        Ln([(-400, -232), (-412, -300)], 10, (40, 40, 46))
        Ln([(-330, -300), (-340, -334)], 10, (40, 40, 46))
        Poly([(-470, -300), (-300, -320), (-296, -338), (-478, -318)], mix(body, (0, 0, 0), 0.15))

    Poly(BODY, body)
    Poly([(-443, -110), (446, -110), (448, -60), (430, -45), (-425, -45), (-440, -55)], mix(body, (0, 0, 0), 0.16))
    if st["roof"] == "black":
        Poly([(-420, -228), (-340, -345), (120, -350), (150, -340), (200, -290), (-400, -232)], (30, 32, 38))
    if st["spoiler"] == "small":
        Poly([(-446, -206), (-400, -214), (-392, -238), (-430, -232)], mix(body, (0, 0, 0), 0.22))

    Poly(REAR_DOOR, rdoor)
    Poly(FRONT_DOOR, fdoor)
    for door in (REAR_DOOR, FRONT_DOOR):
        Ln(door + [door[0]], 5, seam)
    for dx in (-60, 150):
        R((dx, -212, dx + 42, -200), 6, chrome if st["mirrors"] == "chrome" else (58, 61, 68))

    if st["decal"] == "stripes":
        sc = (245, 245, 245) if sum(body) < 380 else (28, 28, 32)
        Poly([(-444, -176), (446, -170), (446, -158), (-444, -164)], sc)
        Poly([(-444, -152), (446, -146), (446, -138), (-444, -144)], sc)
    elif st["decal"] == "flames":
        Poly([(440, -170), (300, -200), (330, -178), (220, -196), (250, -170), (130, -186), (170, -160),
              (60, -168), (120, -140), (230, -132), (200, -150), (330, -128), (300, -150), (440, -120)], (255, 140, 20))
        Poly([(440, -160), (330, -182), (350, -166), (260, -176), (280, -156), (380, -146), (360, -158), (440, -136)],
             (255, 214, 60))
    if st["emblem"] == "arrow":
        Poly([(-160, -170), (-60, -170), (-60, -186), (-20, -160), (-60, -134), (-60, -150), (-160, -150)], (245, 245, 245))
    elif st["emblem"] == "bolt":
        Poly([(-110, -200), (-70, -200), (-92, -166), (-62, -166), (-130, -110), (-104, -154), (-132, -154)], (255, 214, 40))
    if st["number"]:
        E(115, -165, 42, (248, 248, 244))
        d.text(P(115, -162), "7", font=_font(int(62 * f)), fill=(20, 20, 24), anchor="mm")
    if st["skirts"]:
        Poly([(-185, -62), (200, -62), (196, -38), (-181, -38)], mix(body, (0, 0, 0), 0.3))

    for i, w in enumerate(WIN):
        if i == 0 and st["louvers"]:
            Poly(w, (30, 32, 38))
            for k in range(6):
                y = -310 + k * 15
                Ln([(-386 + k * 7, y), (-210, y)], 5, mix(body, (0, 0, 0), 0.15))
            continue
        Poly(w, (156, 195, 216))
        if st["seats"] != "none" and i in (1, 2):
            sc = (120, 62, 40) if st["seats"] == "leather" else (70, 92, 124)
            sx = -60 if i == 1 else 70
            R((sx - 30, -290, sx + 30, -236), 14, sc)
            R((sx - 22, -308, sx + 22, -290), 8, sc)
        bx = w[0][0]
        Poly([(bx + 26, -232), (bx + 62, -318), (bx + 84, -318), (bx + 48, -232)], (214, 234, 244))
    if st["glass"] == "tinted":
        tint = Image.new("RGBA", im.size, (0, 0, 0, 0))
        td = ImageDraw.Draw(tint)
        for i, w in enumerate(WIN):
            if i == 0 and st["louvers"]:
                continue
            td.polygon([P(x, y) for x, y in w], fill=(14, 18, 26, 200))
        im.alpha_composite(tint)
        d = ImageDraw.Draw(im)
    if st["glass"] == "cracked":
        cx, cy = 90, -280
        for a in range(0, 360, 55):
            r = 28 + (a % 3) * 9
            Ln([(cx, cy), (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))], 3, (246, 252, 255))
        Poly([(-160, -300), (-80, -262), (-88, -246), (-168, -284)], (217, 201, 163))

    if st["finish"] == "gloss":
        Ln([(-412, -214), (410, -204)], 7, mix(body, (255, 255, 255), 0.45))
        Ln([(-420, -122), (430, -118)], 6, mix(body, (255, 255, 255), 0.22))

    if st["rack"]:
        Ln([(-300, -368), (80, -372)], 8, (40, 42, 48))
        for x in (-280, -100, 60):
            Ln([(x, -350), (x, -370)], 6, (40, 42, 48))
    if st["scoop"]:
        Poly([(290, -228), (345, -250), (372, -226)], mix(body, (0, 0, 0), 0.2))
        Poly([(336, -244), (348, -249), (368, -227), (356, -227)], (20, 20, 24))

    R((200, -262, 234, -238), 6, {"chrome": chrome, "black": (30, 32, 38)}.get(st["mirrors"], fdoor))

    if st["rust"]:
        rnd = random.Random(7)
        for (rx, ry, rr) in [(-330, -90, 34), (-250, -75, 22), (90, -85, 40), (150, -70, 22),
                             (330, -95, 28), (-420, -170, 20), (400, -150, 18), (-90, -300, 16)]:
            pts = []
            for k in range(12):
                a = k / 12 * 2 * math.pi
                rad = rr * (0.7 + 0.5 * rnd.random())
                pts.append((rx + rad * math.cos(a), ry + rad * math.sin(a)))
            Poly(pts, (164, 71, 31))
            E(rx + rr * 0.15, ry - rr * 0.1, rr * 0.35, (110, 43, 18))
    if st["dents"]:
        Ln([(-120, -150), (-100, -140), (-80, -155)], 4, mix(rdoor, (0, 0, 0), 0.4))
        Ln([(290, -190), (320, -178), (345, -192)], 4, mix(body, (0, 0, 0), 0.4))
    if st["scratch"]:
        Ln([(30, -214), (70, -202), (95, -216), (140, -198), (180, -210)], 5, (236, 236, 236))

    if st["bumper"] == "crooked":
        Poly([(-468, -100), (-400, -92), (-404, -52), (-472, -62)], (90, 94, 102))
        R((405, -100, 465, -55), 10, (90, 94, 102))
    elif st["bumper"] == "sporty":
        Poly([(-474, -104), (-400, -100), (-400, -44), (-482, -48)], mix(body, (0, 0, 0), 0.25))
        Poly([(405, -104), (470, -100), (482, -46), (380, -44)], mix(body, (0, 0, 0), 0.25))
        Poly([(370, -46), (492, -46), (492, -38), (370, -38)], (24, 24, 28))
    elif st["bumper"] == "classic":
        R((-480, -96, -400, -64), 14, chrome)
        R((405, -96, 476, -64), 14, chrome)
    else:
        R((-470, -98, -400, -56), 10, (90, 94, 102))
        R((405, -100, 465, -55), 10, (90, 94, 102))
    if st["grille"] == "mesh":
        R((428, -150, 454, -110), 4, (24, 24, 28))
        for gy in range(-146, -112, 8):
            for gx in (434, 446):
                E(gx + (gy % 16) / 4, gy, 2.6, (130, 134, 142))
    elif st["grille"] == "bars":
        R((428, -150, 454, -110), 4, (24, 24, 28))
        for gy in (-142, -130, -118):
            Ln([(431, gy), (451, gy)], 3, chrome)
    if st["fog"] != "none":
        E(442, -80, 12, (255, 214, 60) if st["fog"] == "yellow" else (250, 250, 255))
    R((-448, -200, -424, -154), 6, (198, 40, 40))
    if st["plate"]:
        R((-458, -146, -398, -116), 4, (250, 250, 246))
        d.text(P(-428, -131), str(st["plate"])[:6], font=_font(int(18 * f)), fill=(20, 30, 80), anchor="mm")
    if st["engine"] in ("v8", "original"):
        lbl = "V8" if st["engine"] == "v8" else "P-03"
        w = 46 if lbl == "V8" else 74
        R((256, -152, 256 + w, -124), 6, chrome)
        d.text(P(256 + w / 2, -138), lbl, font=_font(int(20 * f)), fill=(30, 30, 36), anchor="mm")

    hl = st["headlight"]
    if hl == "hanging":
        R((415, -192, 449, -162), 6, (42, 44, 49))
        ang = swing * 0.09
        px, py = HEADLIGHT
        ex, ey = px + 75 * math.sin(-ang), py + 75 * math.cos(ang)
        Ln([(px, py), (px + 6, py + 40), (ex, ey)], 4, (30, 30, 30))
        cx, cy = ex, ey + 17
        pts = [(cx + ux * math.cos(ang) - uy * math.sin(ang), cy + ux * math.sin(ang) + uy * math.cos(ang))
               for ux, uy in ((-22, -17), (22, -17), (22, 17), (-22, 17))]
        Poly(pts, (255, 242, 176))
    elif hl == "round":
        E(428, -180, 25, chrome)
        E(428, -180, 18, (255, 246, 200))
    elif hl == "led":
        Poly([(396, -198), (450, -190), (448, -176), (398, -184)], (190, 225, 255))
        Ln([(402, -191), (444, -185)], 3, (255, 255, 255))
    elif hl == "missing":
        R((415, -192, 449, -162), 6, (42, 44, 49))
    else:
        R((412, -196, 450, -164), 8, (255, 246, 200))

    for wx in WHEELS:
        if st["tires"] == "wide":
            x0, y0 = P(wx - 102, WHEEL_Y - 102); x1, y1 = P(wx + 102, WHEEL_Y + 102)
            d.chord((x0, y0, x1, y1), 180, 360, fill=mix(body, (0, 0, 0), 0.3))
        _wheel(d, lambda x, y: ((OX + x) * f, (OY + y) * f), f, wx, WHEEL_Y, st)
    return im.resize((int(CWU * scale), int(CHU * scale)), Image.LANCZOS)


def _wheel(d, P, f, wx, wy, st):
    def E(cx, cy, r, col):
        x0, y0 = P(cx - r, cy - r); x1, y1 = P(cx + r, cy + r)
        d.ellipse((x0, y0, x1, y1), fill=col)
    tire = {"wide": 78, "slim": 68}.get(st.get("tires", "normal"), 72)
    E(wx, wy, max(88, tire + 12), (22, 22, 28))
    E(wx, wy, tire, (34, 36, 42))
    rims = st.get("rims", "steel")
    rim_r = tire - 18
    if st.get("calipers", "none") != "none":
        col = (220, 40, 40) if st["calipers"] == "red" else (250, 200, 30)
        x0, y0 = P(wx - rim_r + 6, wy - rim_r + 6); x1, y1 = P(wx + rim_r - 6, wy + rim_r - 6)
        d.pieslice((x0, y0, x1, y1), 290, 30, fill=col)
    if rims in ("chrome", "black"):
        base = (222, 228, 236) if rims == "chrome" else (40, 42, 48)
        spoke = (142, 152, 165) if rims == "chrome" else (96, 100, 110)
        if st.get("calipers", "none") != "none":
            x0, y0 = P(wx - rim_r, wy - rim_r); x1, y1 = P(wx + rim_r, wy + rim_r)
            d.ellipse((x0, y0, x1, y1), outline=base, width=int(8 * f))
        else:
            E(wx, wy, rim_r, base)
        for k in range(6):
            a = k / 6 * 2 * math.pi + 0.3
            d.line([P(wx + 12 * math.cos(a), wy + 12 * math.sin(a)),
                    P(wx + (rim_r - 4) * math.cos(a), wy + (rim_r - 4) * math.sin(a))], fill=spoke, width=int(10 * f))
        E(wx, wy, 14, (245, 247, 250) if rims == "chrome" else (110, 114, 124))
        x0, y0 = P(wx - rim_r + 8, wy - rim_r + 8); x1, y1 = P(wx + rim_r - 8, wy + rim_r - 8)
        d.arc((x0, y0, x1, y1), 200, 250, fill=(255, 255, 255), width=int(5 * f))
    elif rims == "classic":
        E(wx, wy, 46, (239, 234, 224))
        E(wx, wy, 20, (201, 194, 178))
    else:
        E(wx, wy, 40, (127, 133, 140))
        for k in range(4):
            a = k / 4 * 2 * math.pi
            E(wx + 24 * math.cos(a), wy + 24 * math.sin(a), 5, (74, 78, 85))
        if rims == "steel_rusty":
            E(wx + 14, wy + 10, 12, (164, 71, 31))
        if not (st.get("hubcap_missing") and wx > 0):
            E(wx, wy, 13, (184, 190, 198))


def car_sprite(state, scale=1.0, swing=0):
    return _sprite(norm(state), round(scale, 3), swing)


def wheel_sprite(state, size):
    full = dict(BASE); full.update(state)
    f = size / 200 * SS
    im = Image.new("RGBA", (int(200 * f), int(200 * f)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _wheel(d, lambda x, y: ((100 + x) * f, (100 + y) * f), f, 0, 0, full)
    return im.resize((size, size), Image.LANCZOS)


def place_car(img, state, gx, gy, scale, t=0.0, shake=True):
    full = dict(BASE); full.update(state)
    swing = int(round(math.sin(t * 3.1) * 4)) if full["headlight"] == "hanging" else 0
    sp = car_sprite(full, scale, swing)
    dy = int(round(2.5 * scale * math.sin(t * 23))) if (shake and full["smoke"]) else 0
    _paste_clip(img, sp, int(gx - OX * scale), int(gy - OY * scale) + dy)


def _paste_clip(img, sp, px, py):
    cx, cy = max(0, -px), max(0, -py)
    rx, ry = min(sp.width, img.width - px), min(sp.height, img.height - py)
    if rx <= cx or ry <= cy:
        return
    img.alpha_composite(sp.crop((cx, cy, rx, ry)), (px + cx, py + cy))


def smoke(img, gx, gy, scale, t):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ex, ey = gx + EXHAUST[0] * scale, gy + EXHAUST[1] * scale
    for k in range(5):
        ph = (t * 0.9 + k / 5) % 1.0
        r = (26 + 70 * ph) * scale
        a = int(255 * min(1.0, 1.2 * (1 - ph ** 2)))
        x = ex - (40 + 170 * ph) * scale
        y = ey - 110 * ph * scale + 12 * scale * math.sin(k * 3 + t * 2)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(44, 44, 50, a))
        d.ellipse((x - r * 0.5, y - r * 0.7, x + r * 0.1, y - r * 0.1), fill=(70, 70, 78, a))
    img.alpha_composite(ov)


@lru_cache(maxsize=512)
def _sprite(key, scale=1.0, swing=0):
    """Coche con volumen (aspecto 3D)."""
    import look3d
    return look3d.shade(_sprite_flat(key, scale, swing), strength=0.9)
