"""Start a build from the templates, and install a finished one."""
from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

from . import corpus, env
from .captions import fmt_ts
from .verify import NAME, frontmatter

TEMPLATES = Path(__file__).resolve().parent.parent.parent / "assets" / "templates"


def sources_md(manifest: dict) -> str:
    ok = corpus.ready(manifest)
    hours = sum(s.get("duration") or 0 for s in ok) / 3600
    words = sum(s.get("words") or 0 for s in ok)
    lines = [
        "# Sources",
        "",
        f"Built from {len(ok)} video{'s' if len(ok) != 1 else ''}: {hours:.1f} hours, {words:,} words of transcript.",
        "Every principle, step and number in this build carries a tag in square brackets: the source key, then "
        "the minute it comes from. Transcripts are not included; follow the links.",
        "",
        "| Key | Video | Channel | Published | Length | Transcript |",
        "|---|---|---|---|---|---|",
    ]
    for s in ok:
        date = s.get("upload_date") or ""
        date = f"{date[:4]}-{date[4:6]}-{date[6:8]}" if len(date) == 8 else ""
        title = (s.get("title") or s["id"]).replace("|", "/")
        lines.append(f"| {s['key']} | [{title}](https://www.youtube.com/watch?v={s['id']}) | "
                     f"{(s.get('channel') or '').replace('|', '/')} | {date} | {fmt_ts(s.get('duration') or 0)} | "
                     f"{s.get('transcript_source', '')} |")
    lines += [
        "",
        "## What was left out, and why",
        "",
        "{{List the videos you saw but did not use (off topic, a repeat, a sales pitch, too old) and the reason. "
        "Write 'Nothing was left out.' if that is true.}}",
        "",
        "## How far to trust this",
        "",
        "{{Two to four honest lines: how big the corpus is, whose point of view it is, what the sources gain from "
        "saying what they say (a product, a course, a sponsor), what was heard but not seen, and what is your "
        "inference, not the source's claim.}}",
        "",
    ]
    return "\n".join(lines)


def scaffold(kind: str, name: str, corpus_dir: str, out: str, title: str | None = None,
             core: str | None = None) -> int:
    if kind not in ("agent", "skill"):
        raise env.ToolError("kind must be agent or skill")
    if not NAME.match(name) or len(name) > 64:
        raise env.ToolError("the name must be lowercase words joined by hyphens, for example cold-email-auditor")
    manifest = corpus.load(Path(corpus_dir).expanduser())
    ok = corpus.ready(manifest)
    if not ok:
        raise env.ToolError(f"no fetched sources in {corpus_dir}. Run fetch first.")
    dest = Path(out).expanduser() / name
    if dest.exists() and any(dest.iterdir()):
        raise env.ToolError(f"{dest} already exists and is not empty. Pick another name or folder.")
    src = TEMPLATES / kind
    if not src.is_dir():
        raise env.ToolError(f"templates are missing at {src}; reinstall the skill")
    shutil.copytree(src, dest, dirs_exist_ok=True)
    tokens = {
        "{{NAME}}": name,
        "{{TITLE}}": title or name.replace("-", " ").title(),
        "{{DATE}}": time.strftime("%Y-%m-%d"),
        "{{SOURCE_COUNT}}": str(len(ok)),
        "{{HOURS}}": f"{sum(s.get('duration') or 0 for s in ok) / 3600:.1f}",
        "{{WORDS}}": f"{sum(s.get('words') or 0 for s in ok):,}",
    }
    for path in dest.rglob("*"):
        if path.is_file() and path.suffix in (".md", ".txt", ".json"):
            text = path.read_text(encoding="utf-8")
            for token, value in tokens.items():
                text = text.replace(token, value)
            path.write_text(text, encoding="utf-8")
    core_path = Path(core).expanduser() if core else Path(corpus_dir).expanduser().parent / "CORE.md"
    if core and not core_path.is_file():
        raise env.ToolError(f"no core file at {core_path}")
    if core_path.is_file():
        core_dest = dest / ("references/core.md" if kind == "skill" else "knowledge/CORE.md")
        core_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(core_path, core_dest)
    sources_path = dest / ("references/SOURCES.md" if kind == "skill" else "SOURCES.md")
    sources_path.parent.mkdir(parents=True, exist_ok=True)
    sources_path.write_text(sources_md(manifest), encoding="utf-8")
    print(f"Scaffolded {'an agent' if kind == 'agent' else 'a skill'} at {dest}")
    for path in sorted(p for p in dest.rglob("*") if p.is_file()):
        print(f"  {path.relative_to(dest)}")
    print("\nEvery {{...}} is yours to replace with content from CORE.md. Then: yt2agent check "
          f"{dest} --corpus {corpus_dir}")
    return 0


def install(build_dir: str, scope: str = "user", force: bool = False, project_dir: str = ".") -> int:
    build = Path(build_dir).expanduser().resolve()
    base = Path.home() / ".claude" if scope == "user" else Path(project_dir).expanduser().resolve() / ".claude"
    done = []
    if (build / "SKILL.md").exists():
        fm = frontmatter((build / "SKILL.md").read_text(encoding="utf-8"))
        name = fm.get("name") or build.name
        dest = base / "skills" / name
        if dest.exists() and not force:
            raise env.ToolError(f"{dest} already exists. Pass --force to update it in place.")
        shutil.copytree(build, dest, dirs_exist_ok=True)
        done.append(f"skill  -> {dest}  (say what you want, or type /{name})")
    if (build / "AGENT.md").exists():
        wrapper = build / "claude-subagent.md"
        if not wrapper.exists():
            raise env.ToolError("this agent has no claude-subagent.md. Paste AGENT.md as a system prompt instead, "
                                "or add the wrapper from the template.")
        head = wrapper.read_text(encoding="utf-8")
        fm = frontmatter(head)
        name = fm.get("name") or build.name
        end = head.find("\n---", 3)
        front = head[:end + 4] if end != -1 else f"---\nname: {name}\ndescription: {name}\n---"
        body = re.sub(r"^\s+", "", (build / "AGENT.md").read_text(encoding="utf-8"))
        depth = [p.name for p in (build / "knowledge").glob("*.md")] if (build / "knowledge").is_dir() else []
        pointer = (f"\n\n---\n\nDepth files, read only when a task needs the detail: `{build}/knowledge/` "
                   f"({', '.join(sorted(depth)) or 'none'}), `{build}/STANDARD.md`, `{build}/EXAMPLE.md`, "
                   f"`{build}/SOURCES.md`. Everything needed to run a session is above.\n")
        dest = base / "agents" / f"{name}.md"
        if dest.exists() and not force:
            raise env.ToolError(f"{dest} already exists. Pass --force to replace it.")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(front + "\n\n" + body.rstrip() + pointer, encoding="utf-8")
        done.append(f"agent  -> {dest}  (ask for the {name} agent by name; keep {build} where it is, "
                    "the agent reads its depth files from there)")
    if not done:
        raise env.ToolError(f"{build} has no SKILL.md or AGENT.md")
    print("Installed:")
    for line in done:
        print("  " + line)
    return 0
