"""Keep the public media site small (GitHub Pages serves at most ~1 GB): remove the media folders of posts that were
published more than --days days ago (reading and word reels stay until they are on YouTube, at most --youtube-days days). Instagram keeps its own copy, and every file stays in the media repo's git history.
Usage: python tools/prune_media.py --media-repo ../english-reels-media [--days 3] [--dry-run]"""
import argparse, datetime as dt, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--media-repo", required=True); ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--youtube-days", type=int, default=14); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    media = Path(a.media_repo).resolve(); today = dt.datetime.now(__import__("zoneinfo").ZoneInfo("Asia/Yerevan")).date()   # the plan is in Yerevan time
    items = json.loads((ROOT / "queue.json").read_text(encoding="utf-8"))["items"]
    freed = 0
    def done(i):   # this post no longer needs its files on the media site
        age = (today - dt.date.fromisoformat(i["date"])).days
        if i.get("review_status") in ("staged", "draft") or age <= a.days: return False
        if i.get("review_status") != "published": return True   # failed or taken off the plan long ago
        # reading and word reels stay until they are on YouTube (the backfill retries them for 14 days), never longer,
        # so a YouTube outage can not fill the site up
        return not (i.get("kind") in ("reading", "words") and i.get("format") == "REELS" and not i.get("trial") and not i.get("youtube_id") and age <= a.youtube_days)
    users = {}   # media folder -> the plan items whose files are in it (one folder can hold several posts' files)
    for i in items:
        for f in {i["id"]} | {u.split("english-reels-media/", 1)[1].split("/", 1)[0] for u in json.dumps(i.get("media") or {}).split('"') if "english-reels-media/" in u}:
            users.setdefault(f, []).append(i)
    back = ROOT / "publish" / "YOUTUBE_BACKFILL"
    keep = {l.strip() for l in back.read_text().splitlines() if l.strip()} if back.exists() else set()
    import re
    for name, its in sorted(users.items()):
        d = media / name
        if not re.match(r"\d{4}-\d\d-\d\d-", name) or not d.is_dir() or not all(done(i) for i in its) or any(i["id"] in keep and not i.get("youtube_id") for i in its): continue
        size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file()); freed += size
        print("remove", name, f"{size / 1e6:.0f} MB")
        if not a.dry_run: shutil.rmtree(d)
    # folders that no plan item uses any more (a post taken off the plan), dated more than --days days ago
    used = {i["id"] for i in items} | set(re.findall(r"english-reels-media/([^/\"]+)/", json.dumps(items)))
    used |= keep
    for d in sorted(media.iterdir()):
        m = re.match(r"(\d{4}-\d\d-\d\d)-", d.name)
        if not d.is_dir() or not m or d.name in used: continue
        if (today - dt.date.fromisoformat(m.group(1))).days <= a.days: continue
        size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file()); freed += size
        print("remove unused", d.name, f"{size / 1e6:.0f} MB")
        if not a.dry_run: shutil.rmtree(d)
    print(f"freed {freed / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
