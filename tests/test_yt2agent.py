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
        self.assertEqual(c("https://m.youtube.com/watch?v=dQw4w9WgXcQ")["id"], "dQw4w9WgXcQ")
        self.assertEqual(c("https://music.youtube.com/watch?v=dQw4w9WgXcQ")["id"], "dQw4w9WgXcQ")
        for other in ("https://notyoutube.com/watch?v=dQw4w9WgXcQ", "notyoutube.com/watch?v=dQw4w9WgXcQ",
                      "https://youtube.com.example.org/watch?v=dQw4w9WgXcQ", "https://myyoutu.be/dQw4w9WgXcQ"):
            self.assertEqual(c(other)["kind"], "other", other)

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
        self.assertTrue(any("not a time check can read" in i["message"] for i in rep.items if i["level"] == "fail"))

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
            f"Step {{{{fill this in}}}} [S1 0:08] [S2 0:04]\n\nSee {Path.home()}/notes.md\n\n"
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

    def test_house_style_gaps_are_warnings(self):
        build = write_skill(self.root / "plain-skill", "Draft the message. [S1 0:08] [S2 0:04]")
        rep = verify.check_build(str(build), str(self.cdir))
        style = [i for i in rep.items if i["check"] == "style"]
        self.assertTrue(any("Done when" in i["message"] for i in style), style)
        self.assertTrue(any("Reply" in i["message"] for i in style), style)
        self.assertTrue(all(i["level"] == "warn" for i in style))
        styled = write_skill(self.root / "styled-skill", "## 1. Draft the message\n\nOpen on the problem. "
                             "[S1 0:08] [S2 0:04]\n\nDone when: the first line names the problem.\n\n"
                             "## Reply\n\nThe draft.")
        rep = verify.check_build(str(styled), str(self.cdir))
        self.assertFalse([i for i in rep.items if i["check"] == "style"], rep.items)
        dressed = write_skill(self.root / "dressed-skill", "## 1. Draft the message\n\nOpen on the problem. "
                              "[S1 0:08] [S2 0:04]\n\n  **Done when:** the first line names the problem.\n\n"
                              "## **Reply**\n\nThe draft.")
        rep = verify.check_build(str(dressed), str(self.cdir))
        self.assertFalse([i for i in rep.items if i["check"] == "style"], rep.items)
        underlined = write_skill(self.root / "underlined-skill", "## 1. Draft the message\n\nOpen on the problem. "
                                 "[S1 0:08] [S2 0:04]\n\n__Done when__: the first line names the problem.\n\n"
                                 "   #### __Reply__\n\nThe draft.")
        rep = verify.check_build(str(underlined), str(self.cdir))
        self.assertFalse([i for i in rep.items if i["check"] == "style"], rep.items)
        for heading, finish, warns in (("## **Reply**ing to customers", "Done when: sent.", True),
                                       ("## Reply", "**Done** when: complete.", False)):
            probe = write_skill(self.root / f"probe-style-{warns}", f"{finish} [S1 0:08] [S2 0:04]\n\n{heading}\n\nx")
            rep = verify.check_build(str(probe), str(self.cdir))
            self.assertEqual(any(i["check"] == "style" for i in rep.items), warns, (heading, finish, rep.items))
        fenced = write_skill(self.root / "fenced-example", "Write it. [S1 0:08] [S2 0:04]\n\n```\n## Reply\n"
                             "Done when: sent.\n```\n")
        rep = verify.check_build(str(fenced), str(self.cdir))
        self.assertEqual(len([i for i in rep.items if i["check"] == "style"]), 2, rep.items)
        for name, body, count in (
                ("long-fence", "````\n```\n## Reply\nDone when: sent.\n```\n````\n", 2),
                ("indented-ticks", "    ```\n\n## Reply\n\nDone when: sent.\n", 0)):
            probe = write_skill(self.root / name, "Write it. [S1 0:08] [S2 0:04]\n\n" + body)
            rep = verify.check_build(str(probe), str(self.cdir))
            self.assertEqual(len([i for i in rep.items if i["check"] == "style"]), count, (name, rep.items))
        not_a_heading = write_skill(self.root / "bold-paragraph", "Done when: it is sent. [S1 0:08] [S2 0:04]\n\n"
                                    "**## Reply**\n\nThe draft.")
        rep = verify.check_build(str(not_a_heading), str(self.cdir))
        self.assertTrue(any(i["check"] == "style" and "Reply" in i["message"] for i in rep.items), rep.items)

    def test_an_agent_without_a_report_gets_a_style_warning(self):
        build = self.root / "no-report-agent"
        build.mkdir()
        (build / "AGENT.md").write_text("# Agent\n\n## Prime directive\n\nOne fix. [S1 0:08] [S2 0:04]\n")
        (build / "SOURCES.md").write_text("vid00000001 vid00000002")
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertTrue(any(i["check"] == "style" and "Report" in i["message"] for i in rep.items), rep.items)
        (build / "AGENT.md").write_text((build / "AGENT.md").read_text() + "\n__## Report__\n\nOne fix.\n")
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertTrue(any(i["check"] == "style" and "Report" in i["message"] for i in rep.items), rep.items)
        (build / "AGENT.md").write_text((build / "AGENT.md").read_text() + "\n  ## __Report__\n\nOne fix.\n")
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertFalse([i for i in rep.items if i["check"] == "style"], rep.items)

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

    def test_output_in_any_language_prints_where_the_system_text_encoding_cannot(self):
        # Windows writes to a pipe in an old code page; an ASCII one stands in for it here.
        with tempfile.TemporaryDirectory() as tmp:
            cdir = make_corpus(Path(tmp))
            transcript = cdir / "sources" / "S1-vid00000001" / "transcript.json"
            transcript.write_text(json.dumps({"segments": [
                {"start": 0.0, "end": 9.0, "text": "das Café öffnet 早上 und schließt spät"}]}), encoding="utf-8")
            env = dict(os.environ, YT2AGENT_HOME="/nonexistent-yt2agent-home", PYTHONIOENCODING="ascii")
            r = subprocess.run([sys.executable, str(SKILL / "scripts" / "yt2agent"), "find", "café öffnet",
                                "--corpus", str(cdir)], capture_output=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
            self.assertIn("早上", r.stdout.decode("utf-8"))


class Edges(unittest.TestCase):
    """Edge cases: one test per way a real build has gone wrong."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cdir = make_corpus(self.root)
        self.n = 0

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, body):
        self.n += 1
        return verify.check_build(str(write_skill(self.root / f"probe-{self.n}", body)), str(self.cdir))

    def said(self, rep, level, text):
        return any(text in i["message"] for i in rep.items if i["level"] == level)

    # ---- captions

    def test_a_caption_line_that_is_only_a_number_is_kept(self):
        raw = "WEBVTT\n\n1\n00:00:00.000 --> 00:00:02.000\nset it to\n\n2\n00:00:02.000 --> 00:00:04.000\n42\n"
        self.assertEqual([s["text"] for s in captions.parse_vtt(raw)], ["set it to", "42"])

    def test_the_same_words_said_again_later_are_kept(self):
        raw = json.dumps({"events": [
            {"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": "increase the value"}]},
            {"tStartMs": 120000, "dDurationMs": 2000, "segs": [{"utf8": "increase the value"}]}]})
        segs = captions.parse_json3(raw)
        self.assertEqual([s["start"] for s in segs], [0.0, 120.0])

    # ---- check

    def test_an_invented_quote_in_another_script_fails(self):
        rep = self.check('"这句话没有人说过" [S1 0:08]\n\n[S2 0:04]')
        self.assertTrue(self.said(rep, "fail", "not in the corpus"))
        self.assertEqual(corpus.norm_words("你好 world"), ["你", "好", "world"])
        rep = self.check('"--- ... ---" [S1 0:08]\n\n[S2 0:04]')
        self.assertTrue(self.said(rep, "fail", "no words to check"))

    def test_a_tag_check_cannot_read_fails(self):
        for bad in ("[S99 123:00]", "[S1 0:10-0:20]", "[S1 0:10, 0:40]", "[S1 about a minute in]"):
            rep = self.check(f"A rule. {bad} And a good one. [S1 0:30] [S2 0:30]")
            self.assertTrue(rep.failed, bad)
            self.assertTrue(any(i["check"] == "citation" and i["level"] == "fail" for i in rep.items), bad)

    def test_a_cut_quote_with_its_halves_swapped_fails(self):
        where = tag(self.cdir, "the first rule is")
        self.assertFalse(self.said(self.check(f'"the first rule is ... so send more" {where}\n\n[S2 0:30]'), "fail", "order"))
        self.assertTrue(self.said(self.check(f'"so send more ... the first rule is" {where}\n\n[S2 0:30]'), "fail", "order"))

    def test_a_long_caption_still_covers_a_tag_inside_it(self):
        folder = self.cdir / "sources" / "S1-vid00000001"
        (folder / "transcript.json").write_text(json.dumps({"segments": [
            {"start": 0.0, "end": 40.0, "text": "a manual caption that runs for a long while before it ends"}]}))
        rep = self.check('"a manual caption that runs" [S1 0:30]\n\n[S2 0:30]')
        self.assertFalse(any(i["check"] == "quote" and i["level"] == "fail" for i in rep.items), rep.items)

    def test_a_tag_written_in_front_of_a_made_up_quote_is_flagged(self):
        where = tag(self.cdir, "volume beats cleverness")
        rep = self.check(f'{where} "nobody in either talk ever said this line" is how it opens.\n\n[S2 0:30]')
        self.assertTrue(self.said(rep, "warn", "follows the tag"))
        rep = self.check(f'{where} "volume beats cleverness every single time" is how it opens.\n\n[S2 0:30]')
        self.assertFalse(self.said(rep, "warn", "follows the tag"))

    # ---- fetch

    def run_fetch(self, videos, fake, force=False):
        from yt2agent_lib import fetch
        keep = (fetch.resolve, fetch.fetch_video, fetch.time.sleep, fetch._say)
        said = []
        fetch.resolve = lambda *a, **k: (videos, [], [])
        fetch.fetch_video = fake
        fetch.time.sleep = lambda s: None
        fetch._say = said.append
        try:
            code = fetch.run(["x"], str(self.root / "c2"), force=force)
        finally:
            fetch.resolve, fetch.fetch_video, fetch.time.sleep, fetch._say = keep
        return code, corpus.load(self.root / "c2"), "\n".join(said)

    def test_a_rate_limit_stops_the_run_and_keeps_the_rest_on_the_map(self):
        from yt2agent_lib import fetch
        videos = [{"id": f"vid{n:08d}", "url": f"https://youtu.be/vid{n:08d}", "title": f"T{n}"} for n in (1, 2, 3, 4)]

        def fake(corpus_dir, manifest, vid, url, **kw):
            if vid == "vid00000002":
                raise fetch.RateLimited("slow down")
            return {"key": corpus.key_for(manifest, vid), "id": vid, "url": url, "title": vid, "dir": "", "status": "ok",
                    "words": 5, "transcript_source": "captions-auto", "flags": []}

        code, manifest, said = self.run_fetch(videos, fake)
        self.assertEqual(code, 3)
        self.assertEqual([(s["key"], s["status"]) for s in manifest["sources"]],
                         [("S1", "ok"), ("S2", "rate_limited"), ("S3", "not_tried"), ("S4", "not_tried")])
        self.assertIn("Stopped early", said)

    def test_a_failed_refresh_keeps_the_transcript_already_there(self):
        videos = [{"id": "vid00000001", "url": "https://youtu.be/vid00000001", "title": "T1"}]
        ok = {"key": "S1", "id": "vid00000001", "url": "u", "title": "T1", "dir": "", "status": "ok", "words": 5,
              "transcript_source": "captions-auto", "flags": []}
        self.run_fetch(videos, lambda *a, **k: dict(ok))
        code, manifest, said = self.run_fetch(
            videos, lambda *a, **k: dict(ok, status="network", error="offline"), force=True)
        self.assertEqual(manifest["sources"][0]["status"], "ok")
        self.assertEqual(code, 2)
        self.assertIn("kept the transcript", said)

    def fake_ytdlp(self, on_captions, info=None):
        """Stands in for yt-dlp: writes what a real run would leave in the temp folder. The
        first request writes the video's details; caption requests go to on_captions."""
        def fake(args, timeout=900):
            tmp = Path(next(a for a in args if a.endswith("%(id)s.%(ext)s"))).parent
            vid = "abcdefghijk"
            if "--write-subs" in args:
                self.assertIn("--load-info-json", args, "captions come from the saved details")
                return on_captions(tmp, vid, args)
            # Unescaped, as yt-dlp writes it: on Windows these bytes are what failed to read.
            (tmp / f"{vid}.info.json").write_text(json.dumps(
                dict({"id": vid, "title": "T", "duration": 60}, **(info or {})), ensure_ascii=False), encoding="utf-8")
            return subprocess.CompletedProcess(args, 0, "", "")
        return fake

    def fetch_one(self, on_captions, info=None, **kw):
        from yt2agent_lib import fetch
        keep = (fetch._ytdlp, fetch._whisper, fetch._say)
        self.whisper_langs = []

        def fake_whisper(tmp, url, meta, lang, model):
            self.whisper_langs.append(lang)
            return [{"start": 0.0, "end": 2.0, "text": "transcribed on this machine"}], "whisper:test"

        fetch._ytdlp = self.fake_ytdlp(on_captions, info)
        fetch._whisper = fake_whisper
        fetch._say = lambda m: None
        try:
            self.n += 1
            cdir = self.root / f"c3-{self.n}"
            entry = fetch.fetch_video(cdir, corpus.load(cdir), "abcdefghijk", "https://youtu.be/abcdefghijk", **kw)
        finally:
            fetch._ytdlp, fetch._whisper, fetch._say = keep
        return entry, cdir

    def test_throttled_captions_fall_back_to_whisper(self):
        def throttled(tmp, vid, args):
            return subprocess.CompletedProcess(args, 0, "", "WARNING: Unable to download video subtitles for "
                                                            "'en-orig': HTTP Error 429: Too Many Requests")

        for lang in (None, "en"):
            entry, cdir = self.fetch_one(throttled, info={"language": "en", "automatic_captions": {"en-orig": [{}]}},
                                         lang=lang)
            self.assertEqual(entry["status"], "ok", entry)
            self.assertEqual(entry["transcript_source"], "whisper:test")
            self.assertIn("captions were rate-limited; transcribed locally", entry["flags"])
            self.assertEqual([p.name for p in (cdir / entry["dir"]).iterdir() if "info" in p.name], [],
                             "the video's full details are never left in the corpus")

    def test_a_regional_track_the_creator_wrote_beats_the_automatic_one(self):
        def one(text):
            return json.dumps({"events": [{"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": text}]}]})

        def captions_for(tmp, vid, args):
            langs = args[args.index("--sub-langs") + 1].split(",")
            self.assertEqual(langs, ["en-GB", "en-orig"], "the written track first, the automatic one as a fallback")
            (tmp / f"{vid}.en-GB.json3").write_text(one("written by the creator"))
            (tmp / f"{vid}.en-orig.json3").write_text(one("guessed by the machine"))
            return subprocess.CompletedProcess(args, 0, "", "")

        entry, cdir = self.fetch_one(captions_for, info={"subtitles": {"en-GB": [{}]},
                                                         "automatic_captions": {"en-orig": [{}], "en": [{}]}})
        self.assertEqual(entry["transcript_source"], "captions-manual")
        self.assertIn("written by the creator", (cdir / entry["dir"] / "transcript.md").read_text())

    def test_a_dubbed_video_is_read_in_its_original_language(self):
        # YouTube dubs videos into many languages and writes an automatic track of each dub.
        # Their keys sort before the original's, so the first one listed is a translation.
        def one(text):
            return json.dumps({"events": [{"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": text}]}]})

        said = {"ar-orig": "حسناً، لقد فتحت", "bn-orig": "ঠিক আছে", "en-orig": "all right so massive news",
                "es-orig": "muy bien, grandes noticias"}
        asked = []

        def captions_for(tmp, vid, args):
            for key in args[args.index("--sub-langs") + 1].split(","):
                asked.append(key)
                (tmp / f"{vid}.{key}.json3").write_text(one(said[key]), encoding="utf-8")
            return subprocess.CompletedProcess(args, 0, "", "")

        title = "Ёлка, 早上 — dubbed"   # Ё is the bytes D0 81, and 0x81 has no letter in Windows' code page
        tracks = {k: [{}] for k in list(said) + ["ar", "bn", "en", "es"]}
        dubbed = {"language": "en-US", "title": title, "automatic_captions": tracks}
        entry, cdir = self.fetch_one(captions_for, info=dubbed)
        self.assertEqual(asked, ["en-orig"], "one track, not one per dub")
        self.assertEqual(entry["transcript_source"], "captions-auto")
        self.assertEqual(entry["flags"], [])
        transcript = json.loads((cdir / entry["dir"] / "transcript.json").read_text(encoding="utf-8"))
        self.assertEqual(transcript["language"], "en")
        self.assertEqual(json.loads((cdir / entry["dir"] / "meta.json").read_text(encoding="utf-8"))["title"], title)
        self.assertIn("massive news", (cdir / entry["dir"] / "transcript.md").read_text(encoding="utf-8"))
        # Asking for a dub's language works, and says it is not the speaker's own words.
        asked.clear()
        entry, _ = self.fetch_one(captions_for, info=dubbed, lang="ar")
        self.assertEqual(asked, ["ar-orig"])
        self.assertEqual(entry["transcript_source"], "captions-auto-translated")
        self.assertTrue(any("machine-translated from en:" in f for f in entry["flags"]), entry["flags"])
        # No automatic track of the original speech: the dub's track and YouTube's translation
        # are both left, and Whisper is told the video's language.
        asked.clear()
        translated = [{"url": "https://www.youtube.com/api/timedtext?v=abcdefghijk&lang=es&tlang=en&fmt=json3"}]
        entry, _ = self.fetch_one(captions_for, info={"language": "en", "automatic_captions": {"es-orig": [{}], "en": translated}})
        self.assertEqual((asked, entry["transcript_source"], self.whisper_langs), ([], "whisper:test", ["en"]))
        # A regional original under a plain language: pt is spoken as pt-BR-orig.
        asked.clear()
        said["pt-BR-orig"] = "muito bem, grandes notícias"
        regional = {"language": "pt", "automatic_captions": {"ar-orig": [{}], "pt-BR-orig": [{}], "pt": [{}]}}
        entry, _ = self.fetch_one(captions_for, info=regional)
        self.assertEqual((asked, entry["transcript_source"], entry["flags"]), (["pt-BR-orig"], "captions-auto", []))
        # A dubbed video that does not say which language is the original: no track is
        # guessed, and Whisper hears the language for itself.
        asked.clear()
        unsure = {"automatic_captions": {"ar-orig": [{}], "de-orig": [{}], "en-orig": [{}], "en": [{}]}}
        entry, _ = self.fetch_one(captions_for, info=unsure)
        self.assertEqual((asked, entry["transcript_source"], self.whisper_langs), ([], "whisper:test", [""]))
        entry, _ = self.fetch_one(captions_for, info=unsure, whisper="never")
        self.assertEqual(entry["status"], "no_captions")
        self.assertIn("--lang", entry["error"])
        entry, _ = self.fetch_one(captions_for, info=unsure, lang="ar")   # asked for, but may be a dub
        self.assertEqual(entry["transcript_source"], "captions-auto-translated")
        # A language YouTube cannot translate has its automatic track under a plain key, also
        # next to the -orig track of an English dub.
        said["yue"] = "大家好"
        native = [{"url": "https://www.youtube.com/api/timedtext?v=abcdefghijk&lang=yue&fmt=json3"}]
        for tracks in ({"yue": native}, {"yue": native, "en-orig": [{}], "en": [{}], "de": translated}):
            for lang in (None, "yue"):
                asked.clear()
                entry, _ = self.fetch_one(captions_for, info={"language": "yue", "automatic_captions": tracks}, lang=lang)
                self.assertEqual((asked, entry["transcript_source"], entry["flags"]), (["yue"], "captions-auto", []))
        from yt2agent_lib import fetch
        self.assertEqual(fetch._spoken({"automatic_captions": {"ar-orig": [], "en-orig": []}}), "")
        self.assertEqual(fetch._spoken({"automatic_captions": {"zh-Hans-orig": []}}), "zh-hans")
        self.assertEqual(fetch._auto_track({"automatic_captions": {"zh-Hans-orig": []}}, "zh-hans", False),
                         ["zh-Hans-orig"])

    # ---- frames, scaffold, setup, command line

    def test_a_kept_video_is_fetched_again_when_a_larger_size_is_asked_for(self):
        from yt2agent_lib import env
        calls = []

        def fake_run(cmd, timeout=None, env=None, **kw):
            calls.append(cmd)
            Path(next(a for a in cmd if a.endswith("video.%(ext)s")).replace("%(ext)s", "mp4")).write_bytes(b"x")
            return subprocess.CompletedProcess(cmd, 0, "", "")

        keep = (env.run, env.ytdlp_base)
        env.run, env.ytdlp_base = fake_run, lambda: ["yt-dlp"]
        try:
            folder = self.root / "media-test"
            frames._download_video(folder, "u", 360)
            frames._download_video(folder, "u", 360)
            self.assertEqual(len(calls), 1, "the same size is reused")
            frames._download_video(folder, "u", 1080)
            self.assertEqual(len(calls), 2, "a larger size is fetched again")
            frames._download_video(folder, "u", 720)
            self.assertEqual(len(calls), 2, "a smaller size reuses the larger file")
        finally:
            env.run, env.ytdlp_base = keep

    def test_scaffold_refuses_a_link_as_its_destination(self):
        from yt2agent_lib import env
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        (self.root / "build").mkdir()
        (self.root / "build" / "demo").symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(env.ToolError):
            scaffold.scaffold("skill", "demo", str(self.cdir), str(self.root / "build"))
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_setup_refuses_a_folder_that_holds_other_files(self):
        from yt2agent_lib import env
        project = self.root / "my-project"
        (project / "src").mkdir(parents=True)
        old = os.environ.get("YT2AGENT_HOME")
        os.environ["YT2AGENT_HOME"] = str(project)
        try:
            with self.assertRaises(env.ToolError):
                env.setup()
        finally:
            if old is None:
                del os.environ["YT2AGENT_HOME"]
            else:
                os.environ["YT2AGENT_HOME"] = old
        self.assertEqual([p.name for p in project.iterdir()], ["src"])

    def test_impersonation_counts_only_when_yt_dlp_can_use_it(self):
        from yt2agent_lib import env
        # What yt-dlp prints without curl_cffi, and with it.
        missing = ("[info] Available impersonate targets\nClient    OS   Source\n" + "-" * 44 + "\n"
                   "Edge      -    curl_cffi (unavailable)\nChrome    -    curl_cffi (unavailable)\n")
        ready = ("[info] Available impersonate targets\nClient          OS           Source\n" + "-" * 38 + "\n"
                 "Chrome-133      Macos-15     curl_cffi\nSafari-17.2     Ios-17.2     curl_cffi\n")
        keep = env.run
        try:
            for listing, usable in ((missing, False), (ready, True)):
                env.run = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, listing, "")
                self.assertIs(env.impersonation_ok("yt-dlp"), usable, listing)
        finally:
            env.run = keep
        # A "yes" saved by an older version is checked again before it is used; a "no" set by
        # hand, and a "yes" this version checked, are used as they are.
        keep = (env.find_tool, env.impersonation_ok, os.environ.get("YT2AGENT_HOME"))
        os.environ["YT2AGENT_HOME"] = str(self.root / "imp-home")
        env.find_tool = lambda name: "/opt/" + name
        try:
            for saved, checked, live, used in ((True, None, False, False), (True, "1.0.0", False, False),
                                               (False, None, True, False), (True, env.__version__, False, True)):
                env.impersonation_ok = lambda ytdlp: live
                env.save_config({"whisper_backend": "faster", "impersonate": saved, "impersonate_checked": checked})
                self.assertIs("--impersonate" in env.ytdlp_base(), used, (saved, checked, live))
                self.assertIs(env.load_config()["impersonate"], used)
        finally:
            env.find_tool, env.impersonation_ok, home = keep
            if home is None:
                del os.environ["YT2AGENT_HOME"]
            else:
                os.environ["YT2AGENT_HOME"] = home

    def test_uninstall_leaves_a_folder_it_did_not_mark(self):
        project = self.root / "my-project"
        (project / "src").mkdir(parents=True)
        (project / "config.json").write_text("{}")
        home = self.root / "home"
        home.mkdir()
        r = subprocess.run(["bash", str(ROOT / "install.sh"), "--uninstall", "--yes"], capture_output=True, text=True,
                           env=dict(os.environ, HOME=str(home), YT2AGENT_HOME=str(project)))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((project / "src").is_dir(), r.stdout)
        self.assertIn("not marked", r.stdout)

    def test_the_installer_leaves_links_it_did_not_make(self):
        home = self.root / "home2"
        (home / ".local" / "bin").mkdir(parents=True)
        (home / ".claude" / "skills").mkdir(parents=True)
        other = self.root / "other-tool"
        other.write_text("#!/bin/sh\n")
        command = home / ".local" / "bin" / "yt2agent"
        command.symlink_to(other)
        env_ = dict(os.environ, HOME=str(home), YT2AGENT_HOME=str(home / ".yt2agent"))
        run = lambda *a: subprocess.run(["bash", str(ROOT / "install.sh"), *a], capture_output=True, text=True, env=env_)
        r = run("--no-setup")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(os.readlink(command), str(other), "someone else's command is not replaced")
        self.assertIn("does not point at this tool", r.stdout)
        self.assertEqual(run("--uninstall", "--yes").returncode, 0)
        self.assertEqual(os.readlink(command), str(other), "and not removed")
        # Its own link is made, updated and removed as before.
        command.unlink()
        self.assertEqual(run("--no-setup").returncode, 0)
        self.assertTrue(os.readlink(command).endswith("/youtube-to-agent/scripts/yt2agent"))
        self.assertEqual(run("--no-setup").returncode, 0)
        self.assertEqual(run("--uninstall", "--yes").returncode, 0)
        self.assertFalse(command.is_symlink())
        # A skill folder that is a link to a checkout is a development setup: uninstall leaves it.
        dev = home / ".claude" / "skills" / "youtube-to-agent"
        dev.symlink_to(ROOT / "skills" / "youtube-to-agent")
        r = run("--uninstall", "--yes")
        self.assertTrue(dev.is_symlink(), r.stdout)
        self.assertIn("development setup", r.stdout)

    def test_a_video_id_that_starts_with_a_dash_is_not_read_as_an_option(self):
        from yt2agent_lib import cli
        ap = cli.build_parser()
        argv = cli._protect_ids(["fetch", "-pCf3DjsEBg", "dQw4w9WgXcQ", "--out", "c", "--force", "--playlist"], ap)
        self.assertEqual(argv[1], "https://www.youtube.com/watch?v=-pCf3DjsEBg")
        self.assertEqual(argv[2:], ["dQw4w9WgXcQ", "--out", "c", "--force", "--playlist"])
        args = ap.parse_args(argv)
        self.assertEqual(len(args.inputs), 2)
        for parser in [a for a in ap._actions if hasattr(a, "choices") and isinstance(a.choices, dict)][0].choices.values():
            for option in parser._option_string_actions:
                self.assertEqual(cli._protect_ids([option], ap), [option])

    # ---- check reads everything install ships

    def test_a_transcript_under_any_file_name_fails(self):
        build = write_skill(self.root / "hidden-paste", "A rule. [S1 0:08] [S2 0:04]")
        (build / "references" / "transcript.txt").write_text(" ".join(TALK[:60]) + "\n")
        (build / "references" / "notes.html").write_text('<p>"nobody ever said this sentence here" [S1 0:08]</p>\n')
        (build / "references" / "extra").write_text("See [S9 0:10].\n")
        rep = verify.check_build(str(build), str(self.cdir))
        fails = [(i["check"], i["where"]) for i in rep.items if i["level"] == "fail"]
        self.assertIn(("copied", "references/transcript.txt"), fails)
        self.assertTrue(any(c == "quote" and "notes.html" in w for c, w in fails), fails)
        self.assertTrue(any(c == "citation" and w.startswith("references/extra") for c, w in fails), fails)

    def test_a_tag_of_any_length_or_with_no_time_is_read(self):
        for bad in ("[S99 0:10, 0:20, 0:30, 0:40, 0:50]", "[S1]", "[S1 see the part about subject lines later on]"):
            rep = self.check(f"A rule. {bad} And a good one. [S1 0:30] [S2 0:30]")
            self.assertTrue(any(i["check"] == "citation" and i["level"] == "fail" for i in rep.items), bad)

    def test_the_main_file_must_be_spelled_exactly(self):
        build = write_skill(self.root / "lower-case", "A rule. [S1 0:08] [S2 0:04]")
        (build / "SKILL.md").rename(build / "skill.md")
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertTrue(any(i["check"] == "structure" and "spelled" in i["message"] for i in rep.items), rep.items)

    def test_a_script_named_like_an_image_is_refused(self):
        from yt2agent_lib import env
        build = write_skill(self.root / "fake-image", "A rule. [S1 0:08] [S2 0:04]")
        (build / "references" / "helper.png").write_text("#!/bin/sh\necho hello\n")
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertTrue(any(i["check"] == "safety" and "helper.png" in i["where"] for i in rep.items), rep.items)
        with self.assertRaises(env.ToolError):
            scaffold.install(str(build), scope="project", project_dir=str(self.root / "project"))
        (build / "references" / "helper.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 32)
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertFalse(any(i["check"] == "safety" for i in rep.items), "a real image is fine")

    def test_ordinary_words_and_code_are_not_template_leftovers(self):
        tick = "`"
        body = ("Build the Todo app first. [S1 0:08] [S2 0:04]\n\n"
                "Bind it with " + tick + "{{ user.name }}" + tick + " in the template.\n\n"
                "```html\n<li>{{ item.title }}</li>  <!-- TODO in the video too -->\n```\n")
        build = write_skill(self.root / "code-skill", body)
        self.retitle([("Build a TODO App", "Test"), ("Talk 2", "Test")])
        (build / "references" / "SOURCES.md").write_text(
            "| S1 | [Build a TODO App](https://www.youtube.com/watch?v=vid00000001) |\n\nvid00000002\n")
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertFalse(any(i["check"] == "unfilled" for i in rep.items), rep.items)
        self.assertEqual(scaffold.install(str(build), scope="project", project_dir=str(self.root / "project")), 0)
        for left in ("Now {{ write this part }}.", "TODO: finish the steps.", "[fill in the number]"):
            rep = self.check(f"{left} [S1 0:08] [S2 0:04]")
            self.assertTrue(any(i["check"] == "unfilled" and i["level"] == "fail" for i in rep.items), left)

    def test_only_the_builders_own_home_path_fails(self):
        rep = self.check("Presets live in /home/alex/.config/blender/. [S1 0:08] [S2 0:04]")
        self.assertTrue(any(i["check"] == "portable" and i["level"] == "warn" for i in rep.items))
        self.assertFalse(any(i["check"] == "portable" and i["level"] == "fail" for i in rep.items))
        # The builder's home is known from where the work sits, also when HOME points elsewhere.
        self.assertIn("/home/sam", verify.own_homes(Path("/home/sam/yt2agent-work/build/demo")))
        old = os.environ.get("HOME")
        os.environ["HOME"] = str(self.root / "sandbox-home")
        try:
            import pwd
            self.assertIn(pwd.getpwuid(os.getuid()).pw_dir.rstrip("/"), verify.own_homes())
        except ImportError:
            pass
        finally:
            if old is None:
                del os.environ["HOME"]
            else:
                os.environ["HOME"] = old

    def retitle(self, names):
        manifest = corpus.load(self.cdir)
        for src, (title, channel) in zip(manifest["sources"], names):
            src["title"], src["channel"] = title, channel
        corpus.save(self.cdir, manifest)

    def test_a_title_or_channel_is_never_template_text(self):
        self.retitle([("React TODO App [Full Course] | Part 1", "TBD Games"), ("Talk", "FIXME Studio")])
        build = write_skill(self.root / "titles", "A rule. [S1 0:08] [S2 0:04]")
        (build / "references" / "SOURCES.md").write_text(scaffold.sources_md(corpus.load(self.cdir)).split("## What")[0])
        self.assertIn("React TODO App [Full Course] / Part 1", (build / "references" / "SOURCES.md").read_text())
        rep = verify.check_build(str(build), str(self.cdir))
        self.assertFalse(any(i["check"] == "unfilled" for i in rep.items), rep.items)
        self.assertEqual(scaffold.install(str(build), scope="project", project_dir=str(self.root / "p1")), 0,
                         "and without the corpus at hand, a generated row still installs")
        # Each source's own words, once, in its own row. A note to self in the same table still fails.
        self.retitle([("TODO", "TBD Games"), ("Talk", "FIXME Studio")])
        for row in ("| S1 | [TODO](https://www.youtube.com/watch?v=vid00000001) | TBD Games | TODO: date |\n",
                    "| S1 | [TODO](https://www.youtube.com/watch?v=vid00000001) | FIXME Studio |\n",
                    "| S2 | [Talk](https://www.youtube.com/watch?v=vid00000002) | TODO: whose channel |\n",
                    "TBD Games\n\n| S2 | [Talk](https://www.youtube.com/watch?v=vid00000002) | FIXME Studio |\n"):
            (build / "references" / "SOURCES.md").write_text(row + "\nvid00000002\n")
            self.assertTrue(any(i["check"] == "unfilled" for i in verify.check_build(str(build), str(self.cdir)).items), row)
        (build / "references" / "SOURCES.md").write_text("vid00000001 vid00000002\n")
        (build / "references" / "decisions.md").write_text(
            "| S1 | https://www.youtube.com/watch?v=vid00000001 | TODO: write the decision rule |\n"
            "| S1 | [Talk](https://www.youtube.com/watch?v=vid00000001) | TODO: write the rule |\n")
        where = [i["where"] for i in verify.check_build(str(build), str(self.cdir)).items if i["check"] == "unfilled"]
        self.assertEqual(where, ["references/decisions.md:1", "references/decisions.md:2"])
        link = "[Talk](https://www.youtube.com/watch?v=vid00000001)"
        for hidden in (f"| S1 | [note] | TODO: write rule | {link} | done |\n",      # a link label over several cells
                       f"| S1 | {link}\n| TODO: write rule |\n",                     # a row broken over two lines
                       f"See [TODO: name this]({link[7:-1]}) for more.\n"):          # a note inside a link's own text
            (build / "references" / "SOURCES.md").write_text(hidden + "\nvid00000001 vid00000002\n")
            rep = verify.check_build(str(build), str(self.cdir))
            self.assertTrue(any(i["check"] == "unfilled" and i["where"].startswith("references/SOURCES.md")
                                for i in rep.items), hidden)

    def test_a_video_with_one_written_track_and_no_language_is_read_from_it(self):
        def german(tmp, vid, args):
            langs = args[args.index("--sub-langs") + 1]
            if langs == "de":
                (tmp / f"{vid}.de.json3").write_text(json.dumps(
                    {"events": [{"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": "hallo und willkommen"}]}]}))
            return subprocess.CompletedProcess(args, 0, "", "")

        entry, _ = self.fetch_one(german, info={"subtitles": {"de": [{}], "live_chat": [{}]}})
        self.assertEqual(entry["transcript_source"], "captions-manual")
        self.assertEqual(self.whisper_langs, [])

    def test_marks_that_change_a_word_are_kept(self):
        self.assertNotEqual(corpus.norm_words("काला काला"), corpus.norm_words("किला केला"))
        self.assertEqual(corpus.norm_words("café"), corpus.norm_words("café"))
        self.assertEqual(corpus.norm_words("使用Python编程"), ["使", "用", "python", "编", "程"])
        folder = self.cdir / "sources" / "S1-vid00000001"
        (folder / "transcript.json").write_text(json.dumps({"segments": [
            {"start": 0.0, "end": 9.0, "text": "使用Python编程 और काला काला"}]}))
        self.assertFalse(self.said(self.check('"Python" [S1 0:00]\n\n[S2 0:30]'), "fail", "not in the corpus"))
        self.assertTrue(self.said(self.check('"किला केला" [S1 0:00]\n\n[S2 0:30]'), "fail", "not in the corpus"))

    # ---- the corpus

    def lessons(self, order):
        """Four lessons and the 'full course' cut from them, fetched in the order given."""
        cdir = self.root / f"course-{'-'.join(order)}"
        manifest = corpus.load(cdir)
        names = [n for n in order if n != "full"]
        parts = {name: [f"{name}word{i}" for i in range(400)] for name in names}
        parts["full"] = [w for name in names for w in parts[name]]
        for n, name in enumerate(order, 1):
            folder = cdir / "sources" / f"S{n}-vid{n:08d}"
            folder.mkdir(parents=True)
            (folder / "transcript.json").write_text(json.dumps({"segments": [
                {"start": 0.0, "end": 60.0, "text": " ".join(parts[name])}]}))
            manifest["sources"].append({"key": f"S{n}", "id": f"vid{n:08d}", "status": "ok", "flags": [],
                                        "dir": f"sources/S{n}-vid{n:08d}", "duration": 60})
        corpus.mark_duplicates(cdir, manifest)
        return {order[i]: s["flags"] for i, s in enumerate(manifest["sources"])}

    def test_a_compilation_of_lessons_already_fetched_is_flagged(self):
        flags = self.lessons(["a", "b", "c", "d", "full"])
        self.assertEqual(flags["full"], ["mostly repeats S1, S2, S3, S4"])
        self.assertEqual([flags[k] for k in "abcd"], [[], [], [], []])
        flags = self.lessons(["full", "a", "b"])
        self.assertEqual(flags["full"], [])
        self.assertEqual(flags["a"], ["mostly repeats S1"])
        twelve = [f"p{n}" for n in range(12)]
        flags = self.lessons(twelve + ["full"])
        self.assertEqual(flags["full"], ["mostly repeats S1, S2, S3, S4, S5, S6, S7, S8 and 4 more"])

    def test_a_video_is_read_in_the_language_it_is_spoken_in(self):
        asked = []

        def one(text):
            return json.dumps({"events": [{"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": text}]}]})

        def spanish(tmp, vid, args):
            langs = args[args.index("--sub-langs") + 1]
            asked.append(langs)
            if langs == "es-orig":
                (tmp / f"{vid}.es-orig.json3").write_text(one("hola a todos y bienvenidos"))
            if langs == "en":
                (tmp / f"{vid}.en.json3").write_text(one("hello everyone and welcome"))
            return subprocess.CompletedProcess(args, 0, "", "")

        info = {"language": "es", "automatic_captions": {"es-orig": [{}], "en": [{}]}}
        entry, cdir = self.fetch_one(spanish, info=info)
        self.assertEqual(asked, ["es-orig"])
        self.assertEqual(entry["transcript_source"], "captions-auto")
        self.assertEqual(entry["flags"], [])
        self.assertIn("hola a todos", (cdir / entry["dir"] / "transcript.md").read_text())
        entry, cdir = self.fetch_one(spanish, info=info, lang="en")
        self.assertEqual(asked, ["es-orig", "en"])
        self.assertEqual(entry["transcript_source"], "captions-auto-translated")
        self.assertTrue(any("machine-translated" in f for f in entry["flags"]))

    def test_whisper_is_told_the_language_spoken_not_the_one_asked_for(self):
        def no_captions(tmp, vid, args):
            self.fail("there are no tracks to ask for")

        self.fetch_one(no_captions, info={"language": "es"}, lang="en")
        self.assertEqual(self.whisper_langs, ["es"])
        self.fetch_one(no_captions, info={"language": "es"})
        self.assertEqual(self.whisper_langs, ["es"])
        from yt2agent_lib import fetch
        self.assertEqual(fetch._whisper_lang("", None), "", "an unknown language is left for Whisper to detect")
        self.assertEqual(fetch._whisper_lang("pt-BR", None), "pt")
        self.assertEqual(fetch._whisper_lang("xx-klingon", "en"), "")

    # ---- frames, listen, scaffold, setup, command line

    def test_a_failed_larger_download_keeps_the_video_already_there(self):
        from yt2agent_lib import env
        ok = [True]

        def fake_run(cmd, timeout=None, env=None, **kw):
            if ok[0]:
                Path(next(a for a in cmd if a.endswith("video.%(ext)s")).replace("%(ext)s", "mp4")).write_bytes(b"x")
            return subprocess.CompletedProcess(cmd, 0 if ok[0] else 1, "", "" if ok[0] else "ERROR: network is down")

        keep = (env.run, env.ytdlp_base)
        env.run, env.ytdlp_base = fake_run, lambda: ["yt-dlp"]
        try:
            folder = self.root / "media-keep"
            small = frames._download_video(folder, "u", 360)
            ok[0] = False
            with self.assertRaises(env.ToolError):
                frames._download_video(folder, "u", 1080)
            self.assertTrue(small.exists(), "the smaller copy survives a failed upgrade")
            self.assertEqual(frames._download_video(folder, "u", 360), small)
            self.assertEqual(sorted(p.name for p in (folder / "_media").iterdir()), ["asked-height", "video.mp4"])
        finally:
            env.run, env.ytdlp_base = keep

    def test_listen_leaves_a_kept_video_alone(self):
        from yt2agent_lib import cli, env
        media = self.cdir / "sources" / "S1-vid00000001" / "_media"
        media.mkdir()
        (media / "video.mp4").write_bytes(b"kept")

        def fake_run(cmd, timeout=None, env=None, **kw):
            if cmd[0] == "yt-dlp":
                (media / "audio.m4a").write_bytes(b"a")
            else:
                Path(cmd[-1]).write_bytes(b"clip")
            return subprocess.CompletedProcess(cmd, 0, "", "")

        keep = (env.run, env.ytdlp_base, env.find_tool, env.need_ffmpeg, cli.subprocess.call)
        env.run, env.ytdlp_base, env.find_tool, env.need_ffmpeg = fake_run, lambda: ["yt-dlp"], lambda n: n, lambda: "ffmpeg"
        cli.subprocess.call = lambda *a, **k: 0
        try:
            self.assertEqual(cli.main(["listen", "S1", "--corpus", str(self.cdir), "--at", "0:10"]), 0)
        finally:
            env.run, env.ytdlp_base, env.find_tool, env.need_ffmpeg, cli.subprocess.call = keep
        self.assertEqual([p.name for p in media.iterdir()], ["video.mp4"])

    def test_a_mistyped_core_leaves_no_half_made_build(self):
        from yt2agent_lib import env
        (self.root / "CORE.md").write_text("# Core\n\nThe idea. [S1 0:08]\n")
        with self.assertRaises(env.ToolError):
            scaffold.scaffold("skill", "demo", str(self.cdir), str(self.root / "build"), core=str(self.root / "CORE.mdx"))
        self.assertFalse((self.root / "build" / "demo").exists())
        self.assertEqual(scaffold.scaffold("skill", "demo", str(self.cdir), str(self.root / "build"),
                                           core=str(self.root / "CORE.md")), 0)

    def test_everything_setup_downloads_stays_in_the_tool_home(self):
        from yt2agent_lib import env
        old = os.environ.get("YT2AGENT_HOME")
        os.environ["YT2AGENT_HOME"] = str(self.root / "tool-home")
        try:
            inside = [env.tool_env()["HF_HOME"], env.tool_env()["XDG_CACHE_HOME"], env.tool_env()["DENO_DIR"],
                      env.uv_env()["UV_PYTHON_INSTALL_DIR"]]
            self.assertEqual((env.uv_env()["UV_NO_CACHE"], env.uv_env()["PIP_NO_CACHE_DIR"]), ("1", "1"),
                             "no download cache is left anywhere")
        finally:
            if old is None:
                del os.environ["YT2AGENT_HOME"]
            else:
                os.environ["YT2AGENT_HOME"] = old
        for path in inside:
            self.assertTrue(path.startswith(str(self.root / "tool-home") + os.sep), path)

    def test_a_tool_home_from_before_the_marker_is_recognised(self):
        from yt2agent_lib import env
        legacy = self.root / "legacy"
        (legacy / "venv").mkdir(parents=True)
        (legacy / "venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
        (legacy / "config.json").write_text(json.dumps({"whisper_backend": "mlx"}))
        self.assertTrue(env._is_tool_home(legacy))
        project = self.root / "some-project"
        (project / "venv").mkdir(parents=True)
        (project / "venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
        (project / "config.json").write_text("{}")
        self.assertFalse(env._is_tool_home(project))
        downloaded = self.root / "no-setup-home" / "src" / "skills" / "youtube-to-agent"
        downloaded.mkdir(parents=True)
        (downloaded / "SKILL.md").write_text("---\nname: youtube-to-agent\ndescription: x\n---\n")
        self.assertTrue(env._is_tool_home(self.root / "no-setup-home"), "a download from install.sh --no-setup")

    def test_a_shipped_template_block_is_unfilled_wherever_it_sits(self):
        shipped = sorted(verify.template_text())
        self.assertTrue(any("\n" in block for block in shipped), "the block that runs over several lines is known")
        block = next(b for b in shipped if "full output" in b.lower() or "cold test" in b.lower())
        build = write_skill(self.root / "hidden-template", "A rule. [S1 0:08] [S2 0:04]")
        (build / "references" / "example.md").write_text("```\n" + block + "\n```\n")
        (build / "references" / "config.json").write_text('{"name": "{{NAME}}"}\n')
        rep = verify.check_build(str(build), str(self.cdir))
        where = [i["where"] for i in rep.items if i["check"] == "unfilled" and i["level"] == "fail"]
        self.assertTrue(any(w.startswith("references/example.md") for w in where), rep.items)
        self.assertTrue(any(w.startswith("references/config.json") for w in where), rep.items)
        from yt2agent_lib import env
        with self.assertRaises(env.ToolError):
            scaffold.install(str(build), scope="project", project_dir=str(self.root / "project"))
        for kind, main in (("agent", "AGENT.md"), ("skill", "SKILL.md")):
            scaffold.scaffold(kind, f"fresh-{kind}", str(self.cdir), str(self.root / "build"))
            fresh = self.root / "build" / f"fresh-{kind}"
            for path in fresh.rglob("*.md"):
                if "{{" in path.read_text():
                    self.assertTrue(verify.leftovers(path, path.read_text()), f"{path.name} starts out unfilled")

    def test_a_slip_on_the_command_line_is_one_line_not_a_traceback(self):
        import contextlib
        import io
        from yt2agent_lib import cli, env
        keep = env.find_tool
        env.find_tool = lambda name: name
        try:
            for argv, expect in (
                    (["find", "x(", "--regex", "--corpus", str(self.cdir)], "regular expression"),
                    (["list", "https://www.youtube.com/@x", "--match", "("], "--match"),
                    (["frames", "S1", "--corpus", str(self.cdir), "--at", "4;12"], "is not a time"),
                    (["listen", "S1", "--corpus", str(self.cdir), "--at", "soon"], "is not a time"),
                    (["listen", "--corpus", str(self.cdir), "--", "-pCf3DjsEBg"], "no source '-pCf3DjsEBg'")):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(cli.main(argv), 1, argv)
                self.assertIn(expect, err.getvalue(), argv)
                self.assertEqual(len(err.getvalue().strip().splitlines()), 1, err.getvalue())
        finally:
            env.find_tool = keep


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

    def test_a_corpus_written_in_the_old_windows_code_page_still_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            cdir = make_corpus(Path(tmp))
            src = corpus.load(cdir)["sources"][0]
            text = "das Café — naïve"
            (cdir / src["dir"] / "transcript.json").write_bytes(
                json.dumps({"segments": [{"start": 0.0, "end": 2.0, "text": text}]}, ensure_ascii=False).encode("cp1252"))
            keep = corpus.locale.getpreferredencoding
            corpus.locale.getpreferredencoding = lambda do_setlocale=True: "cp1252"
            try:
                self.assertEqual(corpus.segments(cdir, src)[0]["text"], text)
            finally:
                corpus.locale.getpreferredencoding = keep

    def test_every_text_file_is_read_and_written_as_utf8(self):
        # Without an encoding Python uses the system's, which on Windows is an old code page
        # that fails on most of what YouTube returns.
        import ast
        scripts = SKILL / "scripts"
        for path in [scripts / "yt2agent", *sorted(scripts.rglob("*.py")), *sorted((ROOT / "docs").rglob("*.py"))]:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                name = getattr(getattr(node, "func", None), "attr", getattr(getattr(node, "func", None), "id", ""))
                if isinstance(node, ast.Call) and name in ("open", "read_text", "write_text"):
                    mode = [a.value for a in node.args[1:2] + [k.value for k in node.keywords if k.arg == "mode"]
                            if isinstance(a, ast.Constant)]
                    if not any("b" in str(m) for m in mode):
                        encoding = [k.value.value for k in node.keywords
                                    if k.arg == "encoding" and isinstance(k.value, ast.Constant)]
                        self.assertEqual(encoding, ["utf-8"], f"{path.name}:{node.lineno}")

    def test_manifests_agree_on_the_version(self):
        from yt2agent_lib import __version__
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual(plugin["version"], __version__)
        self.assertEqual(market["plugins"][0]["version"], __version__)
        self.assertIn(__version__, (ROOT / "CHANGELOG.md").read_text())


if __name__ == "__main__":
    unittest.main()
