"""The series car, drawn flat with PIL at 2x like chars.py.
The car is built from parts; each episode only changes the state dict,
so the same car stays identical across episodes and languages."""
import math, random
from functools import lru_cache
from PIL import Image, ImageDraw
from chars import mix

SS = 2
CWU, CHU = 1240, 520      # canvas in car units
OX, OY = 640, 440         # ground point under the car centre inside canvas

UGLY = dict(body=(139, 107, 74), front_door=(110, 139, 61), rear_door=(122, 90, 60), rust=True,
            dents=True, headlight="hanging", smoke=True, rims="steel_rusty", hubcap_missing=True,
            bumper_crooked=True, cracked=True, gloss=False)
PAINTED = dict(UGLY, body=(222, 56, 43), front_door=(222, 56, 43), rear_door=(222, 56, 43), rust=False,
               dents=False, gloss=True, bumper_crooked=False)
RIMS = dict(UGLY, rims="chrome", hubcap_missing=False)
CLASSIC = dict(UGLY, body=(233, 220, 192), front_door=(233, 220, 192), rear_door=(233, 220, 192), rust=False,
               dents=False, headlight="ok", smoke=False, rims="classic", hubcap_missing=False,
               bumper_crooked=False, cracked=False, gloss=True)
STATES = dict(ugly=UGLY, painted=PAINTED, rims=RIMS, classic=CLASSIC)

BODY = [(-440, -55), (-445, -205), (-420, -228), (-340, -345), (120, -350), (150, -340),
        (265, -232), (425, -212), (445, -190), (448, -60), (430, -45), (-425, -45)]
REAR_DOOR = [(-190, -60), (-190, -235), (-150, -330), (10, -332), (10, -60)]
FRONT_DOOR = [(18, -60), (18, -332), (130, -332), (215, -235), (215, -60)]
WIN = [[(-395, -225), (-325, -320), (-205, -320), (-205, -225)],
       [(-175, -235), (-140, -315), (-5, -317), (-5, -235)],
       [(30, -235), (30, -317), (125, -317), (198, -240)]]
WHEELS = (-270, 285)
WHEEL_Y = -70
EXHAUST = (-470, -62)          # car units, for smoke
HEADLIGHT = (432, -178)


@lru_cache(maxsize=256)
def car_sprite(state_name, scale=1.0, swing=0):
    """swing: hanging-headlight angle bucket (-4..4)."""
    st = STATES[state_name]
    f = scale * SS
    im = Image.new("RGBA", (int(CWU * f), int(CHU * f)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(x, y):
        return ((OX + x) * f, (OY + y) * f)

    def Poly(pts, col):
        d.polygon([P(x, y) for x, y in pts], fill=col)

    def E(cx, cy, r, col, ry=None):
        ry = r if ry is None else ry
        x0, y0 = P(cx - r, cy - ry); x1, y1 = P(cx + r, cy + ry)
        d.ellipse((x0, y0, x1, y1), fill=col)

    def R(box, r, col):
        x0, y0 = P(box[0], box[1]); x1, y1 = P(box[2], box[3])
        d.rounded_rectangle((x0, y0, x1, y1), r * f, fill=col)

    def Ln(pts, w, col):
        pp = [P(x, y) for x, y in pts]
        d.line(pp, fill=col, width=max(1, int(w * f)), joint="curve")
        r = w * f / 2
        for x, y in (pp[0], pp[-1]):
            d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    body = st["body"]
    seam = mix(body, (0, 0, 0), 0.35)
    # shadow
    E(0, -10, 500, (0, 0, 0, 80), 34)
    # exhaust pipe
    R((-478, -72, -418, -50), 8, (90, 94, 102))
    # body + lower shade
    Poly(BODY, body)
    Poly([(-443, -110), (446, -110), (448, -60), (430, -45), (-425, -45), (-440, -55)], mix(body, (0, 0, 0), 0.16))
    # doors
    Poly(REAR_DOOR, st["rear_door"])
    Poly(FRONT_DOOR, st["front_door"])
    for door in (REAR_DOOR, FRONT_DOOR):
        pts = door + [door[0]]
        Ln(pts, 5, seam)
    for dx in (-60, 150):
        R((dx, -212, dx + 42, -200), 6, (58, 61, 68))
    # windows
    for w in WIN:
        Poly(w, (156, 195, 216))
        bx = w[0][0]
        Poly([(bx + 26, -232), (bx + 62, -318), (bx + 84, -318), (bx + 48, -232)], (214, 234, 244))
    if st.get("cracked"):
        cx, cy = 90, -280
        for a in range(0, 360, 55):
            r = 28 + (a % 3) * 9
            Ln([(cx, cy), (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))], 3,
               (246, 252, 255))
        # tape on the rear door window
        tp = [(-160, -300), (-80, -262), (-88, -246), (-168, -284)]
        Poly(tp, (217, 201, 163))
    if st.get("gloss"):
        Ln([(-380, -298), (100, -303)], 12, mix(body, (255, 255, 255), 0.45))
        Ln([(-400, -178), (400, -173)], 8, mix(body, (255, 255, 255), 0.25))
    # mirror
    R((200, -262, 234, -238), 6, st["front_door"])
    # rust & dents
    if st.get("rust"):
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
    if st.get("dents"):
        Ln([(-120, -150), (-100, -140), (-80, -155)], 4, mix(st["rear_door"], (0, 0, 0), 0.4))
        Ln([(290, -190), (320, -178), (345, -192)], 4, mix(body, (0, 0, 0), 0.4))
    # bumpers
    if st.get("bumper_crooked"):
        Poly([(-468, -100), (-400, -92), (-404, -52), (-472, -62)], (90, 94, 102))
    else:
        R((-470, -98, -400, -56), 10, (90, 94, 102))
    R((405, -100, 465, -55), 10, (90, 94, 102))
    R((-448, -200, -424, -154), 6, (198, 40, 40))
    # headlight
    if st.get("headlight") == "hanging":
        R((415, -192, 449, -162), 6, (42, 44, 49))
        ang = swing * 0.09
        px, py = HEADLIGHT
        ex, ey = px + 75 * math.sin(-ang), py + 75 * math.cos(ang)
        Ln([(px, py), (px + 6, py + 40), (ex, ey)], 4, (30, 30, 30))
        cx, cy = ex, ey + 17
        pts = []
        for (ux, uy) in ((-22, -17), (22, -17), (22, 17), (-22, 17)):
            pts.append((cx + ux * math.cos(ang) - uy * math.sin(ang), cy + ux * math.sin(ang) + uy * math.cos(ang)))
        Poly(pts, (255, 242, 176))
    else:
        R((412, -196, 450, -164), 8, (255, 246, 200))
    # wheels
    for wx in WHEELS:
        wheel(d, P, f, wx, WHEEL_Y, st)
    return im.resize((int(CWU * scale), int(CHU * scale)), Image.LANCZOS)


def wheel(d, P, f, wx, wy, st):
    def E(cx, cy, r, col):
        x0, y0 = P(cx - r, cy - r); x1, y1 = P(cx + r, cy + r)
        d.ellipse((x0, y0, x1, y1), fill=col)
    E(wx, wy, 88, (22, 22, 28))
    E(wx, wy, 72, (34, 36, 42))
    rims = st.get("rims", "steel")
    if rims == "chrome":
        E(wx, wy, 54, (222, 228, 236))
        for k in range(6):
            a = k / 6 * 2 * math.pi + 0.3
            pp = [P(wx + 12 * math.cos(a), wy + 12 * math.sin(a)), P(wx + 48 * math.cos(a), wy + 48 * math.sin(a))]
            d.line(pp, fill=(142, 152, 165), width=int(10 * f))
        E(wx, wy, 14, (245, 247, 250))
        x0, y0 = P(wx - 46, wy - 46); x1, y1 = P(wx + 46, wy + 46)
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


def wheel_sprite(state_name, size):
    """Big single wheel for close-ups / vote cards."""
    st = STATES[state_name]
    f = size / 200 * SS
    im = Image.new("RGBA", (int(200 * f), int(200 * f)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(x, y):
        return ((100 + x) * f, (100 + y) * f)
    wheel(d, P, f, 0, 0, st)
    return im.resize((size, size), Image.LANCZOS)


def place_car(img, state_name, gx, gy, scale, t=0.0, shake=True):
    st = STATES[state_name]
    swing = int(round(math.sin(t * 3.1) * 4)) if st.get("headlight") == "hanging" else 0
    sp = car_sprite(state_name, round(scale, 3), swing)
    dy = int(round(2.5 * scale * math.sin(t * 23))) if (shake and st.get("smoke")) else 0
    _paste_clip(img, sp, int(gx - OX * scale), int(gy - OY * scale) + dy)


def _paste_clip(img, sp, px, py):
    cx, cy = max(0, -px), max(0, -py)
    rx, ry = min(sp.width, img.width - px), min(sp.height, img.height - py)
    if rx <= cx or ry <= cy:
        return
    img.alpha_composite(sp.crop((cx, cy, rx, ry)), (px + cx, py + cy))


def smoke(img, gx, gy, scale, t):
    """Black exhaust puffs for the ugly car, drawn per frame."""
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
