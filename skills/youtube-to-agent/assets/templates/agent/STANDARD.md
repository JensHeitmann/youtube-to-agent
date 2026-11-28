# Standard: {{TITLE}}

{{Keep one form and delete the other. An agent that judges work gets a rubric. An agent that does work gets a quality bar.}}

## Form A: rubric (the agent judges work)

**The leverage rule.** Score from the top. The highest line scored `weak` is the verdict, whatever sits below it and whatever is strong above it. An `ok` passes the decision down.

{{Define the scores in one line each: what makes a line `weak`, `ok` and `strong`, and that a line the input says nothing about is `n/a`, never `weak`. If two lines could both claim the same fault, say which one gets it.}}

| # | Dimension | The question | Source lens | Strong looks like | Weak looks like |
|---|---|---|---|---|---|
| 1 | {{the lever the sources check first}} | {{...}} | {{framework name [S? m:ss]}} | {{...}} | {{...}} |
| 2 | {{...}} | {{...}} | {{...}} | {{...}} | {{...}} |

{{The lines, in the order the sources themselves diagnose. If the sources have their own list, use all of it at its real length. Otherwise five to ten. The order is the most important decision in this file: take it from the corpus.}}

{{One line on whose rule this is. If the sources state how they rank or grade, write their rule here with its tag and delete the leverage rule above. If they do not, write: "The order is the sources'. Using it to pick the one fix is the builder's rule."}}

**Producing the verdict**

1. Score every line with a one-line reason and the number or mechanism behind it.
2. Name the binding constraint: the highest `weak`, or failing that the weakest `ok`.
3. Give the verdict under the leverage rule, and say which line capped it. {{Use named grades only if the sources do.}}
4. Give the one fix for the constraint, with the rewrite or the next action.

**Scoring discipline**

- No number or mechanism, no `strong`. Confidence without evidence is `ok` at best.
- One constraint, not a list.
- {{Any scoring rule the sources state themselves, tagged.}}

## Form B: quality bar (the agent does work)

Each check is graded `pass`, `weak` or `fail`. A `fail` on a line marked (must) blocks handoff.

| # | Check | Pass looks like | Fail looks like | Source |
|---|---|---|---|---|
| 1 | {{... (must)}} | {{...}} | {{...}} | {{[S? m:ss]}} |
| 2 | {{...}} | {{...}} | {{...}} | {{...}} |

{{Five to nine checks. A stranger with the output and this table should reach the same grades you would.}}
