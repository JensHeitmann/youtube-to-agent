"""Check a finished build against the corpus it came from.

The failures this catches are the ones that make a distilled agent or skill worthless:
a quote the source never said, a citation that points nowhere, a transcript pasted in
place of a method, a template nobody filled in.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from . import corpus, env
from .captions import fmt_ts, parse_ts

# Anything shaped like a tag is collected, then its time is checked. A tag the pattern
# quietly skipped would be a tag nobody checked, so there is no length limit and a bare
# [S1] counts too.
CITE = re.compile(r"\[(S\d+)(?:\s+([^\]\n]*))?\]")
STAMP = re.compile(r"\d{1,3}(?::\d{2}){1,2}")
ATTRIBUTED = re.compile(r'["“]([^"“”\n]{4,900})["”][\s.,;:)*_]{0,6}\[(S\d+)\s+([^\]\n]+)\]')
TAG_FIRST = re.compile(r'\[(S\d+)\s+(\d{1,3}(?::\d{2}){1,2})\][\s:*_]{0,4}["“]([^"“”\n]{12,900})["”]')
ANY_QUOTE = re.compile(r'["“]([^"“”\n]{20,900})["”]')
# Third-person forms only: "he says", never the instruction "say".
SPOKEN = re.compile(r'\b(says|said|calls it|called it|puts it|tells (?:us|you)|told (?:us|you)|states|stated|'
                    r'explains|explained|warns|warned|in (?:his|her|their) words)\b[^"“”\n]{0,24}["“]'
                    r'([^"“”\n]{8,400})["”]', re.I)
USER_SAYS = re.compile(r"\b(user|users|you|someone|they|people|person|reader|client|customer)\s+"
                       r"(?:\w+\s+){0,2}(says?|said|asks?|asked|types?|typed|writes?|wrote)\b", re.I)
# Template text nobody replaced. Upper case only for the note words: "Todo" is an ordinary word.
BRACES = re.compile(r"\{\{[^{}]*\}\}")   # may run over several lines, as one template block does
TEMPLATES = Path(__file__).resolve().parent.parent.parent / "assets" / "templates"
NOTE = re.compile(r"\bTODO\b|\bTBD\b|\bFIXME\b|\[[Ff]ill[^\]\n]*\]")
FENCE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", re.M | re.S)
INLINE_CODE = re.compile(r"`[^`\n]+`")
# A row of the generated sources table: | S1 | [title](link) | channel | ... all on one line,
# with the link as the whole second cell. The title and channel are the uploader's words,
# never template text: a title may say TODO, and may carry brackets of its own.
SOURCE_ROW = re.compile(r"^\|[ \t]*S\d+[ \t]*\|[ \t]*\[[^|\n]*\]\(https://www\.youtube\.com/watch\?v=[\w-]{11}\)"
                        r"[ \t]*\|[^\n]*$", re.M)
PROSE_SUFFIXES = {".md", ".markdown", ".txt"}
HOME_PATH = re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Z]:\\Users\\[^\\\s]+\\)")
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}"
                    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
AGENT_SECTIONS = [("prime directive",), ("method", "diagnostic"), ("standard", "rubric", "quality bar"),
                  ("hard rules",), ("quick start",)]
COPY_RUN = 40      # words: the longest verbatim run a build may carry
SHINGLE = 12
QUOTE_MAX = 40     # words in one attributed quote
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
AGENT_KEYS = {"name", "description", "tools", "model"}   # the only header lines an installed agent keeps
SKILL_KEYS = {"name", "description", "license", "compatibility"}   # and an installed skill
# Claude Code runs a shell command written as !`command` (or a ```! block) while it loads a skill.
# A build is written from transcripts, so it never gets to carry one.
RUNS_ON_LOAD = re.compile(r"!`|^\s*```!", re.M)
# House style: a step's finish line (or the checklist heading), and a real heading for the reply or
# report. The list and heading marks are read on the raw line; the words are read with emphasis removed.
LINE_START = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?(?:#{1,6}[ \t]+)?(.*)$")
HEADING = re.compile(r"^[ ]{0,3}#{1,6}[ \t]+(.*)$")
EMPHASIS = re.compile(r"[*_]+")


def _opens_with(rest: str, words: tuple[str, ...]) -> bool:
    plain = EMPHASIS.sub("", rest).strip().lower()
    return any(plain.startswith(w) and not plain[len(w):len(w) + 1].isalnum() for w in words)


FENCE_LINE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$")


def _prose_lines(text: str) -> list[str]:
    """The lines outside code fences. A fence opens with three or more backticks or tildes, at most three
    spaces in, and closes on a bare run of the same character at least as long."""
    out, fence = [], ""
    for line in text.splitlines():
        m = FENCE_LINE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = ""
        elif m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = m.group(1)
        else:
            out.append(line)
    return out


def has_finish_line(text: str) -> bool:
    return any(_opens_with(LINE_START.match(line).group(1), ("done when",)) for line in _prose_lines(text))


def has_reply_heading(text: str) -> bool:
    return any((m := HEADING.match(line)) and _opens_with(m.group(1), ("reply", "report", "output"))
               for line in _prose_lines(text))


IGNORED_NAMES = ("__pycache__", ".DS_Store", ".git")   # never read and never installed
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
MAX_TEXT_BYTES = 5_000_000


def is_image(data: bytes) -> bool:
    """A real PNG, JPEG, GIF or WebP, told by its first bytes and not by its name."""
    return (data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff")
            or data[:6] in (b"GIF87a", b"GIF89a") or (data[:4] == b"RIFF" and data[8:12] == b"WEBP"))


def exact_file(build: Path, name: str) -> Path | None:
    """The file with this name at the top of the build, spelled exactly. On a file system
    that ignores case, `skill.md` would otherwise pass for `SKILL.md`."""
    matches = [p for p in build.iterdir() if p.name.lower() == name.lower()]
    if not matches:
        return None
    if len(matches) > 1 or matches[0].name != name or matches[0].is_symlink() or not matches[0].is_file():
        raise env.ToolError(f"the build must hold exactly one plain file named {name}, spelled that way "
                            f"(found: {', '.join(sorted(m.name for m in matches))})")
    return matches[0]


def _blank(m) -> str:
    return " " * len(m.group(0))


def _blank_title_and_channel(m) -> str:
    """In a row of the generated sources table, the video and channel cells are the
    uploader's words. Only those two are set aside; the rest of the row is still read."""
    cells = m.group(0).split("|")
    for i in (2, 3):
        if i < len(cells) - 1:
            cells[i] = " " * len(cells[i])
    return "|".join(cells)


def own_homes(*folders: Path) -> set[str]:
    """Home folders that belong to whoever is building: this user's (also when HOME has been
    pointed somewhere else, as sandboxes do) and the one the build or corpus sits under."""
    homes = {str(Path.home())}
    try:
        import pwd
        homes.add(pwd.getpwuid(os.getuid()).pw_dir)
    except (ImportError, KeyError, AttributeError):
        pass
    for folder in folders:
        for form in (folder.absolute(), folder.resolve()):
            m = HOME_PATH.match(str(form) + os.sep)
            if m:
                homes.add(m.group(0))
    return {h.rstrip("/\\") for h in homes if h.strip("/\\")}


_shipped: set[str] | None = None


def template_text() -> set[str]:
    """Every {{...}} block the templates ship with."""
    global _shipped
    if _shipped is None:
        _shipped = set()
        for path in (TEMPLATES.rglob("*") if TEMPLATES.is_dir() else []):
            if path.is_file():
                _shipped.update(BRACES.findall(path.read_text(encoding="utf-8", errors="replace")))
    return _shipped


def uploader_words(manifest: dict) -> list[tuple[str, str, str, str]]:
    """Per source: key, video id, and the title and channel as the sources table prints them."""
    return [(s["key"], s["id"], (s.get("title") or s["id"]).replace("|", "/"),
             (s.get("channel") or "").replace("|", "/"))
            for s in manifest.get("sources") or [] if s.get("key") and s.get("id")]


def _blank_uploader(text: str, uploader: list[tuple[str, str, str, str]]) -> str:
    """Set aside a title only where it is the link text of its own video in its own row,
    and a channel only in the cell right after that link. Everything else is still read."""
    for key, vid, title, channel in uploader:
        row = re.compile(r"^(\|[ \t]*" + re.escape(key) + r"[ \t]*\|[ \t]*\[)" + re.escape(title)
                         + r"(\]\(https://www\.youtube\.com/watch\?v=" + re.escape(vid) + r"\)[ \t]*\|)"
                         + r"(?:([ \t]*)" + re.escape(channel) + r"(?=[ \t]*\|))?", re.M)
        text = row.sub(lambda m: m.group(1) + " " * len(title) + m.group(2)
                       + ("" if m.group(3) is None else m.group(3) + " " * len(channel)), text)
    return text


def leftovers(path: Path, text: str,
              uploader: list[tuple[str, str, str, str]] | None = None) -> list[tuple[int, str]]:
    """Template text nobody replaced, as (position, text).

    A block the templates ship with is unfilled wherever it sits: in any file, inside a code
    fence or not. Any other {{...}} counts only in a prose file and outside code, because
    `{{ user.name }}` is ordinary syntax in half the languages a coding tutorial teaches.

    In SOURCES.md a video's title and channel are the uploader's words, and a title may say
    TODO. With the corpus at hand (`uploader`), a title is set aside where it is the link text
    of its own video, and a channel in the cell after it. Without the corpus, the two cells of
    a generated table row are."""
    shipped = template_text()
    found = {m.start(): m.group(0) for m in BRACES.finditer(text) if m.group(0) in shipped}
    scan = text
    if path.name == "SOURCES.md":
        scan = (SOURCE_ROW.sub(_blank_title_and_channel, text) if uploader is None
                else _blank_uploader(text, uploader))
    prose = path.suffix.lower() in PROSE_SUFFIXES
    if prose:
        scan = INLINE_CODE.sub(_blank, FENCE.sub(_blank, scan))
        for m in BRACES.finditer(scan):
            found.setdefault(m.start(), text[m.start():m.end()])
    for m in NOTE.finditer(scan):
        found.setdefault(m.start(), m.group(0))
    return sorted(found.items())


def read_build(build: Path) -> tuple[dict[Path, str], list[str]]:
    """Every file in a build as text, plus the files that are neither text nor an image.
    Nothing is skipped quietly: a file that cannot be read as text is reported, so the
    caller can refuse it. Names and suffixes are not trusted, the bytes are."""
    texts: dict[Path, str] = {}
    odd: list[str] = []
    for path in sorted(build.rglob("*")):
        rel = path.relative_to(build)
        if any(part in IGNORED_NAMES for part in rel.parts):
            continue
        if path.is_symlink():
            odd.append(f"{rel.as_posix()} (a link)")
            continue
        if not path.is_file():
            continue
        data = path.read_bytes()
        named_image = path.suffix.lower() in IMAGE_SUFFIXES
        if is_image(data):
            if not named_image:
                odd.append(f"{rel.as_posix()} (an image under a name that is not an image's)")
            continue
        if named_image:
            odd.append(f"{rel.as_posix()} (named like an image, but it is not one)")
            continue
        if b"\0" in data or len(data) > MAX_TEXT_BYTES:
            odd.append(rel.as_posix())
            continue
        texts[path] = data.decode("utf-8", errors="replace")
    return texts, odd


def runs_on_load(build: Path) -> list[str]:
    texts, _ = read_build(build)
    return [p.relative_to(build).as_posix() for p, text in texts.items() if RUNS_ON_LOAD.search(text)]


class Report:
    def __init__(self):
        self.items: list[dict] = []
        self.draft = False

    def add(self, level: str, check: str, message: str, where: str = ""):
        self.items.append({"level": level, "check": check, "message": message, "where": where})

    def fail(self, check, message, where=""):
        self.add("fail", check, message, where)

    def warn(self, check, message, where=""):
        self.add("warn", check, message, where)

    def ok(self, check, message):
        self.add("ok", check, message)

    @property
    def failed(self) -> bool:
        return any(i["level"] == "fail" for i in self.items)


def frontmatter(text: str) -> dict:
    """The small YAML subset skill and subagent files use: top-level `key: value`, with
    folded or indented continuation lines."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    out: dict[str, str] = {}
    key = None
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if m:
            key = m.group(1)
            value = m.group(2).strip()
            out[key] = "" if value in (">", "|", ">-", "|-") else value.strip("\"'")
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def _contains(haystack: list[str], needle: list[str]) -> bool:
    n = len(needle)
    if not n:
        return True
    first = needle[0]
    return any(haystack[i] == first and haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


def _parts(quote: str) -> list[list[str]]:
    """A quote may be cut with ... ; each piece has to be in the source."""
    pieces = re.split(r"\.\.\.|…|\[\.\.\.\]", quote)
    return [w for w in (corpus.norm_words(p) for p in pieces) if w]


def _in_order(haystack: list[str], parts: list[list[str]]) -> bool:
    """Every piece of a cut quote is there, one after the other. Pieces in the wrong order,
    or the same words counted twice, are a different sentence."""
    pos = 0
    for needle in parts:
        n = len(needle)
        at = next((i for i in range(pos, len(haystack) - n + 1)
                   if haystack[i] == needle[0] and haystack[i:i + n] == needle), -1)
        if at < 0:
            return False
        pos = at + n
    return True


def _bad_time(stamp: str) -> bool:
    """9:99 and 1:75:00 are not times, and neither is anything that is not m:ss or h:mm:ss."""
    if not STAMP.fullmatch(stamp):
        return True
    parts = stamp.split(":")
    return any(int(p) > 59 for p in parts[1:])


def check_build(build_dir: str, corpus_dir: str, draft: bool = False) -> Report:
    """draft=True is for the pass before the cold test: template text still in the example
    file is a warning, because that file is written from the cold test."""
    build = Path(build_dir).expanduser()
    root = Path(corpus_dir).expanduser()
    rep = Report()
    rep.draft = draft
    if not build.is_dir():
        rep.fail("structure", f"{build} is not a folder")
        return rep
    manifest = corpus.load(root)
    srcs = {s["key"]: s for s in corpus.ready(manifest)}
    if not srcs:
        rep.fail("corpus", f"no fetched sources in {root}")
        return rep
    words_by_key = {}
    for key, src in srcs.items():
        words = []
        for seg in corpus.segments(root, src):
            words += corpus.norm_words(seg["text"])
        words_by_key[key] = words
    # Every file install would copy is read here, whatever it is called. A check that looked
    # only at some suffixes would pass a transcript saved as .txt.
    texts, odd = read_build(build)

    # ---- structure
    try:
        skill_file = exact_file(build, "SKILL.md")
        agent_file = exact_file(build, "AGENT.md")
    except env.ToolError as exc:
        rep.fail("structure", str(exc))
        return rep
    if not skill_file and not agent_file:
        rep.fail("structure", "no SKILL.md or AGENT.md at the top of the build")
    if skill_file:
        _check_skill(build, texts.get(skill_file, ""), rep)
    if agent_file:
        _check_agent(build, texts.get(agent_file, ""), rep)
    sources_file = next((p for p in texts if p.name == "SOURCES.md"), None)
    if not sources_file:
        rep.fail("provenance", "no SOURCES.md: the build must say where its knowledge came from")
    else:
        missing = [k for k, s in srcs.items() if s["id"] not in texts[sources_file]]
        if missing:
            rep.fail("provenance", f"SOURCES.md does not list {', '.join(missing)} (each source needs its link)",
                     sources_file.name)
        else:
            rep.ok("provenance", f"SOURCES.md lists all {len(srcs)} sources")

    # ---- leftovers, private paths, secrets
    clean = True
    example_pending = 0
    mine = own_homes(build, root)
    uploader = uploader_words(manifest)
    for path, text in texts.items():
        rel = str(path.relative_to(build))
        for pos, left in leftovers(path, text, uploader):
            if draft and path.name.lower() == "example.md":
                example_pending += 1
                continue
            shown = " ".join(left.split())[:60]
            rep.fail("unfilled", f"template text left in place: {shown} (code from the video goes in "
                                 "backticks)", f"{rel}:{_line(text, pos)}")
            clean = False
        for m in HOME_PATH.finditer(text):
            where = f"{rel}:{_line(text, m.start())}"
            if m.group(0).rstrip("/\\") in mine:
                rep.fail("portable", f"a path into your own home folder: {m.group(0)}", where)
                clean = False
            else:
                # A tutorial may show /home/alex/.config/...; only the builder's own path is a leak.
                rep.warn("portable", f"a path into a home folder ({m.group(0)}). Fine if the video shows it; "
                                     "write ~ if it should work for any user", where)
        for m in SECRET.finditer(text):
            rep.fail("secret", "something shaped like an API key or private key", f"{rel}:{_line(text, m.start())}")
            clean = False
    for path, text in texts.items():
        if RUNS_ON_LOAD.search(text):
            rep.fail("safety", "a command written as !`...` would run when the skill loads. A build never "
                               "carries one: write the command as plain text for the user to run",
                     path.relative_to(build).as_posix())
            clean = False
    for rel in odd:
        rep.fail("safety", "a build carries text files and images only; this is neither", rel)
        clean = False
    if example_pending:
        rep.warn("unfilled", "the example file still holds its template text. Fill it from the cold test, then "
                             "run check again without --draft")
    if clean:
        rep.ok("clean", "no template leftovers, paths into your own home folder or secrets")

    # ---- a core that moved on after it was copied into the build
    core_copy = next((p for p in (build / "knowledge" / "CORE.md", build / "references" / "core.md") if p.exists()), None)
    core_work = root.parent / "CORE.md"
    if core_copy and core_work.is_file() and core_work.read_text(encoding="utf-8", errors="replace").strip() != \
            core_copy.read_text(encoding="utf-8", errors="replace").strip():
        rep.warn("core", f"{core_copy.relative_to(build)} differs from {core_work.name} in the work folder. The "
                         "build carries its own copy: make sure the copy in the build is the one you mean")

    # ---- citations
    cited: dict[str, int] = {}
    bad = 0
    for path, text in texts.items():
        rel = str(path.relative_to(build))
        for m in CITE.finditer(text):
            key, stamp = m.group(1), (m.group(2) or "").strip()
            if key not in srcs:
                rep.fail("citation", f"{m.group(0)[:60]} points at a source that is not in the corpus",
                         f"{rel}:{_line(text, m.start())}")
                bad += 1
                continue
            if _bad_time(stamp):
                rep.fail("citation", f"{m.group(0)[:60]} is not a time check can read. Write one moment per tag, "
                                     f"as [{key} m:ss] or [{key} h:mm:ss]", f"{rel}:{_line(text, m.start())}")
                bad += 1
                continue
            limit = (srcs[key].get("duration") or 0) + 5
            if limit > 5 and parse_ts(stamp) > limit:
                rep.fail("citation", f"[{key} {stamp}] is past the end of the video ({fmt_ts(limit - 5)})",
                         f"{rel}:{_line(text, m.start())}")
                bad += 1
                continue
            cited[key] = cited.get(key, 0) + 1
    total = sum(cited.values())
    if total == 0:
        rep.fail("citation", "no citations at all: every principle, step and number needs a [S1 m:ss] tag in the "
                             "core or the depth files")
    elif not bad:
        rep.ok("citation", f"{total} citations, each pointing at a real source and a time inside its video")
    for key in srcs:
        if key not in cited and total:
            rep.warn("citation", f"{key} is never cited: is it used, or should SOURCES.md list it as left out?")

    # ---- quotes
    checked = wrong = 0
    for path, text in texts.items():
        rel = str(path.relative_to(build))
        spans = []
        for m in ATTRIBUTED.finditer(text):
            quote, key, stamp = m.group(1), m.group(2), m.group(3).strip()
            spans.append(m.span(1))
            if key not in srcs or _bad_time(stamp):
                continue   # already reported as a bad tag
            checked += 1
            where = f"{rel}:{_line(text, m.start())}"
            n_words = len(corpus.norm_words(quote))
            if not n_words:
                rep.fail("quote", f'"{quote[:40]}" has no words to check against the transcript', where)
                wrong += 1
                continue
            if n_words > QUOTE_MAX:
                rep.fail("quote", f"a {n_words}-word quote; keep quotes under {QUOTE_MAX} words and say the rest in "
                                  "your own words", where)
                wrong += 1
            if "machine-translated" in " ".join(srcs[key].get("flags") or []):
                rep.fail("quote", f"{key} is a machine translation, so its wording cannot be quoted: paraphrase", where)
                wrong += 1
                continue
            parts = _parts(quote)
            window = corpus.norm_words(corpus.paragraph_at(root, srcs[key], parse_ts(stamp)))
            if _in_order(window, parts):
                continue
            wrong += 1
            short = quote[:70] + ("..." if len(quote) > 70 else "")
            if _in_order(words_by_key[key], parts):
                hits = corpus.find(root, {"sources": [srcs[key]]}, " ".join(parts[0]))
                at = hits[0]["time"] if hits else "another time"
                rep.fail("quote", f'"{short}" is in {key} but at {at}, not {stamp}', where)
            elif all(_contains(words_by_key[key], p) for p in parts):
                rep.fail("quote", f'"{short}": the pieces are in {key} but not in this order. Quote them in the '
                                  "order they were said", where)
            else:
                other = [k for k, w in words_by_key.items() if k != key and _in_order(w, parts)]
                if other:
                    rep.fail("quote", f'"{short}" is said in {other[0]}, not {key}', where)
                else:
                    rep.fail("quote", f'"{short}" is not in the corpus word for word: fix the wording from the '
                                      "transcript or drop the quote marks", where)
        # the tag written in front: [S1 4:12] "..."
        for m in TAG_FIRST.finditer(text):
            key, stamp, quote = m.group(1), m.group(2), m.group(3)
            if any(a <= m.start(3) < b for a, b in spans) or key not in srcs or _bad_time(stamp):
                continue
            parts = _parts(quote)
            if parts and not _in_order(corpus.norm_words(corpus.paragraph_at(root, srcs[key], parse_ts(stamp))), parts):
                rep.warn("quote", f'"{quote[:60]}" follows the tag [{key} {stamp}] but is not what the source says '
                                  "there. Put the tag after the closing quote mark and fix the wording, or drop "
                                  "the quote marks", f"{rel}:{_line(text, m.start())}")
            spans.append(m.span(3))
        for m in ANY_QUOTE.finditer(text):
            if any(a <= m.start(1) < b for a, b in spans):
                continue
            words = corpus.norm_words(m.group(1))
            if len(words) >= 8 and any(_contains(w, words) for w in words_by_key.values()):
                rep.warn("quote", f'"{m.group(1)[:60]}..." is the source\'s wording with no citation: add [S? m:ss]',
                         f"{rel}:{_line(text, m.start())}")
        # words put in a speaker's mouth with no tag: "He says "..."" with nothing after it
        for m in SPOKEN.finditer(text):
            if any(a <= m.start(2) < b for a, b in spans) or USER_SAYS.search(text[max(0, m.start() - 30):m.start(2)]):
                continue
            words = corpus.norm_words(m.group(2))
            if len(words) >= 3 and not any(_contains(w, words) for w in words_by_key.values()):
                rep.warn("quote", f'"{m.group(2)[:60]}" reads as a quote from a source but has no tag and is not in '
                                  "any transcript: add the tag and the exact words, or drop the quote marks",
                         f"{rel}:{_line(text, m.start())}")
    if checked and not wrong:
        rep.ok("quote", f"{checked} quotes match the transcripts word for word")
    elif not checked:
        rep.warn("quote", "no cited quotes found (fine for a pure method; a persona needs the person's own words)")

    # ---- copied passages
    shingle_owner: dict[int, str] = {}
    for key, words in words_by_key.items():
        for i in range(len(words) - SHINGLE + 1):
            shingle_owner.setdefault(hash(tuple(words[i:i + SHINGLE])), key)
    copied = False
    for path, text in texts.items():
        rel = str(path.relative_to(build))
        words = corpus.norm_words(text)
        owners = [shingle_owner.get(hash(tuple(words[i:i + SHINGLE])))
                  for i in range(max(0, len(words) - SHINGLE + 1))]
        verbatim, i = 0, 0
        while i < len(owners):
            if not owners[i]:
                i += 1
                continue
            j = i
            while j < len(owners) and owners[j]:
                j += 1
            length = (j - i) + SHINGLE - 1
            verbatim += length
            if length >= COPY_RUN:
                snippet = " ".join(words[i:i + 10])
                rep.fail("copied", f"{length} words in a row lifted from {owners[i]} (\"{snippet} ...\"): distil it, "
                                   "do not paste it", rel)
                copied = True
            i = j
        if len(words) > 300 and verbatim / len(words) > 0.15:
            rep.warn("copied", f"{verbatim / len(words):.0%} of this file is the sources' own wording", rel)
    if not copied:
        rep.ok("copied", f"no passage of {COPY_RUN}+ words is lifted from a transcript")
    return rep


def _check_skill(build: Path, text: str, rep: Report) -> None:
    fm = frontmatter(text)
    name, desc = fm.get("name", ""), fm.get("description", "")
    good = True
    if not name or not NAME.match(name) or len(name) > 64:
        rep.fail("skill", f"frontmatter name {name!r} must be lowercase words joined by hyphens, 64 characters at most",
                 "SKILL.md")
        good = False
    elif name != build.name:
        rep.warn("skill", f"the folder is {build.name!r} but the skill is named {name!r}: they should match", "SKILL.md")
    if not 40 <= len(desc) <= 1024:
        rep.fail("skill", f"frontmatter description is {len(desc)} characters; it needs 40 to 1024, saying what the "
                          "skill does and when to use it", "SKILL.md")
        good = False
    elif not re.search(r"\bwhen\b", desc, re.I):
        rep.warn("skill", "the description never says when to use the skill, so it will not trigger", "SKILL.md")
    extra = sorted(set(fm) - SKILL_KEYS)
    if extra:
        rep.fail("skill", "the SKILL.md header may only set name and description (license and compatibility are "
                          "allowed); remove: " + ", ".join(extra), "SKILL.md")
        good = False
    if any(p.is_symlink() for p in build.rglob("*")):
        rep.fail("skill", "the build contains links to other files; a build carries its own files only")
        good = False
    lines = text.count("\n") + 1
    if lines > 500:
        rep.fail("skill", f"SKILL.md is {lines} lines; keep it under 500 and move depth into references/", "SKILL.md")
        good = False
    # House style: advice, never a failure. A build that skips it still works, just less predictably.
    if not has_finish_line(text):
        rep.warn("style", "no step ends on a 'Done when:' line, so the model has to guess when a step is finished "
                          "(house style, rule 4)", "SKILL.md")
    if not has_reply_heading(text):
        rep.warn("style", "SKILL.md has no Reply section, so each run can hand back a different shape "
                          "(house style, rule 9)", "SKILL.md")
    for m in re.finditer(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)", text):
        target = m.group(1).split("#")[0]
        if target and not (build / target).exists():
            rep.fail("skill", f"SKILL.md links to {target}, which does not exist", "SKILL.md")
            good = False
    for m in re.finditer(r"`((?:references|scripts|assets)/[\w./-]+)`", text):
        if not (build / m.group(1)).exists():
            rep.fail("skill", f"SKILL.md names {m.group(1)}, which does not exist", "SKILL.md")
            good = False
    if good:
        rep.ok("skill", f"SKILL.md is valid ({lines} lines, description {len(desc)} characters)")


def _check_agent(build: Path, text: str, rep: Report) -> None:
    heads = [h.lower() for h in re.findall(r"^#{1,3}\s+(.+)$", text, re.M)]
    good = True
    for options in AGENT_SECTIONS:
        if not any(opt in h for h in heads for opt in options):
            rep.fail("agent", f"AGENT.md has no section for: {' / '.join(options)}", "AGENT.md")
            good = False
    if not has_reply_heading(text):
        rep.warn("style", "AGENT.md has no Report section, so each session can hand back a different shape "
                          "(house style, rule 9)", "AGENT.md")
    lines = text.count("\n") + 1
    if lines > 260:
        rep.warn("agent", f"AGENT.md is {lines} lines; past about 200 it stops being something a model can hold. "
                          "Move depth into knowledge/", "AGENT.md")
    for m in re.finditer(r"`((?:knowledge|profile)/[\w./-]+|STANDARD\.md|EXAMPLE\.md|SOURCES\.md)`", text):
        if not (build / m.group(1)).exists():
            rep.fail("agent", f"AGENT.md names {m.group(1)}, which does not exist", "AGENT.md")
            good = False
    wrapper = build / "claude-subagent.md"
    if wrapper.exists():
        fm = frontmatter(wrapper.read_text(encoding="utf-8", errors="replace"))
        if not NAME.match(fm.get("name", "")) or len(fm.get("description", "")) < 40:
            rep.fail("agent", "claude-subagent.md needs a hyphenated name and a description of 40+ characters",
                     "claude-subagent.md")
            good = False
        extra = sorted(set(fm) - AGENT_KEYS)
        if extra:
            rep.fail("agent", "claude-subagent.md may only set name, description, tools and model; remove: "
                     + ", ".join(extra), "claude-subagent.md")
            good = False
        if "Bash" in [t.strip() for t in fm.get("tools", "").split(",")]:
            rep.warn("agent", "this agent may run shell commands (Bash on its tools line). Keep that only if "
                              "its job needs it", "claude-subagent.md")
    if not (build / "EXAMPLE.md").exists():
        rep.warn("agent", "no EXAMPLE.md: an agent without a worked session is untested")
    if good:
        rep.ok("agent", f"AGENT.md has every required section ({lines} lines)")


def _line(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def print_report(rep: Report, as_json: bool = False) -> int:
    if as_json:
        print(json.dumps({"ok": not rep.failed, "items": rep.items}, indent=2))
        return 1 if rep.failed else 0
    tags = {"fail": "FAIL", "warn": "warn", "ok": " ok "}
    for level in ("fail", "warn", "ok"):
        for item in rep.items:
            if item["level"] == level:
                where = f"  ({item['where']})" if item["where"] else ""
                print(f"[{tags[level]}] {item['check']}: {item['message']}{where}")
    fails = sum(1 for i in rep.items if i["level"] == "fail")
    warns = sum(1 for i in rep.items if i["level"] == "warn")
    draft = " as a draft (run it once more without --draft after the cold test)" if getattr(rep, "draft", False) else ""
    print(f"\n{'FAILED' if fails else 'PASSED' + draft}: {fails} failure(s), {warns} warning(s)")
    if not fails:
        print("check confirms that tagged quotes are real and tags point somewhere. It does not read words in "
              "quotation marks that carry no tag, and whether a tagged moment supports the claim beside it is "
              "for the cold test and the reviewer.")
    return 1 if fails else 0
