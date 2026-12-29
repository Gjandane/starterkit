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

    def run_checker(self, *args):
        return subprocess.run([sys.executable, str(CHECK), *(args or ["ideas.md"])], cwd=self.root,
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

    def test_group_needs_a_real_pick(self):
        for tag in ("parked", "raw", "rejected", "picked, parked"):
            with self.subTest(tag=tag):
                self.report(MAP.replace("[picked]", f"[{tag}]", 1),
                            resume=[("Seat a party", "not a pick")])
        self.report(MAP.replace("[picked]", "[interviewed]"))
        self.report(MAP.replace("[picked]", "[picked, interviewed]"))
        self.report(MAP.replace("- Picks:", "* Picks: [Invented](),"),
                    resume=[("Seat a party", "[Invented]()")])

    def test_incomplete_group_links(self):
        self.report(MAP.replace("[Check in](#front-door)", "Invented"),
                    resume=[("Seat a party", "missing link")])
        self.report(MAP.replace("[door](./)", "door"),
                    resume=[("Seat a party", "missing link")])
        self.report(MAP.replace("[door](./)", "[door]()"),
                    resume=[("Seat a party", "check by hand")])

    def test_group_names_with_common_prefix(self):
        log = self.root / "interview-log.md"
        notes = MAP.replace("## Front door", "### Seat a party. Urgent\n\n## Front door")
        for marker in ("Feature group:", "**Feature group:**"):
            log.write_text(f"## Concern\n{marker} Seat a party. Urgent\n", encoding="utf-8")
            self.report(notes.replace("- Interview effort:", "* Interview effort:"),
                        resume=[("Seat a party", "Urgent")])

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

    def test_labels_for_the_reply_come_last(self):
        out = self.report("## Save\n- [raw] Write one: only the edited contact: Ref: 2. Skips 49 writes.\n"
                          "- [picked] Keep current Save: Ref: 1. No change.\n- [parked] Undo: Ref: 3. Waits.\n"
                          "- [rejected] Autosave: Ref: 4. Rejected: surprises me.\n")
        self.assertEqual(out.splitlines()[-2:], ["2 Write one: only the edited contact", "1 Keep current Save"])

    def test_file_without_numbers_gets_no_labels(self):
        last = self.report(IDEAS).splitlines()[-1]
        self.assertIn("Whether a source supports its claim: not checked", last)

    def check_reply(self, reply, *expected, ideas=None):
        """Compare the listed lines by their start. Ideas replaces parts of the saved file."""
        saved = ("## Photo\n- [raw] Keep current: Ref: 1. Same.\n"
                 "- [raw] Keep typing: Ref: 2. Edit.\n- [raw] Link: fast: Ref: 3. Quick.\n")
        for old, new in (ideas or {}).items():
            saved = saved.replace(old, new)
        (self.root / "ideas.md").write_text(saved, encoding="utf-8")
        (self.root / "reply.md").write_text(reply, encoding="utf-8")
        result = self.run_checker("ideas.md", "--reply", "reply.md")
        self.assertEqual(result.stderr, "")
        listed = [line for line in result.stdout.splitlines() if line.startswith("- ")]
        # The verdict comes last, where the agent acts on it. A reply that may go out gives its own opening words.
        blocked = "\nMissing from the reply: 0\n" not in result.stdout
        self.assertTrue(result.stdout.rstrip().endswith(
            "then run this again." if blocked else "Your first words are: " + " ".join(reply.split()[:8])), result.stdout)
        self.assertEqual(len(listed), len(expected), result.stdout)
        for line, start in zip(listed, expected):
            self.assertTrue(line.startswith(start), result.stdout)
        self.assertEqual(result.returncode, 1 if expected else 0)
        return result.stdout

    def test_reply_with_whole_labels(self):
        self.check_reply("**1. Keep current**, for now. Save after 2 s, 50 of 50 kept, 2-second wait, 202-555-0102.\n"
                         "| 2 **Keep typing** + 3 Link: fast | now |\n")

    def test_reply_mentions_need_the_whole_label(self):
        for line, mentions in (("2 + 3 combined", "2, 3"), ("That would rule 2 out.", "2"), ("1. May I time it?", "1"),
                               ("Combine 2/3", "2/3"), ("Pick 1,2.", "1,2"), ("1 writes all, 2 edits one", "1, 2"),
                               ("1 Keep currently locked", "1"), ("Combine Keep typing with it", "Keep typing")):
            with self.subTest(line=line):
                self.check_reply(line, f"- line 1: {mentions} in:")

    BLOCK = "You can't write yet. You could start sooner, though the link would still take as long. If you close early the photo may be lost.\n"
    COSTS = "||Work|Time to build and test|Money up front|Money to run it|\n|---|---|---|---|---|\n"
    WAITS = "||Right away|After 6 seconds|\n|---|---|---|\n|**1 Keep current**|You can't type|You can type|\n"
    FAILS = "\nIf it fails you get no link. You can retry while the photo remains.\n"
    ROWS = COSTS + "|**1 Keep current**|None|None|None|None|\n|**2 Keep typing**|A warning|Unknown|Unknown|Unknown|\n"

    def test_every_compared_idea_gives_its_whole_account(self):
        first, second = f"**1 Keep current**\n{self.BLOCK}\n", "**2 Keep typing** (big)\n"
        rows = "\n\n" + self.ROWS
        self.check_reply(first + second + self.BLOCK + rows)
        self.check_reply(first + second + "\n" + self.BLOCK + rows)
        self.check_reply((first + second + self.BLOCK + rows).replace("**1 ", "**1. "))
        self.check_reply(first + second + "You wait while a photo uploads. Your note stays as it is. A wrong tap could lose the photo, so a warning would help.\n" + rows)
        for body, missing in ((self.BLOCK.replace("still take as long", "come sooner"), "what stays"),
                              (self.BLOCK.partition(" If")[0], "what could go wrong")):
            with self.subTest(missing=missing):
                self.check_reply(first + second + body + rows, f"- 2 Keep typing: {missing}")
        self.check_reply(first + second + self.BLOCK.partition(" yet. ")[2] + rows,
                         "- 2 Keep typing: the reader's problem today as its first sentence")
        bullets = f"- **1 Keep current**\n  {self.BLOCK}- **2 Keep typing**\n  You write late.\n"
        self.check_reply(bullets + rows, "- 2 Keep typing: what could go wrong", "- 2 Keep typing: what stays")

    def test_every_compared_idea_has_a_row_of_costs(self):
        blocks = f"**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}\n"
        self.check_reply(blocks, "- What each would take: under ||Work|")
        self.check_reply(blocks + self.ROWS.rsplit("|**2", 1)[0], "- What each would take")
        self.check_reply(blocks + self.ROWS.replace("|Money to run it", ""), "- What each would take")
        for free in ("None", "$0", "No extra cost"):
            self.check_reply(blocks + self.ROWS.replace("A warning|Unknown|Unknown", f"A warning|Unknown|{free}"),
                             "- 2 Keep typing: it needs work")

    def test_ideas_offered_on_one_line_still_need_paragraphs(self):
        self.check_reply("**Pick one**\n- **1 Keep current**: no new work.\n- **2 Keep typing**: write sooner.\n",
                         "- 1 Keep current: put", "- 2 Keep typing: put", "- What each would take")

    def test_other_replies_need_no_account(self):
        self.check_reply("Pick one to dig into, or tell me something new.\n\n- **1 Keep current**\n- **2 Keep typing**\n")
        self.check_reply("**2 Keep typing**\nIt may fail.\n")
        self.check_reply("Not saved to CONSTRAINTS.md. Other efforts may miss it.\n")
        self.check_reply("Pending trial: [Keep typing](#photo): does it hold? [demo](./prototype-photo.html)\n")
        self.check_reply("**1 Keep current** is safe. **2 Keep typing** may fail.\n")
        self.check_reply("- **1 Keep current**: waits on research.\n- **2 Keep typing**: not tried yet.\n")
        self.check_reply("**Seat a party**\n- **Problem:** hosts wait.\n- **Outcome:** seated.\n"
                         "- **Approach:** open\n- **Trial:** none\n")

    def test_machine_made_marks_are_listed(self):
        self.check_reply("Waits drop \u2192 fewer lost digits \u2014 good.\n", "- signs to write as words: \u2014 \u2192")
        self.check_reply("**Catch:** it still locks.\n- **Gain:** faster.\n", "- lead-ins to turn into sentences")
        self.check_reply("Nothing to build. Catch: you still wait.\n", "- lead-ins to turn into sentences")
        self.check_reply("I'd try **1 Lower Risk: ask in Node.js**.\n", ideas={"Keep current": "Lower Risk: ask in Node.js"})
        self.check_reply("I'd try **1 Photo \u2192 link**.\n", ideas={"Keep current": "Photo \u2192 link"})
        self.check_reply("**What's unknown**\nNobody timed it, so I'd check.\n")

    def test_wording_is_left_to_the_writer(self):
        account = f"**Pick one**\n\n**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{{}}\n{self.ROWS}"
        guess = self.check_reply(account.format(self.BLOCK.replace("You can't write yet", "It would start at once")),
                                 "- 2 Keep typing: the reader's problem today")
        self.assertNotIn("NOT READY", guess)
        self.assertIn("leave", guess)
        sure = self.check_reply(account.format(self.BLOCK).replace("|**2 Keep typing**|A warning", "|a|A warning"),
                                "- What each would take")
        self.assertIn("NOT READY TO SEND", sure)
        self.assertNotIn("Your first words are", sure)
        risk = self.check_reply(account.format("You wait for a link. This could remove that wait. Typing stays locked.\n"),
                                "- 2 Keep typing: what could go wrong")
        self.assertIn("NOT READY TO SEND", risk)
        later = self.check_reply(f"**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}\n", "- What each would take")
        self.assertNotIn("NOT READY", later)
        self.assertIn("earlier reply", later)
        alone = self.check_reply("I'd combine 2 + 1.\n", "- line 1: 2, 1")
        self.assertIn("NOT READY TO SEND while", alone)

    def test_problem_comes_first(self):
        account = f"**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{{}} The rest stays the same. A photo might vanish.\n\n{self.ROWS}"
        for opening in ("You could lose your train of thought while a photo uploads.", "This screen locks for six seconds today.",
                        "You can't share any sooner.", "You could edit the wrong person's number."):
            self.check_reply(account.format(opening))
        for opening in ("You could write through the whole upload.", "Typing unlocks at once, which serves your goal.",
                        "This would show it.", "This shows the photo.", "This is the only idea that removes the lock."):
            with self.subTest(opening=opening):
                self.check_reply(account.format(opening), "- 2 Keep typing: the reader's problem today as its first sentence")

    def test_plain_words_for_what_stays_are_enough(self):
        for stays in ("The button works exactly as it does now.", "The page looks as it does today.", "Nothing else changes."):
            body = f"You can't write yet. {stays} If you close early the photo may be lost.\n"
            self.check_reply(f"**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{body}\n{self.ROWS}")
        self.check_reply(f"**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}\n"
                         + self.ROWS.replace("|**1 Keep current**|None", "|**1 Keep current**|Leave it as it is"))

    def test_an_empty_draft_is_not_ready(self):
        self.assertIn("NOT READY", self.check_reply("\n", "- the reply is empty"))

    def test_clipped_notes_are_listed(self):
        self.check_reply("There's one catch: closing early could lose the photo.\n")
        self.check_reply("Would you rather accept: a lock, or some risk?\n")
        self.check_reply("May is our busiest month.\n")
        self.check_reply("Says what gets saved. Might feel odd beside Phone.\n", "- notes to write as whole sentences")
        self.check_reply("Fewer stray matches, same box.\n", "- notes to write as whole sentences")
        self.check_reply("It says what gets saved. No one minds. May I time it?\n- Not tested yet\n| a | Same box |\n")
        self.check_reply("No pick is needed yet. Fewer contacts get written. Still, I'd wait.\n")

    def test_compared_waits_are_drawn(self):
        account = f"\n**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}\n{self.ROWS}"
        table = ("| | Right away | After 6 seconds | After 8 seconds |\n|---|---|---|---|\n"
                 "| 1 Keep current | You can't type | You can type | Same as before, you can share |\n"
                 "| 2 Keep typing | You can type | You can type | You can share |\n")
        for waits in ("Type at 6s, share at 8s.\n", "six seconds, then an 8-second link\n"):
            with self.subTest(waits=waits):
                self.check_reply(waits + account, "- waits")
                self.check_reply(waits + "```\n0s |locked| 6s |type| 8s\n```\n" + account, "- waits")
                self.check_reply(waits + table + self.FAILS + "\nUnknown: the cost.\n" + account)
                self.check_reply(waits + "| Idea | Type | Link |\n|---|---|---|\n| a | 6s | 8s |\n" + account, "- waits")
                self.check_reply("- 1 Keep current: today.\n- 2 Keep typing: new.\n\n" + waits, "- waits")
                self.check_reply(waits + "**2 Keep typing** frees you.\n")
        self.check_reply("A 6-second lock.\n" + self.WAITS + self.FAILS)
        for waits in ("20 minutes today and 5 minutes", "5 min today and 2 min", "two hours today and one hour"):
            self.check_reply(f"Guests wait {waits} with paging.\n" + account, "- waits")
        for other in ("You wait one minute, 30 seconds.", "It needs a second look after 6 seconds.",
                      "It takes 30 minutes to build, or 45 minutes to build with tests."):
            self.check_reply(other + "\n" + account)

    def test_a_missing_pair_is_named(self):
        pair = "|1 Keep current + 3 Faster link|You can type|You can type|\n"
        ideas = {"Link: fast: Ref: 3. Quick.": "Faster link: Ref: 3. Ask."}
        rest = (f"{self.FAILS}\nUnknown: the cost.\n\n**Pick one**\n\n**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}\n"
                f"**Extras**\n\n**3 Faster link**\n{self.BLOCK}\n{self.ROWS}|**3 Faster link**|Ask|Unknown|Unknown|Unknown|\n")
        rows = self.WAITS + "|2 Keep typing|You can type|You can type|\n|3 Faster link|You can't type|You can type|\n"
        self.check_reply(rows + rest, "- waits table: add a row for each pair", ideas=ideas)
        self.check_reply(rows + pair + rest, "- waits table: no row for 2 Keep typing with 3 Faster link", ideas=ideas)
        self.check_reply(rows + pair.replace("1 Keep current", "2 Keep typing") + rest, ideas=ideas)
        self.check_reply(self.WAITS + self.FAILS + "\nExtras can wait until spring.\n")

    def test_a_decision_without_waits_needs_no_rows(self):
        ideas = {"Link: fast: Ref: 3. Quick.": "Say Add: Ref: 3. Word.\n- [raw] Say Attach: Ref: 4. Word."}
        costs = self.ROWS + "|3 Say Add|A label|Unknown|Unknown|Unknown|\n|4 Say Attach|A label|Unknown|Unknown|Unknown|\n"
        waits = self.WAITS + "|2 Keep typing|You can type|You can type|\n" + self.FAILS + "\nUnknown: the cost.\n\n"
        first = f"## Pick one\n\n**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}\n"
        second = f"## Pick one\n\n**3 Say Add**\n{self.BLOCK}\n**4 Say Attach**\n{self.BLOCK}\n"
        self.check_reply(waits + first + second + costs, ideas=ideas)
        own = self.WAITS.replace("1 Keep current", "3 Say Add")
        self.check_reply(waits + first + own + "\n" + second + costs,
                         "- waits table: add a row for each of these alone: 4 Say Attach", ideas=ideas)

    def test_wait_cells_say_what_the_reader_can_do(self):
        table = "||Right away|After 6 seconds|\n|---|---|---|\n|**1 Keep current**|No typing, no link|You can type|\n"
        self.check_reply(table + self.FAILS, "- cells of the waits table: say what you can and can't do then, instead of No typing")

    def test_each_compared_idea_has_its_own_row_of_waits(self):
        head = self.WAITS
        rest = f"{self.FAILS}\nUnknown: the cost.\n\n**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}\n{self.ROWS}"
        self.check_reply(head + "|**2. Keep typing** alone|You can type|You can type|\n" + rest)
        self.check_reply(head + "|**1 Keep current** + **2 Keep typing**|You can type|You can type|\n" + rest,
                         "- waits table: add a row for each of these alone: 2 Keep typing")

    def test_unknowns_sit_directly_below_the_waits(self):
        table = self.WAITS + self.FAILS + "\n"
        block = f"**1 Keep current**\n{self.BLOCK}\n"
        self.check_reply(table + "Times are made up.\n\n**Unknown**\n- the cost\n\n" + block)
        self.check_reply(table + block + "**Unknown**\n- the cost\n", "- Unknown")

    def test_waits_say_what_a_failure_leaves(self):
        table = self.WAITS
        self.check_reply(table + self.FAILS)
        self.check_reply(table + "\nIf it fails you get no link.\n", "- after the waits table")
        self.check_reply(table + "\nThe times are made up.\n")

    def test_reply_uses_no_technical_names(self):
        for line in ("Saved in `.scratch/ideas/ideas.md`.\n", "The lock is at `index.html:99`.\n",
                     "It lives in app.tsx.\n", "Export data.csv first.\n",
                     "Use the save behind /fixed.\n", "Each write pauses 50 ms.\n"):
            with self.subTest(line=line):
                self.check_reply(line, "- names a shop owner won't know")
        self.check_reply("Pick and/or park it, 24/7, at 60 s/day on a typical day.\n")
        self.check_reply("Resume: `/starterkit:brainstorm .scratch/ideas/`\n")

    def test_big_idea_gives_its_size_and_first_step(self):
        reply = f"**1 Keep current**\n{self.BLOCK}\n**2 Keep typing**\n{self.BLOCK}"
        big = {"Edit.": "Edit. Size: big, a new state. First step: count closes."}
        costs = "\n\n" + self.ROWS
        self.check_reply(reply + costs, "- 2 Keep typing: big, first step", ideas=big)
        self.check_reply(f"**2 Keep typing**\n{self.BLOCK}", "- 2 Keep typing: big, first step", ideas=big)
        self.check_reply(reply + "It's a big job, so the first step is counting closes.\n" + costs, ideas=big)

    def test_daily_total_says_how_to_check_it(self):
        for total in ("Saves 60 s/day.\n", "At 30 edits a day that could save a minute.\n", "That could save one minute a day.\n", "x30 = 30 s per day\n",
                      "This could save an hour a day.\n"):
            with self.subTest(total=total):
                self.check_reply(total, "- daily total")
                self.check_reply(total + "Next check: count and time a typical day's edits.\n")
        self.check_reply("Hosts call twice a day.\n")
        self.check_reply("You're open 10 hours a day.\n")

    def test_the_format_the_skill_shows_passes_its_own_check(self):
        shown = (CHECK.parent.parent / "REPLY.md").read_text(encoding="utf-8")
        table, block = (part.split("```")[0] for part in shown.split("```md\n")[1:3])
        first, second = (block.replace("<label>", label) for label in ("1 Keep current", "2 Keep typing"))
        row = table.splitlines()[-1]
        table = table.replace(row, row.replace("<label>", "1 Keep current") + "\n" + row.replace("<label>", "2 Keep typing"))
        self.check_reply(f"{table}{self.FAILS}\n**What's unknown**\nHow long 4 seconds feels.\n\n{first}\n{second}\n{self.ROWS}")


if __name__ == "__main__":
    unittest.main()
