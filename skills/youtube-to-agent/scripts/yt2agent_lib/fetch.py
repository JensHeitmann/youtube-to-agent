"""Fetch sources into a corpus: metadata and a transcript per video.

Captions first, because they arrive in seconds. Local Whisper when a video has no
captions or YouTube rate-limits the caption download. Every run can be stopped and
resumed: a source that already has a transcript is skipped unless --force is given.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

from . import captions, corpus, env, sources

# The only metadata kept. yt-dlp's full info file also carries signed download URLs
# that embed the caller's IP address, so it is never written into the corpus.
SAFE_META = ("id", "title", "channel", "channel_id", "channel_url", "uploader", "upload_date", "duration",
             "view_count", "like_count", "comment_count", "description", "chapters", "tags", "categories",
             "language", "license", "webpage_url", "availability", "live_status", "was_live", "age_limit")
DEFAULT_CAP = 10


class RateLimited(Exception):
    pass


def classify_error(stderr: str) -> tuple[str, str]:
    """Map a yt-dlp failure to (status, what to do about it)."""
    text = (stderr or "").lower()
    if "429" in text or "too many requests" in text or "rate-limited" in text or "rate limited" in text:
        return "rate_limited", "YouTube is rate-limiting this network. Wait 15 to 30 minutes, then rerun the same command."
    if "sign in to confirm you" in text and "bot" in text:
        return "bot_check", ("YouTube asked for a sign-in. Set YT2AGENT_COOKIES_FROM_BROWSER=chrome (or firefox, safari) "
                             "and rerun, or wait and try from another network.")
    if "sign in to confirm your age" in text or "age-restricted" in text:
        return "age_restricted", "Age-restricted. Set YT2AGENT_COOKIES_FROM_BROWSER=chrome with a signed-in browser and rerun."
    if "private video" in text:
        return "private", "The video is private."
    if "members-only" in text or "join this channel" in text:
        return "members_only", "Members-only. Set YT2AGENT_COOKIES_FROM_BROWSER to a browser signed in to a member account."
    if "not available in your country" in text or "geo" in text and "restrict" in text:
        return "geo_blocked", "Blocked in this region."
    if "video unavailable" in text or "has been removed" in text or "account associated" in text:
        return "unavailable", "The video is gone or unavailable."
    if "premieres in" in text or "live event will begin" in text:
        return "not_yet_live", "The video has not aired yet."
    if "unable to download" in text and ("timed out" in text or "connection" in text or "resolve" in text):
        return "network", "Network problem. Check the connection and rerun."
    return "failed", sources._last_error(stderr)[:300] or "yt-dlp failed without an error message."


def _say(msg: str) -> None:
    print(msg, flush=True)


def _ytdlp(args: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    try:
        return env.run(env.ytdlp_base() + args, timeout=timeout, env=env.tool_env())
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 124, "", "ERROR: timed out")


# The languages Whisper can be told to expect. Anything else is left for it to detect.
WHISPER_LANGS = set("""en zh de es ru ko fr ja pt tr pl ca nl ar sv it id hi fi vi he uk el ms cs ro da hu ta no th
ur hr bg lt la mi ml cy sk te fa lv bn sr az sl kn et mk br eu is hy ne mn bs kk sq sw gl mr pa si km sn yo so af
oc ka be tg sd gu am yi lo uz fo ht ps tk nn mt sa lb my bo tl mg as tt haw ln ha ba jw su yue""".split())


def _spoken(info: dict) -> str:
    """The language the video is spoken in. Empty when nothing says.

    YouTube writes an automatic track, keyed <language>-orig, for each audio track. A video
    it dubbed has one per dub (ar-orig, bn-orig, ... en-orig). The video's language, which
    yt-dlp reads from the audio track YouTube marks original, says which one is the speaker."""
    origs = _origs(info)
    stated = (info.get("language") or "").lower()
    if not stated:
        return origs[0] if len(origs) == 1 else ""
    # en-US is spoken as en-orig, pt as pt-BR-orig: the same language, written two ways.
    base = stated.split("-")[0]
    for match in ([o for o in origs if o == stated], [o for o in origs if o.split("-")[0] == base]):
        if len(match) == 1:
            return match[0]
    return stated


def _origs(info: dict) -> list[str]:
    return [k[:-len("-orig")].lower() for k in (info.get("automatic_captions") or {}) if k.endswith("-orig")]


def _whisper_lang(spoken: str, asked: str | None) -> str:
    """Whisper writes down what is said, so it is told the language spoken, never the
    caption language asked for. An unknown code is left out and Whisper listens for it."""
    code = (spoken or asked or "").split("-")[0]
    code = {"iw": "he", "in": "id", "fil": "tl"}.get(code, code)
    return code if code in WHISPER_LANGS else ""


def _pick_caption(tmp: Path, vid: str, lang: str, info: dict) -> tuple[Path | None, str]:
    base = lang.split("-")[0]
    # The automatic track of a dub is not what the speaker said. With several and no known
    # original, any of them may be a dub.
    spoken = _spoken(info)
    dub = spoken.split("-")[0] != base if spoken else len(_origs(info)) > 1
    # Track keys can be mixed case (zh-Hans); file names are matched without case.
    on_disk = {p.name.lower(): p for p in tmp.iterdir() if p.is_file() and p.stat().st_size > 0}

    def file_for(key: str) -> Path | None:
        for ext in ("json3", "vtt", "srv3", "ttml"):
            p = on_disk.get(f"{vid}.{key}.{ext}".lower())
            if p:
                return p
        return None

    for key in _written_tracks(info, lang):
        if file_for(key):
            return file_for(key), "captions-manual"
    for key in dict.fromkeys((f"{lang}-orig", f"{base}-orig")):
        if file_for(key):
            return file_for(key), "captions-auto-translated" if dub else "captions-auto"
    for key in dict.fromkeys((lang, base)):
        if file_for(key):
            return file_for(key), "captions-auto-translated" if dub or not _native(info, key) else "captions-auto"
    return None, ""


def _native(info: dict, key: str) -> bool:
    """Whether a plain automatic track is the speech itself: none of its links asks YouTube
    to translate (tlang=). True for a language YouTube cannot translate, such as Cantonese.
    On a dubbed video a plain key mixes the speech with translations of every dub."""
    tracks = {k.lower(): v for k, v in (info.get("automatic_captions") or {}).items()}
    return not any("tlang=" in str(f.get("url") or "") for f in tracks.get(key.lower()) or [])


def _auto_track(info: dict, lang: str, translation: bool) -> list[str]:
    """The one automatic track to fetch: the speech in that language, else, when a language
    was asked for, YouTube's machine translation into it. Returned as YouTube keys it."""
    base = lang.split("-")[0]
    keys = {k.lower(): k for k in (info.get("automatic_captions") or {})}
    for key in (f"{lang}-orig", f"{base}-orig"):
        if key in keys:
            return [keys[key]]
    for key in (lang, base):
        if key in keys and (translation or _native(info, key)):
            return [keys[key]]
    return []


def _written_tracks(info: dict, lang: str) -> list[str]:
    """Caption tracks the creator wrote in this language, the exact one first, then the
    plain language, then regional ones such as en-GB."""
    base = lang.split("-")[0]
    keys = [k for k in (info.get("subtitles") or {})
            if k.lower() in (lang, base) or k.lower().startswith(base + "-")]
    return sorted(keys, key=lambda k: (k.lower() != lang, k.lower() != base, k))


def _details(tmp: Path, url: str) -> subprocess.CompletedProcess:
    return _ytdlp(["--skip-download", "--no-playlist", "--write-info-json", "-o", str(tmp / "%(id)s.%(ext)s"), url])


def _download_captions(tmp: Path, info_path: Path, keys: list[str]) -> subprocess.CompletedProcess:
    """Fetch the named tracks using the details already saved, so YouTube is not asked about
    the video a second time. A track that fails is a warning: the others still arrive."""
    return _ytdlp(["--load-info-json", str(info_path), "--skip-download", "--ignore-errors", "--write-subs",
                   "--write-auto-subs", "--sub-langs", ",".join(keys), "--sub-format", "json3/vtt/best",
                   "--sleep-subtitles", "2", "-o", str(tmp / "%(id)s.%(ext)s")])


def _whisper(tmp: Path, url: str, meta: dict, lang: str, model: str | None) -> tuple[list[dict], str]:
    cfg = env.load_config()
    backend = cfg.get("whisper_backend")
    if backend == "none":
        raise env.ToolError("no captions, and Whisper was switched off at setup. Switch it on with: "
                            "yt2agent setup --whisper faster (or --whisper mlx on Apple Silicon)")
    if backend not in ("mlx", "faster") or not env.venv_python().exists():
        raise env.ToolError("no captions, and Whisper is not set up. Run: yt2agent setup")
    model = env.model_for(backend, model or cfg.get("whisper_model"))
    r = _ytdlp(["-f", "ba[ext=m4a]/ba/b", "-N", "8", "--no-playlist", "-o", str(tmp / "audio.%(ext)s"), url],
               timeout=3600)
    audio = next((p for p in tmp.glob("audio.*") if p.suffix not in (".part", ".ytdl")), None)
    if r.returncode != 0 or not audio:
        status, hint = classify_error(r.stderr)
        if status == "rate_limited":
            raise RateLimited(hint)
        raise env.ToolError(f"could not download the audio ({status}): {hint}")
    out = tmp / "whisper.json"
    runner = Path(__file__).with_name("whisper_run.py")
    cmd = [str(env.venv_python()), str(runner), str(audio), str(out), "--backend", backend, "--model", model,
           "--ffmpeg", env.need_ffmpeg()]
    if lang:
        cmd += ["--language", lang]
    budget = int((meta.get("duration") or 1800) * 3 + 1200)
    try:
        w = env.run(cmd, timeout=budget, env=env.tool_env())
    except subprocess.TimeoutExpired:
        raise env.ToolError(f"Whisper ran past its {budget // 60} minute budget. Try a smaller model with --model.")
    if w.returncode != 0 or not out.exists():
        tail = "\n".join((w.stderr or "").strip().splitlines()[-4:])
        raise env.ToolError(f"Whisper failed:\n{tail}")
    data = json.loads(out.read_text(encoding="utf-8"))
    return data.get("segments", []), f"whisper:{backend}:{model.rsplit('/', 1)[-1]}"


def fetch_video(corpus_dir: Path, manifest: dict, vid: str, url: str, lang: str | None = None,
                whisper: str = "auto", model: str | None = None, force: bool = False) -> dict:
    """lang=None reads the video in the language it is spoken in. A language passed in asks
    for captions in that language, and a machine translation is flagged as one."""
    if not sources.VIDEO_ID.match(vid or ""):
        raise env.ToolError(f"{vid!r} is not a YouTube video id")
    key = corpus.key_for(manifest, vid)
    rel = f"sources/{key}-{vid}"
    folder = corpus_dir / rel
    entry = {"key": key, "id": vid, "url": url, "dir": rel, "status": "pending", "flags": []}
    previous = next((s for s in manifest["sources"] if s["id"] == vid), None)
    if previous and previous.get("status") == "ok" and (folder / "transcript.json").exists() and not force:
        previous["_cached"] = True
        return previous

    tmp = folder / "_tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    try:
        # The video's details come first: they say which language it is spoken in and which
        # caption tracks exist. Then only the tracks needed are fetched. Asking for every
        # automatic track instead costs one download per dub, often twenty or more, and
        # YouTube rate-limits caption downloads.
        r = _details(tmp, url)
        info_path = tmp / f"{vid}.info.json"
        if not info_path.exists():
            found = list(tmp.glob("*.info.json"))
            info_path = found[0] if found else info_path
        if not info_path.exists():
            status, hint = classify_error(r.stderr)
            if status == "rate_limited":
                raise RateLimited(hint)
            entry.update(status=status, error=hint)
            return entry
        info = json.loads(info_path.read_text(encoding="utf-8"))
        meta = {k: info[k] for k in SAFE_META if info.get(k) is not None}
        if isinstance(meta.get("description"), str):
            meta["description"] = meta["description"][:6000]
        meta["key"] = key
        entry.update(title=meta.get("title", ""), channel=meta.get("channel") or meta.get("uploader") or "",
                     upload_date=meta.get("upload_date", ""), duration=meta.get("duration") or 0,
                     url=meta.get("webpage_url") or url, license=meta.get("license") or "")

        segments: list[dict] = []
        source = ""
        captions_limited = False
        spoken = _spoken(info)
        want = (lang or spoken or "en").lower()
        if not lang and not spoken:
            # Nothing says what language this is. If a person wrote captions in exactly one
            # language, that is the one to read.
            only = {k.lower().split("-")[0] for k in (info.get("subtitles") or {}) if k != "live_chat"}
            if len(only) == 1:
                want = only.pop()
        # A dubbed video that does not say which track is the original: any automatic track
        # could be a dub, so none is taken. Whisper hears the language for itself.
        unsure = not lang and not spoken and len(_origs(info)) > 1
        keys: list[str] = []
        if whisper != "always":
            # A track the creator wrote beats an automatic one, which comes too in case the
            # written one is empty. Written first, so a rate limit on the second costs nothing.
            keys = _written_tracks(info, want)[:1] + ([] if unsure else _auto_track(info, want, bool(lang)))
            if keys:
                got = _download_captions(tmp, info_path, keys)
                captions_limited = classify_error(got.stderr)[0] == "rate_limited"
            path, source = _pick_caption(tmp, vid, want, info)
            captions_limited = captions_limited and not path
            if path:
                try:
                    segments = captions.parse_caption_file(str(path))
                except (ValueError, KeyError):
                    segments = []
        info_path.unlink()   # it carries signed links with this machine's address in them

        if not segments:
            if whisper == "never":
                entry.update(status="rate_limited" if captions_limited else "no_captions",
                             error="captions were rate-limited; rerun later" if captions_limited
                             else "dubbed, and YouTube does not say which language is the original: rerun with "
                                  "--lang <code> or without --whisper never" if unsure
                             else "no captions and Whisper is off (--whisper never)")
                if captions_limited:
                    raise RateLimited(entry["error"])
                return entry
            why = ("YouTube rate-limited the caption download" if captions_limited
                   else "YouTube does not say which of its dubbed tracks is the original" if unsure
                   else "the caption track came back empty" if keys
                   else "Whisper was requested" if whisper == "always"
                   else "it has no captions in the language it is spoken in"
                   if info.get("automatic_captions") or info.get("subtitles") else "this video has no captions")
            minutes = (meta.get("duration") or 0) / 60
            _say(f"      {key}: {why}, so transcribing {minutes:.0f} min of audio locally with Whisper ...")
            try:
                segments, source = _whisper(tmp, url, meta, _whisper_lang(spoken, lang), model)
            except env.ToolError as exc:
                entry.update(status="no_transcript", error=str(exc))
                return entry
            if captions_limited:
                entry["flags"].append("captions were rate-limited; transcribed locally")

        words = captions.word_count(segments)
        if not words:
            entry.update(status="no_transcript", error="no speech found in this video")
            return entry
        minutes = (meta.get("duration") or 0) / 60
        if minutes >= 2 and words / minutes < 40:
            entry["flags"].append(f"little speech ({words / minutes:.0f} words/min): may be music or a silent screen recording")
        if source == "captions-auto-translated":
            entry["flags"].append(f"machine-translated from {spoken}: do not quote word for word")
        if meta.get("was_live") or meta.get("live_status") == "was_live":
            entry["flags"].append("recorded livestream")

        (folder / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (folder / "transcript.json").write_text(json.dumps(
            {"key": key, "id": vid, "source": source,
             "language": (want if source.startswith("captions") else spoken) or "unknown", "words": words,
             "segments": segments}, ensure_ascii=False) + "\n", encoding="utf-8")
        (folder / "transcript.md").write_text(captions.render_markdown(meta, segments, key, source), encoding="utf-8")
        entry.update(status="ok", words=words, transcript_source=source)
        entry.pop("error", None)
        return entry
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def resolve(inputs: list[str], playlist: bool, cap: int | None, list_opts: dict) -> tuple[list[dict], list[dict], list[str]]:
    """Turn what the user passed into a flat list of videos, plus what was left out and notes to print."""
    videos: list[dict] = []
    excluded: list[dict] = []
    notes: list[str] = []
    seen: set[str] = set()

    def add(vid: str, url: str, title: str = ""):
        if vid not in seen:
            seen.add(vid)
            videos.append({"id": vid, "url": url, "title": title})

    queue = list(inputs)
    while queue:
        item = queue.pop(0)
        c = sources.classify(item)
        if c["kind"] == "file":
            queue = sources.read_link_file(c["url"]) + queue
        elif c["kind"] == "video" and not (playlist and c.get("playlist")):
            add(c["id"], c["url"])
            if c.get("playlist"):
                notes.append(f"{c['id']} is also part of a playlist. Only the video was taken; pass --playlist for the whole list.")
        elif c["kind"] in ("playlist", "channel", "search") or (c["kind"] == "video" and c.get("playlist")):
            url = c["url"]
            if c["kind"] == "video":
                url = f"https://www.youtube.com/playlist?list={c['playlist']}"
            elif c["kind"] == "channel":
                url = sources.channel_tab_url(url, list_opts.get("tab") or "videos")
            listing = sources.list_entries(url, limit=list_opts.get("limit") or 500)
            limit = cap if cap is not None else DEFAULT_CAP
            kept, dropped = sources.select(
                listing["entries"], sort=list_opts.get("sort") or "listed", match=list_opts.get("match"),
                exclude=list_opts.get("exclude"), since=list_opts.get("since"),
                min_minutes=list_opts.get("min_minutes"), max_minutes=list_opts.get("max_minutes"), max_items=limit)
            for e in kept:
                add(e["id"], f"https://www.youtube.com/watch?v={e['id']}", e["title"])
            excluded += [{"id": e["id"], "title": e["title"], "url": f"https://www.youtube.com/watch?v={e['id']}",
                          "reason": e["reason"]} for e in dropped]
            if dropped:
                notes.append(f"{listing['title'] or url}: took {len(kept)} of {len(listing['entries'])} videos "
                             f"(cap {limit}). The rest are listed under 'Left out' in SOURCE-MAP.md.")
        else:
            raise env.ToolError(f"Not a YouTube link, video id or link file: {item}")
    return videos, excluded, notes


def run(inputs: list[str], out: str, lang: str | None = None, whisper: str = "auto", model: str | None = None,
        force: bool = False, playlist: bool = False, cap: int | None = None, pause: float = 2.0,
        list_opts: dict | None = None) -> int:
    corpus_dir = Path(out).expanduser()
    manifest = corpus.load(corpus_dir)
    videos, excluded, notes = resolve(inputs, playlist, cap, list_opts or {})
    if not videos:
        raise env.ToolError("Nothing to fetch: the inputs resolved to zero videos.")
    for item in inputs:
        if item not in manifest["inputs"]:
            manifest["inputs"].append(item)
    known = {s["id"] for s in manifest["sources"]} | {v["id"] for v in videos}
    have = {e["id"] for e in manifest["excluded"]}
    manifest["excluded"] = [e for e in manifest["excluded"] if e["id"] not in known] + [
        e for e in excluded if e["id"] not in known and e["id"] not in have]

    _say(f"Fetching {len(videos)} video{'s' if len(videos) != 1 else ''} into {corpus_dir}")
    stopped = ""
    fetched = 0
    kept_old: list[str] = []
    for n, video in enumerate(videos, 1):
        label = f"[{n}/{len(videos)}]"
        attempt = 0
        while True:
            try:
                entry = fetch_video(corpus_dir, manifest, video["id"], video["url"], lang=lang, whisper=whisper,
                                    model=model, force=force)
                break
            except RateLimited as exc:
                attempt += 1
                if attempt > 2:
                    stopped = str(exc)
                    entry = {"key": corpus.key_for(manifest, video["id"]), "id": video["id"], "url": video["url"],
                             "title": video.get("title", ""), "dir": "", "status": "rate_limited", "error": str(exc),
                             "flags": []}
                    break
                wait = 30 * attempt * attempt
                _say(f"      rate limited by YouTube; waiting {wait} s before retry {attempt} of 2 ...")
                time.sleep(wait)
        cached = entry.pop("_cached", False)
        before = next((s for s in manifest["sources"] if s["id"] == entry["id"]), None)
        title = (entry.get("title") or (before or {}).get("title") or entry["id"])[:70]
        if entry["status"] != "ok" and before and before.get("status") == "ok":
            # A refresh that fails must not cost the transcript that is already there.
            _say(f"  {label} {entry['key']}  {title}  refresh FAILED ({entry['status']}): kept the transcript "
                 "already there")
            kept_old.append(entry["key"])
        else:
            manifest["sources"] = [s for s in manifest["sources"] if s["id"] != entry["id"]] + [entry]
            manifest["sources"].sort(key=lambda s: int(s["key"][1:]))
            corpus.save(corpus_dir, manifest)
            if entry["status"] == "ok":
                tag = "already fetched" if cached else entry["transcript_source"]
                _say(f"  {label} {entry['key']}  {title}  ({tag}, {entry['words']:,} words)")
                fetched += 0 if cached else 1
            else:
                _say(f"  {label} {entry['key']}  {title}  FAILED: {entry['status']}: {entry.get('error', '')}")
        if stopped:
            # The ones never reached stay on the map, so nothing drops out of sight.
            for later in videos[n:]:
                if not any(s["id"] == later["id"] for s in manifest["sources"]):
                    manifest["sources"].append({
                        "key": corpus.key_for(manifest, later["id"]), "id": later["id"], "url": later["url"],
                        "title": later.get("title", ""), "dir": "", "status": "not_tried",
                        "error": "the run stopped before this one", "flags": []})
            break
        if not cached and n < len(videos):
            time.sleep(pause)

    corpus.mark_duplicates(corpus_dir, manifest)
    corpus.save(corpus_dir, manifest)
    ok = corpus.ready(manifest)
    failed = [s for s in manifest["sources"] if s.get("status") != "ok"]
    words = sum(s.get("words") or 0 for s in ok)
    hours = sum(s.get("duration") or 0 for s in ok) / 3600
    _say("")
    _say(f"Corpus: {len(ok)} sources ready, {hours:.1f} hours, {words:,} words. Map: {corpus_dir / 'SOURCE-MAP.md'}")
    for note in notes:
        _say(f"Note: {note}")
    flagged = 0
    for s in ok:
        for flag in s.get("flags") or []:
            _say(f"Check {s['key']}: {flag}")
            flagged += 1
    if ok and not flagged:
        _say("Checks: nothing flagged (no low-speech, translated or repeated sources).")
    if failed:
        _say(f"{len(failed)} not fetched: " + ", ".join(f"{s['key']} ({s['status']})" for s in failed))
    if kept_old:
        _say(f"{len(kept_old)} not refreshed, earlier transcript kept: " + ", ".join(kept_old))
    if stopped:
        _say(f"\nStopped early: {stopped}\nResume with the same command; finished sources are skipped.")
        return 3
    return 0 if not failed and not kept_old else 2


def print_list(url: str, as_json: bool, cap: int | None, list_opts: dict) -> int:
    c = sources.classify(url)
    target = c["url"]
    if c["kind"] == "channel":
        target = sources.channel_tab_url(target, list_opts.get("tab") or "videos")
    elif c["kind"] == "video" and c.get("playlist"):
        target = f"https://www.youtube.com/playlist?list={c['playlist']}"
    elif c["kind"] not in ("playlist", "search"):
        raise env.ToolError("list takes a channel, a playlist or a search (ytsearch20:your words).")
    listing = sources.list_entries(target, limit=list_opts.get("limit") or 500)
    kept, dropped = sources.select(
        listing["entries"], sort=list_opts.get("sort") or "listed", match=list_opts.get("match"),
        exclude=list_opts.get("exclude"), since=list_opts.get("since"), min_minutes=list_opts.get("min_minutes"),
        max_minutes=list_opts.get("max_minutes"), max_items=cap)
    if as_json:
        print(json.dumps({"title": listing["title"], "channel": listing["channel"], "url": target,
                          "total": len(listing["entries"]), "entries": kept}, indent=2, ensure_ascii=False))
        return 0
    minutes = sum(e.get("duration") or 0 for e in kept) / 60
    print(f"{listing['title'] or target}: showing {len(kept)} of {len(listing['entries'])} videos, {minutes:.0f} min in total\n")
    print("| # | id | length | views | published | title |")
    print("|---|---|---|---|---|---|")
    for i, e in enumerate(kept, 1):
        date = e.get("date") or ""
        date = f"{date[:4]}-{date[4:6]}-{date[6:8]}" if len(date) == 8 else "?"
        views = f"{e['views']:,}" if isinstance(e.get("views"), int) else "?"
        length = captions.fmt_ts(e["duration"]) if e.get("duration") else "?"
        print(f"| {i} | {e['id']} | {length} | {views} | {date} | {e['title'].replace('|', '/')} |")
    print("\nDates in a listing are approximate; the exact date is read when a video is fetched. "
          "Fetch the ones you want by id: yt2agent fetch <id> <id> ... --out <folder>")
    return 0
