"""Each script skill copied out on its own, and one walk from an empty folder. No network."""
import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(TESTS))
import test_phase1  # noqa: E402
import test_phase2  # noqa: E402
import test_phase3  # noqa: E402


def load(path):
    spec = importlib.util.spec_from_file_location(f"copied_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def quiet(function, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args, **kwargs)


class Walkthrough(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def copy_alone(self, skill):
        """The skill folder by itself, with no sibling skills beside it."""
        target = self.base / f"only-{skill}" / skill
        shutil.copytree(KIT / "skills" / skill, target)
        return target

    def script(self, folder, *args):
        return subprocess.run([sys.executable, "-I", "-B", str(folder), *map(str, args)], capture_output=True,
                              text=True, cwd=self.base)

    def test_each_script_skill_starts_on_its_own(self):
        for skill, name in (("start", "init_workspace"), ("research", "research"), ("check", "check_pack"),
                            ("stats", "track")):
            done = self.script(self.copy_alone(skill) / "scripts" / f"{name}.py", "--help")
            self.assertEqual(done.returncode, 0, f"{skill}: {done.stderr}")

    def test_empty_folder_to_stats(self):
        channel = self.base / "balcony herbs"
        answers = self.base / "answers.json"
        answers.write_text(json.dumps({"channel_name": "Balcony Greens", "niche": "herbs on a balcony",
                                       "research_queries": ["balcony herbs"]}), encoding="utf-8")
        done = self.script(self.copy_alone("start") / "scripts" / "init_workspace.py",
                           "--answers", answers, "--workspace", channel)
        self.assertEqual(done.returncode, 0, done.stderr)

        research = load(self.copy_alone("research") / "scripts" / "research.py")
        out, cards = quiet(research.run, ["--workspace", str(channel)], client_factory=test_phase1.FakeYouTube,
                           now=test_phase1.NOW)
        self.assertTrue(out.is_file() and cards.is_file())

        video = channel / "videos" / "grind"                    # stands in for what the writing skills save
        video.mkdir()
        script = test_phase2.SCRIPT.replace("slug: grind", "slug: grind\nvideo_id: first")
        (video / "script.md").write_text(script, encoding="utf-8")
        (video / "publish.txt").write_text(test_phase2.PUBLISH, encoding="utf-8")
        done = self.script(self.copy_alone("check") / "scripts" / "check_pack.py", "grind", "--workspace", channel)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

        config = json.loads((channel / "studio.json").read_text(encoding="utf-8"))
        config["channel_url"] = "@BalconyGreens"
        (channel / "studio.json").write_text(json.dumps(config), encoding="utf-8")
        track = load(self.copy_alone("stats") / "scripts" / "track.py")
        for day in (0, 7):
            text = quiet(track.run, ["--workspace", str(channel)],
                         client_factory=lambda: test_phase3.FakeYouTube(day),
                         now=test_phase3.START + timedelta(days=day))
        self.assertRegex(text, r"700\s+grind")


if __name__ == "__main__":
    unittest.main()
