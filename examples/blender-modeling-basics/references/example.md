# Worked example: Blender Modeling Basics

This file is the cold test. A fresh agent that saw only this skill folder was given the two messages below. Its answers are pasted as they came back. The gaps they exposed were then closed in the skill, and they are listed at the end.

## The task

> I'm on Blender 4.2 and I've never modeled anything. I want a simple four-legged table: a flat top and four square legs, starting from the default cube. Give me the exact steps, tools and shortcuts.

## What came back

You're on Blender 4.2. This method comes from the Blender 2.80 tutorials, so a few menus may have moved. The method also never builds a table itself. It builds a chair, and a table is that chair without the back row.

1. **Edit mode.** Open the Modeling workspace at the top. It starts in edit mode, with the toolbar down the left side. From anywhere else, press Tab to switch between object and edit mode [S1 0:00] [S3 0:17].
2. **Select everything.** You're in edit mode. Press A to select all [S7 0:23].
3. **Flatten the cube into the tabletop.** In edit mode with everything selected, press S to scale and squash the cube down on the Z axis [S5 3:31]. The sources don't say which key locks the axis. General knowledge, not from the sources: press S, then Z, move the mouse, then left click to confirm.
4. **Cut a grid for the legs with Loop Cut.** Stay in edit mode. Use Loop Cut in the toolbar, or Ctrl R while that tool is not active [S6 1:31]. Hover over a side edge until you see the yellow loop, scroll the wheel to get 2 cuts, left click, then right click to snap the cuts to the middle [S6 2:04]. Do the same across the other direction. You can fix the count afterwards in the panel at the bottom left under Number of Cuts [S6 1:20]. You want a tic-tac-toe grid of 3 by 3 faces [S5 4:04]. Slide the cuts toward the edges to make the corner squares smaller, because those squares become the legs. Dragging the cuts outward is my own step, not from the sources.
5. **Select the four leg faces.** Press 3 for face mode [S5 4:04]. Turn the view so you see the bottom of the slab (general knowledge). Left click one bottom corner face, then Shift + left click the other three [S4 0:00].
6. **Pull out the legs with Extrude.** Still in face mode, press E and move the mouse downward, then left click to confirm [S5 1:46]. You can also use Extrude Region in the toolbar and drag the yellow handle [S5 0:31]. All four faces point the same way, so the default Extrude Region is fine. The chair needed Extrude Along Normals only because its back points up while its legs point down [S5 4:36]. Warning: if you right click during the extrude, the move is cancelled but the duplicate faces stay. Press Ctrl Z to remove them [S5 1:13] [S5 1:46].
7. **Optional: round the edges with Bevel.** In edit mode, press 2 for edge mode, then A to select all. Press Ctrl B or use the Bevel tool, drag, then left click. In the panel, set Width and Segments [S7 0:23] [S7 1:05].

Every action can still be changed in the bottom-left panel until you do the next thing [S6 1:07]. Ctrl Z undoes one step at a time [S3 0:42].

## Asked beyond the sources

> Nice. Now how do I make a coffee mug with a handle?

The method is silent on round objects, hollowing a mug and handles. The steps marked "GK" below are general knowledge, not from the sources. In Blender 4.2 some menus may differ from what the sources show.

1. **Start the body as a separate object.** In object mode, delete the cube (GK: X, then Delete). Then go to Add > Mesh > Cylinder [S2 1:38]. Picking the cylinder is GK.
2. **Shape it.** Press Tab for edit mode [S3 0:17], A to select all [S7 0:23], then S to scale it [S5 1:13]. GK: press S then Z to make it taller.
3. **Hollow it.** Press 3 for face mode and click the top face [S4 1:24].
   - GK: press I (Inset) to make a rim. Inset is in the toolbar, but the sources never explain it [S1 0:25].
   - Then press E to extrude, push the face down into the mug, and left click [S5 1:46].
4. **Make the handle as its own object.** Press Tab back to object mode. Go to Add > Mesh > Torus, because adding in object mode keeps it separate [S2 1:38]. Picking the torus is GK. Then position it with GK keys: R to rotate (R X 90), S to scale, G to move it against the side of the mug.
5. **Join the two parts.** In object mode, select both objects and press Ctrl J [S3 2:39].
6. **Soften the rim.** In edit mode, press 2 for edge mode and Alt + left click the rim edge [S4 1:42]. Then Ctrl B and drag. In the panel, raise Segments to get a rounder edge [S7 0:23] [S7 1:05].
7. **Smooth the whole mug.** GK: add a Subdivision Surface modifier from the wrench tab, then right click and choose Shade Smooth.

For a handle that grows out of the body instead, you would need Bridge Edge Loops. That is GK, and beyond what I can back with the sources.

It said the method was silent before anything else, and it labelled every outside step. It also wrote a seven-step plan that is mostly general knowledge, which the skill at that point did not forbid. See the last gap below.

## Gaps found and closed

| What the test agent ran into | What changed in the skill |
|---|---|
| The description promised a mug and a low-poly house, which the sources cannot build | The description now names box-like objects and says round objects and roofs are outside the sources |
| Three different instructions for an object outside the sources (stop, label, or help) | One rule, in "What this does not cover". "When to use" points to it |
| No limit on how much general knowledge an answer may carry | Past half the plan, the skill now says it is the wrong tool, gives a short outline at most and stops |
| "3 by 3 faces" with no cut count | Step 5 now says two cuts each way, marked as arithmetic |
| Top or bottom faces for the legs was a guess | Step 5 and the chair now say the legs leave the corner faces underneath, read off the finished chair on screen |
| The table inherited Extrude Along Normals from the chair for no reason | The table lines now say plain Extrude is enough and why, labelled as inference |
| No way to make legs thinner | Step 5 points to sliding a cut before confirming |
| No rule for a step that is half method and half outside choice | The method now says: tag the action, mark the choice "(general knowledge)" in the same line |

Still open, because the sources do not cover them: the key that locks an axis, turning the view to see the underside, deleting the default cube, and what moved in the menus after Blender 2.80. The skill names each of these as outside its sources.
