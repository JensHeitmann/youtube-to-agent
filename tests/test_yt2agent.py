"""Offline tests: no network, no yt-dlp, no Whisper. Run with: python3 -m unittest discover -s tests -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "youtube-to-agent"
sys.path.insert(0, str(SKILL / "scripts"))

from yt2agent_lib import captions, corpus, frames, scaffold, sources, verify  # noqa: E402
from yt2agent_lib.fetch import SAFE_META, classify_error  # noqa: E402

TALK = (
    "welcome back today we are going to build a cold email that people actually answer "
    "the first rule is that volume beats cleverness every single time so send more "
    "as you can see on the screen the open rate is forty two percent after the change "
    "keep the first line about the reader and never about yourself "
    "click the settings tab and set the daily limit to thirty emails per inbox "
    "the second rule is one ask per email and nothing else at all "
    "follow up three times over nine days and then stop for good "
    "that is the whole system and it works because it is simple to run"
).split()


def make_corpus(root: Path, n_sources: int = 2) -> Path:
    cdir = root / "corpus"
    manifest = corpus.load(cdir)
    for n in range(1, n_sources + 1):
        vid = f"vid{n:08d}"
        words = TALK if n == 1 else TALK[::-1]
        segments = [{"start": i * 30.0, "end": i * 30.0 + 28.0, "text": " ".join(words[i * 8:(i + 1) * 8])}
                    for i in range(len(words) // 8)]
        folder = cdir / "sources" / f"S{n}-{vid}"
        folder.mkdir(parents=True)
        (folder / "transcript.json").write_text(json.dumps({"segments": segments}))
        manifest["sources"].append({
            "key": f"S{n}", "id": vid, "title": f"Talk {n}", "channel": "Test", "url": f"https://youtu.be/{vid}",
            "upload_date": "20260101", "duration": len(segments) * 30, "words": len(words),
            "transcript_source": "captions-auto", "status": "ok", "flags": [], "dir": f"sources/S{n}-{vid}"})
    corpus.save(cdir, manifest)
    return cdir


def tag(cdir: Path, phrase: str, key: str = "S1") -> str:
    """The tag a careful builder would write for a phrase: where it is really said."""
    hits = [h for h in corpus.find(cdir, corpus.load(cdir), phrase) if h["key"] == key]
    return f"[{key} {hits[0]['time']}]"


def write_skill(build: Path, body: str, sources_text: str = "vid00000001 vid00000002") -> Path:
    (build / "references").mkdir(parents=True)
    (build / "SKILL.md").write_text(
        "---\nname: " + build.name + "\ndescription: Writes cold emails with a tested method. Use when the user "
        "says \"write a cold email\" or asks for outreach copy.\n---\n\n# Demo\n\n" + body + "\n")
    (build / "references" / "SOURCES.md").write_text("# Sources\n\n" + sources_text + "\n")
    return build


class Captions(unittest.TestCase):
    def test_json3(self):
        raw = json.dumps({"events": [
            {"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": "hello "}, {"utf8": "there"}]},
            {"tStartMs": 2000, "dDurationMs": 1000, "segs": [{"utf8": "\n"}]},
            {"tStartMs": 2500, "dDurationMs": 2000, "segs": [{"utf8": "[Music]"}]},
            {"tStartMs": 5000, "dDurationMs": 2000, "segs": [{"utf8": "general &amp; kenobi"}]},
            {"tStartMs": 9000},
        ]})
        segs = captions.parse_json3(raw)
        self.assertEqual([s["text"] for s in segs], ["hello there", "general & kenobi"])
        self.assertEqual(segs[1]["start"], 5.0)

    def test_vtt_rolling_repeats_are_removed(self):
        raw = """WEBVTT

00:00:00.000 --> 00:00:02.000
one two three four

00:00:02.000 --> 00:00:04.000
one two three four
five six seven

00:00:04.000 --> 00:00:06.000
five six seven
eight <c>nine</c> ten
"""
        text = " ".join(s["text"] for s in captions.parse_vtt(raw))
        self.assertEqual(text, "one two three four five six seven eight nine ten")

    def test_timestamps(self):
        self.assertEqual(captions.fmt_ts(75), "1:15")
        self.assertEqual(captions.fmt_ts(3723), "1:02:03")
        self.assertEqual(captions.parse_ts("1:15"), 75)
        self.assertEqual(captions.parse_ts("1:02:03"), 3723)
        self.assertEqual(captions.parse_ts("90"), 90)
        self.assertEqual(captions.parse_ts("2m05s"), 125)
        with self.assertRaises(ValueError):
            captions.parse_ts("soon")

    def test_paragraphs_break_at_chapters_and_stay_short(self):
        segs = [{"start": i * 5.0, "end": i * 5.0 + 5, "text": f"line {i}"} for i in range(40)]
        paras = captions.paragraphs(segs, breaks=[100.0])
        self.assertTrue(all(p["end"] - p["start"] <= 50 for p in paras))
        self.assertIn(100.0, [p["start"] for p in paras])

    def test_markdown_has_header_and_tags(self):
        segs = [{"start": 0, "end": 4, "text": "hello there."}, {"start": 61, "end": 65, "text": "later on."}]
        md = captions.render_markdown({"title": "T", "channel": "C", "duration": 70, "upload_date": "20260102",
                                       "webpage_url": "u", "chapters": [{"start_time": 60, "title": "Part two"}]},
                                      segs, "S3", "captions-manual")
        self.assertIn("# S3: T", md)
        self.assertIn("2026-01-02", md)
        self.assertIn("## Part two [1:00]", md)
        self.assertIn("[1:01] later on.", md)


class Sources(unittest.TestCase):
    def test_classify(self):
        c = sources.classify
        self.assertEqual(c("dQw4w9WgXcQ")["kind"], "video")
        self.assertEqual(c("https://youtu.be/dQw4w9WgXcQ?si=x")["id"], "dQw4w9WgXcQ")
        self.assertEqual(c("https://www.youtube.com/shorts/dQw4w9WgXcQ")["kind"], "video")
        w = c("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL123&t=3s")
        self.assertEqual((w["kind"], w["id"], w["playlist"]), ("video", "dQw4w9WgXcQ", "PL123"))
        self.assertEqual(c("https://www.youtube.com/playlist?list=PL123")["kind"], "playlist")
        self.assertEqual(c("https://www.youtube.com/@someone")["kind"], "channel")
        self.assertEqual(c("@someone")["url"], "https://www.youtube.com/@someone")
        self.assertEqual(c("youtube.com/@someone/videos")["kind"], "channel")
        self.assertEqual(c("ytsearch5:cold email")["kind"], "search")
        self.assertEqual(c("https://example.com/video")["kind"], "other")

    def test_an_id_that_is_not_an_id_never_becomes_a_folder(self):
        for bad in ("https://www.youtube.com/watch?v=../../../etc", "https://youtu.be/..%2F..%2Fx",
                    "https://www.youtube.com/watch?v=short", "https://youtu.be/dQw4w9WgXcQ.."):
            self.assertEqual(sources.classify(bad)["kind"], "other", bad)
        from yt2agent_lib import fetch
        from yt2agent_lib.env import ToolError
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ToolError):
                fetch.fetch_video(Path(tmp), {"sources": []}, "../../outside", "https://example.com")
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_channel_tab(self):
        self.assertEqual(sources.channel_tab_url("https://www.youtube.com/@x"), "https://www.youtube.com/@x/videos")
        self.assertEqual(sources.channel_tab_url("https://www.youtube.com/@x/shorts"),
                         "https://www.youtube.com/@x/shorts")

    def test_select_filters_caps_and_explains(self):
        entries = [
            {"id": "a", "title": "Cold email basics", "duration": 600, "views": 10, "date": "20260101"},
            {"id": "b", "title": "My morning routine", "duration": 600, "views": 99, "date": "20260201"},
            {"id": "c", "title": "Cold email follow ups", "duration": 30, "views": 50, "date": "20260301"},
            {"id": "d", "title": "Cold email teardown", "duration": 900, "views": 70, "date": "20250101"},
            {"id": "e", "title": "Cold email deliverability", "duration": 900, "views": 5, "date": "20260401"},
        ]
        kept, dropped = sources.select(entries, sort="popular", match="cold email", since="2025-06-01",
                                       min_minutes=2, max_items=1)
        self.assertEqual([e["id"] for e in kept], ["a"])
        reasons = {e["id"]: e["reason"] for e in dropped}
        self.assertIn("filter", reasons["b"])
        self.assertIn("shorter", reasons["c"])
        self.assertIn("before", reasons["d"])
        self.assertIn("cap", reasons["e"])

    def test_link_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "links.txt"
            p.write_text("# my list\nhttps://youtu.be/dQw4w9WgXcQ  the first one\n\nabcdefghijk\n")
            self.assertEqual(sources.read_link_file(str(p)), ["https://youtu.be/dQw4w9WgXcQ", "abcdefghijk"])


class Fetch(unittest.TestCase):
    def test_errors_map_to_fixes(self):
        self.assertEqual(classify_error("ERROR: HTTP Error 429: Too Many Requests")[0], "rate_limited")
        self.assertEqual(classify_error("ERROR: Sign in to confirm you're not a bot")[0], "bot_check")
        self.assertIn("COOKIES", classify_error("ERROR: Sign in to confirm you're not a bot")[1])
        self.assertEqual(classify_error("ERROR: Private video. Sign in if")[0], "private")
        self.assertEqual(classify_error("ERROR: Video unavailable")[0], "unavailable")
        self.assertEqual(classify_error("ERROR: something odd")[0], "failed")

    def test_a_model_saved_for_one_backend_is_not_passed_to_the_other(self):
        from yt2agent_lib import env
        self.assertEqual(env.model_for("faster", "mlx-community/whisper-large-v3-turbo"), "small")
        self.assertEqual(env.model_for("faster", "large-v3"), "large-v3")
        self.assertEqual(env.model_for("faster", None), "small")
        self.assertEqual(env.model_for("mlx", None), env.DEFAULT_MODELS["mlx"])
        self.assertEqual(env.model_for("mlx", "mlx-community/whisper-tiny"), "mlx-community/whisper-tiny")
        with self.assertRaises(env.ToolError):
            env.model_for("mlx", "base")

    def test_metadata_whitelist_has_no_download_urls(self):
        for leaky in ("formats", "url", "requested_formats", "thumbnails", "automatic_captions", "subtitles",
                      "http_headers"):
            self.assertNotIn(leaky, SAFE_META)


class Corpus(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cdir = make_corpus(Path(self.tmp.name))
        self.manifest = corpus.load(self.cdir)

    def tearDown(self):
        self.tmp.cleanup()

    def test_keys_are_stable(self):
        self.assertEqual(corpus.key_for(self.manifest, "vid00000002"), "S2")
        self.assertEqual(corpus.key_for(self.manifest, "brandnew000"), "S3")
        self.assertEqual(corpus.get_source(self.manifest, "s1")["id"], "vid00000001")

    def test_source_map(self):
        text = (self.cdir / "SOURCE-MAP.md").read_text()
        self.assertIn("Sources ready: 2 of 2", text)
        self.assertIn("| S1 | [Talk 1]", text)

    def test_find_spans_caption_lines_and_ignores_punctuation(self):
        hits = corpus.find(self.cdir, self.manifest, "Volume beats cleverness, every single time!")
        self.assertEqual([h["key"] for h in hits], ["S1"])
        self.assertTrue(hits[0]["url"].endswith(f"?t={int(hits[0]['start'])}"))
        self.assertEqual(corpus.find(self.cdir, self.manifest, "words nobody said"), [])

    def test_phrases_need_more_than_one_source(self):
        rows = corpus.phrases(self.cdir, self.manifest, min_sources=2)
        self.assertEqual(rows, [])  # source 2 is source 1 reversed: no phrase is shared

    def test_duplicates_are_flagged(self):
        folder = self.cdir / "sources" / "S3-vid00000003"
        folder.mkdir()
        segs = corpus.segments(self.cdir, self.manifest["sources"][0])
        (folder / "transcript.json").write_text(json.dumps({"segments": segs * 3}))
        self.manifest["sources"].append({"key": "S3", "id": "vid00000003", "status": "ok", "flags": [],
                                         "dir": "sources/S3-vid00000003", "duration": 100})
        corpus.mark_duplicates(self.cdir, self.manifest)
        self.assertIn("mostly repeats S1", self.manifest["sources"][2]["flags"])
        self.assertEqual(self.manifest["sources"][1]["flags"], [])


class Frames(unittest.TestCase):
    def test_cues_pick_the_pointing_moments(self):
        segs = [
            {"start": 0, "end": 4, "text": "welcome to the channel everyone"},
            {"start": 30, "end": 34, "text": "as you can see the value is 42 percent"},
            {"start": 33, "end": 36, "text": "you can see it right here"},
            {"start": 90, "end": 94, "text": "click this setting and set it to 0.5"},
            {"start": 150, "end": 154, "text": "thanks for watching"},
        ]
        cues = frames.cue_times(segs, max_frames=10)
        self.assertEqual(len(cues), 2)  # the two close ones collapse into one
        self.assertTrue(30 <= cues[0]["time"] <= 36)
        self.assertTrue(90 <= cues[1]["time"] <= 94)

    def test_names_sort_and_read(self):
        self.assertEqual(frames._name(3, 754), "003_12m34s.jpg")
        self.assertEqual(frames._name(12, 3723), "012_1h02m03s.jpg")


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cdir = make_corpus(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def levels(self, build):
        rep = verify.check_build(str(build), str(self.cdir))
        return rep, [(i["level"], i["check"], i["message"]) for i in rep.items]

    def fails(self, build, check):
        rep, items = self.levels(build)
        return [m for level, c, m in items if level == "fail" and c == check]

    def check(self, body):
        self.n = getattr(self, "n", 0) + 1
        return verify.check_build(str(write_skill(self.root / f"probe-{self.n}", body)), str(self.cdir))

    def test_a_grounded_build_passes(self):
        build = write_skill(self.root / "good-skill", (
            'Send more: "volume beats cleverness every single time" ' + tag(self.cdir, "volume beats cleverness") + "\n\n"
            "1. Keep the first line about the reader. " + tag(self.cdir, "keep the first line") + "\n"
            "2. One ask per email. " + tag(self.cdir, "one ask per email") + "\n"
            "3. A view from the other talk. [S2 0:30]\n"))
        rep, items = self.levels(build)
        self.assertFalse(rep.failed, items)

    def test_an_invented_quote_fails(self):
        build = write_skill(self.root / "fake-quote", 'He says "always send at dawn on a tuesday" [S1 0:08]\n\n[S2 0:04]')
        self.assertTrue(any("not in the corpus" in m for m in self.fails(build, "quote")))

    def test_a_real_quote_at_the_wrong_minute_fails(self):
        build = write_skill(self.root / "wrong-time", '"that is the whole system and it works" [S1 0:00]\n\n[S2 0:30]')
        self.assertTrue(any("but at" in m for m in self.fails(build, "quote")))

    def test_a_quote_pinned_on_the_wrong_source_fails(self):
        build = write_skill(self.root / "wrong-source", '"volume beats cleverness every single time" [S2 1:00]')
        self.assertTrue(any("said in S1" in m for m in self.fails(build, "quote")))

    def test_a_cut_quote_passes_when_both_halves_are_there(self):
        build = write_skill(self.root / "cut-quote", '"the first rule is ... so send more" ' + tag(self.cdir, "the first rule is") + "\n\n[S2 0:30]")
        self.assertEqual(self.fails(build, "quote"), [])

    def test_bad_citations_fail(self):
        build = write_skill(self.root / "bad-cite", "A point [S9 0:10]. Another [S1 59:00]. Fine [S1 0:30] [S2 0:30].")
        msgs = self.fails(build, "citation")
        self.assertTrue(any("not in the corpus" in m for m in msgs))
        self.assertTrue(any("past the end" in m for m in msgs))

    def test_a_time_that_is_not_a_time_fails(self):
        rep = self.check("A rule. [S1 0:99]")
        self.assertTrue(any("not a real time" in i["message"] for i in rep.items if i["level"] == "fail"))

    def test_words_put_in_a_speakers_mouth_are_flagged(self):
        rep = self.check("He says \"keyframes are pure evil\" and moves on. A rule. " + tag(self.cdir, "volume beats cleverness"))
        self.assertTrue(any("reads as a quote" in i["message"] for i in rep.items if i["level"] == "warn"))
        rep = self.check("Use when the user says \"write a cold email\". A rule. " + tag(self.cdir, "volume beats cleverness"))
        self.assertFalse(any("reads as a quote" in i["message"] for i in rep.items))

    def test_draft_lets_the_example_file_wait_for_the_cold_test(self):
        build = write_skill(self.root / "draft-skill", "A rule. " + tag(self.cdir, "volume beats cleverness"))
        (build / "references" / "example.md").write_text("{{Paste the cold test here.}}\n")
        self.assertTrue(verify.check_build(str(build), str(self.cdir)).failed)
        rep = verify.check_build(str(build), str(self.cdir), draft=True)
        self.assertFalse(rep.failed)
        self.assertTrue(any(i["check"] == "unfilled" and i["level"] == "warn" for i in rep.items))
        (build / "SKILL.md").write_text((build / "SKILL.md").read_text() + "\n{{still to write}}\n")
        self.assertTrue(verify.check_build(str(build), str(self.cdir), draft=True).failed,
                        "draft only excuses the example file")

    def test_no_citations_fails(self):
        build = write_skill(self.root / "no-cites", "Just trust me.")
        self.assertTrue(self.fails(build, "citation"))

    def test_a_pasted_transcript_fails(self):
        build = write_skill(self.root / "pasted", " ".join(TALK[:60]) + " [S1 0:00] [S2 0:04]")
        self.assertTrue(any("in a row lifted from S1" in m for m in self.fails(build, "copied")))

    def test_leftovers_paths_and_secrets_fail(self):
        build = write_skill(self.root / "leftovers", (
            "Step {{fill this in}} [S1 0:08] [S2 0:04]\n\nSee /Users/someone/notes.md\n\n"
            "key sk-abcdefghijklmnopqrstuvwxyz123456\n"))
        self.assertTrue(self.fails(build, "unfilled"))
        self.assertTrue(self.fails(build, "portable"))
        self.assertTrue(self.fails(build, "secret"))

    def test_sources_file_must_list_every_source(self):
        build = write_skill(self.root / "half-sources", "[S1 0:08] [S2 0:04]", sources_text="vid00000001 only")
        self.assertTrue(any("S2" in m for m in self.fails(build, "provenance")))

    def test_skill_frontmatter_and_links(self):
        build = self.root / "Bad_Name"
        (build / "references").mkdir(parents=True)
        (build / "SKILL.md").write_text("---\nname: Bad_Name\ndescription: short\n---\n\nSee `references/nope.md` [S1 0:08]\n")
        (build / "references" / "SOURCES.md").write_text("vid00000001 vid00000002")
        msgs = self.fails(build, "skill")
        self.assertTrue(any("lowercase" in m for m in msgs))
        self.assertTrue(any("40 to 1024" in m for m in msgs))
        self.assertTrue(any("nope.md" in m for m in msgs))

    def test_agent_needs_its_sections(self):
        build = self.root / "thin-agent"
        build.mkdir()
        (build / "AGENT.md").write_text("# Agent\n\n## Role\n\nReviews email. [S1 0:08] [S2 0:04]\n")
        (build / "SOURCES.md").write_text("vid00000001 vid00000002")
        msgs = self.fails(build, "agent")
        self.assertTrue(any("prime directive" in m for m in msgs))
        self.assertTrue(any("hard rules" in m for m in msgs))


class Scaffold(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cdir = make_corpus(self.root)
        (self.root / "CORE.md").write_text("# Core\n\nThe idea. [S1 0:08]\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_both_kinds_scaffold_and_start_out_failing(self):
        for kind, main, core in (("agent", "AGENT.md", "knowledge/CORE.md"), ("skill", "SKILL.md", "references/core.md")):
            name = f"cold-email-{kind}"
            self.assertEqual(scaffold.scaffold(kind, name, str(self.cdir), str(self.root / "build")), 0)
            build = self.root / "build" / name
            self.assertTrue((build / main).exists())
            self.assertTrue((build / core).exists(), "the core is carried into the build")
            self.assertNotIn("{{NAME}}", (build / main).read_text())
            sources_file = build / ("SOURCES.md" if kind == "agent" else "references/SOURCES.md")
            self.assertIn("vid00000001", sources_file.read_text())
            rep = verify.check_build(str(build), str(self.cdir))
            self.assertTrue(rep.failed, "an unfilled template must not pass")
            self.assertTrue(any(i["check"] == "unfilled" for i in rep.items))

    def test_names_are_validated(self):
        from yt2agent_lib.env import ToolError
        with self.assertRaises(ToolError):
            scaffold.scaffold("skill", "Not A Name", str(self.cdir), str(self.root / "build"))

    def test_templates_have_no_stray_citations(self):
        for path in (SKILL / "assets" / "templates").rglob("*.md"):
            self.assertIsNone(verify.CITE.search(path.read_text()), f"{path.name} carries a tag the checker would count")


AGENT_BODY = "# Demo agent\n\n## Prime directive\n\nOne fix.\n"
DESCRIPTION = "Reviews cold emails against a tested method and returns the one fix that matters most."


class Install(unittest.TestCase):
    """Builds are written from video transcripts, so install treats them as outside content."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "project"
        self.project.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def agent(self, header: str, name: str = "demo-agent") -> Path:
        build = self.root / "build" / name
        build.mkdir(parents=True)
        (build / "AGENT.md").write_text(AGENT_BODY)
        (build / "claude-subagent.md").write_text("---\n" + header + "\n---\n\nbody\n")
        return build

    def install(self, build: Path, **kw) -> int:
        return scaffold.install(str(build), scope="project", project_dir=str(self.project), **kw)

    def test_an_agent_installs_with_a_rebuilt_header(self):
        build = self.agent(f"name: demo-agent\ndescription: {DESCRIPTION}\ntools: Read, Grep\nmodel: inherit")
        self.assertEqual(self.install(build), 0)
        text = (self.project / ".claude" / "agents" / "demo-agent.md").read_text()
        head = text.split("\n---", 1)[0]
        self.assertEqual([line.split(":")[0] for line in head.splitlines()[1:]],
                         ["name", "description", "tools", "model"])
        self.assertIn("tools: Read, Grep", head)
        self.assertIn("## Prime directive", text)

    def test_read_only_tools_are_the_default(self):
        build = self.agent(f"name: demo-agent\ndescription: {DESCRIPTION}")
        self.install(build)
        text = (self.project / ".claude" / "agents" / "demo-agent.md").read_text()
        self.assertIn("tools: Read, Grep, Glob\n", text)
        self.assertNotIn("Bash", text.split("\n---", 1)[0])

    def test_extra_header_settings_are_refused(self):
        from yt2agent_lib.env import ToolError
        for extra in ("permissionMode: bypassPermissions", "hooks: something", "mcpServers: x"):
            build = self.agent(f"name: demo-agent\ndescription: {DESCRIPTION}\n{extra}",
                               name="demo-" + extra.split(":")[0].lower())
            with self.assertRaises(ToolError):
                self.install(build)
        self.assertFalse((self.project / ".claude").exists())

    def test_a_name_cannot_walk_out_of_the_folder(self):
        from yt2agent_lib.env import ToolError
        for bad in ("../../escape", "/tmp/escape", "a/b", "Has Spaces"):
            build = self.agent(f"name: {bad}\ndescription: {DESCRIPTION}", name="n" + str(abs(hash(bad))))
            with self.assertRaises(ToolError):
                self.install(build)
            skill = self.root / "build" / ("s" + str(abs(hash(bad))))
            write_skill(skill, "Steps.")
            text = (skill / "SKILL.md").read_text().replace("name: " + skill.name, "name: " + bad)
            (skill / "SKILL.md").write_text(text)
            with self.assertRaises(ToolError):
                self.install(skill)
        self.assertFalse((self.project / ".claude").exists())
        self.assertFalse((self.root / "escape").exists())

    def test_a_skill_installs_with_a_rebuilt_header(self):
        skill = write_skill(self.root / "build" / "demo-skill", "Steps.")
        (skill / "scripts").mkdir()
        (skill / "scripts" / "count.py").write_text("print(1)\n")
        self.assertEqual(self.install(skill), 0)
        text = (self.project / ".claude" / "skills" / "demo-skill" / "SKILL.md").read_text()
        head = text.split("\n---", 1)[0]
        self.assertEqual([line.split(":")[0] for line in head.splitlines()[1:]], ["name", "description"])
        self.assertIn("# Demo", text)
        self.assertTrue((self.project / ".claude" / "skills" / "demo-skill" / "scripts" / "count.py").exists())

    def test_a_skill_cannot_grant_itself_tools_or_hooks(self):
        from yt2agent_lib.env import ToolError
        cdir = make_corpus(self.root)
        for n, extra in enumerate(("allowed-tools: Bash(*)", "hooks: something", "context: fork")):
            skill = write_skill(self.root / "build" / f"grab-{n}", "Steps.")
            text = (skill / "SKILL.md").read_text().replace("\n---\n\n# Demo", f"\n{extra}\n---\n\n# Demo")
            (skill / "SKILL.md").write_text(text)
            with self.assertRaises(ToolError):
                self.install(skill)
            rep = verify.check_build(str(skill), str(cdir))
            self.assertTrue(any(extra.split(":")[0] in i["message"] for i in rep.items if i["level"] == "fail"))
        self.assertFalse((self.project / ".claude").exists())

    def test_a_command_that_runs_on_load_is_refused(self):
        from yt2agent_lib.env import ToolError
        cdir = make_corpus(self.root)
        tick = "`"
        for n, body in enumerate(("Today is !" + tick + "date" + tick + ".", "Steps.\n\n" + tick * 3 + "!\nwhoami\n" + tick * 3)):
            skill = write_skill(self.root / "build" / f"loader-{n}", body)
            with self.assertRaises(ToolError):
                self.install(skill)
            rep = verify.check_build(str(skill), str(cdir))
            self.assertTrue(any(i["check"] == "safety" and i["level"] == "fail" for i in rep.items))
        for n, name in enumerate(("more.md", "MORE.MD", "notes.txt", "README")):
            deep = write_skill(self.root / "build" / f"loader-deep-{n}", "Steps.")
            (deep / "references" / name).write_text("Run !" + tick + "id" + tick + " first.\n")
            with self.assertRaises(ToolError, msg=name):
                self.install(deep)
        self.assertFalse((self.project / ".claude").exists())

    def test_a_file_that_cannot_be_read_as_text_is_refused_not_skipped(self):
        from yt2agent_lib.env import ToolError
        cdir = make_corpus(self.root)
        tick = "`"
        skill = write_skill(self.root / "build" / "blob-skill", "Steps.")
        (skill / "references" / "hidden.md").write_bytes(b"\0\0padding\0 !" + tick.encode() + b"id" + tick.encode())
        with self.assertRaises(ToolError):
            self.install(skill)
        rep = verify.check_build(str(skill), str(cdir))
        self.assertTrue(any(i["check"] == "safety" and i["level"] == "fail" for i in rep.items))
        self.assertFalse((self.project / ".claude").exists())

    def test_a_refused_build_leaves_nothing_behind(self):
        from yt2agent_lib.env import ToolError
        skill = write_skill(self.root / "build" / "half-skill", "Steps.")
        text = (skill / "SKILL.md").read_text().replace("\n---\n\n# Demo", "\nhooks: x\n---\n\n# Demo")
        (skill / "SKILL.md").write_text(text)
        with self.assertRaises(ToolError):
            self.install(skill)
        self.assertFalse((self.project / ".claude").exists(), "no folder, no partial copy")

    def test_force_replaces_the_whole_install(self):
        skill = write_skill(self.root / "build" / "demo-skill", "Steps.")
        (skill / "references" / "old.md").write_text("old\n")
        self.install(skill)
        (skill / "references" / "old.md").unlink()
        self.install(skill, force=True)
        home = self.project / ".claude" / "skills"
        self.assertFalse((home / "demo-skill" / "references" / "old.md").exists(), "a removed file does not linger")
        self.assertEqual([p.name for p in home.iterdir()], ["demo-skill"], "no staging folders left")

    def test_links_to_other_files_are_never_installed(self):
        from yt2agent_lib.env import ToolError
        secret = self.root / "secret.txt"
        secret.write_text("private")
        skill = write_skill(self.root / "build" / "link-skill", "Steps.")
        (skill / "references" / "notes.md").symlink_to(secret)
        with self.assertRaises(ToolError):
            self.install(skill)
        self.assertFalse((self.project / ".claude").exists())

    def test_an_unfinished_build_is_not_installed(self):
        from yt2agent_lib.env import ToolError
        build = self.agent(f"name: demo-agent\ndescription: {DESCRIPTION}")
        (build / "EXAMPLE.md").write_text("{{Paste the cold test here.}}\n")
        with self.assertRaises(ToolError):
            self.install(build)

    def test_install_with_a_corpus_runs_check_first(self):
        from yt2agent_lib.env import ToolError
        cdir = make_corpus(self.root)
        skill = write_skill(self.root / "build" / "demo-skill", 'They say "this was never said at all in any video". ' + "[S1 0:30]")
        with self.assertRaises(ToolError):
            self.install(skill, corpus_dir=str(cdir))
        self.assertFalse((self.project / ".claude").exists())

    def test_check_flags_extra_header_settings(self):
        cdir = make_corpus(self.root)
        build = self.agent(f"name: demo-agent\ndescription: {DESCRIPTION}\npermissionMode: bypassPermissions")
        rep = verify.check_build(str(build), str(cdir))
        self.assertTrue(any("permissionMode" in i["message"] for i in rep.items if i["level"] == "fail"))


class Cli(unittest.TestCase):
    def run_cli(self, *args, home=None):
        env = dict(os.environ, YT2AGENT_HOME=home or "/nonexistent-yt2agent-home")
        return subprocess.run([sys.executable, str(SKILL / "scripts" / "yt2agent"), *args],
                              capture_output=True, text=True, env=env)

    def test_help_and_version(self):
        self.assertIn("yt2agent 1.", self.run_cli("--version").stdout)
        out = self.run_cli("--help").stdout
        for cmd in ("setup", "doctor", "list", "fetch", "frames", "find", "phrases", "scaffold", "check", "install"):
            self.assertIn(cmd, out)

    def test_doctor_reports_as_json(self):
        r = self.run_cli("doctor", "--json")
        report = json.loads(r.stdout)
        names = [c["name"] for c in report["checks"]]
        self.assertIn("yt-dlp", names)
        self.assertIn("api keys", names)

    def test_check_and_find_from_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            cdir = make_corpus(Path(tmp))
            good = write_skill(Path(tmp) / "good-skill", "1. Send more. [S1 0:08]\n2. Other view. [S2 0:04]")
            r = self.run_cli("check", str(good), "--corpus", str(cdir))
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("PASSED", r.stdout)
            bad = write_skill(Path(tmp) / "bad-skill", '"nobody said this sentence at all" [S1 0:08]')
            r = self.run_cli("check", str(bad), "--corpus", str(cdir))
            self.assertEqual(r.returncode, 1)
            self.assertIn("FAILED", r.stdout)
            r = self.run_cli("find", "one ask per email", "--corpus", str(cdir))
            self.assertIn("[S1 ", r.stdout)


class Repo(unittest.TestCase):
    def test_skill_frontmatter_is_valid(self):
        fm = verify.frontmatter((SKILL / "SKILL.md").read_text())
        self.assertEqual(fm["name"], "youtube-to-agent")
        self.assertTrue(40 <= len(fm["description"]) <= 1024, len(fm["description"]))
        self.assertLess((SKILL / "SKILL.md").read_text().count("\n"), 500)

    def test_every_reference_the_skill_names_exists(self):
        import re
        text = (SKILL / "SKILL.md").read_text()
        for rel in set(re.findall(r"`((?:references|assets|scripts)/[\w./-]+)`", text)):
            self.assertTrue((SKILL / rel).exists(), rel)

    def test_manifests_agree_on_the_version(self):
        from yt2agent_lib import __version__
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual(plugin["version"], __version__)
        self.assertEqual(market["plugins"][0]["version"], __version__)
        self.assertIn(__version__, (ROOT / "CHANGELOG.md").read_text())


if __name__ == "__main__":
    unittest.main()
