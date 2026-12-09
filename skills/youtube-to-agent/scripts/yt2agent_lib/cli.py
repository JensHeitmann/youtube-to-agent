"""Command line for yt2agent."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from . import __version__, corpus, env

EPILOG = """\
typical run:
  yt2agent doctor                                   is everything installed?
  yt2agent list https://www.youtube.com/@channel    what is on this channel?
  yt2agent fetch URL [URL ...] --out work/corpus    transcripts and metadata
  yt2agent frames S2 --corpus work/corpus           look at a visual tutorial
  yt2agent find "the phrase" --corpus work/corpus   where is this said?
  yt2agent scaffold agent my-agent --corpus work/corpus --out work/build
  yt2agent check work/build/my-agent --corpus work/corpus
  yt2agent install work/build/my-agent
"""


def _list_opts(p: argparse.ArgumentParser) -> None:
    p.add_argument("--tab", default="videos", choices=["videos", "shorts", "streams"],
                   help="which channel tab to read (default: videos)")
    p.add_argument("--sort", default="listed", choices=["listed", "newest", "oldest", "popular"],
                   help="order before the cap is applied (default: as YouTube lists them, newest first on a channel)")
    p.add_argument("--match", help="keep only titles matching this regular expression")
    p.add_argument("--exclude", help="drop titles matching this regular expression")
    p.add_argument("--since", help="keep videos published on or after this date (YYYY-MM-DD, approximate on channels)")
    p.add_argument("--min-minutes", type=float, help="drop videos shorter than this")
    p.add_argument("--max-minutes", type=float, help="drop videos longer than this")
    p.add_argument("--limit", type=int, default=500, help="how far down the listing to read (default: 500)")


def _opts(args) -> dict:
    return {k: getattr(args, k, None) for k in
            ("tab", "sort", "match", "exclude", "since", "min_minutes", "max_minutes", "limit")}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="yt2agent", description="Ingest YouTube videos into a corpus an agent can build a skill or agent from.",
        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"yt2agent {__version__}")
    sub = ap.add_subparsers(dest="cmd", metavar="command")

    p = sub.add_parser("setup", help="install yt-dlp, ffmpeg and Whisper into a private folder (no API key)")
    p.add_argument("--whisper", default="auto", choices=["auto", "mlx", "faster", "none"],
                   help="Whisper backend: mlx on Apple Silicon, faster-whisper elsewhere (default: auto)")
    p.add_argument("--with-earshot", action="store_true", help="also install Earshot, for analysing sound itself")
    p.add_argument("--bootstrap-uv", action="store_true", help="install uv first if it is missing")
    p.add_argument("--update", action="store_true", help="update yt-dlp and the other tools")

    p = sub.add_parser("doctor", help="check that everything needed is installed")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("list", help="list a channel, playlist or search without downloading")
    p.add_argument("url")
    p.add_argument("--max", type=int, dest="cap", help="show at most this many")
    p.add_argument("--json", action="store_true")
    _list_opts(p)

    p = sub.add_parser("fetch", help="fetch transcripts and metadata into a corpus folder")
    p.add_argument("inputs", nargs="+", help="video links or ids, playlist or channel links, or a text file of links")
    p.add_argument("--out", required=True, help="the corpus folder to create or add to")
    p.add_argument("--lang", help="caption language, for example en (default: the language the video is spoken "
                                  "in; a machine translation is flagged and cannot be quoted)")
    p.add_argument("--whisper", default="auto", choices=["auto", "always", "never"],
                   help="auto: only when there are no captions (default). always: skip captions. never: captions only")
    p.add_argument("--model", help="Whisper model override: a short name such as base or large-v3 with "
                                   "faster-whisper, a Hugging Face repo name (mlx-community/...) on Apple Silicon")
    p.add_argument("--max", type=int, dest="cap", help="cap on videos taken from each channel or playlist (default: 10)")
    p.add_argument("--playlist", action="store_true", help="when a video link carries a playlist, take the whole playlist")
    p.add_argument("--force", action="store_true", help="fetch again even if a transcript is already there")
    p.add_argument("--pause", type=float, default=2.0, help="seconds to wait between videos (default: 2)")
    _list_opts(p)

    p = sub.add_parser("frames", help="pull frames from one source: overview sheets and stills at chosen moments")
    p.add_argument("source", help="source key or video id, for example S2")
    p.add_argument("--corpus", required=True)
    p.add_argument("--at", action="append", help="timestamps to capture, for example 4:12,9:30 (repeatable)")
    p.add_argument("--cues", action="store_true", help="capture the moments the speaker points at the screen")
    p.add_argument("--overview", action="store_true", help="contact sheets of evenly spaced thumbnails")
    p.add_argument("--max-frames", type=int, default=24, help="cap on stills (default: 24)")
    p.add_argument("--sheets", type=int, help="number of overview sheets, 36 thumbnails each")
    p.add_argument("--height", type=int, default=720, help="video height to download (default: 720; use 1080 for small text)")
    p.add_argument("--keep-media", action="store_true", help="keep the downloaded video")

    p = sub.add_parser("find", help="find where a phrase is said, with source key and timestamp")
    p.add_argument("phrase")
    p.add_argument("--corpus", required=True)
    p.add_argument("--regex", action="store_true", help="treat the phrase as a regular expression")
    p.add_argument("--context", type=int, default=1, help="caption lines of context on each side (default: 1)")
    p.add_argument("--count", action="store_true", help="only count hits per source")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("phrases", help="phrases that recur across sources: a first look at what they agree on")
    p.add_argument("--corpus", required=True)
    p.add_argument("--min-sources", type=int, default=2)
    p.add_argument("--top", type=int, default=40)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("scaffold", help="start an agent or skill from the templates")
    p.add_argument("kind", choices=["agent", "skill"])
    p.add_argument("name", help="lowercase-with-hyphens, for example cold-email-auditor")
    p.add_argument("--corpus", required=True)
    p.add_argument("--out", required=True, help="folder to create the build in")
    p.add_argument("--title", help="display title (default: from the name)")
    p.add_argument("--core", help="the CORE.md to carry into the build (default: CORE.md beside the corpus folder)")

    p = sub.add_parser("check", help="verify a build: quotes, citations, copied passages, leftovers")
    p.add_argument("build", help="the agent or skill folder")
    p.add_argument("--corpus", required=True)
    p.add_argument("--draft", action="store_true",
                   help="before the cold test: do not fail on the example file's unfilled template text")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("install", help="install a finished build into Claude Code")
    p.add_argument("build", help="the agent or skill folder")
    p.add_argument("--scope", default="user", choices=["user", "project"],
                   help="user: every project (default). project: only the current folder")
    p.add_argument("--force", action="store_true", help="replace a build already installed under the same name")
    p.add_argument("--corpus", help="the corpus folder: run check first and refuse to install a build that fails")

    p = sub.add_parser("listen", help="describe what a stretch of audio sounds like (needs Earshot)")
    p.add_argument("source", help="source key or video id")
    p.add_argument("--corpus", required=True)
    p.add_argument("--at", default="0", help="start time (default: 0)")
    p.add_argument("--seconds", type=float, default=30, help="how long a stretch (default: 30)")
    p.add_argument("--mode", default="timeline", choices=["timeline", "describe", "measure"])
    return ap


def cmd_find(args) -> int:
    manifest = corpus.load(Path(args.corpus).expanduser())
    hits = corpus.find(Path(args.corpus).expanduser(), manifest, args.phrase, regex=args.regex, context=args.context)
    if args.json:
        print(json.dumps(hits, indent=2, ensure_ascii=False))
        return 0
    if args.count or not hits:
        counts: dict[str, int] = {}
        for h in hits:
            counts[h["key"]] = counts.get(h["key"], 0) + 1
        total = len(corpus.ready(manifest))
        print(f"{len(hits)} hit(s) in {len(counts)} of {total} sources"
              + (": " + ", ".join(f"{k} x{v}" for k, v in counts.items()) if counts else ""))
        return 0
    for h in hits:
        print(f"[{h['key']} {h['time']}] {h['text']}")
    print(f"\n{len(hits)} hit(s) in {len({h['key'] for h in hits})} source(s)")
    return 0


def cmd_phrases(args) -> int:
    root = Path(args.corpus).expanduser()
    rows = corpus.phrases(root, corpus.load(root), min_sources=args.min_sources, top=args.top)
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    if not rows:
        print("No phrase recurs across enough sources. That is normal for a small or varied corpus.")
        return 0
    print("| phrase | sources | times said |")
    print("|---|---|---|")
    for r in rows:
        print(f"| {r['phrase']} | {', '.join(r['sources'])} | {r['count']} |")
    print("\nA count shows emphasis, not truth. Confirm each one in context with: yt2agent find \"<phrase>\"")
    return 0


def cmd_listen(args) -> int:
    from .captions import parse_ts
    from .frames import classify_error

    earshot = env.find_tool("earshot")
    if not earshot:
        raise env.ToolError("Earshot is not installed. Run: yt2agent setup --with-earshot")
    root = Path(args.corpus).expanduser()
    src = corpus.get_source(corpus.load(root), args.source)
    folder = root / src["dir"] / "_media"
    folder.mkdir(parents=True, exist_ok=True)
    start = parse_ts(args.at)
    clip = folder / f"clip_{int(start)}_{int(args.seconds)}.wav"
    fetched = False
    try:
        audio = next((p for p in folder.glob("audio.*") if p.suffix not in (".part", ".ytdl")), None)
        if not audio:
            fetched = True
            r = env.run(env.ytdlp_base() + ["-f", "ba[ext=m4a]/ba/b", "-N", "8", "--no-playlist", "-o",
                                           str(folder / "audio.%(ext)s"), src["url"]], timeout=3600, env=env.tool_env())
            audio = next((p for p in folder.glob("audio.*") if p.suffix not in (".part", ".ytdl")), None)
            if r.returncode != 0 or not audio:
                status, hint = classify_error(r.stderr)
                raise env.ToolError(f"could not download the audio ({status}): {hint}")
        cut = env.run([env.need_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.2f}", "-t",
                       f"{args.seconds:.2f}", "-i", str(audio), "-ac", "2", "-ar", "48000", str(clip)],
                      timeout=600, env=env.tool_env())
        if cut.returncode != 0:
            raise env.ToolError("ffmpeg could not cut the clip:\n" + cut.stderr[-300:])
        return subprocess.call([earshot, args.mode, str(clip)], env=env.tool_env())
    finally:
        # Only what this call made goes. A video kept with `frames --keep-media` lives in
        # the same folder and stays.
        for path in [clip] + (list(folder.glob("audio.*")) if fetched else []):
            if path.exists():
                path.unlink()
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


DASH_ID = re.compile(r"^-[A-Za-z0-9_-]{10}$")
WATCH = "https://www.youtube.com/watch?v="


def _protect_ids(argv: list[str], ap: argparse.ArgumentParser) -> list[str]:
    """A video id can start with a dash (-pCf3DjsEBg), which would be read as an option.
    Such an id is turned into its link before the arguments are parsed."""
    options: set[str] = set()
    for action in ap._actions:
        if isinstance(action, argparse._SubParsersAction):
            for parser in action.choices.values():
                options.update(parser._option_string_actions)
    return [WATCH + a if DASH_ID.match(a) and a not in options else a for a in argv]


def _utf8_output() -> None:
    """Titles and transcripts come in every language. Where output goes to a pipe or a file,
    Windows writes it in an old code page that has no letters for most of them."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and (stream.encoding or "").lower().replace("-", "") != "utf8":
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _utf8_output()
    ap = build_parser()
    args = ap.parse_args(_protect_ids(list(sys.argv[1:] if argv is None else argv), ap))
    if getattr(args, "cmd", "") in ("frames", "listen") and args.source.startswith(WATCH):
        args.source = args.source[len(WATCH):]
    if not args.cmd:
        ap.print_help()
        return 0
    try:
        # What the user typed is read before anything is downloaded, so a slip costs a
        # second and one line, not a download and a traceback.
        for flag in ("match", "exclude"):
            if getattr(args, flag, None):
                try:
                    re.compile(getattr(args, flag))
                except re.error as exc:
                    raise env.ToolError(f"--{flag} is not a valid regular expression: {exc}")
        if args.cmd == "find" and args.regex:
            try:
                re.compile(args.phrase)
            except re.error as exc:
                raise env.ToolError(f"that is not a valid regular expression: {exc}")
        if args.cmd in ("frames", "listen"):
            from .captions import parse_ts
            raw = args.at if isinstance(args.at, list) else [args.at]
            for part in ",".join(str(r) for r in raw if r).split(","):
                if part.strip():
                    try:
                        parse_ts(part)
                    except ValueError:
                        raise env.ToolError(f"--at {part.strip()!r} is not a time. Write 4:12, 1:02:30 or 90.")
        if args.cmd == "setup":
            return env.setup(whisper=args.whisper, with_earshot=args.with_earshot, bootstrap_uv=args.bootstrap_uv,
                             update=args.update)
        if args.cmd == "doctor":
            return env.doctor(as_json=args.json)
        if args.cmd == "list":
            from . import fetch
            return fetch.print_list(args.url, args.json, args.cap, _opts(args))
        if args.cmd == "fetch":
            from . import fetch
            return fetch.run(args.inputs, args.out, lang=args.lang, whisper=args.whisper, model=args.model,
                             force=args.force, playlist=args.playlist, cap=args.cap, pause=args.pause,
                             list_opts=_opts(args))
        if args.cmd == "frames":
            from . import frames
            return frames.run(args.corpus, args.source, at=args.at, cues=args.cues, overview=args.overview,
                              max_frames=args.max_frames, height=args.height, keep_media=args.keep_media,
                              sheets=args.sheets)
        if args.cmd == "find":
            return cmd_find(args)
        if args.cmd == "phrases":
            return cmd_phrases(args)
        if args.cmd == "scaffold":
            from . import scaffold
            return scaffold.scaffold(args.kind, args.name, args.corpus, args.out, title=args.title, core=args.core)
        if args.cmd == "check":
            from . import verify
            return verify.print_report(verify.check_build(args.build, args.corpus, draft=args.draft),
                                       as_json=args.json)
        if args.cmd == "install":
            from . import scaffold
            return scaffold.install(args.build, scope=args.scope, force=args.force, corpus_dir=args.corpus)
        if args.cmd == "listen":
            return cmd_listen(args)
    except env.ToolError as exc:
        print(f"yt2agent {args.cmd}: {exc}", file=sys.stderr)
        return 1
    except KeyError as exc:
        print(f"yt2agent {args.cmd}: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 1
    except (ValueError, re.error) as exc:
        print(f"yt2agent {args.cmd}: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Rerun the same command to pick up where it left off.", file=sys.stderr)
        return 130
    return 0
