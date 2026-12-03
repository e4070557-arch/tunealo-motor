"""After an episode is published: move the state forward.
usage: python3 tools/commit_day.py LANG DAY 'TITLE' VIDEO_URL"""
import datetime, json, os, sys
from zoneinfo import ZoneInfo
from common import ROOT, load_state, save_state

lang, day, title, url = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
st = load_state(lang)
p = json.load(open(os.path.join(ROOT, "episodes", f"ep{day:02d}", f"pending_state_{lang}.json"), encoding="utf-8"))
for h in st["history"]:
    if h["day"] == day - 1:
        h["winner_letter"], h["votes"] = p["winner_letter"], p["votes"]
st["patches"] = p["after_patches"]
st["history"].append(dict(day=day, date=datetime.datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat(),
                          options=p["options"], title=title, video_url=url, winner_letter=None,
                          tiktok_id=None, youtube_id=None))
st["day_published"] = day
save_state(lang, st)
print(f"state_{lang}: day {day} committed")
