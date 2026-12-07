"""Reinicio / Reboot daily tools.

  python3 tools/reboot_tools.py votes LANG comments.json
      -> {"A": n, "B": n, "letter": "A"|"B", "by": "votes"|"loop"|"tie", "word": "..."} for the last published episode
  python3 tools/reboot_tools.py prepare LANG N FOLLOWERS 'VOTES_JSON'
      -> saves the vote result in the last history entry and creates/updates reboot/episodes/epNN/spec_LANG.json
         (keeps the draft's phrases and scenes if there is one); prints the brief for the writer
  python3 tools/reboot_tools.py commit LANG N "TITLE" URL
      -> appends episode N to state/reboot_LANG.json (ep_published = N)
comments.json = [{"text": "...", "user": "...", "platform": "tiktok"|"youtube"}, ...]
"""
import datetime, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIBLE = json.load(open(os.path.join(ROOT, "reboot", "bible.json"), encoding="utf-8"))
CFG = {
    "es": dict(title="REINICIO", hud="EPISODIO {n}  ·  BUCLE {b}", voice="em_santa", kokoro_lang="es",
               out="REINICIO_ep{n:02d}_es.mp4", own=["tudecides01011", "TuDecides"], chose="VOSOTROS ELEGISTEIS",
               loop="DECIDIÓ EL BUCLE", tie="EMPATE: DECIDE EL BUCLE", yt="Reinicio -- CAP {n} -- {hook}"),
    "en": dict(title="REBOOT", hud="EPISODE {n}  ·  LOOP {b}", voice="am_santa", kokoro_lang="en-us",
               out="REBOOT_ep{n:02d}_en.mp4", own=["plantillasexcel.es", "YouDecide"], chose="YOU CHOSE",
               loop="THE LOOP DECIDED", tie="TIE: THE LOOP DECIDES", yt="Reboot -- Episode {n} -- {hook}"),
}


def strip(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.upper()) if unicodedata.category(c) != "Mn")


def stem(w):
    w = w.rstrip("S") if len(w) > 3 else w
    return w[:-1] if len(w) > 3 and w[-1] in "AEO" else w


def spath(lang):
    return os.path.join(ROOT, "state", f"reboot_{lang}.json")


def load(lang):
    p = spath(lang)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"ep_published": 0, "history": []}


def save(lang, st):
    json.dump(st, open(spath(lang), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def bible_ep(n):
    return next(e for e in BIBLE["episodes"] if e["n"] == n)


def votes(lang, path):
    st = load(lang)
    last = st["history"][-1]
    opts = last["options"]
    words = [stem(strip(w)) for w in opts]
    own = {strip(u) for u in CFG[lang]["own"]}
    seen, counts = set(), {"A": 0, "B": 0}
    for c in json.load(open(path, encoding="utf-8")):
        user = strip(c.get("user", ""))
        if user in own:
            continue
        raw = set(re.findall(r"[A-Z0-9]+", strip(c.get("text", ""))))
        toks = {stem(t) for t in raw}
        hits = [L for L, w in zip("AB", words) if w in toks]
        if not hits and raw <= {"A", "B"} and len(raw) == 1:
            hits = list(raw)
        if len(hits) != 1:
            continue
        key = (user, c.get("platform", ""))
        if key in seen:
            continue
        seen.add(key)
        counts[hits[0]] += 1
    if counts["A"] == counts["B"]:
        letter = bible_ep(last["ep"]).get("loop_pick", "A")
        by = "loop" if counts["A"] == 0 else "tie"
    else:
        letter, by = ("A" if counts["A"] > counts["B"] else "B"), "votes"
    res = dict(counts, letter=letter, by=by, word=opts["AB".index(letter)])
    print(json.dumps(res, ensure_ascii=False))


def prepare(lang, n, followers, vres):
    st = load(lang)
    cfg = CFG[lang]
    if st["history"]:
        st["history"][-1].update(winner_letter=vres["letter"], winner_by=vres["by"], votes=[vres.get("A", 0), vres.get("B", 0)])
        save(lang, st)
    b = bible_ep(n)
    d = os.path.join(ROOT, "reboot", "episodes", f"ep{n:02d}")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"spec_{lang}.json")
    spec = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"phrases": [], "scenes": [], "texts": {}}
    spec.update(lang=lang, episode=n, title=cfg["title"], hud=cfg["hud"].format(n=n, b=n + 1),
                hud_color=spec.get("hud_color", "red"), voice=cfg["voice"], kokoro_lang=cfg["kokoro_lang"],
                speed=spec.get("speed", 1.0), output_name=cfg["out"].format(n=n), options=b["options"][lang])
    for sc in spec.get("scenes", []):
        if sc.get("type") == "memories":
            sc["count"] = int(followers)
            sc["goal"] = next(g for g in (100, 250, 500, 1000, 2500, 5000) if g > int(followers))
    json.dump(spec, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    prev = st["history"][-1] if st["history"] else None
    goal = next(g for g in (100, 250, 500, 1000, 2500, 5000) if g > int(followers))
    brief = dict(
        episode=n, loop=n + 1, spec=os.path.relpath(p, ROOT), has_draft=bool(spec.get("draft")),
        draft_note=spec.get("draft"), twist_today=b["twist"], options_today=b["options"][lang],
        twist_tomorrow=(bible_ep(n + 1)["twist"] if n < BIBLE["season_length"] else "FIN DE TEMPORADA"),
        previous=None if prev is None else dict(ep=prev["ep"], options=prev["options"], votes=vres,
                                                winner_word=vres.get("word"),
                                                voted_label=dict(votes=cfg["chose"], loop=cfg["loop"], tie=cfg["tie"])[vres["by"]]),
        followers=int(followers), memories_goal=goal, finale=b.get("finale", False),
        youtube_title=cfg["yt"].format(n=n, hook="<gancho corto>"))
    print(json.dumps(brief, ensure_ascii=False, indent=1))


def commit(lang, n, title, url):
    st = load(lang)
    spec = json.load(open(os.path.join(ROOT, "reboot", "episodes", f"ep{n:02d}", f"spec_{lang}.json"), encoding="utf-8"))
    from zoneinfo import ZoneInfo
    today = datetime.datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat()
    st["history"].append(dict(ep=n, date=today, options=spec["options"], title=title, video_url=url,
                              winner_letter=None, tiktok_id=None, youtube_id=None))
    st["ep_published"] = n
    save(lang, st)
    print(json.dumps(st["history"][-1], ensure_ascii=False))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "votes":
        votes(sys.argv[2], sys.argv[3])
    elif cmd == "prepare":
        vr = json.loads(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5] else {"letter": "A", "by": "loop", "A": 0, "B": 0}
        prepare(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), vr)
    elif cmd == "commit":
        commit(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5])
