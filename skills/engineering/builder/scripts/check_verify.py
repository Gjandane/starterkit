#!/usr/bin/env python3
"""Check that every Verify step on a ticket carries a record in the form ISSUE-WORK.md gives.

  check_verify.py <ticket file> [--rev BRANCH] [--base INTEGRATION]

Repeat --base for the integration branch and a retained partial commit. The
local ticket must exist on each revision. A record copied unchanged from
either is stale. Cite the new run with repeated output.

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
(a command, a note) is skipped, and so is standard input. A source that is the
path of a .log file, including spaces, must be readable. A missing log fails the
step. Words that stop right before a caveat in their source (`SAME` of `SAME,
with two edge notes`) fail too, unless the source also has them without it or
another quote of the record copies it. The reader still judges a caveat in
brackets or in the next sentence.

A (capture: file) source binds a command to its next output line. A
(calculation) source checks an integer sum of products. See ISSUE-WORK.md.

A clause that copies the start of a sentence in the ticket or its linked spec
and stops before "and", "but", "or", "unless" or "except" fails its step while
no other clause there covers the rest. A spec path is read from the ticket's
folder, then from the repo root; a note names each spec that cannot be read. The
reader still judges what passes here: short phrases, list items picked out of a
sentence, tails under three words, a cut before any other word, and a second
half recorded without the first.

A clause that copies such a sentence with something inside it changed, added or left
out, a word or a mark, fails its step too. One in the builder's own words passes, and
so does a label added after the copy (`...: first case`).

A ticket whose Status is resolved, done or closed fails while any `- [ ]` box
remains: a criterion its evidence does not show stays open, and so does the ticket.
It fails too while a note beneath a step tells of a run that failed or varied and
the ticket has no Repair history and no step marked as a Base failure.
It fails too for a ticked criterion that no record copies, in whole, by one of its
sentences or by a part of four words or more: every step can pass while that
criterion was never looked at.
It fails too without a `## Build notes` section, unless it is a Prerequisite.
The section holds at least `none`.

The reader judges each clause and appends [shown] when the words prove it.
The check enforces verdict coverage, leaving the judgment to the reader.

Exit 0: every step has a complete record; prints them.
Exit 1: names each step whose record is stale, missing, incomplete or not in its
source, and a closed ticket's unticked boxes, unrecorded criteria, missing Build
notes and failed runs without a repair entry.
Exit 2: a git or usage error, or no Verify step was found.
Python 3.8 or later, standard library only.
"""
import argparse
import os
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "ISSUE-WORK.md"
REPAIRS = RULES.with_name("REPAIRS.md")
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
TICKED_BOX = re.compile(r"^\s*[-*+]\s+\[[xX]\]\s+(.*)$")
# Left to right: a `code span` (skipped, so a command's own quotes are not copied words),
# a quoted run, or a (group). A group inside quotes stays part of the quote.
TOKEN = re.compile(r'`[^`]*`|["“](?P<quote>[^"“”]*)["”](?P<lead>\s*:)?|\((?P<group>[^()]*)\)')
ESCAPED = "\x00"  # stands in for \" while tokenizing
# The ticket's spec: every path on its Spec line, and any link titled "Spec ...".
SPEC_LINE = re.compile(r"^\*\*Spec:\*\*[ \t]*(.+)$", re.I | re.M)
SPEC_PATH = re.compile(r"(?:\]\(|`)([^)`#]+\.md)")
SPEC_LINK = re.compile(r"\[Spec\b[^\]]*\]\(([^)#\s]+\.md)", re.I)
RECORDS = re.compile(r"^#{1,6}\s+(?:Build notes|Comments|Repair history)\b", re.I | re.M)
CUT_TAIL = re.compile(r"[\s,;:]+((?:and|but|or|unless|except)\s+(.+))$", re.I | re.S)
FAILED_RUN = re.compile(r"\b(?:failed|varied|intermittent|flaky)\b", re.I)
NONE_FAILED = re.compile(r"\b(?:0|no|none|nothing)\b(?:\s+\w+){0,4}\s+failed\b", re.I)  # "0 of 40 at once failed"
SETTLED = re.compile(r"^#{1,6}\s+Repair history\b|\(base failure:", re.I | re.M)
MIN_CLAUSE_WORDS = 4
MIN_TAIL_WORDS = 3
MIN_ALTERED_WORDS = 6
NEARLY = 0.8  # share of a clause's words that are a sentence's own, from which it counts as a copy
LOG_PATH = re.compile(r"(?:[a-z]:)?[^`<>|:\n]+\.log", re.I)
LINE_REF = re.compile(r":\d+(?:-\d+)?$")
MIN_QUOTE = 8
MIN_CAVEATED = 4  # a verdict word such as SAME, too short to look up, still hides its caveat
CAVEAT = re.compile(r"(?:\s*,\s*(?:with|but|except|though|although|unless|apart from)|\s+(?:but|except|unless))\b"
                    r"(?!\s+(?:0|no|none|nothing)\b)(?!\s+[\w.]+(?:\s+as\s+\w+)?:)", re.I)  # no "with 0 failures", no Python except line
NOTES = re.compile(r"^#{1,6}\s+Build notes\b", re.I)
PREREQUISITE = re.compile(r"^\*\*Prerequisite:\*\*\s*yes\b", re.I | re.M)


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

    def read_spec(self, name):
        """A spec path starts at the ticket's folder or, in an issue body, at the repo root."""
        text = self.read(name)
        if text is None:
            # A comment file saved outside any repo belongs to the one the command runs in.
            parents = [p for start in (self.folder, os.getcwd()) for p in (Path(start), *Path(start).parents)]
            root = self.root or next((p for p in parents if (p / ".git").exists()), None)
            text = self.read(name, root) if root else None
        return text

    def read(self, name, folder=None):
        name = LINE_REF.sub("", name.strip().lstrip("`'\"*").rstrip(" `'\"*.;,"))
        if not name or name.startswith("-") or not re.search(r"[\w-]\.\w+$", name):
            return None
        path = os.path.normpath(os.path.join(folder or self.folder, os.path.expanduser(name)))
        if path not in self.cache:
            self.cache[path] = self._load(path)
        return self.cache[path]

    def _load(self, path):
        if self.rev is None:
            try:
                return Path(path).read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                return None
        try:
            inside = os.path.relpath(path, self.root).replace(os.sep, "/")
        except ValueError:  # another drive
            return None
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


def caveat(part, texts):
    """What qualifies these copied words in their source, when it qualifies them everywhere they stand."""
    if part[-1:] in ".!?":
        return None
    after = [x[m.end():] for x in texts for m in re.finditer(re.escape(part), x)]
    if after and all(CAVEAT.match(rest) for rest in after):
        return after[0].lstrip()
    return None


def local_evidence(name):
    path = LINE_REF.sub("", name.strip("\x60'\"")).replace("\\", "/")
    return re.fullmatch(r"(?:(?:[a-z]:)?/[^<>|:*?]*/|(?:\.\.?/)*|(?:[^<>|:*?]+/)?\.scratch/[^/]+/)evidence/[^<>|:*?]+", path, re.I)


def source_names(group):
    return [n.strip() for n in re.split(r"[,;]| and ", group.replace(ESCAPED, '"'))]


def cites_evidence(steps):
    for items in steps.values():
        for item in items:
            match = CLAUSE.match(item)
            if match:
                for token in TOKEN.finditer(match["rest"]):
                    if token["group"] and any(local_evidence(n) for n in source_names(token["group"])):
                        return True
    return False


def unsourced(item, sources):
    """Quoted runs in a record line that the files of their (source) group do not contain,
    and each cited log that cannot be read.

    A quote followed by a colon is a lead-in (`after "yes 2":`), not copied words."""
    m = CLAUSE.match(item)
    if sources is None or not m:
        return []
    missing, pending = [], []
    quotes = [norm(t.group("quote").replace(ESCAPED, '"')).strip(" ,") for t in
              TOKEN.finditer(m.group("rest").replace('\\"', ESCAPED)) if t.group("quote")]
    for t in TOKEN.finditer(m.group("rest").replace('\\"', ESCAPED)):
        if t.group("quote") is not None:
            if not t.group("lead"):
                pending.append(t.group("quote").replace(ESCAPED, '"'))
            continue
        if t.group("group") is None:
            continue
        names = source_names(t.group("group"))
        texts = [sources.read(n) for n in names]
        for name, text in zip(names, texts):
            if text is None and LOG_PATH.fullmatch(LINE_REF.sub("", name.strip("`\u0027\""))):
                missing.append("cannot read the log " + name)
            elif text is None and sources.rev is None and local_evidence(name):
                missing.append("cannot read local evidence " + name)
        texts = [norm(x) for x in texts if x is not None]
        if texts:
            parts = [p.strip() for quote in pending for p in norm(quote).split("...")]
            for part in parts:
                if len(part) >= MIN_QUOTE and not found(part, texts):
                    missing.append('"%s" not in (%s)' % (short(part, 80), t.group("group").strip()))
                    continue
                left_out = caveat(part, texts) if len(part) >= MIN_CAVEATED else None
                if left_out and not any(q and left_out.lstrip(" ,").startswith(q) for q in quotes):
                    missing.append('"%s" stops before its caveat: "%s"' % (short(part, 80), short(left_out, 60)))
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


def lacks_notes(text):
    """Whether a closed ticket that a build closed has no Build notes section."""
    if not STATUS.search(text) or PREREQUISITE.search(text):
        return False
    fenced = inside = False
    for line in text.splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            fenced = not fenced
        elif not fenced and re.match(r"^#{1,6}\s", line):
            inside = bool(NOTES.match(line))
        elif inside and line.strip():
            return False
    return True


def unrepaired(text, steps):
    """The notes of a closed ticket that tell of a failed run, when nothing on it says how the failure was settled."""
    if not STATUS.search(text) or SETTLED.search(text):
        return []
    notes = [item for items in steps.values() for item in items if fault(item) == ""]
    return [note for note in notes if FAILED_RUN.search(NONE_FAILED.sub("", note))]


def unrecorded(text, steps):
    """The ticked criteria of a closed ticket that no Verify record copies."""
    if not STATUS.search(text):
        return []
    end = RECORDS.search(text)
    criteria, item, fenced, verify = [], False, False, False
    for line in (text[:end.start()] if end else text).splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            fenced, item = not fenced, False
            continue
        if fenced:
            continue
        if START.match(line) or END.match(line):
            verify, item = bool(START.match(line)), False
        elif not verify and TICKED_BOX.match(line):
            criteria.append(TICKED_BOX.match(line).group(1))
            item = True
        elif item and line.strip() and not BULLET.match(line):
            criteria[-1] += " " + line.strip()
        else:
            item = False
    clauses = [c.lower() for items in steps.values() for c in clause_sentences(items)]

    def copied(sentence):
        return any(sentence in c or (len(c.split()) >= MIN_CLAUSE_WORDS and c in sentence) for c in clauses)
    return [c for c in criteria if not any(copied(s.lower()) for s in split_sentences(c))]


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
        return "no clause before the copied words" if item.startswith(('"', '“')) else ""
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


def split_sentences(text):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", norm(text))
    parts = re.split(r'(?<=[.!?])\s+(?=["(]?[A-Z])', re.sub("[*`]", "", text))
    return [p.strip().rstrip(" .;,:") for p in parts if p.strip()]


def requirement_sentences(text):
    """The sentences of a document's paragraphs and list items, without its Verify records."""
    blocks, fenced, fresh = [], False, True
    for line in text.splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            fenced, fresh = not fenced, True
            continue
        if fenced or not line.strip() or line.lstrip()[0] in "#|":
            fresh = True
            continue
        bullet = BULLET.match(line)
        body = re.sub(r"^\[[ xX]\]\s+", "", bullet.group(2) if bullet else line.strip())
        if CLAUSE.match(body) and body[0] in '"“[':
            blocks.append("")
        elif bullet or fresh:
            blocks.append(body)
        elif blocks[-1]:  # an empty block is a record, whose continuation lines go too
            blocks[-1] += " " + body
        fresh = False
    return [s for block in blocks for s in split_sentences(block)]


def requirements(text, sources):
    """Every sentence of the ticket and of the specs it links, and the specs that cannot be read."""
    end = RECORDS.search(text)
    sentences, unread = requirement_sentences(text[:end.start()] if end else text), []
    names = [n for line in SPEC_LINE.findall(text) for n in SPEC_PATH.findall(line) or [line]]
    for name in dict.fromkeys(names + SPEC_LINK.findall(text)):
        spec = sources.read_spec(name) if sources else None
        if spec is None:
            unread.append(name)
        else:
            sentences += requirement_sentences(spec)
    return sentences, unread


def clause_sentences(items):
    """Every sentence the clauses of these record lines copy."""
    return [c for m in map(CLAUSE.match, items) if m
            for part in re.split(r'["”],\s*["“]', m.group("clause")) for c in split_sentences(part)]


def cut_clauses(items, sentences):
    """Clauses that copy a sentence up to a conjunction, with the rest on no line of the step."""
    clauses = clause_sentences(items)
    lowered = sorted((c.lower() for c in clauses), key=len, reverse=True)
    for clause in dict.fromkeys(clauses):
        if len(clause.split()) < MIN_CLAUSE_WORDS or clause in sentences:
            continue
        tails = [CUT_TAIL.match(s[len(clause):]) for s in sentences if s.startswith(clause)]
        uncovered = []
        for tail in filter(None, tails):
            rest = tail.group(2).lower()
            if any(rest in c for c in lowered):
                continue
            for c in lowered:
                rest = rest.replace(c, " ")
            if len(re.findall(r"\w[\w'-]*", rest)) >= MIN_TAIL_WORDS:
                uncovered.append(tail.group(1))
        if uncovered:
            yield clause, 'clause cut short, add a line for "%s"' % short(uncovered[0])


def altered_clauses(items, sentences):
    """Clauses that are a sentence's words with a few of them, or a mark, not as they are there."""
    bare = lambda text: re.findall(r"\w+", text.lower())
    known = [(s, bare(s)) for s in dict.fromkeys(sentences)]
    for clause in dict.fromkeys(clause_sentences(items)):
        words = bare(clause)
        if len(words) < MIN_ALTERED_WORDS or any(clause.lower() in s.lower() for s, _ in known):
            continue
        for sentence, theirs in known:
            if len(set(words) & set(theirs)) < NEARLY * len(set(words)):
                continue
            blocks = [b for b in SequenceMatcher(None, words, theirs, autojunk=False).get_matching_blocks() if b.size]
            first, last = blocks[0], blocks[-1]
            whole = first.a == 0 and last.a + last.size == len(words)  # both its ends are copied, so the change is inside
            span = last.b + last.size - first.b
            if whole and sum(b.size for b in blocks) >= NEARLY * max(len(words), span):
                yield clause, 'clause differs from its sentence, copy it as it is there: "%s"' % short(sentence)
                break


def short(text, n=160):
    return text if len(text) <= n else text[:n - 3] + "..."


def live_faults(ticket, items, required=False, root=None, owners=None):
    """A capture may support many clauses within one case."""
    import runpy
    by_case = {}
    for item in items:
        match = CLAUSE.match(item)
        if not match or not match["case"]:
            continue
        for token in TOKEN.finditer(match["rest"].replace('\\"', ESCAPED)):
            for name in source_names(token["group"] or ""):
                if local_evidence(name):
                    path = ticket.parent / LINE_REF.sub("", name.strip("`'\""))
                    by_case.setdefault(match["case"][1:-1], set()).add(path.resolve())
    if not by_case or not (required or (ticket.parents[1] / "evidence/.runs" / ticket.stem).exists()):
        return
    capture = runpy.run_path(str(Path(__file__).with_name("evidence.py")))
    for case, files in by_case.items():
        try:
            for path in files:
                if owners is not None and owners.setdefault(path, case) != case:
                    raise ValueError("output already belongs to case " + owners[path])
            capture["check"](ticket, case, files, root)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            yield case, f"unverified [{case}] (evidence.py): {error}"


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Check a ticket's Verify record.")
    ap.add_argument("ticket", help="ticket file, or - for standard input")
    ap.add_argument("--rev", help="read the ticket from this branch or commit")
    ap.add_argument("--base", action="append", default=[], help="reject records carried over from this revision (repeatable)")
    ap.add_argument("--require-live", action="store_true", help="require case receipts for local evidence")
    args = ap.parse_args()

    if args.base and args.ticket == "-":
        die("--base needs a local ticket path")
    text, sources = read_ticket(args.ticket, args.rev)
    previous = {}
    for revision in args.base:
        base, _ = read_ticket(args.ticket, revision)
        previous.update({norm(evidence(item)): revision for items in parse(base).values() for item in items if CLAUSE.match(item)})
    steps = parse(text)
    if not steps:
        die("no step found under a **Verify:** label in %s. If the ticket never had one, "
            "judge its acceptance criteria instead." % args.ticket)

    sentences, unread = requirements(text, sources)
    for name in unread:
        print("note: cannot read the spec %s, so no clause was compared with it" % short(name))
    failed = 0
    owners = {}
    for n, (step, items) in enumerate(steps.items(), 1):
        faults = []
        for record in items:
            item = evidence(record)
            why = fault(item)
            if why is None and norm(item) in previous:
                why = "stale record from %s, rerun and cite this run's source" % previous[norm(item)]
            if why is None:
                why = result_fault(item, sources)
            if why is None:
                missing = unsourced(item, sources)
                why = "copied words do not match their source: " + "; ".join(missing) if missing else None
            if why is None and not record.rstrip().endswith(VERDICT):
                why = "missing verdict, append [shown] only if the copied words prove this clause"
            faults.append((record, why))
        complete = [item for item, why in faults if why is None]
        broken = [(item, why) for item, why in faults if why]
        broken.extend(case_faults(step, complete))
        if args.ticket != "-" and (args.rev is None or args.require_live):
            broken.extend(live_faults(Path(args.ticket).resolve(), complete, args.require_live, sources.root, owners))
        broken.extend(cut_clauses(items, sentences))
        broken.extend(altered_clauses(items, sentences + split_sentences(step)))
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
    failures = unrepaired(text, steps)
    if failures:
        print("FAIL repairs: a note tells of a failed run, and the ticket has no `## Repair history` and no step marked (base failure: ...):")
        for note in failures:
            print("     - " + short(note))
        print("  Follow %s, or %s for a failure the base has too." % (REPAIRS, REPAIRS.with_name("BASE-FAILURE.md")))
    gaps = unrecorded(text, steps)
    if gaps:
        print("FAIL criteria: the ticket is closed with %d ticked criteri%s no record copies. Under the step that "
              "shows it, or the closest one, add a line that copies its sentence:" % (len(gaps), "on" if len(gaps) == 1 else "a"))
        for gap in gaps:
            print("     - [x] " + short(gap))
    bare = lacks_notes(text)
    if bare:
        print("FAIL notes: the ticket is closed without `## Build notes`, or the section is empty. Fill it, `none` when empty, by %s." % RULES)
    if failed:
        print("%d of %d Verify steps have no complete record. Each clause takes one line beneath its step:"
              % (failed, len(steps)))
        print("  " + FORM)
        print("Rules: the Verify section of %s" % RULES)
    if failed or boxes or failures or gaps or bare:
        sys.exit(1)
    print("Every recorded clause has a verdict. Check each judgment against the copied words before closure.")


if __name__ == "__main__":
    main()
