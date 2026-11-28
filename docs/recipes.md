# Recipes

Things to point the skill at, with the words to say and the sources that work best. Each recipe is a starting request. The skill asks for what it still needs.

Two rules hold for all of them:

- **State the job.** "After this I can hand it ___ and get ___." It decides which videos matter and what the build is for.
- **Pick teachers on purpose.** Three to twelve videos from people who do the thing beat fifty from people who talk about it.

## Writing and selling

### Cold email

> Make me an agent that audits my cold emails. Use these videos: `<links>`. After this I can paste a draft and get the one change most likely to raise replies, with the rewrite.

Sources: practitioners who show real campaigns and reply numbers. Leave out videos that are mostly a tool demo. Ask for **both** if you also want a skill that writes the first draft; the agent then reviews what the skill wrote.

### Script writing

> Turn these screenwriting lectures into a skill. After this I can give it a premise and get a beat outline in the method these teachers use: `<playlist>`

Sources: lectures and breakdowns from working writers. Tell the skill which videos are **teachers** (they explain the method) and which are **examples** (a breakdown of one finished film). It reads them differently.

### Short-form hooks

> Build a hook reviewer from this channel's videos about openings: `<channel link>`. After this I can paste the first three lines of a script and get a verdict and a fix.

Sources: one creator's own explanations, so the result has a single point of view. Say "use about ten, newest first".

### Sales calls

> Make an agent from these call breakdowns that reviews a call transcript and tells me where I lost the deal: `<links>`

Sources: recorded breakdowns where the coach stops the tape and explains. Long videos are fine; transcripts are cheap.

## Visual crafts

These are screen tutorials. The skill pulls frames and reads settings off the screen, so the build carries real values.

### 3D modeling

> Turn the modeling lessons in this playlist into a skill: `<playlist>`. After this I can name a simple object and get the exact steps, tools and shortcuts.

Worked example in this repo: [`examples/blender-modeling-basics`](../examples/blender-modeling-basics).

### Animation

> Make me an agent from these videos that reviews my animation shots and tells me the one thing to fix first: `<links>`

Worked example in this repo: [`examples/animation-reviewer`](../examples/animation-reviewer).

### Video editing

> Make a skill from these editing tutorials: `<links>`. After this I can describe a talking-head clip and get the cut list: where to cut, what to put on screen, how to pace it.

Sources: tutorials where the editor works in the timeline on screen. If you also have finished videos you admire, add them as **examples**: the skill takes the method from the teachers and checks it against the examples.

### Colour grading, motion design, photo editing, UI design

Same shape as editing. Say which app the tutorials use, and ask for `--height 1080` frames if the interface text is small ("the panel values matter, read them off the screen").

## Sound

### Sound design and mixing

> Make a skill from these sound design tutorials: `<links>`. The sound itself matters, so listen to the examples.

Transcripts and frames both miss what a sound is like. Install the optional listener first: `yt2agent setup --with-earshot`. It is a large download and most builds never need it.

## Technical

### A conference talk into a coding skill

> Turn this talk into a skill my agent follows when it writes database migrations: `<link>`

Sources: one or two talks with slides. The frames pass reads the slides, where the real rules usually are.

### A tool's tutorial series

> Make a skill from this official tutorial series so you can use the tool properly: `<playlist>`

Sources: the vendor's own series. The build will say plainly that the vendor is the source and has a product to sell.

## One expert, many videos

> Build an agent that thinks like this person about pricing. Use their channel, the 12 most relevant long videos: `<channel link>`

Ask for an agent with a persona only when one person's point of view is the value. The skill counts what they do across videos before it writes a rule, so one memorable line does not become a law.

## Tips

- **A channel is a lot.** Let the skill list it and propose a selection. Past 20 videos it asks first.
- **Mixed opinions are useful.** When sources disagree, the core records both sides and how the disagreement was settled.
- **Private or sign-in videos** need your browser's cookies: see [troubleshooting](../skills/youtube-to-agent/references/troubleshooting.md).
- **Other languages** work with nothing extra: each video is read in the language it is spoken in, and the build is written in yours. Quotes stay in the original language. Machine-translated captions are paraphrased, never quoted.
- **Publishing a build?** Use sources whose licence allows it, and keep the `SOURCES.md` credits. See the note on responsible use in the [README](../README.md#responsible-use).
