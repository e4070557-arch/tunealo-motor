"""Herramientas de «Despega» (votos, preparar capítulo, guardar estado).

python3 cohete/tools.py votes LANG EP comments.json
    Cuenta los votos A/B del voto que cerró el capítulo EP. comments.json = [{"text","user","platform"}, ...].
    Imprime {"A": n, "B": n, "letter": "A"|"B", "by": "votes"|"nico"|"tie"}.
python3 cohete/tools.py prepare LANG EP 'VOTES_JSON'
    Escribe cohete/episodes/epNN/spec_LANG.json con todo lo calculado (estado del cohete antes/después, pieza
    ganadora, opciones de hoy, lanzamiento de prueba con su altura y la gráfica) y "scenes": [] para el guion.
    En el capítulo 1 VOTES_JSON es '{}'.
python3 cohete/tools.py english EP
    Versión inglesa («Liftoff») del capítulo EP: crea spec_en.json a partir de spec_es.json (que ya tiene que estar escrito),
    con phrases vacías. Las palabras inglesas del voto están en EN_VOTES.
python3 cohete/tools.py commit LANG EP 'TITULO' URL
    Tras publicar: avanza el estado (state_LANG.json).
"""
import datetime, json, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rocket as RK

BIBLE = json.load(open(os.path.join(HERE, "bible.json"), encoding="utf-8"))
CFG = dict(es=dict(voice="JOVEN", kokoro_lang="es", prefix="DESPEGA", own_users=["tudecides01011", "TuDecides"],
                   chose="VOSOTROS ELEGISTEIS", nico="NADIE VOTÓ: NICO ELIGE", tie="EMPATE: NICO ELIGE",
                   yt_title="Despega -- CAP {n} -- {hook}"))

# Liftoff (prueba en YouTube YouDecide, caps. 1-3): palabras del voto en inglés, en el mismo orden A, B que la biblia
EN_VOTES = {1: ("fins", ["WOOD", "PLASTIC"]), 2: ("nose", ["BALL", "CONE"]), 3: ("color", ["RED", "WHITE"])}


def state_path(lang):
    return os.path.join(HERE, f"state_{lang}.json")


def load_state(lang):
    p = state_path(lang)
    if not os.path.exists(p):
        return dict(ep_published=0, patches=[], history=[], tests=[])
    return json.load(open(p, encoding="utf-8"))


def save_state(lang, st):
    json.dump(st, open(state_path(lang), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def strip(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.upper()) if unicodedata.category(c) != "Mn")


def stem(w):
    w = w.rstrip("S") if len(w) > 3 else w
    return w[:-1] if len(w) > 3 and w[-1] in "AEO" else w


def day(ep):
    return BIBLE["days"][ep - 1]


def votes(lang, ep, path):
    v = day(ep)["vote"]
    names = [[strip(w).replace(" ", "")] for w in v[lang]]
    if ep in EN_VOTES:  # también valen los votos en inglés de YouDecide
        for n, w in zip(names, EN_VOTES[ep][1]):
            n.append(w)
    own = {strip(u) for u in CFG[lang]["own_users"]}
    seen, counts = set(), {"A": 0, "B": 0}
    for c in json.load(open(path, encoding="utf-8")):
        user = strip(c.get("user", ""))
        if user in own:
            continue
        raw = set(re.findall(r"[A-Z0-9]+", re.sub(r"([A-Z])\1{2,}", r"\1", strip(c.get("text", "")))))
        # «maderaaa» cuenta como «madera»
        # la palabra exacta o su plural/género; las de 3 letras o menos solo exactas («con» no es CONO)
        toks = {stem(t) for t in raw if len(t) > 3}
        hits = [L for L, ws in zip("AB", names) if any(w in raw or (len(w) > 3 and stem(w) in toks) for w in ws)]
        if not hits and len(raw) == 1 and raw <= {"A", "B"}:
            hits = list(raw)
        if len(hits) != 1:
            continue
        key = (user, c.get("platform", ""))
        if key in seen:
            continue
        seen.add(key)
        counts[hits[0]] += 1
    if counts["A"] == counts["B"]:
        res = dict(counts, letter="AB"[v["leo"]], by="nico" if counts["A"] == 0 else "tie")
    else:
        res = dict(counts, letter="A" if counts["A"] > counts["B"] else "B", by="votes")
    print(json.dumps(res))


def test_alt(ep, st):
    a = RK.altitude(st)
    if ep == BIBLE["season_length"]:
        a = max(a, BIBLE["final_min_m"])
    if day(ep).get("mishap"):
        a *= 0.4
    return round(a, 1)


def prepare(lang, ep, vj):
    cfg, st = CFG[lang], load_state(lang)
    assert st["ep_published"] == ep - 1, f"el estado está en el capítulo {st['ep_published']}, se esperaba {ep - 1}"
    if ep > BIBLE["season_length"]:
        sys.exit("La temporada ha terminado.")
    dd = day(ep)
    patches = list(st["patches"])
    before = RK.make_state(patches)
    winner = None
    new = []
    if ep > 1:
        yv = day(ep - 1)["vote"]
        L = vj["letter"]
        yi = "AB".index(L)
        new.append(yv["patches"][yi])
        winner = dict(word=yv[lang][yi], letter=L, by=vj["by"], votes={"A": vj.get("A", 0), "B": vj.get("B", 0)},
                      part=yv[f"part_{lang}"], other=yv[lang][1 - yi], groups=RK.groups_of(yv["patches"][yi]),
                      label=cfg["chose"] if vj["by"] == "votes" else (cfg["nico"] if vj["by"] == "nico" else cfg["tie"]))
    if dd.get("twist_patch"):
        new.append(dd["twist_patch"])
    after_p = patches + new
    after = RK.make_state(after_p)
    rec_before = max([t["alt"] for t in st["tests"]], default=0)
    spec = dict(ep=ep, day=ep, lang=lang, voice=cfg["voice"], kokoro_lang=cfg["kokoro_lang"],
                output_name=f"{cfg['prefix']}_ep{ep:02d}_{lang}.mp4", series=BIBLE["series"][lang],
                rocket=dict(before=before_p_json(patches), after=before_p_json(after_p)),
                winner=winner, record_before=rec_before, accent=["naranja", "azul", "verde", "morado", "rojo", "turquesa"][ep % 6])
    if dd.get("vote"):
        v = dd["vote"]
        spec["options"] = dict(part=v[f"part_{lang}"], A=v[lang][0], B=v[lang][1], leo=v["leo"],
                               A_patch=v["patches"][0], B_patch=v["patches"][1],
                               groups=sorted(set(RK.groups_of(v["patches"][0]) + RK.groups_of(v["patches"][1]))))
    if dd["test"]:
        alt = test_alt(ep, after)
        chart = [dict(ep=t["ep"], alt=t["alt"]) for t in st["tests"]] + [dict(ep=ep, alt=alt)]
        spec["test"] = dict(alt=alt, alt_text=RK.fmt_alt(alt, lang), mishap=dd.get("mishap"),
                            record=alt > rec_before, record_after=max(rec_before, alt), chart=chart,
                            world="club" if ep >= 12 else "patio", final=ep == BIBLE["season_length"],
                            launch_time=after.get("launch_time"))
    spec["brief"] = dict(premise=BIBLE["premise_es"], twist=dd["twist_es"], chars=dd["chars"],
                         eps_left=BIBLE["season_length"] - ep, record_text=RK.fmt_alt(rec_before, lang) if rec_before else "ninguno todavía",
                         goal="100 km", safety=BIBLE["safety_es"], name=after.get("name"),
                         winner_word=winner["word"] if winner else None,
                         options=[spec["options"]["A"], spec["options"]["B"]] if dd.get("vote") else None,
                         test=f"{spec['test']['alt_text']}{' (contratiempo: ' + dd['mishap'] + ')' if dd.get('mishap') else ''}{' NUEVO RÉCORD' if spec['test']['record'] else ''}" if dd["test"] else None)
    spec["phrases"], spec["scenes"] = [], []
    d = os.path.join(HERE, "episodes", f"ep{ep:02d}")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"spec_{lang}.json")
    if os.path.exists(p):
        old = json.load(open(p, encoding="utf-8"))
        spec["phrases"], spec["scenes"] = old.get("phrases", []), old.get("scenes", [])
    json.dump(spec, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(after_patches=after_p, winner_letter=winner["letter"] if winner else None, votes=vj or None,
                   options=[spec["options"]["A"], spec["options"]["B"]] if dd.get("vote") else None,
                   test=spec.get("test")), open(os.path.join(d, f"pending_state_{lang}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(p)
    print(json.dumps(spec["brief"], ensure_ascii=False, indent=1))


def english(ep):
    d = os.path.join(HERE, "episodes", f"ep{ep:02d}")
    s = json.load(open(os.path.join(d, "spec_es.json"), encoding="utf-8"))
    part, (a, b) = EN_VOTES[ep]
    s.update(lang="en", kokoro_lang="en-us", output_name=f"LIFTOFF_ep{ep:02d}_en.mp4", series="Liftoff", title="LIFTOFF")
    s["options"].update(part=part, A=a, B=b)
    if s.get("winner"):
        wp, ws = EN_VOTES[ep - 1]
        i = "AB".index(s["winner"]["letter"])
        s["winner"].update(word=ws[i], other=ws[1 - i], part=wp,
                           label={"votes": "YOU CHOSE", "nico": "NO VOTES: NICO CHOOSES", "tie": "TIE: NICO CHOOSES"}[s["winner"]["by"]])
    s["phrases_es"] = s["phrases"]
    p = os.path.join(d, "spec_en.json")
    s["phrases"] = json.load(open(p, encoding="utf-8")).get("phrases", []) if os.path.exists(p) else []
    json.dump(s, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(p, "->", len(s["phrases_es"]), "frases que doblar, una a una")


def before_p_json(patches):
    return [dict(p) for p in patches]


def commit(lang, ep, title, url):
    st = load_state(lang)
    d = os.path.join(HERE, "episodes", f"ep{ep:02d}")
    p = json.load(open(os.path.join(d, f"pending_state_{lang}.json"), encoding="utf-8"))
    for h in st["history"]:
        if h["ep"] == ep - 1:
            h["winner_letter"], h["votes"] = p["winner_letter"], p["votes"]
    st["patches"] = p["after_patches"]
    if p.get("test"):
        st["tests"].append(dict(ep=ep, alt=p["test"]["alt"], mishap=p["test"]["mishap"]))
    st["history"].append(dict(ep=ep, date=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date().isoformat(),
                              options=p["options"], title=title, video_url=url, winner_letter=None))
    st["ep_published"] = ep
    save_state(lang, st)
    print(f"state_{lang}: capítulo {ep} guardado")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "votes":
        votes(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    elif cmd == "prepare":
        prepare(sys.argv[2], int(sys.argv[3]), json.loads(sys.argv[4]))
    elif cmd == "english":
        english(int(sys.argv[2]))
    elif cmd == "commit":
        commit(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5])
