# Install and commands

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/JensHeitmann/youtube-to-agent/main/install.sh | bash
```

That one command copies the skill into your agent and sets up yt-dlp, ffmpeg and Whisper in a private folder, `~/.yt2agent`. There is no API key to create, no sudo, and nothing is installed system-wide. You need Python 3.9 or newer and git.

### As a Claude Code plugin

```
/plugin marketplace add JensHeitmann/youtube-to-agent
/plugin install youtube-to-agent@youtube-to-agent
```

The skill sets up its tools the first time you use it.

### From a clone

```bash
git clone https://github.com/JensHeitmann/youtube-to-agent.git
cd youtube-to-agent && ./install.sh
```

### Options

When piping, put them after `bash -s --`.

| Option | What it does |
|---|---|
| `--no-setup` | Copy the skill only. Run `yt2agent setup` later |
| `--whisper mlx\|faster\|none` | Pick the speech backend, or skip it and rely on captions |
| `--with-earshot` | Also install [Earshot](https://github.com/Leonxlnx/earshot), for sources where the sound is the lesson. Large |
| `--uninstall` | Remove the skill and the command. Asks before removing `~/.yt2agent` |

## What gets installed

Everything lives in one folder, `~/.yt2agent`: the tools, the speech model, and uv when setup had to fetch it. Delete the folder and it is gone.

| Tool | Used for | Notes |
|---|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Captions, details, audio and video from YouTube | Always installed, in a private Python environment |
| [ffmpeg](https://ffmpeg.org) | Frames and audio | Your own copy is used if you have one. Otherwise a private copy is installed |
| Whisper | Transcribing videos that have no captions | [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) on Apple Silicon, [faster-whisper](https://github.com/SYSTRAN/faster-whisper) elsewhere. The speech model downloads on first use |
| [deno](https://deno.com) | yt-dlp needs a JavaScript runtime | Only if you have none of deno, node or bun |
| [uv](https://github.com/astral-sh/uv) | Creates the private Python environment | Only if it is missing |
| [Earshot](https://github.com/Leonxlnx/earshot) | Describing what audio sounds like | Optional: `--with-earshot` |

No hosted model is involved. Captions, local Whisper and frames read by your own agent cover the job, so nothing is uploaded and there is no key to manage. Expect about 3 GB on Apple Silicon: 1.4 GB of tools, and a 1.5 GB speech model that downloads the first time a video has no captions.

## The command line tool

The skill drives a small tool, `yt2agent`. You can run it yourself too.

| Command | What it does |
|---|---|
| `yt2agent doctor` | Says what is installed and what is missing |
| `yt2agent setup` | Installs or updates yt-dlp, ffmpeg and Whisper in `~/.yt2agent` |
| `yt2agent list <channel or playlist>` | Lists videos without downloading, with filters |
| `yt2agent fetch <links> --out <folder>` | Transcripts and details into a corpus folder. Stops and resumes cleanly |
| `yt2agent frames S2 --corpus <folder>` | Contact sheets and stills from a visual source |
| `yt2agent find "<phrase>" --corpus <folder>` | Where a phrase is said: source and minute |
| `yt2agent phrases --corpus <folder>` | Phrases that recur across sources |
| `yt2agent scaffold skill\|agent <name>` | Starts a build from the templates |
| `yt2agent check <build> --corpus <folder>` | Verifies quotes, citations, copied passages and leftovers |
| `yt2agent install <build>` | Installs a finished build into Claude Code |

## Works with

Built and tested with **Claude Code**. The skill follows the open Agent Skills format, so other agents that read that format can load it: the installer also copies it into `~/.codex/skills` and `~/.agents/skills` when those folders exist. The agents it builds are plain markdown, and `AGENT.md` works as a system prompt in any tool.

Runs on macOS and Linux. On Windows, use WSL.
