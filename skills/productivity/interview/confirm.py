"""Close a saved confirmation round, or check the resulting Interview log."""
import argparse
import hashlib
from urllib.parse import unquote
import re
from pathlib import Path


def decision_stamp(log, text):
    decisions = re.search(r"(?ms)^## Settled decisions\s*\n(.*?)(?=^## |\Z)", text)
    if not decisions:
        return ""
    links = re.findall(r"\]\(([^)#\n]*?issues/[^)#\n]+\.md)(?:#[^)]*)?\)", decisions[1])
    inputs = sorted({link for link in links if "://" not in link})
    if not inputs:
        return ""
    digest = hashlib.sha256(decisions[1].strip().encode())
    for name in inputs:
        value = (log.parent / unquote(name)).read_text(encoding="utf-8-sig")
        digest.update(b"\0" + name.encode() + b"\0" + value.encode())
    return "Decision sources: " + digest.hexdigest() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--confirm", metavar="QNUMBER", help="the final question the user confirmed")
    parser.add_argument("--prepare", action="store_true", help="bind linked sources before asking")
    args = parser.parse_args()
    text = args.log.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^## Open questions[ \t]*\n", text)
    if len(sections) != 2:
        parser.error("expected one Open questions section")
    before, rest = sections
    questions, *tail = re.split(r"(?m)(?=^## )", rest, maxsplit=1)
    header = before.split("\n## ", 1)[0]
    try:
        stamp = decision_stamp(args.log, text)
    except OSError as error:
        parser.error(f"check linked decisions before continuing: {error}")
    if args.prepare:
        if args.confirm or not text.startswith("Status: open\n") or "confirmation pending" not in questions:
            parser.error("prepare only a pending confirmation")
        header = re.sub(r"(?m)^Decision sources: [^\n]*\n", "", header)
        args.log.write_bytes((header.replace("Status: open\n", "Status: open\n" + stamp, 1)
                              + text[len(before.split("\n## ", 1)[0]):]).encode("utf-8"))
        return
    if not args.confirm:
        recorded = re.findall(r"(?m)^Decision sources: .*?$", header)
        if recorded != ([stamp.strip()] if stamp else []):
            parser.error("linked decisions changed or unverified. Reconcile and confirm again")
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
    captured = re.findall(r"(?m)^Decision sources: .*?$", header)
    if captured != ([stamp.strip()] if stamp else []):
        parser.error("linked decisions changed or unverified. Reconcile and ask again")
    before = re.sub(r"(?m)^Decision sources: [^\n]*\n", "", header) + before[len(header):]
    before = before.replace("Status: open\n", f"Status: done\nFinal confirmation: {args.confirm}\n" + stamp, 1)
    closed = before + "## Open questions\nNone.\n"
    if tail:
        closed += "\n" + tail[0]
    args.log.write_bytes(closed.encode("utf-8"))


if __name__ == "__main__":
    main()
