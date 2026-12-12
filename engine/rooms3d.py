"""Escenarios 3D low-poly para las series (estilo «Nightmare Roulette»): habitaciones con luz real y cámara viva.

Cada escenario se construye en metros con el suelo en y=0 y la pared del fondo en z=0. La cámara se calibra para que
los personajes 2D (pies en y≈1235 px, ~1,75 m ≈ 900 px) encajen delante de la pared, así los motores existentes pueden
seguir pegando sus personajes, carteles y subtítulos encima.

    still(name)            -> PIL RGBA 1080x1920 (fondo fijo, para las escenas hechas)
    live(name)(lt, dur)    -> PIL RGBA del fotograma con la cámara moviéndose (escenas libres)
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from gl3d import (Renderer, Scene, Camera, box, cylinder, sphere, ellipsoid, tube, poly_flat, terrain, bezier,
                  T, S, RX, RY, RZ, chain, Mesh, _n)

W, H = 1080, 1920
_R = None
_PID = None
def renderer():
    global _R, _PID
    if _R is None or _PID != os.getpid():
        _R = Renderer(W, H, samples=4, shadow_res=2048); _PID = os.getpid()
        _SC.clear(); _STILL.clear()
    return _R

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

# ---------------------------------------------------------------- helpers
def c255(*c):
    return tuple(x / 255.0 for x in c)
def planks(w, d, col, n=None, y=0.0, z0=0.0):
    """Suelo de tablas: franjas alternas a lo largo de z."""
    n = n or int(w / 0.22)
    m = None
    for i in range(n):
        x = -w / 2 + (i + 0.5) * w / n
        k = 0.92 + 0.08 * ((i * 7) % 3) / 2
        q = box((w / n * 0.98, 0.04, d), tuple(min(1, v * k) for v in col), (x, y - 0.02, z0 + d / 2))
        m = q if m is None else m + q
    return m
def tiles(w, d, c1, c2, size=0.5, y=0.0, z0=0.0):
    m = None
    nx, nz = int(w / size), int(d / size)
    for i in range(nx):
        for j in range(nz):
            q = box((size, 0.02, size), c1 if (i + j) % 2 else c2, (-w / 2 + (i + 0.5) * size, y - 0.01, z0 + (j + 0.5) * size))
            m = q if m is None else m + q
    return m
def wall(w, h, col, z=0.0, x=0.0):
    return box((w, h, 0.2), col, (x, h / 2, z - 0.1))
def side_walls(w, h, d, col):
    return box((0.2, h, d), col, (-w / 2 - 0.1, h / 2, d / 2)) + box((0.2, h, d), col, (w / 2 + 0.1, h / 2, d / 2))
def window(x, y, w, h, frame=(0.35, 0.25, 0.18), glass=(0.65, 0.8, 0.95), z=0.0, bars=True):
    """Ventana en la pared del fondo (devuelve marco y cristal; el cristal se añade como emisivo)."""
    fr = box((w + 0.16, 0.1, 0.12), frame, (x, y - h / 2 - 0.05, z)) + box((w + 0.16, 0.1, 0.12), frame, (x, y + h / 2 + 0.05, z))
    fr += box((0.1, h, 0.12), frame, (x - w / 2 - 0.03, y, z)) + box((0.1, h, 0.12), frame, (x + w / 2 + 0.03, y, z))
    if bars:
        fr += box((0.06, h, 0.1), frame, (x, y, z)) + box((w, 0.06, 0.1), frame, (x, y, z))
    gl = box((w, h, 0.02), glass, (x, y, z - 0.03))
    return fr, gl
def text_img(s, size=120, col=(255, 70, 50), bg=None, font="Anton-Regular.ttf", pad=20):
    try:
        f = ImageFont.truetype(os.path.join(FONT, font), size)
    except Exception:
        f = ImageFont.load_default()
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d0.textbbox((0, 0), s, font=f)
    im = Image.new("RGBA", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), bg or (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), s, font=f, fill=col)
    return im

# ---------------------------------------------------------------- lighting presets
def light_day(sc):
    sc.sun_dir = np.array(_n((-0.55, -0.75, -0.9)), np.float32)
    sc.sun_col = (1.05, 0.95, 0.80); sc.sky_col, sc.ground_col = (0.55, 0.60, 0.72), (0.38, 0.32, 0.27)
    sc.bg_top, sc.bg_bot = (0.55, 0.7, 0.9), (0.9, 0.88, 0.85); sc.fog = 0.0
def light_night(sc):
    sc.sun_dir = np.array(_n((-0.4, -0.8, -0.9)), np.float32)
    sc.sun_col = (0.22, 0.26, 0.42); sc.sky_col, sc.ground_col = (0.16, 0.19, 0.32), (0.07, 0.06, 0.09)
    sc.bg_top, sc.bg_bot = (0.02, 0.03, 0.08), (0.06, 0.07, 0.12); sc.fog = 0.0
def light_red(sc):
    sc.sun_dir = np.array(_n((-0.4, -0.8, -0.9)), np.float32)
    sc.sun_col = (0.55, 0.12, 0.10); sc.sky_col, sc.ground_col = (0.40, 0.10, 0.10), (0.12, 0.03, 0.04)
    sc.bg_top, sc.bg_bot = (0.12, 0.02, 0.02), (0.2, 0.04, 0.04); sc.fog = 0.0
def light_indoor(sc, warm=1.0):
    sc.sun_dir = np.array(_n((-0.3, -1.0, -0.6)), np.float32)
    sc.sun_col = (0.55 * warm, 0.52 * warm, 0.48 * warm); sc.sky_col, sc.ground_col = (0.48, 0.48, 0.52), (0.30, 0.26, 0.24)
    sc.bg_top, sc.bg_bot = (0.3, 0.3, 0.34), (0.2, 0.2, 0.22); sc.fog = 0.0

# ---------------------------------------------------------------- rooms
def bedroom(mode="day"):
    sc = Scene(); {"day": light_day, "night": light_night, "red": light_red}[mode](sc)
    wallc = {"day": c255(70, 86, 120), "night": c255(34, 40, 66), "red": c255(90, 34, 40)}[mode]
    sc.add(wall(8, 3.2, wallc)); sc.add(side_walls(8, 3.2, 8, tuple(v * 0.85 for v in wallc)))
    sc.add(planks(8, 8, c255(110, 78, 58)))
    sc.add(box((8, 0.12, 0.04), c255(60, 44, 36), (0, 0.06, 0.02)))                       # rodapié
    fr, gl = window(0.55, 1.95, 0.9, 1.0)
    sc.add(fr)
    glass = {"day": (0.75, 0.88, 1.0), "night": (0.06, 0.08, 0.2), "red": (0.5, 0.1, 0.1)}[mode]
    sc.add(gl.recolor(glass), emissive=0.9 if mode == "day" else 0.6)
    if mode == "night":
        sc.add(sphere(0.12, (1.0, 0.98, 0.85)), at=(0.8, 2.2, -0.02), emissive=1.0)
    for x in (-0.1, 1.2):                                                                   # cortinas
        sc.add(box((0.32, 1.45, 0.08), c255(170, 64, 56), (x, 1.92, 0.1)))
    sc.add(box((0.7, 0.55, 0.05), c255(190, 160, 90), (-1.35, 2.05, 0.03)))                # cuadro
    sc.add(box((0.58, 0.43, 0.02), c255(70, 110, 150), (-1.35, 2.05, 0.06)))
    # cama: cabecero contra la pared, colchón hacia la cámara
    wood = c255(120, 76, 52)
    sc.add(box((1.7, 1.05, 0.1), wood, (0.2, 0.52, 0.06)))
    sc.add(box((1.6, 0.32, 2.1), wood, (0.2, 0.18, 1.15)))
    sc.add(box((1.52, 0.2, 2.0), c255(236, 236, 240), (0.2, 0.42, 1.12)))
    sc.add(box((0.9, 0.16, 0.42), c255(245, 245, 250), (0.2, 0.6, 0.35)))
    sc.add(box((1.58, 0.1, 1.35), c255(60, 90, 150), (0.2, 0.55, 1.45)))
    sc.add(box((0.5, 0.55, 0.45), wood, (-1.1, 0.28, 0.3)))                                 # mesilla
    sc.add(box((0.4, 0.04, 0.02), c255(80, 52, 36), (-1.1, 0.38, 0.53)))
    sc.add(cylinder(0.08, 0.04, c255(50, 50, 55), 12), at=(-1.1, 0.56, 0.3))
    sc.add(cylinder(0.02, 0.35, c255(50, 50, 55), 6), at=(-1.1, 0.6, 0.3))
    sc.add(cylinder(0.16, 0.2, c255(240, 220, 170), 14, r2=0.09), at=(-1.1, 0.92, 0.3), emissive=0.6 if mode != "day" else 0.2)
    if mode == "night":
        sc.light((-1.1, 1.0, 0.55), (1.0, 0.72, 0.42), 2.2, 1.4)
        sc.light((0.6, 2.0, 1.0), (0.4, 0.5, 1.0), 0.8, 2.0)
    elif mode == "red":
        sc.light((0.3, 2.5, 1.5), (1.0, 0.15, 0.1), 2.5, 2.0)
    else:
        sc.light((0.55, 2.0, 1.0), (1.0, 0.95, 0.85), 1.4, 2.0)
    return sc

def kitchen(red=False):
    sc = Scene(); (light_red if red else light_indoor)(sc)
    wallc = c255(150, 60, 56) if red else c255(110, 96, 84)
    sc.add(wall(8, 3.2, wallc)); sc.add(side_walls(8, 3.2, 8, tuple(v * 0.85 for v in wallc)))
    sc.add(tiles(8, 8, c255(120, 110, 100), c255(90, 82, 76), 0.4))
    for k in range(6):                                                                      # azulejos de la pared
        for j in range(4):
            sc.add(box((0.28, 0.14, 0.01), c255(200, 190, 176) if (k + j) % 2 else c255(186, 176, 160), (-1.6 + k * 0.3 + 0.15 * (j % 2), 1.0 + j * 0.16, 0.01)), cast=False)
    wood = c255(150, 100, 64)
    for x in (-1.65, -0.75, 0.75, 1.65):                                                    # muebles altos
        sc.add(box((0.85, 0.7, 0.4), wood, (x, 2.35, 0.2)))
        sc.add(sphere(0.03, c255(220, 220, 220)), at=(x, 2.1, 0.42))
    fr, gl = window(0.0, 1.75, 0.9, 0.75)
    sc.add(fr); sc.add(gl.recolor((1.0, 0.92, 0.7) if not red else (0.8, 0.2, 0.15)), emissive=0.9)
    sc.add(box((5, 0.9, 0.6), c255(130, 88, 58), (0, 0.45, 0.3)))                           # encimera
    sc.add(box((5.05, 0.06, 0.64), c255(225, 220, 210), (0, 0.93, 0.3)))
    for x in (-1.8, -0.9, 0, 0.9, 1.8):
        sc.add(box((0.02, 0.8, 0.01), c255(90, 60, 40), (x + 0.45, 0.45, 0.61)), cast=False)
    sc.add(box((0.35, 0.45, 0.3), c255(40, 40, 46), (1.7, 1.18, 0.25)))                     # cafetera
    sc.add(cylinder(0.07, 0.1, c255(240, 240, 240), 10), at=(1.7, 0.96, 0.38))
    sc.add(box((0.8, 2.0, 0.7), c255(220, 222, 226), (-2.4, 1.0, 0.35)))                    # nevera
    sc.light((0, 2.9, 1.5), (1.0, 0.85, 0.6) if not red else (1.0, 0.2, 0.15), 2.6, 2.2)
    return sc

def office():
    sc = Scene(); light_day(sc)
    sc.sun_col = (0.9, 0.9, 0.95)
    wallc = c255(70, 78, 96)
    sc.add(wall(9, 3.4, wallc)); sc.add(side_walls(9, 3.4, 8, wallc))
    sc.add(tiles(9, 8, c255(64, 68, 80), c255(58, 62, 74), 0.6))
    for i in range(4):                                                                       # ventanal
        x = -1.5 + i * 1.0
        fr, gl = window(x, 1.95, 0.9, 1.3, frame=c255(40, 44, 52), bars=False, z=0.0)
        sc.add(fr); sc.add(gl.recolor((0.62, 0.76, 0.92)), emissive=0.85)
    rs = random.Random(2)
    for k in range(14):                                                                      # skyline detrás del cristal
        x = -2.2 + k * 0.32; h = rs.uniform(0.3, 1.0)
        sc.add(box((0.26, h, 0.05), c255(110, 125, 150), (x, 1.3 + h / 2, -0.15)), emissive=0.5, cast=False)
    for x in (-1.2, 1.2):                                                                    # mesas con monitor
        sc.add(box((1.3, 0.05, 0.7), c255(200, 200, 205), (x, 0.75, 0.9)))
        for dx in (-0.6, 0.6):
            sc.add(box((0.05, 0.75, 0.05), c255(60, 60, 66), (x + dx, 0.37, 0.9)))
        sc.add(box((0.55, 0.36, 0.04), c255(30, 30, 34), (x, 1.05, 0.75)))
        sc.add(box((0.5, 0.31, 0.01), (0.4, 0.75, 0.95), (x, 1.05, 0.775)), emissive=0.8)
    sc.light((0, 3.0, 2.0), (0.95, 0.97, 1.0), 2.4, 2.6)
    return sc

def metro(red=False):
    sc = Scene(); light_indoor(sc)
    if red: light_red(sc)
    body = c255(150, 156, 168) if not red else c255(140, 60, 60)
    sc.add(box((10, 0.1, 8), c255(70, 70, 78), (0, -0.05, 2)))
    sc.add(wall(10, 2.6, body))
    sc.add(box((10, 0.2, 8), body, (0, 2.6, 2)))                                             # techo
    for i in range(3):                                                                       # ventanas oscuras
        x = -1.6 + i * 1.6
        fr, gl = window(x, 1.55, 1.3, 0.7, frame=c255(90, 94, 104), bars=False)
        sc.add(fr); sc.add(gl.recolor((0.08, 0.09, 0.12)), emissive=0.4)
    sc.add(box((10, 0.45, 0.5), c255(46, 80, 160), (0, 0.45, 0.3)))                          # asientos
    sc.add(box((10, 0.5, 0.12), c255(46, 80, 160), (0, 0.85, 0.08)))
    for x in (-2.0, 2.0):                                                                    # barras
        sc.add(cylinder(0.03, 2.6, c255(230, 190, 40), 10), at=(x, 0, 1.2))
    sc.add(cylinder(0.025, 10, c255(220, 220, 225), 8).transformed(RZ(math.pi / 2)), at=(5, 2.25, 1.2))
    for x in (-2.5, 0, 2.5):
        sc.add(box((1.6, 0.05, 0.18), (1.0, 1.0, 0.95), (x, 2.48, 1.2)), emissive=1.0, cast=False)
    sc.light((0, 2.3, 1.4), (0.95, 0.97, 1.0) if not red else (1.0, 0.2, 0.15), 2.8, 2.5)
    return sc

def corridor():
    sc = Scene(); light_indoor(sc, 0.8)
    wallc = c255(150, 136, 118)
    sc.add(box((2.4, 3.0, 0.2), wallc, (0, 1.5, -14)))
    for sgn in (-1, 1):
        sc.add(box((0.2, 3.0, 18), wallc, (sgn * 1.3, 1.5, -5)))
        for k in range(5):
            z = -1 - k * 3
            sc.add(box((0.06, 2.1, 0.9), c255(90, 60, 40), (sgn * 1.19, 1.05, z)))
            sc.add(sphere(0.04, c255(210, 180, 90)), at=(sgn * 1.15, 1.0, z + 0.3))
    sc.add(tiles(2.4, 18, c255(150, 146, 140), c255(70, 68, 66), 0.4, z0=-14))
    sc.add(box((2.4, 0.2, 18), c255(130, 120, 108), (0, 3.0, -5)))
    for k in range(5):
        z = -k * 3
        sc.add(cylinder(0.15, 0.04, (1, 0.95, 0.8), 12), at=(0, 2.88, z), emissive=1.0, cast=False)
    sc.light((0, 2.6, 0.5), (1.0, 0.85, 0.6), 2.0, 2.0)
    sc.light((0, 2.6, -4), (1.0, 0.85, 0.6), 2.0, 2.0)
    sc.light((0, 2.6, -9), (1.0, 0.85, 0.6), 1.5, 2.0)
    return sc

def living():
    sc = Scene(); light_indoor(sc, 0.9)
    wallc = c255(72, 104, 96)
    sc.add(wall(8, 3.2, wallc)); sc.add(side_walls(8, 3.2, 8, wallc))
    sc.add(planks(8, 8, c255(112, 76, 50)))
    fr, gl = window(-1.3, 1.9, 0.9, 1.1)
    sc.add(fr); sc.add(gl.recolor((0.8, 0.9, 1.0)), emissive=0.85)
    for x in (-1.95, -0.65):
        sc.add(box((0.25, 1.4, 0.08), c255(200, 130, 80), (x, 1.9, 0.1)))
    sc.add(box((0.4, 0.3, 0.04), c255(210, 160, 100), (0.2, 2.2, 0.03))); sc.add(box((0.28, 0.36, 0.04), c255(90, 140, 170), (0.7, 2.15, 0.03)))
    sofa = c255(190, 100, 84)
    sc.add(box((2.1, 0.45, 0.9), sofa, (0.6, 0.35, 0.55))); sc.add(box((2.1, 0.6, 0.25), sofa, (0.6, 0.75, 0.15)))
    for x in (-0.45, 1.65):
        sc.add(box((0.22, 0.65, 0.9), sofa, (x, 0.42, 0.55)))
    sc.add(cylinder(1.0, 0.02, c255(140, 50, 60), 24).transformed(S(1.3, 1, 0.6)), at=(0.4, 0.0, 1.5), cast=False)
    sc.add(cylinder(0.02, 1.6, c255(40, 40, 40), 6), at=(1.9, 0, 0.4))
    sc.add(cylinder(0.2, 0.28, c255(250, 235, 200), 14, r2=0.1), at=(1.9, 1.55, 0.4), emissive=0.7)
    sc.light((1.9, 1.6, 0.7), (1.0, 0.8, 0.5), 2.2, 1.6)
    sc.light((-1.0, 2.0, 1.5), (0.85, 0.9, 1.0), 1.2, 2.0)
    return sc

def lobby():
    sc = Scene(); light_indoor(sc, 0.85)
    wallc = c255(96, 100, 112)
    sc.add(wall(8, 3.4, wallc)); sc.add(side_walls(8, 3.4, 8, wallc))
    sc.add(tiles(8, 8, c255(140, 140, 150), c255(70, 72, 82), 0.45))
    for i in range(3):                                                                       # buzones
        for j in range(4):
            x, y = -1.6 + i * 0.36, 1.2 + j * 0.3
            sc.add(box((0.32, 0.25, 0.2), c255(175, 178, 186), (x, y, 0.1)))
            sc.add(box((0.2, 0.03, 0.01), c255(60, 60, 66), (x, y + 0.05, 0.205)), cast=False)
    sc.add(box((1.0, 2.2, 0.1), c255(90, 60, 40), (1.4, 1.1, 0.05)))                         # puerta
    sc.add(sphere(0.04, c255(210, 180, 90)), at=(1.05, 1.05, 0.12))
    sc.add(cylinder(0.22, 0.05, (1, 0.95, 0.8), 14), at=(0, 3.3, 1.5), emissive=1.0, cast=False)
    sc.light((0, 3.0, 1.5), (1.0, 0.9, 0.7), 2.6, 2.4)
    return sc

def empty_flat():
    sc = Scene(); light_indoor(sc, 0.7)
    wallc = c255(84, 86, 92)
    sc.add(wall(8, 3.2, wallc)); sc.add(side_walls(8, 3.2, 8, tuple(v * 0.9 for v in wallc)))
    sc.add(planks(8, 8, c255(80, 74, 66)))
    for x, y, w, h in ((-1.3, 2.0, 0.7, 0.5), (-0.5, 2.2, 0.35, 0.35), (0.9, 1.95, 0.8, 0.45), (-0.9, 1.35, 0.6, 0.6)):
        sc.add(box((w, h, 0.01), tuple(v * 1.18 for v in wallc), (x, y, 0.01)), cast=False)     # marcas de cuadros
    sc.add(cylinder(0.01, 0.6, c255(30, 30, 30), 5), at=(0, 2.6, 1.2))
    sc.add(sphere(0.07, (1, 0.95, 0.8)), at=(0, 2.55, 1.2), emissive=1.0, cast=False)
    sc.light((0, 2.45, 1.2), (1.0, 0.85, 0.6), 2.4, 1.8)
    for k in range(3):
        sc.add(box((0.5, 0.4, 0.45), c255(160, 120, 80), (1.8 + 0.1 * k, 0.2 + 0.4 * k, 0.8 - 0.05 * k)))   # cajas de mudanza
    return sc

def street(night=True):
    sc = Scene(); (light_night if night else light_day)(sc)
    if night:
        sc.bg_top, sc.bg_bot = (0.02, 0.03, 0.08), (0.10, 0.10, 0.18)
    rs = random.Random(5)
    sc.add(box((40, 0.12, 2.0), c255(110, 110, 116), (0, 0.06, 1.0)))                       # acera
    sc.add(box((40, 0.05, 8), c255(46, 46, 52), (0, 0.0, 6)))                                 # calzada
    for k in range(10):
        sc.add(box((0.9, 0.01, 0.12), c255(220, 220, 210), (-9 + k * 2, 0.03, 4.5)), cast=False)
    x = -9.0
    while x < 9:
        w = rs.uniform(1.2, 2.2); h = rs.uniform(3.5, 9); d = -rs.uniform(2.5, 5.0)
        col = c255(*(rs.randint(40, 70),) * 3) if night else c255(150 + rs.randint(-20, 20), 150, 160)
        sc.add(box((w, h, 2.0), col, (x + w / 2, h / 2, d - 1.0)))
        for i in range(int(w / 0.4)):
            for j in range(int(h / 0.6)):
                if rs.random() < (0.45 if night else 0.9):
                    on = night and rs.random() < 0.6
                    sc.add(box((0.2, 0.28, 0.02), (1.0, 0.85, 0.5) if on else c255(60, 70, 90) if night else c255(170, 200, 230),
                               (x + 0.25 + i * 0.4, 0.6 + j * 0.6, d + 0.01)), emissive=0.9 if on else 0.0, cast=False)
        x += w + 0.05
    sc.add(cylinder(0.05, 3.2, c255(50, 52, 58), 8), at=(1.6, 0.1, 1.6))
    sc.add(box((0.5, 0.08, 0.2), c255(50, 52, 58), (1.4, 3.3, 1.6)))
    sc.add(box((0.3, 0.06, 0.16), (1.0, 0.92, 0.7), (1.3, 3.25, 1.6)), emissive=1.0 if night else 0.2, cast=False)
    if night:
        sc.light((1.3, 3.0, 1.7), (1.0, 0.8, 0.5), 4.0, 2.4)
    return sc

def station():
    sc = Scene(); light_night(sc)
    sc.bg_top, sc.bg_bot = (0.02, 0.02, 0.03), (0.05, 0.05, 0.06)
    sc.add(box((14, 0.6, 2.4), c255(80, 80, 86), (0, -0.3, 1.2)))                            # andén
    sc.add(box((14, 0.02, 0.12), c255(230, 200, 40), (0, 0.01, 2.2)), cast=False)
    sc.add(box((14, 0.05, 6), c255(30, 30, 34), (0, -1.2, 5.4)))
    for z in (3.4, 4.6):
        sc.add(box((14, 0.08, 0.08), c255(120, 120, 126), (0, -1.1, z)))
    sc.add(wall(14, 4, c255(46, 46, 52)))
    for x in (-3, -1, 1, 3):
        sc.add(cylinder(0.14, 3.6, c255(64, 64, 72), 10), at=(x, 0, 0.8))
        sc.add(box((0.7, 0.15, 0.4), c255(64, 64, 72), (x, 3.55, 0.8)))
    clock = text_img("3:33", 150, (255, 60, 40), (20, 14, 14, 255))
    sc.bill(clock, (0.0, 1.28, 0.05), 0.4, face_camera=False, light=0.0)  # bajo la cabecera (y>400 px)
    sc.light((0, 2.2, 0.6), (1.0, 0.25, 0.15), 1.6, 1.8)
    sc.light((2.5, 3.0, 1.5), (0.5, 0.55, 0.7), 1.2, 2.5)
    return sc

def stage(tone=(0.10, 0.16, 0.26)):
    """Plató oscuro: suelo brillante, foco cenital con su cono de luz y fondo que se pierde en la niebla."""
    sc = Scene(); light_night(sc)
    sc.sun_col = tuple(0.25 + 0.6 * c for c in tone); sc.sky_col = tuple(0.15 + 0.5 * c for c in tone)
    sc.bg_top, sc.bg_bot = (0.01, 0.01, 0.02), tuple(c * 0.5 for c in tone)
    sc.fog_col, sc.fog = tuple(c * 0.4 for c in tone), 0.09
    sc.add(box((40, 0.1, 40), c255(34, 34, 40), (0, -0.05, 0)))
    for k in range(-10, 11):
        sc.add(box((0.02, 0.01, 40), tuple(0.2 + 0.4 * c for c in tone), (k * 0.8, 0.005, 0)), cast=False)
        sc.add(box((40, 0.01, 0.02), tuple(0.2 + 0.4 * c for c in tone), (0, 0.005, k * 0.8)), cast=False)
    sc.add(cylinder(1.25, 5.5, tuple(min(1, 0.6 + c) for c in tone), 24, r2=0.12, cap=False), at=(0, 0, 0.7), emissive=1.0, alpha=0.08, cast=False)
    sc.add(cylinder(1.1, 0.01, tuple(min(1, 0.4 + c) for c in tone), 28), at=(0, 0.01, 0.7), emissive=0.3, cast=False)
    sc.light((0, 4.5, 0.9), tuple(min(1, 0.7 + c) for c in tone), 3.0, 3.0)
    return sc

BUILD = {"dark": lambda: stage((0.10, 0.20, 0.32)), "dark_red": lambda: stage((0.45, 0.06, 0.06)), "dark_warm": lambda: stage((0.45, 0.30, 0.10)),
         "bedroom_day": lambda: bedroom("day"), "bedroom_night": lambda: bedroom("night"), "bedroom_red": lambda: bedroom("red"),
         "kitchen": lambda: kitchen(False), "kitchen_red": lambda: kitchen(True), "office": office, "metro": metro,
         "metro_red": lambda: metro(True), "corridor": corridor, "living": living, "lobby": lobby, "empty_flat": empty_flat,
         "street": lambda: street(True), "street_day": lambda: street(False), "station": station}

# ---------------------------------------------------------------- camera
# calibrada: pies a z=0.7 -> y≈1235 px, 1,75 m ≈ 900 px
BASE_EYE, BASE_TGT, FOV = (1.4, 1.35, 5.8), (-0.2, 0.44, 0.0), 40.0
_SC = {}
def scene(name):
    if name not in _SC:
        _SC[name] = BUILD[name]().merge()
    return _SC[name]
SIDE = {"dark": 1, "dark_red": -1, "dark_warm": 1, "bedroom_day": -1, "bedroom_night": -1, "bedroom_red": -1, "kitchen": 1, "kitchen_red": 1, "office": 1, "metro": -1,
        "metro_red": -1, "living": 1, "lobby": -1, "empty_flat": 1, "street": 1, "street_day": 1, "station": -1}
def camera(name, k=0.0, seed=0):
    """Vista en ángulo (se ven esquina y pared lateral, como en la referencia) con travelling suave: k = 0..1."""
    side = SIDE.get(name, 1) * (-1 if seed % 2 else 1)
    ex = side * (BASE_EYE[0] - 0.55 * k)
    e = (ex, BASE_EYE[1] + 0.05 * k, BASE_EYE[2] - 0.3 * k)
    tg = (side * BASE_TGT[0] * (1 - k), BASE_TGT[1], BASE_TGT[2])
    if name == "corridor":
        e = (0.25 * side * (1 - k), 1.35, 4.8 - 1.4 * k); tg = (0, 0.75, -6)
    return Camera(e, tg, FOV)
_STILL = {}
def still(name):
    if name not in _STILL:
        arr = renderer().render(scene(name), camera(name, 0.5))
        _STILL[name] = Image.fromarray(arr, "RGB").convert("RGBA")
    im = _STILL[name].copy()
    im.info["room3d"] = name
    return im
def live(name, seed=0):
    def f(lt, dur):
        renderer(); sc = scene(name)
        k = max(0.0, min(1.0, lt / max(0.5, dur)))
        k = k * k * (3 - 2 * k)
        return Image.fromarray(renderer().render(sc, camera(name, k, seed)), "RGB").convert("RGBA")
    return f


# ---------------------------------------------------------------- Tunealo / Junker: taller, calle y subasta
# Mundo 2D del motor (px) <-> 3D (m): el plano del coche y los personajes está en z=0.7; x=0 en CARX.
PXM, CARX_W, FLOOR_W, PLANE_Z = 390.0, 560.0, 1235.0, 0.7

def workshop(sign="TALLER"):
    sc = Scene(); light_indoor(sc, 0.75)
    sc.sky_col, sc.ground_col = (0.42, 0.46, 0.55), (0.26, 0.26, 0.28)
    brick = c255(58, 82, 108)
    sc.add(wall(14, 4.2, c255(40, 56, 76)))
    rs = random.Random(4)
    for row in range(16):
        y = 0.12 + row * 0.25
        off = 0.25 if row % 2 else 0.0
        for col in range(-14, 15):
            x = col * 0.5 + off
            k = rs.uniform(0.9, 1.1)
            sc.add(box((0.46, 0.21, 0.04), tuple(min(1, v * k) for v in brick), (x, y, 0.02)), cast=False)
    sg = text_img(sign, 110, (27, 27, 36), (242, 179, 61, 255), pad=30)
    sc.add(box((1.25, 0.42, 0.06), c255(200, 140, 40), (-1.0, 2.35, 0.05)))
    sc.bill(sg, (-1.0, 2.16, 0.09), 0.38, face_camera=False, light=0.2)
    # panel de herramientas
    sc.add(box((1.5, 0.8, 0.04), c255(185, 139, 88), (-1.5, 1.85, 0.06)))
    for k, (dx, h, col) in enumerate(((-0.5, 0.45, c255(154, 163, 173)), (-0.25, 0.4, c255(138, 90, 43)), (0.0, 0.5, c255(192, 57, 43)), (0.3, 0.3, c255(230, 120, 40)))):
        sc.add(box((0.06, h, 0.05), col, (-1.5 + dx, 1.85, 0.1)))
    sc.add(cylinder(0.12, 0.05, c255(60, 64, 72), 16).transformed(RX(math.pi / 2)), at=(-0.85, 1.95, 0.12))
    # portón enrollable
    sc.add(box((1.75, 1.6, 0.08), c255(126, 140, 153), (0.9, 0.8, 0.06)))
    for k in range(8):
        sc.add(box((1.7, 0.02, 0.02), c255(95, 108, 120), (0.9, 0.1 + k * 0.2, 0.11)), cast=False)
    # neumáticos apilados
    for k in range(3):
        sc.add(cylinder(0.22, 0.14, c255(35, 37, 43), 18), at=(1.95, k * 0.15, 0.4))
        sc.add(cylinder(0.11, 0.15, c255(22, 22, 26), 14), at=(1.95, k * 0.15 + 0.001, 0.4))
    # estantería y bidones
    sc.add(box((0.9, 0.04, 0.35), c255(90, 80, 70), (-2.5, 1.2, 0.2))); sc.add(box((0.9, 0.04, 0.35), c255(90, 80, 70), (-2.5, 0.6, 0.2)))
    for dx in (-0.3, 0.0, 0.3):
        sc.add(cylinder(0.1, 0.25, c255(200, 60, 40) if dx else c255(60, 120, 180), 12), at=(-2.5 + dx, 1.22, 0.2))
    sc.add(box((14, 0.05, 10), c255(88, 94, 104), (0, -0.025, 5)))
    for x, z, r in ((0.4, 1.2, 0.35), (-0.9, 2.0, 0.25), (1.3, 0.9, 0.2)):
        sc.add(cylinder(r, 0.005, c255(60, 62, 70), 18), at=(x, 0.0, z), cast=False)
    # lámpara colgante con su cono de luz
    sc.add(cylinder(0.01, 1.0, c255(17, 17, 17), 5), at=(0, 3.2, 0.8))
    sc.add(cylinder(0.3, 0.2, c255(62, 74, 86), 16, r2=0.08), at=(0, 3.0, 0.8))
    sc.add(sphere(0.07, (1, 0.95, 0.8)), at=(0, 2.98, 0.8), emissive=1.0, cast=False)
    sc.add(cylinder(1.6, 3.0, (1.0, 0.92, 0.7), 24, r2=0.3, cap=False), at=(0, 0, 0.8), emissive=1.0, alpha=0.05, cast=False)
    sc.light((0, 2.8, 0.9), (1.0, 0.9, 0.7), 3.2, 2.4)
    sc.light((-2.5, 2.0, 2.5), (0.6, 0.7, 0.9), 1.0, 3.0)
    return sc

def auction():
    sc = Scene(); light_indoor(sc, 0.6)
    sc.sky_col, sc.ground_col = (0.35, 0.18, 0.2), (0.2, 0.12, 0.1)
    sc.add(wall(16, 5, c255(70, 20, 30)))
    for k in range(-20, 21):
        sc.add(cylinder(0.12, 4.6, c255(120, 28, 44), 8), at=(k * 0.35, 0, 0.12))
    sc.add(box((2.4, 0.32, 0.08), c255(212, 175, 55), (0, 2.9, 0.3)))
    sc.bill(text_img("SUBASTA · AUCTION", 90, (40, 20, 10), (212, 175, 55, 255), pad=24), (0, 2.76, 0.35), 0.26, face_camera=False, light=0.1)
    sc.add(box((16, 0.05, 10), c255(120, 84, 50), (0, -0.025, 5)))
    for x in (-1.6, 1.6):
        sc.add(cylinder(1.5, 4.0, (1.0, 0.94, 0.8), 24, r2=0.15, cap=False), at=(x * 0.5, 0, 0.8), emissive=1.0, alpha=0.05, cast=False)
        sc.light((x * 0.5, 3.6, 1.0), (1.0, 0.9, 0.7), 3.0, 2.4)
    rs = random.Random(8)
    for k in range(16):                                  # público en primer plano
        x = -3.0 + k * 0.4 + rs.uniform(-0.05, 0.05)
        sc.add(ellipsoid(0.17, 0.28, 0.15, c255(24, 16, 18)), at=(x, 0.0, 3.1 + 0.15 * (k % 2)))
        sc.add(sphere(0.1, c255(24, 16, 18)), at=(x, 0.38, 3.1 + 0.15 * (k % 2)))
    return sc

BUILD.update({"workshop": lambda: workshop("TALLER"), "t_street": lambda: street(False), "t_night": lambda: street(True), "auction": auction})

def world_camera(fx, fy, z):
    """Cámara 3D equivalente a la Cam 2D del motor de Tunealo (pan/zoom sobre el plano del coche)."""
    f = (H / 2) / math.tan(math.radians(FOV / 2))
    d = f / (PXM * z)
    ex = (fx - CARX_W) / PXM
    ey = (FLOOR_W - fy) / PXM
    return Camera((ex, ey, PLANE_Z + d), (ex, ey, PLANE_Z - 1.0), FOV)

_RW = None
_LAST = {}
def world(kind, fx, fy, z, sign="TALLER"):
    """Fondo 3D de Tunealo. Se renderiza al 70 % y se escala (fondo algo suave, como con profundidad de campo) y se
    reutiliza si la cámara no se ha movido desde el fotograma anterior."""
    global _RW
    renderer()
    if _RW is None or _RW[1] != os.getpid():
        _RW = (Renderer(int(W * 0.7), int(H * 0.7), samples=4, shadow_res=2048), os.getpid())
    key = kind if kind != "workshop" else ("workshop", sign)
    if key not in _SC:
        _SC[key] = (workshop(sign) if kind == "workshop" else BUILD[{"street": "t_street", "night": "t_night"}.get(kind, kind)]()).merge()
    ck = (key, round(fx, 1), round(fy, 1), round(z, 4))
    if _LAST.get("k") != ck:
        arr = _RW[0].render(_SC[key], world_camera(fx, fy, z))
        _LAST["k"], _LAST["im"] = ck, Image.fromarray(arr, "RGB").resize((W, H), Image.BILINEAR).convert("RGBA")
    return _LAST["im"].copy()
