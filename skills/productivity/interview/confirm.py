"""Close a saved confirmation round, or check the resulting Interview log."""
import argparse
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--confirm", metavar="QNUMBER", help="the final question the user confirmed")
    args = parser.parse_args()
    text = args.log.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^## Open questions[ \t]*\n", text)
    if len(sections) != 2:
        parser.error("expected one Open questions section")
    before, rest = sections
    questions, *tail = re.split(r"(?m)(?=^## )", rest, maxsplit=1)
    header = before.split("\n## ", 1)[0]
    if not args.confirm:
        if not text.startswith("Status: done\n") or not re.search(
                r"(?m)^Final confirmation: Q[0-9]+$", header):
            parser.error("done requires a Final confirmation from a separate round")
        if questions.strip() != "None.":
            parser.error("Open questions must be empty after confirmation")
        return

    if not text.startswith("Status: open\n") or "\nFinal confirmation:" in header:
        parser.error("expected an open log without a previous confirmation")
    pending = re.fullmatch(r"- (Q[0-9]+) \(interview, confirmation pending\): [^\n]+",
                           questions.strip())
    if not pending or pending[1] != args.confirm:
        parser.error(f"expected {args.confirm} as the only pending confirmation question")
    before = before.replace("Status: open\n", f"Status: done\nFinal confirmation: {args.confirm}\n", 1)
    closed = before + "## Open questions\nNone.\n"
    if tail:
        closed += "\n" + tail[0]
    args.log.write_bytes(closed.encode("utf-8"))


if __name__ == "__main__":
    main()
