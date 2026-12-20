"""Satisfying "ball multiplies when crushed" video.

usage:
  python3 engine/multiball.py OUT_DIR search          # try seeds, print timings
  python3 engine/multiball.py OUT_DIR sim SEED        # simulate -> sim.npz + audio.mp3
  python3 engine/multiball.py OUT_DIR stills LANG     # contact sheet
  python3 engine/multiball.py OUT_DIR render LANG     # scene mp4s + final + ffprobe check
"""
import json, math, os, subprocess, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import themes

W, H, FPS = 1080, 1920, 30
CX, CY, RAD = 540.0, 905.0, 440.0
BR = 11.0
G = 1500.0
SUB = 8
OMEGA = 1.5                  # crusher rotation, rad/s
SPAN = math.radians(44)      # crusher arc width
SPIKE = 40.0                 # crusher depth into the ring
CAP = 1000
COOL = 0.4
TOUCH = 1.5   # px de margen para contar un toque con el obstáculo
KICK = 760.0
FINALE = 7.0
NCRUSH = 1
HUE0 = 0.55
DEEP = 10.0
VMAX = 1500.0                 # seconds after the ring breaks

TEXT = {
    "es": dict(title="¿HASTA CUÁNTAS LLEGARÁ?", sub="CADA VEZ QUE LA APLASTA, SE MULTIPLICA", unit="BOLAS",
               end1="¿LO VES OTRA VEZ?", end2="SÍGUENOS · TÚ DECIDES", name="MULTIPLICA_01_es.mp4",
               leg1="SE DUPLICA AL TOCAR", leg2="RECARGANDO"),
    "en": dict(title="HOW MANY WILL IT REACH?", sub="EVERY TIME IT GETS CRUSHED, IT MULTIPLIES", unit="BALLS",
               end1="WATCH IT AGAIN?", end2="FOLLOW · YOU DECIDE", name="MULTIPLY_01_en.mp4",
               leg1="SPLITS ON TOUCH", leg2="RECHARGING"),
}


# ---- arenas: same "touch it and it multiplies" rule, different stage each video
#   ring  : circle + rotating spiked arc(s) on the wall (videos s01-s02)
#   poly  : the whole container is a rotating polygon (5/6/8 sides); 1-2 of its sides carry spikes
#   blade : plain circle + 1-2 saw blades spinning through the centre
#   pegs  : plain circle + 3-6 round pegs orbiting inside (optionally one fixed peg in the centre)
#   pincers: 1-2 pairs of toothed jaws hinged at the centre that open and close while turning
#   pistons: 2-4 pistons that punch in from the wall and pull back
#   hole  : black hole in the centre: gravity pulls to the centre (with a swirl), touching the horizon splits the ball
#   reloj : circle + spiral channel along the wall + 1-2 rotating clock hands that sweep the balls up the channel;
#           only the balls that come out of the tube at the end of the channel double (rainbow by birth order)
#   molino: windmill of 2-4 sails turning in the centre that flings the balls; a ball that falls into the blue portal
#           comes out of the orange portal doubled (and both change colour)
ARENAS = ["ring", "poly", "blade", "pegs", "pincers", "pistons", "hole", "reloj", "molino"]
RAINBOW = ("reloj", "molino")   # escenarios de «un solo punto que multiplica»: color por pasadas, sin bolas grises
ARENA = "ring"
NSIDES = 6
SPIKED = 1
POLY_RC = 450.0              # polygon circumradius
NBLADE = 1
LB = RAD - 70                # blade half length
TB = 13.0                    # blade half thickness
NPEG = 4
PRING = 0.55                 # peg orbit radius (fraction of RAD)
PEGR = 28.0
CPEG = 0                     # 1 = extra fixed peg in the centre
NPINZ = 1                    # pincers (pairs of jaws)
PER = 2.0                    # open/close (pincers) or punch (pistons) period, s
AMAX = math.radians(60)      # pincers: max opening angle
AMIN = math.radians(3)
LJ = RAD - 75                # jaw length
TJ = 14.0                    # jaw half thickness
NPIST = 3
PD = 0.55 * RAD              # piston stroke
TP = 26.0                    # piston half thickness
PFR = 0.4                    # fraction of the period the piston is out
HR = 62.0                    # black hole: event horizon radius
GH = 1250.0                  # black hole: pull towards the centre (px/s^2)
SWIRL = 0.32                 # black hole: swirl (target tangential speed = SWIRL * 600 px/s; sign = direction)
GATE_A = math.radians(70)    # reloj: angle where the channel ends (tube), measured like atan2 on screen (y down)
HOOK_A = math.radians(112)   # reloj: tip of the hook that curls the channel inwards at the bottom left
HOOK_R = 0.5                 # reloj: radius of the hook tip (fraction of RAD)
NHAND = 1                    # reloj: clock hands
HAND_T = 10.0                # reloj: hand half thickness
WT = 3.0                     # reloj: wall half thickness
HSTEP = 0.11                 # reloj: salto de tono cada vez que una bola pasa por el tubo
NBH = 36                     # tonos (cubos de color) de las bolas
NSAIL = 4                    # molino: aspas
SAIL_L = 0.85                # molino: largo del aspa (fracción de RAD)
SAIL_T = 11.0                # molino: medio grosor del aspa
PORT_R = 40.0                # molino: radio de los portales
PORT_A = math.radians(150)   # molino: portal azul (entrada), ángulo en pantalla
PORT_B = math.radians(-35)   # molino: portal naranja (salida)
PORT_F = 0.72                # molino: distancia de los portales al centro (fracción de RAD)

SUBS = {   # default subtitle per arena (override with MB_SUB_ES / MB_SUB_EN)
    "ring": ("CADA VEZ QUE LA APLASTA, SE MULTIPLICA", "EVERY TIME IT GETS CRUSHED, IT MULTIPLIES"),
    "poly": ("SI TOCA LOS PINCHOS, SE MULTIPLICA", "IF IT TOUCHES THE SPIKES, IT MULTIPLIES"),
    "blade": ("SI TOCA LA SIERRA, SE MULTIPLICA", "IF IT TOUCHES THE SAW, IT MULTIPLIES"),
    "pegs": ("SI TOCA UN PIVOTE, SE MULTIPLICA", "IF IT HITS A PEG, IT MULTIPLIES"),
    "pincers": ("SI LA PILLAN LAS PINZAS, SE MULTIPLICA", "IF THE PINCERS CATCH IT, IT MULTIPLIES"),
    "pistons": ("SI LA GOLPEA UN PISTÓN, SE MULTIPLICA", "IF A PISTON HITS IT, IT MULTIPLIES"),
    "hole": ("SI TOCA EL AGUJERO NEGRO, SE MULTIPLICA", "IF IT TOUCHES THE BLACK HOLE, IT MULTIPLIES"),
    "reloj": ("SI SALE DEL TUBO, SE DUPLICA Y CAMBIA DE COLOR", "OUT OF THE TUBE: IT DOUBLES AND CHANGES COLOUR"),
    "molino": ("ENTRA POR EL AZUL, SALE DOBLE POR EL NARANJA", "IN THROUGH BLUE, OUT DOUBLED THROUGH ORANGE"),
}

PARAM_KEYS = ["CAP", "BR", "OMEGA", "SPAN", "COOL", "DEEP", "NCRUSH", "HUE0", "KICK",
              "ARENA", "NSIDES", "SPIKED", "NBLADE", "NPEG", "PRING", "PEGR", "CPEG",
              "NPINZ", "PER", "AMAX", "NPIST", "PD", "HR", "GH", "SWIRL", "GATE_A", "HOOK_A", "HOOK_R", "NHAND",
              "NSAIL", "SAIL_L", "PORT_R", "PORT_A", "PORT_B", "PORT_F"]


def apply_params(pp):
    g = globals()
    for k, v in pp.items():
        if k in PARAM_KEYS:
            g[k] = v


def current_params():
    return {k: globals()[k] for k in PARAM_KEYS}


def crusher_angles(t):
    return [crusher_angle(t) + 2 * math.pi * j / NCRUSH for j in range(NCRUSH)]


def crusher_angle(t):
    return -math.pi / 2 + OMEGA * t


def angdiff(a, b):
    return (a - b + np.pi) % (2 * np.pi) - np.pi


# ======================================================================= arena geometry

def poly_apothem():
    return POLY_RC * math.cos(math.pi / NSIDES)


def poly_angles(t):
    """Outward normal angle of each side (side 0 starts at the top)."""
    return -math.pi / 2 + OMEGA * t + 2 * math.pi * np.arange(NSIDES) / NSIDES


def spiked_sides():
    m = np.zeros(NSIDES, bool)
    m[0] = True
    if SPIKED >= 2 and NSIDES % 2 == 0:
        m[NSIDES // 2] = True
    return m


def poly_area():
    return 0.5 * NSIDES * POLY_RC ** 2 * math.sin(2 * math.pi / NSIDES)


def blade_angles(t):
    return [OMEGA * t + math.pi * j / NBLADE for j in range(NBLADE)]


def peg_centres(t):
    c = [(CX + PRING * RAD * math.cos(OMEGA * t + 2 * math.pi * j / NPEG),
          CY + PRING * RAD * math.sin(OMEGA * t + 2 * math.pi * j / NPEG), PRING * RAD, OMEGA * t + 2 * math.pi * j / NPEG)
         for j in range(NPEG)]
    if CPEG:
        c.append((CX, CY, 0.0, 0.0))
    return c


def _uniq(sp, inw):
    """Merge split candidates from several obstacles: keep the first hit of each ball."""
    if not sp:
        return np.zeros(0, int), np.zeros((0, 2))
    sp = np.concatenate(sp)
    inw = np.concatenate(inw)
    u, first = np.unique(sp, return_index=True)
    return u, inw[first]


def wall_circle(pos, vel, ts, bounces):
    d = pos - (CX, CY)
    dist = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
    lim = RAD - BR
    idx = np.where(dist > lim)[0]
    if not len(idx):
        return
    nrm = d[idx] / dist[idx, None]
    pos[idx] = (CX, CY) + nrm * lim
    vn = np.einsum("ij,ij->i", vel[idx], nrm)
    out = vn > 0
    vel[idx[out]] -= (2.0 * vn[out])[:, None] * nrm[out]
    if len(pos) <= 6:
        for v in vn[out]:
            bounces.append((ts, float(abs(v))))


def step_ring(pos, vel, ts, cool, bounces):
    d = pos - (CX, CY)
    dist = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
    nrm = d / dist[:, None]
    a = np.arctan2(d[:, 1], d[:, 0])
    in_arc = np.zeros(len(a), bool)
    for ca in crusher_angles(ts):
        in_arc |= np.abs(angdiff(a, ca)) < SPAN / 2
    lim = np.where(in_arc, RAD - SPIKE, RAD) - BR
    hit = dist > lim
    if not hit.any():
        return np.zeros(0, int), np.zeros((0, 2))
    idx = np.where(hit)[0]
    pos[idx] = (CX, CY) + nrm[idx] * lim[idx, None]
    vn = np.einsum("ij,ij->i", vel[idx], nrm[idx])
    out = vn > 0
    vel[idx[out]] -= (2.0 * vn[out])[:, None] * nrm[idx[out]]
    if len(pos) <= 6:
        for k in idx[out & ~in_arc[idx]]:
            bounces.append((ts, float(abs(vn[np.where(idx == k)[0][0]]))))
    # crush -> split (the crush zone gets deeper as the pile grows, so the end accelerates)
    reach = TOUCH   # solo las bolas que tocan los pinchos
    zone = np.where(in_arc & (dist > lim - reach) & (cool <= 0))[0]
    sp = np.union1d(idx[in_arc[idx] & (cool[idx] <= 0)], zone)
    return sp, -nrm[sp]


def step_poly(pos, vel, ts, cool, bounces):
    a = poly_angles(ts)
    nv = np.stack([np.cos(a), np.sin(a)], 1)
    spk = spiked_sides()
    d = pos - (CX, CY)
    s = d @ nv.T
    lim = poly_apothem() - BR - np.where(spk, SPIKE, 0.0)
    pen = s - lim
    k = np.argmax(pen, 1)
    p = pen[np.arange(len(pos)), k]
    idx = np.where(p > 0)[0]
    if len(idx):
        nn = nv[k[idx]]
        pos[idx] -= nn * p[idx, None]
        r = pos[idx] - (CX, CY)
        vw = OMEGA * np.stack([-r[:, 1], r[:, 0]], 1)
        vn = np.einsum("ij,ij->i", vel[idx] - vw, nn)
        out = vn > 0
        vel[idx[out]] -= (1.9 * vn[out])[:, None] * nn[out]
        if len(pos) <= 6:
            for v in vn[out & ~spk[k[idx]]]:
                bounces.append((ts, float(abs(v))))
    reach = TOUCH   # solo se duplica la bola que toca de verdad el obstáculo (nada de duplicarse a distancia)
    sides = np.where(spk)[0]
    cand = (pen[:, sides] > -reach) & (cool <= 0)[:, None]
    rows, cols = np.where(cand)
    return _uniq([rows], [-nv[sides[cols]]])


def _round_obstacle(pos, vel, cool, qx, qy, wx, wy, lim, reach, fallback):
    """Push balls out of a round obstacle at (qx, qy) moving at (wx, wy); return split candidates."""
    dv = pos - np.stack([qx, qy], -1) if np.ndim(qx) else pos - (qx, qy)
    dist = np.linalg.norm(dv, axis=1)
    nrm = np.where(dist[:, None] > 1e-3, dv / np.maximum(dist, 1e-6)[:, None], fallback)
    idx = np.where(dist < lim)[0]
    if len(idx):
        base = np.stack([qx, qy], -1)[idx] if np.ndim(qx) else np.array([qx, qy])
        pos[idx] = base + nrm[idx] * lim
        w = np.stack([wx, wy], -1)[idx] if np.ndim(wx) else np.array([wx, wy])
        vn = np.einsum("ij,ij->i", vel[idx] - w, nrm[idx])
        inn = vn < 0
        vel[idx[inn]] -= (1.9 * vn[inn])[:, None] * nrm[idx[inn]]
    cand = np.where((dist < lim + reach) & (cool <= 0))[0]
    return cand, nrm[cand]


def step_blade(pos, vel, ts, cool, bounces):
    wall_circle(pos, vel, ts, bounces)
    reach = TOUCH   # solo se duplica la bola que toca de verdad el obstáculo (nada de duplicarse a distancia)
    sps, inws = [], []
    for phi in blade_angles(ts):
        u = np.array([math.cos(phi), math.sin(phi)])
        perp = np.array([-u[1], u[0]])
        d = pos - (CX, CY)
        p = np.clip(d @ u, -LB, LB)
        qx, qy = CX + p * u[0], CY + p * u[1]
        wx, wy = OMEGA * p * perp[0], OMEGA * p * perp[1]
        c, n = _round_obstacle(pos, vel, cool, qx, qy, wx, wy, TB + BR, reach, perp)
        sps.append(c)
        inws.append(n)
    return _uniq(sps, inws)


def step_pegs(pos, vel, ts, cool, bounces):
    wall_circle(pos, vel, ts, bounces)
    reach = TOUCH   # solo se duplica la bola que toca de verdad el obstáculo (nada de duplicarse a distancia)
    sps, inws = [], []
    for px, py, pr, pa in peg_centres(ts):
        wx, wy = -OMEGA * pr * math.sin(pa), OMEGA * pr * math.cos(pa)
        c, n = _round_obstacle(pos, vel, cool, px, py, wx, wy, PEGR + BR, reach, np.array([0.0, -1.0]))
        sps.append(c)
        inws.append(n)
    return _uniq(sps, inws)


def pincer_arms(t):
    """(angle, angular speed, side) of every jaw. Jaws of a pair sit at base +/- opening/2."""
    ph = 2 * math.pi * t / PER
    a = AMIN + (AMAX - AMIN) * (0.5 - 0.5 * math.cos(ph))
    da = (AMAX - AMIN) * 0.5 * math.sin(ph) * 2 * math.pi / PER
    arms = []
    for j in range(NPINZ):
        base = OMEGA * t + math.pi * j - math.pi / 2
        for sd in (1, -1):
            arms.append((base + sd * a / 2, OMEGA + sd * da / 2, sd))
    return arms


def piston_state(t):
    """(angle, tip radius, radial speed) of every piston: quick punch in, back out, rest."""
    out = []
    for j in range(NPIST):
        ang = OMEGA * t + 2 * math.pi * j / NPIST + math.pi / 2
        ph = (t / PER + j / NPIST) % 1.0
        if ph < PFR:
            ext = math.sin(math.pi * ph / PFR)
            dext = math.cos(math.pi * ph / PFR) * math.pi / (PFR * PER)
        else:
            ext = dext = 0.0
        out.append((ang, RAD + TP + 2 - PD * ext, -PD * dext))
    return out


def _segment(pos, vel, cool, ax, ay, bx, by, wvel, lim, reach, fallback):
    """Capsule obstacle from (ax, ay) to (bx, by); wvel(qx, qy) gives the obstacle speed at the closest points."""
    abx, aby = bx - ax, by - ay
    p = np.clip(((pos[:, 0] - ax) * abx + (pos[:, 1] - ay) * aby) / (abx * abx + aby * aby), 0, 1)
    qx, qy = ax + p * abx, ay + p * aby
    wx, wy = wvel(qx, qy)
    return _round_obstacle(pos, vel, cool, qx, qy, wx, wy, lim, reach, fallback)


def step_pincers(pos, vel, ts, cool, bounces):
    wall_circle(pos, vel, ts, bounces)
    reach = TOUCH   # solo se duplica la bola que toca de verdad el obstáculo (nada de duplicarse a distancia)
    sps, inws = [], []
    for ang, w, sd in pincer_arms(ts):
        u = (math.cos(ang), math.sin(ang))
        wv = lambda qx, qy, w=w: (-w * (qy - CY), w * (qx - CX))
        c, n = _segment(pos, vel, cool, CX, CY, CX + LJ * u[0], CY + LJ * u[1], wv, TJ + BR, reach,
                        np.array([-u[1] * sd, u[0] * sd]))
        sps.append(c)
        inws.append(n)
    return _uniq(sps, inws)


def step_pistons(pos, vel, ts, cool, bounces):
    wall_circle(pos, vel, ts, bounces)
    reach = TOUCH   # solo se duplica la bola que toca de verdad el obstáculo (nada de duplicarse a distancia)
    sps, inws = [], []
    for ang, rt, vr in piston_state(ts):
        u = (math.cos(ang), math.sin(ang))
        wv = lambda qx, qy, u=u, vr=vr: (vr * u[0] - OMEGA * (qy - CY), vr * u[1] + OMEGA * (qx - CX))
        c, n = _segment(pos, vel, cool, CX + rt * u[0], CY + rt * u[1], CX + (RAD + 80) * u[0], CY + (RAD + 80) * u[1],
                        wv, TP + BR, reach, np.array([-u[0], -u[1]]))
        sps.append(c)
        inws.append(n)
    return _uniq(sps, inws)


def step_hole(pos, vel, ts, cool, bounces):
    wall_circle(pos, vel, ts, bounces)
    reach = TOUCH   # solo se duplica la bola que toca de verdad el obstáculo (nada de duplicarse a distancia)
    return _round_obstacle(pos, vel, cool, CX, CY, 0.0, 0.0, HR + BR, reach, np.array([0.0, -1.0]))


# ---------------------------------------------------------------- reloj
def reloj_r0():
    """Radius of the inner wall of the channel (channel = single file of balls)."""
    return RAD - (2 * BR * 1.45 + 2 * WT)


def reloj_hook():
    """Polyline of the hook: from the tip (bottom left, inside) up to the left side where the channel starts."""
    r0 = reloj_r0()
    pts = []
    for k in range(31):
        th = HOOK_A + (math.pi - HOOK_A) * k / 30
        f = ((math.pi - th) / (math.pi - HOOK_A)) ** 1.3
        r = r0 - (r0 - HOOK_R * RAD) * f
        pts.append((CX + r * math.cos(th), CY + r * math.sin(th)))
    return np.array(pts)


def hand_angles(t):
    return [-math.pi / 2 + OMEGA * t + 2 * math.pi * j / NHAND for j in range(NHAND)]


_RL = {}


def step_reloj(pos, vel, ts, cool, bounces):
    wall_circle(pos, vel, ts, bounces)
    n = len(pos)
    flag = _RL.get("flag")
    if flag is None or len(flag) > n:
        flag = np.zeros(n, bool)
    if len(flag) < n:
        flag = np.concatenate([flag, np.zeros(n - len(flag), bool)])
    # clock hands (they reach into the channel and push the balls along it)
    Lh = RAD - BR - 4
    for ang in hand_angles(ts):
        u = (math.cos(ang), math.sin(ang))
        wv = lambda qx, qy: (-OMEGA * (qy - CY), OMEGA * (qx - CX))
        _segment(pos, vel, cool, CX, CY, CX + Lh * u[0], CY + Lh * u[1], wv, HAND_T + BR, 0.0, np.array([-u[1], u[0]]))
    # channel wall: arc of radius r0 from the left side (pi) clockwise to GATE_A, plus the hook
    r0 = reloj_r0()
    d = pos - (CX, CY)
    r = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
    nrm = d / r[:, None]
    th = np.arctan2(d[:, 1], d[:, 0])
    lim = BR + WT
    dd = r - r0
    m = np.where((th <= GATE_A) & (np.abs(dd) < lim))[0]
    if len(m):
        sg = np.where(dd[m] >= 0, 1.0, -1.0)
        pos[m] = (CX, CY) + nrm[m] * (r0 + sg * lim)[:, None]
        vn = np.einsum("ij,ij->i", vel[m], nrm[m]) * sg
        bad = vn < 0
        vel[m[bad]] -= (1.8 * vn[bad] * sg[bad])[:, None] * nrm[m[bad]]
    # rounded end of the wall at the tube
    ex, ey = CX + r0 * math.cos(GATE_A), CY + r0 * math.sin(GATE_A)
    _round_obstacle(pos, vel, cool, ex, ey, 0.0, 0.0, BR + WT + 2, 0.0, np.array([0.0, -1.0]))
    hk = _RL.get("hook")
    if hk is None or _RL.get("hk_key") != (BR, HOOK_A, HOOK_R):
        hk = reloj_hook()
        _RL["hook"], _RL["hk_key"] = hk, (BR, HOOK_A, HOOK_R)
    near = np.where((r < r0 + lim + 2) & (r > HOOK_R * RAD - lim - 2) & (th > HOOK_A - 0.25))[0]
    if len(near):
        A, B = hk[:-1], hk[1:]
        P = pos[near][:, None, :]
        AB = (B - A)[None]
        tt = np.clip(np.einsum("ijk,ijk->ij", P - A[None], AB) / np.einsum("ijk,ijk->ij", AB, AB), 0, 1)
        Q = A[None] + tt[..., None] * AB
        dist = np.linalg.norm(P - Q, axis=2)
        k = np.argmin(dist, 1)
        dm = dist[np.arange(len(near)), k]
        hit = dm < lim
        if hit.any():
            ii = near[hit]
            q = Q[np.arange(len(near)), k][hit]
            nn = (pos[ii] - q) / np.maximum(dm[hit], 1e-6)[:, None]
            pos[ii] = q + nn * lim
            vn = np.einsum("ij,ij->i", vel[ii], nn)
            bad = vn < 0
            vel[ii[bad]] -= (1.8 * vn[bad])[:, None] * nn[bad]
    # tube: a ball that runs down the end of the channel and comes out past GATE_A doubles
    d = pos - (CX, CY)
    r = np.linalg.norm(d, axis=1)
    th = np.arctan2(d[:, 1], d[:, 0])
    flag |= (r > r0 + WT) & (th > GATE_A - 0.6) & (th < GATE_A)
    out = np.where(flag & (th >= GATE_A) & (th < GATE_A + 0.3) & (cool <= 0))[0]
    flag[out] = False
    _RL["flag"] = flag
    inward = -np.stack([np.cos(th[out]), np.sin(th[out])], 1) * 0.8 + np.array([[-0.6, -0.2]])
    inward /= np.linalg.norm(inward, axis=1)[:, None]
    return out, inward


# ---------------------------------------------------------------- molino
def portal_xy(a):
    return CX + PORT_F * RAD * math.cos(a), CY + PORT_F * RAD * math.sin(a)


def sail_angles(t):
    return [OMEGA * t + 2 * math.pi * j / NSAIL for j in range(NSAIL)]


def step_molino(pos, vel, ts, cool, bounces):
    wall_circle(pos, vel, ts, bounces)
    Ls = SAIL_L * RAD
    for ang in sail_angles(ts):
        u = (math.cos(ang), math.sin(ang))
        wv = lambda qx, qy: (-OMEGA * (qy - CY), OMEGA * (qx - CX))
        _segment(pos, vel, cool, CX, CY, CX + Ls * u[0], CY + Ls * u[1], wv, SAIL_T + BR, 0.0, np.array([-u[1], u[0]]))
    _round_obstacle(pos, vel, cool, CX, CY, 0.0, 0.0, 30 + BR, 0.0, np.array([0.0, -1.0]))
    ax, ay = portal_xy(PORT_A)
    bx, by = portal_xy(PORT_B)
    d = np.linalg.norm(pos - (ax, ay), axis=1)
    inn = np.where((d < PORT_R - BR * 0.4) & (cool <= 0))[0]
    if not len(inn):
        return inn, np.zeros((0, 2))
    out_dir = np.array([CX - bx, CY - by - 0.6 * RAD])   # sale hacia el centro y hacia arriba
    out_dir /= np.linalg.norm(out_dir)
    _RL.setdefault("enter", []).extend((round(ts, 3), float(pos[k][0]), float(pos[k][1])) for k in inn)
    pos[inn] = (bx, by) + out_dir * (PORT_R * 0.3)
    return inn, np.tile(out_dir, (len(inn), 1))


STEP = {"molino": step_molino, "reloj": step_reloj, "hole": step_hole, "ring": step_ring, "poly": step_poly, "blade": step_blade, "pegs": step_pegs,
        "pincers": step_pincers, "pistons": step_pistons}


def simulate(seed, tmax=70.0, record=True):
    rng = np.random.default_rng(seed)
    ang = rng.uniform(-0.6, 0.6)
    x0 = rng.uniform(-60, 60)
    if ARENA == "blade":   # keep the first ball off the vertical blade
        x0 = math.copysign(90 + abs(x0), x0 if x0 else 1.0)
    pos = np.array([[CX + x0, CY - 120]])
    vel = np.array([[520 * math.sin(ang), -380 * math.cos(ang)]])
    cool = np.array([0.0 if ARENA == "ring" else 2.2])   # interior obstacles: the first ball starts recharging (grey) for 2 s
    hue = np.array([HUE0 if ARENA in RAINBOW else 0.0])
    _RL.clear()
    events, bounces, frames, counts, flashes = [], [], [], [], []
    t_cap, broken = None, False
    shards_t = None
    dt = 1.0 / (FPS * SUB)
    nframes = int(tmax * FPS)
    for fi in range(nframes):
        t = fi / FPS
        if t_cap is not None and not broken and t >= t_cap + 1.2:
            broken, shards_t = True, t
            d0 = pos - (CX, CY)
            dn = d0 / np.maximum(np.linalg.norm(d0, axis=1), 1e-6)[:, None]
            vel = vel * 0.3 + dn * rng.uniform(250, 650, (len(pos), 1)) + (0, -250)
        if broken and t > shards_t + FINALE:
            break
        for s in range(SUB):
            ts = t + s * dt
            if ARENA == "hole" and not broken:   # pull to the centre plus a swirl: the pile becomes a spinning disk
                dc = (CX, CY) - pos
                r_ = np.maximum(np.linalg.norm(dc, axis=1), 1e-6)[:, None]
                u_ = dc / r_
                td = np.stack([u_[:, 1], -u_[:, 0]], 1)
                vt = np.einsum("ij,ij->i", vel, td)[:, None]
                vel += u_ * GH * dt + td * (SWIRL * 600.0 - vt) * 1.2 * dt
            else:
                vel[:, 1] += G * dt
            sp_ = np.linalg.norm(vel, axis=1)
            fast = sp_ > VMAX
            if fast.any():
                vel[fast] *= (VMAX / sp_[fast])[:, None]
            pos += vel * dt
            cool -= dt
            n = len(pos)
            if n > 1:
                pr = cKDTree(pos).query_pairs(2 * BR, output_type="ndarray")
                if len(pr):
                    i, j = pr[:, 0], pr[:, 1]
                    d = pos[j] - pos[i]
                    dist = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
                    nn = d / dist[:, None]
                    ov = (2 * BR - dist)[:, None] * 0.5
                    np.add.at(pos, i, -nn * ov)
                    np.add.at(pos, j, nn * ov)
                    vn = np.einsum("ij,ij->i", vel[j] - vel[i], nn)
                    m = vn < 0
                    imp = (-(1 + 0.82) * vn[m] / 2)[:, None] * nn[m]
                    np.add.at(vel, i[m], -imp)
                    np.add.at(vel, j[m], imp)
            if broken:
                continue
            sp, inw = STEP[ARENA](pos, vel, ts, cool, bounces)
            if len(sp) and t_cap is None:
                room = CAP - len(pos)
                sp, inw = sp[:max(0, room)], inw[:max(0, room)]
                newp, newv, newh = [], [], []
                for k, inward in zip(sp, inw):
                    tang = np.array([-inward[1], inward[0]])
                    spd = KICK * rng.uniform(0.85, 1.1)
                    v1 = (inward * 0.9 + tang * 0.45) * spd
                    v2 = (inward * 0.9 - tang * 0.45) * spd
                    vel[k] = v1
                    pos[k] += inward * 4 + tang * BR * 0.6
                    newp.append(pos[k] - tang * BR * 1.2)
                    newv.append(v2)
                    cool[k] = COOL if ARENA == "ring" else COOL * rng.uniform(0.6, 1.4)
                    if ARENA in RAINBOW:   # al pasar por el tubo las dos bolas cambian de color (siguiente tono)
                        hue[k] = (hue[k] + HSTEP) % 1.0
                        newh.append(hue[k])
                        flashes.append((round(ts, 3), float(pos[k][0]), float(pos[k][1]), float(hue[k])))
                if newp:
                    pos = np.vstack([pos, newp])
                    vel = np.vstack([vel, newv])
                    if ARENA == "ring":
                        newc = np.full(len(newp), COOL)
                    else:   # jittered cooldown: interior obstacles are touched all the time, the cooldown sets the pace
                        newc = COOL * rng.uniform(0.6, 1.4, len(newp))
                    cool = np.concatenate([cool, newc])
                    base = len(hue)
                    if ARENA in RAINBOW:
                        hue = np.concatenate([hue, np.array(newh)])
                    else:
                        hue = np.concatenate([hue, (np.arange(len(newp)) + base) * 0.61803 % 1.0])
                    events.append((ts, len(pos), len(newp)))
                    if len(pos) >= CAP:
                        t_cap = ts
        # balls that left the screen after the break
        if record:
            # x, y y si la bola está cargada (se duplica al tocar) o recargando (se dibuja gris): así lo que se ve
            # coincide siempre con la regla
            cols = [np.clip(np.round(pos), -2000, 9000), (cool <= 0) | broken | (ARENA in RAINBOW)]
            if ARENA in RAINBOW:   # color de cada bola en cada fotograma (cambia al pasar por el tubo)
                cols.append((hue * NBH).astype(int) % NBH)
            frames.append(np.c_[tuple(cols)].astype(np.int16))
            counts.append(len(hue))
        if not record and fi % 30 == 0 and t > 66 and t_cap is None:
            break
    return dict(frames=frames, hues=hue, events=events, bounces=bounces, t_cap=t_cap, shards_t=shards_t, flashes=flashes,
                dur=len(frames) / FPS if record else None)


def first_split(events):
    return events[0][0] if events else None


def search(out):
    res = []
    for seed in range(int(os.environ.get("S0", 0)), int(os.environ.get("S1", 24))):
        r = simulate(seed, tmax=75, record=False)
        ev = r["events"]
        t1 = first_split(ev)
        t2 = next((e[0] for e in ev if e[1] >= 4), None)
        res.append((seed, t1, t2, r["t_cap"]))
        print(seed, t1 and round(t1, 1), t2 and round(t2, 1), r["t_cap"] and round(r["t_cap"], 1), flush=True)
    json.dump(res, open(os.path.join(out, "search.json"), "w"))

# ======================================================================= audio

SR = 44100
PENTA = [0, 2, 4, 7, 9]


def note_freq(k):
    o, s = divmod(k, 5)
    return themes.note(themes.get(), 220.0) * 2 ** ((12 * o + PENTA[s]) / 12)


def tone(f, d, dec, amp):
    t = np.arange(int(d * SR)) / SR
    env = np.exp(-t / dec) * np.minimum(1, t / 0.004)
    return amp * env * (np.sin(2 * np.pi * f * t) + 0.28 * np.sin(2 * np.pi * 4.01 * f * t) * np.exp(-t / (dec * 0.3)))


def make_audio(sim, path):
    dur = sim["dur"]
    mix = np.zeros(int((dur + 1) * SR))
    rng = np.random.default_rng(5)

    def add(sig, at):
        i0 = int(at * SR)
        n = min(len(sig), len(mix) - i0)
        if n > 0 and i0 >= 0:
            mix[i0:i0 + n] += sig[:n]
    for ts, v in sim["bounces"]:
        add(tone(110 + 0.02 * v, 0.18, 0.05, min(0.22, v / 4000)), ts)
    # split notes: pitch climbs with log2(count); at most 3 notes per frame
    per_frame = {}
    for ts, n, k in sim["events"]:
        per_frame.setdefault(int(ts * FPS), []).append((ts, n, k))
    for fi, evs in sorted(per_frame.items()):
        total = sum(e[2] for e in evs)
        n = evs[-1][1]
        lvl = math.log2(max(2, n))
        amp = 0.26 / math.sqrt(min(3, len(evs)) * (1 + math.log2(max(1, total)) * 0.35))
        for ts, nn, k in evs[:3]:
            step = int(lvl * 1.5) + int(rng.integers(0, 3))
            add(tone(note_freq(min(step, 17)), 0.5, 0.17, amp), ts)
    # soft pad that swells with the count
    t = np.arange(len(mix)) / SR
    tc = sim["t_cap"] or dur
    sw = np.clip(t / tc, 0, 1) ** 2
    pad = sum(np.sin(2 * np.pi * f * t) for f in (55, 82.4, 110, 164.8)) / 4
    fade = np.clip((sim["shards_t"] + 0.0 - t) / 0.05, 0, 1) if sim["shards_t"] else 1
    mix += pad * (0.015 + 0.06 * sw) * fade
    # finale: shatter + boom + chord
    if sim["shards_t"]:
        st = sim["shards_t"]
        nz = rng.normal(0, 1, int(0.9 * SR))
        nz *= np.exp(-np.arange(len(nz)) / SR / 0.18) * 0.35
        add(nz, st)
        add(tone(48, 1.6, 0.5, 0.6), st)
        for k in (5, 7, 9, 10, 12):
            add(tone(note_freq(k), 3.5, 1.1, 0.09), st + 0.02 * k)
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)
    mix = mix[:int(dur * SR)]
    import soundfile as sf
    wav = path[:-4] + ".wav"
    sf.write(wav, mix.astype(np.float32), SR)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", "192k", path])
    os.remove(wav)


def arena_params(rng, arena):
    """Random variant of an arena (sides, blades, pegs, speed...) from the day seed."""
    pp = dict(ARENA=arena)
    if arena == "ring":
        pp.update(NCRUSH=int(rng.choice([1, 2])), OMEGA=float(rng.uniform(1.1, 1.8)), SPAN=math.radians(float(rng.uniform(34, 48))))
        if pp["NCRUSH"] == 2:
            pp["OMEGA"] *= 0.7
    elif arena == "poly":
        n = int(rng.choice([5, 6, 8]))
        pp.update(NSIDES=n, SPIKED=1 if n == 5 else int(rng.choice([1, 2])), OMEGA=float(rng.uniform(0.6, 1.1)))
    elif arena == "blade":
        pp.update(NBLADE=int(rng.choice([1, 2])), OMEGA=float(rng.uniform(0.9, 1.5)))
    elif arena == "pincers":
        pp.update(NPINZ=int(rng.choice([1, 2])), PER=float(rng.uniform(1.6, 2.6)), AMAX=math.radians(float(rng.uniform(45, 80))),
                  OMEGA=float(rng.uniform(0.5, 1.1)))
    elif arena == "pistons":
        pp.update(NPIST=int(rng.choice([2, 3, 4])), PER=float(rng.uniform(1.4, 2.4)), PD=float(RAD * rng.uniform(0.45, 0.65)),
                  OMEGA=float(rng.uniform(0.2, 0.5)) * float(rng.choice([-1, 1])))
    elif arena == "hole":
        pp.update(HR=float(rng.uniform(55, 72)), SWIRL=float(rng.uniform(0.22, 0.42)) * float(rng.choice([-1, 1])),
                  GH=float(rng.uniform(1100, 1400)), OMEGA=float(rng.uniform(0.8, 1.4)))
    elif arena == "molino":
        pp.update(NSAIL=int(rng.choice([3, 4])), OMEGA=float(rng.uniform(1.1, 1.5)),
                  PORT_A=math.radians(float(rng.uniform(110, 125))), PORT_B=math.radians(float(rng.uniform(-50, -20))),
                  PORT_R=float(rng.uniform(44, 52)), PORT_F=0.7, SAIL_L=0.85)
        if rng.uniform() < 0.5:   # a veces al revés: entra por la derecha abajo, sale por la izquierda arriba
            pp["PORT_A"], pp["PORT_B"] = math.pi - pp["PORT_A"], math.pi - pp["PORT_B"]
            pp["OMEGA"] = -pp["OMEGA"]   # las aspas barren el fondo hacia el portal azul
    elif arena == "reloj":
        pp.update(NHAND=int(rng.choice([1, 1, 2])), OMEGA=float(rng.uniform(1.2, 1.8)),
                  GATE_A=math.radians(float(rng.uniform(62, 78))), HOOK_R=float(rng.uniform(0.45, 0.58)))
    elif arena == "pegs":
        pp.update(NPEG=int(rng.choice([3, 4, 5, 6])), PRING=float(rng.uniform(0.62, 0.72)), PEGR=float(rng.uniform(26, 34)),
                  CPEG=int(rng.choice([0, 1])), OMEGA=float(rng.uniform(0.6, 1.2)))
    return pp


OMEGA_MAX = {"molino": 2.4, "reloj": 2.6, "hole": 2.0, "ring": 2.4, "poly": 1.5, "blade": 2.0, "pegs": 1.8, "pincers": 1.6, "pistons": 0.9}
OMEGA_MIN = {"pistons": 0.15, "reloj": 0.8, "molino": 0.6}
PACE = {"ring": dict(DEEP=10.0, COOL=0.4), "poly": dict(DEEP=3.0, COOL=3.0),
        "blade": dict(DEEP=2.0, COOL=4.5), "pegs": dict(DEEP=2.0, COOL=4.5),
        "pincers": dict(DEEP=2.0, COOL=4.5), "pistons": dict(DEEP=3.0, COOL=3.0), "hole": dict(DEEP=2.0, COOL=4.0),
        "reloj": dict(DEEP=2.0, COOL=0.6), "molino": dict(DEEP=2.0, COOL=2.0)}   # starting point of the tuning loop


def auto(out, day_seed):
    """Pick a variant from the day seed (arena from ARENA env, else random), then find a seed whose count reaches CAP
    at 53-62 s (video > 61 s)."""
    rng = np.random.default_rng(day_seed)
    cap = int(rng.choice([500, 800, 1000]))   # metas más bajas con bolas más grandes: se ve bien quién toca y se duplica
    arena = os.environ.get("ARENA") or str(rng.choice([a for a in ARENAS[1:] if a not in ("hole", "pistons", "molino")]))   # hole: solo si se pide; molino: en prueba (solo con ARENA=molino); pistons: retirado (con la regla de tocar de verdad no llega a la meta)
    assert arena in ARENAS, arena
    pp = dict(CAP=cap, BR={500: 16.0, 800: 13.0, 1000: 11.5}[cap], NCRUSH=1,
              HUE0=float(rng.uniform(0, 1)), KICK=float(rng.uniform(650, 820)), **PACE[arena])
    pp.update(arena_params(rng, arena))
    if arena == "ring" and pp["NCRUSH"] == 2:
        pp["COOL"], pp["DEEP"] = 0.8, 5.0
    if arena == "poly":   # smaller container than the circle: shrink balls so the final pile fits the same way
        apply_params(pp)
        pp["BR"] = round(pp["BR"] * min(1.0, math.sqrt(poly_area() / (math.pi * RAD ** 2))), 2)
    for attempt in range(10):
        apply_params(pp)
        tcs = []
        for seed in range(5):
            r = simulate(seed, tmax=72, record=False)
            t1, tc = first_split(r["events"]), r["t_cap"]
            print(attempt, seed, {k: round(v, 2) for k, v in pp.items() if k in ("DEEP", "COOL", "OMEGA")}, t1 and round(t1, 1), tc and round(tc, 1), flush=True)
            tcs.append(tc or 80)
            if t1 and 2 <= t1 <= 10 and tc and 54 <= tc <= 63:     # video = t_cap + 8.2 s -> always > 62 s
                return run_sim(out, seed)
        med = float(np.median(tcs))
        f = min(1.6, max(0.6, (med / 57.5) ** 0.8))   # >1 means too slow -> speed up
        pp["DEEP"] = float(np.clip(pp["DEEP"] * f, 2, 30))
        pp["COOL"] = float(np.clip(pp["COOL"] / f, 0.2, 1.5 if arena == "ring" else 9.0))
        sg = 1.0 if pp["OMEGA"] >= 0 else -1.0
        pp["OMEGA"] = sg * float(np.clip(abs(pp["OMEGA"]) * f ** 0.5, OMEGA_MIN.get(arena, 0.6), OMEGA_MAX[arena]))
    raise SystemExit("no multiball variant found")


def run_sim(out, seed):
    r = simulate(seed)
    np.savez_compressed(os.path.join(out, "sim.npz"), *r["frames"], hues=r["hues"])
    meta = dict(seed=seed, params=current_params(), theme=themes.get()["name"], dur=r["dur"], t_cap=r["t_cap"], shards_t=r["shards_t"], events=r["events"],
                counts=[len(f) for f in r["frames"]], nframes=len(r["frames"]), flashes=r.get("flashes", []))
    # counts per frame = balls alive before break; after break we show the final total
    json.dump(meta, open(os.path.join(out, "sim.json"), "w"))
    make_audio(r, os.path.join(out, "audio.mp3"))
    print(json.dumps(dict(seed=seed, dur=r["dur"], t_cap=r["t_cap"], first=first_split(r["events"]))))

# ======================================================================= rendering


def load(out):
    meta = json.load(open(os.path.join(out, "sim.json")))
    apply_params(meta.get("params", {}))
    z = np.load(os.path.join(out, "sim.npz"))
    frames = [z[f"arr_{i}"] for i in range(meta["nframes"])]
    return meta, frames, z["hues"]


def renderer(out, lang):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ["AOB_OUT"] = os.path.join(out, f"out_{lang}")
    os.makedirs(os.environ["AOB_OUT"], exist_ok=True)
    from PIL import Image, ImageDraw, ImageFilter
    import colorsys
    import render as R
    from render import anton, mont, text_layer, glow_text, paste_center, clamp, ease, gradient, radial, WHITE, YEL, AMBER
    L = dict(TEXT[lang])
    for k in ("title", "sub", "end1"):
        L[k] = os.environ.get(f"MB_{k.upper()}_{lang.upper()}", L[k])
    meta, frames, hues = load(out)
    if not os.environ.get(f"MB_SUB_{lang.upper()}"):
        L["sub"] = SUBS[ARENA][0 if lang == "es" else 1]
    final_n = max(meta["counts"])
    ev = meta["events"]
    ev_t = np.array([e[0] for e in ev]) if ev else np.array([])
    ev_n = np.array([e[1] for e in ev]) if ev else np.array([])

    TH = themes.get(meta.get("theme"))
    bg = themes.background(TH, (0.5, CY / H), (0.5, 0.85))
    bg.alpha_composite(themes.pattern(TH, height=H).crop((0, 0, W, H)))
    title = text_layer(L["title"], themes.title_font(TH, 70), WHITE, stroke=4)
    sub = text_layer(L["sub"], mont(28, 700), tuple(TH["accent"]), stroke=3)
    # ring
    def ring_layer(col):
        S = 2
        lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r = RAD + 9
        d.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), outline=col + (255,), width=12 * S)
        lay = lay.resize((W, H), Image.LANCZOS)
        glow = lay.filter(ImageFilter.GaussianBlur(14))
        return Image.alpha_composite(glow, lay)
    rings = [ring_layer(tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.55, 1.0))) for h in np.linspace(HUE0, HUE0 + 0.9, 24) % 1.0]
    # balls: shaded sprites per hue bucket
    NB = NBH
    sprites = []
    import look3d
    for b in range(NB):
        c = np.array(colorsys.hsv_to_rgb(b / NB, 0.72, 1.0)) * 255
        k = 6
        n = int(2 * BR * k) + 4 * k
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        cx = cy = n / 2
        rr = BR * k
        dx, dy = (xx - cx) / rr, (yy - cy) / rr
        d2 = dx * dx + dy * dy
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        lam = np.clip(-0.5 * dx - 0.6 * dy + 0.62 * nz, 0, 1)            # difusa, luz arriba-izquierda
        spec = np.clip(-0.38 * dx - 0.46 * dy + 0.80 * nz, 0, 1) ** 28     # brillo especular
        rim = np.clip(d2 - 0.72, 0, 1) * 1.6 * np.clip(dx + dy, 0, 1)      # luz de contorno abajo-derecha
        rgb = c[None, None, :] * (0.28 + 0.85 * lam[..., None]) + 255 * (0.85 * spec + 0.35 * rim)[..., None]
        a = np.clip((1 - np.sqrt(d2)) * rr, 0, 1) * 255
        sp = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
        sprites.append(sp.resize((n // k, n // k), Image.LANCZOS))
    # bola recargando: gris mate, sin brillo de color (no se duplica hasta volver a encenderse)
    c = np.array((118, 122, 134), np.float32)
    rgb = c[None, None, :] * (0.30 + 0.70 * lam[..., None]) + 255 * (0.35 * spec)[..., None]
    grey = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA").resize((n // k, n // k), Image.LANCZOS)
    sw, sh = sprites[0].size
    dot_c = sprites[int(HUE0 * NB) % NB].resize((34, 34), Image.LANCZOS); dot_g = grey.resize((34, 34), Image.LANCZOS)
    legend = Image.new("RGBA", (1060, 50), (0, 0, 0, 0))
    lg1 = text_layer(L.get("leg1", "SE DUPLICA"), mont(26, 800), WHITE, stroke=3)
    lg2 = text_layer(L.get("leg2", "RECARGANDO"), mont(26, 800), (175, 178, 190), stroke=3)
    xx0 = 0
    for dot, lg in ((dot_c, lg1), (dot_g, lg2)):
        legend.alpha_composite(dot, (xx0, 8)); legend.alpha_composite(lg, (xx0 + 44, 25 - lg.height // 2)); xx0 += 44 + lg.width + 50
    legend = legend.crop((0, 0, max(1, xx0 - 50), 50))
    bucket = (hues * NB).astype(int) % NB

    def crusher(t):
        S = 2
        lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for a0 in crusher_angles(t):
            one_crusher(d, a0, S)
        lay = lay.resize((W, H), Image.LANCZOS)
        glow = lay.filter(ImageFilter.GaussianBlur(12))
        return Image.alpha_composite(glow, lay)

    def one_crusher(d, a0, S):
        pts_out, pts_in = [], []
        k = 18
        for i in range(k + 1):
            a = a0 - SPAN / 2 + SPAN * i / k
            pts_out.append((CX + (RAD + 2) * math.cos(a), CY + (RAD + 2) * math.sin(a)))
        teeth = []
        nt = 6
        for i in range(nt):
            a1 = a0 - SPAN / 2 + SPAN * i / nt
            a2 = a1 + SPAN / nt
            am = (a1 + a2) / 2
            teeth += [(CX + (RAD - 12) * math.cos(a1), CY + (RAD - 12) * math.sin(a1)),
                      (CX + (RAD - SPIKE - 6) * math.cos(am), CY + (RAD - SPIKE - 6) * math.sin(am))]
        teeth.append((CX + (RAD - 12) * math.cos(a0 + SPAN / 2), CY + (RAD - 12) * math.sin(a0 + SPAN / 2)))
        poly = pts_out + teeth[::-1]
        d.polygon([(x * S, y * S) for x, y in poly], fill=(235, 60, 60, 255), outline=(255, 210, 210, 255))

    RED, RED_HI = (235, 60, 60, 255), (255, 210, 210, 255)

    def prog_col(prog):
        h = (HUE0 + 0.9 * round(prog * 23) / 23) % 1.0
        return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.55, 1.0))

    def poly_pts(t, apo):
        a = poly_angles(t)
        rc = apo / math.cos(math.pi / NSIDES)
        return [(CX + rc * math.cos(x - math.pi / NSIDES), CY + rc * math.sin(x - math.pi / NSIDES)) for x in a]

    def draw_poly(d, t, col, S):
        apo = poly_apothem()
        pts = poly_pts(t, apo + 9)
        d.line([(x * S, y * S) for x, y in pts + pts[:2]], fill=col + (255,), width=12 * S, joint="curve")
        hl = apo * math.tan(math.pi / NSIDES) * 0.97
        for k in np.where(spiked_sides())[0]:
            a = poly_angles(t)[k]
            n = np.array([math.cos(a), math.sin(a)])
            tv = np.array([-n[1], n[0]])
            P = lambda dist, along: (CX + n[0] * dist + tv[0] * along, CY + n[1] * dist + tv[1] * along)
            nt = 7
            teeth = []
            for i in range(nt):
                s1 = -hl + 2 * hl * i / nt
                teeth += [P(apo - 12, s1), P(apo - SPIKE - 6, s1 + hl / nt)]
            teeth.append(P(apo - 12, hl))
            poly = [P(apo + 2, -hl), P(apo + 2, hl)] + teeth[::-1]
            d.polygon([(x * S, y * S) for x, y in poly], fill=RED, outline=RED_HI)

    def draw_blades(d, t, S):
        for phi in blade_angles(t):
            u = np.array([math.cos(phi), math.sin(phi)])
            pp_ = np.array([-u[1], u[0]])
            P = lambda along, off: ((CX + u[0] * along + pp_[0] * off) * S, (CY + u[1] * along + pp_[1] * off) * S)
            nt = 26
            top, bot = [], []
            for i in range(nt + 1):
                a1 = -LB + 2 * LB * i / nt
                top.append(P(a1, TB - 2))
                bot.append(P(a1, -(TB - 2)))
                if i < nt:
                    top.append(P(a1 + LB / nt, TB + 7))
                    bot.append(P(a1 + LB / nt, -(TB + 7)))
            d.polygon(top + bot[::-1], fill=RED, outline=RED_HI)
            d.line([P(-LB, 0), P(LB, 0)], fill=(255, 235, 235, 255), width=3 * S)
            for e in (-LB, LB):
                x, y = P(e, 0)
                d.ellipse((x - TB * S, y - TB * S, x + TB * S, y + TB * S), fill=RED, outline=RED_HI)
        r = 26
        d.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), fill=(60, 60, 70, 255), outline=(230, 230, 240, 255), width=4 * S)
        d.ellipse(((CX - 7) * S, (CY - 7) * S, (CX + 7) * S, (CY + 7) * S), fill=(230, 230, 240, 255))

    peg_fill = tuple(TH["accent"]) + (255,)

    def draw_pegs(d, t, S):
        for px, py, _, _ in peg_centres(t):
            r = PEGR
            d.ellipse(((px - r) * S, (py - r) * S, (px + r) * S, (py + r) * S), fill=peg_fill, outline=(255, 255, 255, 255), width=4 * S)
            r2 = PEGR * 0.38
            d.ellipse(((px - r2 - 4) * S, (py - r2 - 6) * S, (px + r2 - 4) * S, (py + r2 - 6) * S), fill=(255, 255, 255, 150))

    def draw_pincers(d, t, S):
        for ang, _, sd in pincer_arms(t):
            u = np.array([math.cos(ang), math.sin(ang)])
            n = np.array([-u[1], u[0]]) * sd          # outer side; the partner jaw is on -n
            P = lambda along, off: ((CX + u[0] * along + n[0] * off) * S, (CY + u[1] * along + n[1] * off) * S)
            nt = 11
            p0 = 30
            outer = [P(p0 + (LJ - p0) * i / nt, TJ) for i in range(nt + 1)]
            inner = []
            for i in range(nt):
                a1 = p0 + (LJ - p0) * i / nt
                inner += [P(a1, -(TJ - 3)), P(a1 + (LJ - p0) / (2 * nt), -(TJ + 9))]
            inner.append(P(LJ, -(TJ - 3)))
            d.polygon(outer + inner[::-1], fill=RED, outline=RED_HI)
            x, y = P(LJ, 0)
            d.ellipse((x - TJ * S, y - TJ * S, x + TJ * S, y + TJ * S), fill=RED, outline=RED_HI)
        r = 32
        d.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), fill=(60, 60, 70, 255), outline=(230, 230, 240, 255), width=4 * S)
        d.ellipse(((CX - 9) * S, (CY - 9) * S, (CX + 9) * S, (CY + 9) * S), fill=(230, 230, 240, 255))

    def draw_pistons(d, t, S):
        for ang, rt, _ in piston_state(t):
            u = np.array([math.cos(ang), math.sin(ang)])
            n = np.array([-u[1], u[0]])
            P = lambda r, off: ((CX + u[0] * r + n[0] * off) * S, (CY + u[1] * r + n[1] * off) * S)
            w = TP - 3
            d.polygon([P(rt, -w), P(RAD + 20, -w), P(RAD + 20, w), P(rt, w)], fill=(195, 200, 215, 255), outline=(250, 250, 255, 255))
            for k in range(1, 4):        # rings on the rod
                rr = rt + (RAD + 20 - rt) * k / 4
                d.line([P(rr, -w), P(rr, w)], fill=(120, 125, 140, 255), width=3 * S)
            x, y = P(rt, 0)
            d.ellipse((x - TP * S, y - TP * S, x + TP * S, y + TP * S), fill=RED, outline=RED_HI, width=2 * S)
            hw = TP + 10              # cylinder mounted on the wall: hides the red cap when the piston is retracted
            d.polygon([P(RAD - 8, -hw), P(RAD + 60, -hw), P(RAD + 60, hw), P(RAD - 8, hw)], fill=(55, 58, 70, 255), outline=(200, 205, 220, 255))
            d.line([P(RAD + 4, -hw), P(RAD + 4, hw)], fill=(200, 205, 220, 255), width=2 * S)

    def draw_hole(d, t, S):
        spin = math.copysign(1.0, SWIRL) * OMEGA
        for k in range(7):          # accretion disk: glowing arcs that turn
            r = HR + 16 + k * 11
            col = (255, int(150 + 12 * k), int(60 + 20 * k), int(230 - 26 * k))
            for j in range(3):
                a0 = math.degrees(-spin * t * (1.6 - k * 0.12)) + j * 120 + k * 23
                d.arc(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), a0, a0 + 70, fill=col, width=int(5 * S))
        r = HR + 8
        d.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), outline=(255, 210, 140, 255), width=int(5 * S))
        r = HR + 2
        d.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), fill=(0, 0, 0, 255))

    rl_r0 = reloj_r0() if ARENA == "reloj" else 0
    rl_ch = RAD - rl_r0

    def draw_reloj(d, t, S, pulse):
        P = lambda x, y: (x * S, y * S)
        arc = [P(CX + rl_r0 * math.cos(a), CY + rl_r0 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi + GATE_A, 160)]
        hook = [P(x, y) for x, y in reloj_hook()]
        wall = hook + arc[1:]
        d.line(wall, fill=(238, 238, 246, 255), width=int(2 * WT * S) + 2, joint="curve")
        x, y = wall[-1]
        rr = (WT + 2) * S
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(238, 238, 246, 255))
        x, y = wall[0]
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(238, 238, 246, 255))
        # tube at the end of the channel
        rm = rl_r0 + rl_ch / 2
        tube = [P(CX + rm * math.cos(a), CY + rm * math.sin(a)) for a in np.linspace(GATE_A - 0.22, GATE_A + 0.03, 20)]
        glowc = tuple(int(150 + 105 * pulse) for _ in range(3))
        d.line(tube, fill=glowc + (235,), width=int((rl_ch + 14) * S), joint="curve")
        d.line(tube, fill=(36, 36, 44, 235), width=int((rl_ch - 2) * S), joint="curve")
        for x, y in (tube[0], tube[-1]):
            r2 = (rl_ch / 2 + 7) * S
            d.ellipse((x - r2, y - r2, x + r2, y + r2), outline=glowc + (255,), width=int(4 * S))
        # clock hands
        Lh = RAD - BR - 4
        for ang in hand_angles(t):
            u = np.array([math.cos(ang), math.sin(ang)])
            n_ = np.array([-u[1], u[0]])
            Q = lambda al, off: ((CX + u[0] * al + n_[0] * off) * S, (CY + u[1] * al + n_[1] * off) * S)
            d.polygon([Q(0, -HAND_T), Q(Lh, -HAND_T), Q(Lh, HAND_T), Q(0, HAND_T)], fill=(150, 154, 164, 255), outline=(225, 228, 236, 255))
            d.line([Q(8, -HAND_T * 0.35), Q(Lh - 8, -HAND_T * 0.35)], fill=(205, 208, 216, 255), width=int(3 * S))
            for al in np.linspace(40, Lh - 12, 6):
                x, y = Q(al, HAND_T * 0.25)
                rr = 2.6 * S
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(90, 92, 100, 255))
            x, y = Q(Lh, 0)
            rr = HAND_T * S
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(150, 154, 164, 255), outline=(225, 228, 236, 255))
        r = 24
        d.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), fill=(70, 72, 82, 255), outline=(230, 230, 240, 255), width=4 * S)
        d.ellipse(((CX - 7) * S, (CY - 7) * S, (CX + 7) * S, (CY + 7) * S), fill=(230, 230, 240, 255))

    def draw_molino(d, t, S, pulse):
        Ls = SAIL_L * RAD
        for ang in sail_angles(t):
            u = np.array([math.cos(ang), math.sin(ang)])
            n_ = np.array([-u[1], u[0]])
            Q = lambda al, off: ((CX + u[0] * al + n_[0] * off) * S, (CY + u[1] * al + n_[1] * off) * S)
            d.polygon([Q(0, -SAIL_T), Q(Ls, -SAIL_T), Q(Ls, SAIL_T), Q(0, SAIL_T)], fill=(120, 84, 56, 255), outline=(230, 205, 170, 255))
            # vela de lona con listones (a un lado del palo, como un molino)
            sg = 1 if OMEGA >= 0 else -1
            w0, w1 = SAIL_T + 2, SAIL_T + 34
            d.polygon([Q(70, sg * w0), Q(Ls - 14, sg * w0), Q(Ls - 14, sg * w1), Q(90, sg * w1)], fill=(244, 238, 226, 230), outline=(200, 180, 150, 255))
            for al in np.linspace(95, Ls - 20, 6):
                d.line([Q(al, sg * w0), Q(al, sg * w1)], fill=(170, 140, 105, 255), width=int(3 * S))
            x, y = Q(Ls, 0)
            rr = SAIL_T * S
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(220, 60, 60, 255), outline=(255, 210, 210, 255))
        r = 30
        d.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), fill=(96, 70, 50, 255), outline=(235, 215, 185, 255), width=4 * S)
        d.ellipse(((CX - 9) * S, (CY - 9) * S, (CX + 9) * S, (CY + 9) * S), fill=(235, 215, 185, 255))
        for (a, col, spin) in ((PORT_A, (60, 150, 255), 1), (PORT_B, (255, 150, 40), -1)):
            px, py = portal_xy(a)
            br = 1.0 + (0.35 * pulse if spin < 0 else 0)
            for k in range(5):
                rr = (PORT_R - 4 - k * 7) * S
                a0 = math.degrees(spin * t * (2.2 + 0.4 * k)) + k * 47
                cc = tuple(min(255, int(c * br + 40 * k)) for c in col) + (255 - 30 * k,)
                for j in range(3):
                    d.arc((px * S - rr, py * S - rr, px * S + rr, py * S + rr), a0 + 120 * j, a0 + 120 * j + 80, fill=cc, width=int(5 * S))
            rr = (PORT_R + 3) * S
            d.ellipse((px * S - rr, py * S - rr, px * S + rr, py * S + rr), outline=tuple(min(255, int(c * br)) for c in col) + (255,), width=int(6 * S))

    def obstacles(t, prog):
        """Per-frame layer: everything that moves (crusher, polygon, blades, pegs)."""
        if ARENA == "ring":
            return crusher(t)
        S = 2
        lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        if ARENA == "poly":
            draw_poly(d, t, prog_col(prog), S)
        elif ARENA == "blade":
            draw_blades(d, t, S)
        elif ARENA == "pegs":
            draw_pegs(d, t, S)
        elif ARENA == "pincers":
            draw_pincers(d, t, S)
        elif ARENA == "pistons":
            draw_pistons(d, t, S)
        elif ARENA == "hole":
            draw_hole(d, t, S)
        elif ARENA == "reloj":
            draw_reloj(d, t, S, clamp(1 - (t - last_event(t)) / 0.25))
        elif ARENA == "molino":
            draw_molino(d, t, S, clamp(1 - (t - last_event(t)) / 0.25))
        lay = lay.resize((W, H), Image.LANCZOS)
        glow = lay.filter(ImageFilter.GaussianBlur(12))
        return Image.alpha_composite(glow, lay)

    def rad_at(am):
        if ARENA != "poly":
            return RAD + 9
        a = poly_angles(st)
        return (poly_apothem() + 9) / max(math.cos(float(angdiff(am, x))) for x in a)

    st = meta["shards_t"]
    shard_rng = np.random.default_rng(9)
    NS = 28
    shard = [(i, shard_rng.uniform(250, 650), shard_rng.uniform(-6, 6), shard_rng.uniform(-300, 50)) for i in range(NS)]

    def shards(img, t, col):
        k = t - st
        d = ImageDraw.Draw(img)
        for i, sp, rot, up in shard:
            a1 = 2 * math.pi * i / NS
            am = a1 + math.pi / NS
            ra = rad_at(am)
            cx = CX + ra * math.cos(am) + math.cos(am) * sp * k
            cy = CY + ra * math.sin(am) + math.sin(am) * sp * k + up * k + 0.5 * G * 0.6 * k * k
            L2 = 2 * math.pi * ra / NS * 0.45
            ang = am + math.pi / 2 + rot * k
            dx, dy = math.cos(ang) * L2, math.sin(ang) * L2
            d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=col + (255,), width=12)

    def count_at(fi):
        t = fi / FPS
        if st is not None and t >= st:
            return final_n
        return meta["counts"][min(fi, len(meta["counts"]) - 1)]

    def last_event(t):
        if not len(ev_t):
            return -9
        i = np.searchsorted(ev_t, t) - 1
        return ev_t[i] if i >= 0 else -9

    fl_t = np.array([f[0] for f in meta.get("flashes", [])]) if meta.get("flashes") else None
    end1 = text_layer(L["end1"], anton(78), WHITE, stroke=5)
    end2 = text_layer(L["end2"], mont(36, 800), AMBER, stroke=4)

    def frame(fi):
        t = fi / FPS
        img = bg.copy()
        n = count_at(fi)
        prog = clamp(math.log2(max(1, n)) / math.log2(CAP))
        broken = st is not None and t >= st
        ring = rings[int(prog * (len(rings) - 1))]
        if not broken:
            pulse = clamp(1 - (t - last_event(t)) / 0.25)
            ob = obstacles(t, prog)
            if ARENA == "poly":     # the polygon is the container: it pulses instead of the ring
                ring = ob
            else:
                img.alpha_composite(ring)
            if pulse > 0:
                img.alpha_composite(R.with_alpha(ring, 0.6 * pulse))
            img.alpha_composite(ob)
        pos = frames[min(fi, len(frames) - 1)]
        alive = len(pos)
        # after the break the arrays are filtered, so hues no longer line up; keep colours stable by index
        bk = pos[:, 3] if pos.shape[1] > 3 else bucket[:alive]
        chg = pos[:, 2] if pos.shape[1] > 2 else np.ones(alive, np.int16)
        for (x, y), b, cg in zip(pos[:, :2], bk, chg):
            if -sw < x < W and -sh < y < H:
                img.alpha_composite(sprites[b] if cg else grey, (int(x - sw / 2), int(y - sh / 2)))
        if fl_t is not None and not broken:   # destello del cambio de color al salir del tubo
            i0, i1 = np.searchsorted(fl_t, t - 0.35), np.searchsorted(fl_t, t)
            if i1 > i0:
                dfl = ImageDraw.Draw(img, "RGBA")
                for (tf, fx, fy, fh) in meta["flashes"][i0:i1][-40:]:
                    k = (t - tf) / 0.35
                    rr = BR * (1.2 + 1.6 * k)
                    cc = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(fh, 0.45, 1.0))
                    dfl.ellipse((fx - rr, fy - rr, fx + rr, fy + rr), outline=cc + (int(255 * (1 - k)),), width=max(2, int(5 * (1 - k))))
        if broken:
            col = tuple(int(c * 255) for c in colorsys.hsv_to_rgb((HUE0 + 0.9) % 1.0, 0.55, 1.0))
            shards(img, t, col)
            fl = clamp(1 - (t - st) / 0.25)
            if fl > 0:
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110 * fl))))
        img = Image.fromarray(look3d.post(np.asarray(img.convert("RGB")), bloom=0.45, tilt=False)).convert("RGBA")
        # HUD
        paste_center(img, title, W / 2, 255)
        paste_center(img, sub, W / 2, 322)
        if not broken and ARENA not in RAINBOW:
            paste_center(img, legend, W / 2, 372)
        # counter
        pop = clamp(1 - (t - last_event(t)) / 0.18)
        big = broken and t > st + 0.6
        if big:
            k = ease((t - st - 0.6) / 0.5)
            num = glow_text(f"{n}", anton(int(150 + 130 * k)), YEL, glow_r=24)
            paste_center(img, num, W / 2, 1430 - 520 * k)
            unit = text_layer(L["unit"], anton(int(60 + 30 * k)), WHITE, stroke=4)
            paste_center(img, unit, W / 2, 1500 - 410 * k)
            k2 = clamp((t - st - 1.8) / 0.4)
            paste_center(img, end1, W / 2, 1230 + 30 * (1 - ease(k2)), k2)
            k3 = clamp((t - st - 2.4) / 0.4)
            paste_center(img, end2, W / 2, 1330, k3)
        else:
            num = text_layer(f"{n}", anton(int(106 * (1 + 0.15 * pop))), YEL if pop > 0 else WHITE, stroke=6)
            paste_center(img, num, W / 2, 1422)
            unit_txt = L["unit"] if n != 1 else L["unit"][:-1]   # "1 BOLA" / "1 BALL"
            unit = text_layer(unit_txt, mont(30, 800), (200, 200, 220), stroke=3)
            paste_center(img, unit, W / 2, 1495)
        arr = np.asarray(img.convert("RGB")).astype(np.float32)
        arr = arr * R.VIG + R.GRAIN[0] * 0.6
        dur = meta["nframes"] / FPS
        if t > dur - 0.4:
            arr *= clamp((dur - t) / 0.4)
        return arr.clip(0, 255).astype(np.uint8)
    return frame, meta


def stills(out, lang):
    from PIL import Image
    frame, meta = renderer(out, lang)
    o = os.path.join(out, f"out_{lang}")
    ev = meta["events"]
    st = meta["shards_t"]
    picks = [1.0, ev[0][0] + 0.05 if ev else 5]
    for target in (4, 16, 64, 250, 600, 1000):
        e = next((x for x in ev if x[1] >= target), None)
        if e:
            picks.append(e[0] + 0.1)
    picks += [st + 0.15, st + 1.0, st + 3.2, meta["nframes"] / FPS - 0.6]
    shots = []
    for tt in picks:
        p = os.path.join(o, f"still_{tt:06.2f}.jpg")
        Image.fromarray(frame(int(tt * FPS))).save(p, quality=88)
        shots.append(p)
    cols, w = 6, 300
    h = w * 16 // 9
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (17, 17, 17))
    for k, p in enumerate(shots):
        sheet.paste(Image.open(p).resize((w, h), Image.LANCZOS), ((k % cols) * w, (k // cols) * h))
    sheet.save(os.path.join(o, "review.jpg"), quality=88)
    print(os.path.join(o, "review.jpg"), [round(x, 2) for x in picks])


_FR = None


def _render_chunk(args):
    out, lang, ci, f0, f1 = args
    global _FR
    if _FR is None:
        _FR = renderer(out, lang)[0]
    o = os.path.join(out, f"out_{lang}")
    tmp, fin = os.path.join(o, f"scene_{ci:02d}.tmp.mp4"), os.path.join(o, f"scene_{ci:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21", "-maxrate", "5M", "-bufsize", "10M", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(_FR(fi).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, fin)
    return fin


def render_all(out, lang):
    from multiprocessing import Pool
    meta = json.load(open(os.path.join(out, "sim.json")))
    o = os.path.join(out, f"out_{lang}")
    os.makedirs(o, exist_ok=True)
    nf = meta["nframes"]
    step = 150
    jobs = [(out, lang, i, f0, min(nf, f0 + step)) for i, f0 in enumerate(range(0, nf, step))]
    with Pool(2) as pool:
        for f in pool.imap_unordered(_render_chunk, jobs):
            print("done", f, flush=True)
    with open(os.path.join(o, "list.txt"), "w") as fh:
        for j in jobs:
            fh.write(f"file 'scene_{j[2]:02d}.mp4'\n")
    vo = os.path.join(o, "video_only.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                           os.path.join(o, "list.txt"), "-c", "copy", vo])
    dur = nf / FPS
    final = os.path.join(out, os.environ.get("MB_NAME_" + lang.upper(), TEXT[lang]["name"]))
    tmp = final[:-4] + ".tmp.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", os.path.join(out, "audio.mp3"),
                           "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                           "-t", f"{dur:.3f}", "-movflags", "+faststart", tmp])
    os.replace(tmp, final)
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                               "stream=codec_name,pix_fmt,width,height,r_frame_rate:format=duration,size",
                                               "-of", "json", final]))
    v = [s for s in info["streams"] if s["codec_name"] == "h264"][0]
    a = [s for s in info["streams"] if s["codec_name"] == "aac"]
    mb = int(info["format"]["size"]) / 1e6
    d = float(info["format"]["duration"])
    ok = (v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"]) == (1080, 1920, "yuv420p", "30/1") and a and mb < 50 and abs(d - dur) < 0.1
    print(json.dumps(dict(file=final, ok=bool(ok), size_mb=round(mb, 1), duration=d, expected=dur)))


if __name__ == "__main__":
    out, mode = os.path.abspath(sys.argv[1]), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if mode == "search":
        search(out)
    elif mode == "auto":
        auto(out, int(sys.argv[3]))
    elif mode == "sim":
        run_sim(out, int(sys.argv[3]))
    elif mode == "stills":
        stills(out, sys.argv[3])
    elif mode == "render":
        render_all(out, sys.argv[3])
