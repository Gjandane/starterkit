#!/usr/bin/env python3
"""Check that every Verify step on a ticket carries a record in the form ISSUE-WORK.md gives.

  check_verify.py <ticket file> [--rev BRANCH]

Reads the ticket from disk, or with --rev from that branch, so a ticket can be
checked before its branch merges. On a real tracker, pass the file that holds
the ticket's Verify comment. "-" reads standard input. Steps are the top-level
list items under a `**Verify:**` label or a Verify heading. A step repeated
word for word (an issue body, then its comment) counts as one step.

Each step needs at least one record line beneath it:

  - "<clause>": "<copied words>" (<source>)

A line that opens with a quote but lacks its clause, words or source fails the
step, and so does one whose words give way to a bare "unmet" or whose source is
only `(inferred)`. A step marked partial or a Base failure needs its line too.
Other lines are notes and pass. The check reads form alone: whether the copied words
show the clause is the reader's to judge, as the last line it prints says.

Exit 0: every step has a complete record; prints them.
Exit 1: names each step whose record is missing or incomplete.
Exit 2: a git or usage error, or no Verify step was found.
Python 3.8 or later, standard library only.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "ISSUE-WORK.md"
FORM = '- "<clause>": "<words copied from the source>" (<command, log path or file:line>)'

START = re.compile(r"^(?:\*\*Verify\b[^*]*\*\*:?|#{1,6}\s+Verify\b[^:]*:?)\s*(.*)$", re.I)
END = re.compile(r"^(?:#{1,6}\s|\*\*[^*]+:\*\*|\*\*[^*]+\*\*:)")
BULLET = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
MARK = re.compile(r"\s*\((?:partial|base failure|needs you):.*\)\s*$", re.I)
# The first `":` closes the clause, so quotes inside a clause or its words are fine.
CLAUSE = re.compile(r'^(?:[^"“`]{0,60}:\s*)?\**["“](?P<clause>.+?)["”]\**\s*:\s*(?P<rest>.*)$', re.S)
COPIED = re.compile(r'["“]\s*[^"“”\s]|`\s*[^`\s]|\bexit (?:code )?\d', re.I)
GROUP = re.compile(r'(?:^|(?<=["”`\s]))\(\s*([^\s)][^)]*)')
UNMET = re.compile(r"^[\s*_]*(?:unmet|not met|not shown|unrun|not run)\b", re.I)
CLAIMS = ("inferred", "unproven")


def die(msg):
    print("check_verify: " + msg, file=sys.stderr)
    sys.exit(2)


def git(folder, *args):
    try:
        r = subprocess.run(["git", "-C", str(folder), *args], capture_output=True)
    except OSError as e:
        die("cannot run git: %s" % e)
    if r.returncode != 0:
        die(r.stderr.decode("utf-8", "replace").strip())
    return r.stdout.decode("utf-8", "replace")


def read_ticket(ticket, rev):
    if ticket == "-":
        return sys.stdin.buffer.read().decode("utf-8-sig", "replace")
    path = Path(os.path.abspath(ticket))
    if rev is None:
        try:
            return path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as e:
            die("cannot read the ticket: %s" % e)
    if rev.startswith("-"):
        die("not a branch: %s" % rev)
    folder = path.parent
    while not folder.is_dir():
        folder = folder.parent
    root = os.path.realpath(git(folder, "rev-parse", "--show-toplevel").strip())
    inside = os.path.relpath(os.path.join(os.path.realpath(folder), path.relative_to(folder)), root)
    return git(root, "show", "%s:%s" % (rev, inside.replace(os.sep, "/")))


def parse(text):
    """Return {step text: [record item, ...]} for every Verify section."""
    steps, items = {}, None
    inside = fenced = False
    blank = True
    for line in text.splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            fenced = not fenced
            continue
        if fenced:
            continue
        start = START.match(line)
        if start or END.match(line):
            inside, items, blank = bool(start), None, True
            if start and start.group(1).strip():
                items = steps.setdefault(key(start.group(1)), [])
            continue
        if not inside:
            continue
        if not line.strip():
            blank = True
            continue
        bullet = BULLET.match(line)
        body = bullet.group(2) if bullet else line.strip()
        record = CLAUSE.match(body) and body[0] in '"“'
        if not line[0].isspace() and not (items is not None and record) and (bullet or items is None):
            items = steps.setdefault(key(body), [])
        elif items is None:
            items = steps.setdefault(key(body), [])
        elif bullet or blank or record or not items:
            items.append(body)
        else:
            items[-1] += " " + body
        blank = False
    return steps


def key(step):
    return " ".join(MARK.sub("", step).split())


def fault(item):
    """What a record line lacks, None when it is complete, "" when it is a note."""
    m = CLAUSE.match(item)
    if not m:
        return "no clause before the copied words" if item[0] in '"“' else ""
    rest = m.group("rest").strip()
    if UNMET.match(rest):
        return "its clause is recorded as unmet"
    ends = rest.rstrip(" .;").endswith(")")
    groups = list(GROUP.finditer(rest))
    sources = [g for i, g in enumerate(groups)
               if rest[:g.start()].rstrip()[-1:] in ('"', "”", "`") or (ends and i == len(groups) - 1)]
    if not COPIED.search(rest[:sources[0].start()] if sources else rest):
        return "no copied words after the clause"
    if not sources:
        return "no (source) after the copied words"
    if all(g.group(1).strip(" .`").lower() in CLAIMS for g in sources):
        return "its only source is a claim label"
    return None


def short(text, n=160):
    return text if len(text) <= n else text[:n - 3] + "..."


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Check a ticket's Verify record.")
    ap.add_argument("ticket", help="ticket file, or - for standard input")
    ap.add_argument("--rev", help="read the ticket from this branch or commit")
    args = ap.parse_args()

    steps = parse(read_ticket(args.ticket, args.rev))
    if not steps:
        die("no step found under a **Verify:** label in %s. If the ticket never had one, "
            "judge its acceptance criteria instead." % args.ticket)

    failed = 0
    for n, (step, items) in enumerate(steps.items(), 1):
        faults = [(item, fault(item)) for item in items]
        complete = [item for item, why in faults if why is None]
        broken = [(item, why) for item, why in faults if why]
        print("%s step %d: %s" % ("ok  " if complete and not broken else "FAIL", n, short(step)))
        if complete and not broken:
            for item in complete:
                print("     - " + item)
            continue
        failed += 1
        for item, why in broken:
            print("     %s: %s" % (why, short(item)))
        if not broken:
            print("     no record line beneath it" if not items else
                  "     notes beneath it, but no record line")

    if failed:
        print("%d of %d Verify steps have no complete record. Each clause takes one line beneath its step:"
              % (failed, len(steps)))
        print("  " + FORM)
        print("Rules: the Verify section of %s" % RULES)
        sys.exit(1)
    print("Form complete. Now print one line per clause above, `shown` or `not shown, <what is missing>`, "
          "from its copied words alone. A clause not shown keeps the ticket open.")


if __name__ == "__main__":
    main()
