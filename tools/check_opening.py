"""Check that an episode's opening is never a repeat of an earlier one.
usage: python3 tools/check_opening.py episodes/epNN LANG
Also run automatically by `engine/episode.py ... voice` (it stops before generating the voice if this fails).

Rules (compared with every earlier episode of the same language in the same episodes/ folder):
  1. phrases[0] must not start like an earlier phrases[0] (first 3 words), and never with the old fixed
     "Día N de treinta" / "Day N of thirty".
  2. None of the first 4 phrases may repeat, word for word, any of the first 4 phrases of an earlier episode.
  3. scenes[0] must not be the fixed `intro` scene, and its (type, bg, cam) must differ from yesterday's scenes[0].
Prints {"ok": true} or {"ok": false, "problems": [...]} and exits 1 on failure."""
import glob, json, os, re, sys, unicodedata

OLD_FIXED = re.compile(r"^(dia|day)\s+\S+\s+(de|of)\s+(treinta|thirty)\b")


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9']+", s))


def first_words(s, n=3):
    return " ".join(norm(s).split()[:n])


def scene_key(sc):
    return (sc.get("type"), sc.get("bg", "workshop"), sc.get("cam", "wide"))


def check(ep_dir, lang):
    spec = json.load(open(os.path.join(ep_dir, f"spec_{lang}.json"), encoding="utf-8"))
    day, ph, scs = spec["day"], spec.get("phrases", []), spec.get("scenes", [])
    probs = []
    if not ph or not scs:
        return ["el spec no tiene phrases o scenes"]
    prev = []
    root = os.path.dirname(os.path.abspath(ep_dir))
    for p in glob.glob(os.path.join(root, "*", f"spec_{lang}.json")):
        if os.path.abspath(os.path.dirname(p)) == os.path.abspath(ep_dir):
            continue
        try:
            o = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if isinstance(o.get("day"), int) and o["day"] < day and o.get("phrases"):
            prev.append(o)
    prev.sort(key=lambda o: o["day"])

    p0 = norm(ph[0])
    if OLD_FIXED.match(p0):
        probs.append(f"phrases[0] usa el arranque fijo antiguo: «{ph[0]}»")
    for o in prev:
        if first_words(o["phrases"][0]) == first_words(ph[0]):
            probs.append(f"phrases[0] empieza igual que el día {o['day']}: «{o['phrases'][0]}»")
    seen = {}
    for o in prev:
        for t in o["phrases"][:4]:
            seen.setdefault(norm(t), o["day"])
    for i, t in enumerate(ph[:4]):
        if norm(t) in seen:
            probs.append(f"phrases[{i}] repite literalmente una frase del arranque del día {seen[norm(t)]}: «{t}»")
    if scs[0].get("type") == "intro":
        probs.append("scenes[0] es `intro` (fija): el episodio tiene que abrir con otra escena (beat, interior...)")
    for o in prev[-7:]:
        if o.get("scenes") and scene_key(o["scenes"][0]) == scene_key(scs[0]):
            probs.append(f"scenes[0] {scene_key(scs[0])} (tipo, fondo, cámara) repite la primera escena del día {o['day']}")
    return probs


# ---------------------------------------------------------------- visual check (first seconds of the video)
OPENING_TIMES = (0.2, 1.0, 2.0, 3.0)   # seconds sampled
CROP = (0, 400, 1080, 1290)            # picture only: no header (y<400) and no subtitles (y>1290)
SMALL = (54, 45)
MIN_DIFF = 0.10                        # mean abs difference (0-1) required against every earlier opening


def opening_vector(frames):
    import numpy as np
    vs = [np.asarray(f.convert("L").crop(CROP).resize(SMALL), dtype=np.float32) / 255.0 for f in frames]
    return np.stack(vs)


def visual_check(ep_dir, lang, vec, day):
    """Compare this episode's opening (vector from opening_vector) with opening_LANG.npy of earlier episodes."""
    import numpy as np
    root = os.path.dirname(os.path.abspath(ep_dir))
    probs, scores = [], {}
    for p in glob.glob(os.path.join(root, "*", f"opening_{lang}.npy")):
        d = os.path.dirname(p)
        if os.path.abspath(d) == os.path.abspath(ep_dir):
            continue
        try:
            o = json.load(open(os.path.join(d, f"spec_{lang}.json"), encoding="utf-8"))
            other = np.load(p)
        except Exception:
            continue
        if not isinstance(o.get("day"), int) or o["day"] >= day or other.shape != vec.shape:
            continue
        diff = float(np.abs(other - vec).mean())
        scores[o["day"]] = round(diff, 3)
        if diff < MIN_DIFF:
            probs.append(f"los primeros segundos se parecen demasiado al día {o['day']} (diferencia {diff:.3f} < {MIN_DIFF})")
    return probs, scores


if __name__ == "__main__":
    probs = check(sys.argv[1], sys.argv[2])
    print(json.dumps({"ok": not probs, "problems": probs} if probs else {"ok": True}, ensure_ascii=False))
    sys.exit(1 if probs else 0)
