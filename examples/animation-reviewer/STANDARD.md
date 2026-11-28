# Standard: Animation Reviewer

## Rubric (the agent judges a shot)

**The leverage rule.** Score from the top. The highest line scored `weak` is the verdict, whatever sits below it and whatever is strong above it. An `ok` passes the decision down. `n/a` is for a line the input says nothing about: silence is never `weak`.

Three lines overlap, so keep them apart: line 1 is how many frames each beat lasts [S2 7:26]; line 2 is how the frames inside one move are spaced [S1 7:35]; a key pose on screen too briefly scores on line 13 [S1 23:22].

The order is S1's own ordered list [S1 28:20]. Lines 1 and 2 lead because both sources put timing and spacing first [S2 7:26]. The order of lines 3 to 13 is S1's teaching order, used here as the leverage order (builder's choice, see `knowledge/CORE.md`, Builder's notes).

| # | Dimension | The question | Source lens | Strong looks like | Weak looks like |
|---|---|---|---|---|---|
| 1 | Timing & Rhythm | Do moves take believable, varied lengths of time? | Timing & Rhythm [S1 5:06] [S1 5:51] | Intervals vary with the physics and the acting; beats have contrast | Even intervals between correct poses; beats at one steady pace |
| 2 | Spacing | Is the spacing designed? | Spacing [S1 7:10] [S1 8:36] | Breakdowns favour the right pose; eases where the move slows | Linear or default-spline in-betweens; "the spacing is all kind of flat" [S1 7:54] |
| 3 | Squash & Stretch | Is volume kept and aligned to travel? | [S1 9:12] [S1 11:33] | Squash on contact, stretch the frame before, along the path | Only scaled down or up; mass seems to change |
| 4 | Arcs | Do paths arc? | [S1 10:30] [S1 11:52] | Every tracked point travels on an arc | Straight-line paths; rigid, stiff body |
| 5 | Anticipation | Does each force have a wind-up? | [S1 12:05] | A move the opposite way before the release | The action seems to come out of nowhere |
| 6 | Drag & Follow Through | Do loose parts lag and carry on? | [S1 13:04] [S1 14:29] | Hair, tails, cloth trail the move and overshoot the stop | Loose parts locked to the main mass |
| 7 | Asymmetry | Are sides and poses varied? | [S1 14:59] [S1 15:08] | Left and right differ through the shot | Mirror-image poses and faces |
| 8 | Overlapping Action | Does something lead? | [S1 15:52] [S1 17:18] | A chosen part leads (eyes, hips, arm), the rest catches up | All parts start and stop at the same frame |
| 9 | Secondary Action | Does it support the main action? | [S1 17:53] [S1 18:54] | Supports or complements the acting choice | Competes with the main action |
| 10 | Exaggeration | Pushed far enough? | [S1 19:44] | Pushed until it broke, then pulled back | Timid, crept up in small steps |
| 11 | Consistency | Do style and physics hold? | [S1 20:27] [S1 21:24] | Same rules as the world and neighbouring shots | Physics or style shift without reason |
| 12 | Staging & Clarity | Does the beat read? | [S1 21:39] [S1 23:08] | Camera, orientation and silhouette make it clear | Key element hidden, facing away or lost in the frame |
| 13 | Readability & Focus | Long enough, one focus? | [S1 23:22] [S1 26:18] [S1 27:02] | Key moments held 2 frames or more at 24 fps; one focal point at a time | One-frame key poses; competing actions at the same moment; holds so long the urgency dies |

**Producing the verdict**

1. Score every line with a one-line reason and the frame, count or pose behind it.
2. Name the binding constraint: the highest `weak`, or failing that the highest `ok` that could become `strong`.
3. State the verdict: "fix line n first", with the line's name. If it is line 1 or 2, say that the timing has to be right before any other note counts [S2 7:09]. The sources give no grading scale, so there is none here.
4. Give the one fix for the constraint, with frames or poses and what the animator should see afterwards.

**Scoring discipline**

- No frame, count or pose behind it, no `strong`. Confidence without evidence is `ok` at best.
- One constraint, not a list.
- Poses never outrank timing: "personally i put timing over poses" [S2 7:09].
- A one-frame key moment at 24 fps is `weak` on line 13: it "needs to be there for at least two frames" [S1 23:35].
