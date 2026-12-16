"""El cohete de «Despega»: estado por piezas (parches), malla 3D y altura de cada lanzamiento de prueba.

make_state(patches) -> dict con todas las piezas
parts(st) -> [(grupo, Mesh, emissive, alpha)] en metros reales, base de la tobera en y=0
pad(st) -> [(Mesh, emissive, alpha)] rampa/torre de lanzamiento (y=0 = suelo); pad_top(st) = altura donde se apoya
altitude(st) -> metros que sube con esas piezas (sin contratiempos)
dims(st) -> (altura total, radio)
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "engine"))
import numpy as np
from gl3d import Mesh, box, cylinder, sphere, ellipsoid, poly_flat, tube, T, S, RX, RY, RZ, chain
from props3d import lathe, torus, _flat, M

DEFAULT = dict(body="botella", nose="cartulina", nose_shape="cono", fins="carton", fin_count=3, fin_shape="recta",
               engine="agua", stages=1, color=None, color2=None, pattern="liso", pad="ladrillos", name=None,
               chute=False, chute_col=(1.0, 0.55, 0.1), camera=False, antenna=None, lights=None, mascot=None,
               shield=None, guide=None, photo=None)

# ---------------------------------------------------------------- altura
ENGINE_M = dict(agua=9, agua2=22, modelismo_s=65, modelismo_g=320, doble_g=520, racimo=1300, solido=5200,
                hibrido=6000, hibrido_plus=21000, liquido=26000)
STAGE_K = {1: 1.0, 2: 2.3, 3: 4.2}
NOSE_K = dict(cartulina=0.70, pelota=0.80, plastico=0.92, aluminio=1.0, termico=1.04)
SHAPE_K = dict(cono=1.0, afilada=1.05, redonda=0.95)
FIN_K = dict(carton=0.60, madera=0.90, plastico=0.88, aluminio=1.0, carbono=1.05)
BODY_K = dict(botella=1.0, carton=0.85, pvc=0.96, aluminio=1.0, carbono=1.12)
GUIDE_K = dict(canards=1.06, giroscopio=1.08)
SHIELD_K = dict(corcho=1.02, ceramica=1.05)


def make_state(patches):
    st = dict(DEFAULT)
    for p in patches:
        for k, v in p.items():
            st[k] = tuple(v) if isinstance(v, list) else v
    return st


def altitude(st):
    a = ENGINE_M[st["engine"]] * STAGE_K[st["stages"]]
    a *= NOSE_K[st["nose"]] * SHAPE_K[st["nose_shape"]] * FIN_K[st["fins"]] * BODY_K[st["body"]]
    a *= 1.04 if st["fin_count"] == 4 else 1.0
    a *= 1.04 if st["fin_shape"] == "flecha" else 1.0
    a *= GUIDE_K.get(st["guide"], 1.0) * SHIELD_K.get(st["shield"], 1.0)
    a *= 1.02 if str(st["pad"]).startswith("torre") else 1.0
    extras = sum(1 for k in ("chute", "camera", "antenna", "lights", "mascot") if st.get(k))
    a *= 0.99 ** extras
    return a


def fmt_alt(m, lang="es"):
    sep = "." if lang == "es" else ","
    dec = "," if lang == "es" else "."
    if m < 1000:
        return f"{int(round(m))} m"
    if m < 10000:
        return f"{m / 1000:.1f}".replace(".", dec) + " km"
    return f"{int(round(m / 1000)):,}".replace(",", sep) + " km"


# ---------------------------------------------------------------- geometría
MAT = dict(botella=(0.78, 0.92, 0.88), carton=(0.70, 0.53, 0.34), pvc=(0.92, 0.92, 0.90),
           aluminio=(0.80, 0.82, 0.86), carbono=(0.16, 0.16, 0.18))
FINCOL = dict(carton=(0.66, 0.50, 0.32), madera=(0.80, 0.60, 0.38), plastico=(0.95, 0.80, 0.20),
              aluminio=(0.78, 0.80, 0.84), carbono=(0.14, 0.14, 0.16))
NOSECOL = dict(cartulina=(0.88, 0.22, 0.22), pelota=(0.97, 0.97, 0.95), plastico=(0.95, 0.95, 0.96),
               aluminio=(0.82, 0.84, 0.88), termico=(0.22, 0.22, 0.25))
SIZE = dict(botella=(0.05, 0.30), carton=(0.06, 0.62), pvc=(0.075, 1.05), aluminio=(0.12, 2.0), carbono=(0.12, 2.2))


def cyl_patch(r, y0, y1, a0, a1, col, n=6):
    out = []
    for j in range(n):
        b0, b1 = a0 + (a1 - a0) * j / n, a0 + (a1 - a0) * (j + 1) / n
        c0, s0, c1, s1 = math.cos(b0), math.sin(b0), math.cos(b1), math.sin(b1)
        P = [(r * c0, y0, r * s0), (r * c1, y0, r * s1), (r * c1, y1, r * s1), (r * c0, y1, r * s0)]
        N = [(c0, 0, s0), (c1, 0, s1), (c1, 0, s1), (c0, 0, s0)]
        for a, b, c in ((0, 2, 1), (0, 3, 2)):
            out += [list(P[x]) + list(N[x]) + list(col) for x in (a, b, c)]
    return Mesh(out)


def painted_tube(r, y0, y1, st, base):
    """Cilindro del cuerpo con color y dibujo (liso, rayas, cuadros)."""
    c1 = tuple(st["color"]) if st["color"] else base
    c2 = tuple(st["color2"]) if st["color2"] else ((0.95, 0.95, 0.95) if sum(c1) < 1.6 else (0.12, 0.12, 0.14))
    pat = st["pattern"]
    L = y1 - y0
    if pat == "rayas":
        nb = max(3, int(round(L / (r * 2.2))))
        out = None
        for k in range(nb):
            q = cyl_patch(r, y0 + L * k / nb, y0 + L * (k + 1) / nb, 0, 2 * math.pi, c1 if k % 2 == 0 else c2, 24)
            out = q if out is None else out + q
        return out
    if pat == "cuadros":
        nb = max(2, int(round(L / (r * 3.0))))
        out = None
        for k in range(nb):
            for qd in range(4):
                col = c1 if (k + qd) % 2 == 0 else c2
                q = cyl_patch(r, y0 + L * k / nb, y0 + L * (k + 1) / nb, qd * math.pi / 2, (qd + 1) * math.pi / 2, col, 6)
                out = q if out is None else out + q
        return out
    return cyl_patch(r, y0, y1, 0, 2 * math.pi, c1, 24)


def fin_mesh(r, yb, root, span, shape, col, th):
    if shape == "flecha":
        pts = [(r, yb + root), (r + span, yb - 0.25 * root), (r + span, yb + 0.05 * root), (r, yb + root * 1.0)]
        pts = [(r, yb), (r + span * 0.95, yb - 0.35 * root), (r + span, yb + 0.05 * root), (r, yb + root)]
    else:
        pts = [(r, yb), (r + span, yb - 0.08 * root), (r + span, yb + 0.45 * root), (r, yb + root)]
    m = poly_flat([(x, y, th / 2) for x, y in pts], col) + poly_flat([(x, y, -th / 2) for x, y in pts][::-1], col)
    for i in range(4):
        (xa, ya), (xb, yb_) = pts[i], pts[(i + 1) % 4]
        m += poly_flat([(xa, ya, -th / 2), (xa, ya, th / 2), (xb, yb_, th / 2), (xb, yb_, -th / 2)], col)
    return m


def dims(st):
    r, L = SIZE[st["body"]]
    if st["engine"] == "agua2" and st["body"] == "botella":
        L *= 2
    hn = nozzle_h(st, r)
    stages_L = sum(L * 0.85 for _ in range(st["stages"] - 1))
    nose_l = nose_len(st, r)
    return hn + stages_L + L + nose_l, r


def nozzle_h(st, r):
    e = st["engine"]
    if st["body"] == "botella" and e in ("agua", "agua2"):
        return 0.0
    return dict(agua=0.03, agua2=0.03, modelismo_s=0.35 * r, modelismo_g=0.55 * r, doble_g=0.55 * r, racimo=0.6 * r,
                solido=0.8 * r, hibrido=0.75 * r, hibrido_plus=0.9 * r, liquido=1.0 * r)[e]


def nose_len(st, r):
    if st["nose"] == "pelota":
        return r * 1.05
    return dict(cono=2.6 * r, afilada=3.4 * r, redonda=1.7 * r)[st["nose_shape"]]


def parts(st):
    out = []
    add = lambda g, m, em=0.0, al=1.0: out.append((g, m, em, al))
    r, L = SIZE[st["body"]]
    bottle = st["body"] == "botella"
    if bottle and st["engine"] == "agua2":
        L *= 2
    hn = nozzle_h(st, r)
    y = hn
    base = MAT[st["body"]]
    # ---------------- etapas inferiores
    segs = []
    for k in range(st["stages"] - 1):
        segs.append((r * 1.12, y, y + L * 0.85))
        y += L * 0.85
    main = (r, y, y + L)
    y_top = y + L
    # ---------------- motor / tobera
    rb = segs[0][0] if segs else r
    e = st["engine"]
    dk = (0.18, 0.18, 0.2)
    if not (bottle and e in ("agua", "agua2")):
        if e in ("modelismo_s", "modelismo_g", "solido"):
            k = dict(modelismo_s=0.35, modelismo_g=0.5, solido=0.7)[e]
            add("engine", lathe([(rb * k * 0.6, hn), (rb * k, 0.0)], dk, 16))
        elif e in ("doble_g", "racimo"):
            n = 2 if e == "doble_g" else 3
            for j in range(n):
                a = j * 2 * math.pi / n
                add("engine", M(lathe([(rb * 0.22, hn), (rb * 0.32, 0.0)], dk, 12), T(rb * 0.45 * math.cos(a), 0, rb * 0.45 * math.sin(a))))
        else:
            col = (0.72, 0.45, 0.28) if e == "liquido" else (0.55, 0.55, 0.6)
            add("engine", lathe([(rb * 0.35, hn), (rb * 0.42, hn * 0.7), (rb * 0.62, hn * 0.2), (rb * 0.72, 0.0)], col, 20))
            if e in ("hibrido", "hibrido_plus"):
                add("engine", cyl_patch(rb * 1.01, hn + 0.05 * L, hn + 0.12 * L, 0, 2 * math.pi, (0.95, 0.5, 0.12), 20))
    # ---------------- cuerpo
    if bottle:
        nb = 2 if e == "agua2" else 1
        h1 = L / nb
        for j in range(nb):
            y0 = j * h1
            prof = [(0.012, y0), (0.014, y0 + 0.03 * h1 / 0.3), (0.022, y0 + 0.05 * h1 / 0.3), (0.046, y0 + 0.09 * h1 / 0.3),
                    (r, y0 + 0.12 * h1 / 0.3), (r, y0 + 0.30 * h1 / 0.3)]
            add("body", lathe(prof, (0.80, 0.95, 0.90), 24), 0.05, 0.45)
            add("body", lathe([(0.0, y0 + 0.03), (0.040, y0 + 0.08), (r * 0.94, y0 + 0.12), (r * 0.94, y0 + 0.16), (0.0, y0 + 0.16)],
                              (0.25, 0.55, 0.95), 20), 0.1, 0.75)
            # etiqueta / cinta de cartulina
            add("paint", painted_tube(r * 1.01, y0 + 0.19 * h1 / 0.3, y0 + 0.26 * h1 / 0.3, st, (0.95, 0.85, 0.30)))
        if nb == 2:
            add("body", cyl_patch(r * 1.015, h1 - 0.01, h1 + 0.03, 0, 2 * math.pi, (0.7, 0.7, 0.72), 24))
    else:
        for (rr, y0, y1) in segs:
            add("body", painted_tube(rr, y0, y1, st, base))
            add("body", cyl_patch(rr * 1.01, y1 - 0.04 * L, y1, 0, 2 * math.pi, (0.25, 0.25, 0.28), 24))
            add("body", lathe([(rr, y1), (r, y1 + 0.001)], (0.25, 0.25, 0.28), 24))
        add("body", painted_tube(r, main[1], main[2], st, base))
        add("body", lathe([(0.0, hn), (rb, hn + 0.0005)], dk, 20))
        if st["body"] == "carton":
            for k in range(3):
                yy = main[1] + L * (0.18 + 0.3 * k)
                add("body", cyl_patch(r * 1.012, yy, yy + 0.035, 0, 2 * math.pi, (0.75, 0.76, 0.78), 24))
    # ---------------- aletas (en la etapa de abajo)
    yb = segs[0][1] if segs else (0.02 if bottle else main[1])
    fr = rb
    root = (0.10 if bottle else 0.32 * L) * (1.2 if segs else 1.0)
    span = (0.07 if bottle else 1.5 * fr)
    th = max(0.004, fr * 0.06)
    for j in range(st["fin_count"]):
        a = j * 2 * math.pi / st["fin_count"] + math.pi / 2
        add("fins", M(fin_mesh(fr * 0.98, yb, root, span, st["fin_shape"], FINCOL[st["fins"]], th), RY(a)))
    # ---------------- punta
    nl = nose_len(st, r)
    nc = NOSECOL[st["nose"]]
    if st["nose"] == "pelota":
        add("nose", M(sphere(r * 1.05, nc, 18, 12), T(0, y_top + r * 0.05, 0)))
    elif st["nose"] == "cartulina":
        add("nose", _flat(lathe([(r * 1.04, y_top), (0.0, y_top + nl)], nc, 9)))
    else:
        if st["nose_shape"] == "redonda":
            prof = [(r, 0), (r * 0.95, 0.35 * nl), (r * 0.75, 0.7 * nl), (r * 0.4, 0.93 * nl), (0, nl)]
        elif st["nose_shape"] == "afilada":
            prof = [(r, 0), (r * 0.9, 0.3 * nl), (r * 0.62, 0.6 * nl), (r * 0.28, 0.86 * nl), (0, nl)]
        else:
            prof = [(r, 0), (r * 0.82, 0.25 * nl), (r * 0.5, 0.6 * nl), (0, nl)]
        add("nose", lathe([(a, b + y_top) for a, b in prof], nc, 24))
    # ---------------- extras (en el cuerpo principal)
    y0m, y1m = main[1], main[2]
    Lm = y1m - y0m
    if bottle:
        y0m, Lm = 0.12 * L / (2 if e == "agua2" else 1), L * 0.6
    if st["chute"]:
        col = tuple(st["chute_col"]) if st["chute_col"] else (1.0, 0.55, 0.1)
        add("chute", cyl_patch(r * 1.02, y_top - 0.16 * Lm, y_top - 0.02 * Lm, 0, 2 * math.pi, col, 24))
    if st["camera"]:
        add("camera", box((r * 0.5, r * 0.6, r * 0.45), (0.1, 0.1, 0.12), (0, y0m + 0.55 * Lm, r * 1.15)))
        add("camera", M(cylinder(r * 0.15, r * 0.12, (0.25, 0.4, 0.8), 12), T(0, y0m + 0.55 * Lm, r * 1.37), RX(math.pi / 2)), 0.4)
    if st["antenna"] == "larga":
        add("antenna", M(cylinder(r * 0.04, Lm * 0.45, (0.2, 0.2, 0.22), 6), T(r * 1.05, y0m + 0.55 * Lm, 0)))
        add("antenna", M(sphere(r * 0.08, (0.9, 0.2, 0.2), 8, 6), T(r * 1.05, y0m + Lm, 0)), 0.6)
    elif st["antenna"] == "plato":
        add("antenna", M(lathe([(0.01, 0), (r * 0.45, r * 0.18), (r * 0.5, r * 0.22)], (0.9, 0.9, 0.92), 16), T(r * 1.25, y0m + 0.75 * Lm, 0), RZ(-1.2)))
    if st["lights"]:
        col = tuple(st["lights"])
        for j in range(8):
            a = j * math.pi / 4
            add("lights", M(sphere(r * 0.09, col, 8, 6), T(r * 1.02 * math.cos(a), y0m + 0.15 * Lm, r * 1.02 * math.sin(a))), 1.0)
    if st["mascot"]:
        wy = y0m + 0.72 * Lm
        add("mascot", M(cylinder(r * 0.36, r * 0.05, (0.12, 0.2, 0.35), 20), T(0, wy, r * 0.99), RX(math.pi / 2)), 0.2)
        add("mascot", M(torus(r * 0.37, r * 0.05, (0.75, 0.75, 0.78), 24, 6), T(0, wy, r * 1.0), RX(math.pi / 2)))
        if st["mascot"] == "astronauta":
            add("mascot", M(sphere(r * 0.2, (0.97, 0.97, 0.97), 12, 8), T(0, wy, r * 1.05)))
            add("mascot", M(ellipsoid(r * 0.13, r * 0.08, r * 0.05, (0.95, 0.7, 0.2), 10, 6), T(0, wy + r * 0.02, r * 1.22)), 0.3)
        else:
            add("mascot", M(sphere(r * 0.2, (0.98, 0.6, 0.2), 12, 8), T(0, wy, r * 1.05)))
            for s in (-1, 1):
                add("mascot", M(cylinder(r * 0.07, r * 0.12, (0.98, 0.6, 0.2), 6, r2=0.0), T(s * r * 0.12, wy + r * 0.15, r * 1.05)))
                add("mascot", M(sphere(r * 0.035, (0.05, 0.05, 0.05), 6, 4), T(s * r * 0.07, wy + r * 0.03, r * 1.24)))
    if st["shield"]:
        col = (0.80, 0.64, 0.44) if st["shield"] == "corcho" else (0.12, 0.12, 0.13)
        y0s = segs[0][1] if segs else main[1]
        add("shield", cyl_patch(rb * 1.025, y0s, y0s + 0.12 * Lm, 0, 2 * math.pi, col, 24))
        add("shield", lathe([(r * 1.02, y_top), (r * 0.9, y_top + 0.25 * nl)], col, 24))
    if st["guide"] == "canards":
        for j in range(4):
            add("guide", M(fin_mesh(r * 0.98, y1m - 0.25 * Lm, 0.1 * Lm, 0.5 * r, "recta", (0.85, 0.2, 0.2), r * 0.04), RY(j * math.pi / 2 + math.pi / 4)))
    elif st["guide"] == "giroscopio":
        add("guide", cyl_patch(r * 1.02, y0m + 0.42 * Lm, y0m + 0.48 * Lm, 0, 2 * math.pi, (0.95, 0.75, 0.25), 24), 0.25)
    return out


# ---------------------------------------------------------------- rampa / torre
def pad(st):
    p = st["pad"]
    H, r = dims(st)
    out = []
    if p == "ladrillos":
        for s in (-1, 1):
            out.append((box((0.22, 0.07, 0.11), (0.66, 0.30, 0.22), (s * 0.12, 0.035, 0)), 0.0, 1.0))
        out.append((M(cylinder(0.006, max(0.5, H * 0.9), (0.55, 0.42, 0.28), 6), T(0, 0.07, -r - 0.01)), 0.0, 1.0))
    elif p == "madera":
        out.append((box((0.9, 0.06, 0.9), (0.62, 0.45, 0.28), (0, 0.03, 0)), 0.0, 1.0))
        out.append((box((0.05, H * 1.1, 0.05), (0.55, 0.40, 0.25), (0, 0.06 + H * 0.55, -r - 0.05)), 0.0, 1.0))
    elif p == "metal":
        out.append((box((1.2, 0.08, 1.2), (0.45, 0.47, 0.5), (0, 0.04, 0)), 0.0, 1.0))
        out.append((M(cylinder(0.02, H * 1.15, (0.75, 0.77, 0.8), 8), T(0, 0.08, -r - 0.04)), 0.0, 1.0))
        for s in (-1, 1):
            out.append((M(tube([(s * 0.5, 0.08, -0.5), (0, H * 0.5, -r - 0.04)], [0.015, 0.012], (0.6, 0.62, 0.66), 6)), 0.0, 1.0))
    else:  # torre_roja / torre_blanca
        col = (0.82, 0.18, 0.16) if p == "torre_roja" else (0.93, 0.93, 0.94)
        th = H * 1.15
        w = max(0.5, r * 4)
        z0 = -r - w / 2 - 0.05
        out.append((box((max(2.0, r * 14), 0.12, max(2.0, r * 14)), (0.5, 0.5, 0.52), (0, 0.06, 0)), 0.0, 1.0))
        m = None
        for sx in (-1, 1):
            for sz in (-1, 1):
                q = M(cylinder(w * 0.04, th, col, 6), T(sx * w / 2, 0.12, z0 + sz * w / 2))
                m = q if m is None else m + q
        nlev = max(3, int(th / (w * 0.9)))
        for k in range(1, nlev + 1):
            yy = 0.12 + th * k / nlev
            m += box((w, w * 0.05, w * 0.05), col, (0, yy, z0 - w / 2)) + box((w, w * 0.05, w * 0.05), col, (0, yy, z0 + w / 2))
            m += box((w * 0.05, w * 0.05, w), col, (-w / 2, yy, z0)) + box((w * 0.05, w * 0.05, w), col, (w / 2, yy, z0))
            m += tube([(-w / 2, yy - th / nlev, z0 + w / 2), (w / 2, yy, z0 + w / 2)], [w * 0.02, w * 0.02], col, 5)
        m += box((w * 0.8, w * 0.04, r * 2 + 0.1), col, (0, th * 0.8, z0 + w / 2 + r))
        out.append((m, 0.0, 1.0))
    return out


def pad_top(st):
    return dict(ladrillos=0.07, madera=0.06, metal=0.08).get(st["pad"], 0.12)


GROUP_OF = dict(body="body", color="paint", color2="paint", pattern="paint", nose="nose", nose_shape="nose",
                fins="fins", fin_count="fins", fin_shape="fins", engine="engine", stages="body", chute="chute",
                chute_col="chute", camera="camera", antenna="antenna", lights="lights", mascot="mascot",
                shield="shield", guide="guide", pad="pad")


def groups_of(patch):
    return sorted({GROUP_OF.get(k) for k in patch if GROUP_OF.get(k)})
