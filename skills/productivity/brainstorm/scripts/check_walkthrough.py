"""Read the saved Walkthrough from the project and print the reply or closing question."""
import argparse
import re
import sys
from pathlib import Path

# A quoted path can contain spaces. A bare citation needs a filename extension.
SPANS = r"\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*"
REFERENCE = re.compile(rf"`(?!\d+:)([^`\n]+?):({SPANS})`|(?<![\w./])([\w./-]+\.\w+):({SPANS})\b")


# A Run: that starts with a file read is a source read, which is never an Observed result.
SOURCE_READ = re.compile(r"\W*(?:read|reads|reading|reviewed?|source|sources|inspect\w*|code|markup|"
                         r"trace[sd]?|tracing|looked|viewed|cat|grep|sed|head|glob)\b", re.I)


def fail(reason):
    sys.exit("Walkthrough: " + reason)


def field(lines, label):
    values = [line[len(label):].strip() for line in lines if line.startswith(label)]
    if not values or not values[-1]:
        fail("missing " + label)
    return values[-1]


def check_source(match):
    path, spans = match.groups()[:2] if match[1] else match.groups()[2:]
    try:
        if not Path(path).is_file():
            fail(f"{match[0]}: missing source file")
        with Path(path).open(encoding="utf-8", errors="replace") as source:
            count = sum(1 for _ in source)
    except OSError as error:
        fail(f"{match[0]}: {error}")
    for span in spans.split(","):
        first, _, last = span.partition("-")
        if not 1 <= int(first) <= int(last or first) <= count:
            fail(f"{match[0]} outside file ({count} lines)")


def check_evidence(line, physical=False, steps=None):
    """Validate one Evidence record. With steps, an Observed Run: must appear in a walkthrough step."""
    runs = []
    check_record(line, physical, runs)
    for run in runs:
        if steps is not None and run not in steps:
            fail("Observed Run: is in no Walkthrough step; copy the step's run: " + line)


def check_record(line, physical, runs):
    for ref in REFERENCE.finditer(line):
        check_source(ref)
    match = re.search(r"\bEvidence:\s*(Observed|Predicted|Preference)\b(.*)", line)
    if not match:
        fail("missing Evidence: Observed, Predicted or Preference in " + line)
    label, detail = match.groups()
    if label == "Preference":
        if not re.search(r'["“][^"”\n]*\S[^"”\n]*["”]', detail):
            fail("Preference needs a user quote: " + line)
        return
    if physical and label == "Observed":
        fail("physical fit pending measurement must be Predicted: " + line)
    # An inline prediction cannot borrow fields from an earlier observation.
    parts = re.split(r"\bPredicted\b", detail)
    if label == "Observed":
        observed = parts.pop(0)
        run = re.search(r"\bRun:\s*(.+?)\s*(?=\bResult:|$)", observed)
        if not run or not re.search(r"\w", run[1]):
            fail("Observed needs Run: the command, call, calculation or user report made in this run: " + line)
        if SOURCE_READ.match(run[1]) or not re.sub(REFERENCE, "", run[1]).strip(" .,;`"):
            fail("Observed Run: names a source read. Run that call, or label the fact Predicted "
                 "with Source, Settle and Blocked by: " + line)
        if not re.search(r"\bResult:\s*\S", observed):
            fail("Observed needs this run's Result: " + line)
        runs.append(run[1].strip(" ."))
    for prediction in parts:
        for key in ("Source:", "Settle:", "Blocked by:"):
            value = re.search(r"\b" + key + r"\s*(.+?)(?=\b(?:Source|Settle|Blocked by):|$)", prediction)
            if not value or re.match(r"\s*(?:none\b|n/a\b|$|Source:|Settle:|Blocked by:)", value[1], re.I):
                fail("Predicted needs " + key + " Run any available offline check. " + line)


def ranked_reply(text, outcome, steps):
    section = re.search(r"^## Directions[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        fail("missing ## Directions")
    lines = [line.strip() for line in section[1].splitlines()]
    choices = [line for line in lines if line.startswith("- [raw] ")]
    if not 1 <= len(choices) <= 3:
        fail("Directions needs one to three ranked raw choices")
    if sum(line.startswith("Why first:") for line in lines) != 1:
        fail("Directions needs exactly one Why first: for the current batch")
    questions = ("Assumptions:", "Can change:", "Measurement:")
    physical = any(line.startswith(questions) for line in lines)
    reply = []
    for number, choice in enumerate(choices, 1):
        parts = re.fullmatch(r"- \[raw\] (.+?): Who: (.+?) When: (.+?) Consequence: (.+?) Evidence: "
                             r"(Observed|Predicted|Preference)\b(.*)", choice)
        if not parts:
            fail("direction needs title, Who:, When:, Consequence: and Evidence: " + choice)
        check_evidence(choice, physical, steps)
        title, who, when, consequence, evidence, detail = parts.groups()
        reply.append(f"{number}. {title}\n   Who: {who}\n   When: {when}\n"
                     f"   Consequence: {consequence}\n   Evidence: {evidence}{detail}")
    reply.append("Why first: " + field(lines, "Why first:"))
    if physical:
        for label in questions:
            reply.append(label + " " + field(lines, label))
    reply.append("Choose a direction, More, or Pass.")
    reply.append(outcome + " Even if it were easy to use, would you want this result?")
    return "\n\n".join(reply)


def reply_words(reply):
    # A period separating two fields in a saved line is optional at a line break.
    return re.sub(r"\.(?=\s+(?:When|Consequence|Evidence):)", "", reply).split()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ideas", type=Path)
    parser.add_argument("--reply", type=Path, help="compare a saved reply with the rendered result")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--clean", action="store_true")
    mode.add_argument("--directions", action="store_true")
    args = parser.parse_args()
    try:
        text = args.ideas.read_text(encoding="utf-8-sig")
    except OSError as error:
        fail(str(error))
    section = re.search(r"^## Walkthrough[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        fail("missing ## Walkthrough")
    lines = [line.strip() for line in section[1].splitlines()]
    checked = field(lines, "Checked:")
    unrun = field(lines, "Not checked:")
    for coverage in (checked, unrun):
        if re.search(r"\b(?:Minor|Lesser(?: observations)?|Findings):", coverage, re.I):
            fail("move finding fields out of Checked: and Not checked: into saved notes")
    if not any(re.match(r"\d+[.)]\s+\S", line) for line in lines):
        fail("missing numbered walkthrough step")
    for line in lines:
        if re.match(r"\d+[.)]\s+", line):
            # Evidence marks a stall. A trace step without one carries its citations only.
            if "Evidence:" in line or re.search(r"\bStall:\s*(?!none\b)\S", line, re.I):
                check_evidence(line)
            else:
                for ref in REFERENCE.finditer(line):
                    check_source(ref)
        else:
            for ref in REFERENCE.finditer(line):
                check_source(ref)
    # A citation in any bucket must lie inside its file, not only those in the reply.
    for line in text.splitlines():
        for ref in REFERENCE.finditer(line):
            check_source(ref)
    if args.clean:
        reply = (f"Nothing important surfaced.\n\nChecked: {checked}\nNot checked: {unrun}\n\n"
                 "Would you like to broaden the search or stop here?")
    else:
        steps = "\n".join(line for line in lines if re.match(r"\d+[.)]\s+", line))
        reply = ranked_reply(text, field(lines, "Outcome:"), steps)
    if args.reply:
        try:
            saved = args.reply.read_text(encoding="utf-8-sig")
        except OSError as error:
            fail(str(error))
        if reply_words(saved) != reply_words(reply):
            fail(f"{args.reply}: reply differs from the saved selection")
    print(reply)


if __name__ == "__main__":
    main()
