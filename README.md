<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/title-dark.svg">
    <img alt="YouTube to Agent" src="docs/assets/title-light.svg" width="100%">
  </picture>
</h1>

<p align="center">
  Give your coding agent YouTube videos. Get back a skill or an agent that does what they teach,<br>
  with every rule traced to the minute it was said.
</p>

<p align="center">
  <a href="https://github.com/JensHeitmann/youtube-to-agent/actions/workflows/ci.yml"><img alt="tests" src="https://github.com/JensHeitmann/youtube-to-agent/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="No API key" src="https://img.shields.io/badge/API_key-none-brightgreen.svg">
  <img alt="Runs on your machine" src="https://img.shields.io/badge/runs-on_your_machine-brightgreen.svg">
</p>

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/JensHeitmann/youtube-to-agent/main/install.sh | bash
```

No API key. No sudo. Built for Claude Code. Needs Python 3.9+ and git, on macOS or Linux. About 3 GB on Apple Silicon with the speech model.

## Use

1. Open Claude Code in any project.
2. Paste: `Turn this video into a skill: https://www.youtube.com/watch?v=...`
3. Once it has read the videos, answer one question: skill, agent, or both?

It reads every video in full, builds the file, checks it and installs it. A playlist or a channel works the same way.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/pipeline-dark.svg">
    <img alt="Links become a corpus, then notes, then a cited core, then a skill or an agent, which is checked, cold tested and installed" src="docs/assets/pipeline-light.svg" width="100%">
  </picture>
</p>

## Skill or agent?

| | Skill | Agent |
|---|---|---|
| The videos teach | a procedure: steps, settings, checklists | judgement: reviewing, auditing, deciding |
| You get | a short `SKILL.md` with depth in `references/` | one `AGENT.md` that works as a system prompt anywhere |
| Example | "Model a low-poly house in Blender" | "Review this shot and tell me what to fix first" |

## Why trust it

- **Every claim has an address.** `[S2 4:12]` means source 2, four minutes twelve.
- **Quotes are checked word for word.** A quote that is not in the transcript fails the build.
- **Nothing is copied wholesale.** 40 or more lifted words fail the build.
- **It is tested cold.** A fresh agent gets the finished file and nothing else.
- **The video work runs on your machine.** Captions, transcription and frames are local. No extra model, no video uploaded.

```text
[FAIL] quote: "this was never said at all in any video" is not in the corpus word for word
```

The check proves a quote is real and a tag points at a real minute. It cannot judge whether that minute supports the sentence next to it, so follow the tag when it matters.

## Examples

| Build | Kind | Made from |
|---|---|---|
| [`blender-modeling-basics`](examples/blender-modeling-basics) | Skill | 8 lessons, 22 minutes. 206 citations |
| [`animation-reviewer`](examples/animation-reviewer) | Agent | 2 videos, 37 minutes. 216 citations |

Cold email, script writing, video editing and more, with the words to say: [recipes](docs/recipes.md).

## More

1. [Install options and commands](docs/install.md)
2. [How it works](docs/how-it-works.md)
3. [Questions](docs/faq.md)
4. [Troubleshooting](skills/youtube-to-agent/references/troubleshooting.md)
5. [The skill itself](skills/youtube-to-agent/SKILL.md)

The videos belong to the people who made them. A build carries the method, short quotes and links back, never the transcripts. [Is this allowed?](docs/faq.md#is-this-allowed)

Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org), [Whisper](https://github.com/openai/whisper), [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [uv](https://github.com/astral-sh/uv) and [Earshot](https://github.com/Leonxlnx/earshot). Setup installs each one from its own source, under its own licence. Examples are distilled from videos by the Blender Foundation and Jean-Denis Haas, published under Creative Commons Attribution.

[MIT](LICENSE) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

**Next:** paste the install line, then give Claude Code one video link.
