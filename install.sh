#!/usr/bin/env bash
# youtube-to-agent installer
#
#   curl -fsSL https://raw.githubusercontent.com/JensHeitmann/youtube-to-agent/main/install.sh | bash
#
# What it does, in order:
#   1. Gets the repo (or uses the checkout this script sits in).
#   2. Copies the skill into ~/.claude/skills, and into ~/.codex/skills and ~/.agents/skills
#      when those folders already exist.
#   3. Links the `yt2agent` command into ~/.local/bin.
#   4. Runs `yt2agent setup`: yt-dlp, Whisper and, if your system has none, ffmpeg, all inside
#      ~/.yt2agent. No API key, no sudo, nothing installed system-wide.
#
# Options (when piping, put them after `bash -s --`):
#   --no-setup        copy the skill only; run `yt2agent setup` later
#   --with-earshot    also install Earshot, for sources where the sound is the lesson (large)
#   --whisper NAME    auto (default) | mlx | faster | none
#   --ref NAME        branch or tag to install (default: main)
#   --uninstall       remove the skill and the command; asks before removing ~/.yt2agent
#   --yes             answer yes to the uninstall question
#   -h, --help        show this text
set -euo pipefail

REPO_URL="${YT2AGENT_REPO:-https://github.com/JensHeitmann/youtube-to-agent.git}"
SKILL="youtube-to-agent"
TOOL_HOME="${YT2AGENT_HOME:-$HOME/.yt2agent}"
BIN_DIR="${YT2AGENT_BIN_DIR:-$HOME/.local/bin}"

ref="main"
do_setup=1
uninstall=0
assume_yes=0
setup_args=()

say()  { printf '%s\n' "$*"; }
step() { printf '\n==> %s\n' "$*"; }
die()  { printf 'install.sh: %s\n' "$*" >&2; exit 1; }

usage() { sed -n '2,22p' "${BASH_SOURCE[0]:-$0}" 2>/dev/null | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --no-setup)     do_setup=0 ;;
    --with-earshot) setup_args+=("--with-earshot") ;;
    --whisper)      [ $# -ge 2 ] || die "--whisper needs a value"; setup_args+=("--whisper" "$2"); shift ;;
    --ref)          [ $# -ge 2 ] || die "--ref needs a value"; ref="$2"; shift ;;
    --uninstall)    uninstall=1 ;;
    --yes|-y)       assume_yes=1 ;;
    -h|--help)      usage; exit 0 ;;
    *)              die "unknown option: $1 (try --help)" ;;
  esac
  shift
done

# Every agent that reads skills from a folder. Claude Code always; the others only if present.
skill_parents() {
  printf '%s\n' "$HOME/.claude/skills"
  [ -d "$HOME/.codex" ]  && printf '%s\n' "$HOME/.codex/skills"
  [ -d "$HOME/.agents" ] && printf '%s\n' "$HOME/.agents/skills"
  return 0
}

is_our_skill() {  # a folder is only ever replaced or removed when it is this skill
  [ -f "$1/SKILL.md" ] && grep -q "^name: $SKILL\$" "$1/SKILL.md"
}

is_our_command() {  # the command link is only replaced or removed when it points at this tool
  [ -L "$1" ] || return 1
  case "$(readlink "$1")" in */"$SKILL"/scripts/yt2agent) return 0 ;; esac
  return 1
}

is_tool_home() {  # marked as ours, or made by a version from before the marker file
  [ -f "$1/.yt2agent-home" ] && return 0
  is_our_skill "$1/src/skills/$SKILL" && return 0
  [ -f "$1/venv/pyvenv.cfg" ] && grep -q '"whisper_backend"' "$1/config.json" 2>/dev/null
}

# ------------------------------------------------------------------ uninstall

if [ "$uninstall" -eq 1 ]; then
  step "Removing the skill"
  while IFS= read -r parent; do
    dest="$parent/$SKILL"
    if [ -L "$dest" ]; then
      say "  left $dest alone: it is a link this installer did not make (a development setup)"
    elif [ -d "$dest" ]; then
      if is_our_skill "$dest"; then rm -r "$dest"; say "  removed $dest"
      else say "  left $dest alone: it does not look like this skill"; fi
    fi
  done < <(skill_parents)

  link="$BIN_DIR/yt2agent"
  if is_our_command "$link"; then rm "$link"; say "  removed $link"
  elif [ -e "$link" ] || [ -L "$link" ]; then say "  left $link alone: it does not point at this tool"; fi

  if [ -d "$TOOL_HOME" ]; then
    # Only a folder this tool marked as its own is ever removed, and never a home or root folder.
    real_home="$(cd "$TOOL_HOME" && pwd -P)"
    if ! is_tool_home "$TOOL_HOME" || [ "$real_home" = "/" ] || [ "$real_home" = "$(cd "$HOME" && pwd -P)" ]; then
      say "  left $TOOL_HOME alone: it is not marked as the yt2agent tool home"
    else
      size="$(du -sh "$TOOL_HOME" 2>/dev/null | cut -f1 || true)"
      answer="n"
      if [ "$assume_yes" -eq 1 ]; then
        answer="y"
      elif [ -r /dev/tty ] && [ -w /dev/tty ]; then
        printf 'Remove the tool home %s (%s: yt-dlp, Whisper and its speech model)? [y/N] ' "$TOOL_HOME" "${size:-?}" > /dev/tty
        read -r answer < /dev/tty || answer="n"
      fi
      case "$answer" in
        y|Y|yes|YES) rm -r "$TOOL_HOME"; say "  removed $TOOL_HOME" ;;
        *)           say "  kept $TOOL_HOME. Remove it yourself with: rm -r \"$TOOL_HOME\"" ;;
      esac
    fi
  fi
  say ""
  say "Uninstalled. Skills and agents you built with it are untouched."
  exit 0
fi

# -------------------------------------------------------------------- install

command -v python3 >/dev/null 2>&1 || die "python3 is required (3.9 or newer). Install it, then run this again."
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || die "python3 is older than 3.9. Install a newer Python, then run this again."

step "Getting youtube-to-agent"
script_dir=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi
if [ -n "$script_dir" ] && [ -f "$script_dir/skills/$SKILL/SKILL.md" ]; then
  src="$script_dir"
  say "  using this checkout: $src"
else
  command -v git >/dev/null 2>&1 || die "git is required to download the repo. Install git, then run this again."
  src="$TOOL_HOME/src"
  if [ -d "$TOOL_HOME" ] && ! is_tool_home "$TOOL_HOME" && [ -n "$(ls -A "$TOOL_HOME" 2>/dev/null)" ]; then
    die "$TOOL_HOME already holds other files, so it will not be used as the tool home. Point YT2AGENT_HOME at an empty folder, or unset it."
  fi
  mkdir -p "$TOOL_HOME"
  [ -f "$TOOL_HOME/.yt2agent-home" ] || printf 'The yt2agent tool home. Everything in here can be rebuilt with: yt2agent setup\n' > "$TOOL_HOME/.yt2agent-home"
  if [ -d "$src/.git" ]; then
    git -C "$src" fetch --quiet --depth 1 origin "$ref"
    git -C "$src" checkout --quiet --detach FETCH_HEAD
    say "  updated $src to $ref"
  else
    [ ! -e "$src" ] || die "$src exists but is not a git checkout. Move it aside, then run this again."
    git clone --quiet --depth 1 --branch "$ref" "$REPO_URL" "$src"
    say "  downloaded to $src"
  fi
fi
[ -f "$src/skills/$SKILL/SKILL.md" ] || die "the skill is missing from $src"

step "Installing the skill"
first_dest=""
while IFS= read -r parent; do
  dest="$parent/$SKILL"
  mkdir -p "$parent"
  if [ -L "$dest" ]; then
    say "  $dest is a link (a development setup); left as it is"
    [ -n "$first_dest" ] || first_dest="$dest"
    continue
  fi
  if [ -e "$dest" ] && ! is_our_skill "$dest"; then
    die "$dest exists and is not this skill. Move it aside, then run this again."
  fi
  stage="$(mktemp -d "$parent/.$SKILL.new.XXXXXX")"
  cp -R "$src/skills/$SKILL/." "$stage/"
  find "$stage" -type d -name '__pycache__' -prune -exec rm -r {} +
  chmod 755 "$stage" "$stage/scripts/yt2agent"
  if [ -d "$dest" ]; then
    old="$(mktemp -d "$parent/.$SKILL.old.XXXXXX")"
    mv "$dest" "$old/"
    mv "$stage" "$dest"
    rm -r "$old"
    say "  updated   $dest"
  else
    mv "$stage" "$dest"
    say "  installed $dest"
  fi
  [ -n "$first_dest" ] || first_dest="$dest"
done < <(skill_parents)

step "Linking the yt2agent command"
tool="$first_dest/scripts/yt2agent"
link="$BIN_DIR/yt2agent"
mkdir -p "$BIN_DIR"
if { [ -e "$link" ] || [ -L "$link" ]; } && ! is_our_command "$link"; then
  say "  $link exists and does not point at this tool; left as it is. The tool is at: $tool"
else
  ln -sfn "$tool" "$link"
  say "  $link -> $tool"
fi
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) say "  note: $BIN_DIR is not on your PATH. The skill calls the tool by its full path, so nothing is"
     say "        broken. To type \`yt2agent\` yourself, add this line to your shell profile:"
     say "        export PATH=\"$BIN_DIR:\$PATH\"" ;;
esac

if [ "$do_setup" -eq 1 ]; then
  step "Setting up yt-dlp, ffmpeg and Whisper in $TOOL_HOME (no API key)"
  "$tool" setup --bootstrap-uv ${setup_args[@]+"${setup_args[@]}"} \
    || die "setup did not finish. Fix what it reported above, then run: $tool setup"
else
  say ""
  say "Skipped setup. Run it when you are ready: $tool setup"
fi

cat <<'DONE'

Done. Open your coding agent in any project and say:

    Turn this video into a skill: https://www.youtube.com/watch?v=...

or hand it a playlist or a channel and ask for an agent. It will read the videos,
write a cited core, and ask whether you want a skill or an agent.

Remove everything later with:  install.sh --uninstall
DONE
