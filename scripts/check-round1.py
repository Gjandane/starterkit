"""Check a group interview's opening questions against its Opening's Uncertain line.

Usage: python scripts/check-round1.py <reply file> [<reply file> ...]

Reads the saved replies (drive-skill.sh .out files) of one opening, in order.
Leave out a reply that only asks which interview to continue.
The Uncertain and Trial lines come from the first file. An opening question is
every "❓ **Q<n>** - **<title>**" after the Uncertain line in the first file,
and from the top in each later file, up to that file's "Saved to" line. The
rule (interview's INTERVIEW-LOG.md, Opening) titles each opening question with
an Uncertain item word for word, items separated by ";". A title maps to an
item only when the two are equal, case and surrounding whitespace and
punctuation aside. The title "Trial verdict" maps to a Trial line that says
pending. Prints one line per question, repeats after a resume included, then
one count for all files. Exits 0 when all titles match, 1 when any is flagged,
2 when the first file has no Uncertain line or no file has an opening question.
"""
import re
import sys
from pathlib import Path

OK, FLAGGED, BAD_INPUT = 0, 1, 2
LABEL = r"^\s*(?:[-*]\s+)?\**{}\**\s*:?\s*\**\s*:?\s*(.*)$"
QUESTION = re.compile(r"❓\s*\**Q(\d+)\**\s*-\s*\**(.+?)\**\s*$")
EDGE = " \t*_`\"'.,;:!?()[]-"


def norm(text):
    return text.strip(EDGE).lower()


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    paths = argv[1:]
    if not paths or "-h" in paths or "--help" in paths:
        print(__doc__.strip())
        return OK if paths else BAD_INPUT
    lines, *later = [Path(p).read_text(encoding="utf-8").splitlines() for p in paths]
    uncertain = re.compile(LABEL.format("Uncertain"), re.I)
    trial = re.compile(LABEL.format("Trial"), re.I)
    start = next((i for i, l in enumerate(lines) if uncertain.match(l)), None)
    if start is None:
        print(f"{paths[0]}: no Opening Uncertain line", file=sys.stderr)
        return BAD_INPUT
    items = [i.strip(EDGE) for i in uncertain.match(lines[start]).group(1).split(";")]
    items = [i for i in items if i]
    pending = any(trial.match(l) and "pending" in l.lower() for l in lines[:start])
    questions = []
    for part in (lines[start + 1:], *later):
        for line in part:
            if line.startswith("Saved to"):
                break
            m = QUESTION.search(line)
            if m:
                questions.append((m.group(1), m.group(2).strip()))
    if not questions:
        print(f"{', '.join(paths)}: no round 1 question after the Uncertain line", file=sys.stderr)
        return BAD_INPUT
    flagged = 0
    for number, title in questions:
        t = norm(title)
        hit = next((i for i in items if t and t == norm(i)), None)
        if hit is None and t == "trial verdict" and pending:
            hit = "Trial: pending"
        if hit is None:
            flagged += 1
            hit = "NOT ON UNCERTAIN LINE"
        print(f"Q{number} {title} -> {hit}")
    print(f"{len(questions)} questions, {flagged} flagged")
    return FLAGGED if flagged else OK


if __name__ == "__main__":
    sys.exit(main(sys.argv))
