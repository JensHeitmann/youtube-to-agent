# Failure modes

How these builds go wrong, and the guard for each. Every row comes from a real build that was rejected or had to be redone.

## Content the sources never contained

| What happened | Why | Guard |
|---|---|---|
| A rule about how the creator closes videos, stated confidently, that the creator never follows | Written from an impression of the videos | Count it across the corpus before it enters the core (`find --count`, or a tally by hand) |
| Quotes that were "condensed" while still inside quotation marks | Tidying the wording during synthesis | `check` matches every tagged quote word for word. Paraphrase without the marks |
| A line added because it would score better with a reviewer | Optimising for the grader | Nothing is added to move a score. Additions go to builder's notes |
| One memorable line applied as a universal law | Over-reading a single source moment | Measure where and how often the source does it |
| Gaps quietly filled from general knowledge | Wanting the build to feel complete | Name the gaps. The build says when the sources are silent |

## Thin or wrong reading

| What happened | Why | Guard |
|---|---|---|
| A study built from video titles | Skipping the transcripts to save time | Rule 2: read every source in full |
| "It glances over too much": bullet points with no connecting logic | Notes reduced to fragments, then written up | Notes keep the reasoning: the claim and why. The method keeps the order |
| The visual half of a tutorial missing | Transcript only, for a screen recording | Run the frames pass. Grade values shown or said |
| A video's title promised content the video did not have | Trusting metadata | Compare each title with its transcript. Read the low-speech flag |
| A "full course" video doubled the weight of its parts | A compilation of videos already in the corpus | `fetch` flags "mostly repeats" and names the sources it overlaps: keep one copy |
| Dubbed-audio captions read as the original | The plain English track was a back-translation | `fetch` reads each video in the language it is spoken in, and flags a machine translation when one is asked for |

## The build changed the source's system

| What happened | Why | Guard |
|---|---|---|
| Extra approval steps and tools added to a method that had none | The builder's own habits | Rule 3: their system, one to one. Yours goes in builder's notes |
| Two sources' advice averaged into a third thing | Avoiding a ruling | Disagreements get both sides and a stated ruling |
| The expert's order rearranged to look tidier | Treating order as formatting | Keep the source's order: which check comes first is part of the method |
| A distilled expert that sounds like the user | The builder's session carried the user's voice and preferences | Keep the user out unless they asked for a tailored version |

## Wrong shape

| What happened | Why | Guard |
|---|---|---|
| A skill that never triggers | The description says what it is, not when | Trigger phrases in quotes |
| An agent that returns ten problems | No rule forcing a choice | One binding constraint, one fix |
| "It depends" answers from a persona | Drift to generic consultant voice | An anti-drift hard rule |
| An agent file that only points at other files | Treating AGENT.md as an index | Self-containment: it must run alone |
| A build too long to follow | Every detail inline | Short main file, depth in references |
| A method forced onto the wrong job | Never checking whether the format fits the idea | Write the job line first. Check the method against it before building |

## Process

| What happened | Why | Guard |
|---|---|---|
| Errors the builder could not see in its own work | Self-review | A fresh agent for the cold test, a second reviewer for drift |
| Parallel readers overwrote each other's notes | Shared scratch files | One set of output files per reader |
| A machine brought down by too many agents and downloads at once | No cap | Two or three readers at a time |
| A long wait with no explanation | Whisper started silently | Say why before transcribing |
| A corpus presented as deeper than it was | Leaving out the count | State videos, hours and point of view up front |
| Download details published with the corpus | Raw downloader metadata includes signed URLs that carry an IP address | `fetch` keeps a short list of safe fields and discards the rest |
| Transcripts shipped inside the build | Convenience | Builds carry tags and links. Transcripts stay in the work folder |
