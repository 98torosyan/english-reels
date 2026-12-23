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
STALE_WINDOW = (dt.time(9, 50), dt.time(23, 10))   # posts at 13:30 and 20:00 (from 24 Dec 2026)   # Yerevan hours when the ticker must wake the publisher


def queue_items():
    return json.loads((ROOT / "queue.json").read_text(encoding="utf-8"))["items"]


def _gh(path):
    """GET from the GitHub API (public repos; the workflow token raises the rate limit)."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "err-watchdog"}
    tok = os.environ.get("GH_TOKEN", "").strip()
    if tok: headers["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/{path}", headers=headers), timeout=60) as r:
        return json.loads(r.read().decode())


def youtube_missing(now=None, items=None):
    """Readings that went out on Instagram more than two hours ago but are not on YouTube."""
    if not os.environ.get("YT_REFRESH_TOKEN", "").strip(): return []   # YouTube not connected: nothing to report
    now = now or dt.datetime.now(dt.timezone.utc); out = []
    for i in items if items is not None else queue_items():
        if i.get("kind") not in ("reading", "words") or i.get("format") != "REELS" or i.get("trial") or not i.get("published_at") or i.get("youtube_id"): continue
        try: at = dt.datetime.fromisoformat(i["published_at"])
        except ValueError: continue
        if at.tzinfo is None: at = at.replace(tzinfo=ZoneInfo("Asia/Yerevan"))
        if at >= YT_SINCE and now - at > YT_GRACE: out.append(i)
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
    if files is None:
        try: files, truncated = media_files()
        except Exception as e:
            print("media check skipped:", type(e).__name__); return []
        if truncated: print("media tree truncated: check skipped"); return []
    out = []
    for i in items if items is not None else queue_items():
        if i.get("review_status") != "staged" or i.get("published_at") or not i.get("media"): continue
        due = dt.datetime.fromisoformat(f"{i['date']}T{i['time']}").replace(tzinfo=ZoneInfo(i.get("timezone", "Asia/Yerevan")))
        if not dt.timedelta(0) <= due - now <= dt.timedelta(hours=hours): continue
        urls = [u for k, u in i["media"].items() if isinstance(u, str)] + list(i["media"].get("slides") or [])
        gone = [u.split("english-reels-media/", 1)[1] for u in urls if "english-reels-media/" in u and u.split("english-reels-media/", 1)[1] not in files]
        if not gone and due - now <= dt.timedelta(hours=6):   # in the repo, but is the site really serving it (a failed Pages deploy)?
            gone = [u.rsplit("english-reels-media/", 1)[-1] + " (site)" for u in urls if "english-reels-media/" in u and not _url_ok(u)]
        if gone: out.append((due, i, gone))
    return out


def failed_runs(now=None, hours=24):
    """Watched workflows whose latest run in the last day failed (a later success clears it)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try: runs = _gh(f"repos/{REPO}/actions/runs?per_page=100").get("workflow_runs", [])   # the ticker alone makes ~28 a day
    except Exception as e:
        print("run check skipped:", type(e).__name__); return []
    latest = {}
    for r in runs:   # newest first
        if r.get("name") in WATCHED and r.get("status") == "completed" and r.get("head_branch") == "main" and r["name"] not in latest:
            latest[r["name"]] = r   # only main: a red check on a work branch is not an outage
    out = []
    for name, r in latest.items():
        at = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        if now - at >= dt.timedelta(hours=hours): continue
        if r.get("conclusion") in ("failure", "timed_out") or cut_by_time_limit(r): out.append((name, r.get("html_url", "")))
    return out


def cut_by_time_limit(run, minutes=60):
    """A run stopped by its job time limit ends as "cancelled", like a harmless one replaced while it waited in its
    queue: only a cancelled run whose job had already worked for a long time is a real problem (Make voices lost three
    hours of audio so on 4 Dec)."""
    if run.get("conclusion") != "cancelled" or not run.get("jobs_url"): return False
    try:
        jobs = _gh(run["jobs_url"].split("api.github.com/", 1)[1]).get("jobs", [])
    except Exception as e:
        print("job check skipped:", type(e).__name__); return False
    for j in jobs:
        try:
            a = dt.datetime.fromisoformat(j["started_at"].replace("Z", "+00:00"))
            b = dt.datetime.fromisoformat(j["completed_at"].replace("Z", "+00:00"))
        except (KeyError, AttributeError, TypeError, ValueError): continue
        if b - a > dt.timedelta(minutes=minutes): return True
    return False


def stale_publisher(now=None):
    """Warn when "Publish due post" has not run for a while during posting hours: the ticker stopped waking it."""
    now = now or dt.datetime.now(dt.timezone.utc)
    local = now.astimezone(ZoneInfo("Asia/Yerevan")).time()
    if not STALE_WINDOW[0] <= local <= STALE_WINDOW[1]: return ""
    try:
        runs = _gh(f"repos/{REPO}/actions/workflows/publish.yml/runs?per_page=1").get("workflow_runs", [])
        at = dt.datetime.fromisoformat(runs[0]["created_at"].replace("Z", "+00:00")) if runs else None
    except Exception as e:
        print("publisher check skipped:", type(e).__name__); return ""
    if at and now - at <= STALE_AFTER:
        print("publisher ok (last run", f"{at:%H:%M} UTC)"); return ""
    since = f"{at.astimezone(ZoneInfo('Asia/Yerevan')):%Y-%m-%d %H:%M}-ից" if at else "երբեք"
    return (f"**Publish due post**-ը չի գործարկվել {since}՝ հրապարակողին ոչ ոք չի արթնացնում։ "
            "Ստուգե՛ք english-reels-media-ի ticker-ը և PUBLISH_TOKEN-ը։")


# warnings that mean posts are not going out (the stale publisher, a dead token); the expiry notice is not urgent
URGENT_MARKS = ("Publish due post", "այլևս չի աշխատում", "անվավեր է", "հրապարակելու իրավունք")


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


def moved_recently(hours=24):
    now = dt.datetime.now(ZoneInfo("Asia/Yerevan")); out = []
    for i in queue_items():
        try:
            if not i.get("moved_at") or i.get("review_status") == "failed": continue   # a failed post is listed as late
            t = dt.datetime.fromisoformat(str(i["moved_at"]))
            if t.tzinfo is None: t = t.replace(tzinfo=ZoneInfo("Asia/Yerevan"))
            if now - t < dt.timedelta(hours=hours): out.append(i)
        except (ValueError, TypeError): pass
    return out


def assumed_stories(hours=24):
    """Stories counted as posted in the last day because a live Story was already there (it may have been one shared by hand)."""
    now = dt.datetime.now(ZoneInfo("Asia/Yerevan")); out = []
    for i in queue_items():
        try:
            if i.get("format") != "STORIES" or not i.get("assumed_live") or not i.get("published_at"): continue
            t = dt.datetime.fromisoformat(str(i["published_at"]))
            if t.tzinfo is None: t = t.replace(tzinfo=ZoneInfo("Asia/Yerevan"))
            if now - t < dt.timedelta(hours=hours): out.append(i)
        except (ValueError, TypeError): pass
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


def late(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    out = []
    for i in queue_items():
        if i.get("review_status") not in ("staged", "failed") or i.get("published_at") or not i.get("media"):
            continue
        due = dt.datetime.fromisoformat(f"{i['date']}T{i['time']}").replace(tzinfo=ZoneInfo(i.get("timezone", "Asia/Yerevan")))
        if now - due > GRACE and now - due < dt.timedelta(days=14):   # 2 days hid posts that were never sent (11 Dec 2026)
            out.append((due, i))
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
    if not tok:
        return ""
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
            if h.code in (400, 401, 403):
                return "Instagram token-ը **այլևս չի աշխատում**։ Հրապարակումները կանգնած են, պետք է նոր token։"
            return ""
        except Exception:
            return ""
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
            if i.get("format") == "REELS" and i.get("review_status") in ("staged", "published")}
    out = []
    for t, name in SLOTS.items():
        d = max(today + dt.timedelta(days=1), dt.date(2026, 12, 24))
        while (d.isoformat(), t) in have and (d - today).days <= min_days: d += dt.timedelta(days=1)
        if (d - today).days <= min_days: out.append(f"«{name}»՝ առաջին դատարկ օրը **{d}** է ({(d - today).days} օր հետո)։")
    return ("Ժամանակն է նոր նյութ պատրաստելու.\n" + "\n".join(out)) if out else ""


def already_open(title):
    """True when an open issue has exactly this title: the owner was told already (Telegram is sent once per issue)."""
    try: return any(i.get("title") == title and "pull_request" not in i for i in _gh(f"repos/{REPO}/issues?state=open&per_page=100"))
    except Exception as e:
        print("issue check skipped:", type(e).__name__); return False


def covering(day, tokens, urgent):
    """Title of today's open watchdog issue that already names every current problem (an urgent one only by an urgent
    issue), or "". A problem that goes away must not re-announce the ones that were already told today."""
    try: issues = _gh(f"repos/{REPO}/issues?state=open&per_page=100")
    except Exception as e:
        print("issue check skipped:", type(e).__name__); return ""
    for i in issues:
        t, b = str(i.get("title", "")), str(i.get("body") or "")
        m = re.search(r"<!-- keys: (.*?) -->", b)
        if "pull_request" not in i and t.startswith("Էջի պահակ") and day in t and ("ՇՏԱՊ" in t or not urgent) and m and set(tokens) <= set(m.group(1).split("|")):
            return t
    return ""


def main():
    if os.environ.get("TEST_ALERT", "").strip().lower() in ("1", "true", "yes"):
        sent = telegram("English Reading Room · պահակ\n\nWatchdog test ✅ Ծանուցումները հասնում են։")
        print("test alert sent to Telegram" if sent else "test alert NOT sent (TG_BOT_TOKEN / TG_CHAT_ID missing or Telegram failed)")
        return 0
    items = late(); warn = (token_warning() + "\n" + stale_publisher()).strip(); dry = runway()
    if dry: warn = (warn + "\n" + dry).strip()   # the day in the title and the open-issue check keep it to one message a day
    # not urgent (Stories still go out): Mondays are enough, so it never becomes a daily message
    stories = stories_access_note() if dt.datetime.now(ZoneInfo("Asia/Yerevan")).weekday() == 0 else ""
    if stories: warn = (warn + "\n" + stories).strip()
    assumed = assumed_stories()
    yt, media, runs = youtube_missing(), media_missing(), failed_runs()
    moved = moved_recently()
    if not (items or warn or yt or media or runs or moved or assumed):
        print("All due posts are published, YouTube is up to date, media and workflows are fine."); return 0
    body = ""
    if items:
        rows = "\n".join(f"- {d.astimezone(ZoneInfo('Asia/Yerevan')):%Y-%m-%d %H:%M} · {i['title']} (`{i['id']}`)" for d, i in items)
        body += ("Այս գրառումները ժամանակին չեն հրապարակվել.\n\n" + rows +
                 "\n\nՍտուգե՛ք **Actions → Publish due posts** վերջին գործարկումը (հաճախ պատճառը ժամկետանց token-ն է)։\n")
        print(rows)
    if yt:
        rows = "\n".join(f"- `{i['id']}` (Instagram՝ {i['published_at']})" for i in yt)
        body += "\nԱյս ընթերցանությունները Instagram-ում կան, բայց YouTube-ում՝ ոչ.\n\n" + rows + "\n\nՍտուգե՛ք **Publish due post** գործարկման log-ը (YouTube token)։\n"
        print(rows)
    if media:
        rows = "\n".join(f"- {d.astimezone(ZoneInfo('Asia/Yerevan')):%Y-%m-%d %H:%M} · `{i['id']}` — {', '.join(g)}" for d, i, g in media)
        body += "\nՄոտակա 48 ժամում հրապարակվող գրառումների ֆայլերը պատրաստ չեն.\n\n" + rows + "\n\nԳործարկե՛ք **Actions → Render ahead**։\n"
        print(rows)
    if runs:
        rows = "\n".join(f"- {n}: {u}" for n, u in runs)
        body += "\nՎերջին 24 ժամում ձախողված գործարկումներ.\n\n" + rows + "\n"
        print(rows)
    if moved:
        rows = "\n".join(f"- `{i['id']}`: {i.get('moved_from', '')} → " + ("բաց թողնված (առանձին Story-ն այլևս իմաստ չունի)" if i.get("review_status") == "skipped" else f"{i['date']} {i['time']}") for i in moved)
        body += "\nԺամանակին չհրապարակված գրառումները ավտոմատ տեղափոխվել են (ոչինչ չի կորել).\n\n" + rows + "\n\nՍտուգե՛ք english-reels-media-ի ticker-ը։\n"
        print(rows)
    if assumed:
        rows = "\n".join(f"- `{i.get('id', '?')}` ({str(i.get('published_at', ''))[:16].replace('T', ' ')})" for i in assumed)
        body += ("\nԱյս Story-ները համարվել են հրապարակված, քանի որ էջում արդեն կար այդ ժամից հետո դրված նույն տեսակի Story։ "
                 "Եթե այն ձեռքով եք դրել, ավտոմատ Story-ն չի գնացել. ստուգե՛ք էջը.\n\n" + rows + "\n")
        print(rows)
    if warn:
        body += "\n" + warn + "\n"
    (ROOT / "watchdog.md").write_text(body, encoding="utf-8")
    # an urgent problem gets its own issue (and e-mail) once per problem and day, so the daily runway note can never hide it
    urgent = bool(items or media or any(m in warn for m in URGENT_MARKS))
    # the key names every problem (not its wording), so a new problem on the same day gets its own issue and message
    tokens = sorted(set(["late:" + i["id"] for _, i in items] + ["media:" + i["id"] for _, i, _ in media] + [m for m in URGENT_MARKS if m in warn]
                                       + ["run:" + n for n, _ in runs] + ["yt:" + i["id"] for i in yt] + ["moved:" + i["id"] for i in moved]
                                       + [n for n in SLOTS.values() if n in warn] + (["token-expiry"] if "լրանում է" in warn else [])
                                       + (["stories-check"] if stories else []) + ["assumed:" + i.get("id", "?") for i in assumed]))
    key = hashlib.sha1("|".join(tokens).encode()).hexdigest()[:6]
    day = dt.datetime.now(ZoneInfo("Asia/Yerevan")).strftime("%Y-%m-%d")
    title = f"Էջի պահակ · {'ՇՏԱՊ' if urgent else 'ուշադրություն'} · {day} · {key}"
    body += "\n<!-- keys: " + "|".join(tokens) + " -->\n"
    (ROOT / "watchdog.md").write_text(body, encoding="utf-8")
    told = covering(day, tokens, urgent) or (title if already_open(title) else "")
    if told: title = told   # the workflow then finds this open issue by its title and opens no new one
    (ROOT / "watchdog-title.txt").write_text(title, encoding="utf-8")
    if told: print("already reported:", title)
    else: telegram("English Reading Room · պահակ\n\n" + body.split("\n<!-- keys:")[0].replace("**", "").replace("`", ""))
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:   # a broken watchdog must never be silent (a bad queue item made it crash with no alert)
        day = dt.datetime.now(ZoneInfo("Asia/Yerevan")).strftime("%Y-%m-%d")
        msg = f"Պահակը խափանվել է՝ {type(e).__name__}: {e}"[:500]
        (ROOT / "watchdog.md").write_text(msg + "\n", encoding="utf-8")
        title = f"Էջի պահակ · ՇՏԱՊ · {day} · watchdog"
        (ROOT / "watchdog-title.txt").write_text(title, encoding="utf-8")
        if not already_open(title): telegram("English Reading Room · պահակ\n\n" + msg)
        raise
