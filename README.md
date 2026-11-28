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

A playlist or a channel works the same way.

## What it does

1. Reads every video in full. It uses the captions, and transcribes on your machine when there are none.
2. Pulls out the method: the steps, the settings and the rules.
3. Writes the skill or the agent, tests it and installs it.
4. Tags every rule with the video and the minute it came from: `[S2 4:12]` means video 2, 4 minutes 12 seconds in.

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

## Examples

**A table, from 8 Blender lessons.** The skill gave seven steps. A script ran them in Blender, with sizes we picked. This is the result.

<p align="center">
  <a href="examples/blender-modeling-basics"><img alt="A four-legged table rendered in Blender by a script that does the seven steps in order" src="docs/assets/example-table.png" width="400"></a>
  <a href="examples/blender-modeling-basics"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/example-steps-dark.svg"><img alt="The seven steps the skill gave for a four-legged table, each tagged with the lesson and the minute it came from" src="docs/assets/example-steps-light.svg" width="400"></picture></a>
</p>

**A shot review, from 2 animation videos.** Given a jump described in words, the agent scored it and named the one thing to fix first.

<p align="center">
  <a href="examples/animation-reviewer"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/example-scorecard-dark.svg"><img alt="The agent's scorecard for the jump: nine lines weak, three with nothing to judge, one strong" src="docs/assets/example-scorecard-light.svg" width="400"></picture></a>
  <a href="examples/animation-reviewer"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/example-fix-dark.svg"><img alt="The one fix first, the timing: a shorter fall, a held landing and a settle to end on, shown as the jump before and after" src="docs/assets/example-fix-light.svg" width="400"></picture></a>
</p>

**More to try.** Ideas for requests. We have not built these.

<p align="center">
  <a href="docs/recipes.md"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/example-ask-cold-email-dark.svg"><img alt="Cold email, as an agent. Say: make me an agent that audits my cold emails. Then paste a draft and get the one change most likely to raise replies, with the rewrite" src="docs/assets/example-ask-cold-email-light.svg" width="400"></picture></a>
  <a href="docs/recipes.md"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/example-ask-script-writing-dark.svg"><img alt="Script writing, as a skill. Say: turn these screenwriting lectures into a skill. Then give it a premise and get a beat outline in the method these teachers use" src="docs/assets/example-ask-script-writing-light.svg" width="400"></picture></a>
  <a href="docs/recipes.md"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/example-ask-video-editing-dark.svg"><img alt="Video editing, as a skill. Say: make a skill from these editing tutorials. Then describe a talking-head clip and get the cut list" src="docs/assets/example-ask-video-editing-light.svg" width="400"></picture></a>
  <a href="docs/recipes.md"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/example-ask-hooks-dark.svg"><img alt="Short-form hooks, as an agent. Say: build a hook reviewer from this channel's videos about openings. Then paste your first three lines and get a verdict and a fix" src="docs/assets/example-ask-hooks-light.svg" width="400"></picture></a>
</p>

The full requests, word for word: [recipes](docs/recipes.md).

## More

1. [Install options and commands](docs/install.md)
2. [How it works](docs/how-it-works.md)
3. [Questions](docs/faq.md)
4. [Troubleshooting](skills/youtube-to-agent/references/troubleshooting.md)
5. [The skill itself](skills/youtube-to-agent/SKILL.md)

The videos belong to the people who made them. A build carries the method, short quotes and links back, never the transcripts. [Is this allowed?](docs/faq.md#is-this-allowed)

Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org), [Whisper](https://github.com/openai/whisper), [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [uv](https://github.com/astral-sh/uv) and [Earshot](https://github.com/Leonxlnx/earshot). Setup installs each one from its own source, under its own licence. Examples are distilled from videos by the Blender Foundation and Jean-Denis Haas, published under Creative Commons Attribution. YouTube is a trademark of Google LLC. This project is not affiliated with YouTube or Google.

[MIT](LICENSE) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

**Next:** paste the install line, then give Claude Code one video link.
