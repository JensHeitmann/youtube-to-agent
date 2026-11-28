# Troubleshooting

Start with `yt2agent doctor`. It names what is missing and the command that fixes it.

## Fetching

| Symptom | Cause | Fix |
|---|---|---|
| `rate_limited`, or "HTTP Error 429" | YouTube is throttling this network | The tool already waited and retried. Stop, wait 15 to 30 minutes, rerun the same command: finished sources are skipped. Raise `--pause` to 5 or more for big batches |
| `bot_check`: "Sign in to confirm you're not a bot" | YouTube wants a signed-in session, common on cloud and shared networks | `export YT2AGENT_COOKIES_FROM_BROWSER=chrome` (or `firefox`, `safari`, `edge`) and rerun. The browser must be signed in to YouTube |
| `age_restricted` or `members_only` | The video needs an account with access | Same cookie setting, with a browser signed in to an account that can watch it |
| `private`, `unavailable`, `geo_blocked` | The video cannot be reached from here | Leave it out and note it in SELECTION.md |
| Everything fails after working last month | An old yt-dlp. YouTube changes often | `yt2agent setup --update` |
| "captions were rate-limited; transcribed locally" on a source | YouTube throttled the caption request while the video itself stayed reachable | Nothing to do: the tool switched to Whisper for that video by itself. To skip captions for a whole run, add `--whisper always` |
| "no captions and Whisper is not set up" | Setup was skipped | `yt2agent setup` |
| "Whisper was switched off at setup" | Setup was run with `--whisper none`, and a plain `setup` keeps that choice | `yt2agent setup --whisper faster`, or `--whisper mlx` on Apple Silicon |
| A refresh with `--force` failed | The network or YouTube failed during the second fetch | The transcript from the first fetch is kept. Rerun later |
| A transcript in a language you did not expect | Each video is read in the language it is spoken in | That is the transcript to quote from. To read it through YouTube's translation, add `--lang en` (or another code): the source is then flagged as machine-translated, so paraphrase, never quote |
| "little speech" flag | Music, a silent screen recording, or a livestream waiting room | Open the transcript. If there is no lesson in it, drop the source |
| "mostly repeats S1, S2" flag | This source overlaps the ones named: a re-upload, or a compilation and its parts | Keep one copy: the compilation or the parts, not both. The flag lands on whichever was fetched later |
| A channel listing mixes Shorts and long videos | A bare channel link | `list` and `fetch` read the Videos tab by default. Use `--tab shorts` or `--tab streams` for the others |
| A link with `&list=` fetched one video | A video link that also names a playlist | Add `--playlist` to take the whole list |

## Whisper

| Symptom | Cause | Fix |
|---|---|---|
| The first transcription is slow to start | The speech model is downloading (about 1.5 GB on Apple Silicon, under 500 MB elsewhere) | Wait once. It is cached after that |
| Transcription is slow on a machine without a GPU | The default `small` model on a processor | Accept it, or pass `--model base` for speed. For quality on a strong machine, `--model large-v3` |
| Repeated lines over music | Whisper loops on non-speech audio | The tool drops exact repeats. Treat a music-heavy transcript as low value |
| Names and brands spelled wrong | Whisper and auto-captions guess at names | Correct them in your notes, outside quotation marks |
| "the model is a Hugging Face repo name" | A short model name passed on Apple Silicon | With `mlx-whisper`, `--model` takes a repo name such as `mlx-community/whisper-large-v3-turbo`. Short names (`base`, `large-v3`) are for `faster-whisper` |
| `mlx-whisper` did not install | Not Apple Silicon, or an unsupported Python | Setup falls back to faster-whisper on its own. Force it with `yt2agent setup --whisper faster` |

## Frames

| Symptom | Cause | Fix |
|---|---|---|
| Interface text is unreadable | 720p is too small for dense interfaces | `--height 1080` |
| Too few stills from `--cues` | The speaker rarely uses pointing words | Use `--at` with timestamps from your notes, or `--overview --sheets 3` |
| The download takes a long time | A multi-hour video | `--height 360` for the overview, then `--at` for the few moments that need detail |
| Every `frames` call downloads the video again | The video file is deleted after each call to save disk | Add `--keep-media` while you make several passes on one source, and leave it off on the last pass |
| "no frames taken" | `--cues` found no moment where the speaker points at the screen in words | `--at` with times from your notes, or `--overview` |
| A still shows the moment just before or after the one you wanted | The time came from the head of a transcript paragraph, which can be 30 seconds long | Get the line's own time with `yt2agent find "the words" --corpus ...`, then `--at` that time plus a second or two |

## Setup

| Symptom | Cause | Fix |
|---|---|---|
| "Python 3.x is outside the 3.9 to 3.13 range" | The system Python is too new or too old for the speech packages, and uv is not installed | `yt2agent setup --bootstrap-uv`. It puts uv and a matching Python into the tool home without touching the system one or your shell profile |
| ffmpeg is "not found" after setup | The bundled binary could not be linked | Install it directly: `brew install ffmpeg` on macOS, `sudo apt install ffmpeg` on Debian or Ubuntu |
| Disk space | The tool home holds the Python environment and the speech model | About 3 GB on Apple Silicon with the speech model, 1.4 GB before it. Remove it with `rm -r ~/.yt2agent` to start over |
| Behind a proxy | Downloads are blocked | Set `HTTPS_PROXY` before running setup and fetch |

## Environment variables

| Variable | Effect |
|---|---|
| `YT2AGENT_HOME` | Where the tool home lives (default `~/.yt2agent`) |
| `YT2AGENT_COOKIES_FROM_BROWSER` | Browser to read YouTube cookies from: `chrome`, `firefox`, `safari`, `edge`, `brave` |
| `YT2AGENT_COOKIES` | Path to a cookies.txt file, as an alternative |
| `YT2AGENT_YT_DLP`, `YT2AGENT_FFMPEG` | Use a specific binary |

Cookies never leave your machine: they are read by yt-dlp for the request and are not stored in the corpus.
