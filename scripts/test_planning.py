"""Regression tests for decision handoffs.
Covers: skills/engineering/wayfinder/check_links.py skills/engineering/wayfinder/SKILL.md skills/productivity/interview/confirm.py skills/productivity/interview/SKILL.md skills/productivity/interview/INTERVIEW-LOG.md skills/engineering/rundown/SKILL.md skills/engineering/rundown/REBUILD.md skills/engineering/rundown/continuations.py skills/engineering/ship/SKILL.md
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILLS = Path(__file__).resolve().parents[1] / "skills"
LINKS = SKILLS / "engineering/wayfinder/check_links.py"
CONFIRM = SKILLS / "productivity/interview/confirm.py"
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

    def test_evidence_must_be_in_git_index(self):
        git = self.git
        git("init", "-q")
        self.root = self.root / "nested project"
        self.root.mkdir()
        ticket = Path("issues/01-plan.md")
        (self.root / "issues").mkdir()
        brief = self.root / "audit brief.md"
        brief.write_text("# Results\n", encoding="utf-8")
        (self.root / ticket).write_text(
            "Seed: [results](../audit%20brief.md#results)\n"
            "[also](<../audit brief.md>) [web](https://example.org) [here](#answer)\n"
            "`[example](missing)`\n```md\n[example](missing)\n```\n", encoding="utf-8")
        git("add", "--", ticket)
        (self.root / ticket).write_text("Unstaged replacement", encoding="utf-8")
        self.check(LINKS, ticket, error="01-plan.md:1")
        git("add", "--", brief.name)
        self.check(LINKS, ticket)
        git("rm", "--cached", "--", brief.name)
        self.check(LINKS, ticket, error="audit brief.md")
        self.check(LINKS, "missing.md", error="missing.md")
        (self.root / ticket).write_text("[local](file:///tmp/brief.md)", encoding="utf-8")
        git("add", "--", ticket)
        self.check(LINKS, ticket, error="file:///tmp/brief.md")

    def test_confirmation_is_a_separate_round(self):
        log = self.root / "interview-log.md"
        log.write_text("Status: done\n\n## Open questions\nNone.\n", encoding="utf-8")
        self.check(CONFIRM, log, error="Final confirmation")
        pending = ("Status: open\n\n## Open questions\n"
                   "- Q11 (interview, confirmation pending): Agreed?\n\n## Parked\nLater.\n")
        for invalid in [pending.replace("confirmation pending", "pending"),
                        pending.replace("Q11", "Q10"),
                        pending.replace("## Parked", "- Q12 (interview): Another?\n## Parked")]:
            log.write_text(invalid, encoding="utf-8")
            self.check(CONFIRM, log, "--confirm", "Q11", error="Q11")
            self.assertEqual(log.read_text(encoding="utf-8"), invalid)
        log.write_text(pending, encoding="utf-8")
        self.check(CONFIRM, log, "--confirm", "Q11")
        self.check(CONFIRM, log)
        done = log.read_text(encoding="utf-8")
        self.assertIn("Status: done\nFinal confirmation: Q11", done)
        self.assertIn("## Open questions\nNone.\n\n## Parked\nLater.", done)
        self.check(CONFIRM, log, "--confirm", "Q11", error="open")
        log.write_text(done.replace("None.", "- Q12 (interview): Another?"), encoding="utf-8")
        self.check(CONFIRM, log, error="Open questions")

    def test_rebuild_is_behind_the_guard(self):
        entry = (RUNDOWN / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("](REBUILD.md)", entry)
        self.assertLess(entry.index("failed guard"), entry.index("](REBUILD.md)"))
        rebuild = (RUNDOWN / "REBUILD.md").read_text(encoding="utf-8")
        for step in ("### 2. Read", "### 3. Resolve", "### 4. Write", "### 5. Print"):
            self.assertNotIn(step, entry)
            self.assertIn(step, rebuild)


if __name__ == "__main__":
    unittest.main()
