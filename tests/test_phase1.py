"""Phase 1 checks, and checks on the whole kit. No network, no API key: YouTube is replaced by made-up data.

Run from the kit folder:  python -m unittest discover -s tests -v
"""
import contextlib
import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
SKILLS = KIT / "skills"
INIT = SKILLS / "start" / "scripts" / "init_workspace.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILLS / "research" / "scripts"))
import research  # noqa: E402

NOW = datetime(2030, 3, 15, 12, 0, tzinfo=timezone.utc)
ANSWERS = {
    "channel_name": "Test Brew | Lab", "niche": "brewing better coffee at home", "audience": "new home brewers",
    "formats": ["shorts"], "hours_per_week": 4, "uploads_per_week": 3, "goals": ["average views per video"],
    "research_queries": ["pour over mistakes", "cheap coffee grinder"],
}


def video(video_id, channel, views, days_old, length="PT40S", title="made-up title"):
    published = (NOW - timedelta(days=days_old)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": video_id, "snippet": {"publishedAt": published, "channelId": channel,
                                        "channelTitle": f"channel {channel}", "title": title},
            "contentDetails": {"duration": length}, "statistics": {"viewCount": str(views)}}


class FakeYouTube:
    """Channel A has one video at 50x its usual. Channel B has too little history."""

    def __init__(self):
        self.search_calls = self.units = 0
        self.videos = {"hit": video("hit", "A", 500_000, 5, title="=BAD [click](http://x) | title\nline two"),
                       "new": video("new", "B", 90_000, 3),
                       "toolong": video("toolong", "A", 900_000, 5, length="PT9M")}
        for n in range(8):
            self.videos[f"a{n}"] = video(f"a{n}", "A", 10_000, 40 + n)

    def get(self, endpoint, **params):
        if endpoint == "search":
            self.search_calls += 1
            return {"items": [{"id": {"videoId": i}} for i in ("hit", "new", "toolong")]}
        self.units += 1
        if endpoint == "videos":
            return {"items": [self.videos[i] for i in params["id"].split(",") if i in self.videos]}
        if endpoint == "channels":
            return {"items": [{"id": c, "statistics": {"subscriberCount": "100"},
                               "contentDetails": {"relatedPlaylists": {"uploads": f"up-{c}"}}}
                              for c in params["id"].split(",")]}
        channel = params["playlistId"][3:]
        return {"items": [{"contentDetails": {"videoId": i}} for i, v in self.videos.items()
                          if v["snippet"]["channelId"] == channel]}


def quietly(*args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        result = research.run(*args, **kwargs)
    return result, out.getvalue()


class Workspace(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.root = base / "my channel"
        self.answers = base / "answers.json"
        self.answers.write_text(json.dumps(ANSWERS), encoding="utf-8")

    def init(self):
        return subprocess.run([sys.executable, "-B", str(INIT), "--answers", str(self.answers),
                               "--workspace", str(self.root)], capture_output=True, text=True)


class Start(Workspace):
    def test_creates_workspace_from_nothing(self):
        done = self.init()
        self.assertEqual(done.returncode, 0, done.stderr)
        for name in ("studio.json", "CHANNEL.md", "decisions.md", "CLAUDE.md", ".gitignore", ".env.example",
                     "research", "ideas", "stats", "reports", "videos"):
            self.assertTrue((self.root / name).exists(), name)
        self.assertFalse((self.root / ".env").exists())
        rules = (self.root / "CHANNEL.md").read_text(encoding="utf-8")
        self.assertIn("brewing better coffee at home", rules)
        self.assertIn("Test Brew / Lab", rules)                 # a | cannot break the table
        self.assertIn("| Budget per month | undecided |", rules)
        self.assertNotRegex(rules, r"\{[a-z_]+\}")

    def test_never_overwrites(self):
        self.init()
        (self.root / "CHANNEL.md").write_text("my own edits", encoding="utf-8")
        done = self.init()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((self.root / "CHANNEL.md").read_text(encoding="utf-8"), "my own edits")
        self.assertIn("left unchanged", done.stdout)

    def test_rejects_bad_format(self):
        self.answers.write_text(json.dumps({"formats": ["podcast"]}), encoding="utf-8")
        done = self.init()
        self.assertNotEqual(done.returncode, 0)
        self.assertFalse(self.root.exists())


class Research(Workspace):
    def setUp(self):
        super().setUp()
        self.init()
        self.args = ["--workspace", str(self.root)]

    def run_fake(self):
        return quietly(self.args, client_factory=FakeYouTube, now=NOW)

    def test_plan_needs_no_key_and_writes_nothing(self):
        result, printed = quietly(self.args + ["--plan"], now=NOW)
        self.assertIsNone(result)
        self.assertIn("2 search calls", printed)
        self.assertEqual(list((self.root / "research").iterdir()), [])

    def test_finds_the_standout(self):
        (out, cards), _ = self.run_fake()
        with out.open(encoding="utf-8-sig", newline="") as handle:
            rows = {r["video_id"]: r for r in csv.DictReader(handle)}
        self.assertEqual(set(rows), {"hit", "new"})              # the 9-minute video is not a Short
        self.assertEqual(rows["hit"]["standout"], "yes")
        self.assertEqual(rows["hit"]["times_usual"], "50.0")
        self.assertEqual(rows["new"]["channel_usual_views"], "no data")
        self.assertEqual(rows["new"]["standout"], "no")
        page = cards.read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^## Card", page, re.M)), 1)
        self.assertNotIn("[click]", page)
        self.assertNotIn("\nline two", page)
        self.assertTrue(rows["hit"]["title"].startswith("'="))   # no spreadsheet formulas

    def test_second_run_keeps_the_first_and_counts_quota(self):
        (first, _), _ = self.run_fake()
        (second, _), _ = self.run_fake()
        self.assertNotEqual(first, second)
        ledger = json.loads((self.root / "research" / "quota_log.json").read_text(encoding="utf-8"))
        self.assertEqual(sum(day["search_calls"] for day in ledger.values()), 4)

    def test_daily_ceiling(self):
        config = json.loads((self.root / "studio.json").read_text(encoding="utf-8"))
        config["research"]["max_searches_per_day"] = 3
        (self.root / "studio.json").write_text(json.dumps(config), encoding="utf-8")
        self.run_fake()
        with self.assertRaisesRegex(research.ResearchError, "ceiling"):
            self.run_fake()

    def test_missing_key_message(self):
        saved = os.environ.pop("YOUTUBE_API_KEY", None)
        try:
            with self.assertRaisesRegex(research.ResearchError, "no key"):
                quietly(self.args, now=NOW)
        finally:
            if saved is not None:
                os.environ["YOUTUBE_API_KEY"] = saved

    def test_works_with_only_this_skill(self):
        alone = Path(self.temp.name) / "alone"
        alone.mkdir()
        (out, _), _ = quietly(["--workspace", str(alone), "--query", "x"], client_factory=FakeYouTube, now=NOW)
        self.assertTrue(out.is_file())

    def test_outside_a_workspace(self):
        with self.assertRaisesRegex(research.ResearchError, "studio.json"):
            quietly(["--workspace", self.temp.name], now=NOW)


class Kit(unittest.TestCase):
    def test_manifests_parse(self):
        for name in ("plugin.json", "marketplace.json"):
            json.loads((KIT / ".claude-plugin" / name).read_text(encoding="utf-8"))

    def test_each_skill_has_matching_name_and_description(self):
        folders = sorted(p for p in SKILLS.iterdir() if p.is_dir())
        self.assertEqual([p.name for p in folders],
                         ["channel-setup", "check", "community", "content-plan", "daily", "hook", "niche",
                          "packaging", "publish-pack", "repurpose", "research", "review", "script", "start",
                          "stats", "storyboard"])
        for folder in folders:
            page = (folder / "SKILL.md").read_text(encoding="utf-8")
            head = re.match(r"---\n(.*?)\n---\n", page, re.S)
            self.assertTrue(head, folder.name)
            self.assertIn(f"name: {folder.name}\n", head.group(1) + "\n")
            self.assertIn("description: ", head.group(1))
            for script in re.findall(r"<this skill's folder>/(scripts/\w+\.py)", page):
                self.assertTrue((folder / script).is_file(), f"{folder.name}: {script}")

    def test_nothing_private_in_the_kit(self):
        """Looks for things that look like keys, account IDs, private links or email addresses.

        To also check your own names, put one word or phrase a line in a file OUTSIDE the kit and set
        KIT_PRIVATE_TERMS to its path. Never write those words into the kit itself.
        """
        patterns = [r"AIza[0-9A-Za-z_-]{20}", r"(?<![\w-])UC[0-9A-Za-z_-]{22}(?![\w-])", r"collection:/{2}",
                    r"notion\.(com|so)/", r"[\w.+-]+@[\w-]+\.(com|net|org)(?!\w)", r"[A-Z]:[\\/]Users[\\/]"]
        own = os.environ.get("KIT_PRIVATE_TERMS")
        if own:
            patterns += [re.escape(line.strip()) for line in Path(own).read_text(encoding="utf-8").splitlines()
                         if line.strip()]
        banned = re.compile("|".join(patterns), re.I)
        skip = {".git", "__pycache__"}
        for path in KIT.rglob("*"):
            if path.is_file() and not skip & set(path.parts):
                found = banned.search(path.read_text(encoding="utf-8", errors="replace"))
                self.assertIsNone(found, f"{path.relative_to(KIT)}: {found and found.group(0)}")

if __name__ == "__main__":
    unittest.main()
