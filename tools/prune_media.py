"""Keep the public media site small (GitHub Pages serves at most ~1 GB): remove the media folders of posts that were
published more than --days days ago (reading reels stay until they are on YouTube). Instagram keeps its own copy, and every file stays in the media repo's git history.
Usage: python tools/prune_media.py --media-repo ../english-reels-media [--days 3] [--dry-run]"""
import argparse, datetime as dt, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--media-repo", required=True); ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    media = Path(a.media_repo).resolve(); today = dt.datetime.now(__import__("zoneinfo").ZoneInfo("Asia/Yerevan")).date()   # the plan is in Yerevan time
    items = json.loads((ROOT / "queue.json").read_text(encoding="utf-8"))["items"]
    freed = 0
    for i in items:
        if i.get("review_status") != "published": continue
        if (today - dt.date.fromisoformat(i["date"])).days <= a.days: continue
        if i.get("kind") in ("reading", "words") and i.get("format") == "REELS" and not i.get("youtube_id"): continue  # still needed for YouTube
        d = media / i["id"]
        if not d.is_dir(): continue
        size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file()); freed += size
        print("remove", i["id"], f"{size / 1e6:.0f} MB")
        if not a.dry_run: shutil.rmtree(d)
    # folders that no plan item uses any more (a post taken off the plan), dated more than --days days ago
    import re
    used = {i["id"] for i in items} | set(re.findall(r"english-reels-media/([^/\"]+)/", json.dumps(items)))
    back = ROOT / "publish" / "YOUTUBE_BACKFILL"
    if back.exists(): used |= {l.strip() for l in back.read_text().splitlines() if l.strip()}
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
