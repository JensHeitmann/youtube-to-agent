# Worked examples

Two builds made with this skill. Open them to see what you get before you install anything.

| Example | Form | Built from | What it does |
|---|---|---|---|
| [`blender-modeling-basics`](blender-modeling-basics) | Skill | 8 lessons from the Blender Fundamentals playlist | Give it a simple box-like object (a table, a shelf, a crate) and get the steps, tools and shortcuts |
| [`animation-reviewer`](animation-reviewer) | Agent | A Blender Conference talk and a lesson on timing | Give it a description of a shot and get a verdict and the one fix that matters most |

## How they were made

Each one was built by a fresh agent that had never seen this repo. It was handed the skill, a one-line request, and nothing else. A second fresh agent then ran the cold test: it saw only the finished build folder, was given a real task, and its output went into the example file unedited.

The requests, word for word:

> Turn the modeling lessons in this playlist into a skill: https://www.youtube.com/playlist?list=PLa1F2ddGya_-UvuAqHAksYnB0qL9yWDO6 . After this I want to hand it a simple object to model in Blender (a table, a mug, a low-poly house) and get the exact steps, tools and shortcuts.

> Make me an agent from these two videos that reviews my animation shots and tells me the one thing to fix first: https://www.youtube.com/watch?v=wtJeoPAGbfY https://www.youtube.com/watch?v=yaQqg3VtrUo

The gaps each cold test exposed were then closed in the build, and they are listed at the end of its example file. Where the skill itself let those agents down, the skill was fixed.

## What to look at

- **The main file** (`SKILL.md` or `AGENT.md`). Every rule ends in a tag such as `[S1 4:12]`: source 1, four minutes twelve seconds in.
- **`SOURCES.md`**. The videos with links, what was left out and why, and a plain paragraph on how far to trust the result.
- **The example file** (`references/example.md` or `EXAMPLE.md`). The cold test: the task, what the agent returned, and the gaps it exposed.

## Checking one yourself

The transcripts are not in this repo. To run the checker on an example, fetch its sources first:

```bash
yt2agent fetch "https://www.youtube.com/watch?v=wtJeoPAGbfY" "https://www.youtube.com/watch?v=yaQqg3VtrUo" --out corpus
yt2agent check examples/animation-reviewer --corpus corpus
```

Auto-captions can change over time, so a quote that matched on the day of the build may need a second look later.

## Credit

Both examples are built from videos published under the Creative Commons Attribution licence.

- Blender Fundamentals 2.8 and "The Principles of Animation" (Blender Conference 2017, Hjalti Hjalmarsson): Blender Foundation, [youtube.com/@BlenderOfficial](https://www.youtube.com/@BlenderOfficial).
- "3 Tips to improve your SENSE OF TIMING for animation!": Jean-Denis Haas.

The examples paraphrase these videos and quote short lines with a timestamp. They are not a substitute for watching them.

## Other fields

Cold email, script writing, editing, sound design and more work the same way. [`docs/recipes.md`](../docs/recipes.md) has a starting request for each.
