#!/usr/bin/env python3
"""Check that every Verify step on a ticket carries a record in the form ISSUE-WORK.md gives.

  check_verify.py <ticket file> [--rev BRANCH] [--base INTEGRATION]

With --base, the local ticket must exist on that revision. A record copied
unchanged from it is stale. Cite the new run with repeated output.

Reads the ticket from disk, or with --rev from that branch, so a ticket can be
checked before its branch merges. On a real tracker, pass the file that holds
the ticket's Verify comment. "-" reads standard input. Steps are the top-level
list items under a `**Verify:**` label or a Verify heading. A step repeated
word for word (an issue body, then its comment) counts as one step.

Each step needs at least one record line beneath it:

  - "<clause>": "<copied words>" (<source>) [shown]

A line that opens with a quote but lacks its clause, words or source fails the
step, and so does one whose words give way to a bare "unmet" or whose source is
only `(inferred)`. A step marked partial or a Base failure needs its line too.
Other lines are notes and pass.

Copied words are looked up in their source: each "quoted" run of 8 or more
characters must appear in a file named by the next (source) group after it,
read from --rev when given, else from disk, resolved from the ticket's folder.
Dashes, curly quotes and whitespace are normalized on both sides, and "..."
splits a quote into parts checked one by one. A source naming no readable file
(a command, a note) is skipped, and so is standard input.

A (capture: file) source binds a command to its next output line. A
(calculation) source checks an integer sum of products. See ISSUE-WORK.md.

A ticket whose Status is resolved, done or closed fails while any `- [ ]` box
remains: a criterion its evidence does not show stays open, and so does the ticket.

The reader judges each clause and appends [shown] when the words prove it.
The check enforces verdict coverage, leaving the judgment to the reader.

Exit 0: every step has a complete record; prints them.
Exit 1: names each step whose record is stale, missing, incomplete or not in its
source, and a closed ticket's unticked boxes.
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
VERDICT = " [shown]"
FORM = '- "<clause>": "<words copied from the source>" (<command, log path or file:line>)' + VERDICT

START = re.compile(r"^(?:\*\*Verify\b[^*]*\*\*:?|#{1,6}\s+Verify\b[^:]*:?)\s*(.*)$", re.I)
END = re.compile(r"^(?:#{1,6}\s|\*\*[^*]+:\*\*|\*\*[^*]+\*\*:)")
BULLET = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
MARK = re.compile(r"\s*\((?:partial|base failure|needs you):.*\)\s*$", re.I)
# The first `":` closes the clause, so quotes inside a clause or its words are fine.
CASE_ID = r"\[[\w.-]+\]"
CLAUSE = re.compile(rf'^(?:(?P<case>{CASE_ID})\s+|[^"“`]{{0,60}}:\s*)?\**["“](?P<clause>.+?)["”]\**\s*:\s*(?P<rest>.*)$', re.S)
COPIED = re.compile(r'["“]\s*[^"“”\s]|`\s*[^`\s]|\bexit (?:code )?\d', re.I)
GROUP = re.compile(r'(?:^|(?<=["”`\s]))\(\s*([^\s)][^)]*)')
UNMET = re.compile(r"^[\s*_]*(?:unmet|not met|not shown|unrun|not run)\b", re.I)
CLAIMS = ("inferred", "unproven")
STATUS = re.compile(r"^\s*\**Status\**\s*:\s*\**\s*(resolved|done|closed)\b", re.I | re.M)
OPEN_BOX = re.compile(r"^\s*[-*+]\s+\[ \]\s+(.*)$")
# Left to right: a `code span` (skipped, so a command's own quotes are not copied words),
# a quoted run, or a (group). A group inside quotes stays part of the quote.
TOKEN = re.compile(r'`[^`]*`|["“](?P<quote>[^"“”]*)["”](?P<lead>\s*:)?|\((?P<group>[^()]*)\)')
ESCAPED = "\x00"  # stands in for \" while tokenizing
LINE_REF = re.compile(r":\d+(?:-\d+)?$")
MIN_QUOTE = 8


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


class Sources:
    """Reads a cited file beside the ticket, from disk or from --rev."""

    def __init__(self, folder, rev=None, root=None):
        self.folder, self.rev, self.root, self.cache = folder, rev, root, {}

    def read(self, name):
        name = LINE_REF.sub("", name.strip().lstrip("`'\"*").rstrip(" `'\"*.;,"))
        if not name or name.startswith("-") or not re.search(r"[\w-]\.\w+$", name):
            return None
        path = os.path.normpath(os.path.join(self.folder, os.path.expanduser(name)))
        if path not in self.cache:
            self.cache[path] = self._load(path)
        return self.cache[path]

    def _load(self, path):
        if self.rev is None:
            try:
                return Path(path).read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                return None
        inside = os.path.relpath(path, self.root).replace(os.sep, "/")
        if inside.startswith("../"):
            return None
        r = subprocess.run(["git", "-C", self.root, "show", "%s:%s" % (self.rev, inside)], capture_output=True)
        return r.stdout.decode("utf-8-sig", "replace") if r.returncode == 0 else None


def read_ticket(ticket, rev):
    """Return the ticket text and a Sources for its cited files (None on standard input)."""
    if ticket == "-":
        return sys.stdin.buffer.read().decode("utf-8-sig", "replace"), None
    path = Path(os.path.abspath(ticket))
    if rev is None:
        try:
            return path.read_text(encoding="utf-8-sig", errors="replace"), Sources(str(path.parent))
        except OSError as e:
            die("cannot read the ticket: %s" % e)
    if rev.startswith("-"):
        die("not a branch: %s" % rev)
    folder = path.parent
    while not folder.is_dir():
        folder = folder.parent
    root = os.path.realpath(git(folder, "rev-parse", "--show-toplevel").strip())
    real = os.path.join(os.path.realpath(folder), path.relative_to(folder))
    inside = os.path.relpath(real, root)
    text = git(root, "show", "%s:%s" % (rev, inside.replace(os.sep, "/")))
    return text, Sources(os.path.dirname(real), rev, root)


def norm(text):
    text = re.sub("[‒-―−]", "-", text.replace('\\"', '"'))
    text = re.sub("[“”„″]", '"', re.sub("[‘’′]", "'", text))
    return " ".join(text.replace("…", "...").split())


def found(part, texts):
    """A <placeholder> in the quote stands for any text."""
    pieces = re.split(r"<[^<>\s][^<>]*>", part)
    if len(pieces) == 1:
        return any(part in x for x in texts)
    rx = re.compile(".+?".join(re.escape(p) for p in pieces))
    return any(rx.search(x) for x in texts)


def unsourced(item, sources):
    """Quoted runs in a record line that the files of their (source) group do not contain.

    A quote followed by a colon is a lead-in (`after "yes 2":`), not copied words."""
    m = CLAUSE.match(item)
    if sources is None or not m:
        return []
    missing, pending = [], []
    for t in TOKEN.finditer(m.group("rest").replace('\\"', ESCAPED)):
        if t.group("quote") is not None:
            if not t.group("lead"):
                pending.append(t.group("quote").replace(ESCAPED, '"'))
            continue
        if t.group("group") is None:
            continue
        texts = [sources.read(n) for n in re.split(r"[,;]| and ", t.group("group").replace(ESCAPED, '"'))]
        texts = [norm(x) for x in texts if x is not None]
        if texts:
            for quote in pending:
                for part in norm(quote).split("..."):
                    part = part.strip()
                    if len(part) >= MIN_QUOTE and not found(part, texts):
                        missing.append('"%s" not in (%s)' % (short(part, 80), t.group("group").strip()))
        pending = []
    return missing


def result_fault(item, sources):
    """Validate explicit input/output pairs without executing ticket text."""
    rest = CLAUSE.match(item).group("rest").strip()
    if rest.endswith("(calculation)"):
        equation = re.fullmatch(r'"([0-9+*x× ]+)\s*=\s*([0-9]+)"\s+\(calculation\)', rest)
        if not equation:
            return "calculation needs a quoted integer sum of products and its total"
        total = 0
        for term in equation[1].split("+"):
            product = 1
            for factor in re.split("[x×*]", term):
                if not factor.strip().isdigit() or len(factor.strip()) > 100:
                    return "invalid calculation factor"
                product *= int(factor)
            total += product
        if str(total) != equation[2]:
            return "calculation mismatch, expected %s" % total
    if re.search(r"\(capture:[^)]*\)$", rest):
        pair = re.fullmatch(r'`([^`]+)`\s*->\s*"(.+)"\s+\(capture:\s*(.+)\)', rest)
        if not pair:
            return 'capture needs `input` -> "output" (capture: file)'
        command, output, path = pair.groups()
        log = sources.read(path) if sources else None
        if log is None:
            return "missing capture file " + path
        lines = log.splitlines()
        if ("$ " + command, output.replace('\\"', '"')) not in zip(lines, lines[1:]):
            return "input/output mismatch in " + path
    return None


def open_boxes(text):
    """The unticked boxes of a ticket whose Status closes it."""
    if not STATUS.search(text):
        return []
    fenced, boxes = False, []
    for line in text.splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            fenced = not fenced
        elif not fenced and OPEN_BOX.match(line):
            boxes.append(OPEN_BOX.match(line).group(1))
    return boxes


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
        record = CLAUSE.match(body) and body[0] in '"“['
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


def evidence(item):
    """A verdict cannot refresh inherited evidence or change a capture's syntax."""
    item = item.rstrip()
    return item[:-len(VERDICT)].rstrip() if item.endswith(VERDICT) else item


def fault(item):
    """What a record line lacks, None when it is complete, "" when it is a note."""
    m = CLAUSE.match(item)
    if not m:
        return "no clause before the copied words" if item[0] in '"“' else ""
    if item.endswith(VERDICT):
        return "duplicate verdict"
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


def case_faults(step, complete):
    """Only explicit case lists are machine-checkable. Each ID needs its own record."""
    declaration = re.search(r"(?:^|\s)Cases:\s*(\[.*)$", step)
    if not declaration:
        return
    labels = declaration.group(1).rstrip(".").split()
    if len(set(labels)) != len(labels) or not all(re.fullmatch(CASE_ID, label) for label in labels):
        yield step, "invalid case list, use distinct IDs like Cases: [local] [external]"
        return
    covered = {CLAUSE.match(item).group("case") for item in complete}
    for label in labels:
        if label not in covered:
            yield step, "missing case " + label


def short(text, n=160):
    return text if len(text) <= n else text[:n - 3] + "..."


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Check a ticket's Verify record.")
    ap.add_argument("ticket", help="ticket file, or - for standard input")
    ap.add_argument("--rev", help="read the ticket from this branch or commit")
    ap.add_argument("--base", help="reject records carried over from this revision")
    args = ap.parse_args()

    if args.base and args.ticket == "-":
        die("--base needs a local ticket path")
    text, sources = read_ticket(args.ticket, args.rev)
    previous = set()
    if args.base:
        base, _ = read_ticket(args.ticket, args.base)
        previous = {norm(evidence(item)) for items in parse(base).values() for item in items if CLAUSE.match(item)}
    steps = parse(text)
    if not steps:
        die("no step found under a **Verify:** label in %s. If the ticket never had one, "
            "judge its acceptance criteria instead." % args.ticket)

    failed = 0
    for n, (step, items) in enumerate(steps.items(), 1):
        faults = []
        for record in items:
            item = evidence(record)
            why = fault(item)
            if why is None and norm(item) in previous:
                why = "stale record from %s, rerun and cite this run's source" % args.base
            if why is None:
                why = result_fault(item, sources)
            if why is None:
                missing = unsourced(item, sources)
                why = "copied words not in their source: " + "; ".join(missing) if missing else None
            if why is None and not record.rstrip().endswith(VERDICT):
                why = "missing verdict, append [shown] only if the copied words prove this clause"
            faults.append((record, why))
        complete = [item for item, why in faults if why is None]
        broken = [(item, why) for item, why in faults if why]
        broken.extend(case_faults(step, complete))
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

    boxes = open_boxes(text)
    if boxes:
        print("FAIL status: the ticket is closed with %d unticked box%s. Tick it on evidence or reopen the ticket:"
              % (len(boxes), "" if len(boxes) == 1 else "es"))
        for box in boxes:
            print("     - [ ] " + short(box))
    if failed:
        print("%d of %d Verify steps have no complete record. Each clause takes one line beneath its step:"
              % (failed, len(steps)))
        print("  " + FORM)
        print("Rules: the Verify section of %s" % RULES)
    if failed or boxes:
        sys.exit(1)
    print("Every recorded clause has a verdict. Check each judgment against the copied words before closure.")


if __name__ == "__main__":
    main()
