"""The corpus folder: the manifest, the source map, search and overlap checks.

    <corpus>/
      corpus.json          the manifest (one entry per source, keyed S1, S2, ...)
      SOURCE-MAP.md        the same thing for people: every source, its length and where the text came from
      sources/S1-<id>/     meta.json, transcript.json, transcript.md, frames/
"""
from __future__ import annotations

import json
import locale
import re
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from . import __version__
from .captions import fmt_ts, paragraphs

WORD = re.compile(r"(?:[^\W_]|')+")   # letters and digits in any script, plus the apostrophe
NO_SPACES = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")   # scripts written without spaces
STOP = set("""a an and are as at be been but by can could did do does for from had has have he her his how i if in
into is it its just like me my no not of on or our she so some than that the their them then there these they this
to too up us was we were what when which who will with would you your yeah okay ok going gonna really very also
because about all one out get got right now here kind sort thing things actually basically literally um uh know
think want make see say said way lot little bit much more i'm im it's its that's thats you're youre we're were
they're don't dont won't wont can't cant didn't didnt doesn't doesnt isn't isnt i'll ill you'll youll we'll i've
ive you've youve let's lets there's theres here's heres what's whats go goes went come comes came take takes
took put give gives look looks looking talk talking mean means guys guy stuff well just even still maybe
probably always never every any each both again back down over off through before after while where why
pretty quite""".split())


def _tokens(text: str) -> list[str]:
    if text.isascii():
        return WORD.findall(text)
    # Outside ASCII a letter can carry marks that are characters of their own (the vowel
    # signs of Hindi, a combining accent). Dropping them would turn different words into
    # the same one, so they stay part of the word.
    out: list[str] = []
    run: list[str] = []
    for ch in unicodedata.normalize("NFC", text):
        if ch.isalnum() or ch == "'" or unicodedata.category(ch)[0] == "M":
            run.append(ch)
        elif run:
            out.append("".join(run))
            run = []
    if run:
        out.append("".join(run))
    return out


def norm_words(text: str) -> list[str]:
    """Words for matching: lower case, punctuation gone. Chinese, Japanese and Korean text
    has no spaces, so there each character counts as a word, while a Latin word written
    in the middle of it (使用Python编程) stays one word."""
    out: list[str] = []
    for token in _tokens(text.lower().replace("’", "'")):
        if not NO_SPACES.search(token):
            out.append(token)
            continue
        run = ""
        for ch in token:
            if NO_SPACES.match(ch):
                if run.strip("'"):
                    out.append(run)
                run = ""
                out.append(ch)
            else:
                run += ch
        if run.strip("'"):
            out.append(run)
    return out


def read_file(path) -> str:
    """A corpus file as text. Corpus files are UTF-8, but on Windows version 1.0.0 wrote them
    in the system's code page, and a corpus made then still reads."""
    data = Path(path).read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode(locale.getpreferredencoding(False), errors="replace")


def load(corpus_dir) -> dict:
    path = Path(corpus_dir) / "corpus.json"
    if path.exists():
        return json.loads(read_file(path))
    return {"version": 1, "tool_version": __version__, "created": time.strftime("%Y-%m-%d"),
            "inputs": [], "sources": [], "excluded": []}


def save(corpus_dir, manifest: dict) -> None:
    root = Path(corpus_dir)
    root.mkdir(parents=True, exist_ok=True)
    manifest["tool_version"] = __version__
    manifest["updated"] = time.strftime("%Y-%m-%d")
    (root / "corpus.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (root / "SOURCE-MAP.md").write_text(source_map(manifest), encoding="utf-8")


def key_for(manifest: dict, video_id: str) -> str:
    for src in manifest["sources"]:
        if src["id"] == video_id:
            return src["key"]
    used = [int(s["key"][1:]) for s in manifest["sources"]]
    return f"S{max(used, default=0) + 1}"


def get_source(manifest: dict, ref: str) -> dict:
    for src in manifest["sources"]:
        if ref in (src["key"], src["id"]) or ref.upper() == src["key"]:
            return src
    raise KeyError(f"no source {ref!r} in this corpus (keys: {', '.join(s['key'] for s in manifest['sources'])})")


def segments(corpus_dir, src: dict) -> list[dict]:
    path = Path(corpus_dir) / src["dir"] / "transcript.json"
    if not path.exists():
        return []
    return json.loads(read_file(path)).get("segments", [])


def ready(manifest: dict) -> list[dict]:
    return [s for s in manifest["sources"] if s.get("status") == "ok"]


def licence_label(src: dict) -> str:
    """Short form of what YouTube reports. Most videos carry the standard licence, which says nothing."""
    text = (src.get("license") or "").strip()
    if not text:
        return "standard"
    return "CC BY" if "creative commons" in text.lower() else text.replace("|", "/")


def source_map(manifest: dict) -> str:
    srcs = manifest["sources"]
    ok = ready(manifest)
    hours = sum(s.get("duration") or 0 for s in ok) / 3600
    words = sum(s.get("words") or 0 for s in ok)
    kinds = Counter(s.get("transcript_source", "?").split(":")[0] for s in ok)
    lines = [
        "# Source map",
        "",
        "Generated by `yt2agent fetch`. Do not edit: rerun fetch to refresh it.",
        "",
        f"- Sources ready: {len(ok)} of {len(srcs)}",
        f"- Total length: {hours:.1f} hours, {words:,} words",
        f"- Transcripts from: {', '.join(f'{k} ({v})' for k, v in kinds.most_common()) or 'none yet'}",
        f"- Refresh: `yt2agent fetch {' '.join(s['id'] for s in srcs)} --out <this folder> --force`",
        "",
        "| Key | Title | Channel | Published | Length | Words | Transcript | Licence | Notes |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in srcs:
        date = s.get("upload_date") or ""
        date = f"{date[:4]}-{date[4:6]}-{date[6:8]}" if len(date) == 8 else ""
        notes = "; ".join(s.get("flags") or [])
        if s.get("status") != "ok":
            notes = (s.get("status", "") + (": " + s.get("error", "") if s.get("error") else "")) + (
                "; " + notes if notes else "")
        title = (s.get("title") or s["id"]).replace("|", "/")
        lines.append(
            f"| {s['key']} | [{title}]({s.get('url', '')}) | {(s.get('channel') or '').replace('|', '/')} | {date} | "
            f"{fmt_ts(s.get('duration') or 0)} | {s.get('words') or 0:,} | {s.get('transcript_source', '')} | "
            f"{licence_label(s)} | {notes} |")
    excluded = manifest.get("excluded") or []
    if excluded:
        lines += ["", "## Left out", "", "| Video | Why |", "|---|---|"]
        for e in excluded:
            lines.append(f"| [{(e.get('title') or e['id']).replace('|', '/')}]({e.get('url', '')}) | {e.get('reason', '')} |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- search


def find(corpus_dir, manifest: dict, phrase: str, regex: bool = False, context: int = 0) -> list[dict]:
    """Every place a phrase is said, with its source key and timestamp.
    Matching ignores case and punctuation and can span caption lines."""
    hits = []
    pattern = re.compile(phrase, re.I) if regex else None
    target = norm_words(phrase)
    for src in ready(manifest):
        segs = segments(corpus_dir, src)
        if pattern:
            for i, seg in enumerate(segs):
                if pattern.search(seg["text"]):
                    hits.append(_hit(src, segs, i, context))
            continue
        if not target:
            continue
        words, owner = [], []
        for i, seg in enumerate(segs):
            for w in norm_words(seg["text"]):
                words.append(w)
                owner.append(i)
        n = len(target)
        j = 0
        while j <= len(words) - n:
            if words[j:j + n] == target:
                hits.append(_hit(src, segs, owner[j], context))
                j += n
            else:
                j += 1
    # Rolling auto-captions repeat a line a second or two later. Count one saying once.
    out: list[dict] = []
    for hit in hits:
        if out and out[-1]["key"] == hit["key"] and 0 <= hit["start"] - out[-1]["start"] < 4:
            continue
        out.append(hit)
    return out


def _hit(src: dict, segs: list[dict], i: int, context: int) -> dict:
    lo, hi = max(0, i - context), min(len(segs), i + context + 1)
    return {"key": src["key"], "id": src["id"], "start": segs[i]["start"], "time": fmt_ts(segs[i]["start"]),
            "text": " ".join(s["text"] for s in segs[lo:hi]),
            "url": f"https://youtu.be/{src['id']}?t={int(segs[i]['start'])}"}


def phrases(corpus_dir, manifest: dict, min_sources: int = 2, top: int = 40) -> list[dict]:
    """Phrases of three to six words that recur across sources: a first, cheap look at
    what the sources keep saying. A count is evidence of emphasis, not of truth."""
    per_source: dict[str, Counter] = {}
    for src in ready(manifest):
        words = []
        for seg in segments(corpus_dir, src):
            words += norm_words(seg["text"])
        grams: Counter = Counter()
        for n in (3, 4, 5, 6):
            for i in range(len(words) - n + 1):
                gram = words[i:i + n]
                if gram[0] in STOP or gram[-1] in STOP:
                    continue
                if sum(1 for w in gram if w not in STOP) < max(2, n - 2):
                    continue
                grams[" ".join(gram)] += 1
        per_source[src["key"]] = grams
    spread: dict[str, list[str]] = defaultdict(list)
    total: Counter = Counter()
    for key, grams in per_source.items():
        for gram, count in grams.items():
            spread[gram].append(key)
            total[gram] += count
    need = min(min_sources, max(1, len(per_source)))
    rows = [{"phrase": g, "sources": sorted(ks, key=lambda k: int(k[1:])), "count": total[g]}
            for g, ks in spread.items() if len(ks) >= need and (len(per_source) > 1 or total[g] >= 3)]
    rows.sort(key=lambda r: (len(r["sources"]), len(r["phrase"].split()), r["count"]), reverse=True)
    out: list[dict] = []
    for row in rows:  # keep the longest form of a phrase, drop the fragments inside it
        if any(row["phrase"] in kept["phrase"] and set(row["sources"]) <= set(kept["sources"]) for kept in out):
            continue
        out.append(row)
        if len(out) >= top:
            break
    return out


# ---------------------------------------------------------------- overlap


def shingles(words: list[str], n: int = 8) -> set[int]:
    return {hash(" ".join(words[i:i + n])) for i in range(max(0, len(words) - n + 1))}


def mark_duplicates(corpus_dir, manifest: dict, threshold: float = 0.8) -> None:
    """Flag a source whose transcript is mostly contained in the ones before it: a re-upload,
    or a 'full course' cut from parts already in the corpus. It is measured against all the
    earlier sources together, because a compilation of four lessons shares only a quarter
    with any one of them. Which copy to keep is the reader's call."""
    owner: dict[int, str] = {}   # each run of words, and the first source that said it
    for src in ready(manifest):
        words = []
        for seg in segments(corpus_dir, src):
            words += norm_words(seg["text"])
        sh = shingles(words)
        flags = [f for f in (src.get("flags") or []) if not f.startswith("mostly repeats")]
        if len(sh) > 50:
            shared = Counter(owner[h] for h in sh if h in owner)
            if sum(shared.values()) / len(sh) >= threshold:
                # Every source it really overlaps is named, so nobody drops one lesson when
                # the thing to leave out is the compilation.
                big = [k for k, n in shared.items() if n / len(sh) >= 0.02] or [shared.most_common(1)[0][0]]
                big.sort(key=lambda k: int(k[1:]))
                more = f" and {len(big) - 8} more" if len(big) > 8 else ""
                flags.append("mostly repeats " + ", ".join(big[:8]) + more)
        src["flags"] = flags
        for h in sh:
            owner.setdefault(h, src["key"])


def paragraph_at(corpus_dir, src: dict, seconds: float, window: float = 100.0) -> str:
    """The transcript text around a timestamp: what a citation should be checked against."""
    segs = segments(corpus_dir, src)
    # By overlap, not by start: a long caption that began earlier still covers this moment.
    return " ".join(s["text"] for s in segs
                    if s.get("end", s["start"]) >= seconds - 20 and s["start"] <= seconds + window)


def paragraph_texts(corpus_dir, src: dict) -> list[dict]:
    return paragraphs(segments(corpus_dir, src))
