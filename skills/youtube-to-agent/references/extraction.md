# Extraction: from transcripts to a core

How raw video becomes a core you can build from. Each layer loses detail on purpose, so the detail has to be right before it is compressed.

```
transcripts and frames  ->  notes per video  ->  CORE.md  ->  the build
   (everything said)        (everything useful,    (weighed,     (compressed
                             tagged and graded)     ruled on)     to run cold)
```

Never skip a layer. Writing a build straight from transcripts is how invented content gets in: by the time you write the method you are working from a memory of the videos.

## Contents

1. Reading
2. The notes schema
3. Tags and grades
4. Splitting the reading across agents
5. Weighing: consensus, disagreements, single-source points
6. Counting before claiming
7. Quotes
8. Incentives and dated sources
9. Honest scale

## 1. Reading

Read each transcript from the first line to the last. Auto-captions have no punctuation and mishear names and numbers, so read for meaning and check anything precise against a frame or a second source.

Before you trust a source, compare its title with its content. A video titled for one result can be a livestream with fourteen minutes of music and no mention of that result. `fetch` flags low speech and near-duplicates; the rest is your judgement.

Decide what each source is:

| Kind | How to read it |
|---|---|
| Teacher | Its words are the method. Take steps, rules and numbers. |
| Example | It shows the result. Take what it does, measured, not what it says. |
| Interview or talk | Claims and stories. Grade the evidence hard. |
| Screen tutorial | Half the content is on screen. Plan a frames pass. |

A how-to video is not an example of the thing it teaches. A tutorial about video essays is usually not itself a good video essay.

## 2. The notes schema

One file per video, `notes/S1.md`, from `assets/templates/NOTES.md`. The sections are fixed so notes from different readers can be merged:

- **Claims and principles**: one line each
- **Steps and procedures**: in the order given, with their numbers
- **Named frameworks and tools**: the name as the source says it, plus its formula or test
- **Numbers, settings, thresholds**
- **Examples and cases**: the example and what it is used to prove
- **The source's own words**: short exact quotes
- **Warnings and anti-patterns**
- **Moments where the screen matters**: timestamps for the frames pass
- **What the source sells or gains**
- **Open questions**

Write in your own words everywhere except the quotes section. Notes that copy sentences become a build that copies sentences, and `check` fails any run of 40 or more words lifted from a transcript.

## 3. Tags and grades

Every line carries a tag: `[S2 4:12]`, the source key from `SOURCE-MAP.md` and the minute and second where the point starts. Use the timestamp at the head of the transcript paragraph, or `yt2agent find "<a few of the words>"` for the exact line. `check` rejects a tag whose source does not exist or whose time is past the end of the video.

Every claim also carries a grade:

- **shown**: demonstrated on screen, backed by data in the video, or read off a frame
- **said**: asserted by the speaker
- **folklore**: repeated as common knowledge with no support in the video

Grades travel into the core. A build made of "said" and "folklore" should say so in its sources file.

## 4. Splitting the reading across agents

Past about six videos or 40,000 words, split the reading:

- Two or three readers at a time. More than that overloads an ordinary machine and returns notes faster than you can review them.
- Each reader gets its own list of source keys and writes only its own `notes/S*.md` files. Readers that share a scratch file overwrite each other.
- Every reader gets the same schema and the same instruction: read in full, tag every line, your own words, return notes and not conclusions.
- Split by topic when the corpus has natural halves (copy in one batch, deliverability in the other). It keeps each reader's context coherent.
- Spot-check each returned file: pick five tags and confirm each against the transcript with `yt2agent find`.

## 5. Weighing: consensus, disagreements, single-source points

Sort every note into one of three piles.

**Consensus.** Two or more independent sources say it. This is the top of the build: the prime directive and the first principles come from here. Record the count, "5 of 7 sources", and all the tags. Two videos from the same channel repeating a line are one voice saying it twice: note that when the whole corpus is one creator.

**Disagreements.** Where sources conflict, write both sides with their tags, then the ruling the build will apply:

| Situation | Ruling |
|---|---|
| A fact that changes over time (a platform rule, a tool's settings, a price) | The newest source wins. Say the date. |
| Both are right in different cases | Rule "by the job": state the case each applies to. |
| A real difference in taste or school | Keep both as named options or modes. |
| One side is graded shown, the other folklore | Shown wins. |

Never average a disagreement. "Post two to five times a week" is not what either source taught.

**Single-source points.** What only one source says. Keep them, attributed, below consensus.

## 6. Counting before claiming

The most damaging error in these builds is a confident rule the source does not follow. A builder remembers one strong line ("always state the thesis up front") and writes it as law, when the creator does it in two videos out of thirty.

Before a rule enters the core, measure it:

```bash
yt2agent find "the exact phrase" --corpus <corpus> --count
yt2agent find "open rate" --corpus <corpus> --context 2
yt2agent phrases --corpus <corpus>
```

For behaviour that cannot be searched as a phrase (how they close a video, where the main claim sits, how long the intro runs), check it source by source and write the tally: "closes with a recap in 9 of 12, never promises a next video". A count is evidence of emphasis, not of truth. Read each hit in context.

## 7. Quotes

- A quote is the source's exact words, in double quotation marks, followed by its tag: `"volume beats cleverness" [S3 12:40]`. The tag goes after the closing mark. A quote in single marks, or with no tag, is not checked, so do not write one.
- One moment per tag, written `[S3 12:40]` or `[S3 1:02:40]`. Two moments are two tags. A range, a list of times or words inside the brackets fail the check.
- Forty words at most. Say the rest in your own words.
- A cut inside a quote is marked with three dots. Both halves must be in the source near the tag, in the order they were said.
- Fix nothing inside quotation marks. If you tidy the wording, remove the marks: it is now a paraphrase.
- Whisper and auto-captions mishear names and brands. Correct an obvious mishearing only outside quotes.
- Never quote a machine-translated transcript. Paraphrase it.

`yt2agent check` reads every tagged quote in the build and fails any that is not in the transcript, word for word, near its tag.

## 8. Incentives and dated sources

Write down what each source gains from what it says: a course, a product, a sponsor, an affiliate link, a marketplace they own. Four videos from a vendor's own channel are four views with one incentive. This goes in the build's sources file under "How far to trust this".

Flag sources that predate a change in the thing they describe, and let the newest ruling stand.

## 9. Honest scale

State the corpus size wherever the build introduces itself: videos, hours, whose point of view. A build from three videos is legitimate when it says "from three videos". The same build presented as the complete mind of an expert is not.

Then write the gaps: what a user will ask that the sources never address. Leave them as gaps in the core and name them in the build. Filling them silently from general knowledge is how a distilled expert turns back into a generic assistant.
