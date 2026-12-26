"""Exercise the reply built from a project's saved walkthrough.
To replay a denied run, drive a fresh shipped fixture with TOOLS="Read Glob Grep Write Edit".
From the fixture, run the checker on ideas.md with --directions --reply <saved reply.txt>.
Compare the final turn with that file and confirm the ideas write preceded the probe.
The Report class covers --report, which lists the claim problems and prints no reply.
Covers: skills/productivity/brainstorm/ scripts/fixtures/app/src/billing/numbering.js
"""
import re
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


def predicted(directions):
    """Directions whose evidence needs no step run, for tests that edit a step's record."""
    return re.sub(r"Observed\. Run: [^\n]*", "Predicted. Source: code. Settle: repeat. Blocked by: no runtime.",
                  directions)


class Walkthrough(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        source = self.root / SOURCE
        source.parent.mkdir(parents=True)
        source.write_bytes((HERE / "fixtures/app" / SOURCE).read_bytes())

    def check(self, notes, code, mode="--directions", *options):
        if notes is not None:
            (self.root / "ideas.md").write_text(notes, encoding="utf-8")
        result = subprocess.run([sys.executable, str(CHECK), "ideas.md", mode, *options],
                                cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stderr)
        return (result.stderr if code else result.stdout).strip()

    def test_denied_execution_reply(self):
        blocked = "Predicted. Source: code. Settle: issue twice. Blocked by: execution denied."
        notes = (NOTES.replace(OBS1, blocked)
                 .replace(OBS2, blocked)
                 .replace("a live store", "ordinary and heavy calls, execution denied"))
        batch = DIRECTIONS.splitlines()[1].split("Evidence:")[0] + "Evidence: " + blocked
        notes += "## Directions\n" + batch + "\nWhy first: lost payments.\n"
        args = ("--directions", "--reply", "reply.txt")
        self.assertIn("ideas.md", self.check(None, 1, *args))
        self.assertIn("reply.txt", self.check(notes, 1, *args))
        reply = self.check(notes, 0)
        path = self.root / "reply.txt"
        path.write_text(reply + "\n4. Lesser notes. Width changes.", encoding="utf-8")
        self.assertIn("reply differs", self.check(notes, 1, *args))
        path.write_text(reply.replace("bookkeeper.\n", "bookkeeper\n"), encoding="utf-8")
        self.check(notes, 0, *args)

    def test_question_uses_existing_outcome(self):
        self.assertTrue(self.check(NOTES + DIRECTIONS, 0).endswith(
                         "The bookkeeper gets a numbered invoice for each order. "
                         "Even if it were easy to use, would you want this result?"))
        self.assertIn("Outcome:", self.check(NOTES.replace("Outcome:", "Fix:") + DIRECTIONS, 1))

    def test_ranked_reply_excludes_lesser_observations(self):
        reply = self.check(NOTES + DIRECTIONS, 0)
        self.assertIn("1. Numbers repeat", reply)
        self.assertIn("2. Amount differs", reply)
        self.assertIn("Why first: Reuse breaks", reply)
        self.assertNotIn("cosmetic", reply)
        self.assertNotIn("Minor wording", reply)

    def test_direction_count(self):
        third = ("- [raw] Third: Who: caller. When: next. Consequence: loses time. "
                 "Evidence: Predicted. Source: code. Settle: repeat. Blocked by: no runtime.\n")
        self.check(NOTES + DIRECTIONS.replace("Why first:", third + "Why first:"), 0)
        self.check(NOTES + DIRECTIONS.replace("Why first:", third * 2 + "Why first:"), 1)
        self.check(NOTES, 1)

    def test_direction_order(self):
        reply = self.check(NOTES + DIRECTIONS, 0)
        self.assertLess(reply.index("Numbers repeat"), reply.index("Amount differs"))

    def test_batch_has_one_first_place_reason(self):
        duplicate = DIRECTIONS.replace("Why first:", "Why first: First breaks the audit trail.\nWhy first:")
        self.check(NOTES + duplicate, 1)
        self.check(NOTES + DIRECTIONS, 0)

    def test_evidence_on_stalls_and_directions(self):
        missing = NOTES.replace("Evidence: " + OBS1, "Stall: duplicate.")
        self.assertIn("Evidence:", self.check(missing + DIRECTIONS, 1))
        for label, required in (("Predicted.", "Source:"), ("Observed.", "Run:"),
                                ("Observed. Run: createInvoice with 9999 issued.", "Result:"),
                                ("Preference.", "quote"), ("Predicted. Source: Settle: call.", "Source:")):
            bad = DIRECTIONS.replace("Observed. Run: createInvoice with 9999 issued. Result: 1 cent accepted.", label)
            self.assertIn(required, self.check(NOTES + bad, 1))

    def test_evidence_marks_a_stall_only(self):
        # A trace step carries citations only; a stall step needs its record, `Stall: none` does not.
        trace = NOTES.replace("1. Issue an invoice. Evidence: " + OBS1, "1. Issue an invoice (`" + SOURCE + ":1`).")
        self.check(trace + predicted(DIRECTIONS), 0)
        self.check(trace.replace("invoice (", "invoice. Stall: none ("), 0, "--clean")
        self.assertIn("Evidence:", self.check(trace.replace("invoice (", "invoice. Stall: waits ("), 1, "--clean"))

    def test_observed_run_is_not_a_source_read(self):
        # Lines from the release recheck (07r) whose Observed Result rested on reading source.
        recheck = (
            'Stall: nothing wheel-like for a "wheel" game. Evidence: Observed. Result: spinPage markup is '
            'header + one button + "See my ticket" link only.',
            "Stall: organizer-side, 10 taps for 10 wins. Evidence: Observed. Result: deskPage renders one "
            "form per undelivered win.",
            "Stall: nothing to watch or anticipate. Evidence: Observed. Result: spin page body holds only a "
            "Spin button and a ticket link.")
        for stall in recheck:
            self.assertIn("Run:", self.check(NOTES.replace("Evidence: " + OBS1, stall) + DIRECTIONS, 1))
        direction = ("- [raw] Spin gives no result moment: Who: player. When: steps 2, 3, 5. Consequence: no payoff "
                     "after spinning, hard to find the new win. Evidence: Observed. Result: spin redirects straight "
                     "to the ticket, new win is the last row (step 3).\n")
        bad = DIRECTIONS.replace("Why first:", direction + "Why first:")
        self.assertIn("Run:", self.check(NOTES + bad, 1))
        # Naming a file read as the Run: is refused too, and a call that ran passes.
        for run in ("Read src/pages.js", "reading the spin page markup", "`" + SOURCE + ":2-3`",
                    "source trace of spinPage", "grep -n button src/pages.js"):
            step = "Evidence: Observed. Run: " + run + ". Result: one button."
            self.assertIn("source read", self.check(NOTES.replace("Evidence: " + OBS1, step), 1, "--clean"))
        call = 'Evidence: Observed. Run: node -e "console.log(spinPage())". Result: one button, one link.'
        self.check(NOTES.replace("Evidence: " + OBS1, call), 0, "--clean")

    def test_observed_direction_copies_a_step_run(self):
        other = DIRECTIONS.replace("createInvoice(ORD-1, 500). Result: INV-0001 repeated.",
                                   "curl /void. Result: 204.")
        self.assertIn("no Walkthrough step", self.check(NOTES + other, 1))

    def test_physical_questions_survive_rendering(self):
        details = ("Assumptions: dimensions are clear wall-to-wall.\n"
                   "Can change: Which routine can change?\n"
                   "Measurement: What is the clearance under the desk?\n")
        room = ("## Directions\n- [raw] Wall bed cannot lower without hitting the desk: Who: occupant. "
                "When: lowering. Consequence: bed blocked. Evidence: Observed. Result: 20 cm short.\n"
                "Why first: no bed.\n" + details)
        self.assertIn("Predicted", self.check(NOTES + room, 1))
        fit = room.replace("Observed. Result: 20 cm short.",
                           "Predicted. Source: 20 cm overlap. Settle: measure gap. Blocked by: no access.")
        reply = self.check(NOTES + fit, 0)
        for line in details.strip().splitlines():
            self.assertIn(line, reply)
        self.assertIn("Measurement:", self.check(NOTES + fit.replace(details.splitlines()[2], ""), 1))

    def test_exact_clean_reply(self):
        self.assertEqual(self.check(NOTES, 0, "--clean"),
                         "Nothing important surfaced.\n\nChecked: ordinary and 10,000 invoices\n"
                         "Not checked: a live store\n\nWould you like to broaden the search or stop here?")

    def test_coverage_keeps_finding_fields_in_saved_notes(self):
        for label in ("Minor:", "Findings:"):
            nested = NOTES.replace("Not checked: a live store", "Not checked: a live store. " + label + " cosmetic width")
            self.check(nested, 1, "--clean")
        self.check(NOTES + "\n## Lesser observations\nMinor: cosmetic width\n", 0, "--clean")

    def test_missing_save_or_coverage(self):
        self.assertIn("ideas.md", self.check(None, 1, "--clean"))
        self.assertIn("Not checked:", self.check(NOTES.replace("Not checked:", ""), 1, "--clean"))
        self.assertIn("step", self.check("## Walkthrough\nChecked: nothing\nNot checked: all", 1, "--clean"))

    def test_source_ranges(self):
        for span in ("17-18", "0", "2-5", "4-2", "2,17"):
            self.assertIn(SOURCE + ":" + span, self.check(NOTES.replace("2-3", span), 1))
        self.assertIn("missing.js", self.check(NOTES.replace(SOURCE, "missing.js"), 1))
        self.assertIn("17-18", self.check(NOTES.replace("`" + SOURCE + ":2-3`", SOURCE + ":17-18"), 1))
        self.check(NOTES.replace("INV-0001", "`12:30`") + DIRECTIONS, 0)

    def test_citation_in_idea_bucket_lies_inside_file(self):
        bucket = "\n## Unsorted\n- [parked] Names rejected, intentional per `" + SOURCE + ":%s`.\n"
        self.check(NOTES + bucket % "4", 0, "--clean")
        self.assertIn(":5` outside file", self.check(NOTES + bucket % "5", 1, "--clean"))
        self.assertIn("missing source file", self.check(NOTES + bucket.replace(SOURCE, "gone.js") % "1", 1, "--clean"))

    def test_decision_sourced_prediction_needs_blocker(self):
        step = ("1. Pre-spec replay (D2). Stall: x. Evidence: Predicted. Source: D2. Settle: try it."
                " Blocked by: nothing built yet.")
        notes = "## Walkthrough\n" + step + "\nChecked: D1-D3 replay\nNot checked: a build\n"
        self.check(notes, 0, "--clean")
        self.assertIn("Blocked by:", self.check(notes.replace(" Blocked by: nothing built yet.", ""), 1, "--clean"))

    def test_evidence(self):
        self.assertIn("Result:", self.check(NOTES.replace("Result: INV-10000.", "in test file, not re-run"), 1))
        prediction = NOTES.replace(OBS2,
                                   "Predicted. Source: code. Settle: run the call.")
        self.assertIn("Blocked by:", self.check(prediction, 1))
        self.assertIn("Blocked by:", self.check(prediction.replace("run the call.", "run the call. Blocked by: none."), 1))
        mixed = NOTES.replace("Result: INV-0001.", "Result: INV-0001. Amount mismatch is Predicted "
                              "(Source: code. Settle: call with 1. Blocked by: none, a deliberate non-run).")
        self.assertIn("Blocked by:", self.check(mixed, 1))
        self.check(prediction.replace("run the call.", "run the call. Blocked by: no runtime.")
                   .replace("a live store", "no runtime") + predicted(DIRECTIONS), 0)

    def test_inline_prediction_needs_settling_observation(self):
        mixed = NOTES.replace("Result: INV-10000.", "Result: INV-10000. Predicted at scale, not measured.")
        self.check(mixed + DIRECTIONS, 1)
        earlier = mixed.replace("Result: INV-10000.",
                                "Result: INV-10000. Source: observed call. Settle: call ran. Blocked by: no network.")
        self.check(earlier + DIRECTIONS, 1)
        preference = NOTES.replace("Evidence: " + OBS2,
                                   'Evidence: Preference. User said "Predicted at scale is a confusing phrase".')
        self.check(preference + predicted(DIRECTIONS), 0)


IDEAS = f"""{NOTES}
## Door
- [raw] Text the late pair: Evidence: Predicted. Source: `{SOURCE}:2`. Settle: ask a host. Blocked by: no host here.
- [raw] Seat part of a party: they might not mind waiting.
- [picked] Check in at the door: Evidence: Observed. Run: createInvoice(ORD-1, 500). Result: INV-0001.

## Money
- [raw] Number each invoice once: today they come from `{SOURCE}:3`.
- [rejected] Round the amount: Evidence: Preference. "never round".
"""


class Report(unittest.TestCase):
    """The report lists every claim problem, so it exits 1 when it finds one and still prints the rest."""

    setUp = Walkthrough.setUp

    def report(self, notes, *problems):
        """Run the report and compare its claim problems, given as (owner, part of the reason)."""
        path = self.root / "ideas.md"
        path.write_text(notes, encoding="utf-8")
        before = path.read_bytes()
        result = subprocess.run([sys.executable, str(CHECK), "ideas.md", "--report"],
                                cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.returncode, 1 if problems else 0, result.stdout)
        self.assertEqual(path.read_bytes(), before)
        self.assertIn(f"Claim problems: {len(problems)}\n", result.stdout)
        found = [line for line in result.stdout.splitlines() if line.startswith("- ")]
        self.assertEqual(len(found), len(problems), result.stdout)
        for line, (owner, reason) in zip(found, problems):
            self.assertIn(owner, line)
            self.assertIn(reason, line)
        return result.stdout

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
        picked = ("## Picked\n\nActive group: Seat a party\n\n### Seat a party\n- Picks: [Late pair](#door)\n"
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

    def test_report_prints_no_reply(self):
        out = self.report(IDEAS + DIRECTIONS)
        for part in ("Choose a direction", "would you want", "broaden the search", "Why first"):
            self.assertNotIn(part, out)


if __name__ == "__main__":
    unittest.main()
