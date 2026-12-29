"""Regression tests for decision handoffs.
Covers: skills/engineering/wayfinder/check_links.py skills/engineering/wayfinder/SKILL.md skills/productivity/interview/confirm.py skills/productivity/interview/SKILL.md skills/productivity/interview/INTERVIEW-LOG.md skills/engineering/rundown/SKILL.md skills/engineering/rundown/REBUILD.md skills/engineering/rundown/handoff.py skills/engineering/builder/scripts/needs.py skills/engineering/rundown/continuations.py skills/engineering/ship/SKILL.md skills/engineering/ship/scripts/find_ideas.py scripts/fixtures/ship-ideas/ skills/productivity/brainstorm/PRE-SPEC-PASS.md skills/productivity/brainstorm/FEATURE-GROUPS.md skills/engineering/guide/SKILL.md
"""
import os
import shutil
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
IDEAS = SKILLS / "engineering/ship/scripts/find_ideas.py"
IDEAS_CASES = Path(__file__).resolve().parent / "fixtures/ship-ideas"
# Hook variables must never redirect the fixture's Git commands to the user's index.
ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


class Planning(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_handoff_checks_workspace_and_open_blockers(self):
        helper = RUNDOWN / "handoff.py"
        ticket = self.root / ".scratch/demo/issues/03-save.md"
        ticket.parent.mkdir(parents=True)
        ticket.write_text("**Status:** open\n**Blocked by:** 02, .scratch/other/issues/01-ready.md\n", encoding="utf-8")
        rundown = ticket.parents[1] / "rundown.md"
        rundown.write_text(f"Workspace: {self.root / 'other'}\n", encoding="utf-8")
        self.check(helper, "--check", ticket, error="wrong Workspace")
        rundown.write_text(f"Workspace: {self.root}\n", encoding="utf-8")
        ticket.with_name("02-build.md").write_text("Status: done", encoding="utf-8")
        upstream = self.root / ".scratch/other/issues/01-ready.md"
        upstream.parent.mkdir(parents=True)
        upstream.write_text("**Status:** ready-for-agent", encoding="utf-8")
        self.check(helper, "--check", ticket, error="open or unreadable blocker")
        upstream.write_text("**Status:** resolved", encoding="utf-8")
        self.check(helper, "--check", ticket)

    def test_single_ticket_handoff(self):
        helper = RUNDOWN / "handoff.py"
        ticket = Path(".scratch/demo/issues/03-save.md")
        path = self.root / ticket
        path.parent.mkdir(parents=True)
        path.write_text("# 03: Save\n**Status:** ready-for-agent\n", encoding="utf-8")
        rundown = path.parents[1] / "rundown.md"
        for harness, prefix in [("Codex", "$"), ("Claude Code", "/")]:
            command = (prefix + "starterkit:builder " + ticket.as_posix() +
                       " Finish every requirement in the ticket, then tick every checkbox in the ticket."
                       " You can use subagents to finish the ticket.")
            template = (f"# Rundown: demo\nHarness: {harness}.\nSource: .scratch/demo/issues/\n"
                        "- [ ] **03 Save**.\n  ```\n  {}\n  ```\n")
            rundown.write_text(template.format("Implement issue 03"), encoding="utf-8")
            self.check(helper, ticket, error="refresh")
            rundown.write_text(template.format(command), encoding="utf-8")
            self.assertEqual(self.check(helper, ticket).strip(), command)
        path.write_text("# 03: Save\n**Status:** resolved\n", encoding="utf-8")
        self.check(helper, ticket, error="closed")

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
        done = subprocess.run(["git", *args], cwd=self.root, capture_output=True, env=ENV)
        self.assertEqual(done.returncode, 0, f"git {args}: " + done.stderr.decode("utf-8", "replace"))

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

    def test_interview_saves_verdict_in_both_records(self):
        log = (CONFIRM.parent / "INTERVIEW-LOG.md").read_text(encoding="utf-8")
        verdict = log.split("**Pending verdict.**")[1].split("\n\n")[0]
        self.assertIn("Facts found", verdict)
        self.assertIn("FEATURE-GROUPS.md#trials", verdict)
        self.assertIn("Trial: run", verdict)
        self.assertIn("Pending trial:", verdict)
        rebuild = (RUNDOWN / "REBUILD.md").read_text(encoding="utf-8")
        first = rebuild.split("1. Brainstorm,")[1].split("\n")[0]
        self.assertIn("Pending trial:", first)
        self.assertIn("no Interview log", first)

    def test_audit_command_carries_the_choice(self):
        for skill in ("engineering/guide", "productivity/interview"):
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("/starterkit:brainstorm <log path> --audit`", text)
            self.assertIn("/starterkit:brainstorm <log path> <need>`", text)
        routing = (SKILLS / "productivity/brainstorm/PRE-SPEC-PASS.md").read_text(encoding="utf-8")
        self.assertIn("--audit", routing.split("**Audit**")[1].split("\n")[0])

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

    def refuses_confirmation(self, text):
        log = self.root / "interview-log.md"
        log.write_text(text, encoding="utf-8")
        self.check(CONFIRM, log, "--confirm", "Q11", error="Q11")
        self.assertEqual(log.read_text(encoding="utf-8"), text)

    def test_confirm_refuses_an_open_question_beside_the_confirmation(self):
        confirmation = "- Q11 (interview, confirmation pending): Agreed?\n"
        other = "- Q7 (interview, pending): Which format? a) CSV. b) PDF. Recommended: a, it opens anywhere.\n"
        for questions in (confirmation + other, other + confirmation):
            self.refuses_confirmation(f"Status: open\nPace: 3\n\n## Open questions\n{questions}")

    def test_confirm_refuses_after_a_correction_cleared_the_confirmation(self):
        reopened = "- Q12 (interview, pending): Which format, now that PDF is out?\n"
        for questions in (reopened, "None.\n"):
            self.refuses_confirmation(f"Status: open\n\n## Open questions\n{questions}")

    def test_confirm_closes_a_log_with_a_saved_pace(self):
        log = self.root / "interview-log.md"
        for pace in ("Pace: 3", "Pace: all ready"):
            log.write_text(f"Status: open\n{pace}\nPlan: export 1 Rows\n\n## Open questions\n"
                           "- Q11 (interview, confirmation pending): Agreed?\n", encoding="utf-8")
            self.check(CONFIRM, log, "--confirm", "Q11")
            self.check(CONFIRM, log)
            self.assertEqual(log.read_text(encoding="utf-8"),
                             f"Status: done\nFinal confirmation: Q11\n{pace}\nPlan: export 1 Rows\n\n"
                             "## Open questions\nNone.\n")

    def test_later_builds_are_the_same_with_a_saved_pace(self):
        expected = ["Filter rows: interview-with-docs z/interview-log.md", "Share a link: rundown a"]
        builds = (("base", "open", "1 Export rows"), ("z", "open", "2 Filter rows"),
                  ("a", "waiting", "3 Share a link"))
        for header in ("{plan}", "Pace: 3\n{plan}", "{plan}\nPace: all ready"):
            for name, status, build in builds:
                (self.root / name).mkdir(exist_ok=True)
                lines = header.format(plan=f"Plan: export {build}")
                (self.root / name / "interview-log.md").write_text(
                    f"Status: {status}\n{lines}\n\n## Concern\nRows.\n", encoding="utf-8")
            with self.subTest(header=header):
                self.assertEqual(self.check(CONTINUATIONS, "base").splitlines(), expected)

    def test_rebuild_is_behind_the_guard(self):
        entry = (RUNDOWN / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("](REBUILD.md)", entry)
        self.assertLess(entry.index("failed guard"), entry.index("](REBUILD.md)"))
        rebuild = (RUNDOWN / "REBUILD.md").read_text(encoding="utf-8")
        for step in ("### 2. Read", "### 3. Resolve", "### 4. Write", "### 5. Print"):
            self.assertNotIn(step, entry)
            self.assertIn(step, rebuild)

    def ideas_case(self, name):
        shutil.copytree(IDEAS_CASES / name, self.root, dirs_exist_ok=True)

    def test_ship_one_ideas_file(self):
        self.ideas_case("one-file")
        self.assertEqual(self.check(IDEAS, ".scratch/door").splitlines(), [
            "Shared file: .scratch/door/ideas.md",
            "Shipping group: Seat a party",
            "Shared file stays: yes",
            "Remaining group: Reconcile attendance",
            "Ungrouped pick: Show the wait: guests see how long a table takes. Trial: skipped",
            "Pending trial: [Text the late pair](#door): do guests answer a text at the door? "
            "[demo](./prototype-text.html)",
            "  Linked file to keep: .scratch/door/prototype-text.html",
            "Unexplored idea: Text the late pair: tell them where to go. Trial: pending. "
            "Prototype: [demo](./prototype-text.html)",
            "  Linked file to keep: .scratch/door/prototype-text.html"])

    def test_ship_no_ideas_file(self):
        (self.root / ".scratch/door").mkdir(parents=True)
        self.assertEqual(self.check(IDEAS, ".scratch/door").strip(), "Shared file: none")

    def test_ship_shared_file_with_local_note(self):
        self.ideas_case("shared-and-local")
        self.assertEqual(self.check(IDEAS, ".scratch/attendance").splitlines(), [
            "Shared file: .scratch/door/ideas.md",
            "Shipping group: Reconcile attendance",
            "Shared file stays: yes",
            "Remaining group: Seat a party",
            "Unexplored idea: Late arrivals chart: see which hours slip.",
            "Local file: .scratch/attendance/ideas.md",
            "Local file stays: no",
            "Parked idea: Compare weekends: show two weekends side by side, "
            "as in [the sketch](./weekend-sketch.md).",
            "  Linked file to keep: .scratch/attendance/weekend-sketch.md"])

    def test_ship_open_research_keeps_the_file(self):
        self.ideas_case("open-research")
        idea = ("Text the late pair: tell them where to go. "
                "Research: open [What does a text cost?](../text-cost/issues/01-text-cost.md)")
        self.assertEqual(self.check(IDEAS, ".scratch/door").splitlines()[1:], [
            "Shipping group: Seat a party", "Shared file stays: yes",
            f"Open research: {idea}", f"Unexplored idea: {idea}"])
        ideas = self.root / ".scratch/door/ideas.md"
        ideas.write_text(ideas.read_text(encoding="utf-8").replace("Research: open", "Research: done"),
                         encoding="utf-8")
        self.assertIn("Shared file stays: no", self.check(IDEAS, ".scratch/door"))

    def test_ship_only_raw_ideas_left(self):
        self.ideas_case("only-raw")
        self.assertEqual(self.check(IDEAS, ".scratch/door").splitlines()[1:], [
            "Shipping group: Seat a party", "Shared file stays: no",
            "Unexplored idea: Text the late pair: tell them where to go.",
            "Unexplored idea: Show the wait: guests see how long a table takes."])

    def refuses(self, effort, *files):
        """Ambiguous ownership names every file involved and exits 1."""
        result = subprocess.run([sys.executable, "-I", str(IDEAS), effort],
                                cwd=self.root, capture_output=True, text=True, env=ENV)
        self.assertEqual((result.returncode, result.stdout), (1, ""), result.stderr)
        for file in files:
            self.assertIn(file, result.stderr)

    def test_ship_refuses_ambiguous_ownership(self):
        shared, local = ".scratch/door/ideas.md", ".scratch/attendance/ideas.md"
        self.ideas_case("ambiguous")
        self.refuses(".scratch/attendance", shared, local)
        # The linked file no longer points back, so neither file owns the group.
        self.ideas_case("shared-and-local")
        path = self.root / shared
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("(../attendance/)", "(../elsewhere/)"), encoding="utf-8")
        self.refuses(".scratch/attendance", shared, local)
        # The linked file is gone: the local one is no stand-in for it.
        path.unlink()
        self.refuses(".scratch/attendance", shared, local)
        # The log links only the local file, while the other claims the group.
        path.write_text(text, encoding="utf-8")
        log = self.root / ".scratch/attendance/interview-log.md"
        log.write_text(log.read_text(encoding="utf-8").replace("../door/", "./"), encoding="utf-8")
        self.refuses(".scratch/attendance", shared, local)
        # Two groups in one file point at the same folder.
        path.write_text(text.replace("[door](./)", "[attendance](../attendance/)"), encoding="utf-8")
        log.write_text(log.read_text(encoding="utf-8").replace("./ideas", "../door/ideas"), encoding="utf-8")
        self.refuses(".scratch/attendance", shared)

    def test_ship_follows_the_log_to_a_map_outside_the_efforts(self):
        self.ideas_case("map-elsewhere")
        self.assertEqual(self.check(IDEAS, ".scratch/attendance").splitlines(), [
            "Shared file: docs/maps/ideas.md", "Shipping group: Reconcile attendance",
            "Shared file stays: no"])

    def test_ship_refuses_a_linked_map_that_does_not_point_back(self):
        self.ideas_case("no-back-link")
        self.refuses(".scratch/attendance", ".scratch/door/ideas.md")

    def test_ship_refuses_groups_that_only_location_ties_to_the_effort(self):
        self.ideas_case("location-only")
        self.refuses(".scratch/attendance", ".scratch/attendance/ideas.md")

    def test_ship_older_ideas_file_without_groups(self):
        self.ideas_case("only-raw")
        ideas = self.root / ".scratch/door/ideas.md"
        ideas.write_text("## Picked\n\n- [picked] Check in: one by one\n\n## Door\n\n"
                         "- [picked, interviewed] Check in: one by one\n"
                         "- [picked] Check: a longer title must not hide this one\n"
                         "- [parked] Caf\u00e9 \u2192 bar: later\n  Start: a full room\n", encoding="utf-8")
        output = self.check(IDEAS, ".scratch/door")
        self.assertIn("Shipping group: none\nShared file stays: yes\n"
                      "Ungrouped pick: Check: a longer title must not hide this one\n", output)
        self.assertIn("\n  Start: a full room\n", output)

    def test_ship_lists_ideas_without_a_tag(self):
        self.ideas_case("only-raw")
        ideas = self.root / ".scratch/door/ideas.md"
        ideas.write_text(ideas.read_text(encoding="utf-8").replace("- [raw] Text", "- Text").replace(
            "- [raw] Show", "1. **[later]** Show") + "   Seen twice.\n\n## Walkthrough\n\n- A step, not an idea\n",
            encoding="utf-8")
        self.assertEqual(self.check(IDEAS, ".scratch/door").splitlines()[1:], [
            "Shipping group: Seat a party", "Shared file stays: no",
            "Untagged idea: Text the late pair: tell them where to go.",
            "Untagged idea: **[later]** Show the wait: guests see how long a table takes.",
            "  Seen twice."])

    def test_ship_keeps_a_pick_whose_bucket_line_has_no_tag(self):
        self.ideas_case("only-raw")
        ideas = self.root / ".scratch/door/ideas.md"
        ideas.write_text("## Picked\n\n- [picked] Show the wait: how long\n\n"
                         "## Door\n\n- Show the wait: guests see it\n", encoding="utf-8")
        # A contradictory log stops Ship. Without the link the loose pick must survive.
        self.refuses(".scratch/door", ".scratch/door/ideas.md")
        (self.root / ".scratch/door/interview-log.md").unlink()
        self.assertIn("Shared file stays: yes\nUngrouped pick: Show the wait: how long\n",
                      self.check(IDEAS, ".scratch/door"))

    def test_ship_lists_ideas_with_two_tags(self):
        self.ideas_case("only-raw")
        ideas = self.root / ".scratch/door/ideas.md"
        text = ideas.read_text(encoding="utf-8").replace("[raw] Text", "[raw, parked] Text")
        ideas.write_text(text, encoding="utf-8")
        output = self.check(IDEAS, ".scratch/door")
        self.assertIn("Parked idea: Text the late pair", output)
        ideas.write_text(text.replace("[raw, parked]", "[picked, parked]"), encoding="utf-8")
        output = self.check(IDEAS, ".scratch/door")
        self.assertIn("Parked idea: Text the late pair", output)
        self.assertNotIn("Ungrouped pick:", output)

    def test_ship_linked_older_file_without_groups(self):
        self.ideas_case("shared-and-local")
        (self.root / ".scratch/attendance/ideas.md").unlink()
        (self.root / ".scratch/door/ideas.md").write_text(
            "## Picked\n\n- [picked] Check in: one by one\n", encoding="utf-8")
        self.refuses(".scratch/attendance", ".scratch/door/ideas.md")
        ideas = self.root / ".scratch/door/ideas.md"
        ideas.write_text("## Picked\n\n- [picked] Attendance summary: hourly\n", encoding="utf-8")
        self.assertEqual(self.check(IDEAS, ".scratch/attendance").splitlines(), [
            "Shared file: .scratch/door/ideas.md", "Shipping group: Attendance summary",
            "Shared file stays: no"])

    def test_ship_legacy_title_with_a_colon(self):
        self.ideas_case("only-raw")
        log = self.root / ".scratch/door/interview-log.md"
        log.write_text(log.read_text(encoding="utf-8").replace("Picks: Check in", "Picks: Door: Check in"),
                       encoding="utf-8")
        ideas = log.with_name("ideas.md")
        ideas.write_text("## Door\n- [picked] Door: Check in party members: Ref: 1. One by one.\n",
                         encoding="utf-8")
        self.assertIn("Shipping group: Door: Check in party members\nShared file stays: no",
                      self.check(IDEAS, ".scratch/door"))

    def test_ship_single_old_pick_keeps_other_work(self):
        self.ideas_case("only-raw")
        ideas = self.root / ".scratch/door/ideas.md"
        pick = "- [picked] Check in party members: one by one\n"
        text = "## Picked\n" + pick + "\n## Door\n" + pick + "- [parked] Late guests: wait outside\n"
        ideas.write_text(text, encoding="utf-8")
        output = self.check(IDEAS, ".scratch/door")
        self.assertIn("Shipping group: Check in party members\nShared file stays: no", output)
        self.assertIn("Parked idea: Late guests", output)
        self.assertNotIn("Ungrouped pick:", output)
        ideas.write_text(text.replace("one by one", "Goal: Faster check-in"), encoding="utf-8")
        self.assertIn("Ungrouped pick:", self.check(IDEAS, ".scratch/door"))

    def test_ship_keeps_a_pick_that_shares_a_grouped_title(self):
        self.ideas_case("only-raw")
        ideas = self.root / ".scratch/door/ideas.md"
        with ideas.open("a", encoding="utf-8") as file:
            file.write("\n## Late Tables\n\n- [picked] Check in party members: by table\n")
        self.assertIn("Shared file stays: yes\nUngrouped pick: Check in party members: by table\n",
                      self.check(IDEAS, ".scratch/door"))


if __name__ == "__main__":
    unittest.main()
