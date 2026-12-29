"""Start or resume a ticket in a dedicated Git worktree."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8",
                            errors="replace", env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
    if result.returncode:
        sys.exit(result.stderr.strip() or "git failed")
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket", type=Path)
    parser.add_argument("--resume", action="store_true", help="resume only after the previous writer has stopped")
    args = parser.parse_args()
    root = Path(git("rev-parse", "--show-toplevel")).resolve()
    ticket = args.ticket.resolve(strict=True).relative_to(root)
    prefix = Path.cwd().resolve().relative_to(root)
    token = hashlib.sha256(ticket.as_posix().encode()).hexdigest()[:12]
    branch = "builder/" + token
    for block in git("worktree", "list", "--porcelain", "-z").split("\0\0"):
        fields = block.split("\0")
        if "branch refs/heads/" + branch in fields:
            tree = Path(fields[0].removeprefix("worktree "))
            if not args.resume:
                parser.error("existing build at " + str(tree / prefix) + ". Confirm the writer stopped before --resume")
            base = git("merge-base", "HEAD", branch)
            if not base or git("diff", "--name-only", base, "HEAD", "--", str(args.ticket)):
                parser.error("base ticket changed. Reconcile before resuming")
            if not (tree / ticket).is_file():
                parser.error("inspect incomplete worktree " + str(tree))
            print("Resume:", tree / prefix)
            return
    if args.resume:
        parser.error("no matching worktree to resume")
    if git("status", "--porcelain", "--", str(args.ticket)):
        parser.error("ticket has uncommitted changes. Preserve and reconcile them before isolation")
    git("ls-files", "--error-unmatch", "--", str(args.ticket))
    tree = Path(tempfile.mkdtemp(prefix="builder-" + token + "-"))
    try:
        git("worktree", "add", "-b", branch, str(tree), "HEAD")
    except SystemExit:
        if tree.exists() and not any(tree.iterdir()):
            tree.rmdir()
        raise
    print("Workspace:", tree / prefix)
    print("Branch:", branch)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
