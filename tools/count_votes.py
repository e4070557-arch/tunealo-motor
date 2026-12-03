"""Count A/B votes in comments.
usage: python3 tools/count_votes.py LANG DAY comments.json
comments.json = [{"text": "...", "user": "...", "platform": "tiktok"|"youtube"}, ...]
Prints {"A": n, "B": n, "letter": "A"|"B"|null, "by": "votes"|"leo"|"tie"}.
A comment counts for one option if it names exactly one of the two words (accents and case ignored)
or is just "A"/"B". Plurals and gender endings count ("Pinturas", "roja"). One vote per user per platform; the channel's own comments are ignored."""
import json, re, sys
from common import LANG_CFG, load_state, strip, vote_for

lang, day, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
st = load_state(lang)
v = vote_for(day, st["history"])
def stem(w):
    w = w.rstrip("S") if len(w) > 3 else w
    return w[:-1] if len(w) > 3 and w[-1] in "AEO" else w


words = [stem(strip(w)) for w in v[lang]]
own = {strip(u) for u in LANG_CFG[lang]["own_users"]}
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
    res = dict(counts, letter="AB"[v["leo"]], by="leo" if counts["A"] == 0 else "tie")
else:
    res = dict(counts, letter="A" if counts["A"] > counts["B"] else "B", by="votes")
print(json.dumps(res))
