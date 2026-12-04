"""Phase 2 checks: the production-pack checker, on made-up videos. No network."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(KIT / "skills" / "check" / "scripts"))
import check_pack  # noqa: E402

SCRIPT = """---
slug: grind
format: shorts
hook_emotion: curiosity
hook_pattern: costly mistake
---

## Hook
[picture: grinder running] [text: TOO FINE?]
Your coffee tastes bitter for one small reason.

## Body
The grind is too fine, so water pulls out too much. Turn the dial two steps coarser.
Brew again with the same amount of coffee and water. Taste it next to the old cup.
Change only one thing each time, or you learn nothing from the cup.

## Payoff
Same beans, softer cup. Your grinder was the problem.

## Claims
| Claim | Source | Checked on |
|---|---|---|
| Finer grinds extract faster | test source | 2030-01-01 |
"""

PUBLISH = """TITLE
Why your coffee tastes bitter

DESCRIPTION
One grinder change to try.

TAGS
coffee, grinder

HASHTAGS
#coffee #brewing
"""


class Pack(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.write("grind", SCRIPT, PUBLISH)

    def write(self, slug, script, publish):
        folder = self.root / "videos" / slug
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "script.md").write_text(script, encoding="utf-8")
        (folder / "publish.txt").write_text(publish, encoding="utf-8")
        (folder / "shotlist.md").write_text("shots", encoding="utf-8")

    def failures(self, script=SCRIPT, publish=PUBLISH):
        self.write("grind", script, publish)
        return [m for level, m in check_pack.check(self.root, "grind") if level == "FAIL"]

    def assert_fails(self, word, **kwargs):
        found = self.failures(**kwargs)
        self.assertTrue(any(word in m for m in found), f"{word!r} not in {found}")

    def test_good_pack_passes_and_writes_report(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = check_pack.run(["grind", "--workspace", str(self.root)])
        self.assertEqual(code, 0)
        page = (self.root / "videos" / "grind" / "checks.md").read_text(encoding="utf-8")
        self.assertIn("**Passed**", page)
        self.assertIn("Not checked by this script", page)

    def test_windows_line_endings(self):
        self.assertEqual(self.failures(SCRIPT.replace("\n", "\r\n")), [])

    def test_hook_rules(self):
        self.assert_fails("greeting", script=SCRIPT.replace("Your coffee tastes", "Hey friends, your coffee tastes"))
        long = "Your coffee tastes bitter every single morning because of one very small reason here."
        self.assert_fails("12 words", script=SCRIPT.replace("Your coffee tastes bitter for one small reason.", long))
        self.assert_fails("12 words", script=SCRIPT.replace("Your coffee tastes bitter for one small reason.", "Stop. " + long))
        self.assert_fails("hook_emotion", script=SCRIPT.replace("curiosity", "joy"))

    def test_claims(self):
        self.assert_fails("source", script=SCRIPT.replace("| test source |", "|  |"))
        self.assert_fails("Claims section", script=SCRIPT.split("## Claims")[0])
        self.assertEqual(self.failures(SCRIPT.split("## Claims")[0] + "## Claims\nNo factual claims.\n"), [])
        self.write("grind", SCRIPT.replace("test source", "not verified"), PUBLISH)
        self.assertTrue(any(level == "warn" and "not verified" in m
                            for level, m in check_pack.check(self.root, "grind")))

    def test_publish_limits(self):
        self.assert_fails("title length", publish=PUBLISH.replace("Why your coffee tastes bitter", "x" * 101))
        self.assert_fails("< or >", publish=PUBLISH.replace("One grinder", "One <b> grinder"))
        self.assert_fails("unfinished", publish=PUBLISH.replace("One grinder", "TODO grinder"))

    def test_chapters(self):
        long = SCRIPT.replace("format: shorts", "format: long")
        good = PUBLISH + "\nCHAPTERS\n0:00 Start\n0:45 Grind\n1:02:10 Taste\n"
        self.assertEqual(self.failures(long, good), [])
        self.assert_fails("chapters", script=long, publish=PUBLISH + "\nCHAPTERS\n0:00 A\n0:05 B\n0:50 C\n")

    def test_notices_a_near_copy(self):
        self.write("older", SCRIPT, PUBLISH)
        results = check_pack.check(self.root, "grind")
        self.assertTrue(any(level == "warn" and "repeats 'older'" in m for level, m in results))
        self.assertTrue(any(level == "FAIL" and "same as 'older'" in m for level, m in results))

    def test_bad_slug_and_missing_script(self):
        for slug in ("../grind", "nothing"):
            with self.assertRaises(check_pack.CheckError):
                check_pack.check(self.root, slug)


if __name__ == "__main__":
    unittest.main()
