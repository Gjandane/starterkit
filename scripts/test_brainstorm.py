"""Test the walkthrough checker's claim problems, resume problems and reminders.
Covers: skills/productivity/brainstorm/ scripts/fixtures/app/src/billing/numbering.js
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK = HERE.parent / "skills/productivity/brainstorm/scripts/check_walkthrough.py"
SOURCE = "src/billing/numbering.js"
OBS1 = "Observed. Run: createInvoice(ORD-1, 500). Result: INV-0001."
OBS2 = "Observed. Run: createInvoice with 9999 issued. Result: INV-10000."
NOTES = f"""## Walkthrough
Outcome: The bookkeeper gets a numbered invoice for each order.
1. Issue an invoice. Evidence: {OBS1}
2. Heavy (`src/billing/numbering.js:2-3`). Evidence: {OBS2}
Checked: ordinary and 10,000 invoices
Not checked: a live store

## Unsorted
- [parked] Minor wording slip
"""
DIRECTIONS = """## Directions
- [raw] Numbers repeat: Who: bookkeeper. When: issuing after a void. Consequence: two payments identify one invoice. Evidence: Observed. Run: createInvoice(ORD-1, 500). Result: INV-0001 repeated.
- [raw] Amount differs: Who: customer. When: paying. Consequence: pays the wrong amount. Evidence: Observed. Run: createInvoice with 9999 issued. Result: 1 cent accepted.
Why first: Reuse breaks the recorded numbering promise and the audit trail.

## Lesser observations
- [raw] A cosmetic width change
"""

IDEAS = f"""{NOTES}
## Door
- [raw] Text the late pair: Evidence: Predicted. Source: `{SOURCE}:2`. Settle: ask a host. Blocked by: no host here.
- [raw] Seat part of a party: they might not mind waiting.
- [picked] Check in at the door: Evidence: Observed. Run: createInvoice(ORD-1, 500). Result: INV-0001.

## Money
- [raw] Number each invoice once: today they come from `{SOURCE}:3`.
- [rejected] Round the amount: Evidence: Preference. "never round".
"""


MAP = """## Picked
Active group: Seat a party

### Seat a party
- Picks: [Check in](#front-door), [Late guests wait (approach open)](#front-door)
- Interview effort: [door](./)

## Front door
- [picked] Check in: Ref: 1. Goal: Seat a party.
- [picked] Late guests wait: Ref: 2. Goal: Seat a party. Approach: open
"""
PENDING = "Pending trial: [Send a text](#front-door): can a host reach them? [demo](./demo.html)\n"
TRIAL = "- [raw] Send a text: Ref: 3. Trial: pending. Result: one guest replied.\n"


class Report(unittest.TestCase):
    """The report lists every problem and exits 1 if there are any."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        source = self.root / SOURCE
        source.parent.mkdir(parents=True)
        source.write_bytes((HERE / "fixtures/app" / SOURCE).read_bytes())

    def run_checker(self, path="ideas.md"):
        return subprocess.run([sys.executable, str(CHECK), path], cwd=self.root,
                              capture_output=True, text=True, encoding="utf-8")

    def report(self, notes, *problems, resume=()):
        """Compare problems by owner and a distinguishing part of the reason."""
        path = self.root / "ideas.md"
        path.write_text(notes, encoding="utf-8")
        before = path.read_bytes()
        result = self.run_checker()
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.returncode, 1 if problems or resume else 0, result.stdout)
        self.assertEqual(path.read_bytes(), before)
        for label, expected in (("Claim problems", problems), ("Resume problems", resume)):
            self.assertIn(f"{label}: {len(expected)}\n", result.stdout)
            section = result.stdout.split(label + ": ")[1].split("\n\n")[0]
            found = section.splitlines()[1:]
            self.assertEqual(len(found), len(expected), result.stdout)
            for line, (owner, reason) in zip(found, expected):
                self.assertIn(owner, line)
                self.assertIn(reason, line)
        return result.stdout

    def test_missing_pick_in_linked_topic(self):
        for target in ("#kitchen", "missing.md#front-door"):
            with self.subTest(target=target):
                notes = MAP.replace("[Check in](#front-door)", f"[Check in]({target})")
                self.report(notes, resume=[("Seat a party", f"[Check in]({target})")])

    def test_title_with_a_colon(self):
        notes = MAP.replace("Check in", "Door: Check in").replace("](#front-door)", "](./ideas.md#front-door)")
        self.assertIn("Ungrouped picks: 0\n", self.report(notes))

    def test_same_file_link_through_parent(self):
        notes = MAP.replace("](#front-door)", f"](../{self.root.name}/ideas.md#front-door)")
        self.assertIn("Ungrouped picks: 0\n", self.report(notes))

    def test_wrong_log_in_sibling_effort(self):
        notes = MAP.replace("[door](./)", "[billing](../billing/)")
        folder = self.root / "billing"
        folder.mkdir()
        log = folder / "interview-log.md"
        log.write_text("Status: done\n\n## Concern\nFeature group: Send invoices\n", encoding="utf-8")
        (self.root / "door").mkdir()
        (self.root / "door/ideas.md").write_text(notes, encoding="utf-8")
        result = self.run_checker("door/ideas.md")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Resume problems: 1\n- Seat a party:", result.stdout)
        self.assertIn("Send invoices", result.stdout)
        self.assertIn("../billing/", result.stdout)

    def test_group_named_in_concern_prose(self):
        log = self.root / "interview-log.md"
        for group, expected in (("Send invoices", [("Seat a party", "Send invoices")]), ("Seat a party", [])):
            log.write_text(f"## Concern\nThe clerk sends invoices. Feature group: {group}. Picks: Check in.\n",
                           encoding="utf-8")
            self.report(MAP, resume=expected)

    def test_group_name_with_internal_periods(self):
        (self.root / "interview-log.md").write_text("## Concern\nFeature group: Track U.S. orders\n",
                                                    encoding="utf-8")
        self.report(MAP.replace("Seat a party", "Track U.S. orders"))

    def test_remote_effort_needs_a_manual_check(self):
        self.report(MAP.replace("[door](./)", "[door](https://example.invalid/shop/)"),
                    resume=[("Seat a party", "check by hand")])

    def test_trial_mismatch_in_either_direction(self):
        with_line = MAP.replace("Active group:", PENDING + "Active group:")
        self.report(MAP + TRIAL, resume=[("Send a text", "Pending trial:")])
        self.report(with_line + TRIAL.replace("pending", "run"), resume=[("Send a text", "Trial: pending")])
        self.report(with_line + TRIAL.replace("Send a text", "Call instead"),
                    resume=[("Call instead", "Pending trial:"), ("Send a text", "Trial: pending")])

    def test_pending_title_without_a_link(self):
        notes = MAP.replace("Active group:", "Pending trial: Check in\nActive group:")
        self.report(notes, resume=[("Check in", "Trial: pending")])
        self.report(notes.replace("Ref: 1.", "Ref: 1. Trial: pending."))
        self.report(notes.replace("Pending trial: Check in", "Pending trial: none"))

    def test_ungrouped_picks_are_reminders_only(self):
        notes = MAP + "\n## Lobby\n- [picked] Check in: Ref: 4. Goal: Report visits.\n- [picked] Call a cab\n"
        out = self.report(notes)
        self.assertIn("Ungrouped picks: 2\n", out)
        self.assertIn('idea "Check in" (line 13)', out)
        self.assertIn('idea "Call a cab"', out)

    def test_clean_group_with_pending_trial(self):
        (self.root / "interview-log.md").write_text(
            "## Concern\nGroup: Seat a party\n\n## Open questions\n- Q1: waits on Billing\n", encoding="utf-8")
        notes = MAP.replace("Active group:", PENDING + "Active group:") + TRIAL
        self.assertIn("Ungrouped picks: 0\n", self.report(notes))

    def test_claim_and_resume_problems_together(self):
        notes = MAP.replace("[Check in](#front-door)", "[Check in](#gone)") + TRIAL
        notes += "- [raw] Cancel a booking: see gone.js:4.\n"
        self.report(notes, ("Cancel a booking", "gone.js:4"),
                    resume=[("Seat a party", "#gone"), ("Send a text", "Pending trial:")])

    def test_log_links_to_another_group_in_concern(self):
        notes = MAP.replace("## Front door", "### Send invoices\n- Picks: none\n\n## Front door")
        log = self.root / "interview-log.md"
        for label in ("Discovery map", "Feature group"):
            log.write_text(f"## Concern\nA clerk bills a party. [{label}](./ideas.md#send-invoices)\n",
                           encoding="utf-8")
            self.report(notes, resume=[("Seat a party", "Send invoices")])
        log.write_text("## Concern\nA host seats a party. [Discovery map](./ideas.md#picked)\n"
                       "## Open questions\nGroup: Send invoices\n", encoding="utf-8")
        self.report(notes)

    def test_old_single_pick_without_groups(self):
        out = self.report("## Picked\n[Check in](#door)\n\n## Door\n- [picked] Check in: Who: host.\n")
        self.assertIn("Ungrouped picks: 0\n", out)

    def test_one_bad_citation_in_six_ideas(self):
        out = self.report(IDEAS.replace(SOURCE + ":3", SOURCE + ":99"),
                          ('idea "Number each invoice once"', SOURCE + ":99"))
        self.assertIn("Ideas: 6\n", out)

    def test_two_bad_citations(self):
        # One in an idea and one in a step, then two on one line.
        self.report(IDEAS.replace(SOURCE + ":3", SOURCE + ":99").replace(SOURCE + ":2-3", "gone.js:1"),
                    ("step 2", "gone.js:1"), ('idea "Number each invoice once"', SOURCE + ":99"))
        self.report(IDEAS.replace("`" + SOURCE + ":3`", "`gone.js:1` and `" + SOURCE + ":98,99`"),
                    ("Number each invoice once", "gone.js:1"), ("Number each invoice once", SOURCE + ":98,99"))

    def test_clean_file(self):
        self.report(IDEAS)

    def test_guesses_groups_and_older_records_are_no_problem(self):
        # Group entries point at evidence, and a problem taken to interview may keep its label only.
        picked = ("## Picked\n\nActive group: Seat a party\n\n### Seat a party\n- Picks: [Late pairs wait](#money)\n"
                  "- Evidence: [Walkthrough step 2](#walkthrough), Observed\n\n")
        problem = "- [picked] Late pairs wait: Who: host. Evidence: Observed. Approach: open\n"
        demo = "- [raw] Try the demo: open `http://localhost:3000` or 127.0.0.1:8080.\n"
        self.report(picked + IDEAS + problem + demo + "- [raw] One more\n" * 9)
        # A file with ideas only makes no coverage claim.
        self.report("## Door\n- [picked] Text the late pair: they wait.\n")

    def test_web_address_is_no_citation(self):
        for address in ("npm run dev, http://127.0.0.1:5173/.", "`npm run dev, http://localhost:3000`",
                        "https://staging.example.com:8443"):
            self.report(IDEAS + "- [raw] Try the demo: Prototype: " + address + "\n")
        self.report(IDEAS + "- [raw] Try the demo: `npm run dev, gone.js:3000`\n", ("Try the demo", "gone.js:3000"))

    def test_note_after_a_blank_line_is_not_blamed_on_the_item_above(self):
        note = "\nHeavy case: 10,000 invoices, the limit in `" + SOURCE + ":99`.\n"
        out = self.report(IDEAS + note, ("Money", SOURCE + ":99"))
        self.assertNotIn("Round the amount", out)
        out = self.report(IDEAS.replace("Checked: ordinary", note + "Checked: ordinary"), ("Walkthrough", SOURCE + ":99"))
        self.assertNotIn("step 2", out)
        self.report(IDEAS + "\n  Wrapped, see `gone.js:1`.\n", ("Round the amount", "gone.js:1"))

    def test_every_evidence_record_on_a_line(self):
        second = OBS1 + " Stall: repeats. Evidence: Observed. Seen in the page."
        self.report(IDEAS.replace(OBS1, second, 1), ("step 1", "Run:"), ("step 1", "Result"))

    def test_every_label_needs_its_fields(self):
        records = {
            "no label": ("Evidence: Seen.", "Observed, Predicted or Preference"),
            "bare prediction": ("Evidence: Predicted.", "Source:", "Settle:", "Blocked by:"),
            "empty source": ("Evidence: Predicted. Source: Settle: call. Blocked by: no runtime.", "Source:"),
            "no blocker": ("Evidence: Predicted. Source: D2. Settle: call. Blocked by: none.", "Blocked by:"),
            "decision source": ("Evidence: Predicted. Source: D2. Settle: try it. Blocked by: nothing built yet.",),
            "bare observation": ("Evidence: Observed.", "Run:", "Result"),
            "no result": ("Evidence: Observed. Run: createInvoice(ORD-1, 500).", "Result"),
            "test never run": ("Evidence: Observed. Run: createInvoice(ORD-1, 500). In the test file.", "Result", "no Walk"),
            "inline prediction": (f"Evidence: {OBS1} Predicted at scale.", "Source:", "Settle:", "Blocked by:"),
            "borrowed fields": (f"Evidence: {OBS1} Source: the call. Settle: call ran. Blocked by: no network. "
                                "Predicted at scale.", "Source:", "Settle:", "Blocked by:"),
            "no quote": ("Evidence: Preference. They like it.", "quote"),
            "quoted label": ('Evidence: Preference. "Predicted at scale is a confusing phrase".',),
        }
        self.report(NOTES + "## Door\n" + "".join(f"- [raw] {title}: {record[0]}\n" for title, record in records.items()),
                    *((f'idea "{title}"', reason) for title, record in records.items() for reason in record[1:]))

    def test_observed_run_is_not_a_source_read(self):
        reads = ("Read src/pages.js", "reading the spin page markup", "`" + SOURCE + ":2-3`",
                 "source trace of spinPage", "grep -n button src/pages.js")
        steps = "".join(f"{number}. Spin. Evidence: Observed. Run: {run}. Result: one button.\n"
                        for number, run in enumerate(reads, 3))
        call = '9. Spin. Evidence: Observed. Run: node -e "console.log(spinPage())". Result: one button.\n'
        self.report(NOTES.replace("Checked:", steps + call + "Checked:", 1),
                    *((f"step {number}", "source read") for number in range(3, 3 + len(reads))))

    def test_source_ranges(self):
        spans = ("17-18", "0", "2-5", "4-2", "2,17")
        lines = "".join(f"- [raw] Lines {span}: see `{SOURCE}:{span}`.\n" for span in spans)
        rest = f"- [raw] Unquoted: see {SOURCE}:17-18.\n- [raw] Gone: `missing.js:1`.\n- [raw] Noon: at `12:30`.\n"
        self.report(IDEAS + lines + rest, *((f'"Lines {span}"', f"{SOURCE}:{span}` outside file") for span in spans),
                    ("Unquoted", SOURCE + ":17-18 outside file"), ("Gone", "missing source file"))

    def test_unreadable_file(self):
        for content in (None, b"\xff\xfe\xfa"):
            if content:
                (self.root / "ideas.md").write_bytes(content)
            result = self.run_checker()
            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertRegex(result.stderr, r"\Aideas\.md: [^\n]+\n\Z")

    def test_problems_of_every_kind_in_one_run(self):
        notes = (IDEAS.replace(OBS1, "Observed. Run: read src/pages.js.", 1)
                 .replace("Settle: ask a host. Blocked by: no host here.", "")
                 .replace("Run: createInvoice(ORD-1, 500). Result: INV-0001.\n\n## Money",
                          "Run: curl /void. Result: 204.\n\n## Money")
                 .replace('"never round"', "never round")
                 .replace("Not checked: a live store\n", ""))
        self.report(notes, ("step 1", "source read"), ("step 1", "Result"),
                    ("Text the late pair", "Settle:"), ("Text the late pair", "Blocked by:"),
                    ("Check in at the door", "Walkthrough step"), ("Round the amount", "quote"),
                    ("Walkthrough", "Not checked:"))

    def test_stall_and_coverage_fields(self):
        # A step without a stall needs its citations only, and a note outside the coverage may list findings.
        trace = NOTES.replace("invoice. Evidence: " + OBS1, f"invoice (`{SOURCE}:1`). Stall: none.")
        self.report(trace + "\n## Lesser observations\nMinor: cosmetic width\n")
        stall = NOTES.replace("Evidence: " + OBS1, "Stall: waits.").replace("a live store", "all. Minor: width")
        self.report(stall, ("step 1", "Evidence:"), ("Walkthrough", "Not checked:"))
        self.report("## Walkthrough\nChecked:\n", ("Walkthrough", "Checked:"), ("Walkthrough", "Not checked:"),
                    ("Walkthrough", "step"))

    def test_pending_measurement(self):
        questions = ("Assumptions: wall to wall.\nCan change: Which routine?\nMeasurement: How high is the desk?\n")
        fit = ("## Room\n- [raw] Lower the bed: Evidence: Predicted. Source: 20 cm overlap. Settle: measure. "
               "Blocked by: no access.\n- [raw] Move the desk: Evidence: " + OBS1 + "\n")
        self.report(IDEAS + fit)
        self.report(IDEAS.replace("Outcome:", "Assumptions: a small shop.\nOutcome:") + fit + questions,
                    ("Move the desk", "must be Predicted"))
        self.report(IDEAS + fit + questions, ("Move the desk", "must be Predicted"))
        fit = fit.replace(OBS1, "Predicted. Source: plan. Settle: measure. Blocked by: no access.")
        self.report(IDEAS + fit + questions)
        self.report(IDEAS + fit + questions.replace("Measurement: How high is the desk?\n", ""),
                    ('ideas "Lower the bed", "Move the desk"', "Measurement:"))

    def test_unsupported_claim_is_left_to_the_reader(self):
        # The regression example for an unsupported claim: line 2 is real and says nothing about email.
        claim = "- [raw] Drop the email: the app emails each customer (`" + SOURCE + ":2`).\n"
        out = self.report(IDEAS + claim)
        self.assertIn("Whether a source supports its claim: not checked", out)

    def test_picks_link_the_step_that_holds_their_evidence(self):
        self.report("## Focus\n\nNow: round 2\nQueue: 2 Check in party members\nPreferences: \"no app to install\"\n\n"
                    + NOTES + "## Door\n- [picked] Check in party members: Ref: 2. Goal: seat a party as it arrives. "
                    "Who: host. When: Walkthrough step 1. Start: four at the door. Expected: two to come.\n"
                    "- [picked] Late guests wait: Ref: 5. Who: late pair. When: Walkthrough step 2. Approach: open\n")

    def test_file_from_0_1_28_needs_no_conversion(self):
        # Its directions count as ideas, and its fixed questions are not printed back.
        out = self.report(IDEAS + DIRECTIONS)
        self.assertIn("Ideas: 9\n", out)
        for part in ("Choose a direction", "would you want", "broaden the search", "Why first"):
            self.assertNotIn(part, out)


if __name__ == "__main__":
    unittest.main()
