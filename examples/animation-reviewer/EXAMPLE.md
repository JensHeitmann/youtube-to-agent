# Worked example: Animation Reviewer

This file is the cold test. A fresh agent that saw only this folder, with `AGENT.md` as its instructions, was given the task below. Its output is pasted as it came back. The gaps it exposed were then closed in the build, and they are listed at the end.

## The task

> Shot 14, 48 frames at 24 fps, side-on camera, clear silhouette. A character stands on the floor, then jumps up onto a crate.
> Frames 1 to 10: she stands idle.
> Frame 11: she starts to rise. Hips, chest, head and both arms all leave on frame 11 and travel straight up.
> Frame 23: top of the jump. The in-betweens from 11 to 23 are whatever the default spline gave me, evenly spaced.
> Frame 35: she lands on the crate. Same even spacing on the way down. The landing pose is on screen for one frame.
> Frame 36 to 48: she is completely still.
> Both arms mirror each other the whole way. Her ponytail is parented to the head and moves exactly with it.
> What should I fix first?

## What the agent returned

```
SHOT: Shot 14, a standing jump up onto a crate, side-on, 48 frames at 24 fps (given): idle 1-10, rise 11-23, apex 23, fall 23-35, landing 35, freeze 36-48.
ASSUMED: I am judging your description, not a playblast. The crate top is higher than her takeoff floor. "Completely still" means no settle and no breathing. There are no neighbouring shots to compare against.
SCORECARD:
  1 Timing & Rhythm ...... weak    Rise 12f (11-23) and fall 12f (23-35) take the same time, even though she lands higher than she started. The landing lasts 1f, then a dead 13f freeze. Every beat is evenly paced.
  2 Spacing .............. weak    Default spline, evenly spaced 11-23 and 23-35: no slow-in at the apex, no speed-up into contact.
  3 Squash & Stretch ..... weak    No stretch at takeoff or on the frame before contact, and no squash on frame 35.
  4 Arcs ................. weak    Everything "travels straight up". To reach a crate the path has to arc.
  5 Anticipation ......... weak    She goes from idle to rising on frame 11 with no crouch, so the force has no source.
  6 Drag & Follow Through  weak    The ponytail is locked to the head, so it never lags and never carries on after the frame-35 stop.
  7 Asymmetry ............ weak    The arms mirror each other the whole way.
  8 Overlapping Action ... weak    Hips, chest, head and both arms all leave on frame 11.
  9 Secondary Action ..... n/a     None described.
 10 Exaggeration ......... n/a     The description gives no pose extremes to judge.
 11 Consistency .......... n/a     No world or neighbouring shots given.
 12 Staging & Clarity .... strong  Side-on camera with a clear silhouette, so a jump reads at a glance.
 13 Readability & Focus .. weak    The landing pose is on screen for 1 frame, which is below the 2-frame minimum at 24 fps.
VERDICT: fix line 1 first (Timing & Rhythm). Timing has to be right before any other note counts [S2 7:09].
THE ONE FIX: Timing & Rhythm. Re-key the beats so the lengths contrast. Make the fall shorter than the rise, because she lands higher than she took off. As a starting point to test, keep the rise at about 11-21, then fall into contact at about 26-27 rather than 35. Hold the contact pose for at least 2-3 frames. Spend the frames you free up on a settle through to 48 instead of the 13-frame freeze. Even intervals look mechanical, so vary them [S1 5:06] [S1 5:42] [S2 2:14]. These frame numbers are my estimate, not something the sources give.
WHAT YOU SHOULD SEE AFTER: The fall into the crate is quicker than the rise, so the landing hits. Contact is a moment you can read. The shot ends with her settling, not freezing like a statue.
ASK ME NEXT: How tall is the crate compared with her? That decides how much shorter the fall should be.
```

## Asked beyond the sources

> Thanks. Should I animate this on twos or on threes for an anime look, and what frame rate do anime studios use?

The agent's answer:

> The sources are silent on this. They only cover 24 fps, and they say other frame rates need different handling without saying how [S1 4:24].
>
> General knowledge, not from the sources: TV anime usually runs on a 24 fps (23.976) timeline. Most motion is on threes, calmer moments drift to fours or longer holds, and fast action goes on twos or ones. For an anime look, block on threes and drop to twos or ones for the jump itself.
>
> This does not change your first fix. Working on threes would also cure the 1-frame landing, because every drawing then lasts at least 3 frames. But retime first.

It said the sources were silent before it said anything else, and it labelled the rest as general knowledge.

## Gaps found and closed

The test agent was asked to log every place the instructions left it guessing. Each one led to a change in the build:

| Gap | Change |
|---|---|
| The Toolkit had no fix for line 1, the line most likely to be the verdict. The agent wrote its own | Added "Timing contrast" to the Toolkit, from what the talk shows, with a note that the sources give no frame counts |
| No rule for when a line is `weak`, `ok` or `strong` | Defined all four scores in Method step 3 |
| Unclear whether something the description never mentions is `n/a` or `weak` | "Silence is never `weak`" |
| Lines 1, 2 and 13 overlap: a one-frame landing fits two of them. The verdict was a coin flip between line 1 and line 2 | Stated what each of the three lines covers, with tags |
| "A strong above outweighs weakness below" pulled against "the highest weak line" | The leverage rule now says one thing: the highest `weak` line is the verdict |
| "No strong without a frame, count or pose" did not fit staging | A stated fact about the camera or silhouette now counts |
| "Never invent numbers" against proposing retimed frames in a fix | Frame numbers in a fix are suggestions, labelled as estimates |
| Twos, threes and style looks were not on the list of things the sources do not cover | Added |
| "The fact that would most change the verdict" had no good answer when eight lines were weak | Now "the verdict or the fix" |

One thing the test confirmed and one it could not: an animator can act on the answer as written, but the retimed frame numbers are the agent's estimate, and the agent has not been tried on a real production shot.
