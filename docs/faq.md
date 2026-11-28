# Questions

### Do I need an API key?

No. Captions come from YouTube, transcription runs on your machine, and the reading is done by the coding agent you already use.

### What does it cost?

The repo is free. The reading uses your agent's normal usage. A ten-minute video is roughly 1,500 to 2,000 words of transcript.

### How long does it take?

Fetching captions takes about ten seconds per video, most of it deliberate pauses. Whisper is the slow part and only runs for videos with no captions. The agent's reading and writing take the most time, and that grows with the number of videos.

### How much disk space?

About 3 GB on Apple Silicon: 1.4 GB of tools, and a 1.5 GB speech model that downloads the first time a video has no captions. Other machines use a smaller default model. If your videos all have captions, install with `--whisper none` to skip the speech tools and the model. It all sits in `~/.yt2agent`. Work folders are small: transcripts are text, and downloaded video is deleted after frames are pulled.

### Which agents does it work with?

It is built and tested with Claude Code. The skill follows the open Agent Skills format (a folder with a `SKILL.md`), so agents that read that format can load it, and the installer copies it into `~/.codex/skills` and `~/.agents/skills` when those folders exist. The agents it builds are plain markdown: `AGENT.md` works as a system prompt in any tool.

### Which systems?

macOS and Linux. On Windows, use WSL. Whisper uses `mlx-whisper` on Apple Silicon and `faster-whisper` elsewhere.

### A video has no captions. Now what?

Nothing to do. The tool transcribes it locally and says so first, because that takes longer.

### YouTube says "Sign in to confirm you're not a bot".

Common on cloud machines and shared networks. Tell the tool which signed-in browser to read cookies from:

```bash
export YT2AGENT_COOKIES_FROM_BROWSER=chrome
```

Cookies are used for the request and are not stored in the work folder. More fixes: [troubleshooting](../skills/youtube-to-agent/references/troubleshooting.md).

### Can it do a whole channel?

Yes. It lists the channel, proposes the videos that fit your job, and asks before taking more than 20. A build from the 12 right videos is better than one from 200.

### Why does it ask "skill or agent?" so late?

Because the answer depends on what the videos turned out to teach. A procedure makes a good skill. Judgement makes a good agent. The agent recommends one after it has read everything. If you already know, say so up front and it will not ask.

### Can I trust what it builds?

More than a summary, and you can check it. Every claim carries a tag like `[S2 4:12]` that points at a video and a minute. `check` verifies every tagged quote against the transcript near that minute. Each build says how many videos it came from and what was left out. It is still a model's reading of someone's videos: for anything that matters, follow the tags.

### Does it copy the videos?

No. Transcripts stay in your work folder. A build carries the method in its own words, short quotes with tags, and links back to the sources. `check` fails a build that lifts a passage of 40 or more words.

### Is this allowed?

You are responsible for how you use other people's videos. Learning from a video you can watch is one thing; republishing its content is another. Follow YouTube's terms and the creator's licence, credit your sources (the build's `SOURCES.md` does this by default), and for anything you plan to publish, choose sources whose licence allows it. The examples in this repo use Creative Commons Attribution videos.

### Why no Gemini or other video model?

It would mean an account, a key and uploading the video. Captions, local Whisper and frames read by your own agent cover what a build needs.

### What is Earshot for?

[Earshot](https://github.com/Leonxlnx/earshot) describes what a stretch of audio sounds like. It helps only when the videos teach sound: sound design, mixing, music. It is optional and large: `yt2agent setup --with-earshot`.

### How do I update?

Run the install command again. To update only yt-dlp and the other tools (YouTube changes often): `yt2agent setup --update`.

### How do I remove it?

```bash
curl -fsSL https://raw.githubusercontent.com/JensHeitmann/youtube-to-agent/main/install.sh | bash -s -- --uninstall
```

It removes the skill and the command, and asks before removing `~/.yt2agent`. Skills and agents you built are not touched.
