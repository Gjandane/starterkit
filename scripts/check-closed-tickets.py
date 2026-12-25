#!/usr/bin/env python3
"""Fail a commit that holds a closed ticket whose Verify record is incomplete.
Usage: python scripts/check-closed-tickets.py   (from anywhere in the repo)

The pre-commit hook runs it. A ticket is a staged `.scratch/**/issues/*.md` whose
staged Status is resolved, done or closed. One that HEAD already holds closed is
checked again only when it has a [shown] record: a ticket closed before the check
existed has none and stays editable. Each one goes through builder's check_verify.py, read from
the index: what the commit holds, not what the disk holds.

Skipped, and named: a ticket with no Verify step, and one closed unbuilt. Unbuilt
means a paragraph that opens with **Not run.**, no ticked box and no Verify record.

Exit 0: every ticket checked passes. Exit 1: names each that fails.
Exit 2: git could not be read.
"""
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

CHECKER = Path(__file__).resolve().parent.parent / "skills/engineering/builder/scripts/check_verify.py"
TICKET = re.compile(r"(?:^|/)\.scratch/.+/issues/[^/]+\.md$")
NOT_RUN = re.compile(r"^\*\*Not run\.?\*\*", re.M | re.I)
TICKED = re.compile(r"^\s*[-*+]\s+\[[xX]\]", re.M)

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("check_verify", CHECKER)
check_verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_verify)


def git(*args, cwd=None, env=None):
    return subprocess.run(["git", *args], capture_output=True, cwd=cwd, env=env)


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
        return done.stdout.decode("utf-8-sig", "replace") if done.returncode == 0 else ""

    staged = git("diff", "--cached", "--name-only", "--no-renames", "--diff-filter=AM", "-z", cwd=top, env=env)
    if staged.returncode:
        print(staged.stderr.decode("utf-8", "replace").strip(), file=sys.stderr)
        return 2
    failed = 0
    for path in filter(TICKET.search, staged.stdout.decode("utf-8").split("\0")):
        text = show(":" + path)
        if not check_verify.STATUS.search(text):
            continue
        if "[shown]" not in text and check_verify.STATUS.search(show("HEAD:" + path)):
            continue
        steps = check_verify.parse(text)
        if not steps:
            print("closed, no Verify step to check: " + path)
            continue
        records = [i for items in steps.values() for i in items if check_verify.fault(check_verify.evidence(i)) is None]
        if NOT_RUN.search(text) and not TICKED.search(text) and not records:
            print("closed as not run: " + path)
            continue
        # An empty --rev reads the ticket and its cited files from the index.
        done = subprocess.run([sys.executable, str(CHECKER), os.path.join(top, path), "--rev", ""],
                              capture_output=True, cwd=top, env=env)
        if done.returncode:
            failed += 1
            print("FAIL %s: it is closed, and check_verify.py exits %d:" % (path, done.returncode))
            print((done.stdout + done.stderr).decode("utf-8", "replace").rstrip())
    if failed:
        print("Complete the records and stage the ticket again, or set its Status back to open.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
