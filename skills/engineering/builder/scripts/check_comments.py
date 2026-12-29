#!/usr/bin/env python3
"""Keep a local ticket's earlier comments intact, including uncommitted ones.

check_comments.py save  TICKET SNAPSHOT   before the first ticket edit
check_comments.py check TICKET SNAPSHOT   before committing or handing off

Use a new private snapshot outside the repo. Exit 1 on a history change,
2 on a file or usage error. Python 3.8 or later, standard library only.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path


def comments(text):
    """Keep subheadings and examples. Ignore blank separators between sections."""
    lines = text.split("\n")
    sections = []
    start = fence = None
    for i, line in enumerate(lines):
        if fence:
            if fence.fullmatch(line):
                fence = None
            continue
        mark = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if mark:
            token = mark[1]
            fence = re.compile(r" {0,3}%s{%d,}[ \t]*" % (token[0], len(token)))
        elif re.match(r"^ {0,3}#{1,2}(?:\s|$)", line):
            if start is not None:
                sections.append(lines[start:i])
            start = i if re.fullmatch(r"##\s+Comments", line.strip(), re.I) else None
    if start is not None:
        sections.append(lines[start:])
    for section in sections:
        while not section[-1].strip():
            section.pop()
    return sections


def preserved(previous, current):
    """Each old section remains a prefix of the corresponding new one."""
    return all(index < len(current) and current[index][:len(original)] == original
               for index, original in enumerate(previous))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("save", "check"))
    parser.add_argument("ticket", type=Path)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        ticket = str(args.ticket.resolve(strict=True))
        current = comments(args.ticket.read_text(encoding="utf-8-sig"))
        if args.mode == "save":
            with open(args.snapshot, "x", encoding="utf-8",
                      opener=lambda path, flags: os.open(path, flags, 0o600)) as output:
                json.dump({"ticket": ticket, "comments": current}, output)
            print("Saved comments to %s" % args.snapshot)
            return 0
        saved = json.loads(args.snapshot.read_text(encoding="utf-8"))
        if Path(saved["ticket"]) != Path(ticket):
            parser.error("snapshot belongs to another ticket")
        if not preserved(saved["comments"], current):
            print("FAIL %s: changed earlier comments. Restore them from %s and append corrections."
                  % (args.ticket, args.snapshot), file=sys.stderr)
            return 1
    except FileExistsError:
        parser.error("snapshot already exists, keep the original for this run")
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print("Earlier comments preserved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
