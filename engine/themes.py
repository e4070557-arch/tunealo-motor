"""Visual/sound themes shared by the quick formats (polls, race, multiball).

Pick one per video with the THEME env var (or the spec's "theme" key in polls). Each daily video should use a theme
different from the last few ones (see OPERACION_EXTRA.md), so consecutive videos don't look alike in the feed.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
GF = "/usr/share/fonts/truetype/google-fonts/ofl"
FONTS = {
    "anton": f"{GF}/anton/Anton-Regular.ttf",
    "archivo": f"{GF}/archivoblack/ArchivoBlack-Regular.ttf",
    "inter": "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf",
    "fira": None,   # resolved below (Fira Sans Black)
}
for p in ("/usr/share/fonts/truetype/firasans/FiraSans-Black.ttf", "/usr/share/fonts/opentype/firasans/FiraSans-Black.otf",
          f"{GF}/firasans/FiraSans-Black.ttf"):
    if os.path.exists(p):
        FONTS["fira"] = p
        break
if FONTS["fira"] is None:
    FONTS["fira"] = FONTS["archivo"]

THEMES = {
    #           bg top        bg bottom     glow 1         glow 2         option A        option B        accent         pattern     font       key bpm
    "neon":   dict(top=(10, 12, 26), bot=(16, 20, 40), g1=(90, 60, 20), g2=(20, 45, 100), A=(255, 179, 0), B=(64, 140, 255),
                   accent=(255, 179, 0), pattern="questions", font="anton", key=0, bpm=128),
    "sunset": dict(top=(48, 14, 40), bot=(110, 40, 46), g1=(160, 70, 30), g2=(90, 30, 110), A=(255, 170, 60), B=(140, 110, 255),
                   accent=(255, 200, 120), pattern="circles", font="archivo", key=3, bpm=118),
    "ocean":  dict(top=(3, 28, 52), bot=(4, 74, 96), g1=(10, 120, 140), g2=(20, 60, 140), A=(255, 205, 70), B=(0, 225, 200),
                   accent=(120, 240, 230), pattern="bubbles", font="inter", key=-2, bpm=110),
    "candy":  dict(top=(120, 40, 110), bot=(220, 90, 120), g1=(255, 160, 120), g2=(140, 80, 220), A=(255, 230, 90), B=(90, 210, 255),
                   accent=(255, 240, 150), pattern="dots", font="fira", key=5, bpm=132),
    "forest": dict(top=(8, 32, 20), bot=(18, 66, 38), g1=(90, 120, 20), g2=(10, 80, 70), A=(255, 205, 0), B=(240, 100, 70),
                   accent=(220, 240, 120), pattern="stripes", font="anton", key=-4, bpm=104),
    "space":  dict(top=(2, 2, 12), bot=(18, 6, 40), g1=(70, 20, 110), g2=(10, 40, 110), A=(255, 120, 200), B=(80, 200, 255),
                   accent=(200, 170, 255), pattern="stars", font="inter", key=2, bpm=124),
    "retro":  dict(top=(34, 22, 12), bot=(70, 38, 22), g1=(150, 80, 20), g2=(20, 90, 90), A=(255, 140, 0), B=(0, 190, 175),
                   accent=(255, 200, 90), pattern="grid", font="archivo", key=-5, bpm=116),
}
NAMES = list(THEMES)


def get(name=None):
    name = name or os.environ.get("THEME") or "neon"
    if name not in THEMES:
        name = "neon"
    t = dict(THEMES[name])
    t["name"] = name
    return t


def title_font(theme, size):
    path = FONTS.get(theme["font"]) or FONTS["anton"]
    # wide fonts read bigger: scale them down a bit so layouts tuned for Anton still fit
    k = {"anton": 1.0, "archivo": 0.78, "inter": 0.84, "fira": 0.86}.get(theme["font"], 1.0)
    return ImageFont.truetype(path, max(10, int(size * k)))


def _grad(top, bot, h=H):
    t = np.linspace(0, 1, h)[:, None, None]
    g = np.array(top, float)[None, None, :] * (1 - t) + np.array(bot, float)[None, None, :] * t
    return Image.fromarray(np.repeat(g, W, axis=1).astype(np.uint8), "RGB")


def _radial(base, c, r, col, s):
    hh = base.height
    yy, xx = np.mgrid[0:hh, 0:W]
    d = np.sqrt((xx - c[0]) ** 2 + (yy - c[1]) ** 2) / r
    m = np.clip(1 - d, 0, 1) ** 2 * s
    arr = np.asarray(base).astype(float)
    arr = arr * (1 - m[..., None]) + np.array(col, float)[None, None, :] * m[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


def background(theme, glow1=(0.25, 0.32), glow2=(0.8, 0.58)):
    bg = _grad(theme["top"], theme["bot"])
    bg = _radial(bg, (W * glow1[0], H * glow1[1]), 700, theme["g1"], 0.55)
    bg = _radial(bg, (W * glow2[0], H * glow2[1]), 700, theme["g2"], 0.6)
    return bg.convert("RGBA")


def pattern(theme, height=H + 400, seed=11):
    """Faint decorative layer (taller than the screen so it can drift)."""
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    kind = theme["pattern"]
    wa = lambda lo, hi: int(rng.uniform(lo, hi))
    if kind == "questions":
        f = ImageFont.truetype(FONTS["anton"], 120)
        for _ in range(26):
            s = rng.uniform(0.5, 1.25)
            q = Image.new("RGBA", (120, 170), (0, 0, 0, 0))
            ImageDraw.Draw(q).text((20, 0), "?", font=f, fill=(255, 255, 255, wa(10, 26)))
            q = q.resize((int(120 * s), int(170 * s))).rotate(rng.uniform(-25, 25), expand=True, resample=Image.BICUBIC)
            lay.alpha_composite(q, (wa(-40, W - 40), wa(0, height - 100)))
    elif kind == "circles":
        for _ in range(18):
            r = wa(40, 180); x = wa(0, W); y = wa(0, height)
            d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, wa(12, 28)), width=wa(4, 10))
    elif kind == "bubbles":
        for _ in range(60):
            r = wa(6, 40); x = wa(0, W); y = wa(0, height)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, wa(8, 22)))
    elif kind == "dots":
        for y in range(0, height, 70):
            for x in range(0 if (y // 70) % 2 else 35, W, 70):
                d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(255, 255, 255, 22))
    elif kind == "stripes":
        for k in range(-height, W + height, 140):
            d.line((k, 0, k + height, height), fill=(255, 255, 255, 14), width=40)
    elif kind == "stars":
        for _ in range(220):
            x = wa(0, W); y = wa(0, height); r = rng.choice([1, 1, 2, 3])
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, wa(60, 200)))
    elif kind == "grid":
        for y in range(0, height, 90):
            d.line((0, y, W, y), fill=(255, 255, 255, 16), width=3)
        for x in range(0, W, 90):
            d.line((x, 0, x, height), fill=(255, 255, 255, 16), width=3)
    return lay


def note(theme, base_hz):
    """Shift a frequency to the theme's key (semitones)."""
    return base_hz * 2 ** (theme["key"] / 12)
