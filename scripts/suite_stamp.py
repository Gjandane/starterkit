"""Spares the pre-commit hook a test suite that already passed on the same files.
Usage: python scripts/suite_stamp.py run <suite>   runs it, unless its last pass was on the files as they are now
A pass is stored with a fingerprint of every file in the repo outside `.scratch/`, so any edit
elsewhere, or a new or deleted file, runs the suite again. CHECK_FRESH=1 always runs it.
A slow suite that people run by hand stores its own pass, with `fingerprint` and `save`.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SKIPPED = "passed before on these same files, not run again (CHECK_FRESH=1 to run it)"


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(["git", "-C", str(PLUGIN), *args], capture_output=True, env=env)
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else ""


def fingerprint():
    """A hash of the files on disk, or "" outside Git, where no pass is stored."""
    top = git("rev-parse", "--show-toplevel").strip()
    if not top:
        return ""
    whole = hashlib.sha256(sys.version.encode())
    names = git("ls-files", "-coz", "--exclude-standard", "--full-name", "--", ":/", ":(top,exclude,glob)**/.scratch/**", ":(top,exclude,glob)**/__pycache__/**", ":(top,exclude).claude/worktrees")
    for name in sorted(set(filter(None, names.split("\0")))):
        path = Path(top, name)
        if path.is_file():
            whole.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return whole.hexdigest()


def stamp(suite):
    return Path(git("rev-parse", "--path-format=absolute", "--git-path", "starterkit-suite-pass").strip(), Path(suite).name)


def save(suite, before):
    """Store a pass of the suite, when no file changed since `before` was taken at its start."""
    if before and before == fingerprint():
        path = stamp(suite)
        path.parent.mkdir(exist_ok=True)
        path.write_text(before, encoding="utf-8")


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "run":
        sys.exit(__doc__)
    suite, now = sys.argv[2], fingerprint()
    path = stamp(suite) if now else None
    if path and os.environ.get("CHECK_FRESH") != "1" and path.is_file() and path.read_text(encoding="utf-8") == now:
        print(f"{suite} {SKIPPED}")
        return 0
    code = subprocess.run([sys.executable if suite.endswith(".py") else "bash", suite]).returncode
    if code == 0:
        save(suite, now)
    return code


if __name__ == "__main__":
    sys.exit(main())
