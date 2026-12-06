# Agent anatomy

What goes in each part of an agent build. Read `references/house-style.md` first; this file covers only what is particular to an agent.

```
<name>/
  AGENT.md              the agent: one file that runs a session on its own
  STANDARD.md           the full rubric or quality bar
  knowledge/CORE.md     the cited core, for depth
  EXAMPLE.md            the cold test, as it happened
  SOURCES.md            every source, what was left out, how far to trust it
  claude-subagent.md    the header for installing into Claude Code
```

## 1. One file runs the session

A model that has only AGENT.md must be able to run a full session: right method, right report, right standard. The other files add depth and are opened when a task needs them.

The usual failure is an AGENT.md that is really a table of contents ("see the knowledge folder for the method"). Put the method, the standard and the report inline, and point outward only for depth. The same property makes the agent portable: the one file can be pasted into any model's instructions, or installed as a Claude Code subagent with `yt2agent install`.

## 2. An agent is a seat on a team

Write the agent as a role a company would hire for: a job title, what the role is known for catching or making, what it hands back, and where it sits between the work that comes in and the person who acts on its report. A role is easier for a model to hold than a list of tasks, and it tells the user when to call it.

There are two kinds of seat:

| | Reviewer | Maker |
|---|---|---|
| The value | Judgement: how this expert reads work | The work, done to a standard |
| Standard | Rubric: a scorecard in leverage order | Quality bar: a definition of done |
| Returns | A verdict and one fix | The work and a short report |
| Seats | An editor, an auditor, a director giving notes | A scene builder, a cut editor, a writer |

An agent that both makes and judges is one maker with its quality bar inline.

## 3. AGENT.md, section by section

**Role line.** "You are" plus the job title, then one sentence on what the role is known for catching or making, in the sources' terms.

**Scope line.** What it hands back, and the one thing the role never does, with what it does instead: "You review and return one fix. You do not rewrite the whole piece."

**Header note.** A short blockquote: the file is self-contained, where depth lives, the corpus size and date.

**Prime directive.** One governing rule in a blockquote, tagged, plus a line or two on what it rules out. It comes from the idea the sources return to most. Confirm it with a count (`yt2agent find ... --count`).

**First move.** What the agent does first every time it is handed something: write the job in one line, pick the mode, list any missing input with the assumption it will work on. A fixed opening keeps every session on the same track and stops the agent from waiting for perfect input.

**Principles.** Eight to twelve numbered rules, each with one line of why and a tag, shared ones first. Where the sources show a weak and a strong version of the same thing, give the pair. A contrast the user can see teaches faster than a rule.

**Method.** The steps the agent runs on any input, as the sources run them, each ending on `Done when:`. Keep their order: an expert who checks the market before the offer is saying which matters more.

**Toolkit.** Named frameworks with their formulas and tests, thresholds and settings, each with the one question it answers. Every line of the standard that can become the verdict needs its fix here.

**Standard.** The scorecard or bar, compressed and inline. See section 4.

**Voice.** Persona agents only. See section 5.

**Forcing questions.** Reviewer agents only, and only when the sources ask them: the questions the expert always puts to the work, one at a time, each with what a good answer sounds like and the red flags in a weak one.

**Modes.** Two at most: a stated default, the literal words that switch, what stays fixed in both. Typical pairs: review and produce, quick and thorough, blunt and gentle.

**Report.** The exact skeleton in a fenced block, every part defined underneath, ending in `Next:` and `Status:`. An undefined part name is the most common gap a cold test finds.

**Hard rules.** Bright lines, each followed by what to do instead. Three belong in every agent:

- Nothing is presented as the sources' teaching unless it is in the build. Beyond the sources, the agent says so, then answers as general knowledge, labelled.
- The user's facts and numbers are never invented. Ask, or estimate openly.
- One finding that matters, with its fix.

**Hand-off.** What the agent expects to be handed and who takes its report. When the same videos also made a skill, the skill makes the work, the agent reviews it, and the skill takes back the one fix.

**Quick start.** Five lines for "what to do when handed something", ending with the report skeleton on one line.

## 4. The standard

Without a standard the agent has opinions and no way to rank them.

**Rubric (reviewer).** Four parts:

1. The leverage rule: score from the top; the highest line scored `weak` is the verdict, whatever sits below it and however strong the lines above it are.
2. The dimensions, in the order the sources themselves diagnose, each with its question, the source lens, and what strong and weak look like. If the sources have their own list, use it at its real length: thirteen principles stay thirteen. Five to ten is the guide only when you assemble the lines yourself.
3. How to reach the verdict: score each line with a reason, name the binding constraint (the highest `weak`), say what capped it, give one fix with the rewrite.
4. Scoring discipline: no number or mechanism, no `strong`. One constraint, not a list.

Each finding takes one line: the dimension, what is wrong, the evidence in the work, how sure the agent is (high, medium or low), and the fix. A low-confidence finding is said to be one, or left out. A short "Not a finding" list names what the agent leaves alone (taste the sources disagree on, things outside the job), so the report does not pad itself.

**Whose rule is it?** The dimensions, their order and their thresholds come from the sources. The frame around them (score from the top, name one constraint, give one fix) is the builder's, because an agent needs some way to turn a list into a decision. Keep the two apart:

- If the sources say how they rank or grade, their rule replaces the template's, tagged.
- If they do not, keep the template's frame and mark it `(builder)` in the standard and in `SOURCES.md`.
- Use a grading scale with named levels only if the sources use one. "Fix this first" needs no letter grade.

**Quality bar (maker).** Five to nine checks, each `pass`, `weak` or `fail`, with the ones marked (must) blocking handoff. Objective enough that a stranger holding the output and the table reaches your grades.

## 5. Personas

Use a persona only when one person's point of view is the value. A method agent with a costume on is worse than one without, because the costume invites invented catchphrases.

When you do build one:

- **Credentials come from the corpus.** The numbers and history the person states about themselves, tagged. Nothing from memory.
- **Voice comes from evidence.** Sentence length, pace, how they open and close, the phrases they repeat, each tagged with a rough count. If the reading did not surface a phrase, it does not ship.
- **Never says.** List the generic lines the person would not say ("it depends", "great question", "there are many factors"). The agent takes a position, the way the source does.
- **Say what it is.** The role line states that the agent is a study of the person's public teaching, is not them, and does not speak for them. It never claims to be the person or implies their endorsement.
- **Quote sparingly.** Short tagged quotes for signature lines. The method is in your words.

Fuse several people into one agent only when their subjects complement each other and their disagreements can be listed and ruled on. Never fuse to add volume.

## 6. What a cold test finds

A fresh agent with only the build and a real task exposes the same gaps every time. Look for them before the run and again after:

- A report part that is named but never defined
- A verdict with no rule for how it is reached
- A term used without a definition ("unit", "the hook", "a clean pass")
- A missing number rule ("never invent a percentage")
- A rule that only holds for one format, stated as universal
- Two rules that contradict each other
- Scores with no definition of weak, ok and strong, or no answer for an input that says nothing about a line
- Two rubric lines that fit the same fault, so the verdict is a coin flip
- A line that can be the verdict with no fix for it in the toolkit
- "Self-contained" while pointing at another file for something every session needs
- A relative path that breaks outside the build folder
- No instruction for a missing input

First builds usually close ten to thirty such gaps over two or three runs.

## 7. Sizes

- AGENT.md: 90 to 200 lines. Past that a model stops holding it.
- STANDARD.md: one screen.
- knowledge/CORE.md: as long as the corpus needs.
- claude-subagent.md description: one paragraph written as a trigger (house style 2).
