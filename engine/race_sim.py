"""Physics for the colour marble race (8 balls, obstacle course). Pure numpy, deterministic per seed."""
import math
import numpy as np

W = 1080
BR = 25.0
G = 1000.0
SUB = 10
FPS = 30
FINISH_Y = 5750.0
N = 8

COLORS = [  # (rgb, es, en)
    ((255, 69, 58), "ROJO", "RED"),
    ((10, 132, 255), "AZUL", "BLUE"),
    ((48, 209, 88), "VERDE", "GREEN"),
    ((255, 214, 10), "AMARILLO", "YELLOW"),
    ((191, 90, 242), "MORADO", "PURPLE"),
    ((255, 149, 0), "NARANJA", "ORANGE"),
    ((255, 105, 180), "ROSA", "PINK"),
    ((240, 240, 240), "BLANCO", "WHITE"),
]


def ramps(y, n, first_right=True, drop=175, gap=150):
    segs, pegs = [], []
    for k in range(n):
        right = (k % 2 == 0) == first_right
        if right:   # high on the left, gap on the right
            segs.append((22 + 0 if k else 150, y, 1058 - gap, y + drop))
        else:
            segs.append((1058 if k else 930, y, 22 + gap, y + drop))
        y += drop + 150
    return segs, pegs, y


COURSE_SEED = None   # None = the original fixed course (race 01)


def _plinko(y, rows, sp, r, rng=None):
    pegs = []
    for row in range(rows):
        off = sp / 2 if row % 2 else 0
        x = 100 + off
        while x < 1000:
            pegs.append((x, y, r))
            x += sp
        y += sp * 0.88
    return pegs, y


def _funnel(y, gap):
    a, b = 540 - gap / 2, 540 + gap / 2
    return [(22, y, a, y + 230), (1058, y, b, y + 230)], y + 340


def _spinners(y, n, rng):
    spin, pegs = [], []
    for k in range(n):
        x = 300 if k % 2 == 0 else 780
        x += rng.uniform(-40, 40)
        w = rng.uniform(1.6, 2.8) * (1 if k % 2 == 0 else -1)
        spin.append(((x, y + k * 215), rng.uniform(130, 165), rng.uniform(0, 3), w))
        pegs.append((1080 - x + rng.uniform(-50, 50), y + k * 215 + 100, 14))
    return spin, pegs, y + n * 215 + 60


def _bumpers(y, rng):
    pegs = []
    for row in range(4):
        n = 3 if row % 2 == 0 else 2
        xs = np.linspace(230, 850, n) if n == 3 else [380, 700]
        for x in xs:
            pegs.append((x + rng.uniform(-40, 40), y + row * 210, rng.uniform(38, 55)))
    return pegs, y + 4 * 210 + 40


def _bottleneck(y, gap):
    a, b = 540 - gap / 2, 540 + gap / 2
    return [(22, y, a, y + 270), (1058, y, b, y + 270), (a, y + 270, a, y + 330), (b, y + 330, b, y + 270)], y + 450


def course():
    if COURSE_SEED is None:
        return _course_v1()
    rng = np.random.default_rng(COURSE_SEED)
    segs, pegs, spin = [], [], []
    p, y = _plinko(420, int(rng.integers(8, 11)), float(rng.choice([110, 120, 130])), 10)
    pegs += p
    s, y = _funnel(y + 60, float(rng.uniform(120, 160)))
    segs += s
    blocks = ["ramps", "spinners", "bumpers", "plinko", "bottleneck"]
    order = list(rng.permutation(blocks))
    if order[0] == "bottleneck":
        order[0], order[1] = order[1], order[0]
    extra = rng.choice(["ramps", "spinners", "bumpers"])
    order.insert(int(rng.integers(2, 5)), extra)
    for blk in order:
        if blk == "ramps":
            s, p, y = ramps(y + 60, int(rng.integers(3, 5)), first_right=bool(rng.integers(0, 2)))
            segs += s; pegs += p
        elif blk == "spinners":
            sp, p, y = _spinners(y + 80, int(rng.integers(3, 6)), rng)
            spin += sp; pegs += p
        elif blk == "bumpers":
            p, y = _bumpers(y + 120, rng)
            pegs += p
            s, y = _funnel(y, float(rng.uniform(140, 180)))
            segs += s
        elif blk == "plinko":
            p, y = _plinko(y + 80, int(rng.integers(6, 9)), float(rng.choice([130, 140])), 12)
            pegs += p
            s, y = _funnel(y + 40, float(rng.uniform(130, 170)))
            segs += s
        elif blk == "bottleneck":
            s, y = _bottleneck(y + 40, float(rng.uniform(70, 95)))
            segs += s
    s, p, y = ramps(y + 60, 2, first_right=bool(rng.integers(0, 2)))
    segs += s; pegs += p
    global FINISH_Y
    FINISH_Y = y + 40
    segs += [(22, FINISH_Y + 200, 540, FINISH_Y + 330), (1058, FINISH_Y + 200, 540, FINISH_Y + 330)]
    segs += [(22, -400, 22, FINISH_Y + 400), (1058, -400, 1058, FINISH_Y + 400)]
    return segs, pegs, spin


def _course_v1():
    segs, pegs, spin = [], [], []
    y = 420
    # plinko A
    row = 0
    while y < 1400:
        off = 60 if row % 2 else 0
        x = 100 + off
        while x < 1000:
            pegs.append((x, y, 10))
            x += 120
        y += 105
        row += 1
    # funnel 1
    segs += [(22, 1480, 470, 1710), (1058, 1480, 610, 1710)]
    s2, p2, y = ramps(1830, 4)
    segs += s2; pegs += p2
    # spinners zone
    y += 80
    for k, (x, a0, w) in enumerate([(300, 0.3, 1.9), (780, 1.2, -1.7), (360, 0.0, 2.2), (800, 0.8, -2.4), (420, 0.5, 1.8)]):
        spin.append(((x, y + k * 215), 150, a0, w))
        pegs.append((1080 - x + (40 if k % 2 else -40), y + k * 215 + 100, 14))
    y += 5 * 215 + 60
    # bottleneck funnel
    segs += [(22, y, 495, y + 270), (1058, y, 585, y + 270), (495, y + 270, 495, y + 330), (585, y + 270, 585, y + 330)]
    y += 450
    # plinko B (bouncy)
    row = 0
    y0 = y
    while y < y0 + 950:
        off = 70 if row % 2 else 0
        x = 110 + off
        while x < 1000:
            pegs.append((x, y, 12))
            x += 140
        y += 125
        row += 1
    s3, p3, y = ramps(y + 60, 2, first_right=False)
    segs += s3; pegs += p3
    global FINISH_Y
    FINISH_Y = y + 40
    segs += [(22, FINISH_Y + 200, 540, FINISH_Y + 330), (1058, FINISH_Y + 200, 540, FINISH_Y + 330)]
    segs += [(22, -400, 22, FINISH_Y + 400), (1058, -400, 1058, FINISH_Y + 400)]
    return segs, pegs, spin


def spinner_seg(sp, t):
    (cx, cy), L, a0, w = sp
    a = a0 + w * t
    dx, dy = math.cos(a) * L, math.sin(a) * L
    return cx - dx, cy - dy, cx + dx, cy + dy, w


def collide_segments(p, v, sx1, sy1, sx2, sy2, e, mu, rot=None):
    """p,v: (N,2). segments arrays (M,). rot: optional (cx,cy,w) arrays for moving bars."""
    ax, ay = sx1[None, :], sy1[None, :]
    bx, by = sx2[None, :], sy2[None, :]
    px, py = p[:, 0:1], p[:, 1:2]
    abx, aby = bx - ax, by - ay
    L2 = abx * abx + aby * aby + 1e-9
    tt = np.clip(((px - ax) * abx + (py - ay) * aby) / L2, 0, 1)
    qx, qy = ax + tt * abx, ay + tt * aby
    dx, dy = px - qx, py - qy
    d = np.sqrt(dx * dx + dy * dy) + 1e-9
    hit = d < BR
    events = []
    if not hit.any():
        return events
    for i, j in zip(*np.where(hit)):
        nx, ny = dx[i, j] / d[i, j], dy[i, j] / d[i, j]
        p[i, 0] = qx[i, j] + nx * BR
        p[i, 1] = qy[i, j] + ny * BR
        sv = np.zeros(2)
        if rot is not None:
            cx, cy, w = rot[0][j], rot[1][j], rot[2][j]
            rx, ry = qx[i, j] - cx, qy[i, j] - cy
            sv = np.array([-w * ry, w * rx])
        rv = v[i] - sv
        vn = rv[0] * nx + rv[1] * ny
        if vn < 0:
            n = np.array([nx, ny])
            vt = rv - vn * n
            rv = vt * (1 - mu) - e * vn * n
            v[i] = rv + sv
            if -vn > 120:
                events.append((i, -vn))
    return events


def simulate(seed, tmax=60.0):
    rng = np.random.default_rng(seed)
    segs, pegs, spin = course()
    S = np.array(segs, float)
    P = np.array(pegs, float)
    order = rng.permutation(N)
    p = np.array([[120 + 120 * k + rng.uniform(-6, 6), 160.0] for k in range(N)])[np.argsort(order)]
    v = np.zeros((N, 2))
    v[:, 0] = rng.uniform(-30, 30, N)
    dt = 1.0 / (FPS * SUB)
    frames, events, finish = [], [], {}
    for fi in range(int(tmax * FPS)):
        t = fi / FPS
        for s in range(SUB):
            ts = t + s * dt
            v[:, 1] += G * dt
            sp = np.linalg.norm(v, axis=1)
            k = sp > 1700
            v[k] *= (1700 / sp[k])[:, None]
            p += v * dt
            # static segments
            for i, f in collide_segments(p, v, S[:, 0], S[:, 1], S[:, 2], S[:, 3], 0.35, 0.004):
                events.append((ts, i, f, "seg"))
            # spinners
            ss = np.array([spinner_seg(x, ts) for x in spin])
            rot = (np.array([x[0][0] for x in spin]), np.array([x[0][1] for x in spin]), ss[:, 4])
            for i, f in collide_segments(p, v, ss[:, 0], ss[:, 1], ss[:, 2], ss[:, 3], 0.5, 0.0, rot):
                events.append((ts, i, f, "spin"))
            # pegs
            d = p[:, None, :] - P[None, :, :2]
            dist = np.linalg.norm(d, axis=2)
            lim = np.broadcast_to(BR + P[None, :, 2], dist.shape)
            for i, j in zip(*np.where(dist < lim)):
                n = d[i, j] / max(dist[i, j], 1e-6)
                p[i] = P[j, :2] + n * lim[i, j]
                vn = v[i] @ n
                if vn < 0:
                    v[i] -= (1 + 0.55) * vn * n
                    v[i, 0] += rng.normal(0, 8)
                    if -vn > 120:
                        events.append((ts, i, -vn, "peg"))
            # ball-ball
            for i in range(N):
                for j in range(i + 1, N):
                    dd = p[j] - p[i]
                    dl = math.hypot(*dd)
                    if 1e-6 < dl < 2 * BR:
                        n = dd / dl
                        ov = (2 * BR - dl) / 2
                        p[i] -= n * ov
                        p[j] += n * ov
                        vn = (v[j] - v[i]) @ n
                        if vn < 0:
                            imp = -(1 + 0.8) * vn / 2 * n
                            v[i] -= imp
                            v[j] += imp
                            if -vn > 150:
                                events.append((ts, i, -vn, "ball"))
            for i in range(N):
                if i not in finish and p[i, 1] > FINISH_Y:
                    finish[i] = ts
        frames.append(p.copy())
        if len(finish) == N and t > max(finish.values()) + 1.0:
            break
    return dict(frames=np.array(frames), events=events, finish=finish, order=sorted(finish, key=finish.get))


def stats(r):
    fr = r["frames"]
    leaders = [int(np.argmax(f[:, 1])) for f in fr]
    changes = sum(1 for a, b in zip(leaders, leaders[1:]) if a != b)
    fin = sorted(r["finish"].values())
    margin = fin[1] - fin[0] if len(fin) > 1 else 99
    distinct = len(set(leaders[len(leaders) // 4:]))
    return dict(t_win=round(fin[0], 2) if fin else None, n_fin=len(fin), changes=changes,
                margin=round(margin, 2), distinct_leaders=distinct, winner=r["order"][0] if r["order"] else None)


if __name__ == "__main__":
    import sys, time
    for seed in range(int(sys.argv[1]), int(sys.argv[2])):
        t0 = time.time()
        r = simulate(seed)
        print(seed, stats(r), f"{time.time() - t0:.1f}s", flush=True)
