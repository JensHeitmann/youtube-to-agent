<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/title-dark.svg">
    <img alt="YouTube to Agent" src="docs/assets/title-light.svg" width="100%">
  </picture>
</h1>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/roles-dark.svg">
    <img alt="Turn YouTube into an SEO expert, a social media manager, an SDR, a media buyer, a recruiter, a copywriter, a video editor, a support rep, a 3D artist or an animation director" src="docs/assets/roles-light.svg" width="100%">
  </picture>
</p>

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

A playlist or a whole channel works the same way.

## What it does

1. Reads every video start to finish, including the settings shown on screen.
2. Keeps the steps, settings and rules the teacher uses, across every video.
3. Builds your skill or agent, tests it and installs it, ready to use.
4. Tags each rule to its video and minute `[S2 4:12]`, so you can check it.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/pipeline-dark.svg">
    <img alt="Links become a corpus, then notes, then a cited core, then a skill or an agent, which is checked, cold tested and installed" src="docs/assets/pipeline-light.svg" width="100%">
  </picture>
</p>

## Skill or agent: what you get

| | Skill | Agent |
|---|---|---|
| The videos teach | a procedure: steps, settings, checklists | judgement: reviewing, auditing, deciding |
| You get | a playbook your AI follows, step by step | an expert reviewer you can paste into any AI chat |
| Example | "Model a desk in Blender" | "Review this shot and tell me what to fix first" |

## Two roles, already trained

Each learned from under 40 minutes of YouTube and cites the minute behind its rules.

<p align="center">
  <a href="examples/blender-modeling-basics"><img alt="A desk scene built in Blender, starting from one cube. The cube is scaled, cut, extruded and bevelled into a desk, then a chair, monitor, lamp, bookshelf and studio light are added. A tag on each caption names the lesson and minute the move came from" src="docs/assets/example-studio.gif" width="100%"></a>
</p>

**3D Artist.** Trained on 8 Blender lessons, 22 minutes of video. Its modeling moves turn one cube into a desk, then build out the scene. Each tag is the lesson and minute the move came from.

<p align="center">
  <a href="examples/animation-reviewer"><img alt="The same character jump twice, side by side. Before: no anticipation, even timing, a frozen landing. After: anticipation, a faster fall, then squash, hold and settle" src="docs/assets/example-jump.gif" width="100%"></a>
</p>

**Animation Director.** Trained on 2 animation videos, 37 minutes. It reviewed a stiff character jump and named timing as the first fix. Here is the jump before and after its notes.

## Your next eight hires

Pick the best teacher for the job. Your agent learns their method and works their way.

<p align="center">
  <a href="docs/recipes.md"><img alt="SEO Expert, an AI agent to train on site audit walkthroughs and keyword research. It picks the keywords worth a new page, writes a content brief for each writer and flags pages that slipped in rankings. You get a ranked fix list for the week" src="docs/assets/role-seo-expert.svg" width="400"></a>
  <a href="docs/recipes.md"><img alt="Social Media Manager, an AI agent to train on hook breakdowns and content calendar builds. It plans next week's posting calendar, rewrites each hook for every platform and reads last week's posts for the winners. You get a full week of posts, ready to go" src="docs/assets/role-social-media-manager.svg" width="400"></a>
  <a href="docs/recipes.md"><img alt="Sales Development Rep, an AI agent to train on cold call role-plays and outbound teardowns. It researches each account before outreach, drafts the three-touch email sequence and preps call openers and objection replies. You get a call list with talk tracks" src="docs/assets/role-sales-development-rep.svg" width="400"></a>
  <a href="docs/recipes.md"><img alt="Media Buyer, an AI agent to train on ad account audits and campaign build-alongs. It audits the ad account for wasted spend, plans the next round of creative tests and picks which ads to cut and to scale. You get a test plan with budget calls" src="docs/assets/role-media-buyer.svg" width="400"></a>
  <a href="docs/recipes.md"><img alt="Recruiter, an AI agent to train on sourcing tutorials and interview frameworks. It writes job posts that name the real work, screens resumes against the scorecard and builds the question set for each round. You get a shortlist with screening notes" src="docs/assets/role-recruiter.svg" width="400"></a>
  <a href="docs/recipes.md"><img alt="Copywriter, an AI agent to train on sales page breakdowns and email critiques. It writes five headlines per page, drafts the weekly email to your list and rewrites the ad that is losing. You get three angles ready to test" src="docs/assets/role-copywriter.svg" width="400"></a>
  <a href="docs/recipes.md"><img alt="Video Editor, an AI agent to train on editing tutorials and pacing breakdowns. It picks the best take of every line, marks where b-roll and captions go and finds the short clips in a long video. You get a timestamped cut list per video" src="docs/assets/role-video-editor.svg" width="400"></a>
  <a href="docs/recipes.md"><img alt="Customer Support Rep, an AI agent to train on help desk walkthroughs and ticket teardowns. It answers tickets in your house tone, turns repeat questions into help docs and escalates the tickets a human must see. You get reply drafts for the whole queue" src="docs/assets/role-customer-support-rep.svg" width="400"></a>
</p>

Start with one: [install](#install), then give it one video from the best teacher for that role. The words to say: [recipes](docs/recipes.md).

## More

1. [Install options and commands](docs/install.md)
2. [How it works](docs/how-it-works.md)
3. [Questions](docs/faq.md)
4. [Troubleshooting](skills/youtube-to-agent/references/troubleshooting.md)
5. [The skill itself](skills/youtube-to-agent/SKILL.md)

The videos belong to the people who made them. A build carries the method, short quotes and links back, never the transcripts. [Is this allowed?](docs/faq.md#is-this-allowed)

Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org), [Whisper](https://github.com/openai/whisper), [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [uv](https://github.com/astral-sh/uv) and [Earshot](https://github.com/Leonxlnx/earshot). Setup installs each one from its own source, under its own licence. Examples are distilled from videos by the Blender Foundation and Jean-Denis Haas, published under Creative Commons Attribution. YouTube is a trademark of Google LLC. This project is not affiliated with YouTube or Google.

[MIT](LICENSE) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

**Next:** install it, then give it one video from the best teacher for the role you need first.
