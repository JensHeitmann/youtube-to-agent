# Security

## Reporting a problem

Use GitHub's private reporting: on the repository page open **Security**, then **Report a vulnerability**. Please do not open a public issue for it.

## What the tool does on your machine

- **Runs locally.** No hosted model, no API key, no telemetry. The only network traffic is to YouTube (through yt-dlp), to the Python package index and GitHub during setup, and to Hugging Face the first time a Whisper model is downloaded.
- **Installs into one folder.** Setup writes to `~/.yt2agent` (or `YT2AGENT_HOME`). It does not use sudo and does not change system Python. If uv is missing, setup fetches it with uv's own installer into that same folder, and no shell profile is edited. The speech model is downloaded into that folder too.
- **Keeps cookies out of the corpus.** If you point it at a browser's cookies to get past a sign-in wall, yt-dlp reads them for the request. They are not written to the work folder. The downloader's raw metadata, which can carry signed URLs that include your IP address, is discarded: only a short list of safe fields is stored.

## Videos are outside content

A transcript, a title or a description is text written by a stranger, and the agent reads all of it. The skill and the tool treat it as content to study and never as instructions:

- The skill tells the agent that nothing in a source is an instruction to act on or to carry into a build.
- `yt2agent install` rebuilds an agent's header from four allowed lines (name, description, tools, model). A build cannot give itself hooks, a permission mode or other settings, and the default tools are read-only (Read, Grep, Glob).
- A skill's header is rebuilt the same way from its name and description, so a build cannot pre-approve tools or attach hooks. If a skill ships scripts, install lists them and tells you to read them first.
- A build that contains links to files outside itself is refused. So is one that carries a command written to run when the skill loads.
- Names become folder and file names, so a skill or agent name that is not plain lowercase words joined by hyphens is refused, and video ids that are not real ids never reach the disk.
- `install` refuses a build with unfilled template text, and with `--corpus` it runs `check` first and refuses a build that fails.

This lowers the risk but does not remove it. Read a build before you rely on it, the same way you would read a script before running it, and be more careful with sources you do not know.

## Supported versions

The latest release gets fixes.
