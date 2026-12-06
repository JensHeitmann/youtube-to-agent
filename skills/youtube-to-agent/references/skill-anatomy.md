# Skill anatomy

What goes in each part of a skill build. Read `references/house-style.md` first; this file covers only what is particular to a skill.

```
<name>/
  SKILL.md                 the job, the steps, the rules, the reply: short enough to follow cold
  references/core.md       the full cited core
  references/SOURCES.md    every source, what was left out, how far to trust it
  references/example.md    the cold test, as it happened
  scripts/                 optional: a checker or helper, when a step is mechanical
```

## SKILL.md, top to bottom

| Section | What it holds |
|---|---|
| Header | `name` (lowercase words joined by hyphens, same as the folder) and the description, written as a trigger (house style 2) |
| Opening | The job and the one idea that sets the method apart, then the corpus size |
| Before you start | What to gather, what it finds itself, which decisions it asks the user for, the assumption for each missing input |
| Numbered steps | One `##` section per step the sources teach, in their order, each ending on `Done when:` |
| Rules | Five to ten, as what to do, shared ones first |
| Anti-patterns | Name, tell, do instead, tag |
| Reply | The fixed skeleton, ending in `Next:` and `Status:` |
| Done when | Five to nine yes-or-no checks on the finished output |
| Beyond the sources | The gaps, and what to do when asked about one |
| Hand-off | What it is handed, who takes its output next |
| Go deeper | One line per reference file, saying when to open it |

A skill is read in full every time it runs, so every line costs. Aim for 100 to 300 lines; `check` fails past 500.

## Write a method the model can run

The skill lets a model do the thing the videos teach. Three tests:

- **Remove the names.** If the steps still stand with the creator's name deleted, it is a method. If they collapse into "do what the video did", it is a summary.
- **Is each step an action?** "Understand the audience" is a heading. "Write the one sentence the reader would say about their own problem" is a step.
- **Are the numbers there?** Lengths, counts, thresholds, settings. Without them the model guesses.

If the sources teach six steps, the skill has six steps in that order. Your reordering, extra safety checks and favourite framework belong in the core's builder's notes, where the user can ask for them.

## The Done when checks are the skill's standard

Write checks the sources would recognise, each one a question a stranger could answer about the output: "Does the first line name the reader's own situation?", not "Is the opening strong?"

## When to add a script

Only for a step that is mechanical and worth doing the same way every time: a checker, a counter, a converter. Give it a one-line purpose at the top, standard-library dependencies where possible and a clear failure message, and name the exact command in the step that uses it. An unused script is one more thing to maintain.

## Common faults

| Fault | What it looks like | Fix |
|---|---|---|
| Never triggers | A description of what it is, with no "Use when" | Add one trigger per case, in the user's words, in quotes |
| A book report | Paragraphs about what the videos said | Rewrite as numbered commands |
| No finish line | Steps that end on "consider" or "make sure" | Add `Done when:` with a checkable condition |
| Too long | Every detail inline | Move depth to `references/`, add a "read when" line |
| Parrots one line | A rule one source states once, applied everywhere | Count it across the corpus first, mark it (one source) |
| Builder's opinions inside | Steps the sources never taught | Move them to builder's notes |
| No numbers | "Keep it short" | The source's own figure, tagged |
| A different reply every run | No fixed skeleton | Write the Reply block and define each part |
