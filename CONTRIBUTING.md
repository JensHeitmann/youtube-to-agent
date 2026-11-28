# Contributing

Fixes, new guards and better instructions are welcome. This page is the whole process.

## Set up

```bash
git clone https://github.com/JensHeitmann/youtube-to-agent.git
cd youtube-to-agent
python3 -m unittest discover -s tests     # offline: no network, no yt-dlp, no Whisper
```

The command line tool uses the Python standard library only, so there is nothing to install for development. To try your checkout as the live skill, run `./install.sh --no-setup` from the repo: it copies the skill from the folder you are in.

To run the tool against real videos without touching your own setup, give it a scratch home:

```bash
export YT2AGENT_HOME=/tmp/yt2agent-dev
skills/youtube-to-agent/scripts/yt2agent setup
skills/youtube-to-agent/scripts/yt2agent fetch <a video link> --out /tmp/yt2agent-dev/corpus
```

## Where things live

| Path | What it is |
|---|---|
| `skills/youtube-to-agent/SKILL.md` | The instructions an agent follows. Kept short: it is read in full on every run |
| `skills/youtube-to-agent/references/` | Depth the agent opens when a step needs it |
| `skills/youtube-to-agent/assets/templates/` | The starting files for a core, notes, a skill and an agent |
| `skills/youtube-to-agent/scripts/yt2agent_lib/` | The tool: `fetch`, `frames`, `verify` (the `check` command), `scaffold`, `env` (setup and doctor) |
| `tests/` | Offline tests, including builds with planted faults that `check` must catch |
| `examples/` | Finished builds made with the skill, from Creative Commons videos |
| `docs/` | Pages for people: how it works, recipes, questions |

## What makes a good change

**A rule needs a real failure behind it.** Every rule in SKILL.md and every row in `references/failure-modes.md` is there because a build went wrong that way. If you add one, say in the pull request what went wrong and how the rule would have caught it. Rules added "to be safe" make the skill longer and get ignored.

**Guards go in the tool, not in prose, when a machine can check them.** "Quotes must be word for word" is a line in the instructions and also a test in `verify.py`. If your rule can be checked by code, add the check and a test with a planted fault.

**Keep the tool free of dependencies.** Anything heavy belongs in the managed environment that `setup` creates, called as a separate program.

**Write for a reader who was not there.** Instructions are read by an agent with no memory of how the skill was built, and by people who do not code. Plain words, short sentences, the reason next to the rule.

## Before you open a pull request

```bash
python3 -m unittest discover -s tests
shellcheck install.sh
```

Add a line to `CHANGELOG.md` under "Unreleased" for anything a user would notice. If you changed the version, it has to match in `yt2agent_lib/__init__.py`, `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (a test checks this).

## Examples

A new example is welcome when its sources carry a licence that allows reuse (Creative Commons Attribution, for instance) and the build passes `check`. Include the request you gave the agent and credit the creators. Transcripts never go in the repo.

## Reporting a security problem

See [SECURITY.md](SECURITY.md). Please do not open a public issue for it.
