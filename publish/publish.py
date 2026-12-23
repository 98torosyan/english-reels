"""Create and optionally publish an Instagram media container."""

from __future__ import annotations

import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


API_VERSION = os.environ.get("META_GRAPH_API_VERSION", "v27.0")
GRAPH_BASE = f"https://graph.facebook.com/{API_VERSION}"
LAST_MEDIA_ID = None  # set after a real publish, so the queue can keep the media ID for analytics
LAST_CONTAINER_ID = None  # kept in the queue after a failed attempt: the next attempt checks it first (works for stories too)
ASSUMED_LIVE = False   # True when a Story was counted as posted because a live one was found
COMMENT_ERROR = ""   # why the first comment was not added ("" when it was, or when there was none)
STORIES_READ = False   # True when the last look at the live Stories got an answer (so "none found" can be trusted)
ON_CONTAINER = None   # run_due sets it: keeps the new container in the queue before publishing (a stopped run then knows it)
# errors that are not the post's fault (rate limits, an expired session, a server or network hiccup): tried again later
TRANSIENT_CODES = {"1", "2", "4", "17", "32", "190", "341", "613"}
TRANSIENT_HTTP = {"429", "500", "502", "503", "504"}


def is_transient(error) -> bool:
    """Read from the error's own head only ("(HTTP 400, code 4)"), never from Instagram's message text after it."""
    text = str(error)
    m = re.search(r"\(HTTP (\d+), code (\w+)\)", text)   # the first one is the real head: a message always follows it
    if m: return m.group(1) in TRANSIENT_HTTP or m.group(2) in TRANSIENT_CODES
    return "Network request failed (" in text   # only this script writes it (timeouts, dropped connections)
RETRY_DELAYS = (2, 4, 8)
POLL_SECONDS = 10
POLL_TIMEOUT = 600


class PublishError(RuntimeError):
    pass


class GraphClient:
    def __init__(self, token: str):
        if not token:
            raise PublishError("IG_TOKEN is missing.")
        self.token = token

    def request(self, method: str, path: str, params: dict[str, str] | None = None, retry: bool = True) -> dict:
        url = f"{GRAPH_BASE}/{path.lstrip('/')}"
        payload = None
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
        if params:
            encoded = urllib.parse.urlencode(params)
            if method == "GET":
                url = f"{url}?{encoded}"
            else:
                payload = encoded.encode("utf-8")
                headers["Content-Type"] = "application/x-www-form-urlencoded"
        request = urllib.request.Request(url, data=payload, headers=headers, method=method)

        for attempt, delay in enumerate((*RETRY_DELAYS, None) if retry else (None,)):   # retry=False: a write that must never happen twice
            try:
                with urllib.request.urlopen(request, timeout=45) as response:
                    result = json.loads(response.read().decode("utf-8"))
                if not isinstance(result, dict):
                    raise PublishError("Graph API returned an unexpected response.")
                return result
            except urllib.error.HTTPError as error:
                retryable = error.code == 429 or error.code >= 500
                if retryable and delay is not None:
                    print(f"Temporary Graph API response (HTTP {error.code}); retrying in {delay}s.")
                    time.sleep(delay)
                    continue
                try:
                    details = json.loads(error.read().decode("utf-8")).get("error", {})
                except (ValueError, AttributeError, OSError):
                    details = {}
                code = details.get("code", "unknown")
                extra = f" subcode {details['error_subcode']}" if details.get("error_subcode") else ""
                message = " ".join(str(details.get("error_user_msg") or details.get("message") or "").split())[:120]
                raise PublishError(f"Graph API request failed (HTTP {error.code}, code {code}){extra}{': ' + message if message else ''}.") from None
            except (OSError, http.client.HTTPException, ValueError) as error:   # timeouts, dropped connections, a garbled answer
                if delay is not None:
                    print(f"Temporary network failure; retrying in {delay}s.")
                    time.sleep(delay)
                    continue
                reason = getattr(error, "reason", None) or type(error).__name__
                raise PublishError(f"Network request failed ({reason}).") from None
        raise PublishError("Graph API request failed after retries.")


def load_content(path: Path) -> dict:
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise PublishError(f"Could not read content file: {error}") from None
    kind = str(content.get("kind", "")).upper()
    if kind not in {"REELS", "CAROUSEL", "IMAGE", "STORIES"}:
        raise PublishError("Content kind must be REELS, CAROUSEL, or IMAGE.")
    if kind != "STORIES" and not str(content.get("caption", "")).strip():
        raise PublishError("Caption is required.")
    if kind == "REELS" and not str(content.get("video_url", "")).startswith("https://"):
        raise PublishError("A public HTTPS video_url is required for a Reel.")
    if kind == "IMAGE" and not str(content.get("image_url", "")).startswith("https://"):
        raise PublishError("A public HTTPS image_url is required for an image.")
    if kind == "STORIES" and not (str(content.get("image_url", "")).startswith("https://") or str(content.get("video_url", "")).startswith("https://")):
        raise PublishError("A public HTTPS image_url or video_url is required for a story.")
    if kind == "CAROUSEL":
        slides = content.get("slides")
        if not isinstance(slides, list) or not 2 <= len(slides) <= 10:
            raise PublishError("A carousel must contain between 2 and 10 slides.")
        if any(not str(slide).startswith("https://") for slide in slides):
            raise PublishError("Every carousel slide needs a public HTTPS URL.")
    return content


def wait_until_finished(client: GraphClient, container_id: str) -> dict:
    deadline = time.monotonic() + POLL_TIMEOUT
    while time.monotonic() < deadline:
        status = client.request("GET", container_id, {"fields": "status_code,status"})
        code = str(status.get("status_code", "UNKNOWN"))
        print(f"Container {container_id}: {code}.")
        if code == "FINISHED":
            return status
        if code in {"ERROR", "EXPIRED"}:
            raise PublishError(f"Container {container_id} ended with status {code} ({status.get('status', '')}).")
        time.sleep(POLL_SECONDS)
    raise PublishError(f"Container {container_id} did not finish within {POLL_TIMEOUT} seconds.")


def create_image(client: GraphClient, user_id: str, image_url: str, caption: str, is_item: bool = False, alt_text: str = "") -> str:
    params = {"image_url": image_url}
    if is_item:
        params["is_carousel_item"] = "true"
    else:
        params["caption"] = caption
    response = None
    if alt_text:
        # alt text helps Instagram search and screen readers; never let it block a post
        try:
            response = client.request("POST", f"{user_id}/media", {**params, "alt_text": alt_text[:1000]})
        except PublishError as error:
            print(f"Alt text was not accepted ({error}); publishing without it.")
    if response is None:
        response = client.request("POST", f"{user_id}/media", params)
    container_id = str(response.get("id", ""))
    if not container_id:
        raise PublishError("Image container creation returned no ID.")
    return container_id


def create_container(client: GraphClient, user_id: str, content: dict) -> str:
    kind = str(content["kind"]).upper()
    caption = str(content["caption"])
    if kind == "REELS":
        params = {
            "media_type": "REELS",
            "video_url": content["video_url"],
            "caption": caption,
            "share_to_feed": "true",
            **({"cover_url": content["cover_url"]} if content.get("cover_url") else
               {"thumb_offset": str(int(content["thumb_offset"]))} if content.get("thumb_offset") else {}),
        }
        if content.get("trial"):   # a trial reel: shown to non-followers first, shared to followers only if it does well
            params.pop("share_to_feed")
            params["trial_params"] = json.dumps({"graduation_strategy": "SS_PERFORMANCE"})
        response = client.request("POST", f"{user_id}/media", params)
        container_id = str(response.get("id", ""))
        if not container_id:
            raise PublishError("Reel container creation returned no ID.")
        return container_id
    if kind == "IMAGE":
        return create_image(client, user_id, content["image_url"], caption, alt_text=str(content.get("alt_text", "")))
    if kind == "STORIES":
        media = {"video_url": content["video_url"]} if content.get("video_url") else {"image_url": content["image_url"]}
        response = client.request("POST", f"{user_id}/media", {"media_type": "STORIES", **media})
        container_id = str(response.get("id", ""))
        if not container_id:
            raise PublishError("Story container creation returned no ID.")
        return container_id

    child_ids = []
    alts = list(content.get("alt_texts") or [])
    for index, image_url in enumerate(content["slides"], start=1):
        if str(image_url).lower().endswith(".mp4"):   # animated slide: a video carousel item; Instagram sometimes fails one, so try twice
            for attempt in (1, 2):
                response = client.request("POST", f"{user_id}/media", {"media_type": "VIDEO", "video_url": image_url, "is_carousel_item": "true"})
                child_id = str(response.get("id", ""))
                if not child_id:
                    raise PublishError("Video carousel item creation returned no ID.")
                print(f"Created carousel item {index}/{len(content['slides'])} (video).")
                try:
                    wait_until_finished(client, child_id); break
                except PublishError as error:
                    if attempt == 2: raise
                    print(f"Video item failed ({error}); trying once more."); time.sleep(20)
        else:
            child_id = create_image(client, user_id, image_url, caption, is_item=True, alt_text=str(alts[index - 1]) if index <= len(alts) else "")
            print(f"Created carousel item {index}/{len(content['slides'])}.")
            wait_until_finished(client, child_id)
        child_ids.append(child_id)
    response = client.request("POST", f"{user_id}/media", {
        "media_type": "CAROUSEL",
        "children": ",".join(child_ids),
        "caption": caption,
    })
    container_id = str(response.get("id", ""))
    if not container_id:
        raise PublishError("Carousel container creation returned no ID.")
    return container_id


def run(content_path: Path, dry_run: bool) -> int:
    content = load_content(content_path)
    if dry_run:
        print(f"DRY_RUN=1: validated {content['kind']} draft '{content_path.name}'.")
        print("No Graph API requests were sent.")
        return 0

    user_id = os.environ.get("IG_USER_ID", "").strip()
    if not user_id:
        raise PublishError("IG_USER_ID is missing.")
    client = GraphClient(os.environ.get("IG_TOKEN", ""))
    global LAST_MEDIA_ID, ASSUMED_LIVE, COMMENT_ERROR, STORIES_READ
    COMMENT_ERROR = ""; STORIES_READ = False
    # Safety 1: never post the same thing twice. If a post with this caption is already on the account, stop here.
    if str(content["kind"]).upper() == "STORIES":   # a Story has no caption: look for it among the account's live Stories
        existing = live_story(client, user_id, content)
    else:
        existing = find_existing(client, user_id, content.get("caption", ""))
    if existing:
        # a Story found live is ours without doubt only when an earlier attempt's container says it was published
        LAST_MEDIA_ID = existing; ASSUMED_LIVE = str(content["kind"]).upper() == "STORIES" and container_state(client, content) != "PUBLISHED"
        print(f"Already on Instagram (media ID {existing}); not publishing again.")
        return 0
    global LAST_CONTAINER_ID
    container_id = ""
    previous = str(content.get("_container", "")).strip()
    if previous:   # Safety 1b: a previous attempt left a container; if it went live, we are done; if it is ready, reuse it
        try:
            state = str(client.request("GET", previous, {"fields": "status_code"}).get("status_code", ""))
        except PublishError as error:
            # it may have gone live: when the answer is only delayed (network, rate limit), wait for the next run
            # a Story has no caption for Safety 1 to find: its container is let go only when the live Stories were read
            # and showed nothing (Safety 1 above), or when it is surely expired (over a day old)
            young = (str(content["kind"]).upper() == "STORIES" and not STORIES_READ
                     and not _older_than(content.get("_container_at"), hours=24))
            if is_transient(error) or young:
                raise PublishError(f"Could not read the earlier attempt's container, so nothing was published ({error})") from error
            state = "GONE"   # Instagram no longer knows it (expired): Safety 1 above already looked for the live post
        print(f"Previous container {previous}: {state}.")
        if state == "PUBLISHED":
            LAST_MEDIA_ID = live_id(client, user_id, content)
            print("The previous attempt is already live; not publishing again.")
            return 0
        if state == "FINISHED":
            container_id = previous
    if not container_id:
        print(f"Creating {content['kind']} container for account {user_id}.")
        container_id = create_container(client, user_id, content)
    LAST_CONTAINER_ID = container_id
    if ON_CONTAINER: ON_CONTAINER(container_id)   # saved before publishing: a run stopped after this point still knows it
    wait_until_finished(client, container_id)

    try:   # never sent twice: an answer that does not come back is settled by asking the container (Safety 2)
        response = client.request("POST", f"{user_id}/media_publish", {"creation_id": container_id}, retry=False)
    except PublishError as error:
        # Safety 2: Instagram sometimes publishes and still answers with an error. Ask the container before giving up.
        time.sleep(20)
        try:
            state = str(client.request("GET", container_id, {"fields": "status_code"}).get("status_code", ""))
        except PublishError:
            state = "UNKNOWN"
        if state == "PUBLISHED":
            LAST_MEDIA_ID = live_id(client, user_id, content)
            print(f"Instagram answered with an error, but the post is live ({error}).")
            return 0
        raise PublishError(f"{error} [container {container_id}: {state}]") from error
    media_id = response.get("id")
    LAST_MEDIA_ID = media_id
    print(f"Published successfully; Instagram media ID: {media_id}.")
    comment = str(content.get("first_comment", "")).strip()
    if comment and media_id:   # a first comment starts the conversation; it needs instagram_manage_comments and never blocks the post
        try:
            client.request("POST", f"{media_id}/comments", {"message": comment}, retry=False)
            print("First comment added.")
        except PublishError as error:
            COMMENT_ERROR = str(error)[:200]   # kept in the queue: the watchdog reports it
            print(f"::warning::The post is live, but the first comment was not added ({error}).")
    return 0


def _older_than(stamp, hours: float) -> bool:
    """True when the ISO time `stamp` is more than `hours` ago (False when it is missing or cannot be read)."""
    from datetime import datetime, timedelta, timezone
    try:
        at = datetime.fromisoformat(str(stamp))
    except (TypeError, ValueError):
        return False
    if at.tzinfo is None: at = at.replace(tzinfo=timezone(timedelta(hours=4)))   # queue times are Yerevan time
    return datetime.now(timezone.utc) - at > timedelta(hours=hours)


def live_id(client: GraphClient, user_id: str, content: dict):
    """Media id of a post its container says is live (None when it cannot be found): the container's word is enough,
    so a failed lookup here never turns a live post into a failed one."""
    if str(content["kind"]).upper() == "STORIES":
        return live_story(client, user_id, content, tries=3) or None
    try:
        return find_existing(client, user_id, content.get("caption", "")) or None
    except PublishError as error:
        print(f"The post is live, but its id could not be read ({error}).")
        return None


def container_state(client: GraphClient, content: dict) -> str:
    """Status of the container an earlier attempt left ("" when there is none or it cannot be read)."""
    previous = str(content.get("_container", "")).strip()
    if not previous: return ""
    try: return str(client.request("GET", previous, {"fields": "status_code"}).get("status_code", ""))
    except PublishError: return ""


def live_story(client: GraphClient, user_id: str, content: dict, tries: int = 1) -> str:
    """The live Story for this item (see find_live_story). With tries > 1 it asks again after a pause: used right after
    a Story went live, when Instagram may need a moment to list it."""
    for k in range(tries):
        found = find_live_story(client, user_id, str(content.get("_due", "")), {str(x) for x in content.get("_known_ids") or []},
                                str(content.get("_until", "")), str(content.get("_media_type", "")),
                                list(content.get("_live_at") or []))
        if found or k == tries - 1: break
        time.sleep(10)
    return found


def find_live_story(client: GraphClient, user_id: str, due: str, known: set[str], until: str = "", media_type: str = "",
                    live_at: list | None = None) -> str:
    """Media ID of a live Story of the same kind (picture or video), posted inside this Story's own window (from its
    time to its lateness limit), that the queue does not know yet (a run that posted it but could not save the queue),
    or "" if there is none. A match is marked for a person to look at, since a Story shared by hand looks the same.
    When the check itself fails the Story is still posted: a missing Story would be worse than a rare repeat."""
    if not due:
        return ""
    from datetime import datetime, timedelta
    global STORIES_READ
    STORIES_READ = False
    try:
        live = client.request("GET", f"{user_id}/stories", {"fields": "id,timestamp,media_type", "limit": "50"}).get("data")
        STORIES_READ = isinstance(live, list)   # an answer without the list is no answer: "none found" is not trusted
        live = live if STORIES_READ else []
    except PublishError as error:
        print(f"::warning::Could not read the live Stories ({error}); posting without that check.")
        return ""
    start = datetime.fromisoformat(due)
    end = datetime.fromisoformat(until) if until else None
    spans = []   # [from, to] of each attempt of ours that went live without its id being known
    for t in live_at or []:
        try:
            lo, hi = (t, t) if isinstance(t, str) else (t[0], t[-1])
            spans.append((datetime.fromisoformat(lo) - timedelta(seconds=5), datetime.fromisoformat(hi) + timedelta(seconds=5)))
        except (ValueError, TypeError, IndexError): pass
    for story in live:
        try:
            posted = datetime.strptime(str(story.get("timestamp", "")), "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            STORIES_READ = False   # a Story it could not read may be ours: "none found" is not trusted
            continue
        if media_type and str(story.get("media_type", "")).upper() != media_type:
            continue
        # a Story of ours that went live without its media id being known (its id is not in `known`): never match it
        if any(lo <= posted <= hi for lo, hi in spans):
            continue
        if posted >= start and (end is None or posted <= end) and str(story.get("id")) not in known:
            return str(story.get("id"))
    return ""


def find_existing(client: GraphClient, user_id: str, caption: str) -> str:
    """Media ID of a recent post with the same caption (first 150 characters), or "" if there is none."""
    key = " ".join(caption.split())[:150]
    if len(key) < 20:   # stories have no caption: nothing reliable to compare
        return ""
    try:
        recent = client.request("GET", f"{user_id}/media", {"fields": "id,caption", "limit": "30"}).get("data", [])
    except PublishError as error:
        raise PublishError(f"Could not check recent posts, so nothing was published ({error}).") from error
    for media in recent:
        if " ".join(str(media.get("caption", "")).split())[:150] == key:
            return str(media.get("id"))
    return ""


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python publish/publish.py <content.json>", file=sys.stderr)
        return 2
    dry_run = os.environ.get("DRY_RUN", "1").strip().lower() not in {"0", "false", "no"}
    try:
        return run(Path(sys.argv[1]), dry_run)
    except PublishError as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
