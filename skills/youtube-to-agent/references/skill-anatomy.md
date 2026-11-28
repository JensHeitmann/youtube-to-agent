# Skill anatomy

What goes in each part of a skill build. Read before filling the skill template.

```
<name>/
  SKILL.md                 what to do, short enough to follow cold
  references/core.md       the full cited core
  references/SOURCES.md    every source, what was left out, how far to trust it
  references/example.md    the cold test, as it happened
  scripts/                 optional: a checker or helper, when a step is mechanical
```

## The description decides whether the skill is ever used

A model sees only the name and description until the skill triggers. Write the description so it fires on the words a user would say:

- Third person, one paragraph, under 1024 characters.
- What it does, then when to use it.
- The real phrases in quotes: "write a cold email", "audit my outreach", "why is nobody replying".
- A few words on where the method comes from, so the user knows whose method it is.

Weak: "Helps with email." Strong: "Writes and audits cold outreach emails with a six-step method distilled from 9 practitioner videos. Use when the user says 'write a cold email', 'review my sequence', 'my reply rate is low', or shares outreach copy."

The name is lowercase words joined by hyphens, and matches the folder.

## SKILL.md is the method, kept short

A skill is read in full every time it runs, so every line costs. Aim for 100 to 300 lines; `check` fails past 500. Keep in SKILL.md only what a run needs every time:

- When to use it, and the nearby requests it is not for
- What to gather before starting
- The method: ordered steps in the sources' order, each an imperative line with its numbers and tag
- The rules that always hold, shared ones first
- The checks that decide "done", each answerable yes or no
- What the method does not cover

Everything else goes one level down in `references/` and is linked by name from SKILL.md, with a line saying when to open it.

## A method, not a recording

The skill should let a model do the thing, not describe the videos. Three tests:

- **Remove the names.** If the steps still stand with the creator's name deleted, it is a method. If they collapse into "do what the video did", it is a summary.
- **Is each step an action?** "Understand the audience" is a heading. "Write the one sentence the reader would say about their own problem" is a step.
- **Are the numbers there?** Lengths, counts, thresholds, settings. A method without its numbers makes the model guess.

Keep the sources' system intact. If they teach six steps, the skill has six steps in that order. Your reordering, your extra safety checks and your favourite framework belong in the core's builder's notes, where the user can ask for them.

## When to add a script

Add a script only for a step that is mechanical and worth doing the same way every time: a checker, a counter, a converter. Give it a one-line purpose at the top, standard-library dependencies where possible, and a clear failure message. Reference it from SKILL.md with the exact command.

Do not add a script to look thorough. An unused script is another thing to maintain.

## The checks section is the skill's standard

A skill without checks produces output nobody can grade. Write five to nine checks the sources would recognise, each one a question a stranger could answer about the output: "Does the first line name the reader's own situation?" not "Is the opening strong?"

## What the skill does not cover

List the gaps from the core. Add the line that tells the model what to do when it hits one: say the method is silent on this, then help from general knowledge and label it as such. This one section stops a distilled method from sliding back into generic advice.

## Common faults

| Fault | What it looks like | Fix |
|---|---|---|
| Never triggers | A description of what it is, with no "when" | Add the phrases users say, in quotes |
| A book report | Paragraphs about what the videos said | Rewrite as numbered imperative steps |
| Too long | Every detail inline | Move depth to `references/`, link it |
| Parrots one line | A rule the source states once, applied everywhere | Count it across the corpus first |
| Builder's opinions inside | Steps the sources never taught | Move them to builder's notes |
| No numbers | "Keep it short" | The source's own figure, tagged |
