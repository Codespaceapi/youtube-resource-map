"""Offline tests. No token, no network, no cost. Fixtures are made-up (examples/sample-rows.json)."""
import json
import os
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from yt_resource_map import cli, fetch  # noqa: E402
from yt_resource_map.build import affiliate_without_disclosure, build_map  # noqa: E402
from yt_resource_map.chapters import parse_chapters  # noqa: E402
from yt_resource_map.classify import classify, sponsor_info  # noqa: E402
from yt_resource_map.links import extract_links, normalize  # noqa: E402
from yt_resource_map.state import diff_and_update, load_state  # noqa: E402

ROWS = json.loads((ROOT / "examples" / "sample-rows.json").read_text(encoding="utf-8"))


class Links(unittest.TestCase):
    def test_normalize_removes_tracking_only(self):
        self.assertEqual(normalize("https://www.Example.com/a/?utm_source=x&id=5&fbclid=z#top"), "https://example.com/a?id=5")

    def test_trailing_punctuation_and_dedupe(self):
        links = extract_links("see https://a.com/x. and (https://a.com/x?utm_campaign=1) ok", [{"url": "https://a.com/x"}])
        self.assertEqual(links, ["https://a.com/x"])

    def test_youtube_redirect_unwrapped(self):
        raw = "https://www.youtube.com/redirect?event=video_description&q=https%3A%2F%2Fexample.org%2Fpage"
        self.assertEqual(extract_links(raw), ["https://example.org/page"])


class Classify(unittest.TestCase):
    def test_categories(self):
        cases = {
            "https://github.com/example-org/tiny-search": "github",
            "https://github.com/example-org": "social",
            "https://arxiv.org/abs/1706.03762": "paper",
            "https://www.goodreads.com/book/show/1": "book",
            "https://x.com/someone": "social",
            "https://discord.gg/abc": "community",
            "https://patreon.com/someone": "support",
            "https://docs.example.dev/start": "docs",
            "https://bit.ly/abc": "short link",
            "https://example.org": "website",
        }
        for url, expected in cases.items():
            self.assertEqual(classify(url)["category"], expected, url)

    def test_affiliate_levels(self):
        self.assertEqual(classify("https://amzn.to/3xAbCdE")["affiliate"], "likely")
        self.assertEqual(classify("https://www.amazon.com/dp/B0?tag=abc-20")["affiliate"], "likely")
        self.assertEqual(classify("https://x.io/?ref=abc")["affiliate"], "possible")
        self.assertEqual(classify("https://bit.ly/abc")["affiliate"], "possible")
        self.assertEqual(classify("https://github.com/a/b")["affiliate"], "")
        self.assertEqual(classify("https://x.io/?utm_medium=affiliate")["affiliate"], "likely")


class Sponsors(unittest.TestCase):
    def test_promo_code_and_disclosure(self):
        info = sponsor_info("Thanks to ExampleCloud for sponsoring. Use code TINY20 for 20% off")
        self.assertEqual(info["promo_codes"], ["TINY20"])
        self.assertTrue(info["disclosure"])

    def test_plain_text_has_no_hits(self):
        info = sponsor_info("I wrote some code today. The code is on my laptop.")
        self.assertEqual(info["promo_codes"], [])
        self.assertFalse(info["disclosure"])


class Chapters(unittest.TestCase):
    def test_valid_list(self):
        ch = parse_chapters("0:00 Intro\n1:30 - Indexing\n1:02:03 End")
        self.assertEqual([c["start"] for c in ch], [0, 90, 3723])
        self.assertEqual(ch[2]["time"], "1:02:03")

    def test_needs_zero_start_and_three_entries(self):
        self.assertEqual(parse_chapters("0:00 Intro\n1:30 Next"), [])
        self.assertEqual(parse_chapters("0:10 A\n1:30 B\n2:00 C"), [])


class Build(unittest.TestCase):
    def setUp(self):
        self.result = build_map([fetch.normalize_row(r) for r in ROWS])

    def test_dedupe_across_videos(self):
        repo = next(r for r in self.result["resources"] if r["url"] == "https://github.com/example-org/tiny-search")
        self.assertEqual(len(repo["mentions"]), 2)
        self.assertEqual(self.result["resources"][0]["url"], repo["url"])  # most mentioned first

    def test_chapters_and_flags(self):
        v1, v2, _ = self.result["videos"]
        self.assertEqual(len(v1["chapters"]), 4)
        by_url = {r["url"]: r for r in self.result["resources"]}
        self.assertEqual(affiliate_without_disclosure(v1, by_url), [])  # v1 says sponsor/affiliate
        self.assertTrue(affiliate_without_disclosure(v2, by_url))  # v2 has amazon tag, no disclosure words


class State(unittest.TestCase):
    def test_first_run_then_new_links(self):
        first = build_map([fetch.normalize_row(r) for r in ROWS[:1]])
        state = diff_and_update({"links": {}, "videos": {}}, first, "2026-12-01")
        self.assertTrue(first["first_run"])
        second = build_map([fetch.normalize_row(r) for r in ROWS])
        diff_and_update(state, second, "2026-12-08")
        new_urls = {r["url"] for r in second["resources"] if r["new"]}
        self.assertIn("https://github.com/example-org/vector-notes", new_urls)
        self.assertNotIn("https://github.com/example-org/tiny-search", new_urls)

    def test_broken_state_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertEqual(load_state(path), {"links": {}, "videos": {}})


class Fetch(unittest.TestCase):
    def test_ytdlp_rows_accepted(self):
        row = fetch.normalize_row({"id": "abc", "title": "T", "description": "hi https://a.com", "webpage_url": "https://youtu.be/abc"})
        self.assertEqual(row["text"], "hi https://a.com")
        self.assertEqual(row["url"], "https://youtu.be/abc")

    def _client(self, run):
        actor = SimpleNamespace(call=lambda **kw: run)
        return SimpleNamespace(actor=lambda name: actor, dataset=lambda _id: SimpleNamespace(iterate_items=lambda: iter(ROWS)))

    def test_apify_v2_dict_and_v3_object_runs(self):
        with mock.patch.dict(os.environ, {"NO_PROMO": "1"}):
            for run in ({"defaultDatasetId": "d"}, SimpleNamespace(default_dataset_id="d")):
                rows = fetch.fetch_from_apify(["https://youtube.com/@x"], 5, None, 1.0, client=self._client(run))
                self.assertEqual(len(rows), 3)

    def test_missing_token_message(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(fetch, "_load_dotenv"):
            with self.assertRaises(SystemExit) as ctx:
                fetch.fetch_from_apify(["https://youtube.com/@x"], 5, None, 1.0)
        self.assertIn("--from-file", str(ctx.exception))

    def test_cost_estimate(self):
        self.assertEqual(fetch.estimate_cost(100), 0.3)


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        out, err = StringIO(), StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            out.reconfigure = lambda **kw: None
            code = cli.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_markdown_end_to_end_with_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = str(Path(tmp) / "state.json")
            code, out, _ = self.run_cli("--from-file", str(ROOT / "examples" / "sample-rows.json"), "--state", state, "--chapters")
            self.assertEqual(code, 0)
            for expected in ["# Resource map", "GitHub repos (2)", "Papers (2)", "[likely affiliate]", "TINY20", "Creator chapters", "First run"]:
                self.assertIn(expected, out)
            code, out, _ = self.run_cli("--from-file", str(ROOT / "examples" / "sample-rows.json"), "--state", state)
            self.assertIn("No new links", out)

    def test_csv_and_json_and_only(self):
        _, csv_text, _ = self.run_cli("--from-file", str(ROOT / "examples" / "sample-rows.json"), "--no-state", "--format", "csv", "--only", "github")
        self.assertEqual(len(csv_text.strip().splitlines()), 3)  # header + 2 repos
        _, json_text, _ = self.run_cli("--from-file", str(ROOT / "examples" / "sample-rows.json"), "--no-state", "--format", "json")
        self.assertEqual(len(json.loads(json_text)["videos"]), 3)

    def test_needs_input(self):
        self.assertEqual(self.run_cli()[0], 2)


if __name__ == "__main__":
    unittest.main()
