"""Bind each live case to the inputs it ran on and its observed output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def location(ticket, case):
    if not re.fullmatch(r"[\w.-]+", case):
        raise ValueError("invalid case ID")
    return ticket.parents[1] / "evidence" / ".runs" / ticket.stem / (case + ".json")


def staged_match(path, root):
    if not root or not path.is_relative_to(Path(root).resolve()):
        return
    relative = path.relative_to(Path(root).resolve()).as_posix()
    # Git applies the checkout's clean filters before comparing, including CRLF.
    result = subprocess.run(["git", "-C", root, "diff", "--quiet", "--", relative], capture_output=True)
    if result.returncode:
        raise ValueError("staged input differs from disk: " + relative)


def check(ticket, case, sources, root=None):
    target = location(ticket, case)
    data = json.loads(target.read_text(encoding="utf-8"))
    if data["case"] != case or not data["inputs"]:
        raise ValueError("wrong case or missing inputs")
    for name, expected in data["inputs"].items():
        staged_match((ticket.parent / name).resolve(), root)
        if digest(ticket.parent / name) != expected:
            raise ValueError("stale input " + name)
    for path in sources:
        staged_match(path, root)
        key = os.path.relpath(path, ticket.parent)
        record = data["outputs"].get(key)
        if not record or not record["checks"]:
            raise ValueError("unfinished case or uncaptured source " + key)
        if digest(path) != record["digest"]:
            raise ValueError("changed evidence " + key)
        verify(path, record["checks"])


def verify(path, checks):
    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"}:
        if not all(value.strip() and value.startswith("visual:") and value[7:].strip() for value in checks):
            raise ValueError("use visual:<observed end state> for a visual capture")
        return
    text = path.read_text(encoding="utf-8-sig")
    output = "\n".join(line for line in text.splitlines()
                      if not re.match(r"^\s*(?:user:|prompt:|\$ |>\s+\w+ \{)", line, re.I))
    for value in checks:
        if not value.strip() or re.fullmatch(r"(?i)(?:exit[=: ]*)?0|success|pass(?:ed)?", value.strip()):
            raise ValueError("check actual behavior, not exit status")
        if value not in output:
            raise ValueError("expected behavior absent from " + str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "record"])
    parser.add_argument("ticket", type=Path)
    parser.add_argument("case")
    parser.add_argument("args", nargs="+")
    args = parser.parse_args()
    ticket = args.ticket.resolve(strict=True)
    target = location(ticket, args.case)
    target.parent.mkdir(parents=True, exist_ok=True)
    if args.action == "start":
        inputs = {os.path.relpath(Path(p).resolve(), ticket.parent): digest(Path(p)) for p in args.args}
        data = dict(case=args.case, inputs=inputs, started=time.time_ns(), outputs={})
    else:
        path = Path(args.args[0]).resolve(strict=True)
        checks = args.args[1:]
        if not checks:
            raise ValueError("supply the expected behavior")
        data = json.loads(target.read_text(encoding="utf-8"))
        check(ticket, args.case, [])
        if path.stat().st_mtime_ns < data["started"]:
            raise ValueError("stale output predates case")
        verify(path, checks)
        data["outputs"][os.path.relpath(path, ticket.parent)] = dict(digest=digest(path), checks=checks)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False, mode="w", encoding="utf-8") as out:
        json.dump(data, out)
    os.replace(out.name, target)


if __name__ == "__main__":
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit("FAIL evidence: " + str(error))
