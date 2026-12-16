"""Cross-post a published reel to YouTube Shorts and the Facebook Page (official APIs only).

Each target is used only when its secrets are set, and a failure never blocks Instagram:
  YouTube:  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN   (YouTube Data API v3, OAuth)
  Facebook: FB_PAGE_TOKEN (a Page token, or a system user token with the Page assigned and pages_manage_posts),
            or FB_PAGE_ID alone when IG_TOKEN may manage the Page; FB_PAGE_ID defaults to the brand Page;
            posted as a Facebook Reel by URL, with a plain page video as the fallback"""
import json, os, re, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

GRAPH = f"https://graph.facebook.com/{os.environ.get('META_GRAPH_API_VERSION', 'v27.0')}"


def _post(url, data=None, headers=None, body=None):
    req = urllib.request.Request(url, data=body if body is not None else urllib.parse.urlencode(data or {}).encode(), headers=headers or {}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


ROOT = Path(__file__).resolve().parents[1]
CHANNEL = "https://www.youtube.com/@english.readingroom"
LESSONS = "https://98torosyan.github.io/english-reading/"
INSTAGRAM = "https://www.instagram.com/english.readingroom/"
BASE_TAGS = ["learn English", "English story", "easy English story", "English reading", "English listening", "British English",
             "English for beginners", "short stories in English", "English with text", "graded reader",
             "Անգլերեն", "անգլերեն սովորել", "անգլերենի դասեր", "English Reading Room"]


def _story(item: dict) -> dict:
    """The reading's own data (title, level, English text, Armenian text) from reels/data/reading.json."""
    rid = (item.get("render") or {}).get("reading") or item.get("content_id")
    try:
        data = json.loads((ROOT / "reels/data/reading.json").read_text(encoding="utf-8"))["stories"]
        return next((s for s in data if s.get("id") == rid), {})
    except Exception:
        return {}


def _question(caption: str) -> str:
    return next((l.strip() for l in caption.split("\n") if l.startswith("Question:")), "")


ARM_RE = re.compile(r"[Ա-և]")


def _word_set(item: dict) -> dict:
    sid = (item.get("render") or {}).get("words") or item.get("content_id")
    try:
        sets = json.loads((ROOT / "reels/data/words.json").read_text(encoding="utf-8"))["sets"]
        return next((x for x in sets if x.get("id") == sid), {})
    except Exception:
        return {}


STATUS = {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True, "embeddable": True,
          "license": "youtube", "publicStatsViewable": True}


def words_meta(item: dict) -> dict:
    """Title, description and tags for one word-set Short: 12 words with British pronunciation and Armenian."""
    w = _word_set(item); name = w.get("title", "English words"); hy = w.get("title_hy", "")
    title = f"{name}: 12 English Words 🇬🇧 Pronunciation + Armenian | Անգլերեն բառեր"[:100]
    lines = [f"{en} {ipa} — {arm}" for en, ipa, arm, *_ in w.get("words", [])]
    parts = [f"Learn 12 English words about {name.lower()} — each word with a picture, clear British pronunciation (said twice), the IPA and the Armenian translation.",
             "🎧 Listen and repeat every word out loud.", "", f"📝 Words · {hy}".rstrip(" ·"), *lines]
    q = next((l.replace("🇬🇧", "").strip() for l in item.get("caption", "").split("\n") if l.rstrip().endswith("🇬🇧") and "?" in l and not ARM_RE.search(l)), "")
    if q: parts += ["", "💬 " + q]
    parts += ["", f"New English words every week. Subscribe 🔔 {CHANNEL}?sub_confirmation=1", f"📚 All lessons with audio: {LESSONS}",
              f"📷 Instagram: {INSTAGRAM}", "✉️ Private and group English lessons in Yerevan: englishreadingroom.am@gmail.com",
              "", "#Shorts #LearnEnglish #EnglishVocabulary #EnglishWords #Անգլերեն"]
    desc = "\n".join(parts).replace("<", "‹").replace(">", "›")[:4900]
    tags, total = [], 0
    for t in [f"{name} in English", f"{name.lower()} vocabulary", "English vocabulary", "English words", "British pronunciation",
              "English for kids", "Armenian English"] + BASE_TAGS + [x[0] for x in w.get("words", [])]:
        if t not in tags and total + len(t) + 3 < 480: tags.append(t); total += len(t) + 3
    meta = {"snippet": {"title": title, "description": desc, "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en-GB", "tags": tags},
            "localizations": {}, "status": dict(STATUS)}
    if hy: meta["localizations"]["hy"] = {"title": f"{hy} · 12 անգլերեն բառ 🇬🇧 | {name}"[:100], "description": desc}
    return meta


def youtube_meta(item: dict) -> dict:
    """Title, description, tags and status for one reading Short, written for YouTube search."""
    if item.get("kind") == "words": return words_meta(item)
    s, caption = _story(item), item.get("caption", "")
    if not s.get("en"):   # a reel made outside the reading data: take the texts from its caption
        paras = [p.strip() for p in caption.split("\n\n")]
        for k, para in enumerate(paras):
            if para.startswith("Թարգմանություն"):
                s = {**s, "hy": para.split("\n", 1)[-1], "en": paras[k - 1] if k else ""}
                break
    name, level = s.get("title", ""), s.get("level", "A1")
    if not name:
        for line in caption.split("\n")[:5]:
            if "·" in line and not any(w in line for w in ("Daily reading", "Կարդանք", "Story time", "Did you know")):
                name = line.split("·")[0].strip()
                if "(" in line: level = line.rsplit("(", 1)[1].split(")")[0].strip() or level
                break
    name = name or "Daily reading"
    rid = str(item.get("id"))
    who = "Mila and Leo" if "mila-" in rid else "" if "-st-" in rid else "Ani"
    title = f"{name} 📖 Easy English Story ({level}) | Անգլերեն ընթերցանություն"
    if len(title) > 100: title = f"{name} 📖 Easy English Story ({level})"[:100]
    parts = [f"{name} — a short {level} story in easy English with a clear British voice and the Armenian translation.",
             "🎧 Listen, follow the highlighted words, then read it aloud."]
    if s.get("en"): parts += ["", "📖 Story", s["en"].strip()]
    if s.get("hy"): parts += ["", f"🇦🇲 Թարգմանություն — {s.get('title_hy', '')}".rstrip(" —"), s["hy"].strip()]
    q = _question(caption)
    if q: parts += ["", "💬 " + q]
    parts += ["", f"New stories every day{' with ' + who if who else ''}. Subscribe 🔔 {CHANNEL}?sub_confirmation=1",
              f"📚 All lessons with audio: {LESSONS}",
              f"📷 Instagram: {INSTAGRAM}",
              "✉️ Private and group English lessons in Yerevan: englishreadingroom.am@gmail.com",
              "", f"#Shorts #LearnEnglish #EnglishStory #{level}English #Անգլերեն"]
    desc = "\n".join(parts).replace("<", "‹").replace(">", "›")[:4900]
    words = [w for w in name.replace("'", " ").replace("?", "").split() if len(w) > 3]
    tags, total = [], 0
    for t in [name, f"{level} English", f"{level} English story", f"{who or 'short'} English story"] + BASE_TAGS + words:
        if t not in tags and total + len(t) + 3 < 480: tags.append(t); total += len(t) + 3
    snippet = {"title": title, "description": desc, "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en-GB", "tags": tags}
    loc = {}
    if s.get("title_hy"):
        loc["hy"] = {"title": f"{s['title_hy']} 📖 Անգլերեն պատմություն ({level}) | {name}"[:100], "description": desc}
    return {"snippet": snippet, "localizations": loc,
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True, "embeddable": True,
                       "license": "youtube", "publicStatsViewable": True}}


def youtube(item: dict) -> str | None:
    cid, secret, refresh = (os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if not (cid and secret and refresh): return None
    _remember(secret, refresh)
    token = _post("https://oauth2.googleapis.com/token", {"client_id": cid, "client_secret": secret, "refresh_token": refresh, "grant_type": "refresh_token"})["access_token"]
    _remember(token)
    with urllib.request.urlopen(item["media"]["video_url"], timeout=300) as r:
        video = r.read()
    meta = youtube_meta(item)
    parts = "snippet,status" + (",localizations" if meta["localizations"] else "")
    if not meta["localizations"]: meta.pop("localizations")
    boundary = "erroomboundary"
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n").encode() + video + f"\r\n--{boundary}--\r\n".encode()
    out = _post(f"https://www.googleapis.com/upload/youtube/v3/videos?uploadType=multipart&part={parts}", body=body,
                headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/related; boundary={boundary}"})
    return out.get("id")


PAGE_ID = "61596277800318"   # English Reading Room · Gayane Torosyan; FB_PAGE_ID overrides it
FB_BUDGET = 240   # seconds for the whole Facebook cross-post: a slow Graph API must not hold the Instagram posts due next


class Clock:
    def __init__(self, budget=FB_BUDGET): self.end = time.monotonic() + budget
    def left(self, most=60) -> float:
        left = self.end - time.monotonic()
        if left <= 1: raise TimeoutError("Facebook time budget used up")
        return min(most, left)


def _get(url, clock, most=30):
    with urllib.request.urlopen(url, timeout=clock.left(most)) as r:
        return json.load(r)


def _fb_post(url, clock, data=None, headers=None, body=None):
    req = urllib.request.Request(url, data=body if body is not None else urllib.parse.urlencode(data or {}).encode(), headers=headers or {}, method="POST")
    with urllib.request.urlopen(req, timeout=clock.left(90)) as r:
        return json.load(r)


SECRETS = set()   # every token seen here, so no error text can carry one into the log or the public queue.json


def _remember(*tokens):
    SECRETS.update(t for t in tokens if t and len(t) >= 8)   # real tokens are long; a stray short value must not garble the text


def _clean(text) -> str:
    text = str(text)
    for secret in sorted(SECRETS, key=len, reverse=True):
        text = text.replace(secret, "***")
    return text


def _why(error) -> str:
    """The Graph API's own reason (a missing permission, a Page not assigned) instead of a bare "HTTP Error 400"."""
    detail = ""
    try:
        detail = json.loads(error.read().decode("utf-8", "replace")).get("error", {}).get("message", "")
    except Exception:
        pass
    return _clean(f"{type(error).__name__}: {error}" + (f" ({detail})" if detail else ""))


def _mask(token):
    _remember(token)
    if os.environ.get("GITHUB_ACTIONS") == "true": print(f"::add-mask::{token}")


def _page(page: str, token: str, clock) -> tuple[str, str]:
    """The Page id and its own token. A Page token answers /me with the Page itself; a system user or user token that
    may manage the Page hands out the Page token, found among its own Pages by id (or by the brand name, if the Page's id
    differs from the one known here). Any other Page is never used: the owner runs other brands too."""
    me = _get(f"{GRAPH}/me?" + urllib.parse.urlencode({"fields": "id,name", "access_token": token}), clock)
    brand = lambda x: "english reading room" in (x.get("name") or "").lower()
    if me.get("id") == page or brand(me):   # already a Page's own token: only the brand Page is accepted
        if not brand(me): raise RuntimeError("this Page is not English Reading Room")
        return me["id"], token
    pages = _get(f"{GRAPH}/me/accounts?" + urllib.parse.urlencode({"fields": "id,name,access_token", "limit": 100, "access_token": token}), clock).get("data", [])
    named = [x for x in pages if brand(x)]
    match = [x for x in named if x.get("id") == page] or (named if len(named) == 1 else [])
    if not match or not match[0].get("access_token"):
        raise RuntimeError(f"the Page is not among this token's Pages ({len(pages)} found)")
    print(f"Facebook Page: {match[0].get('name', '')} ({match[0]['id']})")
    _mask(match[0]["access_token"])
    return match[0]["id"], match[0]["access_token"]


def _page_token(page: str, clock) -> tuple[str, str]:
    """FB_PAGE_TOKEN (a Page token or a system user token with the Page assigned and pages_manage_posts) decides when
    it is set; IG_TOKEN is asked only without it. Instagram publishing never depends on this."""
    own = os.environ.get("FB_PAGE_TOKEN", "").strip()
    label, token = ("FB_PAGE_TOKEN", own) if own else ("IG_TOKEN", os.environ.get("IG_TOKEN", "").strip())
    if not token: raise RuntimeError("no token for the Page")
    try:
        return _page(page, token, clock)
    except Exception as error:
        raise RuntimeError(f"no Page token from {label}: {_why(error)}")


def fb_caption(caption: str) -> str:
    """Facebook shows links, so the Instagram line about the bio link becomes the lessons link itself."""
    out = []
    for line in caption.split("\n"):
        low = line.lower()
        if "link in bio" in low:
            line = f"{line[:low.index('link in bio')]}{LESSONS}"
        elif "bio" in low and "հղում" in line:
            lead = line[:line.index("Ամբողջական")] if "Ամբողջական" in line else ""
            line = f"{lead}Ամբողջական դասերը ձայնով՝ {LESSONS}"
        out.append(line)
    return "\n".join(out)


def facebook(video_url: str, caption: str) -> str | None:
    if not (os.environ.get("FB_PAGE_ID", "").strip() or os.environ.get("FB_PAGE_TOKEN", "").strip()): return None   # not set up
    _remember(*(os.environ.get(k, "").strip() for k in ("FB_PAGE_TOKEN", "IG_TOKEN")))
    clock = Clock()
    page, token = _page_token(os.environ.get("FB_PAGE_ID", "").strip() or PAGE_ID, clock)
    caption = fb_caption(caption)
    finish_sent = False
    try:   # a Facebook Reel reaches more people than a page video
        vid = _fb_post(f"{GRAPH}/{page}/video_reels", clock, {"upload_phase": "start", "access_token": token})["video_id"]
        _fb_post(f"https://rupload.facebook.com/video-upload/{GRAPH.rsplit('/', 1)[1]}/{vid}", clock, body=b"",
                 headers={"Authorization": f"OAuth {token}", "file_url": video_url})
        while clock.left(FB_BUDGET) > 100:   # Meta fetches the hosted file; publish once it has it (keep time for finish)
            try:
                st = _get(f"{GRAPH}/{vid}?" + urllib.parse.urlencode({"fields": "status", "access_token": token}), clock, 15).get("status", {})
            except urllib.error.HTTPError as error:
                if 400 <= error.code < 500: break   # the status cannot be read: go on to finish
                st = {}
            except Exception:
                st = {}
            phase = (st.get("uploading_phase") or {}).get("status")
            if st.get("video_status") in ("upload_failed", "error", "expired") or phase == "error":
                raise RuntimeError(f"upload failed: {st.get('video_status') or phase}")
            if phase in ("complete", "completed") or st.get("video_status") in ("upload_complete", "processing", "ready"): break
            time.sleep(5)
        if clock.left(FB_BUDGET) < 30: raise TimeoutError("too little time left to finish safely")   # finish not sent yet: fallback
        finish_sent = True
        done = _fb_post(f"{GRAPH}/{page}/video_reels", clock, {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                                                                "description": caption, "access_token": token})
        if done.get("success") is False: raise RuntimeError(f"reel not published: {_clean(done)}")
        return vid
    except Exception as error:
        refused = isinstance(error, urllib.error.HTTPError) and 400 <= error.code < 500
        if finish_sent and not refused:   # a timeout after finish may still have published it: never post twice
            raise RuntimeError(f"Reel finish unclear, no fallback so it is never posted twice: {_why(error)}")
        print(f"Facebook Reel failed ({_why(error)}); posting as a page video.")
        return _fb_post(f"{GRAPH}/{page}/videos", Clock(90), {"file_url": video_url, "description": caption, "access_token": token}).get("id")


def run(item: dict) -> dict:
    """Returns the IDs it got, e.g. {"youtube_id": "...", "facebook_id": "..."}; prints and skips on errors."""
    out = {}
    if item.get("format") != "REELS" or not item.get("media", {}).get("video_url"): return out
    for name, fn in (("youtube_id", lambda i: youtube(i) if i.get("kind") in ("reading", "words") and not i.get("trial") else None),   # a trial reel repeats a set already on YouTube
                     ("facebook_id", lambda i: None if i.get("trial") else facebook(i["media"]["video_url"], i.get("caption", "")))):
        if item.get(name): continue
        try:
            got = fn(item)
            if got:
                out[name] = got; print(f"Cross-posted {item['id']} → {name} {got}")
                item.pop(name.replace("_id", "_error"), None)
        except Exception as error:  # never block Instagram publishing
            why = _why(error)
            print(f"Cross-post {name} failed for {item['id']}: {why}")
            out[name.replace("_id", "_error")] = why[:200]   # kept in queue.json (tokens removed), so a failure is seen
    return out
