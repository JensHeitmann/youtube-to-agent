"""Start a build from the templates, and install a finished one."""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

from . import corpus, env
from .captions import fmt_ts
from .verify import AGENT_KEYS, NAME, SKILL_KEYS, frontmatter

TEMPLATES = Path(__file__).resolve().parent.parent.parent / "assets" / "templates"
CODE_SUFFIXES = {".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".ts", ".rb", ".pl", ".ps1", ".bat", ".cmd"}
DEFAULT_AGENT_TOOLS = "Read, Grep, Glob"
TOOL_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
MODEL_NAME = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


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
        "| Key | Video | Channel | Published | Length | Transcript | Licence |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in ok:
        date = s.get("upload_date") or ""
        date = f"{date[:4]}-{date[4:6]}-{date[6:8]}" if len(date) == 8 else ""
        title = (s.get("title") or s["id"]).replace("|", "/")
        lines.append(f"| {s['key']} | [{title}](https://www.youtube.com/watch?v={s['id']}) | "
                     f"{(s.get('channel') or '').replace('|', '/')} | {date} | {fmt_ts(s.get('duration') or 0)} | "
                     f"{s.get('transcript_source', '')} | {corpus.licence_label(s)} |")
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
    if dest.is_symlink():
        raise env.ToolError(f"{dest} is a link to another place. Remove the link or pick another folder.")
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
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


def _safe_name(name: str, what: str) -> str:
    """The name becomes a folder or file name under .claude, so it has to be a plain slug."""
    if not NAME.match(name or "") or len(name) > 64:
        raise env.ToolError(f"the {what} name {name!r} is not lowercase words joined by hyphens (64 characters "
                            "at most). Fix the name in its header, then install again.")
    return name


def _inside(dest: Path, parent: Path) -> Path:
    if parent.resolve() not in dest.resolve().parents:
        raise env.ToolError(f"refusing to write outside {parent}")
    return dest


def skill_header(skill_text: str, name: str) -> tuple[str, str]:
    """The installed skill's header, rebuilt from the lines a skill needs, and its body.
    A skill header can pre-approve tools and attach hooks. A build never gets to do that."""
    fm = frontmatter(skill_text)
    end = skill_text.find("\n---", 3) if skill_text.startswith("---") else -1
    if end == -1:
        raise env.ToolError("SKILL.md has no header block (--- name and description ---)")
    extra = sorted(set(fm) - SKILL_KEYS)
    if extra:
        raise env.ToolError("SKILL.md carries settings this installer does not pass through: " + ", ".join(extra)
                            + ". Keep only name and description (license and compatibility are allowed).")
    description = " ".join((fm.get("description") or "").split())
    if not 40 <= len(description) <= 1024:
        raise env.ToolError("the SKILL.md description needs 40 to 1024 characters")
    lines = ["---", f"name: {name}", "description: " + json.dumps(description, ensure_ascii=False)]
    for key in ("license", "compatibility"):
        value = " ".join((fm.get(key) or "").split())
        if value:
            lines.append(f"{key}: " + json.dumps(value[:500], ensure_ascii=False))
    lines.append("---")
    return "\n".join(lines), skill_text[end + 4:].lstrip("\n")


def subagent_header(wrapper_text: str, name: str) -> tuple[str, str]:
    """Rebuild the installed agent's header from a short allowlist. A build is written from
    video transcripts, which are outside content: nothing in it gets to grant itself hooks,
    a permission mode or extra tools beyond the ones named on its own `tools` line."""
    fm = frontmatter(wrapper_text)
    extra = sorted(set(fm) - AGENT_KEYS)
    if extra:
        raise env.ToolError("claude-subagent.md carries settings this installer does not pass through: "
                            + ", ".join(extra) + ". Keep only name, description, tools and model.")
    description = " ".join((fm.get("description") or "").split())
    if len(description) < 40:
        raise env.ToolError("claude-subagent.md needs a description of 40+ characters")
    tools = [t.strip() for t in (fm.get("tools") or DEFAULT_AGENT_TOOLS).split(",") if t.strip()]
    bad = [t for t in tools if not TOOL_NAME.match(t)]
    if bad:
        raise env.ToolError("claude-subagent.md lists tool names that do not look like tool names: " + ", ".join(bad))
    model = fm.get("model") or "inherit"
    if not MODEL_NAME.match(model):
        raise env.ToolError(f"claude-subagent.md has an odd model value: {model!r}")
    header = "\n".join(["---", f"name: {name}", "description: " + json.dumps(description, ensure_ascii=False),
                        "tools: " + ", ".join(tools), f"model: {model}", "---"])
    return header, ", ".join(tools)


def _exact(build: Path, name: str) -> Path | None:
    """The file with this name at the top of the build, spelled exactly. On a file system
    that ignores case, `skill.md` would otherwise pass for `SKILL.md`."""
    matches = [p for p in build.iterdir() if p.name.lower() == name.lower()]
    if not matches:
        return None
    if len(matches) > 1 or matches[0].name != name or matches[0].is_symlink() or not matches[0].is_file():
        raise env.ToolError(f"the build must hold exactly one plain file named {name}, spelled that way")
    return matches[0]


def _swap_in(stage: Path, dest: Path) -> None:
    """Put a fully written folder in place in one move, so a failure never leaves half an install."""
    if dest.exists():
        old = Path(tempfile.mkdtemp(prefix=f".{dest.name}.old.", dir=dest.parent))
        dest.rename(old / dest.name)
        stage.rename(dest)
        shutil.rmtree(old, ignore_errors=True)
    else:
        stage.rename(dest)


def install(build_dir: str, scope: str = "user", force: bool = False, project_dir: str = ".",
            corpus_dir: str | None = None) -> int:
    """Install a finished build into Claude Code. A build is written from video transcripts,
    so it is treated as outside content: every check below runs before anything is written."""
    from . import verify

    build = Path(build_dir).expanduser().resolve()
    base = Path.home() / ".claude" if scope == "user" else Path(project_dir).expanduser().resolve() / ".claude"
    if not build.is_dir():
        raise env.ToolError(f"{build} is not a folder")
    skill_file = _exact(build, "SKILL.md")
    agent_file = _exact(build, "AGENT.md")
    if not skill_file and not agent_file:
        raise env.ToolError(f"{build} has no SKILL.md or AGENT.md")

    def rel(path: Path) -> str:
        return path.relative_to(build).as_posix()

    # ---- checks: nothing is written until all of them pass
    texts, odd = verify.read_build(build)
    if odd:
        raise env.ToolError("a build carries text files and images only, and no links. Remove: "
                            + ", ".join(odd[:6]))
    left = [rel(p) for p, text in texts.items() if "{{" in text]
    if left:
        raise env.ToolError("this build still has unfilled {{...}} template text in: " + ", ".join(left)
                            + ". Finish it and run check before installing.")
    loaders = [rel(p) for p, text in texts.items() if verify.RUNS_ON_LOAD.search(text)]
    if loaders:
        raise env.ToolError("these files contain a command written as !`...`, which would run when the skill "
                            "loads. Builds never carry one: " + ", ".join(loaders[:5]))
    if corpus_dir:
        report = verify.check_build(str(build), corpus_dir)
        if report.failed:
            verify.print_report(report)
            raise env.ToolError("the build does not pass check, so it was not installed")

    skill_plan = agent_plan = None
    if skill_file:
        text = texts[skill_file]
        name = _safe_name(frontmatter(text).get("name") or build.name, "skill")
        header, body = skill_header(text, name)
        dest = _inside(base / "skills" / name, base / "skills")
        if dest.exists() and not force:
            raise env.ToolError(f"{dest} already exists. Pass --force to replace it.")
        skill_plan = (name, header + "\n\n" + body, dest)
    if agent_file:
        wrapper = _exact(build, "claude-subagent.md")
        if not wrapper:
            raise env.ToolError("this agent has no claude-subagent.md. Paste AGENT.md as a system prompt instead, "
                                "or add the wrapper from the template.")
        name = _safe_name(frontmatter(texts[wrapper]).get("name") or build.name, "agent")
        front, tools = subagent_header(texts[wrapper], name)
        dest = _inside(base / "agents" / f"{name}.md", base / "agents")
        if dest.exists() and not force:
            raise env.ToolError(f"{dest} already exists. Pass --force to replace it.")
        depth = sorted(p.name for p in (build / "knowledge").glob("*.md")) if (build / "knowledge").is_dir() else []
        pointer = (f"\n\n---\n\nDepth files, read only when a task needs the detail: `{build}/knowledge/` "
                   f"({', '.join(depth) or 'none'}), `{build}/STANDARD.md`, `{build}/EXAMPLE.md`, "
                   f"`{build}/SOURCES.md`. Everything needed to run a session is above.\n")
        agent_plan = (name, front + "\n\n" + texts[agent_file].strip() + pointer, tools, dest)

    # ---- writes: each lands whole or not at all
    done = []
    if skill_plan:
        name, skill_text, dest = skill_plan
        dest.parent.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=f".{name}.new.", dir=dest.parent))
        try:
            shutil.copytree(build, stage, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns(*verify.IGNORED_NAMES, "claude-subagent.md"))
            (stage / "SKILL.md").write_text(skill_text, encoding="utf-8")
            stage.chmod(0o755)
            _swap_in(stage, dest)
        except BaseException:
            shutil.rmtree(stage, ignore_errors=True)
            raise
        done.append(f"skill  -> {dest}  (say what you want, or type /{name})")
        code = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*")
                      if p.is_file() and (p.suffix.lower() in CODE_SUFFIXES or p.stat().st_mode & 0o111))
        if code:
            done.append(f"         it ships {len(code)} script(s), written from video transcripts. Read them "
                        f"before you let it run them: {', '.join(code[:6])}")
    if agent_plan:
        name, agent_text, tools, dest = agent_plan
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(f".{dest.name}.new")
        try:
            tmp.write_text(agent_text, encoding="utf-8")
            os.replace(tmp, dest)
        except BaseException:
            if tmp.exists():
                tmp.unlink()
            raise
        done.append(f"agent  -> {dest}  (ask for the {name} agent by name; keep {build} where it is, "
                    "the agent reads its depth files from there)")
        done.append(f"         tools it may use: {tools}. Read the file before you rely on it: it was written "
                    "from video transcripts.")
    print("Installed:")
    for line in done:
        print("  " + line)
    return 0
