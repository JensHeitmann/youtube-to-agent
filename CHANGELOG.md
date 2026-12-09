# Changelog

All notable changes to this project are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [1.0.1] - 2026-12-09

### Fixed

- `fetch` read videos YouTube had dubbed in the wrong language. A dubbed video has an automatic track for every dub, and with no `--lang` the first one in the list was taken, often Arabic or Bengali. It now takes the original language. A dub asked for with `--lang` is flagged as machine-translated. When YouTube does not say which language is the original, or has no automatic track of it, no dub or translation is taken: Whisper transcribes the audio instead.
- `fetch` now downloads only the caption tracks it uses, not one per dub. A dubbed video took about a minute and twenty or more caption requests; it now takes seconds and one or two, which also makes rate limits less likely.
- `doctor` reported browser impersonation as working when curl_cffi was missing, and every `list` and `fetch` then failed. Targets yt-dlp marks unavailable no longer count, and a "yes" that 1.0.0 saved is checked again before it is used.
- On Windows, `fetch` failed with a `'charmap' codec` error. Every file is now read and written as UTF-8, and output that goes to a pipe or a file is printed as UTF-8. A corpus 1.0.0 wrote in the Windows code page still reads.

## [1.0.0] - 2026-12-06

### Added

- The `youtube-to-agent` skill: intake, source selection, fetch, notes per video, a cited core, the "skill or agent?" question, build, check, cold test, install.
- The `yt2agent` command line tool (Python standard library only):
  - `setup` and `doctor`: a private tool home with yt-dlp, a Whisper backend and, when the system has none, ffmpeg and a JavaScript runtime. No API key.
  - `list` and `fetch`: videos, playlists, channels and link files into a resumable corpus, captions first and local Whisper when there are none.
  - `frames`: overview sheets, stills at spoken cues and stills at chosen timestamps, for screen tutorials.
  - `find` and `phrases`: where a phrase is said, and what recurs across sources.
  - `scaffold`, `check` and `install`: templates for a skill or an agent, a verifier for quotes, citations, copied passages and leftovers, and installation into Claude Code. `check` also warns when a build skips the house style's finish lines or its reply section.
  - Install treats a build as outside content: headers are rebuilt from a short allowlist, agents get read-only tools by default, and builds with odd names, links, load-time commands or unfilled template text are refused.
  - `listen`: optional audio description through Earshot.
- A house style that every skill and agent build follows (`references/house-style.md`), adapted from Matt Pocock's skills, Garry Tan's gstack and Lauren Tan's pstack: builds are named with the teachers' own word, descriptions read as triggers, every step ends on a `Done when:` line, rules say what to do, every reply ends with `Next:` and `Status:`, and an agent is written as a seat on a team with a first move and a hand-off.
- Templates for the core, per-video notes, an agent and a skill.
- Reference guides: house style, extraction, agent anatomy, skill anatomy, visual sources, failure modes, troubleshooting.
- One-line installer with update and uninstall, Claude Code plugin manifest, offline test suite and CI.
- Docs: install and commands, how it works, recipes, questions.
