"""Regression tests for decision handoffs.
Covers: skills/engineering/wayfinder/check_links.py skills/engineering/wayfinder/SKILL.md skills/productivity/interview/SKILL.md skills/productivity/interview/INTERVIEW-LOG.md skills/engineering/rundown/SKILL.md skills/engineering/rundown/REBUILD.md skills/engineering/rundown/continuations.py skills/engineering/ship/SKILL.md
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILLS = Path(__file__).resolve().parents[1] / "skills"
LINKS = SKILLS / "engineering/wayfinder/check_links.py"
RUNDOWN = SKILLS / "engineering/rundown"
CONTINUATIONS = RUNDOWN / "continuations.py"
# Hook variables must never redirect the fixture's Git commands to the user's index.
ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


class Planning(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def check(self, script, *args, error=None):
        result = subprocess.run([sys.executable, "-I", str(script), *args],
                                cwd=self.root, capture_output=True, text=True, env=ENV)
        message = result.stdout + result.stderr
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, message)
        else:
            self.assertEqual(result.returncode, 0, message)
        return message

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, env=ENV)

    def test_partial_then_final_shipment(self):
        git = self.git
        git("init", "-q")
        scratch = Path("nested project/.scratch")
        first, second, last, other = [scratch / name for name in ("base", "z", "a", "other")]
        for rank, folder in enumerate((first, second, last, other), 1):
            (self.root / folder).mkdir(parents=True)
            plan = "another" if folder == other else "export"
            (self.root / folder / "interview-log.md").write_text(
                f"Status: open\nPlan: {plan} {rank} Build {rank}\n\n## Concern\n"
                f"Folder: .scratch/{folder.name}/\n\n## Open questions\n- Q1 (interview): Which format?\n",
                encoding="utf-8")
        (self.root / first / "map.md").write_text("## Not yet specified\nNone.\n", encoding="utf-8")
        (self.root / first / "evidence.md").write_text("Results", encoding="utf-8")
        logs = [p / "interview-log.md" for p in (second, last)]
        git("add", ".")
        self.assertEqual(self.check(CONTINUATIONS, first).splitlines(),
                         [f"Build 2: interview-with-docs {logs[0].as_posix()}",
                          f"Build 3: interview-with-docs {logs[1].as_posix()}"])
        # A valid link today would break as soon as the prerequisite ships.
        with (self.root / logs[0]).open("a", encoding="utf-8") as log:
            log.write("[results](../base/evidence.md)\n")
        git("add", "--", logs[0])
        self.check(LINKS, *logs)
        self.check(LINKS, "--without", first, *logs, error="evidence.md")
        (self.root / second / "evidence.md").write_text("Results", encoding="utf-8")
        log = self.root / logs[0]
        log.write_text(log.read_text(encoding="utf-8").replace("../base/", "./"), encoding="utf-8")
        git("add", "--", second)
        self.check(LINKS, "--without", first, *logs)
        git("rm", "-rf", "--", first)
        self.check(LINKS, *logs)
        self.assertEqual(self.check(CONTINUATIONS, second).strip(),
                         f"Build 3: interview-with-docs {logs[1].as_posix()}")
        git("rm", "-rf", "--", second)
        self.assertEqual(self.check(CONTINUATIONS, last), "")
        git("rm", "-rf", "--", last)
        self.assertEqual(list((self.root / scratch).iterdir()), [self.root / other])

    def test_discovery_map_and_finished_interviews(self):
        current = self.root / "first"
        current.mkdir()
        ideas = current / "ideas.md"
        ideas.write_text("## Picked\nPending trial: demo\n", encoding="utf-8")
        self.assertEqual(self.check(CONTINUATIONS, "first"), "")
        for index, name in enumerate(("first", "second"), 1):
            folder = self.root / name
            folder.mkdir(exist_ok=True)
            (folder / "interview-log.md").write_text(
                f"Status: done\nFinal confirmation: Q3\nPlan: export {index} {name}\n", encoding="utf-8")
        self.assertEqual(self.check(CONTINUATIONS, "first").strip(), "second: rundown second")
        self.assertIn("Pending trial: demo", ideas.read_text(encoding="utf-8"))

    def test_continuations_reach_the_user_before_cleanup(self):
        rebuild = (RUNDOWN / "REBUILD.md").read_text(encoding="utf-8")
        ship = (SKILLS / "engineering/ship/SKILL.md").read_text(encoding="utf-8")
        for path in (rebuild, ship):
            self.assertIn("continuations.py <effort path>", path)
        self.assertIn("Other builds", rebuild.split("### 5. Print")[1])
        self.assertLess(ship.index("continuations.py"), ship.index("### 4. Show"))
        self.assertLess(ship.index("check_links.py --without"), ship.index("remove the whole folder"))


if __name__ == "__main__":
    unittest.main()
