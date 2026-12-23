"""Publish the queue items that are due now (used by the scheduled workflow).

An item is due when review_status == "staged", it has media URLs, it is not yet
published, and its date/time (Asia/Yerevan) is in the past but less than
MAX_LATE_HOURS ago. Publishes up to eight due items per run, oldest first. DRY_RUN=1 sends nothing.
"""
import json, os, sys, tempfile, time, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish  # noqa: E402
import caption_reach  # noqa: E402
import crosspost  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "queue.json"
TZ = ZoneInfo("Asia/Yerevan")
MAX_LATE = timedelta(hours=float(os.environ.get("MAX_LATE_HOURS", "6")))
SLOT_OF = {"reading": "13:30", "words": "20:00"}   # the two daily reels from 24 Dec 2026 (their Stories 30 minutes later)
NEW_SLOTS_FROM = datetime(2026, 12, 24).date()


# The first comment under each new post: one warm, easy question in English. Each kind has its own list and the
# lines take turns (the n-th post of a kind gets line n), so the comments never repeat back to back.
FIRST_COMMENTS = {
    "words": [
        "Which word was new for you today? 👇",
        "How many did you know before the end? Be honest 😄",
        "Pick one word and use it in a sentence below ✍️",
        "Which picture did you guess first? 👀",
        "Your favourite word from this list? Tell us 💬",
        "Did any word surprise you? Write it here 👇",
        "Say them out loud with the video — it really helps 🗣️",
        "Which word will you use this week? 🌟",
        "Save this for later and test yourself tomorrow 📌",
        "Who would you send this to? Tag a friend who is learning English 💛",
    ],
    "reading": [
        "Did you understand the story without the translation? 🙌",
        "What was your favourite moment in the story? 💬",
        "Which new word did you learn today? 👇",
        "Can you tell this story in one sentence? Try it below ✍️",
        "How would you end this story? 🌙",
        "Read it once more without the sound. Is it easier now? 📖",
        "Who is your favourite character? 💛",
        "Write one word from the story that you like 🌟",
        "Did you read along with the voice? 🎧",
        "What happens next? Tell us your idea 👇",
    ],
    "say": [
        "Which pair was new for you? 👇",
        "Did you know the difference before? Be honest 😄",
        "Which pair should we explain next? 💬",
        "Use one of these words in a sentence below ✍️",
        "Tag a friend who mixes these up 😉",
    ],
}


def first_comment(item, queue=None):
    if item.get("format") == "STORIES": return ""
    if item.get("first_comment"): return item["first_comment"]
    lines = FIRST_COMMENTS.get(item.get("kind"), [])
    if not lines: return ""
    done = sum(1 for i in (queue or {}).get("items", []) if i.get("kind") == item.get("kind") and i.get("review_status") == "published"
               and i.get("format") != "STORIES")
    return lines[done % len(lines)]


def due_items(queue: dict, now: datetime) -> list[dict]:
    out = []
    for item in queue["items"]:
        if item.get("review_status") != "staged" or item.get("published_at") or not item.get("media"):
            continue
        when = datetime.fromisoformat(f"{item['date']}T{item['time']}").replace(tzinfo=TZ)
        if item.get("format") == "STORIES" and _post_not_live(queue, item):   # a Story never goes out before its own post
            continue
        if when <= now < when + MAX_LATE:
            out.append(item)
    return sorted(out, key=lambda i: (i["date"], i["time"]))


def _when(i):
    return datetime.fromisoformat(f"{i['date']}T{i['time']}").replace(tzinfo=TZ)


def _post_not_live(queue: dict, story: dict) -> bool:
    """True while the post this Story belongs to (same content, up to two hours earlier) is not on Instagram yet."""
    return any(i.get("format") != "STORIES" and i.get("content_id") == story.get("content_id") and not i.get("published_at")
               and i.get("review_status") in ("staged", "failed", "draft")
               and timedelta(0) < _when(story) - _when(i) <= timedelta(hours=2) for i in queue["items"])


def _season_ok(item, day):
    """A New Year post never moves past its season (autoplan.newyear_ok, the same rule the planner uses).
    None when the rule cannot be read: the post then stays where it is and the watchdog keeps reporting it."""
    try:
        import autoplan
        data = {"reading": ("reels/data/reading.json", "stories"), "words": ("reels/data/words.json", "sets")}.get(item.get("kind"))
        if not data: return True
        rows = json.loads((ROOT / data[0]).read_text(encoding="utf-8"))[data[1]]
        row = next((r for r in rows if r.get("id") == item.get("content_id")), None)
        return autoplan.newyear_ok(day, row) if row else True
    except Exception as error:
        print(f"season check failed for {item.get('id')} ({type(error).__name__}: {error})")
        return None


def found_live(item, client, user_id):
    """For a missed post: True when it is on Instagram already, False when it is not, None when that cannot be told now
    (then it is not moved: moving a live post would post it a second time on its new day). Asked for every missed post,
    tried or not: a run whose record was lost (its queue push failed) leaves no mark of having tried."""
    cid = str(item.get("container_id") or "").strip()
    unread = False
    if cid:
        try:
            if str(client.request("GET", cid, {"fields": "status_code"}).get("status_code", "")) == "PUBLISHED": return True
        except publish.PublishError as error:
            # Instagram no longer knows the container (it expired), or cannot answer now: the caption check below decides
            unread = publish.is_transient(error)
    if item.get("format") == "STORIES": return None if unread else False   # no caption to look for
    try: caption = caption_reach.improve(item)
    except Exception: caption = item.get("caption", "")   # as main() does: the caption it would have posted with
    try:
        return bool(publish.find_existing(client, user_id, caption))
    except Exception as error:
        print(f"could not tell whether {item.get('id')} is live ({error})"); return None


def save(queue: dict) -> None:
    """Write queue.json in one step (a run stopped half-way must never leave a cut-off file behind)."""
    tmp = QUEUE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, QUEUE)


def recover_missed(queue: dict, now: datetime, horizon: int = 120, check=None) -> list[str]:
    """A post whose time passed more than MAX_LATE ago without being published (the clock that wakes this workflow
    stopped, 11 Dec 2026) is never lost: it moves, together with its Story, to the first day on which both of their
    times are free. Ids stay the same, so the media folders (named after the id) are used as they are.
    A Story whose post already went out is not posted on its own any more: it is marked "skipped".
    `check(item)` (found_live) is asked first: a post that went live without being marked is marked published, never
    moved; when it cannot be told, the post waits for the next run. Only after a full week of answers that cannot tell
    (counted from the first one, not from its day) is it marked failed for a person to look at: failed is never
    posted, so it can never be posted twice. `check` answers "later" when this run has no time left to ask: no answer."""
    items = queue["items"]
    live = lambda i: i.get("review_status") in ("staged", "published", "draft")
    missed = lambda i: (i.get("review_status") == "staged" and not i.get("published_at") and i.get("media") and _when(i) + MAX_LATE <= now)
    taken = {(i["date"], i["time"]) for i in items if live(i)}
    notes, stamp = [], now.isoformat(timespec="minutes")

    def story_of(post):   # its Story: same content, up to two hours later (normally +30 min; may be after midnight)
        c = [i for i in items if i.get("format") == "STORIES" and i.get("content_id") == post.get("content_id") and i.get("review_status") == "staged"
             and timedelta(0) < _when(i) - _when(post) <= timedelta(hours=2)]
        return min(c, key=_when) if c else None

    paired = set()

    def give_up(post, story, reason):   # waited too long to tell: a person decides (failed is never posted)
        post.update(review_status="failed", failed_reason=reason, moved_at=stamp)
        if story: story.update(review_status="skipped", skipped_reason="its post failed", moved_at=stamp)
        notes.append(f"{post['id']}: {reason}, marked failed")

    def unknown_for_a_week(post, key):   # the first "cannot tell" is kept; a definite answer clears it
        post.setdefault(key, stamp)
        try: since = datetime.fromisoformat(post[key])
        except (TypeError, ValueError): post[key] = stamp; return False
        if since.tzinfo is None: since = since.replace(tzinfo=TZ)
        return now - since >= timedelta(days=7)

    for post in sorted((i for i in items if i.get("format") != "STORIES" and missed(i)), key=_when):
        story = story_of(post); gap = _when(story) - _when(post) if story else None
        if check:
            is_live = check(post)
            if is_live == "later":   # this run's time for checks is used up (slow answers): the next run asks
                if unknown_for_a_week(post, "unknown_since"):
                    give_up(post, story, "missed, and for a week it could not be told whether it is live"); continue
                paired.add(id(story)); notes.append(f"{post['id']}: missed, checked on the next run; waits"); continue
            if is_live is None:   # cannot tell now (network, rate limit, an expired token): it stays, the next run asks again
                if unknown_for_a_week(post, "unknown_since"):
                    give_up(post, story, "missed, and for a week it could not be told whether it is live"); continue
                paired.add(id(story)); notes.append(f"{post['id']}: missed, could not check whether it is live; waits"); continue
            post.pop("unknown_since", None)
            if is_live:   # it went out, only the mark was lost: never post it again; its Story, hours late now, is skipped
                post.update(review_status="published", published_at=stamp, found_live_at=stamp)
                if story: story.update(review_status="skipped", skipped_reason="its post was found live hours later", moved_at=stamp)
                notes.append(f"{post['id']}: found live on Instagram, marked published"); continue
        paired.add(id(story))
        # one short blip a day is not a failure: two errors, many waits for the files, or a long outage are
        failed_today = (post.get("day_errors", 0) >= 2 or post.get("media_waits", 0) >= 4
                        or post.get("transient_errors", 0) >= 6)
        if failed_today and post.get("bad_days", 0) >= 1:   # failed on its own day and again on the day it moved to: a person looks
            post.update(review_status="failed", failed_reason="kept failing after it was moved once", moved_at=stamp)
            if story: story.update(review_status="skipped", skipped_reason="its post failed", moved_at=stamp)
            notes.append(f"{post['id']}: kept failing on two days, marked failed"); continue
        old_post = (post["date"], post["time"]); old_story = (story["date"], story["time"]) if story else None
        taken.discard(old_post)
        if old_story: taken.discard(old_story)
        # from 24 Dec 2026 a moved reel takes its kind's own time (readings 13:30, words 20:00), never a time no longer used
        time_on = lambda day, post=post: (SLOT_OF.get(post.get("kind"), post["time"]) if post.get("format") == "REELS" and day >= NEW_SLOTS_FROM
                                          else post["time"])
        first = now.date() if datetime.fromisoformat(f"{now.date()}T{time_on(now.date())}").replace(tzinfo=TZ) > now else now.date() + timedelta(days=1)
        unknown = False
        for k in range(horizon):
            day = first + timedelta(days=k); ds = day.isoformat(); pt = time_on(day)
            if (ds, pt) in taken: continue
            ok = _season_ok(post, day)
            if ok is None: unknown = True; break
            if not ok: continue
            if story:
                sw = datetime.fromisoformat(f"{ds}T{pt}").replace(tzinfo=TZ) + gap
                if (sw.date().isoformat(), f"{sw:%H:%M}") in taken: continue
            post.pop("season_unknown_since", None)
            post.update(date=ds, time=pt, moved_from=f"{old_post[0]} {old_post[1]}", moved_at=stamp,
                        bad_days=post.get("bad_days", 0) + (1 if failed_today else 0), transient_errors=0, day_errors=0, media_waits=0)
            taken.add((ds, pt))
            notes.append(f"{post['id']}: missed {old_post[0]} {old_post[1]}, moved to {ds} {pt}")
            if story:
                story.update(date=sw.date().isoformat(), time=f"{sw:%H:%M}", moved_from=f"{old_story[0]} {old_story[1]}", moved_at=stamp)
                taken.add((story["date"], story["time"]))
                notes.append(f"{story['id']}: moved with its post to {story['date']} {story['time']}")
            break
        else:   # no free day (or its season is over): marked failed, so the watchdog names it and a person decides
            taken.add(old_post)
            if old_story: taken.add(old_story)
            post.update(review_status="failed", failed_reason="missed, and no free day left in its season", moved_at=stamp)
            if story: story.update(review_status="skipped", skipped_reason="its post failed", moved_at=stamp)
            notes.append(f"{post['id']}: missed {old_post[0]} {old_post[1]}, no free day found: marked failed")
            continue
        if unknown:   # the season rule could not be read: it stays where it is this run (a week at most)
            taken.add(old_post)
            if old_story: taken.add(old_story)
            if unknown_for_a_week(post, "season_unknown_since"):
                give_up(post, story, "missed, and its season rule could not be read for a week"); continue
            notes.append(f"{post['id']}: missed {old_post[0]} {old_post[1]}, season check failed; waits")
    for story in (i for i in items if i.get("format") == "STORIES" and missed(i) and id(i) not in paired):
        story.update(review_status="skipped", skipped_reason="missed, and its post is not waiting for it", moved_at=stamp)
        notes.append(f"{story['id']}: missed {story['date']} {story['time']}, no post waiting for it: skipped")
    return notes


def media_ready(media: dict, wait: float = 240) -> list[str]:
    """Instagram fetches the files itself: make sure every link already answers before asking it to.
    Returns the links that are still missing after waiting (empty list = all ready)."""
    urls = [u for k in ("video_url", "image_url", "cover_url") if (u := media.get(k))] + list(media.get("slides") or [])
    left, end = urls, time.monotonic() + wait
    while left:
        missing = []
        for u in left:
            try:
                req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status != 200 or int(r.headers.get("Content-Length") or 1) == 0: missing.append(u)
            except Exception:
                missing.append(u)
        left = missing
        if not left or time.monotonic() > end: break
        time.sleep(15)
    return left


def main() -> int:
    dry = os.environ.get("DRY_RUN", "1").strip().lower() not in {"0", "false", "no"}
    now = datetime.now(TZ)
    if os.environ.get("FORCE_NOW"):
        now = datetime.fromisoformat(os.environ["FORCE_NOW"]).replace(tzinfo=TZ)
    queue = json.loads(QUEUE.read_text(encoding="utf-8"))
    check = None
    if not dry and os.environ.get("IG_TOKEN", "").strip() and os.environ.get("IG_USER_ID", "").strip():
        client, user_id = publish.GraphClient(os.environ["IG_TOKEN"].strip()), os.environ["IG_USER_ID"].strip()
        budget = time.monotonic() + 120   # an outage must not hold back this run's own posts: later checks wait a run

        def check(item):
            return found_live(item, client, user_id) if time.monotonic() < budget else "later"
    notes = recover_missed(queue, now, check=check)
    for n in notes: print("Recovered:", n)
    if notes and not dry: save(queue)
    items = due_items(queue, now)
    if not items:
        print(f"{now:%Y-%m-%d %H:%M} Yerevan: nothing due.")
        return 0
    code = 0
    wait_until = time.monotonic() + 240   # one waiting budget for the whole run: eight late links must not hit the job's time limit
    for item in items[:8]:
        try: item["caption"] = caption_reach.improve(item)   # English first line + five reach hashtags for the mixed audience
        except Exception as error: print(f"caption kept as written for {item['id']} ({type(error).__name__}: {error})")
        item["hashtags"] = [w for w in item["caption"].split() if w.startswith("#")]   # kept, so analytics can tell which tags work
        content = {"kind": item["format"], "caption": item.get("caption", ""), **item["media"], **({"thumb_offset": item["thumb_offset"]} if item.get("thumb_offset") else {}), **({"trial": True} if item.get("trial") else {}), **({"first_comment": first_comment(item, queue)} if first_comment(item, queue) else {}),
                   **({"_container": item["container_id"], "_container_at": item.get("container_at", "")} if item.get("container_id") else {}),
                   **({"_due": _when(item).isoformat(), "_until": (_when(item) + MAX_LATE).isoformat(),
                       "_media_type": "VIDEO" if item["media"].get("video_url") else "IMAGE",
                       "_known_ids": [i["ig_media_id"] for i in queue["items"] if i.get("format") == "STORIES" and i.get("ig_media_id")],
                       "_live_at": [i["live_at"] for i in queue["items"] if i.get("format") == "STORIES" and i.get("live_at") and not i.get("ig_media_id")
                                    and _when(i) > now - timedelta(days=2)]}
                      if item["format"] == "STORIES" else {})}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(content, f, ensure_ascii=False)
        print(f"Due: {item['id']} ({item['format']}).")
        if not dry:
            missing = media_ready(item["media"], max(0.0, wait_until - time.monotonic()))
            if missing:   # not a failed attempt: the files are still being deployed, the next run tries again
                # counted for the day: a post whose files never come is marked failed after its second missed day
                item["media_waits"] = item.get("media_waits", 0) + 1; save(queue)
                print(f"Waiting for {len(missing)} media link(s) of {item['id']} (e.g. {missing[0]}); trying on the next run."); continue
        publish.LAST_MEDIA_ID = None; publish.LAST_CONTAINER_ID = None; publish.ASSUMED_LIVE = False; publish.COMMENT_ERROR = ""
        started = datetime.now(TZ).isoformat(timespec="seconds")   # a Story that goes live in this attempt does so after this moment

        def keep_container(cid, item=item, started=started):   # saved before publishing: a stopped run still knows it
            item["container_id"] = cid; item["container_at"] = started
            if not dry: save(queue)
        publish.ON_CONTAINER = keep_container
        item["tried_at"] = started
        try:
            rc = publish.run(Path(f.name), dry)
        except publish.PublishError as error:
            print(f"Publishing failed for {item['id']}: {error}"); code = 1
            # Safety 3: at most 3 attempts per post, then it waits for a person (the watchdog e-mails the owner).
            # a short outage (rate limit, expired session, server error) is not the post's fault: retry it next run
            # without using up an attempt; the 6-hour lateness limit still stops endless retries
            transient = publish.is_transient(error)
            item["attempts"] = item.get("attempts", 0) + (0 if transient else 1); item["last_error"] = str(error)[:300]
            item["day_errors"] = item.get("day_errors", 0) + 1
            if transient: item["transient_errors"] = item.get("transient_errors", 0) + 1
            if publish.LAST_CONTAINER_ID: item["container_id"] = publish.LAST_CONTAINER_ID; item.setdefault("container_at", started)
            if item["attempts"] >= 3: item["review_status"] = "failed"
            if not dry: save(queue)
            continue
        except Exception as error:   # an unexpected error (a dropped connection, a bad item) must not stop the other due posts
            print(f"Unexpected error for {item['id']}: {type(error).__name__}: {error}"); code = 1
            item["last_error"] = f"{type(error).__name__}: {error}"[:300]; item["day_errors"] = item.get("day_errors", 0) + 1
            # the saved container tells the next run whether this post already went live (Stories have no caption to check)
            if publish.LAST_CONTAINER_ID: item["container_id"] = publish.LAST_CONTAINER_ID; item.setdefault("container_at", started)
            if publish.LAST_MEDIA_ID and not dry:
                item["published_at"] = now.isoformat(timespec="minutes"); item["review_status"] = "published"; item["ig_media_id"] = publish.LAST_MEDIA_ID
            if not dry: save(queue)
            continue
        if rc == 0 and not dry:
            item["published_at"] = now.isoformat(timespec="minutes")
            item["review_status"] = "published"
            if publish.LAST_MEDIA_ID: item["ig_media_id"] = publish.LAST_MEDIA_ID
            elif item["format"] == "STORIES":   # live, id unknown: the moment it went live keeps later Stories from matching it
                item["live_at"] = [item.get("container_at") or started, datetime.now(TZ).isoformat(timespec="seconds")]
            if publish.ASSUMED_LIVE: item["assumed_live"] = True   # counted as posted from a live Story found: the watchdog asks for a look
            if publish.COMMENT_ERROR: item["comment_error"] = publish.COMMENT_ERROR   # live without its first comment: reported
            # saved before the slow YouTube upload: a run stopped by its time limit must still know this post is live
            save(queue)
            item.update(crosspost.run(item))
            save(queue)
        code = code or rc
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except publish.PublishError as error:
        print(f"Publishing failed: {error}")
        sys.exit(1)
