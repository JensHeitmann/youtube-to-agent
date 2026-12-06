"""Work out what the user handed over (a video, a playlist, a channel, a file of links)
and list what is inside it."""
from __future__ import annotations

import json
import os
import re
import subprocess
from urllib.parse import parse_qs, urlparse

from . import env

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
YT_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com")
CHANNEL_TABS = ("videos", "shorts", "streams", "playlists", "podcasts", "featured", "releases")


def classify(item: str) -> dict:
    """Return {"kind": video|playlist|channel|search|file|other, "url": ..., "id": ...}."""
    item = item.strip()
    if os.path.isfile(item) and not item.startswith("http"):
        return {"kind": "file", "url": item}
    if VIDEO_ID.match(item):
        return {"kind": "video", "id": item, "url": f"https://www.youtube.com/watch?v={item}"}
    if re.match(r"^(yt|ytsearch\d*|ytsearchdate\d*):", item):
        return {"kind": "search", "url": item}
    if item.startswith("@"):
        return {"kind": "channel", "url": f"https://www.youtube.com/{item}"}
    if not re.match(r"^https?://", item):
        if any(h in item for h in YT_HOSTS):
            item = "https://" + item
        else:
            return {"kind": "other", "url": item}
    u = urlparse(item)
    # The host has to be YouTube itself or a name under it. "notyoutube.com" is neither.
    host = (u.hostname or "").lower()
    host = next((h for h in YT_HOSTS if host == h or host.endswith("." + h)), None)
    if not host:
        return {"kind": "other", "url": item}
    q = parse_qs(u.query)
    path = u.path.rstrip("/")
    vid = None
    if host == "youtu.be" and path.strip("/"):
        vid = path.strip("/").split("/")[0]
    elif path == "/watch" and q.get("v"):
        vid = q["v"][0]
    if vid is not None:
        # The id becomes a folder name, so anything that is not a real video id is refused here.
        if not VIDEO_ID.match(vid):
            return {"kind": "other", "url": item}
        return {"kind": "video", "id": vid, "url": f"https://www.youtube.com/watch?v={vid}",
                "playlist": q.get("list", [None])[0]}
    m = re.match(r"^/(shorts|live|embed|v)/([A-Za-z0-9_-]{11})", path)
    if m:
        return {"kind": "video", "id": m.group(2), "url": f"https://www.youtube.com/watch?v={m.group(2)}"}
    if path == "/playlist" and q.get("list"):
        return {"kind": "playlist", "url": f"https://www.youtube.com/playlist?list={q['list'][0]}"}
    if re.match(r"^/(@[^/]+|channel/[^/]+|c/[^/]+|user/[^/]+)", path):
        return {"kind": "channel", "url": f"https://www.youtube.com{path}"}
    return {"kind": "other", "url": item}


def channel_tab_url(url: str, tab: str = "videos") -> str:
    """A bare channel link lists every tab mixed together. Pin it to one tab."""
    last = url.rstrip("/").rsplit("/", 1)[-1]
    if last in CHANNEL_TABS:
        return url
    return url.rstrip("/") + "/" + tab


def read_link_file(path: str) -> list[str]:
    items = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if line:
                items.append(line.split()[0])
    return items


def list_entries(url: str, limit: int = 200) -> dict:
    """List a playlist, channel tab or search without downloading anything."""
    cmd = env.ytdlp_base() + [
        "--flat-playlist", "-J", "--playlist-end", str(limit),
        "--extractor-args", "youtubetab:approximate_date", url,
    ]
    try:
        r = env.run(cmd, timeout=600, env=env.tool_env())
    except subprocess.TimeoutExpired:
        raise env.ToolError(f"Listing {url} timed out after 10 minutes.")
    if r.returncode != 0 or not r.stdout.strip():
        raise env.ToolError(f"Could not list {url}:\n{_last_error(r.stderr)}")
    data = json.loads(r.stdout)
    entries = []
    for e in data.get("entries") or []:
        if not e or e.get("ie_key") == "YoutubeTab" or not VIDEO_ID.match(str(e.get("id") or "")):
            continue
        ts = e.get("timestamp")
        date = e.get("upload_date")
        if not date and ts:
            import time
            date = time.strftime("%Y%m%d", time.gmtime(ts))
        entries.append({
            "id": e["id"],
            "title": e.get("title") or "",
            "duration": e.get("duration"),
            "views": e.get("view_count"),
            "date": date,
            "url": f"https://www.youtube.com/watch?v={e['id']}",
        })
    return {"title": data.get("title") or "", "channel": data.get("channel") or data.get("uploader") or "",
            "url": url, "entries": entries}


def select(entries: list[dict], sort: str = "listed", match: str | None = None, exclude: str | None = None,
           since: str | None = None, min_minutes: float | None = None, max_minutes: float | None = None,
           max_items: int | None = None) -> tuple[list[dict], list[dict]]:
    """Filter and order entries. Returns (kept, dropped), each dropped entry with a reason."""
    kept, dropped = [], []
    inc = re.compile(match, re.I) if match else None
    exc = re.compile(exclude, re.I) if exclude else None
    for e in entries:
        minutes = (e.get("duration") or 0) / 60
        reason = None
        if inc and not inc.search(e["title"]):
            reason = "title does not match the filter"
        elif exc and exc.search(e["title"]):
            reason = "title matches the exclude filter"
        elif since and e.get("date") and e["date"] < since.replace("-", ""):
            reason = f"published before {since}"
        elif min_minutes is not None and e.get("duration") and minutes < min_minutes:
            reason = f"shorter than {min_minutes:g} min"
        elif max_minutes is not None and e.get("duration") and minutes > max_minutes:
            reason = f"longer than {max_minutes:g} min"
        (dropped if reason else kept).append(dict(e, reason=reason) if reason else e)
    if sort == "popular":
        kept.sort(key=lambda e: e.get("views") or 0, reverse=True)
    elif sort == "newest":
        kept.sort(key=lambda e: e.get("date") or "", reverse=True)
    elif sort == "oldest":
        kept.sort(key=lambda e: e.get("date") or "99999999")
    if max_items is not None and len(kept) > max_items:
        dropped += [dict(e, reason=f"over the cap of {max_items}") for e in kept[max_items:]]
        kept = kept[:max_items]
    return kept, dropped


def _last_error(stderr: str) -> str:
    lines = [l for l in (stderr or "").splitlines() if l.strip()]
    errors = [l for l in lines if l.startswith("ERROR")]
    return "\n".join((errors or lines)[-3:])
