"""Frames for visual sources: what a transcript cannot carry.

A tutorial says "set this to about here" while the number sits on screen. Three ways
to look:

  overview   contact sheets of evenly spaced thumbnails: the whole video at a glance
  cues       full-size stills at the moments the speaker points at the screen
  at         full-size stills at timestamps you name

The video is downloaded once at modest resolution, used, and deleted.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from . import corpus, env
from .captions import fmt_ts, parse_ts
from .fetch import classify_error

CUES = [
    (re.compile(p, re.I), w) for p, w in [
        (r"\b(as )?you can see\b", 3), (r"\b(right|over|down|up) here\b", 3), (r"\blooks? like this\b", 3),
        (r"\bon (the|my|your) screen\b", 3), (r"\b(click|press|select|drag|scroll|hover|toggle|check|tick)\b", 2),
        (r"\bset (this|that|it|the \w+)( \w+){0,3} to\b", 3), (r"\b(type|enter|paste) (in|this|that)\b", 2),
        (r"\b(this|that) (setting|value|slider|button|panel|menu|tab|node|layer|field|box|option|icon)\b", 3),
        (r"\b(go|head|come) (to|into|over to|up to|down to)\b", 1), (r"\b(open|add|create|duplicate|rename) (a|an|the|this|new)\b", 1),
        (r"\b(here'?s|here is|this is) (what|how|the|my|an?)\b", 2), (r"\b(notice|look at|check out|take a look)\b", 3),
        (r"\b(before|after) (and|vs|versus)\b", 2), (r"\b(shortcut|hotkey|ctrl|control|command|cmd|shift|alt)\b", 2),
        (r"\b\d+(\.\d+)?\s?(px|pixels?|percent|%|degrees?|frames?|fps|ms|seconds?|samples?)\b", 2),
        (r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten) point \w+\b", 2),
        (r"\b(diagram|chart|graph|slide|example on|shown here|in this example)\b", 2),
    ]
]


def cue_times(segments: list[dict], max_frames: int, min_gap: float = 12.0) -> list[dict]:
    """Moments where the words point at something on screen, strongest first, spaced apart."""
    scored = []
    for seg in segments:
        score, why = 0, []
        for pattern, weight in CUES:
            m = pattern.search(seg["text"])
            if m:
                score += weight
                why.append(m.group(0).lower())
        if score >= 2:
            scored.append({"time": seg["start"] + min(1.5, max(0.0, (seg["end"] - seg["start"]) / 2)),
                           "score": score, "why": "cue: " + ", ".join(why[:3]), "text": seg["text"]})
    scored.sort(key=lambda c: c["score"], reverse=True)
    picked: list[dict] = []
    for cand in scored:
        if all(abs(cand["time"] - p["time"]) >= min_gap for p in picked):
            picked.append(cand)
        if len(picked) >= max_frames:
            break
    return sorted(picked, key=lambda c: c["time"])


def _name(n: int, seconds: float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    stamp = f"{h}h{m:02d}m{s:02d}s" if h else f"{m:02d}m{s:02d}s"
    return f"{n:03d}_{stamp}.jpg"


def _said_at(segments: list[dict], seconds: float) -> str:
    near = [s["text"] for s in segments if seconds - 6 <= s["start"] <= seconds + 6]
    return " ".join(near)[:220].replace("|", "/")


def _download_video(folder: Path, url: str, height: int) -> Path:
    media = folder / "_media"
    media.mkdir(parents=True, exist_ok=True)
    existing = [p for p in media.glob("video.*") if p.suffix not in (".part", ".ytdl")]
    asked = media / "asked-height"
    if existing:
        try:
            had = int(asked.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            had = 0
        if had >= height:
            return existing[0]
    # A file kept from a smaller request is replaced only once the larger one has arrived,
    # so a failed download never costs the copy that was already there.
    target = media / "_new" if existing else media
    if target != media:
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir()
    fmt = (f"bv*[height<={height}][ext=mp4]/bv*[height<={height}]/b[height<={height}]/bv*/b")
    cmd = env.ytdlp_base() + ["-f", fmt, "-N", "8", "--no-playlist", "-o", str(target / "video.%(ext)s"), url]
    try:
        try:
            r = env.run(cmd, timeout=3600, env=env.tool_env())
        except subprocess.TimeoutExpired:
            raise env.ToolError("The video download ran past an hour. Try --height 360.")
        found = [p for p in target.glob("video.*") if p.suffix not in (".part", ".ytdl")]
        if r.returncode != 0 or not found:
            status, hint = classify_error(r.stderr)
            raise env.ToolError(f"Could not download the video ({status}): {hint}")
        if target != media:
            for old in existing:
                old.unlink()
            found = [Path(shutil.move(str(p), str(media / p.name))) for p in found]
    finally:
        if target != media:
            shutil.rmtree(target, ignore_errors=True)
    asked.write_text(str(height), encoding="utf-8")
    return found[0]


def _video_height(ffmpeg: str, video: Path) -> int:
    """The height of the file we actually got, read from ffmpeg's own description of it."""
    try:
        r = env.run([ffmpeg, "-hide_banner", "-i", str(video)], timeout=60, env=env.tool_env())
    except (OSError, subprocess.TimeoutExpired):
        return 0
    m = re.search(r"Video:.*?\b(\d{3,5})x(\d{3,5})\b", r.stderr or "")
    return int(m.group(2)) if m else 0


def run(corpus_dir: str, ref: str, at: list[str] | None = None, cues: bool = False, overview: bool = False,
        max_frames: int = 24, height: int = 720, keep_media: bool = False, sheets: int | None = None) -> int:
    root = Path(corpus_dir).expanduser()
    manifest = corpus.load(root)
    src = corpus.get_source(manifest, ref)
    if src.get("status") != "ok":
        raise env.ToolError(f"{src['key']} has no transcript yet. Fetch it first.")
    ffmpeg = env.need_ffmpeg()
    folder = root / src["dir"]
    out = folder / "frames"
    out.mkdir(parents=True, exist_ok=True)
    segments = corpus.segments(root, src)
    duration = float(src.get("duration") or (segments[-1]["end"] if segments else 0))
    if not at and not cues and not overview:
        cues = overview = True

    print(f"Downloading {src['key']} at up to {height}p for frames ...", flush=True)
    video = _download_video(folder, src["url"], height)
    got = _video_height(ffmpeg, video)
    if got and got < height * 0.9:
        print(f"Note: this video only goes up to {got}p, so stills are {got}p, not {height}p.", flush=True)
    still_width = 1280 if height <= 720 else 1920 if height <= 1080 else 3840
    rows: list[dict] = []
    sheet_lines: list[str] = []
    try:
        if overview and duration > 0:
            count = sheets or (1 if duration <= 1200 else 2 if duration <= 3600 else 3)
            cells = 36 * count
            interval = max(2.0, duration / cells)
            for old in out.glob("overview-*.jpg"):
                old.unlink()
            # Each thumbnail carries its own time in the corner when this ffmpeg can draw text.
            stamp = ("drawtext=text='%{pts\\:hms}':x=4:y=h-th-4:fontsize=15:fontcolor=white:box=1:"
                     "boxcolor=black@0.65:boxborderw=3,")
            stamped = True
            for label in (stamp, ""):
                cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(video),
                       # round=up makes thumbnail n show the video at n times the interval, which is
                       # the time printed on it and listed in INDEX.md
                       "-vf", f"fps=1/{interval:.3f}:round=up,scale=320:-2,{label}tile=6x6", "-frames:v", str(count),
                       "-q:v", "4", str(out / "overview-%d.jpg")]
                r = env.run(cmd, timeout=3600, env=env.tool_env())
                made = sorted(out.glob("overview-*.jpg"))
                if r.returncode == 0 and made:
                    break
                stamped = False
            if r.returncode != 0 or not made:
                raise env.ToolError("ffmpeg could not build the overview sheet:\n" + (r.stderr or "")[-400:])
            for i, sheet in enumerate(made):
                first = i * 36 * interval
                rows_of_times = [" | ".join(fmt_ts(first + (row * 6 + col) * interval) for col in range(6)
                                            if first + (row * 6 + col) * interval <= duration)
                                 for row in range(6)]
                sheet_lines.append(
                    f"- `{sheet.name}`: 6 x 6 thumbnails in reading order, one every {interval:.0f} s"
                    + (", each with its time in the corner" if stamped else "") + ". Times by row: "
                    + "; ".join(f"row {n}: {t}" for n, t in enumerate(rows_of_times, 1) if t) + ".")

        wanted: list[dict] = []
        for raw in at or []:
            for part in str(raw).split(","):
                if part.strip():
                    t = parse_ts(part)
                    wanted.append({"time": t, "why": "requested", "text": _said_at(segments, t)})
        if cues:
            wanted += cue_times(segments, max_frames=max(0, max_frames - len(wanted)))
        wanted.sort(key=lambda w: w["time"])
        start_n = len([p for p in out.glob("[0-9][0-9][0-9]_*.jpg")])
        for i, w in enumerate(wanted, start_n + 1):
            t = min(max(0.0, w["time"]), max(0.0, duration - 0.5)) if duration else w["time"]
            name = _name(i, t)
            cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video),
                   "-frames:v", "1", "-q:v", "3", "-vf", f"scale='min({still_width},iw)':-2", str(out / name)]
            r = env.run(cmd, timeout=300, env=env.tool_env())
            if r.returncode == 0 and (out / name).exists():
                rows.append({"file": name, "time": t, "why": w["why"], "said": w.get("text") or _said_at(segments, t)})
    finally:
        if not keep_media:
            shutil.rmtree(folder / "_media", ignore_errors=True)

    index_path = out / "frames.json"
    previous = json.loads(corpus.read_file(index_path)) if index_path.exists() else {"stills": [], "sheets": []}
    stills = previous["stills"] + rows
    new_sheets = len(sheet_lines)
    sheet_lines = sheet_lines or previous.get("sheets", [])
    index_path.write_text(json.dumps({"stills": stills, "sheets": sheet_lines}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [f"# Frames for {src['key']}: {src.get('title', '')}", "",
             "What is on screen is evidence the transcript does not carry. When a number is both said and shown, the frame wins.", ""]
    if sheet_lines:
        lines += ["## Overview sheets", ""] + sheet_lines + [""]
    if stills:
        lines += ["## Stills", "", "| File | Time | Why | Being said |", "|---|---|---|---|"]
        for row in stills:
            lines.append(f"| `{row['file']}` | {fmt_ts(row['time'])} | {row['why']} | {row['said'][:220].replace('|', '/')} |")
    (out / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    kept = f" ({len(sheet_lines)} overview sheet(s) from an earlier run kept)" if sheet_lines and not new_sheets else ""
    if not rows and not new_sheets:
        why = ("the speaker never points at the screen in words, so --cues found no moments" if cues and not at
               else "ffmpeg could not read a frame at the times asked for")
        print(f"{src['key']}: no frames taken: {why}. Use --at with times from your notes, "
              f"or --overview for a sheet of the whole video.{kept}")
        return 1
    print(f"{src['key']}: {new_sheets} new overview sheet(s), {len(rows)} new still(s) in {out}{kept}")
    print(f"Read {out / 'INDEX.md'} first, then open the images.")
    return 0
