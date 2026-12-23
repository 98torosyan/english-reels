"""Give every reel and carousel its own Story half an hour later: one still, sharp picture Story (reels/story_still.js,
rendered ahead by "Render ahead"). A reading shows its whole picture, the title and a large hook (the post's first
sentence); a word set shows all 12 pictures with their words. Posts that already have their Story are skipped.
Also turns Stories still waiting to be posted into this still form.
Usage: python publish/plan_story_cards.py [--from YYYY-MM-DD] [--dry-run]"""
import argparse, datetime as dt, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "queue.json"
BASE = "https://98torosyan.github.io/english-reels-media"
GAP = 30   # minutes after the post
STYLE = "peach"   # the owner's choice (warm picture-book page)


def data(name):
    d = json.loads((ROOT / "reels" / "data" / f"{name}.json").read_text(encoding="utf-8"))
    items = d if isinstance(d, list) else d.get("stories") or d.get("items") or []
    return {x["id"]: x for x in items if isinstance(x, dict) and "id" in x}


def clean(s): return re.sub(r"\s+", " ", re.sub(r"[\[\]‘’“”]", "", s)).strip()


def hook_of(text):
    """The first sentence (or two short ones), at most ~64 letters, broken into two lines near the middle."""
    parts = re.findall(r"[^.!?]+[.!?]", clean(text)) or [clean(text)]
    h = parts[0].strip()
    if len(h) < 26 and len(parts) > 1 and len(h) + len(parts[1]) < 64: h += " " + parts[1].strip()
    if len(h) > 64: h = h[:64].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    words = h.split(); best = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(h) / 2), default=0)
    return " ".join(words[:best]) + "\n" + " ".join(words[best:]) if best else h


def card_for(item, src):
    kind, cid = item.get("kind"), item.get("content_id")
    pic = title = text = None
    if kind == "reading" and cid in src["reading"]:
        r = src["reading"][cid]; title, text = r["title"], r.get("en", "")
        pic = next((p for p in (f"assets/reading/{cid}/1.jpg", r.get("picture") and f"assets/{r['picture']}") if p and (ROOT / p).exists()), None)
    if kind == "words" and cid in src["words"]:   # word reels: all 12 pictures with their words
        w = src["words"][cid]; pics = [[x[0], f"assets/words/{cid}/{k + 1:02d}.jpg"] for k, x in enumerate(w["words"][:12])]
        if len(pics) < 12 or not all((ROOT / f).exists() for _, f in pics): return None
        return {"title": clean(w["title"]), "words": pics, "style": STYLE}
    if not (pic and title and text and (ROOT / pic).exists()): return None
    return {"picture": pic, "title": clean(title), "hook": hook_of(text), "style": STYLE}


def sources():
    return {"reading": data("reading"), "words": {x["id"]: x for x in json.loads((ROOT / "reels/data/words.json").read_text(encoding="utf-8"))["sets"]}}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--from", dest="start"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    start = a.start or dt.date.today().isoformat()
    q = json.loads(QUEUE.read_text(encoding="utf-8")); items = q["items"]
    src = sources()
    have = {(i.get("content_id"), i["date"]) for i in items if i["format"] == "STORIES" and i.get("kind") == "story-video"}
    taken = {(i["date"], i["time"]) for i in items}
    # a Story follows its post: held while the post is held, staged once the post is staged
    posts = {(i.get("content_id"), i["date"]): i for i in items if i["format"] in ("REELS", "CAROUSEL")}
    synced = 0
    for st in items:
        if st["format"] == "STORIES" and st.get("kind") == "story-video" and st["date"] >= start:
            p = posts.get((st.get("content_id"), st["date"]))
            if p and p["review_status"] in ("staged", "draft") and st["review_status"] in ("staged", "draft") and st["review_status"] != p["review_status"]:
                st["review_status"] = p["review_status"]; synced += 1
    for st in items:   # Stories still waiting: from the old video card to the still picture
        if st["format"] == "STORIES" and st.get("kind") == "story-video" and st["date"] >= start and st["review_status"] in ("staged", "draft") \
                and "video_url" in st.get("media", {}):
            p = posts.get((st.get("content_id"), st["date"])); card = p and card_for(p, src)
            if card:
                st["render"] = {"story_card": card}; st["media"] = {"image_url": f"{BASE}/{st['id']}/story.jpg"}; synced += 1
    added = []
    for it in sorted(items, key=lambda x: (x["date"], x["time"])):
        if it["date"] < start or it["format"] not in ("REELS", "CAROUSEL") or it.get("review_status") not in ("staged", "draft"): continue
        if it.get("kind") == "motion" or it.get("trial") or (it.get("content_id"), it["date"]) in have: continue   # trial reels go to non-followers: no Story
        card = card_for(it, src)
        if not card: print("no picture/text for", it["id"]); continue
        t = dt.datetime.strptime(it["time"], "%H:%M") + dt.timedelta(minutes=GAP)
        while (it["date"], t.strftime("%H:%M")) in taken: t += dt.timedelta(minutes=5)
        sid = f"{it['date']}-story-{it['content_id']}"
        new = {"id": sid, "date": it["date"], "time": t.strftime("%H:%M"), "timezone": it.get("timezone", "Asia/Yerevan"), "type": "STORY",
               "format": "STORIES", "kind": "story-video", "content_id": it["content_id"], "title": f"{card['title']} story", "caption": "",
               "review_status": it["review_status"], "render": {"story_card": card}, "media": {"image_url": f"{BASE}/{sid}/story.jpg"}}
        items.append(new); taken.add((new["date"], new["time"])); added.append(new)
        print(new["date"], new["time"], card["title"], "|", card.get("hook", f"{len(card.get('words', []))} words").replace("\n", " / "))
    if a.dry_run or not (added or synced): return
    items.sort(key=lambda x: (x["date"], x["time"], x["id"]))
    QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(len(added), "stories added")


if __name__ == "__main__":
    main()
