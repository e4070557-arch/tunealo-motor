import json, os, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIBLE = json.load(open(os.path.join(ROOT, "bible.json"), encoding="utf-8"))
LANG_CFG = {
    "es": dict(voice="em_santa", kokoro_lang="es", sign="TALLER", prefix="CHATARRA", series="Tunealo",
               day="DÍA {n}/30", money="{m} $", hud="EPISODIO {n}  ·  DÍA {n}/30  ·  {m} $",
               day1="DÍA 1", today="HOY", vote="¡VOTA EN COMENTARIOS!",
               chose="VOSOTROS ELEGISTEIS", leo="NADIE VOTÓ: LEO ELIGE", tie="EMPATE: LEO ELIGE",
               yt_title="Tunealo -- CAP {n} -- {hook}", own_users=["tudecides01011", "TuDecides"]),
    "en": dict(voice="am_santa", kokoro_lang="en-us", sign="GARAGE", prefix="JUNKER", series="Junker",
               day="DAY {n}/30", money="${m}", hud="EPISODE {n}  ·  DAY {n}/30  ·  ${m}",
               day1="DAY 1", today="TODAY", vote="VOTE IN THE COMMENTS!",
               chose="YOU CHOSE", leo="NO VOTES: LEO PICKS", tie="TIE: LEO PICKS",
               yt_title="Junker -- Episode {n} -- {hook}", own_users=["plantillasexcel.es", "YouDecide"]),
}


def state_path(lang):
    return os.path.join(ROOT, "state", f"state_{lang}.json")


def load_state(lang):
    return json.load(open(state_path(lang), encoding="utf-8"))


def save_state(lang, st):
    json.dump(st, open(state_path(lang), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def strip(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.upper()) if unicodedata.category(c) != "Mn")


def vote_for(day, history):
    """The vote that closes episode `day` (dict with es/en words, patches, leo, zoom)."""
    d = BIBLE["days"][day - 1]
    if d.get("branch"):
        b = d["branch"]
        won = next(h["winner_letter"] for h in reversed(history) if h["day"] == b["on"] and h.get("winner_letter"))
        return BIBLE["sets"][b[won]]
    return d["vote"]


def car_state(patches):
    import sys
    sys.path.insert(0, os.path.join(ROOT, "engine"))
    import car as C
    st = C.make_state(patches)
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in st.items()}
