"""Build the computed part of an episode spec.
usage: python3 tools/prepare_day.py LANG DAY BUDGET 'VOTES_JSON'
  VOTES_JSON = output of count_votes.py for the vote that closed episode DAY-1.
Writes episodes/epNN/spec_LANG.json with car / options / winner / labels filled and
empty "phrases" + "scenes" for the writer, plus a "brief" with everything the script must say."""
import json, os, sys
from common import BIBLE, LANG_CFG, ROOT, car_state, load_state, vote_for

lang, day, budget = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
votes = json.loads(sys.argv[4])
cfg, st = LANG_CFG[lang], load_state(lang)
assert st["day_published"] == day - 1, f"state is at day {st['day_published']}, expected {day - 1}"
yv = vote_for(day - 1, st["history"])
L = votes["letter"]
yi = "AB".index(L)
dd = BIBLE["days"][day - 1]
patches = st["patches"]
before = car_state(patches)
after_patches = patches + [yv["patches"][yi]] + ([dd["twist_patch"]] if dd.get("twist_patch") else [])
after = car_state(after_patches)
today = vote_for(day, st["history"] + [dict(day=day - 1, winner_letter=L)]) if dd.get("vote") or dd.get("branch") else None
money = cfg["money"].format(m=f"{budget:,}".replace(",", "." if lang == "es" else ","))
spec = dict(
    day=day, lang=lang, title=BIBLE["title"][lang], sign=cfg["sign"], voice=cfg["voice"], kokoro_lang=cfg["kokoro_lang"],
    output_name=f"{cfg['prefix']}_ep{day:02d}_{lang}.mp4",
    hud=cfg["hud"].format(n=day, m=f"{budget:,}".replace(",", "." if lang == "es" else ",")),
    badges=dict(day=cfg["day"].format(n=day), money=money),
    labels=dict(day1=cfg["day1"], today=cfg["today"], vote=cfg["vote"]),
    car=dict(before=before, after=after),
    winner=dict(word=yv[lang][yi], letter=L, by=votes["by"], votes={"A": votes["A"], "B": votes["B"]},
                label=cfg["chose"] if votes["by"] == "votes" else (cfg["leo"] if votes["by"] == "leo" else cfg["tie"])),
    brief=dict(days_left=30 - day + 1, budget=budget, money_text=money, twist=dd[f"twist_{lang}"], chars=dd["chars"],
               yesterday_options=yv[lang], yesterday_part=yv[f"part_{lang}"], winner_word=yv[lang][yi],
               today_part=today[f"part_{lang}"] if today else None),
    phrases=[], scenes=[],
)
if today:
    spec["options"] = dict(A=today[lang][0], B=today[lang][1], zoom=today["zoom"], leo=today["leo"],
                           A_state=car_state(after_patches + [today["patches"][0]]),
                           B_state=car_state(after_patches + [today["patches"][1]]))
    spec["brief"]["today_options"] = today[lang]
d = os.path.join(ROOT, "episodes", f"ep{day:02d}")
os.makedirs(d, exist_ok=True)
p = os.path.join(d, f"spec_{lang}.json")
json.dump(spec, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(dict(after_patches=after_patches, winner_letter=L, votes=votes, options=today[lang] if today else None),
          open(os.path.join(d, f"pending_state_{lang}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(p)
print(json.dumps(spec["brief"], ensure_ascii=False, indent=1))
