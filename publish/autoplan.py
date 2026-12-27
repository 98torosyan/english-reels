"""Keeps the page running on its own: every night it puts ready, not yet planned posts into the free days.
- A reading is ready when its pictures and voice are in assets/reading/<id>/ (1.jpg, p.json, p.mp3); it goes to the
  first free day, one reading a day at 13:30 (from 24 Dec 2026); new heroes and older series take turns.
- A word set is ready when plan_words.ready() says so; one set a day at 20:00.
- New Year content ("season": "newyear" in reels/data) is only planned up to NEWYEAR_LAST; after that it waits a year.
- Days that still have no post at all get a Story of an earlier reading (a still picture, the "Read and listen" card),
  so the page never goes quiet.
Posts are planned from two days ahead (Render ahead makes them in time) up to HORIZON days.
Usage: python publish/autoplan.py --media-repo media [--dry-run]"""
import argparse, datetime as dt, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "publish"))
import plan_words  # noqa: E402

QUEUE = ROOT / "queue.json"
BASE = "https://98torosyan.github.io/english-reels-media"
# One slot per series, Asia/Yerevan (the owner's plan, 1 Dec 2026; mornings to the new heroes from 15 Dec):
# words after school; Mila at 13:30 (the 20:30 slot stopped working, Dec 2026). Each Story follows its post half an hour later.
# From 15 Dec 2026 (owner): the morning belongs to the new heroes (small children, English names); the older series move to 13:30.
# From 24 Dec 2026 (owner): two posts a day. One reading at 13:30 (new heroes and older series take turns), words at 20:00;
# no posts at 10:00 or 17:00 any more.
NEW_SERIES = {"MAPLE STREET", "SOPHIE & TOM", "ROSIE & BOBBY", "EVA & PIP", "ZOE & JACK", "MIA & OWEN"}
SERIES_AT = {"new": "13:30", "ani": "13:30", "mila": "13:30"}   # one reading slot for every series; other stories fill a free day
WORDS_AT = "20:00"
QUIET_STORY_AT = "13:00"
HORIZON = 75
MAX_READINGS_A_DAY = 1   # two posts a day: a reading at 13:30, words at 20:00


def series_of(r):
    import re
    rid, en = r.get("id") or "", r.get("en") or ""
    if r.get("series") in NEW_SERIES: return "new"
    if rid.startswith("mila") or re.search(r"\b(Mila|Leo)\b", en): return "mila"
    if rid.startswith(("ani", "nare", "hayk", "arev", "ruben")) or re.search(r"\b(Ani|Nare|Hayk|Arev|Ruben)\b", en): return "ani"   # the older series: Ani, then Nare & Bambak
    return "other"


LOOK_NAMES = r"\b(Ani|Mila|Leo|Hayk|Lia|Nare|Arev|Ruben|Eva|Toby|Oliver|Molly|Lucy|Kiki|Rosie|Sophie|Sona|Gor)\b"
SAME_LOOK = {"Leo": "Mila", "Lia": "Hayk"}   # brother and sister always shown together
ANIMAL_SETS = {"farm-animals", "pets", "wild-animals", "wild-animals-2", "sea-animals", "insects", "birds", "baby-animals",
               "wild-animals-3", "cold-animals", "animal-parts"}
# word sets that look alike in the grid (the same kind of pictures): never on neighbouring days
WORD_LOOKS = {"more-opposites": "opposites", "more-actions": "actions", "even-more-actions": "actions", "daily-routine": "actions",
              "more-toys": "toys", "more-fruit": "fruit", "more-vegetables": "vegetables",
              "face-and-body": "body", "vehicles": "transport", "forest": "nature",
              "more-kitchen": "kitchen", "more-sports": "sports", "rooms": "house", "living-room": "house", "home-things": "house", "seasons-and-sky": "weather", "more-bathroom": "bathroom", "more-jobs": "jobs", "fruit-3": "fruit", "on-the-desk": "school", "colours": "party",
              "breakfast": "food", "dinner": "food", "snacks-and-drinks": "food", "more-food": "food",
              "winter-clothes": "clothes", "summer-clothes": "clothes", "clothes-3": "clothes"}
LOOK_WINDOW = 4   # how many days later a post may go to keep look-alikes off neighbouring days


def look_of(r, words=False):
    """What a post looks like in the grid: its main character (a series by its first hero, otherwise the name the text
    uses most) or, for words, its theme. The owner does not want look-alike posts (the same children, the same kind of
    pictures) on neighbouring days."""
    import re
    if words: return "animals" if r.get("id") in ANIMAL_SETS else WORD_LOOKS.get(r.get("id"), r.get("id"))
    s = r.get("series") or ""
    if s and s not in ("MAPLE STREET", "STORY TIME", "DID YOU KNOW?"): return s.split()[0].title()
    names = [SAME_LOOK.get(n, n) for n in re.findall(LOOK_NAMES, r.get("en") or "")]
    return max(names, key=lambda n: (names.count(n), -names.index(n))) if names else r.get("id")


def near(looks, day, key):
    """How many of the two neighbouring days already have this look."""
    return sum(((day + dt.timedelta(days=k)).isoformat(), key) in looks for k in (-1, 1))


def first_free(r, orig, days, per_day, taken, series_days, apart=None):
    """The first day and slot a reading can take; with apart=(looks, key, until, most), only days up to `until` with
    at most `most` neighbouring days of the same look."""
    for day in days:
        if apart and day > apart[2]: return None
        ds = day.isoformat()
        if per_day.get(ds, 0) >= MAX_READINGS_A_DAY or not newyear_ok(day, r): continue
        if apart and near(apart[0], day, apart[1]) > apart[3]: continue
        for own in ([orig] if orig == "new" else [orig, "new"] if orig != "other" else ["ani", "new"]):   # every series shares the 13:30 slot
            slot = SERIES_AT[own]
            if (ds, slot) not in taken and (ds, own) not in series_days and (ds, orig) not in series_days:   # one story of a series a day
                return day, slot, own
    return None


def newyear_ok(day, item):
    nb = item.get("not_before")   # "MM-DD": a January story waits for its own days
    # compared in season order (December first, then January ...), so "12-24" still allows 1-10 January
    order = lambda m, d: ((m - 12) % 12, d)
    if nb and order(day.month, day.day) < order(int(nb[:2]), int(nb[3:])): return False
    if item.get("season") != "newyear": return True
    last = dt.date(day.year if day.month == 12 else day.year - 1, 12, 31) + dt.timedelta(days=10)   # until 10 January
    return dt.date(day.year, 12, 1) <= day <= last if day.month == 12 else day <= last


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--media-repo", required=True); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = dt.date.fromisoformat(os.environ["AUTOPLAN_TODAY"]) if os.environ.get("AUTOPLAN_TODAY") else dt.datetime.now(dt.timezone(dt.timedelta(hours=4))).date()
    first = today + dt.timedelta(days=2)
    days = [first + dt.timedelta(days=k) for k in range(HORIZON)]
    items = json.loads(QUEUE.read_text(encoding="utf-8"))["items"]
    live = [i for i in items if i["review_status"] in ("staged", "published", "draft")]
    planned = {(i.get("kind"), i.get("content_id")) for i in items if i["format"] != "STORIES"}
    taken = {(i["date"], i["time"]) for i in live}
    per_day = {}
    for i in live:
        if i.get("kind") == "reading": per_day[i["date"]] = per_day.get(i["date"], 0) + 1
    words_days = {i["date"] for i in live if i.get("kind") == "words" and not i.get("trial")}
    rmap = {x["id"]: x for x in json.loads((ROOT / "reels/data/reading.json").read_text(encoding="utf-8"))["stories"]}
    series_days = {(i["date"], series_of(rmap.get(i.get("content_id"), {"id": i.get("content_id") or ""}))) for i in live if i.get("kind") == "reading"}
    looks = {(i["date"], look_of({"id": i.get("content_id")}, words=True) if i.get("kind") == "words"
              else look_of(rmap.get(i.get("content_id")) or {"id": i.get("content_id") or ""}))
             for i in live if i.get("kind") in ("reading", "words") and i["format"] != "STORIES"}
    runs = []

    readings = json.loads((ROOT / "reels/data/reading.json").read_text(encoding="utf-8"))["stories"]
    # new heroes and the older series take turns day by day (the older Ani-slot series and Mila take turns among themselves,
    # so none starves); other stories go with the older series
    grp = {g: [r for r in readings if series_of(r) == g] for g in ("new", "ani", "mila", "other")}
    turns = [r for pair in __import__("itertools").zip_longest(grp["ani"], grp["mila"]) for r in pair if r]

    def waiting(r):
        d = ROOT / "assets" / "reading" / r["id"]
        return ("reading", r["id"]) not in planned and not r.get("hold") and all((d / f).exists() for f in ("1.jpg", "p.json", "p.mp3"))
    new, older = [r for r in grp["new"] if waiting(r)], [r for r in turns + grp["other"] if waiting(r)]
    # the turn goes on from the last planned reading: after a new hero comes an older series, and the other way round
    last = max((i for i in live if i.get("kind") == "reading" and i["format"] != "STORIES" and i["review_status"] != "draft"), key=lambda i: (i["date"], i["time"]), default=None)
    if last and series_of(rmap.get(last.get("content_id")) or {"id": last.get("content_id") or ""}) == "new": new, older = older, new
    readings = [r for pair in __import__("itertools").zip_longest(new, older) for r in pair if r]
    for r in readings:
        orig = series_of(r); key = look_of(r)
        # the earliest free day, unless the same hero is on a neighbouring day: then a few days later, if one is free
        best = first_free(r, orig, days, per_day, taken, series_days)
        if not best: continue
        until = best[0] + dt.timedelta(days=LOOK_WINDOW)
        for most in range(near(looks, best[0], key)):   # no look-alike neighbour if possible, else fewer of them
            better = first_free(r, orig, days, per_day, taken, series_days, (looks, key, until, most))
            if better: best = better; break
        day, slot, ser = best; ds = day.isoformat()
        taken.add((ds, slot)); per_day[ds] = per_day.get(ds, 0) + 1; series_days.add((ds, ser)); series_days.add((ds, orig)); looks.add((ds, key))
        runs.append(["python", "publish/plan_reading.py", "--media-repo", a.media_repo, "--start", ds, "--only", r["id"], "--ahead", "--time", slot])

    sets = json.loads((ROOT / "reels/data/words.json").read_text(encoding="utf-8"))["sets"]
    order = [s for s in plan_words.ORDER] + [s["id"] for s in sets if s["id"] not in plan_words.ORDER]
    by_id = {s["id"]: s for s in sets}
    for sid in order:
        s = by_id.get(sid)
        if not s or ("words", sid) in planned or s.get("hold") or not plan_words.ready(s): continue
        key = look_of(s, words=True)
        free = [day for day in days if day.isoformat() not in words_days and (day.isoformat(), WORDS_AT) not in taken and newyear_ok(day, s)]
        if not free: continue
        # the earliest free day, unless a look-alike set (animals after animals) is on a neighbouring day
        for day in [min((d for d in free if d <= free[0] + dt.timedelta(days=LOOK_WINDOW)), key=lambda d: (near(looks, d, key), d))]:
            ds = day.isoformat()
            words_days.add(ds); taken.add((ds, WORDS_AT)); looks.add((ds, key))
            runs.append(["python", "publish/plan_words.py", "--start", ds, "--days", "0,1,2,3,4,5,6", "--time", WORDS_AT, "--only", sid])
            break

    for cmd in runs:
        print(" ".join(cmd[1:]))
        if not a.dry_run: subprocess.run(cmd, cwd=ROOT, check=True)

    # quiet days in the next week: a Story of an earlier, already published reading
    q = json.loads(QUEUE.read_text(encoding="utf-8")); items = q["items"]
    busy = {i["date"] for i in items if i["review_status"] in ("staged", "published")}
    import plan_story_cards
    src = plan_story_cards.sources()
    old = [i for i in items if i.get("kind") == "reading" and i["review_status"] == "published"]
    used = {i.get("content_id") for i in items if i.get("kind") == "story-video" and i.get("quiet")}
    added = 0
    for k in range(7):
        day = first + dt.timedelta(days=k); ds = day.isoformat()
        if ds in busy: continue
        pick = card = None
        for p in sorted(old, key=lambda p: p["date"]):   # the oldest reading that has a picture and no quiet-day Story yet
            if p.get("content_id") in used: continue
            card = plan_story_cards.card_for(p, src)
            if card: pick = p; break
        if not card: continue
        sid = f"{ds}-story-{pick['content_id']}"
        items.append({"id": sid, "date": ds, "time": QUIET_STORY_AT, "timezone": "Asia/Yerevan", "type": "STORY", "format": "STORIES",
                      "kind": "story-video", "content_id": pick["content_id"], "quiet": True, "title": f"{card['title']} story", "caption": "",
                      "review_status": "staged", "render": {"story_card": card}, "media": {"image_url": f"{BASE}/{sid}/story.jpg"}})
        used.add(pick["content_id"]); added += 1; print("quiet-day story", ds, pick["content_id"])
    if added and not a.dry_run:
        items.sort(key=lambda i: (i["date"], i["time"], i["id"]))
        QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(runs)} post(s) planned, {added} quiet-day stor{'y' if added == 1 else 'ies'}")


if __name__ == "__main__":
    main()
