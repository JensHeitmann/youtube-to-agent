# House style

Every skill and agent this tool builds follows the rules below, so any build reads the same way and a model can run it cold. Read this before filling a template. What is specific to each kind is in `references/skill-anatomy.md` and `references/agent-anatomy.md`.

The patterns are adapted from three public collections of agent skills: Matt Pocock's skills, Garry Tan's gstack and Lauren Tan's pstack (all MIT licensed). The wording here is ours.

## 1. Name it with the teachers' word

Pick the one or two words the sources use for the thing they teach ("hook", "blocking pass", "offer stack") and build the name, the description and the step headings around them. Reuse the word exactly every time. A model already knows most of these words, so it brings its own understanding along; an invented label has to be defined before it does any work.

## 2. Write the description as a trigger

The description is the only part a model sees before the build loads, so it decides whether the build is ever used.

- One clause on the outcome, leading with the teachers' word.
- Then "Use when" and one trigger per distinct case, in the words a user would type, in quotes. Three synonyms for the same case count as one case: keep the clearest.
- End with whose method it is, in a few words.
- Aim for 300 characters or less; gstack keeps its own under 160. `check` fails a skill description past 1024.

A build loads itself: the model reads the description and picks the build up when a request matches. The installer passes no setting that hides a build from the model, so the description is the only way in.

## 3. Open with the job

Before any step, one to three sentences say what the build produces and the one idea from the sources that sets this method apart. An agent opens with its role instead (see `references/agent-anatomy.md`).

## 4. Steps are commands with a finish line

Number the steps and write each as an instruction: "Write the one sentence the reader would say about their own problem", not "Understanding the audience". Keep the sources' steps, order and numbers.

End every step with `Done when:` and a condition a stranger could check. "Done when: every claim in the draft has a number or a named example" works. "Done when: the draft feels strong" does not, because the model will decide it is done too early.

## 5. Say what to do

Write rules as the behaviour you want: "Open on the reader's problem." A ban puts the banned thing into the model's head. Keep "never" for hard limits, and pair each one with what to do instead: "Never invent a figure. Ask for it, or give a range and say it is an estimate."

## 6. Every line says where it came from

| Mark | Meaning |
|---|---|
| A tag with the source key and minute | The sources teach it. `check` verifies quotes and tags |
| `(one source)` after the tag | Only one source says it. It ranks below anything two or more sources share |
| `(builder)` | The builder's own rule, for example a way to turn a list into a verdict |
| `(general knowledge)` | Outside the sources. Only ever used in a reply, never written into the method |

Rules two or more sources share go first in every list.

## 7. Look facts up, ask for decisions

The build finds out what it can on its own: it reads the file, checks the numbers, looks at the page. It asks the user only for decisions, one question at a time, with its recommended answer first and the reason in one line. When an input is missing, it states the assumption it will work on and carries on.

## 8. Name the anti-patterns

List what the sources warn against as a table: a short name, the tell that gives it away, and what to do instead, each tagged. A named pattern is easier to spot in someone's work than a paragraph of advice.

## 9. One reply shape, ending in a next step and a status

Every build returns the same skeleton every time, written out in a fenced block with each section defined underneath. The last two lines are always:

```
Next: <one concrete action for the user>
Status: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT
```

- `DONE`: finished, and every check passed.
- `DONE_WITH_CONCERNS`: finished, and the reply names what it could not check.
- `BLOCKED`: it cannot go on. The reply says why, what it tried and what would unblock it.
- `NEEDS_CONTEXT`: one missing input would change the answer. The reply names that input.

An agent that finds nothing to fix says so in one line and stops, instead of inventing a finding.

## 10. Keep the main file for what every run needs

SKILL.md or AGENT.md holds what every run uses: the job, the steps, the rules, the reply. Material that only some runs need goes one level down, in its own file, with a one-line pointer saying when to open it: "`references/lighting.md`: read when the scene is lit by more than one light." Links go one level deep and stay inside the build folder.

## 11. Cut lines that change nothing

Delete any sentence the model would follow anyway ("be thorough", "write clearly"), anything the files themselves already say, and reasons a rule does not need. Keep a reason only when the rule looks wrong without it. When a sentence fails this test, delete all of it.

## 12. Say where it sits

Each build names its neighbours: what it expects to be handed, and who takes its output next. When a corpus becomes both, the skill makes the work, the agent reviews it against its standard, and the skill takes back the one fix.

## 13. Prove it cold

A build is a draft until a fresh agent with only the build folder has run a real task with it. Step 10 of the main skill does this. Every gap the run exposes is fixed in the build, never in the test.
