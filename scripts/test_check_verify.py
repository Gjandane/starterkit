"""Tests for the builder skill's Verify record check, through its command line.
Usage: python scripts/test_check_verify.py
Covers: skills/engineering/builder/scripts/check_verify.py
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills/engineering/builder/scripts/check_verify.py"
# A commit hook's GIT_DIR would point the fixture's git commands at this repo.
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
FAILURES = []
STEP = "- `node --test` passes, with a test that fails when `ship` changes its input."
GOOD = '  - "passes": "pass 6, fail 0" (`node --test`) [shown]'


def run(*args, stdin=None, cwd=None):
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True,
                          text=True, encoding="utf-8", input=stdin, cwd=cwd, env=ENV)
    return done.returncode, done.stdout, done.stderr


def ticket(*lines, label="**Verify:**", after="## Build notes\n\nnone\n"):
    return "# 01: Ship\n\n- [x] A criterion\n\n%s\n\n%s\n\n%s" % (label, "\n".join(lines), after)


def check(name, text, code, *wanted):
    got, out, err = run("-", stdin=text)
    missing = [w for w in wanted if w not in out + err]
    if got != code or missing:
        FAILURES.append(name)
        print("FAIL %s: exit %s, wanted %s, missing %s\n%s%s" % (name, got, code, missing, out, err))


# Complete records.
post_merge = "- Walk every Post-merge review row. Cases: [local] [external] [cleanup]"
local = '  - [local] "Reopen A": "A reopened" (trace.md) [shown]'
external = '  - [external] "Leave A open": "A remains open" (trace.md) [shown]'
cleanup = '  - [cleanup] "Keep branch": "branch retained" (trace.md) [shown]'
check("summary skips two cases", ticket(post_merge, GOOD, local, local), 1,
      "missing case [external]", "missing case [cleanup]")
check("all cases", ticket(post_merge, local, external, cleanup), 0, "ok   step 1")
check("case belongs to its step", ticket(post_merge, local, external, STEP, cleanup), 1,
      "missing case [cleanup]")
check("case needs evidence", ticket(post_merge, local, external, '  - [cleanup] "Keep branch": "yes"'),
      1, "no (source)", "missing case [cleanup]")
check("malformed list", ticket("- Walk rows. Cases: [local] external", local), 1, "invalid case list")
check("canonical line", ticket(STEP, GOOD), 0, "ok   step 1", "pass 6, fail 0", "[shown]")
check("quotes inside clause and words", ticket(STEP,
      '  - "prints "Optional:" beside it": "Expected "actual" not to equal" (`node --test`, on the mutant) [shown]'), 0)
check("several clauses and a labelled line", ticket(STEP,
      '  - "one", "two": "both lines" (log line 13) [shown]', '  - Story 3: "three": "the line" (SKILL.md:40) [shown]'), 0)
check("text after the source", ticket(STEP, '  - "a": "x" (a.md:2); read on to b.md, which adds nothing. [shown]'), 0)
check("silent step and absence", ticket(STEP, '  - "no output": `exit 0, no output` (`make lint`) [shown]',
      '  - "no label": `grep -c Label out.txt` printed 0, exit 1 (run after the drive) [shown]'), 0)
check("notes and traces beside a record", ticket(STEP, GOOD, "", "  Trace, open Prerequisite:",
      "  - Requested path: step 2, then the stop."), 0)
check("words on a continuation line", ticket(STEP, '  - "passes":', '    "pass 6"', "    (`node --test`) [shown]"), 0)
check("record at the left margin", ticket(STEP, GOOD.strip()), 0)
check("heading, numbered step", ticket("1. Run it", GOOD, label="## Verify"), 0)
check("step on the label line", ticket(GOOD, label="**Verify:** run `node --test`"), 0)
check("fenced output is not a record", ticket(STEP, GOOD, "", "  ```", '  - "raw"', "  ## Verify", "  ```"), 0)
check("issue body, then its comment", ticket(STEP, after="## Comments\n\n" + ticket(STEP, GOOD)), 0)
check("a mark added to a repeated step", ticket(STEP, after=ticket(STEP + " (partial: a stub)", GOOD)), 0)
check("later sections are not steps", ticket(STEP, GOOD, after="## Acceptance criteria\n\n- [ ] Not a step\n"), 0)

# Missing or incomplete records.
unreviewed = GOOD.replace(" [shown]", "")
check("form alone cannot close", ticket(STEP, unreviewed), 1, "missing verdict", "passes")
check("another clause lacks a verdict", ticket(STEP, GOOD, unreviewed.replace("passes", "mutant")),
      1, "missing verdict", "mutant")
check("another case lacks a verdict", ticket(post_merge, local, external, cleanup.replace(" [shown]", "")),
      1, "missing verdict", "[cleanup]")
check("verdict inside evidence", ticket(STEP, unreviewed.replace("pass 6", "[shown]")), 1, "missing verdict")
check("duplicate verdict hides bad total", ticket(STEP, '  - "total": "1 + 2 = 8" (calculation) [shown] [shown]'),
      1, "duplicate verdict")
check("negative verdict", ticket(STEP, '  - "passes": not shown, no output'), 1, "unmet")
check("cleared caller trace", ticket(STEP, '  - [single] "Check ordered runs":'), 1, "no copied words")
check("nothing beneath", ticket(STEP, "- Read the header.", GOOD), 1, "FAIL step 1", "no record line", "ok   step 2",
      "1 of 2", "ISSUE-WORK.md", '"<clause>"')
check("record kept in Build notes", ticket(STEP, after="## Build notes\n\n" + GOOD.strip()), 1, "no record line")
history = '## Repair history\n\n  - "passes": "focused pass" (replay.log:1)'
check("focused pass alone", ticket(STEP, after=history), 1, "FAIL step 1", "no record line")
if run("-", stdin=ticket(STEP, GOOD, after=history)) != run("-", stdin=ticket(STEP, GOOD)):
    FAILURES.append("repair history changed the Verify report")
    print("FAIL repair history changed the Verify report")
check("bare pass", ticket(STEP, "  - Read it. Pass."), 1, "notes beneath it")
check("words with no clause", ticket(STEP, GOOD, '  - "tests 6 / pass 6" (`node --test`) [shown]'), 1, "no clause")
check("clause still empty", ticket(STEP, GOOD, '  - "fails when ship changes its input":'), 1, "no copied words")
check("explanation for words", ticket(STEP, '  - "no label": none in the answer (line 13)'), 1, "no copied words")
check("only a source", ticket(STEP, '  - "passes": (`node --test`) [shown]'), 1, "no copied words")
check("no source", ticket(STEP, '  - "passes": "total(lines) ran (twice)"'), 1, "no (source)")
check("claim label for a source", ticket(STEP, '  - "passes": "it would pass" (inferred)'), 1, "claim label")
check("unmet clause", ticket(STEP, GOOD, '  - "fails": UNMET, "pass 6" (`node --test`) [shown]'), 1, "unmet")
check("base failure with both runs", ticket(STEP + " (base failure: ship.test)",
      '  - "fails the same way on the base": "not ok 3 ship" and "not ok 3 ship" (`node --test`, base 1a2b3c) [shown]'), 0)
check("copied words that open with not run", ticket(STEP, '  - "reports it": "not run: no device" (out.log:4) [shown]'), 0)
check("marked step with no evidence", ticket(STEP + " (base failure: ship.test)"), 1, "no record line")

# A clause that stops before a conjunction leaves the rest of its sentence owed.
RULE = "- [x] A gift card pays for one order and never covers the delivery fee. Refunds return to the card."
HALF = '  - "A gift card pays for one order": "order 1 paid" (`node --test`) [shown]'
REST = '  - "never covers the delivery fee": "fee still due" (`node --test`) [shown]'


def ruled(*records):
    return ticket("- Pay by card.", *records).replace("- [x] A criterion", RULE)


check("clause cut before its unmet half", ruled(HALF), 1, "clause cut short", '"and never covers the delivery fee"')
check("the rest has its own line", ruled(HALF, REST), 0, "ok   step 1")
check("the rest with its conjunction", ruled(HALF, REST.replace('"never', '"and never')), 0, "ok   step 1")
check("the rest with a capital", ruled(HALF, REST.replace('"never', '"Never')), 0, "ok   step 1")
check("spec named on standard input", "**Spec:** `docs/specs/0001-cards.md`\n\n" + ruled(HALF, REST), 0, "ok   step 1",
      "note: cannot read the spec docs/specs/0001-cards.md")
check("the rest inside a longer clause", ruled(HALF, REST.replace("delivery fee", "delivery fee. Refunds return to the card")), 0)
WHOLE = HALF.replace('order"', 'order and never covers the delivery fee"', 1)
for name, was, now in (("a changed word", "never covers", "seldom covers"), ("a changed mark", "one order", "'one' order"), ("a dropped word", "the delivery fee", "delivery fee")):
    check(name + " inside a clause", ruled(WHOLE.replace(was, now)), 1, "differs from its sentence", "A gift card pays for one order")
check("a label after a copied sentence", ruled(WHOLE.replace('fee"', 'fee: first order"', 1)), 0)
check("a result in the builder's own words", ruled(WHOLE, '  - "The second order has to be paid in another way": "declined" (`node --test`) [shown]'), 0)
check("whole sentence", ruled(HALF.replace("order\"", "order and never covers the delivery fee.\"", 1)), 0)
check("the rest on another step", ticket("- Pay by card.", HALF, STEP, REST).replace("- [x] A criterion", RULE), 1,
      "FAIL step 1", "clause cut short", "ok   step 2")
check("the rest owned by another ticket", ruled(HALF, REST.replace('"fee', 'owned by 04, "fee')), 0, "ok   step 1")
check("short phrase", ruled(HALF.replace("A gift card pays for one order", "A gift card")), 0, "ok   step 1")
check("phrase from inside the sentence", ruled(HALF.replace("A gift card pays for", "pays for just").replace("just one", "one")), 0)
check("cut in a Build note", ticket(STEP, GOOD, HALF, after="## Build notes\n\n" + RULE), 0, "ok   step 1")

# A closed ticket keeps no unticked box.
OPEN = ticket(STEP, GOOD).replace("- [x] A criterion", "**Status:** resolved\n\n- [x] A criterion\n- [ ] Clean result shown")
check("resolved with an unticked box", OPEN, 1, "FAIL status", "- [ ] Clean result shown")
check("plain Status line, done", OPEN.replace("**Status:** resolved", "Status: done"), 1, "FAIL status")
check("open ticket with an unticked box", OPEN.replace("resolved", "ready-for-agent"), 0, "ok   step 1")
QUOTED = [GOOD, '  - "A criterion": "pass 6" (`node --test`) [shown]', '  - "Clean result shown.": "clean" (`node --test`) [shown]']
check("resolved, every box ticked", OPEN.replace("- [ ]", "- [x]").replace(GOOD, "\n".join(QUOTED)), 0, "ok   step 1")
check("unticked box inside a fence", OPEN.replace("- [ ] Clean result shown", "```\n- [ ] Clean result shown\n```").replace(
      GOOD, "\n".join(QUOTED)), 0)

# A closed ticket keeps no ticked criterion that no record copies: every step can pass while one was never looked at.
WIDE = "The setup page and the help text name the new limit."
def closed(*records, criterion=WIDE):
    return ticket(STEP, QUOTED[0], QUOTED[1], *records).replace(
        "- [x] A criterion", "**Status:** resolved\n\n- [x] A criterion\n- [x] " + criterion)


check("ticked criterion with no record", closed(), 1, "FAIL criteria", "- [x] " + WIDE, "ok   step 1")
check("open ticket with the same gap", closed().replace("resolved", "ready-for-agent"), 0, "ok   step 1")
check("criterion copied by a record", closed('  - "%s": "limit: 5" (help.md:3) [shown]' % WIDE), 0)
check("criterion split over two lines", closed('  - "The setup page and the help text": "limit" (a.md:1) [shown]',
                                               '  - "name the new limit": "limit: 5" (a.md:2) [shown]'), 0)
check("one sentence of a longer criterion", closed('  - "It keeps the old limit in old projects.": "limit: 3" (a.md:1) [shown]',
                                                   criterion="It keeps the old limit in old projects. " + WIDE), 0)
check("criterion copied only in a Build note", closed().replace("none", '- "%s": "limit: 5" (help.md:3)' % WIDE), 1, "FAIL criteria")
check("ticked Verify step is no criterion", closed('  - "%s": "limit: 5" (help.md:3) [shown]' % WIDE).replace(STEP, "- [x]" + STEP[1:]), 0)

# A closed ticket whose note tells of a failed run says how the failure was settled.
VARIED = "  - Varied: `[uncommitted]` failed 2 checks in one full run before the last fix (uncommitted.log)."
CLOSED = ticket(STEP, *QUOTED[:2], VARIED).replace("- [x] A criterion", "**Status:** resolved\n\n- [x] A criterion")
check("failed run, no repair history", CLOSED, 1, "FAIL repairs", "Repair history", "failed 2 checks")
check("intermittent test, no repair history", CLOSED.replace("failed 2 checks", "was intermittent"), 1, "FAIL repairs")
check("failed run with its repair history", CLOSED + "\n## Repair history\n\n- `[uncommitted]`: fixed, 0 of 50 failed.\n", 0, "ok   step 1")
check("failed run as a base failure", CLOSED.replace(STEP, STEP + " (base failure: ship.test)"), 0, "ok   step 1")
check("failed run on an open ticket", CLOSED.replace("resolved", "ready-for-agent"), 0, "ok   step 1")
check("a note that nothing failed", CLOSED.replace(VARIED, "  - 0 of 10 runs alone and 0 of 40 at once failed. None failed later."), 0, "ok   step 1")
check("a record that quotes a failure", CLOSED.replace(VARIED, '  - "fails when ship changes": "1 test failed" (`node --test`, on the mutant) [shown]'), 0)

# Nothing to check.
check("no Verify label", "# 01\n\n- [x] done\n", 2, "no step found")
check("label with no steps", ticket(""), 2, "no step found")

with tempfile.TemporaryDirectory() as tmp:
    def git(*args):
        subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       check=True, capture_output=True, env=ENV)

    def expect(name, got, code, wanted):
        if got[0] != code or wanted not in got[1] + got[2]:
            FAILURES.append(name)
            print("FAIL %s: %s" % (name, got))

    sub = Path(tmp) / "my app"
    path = sub / "issues" / "01.md"
    path.parent.mkdir(parents=True)
    path.write_text(ticket(STEP), encoding="utf-8")
    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("commit", "-qm", "open")
    git("checkout", "-qb", "work")
    path.write_text(ticket(STEP, GOOD), encoding="utf-8")
    git("commit", "-qam", "close")
    git("checkout", "-q", "main")

    local_record = GOOD.replace("`node --test`", "../evidence/results.txt")
    path.write_text(ticket(STEP, local_record), encoding="utf-8")
    expect("missing local evidence", run(str(path)), 1, "cannot read local evidence")
    (sub / "evidence").mkdir()
    (sub / "evidence/results.txt").write_text("pass 6, fail 0", encoding="utf-8")
    expect("local evidence restored", run(str(path)), 0, "ok   step 1")
    path.write_text(ticket(STEP), encoding="utf-8")
    expect("file on disk", run(str(path)), 1, "no record line")
    expect("branch, absolute path", run(str(path), "--rev", "work"), 0, "ok   step 1")
    expect("new proof on branch", run(str(path), "--rev", "work", "--base", "main"), 0, "ok   step 1")
    expect("old proof reused", run(str(path), "--rev", "work", "--base", "work"), 1, "stale")
    path.write_text(ticket(STEP, unreviewed), encoding="utf-8")
    git("commit", "-qam", "unreviewed")
    path.write_text(ticket(STEP, GOOD), encoding="utf-8")
    expect("adding a verdict cannot refresh inherited proof", run(str(path), "--base", "main"), 1, "stale")
    path.write_text(ticket(STEP, GOOD, GOOD.replace("passes", "new check")), encoding="utf-8")
    expect("new proof beside stale proof", run(str(path), "--base", "work"), 1, "stale")
    path.write_text(ticket(STEP, GOOD.replace("node --test", "node --test, run 2")), encoding="utf-8")
    expect("same output from fresh run", run(str(path), "--base", "work"), 0, "ok   step 1")
    path.write_text(ticket(STEP), encoding="utf-8")
    expect("branch, path from a subfolder", run("issues/01.md", "--rev", "work", cwd=sub), 0, "ok   step 1")
    expect("unknown branch", run(str(path), "--rev", "gone"), 2, "gone")
    expect("option for a branch", run(str(path), "--rev=--all"), 2, "not a branch")
    expect("missing file", run(str(sub / "none.md")), 2, "cannot read")

    # The same rule reads the linked spec, from disk or from the branch.
    spec = sub / "specs" / "0001-cards.md"
    spec.parent.mkdir()
    spec.write_text("# Cards\n\n" + RULE.replace("[x] ", "").replace("one order", "`one`\n  order"), encoding="utf-8")
    for link in ("**Spec:** [0001: Cards](../specs/0001-cards.md)", "[Spec 0001](../specs/0001-cards.md#cards) and more"):
        path.write_text(link + "\n\n" + ticket(STEP, HALF), encoding="utf-8")
        expect("cut from the spec", run(str(path)), 1, "clause cut short")
        path.write_text(link + "\n\n" + ticket(STEP, HALF, REST), encoding="utf-8")
        expect("spec sentence covered", run(str(path)), 0, "ok   step 1")
    path.write_text(link + "\n\n" + ticket(STEP, HALF), encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "cut")
    spec.unlink()
    expect("cut from the spec on the branch", run(str(path), "--rev", "main"), 1, "clause cut short")
    expect("spec missing", run(str(path)), 0, "note: cannot read the spec ../specs/0001-cards.md")

    # An issue body names its spec by the path from the repo root.
    spec = Path(tmp) / "docs" / "my specs" / "0002-cards.md"
    spec.parent.mkdir(parents=True)
    spec.write_text("- " + RULE[6:], encoding="utf-8")
    path.write_text("**Spec:** `docs/my specs/0002-cards.md`\n\n" + ticket(STEP, HALF), encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "root spec")
    expect("spec from the repo root", run(str(path)), 1, "clause cut short")
    expect("spec from the repo root on the branch", run(str(path), "--rev", "main"), 1, "clause cut short")
    with tempfile.TemporaryDirectory() as away:
        comment = Path(away) / "comment.md"
        comment.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        expect("comment file outside the repo", run(str(comment), cwd=sub), 1, "clause cut short")
    for far in ("Q:/specs/0001-cards.md", "//host/share/0001-cards.md"):
        path.write_text("**Spec:** [0001](%s)\n\n" % far + ticket(STEP, HALF), encoding="utf-8")
        git("commit", "-qam", "far spec")
        expect("spec on another drive", run(str(path), "--rev", "main"), 0, "note: cannot read the spec " + far)
    path.write_text("**Spec:** #12\n\n" + ticket(STEP, HALF), encoding="utf-8")
    expect("spec line with no file", run(str(path)), 0, "note: cannot read the spec #12")

    # Copied words are looked up in their cited file.
    log = sub / "evidence" / "01-audit.out"
    log.parent.mkdir(exist_ok=True)
    log.write_text('Assumed goal - a shopkeeper bills it.\nSaved {"rows":1} to .scratch/a/ideas.md\n'
                   "Folder: /tmp/v01/p3-a\nNothing important surfaced.\n", encoding="utf-8")
    quoted = sub / "issues" / "02.md"

    def words(*records):
        quoted.write_text(ticket(STEP, *records), encoding="utf-8")
        return run(str(quoted))

    CITE = "(../evidence/01-audit.out) [shown]"
    expect("quote in its file", words('  - "goal": "Assumed goal — a shopkeeper" ' + CITE), 0, "ok   step 1")
    expect("quote not in its file", words('  - "goal": "Assumed goal" and "Walkthrough saved" opens it ' + CITE),
           1, '"Walkthrough saved" not in')
    expect("elided quote", words('  - "goal": "Assumed goal ... bills it." ' + CITE), 0, "ok   step 1")
    expect("placeholder in a quote", words('  - "seeds": "Folder: /tmp/v01/p<n>-<c>" ' + CITE), 0, "ok   step 1")
    expect("escaped quotes", words('  - "saved": "Saved {\\"rows\\":1}" ' + CITE), 0, "ok   step 1")
    expect("a command's own quotes", words('  - "absent": `grep -c "Walkthrough saved"` printed 0 ' + CITE),
           0, "ok   step 1")
    expect("lead-in quote", words('  - "stops": after "Pass on those, I am done.": "Nothing important" ' + CITE),
           0, "ok   step 1")
    expect("misquote after a lead-in quote", words('  - "stops": after "yes": "Nothing urgent" ' + CITE),
           1, '"Nothing urgent" not in')
    expect("placeholder with a wrong fixed part", words('  - "seeds": "Folder: /tmp/v02/p<n>-<c>" ' + CITE),
           1, "/tmp/v02/p")
    expect("quote after a code span", words('  - "goal": `cat out` shows "Assumed aim" ' + CITE),
           1, '"Assumed aim" not in')
    expect("source names no file", words('  - "passes": "pass 7, fail 0" (`node --test`, seed run) [shown]'),
           0, "ok   step 1")

    # A cited log that is not there proves nothing. A command that writes one is still a command.
    GONE = '  - "passes": "pass 6, fail 0" (../evidence/gone.log:3) [shown]'
    expect("cited log missing", words(GONE), 1, "cannot read the log ../evidence/gone.log")
    expect("second cited log missing", words(GONE.replace("(..", "(`node --test`, ..")), 1, "cannot read the log")
    expect("command that names a log", words(GONE.replace("(../evidence/gone.log:3)", "(`node --test > gone.log`)")),
           0, "ok   step 1")
    git("add", "-A")
    git("commit", "-qm", "quotes")
    log.with_name("gone.log").write_text("pass 6, fail 0\n", encoding="utf-8")
    spaced = GONE.replace("gone.log", "test run.log")
    expect("missing spaced log", words(spaced), 1, "cannot read the log ../evidence/test run.log")
    expect("missing local log", words(GONE.replace("../evidence/gone.log", "test run.log")), 1, "cannot read")
    log.with_name("test run.log").write_text("pass 6, fail 0\n", encoding="utf-8")
    expect("read spaced log", words(spaced), 0, "ok   step 1")
    expect("spaced log contradicts quote", words(spaced.replace("pass 6", "pass 7")), 1, "not in")
    expect("cited log on disk", words(GONE), 0, "ok   step 1")
    words(GONE)
    git("add", "my app/issues/02.md")
    git("commit", "-qm", "close without its log")
    expect("cited log left out of the commit", run(str(quoted), "--rev", "main"), 1, "cannot read the log")
    git("add", "-A")
    git("commit", "-qm", "add the log")
    expect("cited log in the commit", run(str(quoted), "--rev", "main"), 0, "ok   step 1")

    # A quote that stops right before its source's caveat hides the caveat.
    log.with_name("reader.log").write_text(
        "| [folder] | SAME | none\n| [design] | SAME, with two edge notes |\n"
        "all rows passed but one was skipped\nreply saved\nreply saved, except the letter\n"
        "VERDICT, except case 4\n12 tests passed, with 0 failures\n    return load(path)\nexcept ValueError:\n"
        "The reply is saved. But the letter moved.\n", encoding="utf-8")

    def reader(*quotes):
        return words('  - "same": %s (../evidence/reader.log) [shown]' % " and ".join('"%s"' % q for q in quotes))
    expect("caveat after a comma", reader("| [design] | SAME"), 1, 'stops before its caveat: ", with two edge notes')
    expect("caveat without a comma", reader("all rows passed"), 1, 'stops before its caveat: "but one was skipped')
    expect("caveat copied", reader("| [design] | SAME, with two edge notes"), 0, "ok   step 1")
    expect("caveat in the next quote", reader("| [design] | SAME", "with two edge notes"), 0, "ok   step 1")
    expect("caveat beside its own source", words('  - "same": "| [design] | SAME" (../evidence/reader.log), "with two edge '
           'notes" (../evidence/reader.log) [shown]'), 0, "ok   step 1")
    expect("caveat after a short quote", reader("VERDICT"), 1, 'stops before its caveat: ", except case 4')
    for fine in ("12 tests passed", "return load(path)", "The reply is saved."):
        expect("no caveat after " + fine, reader(fine), 0, "ok   step 1")
    expect("no caveat there", reader("| [folder] | SAME"), 0, "ok   step 1")
    expect("the same words also stand alone", reader("reply saved"), 0, "ok   step 1")

    # A result belongs to the exact input that produced it, even in a shared log.
    capture = log.with_name("greeting.log")
    capture.write_text("$ node greet.js Ada --upper\nHELLO, ADA!\n"
                       "$ node greet.js Ada 7 --upper\nHELLO, ADA 7!\n", encoding="utf-8")
    pair = '  - "upper": `node greet.js Ada 7 --upper` -> "HELLO, ADA!" (capture: ../evidence/greeting.log) [shown]'
    expect("other input", words(pair), 1, "input/output mismatch")
    expect("missing capture", words(pair.replace("greeting.log", "missing.log")), 1, "missing.log")
    expect("right input", words(pair.replace("ADA!", "ADA 7!")), 0, "ok   step")
    expect("empty bullet", words(pair.replace("ADA!", "ADA 7!"), "  - "), 0, "ok   step")
    expect("wrong total", words('  - "total": "2 x 1250 + 1 x 500 = 2500" (calculation) [shown]'), 1, "3000")
    expect("right total", words('  - "total": "2 x 1250 + 500 = 3000" (calculation) [shown]'), 0, "ok   step")
    expect("bad formula", words('  - "total": "price = 12" (calculation) [shown]'), 1, "calculation")
    expect("quote bound to its own source",
           words('  - "a": "pass 7, fail 0" (`node --test`) and "Nothing important" ' + CITE,
                 pair.replace("ADA!", "ADA 7!")), 0, "ok   step 1")
    git("add", "-A")
    git("commit", "-qm", "evidence")
    capture.write_text("rewritten\n", encoding="utf-8")
    log.write_text("rewritten\n", encoding="utf-8")
    expect("file read from the branch", run(str(quoted), "--rev", "main"), 0, "ok   step 1")
    expect("file read from disk", run(str(quoted)), 1, '"Nothing important" not in')
    expect("capture read from disk", run(str(quoted)), 1, "input/output mismatch")

# A closed ticket carries its Build notes.
bare = "**Status:** resolved\n\n" + ticket(STEP, GOOD, '  - "A criterion": "shown here" (`node --test`) [shown]', after="")
check("closed without Build notes", bare, 1, "FAIL notes", "## Build notes")
check("closed with Build notes", bare + "\n## Build notes\n\nnone\n", 0)
check("closed with empty Build notes", bare + "\n## Build notes\n\n## Comments\n\nhi\n", 1, "FAIL notes")
check("open without Build notes", bare.replace("resolved", "ready-for-agent"), 0)
check("a Prerequisite needs none", bare.replace("resolved", "resolved\n\n**Prerequisite:** yes"), 0)
check("a fenced heading is no section", bare + "\n```\n## Build notes\n```\n", 1, "FAIL notes")

print("%d failure(s)" % len(FAILURES) if FAILURES else "all check-verify tests passed")
sys.exit(1 if FAILURES else 0)
