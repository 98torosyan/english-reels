"""Word-set reels: 12 pictures, each word with British IPA and Armenian, said twice (reels/render_words.js).
Schedules one set on each chosen weekday at 13:00 Asia/Yerevan; "Render ahead" makes the video two days before.
Only sets whose 12 pictures and 14 voice clips are all in assets/words/<id>/ are planned.
Usage: python publish/plan_words.py --start 2026-12-02 [--days 2,5] [--time 13:00] [--only id ...] [--dry-run]"""
import argparse, datetime as dt, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "queue.json"
BASE = "https://98torosyan.github.io/english-reels-media"
# the season decides the order: winter and New Year first, garden, seaside and summer last
ORDER = ["winter-clothes", "breakfast", "fruit", "kitchen", "toys", "weather", "new-year", "sweets", "farm-animals", "pets", "vegetables",
         "school", "wild-animals", "bathroom", "transport", "bedroom", "music", "sports", "garden", "seaside", "summer-clothes"]


def ready(s):
    d = ROOT / "assets" / "words" / s["id"]
    need = [f"{k:02d}.jpg" for k in range(1, 13)] + [f"{k:02d}.mp3" for k in range(1, 13)] + ["intro.mp3", "outro.mp3"]
    return all((d / f).exists() for f in need)


def caption(s):
    words = "\n".join(f"{k}. {en} {ipa} — {hy}" for k, (en, ipa, hy, *_) in enumerate(s["words"], 1))
    return (f"{s['title']} · {s['title_hy']}\n12 բառ նկարներով · British pronunciation\n\n{words}\n\n"
            "Question: Which word is new for you? Write it in the comments!\n\n"
            "Լսի՛ր, կրկնի՛ր յուրաքանչյուր բառը բարձրաձայն։\n"
            "Պահի՛ր, որ վաղը նորից կրկնես, և ուղարկի՛ր ընկերոջդ։\n\n"
            "Անհատական և խմբային դասերի համար գրե՛ք Direct-ով։\nԱմբողջական դասերը ձայնով՝ bio-ի հղումով։\n\n"
            "#englishwords #learnenglish #englishvocabulary #անգլերեն #անգլերենիդասեր")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", required=True); ap.add_argument("--days", default="2,5", help="weekdays, Mon=0 (2,5 = Wed, Sat)")
    ap.add_argument("--time", default="13:00"); ap.add_argument("--only", nargs="*"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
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
                    "kind": "words", "content_id": s["id"], "title": f"12 words: {s['title']}", "caption": caption(s), "review_status": "staged",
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
