# Core: Blender 2.80 mesh modeling basics (edit mode, selection, extrude, loop cut, bevel, knife)

> The neutral middle. Everything the sources teach, organised and cited, before it becomes a skill or an agent. Nothing here is the builder's opinion except the last section.

- **Job:** After this I can hand it a simple object to model in Blender (a table, a mug, a low-poly house) and get the exact steps, tools and shortcuts.
- **Corpus:** 8 videos, 0.4 hours (22 minutes), 4,080 words. All from the official Blender channel, the Blender Fundamentals 2.80 series produced by Dillon Gu (2019, Blender 2.80.74 on screen). One voice, not eight independent ones. The channel sells nothing in these videos; it points to blender.org and the Development Fund. Licence: CC BY, Blender Foundation.
- **Teachers / examples:** all eight are teachers and screen tutorials. The chair built in S5 and S6 is the only worked object.

## The governing idea

> Modeling is the manipulation of a mesh's building blocks, vertices, edges and faces, in edit mode. [S2 0:00] [S1 0:00]

"Vertices edges and faces" recurs 7 times across S1, S2, S3, S4; edit mode is named in 8 of 8 sources. It rules out working on whole objects in object mode when the goal is shape.

## Consensus (two or more sources agree)

C1. Every tool is taught twice: first from the toolbar on the left ("quick tools menu"), then "for hotkey users" with a key. Toolbar: 5 of 8 (S1, S5, S6, S7, S8). Hotkey line: 5 of 8 (S3, S4, S5, S6, S7). (shown)
C2. While a tool runs, left click confirms and right click cancels. 4 of 8: [S5 1:46] [S6 0:44] [S7 0:23] [S8 0:25]. (shown) The meaning of "cancel" differs by tool, see T1 and anti-patterns.
C3. After an operation, an operator panel appears bottom left; expand it to change the operation after the fact. 3 of 8: [S6 1:07] [S7 0:55] [S8 1:30]. (shown)
C4. Click and hold (drag) a toolbar icon to open its sub-tools. 2 of 8: extrude sub-tools [S5 2:20], Bisect under the knife [S8 0:55]. (shown)
C5. Shape a chair from one cube: flatten it, loop cut a grid so legs and back have their own faces, then extrude them. 2 of 8: [S5 3:31] [S5 4:04] [S6 2:26]. (shown)
C6. Ctrl Z undoes, including back into edit mode. 2 of 8: [S3 0:42] [S5 1:46]. (said)

## The method

The order the series teaches it, which is also the order the chair is built in.

1. **Be in edit mode.** Modeling workspace opens in edit mode [S1 0:00]; elsewhere use the mode menu top left or Tab [S3 0:17]. (shown)
2. **Add geometry in the right mode.** Add in object mode for a separate object (Add > Mesh) [S2 1:38]; add in edit mode only to merge the new shape into the current object [S2 1:08]. (shown)
3. **Pick a selection mode.** 1 vertex, 2 edge, 3 face, on the number row; Shift + 1/2/3 or Shift-click the header icons to combine [S4 0:48] [S4 1:24]. Left click selects, Shift + left click adds [S4 0:00]; A selects all [S7 0:23]; Alt + left click selects a loop [S4 1:42]. (shown)
4. **Shape the base.** Select and move, rotate, scale with the transform tools [S3 0:42]; keys seen used: G move [S2 1:08], S scale [S5 1:13], and R, S, G on the key overlay [S4 0:00]. Chair: scale the cube down on Z to flatten it [S5 3:31] [S6 2:26]. (shown)
5. **Add edges where you need faces: Loop Cut.** Toolbar Loop Cut, hover for the yellow preview, click to cut in the middle or drag to slide [S6 0:00] [S6 0:44]. Or Ctrl R with the tool not active, scroll for more cuts, left click to slide, right click to centre it [S6 1:31] [S6 2:04]. Set Number of Cuts in the operator panel (default 1) [S6 1:20]. Chair: a tic-tac-toe grid, 3 by 3 faces on top [S5 4:04] [S5 4:22]. (shown)
6. **Pull out new parts: Extrude.** Face select mode, select the faces [S5 4:04]; E or the toolbar gizmo moves the extrusion along the normal [S5 0:31] [S5 1:46]. Pick the sub-tool: Extrude Region (default), Along Normals (several faces facing different ways, thickness), Individual (each face separately, spikes), To Cursor (Ctrl + right click) [S5 2:20] [S5 2:53] [S5 3:31]. Chair: select the back row and the four corner faces, Extrude Along Normals, one drag [S5 4:36]. (shown)
7. **Soften hard edges: Bevel.** Select (A for all), Ctrl B or the Bevel tool and drag, left click to confirm; set Width, Segments, Profile in the panel [S7 0:23] [S7 1:05]. Ctrl Shift B for vertex only [S7 1:39]. Non-destructive option: Bevel modifier from the wrench tab, Limit Method Angle to bevel only sharper corners [S7 2:28] [S7 3:04]. (shown)
8. **Cut custom edges: Knife.** Toolbar Knife, click or drag to cut, double click or E to start a new line, Space or Enter to confirm; never right click before confirming [S8 0:00] [S8 0:25] [S8 0:41]. Bisect (hold the knife icon) to slice the mesh with a plane; Fill and Clear Inner/Outer in the panel [S8 0:55] [S8 1:30]. (shown)
9. **Organise objects.** Join with Ctrl J in object mode [S3 2:39]; separate a part with Mesh > Separate > Selection in edit mode [S3 2:49]. (shown)

## Frameworks and named tools

| Tool | Key | Use | Tag |
|---|---|---|---|
| Toggle edit/object mode | Tab | switch modes | [S3 0:17] |
| Vertex / Edge / Face select | 1 / 2 / 3 | choose what a click picks | [S4 1:24] |
| Loop select | Alt + left click | edge loop (vertex, edge mode) or face loop (face mode) | [S4 1:42] |
| Select all | A | | [S7 0:23] |
| Fill | F | edge between two vertices of one object | [S3 1:57] |
| Join | Ctrl J | objects into one | [S3 2:39] |
| Extrude | E | along the normal | [S5 1:46] |
| Extrude to Cursor | Ctrl + right click | rough, fast | [S5 3:31] |
| Loop Cut and Slide | Ctrl R | scroll for count | [S6 1:31] |
| Bevel | Ctrl B | | [S7 0:23] |
| Vertex bevel | Ctrl Shift B | | [S7 1:39] |
| Knife | toolbar; E new cut, Space/Enter confirm | | [S8 0:25] [S8 0:41] |
| Undo | Ctrl Z | | [S3 0:42] |
| Move / Scale | G / S | | [S2 1:08] [S5 1:13] |

## Numbers and thresholds

| What | Value | Shown or said | Tag |
|---|---|---|---|
| Loop cut defaults | Cuts 1, Smoothness 0, Falloff Inverse Square, Factor 0 | shown | [S6 1:20] |
| Chair grid | 3 by 3 faces on top, 30 faces in the slab | shown | [S5 4:22] |
| Finished chair | 54 faces | shown | [S5 4:40] |
| Bevel tool panel | Width Type Offset, Segments 1, Profile 0.500, Material -1 | shown | [S7 1:15] |
| Bevel modifier defaults | Width 0.1m, Segments 1, Profile 0.50, Limit Method None | shown | [S7 2:45] |
| Bevel segments | more segments, rounder corners | said | [S7 1:05] |
| Version on screen | Blender 2.80.74 | shown | [S1 0:25] |

## Disagreements

T1. Loop cut click behaviour differs by entry point. Toolbar: a click cuts in the middle at once [S6 0:00]. Ctrl R: a click goes into slide [S6 2:04]. Ruling: by the job, both correct; state which one the user is using.
No conflicts between videos; one producer.

## Single-source points

- Edit mode undo history survives the switch back to object mode [S3 0:42]
- Multi-object edit mode: several objects editable at once but cannot be connected until joined [S3 1:57]
- A cancelled extrude leaves duplicate faces in place; use that to scale an inset face, or Ctrl Z to remove [S5 1:13] [S5 1:46]
- Loop direction: in face mode the face loop runs perpendicular to the clicked edge [S4 1:42]
- Bevel material index colours the bevel faces [S7 1:54]
- Knife key hints live in the status bar while the tool is active [S8 0:55] [S8 0:22]

## Anti-patterns

- Adding a primitive in edit mode when you wanted a separate object [S2 1:08]
- Pressing Ctrl R while the loop cut tool is already active [S6 1:31]
- Right clicking a knife cut before confirming: it cancels the cuts [S8 0:25]
- Leaving a cancelled extrude in place by accident: duplicate faces [S5 1:46]
- Extrude Region on faces that face different ways when you wanted each to go outwards [S5 2:20]
- Bevel modifier with Limit Method None when only some edges should bevel [S7 2:28]

## Vocabulary and the sources' own words

- Mesh: "a collection of vertices edges and faces that describe the shape of a 3d object" [S2 0:00]
- Normal: "the vector that sticks out perpendicular to the surface of a face" [S5 0:00]
- Quick tools menu: the series' name for the toolbar on the left (10 times, 5 sources)
- Operator panel: the panel bottom left after an action
- "for hotkey users": the series' signal that a shortcut follows (5 sources)

## What the sources do not cover

- Exact sizes: typing values, the N sidebar, dimensions, units, snapping to numbers
- Inset (I), merge, delete, dissolve, spin, edge slide, shrink/fatten: in the toolbar but not taught
- Cylinders and round objects (a mug: hollowing, a handle), Solidify, Mirror, Subdivision Surface modifiers
- Roofs and gables (a low-poly house), merging vertices
- Viewport navigation and the transform keys G, R, S as a lesson (other videos in the playlist, outside scope)
- Object mode transforms, apply scale, origins
- Anything after Blender 2.80: menus and defaults may have moved

## Builder's notes

- The user scoped out "Select & Transform" (#4). It teaches G, R, S and axis locking, which every object in the job needs. Adding it would close the biggest gap.
- The on-screen key overlay is a richer shortcut source than the speech; a later pass could read it from more frames.
- The job's examples (mug, house) need tools the corpus does not teach. The build must say so and label anything beyond the sources.
