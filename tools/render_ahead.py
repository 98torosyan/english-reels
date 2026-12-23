"""Just-in-time media: for staged posts due within --days days whose files are not in the media repo yet, render them
and put them in place. Posts say how in item["render"]: {"reading": "<reading id>"} (reels/render_reading.js), {"words": "<set id>"} (reels/render_words.js), {"say": "<spec json>"} (reels/render_say.js) or
{"story_card": {...}} (a still Story picture for a post, reels/story_still.js). Any other kind is reported, never skipped silently.
This keeps the public media site small (only the next few days live there) and needs no computer: the daily
"Render ahead" workflow runs it. Usage: python tools/render_ahead.py --media-repo ../english-reels-media [--days 3]"""
import argparse, datetime as dt, json, os, shutil, signal, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RENDER_TIMEOUT = 3600   # seconds per step: one stuck render must not hold the whole night's job until its time limit


def _run(cmd, *, cwd=None, stdout=None, env=None, check=True, timeout=RENDER_TIMEOUT):
    """subprocess.run with a time limit that also stops what the step started (Chrome, ffmpeg), not only the step."""
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=stdout, env=env, start_new_session=True)
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try: os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        proc.wait()
        raise
    if check and proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)
    return proc
OUT = (ROOT / ".." / ".." / "outputs" / "english-reels-samples").resolve()


def files_for(item):
    m = item["media"]
    return [u.split("english-reels-media/", 1)[1] for u in [m.get("video_url"), m.get("image_url"), m.get("cover_url"), *(m.get("slides") or [])] if u]


def reading_cover(i, folder):
    """Reel cover for a story: its first picture, large and whole, and the title, both inside the middle 1080×1440
    that the profile grid shows (reels/story_still.js, cover mode). A story.jpg next to the pictures (the whole first
    picture, when 1.jpg is framed for the reel) is used instead. Falls back to the video's first frame."""
    d = ROOT / "assets" / "reading" / i
    pic = d / "story.jpg" if (d / "story.jpg").exists() else d / "1.jpg"
    story = next((s for s in json.loads((ROOT / "reels" / "data" / "reading.json").read_text(encoding="utf-8"))["stories"] if s["id"] == i), None)
    if not pic.exists() or not story: return False
    work = folder / ".card"; work.mkdir(exist_ok=True)
    (work / "cover.json").write_text(json.dumps({"picture": str(pic), "title": story["title"], "cover": "poster"}), encoding="utf-8")
    _run(["node", str(ROOT / "reels" / "story_still.js"), str(work / "cover.json"), str(folder / "cover.jpg")], cwd=ROOT, check=True, timeout=RENDER_TIMEOUT)
    shutil.rmtree(work, ignore_errors=True); (folder / ".cover3").write_text("1"); return True


def render(item, media):
    spec = item["render"]; folder = media / item["id"]; folder.mkdir(parents=True, exist_ok=True)
    if "reading" in spec:
        i = spec["reading"]; env = {**os.environ}
        if spec.get("living"):   # living pictures: soft depth movement made from the stills (tools/living_pictures.py)
            live = ROOT / ".render-work" / "live" / i; shutil.rmtree(live, ignore_errors=True)
            _run(["python", str(ROOT / "tools" / "living_pictures.py"), i, str(live)], cwd=ROOT, check=True, timeout=RENDER_TIMEOUT); env["LIVE"] = "1"
        if spec.get("music"): env["MUSIC_TRACK"] = str(ROOT / "music" / spec["music"])
        _run(["node", "reels/render_reading.js", i], cwd=ROOT, check=True, timeout=RENDER_TIMEOUT, stdout=subprocess.DEVNULL, env=env)
        shutil.copy2(OUT / f"reading-{i}.mp4", folder / f"reading-{i}.mp4")
        if not reading_cover(i, folder):
            from PIL import Image
            Image.open(OUT / f"reading-{i}.png").convert("RGB").save(folder / "cover.jpg", "JPEG", quality=92)
    elif "story_card" in spec:   # a still Story picture for a post (reels/story_still.js)
        c = dict(spec["story_card"]); work = folder / ".card"; work.mkdir(exist_ok=True)
        if c.get("picture"): c["picture"] = str(ROOT / c["picture"])
        if c.get("words"): c["words"] = [[w, str(ROOT / f)] for w, f in c["words"]]
        (work / "spec.json").write_text(json.dumps(c), encoding="utf-8")
        _run(["node", str(ROOT / "reels" / "story_still.js"), str(work / "spec.json"), str(folder / "story.jpg")], cwd=ROOT, check=True, timeout=RENDER_TIMEOUT)
        shutil.rmtree(work)
    elif "words" in spec:   # a word-set reel (reels/render_words.js): 12 pictures, word, IPA, Armenian, voice twice
        i = spec["words"]; env = {**os.environ}
        if spec.get("music"): env["MUSIC_TRACK"] = str(ROOT / "music" / spec["music"])
        _run(["node", "reels/render_words.js", i], cwd=ROOT, check=True, timeout=RENDER_TIMEOUT, stdout=subprocess.DEVNULL, env=env)
        shutil.copy2(OUT / f"words-{i}.mp4", folder / f"words-{i}.mp4")
        from PIL import Image
        Image.open(OUT / f"words-{i}.png").convert("RGB").save(folder / "cover.jpg", "JPEG", quality=92)
    elif "say" in spec:   # short word reels (reels/render_say.js): "This or that?" pairs and "Say it right"
        name = item["id"]
        _run(["node", "reels/render_say.js", str(ROOT / spec["say"]), name], cwd=ROOT, check=True, timeout=RENDER_TIMEOUT, stdout=subprocess.DEVNULL, env={**os.environ})
        shutil.copy2(OUT / f"{name}.mp4", folder / f"{name}.mp4")
        from PIL import Image
        Image.open(OUT / f"{name}.png").convert("RGB").save(folder / "cover.jpg", "JPEG", quality=92)
    else:
        raise ValueError(f"unknown render kind {sorted(spec)}: only reading, words, say and story_card exist now")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--media-repo", required=True); ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--only", nargs="*", help="render these item ids whatever their date"); a = ap.parse_args()
    media = Path(a.media_repo).resolve(); today = dt.datetime.now(__import__("zoneinfo").ZoneInfo("Asia/Yerevan")).date()   # the plan is in Yerevan time
    items = json.loads((ROOT / "queue.json").read_text(encoding="utf-8"))["items"]; failed = []
    for it in items:
        if not it.get("render") or it.get("review_status") not in ("staged", "draft"): continue
        if a.only is not None:
            if it["id"] not in a.only: continue
        elif it["review_status"] != "staged" or not 0 <= (dt.date.fromisoformat(it["date"]) - today).days <= a.days: continue
        missing = [f for f in files_for(it) if not (media / f).exists()]
        folder = media / it["id"]
        if not missing and "reading" in it["render"] and not (folder / ".cover3").exists():   # rendered before the new cover
            try:
                if reading_cover(it["render"]["reading"], folder): print("new cover", it["id"], flush=True)
            except Exception as e: failed.append(f"{it['id']} cover: {e}")
        if not missing and a.only is None: continue   # --only renders again even when the files are there (design changes)
        print("render", it["id"], flush=True)
        try:
            render(it, media)
        except Exception as e:   # one broken post must not stop the others
            failed.append(f"{it['id']}: {e}"); continue
        still = [f for f in files_for(it) if not (media / f).exists()]
        if still: failed.append(f"{it['id']}: still missing {still}")
    if failed: raise SystemExit("Not rendered:\n" + "\n".join(failed))


if __name__ == "__main__":
    main()
