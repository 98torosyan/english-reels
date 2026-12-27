"""Word-set reels: 12 pictures, each word with British IPA and Armenian, said twice (reels/render_words.js).
Schedules one set on each chosen weekday (Mon, Wed, Fri) at 20:00 Asia/Yerevan (default; daily words come from autoplan); "Render ahead" makes the video two days before.
Only sets whose 12 pictures and 14 voice clips are all in assets/words/<id>/ are planned.
Usage: python publish/plan_words.py --start 2026-12-02 [--days 2,5] [--time 20:00] [--only id ...] [--dry-run]"""
import argparse, datetime as dt, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "queue.json"
BASE = "https://98torosyan.github.io/english-reels-media"
# the season decides the order: winter and New Year first, garden, seaside and summer last
ORDER = ["winter-clothes", "breakfast", "fruit", "kitchen", "toys", "weather", "new-year", "sweets", "farm-animals", "pets", "vegetables",
         "school", "wild-animals", "bathroom", "transport", "bedroom", "music", "sports",
         # the December sets: indoor and winter-friendly ones first, outdoor ones nearer spring
         "feelings", "city", "baking", "space", "technology", "birds", "party", "daily-routine", "dinner", "street", "accessories",
         "colours", "more-vegetables", "actions", "nature", "baby-animals", "more-fruit", "playground", "camping",
         "garden", "seaside", "summer-clothes",
         # the January sets: animals every other day
         "wild-animals-2", "clothes-3", "animal-parts", "rooms", "cold-animals", "more-kitchen", "wild-animals-3", "more-food", "more-sports", "home-things", "at-the-doctors",
         # file 19: five easy sets, each next to a different kind of picture
         "seasons-and-sky", "more-bathroom", "fruit-3", "more-jobs", "on-the-desk"]


def ready(s):
    d = ROOT / "assets" / "words" / s["id"]
    need = [f"{k:02d}.jpg" for k in range(1, 13)] + [f"{k:02d}.mp3" for k in range(1, 13)] + ["intro.mp3", "outro.mp3"]
    return all((d / f).exists() for f in need)


QUESTIONS = [("Which word is new for you?", "Ո՞ր բառն էր քեզ համար նոր։ Գրի՛ր մեկնաբանություններում 👇"),
             ("How many words did you know? Write a number from 1 to 12!", "Քանի՞ բառ գիտեիր։ Գրի՛ր թիվը 1-ից 12 👇"),
             ("Which word is the hardest to say?", "Ո՞ր բառն է ամենադժվարն արտասանել։ Գրի՛ր մեկնաբանություններում 👇"),
             ("Can you write a sentence with one of these words?", "Գրի՛ր մի նախադասություն այս բառերից մեկով 👇"),
             ("Which picture do you like most?", "Ո՞ր նկարն է քեզ ամենաշատը դուր գալիս։ Գրի՛ր բառը 👇")]


def caption(s, k=0):
    words = "\n".join(f"{n}. {en} {ipa} — {hy}" for n, (en, ipa, hy, *_) in enumerate(s["words"], 1))
    q_en, q_hy = QUESTIONS[k % len(QUESTIONS)]
    # the first line, "<title> in English <emoji> 12 words with pictures", is added at publish time (caption_reach.py)
    return (f"{s['title_hy']} · 12 անգլերեն բառ՝ նկարներով և բրիտանական արտասանությամբ 🇬🇧\n\n"
            "👂 Լսի՛ր  →  🗣️ կրկնի՛ր բարձրաձայն  →  📌 պահի՛ր\n\n"
            f"{words}\n\n"
            f"{q_en} 🇬🇧\n{q_hy}\n\n"
            "Ուղարկի՛ր նրան, ով անգլերեն է սովորում 📩\n\n"
            "Անհատական և խմբային դասերի համար գրե՛ք Direct-ով։\nԱմբողջական դասերը ձայնով՝ bio-ի հղումով։\n\n"
            + " ".join((s.get("tags") or [])[:1] + ["#englishvocabulary", "#learnenglish", "#britishenglish", "#անգլերեն"]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", required=True); ap.add_argument("--days", default="0,2,4", help="weekdays, Mon=0 (0,2,4 = Mon, Wed, Fri)")
    ap.add_argument("--time", default="20:00"); ap.add_argument("--only", nargs="*"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    sets = {s["id"]: s for s in json.loads((ROOT / "reels/data/words.json").read_text(encoding="utf-8"))["sets"]}
    q = json.loads(QUEUE.read_text(encoding="utf-8")); items = q["items"]
    done = {i.get("content_id") for i in items if i.get("kind") == "words"}
    taken = {(i["date"], i["time"]) for i in items}
    order = a.only or [i for i in ORDER if i in sets] + [i for i in sets if i not in ORDER]
    todo = [sets[i] for i in order if i in sets and i not in done]
    skipped = [s["id"] for s in todo if not ready(s)]; todo = [s for s in todo if ready(s)]
    weekdays = {int(x) for x in a.days.split(",")}
    day = dt.date.fromisoformat(a.start); new = []
    for s in todo:
        while day.weekday() not in weekdays or (day.isoformat(), a.time) in taken: day += dt.timedelta(days=1)
        rid = f"{day.isoformat()}-words-{s['id']}"
        new.append({"id": rid, "date": day.isoformat(), "time": a.time, "timezone": "Asia/Yerevan", "type": "REEL", "format": "REELS",
                    "kind": "words", "content_id": s["id"], "title": f"12 words: {s['title']}", "caption": caption(s, ORDER.index(s["id"]) if s["id"] in ORDER else 0), "review_status": "staged",
                    "render": {"words": s["id"], "music": s.get("music") or "little-steps.m4a"},
                    "media": {"video_url": f"{BASE}/{rid}/words-{s['id']}.mp4", "cover_url": f"{BASE}/{rid}/cover.jpg"}})
        print("scheduled", day, s["id"]); day += dt.timedelta(days=1)
    if skipped: print("not ready yet (pictures or voices missing):", " ".join(skipped))
    if a.dry_run or not new: return
    items += new; items.sort(key=lambda i: (i["date"], i["time"], i["id"]))
    QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(len(new), "word reels planned")


if __name__ == "__main__":
    main()
