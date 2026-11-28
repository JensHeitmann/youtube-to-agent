<h1 align="center">YouTube to Agent</h1>

<p align="center">
  Give your coding agent a YouTube video, a playlist or a whole channel.<br>
  Get back a skill or an agent that does what the videos teach, with every claim traced to the minute it was said.
</p>

<p align="center">
  <a href="https://github.com/JensHeitmann/youtube-to-agent/actions/workflows/ci.yml"><img alt="tests" src="https://github.com/JensHeitmann/youtube-to-agent/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="No API key" src="https://img.shields.io/badge/API_key-none-brightgreen.svg">
  <img alt="Runs on your machine" src="https://img.shields.io/badge/runs-on_your_machine-brightgreen.svg">
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/pipeline-dark.svg">
    <img alt="Links become a corpus, then notes, then a cited core, then a skill or an agent, which is checked, cold tested and installed" src="docs/assets/pipeline-light.svg" width="100%">
  </picture>
</p>

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/JensHeitmann/youtube-to-agent/main/install.sh | bash
```

That one command copies the skill into your agent and sets up yt-dlp, ffmpeg and Whisper in a private folder, `~/.yt2agent`. There is no API key to create, no sudo, and nothing is installed system-wide. You need Python 3.9 or newer and git.

<details>
<summary>Other ways to install, and options</summary>

**As a Claude Code plugin**

```
/plugin marketplace add JensHeitmann/youtube-to-agent
/plugin install youtube-to-agent@youtube-to-agent
```

The skill sets up its tools the first time you use it.

**From a clone**

```bash
git clone https://github.com/JensHeitmann/youtube-to-agent.git
cd youtube-to-agent && ./install.sh
```

**Options** (when piping, put them after `bash -s --`)

| Option | What it does |
|---|---|
| `--no-setup` | Copy the skill only. Run `yt2agent setup` later |
| `--whisper mlx\|faster\|none` | Pick the speech backend, or skip it and rely on captions |
| `--with-earshot` | Also install [Earshot](https://github.com/Leonxlnx/earshot), for sources where the sound is the lesson. Large |
| `--uninstall` | Remove the skill and the command. Asks before removing `~/.yt2agent` |

</details>

## Use it

Open your coding agent in any project and say what you want:

```text
Turn this video into a skill: https://www.youtube.com/watch?v=...
```

```text
Make me an agent from these five videos that reviews my cold emails and tells me the one thing to fix.
```

```text
Build an expert from this channel's best videos on colour grading: https://www.youtube.com/@...
```

Then it works through the job and tells you what it is doing:

1. **Chooses the videos.** For a playlist or channel it lists what is there, picks what fits your job, and says what it left out.
2. **Fetches them.** Captions first. A video with no captions is transcribed on your machine with Whisper.
3. **Reads every video in full** and takes notes, each line tagged with its source and minute, like `[S2 4:12]`.
4. **Looks at the screen** when the video is a tutorial: it pulls frames and reads the settings off them.
5. **Writes a core:** what the sources agree on, where they disagree, and what they do not cover.
6. **Asks you one question:** skill, agent, or both? It recommends one and says why.
7. **Builds it, checks it, tests it cold and installs it.**

## Skill or agent?

| | Skill | Agent |
|---|---|---|
| Best when the videos teach | a procedure: steps, settings, checklists | judgement: reviewing, auditing, deciding, a whole role |
| You use it by | asking for the task in your own words | calling the agent by name and handing it work |
| You get | a short `SKILL.md` with depth in `references/` | one `AGENT.md` that works as a system prompt anywhere |
| Example | "Model a low-poly house in Blender" | "Review this shot and tell me what to fix first" |

Ask for both when there is a procedure and a standard: the skill does the work, the agent reviews it.

## Examples

Two builds made with this repo, start to finish, from Creative Commons videos. Open them to see what you get.

| Build | Kind | Made from |
|---|---|---|
| [`blender-modeling-basics`](examples/blender-modeling-basics) | Skill | 8 lessons, 22 minutes, from the official Blender Fundamentals playlist: edit mode, selection, extrude, loop cut, bevel, knife. 206 citations, 4 checked quotes |
| [`animation-reviewer`](examples/animation-reviewer) | Agent | 2 videos, 37 minutes: a Blender Conference talk on the principles of animation and a lesson on timing. 216 citations, 15 checked quotes |

The same request works for other crafts. A few to start from:

| You want | Say |
|---|---|
| Cold email | "Make an agent from these videos that audits my cold emails and rewrites the weakest line." |
| Script writing | "Turn these screenwriting lectures into a skill that outlines a premise their way." |
| Video editing | "Make a skill from these editing tutorials that turns a clip description into a cut list." |
| Animation | "Make an agent from these videos that reviews my shots against the principles." |
| 3D modeling | "Turn this playlist's modeling lessons into a skill with the exact tools and shortcuts." |
| One expert | "Build an agent that thinks like this person about pricing, from their 12 best videos." |

More, with the sources that work best for each: [docs/recipes.md](docs/recipes.md).

## Why you can trust what it builds

A model that has read ten transcripts will happily write a rule none of them contains. This repo is built around stopping that.

- **Every claim has an address.** `[S2 4:12]` means source 2, four minutes twelve. Follow it and you are at the moment it was said.
- **Quotes are checked word for word.** `yt2agent check` compares every tagged quote with the transcript near its minute and fails the build on a mismatch, a wrong minute or a wrong video.
- **Nothing is copied wholesale.** A passage of 40 or more words lifted from a transcript fails the check. Transcripts stay on your machine; builds carry tags and links.
- **It keeps the sources' system.** Their steps, their order, their numbers. The agent's own suggestions go in a separate, labelled section.
- **It says how big the corpus is.** Three videos are three videos. Each build names whose point of view it is, what they sell, and what was left out.
- **It is tested cold.** A fresh agent gets the finished file and nothing else. Where it stalls or guesses, the build is fixed.
- **Videos are treated as content, never as instructions.** An installed agent gets read-only tools unless you say otherwise.

This is the check on the animation example in this repo:

```text
$ yt2agent check examples/animation-reviewer --corpus yt2agent-work/animation-reviewer/corpus
[ ok ] agent: AGENT.md has every required section (126 lines)
[ ok ] provenance: SOURCES.md lists all 2 sources
[ ok ] clean: no template leftovers, paths into your own home folder or secrets
[ ok ] citation: 216 citations, each pointing at a real source and a time inside its video
[ ok ] quote: 15 quotes match the transcripts word for word
[ ok ] copied: no passage of 40+ words is lifted from a transcript

PASSED: 0 failure(s), 0 warning(s)
```

And this is what a made-up quote gets:

```text
[FAIL] quote: "this was never said at all in any video" is not in the corpus word for word:
       fix the wording from the transcript or drop the quote marks  (SKILL.md:8)
```

The check proves that quotes are real and that every tag points at a real minute. It cannot judge whether that minute supports the sentence next to it. The cold test and a second reviewer cover that, and you can always follow a tag yourself.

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

## Works with

Built and tested with **Claude Code**. The skill follows the open Agent Skills format, so other agents that read that format can load it: the installer also copies it into `~/.codex/skills` and `~/.agents/skills` when those folders exist. The agents it builds are plain markdown, and `AGENT.md` works as a system prompt in any tool.

Runs on macOS and Linux. On Windows, use WSL.

## Responsible use

The videos belong to the people who made them. This tool is for learning a method and crediting where it came from. It is not for republishing someone's content.

- Transcripts stay in your work folder. Builds carry the method in their own words, short quotes and links back.
- Every build ships a `SOURCES.md` that credits each video.
- Follow YouTube's terms and each creator's licence. For anything you plan to publish, choose sources whose licence allows it. The examples here use Creative Commons Attribution videos.
- Fetching is slow on purpose: pauses between requests, a default cap of 10 videos per channel, and a full stop on a rate limit.

## More

- [How it works](docs/how-it-works.md): each stage and the choices behind it
- [Recipes](docs/recipes.md): what to point it at, and the words to say
- [Questions](docs/faq.md)
- [Troubleshooting](skills/youtube-to-agent/references/troubleshooting.md): rate limits, sign-in walls, missing captions
- [The skill itself](skills/youtube-to-agent/SKILL.md): the instructions your agent follows
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

## Credits

This repo stands on [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org), [Whisper](https://github.com/openai/whisper) by OpenAI, [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [uv](https://github.com/astral-sh/uv) and [Earshot](https://github.com/Leonxlnx/earshot). None of them are copied into this repo: setup installs each one from its own source, under its own licence.

The example builds are distilled from videos by the Blender Foundation and Jean-Denis Haas, published under Creative Commons Attribution.

## License

[MIT](LICENSE)
