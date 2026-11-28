---
name: blender-modeling-basics
description: Turns a simple box-like object (a table, a chair, a shelf, a crate) into an exact, numbered Blender modeling plan with the tool, toolbar location and shortcut for every step, using edit mode, selection modes, Extrude, Loop Cut, Bevel and Knife. Method distilled from 8 official Blender Fundamentals 2.80 modeling videos by the Blender Foundation; round objects such as a mug, and roofs, are outside those videos. Use when the user says "how do I model a ___ in Blender", "give me the steps to make a table in Blender", "what tools and shortcuts do I need for this model", "walk me through modeling this", "which Blender tool makes legs / a lid / a bevelled edge", or asks what Extrude, Loop Cut, Bevel or Knife do and their hotkeys.
---

# Blender Modeling Basics

Give it a simple object and it returns the steps to model that object in Blender: which mode, what to select, which tool, where the tool is in the toolbar, its shortcut, and what to set in the panel afterwards. For beginners working in Blender 2.80 or later.

Method distilled from 8 videos (0.4 hours). Each tag in square brackets is a source key and a minute. Sources and limits: `references/SOURCES.md`.

## When to use

- The user names an object to build from simple shapes: furniture, boxes, shelves, a chair, a table, a simple house, a crate.
- The user asks what one of these tools does or its shortcut: edit mode, selection modes, Extrude, Loop Cut, Bevel, Knife, Bisect, Join, Separate.

Not for: sculpting, shading and materials, UV unwrapping, lighting, rendering, rigging or animation. Curved and organic objects (a mug, a bottle, a character) are outside the sources: handle them the one way "What this does not cover" says.

## Before you start

Ask once, only if it changes the plan:

1. **The object and its parts.** Name the parts that stick out (legs, back, roof, handle). Each part that sticks out from a face needs its own face first, made with Loop Cut.
2. **Sizes.** The sources never type exact sizes. If the user wants exact dimensions, say that is outside this method and label any numbers you give as general knowledge.
3. **Blender version.** The sources show Blender 2.80.74 [S1 0:25]. In newer versions menus may have moved; say so if the user is on a later version.

If the user gives no detail, assume a default cube in the Modeling workspace and proceed.

## The method

Plan every object in this order, the order the series teaches and the order its one worked object (a chair) is built in. Write each step of your answer as: action, tool (toolbar name), shortcut, what to set, tag. When one step mixes an action from the method with a choice from outside it (which shape to add, which key locks an axis), tag the action and mark the choice "(general knowledge)" in the same line.

1. **Get into edit mode.** Open the Modeling workspace, which starts in edit mode with the toolbar on the left [S1 0:00] [S1 0:18]. From anywhere else: the mode menu at the top left, or Tab to toggle edit and object mode [S3 0:17]. Modeling means moving vertices, edges and faces, which only edit mode allows [S2 0:00].
2. **Add each separate part in object mode.** Add > Mesh in object mode makes a new object [S2 1:38]. Adding from the Add menu inside edit mode merges the shape into the current object's mesh [S2 1:08]. Choose on purpose: one mesh, or separate objects.
3. **Choose the selection mode.** Press 1 for vertex, 2 for edge, 3 for face, on the number row [S4 1:24]. Left click selects, Shift + left click adds to the selection [S4 0:00]. A selects all [S7 0:23]. Alt + left click selects a loop: in vertex and edge mode along the clicked edge, in face mode a face loop across it [S4 1:42].
4. **Shape the base block.** Select and move, rotate or scale with the transform tools [S3 0:42]. Keys used on screen: G to move [S2 1:08], S to scale [S5 1:13]. For a flat top, scale the cube down on the Z axis [S5 3:31] [S6 2:26].
5. **Cut in the faces you will need: Loop Cut.** Toolbar Loop Cut; hover to see the yellow loop, left click to cut in the middle, or left drag to slide it before releasing [S6 0:00] [S6 0:44]. Faster: Ctrl R with the loop cut tool not active, scroll the wheel for more cuts, left click to slide, right click to snap back to the middle [S6 1:31] [S6 2:04]. Change the count afterwards in the operator panel bottom left: Number of Cuts starts at 1 (shown) [S6 1:20]. For legs and a back, cut a tic-tac-toe grid: 3 by 3 faces on the top (shown) [S5 4:04] [S5 4:22]. That is two cuts in each direction (arithmetic, not stated in the sources): make two cuts one way, then two across. The same grid ends up underneath, where the chair's legs leave the four corners (shown) [S5 4:40]. For thinner parts, slide a cut toward the edge before you confirm it [S6 0:44].
6. **Pull out the parts: Extrude.** Press 3 for face mode, select the faces that become the parts [S5 4:04]. Press E to extrude along the normal, left click to confirm [S5 1:46]; or click Extrude Region in the toolbar and drag the yellow gizmo [S5 0:31]. Hold the extrude icon to pick a sub-tool [S5 2:20]:
   - Extrude Region: the default; several faces move together along their average direction [S5 0:31].
   - Extrude Along Normals: each face goes out along its own direction and the faces stay joined; use it for faces pointing different ways, or to add thickness [S5 2:20] [S5 2:53].
   - Extrude Individual: each face extends on its own; spikes and bumps; select faces, not loose vertices or edges [S5 2:53].
   - Extrude to Cursor: extrude to where you click; Ctrl + right click in edit mode [S5 2:53] [S5 3:31].
   For a smaller step (a narrower box on top of a box): extrude, right click to cancel the move, S to scale the new face down, then extrude again [S5 1:13] [S5 1:46].
7. **Soften hard edges: Bevel.** Select the edges (A for all), Ctrl B or the Bevel tool, drag, left click to confirm [S7 0:23]. In the panel set Width, Segments (more segments, rounder corners) and Profile [S7 1:05]. Ctrl Shift B bevels vertices only [S7 1:39]. To keep it editable, use the Bevel modifier from the wrench tab instead, with Limit Method Angle to bevel only the sharper corners [S7 2:28] [S7 3:04].
8. **Add edges by hand: Knife.** Toolbar Knife; click or drag across faces to cut [S8 0:00]. Double click or E to start a new line [S8 0:25]. Space or Enter to confirm [S8 0:41]. To slice the whole mesh with a plane, hold the knife icon and pick Bisect, draw the line, then in the panel tick Fill to close the opening and Clear Inner or Clear Outer to delete one side [S8 0:55] [S8 1:30] [S8 1:52].
9. **Combine or split objects.** In object mode select the objects and press Ctrl J to join [S3 2:39]. In edit mode select a part, Mesh > Separate > Selection to split it off [S3 2:49].

Not every object needs every step. Keep the order of the ones you use.

### The worked object: a chair, as the series builds it

1. Select the default cube, Tab into edit mode, scale it down along the Z axis so it is flat [S5 3:31]. (The sources do not say which key locks the axis.)
2. Loop Cut a tic-tac-toe grid so there are four corner faces for the legs and a row of faces for the back [S5 4:04] [S6 2:26].
3. Press 3 for face mode; select the faces for the back and the legs [S5 4:04]. In the finished chair the back rises from a row of faces on top and the legs drop from the four corner faces underneath (shown) [S5 4:40].
4. Hold the extrude icon, pick Extrude Along Normals, drag once: back and legs come out together [S5 4:36]. The finished chair has 54 faces (shown) [S5 4:40].

A table is this chair without the back. The sources never build one, so say that when you use it, and label these three lines as inference:

- Same flat slab and the same grid. Select only the four corner faces underneath.
- Those four faces all point down, so plain Extrude (E) moves them together [S5 0:31]. The chair needed Extrude Along Normals because its back and its legs point different ways [S5 2:20].
- To see the underside you have to turn the view, which these sources do not teach.

## Rules that always hold

1. While a tool runs, left click confirms and right click cancels (4 sources) [S5 1:46] [S6 0:44] [S7 0:23] [S8 0:25]. What cancel leaves behind differs by tool: see rules 5 and 6.
2. Every tool has a toolbar way and a shortcut; give both (5 sources each) [S1 0:59] [S6 1:31].
3. After any action, the operator panel bottom left can still change it: expand it (3 sources) [S6 1:07] [S7 0:55] [S8 1:30].
4. Hold a toolbar icon to reach its sub-tools (2 sources) [S5 2:20] [S8 0:55].
5. "if you right click while dragging the manipulator, you can cancel the extrude, but it will not remove the duplicate faces" [S5 1:13]. Press Ctrl Z if that was an accident [S5 1:46].
6. "I do warn you not to right click during this stage as it will cancel the cuts you have just made" [S8 0:25]. Confirm knife cuts with Space or Enter first.
7. Use Ctrl R only when the loop cut tool is not active; with it active, Ctrl R just starts a slide [S6 1:31].
8. Vertices from two different objects cannot be connected, even when both are in edit mode; join the objects first [S3 1:57].
9. Ctrl Z undoes step by step, back into edit mode if needed [S3 0:42].

## Check before you hand over

- Does every step name the mode (object or edit) and the selection mode (1, 2 or 3) it needs?
- Does every tool step give both the toolbar name and the shortcut?
- Is every part that sticks out preceded by a Loop Cut (or Knife) step that makes its face?
- Do the steps follow the method's order: mode, add, select, shape, loop cut, extrude, bevel, knife, join?
- Does every step taken from this method carry a tag, and is every step from outside it labelled "general knowledge, not from the sources"?
- Is each confirm and cancel stated, with the extrude and knife warnings where they apply?

## What this does not cover

The sources are silent on these. When the object needs one, say "the method is silent on this" first, then help from general knowledge and label each such step. If more than half of the plan would be general knowledge, say that this skill is the wrong tool for that object, give a short outline at most, and stop there.

- Exact sizes: typing values, the N sidebar, units, snapping
- Round objects: cylinders, hollowing a mug, handles; the Solidify, Mirror and Subdivision Surface modifiers
- Roofs and gables, merging vertices, deleting or dissolving geometry
- Inset, Spin, Edge Slide, Shrink/Fatten, Poly Build: in the toolbar on screen, never explained [S1 0:25]
- Viewport navigation and rotating with R as a lesson
- Changes after Blender 2.80

## Reference files

- `references/core.md`: the full cited core this skill was built from. Open it for counts, defaults and anti-patterns.
- `references/SOURCES.md`: every source, what was left out, how far to trust this
- `references/example.md`: one worked run
