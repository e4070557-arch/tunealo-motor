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
KICK = 760.0
FINALE = 7.0
NCRUSH = 1
HUE0 = 0.55
DEEP = 10.0
VMAX = 1500.0                 # seconds after the ring breaks

TEXT = {
    "es": dict(title="¿HASTA CUÁNTAS LLEGARÁ?", sub="CADA VEZ QUE LA APLASTA, SE MULTIPLICA", unit="BOLAS",
               end1="¿LO VES OTRA VEZ?", end2="SÍGUENOS · TÚ DECIDES", name="MULTIPLICA_01_es.mp4"),
    "en": dict(title="HOW MANY WILL IT REACH?", sub="EVERY TIME IT GETS CRUSHED, IT MULTIPLIES", unit="BALLS",
               end1="WATCH IT AGAIN?", end2="FOLLOW · YOU DECIDE", name="MULTIPLY_01_en.mp4"),
}


PARAM_KEYS = ["CAP", "BR", "OMEGA", "SPAN", "COOL", "DEEP", "NCRUSH", "HUE0", "KICK"]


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


def simulate(seed, tmax=70.0, record=True):
    rng = np.random.default_rng(seed)
    ang = rng.uniform(-0.6, 0.6)
    pos = np.array([[CX + rng.uniform(-60, 60), CY - 120]])
    vel = np.array([[520 * math.sin(ang), -380 * math.cos(ang)]])
    cool = np.array([0.0])
    hue = np.array([0.0])
    events, bounces, frames, counts = [], [], [], []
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
                continue
            idx = np.where(hit)[0]
            pos[idx] = (CX, CY) + nrm[idx] * lim[idx, None]
            vn = np.einsum("ij,ij->i", vel[idx], nrm[idx])
            out = vn > 0
            vel[idx[out]] -= (2.0 * vn[out])[:, None] * nrm[idx[out]]
            if len(pos) <= 6:
                for k in idx[out & ~in_arc[idx]]:
                    bounces.append((ts, float(abs(vn[np.where(idx == k)[0][0]]))))
            # crush -> split (the crush zone gets deeper as the pile grows, so the end accelerates)
            reach = BR * (0.5 + DEEP * math.log2(max(1, len(pos))) / math.log2(CAP))
            zone = np.where(in_arc & (dist > lim - reach) & (cool <= 0))[0]
            sp = np.union1d(idx[in_arc[idx] & (cool[idx] <= 0)], zone)
            if len(sp) and t_cap is None:
                room = CAP - len(pos)
                sp = sp[:max(0, room)]
                newp, newv = [], []
                for k in sp:
                    inward = -nrm[k]
                    tang = np.array([-inward[1], inward[0]])
                    spd = KICK * rng.uniform(0.85, 1.1)
                    v1 = (inward * 0.9 + tang * 0.45) * spd
                    v2 = (inward * 0.9 - tang * 0.45) * spd
                    vel[k] = v1
                    pos[k] += inward * 4 + tang * BR * 0.6
                    newp.append(pos[k] - tang * BR * 1.2)
                    newv.append(v2)
                    cool[k] = COOL
                if newp:
                    pos = np.vstack([pos, newp])
                    vel = np.vstack([vel, newv])
                    cool = np.concatenate([cool, np.full(len(newp), COOL)])
                    base = len(hue)
                    hue = np.concatenate([hue, (np.arange(len(newp)) + base) * 0.61803 % 1.0])
                    events.append((ts, len(pos), len(newp)))
                    if len(pos) >= CAP:
                        t_cap = ts
        # balls that left the screen after the break
        if record:
            frames.append(np.clip(np.round(pos), -2000, 9000).astype(np.int16))
            counts.append(len(hue))
        if not record and fi % 30 == 0 and t > 66 and t_cap is None:
            break
    return dict(frames=frames, hues=hue, events=events, bounces=bounces, t_cap=t_cap, shards_t=shards_t,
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


def auto(out, day_seed):
    """Pick a variant from the day seed, then find a seed whose count reaches CAP at 53-62 s (video > 61 s)."""
    rng = np.random.default_rng(day_seed)
    cap = int(rng.choice([1000, 1500, 2000]))
    pp = dict(CAP=cap, BR={1000: 11.0, 1500: 9.0, 2000: 8.0}[cap], NCRUSH=int(rng.choice([1, 2])),
              OMEGA=float(rng.uniform(1.1, 1.8)), SPAN=math.radians(float(rng.uniform(34, 48))),
              HUE0=float(rng.uniform(0, 1)), DEEP=10.0, COOL=0.4, KICK=float(rng.uniform(650, 820)))
    if pp["NCRUSH"] == 2:
        pp["OMEGA"] *= 0.7
        pp["COOL"] = 0.8
        pp["DEEP"] = 5.0
    for attempt in range(10):
        apply_params(pp)
        tcs = []
        for seed in range(5):
            r = simulate(seed, tmax=72, record=False)
            t1, tc = first_split(r["events"]), r["t_cap"]
            print(attempt, seed, {k: round(v, 2) for k, v in pp.items() if k in ("DEEP", "COOL", "OMEGA")}, t1 and round(t1, 1), tc and round(tc, 1), flush=True)
            tcs.append(tc or 80)
            if t1 and 2 <= t1 <= 10 and tc and 53 <= tc <= 63:
                return run_sim(out, seed)
        med = float(np.median(tcs))
        f = min(1.6, max(0.6, (med / 57.5) ** 0.8))   # >1 means too slow -> speed up
        pp["DEEP"] = float(np.clip(pp["DEEP"] * f, 2, 30))
        pp["COOL"] = float(np.clip(pp["COOL"] / f, 0.2, 1.5))
        pp["OMEGA"] = float(np.clip(pp["OMEGA"] * f ** 0.5, 0.6, 2.4))
    raise SystemExit("no multiball variant found")


def run_sim(out, seed):
    r = simulate(seed)
    np.savez_compressed(os.path.join(out, "sim.npz"), *r["frames"], hues=r["hues"])
    meta = dict(seed=seed, params=current_params(), theme=themes.get()["name"], dur=r["dur"], t_cap=r["t_cap"], shards_t=r["shards_t"], events=r["events"],
                counts=[len(f) for f in r["frames"]], nframes=len(r["frames"]))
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
    NB = 36
    sprites = []
    for b in range(NB):
        S = 4
        rr = int(BR * S)
        sp = Image.new("RGBA", (2 * rr + 4, 2 * rr + 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(sp)
        c = tuple(int(x * 255) for x in colorsys.hsv_to_rgb(b / NB, 0.72, 1.0))
        dk = tuple(int(x * 0.55) for x in c)
        d.ellipse((2, 2, 2 * rr + 2, 2 * rr + 2), fill=dk + (255,))
        d.ellipse((2 + S, 2, 2 * rr + 2 - S * 2, 2 * rr + 2 - S * 2), fill=c + (255,))
        d.ellipse((2 + rr * 0.45, 2 + rr * 0.35, 2 + rr * 0.9, 2 + rr * 0.8), fill=(255, 255, 255, 170))
        sprites.append(sp.resize((sp.width // S, sp.height // S), Image.LANCZOS))
    sw, sh = sprites[0].size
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
            cx = CX + (RAD + 9) * math.cos(am) + math.cos(am) * sp * k
            cy = CY + (RAD + 9) * math.sin(am) + math.sin(am) * sp * k + up * k + 0.5 * G * 0.6 * k * k
            L2 = 2 * math.pi * (RAD + 9) / NS * 0.45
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
            img.alpha_composite(ring)
            if pulse > 0:
                img.alpha_composite(R.with_alpha(ring, 0.6 * pulse))
            img.alpha_composite(crusher(t))
        pos = frames[min(fi, len(frames) - 1)]
        alive = len(pos)
        # after the break the arrays are filtered, so hues no longer line up; keep colours stable by index
        bk = bucket[:alive]
        for (x, y), b in zip(pos, bk):
            img.alpha_composite(sprites[b], (int(x - sw / 2), int(y - sh / 2))) if -sw < x < W and -sh < y < H else None
        if broken:
            col = tuple(int(c * 255) for c in colorsys.hsv_to_rgb((HUE0 + 0.9) % 1.0, 0.55, 1.0))
            shards(img, t, col)
            fl = clamp(1 - (t - st) / 0.25)
            if fl > 0:
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110 * fl))))
        # HUD
        paste_center(img, title, W / 2, 255)
        paste_center(img, sub, W / 2, 322)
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
            unit = text_layer(L["unit"], mont(30, 800), (200, 200, 220), stroke=3)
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
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast",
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
