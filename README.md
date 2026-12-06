<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/title-dark.svg">
    <img alt="YouTube to Agent" src="docs/assets/title-light.svg" width="100%">
  </picture>
</h1>

<p align="center">
  Train an AI agent for a role in your company from the YouTube teachers you trust.<br>
  It cites the video and minute behind every rule.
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

Free. Runs on your own Mac or Linux machine inside Claude Code, with no API key. Requirements: [Install options](docs/install.md).

## Use

1. Open Claude Code.
2. Paste: `Turn these videos into an agent: https://www.youtube.com/watch?v=...`
3. It reads the videos, then asks one thing: skill, agent or both?

A playlist or a whole channel works the same way. What to say for each kind of build: [recipes](docs/recipes.md).

## What it does

1. Reads every video start to finish, including the settings shown on screen.
2. Keeps the steps, settings and rules the teacher uses, across every video.
3. Builds your skill or agent, tests it and installs it, ready to use.
4. Tags each rule to its video and minute `[S2 4:12]`, so you can check it.

<p align="center">
  <img alt="Links become a corpus, then notes, then a cited core, then a skill or an agent, which is checked, cold tested and installed" src="docs/assets/pipeline.svg" width="100%">
</p>

## What you get

| | Skill | Agent |
|---|---|---|
| The videos teach | a procedure: steps, settings, checklists | judgement: reviewing, auditing, deciding |
| You get | a playbook your AI follows, step by step | an expert reviewer you can paste into any AI chat |
| You ask it | "Do this the way they teach it" | "Review this and tell me what to fix first" |

<p align="center">
  <img alt="A skill holds a description, the job, numbered steps that each end on Done when, rules, a fixed reply and its references. An agent holds a role, a prime directive, a first move, a standard, a report and a hand-off. Ask for both and the skill makes the work, the agent reviews it, and one fix goes back to the skill" src="docs/assets/build.svg" width="100%">
</p>

Every build follows one [house style](skills/youtube-to-agent/references/house-style.md), adapted from the skill collections of [Matt Pocock](https://github.com/mattpocock/skills), [Garry Tan](https://github.com/garrytan/gstack) and [Lauren Tan](https://github.com/cursor/plugins/tree/main/pstack). Claude loads it when your request matches its description, and every answer comes back in the same shape.

## Every rule has a receipt

<p align="center">
  <img alt="A rule in the build carries a tag like S2 4:12. SOURCES.md says S2 is the second video and links to it. The transcript has the same words at 4:12. The check confirms quotes and tags, and the skill installs a build only after it passes" src="docs/assets/trail.svg" width="100%">
</p>

Ask the build where a rule came from and it points to the minute. Anything it says beyond the videos is labelled as its own.

## More

1. [Install options and commands](docs/install.md)
2. [How it works](docs/how-it-works.md)
3. [Questions](docs/faq.md)
4. [Troubleshooting](skills/youtube-to-agent/references/troubleshooting.md)
5. [The skill itself](skills/youtube-to-agent/SKILL.md)

The videos belong to the people who made them. A build carries the method, short quotes and links back, never the transcripts. [Is this allowed?](docs/faq.md#is-this-allowed)

Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org), [Whisper](https://github.com/openai/whisper), [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [uv](https://github.com/astral-sh/uv) and [Earshot](https://github.com/Leonxlnx/earshot). Setup installs each one from its own source, under its own licence. YouTube is a trademark of Google LLC. This project is not affiliated with YouTube or Google.

[MIT](LICENSE) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

**Next:** install it, then give it one video from the best teacher for the role you need first.
