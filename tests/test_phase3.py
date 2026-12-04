"""Phase 3 checks: channel numbers, with made-up YouTube data. No network."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(KIT / "skills" / "stats" / "scripts"))
import track  # noqa: E402

START = datetime(2030, 3, 1, 12, 0, tzinfo=timezone.utc)
CHANNEL_ID = "UC" + "x" * 22


class FakeYouTube:
    """Two Shorts published on day 0 and day 10, and one long video on day 0."""

    def __init__(self, day):
        self.units, self.day = 0, day

    def get(self, endpoint, **params):
        self.units += 1
        if endpoint == "channels":
            return {"items": [{"statistics": {"viewCount": str(1000 * self.day), "videoCount": "3",
                                              "subscriberCount": str(10 + self.day)},
                               "contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]}
        if endpoint == "playlistItems":
            return {"items": [{"contentDetails": {"videoId": i}} for i in ("first", "later", "long")]}
        items = []
        for video, born, length in (("first", 0, "PT30S"), ("later", 10, "PT45S"), ("long", 0, "PT8M")):
            if video in params["id"].split(",") and born <= self.day:
                items.append({"id": video, "contentDetails": {"duration": length},
                              "snippet": {"publishedAt": (START + timedelta(days=born)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                          "title": f"title of {video}"},
                              "statistics": {"viewCount": str(100 * (self.day - born))}})
        return {"items": items}


class Stats(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config({"channel_url": "https://www.youtube.com/channel/" + CHANNEL_ID})

    def config(self, value):
        (self.root / "studio.json").write_text(json.dumps(value), encoding="utf-8")

    def run_day(self, day, *extra, fetch=True):
        with contextlib.redirect_stdout(io.StringIO()):
            return track.run(["--workspace", str(self.root), *extra],
                             client_factory=(lambda: FakeYouTube(day)) if fetch else None,
                             now=START + timedelta(days=day))

    def test_no_data_before_any_snapshot(self):
        self.assertIn("no data", self.run_day(0, "--report", fetch=False))

    def test_seven_day_views_come_only_from_a_close_snapshot(self):
        for day in (0, 7, 14, 21):                       # day 17, "later" at 7 days old, is missed
            text = self.run_day(day)
        self.assertRegex(text, r"700\s+title of first")
        self.assertRegex(text, r"no data\s+title of later")
        self.assertIn("passed day 7 with no snapshot: 1", text)
        self.assertIn("average 700, median 700 (from 1 videos)", text)
        self.assertIn("too few videos", text)
        self.assertIn("Views 7 days after upload, long videos:", text)
        self.assertIn("last 7 days 1,000.0; the 7 days before 1,000.0", text)
        self.assertIn("Subscribers: 31", text)

    def test_links_slug_and_hook_pattern(self):
        folder = self.root / "videos" / "my-first"
        folder.mkdir(parents=True)
        (folder / "script.md").write_text("---\r\nslug: my-first\r\nhook_pattern: costly mistake\r\n"
                                          "video_id: first\r\n---\r\n", encoding="utf-8")
        self.run_day(0)
        text = self.run_day(7)
        self.assertRegex(text, r"700\s+my-first")
        self.assertIn("shorts, costly mistake: 700 (from 1)", text)

    def test_old_snapshot_is_flagged(self):
        self.run_day(0)
        self.assertIn("WARNING", self.run_day(5, "--report", fetch=False))

    def test_channel_names(self):
        self.assertEqual(track.channel_query({"channel_id": CHANNEL_ID}), {"id": CHANNEL_ID})
        self.assertEqual(track.channel_query({"channel_url": "https://youtube.com/@SomeName/videos"}),
                         {"forHandle": "@SomeName"})
        self.assertEqual(track.channel_query({"channel_url": "@SomeName"}), {"forHandle": "@SomeName"})
        for bad in ({}, {"channel_url": "https://example.com/me"}):
            with self.assertRaisesRegex(track.StatsError, "channel_url"):
                track.channel_query(bad)


if __name__ == "__main__":
    unittest.main()
