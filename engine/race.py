"""Colour marble race video ("¿Qué color gana?" / "Which color wins?").

usage:
  python3 engine/race.py OUT_DIR prepare SEED     # physics + ES/EN voices + audio mixes
  python3 engine/race.py OUT_DIR stills LANG
  python3 engine/race.py OUT_DIR render LANG
"""
import json, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import race_sim as S
import themes

W, H, FPS = 1080, 1920, 30
SR = 24000
TOP = 400                          # world y=-400 is image row 0

TXT = {
    "es": dict(voice="em_santa", kl="es", title="¿QUÉ COLOR GANA?", sub="COMENTA TU COLOR ANTES DE LA SALIDA",
               intro="Elige un color… y escríbelo en los comentarios antes de que empiece la carrera.",
               outro="¡Gana el {n}! ¿Acertaste? Comenta si tu color ganó… y síguenos para la próxima carrera.",
               go="¡YA!", win="¡GANA EL {N}!", rank="CLASIFICACIÓN", follow="SÍGUENOS · TÚ DECIDES",
               finish="META", name="CARRERA_COLORES_01_es.mp4"),
    "en": dict(voice="am_santa", kl="en-us", title="WHICH COLOR WINS?", sub="COMMENT YOUR COLOR BEFORE THE START",
               intro="Pick a color… and drop it in the comments before the race starts.",
               outro="{N2} wins! Did you call it? Comment if your color won… and follow for the next race.",
               go="GO!", win="{N} WINS!", rank="FINAL RESULTS", follow="FOLLOW · YOU DECIDE",
               finish="FINISH", name="COLOR_RACE_01_en.mp4"),
}


def cname(i, lang):
    return S.COLORS[i][1] if lang == "es" else S.COLORS[i][2]

# ======================================================================= prepare


def kokoro():
    from kokoro_onnx import Kokoro
    md = os.path.join(HERE, "..", "models")
    return Kokoro(os.path.join(md, "kokoro-v1.0.onnx"), os.path.join(md, "voices-v1.0.bin"))


def trim(a):
    idx = np.where(np.abs(a) > 0.01)[0]
    return a[max(0, idx[0] - 240): idx[-1] + 480].astype(np.float32)


def tone(f, d, dec, amp, sr=44100):
    t = np.arange(int(d * sr)) / sr
    return amp * np.exp(-t / dec) * np.minimum(1, t / 0.003) * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t))


def search(day_seed, tries=12):
    """Find a course + race seed with a 45-55 s race, a close finish, many lead changes, every ball finishing."""
    best = None
    for k in range(tries):
        S.COURSE_SEED = day_seed * 100 + k
        for rs in range(6):
            r = S.simulate(rs, tmax=100)
            st = S.stats(r)
            if st["n_fin"] < S.N or st["t_win"] is None:
                continue
            last = max(r["finish"].values())
            ok = 38 <= st["t_win"] <= 58 and last - st["t_win"] < 22
            score = (st["changes"] + 4 * st["distinct_leaders"]) / (1 + st["margin"])
            print(S.COURSE_SEED, rs, st, round(score, 1), "OK" if ok else "", flush=True)
            if ok and (best is None or score > best[0]):
                best = (score, S.COURSE_SEED, rs)
        if best and best[0] > 10:
            break
    if best is None:
        raise SystemExit("no race found: try another day seed")
    return best[1], best[2]


def prepare(out, seed, course_seed=None):
    import soundfile as sf
    S.COURSE_SEED = course_seed
    r = S.simulate(seed, tmax=100)
    st = S.stats(r)
    np.save(os.path.join(out, "frames.npy"), r["frames"].astype(np.float32))
    segs, pegs, spin = S.course()
    k = kokoro()
    win = r["order"][0]
    TH = themes.get()
    meta = dict(seed=seed, course_seed=course_seed, theme=TH["name"], stats=st, finish={str(a): b for a, b in r["finish"].items()}, order=r["order"],
                FINISH_Y=S.FINISH_Y, events=[(round(a, 4), int(b), float(c), d) for a, b, c, d in r["events"]], lang={})
    for lang, T in TXT.items():
        ia = trim(k.create(T["intro"], voice=T["voice"], speed=1.0, lang=T["kl"])[0])
        nm = cname(win, lang).lower()
        oa = trim(k.create(T["outro"].format(n=nm, N2=nm.capitalize()), voice=T["voice"], speed=1.0, lang=T["kl"])[0])
        i0 = 0.35
        ie = i0 + len(ia) / SR
        t_open = ie + 2.4
        t_win = t_open + r["finish"][win]
        o0 = t_win + 0.9
        oe = o0 + len(oa) / SR
        dur = round(max(oe + 2.2, t_win + 8.0, 61.5), 3)
        meta["lang"][lang] = dict(i0=i0, ie=round(ie, 3), t_open=round(t_open, 3), t_win=round(t_win, 3),
                                  o0=round(o0, 3), oe=round(oe, 3), dur=dur,
                                  intro_cap=T["intro"].upper(), outro_cap=T["outro"].format(n=nm, N2=nm.capitalize()).upper())
        # ---- mix at 44.1k
        A = 44100
        mix = np.zeros(int((dur + 1) * A))

        def add(sig, at):
            i = int(at * A)
            n = min(len(sig), len(mix) - i)
            if n > 0:
                mix[i:i + n] += sig[:n]

        def up(a):
            x = np.linspace(0, len(a) - 1, int(len(a) * A / SR))
            return np.interp(x, np.arange(len(a)), a)
        add(up(ia) * 1.0, i0)
        add(up(oa) * 1.0, o0)
        for kk in range(3):
            add(tone(880, 0.18, 0.06, 0.25), ie + 0.35 + 0.65 * kk)
        add(tone(1760, 0.5, 0.15, 0.3), t_open)
        nz = np.random.default_rng(1).normal(0, 1, int(0.08 * A)) * np.exp(-np.arange(int(0.08 * A)) / A / 0.02) * 0.3
        add(nz, t_open)
        # collision plucks: each ball has its own note
        notes = [themes.note(TH, f) for f in (261.6, 293.7, 329.6, 392.0, 440.0, 523.3, 587.3, 659.3)]
        per = {}
        for ts, i, f, kind in r["events"]:
            per.setdefault(int((t_open + ts) * FPS), []).append((ts, i, f, kind))
        for fi, ev in per.items():
            ev = sorted(ev, key=lambda e: -e[2])[:4]
            for ts, i, f, kind in ev:
                a = min(0.13, f / 9000) * (0.6 if kind == "peg" else 1.0)
                add(tone(notes[i] * (2 if kind == "spin" else 1), 0.25, 0.07, a), t_open + ts)
        # driving beat during the race, swelling towards the finish
        bpm = TH["bpm"]
        beat = 60 / bpm
        tb = t_open
        while tb < t_win:
            sw = 0.5 + 0.5 * (tb - t_open) / max(1, t_win - t_open)
            add(tone(themes.note(TH, 55), 0.22, 0.07, 0.35 * sw), tb)
            add(tone(110, 0.05, 0.01, 0.15 * sw), tb)
            hh = np.random.default_rng(int(tb * 100)).normal(0, 1, int(0.04 * A)) * np.exp(-np.arange(int(0.04 * A)) / A / 0.008) * 0.05 * sw
            add(hh, tb + beat / 2)
            tb += beat
        # fanfare
        for kk, f in enumerate([523.3, 659.3, 784.0, 1046.5]):
            add(tone(themes.note(TH, f), 1.6, 0.6, 0.16), t_win + 0.09 * kk)
        add(tone(65.4, 1.5, 0.5, 0.35), t_win)
        mix = np.tanh(mix * 1.2) / np.tanh(1.2)
        mix = mix[:int(dur * A)]
        wav = os.path.join(out, f"audio_{lang}.wav")
        sf.write(wav, mix.astype(np.float32), A)
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", "192k", os.path.join(out, f"audio_{lang}.mp3")])
        os.remove(wav)
    json.dump(meta, open(os.path.join(out, "race.json"), "w"), ensure_ascii=False)
    print(json.dumps(dict(stats=st, winner=S.COLORS[win][1], es=meta["lang"]["es"]["dur"], en=meta["lang"]["en"]["dur"])))

# ======================================================================= render


def renderer(out, lang):
    os.environ["AOB_OUT"] = os.path.join(out, f"out_{lang}")
    os.makedirs(os.environ["AOB_OUT"], exist_ok=True)
    from PIL import Image, ImageDraw, ImageFilter
    import render as R
    from render import anton, mont, text_layer, glow_text, paste_center, clamp, ease, gradient, radial, WHITE, YEL, AMBER
    T = dict(TXT[lang])
    for k in ("title", "sub"):
        T[k] = os.environ.get(f"RACE_{k.upper()}_{lang.upper()}", T[k])
    meta = json.load(open(os.path.join(out, "race.json"), encoding="utf-8"))
    TH = themes.get(meta.get("theme"))
    L = meta["lang"][lang]
    S.COURSE_SEED = meta.get("course_seed")
    segs, pegs, spin = S.course()
    S.FINISH_Y = meta["FINISH_Y"]
    FY = S.FINISH_Y
    frames = np.load(os.path.join(out, "frames.npy"))
    order = meta["order"]
    finish = {int(a): b for a, b in meta["finish"].items()}
    win = order[0]
    dur = L["dur"]
    nfr = int(round(dur * FPS))
    t_open, t_win = L["t_open"], L["t_win"]

    def simf(fi):
        ts = fi / FPS - t_open
        k = int(round(ts * FPS))
        return frames[min(max(k, 0), len(frames) - 1)], ts

    # ---------- camera (precomputed, smoothed)
    cam = np.zeros(nfr)
    c = -560.0
    cam_max = FY - 1150
    for fi in range(nfr):
        p, ts = simf(fi)
        tgt = -560.0 if ts < 0.3 else float(np.max(p[:, 1])) - 860
        tgt = min(max(tgt, -560.0), cam_max)
        c += (tgt - c) * 0.12
        cam[fi] = c

    # ---------- static course layer
    HH = int(FY + 700 + TOP)
    bgc = gradient((10, 12, 28), (18, 14, 36)).resize((W, 64))
    course = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(course)
    PALS = [((0, 229, 255), (255, 55, 160)), ((255, 179, 0), (0, 200, 255)), ((120, 255, 120), (255, 90, 60)),
            ((190, 120, 255), (255, 214, 10)), ((255, 90, 120), (80, 220, 255))]
    cs_ = meta.get("course_seed")
    CY_, SPC = PALS[0] if cs_ is None else PALS[cs_ % len(PALS)]
    for x1, y1, x2, y2 in segs:
        d.line((x1, y1 + TOP, x2, y2 + TOP), fill=CY_ + (255,), width=12)
        for x, y in ((x1, y1), (x2, y2)):
            d.ellipse((x - 6, y + TOP - 6, x + 6, y + TOP + 6), fill=CY_ + (255,))
    for x, y, r in pegs:
        d.ellipse((x - r, y + TOP - r, x + r, y + TOP + r), fill=(250, 250, 255, 255))
    # finish band
    sq = 30
    for kx in range(0, W, sq):
        for ky in range(2):
            if (kx // sq + ky) % 2 == 0:
                d.rectangle((kx, FY + TOP - sq + ky * sq, kx + sq, FY + TOP + ky * sq), fill=(255, 255, 255, 235))
            else:
                d.rectangle((kx, FY + TOP - sq + ky * sq, kx + sq, FY + TOP + ky * sq), fill=(20, 20, 20, 235))
    glow = course.filter(ImageFilter.GaussianBlur(10))
    course = Image.alpha_composite(glow, course)
    fl = glow_text(T["finish"], anton(64), YEL, glow_r=14)
    course.alpha_composite(fl, (int(W / 2 - fl.width / 2), int(FY + TOP - 2 * sq - fl.height + 18)))
    # gate
    gate = Image.new("RGBA", (W, 30), (0, 0, 0, 0))
    ImageDraw.Draw(gate).rounded_rectangle((60, 4, W - 60, 22), 9, fill=(255, 70, 70, 255))
    gate = Image.alpha_composite(gate.filter(ImageFilter.GaussianBlur(6)), gate)

    # ---------- sprites
    def ball_sprite(col, r):
        Sx = 4
        rr = int(r * Sx)
        sp = Image.new("RGBA", (2 * rr + 8, 2 * rr + 8), (0, 0, 0, 0))
        dd = ImageDraw.Draw(sp)
        dk = tuple(int(x * 0.55) for x in col)
        dd.ellipse((4, 4, 2 * rr + 4, 2 * rr + 4), fill=dk + (255,), outline=(255, 255, 255, 255), width=Sx * 2)
        dd.ellipse((4 + Sx * 3, 4 + Sx * 2, 2 * rr + 4 - Sx * 4, 2 * rr + 4 - Sx * 5), fill=col + (255,))
        dd.ellipse((4 + rr * 0.45, 4 + rr * 0.35, 4 + rr * 0.95, 4 + rr * 0.85), fill=(255, 255, 255, 180))
        return sp.resize((sp.width // Sx, sp.height // Sx), Image.LANCZOS)
    balls = [ball_sprite(c[0], S.BR + 1) for c in S.COLORS]
    trail = [ball_sprite(c[0], S.BR * 0.7) for c in S.COLORS]
    dots = [ball_sprite(c[0], 24) for c in S.COLORS]
    mini = [ball_sprite(c[0], 20) for c in S.COLORS]
    big = [ball_sprite(c[0], 70) for c in S.COLORS]
    crown = None
    try:
        from PIL import ImageFont
        f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10, 10), "👑", font=f, embedded_color=True)
        im = im.crop(im.getbbox())
        crown = im.resize((48, int(48 * im.height / im.width)), Image.LANCZOS)
    except Exception:
        pass

    # ---------- HUD + captions
    title = text_layer(T["title"], themes.title_font(TH, 70), WHITE, stroke=4)
    sub = text_layer(T["sub"], mont(28, 700), tuple(TH["accent"]), stroke=3)

    def hud(img, t):
        paste_center(img, title, W / 2, 255)
        paste_center(img, sub, W / 2, 322)
    R.draw_hud = hud
    R.DUR = dur
    R.CAPS.clear()
    for s0, e0, cap in ((L["i0"], L["ie"], L["intro_cap"]), (L["o0"], L["oe"], L["outro_cap"])):
        words = cap.split()
        lens = [len(w) + 1 for w in words]
        acc, wt = 0, []
        for ln in lens:
            wt.append(s0 + (e0 - s0) * acc / sum(lens)); acc += ln
        chunks, cur = [], []
        for w in words:
            if cur and len(" ".join(cur + [w])) > 24:
                chunks.append(cur); cur = []
            cur.append(w)
        chunks.append(cur)
        idx = 0
        for ch in chunks:
            ce = wt[idx + len(ch)] if idx + len(ch) < len(words) else e0 + 0.5
            R.CAPS.append((wt[idx], ce, ch, wt[idx: idx + len(ch)]))
            idx += len(ch)

    # ranking bar: order by finish then progress; slot positions smoothed
    slot_x = np.full(S.N, 540.0)
    slots = {}

    def ranking(p, ts):
        fin = [i for i in sorted(finish, key=finish.get) if finish[i] <= ts]
        rest = sorted([i for i in range(S.N) if i not in fin], key=lambda i: -p[i, 1])
        return fin + rest
    sx = {}
    cur = np.array([540 + (k - 3.5) * 98 for k in range(S.N)])
    for fi in range(nfr):
        p, ts = simf(fi)
        rk = ranking(p, ts)
        tgt = np.zeros(S.N)
        for k, i in enumerate(rk):
            tgt[i] = 540 + (k - 3.5) * 98
        if fi == 0:
            cur = tgt.copy()
        cur = cur + (tgt - cur) * 0.25
        sx[fi] = (cur.copy(), rk[0])

    legend = Image.new("RGBA", (900, 250), (0, 0, 0, 0))
    ld = ImageDraw.Draw(legend)
    ld.rounded_rectangle((0, 0, 899, 249), 30, fill=(10, 10, 20, 200), outline=(255, 255, 255, 90), width=3)
    for k in range(S.N):
        cx = 115 + (k % 4) * 225
        cy = 70 + (k // 4) * 110
        legend.alpha_composite(dots[k], (int(cx - dots[k].width / 2), int(cy - dots[k].height / 2)))
        nl = text_layer(cname(k, lang), mont(26, 800), S.COLORS[k][0], stroke=3, pad=6)
        legend.alpha_composite(nl, (int(cx - nl.width / 2), int(cy + 30)))
    bar = Image.new("RGBA", (860, 92), (0, 0, 0, 0))
    ImageDraw.Draw(bar).rounded_rectangle((0, 0, 859, 91), 46, fill=(10, 10, 20, 190))
    wname = cname(win, lang)
    banner = glow_text(T["win"].format(N=wname), anton(110 if len(wname) < 7 else 92), S.COLORS[win][0], glow_r=22)
    rank_t = text_layer(T["rank"], anton(60), WHITE, stroke=4)
    follow = text_layer(T["follow"], mont(36, 800), AMBER, stroke=4)
    rows = []
    for k, i in enumerate(order):
        row = Image.new("RGBA", (560, 60), (0, 0, 0, 0))
        rd = ImageDraw.Draw(row)
        rd.rounded_rectangle((0, 0, 559, 59), 28, fill=(255, 255, 255, 40 if k else 90))
        nt = text_layer(f"{k + 1}º" if lang == "es" else f"#{k + 1}", anton(46), YEL if k == 0 else WHITE, stroke=3, pad=4)
        row.alpha_composite(nt, (20, (60 - nt.height) // 2))
        row.alpha_composite(mini[i], (120, (60 - mini[i].height) // 2))
        nm = text_layer(cname(i, lang), anton(44), S.COLORS[i][0], stroke=3, pad=4)
        row.alpha_composite(nm, (195, (60 - nm.height) // 2))
        rows.append(row)
    rng = np.random.default_rng(4)
    conf = [(rng.uniform(0, W), rng.uniform(-400, 0), rng.uniform(-120, 120), rng.uniform(250, 520), rng.integers(0, S.N), rng.uniform(0, 6)) for _ in range(140)]

    bgfull = themes.background(TH, (0.3, 0.35), (0.75, 0.7))
    bgfull.alpha_composite(themes.pattern(TH, height=H).crop((0, 0, W, H)))

    def frame(fi):
        t = fi / FPS
        p, ts = simf(fi)
        cy = cam[fi]
        img = bgfull.copy()
        y0 = int(cy + TOP)
        crop = course.crop((0, y0, W, y0 + H))
        img.alpha_composite(crop)
        # spinners
        dd = ImageDraw.Draw(img)
        for spn in spin:
            x1, y1, x2, y2, _ = S.spinner_seg(spn, max(0, ts))
            dd.line((x1, y1 - cy, x2, y2 - cy), fill=SPC + (255,), width=14)
            (cx_, cy_), *_ = spn
            dd.ellipse((cx_ - 14, cy_ - cy - 14, cx_ + 14, cy_ - cy + 14), fill=(255, 255, 255, 255))
        if ts < 0:
            img.alpha_composite(gate, (0, int(160 + S.BR + 2 - cy - 15)))
        elif ts < 0.35:
            g2 = gate.crop((0, 0, W, 30))
            off = int(ease(ts / 0.35) * 600)
            img.alpha_composite(g2.crop((0, 0, W // 2, 30)), (-off, int(160 + S.BR + 2 - cy - 15)))
            img.alpha_composite(g2.crop((W // 2, 0, W, 30)), (W // 2 + off, int(160 + S.BR + 2 - cy - 15)))
        # trails then balls
        k0 = int(round(ts * FPS))
        for back in (6, 4, 2):
            kk = min(max(k0 - back, 0), len(frames) - 1)
            if ts > 0:
                for i in range(S.N):
                    x, y = frames[kk][i]
                    tr = R.with_alpha(trail[i], 0.12 + 0.05 * (6 - back))
                    img.alpha_composite(tr, (int(x - tr.width / 2), int(y - cy - tr.height / 2))) if -40 < y - cy < H + 40 else None
        for i in range(S.N):
            x, y = p[i]
            if -40 < y - cy < H + 40:
                img.alpha_composite(balls[i], (int(x - balls[i].width / 2), int(y - cy - balls[i].height / 2)))
        # ranking bar
        if t < t_win + 1.2:
            a = clamp((t - t_open + 0.6) / 0.4) * (1 - clamp((t - t_win - 0.6) / 0.5))
            if a > 0:
                paste_center(img, bar, W / 2, 400, a)
                xs, lead = sx[fi]
                for i in range(S.N):
                    paste_center(img, dots[i], xs[i], 400, a)
                if crown is not None:
                    paste_center(img, crown, xs[lead], 352, a)
        # intro legend + countdown
        if t < t_open + 0.6:
            a = clamp(t / 0.4) * (1 - clamp((t - t_open) / 0.5))
            paste_center(img, legend, W / 2, 1140, a)
        for kk, lab in enumerate(["3", "2", "1"]):
            tc = L["ie"] + 0.35 + 0.65 * kk
            if tc <= t < tc + 0.62:
                k = (t - tc) / 0.62
                lay = glow_text(lab, anton(int(260 * (1.25 - 0.25 * ease(min(1, k * 3))))), WHITE, glow_r=24)
                paste_center(img, lay, W / 2, 820, 1 - clamp((k - 0.7) / 0.3))
        if t_open <= t < t_open + 0.8:
            k = (t - t_open) / 0.8
            lay = glow_text(T["go"], anton(int(240 * (1 + 0.2 * k))), (48, 209, 88), glow_r=26)
            paste_center(img, lay, W / 2, 820, 1 - clamp((k - 0.6) / 0.4))
        # winner + ranking
        if t >= t_win:
            k = t - t_win
            for x0, y0_, vx, vy, ci, rot in conf:
                x = x0 + vx * k
                y = y0_ + vy * k + 120 * k * k
                if 0 < y < H:
                    dd.rectangle((x, y, x + 12, y + 7 + 5 * math.sin(rot + k * 8)), fill=S.COLORS[ci][0] + (255,))
            shade = clamp((k - 1.6) / 0.5)
            if shade > 0:
                img.alpha_composite(Image.new("RGBA", (W, H), (8, 8, 18, int(220 * shade))))
            mv = ease(clamp((k - 1.6) / 0.5))
            bk = clamp(k / 0.3)
            s = 0.4 + 0.6 * ease(bk) + 0.08 * math.sin(k * 6) * (1 - mv)
            bb = big[win].resize((int(big[win].width * s), int(big[win].height * s)), Image.LANCZOS)
            paste_center(img, bb, W / 2, 640 - 160 * mv, bk)
            bs = banner.resize((int(banner.width * (1 - 0.35 * mv)), int(banner.height * (1 - 0.35 * mv))), Image.LANCZOS)
            paste_center(img, bs, W / 2, 820 - 260 * mv, bk)
            if k > 1.9:
                paste_center(img, rank_t, W / 2, 650, clamp((k - 1.9) / 0.3))
                for j, row in enumerate(rows):
                    a = clamp((k - 2.1 - 0.12 * j) / 0.25)
                    if a > 0:
                        paste_center(img, row, W / 2 + 40 * (1 - ease(a)), 722 + 66 * j, a)
                paste_center(img, follow, W / 2, 1262, clamp((k - 3.4) / 0.4))
        # finishing
        arr = np.asarray(img.convert("RGB")).astype(np.float32)
        arr = arr * R.VIG + R.GRAIN[0] * 0.6
        im2 = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
        R.draw_hud(im2, t)
        R.draw_caption(im2, t)
        out_ = np.asarray(im2.convert("RGB")).astype(np.float32)
        if t > dur - 0.5:
            out_ *= clamp((dur - t) / 0.5)
        return out_.clip(0, 255).astype(np.uint8)
    return frame, dict(L=L, nfr=nfr, dur=dur, meta=meta)


def stills(out, lang):
    from PIL import Image
    frame, info = renderer(out, lang)
    L = info["L"]
    o = os.path.join(out, f"out_{lang}")
    picks = [L["i0"] + 1.5, L["ie"] + 0.5, L["t_open"] + 0.3, L["t_open"] + 4, L["t_open"] + 9, L["t_open"] + 14,
             L["t_open"] + 19, L["t_open"] + 24, L["t_win"] - 0.4, L["t_win"] + 0.8, L["t_win"] + 3.6, info["dur"] - 0.8]
    shots = []
    for tt in picks:
        pth = os.path.join(o, f"still_{tt:06.2f}.jpg")
        Image.fromarray(frame(int(tt * FPS))).save(pth, quality=88)
        shots.append(pth)
    cols, w = 6, 300
    h = w * 16 // 9
    sheet = Image.new("RGB", (cols * w, 2 * h), (17, 17, 17))
    for k, pth in enumerate(shots):
        sheet.paste(Image.open(pth).resize((w, h), Image.LANCZOS), ((k % cols) * w, (k // cols) * h))
    sheet.save(os.path.join(o, "review.jpg"), quality=88)
    print(os.path.join(o, "review.jpg"), [round(x, 2) for x in picks])


_FR = None


def _chunk(args):
    out, lang, ci, f0, f1 = args
    global _FR
    if _FR is None:
        _FR = renderer(out, lang)[0]
    o = os.path.join(out, f"out_{lang}")
    tmp, fin = os.path.join(o, f"scene_{ci:02d}.tmp.mp4"), os.path.join(o, f"scene_{ci:02d}.mp4")
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast",
                           "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        pr.stdin.write(_FR(fi).tobytes())
    pr.stdin.close()
    if pr.wait() == 0:
        os.replace(tmp, fin)
    return fin


def render_all(out, lang):
    from multiprocessing import Pool
    meta = json.load(open(os.path.join(out, "race.json"), encoding="utf-8"))
    dur = meta["lang"][lang]["dur"]
    nf = int(round(dur * FPS))
    o = os.path.join(out, f"out_{lang}")
    os.makedirs(o, exist_ok=True)
    jobs = [(out, lang, i, f0, min(nf, f0 + 150)) for i, f0 in enumerate(range(0, nf, 150))]
    with Pool(2) as pool:
        for f in pool.imap_unordered(_chunk, jobs):
            print("done", f, flush=True)
    with open(os.path.join(o, "list.txt"), "w") as fh:
        for j in jobs:
            fh.write(f"file 'scene_{j[2]:02d}.mp4'\n")
    vo = os.path.join(o, "video_only.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(o, "list.txt"), "-c", "copy", vo])
    final = os.path.join(out, os.environ.get("RACE_NAME_" + lang.upper(), TXT[lang]["name"]))
    tmp = final[:-4] + ".tmp.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", os.path.join(out, f"audio_{lang}.mp3"),
                           "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                           "-t", f"{nf / FPS:.3f}", "-movflags", "+faststart", tmp])
    os.replace(tmp, final)
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                               "stream=codec_name,pix_fmt,width,height,r_frame_rate:format=duration,size", "-of", "json", final]))
    v = [s for s in info["streams"] if s["codec_name"] == "h264"][0]
    a = [s for s in info["streams"] if s["codec_name"] == "aac"]
    mb = int(info["format"]["size"]) / 1e6
    d = float(info["format"]["duration"])
    ok = (v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"]) == (1080, 1920, "yuv420p", "30/1") and a and mb < 50 and abs(d - nf / FPS) < 0.1
    print(json.dumps(dict(file=final, ok=bool(ok), size_mb=round(mb, 1), duration=d)))


if __name__ == "__main__":
    out, mode = os.path.abspath(sys.argv[1]), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if mode == "prepare":
        prepare(out, int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None)
    elif mode == "auto":
        cs, rs = search(int(sys.argv[3]))
        prepare(out, rs, cs)
    elif mode == "stills":
        stills(out, sys.argv[3])
    elif mode == "render":
        render_all(out, sys.argv[3])
