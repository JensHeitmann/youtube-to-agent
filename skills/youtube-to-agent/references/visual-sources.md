# Visual sources

A transcript is the whole lesson for a talking head. For a screen tutorial it is the narration over the lesson. "Set this to about here, then drop that down a bit" is a complete instruction only if you can see the screen.

## When to run a frames pass

| Source | Frames? |
|---|---|
| Talking head, interview, podcast | No |
| Slides with numbers, charts or frameworks | Yes, at the slides |
| Screen tutorial: 3D, editing, design, code, spreadsheets, any app | Yes |
| Animation, film or motion craft taught by showing | Yes, with more overview sheets |

A quick test: search the transcript for pointing words. Many hits means the screen is carrying content.

```bash
yt2agent find "you can see|right here|this setting|set this" --regex --count --corpus <corpus>
```

## The three passes

**Overview.** One or more contact sheets, 36 thumbnails each, evenly spaced. Use it to see the shape of the video: where the interface is on screen, where the result is shown, where the speaker is just talking.

```bash
yt2agent frames S2 --corpus <corpus> --overview
yt2agent frames S2 --corpus <corpus> --overview --sheets 3     # a denser look at a long video
```

**Cues.** Full-size stills at the moments the words point at the screen ("as you can see", "click", "set this to", a number with a unit). Automatic, capped at 24 by default.

```bash
yt2agent frames S2 --corpus <corpus> --cues --max-frames 40
```

**At.** Stills at the timestamps you chose while reading. This is the precise pass: your notes say what to look for at each one.

```bash
yt2agent frames S2 --corpus <corpus> --at 4:12,9:30,14:05
yt2agent frames S2 --corpus <corpus> --at 4:12 --height 1080   # small interface text
```

With no flags, `frames` runs overview and cues together. Each run adds to `frames/INDEX.md`, which lists every still with its time, why it was taken, and what was being said.

## Reading a frame

Open the still and write down what the transcript could not give you:

- Exact values in fields, sliders and node settings
- Which menu, panel or tab is open, and the path to it
- Names of tools, nodes, layers and presets
- The before and the after
- A diagram or framework drawn on a slide

Put each one in the notes with the frame's timestamp as its tag and the grade **shown**.

## Shown beats said

When a number is both spoken and visible, use the visible one. Auto-captions mishear numbers constantly ("fifteen" for "fifty", a dropped decimal point), and speakers round aloud what the screen shows exactly.

Carry the grade into the build. A setting marked (shown) was read off the screen. A setting marked (said) was heard and may be approximate.

## Teachers and examples

A tutorial's own look is not the lesson. A video teaching a film technique is usually a screen recording with a voice over it: its framing and pacing are not what the user wants copied. Take the method from the teachers and the craft from the examples, and keep track of which is which.

## Sound

When the lesson is the sound itself (sound design, mixing, music, how an edit is scored), frames and words both miss it. If [Earshot](https://github.com/Leonxlnx/earshot) is installed (`yt2agent setup --with-earshot`), you can get a description of a stretch of audio:

```bash
yt2agent listen S2 --corpus <corpus> --at 1:30 --seconds 20
```

It is optional and heavy. Most builds never need it.

## Cost

The video is downloaded once at 720p, used, and deleted (`--keep-media` keeps it). A ten-minute tutorial takes about ten seconds end to end on a normal connection. Images are large for a model to read: look at the overview sheet first and open only the stills that matter.
