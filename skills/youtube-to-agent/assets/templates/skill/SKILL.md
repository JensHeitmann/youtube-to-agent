---
name: {{NAME}}
description: {{One clause on the outcome, leading with the teachers' own word. Then "Use when" and one trigger per distinct case, in the words a user would type, in quotes. End with whose method it is. Aim for 300 characters or less.}}
---

# {{TITLE}}

{{One to three sentences: what this skill produces, and the one idea from the sources that sets the method apart. Use the teachers' word for the thing.}}

Method from {{SOURCE_COUNT}} videos ({{HOURS}} hours). Each tag in square brackets is a source key and a minute, listed in `references/SOURCES.md`.

## Before you start

{{What to gather first. Facts the skill can find itself (in the file, on the page, in the numbers), it finds. It asks the user only for decisions, one at a time, with its pick first. For each input that may be missing, the assumption it works on instead.}}

## 1. {{The first step, written as a command}}

{{What to do, with the sources' numbers and settings, each tagged. Mark values read off the screen as (shown).}}

Done when: {{a condition a stranger could check}}.

## 2. {{The next step}}

{{One section per step, in the sources' order, as many as the sources teach. Each ends with its own Done when line.}}

Done when: {{...}}.

## Rules

{{Five to ten rules, written as what to do. The ones two or more sources share go first; mark the rest (one source). A "never" only for a hard limit, followed by what to do instead.}}

## Anti-patterns

| Name | The tell | Do instead | Source |
|---|---|---|---|
| {{a short name}} | {{what it looks like in the work}} | {{the fix}} | {{tag}} |

## Reply

```
{{The skeleton of what this skill hands back, part by part, with <angle brackets> where the content goes}}

Next: {{how the reply names the one action for the user, for example <the one thing to do now>}}
Status: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT
```

{{One line per part of the skeleton saying what goes in it.}}

- `DONE`: every check under Done when passed.
- `DONE_WITH_CONCERNS`: finished, and the reply names what could not be checked.
- `BLOCKED`: cannot go on. The reply says why, what was tried and what would unblock it.
- `NEEDS_CONTEXT`: one missing input would change the answer. The reply names it.

## Done when

{{Five to nine checks on the finished output, each one a yes or no question a stranger could answer, for example "Does the first line name the reader's own situation?"}}

## Beyond the sources

{{What the sources do not cover. When asked about one of these, say first that the method is silent on it, then help from general knowledge and label it (general knowledge).}}

## Hand-off

{{What this skill expects to be handed, and who takes its output next. If an agent was built from the same videos, name it: this skill makes the work, the agent reviews it.}}

## Go deeper

- `references/core.md`: read when a step needs the full detail, a disagreement between sources, or a number not listed here
- `references/SOURCES.md`: read when asked where a rule comes from or how far to trust it
- `references/example.md`: read when unsure what a finished run looks like
