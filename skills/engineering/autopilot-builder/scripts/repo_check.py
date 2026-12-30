"""Run the repo's full check in the project folder and keep its complete output."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def command():
    args = json.loads(os.environ.get("AUTOPILOT_CHECK", "[]"))
    if not isinstance(args, list) or not all(isinstance(arg, str) and arg for arg in args):
        raise ValueError("AUTOPILOT_CHECK needs the repo check as a JSON argument list.")
    return args


def run(folder, log):
    args = command()
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("wb") as output:
        env = {key: value for key, value in os.environ.items() if key not in ("AUTOPILOT_CHECK", "AUTOPILOT_PROOF")}
        child = subprocess.Popen(args, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        with child:
            for chunk in iter(lambda: child.stdout.read1(65536), b""):
                output.write(chunk)
                sys.stdout.buffer.write(chunk)
                sys.stdout.buffer.flush()
        return child.returncode


def tree(folder):
    """A Git tree covers the entire repo, including paths outside the project folder."""
    def git(*args):
        return subprocess.check_output(["git", "-C", folder, *args])
    try:
        if git("status", "--porcelain", "-z", "--untracked-files=all", "--ignore-submodules=none", "--", ":/"):
            return None
        return git("rev-parse", "HEAD^{tree}").strip().decode("ascii")
    except subprocess.CalledProcessError:
        return None


def receipt(folder, log, tested):
    digest = hashlib.sha256()
    with log.open("rb") as output:
        for chunk in iter(lambda: output.read(65536), b""):
            digest.update(chunk)
    return {"folder": str(folder.resolve()), "command": command(), "tree": tested, "output": digest.hexdigest(), "exit": 0}


def covers(folder, proof, tested):
    try:
        saved = json.loads(proof.read_text(encoding="utf-8"))
        return saved == receipt(folder, proof.with_suffix(".log"), tested)
    except (OSError, ValueError):
        return False


if __name__ == "__main__":
    folder = Path.cwd()
    proof = Path(os.environ["AUTOPILOT_PROOF"])
    log = proof.with_suffix(".log")
    proof.unlink(missing_ok=True)
    before = tree(folder)
    code = run(folder, log)
    if not code and before and before == tree(folder):
        proof.write_text(json.dumps(receipt(folder, log, before)), encoding="utf-8")
    print(f"Repo check exit {code}, output {log}")
    sys.exit(code)
