#!/usr/bin/env python3
"""Reject rewritten ticket comments, new model names or effort levels and incomplete closed records.
Usage: python scripts/check-closed-tickets.py   (from anywhere in the repo)

The pre-commit hook checks each staged `.scratch/**/issues/*.md` for model names
and effort levels from the staged tier table. Existing lines in the same ticket may stay.

Verify applies when the staged Status is resolved, done or closed.
Recheck a closed ticket if either revision has Verify records. Older tickets
without records stay editable. Comments may only grow, even on open tickets. Builder's check_verify.py reads
each ticket and its evidence from the index. New verified builds need session IDs
and a portable summary when citing local evidence. Warn on a stale local rundown.

A merge brings in tickets that a commit on the other branch closed. Their receipts stay
in the worktree of that build, so only a ticket closed by this commit needs them here.

Skipped by Verify, and named: a ticket with no Verify step, and one closed unbuilt. Unbuilt
means a paragraph that opens with **Not run.**, no ticked box and no Verify record.

Exit 0: every ticket checked passes. Exit 1: names each that fails.
Exit 2: Git or the tier table could not be read.
"""
import importlib.util
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

CHECKER = Path(__file__).resolve().parent.parent / "skills/engineering/builder/scripts/check_verify.py"
TABLE = "docs/agents/model-tiers.md"
TICKET = re.compile(r"(?:^|/)\.scratch/.+/issues/[^/]+\.md$")
NOT_RUN = re.compile(r"^\*\*Not run\.?\*\*", re.M | re.I)
TICKED = re.compile(r"^\s*[-*+]\s+\[[xX]\]", re.M)

sys.dont_write_bytecode = True


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_verify = load(CHECKER)
check_comments = load(CHECKER.with_name("check_comments.py"))


sessions = load(CHECKER.parents[2] / "retro/sessions.py")
handoff = load(CHECKER.parents[2] / "rundown/handoff.py")


def has_session(text):
    ticket = sessions.Ticket("ticket.md", text=text)
    return bool(ticket.sessions) and not ticket.gap and all(
        sessions.REF.fullmatch(ref) and ref.lower().split("/")[0] not in {"none", "self", "unknown", "pending", "tbd", "todo"}
        for ref in ticket.sessions)


def summary(text):
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S)
    inside = False
    for _, line in sessions.unfenced(text):
        if sessions.HEADING.match(line):
            inside = line.strip().lower() == "## verification summary"
        elif inside and line.strip(" .*_-").lower() not in {"", "none", "pending", "todo", "tbd", "n/a"}:
            return True
    return False


def warn_stale(ticket):
    path = ticket.parent.parent / "rundown.md"
    try:
        match = handoff.entry(ticket, path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError):
        return
    if match and not match[0]:
        print(f"WARN stale rundown: {ticket.name} is closed but unchecked in {path}. Refresh with rundown.")


def shown(steps):
    return Counter((step, match["case"], match["clause"]) for step, items in steps.items()
                   for item in items if item.endswith(check_verify.VERDICT)
                   if (match := check_verify.CLAUSE.match(item)))


def git(*args, cwd=None, env=None):
    return subprocess.run(["git", *args], capture_output=True, cwd=cwd, env=env)


def model_pattern(table):
    """Use the harness columns, independent of the position of effort or purpose."""
    columns = []
    names = set()
    for line in table.splitlines():
        if not line.strip().startswith("|"):
            if columns:
                break
            continue
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if cells[0] == "Tier":
            harnesses = ("Claude Code", "Codex")
            if any(cells.count(name) != 1 for name in harnesses):
                return None
            columns = [cells.index(name) for name in harnesses]
        elif columns and not re.fullmatch(r":?-+:?", cells[0]):
            if any(i >= len(cells) or not cells[i] for i in columns):
                return None
            names.update(cells[i] for i in columns)
    if not names:
        return None
    options = "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True))
    return re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % options, re.I)


def effort_pattern(table):
    """The levels in the table's effort columns, written as a setting. Plain "low effort" and "high effort" are everyday words, so the reviewer judges those."""
    columns, levels = [], set()
    for line in table.splitlines():
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if cells[0] == "Tier":
            columns = [i for i, cell in enumerate(cells) if cell.endswith(" effort")]
        elif not line.strip().startswith("|"):
            columns = []
        elif not re.fullmatch(r":?-+:?", cells[0]):
            levels.update(cells[i] for i in columns if i < len(cells) and cells[i])
    if not levels:
        return None
    level = "(?:%s)" % "|".join(re.escape(name) for name in sorted(levels, key=len, reverse=True))
    plain = "(?:%s)" % "|".join(re.escape(name) for name in sorted(levels - {"low", "high"}) or ["(?!)"])
    return re.compile(rf"(?<![\w-])(?:effort(?:\W{{1,4}}|\s+level\W{{1,3}}){level}|`{level}`\s+effort|{plain}\s+effort)(?![\w-])", re.I)


def new_mentions(pattern, prior, text):
    """Each old line covers one identical line in the same ticket."""
    remaining = Counter(prior.splitlines())
    for number, line in enumerate(text.splitlines(), 1):
        if remaining[line]:
            remaining[line] -= 1
        else:
            for name in pattern.findall(line):
                yield number, name


def incoming(top, env):
    """The commits being merged. Git names them in GITHEAD_<commit> for a clean merge, and in MERGE_HEAD once it has stopped."""
    stopped = git("rev-parse", "--quiet", "--verify", "MERGE_HEAD", cwd=top, env=env).stdout.decode().split()
    return stopped + [name[8:].lower() for name in env if name.upper().startswith("GITHEAD_")]


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    # A hook's GIT_DIR makes the top level the current folder, so ask without it.
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX")}
    found = git("rev-parse", "--show-toplevel", env=env)
    if found.returncode:
        print(found.stderr.decode("utf-8", "replace").strip(), file=sys.stderr)
        return 2
    top = found.stdout.decode("utf-8").strip()
    # `git commit <path>` stages into a temporary index, named here, sometimes from the top level.
    if env.get("GIT_INDEX_FILE"):
        env["GIT_INDEX_FILE"] = os.path.join(top, env["GIT_INDEX_FILE"])

    def show(name):
        done = git("show", name, cwd=top, env=env)
        if done.returncode and name.startswith(":"):
            print("FAIL cannot read staged " + name[1:], file=sys.stderr)
            sys.exit(2)
        return done.stdout.decode("utf-8-sig", "replace") if done.returncode == 0 else ""

    staged = git("diff", "--cached", "--name-only", "--no-renames", "--diff-filter=AM", "-z", cwd=top, env=env)
    if staged.returncode:
        print(staged.stderr.decode("utf-8", "replace").strip(), file=sys.stderr)
        return 2
    tickets = list(filter(TICKET.search, staged.stdout.decode("utf-8").split("\0")))
    if not tickets:
        return 0
    pattern = model_pattern(show(":" + TABLE))
    if not pattern:
        print("FAIL cannot read model names from staged " + TABLE, file=sys.stderr)
        return 2

    efforts = effort_pattern(show(":" + TABLE))
    merging = incoming(top, env)

    failed = 0
    violations = False
    for path in tickets:
        text = show(":" + path)
        prior = show("HEAD:" + path)
        for number, name in new_mentions(pattern, prior, text):
            print("FAIL %s:%d: model name '%s'. Use a tier and keep settings in a cited log." % (path, number, name))
            violations = True
        for number, words in new_mentions(efforts, prior, text) if efforts else ():
            print("FAIL %s:%d: effort level '%s'. Name the tier, and cite the log line that shows the level." % (path, number, words))
            violations = True
        if not check_comments.preserved(check_comments.comments(prior), check_comments.comments(text)):
            print("FAIL %s: changed earlier comments. Restore them and append corrections." % path)
            violations = True
        lost = set(sessions.Ticket(path, text=prior).sessions) - set(sessions.Ticket(path, text=text).sessions)
        if lost:
            print(f"FAIL {path}: missing build session IDs: {', '.join(sorted(lost))}")
            violations = True
        if not check_verify.STATUS.search(text):
            continue
        warn_stale(Path(top) / path)
        steps = check_verify.parse(text)
        if check_verify.STATUS.search(prior):
            earlier = shown(check_verify.parse(prior))
            if not earlier and "[shown]" not in text:
                continue
            removed = earlier - shown(steps)
            if removed:
                failed += 1
                print("FAIL %s: removed Verify record for %s. Reopen before changing scope."
                      % (path, next(iter(removed))[2]))
                continue
        if not steps:
            if (not check_verify.STATUS.search(prior) and TICKED.search(text)
                    and not sessions.Ticket(path, text=text).decision and not has_session(text)):
                print(f"FAIL {path}: missing build session for completed work")
                failed += 1
            print("closed, no Verify step to check: " + path)
            continue
        records = [i for items in steps.values() for i in items if check_verify.fault(check_verify.evidence(i)) is None]
        if NOT_RUN.search(text) and not TICKED.search(text) and not records:
            print("closed as not run: " + path)
            continue
        # Keep historic omissions editable. Reopening a ticket starts a new build.
        new_build = not check_verify.STATUS.search(prior) or not shown(check_verify.parse(prior))
        if (new_build or has_session(prior)) and not has_session(text):
            print(f"FAIL {path}: missing build session. Run retro/sessions.py add with the build ID.")
            failed += 1
        if (new_build or summary(prior) or not check_verify.cites_evidence(check_verify.parse(prior))):
            if check_verify.cites_evidence(steps) and not summary(text):
                print(f"FAIL {path}: include results and limits under ## Verification summary.")
                failed += 1
        closed_here = new_build and not any(show(f"{commit}:{path}") == text for commit in merging)
        # An empty --rev reads the ticket and its cited files from the index.
        done = subprocess.run([sys.executable, str(CHECKER), os.path.join(top, path), "--rev", "",
                               *(["--require-live"] if closed_here else [])],
                              capture_output=True, cwd=top, env=env)
        if done.returncode:
            failed += 1
            print("FAIL %s: it is closed, and check_verify.py exits %d:" % (path, done.returncode))
            print((done.stdout + done.stderr).decode("utf-8", "replace").rstrip())
    if failed:
        print("Complete the records and stage the ticket again, or set its Status back to open.")
    return 1 if failed or violations else 0


if __name__ == "__main__":
    sys.exit(main())
