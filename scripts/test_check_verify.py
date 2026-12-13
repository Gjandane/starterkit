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
GOOD = '  - "passes": "pass 6, fail 0" (`node --test`)'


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
check("canonical line", ticket(STEP, GOOD), 0, "ok   step 1", "pass 6, fail 0", "not shown")
check("quotes inside clause and words", ticket(STEP,
      '  - "prints "Optional:" beside it": "Expected "actual" not to equal" (`node --test`, on the mutant)'), 0)
check("several clauses and a labelled line", ticket(STEP,
      '  - "one", "two": "both lines" (log line 13)', '  - Story 3: "three": "the line" (SKILL.md:40)'), 0)
check("text after the source", ticket(STEP, '  - "a": "x" (a.md:2); read on to b.md, which adds nothing.'), 0)
check("silent step and absence", ticket(STEP, '  - "no output": `exit 0, no output` (`make lint`)',
      '  - "no label": `grep -c Label out.txt` printed 0, exit 1 (run after the drive)'), 0)
check("notes and traces beside a record", ticket(STEP, GOOD, "", "  Trace, open Prerequisite:",
      "  - Requested path: step 2, then the stop."), 0)
check("words on a continuation line", ticket(STEP, '  - "passes":', '    "pass 6"', "    (`node --test`)"), 0)
check("record at the left margin", ticket(STEP, GOOD.strip()), 0)
check("heading, numbered step", ticket("1. Run it", GOOD, label="## Verify"), 0)
check("step on the label line", ticket(GOOD, label="**Verify:** run `node --test`"), 0)
check("fenced output is not a record", ticket(STEP, GOOD, "", "  ```", '  - "raw"', "  ## Verify", "  ```"), 0)
check("issue body, then its comment", ticket(STEP, after="## Comments\n\n" + ticket(STEP, GOOD)), 0)
check("a mark added to a repeated step", ticket(STEP, after=ticket(STEP + " (partial: a stub)", GOOD)), 0)
check("later sections are not steps", ticket(STEP, GOOD, after="## Acceptance criteria\n\n- [ ] Not a step\n"), 0)

# Missing or incomplete records.
check("nothing beneath", ticket(STEP, "- Read the header.", GOOD), 1, "FAIL step 1", "no record line", "ok   step 2",
      "1 of 2", "ISSUE-WORK.md", '"<clause>"')
check("record kept in Build notes", ticket(STEP, after="## Build notes\n\n" + GOOD.strip()), 1, "no record line")
check("bare pass", ticket(STEP, "  - Read it. Pass."), 1, "notes beneath it")
check("words with no clause", ticket(STEP, GOOD, '  - "tests 6 / pass 6" (`node --test`)'), 1, "no clause")
check("clause still empty", ticket(STEP, GOOD, '  - "fails when ship changes its input":'), 1, "no copied words")
check("explanation for words", ticket(STEP, '  - "no label": none in the answer (line 13)'), 1, "no copied words")
check("only a source", ticket(STEP, '  - "passes": (`node --test`)'), 1, "no copied words")
check("no source", ticket(STEP, '  - "passes": "total(lines) ran (twice)"'), 1, "no (source)")
check("claim label for a source", ticket(STEP, '  - "passes": "it would pass" (inferred)'), 1, "claim label")
check("unmet clause", ticket(STEP, GOOD, '  - "fails": UNMET, "pass 6" (`node --test`)'), 1, "unmet")
check("base failure with both runs", ticket(STEP + " (base failure: ship.test)",
      '  - "fails the same way on the base": "not ok 3 ship" and "not ok 3 ship" (`node --test`, base 1a2b3c)'), 0)
check("copied words that open with not run", ticket(STEP, '  - "reports it": "not run: no device" (out.log:4)'), 0)
check("marked step with no evidence", ticket(STEP + " (base failure: ship.test)"), 1, "no record line")

# A closed ticket keeps no unticked box.
OPEN = ticket(STEP, GOOD).replace("- [x] A criterion", "**Status:** resolved\n\n- [x] A criterion\n- [ ] Clean result shown")
check("resolved with an unticked box", OPEN, 1, "FAIL status", "- [ ] Clean result shown")
check("plain Status line, done", OPEN.replace("**Status:** resolved", "Status: done"), 1, "FAIL status")
check("open ticket with an unticked box", OPEN.replace("resolved", "ready-for-agent"), 0, "ok   step 1")
check("resolved, every box ticked", OPEN.replace("- [ ]", "- [x]"), 0, "ok   step 1")
check("unticked box inside a fence", OPEN.replace("- [ ] Clean result shown", "```\n- [ ] Clean result shown\n```"), 0)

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

    expect("file on disk", run(str(path)), 1, "no record line")
    expect("branch, absolute path", run(str(path), "--rev", "work"), 0, "ok   step 1")
    expect("branch, path from a subfolder", run("issues/01.md", "--rev", "work", cwd=sub), 0, "ok   step 1")
    expect("unknown branch", run(str(path), "--rev", "gone"), 2, "gone")
    expect("option for a branch", run(str(path), "--rev=--all"), 2, "not a branch")
    expect("missing file", run(str(sub / "none.md")), 2, "cannot read")

    # Copied words are looked up in their cited file.
    log = sub / "evidence" / "01-audit.out"
    log.parent.mkdir()
    log.write_text('Assumed goal - a shopkeeper bills it.\nSaved {"rows":1} to .scratch/a/ideas.md\n'
                   "Folder: /tmp/v01/p3-a\nNothing important surfaced.\n", encoding="utf-8")
    quoted = sub / "issues" / "02.md"

    def words(*records):
        quoted.write_text(ticket(STEP, *records), encoding="utf-8")
        return run(str(quoted))

    CITE = "(../evidence/01-audit.out)"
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
    expect("source names no file", words('  - "passes": "pass 7, fail 0" (`node --test`, seed run)'),
           0, "ok   step 1")
    expect("quote bound to its own source",
           words('  - "a": "pass 7, fail 0" (`node --test`) and "Nothing important" ' + CITE), 0, "ok   step 1")
    git("add", "-A")
    git("commit", "-qm", "evidence")
    log.write_text("rewritten\n", encoding="utf-8")
    expect("file read from the branch", run(str(quoted), "--rev", "main"), 0, "ok   step 1")
    expect("file read from disk", run(str(quoted)), 1, '"Nothing important" not in')

print("%d failure(s)" % len(FAILURES) if FAILURES else "all check-verify tests passed")
sys.exit(1 if FAILURES else 0)
