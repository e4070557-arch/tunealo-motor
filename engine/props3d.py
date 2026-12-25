"""Biblioteca de objetos 3D y mundos para los vídeos de divulgación (engine/divul.py).

Objetos: model(name, tint=None) -> lista de partes (Mesh, emissive, alpha), normalizada para que el objeto
quepa en un cubo de lado 1 (la dimensión mayor = 1), apoyado en y=0 y centrado en x/z.
Mundos: world(name) -> (partes estáticas [(Mesh, kw)], env(sc), info) ; info: float, dark, ground_col...
python3 engine/divul.py - - catalog   pinta todos los objetos en /tmp/divul_catalog.jpg
"""
import math, random
import numpy as np
from gl3d import *
from gl3d import _n


def C(r, g, b):
    return (r / 255, g / 255, b / 255)


def M(t, *ms):
    return t.transformed(chain(*ms))


# ---------------------------------------------------------------- primitive helpers
def lathe(prof, col, n=24):
    """Superficie de revolución: prof = [(radio, y), ...] de abajo arriba."""
    prof = [tuple(map(float, p)) for p in prof]
    k = len(prof)
    nrm = []
    for i in range(k):
        a, b = prof[max(i - 1, 0)], prof[min(i + 1, k - 1)]
        dr, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dr, dy) or 1.0
        nrm.append((dy / L, -dr / L))
    out = []
    for j in range(n):
        a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        for i in range(k - 1):
            (r0, y0), (r1, y1) = prof[i], prof[i + 1]
            (n0r, n0y), (n1r, n1y) = nrm[i], nrm[i + 1]
            P = [(r0 * c0, y0, r0 * s0), (r0 * c1, y0, r0 * s1), (r1 * c1, y1, r1 * s1), (r1 * c0, y1, r1 * s0)]
            N = [(n0r * c0, n0y, n0r * s0), (n0r * c1, n0y, n0r * s1), (n1r * c1, n1y, n1r * s1), (n1r * c0, n1y, n1r * s0)]
            for a, b, c in ((0, 2, 1), (0, 3, 2)):
                out += [list(P[x]) + list(N[x]) + list(col) for x in (a, b, c)]
    return Mesh(out)


def torus(R, r, col, n=36, m=10):
    """Anillo alrededor del eje y (en el plano xz)."""
    pts = [(R * math.cos(2 * math.pi * i / n), 0, R * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    return tube(pts, np.full(n + 1, r), col, m)


def vsphere(r, colfn, n=28, m=18, noise=None, flat=False):
    """Esfera con color por cara colfn(dir) y desplazamiento radial opcional noise(dir)->factor."""
    def P(i, j):
        th, ph = 2 * math.pi * i / n, math.pi * j / m
        d = np.array([math.sin(ph) * math.cos(th), math.cos(ph), math.sin(ph) * math.sin(th)], np.float32)
        k = noise(d) if noise else 1.0
        return d * r * k, d
    out = []
    for i in range(n):
        for j in range(m):
            q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
            cen = _n(sum(x[1] for x in q))
            col = colfn(cen)
            if flat or noise:
                for a, b, c in ((0, 2, 1), (0, 3, 2)):
                    tri = [q[a][0], q[b][0], q[c][0]]
                    nn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                    if np.linalg.norm(nn) < 1e-9:
                        continue
                    nn = _n(nn)
                    if np.dot(nn, cen) < 0:
                        tri = [tri[0], tri[2], tri[1]]; nn = -nn
                    out += [list(p) + list(nn) + list(col) for p in tri]
            else:
                for a, b, c in ((0, 2, 1), (0, 3, 2)):
                    out += [list(q[x][0]) + list(q[x][1]) + list(col) for x in (a, b, c)]
    return Mesh(out)


def noise3(seed, oct=3):
    rs = np.random.default_rng(seed)
    dirs = [(_n(rs.normal(size=3)), rs.uniform(0, 6.28), f) for f in (2.0, 3.7, 7.1)[:oct] for _ in range(3)]
    def f(d):
        return sum(math.sin(float(np.dot(d, a)) * fr * 1.6 + ph) / fr for a, ph, fr in dirs) / 1.2
    return f


def rock(r, col, seed=1, amp=0.22, n=12, m=8):
    nz = noise3(seed)
    return vsphere(r, lambda d: col, n, m, noise=lambda d: 1 + amp * nz(d))


def wedge(w, h, d, col):
    """Prisma triangular (tejado): base w x d, altura h, cumbrera a lo largo de z."""
    a, b, c = (-w / 2, 0), (w / 2, 0), (0, h)
    out = None
    for f in ([(a[0], a[1], -d / 2), (b[0], b[1], -d / 2), (c[0], c[1], -d / 2)][::-1],
              [(a[0], a[1], d / 2), (b[0], b[1], d / 2), (c[0], c[1], d / 2)],
              [(a[0], a[1], -d / 2), (c[0], c[1], -d / 2), (c[0], c[1], d / 2), (a[0], a[1], d / 2)],
              [(b[0], b[1], -d / 2), (b[0], b[1], d / 2), (c[0], c[1], d / 2), (c[0], c[1], -d / 2)]):
        q = poly_flat(f, col)
        out = q if out is None else out + q
    return out


def prism(pts, y0, y1, col):
    """Prisma vertical a partir de un polígono convexo en xz (cualquier sentido)."""
    pts = [tuple(map(float, p)) for p in pts]
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area > 0:
        pts = pts[::-1]
    top = poly_flat([(x, y1, z) for x, z in pts], col)
    bot = poly_flat([(x, y0, z) for x, z in pts[::-1]], col)
    m = top + bot
    for i in range(len(pts)):
        (xa, za), (xb, zb) = pts[i], pts[(i + 1) % len(pts)]
        m += poly_flat([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], col)
    return m


def wheel(r, w, col=(0.12, 0.12, 0.14), hub=(0.75, 0.75, 0.78)):
    return M(cylinder(r, w, col, 18), T(0, 0, -w / 2), RX(math.pi / 2)) + M(cylinder(r * 0.45, w * 1.05, hub, 12), T(0, 0, -w * 0.52), RX(math.pi / 2))


def P(mesh, em=0.0, alpha=1.0):
    return (mesh, em, alpha)


# ---------------------------------------------------------------- models (raw units; normalised later)
BONE = (0.93, 0.88, 0.76)


def m_dino(c):
    col = c or (0.42, 0.52, 0.46); belly = (0.72, 0.70, 0.58)
    m = M(ellipsoid(3.2, 1.9, 1.6, col), T(0, 3.7, 0)) + M(ellipsoid(2.6, 1.2, 1.3, belly), T(0.2, 3.1, 0))
    neck = bezier((2.2, 4.3, 0), (4.6, 5.0, 0), (5.8, 8.6, 0), 18)
    m += tube(neck, np.linspace(1.05, 0.36, 18), col)
    m += M(ellipsoid(0.8, 0.42, 0.40, col), T(6.25, 8.85, 0), RZ(-0.25))
    for z in (-0.36, 0.36):
        m += M(sphere(0.08, (0.08, 0.08, 0.1)), T(6.55, 9.0, z))
    m += tube(bezier((-2.6, 3.9, 0), (-6.2, 3.7, 0), (-9.6, 1.5, 0), 18), np.linspace(0.95, 0.07, 18), col)
    for x in (1.8, -1.8):
        for z in (0.9, -0.9):
            m += M(cylinder(0.46, 3.0, col, 12, r2=0.40), T(x, 0.05, z))
    for k in range(7):
        x = -2.2 + k * 0.7
        m += M(ellipsoid(0.28, 0.12, 0.22, tuple(v * 0.85 for v in col)), T(x, 5.55 - 0.05 * abs(x), 0.6 if k % 2 else -0.6))
    return [P(m)]


def m_trex(c):
    col = c or (0.45, 0.50, 0.32); belly = (0.78, 0.72, 0.55)
    m = M(ellipsoid(1.7, 1.05, 0.95, col), T(0, 2.7, 0), RZ(0.18))
    m += M(ellipsoid(1.2, 0.6, 0.7, belly), T(0.3, 2.35, 0), RZ(0.18))
    m += tube(bezier((1.2, 3.0, 0), (1.8, 3.6, 0), (2.3, 3.9, 0), 8), np.linspace(0.7, 0.55, 8), col)
    m += M(ellipsoid(1.0, 0.55, 0.55, col), T(2.9, 4.05, 0), RZ(-0.1))
    m += M(ellipsoid(0.85, 0.22, 0.45, belly), T(3.0, 3.62, 0), RZ(-0.05))
    for z in (-0.4, 0.4):
        m += M(sphere(0.11, (0.95, 0.8, 0.2)), T(3.2, 4.3, z)) + M(sphere(0.06, (0.05, 0.05, 0.05)), T(3.27, 4.31, z * 1.08))
    for k in range(7):
        m += M(cylinder(0.05, 0.16, (0.96, 0.94, 0.88), 5, r2=0.0), T(2.4 + k * 0.22, 3.7, 0.38), RX(math.pi))
        m += M(cylinder(0.05, 0.16, (0.96, 0.94, 0.88), 5, r2=0.0), T(2.4 + k * 0.22, 3.7, -0.38), RX(math.pi))
    m += tube(bezier((-1.4, 3.0, 0), (-3.4, 3.2, 0), (-5.6, 2.4, 0), 16), np.linspace(0.85, 0.06, 16), col)
    for z in (0.62, -0.62):
        m += M(ellipsoid(0.7, 1.0, 0.42, col), T(-0.3, 2.2, z))
        m += tube([(-0.2, 1.4, z), (0.15, 0.75, z), (-0.05, 0.12, z)], [0.32, 0.25, 0.22], col)
        m += M(ellipsoid(0.5, 0.14, 0.26, tuple(v * 0.8 for v in col)), T(0.25, 0.1, z))
        m += tube([(1.3, 2.7, z * 0.7), (1.6, 2.4, z * 0.75), (1.75, 2.55, z * 0.75)], [0.1, 0.08, 0.06], col)
    return [P(m)]


def skel_parts():
    out = None
    sp = bezier((-2.8, 4.6, 0), (0, 5.4, 0), (2.4, 4.8, 0), 12)
    for p in sp:
        q = M(sphere(0.24, BONE, 8, 6), T(*p)); out = q if out is None else out + q
    neck = bezier((2.4, 4.8, 0), (4.6, 5.2, 0), (5.8, 8.5, 0), 14)
    for i, p in enumerate(neck):
        r = 0.30 - 0.15 * i / 13
        out += M(ellipsoid(r * 1.3, r, r, BONE, 8, 6), T(*p))
    out += tube(neck, np.full(14, 0.07), BONE, 6)
    tail = bezier((-2.8, 4.6, 0), (-6.2, 4.0, 0), (-9.6, 1.6, 0), 18)
    for i, p in enumerate(tail):
        out += M(sphere(0.22 - 0.18 * i / 17, BONE, 6, 5), T(*p))
    for k in range(9):
        x = -1.9 + k * 0.45
        top = 4.95 + 0.12 * math.cos(x / 2)
        for sgn in (1, -1):
            arc = [(x, 3.6 + math.cos(a) * (top - 3.6), sgn * 1.45 * math.sin(a)) for a in np.linspace(0.15, 2.5, 9)]
            out += tube(arc, np.linspace(0.08, 0.05, 9), BONE, 6)
    out += M(ellipsoid(0.85, 0.45, 0.42, BONE), T(6.25, 8.8, 0), RZ(-0.25))
    for z in (-0.28, 0.28):
        out += M(sphere(0.13, (0.15, 0.12, 0.1)), T(6.45, 8.95, z))
    for x in (1.8, -1.8):
        for z in (0.9, -0.9):
            out += M(cylinder(0.17, 1.5, BONE, 8), T(x, 1.55, z)) + M(cylinder(0.15, 1.45, BONE, 8), T(x + 0.1, 0.1, z))
            for y in (3.05, 1.55, 0.12):
                out += M(sphere(0.25, BONE, 8, 6), T(x + 0.05, y, z))
    out += M(ellipsoid(1.1, 0.6, 0.9, BONE), T(-1.9, 4.0, 0))
    return out


def m_skeleton(c):
    return [P(skel_parts().recolor(c) if c else skel_parts())]


def m_bone(c):
    col = c or BONE; L, r = 2.0, 0.16
    m = M(cylinder(r, L, col, 12), T(0, -L / 2, 0))
    for y in (L / 2, -L / 2):
        for z in (-0.14, 0.14):
            m += M(sphere(r * 1.5, col, 10, 8), T(0, y, z))
    return [P(M(m, RZ(math.pi / 2)))]


def m_skull(c):
    col = c or BONE
    m = M(ellipsoid(1.0, 0.7, 0.65, col), T(0, 0.9, 0))
    m += M(ellipsoid(1.2, 0.42, 0.5, col), T(1.2, 0.62, 0))
    m += M(ellipsoid(1.1, 0.18, 0.42, col), T(1.15, 0.22, 0))
    for z in (-0.38, 0.38):
        m += M(sphere(0.22, (0.12, 0.10, 0.09)), T(0.55, 1.05, z))
        m += M(sphere(0.12, (0.12, 0.10, 0.09)), T(1.95, 0.75, z * 0.6))
    for k in range(8):
        for z in (-0.4, 0.4):
            m += M(cylinder(0.05, 0.22, (0.97, 0.95, 0.9), 6, r2=0.0), T(0.4 + k * 0.24, 0.48, z * (1 - k * 0.05)), RX(math.pi))
    return [P(m)]


def m_ammonite(c):
    col = c or (0.78, 0.62, 0.42)
    pts, rad = [], []
    for th in np.linspace(0.6, 4.2 * math.pi, 90):
        r = 0.08 * math.exp(0.22 * th)
        pts.append((r * math.cos(th), r * math.sin(th) + 2.2, 0)); rad.append(r * 0.3)
    m = tube(pts, rad, col, 14)
    for th in np.linspace(1.2, 4.1 * math.pi, 26):
        r = 0.08 * math.exp(0.22 * th)
        m += M(torus(r * 0.31, r * 0.05, tuple(v * 0.8 for v in col), 14, 5), T(r * math.cos(th), r * math.sin(th) + 2.2, 0), RZ(th), RX(math.pi / 2))
    return [P(M(m, T(0, -2.2, 0), RY(0.5), T(0, 2.2, 0)))]


def m_planet(c):
    base = c or (0.86, 0.64, 0.40)
    def col(d):
        k = 0.5 + 0.5 * math.sin(d[1] * 9 + 0.6 * math.sin(d[0] * 3))
        return tuple(np.clip(np.array(base) * (0.75 + 0.4 * k), 0, 1))
    m = M(vsphere(1.0, col, 32, 20), T(0, 0, 0))
    ring = None
    for k, (R, w, a) in enumerate(((1.45, 0.12, 0.9), (1.7, 0.1, 0.7), (1.95, 0.08, 0.8))):
        q = M(torus(R, w, tuple(np.clip(np.array(base) * a + 0.12, 0, 1)), 48, 6), S(1, 0.12, 1))
        ring = q if ring is None else ring + q
    return [P(M(m + ring, RZ(0.4)))]


def m_earth(c):
    nz = noise3(7)
    def col(d):
        v = nz(d)
        if abs(d[1]) > 0.86:
            return (0.94, 0.96, 0.98)
        if v > 0.25:
            return (0.30, 0.56, 0.26) if v < 0.75 else (0.56, 0.48, 0.30)
        return (0.12, 0.36, 0.72) if v < 0.05 else (0.16, 0.44, 0.78)
    return [P(vsphere(1.0, col, 40, 26, flat=True)), P(vsphere(1.04, lambda d: (1, 1, 1), 24, 14), 0.0, 0.0)]


def m_moon(c):
    col = c or (0.72, 0.72, 0.74)
    m = vsphere(1.0, lambda d: col, 30, 20, noise=lambda d: 1 + 0.015 * math.sin(d[0] * 17) * math.cos(d[2] * 13), flat=True)
    rs = random.Random(3)
    for _ in range(16):
        d = _n(np.array([rs.gauss(0, 1) for _ in range(3)])); r = rs.uniform(0.08, 0.22)
        m += M(cylinder(r, 0.03, tuple(v * 0.72 for v in col), 14), T(*(d * 0.995)), _align(d))
    return [P(m)]


def _align(d):
    """Rota el eje y hacia d."""
    d = _n(d); up = np.array([0, 1, 0], np.float32)
    v = np.cross(up, d); s = np.linalg.norm(v); c = float(np.dot(up, d))
    if s < 1e-6:
        return np.eye(4, dtype=np.float32) if c > 0 else RX(math.pi)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]], np.float32)
    R3 = np.eye(3, dtype=np.float32) + vx + vx @ vx * ((1 - c) / s ** 2)
    m = np.eye(4, dtype=np.float32); m[:3, :3] = R3
    return m


def m_sun(c):
    col = c or (1.0, 0.72, 0.25)
    nz = noise3(2)
    return [P(vsphere(1.0, lambda d: tuple(np.clip(np.array(col) * (0.9 + 0.2 * nz(d)), 0, 1)), 32, 20), 1.0)]


def m_asteroid(c):
    return [P(rock(1.0, c or (0.48, 0.42, 0.38), 5, 0.3, 18, 12))]


def m_rocket(c):
    body = c or (0.94, 0.94, 0.96); red = (0.86, 0.22, 0.2)
    m = lathe([(0.0, 0.2), (0.45, 0.25), (0.55, 0.6), (0.55, 3.2), (0.5, 3.6)], body)
    m += lathe([(0.5, 3.6), (0.4, 4.0), (0.2, 4.4), (0.0, 4.6)], red)
    m += lathe([(0.25, -0.15), (0.42, 0.25)], (0.25, 0.25, 0.28))
    for a in range(4):
        fin = poly_flat([(0.5, 0.3, 0), (1.15, -0.1, 0), (1.05, 0.55, 0), (0.5, 1.4, 0)], red)
        fin += poly_flat([(0.5, 1.4, 0), (1.05, 0.55, 0), (1.15, -0.1, 0), (0.5, 0.3, 0)], red)
        m += M(fin, RY(a * math.pi / 2 + math.pi / 4))
    m += M(cylinder(0.2, 0.06, (0.3, 0.6, 0.9), 16), T(0, 2.6, 0.52), RX(math.pi / 2))
    m += M(torus(0.22, 0.04, (0.7, 0.7, 0.72), 16, 5), T(0, 2.6, 0.56), RX(math.pi / 2))
    flame = lathe([(0.0, -1.5), (0.22, -0.8), (0.35, -0.2), (0.25, 0.0)], (1.0, 0.62, 0.15))
    return [P(M(m, T(0, 1.5, 0))), P(M(flame, T(0, 1.5, 0)), 1.0)]


def m_satellite(c):
    gold = c or (0.85, 0.66, 0.25); pan = (0.12, 0.2, 0.42)
    m = box((1.0, 1.0, 1.2), gold)
    for s in (-1, 1):
        m += box((2.4, 0.05, 1.0), pan, (s * 1.85, 0, 0))
        for k in range(5):
            m += box((0.03, 0.06, 1.02), (0.7, 0.72, 0.8), (s * (0.75 + k * 0.48), 0, 0))
        m += box((0.25, 0.08, 0.08), (0.7, 0.7, 0.74), (s * 0.62, 0, 0))
    m += M(lathe([(0.05, 0), (0.45, 0.25), (0.5, 0.3)], (0.9, 0.9, 0.92)), T(0, 0.5, 0))
    m += M(cylinder(0.03, 0.6, (0.8, 0.8, 0.82), 6), T(0, 0.6, 0))
    return [P(M(m, T(0, 1, 0), RX(0.2)))]


def m_telescope(c):
    col = c or (0.92, 0.92, 0.95)
    m = M(cylinder(0.32, 3.0, col, 20), T(0, -1.0, 0))
    m += M(cylinder(0.36, 0.3, (0.2, 0.2, 0.24), 20), T(0, 1.9, 0))
    m += M(cylinder(0.1, 0.5, (0.2, 0.2, 0.24), 10), T(0.3, -0.6, 0), RZ(math.pi / 2))
    m = M(m, T(0, 2.4, 0), RZ(-0.7))
    for a in range(3):
        ang = a * 2 * math.pi / 3
        m += tube([(0, 2.4, 0), (1.0 * math.cos(ang), 0, 1.0 * math.sin(ang))], [0.06, 0.05], (0.25, 0.25, 0.28), 6)
    return [P(m)]


def m_blackhole(c):
    disk = c or (1.0, 0.55, 0.18)
    m = sphere(1.0, (0.01, 0.01, 0.015), 24, 16)
    d = None
    for k, (R, w, col) in enumerate(((1.4, 0.18, (1.0, 0.85, 0.55)), (1.8, 0.25, disk), (2.3, 0.3, tuple(v * 0.7 for v in disk)))):
        q = M(torus(R, w, col, 48, 8), S(1, 0.15, 1))
        d = q if d is None else d + q
    return [P(m), P(M(d, RX(0.35)), 1.0), P(M(torus(1.08, 0.05, (1.0, 0.9, 0.7), 40, 6), RX(math.pi / 2)), 1.0)]


def m_virus(c):
    col = c or (0.86, 0.32, 0.34)
    m = vsphere(1.0, lambda d: col, 24, 16)
    rs = random.Random(4)
    for i in range(34):
        y = 1 - 2 * (i + 0.5) / 34; r = math.sqrt(1 - y * y); a = i * 2.399
        d = np.array([r * math.cos(a), y, r * math.sin(a)], np.float32)
        m += M(cylinder(0.05, 0.4, (0.9, 0.82, 0.6), 6), T(*(d * 0.95)), _align(d))
        m += M(sphere(0.12, (0.98, 0.72, 0.3), 8, 6), T(*(d * 1.38)))
    return [P(m)]


def m_cell(c):
    col = c or (0.55, 0.78, 0.95)
    nz = noise3(9)
    inner = M(sphere(0.42, (0.48, 0.28, 0.62), 18, 12), T(0.15, 0.05, 0))
    for k in range(6):
        a = k * 1.05
        inner += M(ellipsoid(0.2, 0.08, 0.09, (0.95, 0.55, 0.3)), T(0.62 * math.cos(a), 0.3 * math.sin(a * 2), 0.62 * math.sin(a)), RY(a))
    return [P(inner), P(vsphere(1.0, lambda d: col, 30, 20, noise=lambda d: 1 + 0.06 * nz(d)), 0.15, 0.42)]


def m_dna(c):
    ca, cb = (0.25, 0.55, 0.95), (0.95, 0.35, 0.4)
    pa, pb, m = [], [], None
    cols = [(0.98, 0.8, 0.25), (0.35, 0.85, 0.55), (0.75, 0.45, 0.95), (0.98, 0.6, 0.3)]
    for k, y in enumerate(np.linspace(0, 4.2, 60)):
        a = y * 2.2
        pa.append((math.cos(a), y, math.sin(a))); pb.append((math.cos(a + math.pi), y, math.sin(a + math.pi)))
    m = tube(pa, np.full(60, 0.12), ca, 10) + tube(pb, np.full(60, 0.12), cb, 10)
    for k in range(0, 60, 4):
        a, b = np.array(pa[k]), np.array(pb[k]); mid = (a + b) / 2
        m += tube([a, mid], [0.06, 0.06], cols[k % 4], 6) + tube([mid, b], [0.06, 0.06], cols[(k + 1) % 4], 6)
    return [P(m)]


def m_brain(c):
    col = c or (0.95, 0.66, 0.70)
    nz = noise3(11, 3)
    m = None
    for s in (-1, 1):
        q = M(vsphere(1.0, lambda d: col, 30, 20, noise=lambda d: 1 + 0.05 * math.sin(nz(d) * 14)), T(0, 0, s * 0.52), S(1.25, 0.95, 0.62))
        m = q if m is None else m + q
    m += M(ellipsoid(0.45, 0.35, 0.5, tuple(v * 0.9 for v in col)), T(-0.75, -0.6, 0))
    m += tube([(-0.2, -0.6, 0), (-0.3, -1.3, 0)], [0.22, 0.15], tuple(v * 0.85 for v in col), 10)
    return [P(M(m, T(0, 1.3, 0)))]


def m_heart(c):
    col = c or (0.86, 0.16, 0.24)
    m = M(ellipsoid(0.62, 1.05, 0.55, col, 20, 14), T(-0.42, 1.1, 0), RZ(0.62))
    m += M(ellipsoid(0.62, 1.05, 0.55, col, 20, 14), T(0.42, 1.1, 0), RZ(-0.62))
    m += tube(bezier((0.15, 1.75, 0), (0.3, 2.4, 0), (0.85, 2.3, 0), 10), np.full(10, 0.2), tuple(v * 0.85 for v in col), 10)
    return [P(m)]


def m_pill(c):
    a, b = c or (0.95, 0.35, 0.35), (0.96, 0.96, 0.96)
    m = M(cylinder(0.5, 1.0, a, 20, cap=False), T(0, 0, 0)) + M(sphere(0.5, a, 20, 10), T(0, 0, 0))
    m += M(cylinder(0.5, 1.0, b, 20, cap=False), T(0, 1.0, 0)) + M(sphere(0.5, b, 20, 10), T(0, 2.0, 0))
    return [P(M(m, T(0.0, 0.6, 0), RZ(1.2), T(0, -1.0, 0)))]


def m_flask(c):
    liq = c or (0.35, 0.95, 0.55)
    glass = lathe([(0.0, 0.0), (1.0, 0.05), (1.05, 0.3), (0.95, 0.8), (0.35, 1.9), (0.3, 2.8), (0.36, 2.9)], (0.85, 0.92, 1.0))
    l = lathe([(0.0, 0.06), (0.98, 0.1), (1.0, 0.3), (0.9, 0.8), (0.0, 0.85)], liq)
    bub = None
    rs = random.Random(2)
    for _ in range(7):
        q = M(sphere(rs.uniform(0.05, 0.12), (0.8, 1, 0.85), 8, 6), T(rs.uniform(-0.4, 0.4), rs.uniform(0.9, 1.7), rs.uniform(-0.2, 0.2)))
        bub = q if bub is None else bub + q
    return [P(l, 0.55), P(bub, 0.6, 0.8), P(glass, 0.1, 0.35)]


def m_microscope(c):
    col = c or (0.94, 0.94, 0.96); dk = (0.2, 0.2, 0.24)
    m = box((1.6, 0.25, 1.2), dk, (0, 0.12, 0))
    m += tube(bezier((-0.4, 0.2, 0), (-0.9, 1.6, 0), (-0.1, 2.6, 0), 12), np.full(12, 0.18), col, 10)
    m += box((1.1, 0.1, 0.9), dk, (0.25, 1.1, 0))
    m += M(cylinder(0.2, 1.4, col, 14), T(0.25, 1.4, 0), RZ(0.35))
    m += M(cylinder(0.12, 0.5, dk, 12), T(0.0, 2.6, 0), RZ(0.35))
    m += M(cylinder(0.16, 0.25, (0.3, 0.3, 0.34), 12), T(0.28, 1.22, 0))
    return [P(m)]


def m_robot(c):
    col = c or (0.82, 0.84, 0.88); dk = (0.25, 0.27, 0.32); eye = (0.3, 0.9, 1.0)
    m = box((1.4, 1.5, 0.9), col, (0, 2.3, 0)) + box((1.0, 0.8, 0.8), col, (0, 3.5, 0))
    m += box((0.3, 0.25, 0.3), dk, (0, 3.0, 0))
    for s in (-1, 1):
        m += M(cylinder(0.16, 1.2, dk, 10), T(s * 0.95, 1.6, 0), RZ(s * 0.15)) + M(sphere(0.22, col), T(s * 0.85, 2.85, 0))
        m += box((0.4, 1.4, 0.45), col, (s * 0.38, 0.7, 0))
        m += M(sphere(0.2, dk), T(s * 1.05, 1.5, 0))
    m += M(cylinder(0.03, 0.4, dk, 6), T(0, 3.9, 0)) + M(sphere(0.08, (1, 0.3, 0.3)), T(0, 4.33, 0))
    eyes = box((0.2, 0.12, 0.05), eye, (-0.22, 3.6, 0.41)) + box((0.2, 0.12, 0.05), eye, (0.22, 3.6, 0.41))
    chest = M(cylinder(0.18, 0.05, eye, 16), T(0, 2.5, 0.45), RX(math.pi / 2))
    return [P(m), P(eyes + chest, 1.0)]


def m_chip(c):
    m = box((3.0, 0.35, 3.0), (0.12, 0.13, 0.16), (0, 0.4, 0))
    for k in range(10):
        x = -1.35 + k * 0.3
        for s in (-1, 1):
            m += box((0.12, 0.08, 0.5), (0.88, 0.7, 0.3), (x, 0.3, s * 1.7))
            m += box((0.5, 0.08, 0.12), (0.88, 0.7, 0.3), (s * 1.7, 0.3, x))
    core = box((1.4, 0.05, 1.4), c or (0.3, 0.8, 1.0), (0, 0.6, 0))
    return [P(m), P(core, 0.9)]


def m_battery(c):
    lvl = c or (0.35, 0.92, 0.45)
    m = M(cylinder(0.7, 3.0, (0.16, 0.17, 0.2), 24), T(0, 0, 0)) + M(cylinder(0.3, 0.25, (0.75, 0.75, 0.78), 16), T(0, 3.0, 0))
    band = M(cylinder(0.71, 1.9, lvl, 24, cap=False), T(0, 0.3, 0))
    return [P(m), P(band, 0.7)]


def m_solar(c):
    pan = c or (0.12, 0.22, 0.48)
    p = box((3.0, 2.0, 0.08), pan)
    for k in range(1, 6):
        p += box((0.03, 2.0, 0.1), (0.75, 0.78, 0.85), (-1.5 + k * 0.5, 0, 0))
    for k in range(1, 4):
        p += box((3.0, 0.03, 0.1), (0.75, 0.78, 0.85), (0, -1.0 + k * 0.5, 0))
    m = M(p, T(0, 1.9, 0), RX(-0.7)) + M(cylinder(0.08, 1.9, (0.6, 0.6, 0.64), 10), T(0, 0, 0))
    return [P(m)]


def m_turbine(c):
    col = c or (0.95, 0.95, 0.96)
    m = lathe([(0.35, 0), (0.15, 7.0), (0.0, 7.0)], col, 16)
    m += box((0.5, 0.5, 1.2), col, (0, 7.2, 0.1))
    m += M(sphere(0.25, col, 12, 8), T(0, 7.2, 0.75))
    for a in range(3):
        blade = M(box((0.35, 3.6, 0.08), col, (0, 1.9, 0)), RZ(a * 2 * math.pi / 3 + 0.3))
        m += M(blade, T(0, 7.2, 0.8))
    return [P(m)]


def m_phone(c):
    m = box((1.6, 3.2, 0.18), (0.12, 0.12, 0.15), (0, 1.6, 0))
    scr = box((1.44, 2.9, 0.02), c or (0.3, 0.6, 1.0), (0, 1.6, 0.1))
    return [P(m), P(scr, 0.85)]


def m_tree(c):
    col = c or (0.30, 0.55, 0.28)
    m = M(cylinder(0.25, 2.2, (0.42, 0.3, 0.2), 10, r2=0.18), T(0, 0, 0))
    rs = random.Random(6)
    for k in range(7):
        a = k * 0.9
        m += M(rock(0.9 - 0.06 * k, tuple(np.clip(np.array(col) * rs.uniform(0.85, 1.15), 0, 1)), k, 0.12, 12, 8),
               T(0.7 * math.cos(a) * (k > 0), 2.8 + 0.35 * (k % 3), 0.7 * math.sin(a) * (k > 0)))
    return [P(m)]


def m_mountain(c):
    col = c or (0.48, 0.47, 0.50)
    m = None
    for x, z, h, r in ((0, 0, 4.0, 2.4), (-2.0, -0.8, 2.8, 1.8), (2.0, -0.6, 3.0, 1.9)):
        q = M(_flat(lathe([(r, 0), (r * 0.3, h * 0.7), (0, h)], col, 7)), T(x, 0, z))
        q += M(_flat(lathe([(r * 0.31, h * 0.7 - 0.02), (0, h + 0.02)], (0.96, 0.97, 1.0), 7)), T(x, 0, z))
        m = q if m is None else m + q
    return [P(m)]


def m_volcano(c):
    col = c or (0.36, 0.30, 0.28)
    m = lathe([(3.2, 0), (2.6, 0.6), (1.4, 2.6), (0.75, 3.2), (0.55, 3.0)], col, 18)
    lava = M(cylinder(0.6, 0.05, (1.0, 0.45, 0.1), 16), T(0, 2.98, 0))
    for a in (0.3, 2.2, 4.0):
        path = [(0.7 * math.cos(a), 3.1, 0.7 * math.sin(a)), (1.6 * math.cos(a + 0.15), 2.1, 1.6 * math.sin(a + 0.15)),
                (2.6 * math.cos(a + 0.05), 0.6, 2.6 * math.sin(a + 0.05))]
        lava += tube(path, [0.18, 0.14, 0.1], (1.0, 0.4, 0.08), 6)
    smoke = None
    for k in range(5):
        q = M(sphere(0.5 + 0.2 * k, (0.55, 0.55, 0.58), 12, 8), T(0.2 * k, 3.8 + 0.8 * k, -0.1 * k))
        smoke = q if smoke is None else smoke + q
    return [P(m), P(lava, 1.0), P(smoke, 0.0, 0.55)]


def m_iceberg(c):
    col = c or (0.86, 0.94, 1.0)
    m = M(rock(1.6, col, 12, 0.3, 10, 7), S(1.3, 1.1, 1.0), T(0, 0.8, 0))
    m += M(rock(0.9, (0.75, 0.88, 0.98), 13, 0.3, 8, 6), T(0.9, 2.3, 0.2))
    return [P(m)]


def m_whale(c):
    col = c or (0.30, 0.40, 0.55); belly = (0.82, 0.86, 0.88)
    m = M(ellipsoid(3.0, 1.0, 1.1, col), T(0, 1.2, 0)) + M(ellipsoid(2.6, 0.6, 0.9, belly), T(0.2, 0.9, 0))
    m += tube(bezier((-2.6, 1.3, 0), (-4.0, 1.4, 0), (-5.0, 1.9, 0), 10), np.linspace(0.7, 0.18, 10), col)
    m += M(ellipsoid(0.5, 0.08, 1.4, col), T(-5.1, 1.95, 0), RZ(0.3))
    for s in (-1, 1):
        m += M(ellipsoid(0.9, 0.08, 0.3, col), T(0.8, 0.7, s * 1.1), RY(s * 0.5), RX(s * 0.6))
        m += M(sphere(0.08, (0.05, 0.05, 0.06)), T(2.2, 1.25, s * 0.88))
    return [P(m)]


def m_fish(c):
    col = c or (0.98, 0.55, 0.2)
    m = M(ellipsoid(1.5, 0.8, 0.45, col), T(0, 1.0, 0))
    tail = poly_flat([(-1.3, 1.0, 0), (-2.3, 1.7, 0), (-2.1, 1.0, 0), (-2.3, 0.3, 0)], col)
    tail += poly_flat([(-2.3, 0.3, 0), (-2.1, 1.0, 0), (-2.3, 1.7, 0), (-1.3, 1.0, 0)], col)
    fin = poly_flat([(-0.5, 1.7, 0), (0.3, 1.75, 0), (-0.6, 2.3, 0)], col) + poly_flat([(-0.6, 2.3, 0), (0.3, 1.75, 0), (-0.5, 1.7, 0)], col)
    m += tail + fin
    for s in (-1, 1):
        m += M(sphere(0.16, (0.98, 0.98, 0.98)), T(0.9, 1.2, s * 0.32)) + M(sphere(0.08, (0.05, 0.05, 0.05)), T(0.98, 1.2, s * 0.42))
    return [P(m)]


def m_mammoth(c):
    col = c or (0.50, 0.34, 0.22)
    m = M(ellipsoid(2.0, 1.5, 1.3, col), T(0, 3.0, 0)) + M(ellipsoid(1.0, 1.0, 0.9, col), T(1.9, 3.6, 0))
    m += M(ellipsoid(0.6, 0.5, 0.5, col), T(1.6, 4.6, 0))
    m += tube(bezier((2.6, 3.4, 0), (3.2, 2.2, 0), (2.9, 0.9, 0), 12), np.linspace(0.35, 0.12, 12), col)
    for s in (-1, 1):
        m += tube(bezier((2.5, 3.0, s * 0.4), (3.6, 1.8, s * 0.7), (4.0, 3.0, s * 0.4), 12), np.linspace(0.14, 0.05, 12), (0.96, 0.92, 0.82))
        m += M(ellipsoid(0.15, 0.7, 0.55, col), T(1.6, 3.7, s * 0.9))
        for x in (1.1, -1.1):
            m += M(cylinder(0.45, 2.4, col, 12, r2=0.4), T(x, 0, s * 0.7))
    m += tube(bezier((-1.9, 3.3, 0), (-2.4, 2.6, 0), (-2.4, 2.2, 0), 6), np.linspace(0.12, 0.05, 6), col)
    return [P(m)]


def m_bug(c):
    col = c or (0.98, 0.78, 0.15); dk = (0.1, 0.1, 0.12)
    m = M(ellipsoid(0.9, 0.6, 0.6, col), T(-0.8, 1.0, 0))
    for x in (-0.5, -1.0, -1.45):
        m += M(torus(0.55 * (1 - abs(x + 0.8) * 0.4), 0.09, dk, 20, 5), T(x, 1.0, 0), RZ(math.pi / 2), S(1, 1, 1))
    m += M(sphere(0.42, dk), T(0.35, 1.05, 0)) + M(sphere(0.34, dk), T(0.95, 1.1, 0))
    for s in (-1, 1):
        m += M(sphere(0.12, (0.2, 0.2, 0.25)), T(1.1, 1.25, s * 0.22))
        m += tube([(1.1, 1.35, s * 0.1), (1.4, 1.9, s * 0.35)], [0.03, 0.02], dk, 5)
        for k in range(3):
            x = 0.2 + k * 0.25
            m += tube([(x, 0.9, s * 0.25), (x + 0.1, 0.6, s * 0.7), (x + 0.2, 0.05, s * 0.9)], [0.04, 0.035, 0.03], dk, 5)
    wings = M(ellipsoid(0.9, 0.04, 0.35, (0.9, 0.95, 1.0)), T(0.0, 1.55, 0.6), RY(-0.4)) + M(ellipsoid(0.9, 0.04, 0.35, (0.9, 0.95, 1.0)), T(0.0, 1.55, -0.6), RY(0.4))
    return [P(m), P(wings, 0.2, 0.55)]


def m_car(c):
    col = c or (0.20, 0.45, 0.85)
    m = box((4.2, 0.8, 1.8), col, (0, 0.8, 0)) + box((2.3, 0.75, 1.6), col, (-0.2, 1.55, 0))
    m += box((2.32, 0.55, 1.62), (0.55, 0.75, 0.9), (-0.2, 1.6, 0))
    m += box((0.05, 0.25, 0.4), (1, 0.95, 0.75), (2.1, 0.95, 0.6)) + box((0.05, 0.25, 0.4), (1, 0.95, 0.75), (2.1, 0.95, -0.6))
    for x in (1.35, -1.35):
        for z in (0.9, -0.9):
            m += M(wheel(0.42, 0.3), T(x, 0.42, z))
    return [P(m)]


def m_train(c):
    col = c or (0.20, 0.30, 0.42); red = (0.75, 0.15, 0.15)
    m = M(cylinder(0.9, 3.4, col, 20), T(1.9, 1.5, 0), RZ(math.pi / 2))
    m += box((1.8, 2.6, 2.0), col, (-2.3, 2.0, 0)) + box((2.0, 0.2, 2.2), red, (-2.3, 3.35, 0))
    m += box((6.0, 0.5, 2.0), (0.15, 0.15, 0.17), (-0.6, 0.6, 0))
    m += M(cylinder(0.3, 1.0, (0.15, 0.15, 0.17), 12, r2=0.45), T(1.3, 2.3, 0))
    m += box((0.3, 0.8, 2.2), red, (2.0, 0.6, 0))
    for x in (1.2, 0.0, -1.2, -2.5):
        for z in (1.0, -1.0):
            m += M(wheel(0.55, 0.18, (0.2, 0.2, 0.22), red), T(x, 0.55, z))
    return [P(m)]


def m_plane(c):
    col = c or (0.95, 0.95, 0.97); acc = (0.2, 0.4, 0.85)
    body = M(lathe([(0.0, -3.0), (0.35, -2.7), (0.55, -2.0), (0.6, 1.5), (0.4, 2.8), (0.1, 3.3)], col, 20), RZ(-math.pi / 2))
    m = body + box((1.4, 0.08, 6.0), col, (0.2, 0, 0)) + box((0.8, 0.06, 2.2), col, (-3.0, 0.1, 0))
    m += poly_flat([(-2.6, 0.3, 0), (-3.3, 1.5, 0), (-3.0, 0.3, 0)], acc) + poly_flat([(-3.0, 0.3, 0), (-3.3, 1.5, 0), (-2.6, 0.3, 0)], acc)
    for z in (1.4, -1.4):
        m += M(cylinder(0.25, 0.9, (0.6, 0.62, 0.68), 14), T(0.5, -0.3, z), RZ(math.pi / 2))
    m += M(cylinder(0.61, 0.25, acc, 20, cap=False), T(0, 0, 0), RZ(-math.pi / 2), T(0, 0.5, 0))
    return [P(M(m, T(0, 1.2, 0), RY(0.3)))]


def m_ship(c):
    col = c or (0.85, 0.20, 0.18); w = (0.95, 0.95, 0.96)
    m = prism([(-4, -1), (3, -1), (4.4, 0), (3, 1), (-4, 1)], 0.3, 1.5, col)
    m += prism([(-4, -1.02), (3, -1.02), (4.42, 0), (3, 1.02), (-4, 1.02)], 1.5, 1.75, w)
    m += box((2.4, 1.2, 1.6), w, (-1.6, 2.3, 0)) + box((1.4, 0.8, 1.4), w, (-1.6, 3.3, 0))
    m += M(cylinder(0.35, 1.2, (0.15, 0.15, 0.18), 14), T(-0.2, 2.3, 0))
    for k in range(5):
        m += box((0.25, 0.2, 1.62), (0.2, 0.3, 0.45), (-2.6 + k * 0.5, 2.5, 0))
    return [P(m)]


def m_bus(c):
    col = c or (0.86, 0.26, 0.20)
    m = box((12, 2.6, 2.5), col, (0, 1.75, 0)) + box((12.05, 0.9, 2.55), (0.55, 0.78, 0.92), (0, 2.25, 0))
    for x in np.arange(-5.2, 5.6, 1.3):
        m += box((0.12, 0.95, 2.6), col, (x, 2.25, 0))
    for x in (-4.0, 4.0):
        for z in (1.15, -1.15):
            m += M(wheel(0.55, 0.35), T(x, 0.55, z))
    return [P(m)]


def m_building(c):
    col = c or (0.62, 0.66, 0.74)
    m = box((2.0, 8.0, 2.0), col, (0, 4.0, 0)) + box((1.4, 1.2, 1.4), col, (0, 8.6, 0))
    m += M(cylinder(0.05, 1.4, (0.7, 0.7, 0.75), 6), T(0, 9.2, 0))
    win = None
    for y in np.arange(0.8, 7.8, 0.7):
        for s in (-1, 1):
            q = box((1.6, 0.35, 0.04), (1.0, 0.85, 0.5), (0, y, s * 1.01)) + box((0.04, 0.35, 1.6), (1.0, 0.85, 0.5), (s * 1.01, y, 0))
            win = q if win is None else win + q
    return [P(m), P(win, 0.6)]


def m_house(c):
    col = c or (0.94, 0.88, 0.76); roof = (0.72, 0.28, 0.2)
    m = box((3.0, 2.0, 2.4), col, (0, 1.0, 0)) + wedge(3.4, 1.3, 2.8, roof).transformed(chain(T(0, 2.0, 0), RY(math.pi / 2), S(0.82, 1, 1.24)))
    m += box((0.6, 1.1, 0.05), (0.45, 0.3, 0.2), (0.6, 0.55, 1.21))
    m += box((0.6, 0.5, 0.05), (0.55, 0.75, 0.9), (-0.7, 1.2, 1.21))
    m += box((0.35, 0.8, 0.35), (0.6, 0.35, 0.3), (0.8, 3.0, -0.4))
    return [P(m)]


def m_tower(c):
    col = c or (0.72, 0.68, 0.60)
    m = M(cylinder(1.2, 5.0, col, 18, smooth=False), T(0, 0, 0)) + M(cylinder(1.4, 0.4, col, 18), T(0, 5.0, 0))
    for k in range(9):
        a = k * 2 * math.pi / 9
        m += box((0.4, 0.45, 0.35), col, (1.25 * math.cos(a), 5.6, 1.25 * math.sin(a)))
    m += M(cylinder(1.35, 1.8, (0.32, 0.38, 0.6), 18, r2=0.0), T(0, 5.4, 0))
    for y in (1.6, 3.2):
        m += box((0.3, 0.6, 0.1), (0.15, 0.12, 0.1), (0, y, 1.2))
    return [P(m)]


def m_coin(c):
    col = c or (0.95, 0.75, 0.25)
    m = M(cylinder(1.0, 0.18, col, 32), T(0, -0.09, 0)) + M(torus(0.82, 0.05, tuple(v * 0.85 for v in col), 32, 5), T(0, 0.1, 0))
    m += M(torus(0.82, 0.05, tuple(v * 0.85 for v in col), 32, 5), T(0, -0.1, 0))
    return [P(M(m, T(0, 1.0, 0), RX(math.pi / 2)), 0.08)]


def m_chest(c):
    wood = c or (0.55, 0.34, 0.18); gold = (0.95, 0.75, 0.25)
    m = box((2.4, 1.2, 1.5), wood, (0, 0.6, 0))
    m += M(cylinder(0.75, 2.4, wood, 16, r2=None), T(0, 0, 0), RZ(math.pi / 2), T(1.2 - 1.2, 0, 0)).transformed(chain(T(1.2, 1.2, 0), RZ(0)))
    for x in (-0.8, 0.8):
        m += box((0.15, 1.25, 1.55), gold, (x, 0.62, 0))
    m += box((0.3, 0.35, 0.1), gold, (0, 1.15, 0.78))
    coins = None
    for k in range(5):
        q = M(cylinder(0.25, 0.06, gold, 14), T(-0.6 + 0.3 * k, 1.35 + 0.1 * (k % 2), 0.2 * math.sin(k)))
        coins = q if coins is None else coins + q
    return [P(m), P(coins, 0.2)]


def m_amphora(c):
    col = c or (0.78, 0.42, 0.24)
    m = lathe([(0.0, 0.0), (0.18, 0.05), (0.25, 0.4), (0.75, 1.4), (0.85, 2.0), (0.6, 2.6), (0.3, 3.0), (0.28, 3.6), (0.4, 3.75), (0.3, 3.8)], col)
    for s in (-1, 1):
        m += tube([(s * 0.3, 3.4, 0), (s * 0.75, 3.35, 0), (s * 0.7, 2.6, 0)], [0.07, 0.07, 0.07], col, 8)
    m += M(torus(0.82, 0.03, (0.15, 0.1, 0.08), 32, 4), T(0, 1.8, 0))
    return [P(m)]


def m_gem(c):
    col = c or (0.35, 0.85, 0.95)
    m = lathe([(0.0, 0.0), (1.0, 1.4), (0.7, 1.9), (0.0, 1.95)], col, 8)
    m = Mesh(m.data)  # facetado
    return [P(_flat(m), 0.25)]


def _flat(m):
    d = m.data.copy()
    for i in range(0, len(d), 3):
        p = d[i:i + 3, :3]
        n = _n(np.cross(p[1] - p[0], p[2] - p[0]))
        d[i:i + 3, 3:6] = n
    return Mesh(d)


def m_book(c):
    col = c or (0.55, 0.18, 0.2)
    m = box((2.2, 0.12, 3.0), col, (0, 0.06, 0)) + box((2.2, 0.12, 3.0), col, (0, 0.74, 0))
    m += box((2.05, 0.56, 2.9), (0.96, 0.93, 0.85), (0.05, 0.4, 0)) + box((0.12, 0.8, 3.0), col, (-1.1, 0.4, 0))
    return [P(M(m, RY(0.4)))]


def m_pyramid(c):
    col = c or (0.86, 0.72, 0.48)
    a, b, cc, d, top = (-2, 0, -2), (2, 0, -2), (2, 0, 2), (-2, 0, 2), (0, 2.6, 0)
    m = poly_flat([a, b, top][::-1], col) + poly_flat([b, cc, top][::-1], col) + poly_flat([cc, d, top][::-1], tuple(v * 0.9 for v in col)) + poly_flat([d, a, top][::-1], tuple(v * 0.9 for v in col))
    for k in range(1, 9):
        y = k * 0.29; s = 2 * (1 - y / 2.6) + 0.02
        m += box((2 * s, 0.03, 0.03), tuple(v * 0.8 for v in col), (0, y, s)) + box((0.03, 0.03, 2 * s), tuple(v * 0.8 for v in col), (s, y, 0))
    return [P(m)]


def m_trophy(c):
    col = c or (0.95, 0.75, 0.25)
    m = lathe([(0.9, 0), (0.9, 0.3), (0.35, 0.4), (0.2, 1.2), (0.3, 1.5), (0.95, 2.1), (1.1, 3.0), (1.05, 3.05)], col)
    for s in (-1, 1):
        m += tube(bezier((s * 0.95, 2.8, 0), (s * 1.8, 2.8, 0), (s * 0.8, 1.9, 0), 10), np.full(10, 0.08), col, 8)
    return [P(m, 0.1)]


def m_drop(c):
    col = c or (0.35, 0.65, 0.98)
    m = lathe([(0.0, 0.0), (0.6, 0.15), (0.95, 0.65), (0.85, 1.3), (0.45, 2.0), (0.0, 2.7)], col, 28)
    return [P(m, 0.15, 0.8)]


def m_cloud(c):
    col = c or (0.96, 0.97, 1.0)
    m = None
    for x, y, r in ((0, 1.0, 1.0), (1.1, 0.8, 0.75), (-1.1, 0.75, 0.7), (0.5, 1.6, 0.7), (-0.5, 1.5, 0.65)):
        q = M(sphere(r, col, 16, 10), T(x, y, 0))
        m = q if m is None else m + q
    return [P(m)]


def m_atom(c):
    col = c or (0.35, 0.8, 1.0)
    nuc = None
    rs = random.Random(1)
    for k in range(9):
        q = M(sphere(0.22, (0.95, 0.35, 0.35) if k % 2 else (0.85, 0.85, 0.9), 10, 8), T(rs.uniform(-0.2, 0.2), rs.uniform(-0.2, 0.2), rs.uniform(-0.2, 0.2)))
        nuc = q if nuc is None else nuc + q
    orb = el = None
    for k in range(3):
        R = chain(RY(k * math.pi / 3), RX(1.2))
        q = M(torus(1.6, 0.03, col, 48, 5), R)
        e = M(sphere(0.13, col, 10, 8), R, T(1.6, 0, 0))
        orb = q if orb is None else orb + q
        el = e if el is None else el + e
    return [P(nuc), P(orb + el, 0.9)]


def m_bulb(c):
    col = c or (1.0, 0.85, 0.4)
    glass = lathe([(0.35, 0.0), (0.4, 0.4), (0.85, 1.0), (1.0, 1.6), (0.8, 2.3), (0.0, 2.6)], col, 24)
    base = lathe([(0.0, -0.6), (0.3, -0.55), (0.35, -0.4), (0.37, 0.0)], (0.7, 0.7, 0.72), 16)
    for k in range(3):
        base += M(torus(0.37, 0.04, (0.6, 0.6, 0.62), 16, 4), T(0, -0.35 + k * 0.12, 0))
    return [P(M(base, T(0, 0.6, 0))), P(M(glass, T(0, 0.6, 0)), 0.85)]


def m_pin(c):
    col = c or (0.92, 0.22, 0.22)
    m = lathe([(0.0, 0.0), (0.25, 0.6), (0.7, 1.4), (0.85, 2.0), (0.6, 2.55), (0.0, 2.75)], col, 24)
    dot = M(sphere(0.3, (0.98, 0.98, 0.98), 14, 10), T(0, 2.0, 0.65))
    return [P(m), P(dot, 0.3)]


def m_pedestal(c):
    col = c or (0.62, 0.60, 0.58)
    return [P(lathe([(0.0, 0.0), (1.2, 0.0), (1.2, 0.2), (1.0, 0.3), (0.85, 0.35), (0.85, 1.0), (1.05, 1.1), (1.05, 1.25), (0.0, 1.25)], col, 28))]


def m_pig(c):
    """Figurita de cerdito (porcelana blanca si no hay tint)."""
    col = c or (0.96, 0.95, 0.92); dk = (0.12, 0.1, 0.1); pk = (0.97, 0.80, 0.80) if c is None else tuple(min(1.0, v * 0.93) for v in col)
    m = M(ellipsoid(1.3, 0.85, 0.85, col), T(0, 1.25, 0))
    m += M(ellipsoid(0.62, 0.58, 0.6, col), T(1.25, 1.55, 0))
    m += M(cylinder(0.28, 0.32, pk, 16), T(1.75, 1.45, 0), RZ(-math.pi / 2), T(0, -0.16, 0))
    for s in (-1, 1):
        m += M(sphere(0.06, dk), T(1.98, 1.5, s * 0.1))
        m += M(sphere(0.07, dk), T(1.62, 1.78, s * 0.3))
        m += M(cylinder(0.2, 0.42, pk, 10, r2=0.02), T(1.2, 1.95, s * 0.32), RZ(-0.8), RX(s * -0.3))
        for x in (0.75, -0.75):
            m += M(cylinder(0.24, 0.65, col, 12, r2=0.2), T(x, 0, s * 0.45))
    m += tube(bezier((-1.25, 1.45, 0), (-1.75, 1.9, 0.2), (-1.55, 1.55, -0.2), 10), np.linspace(0.08, 0.04, 10), col)
    return [P(m, 0.05)]


def m_hut(c):
    """Cabaña de fondo rehundido: foso en el suelo, paredes bajas de tablas y tejado de paja a dos aguas."""
    wood = c or (0.50, 0.34, 0.20); thatch = (0.80, 0.66, 0.36); dirt = (0.42, 0.30, 0.20)
    m = box((3.6, 0.12, 2.6), dirt, (0, 0.06, 0))
    for k in range(9):
        x = -1.6 + k * 0.4
        sh = 0.92 + 0.08 * ((k * 7) % 3) / 2
        for z in (-1.15, 1.15):
            m += box((0.36, 0.9 * sh, 0.14), tuple(v * sh for v in wood), (x, 0.45 * sh + 0.1, z))
    for z in (-0.8, -0.4, 0.0, 0.4, 0.8):
        m += box((0.14, 0.9, 0.36), wood, (-1.7, 0.55, z))
    for z in (-0.8, -0.4, 0.4, 0.8):
        m += box((0.14, 0.9, 0.36), wood, (1.7, 0.55, z))
    m += box((0.06, 0.7, 0.5), (0.22, 0.14, 0.08), (1.72, 0.45, 0.0))
    m += wedge(3.0, 1.9, 4.0, thatch).transformed(chain(T(0, 1.0, 0), RY(math.pi / 2)))
    m += box((0.16, 0.16, 4.1), (0.36, 0.24, 0.14), (0, 2.92, 0)).transformed(RY(math.pi / 2))
    return [P(m)]


def m_shark(c):
    """Tiburón de puntas negras: cuerpo amarillo verdoso, vientre claro, puntas de las aletas negras y banda oscura en la cola."""
    col = c or (0.60, 0.62, 0.42); belly = (0.93, 0.92, 0.82); blk = (0.07, 0.07, 0.08)
    xs = np.linspace(0, 1, 26)
    prof = [0.06, 0.26, 0.42, 0.55, 0.64, 0.70, 0.74, 0.76, 0.77, 0.76, 0.74, 0.71, 0.67, 0.62, 0.57, 0.51, 0.46, 0.40, 0.35, 0.30, 0.26, 0.22, 0.19, 0.17, 0.15, 0.13]
    pts = [(3.4 - 6.6 * x, 1.6 + 0.10 * math.sin(x * 3.0), 0) for x in xs]
    m = M(tube(pts, np.array(prof), col, 18), S(1, 1, 0.86))
    pb = [(p[0], p[1] - 0.13 * r / 0.77 - 0.02, 0) for p, r in zip(pts, prof)]
    m += M(tube(pb[1:], np.array(prof[1:]) * 0.93, belly, 18), S(1, 1, 0.84))
    def fin(a, b, tip, tcol=blk, k=0.62):
        """Aleta triangular gruesa a-b-tip con la punta de otro color."""
        a, b, tip = (np.array(v, float) for v in (a, b, tip))
        p, q = a + (tip - a) * k, b + (tip - b) * k
        nn = np.cross(b - a, tip - a); nn = nn / (np.linalg.norm(nn) or 1) * 0.035
        out = None
        for sg in (1, -1):
            for poly, co in (([a, b, q, p], col), ([p, q, tip], tcol)):
                v = [tuple(w + nn * sg) for w in poly]
                f = poly_flat(v, co) + poly_flat(v[::-1], co)
                out = f if out is None else out + f
        return out
    m += fin((0.9, 2.25, 0), (-0.55, 2.2, 0), (-0.65, 3.35, 0))                     # dorsal
    m += fin((-1.75, 2.0, 0), (-2.2, 1.95, 0), (-2.35, 2.35, 0))                    # segunda dorsal
    m += fin((-1.7, 1.25, 0), (-2.2, 1.35, 0), (-2.35, 0.95, 0))                    # anal
    for s in (-1, 1):
        m += fin((1.35, 1.25, s * 0.5), (0.45, 1.25, s * 0.55), (0.0, 0.62, s * 1.95))   # pectorales
        m += fin((-0.75, 1.1, s * 0.3), (-1.25, 1.15, s * 0.3), (-1.45, 0.8, s * 0.72))  # pélvicas
        m += M(sphere(0.085, (0.95, 0.93, 0.8)), T(2.62, 1.78, s * 0.42)) + M(sphere(0.055, blk), T(2.66, 1.79, s * 0.475))
        for g in range(5):                                                              # branquias
            x = 1.75 - 0.13 * g
            m += M(box((0.03, 0.42, 0.03), (0.30, 0.31, 0.22)), T(x, 1.62, s * (0.585 + 0.012 * g)), RX(-s * 0.1), RZ(0.15))
    m += fin((-2.95, 1.75, 0), (-3.3, 1.5, 0), (-4.55, 3.0, 0), col, 0.6)              # cola, lóbulo superior
    m += fin((-3.1, 1.83, 0), (-3.3, 1.62, 0), (-4.62, 3.06, 0), blk, 0.05).transformed(chain(T(0.03, 0.04, 0), T(-3.1, 1.83, 0), S(1, 1, 1.6), T(3.1, -1.83, 0)))
    m += fin((-3.05, 1.6, 0), (-3.35, 1.7, 0), (-3.95, 0.75, 0))                    # cola, lóbulo inferior
    return [P(m, 0.04)]


def m_video(c):
    """Móvil en horizontal reproduciendo un vídeo del mar (botón de reproducir genérico)."""
    m = box((4.2, 2.3, 0.2), (0.10, 0.10, 0.13), (0, 1.15, 0))
    scr = box((3.9, 2.05, 0.02), c or (0.10, 0.42, 0.62), (0, 1.15, 0.11))
    sand = box((3.9, 0.45, 0.02), (0.86, 0.74, 0.50), (0, 0.35, 0.115))
    sh = M(model("shark")[0][0][0], T(-0.95, 0.72, 0.16), S(1.9, 1.9, 0.05))
    tri = [(-0.32, 1.6, 0.26), (-0.32, 0.7, 0.26), (0.5, 1.15, 0.26)]
    disc = M(cylinder(0.78, 0.04, (0.95, 0.25, 0.2), 32), T(0, 1.15, 0.2), RX(math.pi / 2))
    play = poly_flat(tri, (1, 1, 1)) + poly_flat(tri[::-1], (1, 1, 1))
    bar = box((3.5, 0.07, 0.02), (0.75, 0.75, 0.75), (0, 0.3, 0.14)) + box((1.4, 0.09, 0.02), (0.95, 0.2, 0.15), (-1.05, 0.3, 0.15))
    return [P(m), P(scr + sand, 0.7), P(sh, 0.4), P(disc + play + bar, 0.85)]


def m_coral(c):
    """Coral ramificado con base de roca."""
    rs = random.Random(5); col = c or (0.98, 0.42, 0.42)
    m = M(rock(0.8, (0.50, 0.46, 0.44), 4, 0.25, 10, 7), T(0, 0.15, 0), S(1.2, 0.5, 1.0))
    def br(p, a, b, L, r, d):
        q = (p[0] + L * math.sin(a) * math.cos(b), p[1] + L * math.cos(a), p[2] + L * math.sin(a) * math.sin(b))
        o = tube([p, tuple((p[i] + q[i]) / 2 for i in range(3)), q], np.array([r, r * 0.9, r * 0.78]), col, 8) + M(sphere(r * 0.8, tuple(min(1, v * 1.15) for v in col), 8, 6), T(*q))
        if d:
            for k in range(3 if d > 1 else 2):
                o += br(q, a * 0.55 + rs.uniform(0.25, 0.6), b + 2.1 * k + rs.uniform(-0.4, 0.4), L * rs.uniform(0.62, 0.8), r * 0.72, d - 1)
        return o
    for k in range(5):
        m += br((0.3 * math.cos(k * 1.26), 0.35, 0.3 * math.sin(k * 1.26)), 0.25 + 0.1 * (k % 3), k * 1.26, 0.85, 0.15, 2)
    return [P(m, 0.08)]


MODELS = dict(shark=m_shark, video=m_video, coral=m_coral, pig=m_pig, hut=m_hut, dino=m_dino, trex=m_trex, skeleton=m_skeleton, bone=m_bone, skull=m_skull, ammonite=m_ammonite,
              planet=m_planet, earth=m_earth, moon=m_moon, sun=m_sun, asteroid=m_asteroid, rocket=m_rocket,
              satellite=m_satellite, telescope=m_telescope, blackhole=m_blackhole, virus=m_virus, cell=m_cell,
              dna=m_dna, brain=m_brain, heart=m_heart, pill=m_pill, flask=m_flask, microscope=m_microscope,
              robot=m_robot, chip=m_chip, battery=m_battery, solar=m_solar, turbine=m_turbine, phone=m_phone,
              tree=m_tree, mountain=m_mountain, volcano=m_volcano, iceberg=m_iceberg, whale=m_whale, fish=m_fish,
              mammoth=m_mammoth, bug=m_bug, car=m_car, train=m_train, plane=m_plane, ship=m_ship, bus=m_bus,
              building=m_building, house=m_house, tower=m_tower, coin=m_coin, chest=m_chest, amphora=m_amphora,
              gem=m_gem, book=m_book, pyramid=m_pyramid, trophy=m_trophy, drop=m_drop, cloud=m_cloud, atom=m_atom,
              bulb=m_bulb, pin=m_pin, pedestal=m_pedestal)
# objetos que flotan (se centran en su altura en lugar de apoyarse en el suelo)
FLOAT = {"planet", "earth", "moon", "sun", "asteroid", "satellite", "blackhole", "virus", "cell", "atom", "dna", "brain", "heart", "cloud", "shark"}

# objetos planos (pantallas): la cámara siempre los ve de frente
FLAT = {"video"}

_MC = {}


def model(name, tint=None):
    key = (name, tuple(tint) if tint else None)
    if key in _MC:
        return _MC[key]
    if name not in MODELS:
        raise KeyError(f"objeto desconocido: {name}")
    parts = MODELS[name](tuple(tint) if tint else None)
    allp = np.vstack([p[0].data[:, :3] for p in parts])
    lo, hi = allp.min(0), allp.max(0)
    size = float((hi - lo).max())
    norm = chain(S(1 / size), T(-(lo[0] + hi[0]) / 2, -lo[1], -(lo[2] + hi[2]) / 2))
    out = [(Mesh(p[0].transformed(norm).data), p[1], p[2]) for p in parts]
    dims = (hi - lo) / size
    _MC[key] = (out, tuple(float(v) for v in dims))
    return _MC[key]


# ---------------------------------------------------------------- worlds
def hills(seed, size, res, base, flat=8.0, rough=1.0, snow=None):
    flat = max(flat, 30.0)
    rs = np.random.default_rng(seed)
    ph = rs.uniform(0, 6.28, 6)
    def h(x, z):
        r = math.hypot(x, z)
        k = min(1.0, max(0.0, (r - flat) / 25.0))
        v = sum(math.sin(x * f + ph[i]) * math.cos(z * f * 1.3 + ph[i + 3]) / (i + 1) for i, f in enumerate((0.09, 0.17, 0.33)))
        return k * (6 + 5 * v) * rough + 0.12 * math.sin(x * 0.8) * math.cos(z * 0.7)
    def c(x, z, y):
        g = np.array(base) * (0.9 + 0.03 * y)
        if snow and y > snow:
            g = np.array((0.95, 0.96, 0.98))
        return tuple(np.clip(g, 0, 1))
    return terrain(size, size, res, h, c)


def _sky(sc, top, bot, sun_dir, sun_col, sky, ground, fog_col, fog):
    sc.bg_top, sc.bg_bot = top, bot
    sc.sun_dir = np.array(_n(sun_dir), np.float32); sc.sun_col = sun_col
    sc.sky_col, sc.ground_col = sky, ground
    sc.fog_col, sc.fog = fog_col, fog


def _scatter(rs, n, rmin, rmax, behind=True):
    out = []
    while len(out) < n:
        a = rs.uniform(0, 2 * math.pi); r = rs.uniform(rmin, rmax)
        x, z = r * math.cos(a), r * math.sin(a)
        if behind and z > 4 and abs(x) < 8:
            continue
        out.append((x, z))
    return out


def w_campo():
    rs = random.Random(1)
    parts = [(hills(7, 220, 44, (0.42, 0.60, 0.30), 12), {})]
    tr = None
    for x, z in _scatter(rs, 16, 14, 40):
        q = M(model("tree")[0][0][0], T(x, 0, z), S(rs.uniform(3.5, 5.5)))
        tr = q if tr is None else tr + q
    for x, z in _scatter(rs, 14, 7, 30):
        tr += M(rock(rs.uniform(0.3, 0.8), (0.6, 0.58, 0.55), rs.randint(1, 99), 0.25, 8, 6), T(x, 0.1, z))
    parts.append((tr, {}))
    env = lambda sc: _sky(sc, (0.36, 0.58, 0.88), (0.98, 0.86, 0.70), (-0.5, -0.9, -0.45), (1.15, 1.02, 0.85),
                          (0.50, 0.60, 0.78), (0.40, 0.33, 0.24), (0.80, 0.84, 0.90), 0.004)
    return parts, env, dict(dark=False)


def w_desierto():
    rs = random.Random(2)
    def h(x, z):
        r = math.hypot(x, z); k = min(1.0, max(0.0, (r - 30) / 25.0))
        return k * (3.5 + 2.5 * math.sin(x * 0.12 + 1) * math.cos(z * 0.09)) + 0.25 * math.sin(x * 0.35 + z * 0.2)
    parts = [(terrain(220, 220, 44, h, lambda x, z, y: tuple(np.clip(np.array((0.90, 0.70, 0.45)) * (0.92 + 0.03 * y), 0, 1))), {})]
    rk = None
    for x, z in _scatter(rs, 10, 9, 35):
        q = M(rock(rs.uniform(0.5, 1.4), (0.72, 0.48, 0.32), rs.randint(1, 99), 0.3, 9, 6), T(x, 0.2, z), S(1, 0.7, 1))
        rk = q if rk is None else rk + q
    parts.append((rk, {}))
    env = lambda sc: _sky(sc, (0.42, 0.62, 0.92), (1.0, 0.84, 0.62), (-0.6, -0.7, -0.3), (1.25, 1.05, 0.8),
                          (0.6, 0.62, 0.75), (0.55, 0.42, 0.28), (0.95, 0.85, 0.72), 0.005)
    return parts, env, dict(dark=False)


def w_museo():
    parts = [(box((80, 0.2, 80), (0.30, 0.22, 0.17), (0, -0.1, 0)), {}),
             (box((80, 16, 0.4), (0.20, 0.21, 0.26), (0, 8, -10)), {})]
    col = None
    for x in range(-30, 31, 6):
        q = box((0.8, 16, 0.8), (0.26, 0.26, 0.32), (x, 8, -9.4))
        col = q if col is None else col + q
    for x in range(-24, 25, 12):
        col += box((4.0, 2.6, 0.1), (0.62, 0.48, 0.26), (x + 6, 4.2, -9.7)) + box((3.4, 2.0, 0.12), (0.24, 0.34, 0.40), (x + 6, 4.2, -9.7))
    parts.append((col, {}))
    lamps = None
    for x in range(-18, 19, 6):
        q = M(cylinder(0.5, 0.1, (1.0, 0.95, 0.85), 14), T(x, 12, -2))
        lamps = q if lamps is None else lamps + q
    parts.append((lamps, dict(emissive=1.0, cast=False)))
    def env(sc):
        _sky(sc, (0.05, 0.05, 0.09), (0.12, 0.10, 0.12), (0.2, -1, -0.35), (0.55, 0.52, 0.6),
             (0.20, 0.20, 0.28), (0.12, 0.10, 0.10), (0.05, 0.05, 0.08), 0.014)
        sc.points = [((0, 7, 4), (1.0, 0.9, 0.72), 30, 9.0), ((-7, 4, 5), (0.55, 0.65, 1.0), 12, 7.0)]
    return parts, env, dict(dark=True)


def w_lab():
    parts = [(box((60, 0.2, 60), (0.46, 0.50, 0.55), (0, -0.1, 0)), {}),
             (box((60, 12, 0.3), (0.40, 0.50, 0.58), (0, 6, -7)), {})]
    m = None
    for x in (-9, -5, 5, 9):
        q = box((3.4, 0.15, 1.2), (0.95, 0.95, 0.96), (x, 1.9, -5.6)) + box((3.4, 1.8, 1.0), (0.42, 0.5, 0.58), (x, 0.9, -5.7))
        m = q if m is None else m + q
    rs = random.Random(5)
    glow = glass = None
    for x in (-10, -8.6, -6, -4.4, 4.4, 6.2, 8.4, 9.8):
        for y in (3.2, 4.6):
            m += box((2.2, 0.08, 0.7), (0.85, 0.86, 0.88), (round(x / 4) * 4 + 0.5, y, -6.6))
        fp = model("flask", rs.choice([(0.35, 0.95, 0.55), (0.3, 0.7, 1.0), (1.0, 0.5, 0.3)]))[0]
        fl = M(fp[0][0], T(x, 1.97, -5.5), S(0.8)); gl = M(fp[2][0], T(x, 1.97, -5.5), S(0.8))
        glow = fl if glow is None else glow + fl
        glass = gl if glass is None else glass + gl
    parts.append((m, {}))
    parts.append((glow, dict(emissive=0.55)))
    parts.append((glass, dict(emissive=0.1, alpha=0.35, cast=False)))
    panels = None
    for x in range(-15, 16, 6):
        q = box((3.0, 0.08, 1.0), (0.95, 0.98, 1.0), (x, 8.0, -1))
        panels = q if panels is None else panels + q
    parts.append((panels, dict(emissive=1.0, cast=False)))
    def env(sc):
        _sky(sc, (0.30, 0.40, 0.50), (0.52, 0.60, 0.68), (-0.3, -1, -0.5), (0.75, 0.8, 0.86),
             (0.42, 0.48, 0.56), (0.25, 0.26, 0.3), (0.40, 0.48, 0.56), 0.012)
        sc.points = [((2, 5, 4), (0.85, 0.95, 1.0), 10, 7.0)]
    return parts, env, dict(dark=False)


def w_espacio():
    rs = random.Random(9)
    st = None
    for _ in range(220):
        d = _n(np.array([rs.gauss(0, 1), rs.gauss(0, 1) * 0.8, rs.gauss(0, 1)]))
        q = M(sphere(rs.uniform(0.08, 0.22), (1.0, 0.97, 0.9), 4, 3), T(*(d * rs.uniform(70, 110))))
        st = q if st is None else st + q
    neb = None
    for k in range(6):
        d = _n(np.array([rs.uniform(-1, 1), rs.uniform(-0.3, 0.6), -1.0]))
        q = M(sphere(rs.uniform(14, 24), (0.45, 0.25, 0.75) if k % 2 else (0.2, 0.35, 0.8), 10, 8), T(*(d * 120)))
        neb = q if neb is None else neb + q
    parts = [(st, dict(emissive=1.0, cast=False)), (neb, dict(emissive=1.0, alpha=0.10, cast=False))]
    env = lambda sc: _sky(sc, (0.01, 0.01, 0.04), (0.06, 0.04, 0.12), (-0.8, -0.3, -0.5), (1.35, 1.25, 1.1),
                          (0.08, 0.09, 0.16), (0.03, 0.03, 0.06), (0.02, 0.02, 0.05), 0.0)
    return parts, env, dict(dark=True, float=True)


def w_mar():
    def h(x, z):
        return 0.12 * math.sin(x * 0.6 + z * 0.3) + 0.08 * math.cos(z * 0.9 - x * 0.2)
    parts = [(terrain(240, 240, 60, h, lambda x, z, y: (0.10, 0.36 + 0.3 * y, 0.62 + 0.2 * y)), {})]
    rs = random.Random(3)
    isl = None
    for x, z in ((-40, -60), (30, -70), (70, -40)):
        q = M(rock(8, (0.36, 0.5, 0.32), rs.randint(1, 99), 0.25, 10, 8), T(x, -3, z), S(1, 0.5, 1))
        isl = q if isl is None else isl + q
    parts.append((isl, {}))
    env = lambda sc: _sky(sc, (0.30, 0.55, 0.88), (0.92, 0.92, 0.95), (-0.5, -0.8, -0.4), (1.15, 1.05, 0.92),
                          (0.5, 0.62, 0.82), (0.12, 0.25, 0.35), (0.82, 0.88, 0.95), 0.006)
    return parts, env, dict(dark=False, water=True)


def w_ciudad():
    rs = random.Random(4)
    parts = [(box((200, 0.2, 200), (0.30, 0.30, 0.33), (0, -0.1, 0)), {}),
             (box((200, 0.02, 3.0), (0.85, 0.82, 0.6), (0, 0.01, 6)), {})]
    b = win = None
    for x, z in _scatter(rs, 30, 16, 55):
        w, h = rs.uniform(4, 8), rs.uniform(10, 30)
        q = box((w, h, w), (rs.uniform(0.35, 0.6),) * 2 + (rs.uniform(0.45, 0.7),), (x, h / 2, z))
        b = q if b is None else b + q
        for y in np.arange(2, h - 1, 2.2):
            ww = box((w * 0.8, 0.6, 0.05), (1.0, 0.82, 0.5), (x, y, z + w / 2 + 0.03))
            win = ww if win is None else win + ww
    parts += [(b, {}), (win, dict(emissive=0.9, cast=False))]
    env = lambda sc: _sky(sc, (0.16, 0.22, 0.45), (0.98, 0.58, 0.40), (-0.7, -0.45, -0.5), (1.1, 0.78, 0.55),
                          (0.4, 0.42, 0.6), (0.25, 0.22, 0.25), (0.55, 0.45, 0.55), 0.008)
    return parts, env, dict(dark=False)


def w_nieve():
    parts = [(hills(11, 220, 44, (0.92, 0.94, 0.98), 10, 1.6), {})]
    rs = random.Random(8)
    mt = None
    for x, z in ((-45, -60), (-10, -75), (35, -65), (65, -45)):
        q = M(model("mountain", (0.62, 0.66, 0.74))[0][0][0], T(x, 0, z), S(rs.uniform(40, 60)))
        mt = q if mt is None else mt + q
    parts.append((mt, {}))
    env = lambda sc: _sky(sc, (0.45, 0.62, 0.85), (0.92, 0.95, 1.0), (-0.5, -0.7, -0.5), (1.1, 1.08, 1.05),
                          (0.65, 0.72, 0.85), (0.6, 0.62, 0.7), (0.88, 0.92, 0.97), 0.007)
    return parts, env, dict(dark=False)


def w_noche():
    rs = random.Random(12)
    parts = [(hills(13, 220, 44, (0.20, 0.28, 0.24), 12), {})]
    tr = None
    for x, z in _scatter(rs, 14, 14, 40):
        q = M(model("tree", (0.12, 0.22, 0.16))[0][0][0], T(x, 0, z), S(rs.uniform(3.5, 5.5)))
        tr = q if tr is None else tr + q
    parts.append((tr, {}))
    moon = M(sphere(5, (0.95, 0.95, 0.88), 16, 10), T(-30, 45, -90))
    st = None
    for _ in range(120):
        q = M(sphere(0.2, (1, 1, 1), 4, 3), T(rs.uniform(-120, 120), rs.uniform(25, 90), rs.uniform(-110, -90)))
        st = q if st is None else st + q
    parts.append((moon + st, dict(emissive=1.0, cast=False)))
    def env(sc):
        _sky(sc, (0.02, 0.04, 0.12), (0.10, 0.12, 0.26), (0.3, -0.8, 0.6), (0.45, 0.52, 0.75),
             (0.18, 0.22, 0.38), (0.06, 0.06, 0.08), (0.06, 0.08, 0.16), 0.012)
        sc.points = []
    return parts, env, dict(dark=True)


def w_cueva():
    rs = random.Random(14)
    parts = [(box((80, 0.2, 80), (0.36, 0.30, 0.26), (0, -0.1, 0)), {})]
    rk = None
    for k in range(12):
        a = -0.15 - k * (math.pi + 0.3) / 11
        r = rs.uniform(15, 18)
        q = M(rock(rs.uniform(5.5, 7.5), (0.34, 0.29, 0.26), k + 3, 0.28, 9, 6), T(r * math.cos(a), rs.uniform(3, 5), r * math.sin(a)), S(1, 1.4, 1))
        rk = q if rk is None else rk + q
    def ch(x, z):
        return 10 + 1.5 * math.sin(x * 0.3) * math.cos(z * 0.25)
    roof = terrain(60, 60, 12, ch, lambda x, z, y: (0.20, 0.17, 0.16))
    parts.append((rk + roof, dict(cast=False)))
    def env(sc):
        _sky(sc, (0.04, 0.03, 0.03), (0.10, 0.07, 0.05), (0.2, -1, -0.2), (0.35, 0.3, 0.28),
             (0.22, 0.18, 0.16), (0.12, 0.09, 0.07), (0.07, 0.05, 0.04), 0.02)
        sc.points = [((-4, 3, 4), (1.0, 0.62, 0.3), 12, 7.0), ((5, 3.5, 2), (1.0, 0.7, 0.35), 9, 7.0)]
    return parts, env, dict(dark=True)


def w_fondo():
    """Fondo marino: arena, rocas, corales y algas con el agua azul alrededor."""
    rs = random.Random(21)
    def h(x, z):
        r = math.hypot(x, z)
        return 0.16 * math.sin(x * 0.7 + 0.5 * math.sin(z * 0.4)) * math.cos(z * 0.5) + max(0, r - 24) * 0.10 * (1 + math.sin(x * 0.2))
    parts = [(terrain(160, 160, 60, h, lambda x, z, y: (0.72 + 0.1 * y, 0.68 + 0.1 * y, 0.50 + 0.08 * y)), {})]
    rk = None
    for k, (x, z) in enumerate(_scatter(rs, 16, 9, 26)):
        q = M(rock(rs.uniform(0.6, 2.0), (0.34, 0.42, 0.44), k + 2, 0.28, 9, 6), T(x, 0.1, z))
        rk = q if rk is None else rk + q
    cols = ((0.98, 0.42, 0.42), (0.98, 0.62, 0.25), (0.75, 0.42, 0.85), (0.95, 0.55, 0.72))
    for k, (x, z) in enumerate(_scatter(rs, 14, 6.5, 16)):
        rk += M(m_coral(cols[k % 4])[0][0], T(x, 0, z), RY(k * 1.7), S(rs.uniform(0.45, 0.85)))
    for k, (x, z) in enumerate(_scatter(rs, 18, 7, 18)):
        L = rs.uniform(2.0, 4.5)
        rk += M(tube(bezier((0, 0, 0), (0.5, L * 0.5, 0.2), (-0.3, L, 0.1), 7), np.linspace(0.13, 0.03, 7), (0.16, 0.50, 0.34), 5), T(x, 0, z), RY(k * 0.9))
    parts.append((rk, {}))
    bb = None
    for _ in range(60):
        x, z = rs.uniform(-12, 12), rs.uniform(-16, 1)
        q = M(sphere(rs.uniform(0.03, 0.09), (0.85, 0.97, 1.0), 6, 5), T(x, rs.uniform(0.5, 9), z))
        bb = q if bb is None else bb + q
    parts.append((bb, dict(emissive=0.6, alpha=0.5, cast=False)))
    env = lambda sc: _sky(sc, (0.20, 0.66, 0.84), (0.03, 0.26, 0.48), (-0.25, -1.0, -0.35), (0.95, 1.10, 1.05),
                          (0.42, 0.68, 0.82), (0.22, 0.34, 0.38), (0.06, 0.38, 0.58), 0.034)
    return parts, env, dict(dark=False, nolight=True)


def w_playa():
    """Playa: arena delante y el mar detrás."""
    def h(x, z):
        return 0.10 * math.sin(x * 0.5) * math.cos(z * 0.6) + (-0.06 * (abs(z + 6)) if z < -6 else 0.0)
    rs = random.Random(17)
    parts = [(terrain(160, 120, 60, h, lambda x, z, y: (0.92, 0.80, 0.56) if z > -7 else (0.74, 0.64, 0.46)), {})]
    parts.append((box((400, 0.1, 200), (0.10, 0.52, 0.68), (0, -0.28, -108)), {}))
    parts.append((box((400, 0.06, 0.5), (0.97, 0.99, 1.0), (0, -0.18, -8.4)) + box((400, 0.06, 0.25), (0.90, 0.97, 1.0), (0, -0.2, -11.5)), dict(emissive=0.3, cast=False)))
    rk = None
    for k, (x, z) in enumerate(((-9, -7), (-12, -10), (11, -9), (14, -6), (-16, -4))):
        q = M(rock(rs.uniform(1.2, 2.6), (0.62, 0.52, 0.42), k + 5, 0.28, 10, 7), T(x, 0, z))
        rk = q if rk is None else rk + q
    for x, z in ((-50, -90), (10, -110), (60, -95)):
        rk += M(rock(16, (0.66, 0.56, 0.48), int(abs(x)) + 1, 0.3, 12, 8), T(x, -3, z), S(1.6, 0.8, 1))
    parts.append((rk, {}))
    env = lambda sc: _sky(sc, (0.26, 0.60, 0.92), (0.98, 0.93, 0.82), (-0.5, -0.85, -0.45), (1.18, 1.08, 0.92),
                          (0.52, 0.64, 0.80), (0.46, 0.40, 0.28), (0.86, 0.91, 0.95), 0.004)
    return parts, env, dict(dark=False)


WORLDS = dict(fondo=w_fondo, playa=w_playa, campo=w_campo, desierto=w_desierto, museo=w_museo, lab=w_lab, espacio=w_espacio, mar=w_mar,
              ciudad=w_ciudad, nieve=w_nieve, noche=w_noche, cueva=w_cueva)
_WC = {}


def world(name):
    if name not in WORLDS:
        raise KeyError(f"mundo desconocido: {name}")
    if name not in _WC:
        parts, env, info = WORLDS[name]()
        _WC[name] = ([(p, kw) for p, kw in parts if p is not None], env, info)
    return _WC[name]


def w_garaje():
    """Garaje-taller de Nico: suelo de cemento, banco de trabajo, panel de herramientas y la puerta abierta al patio."""
    rs = random.Random(21)
    parts = [(box((40, 0.2, 40), (0.40, 0.40, 0.40), (0, -0.1, 0)), {}),
             (box((14, 6, 0.3), (0.46, 0.40, 0.33), (0, 3, -4.5)), {}),
             (box((0.3, 6, 12), (0.42, 0.37, 0.31), (-6, 3, 1.5)), {})]
    m = box((3.6, 0.12, 1.0), (0.55, 0.38, 0.22), (-2.6, 1.0, -3.7))
    for x in (-4.2, -1.0):
        m += box((0.1, 1.0, 0.9), (0.40, 0.28, 0.18), (x, 0.5, -3.7))
    m += box((3.4, 2.0, 0.06), (0.72, 0.60, 0.42), (-2.6, 2.4, -4.3))
    for k in range(14):
        x = -4.0 + (k % 7) * 0.45; y = 1.8 + (k // 7) * 0.8
        col = rs.choice([(0.8, 0.2, 0.2), (0.2, 0.3, 0.7), (0.3, 0.3, 0.32), (0.9, 0.7, 0.2)])
        m += box((0.08, rs.uniform(0.35, 0.6), 0.05), col, (x, y, -4.25))
    for k in range(3):
        m += box((2.6, 0.06, 0.5), (0.60, 0.46, 0.30), (2.6, 1.4 + k * 0.9, -4.2))
        for j in range(4):
            m += box((0.4, 0.35, 0.35), rs.choice([(0.7, 0.55, 0.35), (0.85, 0.85, 0.82), (0.3, 0.45, 0.6)]), (1.6 + j * 0.65, 1.62 + k * 0.9, -4.15))
    m += M(cylinder(0.35, 0.9, (0.25, 0.45, 0.65), 14), T(4.2, 0, -3.2))
    m += M(cylinder(0.25, 0.6, (0.75, 0.2, 0.15), 12), T(3.4, 0, -3.6))
    parts.append((m, {}))
    door = box((0.1, 4.2, 4.6), (1.0, 0.97, 0.9), (6.2, 2.1, 0.5))
    lamp = box((1.4, 0.08, 0.3), (1.0, 0.95, 0.85), (0, 5.6, -1))
    parts.append((door + lamp, dict(emissive=1.0, cast=False)))
    def env(sc):
        _sky(sc, (0.16, 0.16, 0.19), (0.26, 0.24, 0.22), (-0.7, -0.6, -0.2), (0.75, 0.68, 0.58),
             (0.30, 0.30, 0.34), (0.18, 0.16, 0.14), (0.20, 0.19, 0.18), 0.02)
        sc.points = [((0, 4.5, 1.0), (1.0, 0.9, 0.75), 5, 7.0), ((5.5, 2.0, 0.5), (1.0, 0.95, 0.85), 3, 6.0)]
    return parts, env, dict(dark=False)


def w_patio():
    """Patio trasero: césped, tapia de ladrillo, la casa y el huerto de Paco."""
    rs = random.Random(22)
    parts = [(box((60, 0.2, 60), (0.40, 0.58, 0.30), (0, -0.1, 0)), {})]
    m = box((30, 2.2, 0.4), (0.70, 0.36, 0.26), (0, 1.1, -7))
    m += box((0.4, 2.2, 20), (0.70, 0.36, 0.26), (-9, 1.1, 2))
    m += box((14, 7, 0.4), (0.92, 0.88, 0.78), (2, 3.5, -9)) + wedge(15, 2.5, 6, (0.72, 0.28, 0.2)).transformed(chain(T(2, 7, -10)))
    for x in (-1, 3, 6):
        m += box((1.4, 1.4, 0.1), (0.35, 0.55, 0.75), (x, 4.0, -8.75))
    m += box((1.2, 2.3, 0.1), (0.45, 0.30, 0.2), (-3.5, 1.15, -8.75))
    for k in range(5):
        m += box((5.0, 0.25, 0.6), (0.42, 0.30, 0.20), (-5.2, 0.12, -1.0 - k * 1.1))
        for j in range(7):
            m += M(sphere(0.22, (0.30, 0.62, 0.26), 6, 4), T(-7.4 + j * 0.72, 0.38, -1.0 - k * 1.1), S(1, 0.8, 1))
    tr = M(model("tree")[0][0][0], T(7, 0, -5), S(5.5)) + M(model("tree")[0][0][0], T(-12, 0, -12), S(6))
    parts += [(m, {}), (tr, {})]
    env = lambda sc: _sky(sc, (0.36, 0.58, 0.88), (0.98, 0.88, 0.74), (-0.5, -0.9, -0.45), (1.15, 1.02, 0.85),
                          (0.50, 0.60, 0.78), (0.40, 0.33, 0.24), (0.80, 0.84, 0.90), 0.006)
    return parts, env, dict(dark=False)


def w_club():
    """Campo del club de cohetería: llanura, casetas, valla de seguridad, banderines y conos."""
    rs = random.Random(23)
    parts = [(hills(17, 220, 44, (0.55, 0.62, 0.34), 30), {})]
    m = None
    for x, z, c in ((-12, -10, (0.9, 0.9, 0.88)), (-7, -13, (0.85, 0.35, 0.25)), (10, -12, (0.3, 0.45, 0.7))):
        q = box((4, 2.6, 3), c, (x, 1.3, z)) + wedge(4.6, 1.0, 3.4, (0.4, 0.4, 0.42)).transformed(chain(T(x, 2.6, z)))
        m = q if m is None else m + q
    for k in range(-14, 15, 2):
        m += M(cylinder(0.05, 1.1, (0.8, 0.8, 0.82), 6), T(k, 0, 7)) + box((2.0, 0.06, 0.04), (0.95, 0.5, 0.1), (k + 1, 0.9, 7))
    for k in range(10):
        a = k * 0.63
        m += M(cylinder(0.18, 0.45, (1.0, 0.45, 0.1), 10, r2=0.02), T(5 * math.cos(a), 0, 5 * math.sin(a) - 1))
    flags = None
    for k in range(16):
        x = -14 + k * 1.8
        q = poly_flat([(x, 4.2, -9), (x + 0.8, 4.2, -9), (x + 0.4, 3.5, -9)], [(0.9, 0.2, 0.2), (0.95, 0.8, 0.2), (0.2, 0.5, 0.9)][k % 3])
        flags = q if flags is None else flags + q
    m += box((30, 0.03, 0.03), (0.3, 0.3, 0.3), (0, 4.2, -9))
    for x in (-14, 15):
        m += M(cylinder(0.08, 4.3, (0.6, 0.6, 0.62), 6), T(x, 0, -9))
    parts += [(m, {}), (flags, dict(cast=False))]
    env = lambda sc: _sky(sc, (0.30, 0.55, 0.90), (0.95, 0.90, 0.80), (-0.4, -0.85, -0.5), (1.15, 1.05, 0.9),
                          (0.52, 0.62, 0.80), (0.42, 0.36, 0.26), (0.82, 0.86, 0.92), 0.004)
    return parts, env, dict(dark=False)


WORLDS.update(garaje=w_garaje, patio=w_patio, club=w_club)
