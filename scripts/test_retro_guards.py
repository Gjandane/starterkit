"""Adversarial cases for the build and review guards.
Covers: scripts/count-words.py scripts/brainstorm-existing.json scripts/check.sh skills/engineering/wayfinder/transfer.py skills/productivity/interview/confirm.py skills/engineering/builder/scripts/isolate.py skills/engineering/builder/scripts/evidence.py skills/engineering/builder/scripts/check_verify.py skills/engineering/builder/scripts/needs.py scripts/check-closed-tickets.py skills/engineering/retro/sessions.py skills/engineering/rundown/handoff.py skills/productivity/brainstorm/scripts/check_walkthrough.py skills/engineering/diagnosing-bugs/PERF.md skills/engineering/prototype/trial.py
"""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENGINEERING = ROOT / "skills/engineering"
VERIFY = ENGINEERING / "builder/scripts/check_verify.py"
REPLY = ROOT / "skills/productivity/brainstorm/scripts/check_walkthrough.py"


class Guards(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.ticket = self.root / ".scratch/test/issues/01-save.md"
        self.ticket.parent.mkdir(parents=True)
        self.input = self.root / "rules.md"
        self.input.write_text("before", encoding="utf-8")

    def call(self, *args, error=None):
        done = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=self.root,
                              text=True, encoding="utf-8", capture_output=True, timeout=20)
        output = done.stdout + done.stderr
        if error:
            self.assertNotEqual(done.returncode, 0, output)
            self.assertIn(error, output)
        else:
            self.assertEqual(done.returncode, 0, output)
        return output

    def test_current_evidence(self):
        tool = VERIFY.with_name("evidence.py")
        raw = self.ticket.parents[1] / "evidence/save.txt"
        raw.parent.mkdir()
        self.ticket.write_text('# 01: Save\n**Status:** resolved\n**Verify:**\n- Resume. Cases: [resume]\n'
                               '  - [resume] "Resume.": "Saved to log" (../evidence/save.txt) [shown]\n'
                               '## Build notes\nDone.\n', encoding="utf-8")
        self.call(tool, "start", self.ticket, "resume", self.input)
        raw.write_text("Saved to log", encoding="utf-8")
        self.call(tool, "record", self.ticket, "resume", raw, "Ref: 2", error="absent")
        raw.write_text("User: Show Ref: 2\nAssistant: not saved", encoding="utf-8")
        self.call(tool, "record", self.ticket, "resume", raw, "Ref: 2", error="absent")
        raw.write_text("Saved to log. Ref: 2", encoding="utf-8")
        self.call(tool, "record", self.ticket, "resume", raw, "Ref: 2")
        self.call(VERIFY, self.ticket)
        self.input.write_text("after", encoding="utf-8")
        self.call(VERIFY, self.ticket, error="stale")
        self.input.write_text("before", encoding="utf-8")
        raw.write_text("Saved to log", encoding="utf-8")
        self.call(VERIFY, self.ticket, error="changed evidence")
        self.call(tool, "start", self.ticket, "resume", self.input)
        self.call(VERIFY, self.ticket, error="unfinished")

    def test_visual_receipt(self):
        tool = VERIFY.with_name("evidence.py")
        self.ticket.write_text("Status: open", encoding="utf-8")
        self.call(tool, "start", self.ticket, "visual", self.input)
        image = self.ticket.parents[1] / "evidence/example.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\n")
        self.call(tool, "record", self.ticket, "visual", image, "visual:the label stays visible")
        runpy.run_path(str(tool))["check"](self.ticket, "visual", [image])

    def test_closure(self):
        gate = runpy.run_path(str(ROOT / "scripts/check-closed-tickets.py"))
        self.assertFalse(gate["has_session"]("**Sessions:** earlier build unrecorded, run-1"))
        for placeholder in ("TODO", "tbd", "self/agent-3344"):
            self.assertFalse(gate["has_session"]("**Sessions:** " + placeholder))
        self.assertFalse(gate["summary"]("## Verification summary\n<!-- not yet -->"))
        self.assertTrue(gate["check_verify"].local_evidence("C:/project/.scratch/demo/evidence/run.txt"))
        self.assertTrue(gate["has_session"]("**Sessions:** run-1, run-2"))

    def test_worktree(self):
        tool = VERIFY.with_name("isolate.py")
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        git("init", "-q")
        self.ticket.write_text("Status: open", encoding="utf-8")
        git("add", ".")
        git("-c", "user.name=Tester", "-c", "user.email=test@example.org", "commit", "-qm", "base")
        self.input.write_text("other builder", encoding="utf-8")
        output = self.call(tool, self.ticket)
        tree = Path(output.splitlines()[0].split(": ", 1)[1])
        self.assertNotEqual(tree, self.root)
        try:
            self.assertEqual((tree / "rules.md").read_text(encoding="utf-8"), "before")
            self.call(tool, self.ticket, error="existing build")
            self.assertIn("Resume: " + str(tree), self.call(tool, self.ticket, "--resume"))
            self.assertEqual(self.input.read_text(encoding="utf-8"), "other builder")
            other = tree / self.ticket.relative_to(self.root)
            other.write_text("Status: done", encoding="utf-8")
            try:
                self.call(ENGINEERING / "rundown/handoff.py", "--check", self.ticket, error="other workspace")
            finally:
                other.write_bytes(self.ticket.read_bytes())
        finally:
            git("worktree", "remove", str(tree))

    def test_nested_handoff(self):
        nested = self.ticket.parents[1] / "handoff/issues/02-next.md"
        nested.parent.mkdir(parents=True)
        helper = ENGINEERING / "rundown/handoff.py"
        nested.write_text("Status: open\n**Blocked by:**\n- 01", encoding="utf-8")
        self.call(helper, "--check", nested, error="multiline")
        nested.write_text("Status: open\n**Prerequisite:** yes\n", encoding="utf-8")
        self.call(helper, "--check", nested, error="Prerequisite")
        nested.write_text("Status: ready-for-agent\n**Prerequisite:** yes\n", encoding="utf-8")
        self.call(helper, "--check", nested)
        nested.write_text("Status: ready-for-agent\n**Prerequisite:** yes\nBlocked by: 01\n", encoding="utf-8")
        self.call(helper, "--check", nested, error="blocker 01")
        nested.write_text("Status: ready-for-agent\n**Prerequisite:** yes\n- **Blocked by:** 01\n", encoding="utf-8")
        self.call(helper, "--check", nested, error="blocker 01")
        nested.write_text("Status: ready-for-agent\n**Prerequisite:** yes\n*Blocked by:* 01\n", encoding="utf-8")
        self.call(helper, "--check", nested, error="blocker 01")
        nested.write_text("Status: ready-for-agent\n**Prerequisite:** proposed\n", encoding="utf-8")
        self.call(helper, "--check", nested, error="approval")
        nested.write_text("Status: open\n", encoding="utf-8")
        self.call(helper, "--check", nested)

    def test_cost_rows(self):
        check = runpy.run_path(str(REPLY))
        ideas = {"1 Keep current": ("", "It may fail."), "2 Keep typing": ("", "It may fail.")}
        for amounts in ([], ["Warning", "Unknown"], ["Warning", "", "Unknown", "Unknown"]):
            missing, _ = check["account_gaps"]([], ideas, {"1 Keep current": ["None"] * 4, "2 Keep typing": amounts})
            self.assertIn("2 Keep typing: incomplete", " ".join(missing))

    def test_public_review(self):
        text = "## Search\n- [picked] Typo-tolerant search: Ref: 2. Review: unanswered; then declined 2026-12-28.\n"
        reply = "**2 Typo-tolerant search**\nI'd list close names."
        ideas = self.root / "ideas.md"
        ideas.write_text(text, encoding="utf-8")
        self.input.write_text(reply, encoding="utf-8")
        self.call(REPLY, ideas, "--reply", self.input, error="Independent review declined")
        self.input.write_text(reply.replace("2 ", "2. "), encoding="utf-8")
        self.call(REPLY, ideas, "--reply", self.input, error="Independent review declined")
        self.input.write_text(reply + " Independent review declined.", encoding="utf-8")
        progress = self.root / "progress.txt"
        progress.write_text("Review's back and recommends the move", encoding="utf-8")
        self.call(REPLY, ideas, "--reply", self.input, "--progress", progress, error="in progress")
        self.call(REPLY, ideas, "--reply", self.input, "--sent", progress, error="differs")
        progress.write_text("Review finished.", encoding="utf-8")
        self.call(REPLY, ideas, "--reply", self.input, "--progress", progress, "--sent", self.input)

    def test_extra_pairs(self):
        check = runpy.run_path(str(REPLY))
        import re
        table = re.match(r"(a)(.*)", "a|3 Link|yes|\n|4 Preview|yes|\n", re.S)
        _, advice = check["wait_rows"]([table], [([], ["3 Link", "4 Preview"])], "3 Link|4 Preview", {})
        self.assertIn("3 Link with 4 Preview", " ".join(advice))

    def test_ownership(self):
        source = self.ticket.with_name("02-source.md")
        source.write_text("- Q2: still open", encoding="utf-8")
        self.ticket.write_text("Transfer from: [source](02-source.md), Q2", encoding="utf-8")
        source.write_text("## Questions\n- Q2: open\n## Comments\n- Q2: [old](01-save.md)", encoding="utf-8")
        self.call(ENGINEERING / "wayfinder/transfer.py", self.ticket, error="unpublished")
        source.write_text("- Q2: [child](01-save.md)", encoding="utf-8")
        self.call(ENGINEERING / "wayfinder/transfer.py", self.ticket)
        confirm = ROOT / "skills/productivity/interview/confirm.py"
        log = source.parents[1] / "interview-log.md"
        log.write_text("Status: open\n\n## Settled decisions\n- D1: [Q2](issues/02-source.md)\n\n"
                       "## Open questions\n- Q4 (interview, confirmation pending): OK?\n", encoding="utf-8")
        self.call(confirm, log, "--prepare")
        source.write_text("new answer", encoding="utf-8")
        self.call(confirm, log, "--confirm", "Q4", error="linked decisions changed")
        self.call(confirm, log, "--prepare")
        self.call(confirm, log, "--confirm", "Q4")
        self.call(confirm, log)
        source.write_text("- Q2: changed", encoding="utf-8")
        self.call(confirm, log, error="linked decisions changed")
        folder = log.parent / "trial-save/feedback"
        folder.mkdir(parents=True)
        ideas = log.parent / "ideas.md"
        ideas.write_text("- [picked] Label: Interview log: [group](interview-log.md). trial-save/v1.html", encoding="utf-8")
        verify = runpy.run_path(str(ENGINEERING / "prototype/trial.py"))["verify_owner"]
        for refs in ({"A": "1 Label"}, {}):
            receipt = dict(ideaRefs=refs, action="feedback", choice=None)
            with self.assertRaisesRegex(ValueError, "owning"):
                verify(folder, self.root / "interview-log.md", [], receipt)
            verify(folder, log, [], receipt)
        ideas.write_text("### group\n- Interview effort: [elsewhere](../other/)\n## Ideas\n"
                         "- [picked] Label: Ref: 1. Interview log: [group](interview-log.md)", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Conflicting Interview effort"):
            verify(folder, log, [], dict(ideaRefs={"A": "1 Label"}, action="feedback", choice=None))

    def test_shared_budget(self):
        page = self.root / "skills/productivity/brainstorm/SKILL.md"
        page.parent.mkdir(parents=True)
        page.write_text("[A](../A.md) [again](../A.md)", encoding="utf-8")
        helper = page.parents[1] / "A.md"
        helper.write_text("one two [more](B.md)", encoding="utf-8")
        helper.with_name("B.md").write_text("three [cycle](A.md)", encoding="utf-8")
        tool = ROOT / "scripts/count-words.py"
        self.assertIn("7 total", self.call(tool, "--brainstorm", page))
        import json
        key, _, _ = next(runpy.run_path(str(tool))["identities"](helper))
        store = self.root / "scripts/brainstorm-existing.json"
        store.parent.mkdir()
        store.write_text(json.dumps({"skills/productivity/A.md": [key]}), encoding="utf-8")
        self.assertIn("4 total", self.call(tool, "--brainstorm", page))
        helper.write_text("changed [more](B.md)", encoding="utf-8")
        self.assertIn("6 total", self.call(tool, "--brainstorm", page))
        page.write_text("[A](../A.md) " + "word " * 4130, encoding="utf-8")
        self.assertIn("new skills/productivity/A.md:1", self.call(tool, "--brainstorm", page))

    def test_limiter(self):
        perf = (ENGINEERING / "diagnosing-bugs/PERF.md").read_text(encoding="utf-8")
        limiter = perf.split("**Limiter**", 1)[1].splitlines()[0].lower()
        for word in ("existing evidence", "unknown", "authorized"):
            self.assertIn(word, limiter)


if __name__ == "__main__":
    unittest.main()
