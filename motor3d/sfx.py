"""Banda de efectos sintetizada (sin archivos externos) mezclada bajo la voz.
En shots.js: sfx: [['amb','taller'], ['whoosh',t], ['impact',t,ganancia], ...]. Nombres: ver EFFECTS y AMB."""
import subprocess, numpy as np, soundfile as sf
S = 48000


def T(d): return np.arange(int(d * S)) / S


def filt(x, lo, hi):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / S)
    F *= 1 / (1 + (f / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1)) ** 4))
    return np.fft.irfft(F, len(x))


rng = np.random.default_rng(3)
def nz(d): return rng.standard_normal(int(d * S))
def dec(x, k): return x * np.exp(-np.arange(len(x)) / S * k)
def norm(x): return x / (np.abs(x).max() + 1e-9)


def rev(x, d=1.6, w=.35):
    n = int(d * S); ir = filt(dec(rng.standard_normal(n), 5 / d), 200, 4500); ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n; y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m) * w; y[:len(x)] += x * (1 - w); return y


def whoosh(d=.45): x = T(d); return norm(filt(nz(d), 500, 5200) * np.sin(np.pi * x / d) ** 2.5)
def impact(): x = T(1.4); return norm(rev(np.sin(2 * np.pi * (40 * x + 7 * (1 - np.exp(-x * 9)))) * np.exp(-x * 3.6) + dec(filt(nz(1.4), 40, 1200), 11) * .5, 1.5, .4))
def pop(): x = T(.12); return norm(np.sin(2 * np.pi * (420 * x + 2600 * x * x)) * np.exp(-x * 32))
def ding(): x = T(1.2); return norm(sum(np.sin(2 * np.pi * f * x) * a for f, a in ((1318.5, 1), (1976, .6), (2637, .3))) * np.exp(-x * 5))
def coin(): x = T(.6); y = np.where(x < .07, np.sin(2 * np.pi * 988 * x), np.sin(2 * np.pi * 1319 * x)); return norm(y * np.exp(-x * 6))
def click(): return norm(dec(filt(nz(.07), 1500, 7000), 200) + dec(np.sin(2 * np.pi * 700 * T(.07)), 150) * .5)
def metal(): x = T(.9); return norm(rev(sum(np.sin(2 * np.pi * f * x + f) * a for f, a in ((523, 1), (1187, .8), (1893, .6), (2741, .5), (3907, .3))) * np.exp(-x * 9) + dec(filt(nz(.9), 1500, 8000), 40), 1.0, .3))
def creak():
    x = T(1.1); f = 150 + 90 * np.sin(2 * np.pi * .8 * x) + 25 * np.sin(2 * np.pi * 7 * x); ph = np.cumsum(f) / S
    return norm(filt(((ph % 1) < .12) * 1.0 - .12, 350, 2600) * np.sin(np.pi * x / 1.1) ** .6)
def paper(): d = .5; x = T(d); return norm(filt(nz(d), 2200, 9000) * (np.abs(np.sin(2 * np.pi * 9 * x)) ** 2) * np.sin(np.pi * x / d))
def riser(d=.8): x = T(d); return norm(filt(nz(d), 500, 6500) * (x / d) ** 3)
def heart(): x = T(.6); y = np.sin(2 * np.pi * 50 * x) * np.exp(-x * 16); y[int(.18 * S):] += .7 * y[:len(y) - int(.18 * S)]; return norm(y)
def engine(d=2.2, a=26, b=52):
    x = T(d); f = a + (b - a) * np.clip(x / (d * .35), 0, 1) * (1 - .25 * np.clip((x - d * .5) / (d * .5), 0, 1)); ph = 2 * np.pi * np.cumsum(f) / S
    y = np.tanh(sum(np.sin(k * ph + k) / k ** .75 for k in range(1, 14)) * 1.4) + filt(nz(d), 60, 700) * 2.2 * (.5 + .5 * np.sin(ph * .5))
    return norm(filt(y, 40, 1500) * np.minimum(1, x / .08) * np.minimum(1, (d - x) / .5))
def ignition(): x = T(.9); y = filt(nz(.9), 200, 1800) * (.35 + .65 * (np.sin(2 * np.pi * 9.5 * x) > 0)); return np.concatenate([norm(y) * .6, engine(2.0)])
def pass_by(d=1.8): x = T(d); f = 105 * np.where(x < d / 2, 1.12, .9); f = np.convolve(np.pad(f, 4000, 'edge'), np.ones(8000) / 8000, 'same')[4000:-4000]; ph = 2 * np.pi * np.cumsum(f) / S; y = np.tanh(sum(np.sin(k * ph) / k ** .8 for k in range(1, 12))) + filt(nz(d), 200, 2500) * 1.5; return norm(filt(y, 60, 2600) / (1 + ((x - d / 2) / .22) ** 2))
def horn(): x = T(.5); return norm(np.tanh(sum(np.sin(2 * np.pi * f * k * x) / k for f in (392, 494) for k in range(1, 8))) * np.minimum(1, x / .01) * np.minimum(1, (.5 - x) / .05))
def ratchet(): y = np.zeros(int(.6 * S)); c = click(); [y.__setitem__(slice(i, i + len(c)), y[i:i + len(c)] + c[:len(y[i:i + len(c)])]) for i in (np.arange(9) * .055 * S).astype(int)]; return norm(y)
def alarm(): x = T(.9); return norm(np.sign(np.sin(2 * np.pi * 988 * x)) * ((x * 8 % 1) < .5) * ((x % .45) < .34))
def crowd(d=2.2): x = T(d); return norm(filt(nz(d), 300, 2600) * (.6 + .4 * np.sin(x * 23) * np.sin(x * 17)) * np.sin(np.pi * np.clip(x / d, 0, 1)) ** .7)
def gavel(): return norm(rev(np.concatenate([dec(filt(nz(.16), 200, 2600), 60), dec(filt(nz(.4), 200, 2600), 45)]), 1.4, .3))
def tick(): return norm(dec(filt(nz(.05), 1800, 6000), 260))
def spark(): return norm(filt(nz(.5), 3000, 12000) * (rng.random(int(.5 * S)) > .985) * 1.0 + dec(filt(nz(.5), 3000, 9000), 9) * .25)
EFFECTS = {k: v for k, v in globals().items() if callable(v) and k in
           "whoosh impact pop ding coin click metal creak paper riser heart engine ignition pass_by horn ratchet alarm crowd gavel tick spark".split()}
GAIN = dict(whoosh=.16, impact=.45, pop=.16, ding=.12, coin=.1, click=.25, metal=.2, creak=.14, paper=.14, riser=.13, heart=.4,
            engine=.22, ignition=.26, pass_by=.26, horn=.12, ratchet=.16, alarm=.07, crowd=.12, gavel=.4, tick=.12, spark=.2)


def amb(kind, N):
    t = np.arange(N) / S
    pad = lambda fs: sum(np.sin(2 * np.pi * f * t + 2 * np.sin(t * .23 + f)) * a for f, a in fs)
    wind = filt(rng.standard_normal(N), 180, 800) * (.55 + .45 * np.sin(t * .7) * np.sin(t * .31 + 1))
    if kind == "misterio": return norm(pad([(55, 1), (82.4, .5), (58.3, .4), (164.8, .12)])) * .055 + norm(wind) * .04
    if kind == "calido": return norm(pad([(110, 1), (164.8, .7), (220, .5), (277.2, .35), (329.6, .25)]) * (.75 + .25 * np.sin(t * .8))) * .04
    if kind == "taller": return norm(pad([(98, 1), (146.8, .6), (196, .35), (246.9, .18)]) * (.75 + .25 * np.sin(t * .7))) * .035 + norm(wind) * .018
    if kind == "viento": return norm(wind) * .06
    return np.zeros(N)


def ritmo(N, bpm=92, t0=0.0):
    """Percusión suave de fondo (bombo + caja de escobilla)."""
    y = np.zeros(N); b = 60 / bpm; k = np.sin(2 * np.pi * (52 * T(.3) + 4 * (1 - np.exp(-T(.3) * 30)))) * np.exp(-T(.3) * 14); h = dec(filt(nz(.08), 5000, 12000), 60)
    n = 0
    while t0 + n * b / 2 < N / S - .4:
        i = int((t0 + n * b / 2) * S); s = (norm(k) * .13 if n % 4 == 0 else 0 * k) if n % 2 == 0 else norm(h) * .025
        m = min(len(s), N - i); y[i:i + m] += s[:m]; n += 1
    return y


def build(voice_mp3, dur, events, out_wav):
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", voice_mp3, "-ar", str(S), "-ac", "1", "-f", "f32le", "-"])
    v = np.frombuffer(raw, np.float32).astype(float); N = int(round(dur * S)); v = np.pad(v, (0, max(0, N - len(v))))[:N]
    L = np.zeros((N, 2)); r = np.random.default_rng(1)
    for e in events:
        if e[0] == "amb": a = amb(e[1], N) * (e[2] if len(e) > 2 else 1); L += a[:, None]; continue
        if e[0] == "ritmo": L += ritmo(N, e[1] if len(e) > 1 else 92)[:, None]; continue
        name, t = e[0], float(e[1])
        if name not in EFFECTS: raise SystemExit(f"efecto desconocido: {name}. Hay: {', '.join(sorted(EFFECTS))}, amb, ritmo")
        x = EFFECTS[name]() * GAIN[name] * (e[2] if len(e) > 2 else 1); i = int(max(0, t) * S); m = min(len(x), N - i)
        if m <= 0: continue
        p = r.uniform(-.35, .35); L[i:i + m, 0] += x[:m] * np.cos((p + 1) * np.pi / 4) * 1.35; L[i:i + m, 1] += x[:m] * np.sin((p + 1) * np.pi / 4) * 1.35
    env = np.sqrt(np.convolve(v ** 2, np.ones(4800) / 4800, "same")); env /= env.max() + 1e-9
    L *= (1 - .45 * np.clip(env * 3, 0, 1))[:, None]
    f = np.ones(N); f[-3600:] = np.linspace(1, 0, 3600)
    sf.write(out_wav, np.tanh((L + (norm(v) * .8)[:, None]) * f[:, None] * .95), S)
