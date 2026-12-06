# How it works

The repo has two parts. The **skill** is a set of instructions your agent follows. The **tool** (`yt2agent`) does the mechanical work the agent should not improvise: downloading, transcribing, pulling frames, checking quotes.

Your agent does the reading and the thinking. The tool makes sure it read the real thing and quoted it correctly.

## The stages

### 1. Links

You hand over a video, several videos, a playlist, a channel, or a text file of links. For a playlist or channel the agent lists what is there first, picks the videos that fit the job, and writes down what it left out and why. The default is 8 to 15 videos. Past 20 it tells you the count and the hours and waits for a yes.

### 2. Corpus

```
yt2agent-work/<job>/corpus/
  corpus.json                 what was fetched, with flags
  SOURCE-MAP.md               the same, readable
  sources/S1-<video id>/
    transcript.md             paragraphs with a timestamp each
    transcript.json           the raw timed lines
    meta.json                 title, channel, date, length, chapters
    frames/                   only for visual sources
```

Each video gets a short key: `S1`, `S2`, and so on. Everything later points back with that key and a minute.

**Captions first.** Most videos have them, and reading captions takes a second or two per video. The tool reads a video in the language it is spoken in: captions a person wrote in that language first, then the automatic track in that language. A Spanish video gives a Spanish transcript, and your agent reads it and writes the build in your language. It avoids the translated tracks, because YouTube's "English" track on a dubbed video can be a translation of a translation. If you ask for one with `--lang en`, the source is flagged as a machine translation and its wording cannot be quoted.

**Whisper when there are none.** A video with no captions is transcribed on your machine: `mlx-whisper` on Apple Silicon, `faster-whisper` everywhere else. It is slower, so the agent says so before it starts.

**Frames when the screen matters.** For a screen tutorial the words are half the lesson. The tool makes a contact sheet of the whole video, then full-size stills at the moments the speaker points at the screen ("as you can see", "set this to"), and at any timestamps the agent picked while reading. When a number is both spoken and visible, the visible one wins: captions mishear numbers.

The tool flags sources that need a second look: almost no speech, a machine translation, a video that mostly repeats ones already fetched (a re-upload, or a "full course" cut from its own lessons).

### 3. Notes

The agent reads every transcript from start to finish and writes one notes file per video: claims, steps, named frameworks, numbers, examples, warnings, tools and settings, and what the source is selling. Every line carries its tag, like `[S2 4:12]`, and a grade:

- **shown**: demonstrated on screen or backed by data
- **said**: asserted
- **folklore**: repeated without support

### 4. Core

`CORE.md` is the neutral middle. It is everything the sources teach, organised and cited, before anyone decides what shape the result takes:

- the governing idea and the method, in the sources' own order
- **consensus**, with a count ("5 of 7 sources")
- **disagreements**, with both sides and the rule that settles each one
- single-source points, attributed
- what the sources do **not** cover
- the builder's own suggestions, kept in a separate section

Writing the core first is what lets one corpus become a skill, an agent or both without reading the videos again.

### 5. The question

The agent shows you the core in five lines and asks: **skill, agent, or both?** It recommends one and says why.

- A **skill** when the videos teach a procedure you will run.
- An **agent** when the value is judgement: reviewing, auditing, deciding, working to a standard.
- **Both** when there is a procedure and a standard. The skill does the work and the agent reviews it.

### 6. Build

The tool lays down a template and the agent fills it from the core.

```
my-skill/                       my-agent/
  SKILL.md                        AGENT.md           the whole agent, usable as a system prompt
  references/core.md              STANDARD.md        what good looks like
  references/SOURCES.md           SOURCES.md         every video, what was left out, how far to trust it
  references/example.md           EXAMPLE.md         a real test session
                                  knowledge/CORE.md
                                  claude-subagent.md the header for installing into Claude Code
```

Every build follows one [house style](../skills/youtube-to-agent/references/house-style.md), adapted from the skill collections of Matt Pocock, Garry Tan (gstack) and Lauren Tan (pstack):

- It is named with the teachers' own word for the thing they teach.
- The description is written as a trigger: the outcome, then "Use when" and the phrases a user would type.
- Each step is a command that ends on a `Done when:` line someone else could check.
- Rules say what to do. A "never" is kept for hard limits and comes with what to do instead.
- Every reply has the same shape and ends with `Next:` (one action for you) and `Status:` (done, done with concerns, blocked, or needs one more input).
- An agent is written as a seat on a team: a job title, the one thing it never does, the same first move every time, and who takes its report next.

`check` warns when a skill has no `Done when:` lines or no reply section, or an agent has no report section.

### 7. Proof

**`check`** reads the build against the transcripts and fails it for:

- a quote that is not in the transcript word for word, or is pinned to the wrong minute or the wrong video
- a citation that points at a source or a time that does not exist
- no citations at all
- a passage of 40 or more words lifted from a transcript
- template text left unfilled, a missing section, a path into your own home folder, anything shaped like a secret

It reads every file the build carries, whatever the file is called, so a transcript saved under another name is caught too.

**The cold test** hands the finished file, and nothing else, to a fresh agent with a realistic task. Where it stalls or guesses, the build has a gap, and the build gets fixed. It is also asked one thing the sources never covered, and has to say so.

### 8. Install

`yt2agent install` puts a skill in `.claude/skills/` and an agent in `.claude/agents/`, for you or for one project. An installed agent gets read-only tools unless the build says otherwise.

## Choices worth explaining

**No hosted model and no API key.** Captions, local Whisper and frames read by your own agent cover the job. Nothing is uploaded and there is no account to create.

**Tags instead of trust.** A model that has read ten transcripts will happily write a rule none of them contains. A tag on every line makes each claim cheap to check, and `check` does the checking for quotes.

**The sources' system stays intact.** The build keeps the sources' steps, order and numbers. The agent's own improvements go in a labelled section. An expert distilled from videos should sound like the videos.

**Honest about size.** Every build says how many videos and hours it came from, whose point of view it is and what they sell.

**Slow on purpose.** The tool pauses between requests, caps a channel at 10 videos unless you raise it, and stops on a rate limit; rerunning picks up where it left off.

**One folder.** yt-dlp, the Python environment, the speech model and, when setup had to fetch it, uv all live in `~/.yt2agent`. Removing that folder removes them. Setup edits no shell profile.
