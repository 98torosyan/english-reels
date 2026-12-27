"""Whole-system check before publishing. Usage: python qc/system_check.py --media-repo ../english-reels-media
Prints FAIL / WARN lines and a summary; exit code 1 if anything FAILs."""
import argparse, json, re, subprocess, sys, datetime as dt
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "publish"))
from caption_reach import improve  # noqa: E402
BASE = "https://98torosyan.github.io/english-reels-media/"
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️✅❌✔✖✨]")
FORBIDDEN = re.compile(r"\b(AI|ChatGPT|GPT|OpenAI|Gemini|Claude|Codex|Midjourney|DALL-E|generated|Anthropic)\b", re.I)
fails, warns = [], []
def fail(m): fails.append(m)
def warn(m): warns.append(m)

def ffprobe(path):
    ff = ROOT / "node_modules/ffmpeg-static/ffmpeg"
    r = subprocess.run([str(ff), "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    info = r.stderr
    dim = re.search(r"Video: .*?(\d{3,4})x(\d{3,4})", info)
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    secs = int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]) if dur else 0
    return (int(dim[1]), int(dim[2])) if dim else None, secs, "Audio:" in info

def in_git(repo, path):
    """True when the media repo has the file committed (a sparse local checkout may not show it on disk)."""
    return subprocess.run(["git", "cat-file", "-e", f"HEAD:{path}"], cwd=repo, capture_output=True).returncode == 0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--media-repo", required=True); a = ap.parse_args()
    media = Path(a.media_repo).resolve()
    q = json.loads((ROOT / "queue.json").read_text(encoding="utf-8"))["items"]
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=4)))
    ids = Counter(i["id"] for i in q)
    for k, n in ids.items():
        if n > 1: fail(f"duplicate id {k}")
    slots = defaultdict(list)
    for i in q:
        iid, st = i["id"], i.get("review_status")
        when = dt.datetime.fromisoformat(f"{i['date']}T{i['time']}:00+04:00")
        if st == "published":
            if not i.get("published_at"): fail(f"{iid}: published without published_at")
            continue
        if st == "staged" and when < now - dt.timedelta(hours=6): fail(f"{iid}: staged but its time passed more than 6 h ago (will never publish)")
        if st in {"draft", "approved"} and when < now + dt.timedelta(days=2) and when > now: warn(f"{iid}: still {st}, due {i['date']} {i['time']}")
        if i["format"] != "STORIES": slots[(i["date"], i["time"], i["format"])].append(iid)
        cap = i.get("caption", "")
        if EMOJI.search(cap) and i.get("kind") not in ("words", "say"): fail(f"{iid}: emoji in caption: {EMOJI.findall(cap)}")   # word reel captions use emoji by design
        if FORBIDDEN.search(cap): fail(f"{iid}: forbidden word in caption")
        if i["format"] != "STORIES" and st == "staged" and cap.strip():
            posted = improve(i)   # the caption as it really goes out (hook line, five hashtags)
            if FORBIDDEN.search(posted): fail(f"{iid}: forbidden word in the posted caption")
            if not 3 <= posted.split("\n")[-1].count("#") <= 5: warn(f"{iid}: the posted caption does not end with 3-5 hashtags")
            if i.get("kind") == "reading" and "?" not in posted.split("Թարգմանություն՝")[-1]: warn(f"{iid}: no question for comments")
        if len(cap) > 2200: fail(f"{iid}: caption too long ({len(cap)})")
        if cap.count("#") > 30: fail(f"{iid}: too many hashtags")
        if i["format"] != "STORIES" and st in {"staged", "approved"}:
            if "bio" not in cap: warn(f"{iid}: caption has no link line")
            if not cap.strip(): fail(f"{iid}: empty caption")
        if st != "staged": continue
        m = i.get("media") or {}
        urls = [m.get("video_url"), m.get("image_url"), *(m.get("slides") or m.get("children") or [])]
        urls = [u for u in urls if u]
        if not urls: fail(f"{iid}: staged without media"); continue
        for u in urls:
            if isinstance(u, dict): u = u.get("image_url") or u.get("video_url")
            if not u.startswith(BASE): fail(f"{iid}: media outside the media site: {u}"); continue
            f = media / u[len(BASE):]
            if not f.exists() and in_git(media, u[len(BASE):]): continue   # sparse checkout: the file is in the repo, just not on disk
            if not f.exists():
                # rendered just in time by "Render ahead" (tools/render_ahead.py): fine until 2 days before it is due
                if i.get("render") and when > now + dt.timedelta(days=2): continue
                fail(f"{iid}: media file missing in media repo: {u[len(BASE):]}"); continue
            if f.suffix == ".mp4":
                dim, secs, audio = ffprobe(f)
                if dim not in ((1080, 1920), (1872, 3328), (1080, 1350), (1872, 2340)): fail(f"{iid}: video size {dim}")
                if not audio: fail(f"{iid}: video has no audio")
                if not 3 <= secs <= 90: fail(f"{iid}: video length {secs:.1f}s outside 3–90 s")
                off = i.get("thumb_offset")
                if off and off / 1000 > secs: fail(f"{iid}: cover time beyond video end")
            elif f.suffix.lower() in {".jpg", ".jpeg"}:
                from PIL import Image
                w, h = Image.open(f).size
                want = [(1080, 1920), (2160, 3840)] if i["format"] == "STORIES" else [(1080, 1350)]   # still Stories are 2160x3840
                if (w, h) not in want: fail(f"{iid}: image {w}x{h}, expected {want}")
            else:
                fail(f"{iid}: unsupported media type {f.suffix}")
        if i["format"] == "CAROUSEL" and not 2 <= len(urls) <= 10: fail(f"{iid}: carousel has {len(urls)} slides")
    for (d, t, fmt), lst in slots.items():
        if len(lst) > 1 and fmt == "REELS": warn(f"{d} {t}: {len(lst)} reels at the same time: {lst}")
    # media repo pushed?
    r = subprocess.run(["git", "status", "--porcelain"], cwd=media, capture_output=True, text=True)
    if r.stdout.strip(): fail(f"media repo has uncommitted files ({len(r.stdout.splitlines())})")
    r = subprocess.run(["git", "log", "--oneline", "@{u}..HEAD"], cwd=media, capture_output=True, text=True)
    if r.stdout.strip(): fail("media repo has unpushed commits")
    # content data
    planned = {i.get("content_id") for i in q if i.get("kind") == "reading" and i.get("review_status") in ("staged", "draft")}
    for st in json.loads((ROOT / "reels/data/reading.json").read_text(encoding="utf-8"))["stories"]:
        tj = ROOT / "assets/reading" / st["id"] / "p.json"
        # a story that is not planned yet only waits for its pictures/voice (autoplan plans it once they are there)
        miss = fail if st["id"] in planned else warn
        if not ((ROOT / "assets/reading" / f"{st['id']}.jpg").exists() or (ROOT / "assets/reading" / st["id"] / "1.jpg").exists()):
            miss(f"reading {st['id']}: picture missing")
        if not tj.exists(): miss(f"reading {st['id']}: voice missing"); continue
        j = json.loads(tj.read_text())
        if j.get("text") != st["en"] or j.get("tag") != st["voice"] or len(j.get("words", [])) != len(st["en"].split()): fail(f"reading {st['id']}: voice stale")
    for f in [ROOT / "reels/data/reading.json"]:
        txt = f.read_text(encoding="utf-8")
        if EMOJI.search(txt): fail(f"{f.name}: emoji in content")
    for p in ["publish/ENABLED"]:
        if not (ROOT / p).exists(): warn(f"{p} missing: publishing is paused")
    print("\n".join(["FAIL  " + m for m in fails] + ["WARN  " + m for m in warns]))
    print(f"\n{len(fails)} fail, {len(warns)} warn, {len(q)} queue items checked")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
