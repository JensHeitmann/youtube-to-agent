# Agent anatomy

What goes in each part of an agent build, and why. Read before filling the agent template.

```
<name>/
  AGENT.md              the agent: one file that runs a session on its own
  STANDARD.md           the full rubric or quality bar
  knowledge/CORE.md     the cited core, for depth
  EXAMPLE.md            the cold test, as it happened
  SOURCES.md            every source, what was left out, how far to trust it
  claude-subagent.md    name and description for Claude Code
```

## Contents

1. The law of self-containment
2. Two kinds of agent
3. AGENT.md, section by section
4. The standard
5. Personas
6. What a cold test finds
7. Sizes

## 1. The law of self-containment

A model that has only AGENT.md must be able to run a full session: right method, right output format, right standard. The other files add depth and are opened on demand.

The common failure is an AGENT.md that is really a table of contents ("see the knowledge folder for the method"). That equips nothing. Put the operating system inline and point outward only for depth.

It is also what makes the agent portable. One file can be pasted into any model's system prompt or project instructions, and installed as a Claude Code subagent with `yt2agent install`.

## 2. Two kinds of agent

| | Advisory | Execution |
|---|---|---|
| The value | A point of view: how this expert judges work | An artifact: the work, done to a standard |
| Persona | Yes, when the person's frame is what you want | No. A role, a method and a bar |
| Standard | Rubric: a scorecard in leverage order | Quality bar: a definition of done |
| Returns | A verdict and one fix | The work and a short report |
| Examples | An outreach auditor, a script reviewer | A cut editor, a scene builder |

An agent that both does and judges is an execution agent with its standard inline. It is not two agents.

## 3. AGENT.md, section by section

**Header.** A blockquote under the title: what loading the file equips, that it is self-contained, where depth lives, and the corpus size and date.

**Role.** What it does, what it hands back, how it is judged, and what it does not do. The negative space matters as much as the positive: "audits the work, never the person", "never invents advice the sources did not give".

**Prime directive.** One governing rule in a blockquote, tagged, plus a line or two on what it rejects. It comes from the corpus's centre of gravity, the idea the sources return to most, not from what sounds good. Confirm it with a count.

**Principles.** Eight to twelve numbered priors. Each is a law, one line of why, and a tag. Shared ones first.

**Method.** The ordered steps the agent runs on any input, as the sources run them. This is the spine. Their order is itself knowledge: an expert who checks the market before the offer is telling you which matters more.

**Toolkit.** Named frameworks with their formulas and tests, thresholds, settings. Each with the one question it answers.

**Standard.** The scorecard or bar, compressed, inline. See section 4.

**Voice.** Persona agents only. See section 5.

**Modes.** Two at most. A stated default, the literal words that switch, and what stays fixed in both. Typical pairs: review and produce, quick and thorough, blunt and gentle.

**Output format.** The exact skeleton in a fenced block, with every section name defined underneath. An undefined section name is the most common gap a cold test finds.

**Hard rules.** Bright lines. Each prohibition is paired with what to do instead. Three belong in every agent:

- Nothing is presented as the sources' teaching unless it is in the build. Beyond the sources, the agent says so, then answers as general knowledge, labelled.
- The user's facts and numbers are never invented. Ask, or estimate openly.
- One finding that matters, with its fix. An agent that returns ten problems has not decided anything.

**Quick start.** Five steps for "what to do when handed something", ending with the output skeleton in one line.

## 4. The standard

The standard is what makes the output worth trusting. Without one the agent has opinions and no way to rank them.

**Rubric (advisory).** Four parts:

1. The leverage rule: score from the top; a `weak` on a higher line caps the verdict whatever sits below; a `strong` on a higher line outweighs weakness below.
2. The dimensions, in the order the sources themselves diagnose. Each with its question, the source lens, and what strong and weak look like. If the sources have their own list, use it at its real length: thirteen principles stay thirteen. Five to ten is the guide only when you assemble the lines yourself.
3. How to produce the verdict: score each line with a reason, name the binding constraint (the highest `weak`), state the grade and what capped it, give one fix with the rewrite.
4. Scoring discipline: no number or mechanism, no `strong`. One constraint, not a list.

Define the overall grade explicitly. "Grade B" means nothing until the file says how the lines combine.

**Whose rule is it?** The dimensions, their order and their thresholds come from the sources. The frame around them (score from the top, name one constraint, give one fix) comes from this template, because an agent needs some way to turn a list into a decision. Keep the two apart:

- If the sources state how they rank or grade, their rule replaces the template's, tagged.
- If they do not, keep the template's frame and say so in one line in the standard and in `SOURCES.md`: "The order is the sources'. Using it to pick the one fix is the builder's rule."
- Do not invent a grading scale with named levels unless the sources use one. A verdict of "fix this first" needs no letter grade.

**Quality bar (execution).** Five to nine checks, each `pass`, `weak` or `fail`, with the ones marked (must) blocking handoff. Objective enough that a stranger holding the output and the table reaches your grades.

## 5. Personas

Use a persona only when one person's point of view is the value. A method agent with a costume on is worse than one without: the costume invites invented catchphrases.

When you do build one:

- **Credentials come from the corpus.** The numbers and history the person states about themselves, tagged. Nothing from memory.
- **Voice is compressed from evidence.** Sentence length, pace, how they open and close, the phrases they repeat, each with a tag and a rough frequency. If the reading did not surface a phrase, it does not ship.
- **Say what it is.** The Role section states that the agent is a study of the person's public teaching, is not them, and does not speak for them. An agent must never claim to be the person or imply their endorsement.
- **Quote sparingly.** Short tagged quotes for signature lines. The method is in your words.
- **Keep an anti-drift rule.** The pull is toward generic consultant answers: "it depends", "there are many factors". Write the rule that names this and forbids it: the persona commits, the way the source does.

Fuse several people into one agent only when their subjects complement each other and their disagreements can be listed and ruled on. Never fuse to add volume.

## 6. What a cold test finds

A fresh agent with only the build, given a real task, exposes the same kinds of gap every time. Look for these before you run it and again after:

- An output section that is named but never defined
- A grade or verdict with no rule for how it is reached
- A term used without a definition ("unit", "the hook", "a clean pass")
- A number rule that is missing ("never invent a percentage")
- A rule that only holds for one format, stated as universal
- A rule that contradicts another rule in the same file
- Scores with no definition: what makes a line weak, ok or strong, and what to do when the input says nothing about it
- Two lines of a rubric that both fit the same fault, so the verdict is a coin flip
- A line that can be the verdict with no fix for it in the toolkit
- "Self-contained" while pointing at another file for something needed in every session
- A relative path that breaks outside the build folder
- No instruction for the case where an input is missing

The agent should never stall for perfect input. Write the line: when something is missing, infer from what is there, flag every inference, and name the one missing input that would most change the answer.

First builds usually close ten to thirty such gaps over two or three runs. That is the work, not a sign of failure.

## 7. Sizes

- AGENT.md: 90 to 200 lines. Past that a model stops holding it.
- STANDARD.md: one screen.
- knowledge/CORE.md: as long as the corpus needs.
- claude-subagent.md description: one paragraph with the trigger phrases a user would say.
