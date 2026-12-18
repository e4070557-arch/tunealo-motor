"""The opening of a video is never a repeat of an earlier one: not in the text, not in the picture.
Used by every format: Tunealo/Junker (engine/episode.py), Reinicio/Reboot (reboot/episode.py), the
21:00 polls ¿Qué prefieres? / ¿Verdad o mentira? (engine/wyr.py) and the divulgación videos (engine/divul.py,
key of the first scene = (world, obj)).

usage: python3 tools/check_opening.py <video dir> LANG          # text + structure rules only
The engines run it themselves: `voice` stops before generating the voice if the text/structure rules fail;
`stills` renders the first seconds and adds the visual rule (prints "opening_ok"); `render` refuses if it fails.

Rules, against every earlier video of the same series and language:
  1. The first spoken line never uses an old fixed opening («Día N de treinta», «Siete y catorce»...) and never
     starts with the same 3 words as an earlier first line.
  2. No line of the opening window (the first ~35 words, at least 4 lines; polls: intro + question 1) repeats word
     for word a line of an earlier opening window.
  3. The first scene is not a fixed one (Tunealo: `intro`) and its layout key — (type, bg, cam) for episodes,
     (intro layout, theme) for polls — differs from the first scene of each of the 7 previous videos.
  4. Visual: frames at 0.2, 1, 2 and 3 s (picture only, no header or subtitles) differ by at least MIN_DIFF from
     the same frames of every earlier video (`opening_LANG.npy`, saved next to the spec).
"""
import glob, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD_FIXED = re.compile(r"^((dia|day)\s+\S+\s+(de|of)\s+(treinta|thirty)\b|siete y catorce\b|seven fourteen\b)")
WINDOW_WORDS = 35
LAST_N = 7
OPENING_TIMES = (0.2, 1.0, 2.0, 3.0)
CROP = (0, 400, 1080, 1290)
SMALL = (54, 45)
MIN_DIFF = 0.10
POLL_FORMATS = ("queprefieres", "verdadmentira", "qc")   # qc: TikTok corto de las 15:30 (desde el 18-12 también se compara)


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9']+", s))


def first_words(s, n=3):
    return " ".join(norm(s).split()[:n])


def load(d, lang):
    try:
        return json.load(open(os.path.join(d, f"spec_{lang}.json"), encoding="utf-8"))
    except Exception:
        return None


def is_poll(spec):
    return "questions" in spec


def number(spec):
    n = spec.get("day", spec.get("episode"))
    return n if isinstance(n, int) else None


def is_divul(spec):
    return spec.get("format") in ("divulgacion", "cohete")


def lines(spec):
    if is_poll(spec):
        return [spec.get("intro", {}).get("say", "")] + [q["q"] for q in spec.get("questions", [])[:1]]
    if is_divul(spec):
        out = []
        for sc in spec.get("scenes", []):
            out += [p for p in re.split(r"(?<=[.!?…])\s+", sc.get("say", "").strip()) if p]
        return out
    return list(spec.get("phrases", []))


def window(spec):
    ls = lines(spec)
    if is_poll(spec):
        return ls
    out, n = [], 0
    for t in ls:
        if len(out) >= 4 and n >= WINDOW_WORDS:
            break
        out.append(t)
        n += len(t.split())
    return out


def first_key(spec):
    if is_poll(spec):
        return ("poll", spec.get("intro", {}).get("layout", "cards"), spec.get("theme"))
    sc = (spec.get("scenes") or [{}])[0]
    if spec.get("format") == "cohete":
        return ("cohete", sc.get("world", "garaje"), sc.get("cam"), sc.get("rocket", "after"))
    if is_divul(spec):
        return ("divul", sc.get("world"), sc.get("obj"))
    return (sc.get("type"), sc.get("bg", "workshop"), sc.get("cam", "wide"))


def banned_first(spec, d):
    if is_poll(spec) or is_divul(spec) or "reboot" in os.path.abspath(d).split(os.sep):
        return set()
    return {"intro"}


def previous(d, lang, spec):
    """Earlier videos of the same series/language, oldest first: [(dir, spec)]."""
    d = os.path.abspath(d)
    root = os.path.dirname(d)
    if is_poll(spec):
        order = []
        try:
            hist = json.load(open(os.path.join(ROOT, "state", "extra.json"), encoding="utf-8")).get("history", [])
        except Exception:
            hist = []
        for h in hist:
            if h.get("format") in POLL_FORMATS and h.get("folder"):
                p = os.path.abspath(os.path.join(ROOT, h["folder"]))
                if p not in order:
                    order.append(p)
        if d in order:
            order = order[:order.index(d)]
        out = [(p, load(p, lang)) for p in order]
        return [(p, s) for p, s in out if s and is_poll(s)]
    n = number(spec)
    out = []
    for p in glob.glob(os.path.join(root, "*", f"spec_{lang}.json")):
        pd = os.path.dirname(os.path.abspath(p))
        if pd == d:
            continue
        s = load(pd, lang)
        if s and number(s) is not None and n is not None and number(s) < n and lines(s):
            out.append((pd, s))
    return sorted(out, key=lambda x: number(x[1]))


def check(d, lang):
    spec = load(d, lang)
    if not spec:
        return [f"no hay spec_{lang}.json en {d}"]
    ls = lines(spec)
    if not ls or not ls[0]:
        return ["el spec no tiene texto de arranque"]
    if not is_poll(spec) and not spec.get("scenes"):
        return ["el spec no tiene scenes"]
    probs, prev = [], previous(d, lang, spec)
    if OLD_FIXED.match(norm(ls[0])):
        probs.append(f"la primera frase usa un arranque fijo antiguo: «{ls[0]}»")
    for pd, o in prev:
        if first_words(lines(o)[0]) == first_words(ls[0]):
            probs.append(f"la primera frase empieza igual que {os.path.basename(pd)}: «{lines(o)[0]}»")
    seen = {}
    for pd, o in prev:
        for t in window(o):
            seen.setdefault(norm(t), os.path.basename(pd))
    for i, t in enumerate(window(spec)):
        if norm(t) in seen:
            probs.append(f"la frase {i} del arranque repite literalmente una de {seen[norm(t)]}: «{t}»")
    key = first_key(spec)
    if key[0] in banned_first(spec, d):
        probs.append(f"la primera escena es `{key[0]}` (fija): abre con otra (beat, interior...)")
    for pd, o in prev[-LAST_N:]:
        if first_key(o) == key:
            probs.append(f"la primera escena {key} repite la de {os.path.basename(pd)}")
    return probs


# ---------------------------------------------------------------- visual rule
def opening_vector(frames):
    import numpy as np
    return np.stack([np.asarray(f.convert("L").crop(CROP).resize(SMALL), dtype=np.float32) / 255.0 for f in frames])


def visual_check(d, lang, vec):
    import numpy as np
    spec = load(d, lang)
    probs, scores = [], {}
    for pd, o in previous(d, lang, spec):
        p = os.path.join(pd, f"opening_{lang}.npy")
        if not os.path.exists(p):
            continue
        other = np.load(p)
        if other.shape != vec.shape:
            continue
        diff = float(np.abs(other - vec).mean())
        scores[os.path.basename(pd)] = round(diff, 3)
        if diff < MIN_DIFF:
            probs.append(f"los primeros segundos se parecen demasiado a {os.path.basename(pd)} "
                         f"(diferencia {diff:.3f} < {MIN_DIFF}): cambia fondo, cámara, composición o tema")
    return probs, scores


def run_opening(d, lang, scenes, render_frame, dur, fps):
    """Render the first seconds (scenes: objects with start/end/prepare; render_frame(i, fi) -> PIL image), save
    opening_LANG.npy/.jpg in d, apply every rule. Prints a JSON line and returns the list of problems."""
    from PIL import Image
    import numpy as np
    frames, prepared = [], set()
    for ts in OPENING_TIMES:
        ts = min(ts, dur - 0.1)
        i = next((k for k, sc in enumerate(scenes) if sc.start <= ts < sc.end), len(scenes) - 1)
        if i not in prepared:
            scenes[i].prepare()
            prepared.add(i)
        frames.append(render_frame(i, int(ts * fps)).convert("RGB"))
    vec = opening_vector(frames)
    np.save(os.path.join(d, f"opening_{lang}.npy"), vec)
    strip = Image.new("RGB", (len(frames) * 270, 480))
    for k, f in enumerate(frames):
        strip.paste(f.resize((270, 480), Image.LANCZOS), (k * 270, 0))
    strip.save(os.path.join(d, f"opening_{lang}.jpg"), quality=85)
    vprobs, scores = visual_check(d, lang, vec)
    probs = check(d, lang) + vprobs
    print(json.dumps({"opening_ok": not probs, "diff_vs": scores, "problems": probs}, ensure_ascii=False))
    return probs


def gate_voice(d, lang):
    """Call at the start of `voice`: exits if the text/structure rules fail."""
    probs = check(d, lang)
    if probs:
        print(json.dumps({"opening_ok": False, "problems": probs}, ensure_ascii=False))
        print("El arranque repite uno anterior: cámbialo y vuelve a lanzar voice.")
        sys.exit(1)


if __name__ == "__main__":
    probs = check(sys.argv[1], sys.argv[2])
    print(json.dumps({"ok": not probs, "problems": probs} if probs else {"ok": True}, ensure_ascii=False))
    sys.exit(1 if probs else 0)
