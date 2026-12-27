"""Watchdog: list every staged item that should already be on Instagram but is not, and the other things that
quietly stop the page: a reading missing on YouTube, media missing for a post due soon, a failed workflow run.
Exit code 1 (and a short Armenian report in watchdog.md) when something needs attention, so the workflow can open
an issue (GitHub then e-mails the owner) and send the same text to Telegram."""
import hashlib, datetime as dt, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
GRACE = dt.timedelta(minutes=40)
YT_SINCE = dt.datetime(2026, 11, 26, 11, 0, tzinfo=ZoneInfo("Asia/Yerevan"))   # YouTube cross-posting started here
YT_GRACE = dt.timedelta(hours=2)
REPO, MEDIA_REPO, MEDIA_BRANCH = "98torosyan/english-reels", "98torosyan/english-reels-media", "media"
WATCHED = ("Render ahead", "Publish due post", "YouTube backfill", "Code check", "YouTube listening lesson",
           "Make voices", "Word sets", "Reading sheets to pictures", "Analytics", "Voice check", "English check", "Watchdog")
GRAPH_VERSION = os.environ.get("META_GRAPH_API_VERSION", "v27.0")   # same default as publish.py
AUTH_CODES = (190, 10, 200)   # Graph error codes for a dead token or a missing permission
STALE_AFTER = dt.timedelta(minutes=75)
TICKER_HOURS = (dt.time(6, 30), dt.time(20, 0))   # UTC: the ticker wakes the publisher every 30 minutes from 06:05 to 19:35
BAD = []   # queue items the checks could not read (a broken item must not blind the watchdog for the day)
SKIPPED = []   # checks that could not run this time: such a run is never "all clear" (it must not close today's issues)


def _safe(fn, i):
    """fn(i), or None when the item is malformed (it is then reported once as a bad item)."""
    try: return fn(i)
    except Exception as e:
        tag = f"{i.get('id', '?') if isinstance(i, dict) else '?'} ({type(e).__name__})"
        if tag not in BAD: BAD.append(tag)
        return None


def queue_items():
    return json.loads((ROOT / "queue.json").read_text(encoding="utf-8"))["items"]


def _gh(path):
    """GET from the GitHub API (public repos; the workflow token raises the rate limit)."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "err-watchdog"}
    tok = os.environ.get("GH_TOKEN", "").strip()
    if tok: headers["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/{path}", headers=headers), timeout=25) as r:
        return json.loads(r.read().decode())


def youtube_missing(now=None, items=None):
    """Readings that went out on Instagram more than two hours ago but are not on YouTube."""
    if not os.environ.get("YT_REFRESH_TOKEN", "").strip(): return []   # YouTube not connected: nothing to report
    now = now or dt.datetime.now(dt.timezone.utc); out = []
    def one(i):
        if i.get("kind") not in ("reading", "words") or i.get("format") != "REELS" or i.get("trial") or not i.get("published_at") or i.get("youtube_id"): return
        try: at = dt.datetime.fromisoformat(i["published_at"])
        except ValueError: return
        if at.tzinfo is None: at = at.replace(tzinfo=ZoneInfo("Asia/Yerevan"))
        if at >= YT_SINCE and now - at > YT_GRACE: out.append(i)
    for i in items if items is not None else queue_items(): _safe(one, i)
    return out


def media_files():
    """Every file path on the media site, read from the media repo's tree (not from a local checkout)."""
    tree = _gh(f"repos/{MEDIA_REPO}/git/trees/{MEDIA_BRANCH}?recursive=1")
    return {t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"}, bool(tree.get("truncated"))


def _url_ok(u, tries=2):
    for k in range(tries):   # one retry: a single slow answer is not a missing file
        try:
            with urllib.request.urlopen(urllib.request.Request(u, method="HEAD", headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
                if r.status == 200: return True
        except Exception:
            pass
    return False


def media_missing(now=None, items=None, files=None, hours=48):
    """Staged posts due within `hours` whose media files are not on the media site yet."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if files is None:   # when the repo's file list cannot be read, the live site is still checked for the next 6 hours
        try:
            files, truncated = media_files()
            if truncated: print("media tree truncated: repo check skipped"); files = None; SKIPPED.append("media")
        except Exception as e:
            print("media repo check skipped:", type(e).__name__); files = None; SKIPPED.append("media")
    out = []

    def one(i):
        if i.get("review_status") != "staged" or i.get("published_at") or not i.get("media"): return
        due = dt.datetime.fromisoformat(f"{i['date']}T{i['time']}").replace(tzinfo=ZoneInfo(i.get("timezone", "Asia/Yerevan")))
        if not dt.timedelta(0) <= due - now <= dt.timedelta(hours=hours): return
        urls = [u for k, u in i["media"].items() if isinstance(u, str)] + list(i["media"].get("slides") or [])
        gone = [u.split("english-reels-media/", 1)[1] for u in urls
                if files is not None and "english-reels-media/" in u and u.split("english-reels-media/", 1)[1] not in files]
        if not gone and due - now <= dt.timedelta(hours=6):   # in the repo, but is the site really serving it (a failed Pages deploy)?
            gone = [u.rsplit("english-reels-media/", 1)[-1] + " (site)" for u in urls if "english-reels-media/" in u and not _url_ok(u)]
        if gone: out.append((due, i, gone))
    for i in items if items is not None else queue_items(): _safe(one, i)
    return out


BAD_ENDS = ("failure", "timed_out", "startup_failure")


def failed_runs(now=None, hours=24, runs=None):
    """Watched workflows whose latest run in the last day failed (a later success clears it). The publisher is the
    exception: any failed run of it in the last 3 hours counts (the watchdog runs less often than it does, and a failed
    save of the queue must not be hidden by the next green run)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if runs is None:
        try:   # two pages: the ticker alone makes ~30 runs a day, and a busy day must not push the nightly job out of view
            runs = []
            for page in (1, 2):
                runs += _gh(f"repos/{REPO}/actions/runs?per_page=100&page={page}").get("workflow_runs", [])
        except Exception as e:
            print("run check skipped:", type(e).__name__); SKIPPED.append("runs"); return []
    latest, out = {}, []
    for r in runs:   # newest first
        if r.get("name") not in WATCHED or r.get("status") != "completed" or r.get("head_branch") != "main": continue   # only main
        at = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        # a publish run stopped by its 30-minute job limit ends as "cancelled": it counts too (25 Dec: a checkout hung)
        if r["name"] == "Publish due post" and now - at < dt.timedelta(hours=3) and (
                r.get("conclusion") in BAD_ENDS or cut_by_time_limit(r, minutes=20)):
            if r["name"] not in {n for n, _ in out}: out.append((r["name"], r.get("html_url", "")))
            continue
        if r["name"] not in latest: latest[r["name"]] = r
    for name, r in latest.items():
        if any(n == name for n, _ in out): continue
        at = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        if now - at >= dt.timedelta(hours=hours): continue
        if r.get("conclusion") in BAD_ENDS or cut_by_time_limit(r): out.append((name, r.get("html_url", "")))
    return out


def render_stale(now=None, hours=30):
    """The nightly Render ahead has not finished well for more than a day: the next days' files may never be made."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        runs = _gh(f"repos/{REPO}/actions/workflows/render-ahead.yml/runs?branch=main&status=success&per_page=1").get("workflow_runs", [])
    except Exception as e:
        print("render check skipped:", type(e).__name__); SKIPPED.append("render"); return ""
    at = dt.datetime.fromisoformat(runs[0]["created_at"].replace("Z", "+00:00")) if runs else None
    if at and now - at < dt.timedelta(hours=hours): return ""
    since = f"{at.astimezone(ZoneInfo('Asia/Yerevan')):%Y-%m-%d %H:%M}-ից" if at else "երբեք"
    return f"**Render ahead**-ը հաջող չի ավարտվել {since}՝ մոտակա օրերի ֆայլերը կարող են չպատրաստվել։"


def cut_by_time_limit(run, minutes=60):
    """A run stopped by its job time limit ends as "cancelled", like a harmless one replaced while it waited in its
    queue: only a cancelled run whose job had already worked for a long time is a real problem (Make voices lost three
    hours of audio so on 4 Dec)."""
    if run.get("conclusion") != "cancelled" or not run.get("jobs_url"): return False
    try:
        jobs = _gh(run["jobs_url"].split("api.github.com/", 1)[1]).get("jobs", [])
    except Exception as e:
        print("job check skipped:", type(e).__name__); SKIPPED.append("jobs"); return False
    for j in jobs:
        try:
            a = dt.datetime.fromisoformat(j["started_at"].replace("Z", "+00:00"))
            b = dt.datetime.fromisoformat(j["completed_at"].replace("Z", "+00:00"))
        except (KeyError, AttributeError, TypeError, ValueError): continue
        if b - a > dt.timedelta(minutes=minutes): return True
    return False


def _last_dispatch(workflow):
    """Time of the workflow's newest run started by the ticker (a workflow_dispatch), None when there is none."""
    runs = _gh(f"repos/{REPO}/actions/workflows/{workflow}/runs?event=workflow_dispatch&per_page=1").get("workflow_runs", [])
    return dt.datetime.fromisoformat(runs[0]["created_at"].replace("Z", "+00:00")) if runs else None


def stale_publisher(now=None, event=None):
    """Warn when the ticker (english-reels-media) stopped waking the publisher. Only its own runs count: GitHub's own
    schedule here fires a few times a day at random hours, so one of those runs must not hide a dead ticker. Checked at
    every hour: in the ticker's hours the publisher must have run in the last 75 minutes, at night since 18:20 UTC (75
    minutes before the ticker's last evening run).
    A watchdog run started by GitHub's schedule also checks that the ticker woke the watchdog in the last 4 hours
    (it does so every 2 hours, day and night): a dead ticker is then reported at night too."""
    now = now or dt.datetime.now(dt.timezone.utc)
    event = os.environ.get("GITHUB_EVENT_NAME", "") if event is None else event
    if TICKER_HOURS[0] <= now.time() <= TICKER_HOURS[1]:
        limit = STALE_AFTER
    else:   # at night: counted from the ticker's last run of the evening (19:35 UTC), not from now
        end = dt.datetime.combine(now.date() - dt.timedelta(days=1 if now.time() < TICKER_HOURS[0] else 0),
                                  dt.time(19, 35), tzinfo=dt.timezone.utc)
        limit = now - end + STALE_AFTER
    try:
        at = _last_dispatch("publish.yml")
        woke = _last_dispatch("watchdog.yml") if event == "schedule" else None
    except Exception as e:
        print("publisher check skipped:", type(e).__name__); SKIPPED.append("publisher"); return ""
    since = lambda t: f"{t.astimezone(ZoneInfo('Asia/Yerevan')):%Y-%m-%d %H:%M}-ից" if t else "երբեք"
    if not (at and now - at <= limit):
        return (f"**Publish due post**-ը չի գործարկվել {since(at)}՝ հրապարակողին ոչ ոք չի արթնացնում։ "
                "Ստուգե՛ք english-reels-media-ի ticker-ը և PUBLISH_TOKEN-ը։")
    if event == "schedule" and not (woke and now - woke <= dt.timedelta(hours=4)):
        return (f"Ticker-ը պահակին չի արթնացրել {since(woke)}՝ շուտով կկանգնի նաև **Publish due post**-ը։ "
                "Ստուգե՛ք english-reels-media-ի ticker-ը և PUBLISH_TOKEN-ը։")
    print("publisher ok (last ticker run", f"{at:%H:%M} UTC)"); return ""


# warnings that mean posts are not going out (the stale publisher, a dead token, a missing secret, the last days of
# content); the expiry notice is not urgent
URGENT_MARKS = ("Publish due post", "Ticker-ը պահակին", "այլևս չի աշխատում", "անվավեր է", "հրապարակելու իրավունք",
                "գաղտնիքները բացակայում են", "գաղտնիքը բացակայում է", "նյութը վերջանում է")


def telegram(text):
    """Send `text` to the owner's Telegram; True when it was sent."""
    tok, chat = os.environ.get("TG_BOT_TOKEN", "").strip(), os.environ.get("TG_CHAT_ID", "").strip()
    if not (tok and chat and text.strip()): return False
    try:
        data = urllib.parse.urlencode({"chat_id": chat, "text": text[:4000], "disable_web_page_preview": "true"}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data, timeout=30)
        print("telegram sent"); return True
    except Exception as e:
        print("telegram failed:", type(e).__name__); return False


def _recent(stamp, now, hours):
    t = dt.datetime.fromisoformat(str(stamp))
    if t.tzinfo is None: t = t.replace(tzinfo=ZoneInfo("Asia/Yerevan"))
    return now - t < dt.timedelta(hours=hours)


def moved_recently(hours=24, items=None):
    """Posts moved (or found live and marked) in the last day."""
    now = dt.datetime.now(ZoneInfo("Asia/Yerevan")); out = []
    def one(i):
        if i.get("found_live_at") and _recent(i["found_live_at"], now, hours): out.append(i); return
        if not i.get("moved_at") or i.get("review_status") == "failed": return   # a failed post is listed as late
        if _recent(i["moved_at"], now, hours): out.append(i)
    for i in items if items is not None else queue_items(): _safe(one, i)
    return out


def assumed_stories(hours=24, items=None):
    """Stories counted as posted in the last day because a live Story was already there (it may have been one shared by hand)."""
    now = dt.datetime.now(ZoneInfo("Asia/Yerevan")); out = []
    def one(i):
        if i.get("format") != "STORIES" or not i.get("assumed_live") or not i.get("published_at"): return
        if _recent(i["published_at"], now, hours): out.append(i)
    for i in items if items is not None else queue_items(): _safe(one, i)
    return out


def stories_access_note():
    """The check that stops a Story going out twice reads the page's live Stories. Say so if the token cannot read them."""
    tok, uid = os.environ.get("IG_TOKEN", "").strip(), os.environ.get("IG_USER_ID", "").strip()
    if not (tok and uid): return ""
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{uid}/stories?fields=id&limit=1"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"}), timeout=30):
            print("live Stories readable"); return ""
    except urllib.error.HTTPError as h:
        code = _graph_error_code(h)
        print("live Stories check: HTTP", h.code, "code", code)
        if code in (10, 200):   # a missing permission; a dead token or a rate limit is reported elsewhere or passes
            return ("Token-ը չի կարողանում կարդալ էջի Story-ները (Graph error " + str(code) + ")։ Story-ները գնում են, "
                    "բայց կրկնությունից պաշտպանությունը չի աշխատում. token-ին պետք է pages_read_engagement թույլտվությունը։")
        return ""
    except Exception as e:   # network trouble: never alarm on it
        print("live Stories check: network error", type(e).__name__); return ""


def late(now=None, items=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    out = []

    def one(i):
        if i.get("review_status") not in ("staged", "failed") or i.get("published_at") or not i.get("media"): return
        due = dt.datetime.fromisoformat(f"{i['date']}T{i['time']}").replace(tzinfo=ZoneInfo(i.get("timezone", "Asia/Yerevan")))
        if now - due > GRACE and now - due < dt.timedelta(days=14):   # 2 days hid posts that were never sent (11 Dec 2026)
            out.append((due, i))
    for i in items if items is not None else queue_items(): _safe(one, i)
    return out


# The token holds no right to comment (Graph codes 10 and 200): every post then goes out without its first comment, which is
# only a nice extra, since each caption already ends with a question. Not a problem to report day after day; the publisher
# keeps trying, so the comments start by themselves once the right is added. A right that is later taken away again goes
# unreported too: the comment is an extra, and losing the right to publish is caught by publish_access_warning().
NO_COMMENT_RIGHT = re.compile(r"\(HTTP \d+, code (10|200)\)")


def comment_missing(hours=48, items=None):
    """Posts that went live without their first comment (a lost comment permission would otherwise stay unnoticed)."""
    now = dt.datetime.now(ZoneInfo("Asia/Yerevan")); out = []

    def one(i):
        if not i.get("comment_error") or not i.get("published_at"): return
        if NO_COMMENT_RIGHT.search(str(i["comment_error"])): return   # the token has no comment right: the caption asks
        t = dt.datetime.fromisoformat(str(i["published_at"]))
        if t.tzinfo is None: t = t.replace(tzinfo=ZoneInfo("Asia/Yerevan"))
        if now - t < dt.timedelta(hours=hours): out.append(i)
    for i in items if items is not None else queue_items(): _safe(one, i)
    return out


def _graph_error_code(err):
    """The Graph API error code inside an HTTPError body (0 when it cannot be read)."""
    try: return int(json.loads(err.read().decode()).get("error", {}).get("code", 0))
    except Exception: return 0


def publish_access_warning(tries=2):
    """Ask for the publishing quota, the call publishing itself depends on: an auth error there means posts will fail."""
    tok, uid = os.environ.get("IG_TOKEN", "").strip(), os.environ.get("IG_USER_ID", "").strip()
    if not (tok and uid): return ""
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{uid}/content_publishing_limit?fields=quota_usage,config"
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"}), timeout=30) as r:
                d = (json.loads(r.read().decode()).get("data") or [{}])[0]
            print("publishing access ok (quota used:", d.get("quota_usage", "?"), ")"); return ""
        except urllib.error.HTTPError as h:
            code = _graph_error_code(h)
            if code in AUTH_CODES:
                return f"Instagram token-ը **չունի հրապարակելու իրավունք** (Graph error {code})։ Հրապարակումները կձախողվեն, պետք է նոր token։"
            print("publishing limit check failed: HTTP", h.code, "code", code); return ""
        except Exception as e:   # network trouble: never alarm on it, just note it and try once more
            print(f"publishing limit check: network error {type(e).__name__} (try {attempt + 1}/{tries})")
    return ""


def token_warning(days=10):
    """Warn well before the Instagram token (or its data access) expires, so posting never stops by surprise."""
    tok = os.environ.get("IG_TOKEN", "").strip()
    missing = [k for k in ("IG_TOKEN", "IG_USER_ID") if not os.environ.get(k, "").strip()]
    if missing:   # the publisher cannot post without them, and every token check would be skipped in silence
        what = "գաղտնիքները բացակայում են" if len(missing) > 1 else "գաղտնիքը բացակայում է"
        return f"{', '.join(missing)} {what} (Settings → Secrets)։ Հրապարակումները կանգնած են։"
    ver = GRAPH_VERSION
    url = f"https://graph.facebook.com/{ver}/debug_token?" + urllib.parse.urlencode({"input_token": tok})
    try:
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode()).get("data", {})
    except Exception as e:   # some token types cannot call debug_token: fall back to a plain validity check
        print("debug_token unavailable:", type(e).__name__, getattr(e, "code", ""))
        try:
            req = urllib.request.Request(f"https://graph.facebook.com/{ver}/me?fields=id", headers={"Authorization": f"Bearer {tok}"})
            with urllib.request.urlopen(req, timeout=30):
                print("token ok (valid)"); return publish_access_warning()
        except urllib.error.HTTPError as h:
            code = _graph_error_code(h)   # only a dead token alarms: a rate limit (code 4, 17, 32) passes
            if code in (190, 102) or (h.code == 401 and code not in (4, 17, 32, 613)):
                return "Instagram token-ը **այլևս չի աշխատում**։ Հրապարակումները կանգնած են, պետք է նոր token։"
            print("token check: HTTP", h.code, "code", code); return ""
        except Exception:
            SKIPPED.append("token"); return ""
    access = publish_access_warning()
    if access: return access
    if not d.get("is_valid", True):
        return "Instagram token-ը **անվավեր է**։ Հրապարակումները կանգնած են, պետք է նոր token։"
    now = dt.datetime.now(dt.timezone.utc).timestamp(); out = []
    for key, what in (("expires_at", "token-ի ժամկետը"), ("data_access_expires_at", "տվյալների հասանելիության ժամկետը")):
        ts = d.get(key) or 0
        if ts and ts - now < days * 86400:
            out.append(f"Instagram {what} լրանում է {dt.datetime.fromtimestamp(ts, dt.timezone.utc):%Y-%m-%d}-ին։ Թարմացրե՛ք IG_TOKEN-ը մինչ այդ։")
    print("token ok" if not out else "\n".join(out))
    return "\n".join(out)


SLOTS = {"13:30": "Ընթերցանություն 13:30", "20:00": "Բառեր 20:00"}   # the two daily reels (from 24 Dec 2026)


def runway(min_days=14, items=None, today=None):
    """Per posting slot: the first day from tomorrow with no reel planned. Warns `min_days` ahead and catches holes."""
    today = today or dt.datetime.now(ZoneInfo("Asia/Yerevan")).date()
    have = {(i.get("date"), i.get("time")) for i in (items if items is not None else queue_items())
            if isinstance(i, dict) and i.get("format") == "REELS" and i.get("review_status") in ("staged", "published")}
    out = []
    for t, name in SLOTS.items():
        d = max(today + dt.timedelta(days=1), dt.date(2026, 12, 24))
        while (d.isoformat(), t) in have and (d - today).days <= min_days: d += dt.timedelta(days=1)
        if (d - today).days <= min_days:
            out.append(f"«{name}»՝ առաջին դատարկ օրը **{d}** է ({(d - today).days} օր հետո)։"
                       + (" Այս ժամի նյութը վերջանում է։" if (d - today).days <= 2 else ""))   # the last days: urgent
    return ("Ժամանակն է նոր նյութ պատրաստելու.\n" + "\n".join(out)) if out else ""


UNSENT = "<!-- tg:unsent -->"   # in an issue whose Telegram message did not go out: later runs try again


def open_issues():
    """The repo's open issues (pull requests left out), or None when GitHub cannot be asked."""
    try: return [i for i in _gh(f"repos/{REPO}/issues?state=open&per_page=100") if "pull_request" not in i]
    except Exception as e:
        print("issue check skipped:", type(e).__name__); return None


def already_open(title, issues=None):
    """True when an open issue has exactly this title: the owner was told already (Telegram is sent once per issue)."""
    issues = open_issues() if issues is None else issues
    return any(i.get("title") == title for i in issues or [])


def covering(day, tokens, urgent, issues=None):
    """Today's open watchdog issue that already names every current problem (an urgent one only by an urgent issue), or
    None. A problem that goes away must not re-announce the ones that were already told today."""
    issues = open_issues() if issues is None else issues
    found = []
    for i in issues or []:
        t, b = str(i.get("title", "")), str(i.get("body") or "")
        m = re.search(r"<!-- keys: (.*?) -->", b)
        if t.startswith("Էջի պահակ") and day in t and ("ՇՏԱՊ" in t or not urgent) and m and set(tokens) <= set(m.group(1).split("|")):
            found.append(i)
    # one whose message went out comes first: then a newer copy still waiting to be sent is not sent twice
    return next((i for i in found if UNSENT not in str(i.get("body") or "")), found[0] if found else None)


def mark_sent(issue):
    """Take the unsent mark off an issue once its Telegram message went out."""
    try:
        data = json.dumps({"body": str(issue.get("body") or "").replace(UNSENT, "")}).encode()
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/issues/{issue['number']}", data=data, method="PATCH",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "err-watchdog",
                                              "Authorization": f"Bearer {os.environ.get('GH_TOKEN', '').strip()}"})
        urllib.request.urlopen(req, timeout=30).close()
    except Exception as e:
        print("could not mark the issue as sent:", type(e).__name__)


def main():
    if os.environ.get("TEST_ALERT", "").strip().lower() in ("1", "true", "yes"):
        sent = telegram("English Reading Room · պահակ\n\nWatchdog test ✅ Ծանուցումները հասնում են։")
        print("test alert sent to Telegram" if sent else "test alert NOT sent (TG_BOT_TOKEN / TG_CHAT_ID missing or Telegram failed)")
        return 0
    items = late(); warn = (token_warning() + "\n" + stale_publisher() + "\n" + render_stale()).strip(); dry = runway()
    if dry: warn = (warn + "\n" + dry).strip()   # the day in the title and the open-issue check keep it to one message a day
    # not urgent (Stories still go out): Mondays are enough, so it never becomes a daily message
    stories = stories_access_note() if dt.datetime.now(ZoneInfo("Asia/Yerevan")).weekday() == 0 else ""
    if stories: warn = (warn + "\n" + stories).strip()
    assumed = assumed_stories()
    yt, media, runs = youtube_missing(), media_missing(), failed_runs()
    moved, comments = moved_recently(), comment_missing()
    if BAD: warn = (warn + "\nՀերթի այս տողերը հնարավոր չէ կարդալ (ստուգե՛ք queue.json-ը)՝ " + ", ".join(BAD[:10]) + "։").strip()
    if not (items or warn or yt or media or runs or moved or assumed or comments):
        if SKIPPED:   # nothing found, but not everything was looked at: today's open issues stay as they are
            print("Nothing found, but these checks could not run:", ", ".join(SKIPPED)); return 0
        (ROOT / "watchdog-clear.txt").write_text("clear\n", encoding="utf-8")
        print("All due posts are published, YouTube is up to date, media and workflows are fine."); return 0
    body = ""
    if items:
        rows = "\n".join(f"- {d.astimezone(ZoneInfo('Asia/Yerevan')):%Y-%m-%d %H:%M} · {i.get('title', '')} (`{i.get('id', '?')}`)"
                         + (f" — {i['last_error'][:160]}" if i.get("last_error") else "")
                         + (f" — {i['failed_reason']}" if i.get("failed_reason") else "") for d, i in items)
        body += ("Այս գրառումները ժամանակին չեն հրապարակվել.\n\n" + rows +
                 "\n\nՍտուգե՛ք **Actions → Publish due posts** վերջին գործարկումը (հաճախ պատճառը ժամկետանց token-ն է)։\n")
        print(rows)
    if yt:
        rows = "\n".join(f"- `{i.get('id', '?')}` (Instagram՝ {i.get('published_at', '')})" for i in yt)
        body += "\nԱյս ընթերցանությունները Instagram-ում կան, բայց YouTube-ում՝ ոչ.\n\n" + rows + "\n\nՍտուգե՛ք **Publish due post** գործարկման log-ը (YouTube token)։\n"
        print(rows)
    if media:
        rows = "\n".join(f"- {d.astimezone(ZoneInfo('Asia/Yerevan')):%Y-%m-%d %H:%M} · `{i.get('id', '?')}` — {', '.join(g)}" for d, i, g in media)
        body += "\nՄոտակա 48 ժամում հրապարակվող գրառումների ֆայլերը պատրաստ չեն.\n\n" + rows + "\n\nԳործարկե՛ք **Actions → Render ahead**։\n"
        print(rows)
    if runs:
        rows = "\n".join(f"- {n}: {u}" for n, u in runs)
        body += "\nՎերջին 24 ժամում ձախողված գործարկումներ.\n\n" + rows + "\n"
        print(rows)
    found = [i for i in moved if i.get("found_live_at")]
    if found:
        rows = "\n".join(f"- `{i.get('id', '?')}`" for i in found)
        body += ("\nԱյս գրառումները Instagram-ում արդեն կային, բայց հերթում նշված չէին (պահպանումը չէր հասցրել)։ "
                 "Նշվել են հրապարակված, կրկին չեն դրվի.\n\n" + rows + "\n")
        print(rows)
    moved = [i for i in moved if not i.get("found_live_at")]
    if moved:
        rows = "\n".join(f"- `{i.get('id', '?')}`: {i.get('moved_from', '')} → " + ("բաց թողնված (առանձին Story-ն այլևս իմաստ չունի)"
                                                     if i.get("review_status") == "skipped" else f"{i.get('date', '')} {i.get('time', '')}") for i in moved)
        body += "\nԺամանակին չհրապարակված գրառումները ավտոմատ տեղափոխվել են (ոչինչ չի կորել).\n\n" + rows + "\n\nՍտուգե՛ք english-reels-media-ի ticker-ը։\n"
        print(rows)
    if assumed:
        rows = "\n".join(f"- `{i.get('id', '?')}` ({str(i.get('published_at', ''))[:16].replace('T', ' ')})" for i in assumed)
        body += ("\nԱյս Story-ները համարվել են հրապարակված, քանի որ էջում արդեն կար այդ ժամից հետո դրված նույն տեսակի Story։ "
                 "Եթե այն ձեռքով եք դրել, ավտոմատ Story-ն չի գնացել. ստուգե՛ք էջը.\n\n" + rows + "\n")
        print(rows)
    if comments:
        rows = "\n".join(f"- `{i.get('id', '?')}`՝ {str(i.get('comment_error', ''))[:120]}" for i in comments)
        body += "\nԱյս գրառումները հրապարակվել են, բայց առաջին մեկնաբանությունը չի ավելացվել (հնարավոր է՝ token-ի թույլտվությունը).\n\n" + rows + "\n"
        print(rows)
    if warn:
        body += "\n" + warn + "\n"
    # an urgent problem gets its own issue (and e-mail) once per problem and day, so the daily runway note can never hide it
    urgent = bool(items or media or any(m in warn for m in URGENT_MARKS))
    # the key names every problem (not its wording), so a new problem on the same day gets its own issue and message
    tokens = sorted(set(["late:" + i.get("id", "?") for _, i in items] + ["media:" + i.get("id", "?") for _, i, _ in media] + [m for m in URGENT_MARKS if m in warn]
                                       + ["run:" + n for n, _ in runs] + ["yt:" + str(i.get("id", "?")) for i in yt] + ["moved:" + str(i.get("id", "?")) for i in moved] + ["found:" + str(i.get("id", "?")) for i in found]
                                       + [n for n in SLOTS.values() if n in warn] + (["token-expiry"] if "լրանում է" in warn else [])
                                       + (["stories-check"] if stories else []) + ["assumed:" + i.get("id", "?") for i in assumed]
                                       + ["comment:" + str(i.get("id", "?")) for i in comments] + (["render-stale"] if "Render ahead**-ը" in warn else [])
                                       + (["bad-items"] if BAD else [])))
    key = hashlib.sha1("|".join(tokens).encode()).hexdigest()[:6]
    day = dt.datetime.now(ZoneInfo("Asia/Yerevan")).strftime("%Y-%m-%d")
    title = f"Էջի պահակ · {'ՇՏԱՊ' if urgent else 'ուշադրություն'} · {day} · {key}"
    body += "\n<!-- keys: " + "|".join(tokens) + " -->\n"
    message = "English Reading Room · պահակ\n\n" + body.split("\n<!-- keys:")[0].replace("**", "").replace("`", "")
    issues = open_issues()
    told = covering(day, tokens, urgent, issues or []) or next((i for i in issues or [] if i.get("title") == title), None)
    if told:   # the workflow then finds this open issue by its title and opens no new one
        title = told["title"]; print("already reported:", title)
        if UNSENT in str(told.get("body") or ""):   # its message failed before (or was held back): send it now
            yesterday = (dt.datetime.now(ZoneInfo("Asia/Yerevan")) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
            sent_before = covering(yesterday, tokens, urgent, issues or [])
            if sent_before and UNSENT not in str(sent_before.get("body") or ""): mark_sent(told)   # told last night already
            elif telegram(message): mark_sent(told)
    else:
        yesterday = (dt.datetime.now(ZoneInfo("Asia/Yerevan")) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        before = covering(yesterday, tokens, urgent, issues or [])
        if issues is None:   # GitHub cannot be asked whether this was told: the issue (e-mail) still opens, the message
                             # waits in it for the next run, and no issue is closed this run
            body += UNSENT + "\n"; (ROOT / "watchdog-noissues.txt").write_text("issues unread\n", encoding="utf-8")
        elif before and UNSENT not in str(before.get("body") or ""):   # the same problems, told last night: no message at midnight
            print("still the problems told yesterday; the new day's issue opens without a new message")
        elif not telegram(message):
            body += UNSENT + "\n"   # the next run sends it
    # the title first: a run stopped between the two writes leaves no report under an old title (the workflow writes its own)
    (ROOT / "watchdog-title.txt").write_text(title, encoding="utf-8")
    (ROOT / "watchdog.md").write_text(body, encoding="utf-8")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:   # a broken watchdog must never be silent (a bad queue item made it crash with no alert)
        day = dt.datetime.now(ZoneInfo("Asia/Yerevan")).strftime("%Y-%m-%d")
        msg = f"Պահակը խափանվել է՝ {type(e).__name__}: {e}"[:500]
        title = f"Էջի պահակ · ՇՏԱՊ · {day} · watchdog"
        (ROOT / "watchdog-title.txt").write_text(title, encoding="utf-8")
        (ROOT / "watchdog.md").write_text(msg + "\n", encoding="utf-8")
        if not already_open(title): telegram("English Reading Room · պահակ\n\n" + msg)
        raise
