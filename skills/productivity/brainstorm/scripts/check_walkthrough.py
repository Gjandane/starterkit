"""Check the saved ideas file from the project folder.

--report lists every claim problem with its idea or walkthrough step.
--directions and --clean print the reply or closing question, or stop at the first problem.
"""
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

COVERAGE = ("Checked:", "Not checked:")
FINDING = re.compile(r"\b(?:Minor|Lesser(?: observations)?|Findings):", re.I)
STALL = re.compile(r"\bStall:\s*(?!none\b)\S", re.I)
# The two questions and the assumptions that go with a pending physical measurement.
QUESTIONS = ("Assumptions:", "Can change:", "Measurement:")
# A web address with a port looks like a citation.
ADDRESS = re.compile(r"(?:^|:)//|(?:^|\s)(?:localhost|\d+(?:\.\d+){3})$")
# A problem picked for interview may carry its evidence label without the record.
LABEL_ONLY = re.compile(r"\bEvidence:\s*(?:Observed|Predicted|Preference)\.?\s+Approach: open\b")


def fail(reason):
    sys.exit("Walkthrough: " + reason)


def last_value(lines, label):
    values = [line[len(label):].strip() for line in lines if line.startswith(label)]
    return values[-1] if values else ""


def field(lines, label):
    value = last_value(lines, label)
    if not value:
        fail("missing " + label)
    return value


def check_source(match):
    for reason in source_problems(match):
        fail(reason)


def source_problems(match):
    """Yield at most one reason per citation, however many of its spans are wrong."""
    path, spans = match.groups()[:2] if match[1] else match.groups()[2:]
    try:
        if not Path(path).is_file():
            yield f"{match[0]}: missing source file"
            return
        with Path(path).open(encoding="utf-8", errors="replace") as source:
            count = sum(1 for _ in source)
    except OSError as error:
        yield f"{match[0]}: {error}"
        return
    for span in spans.split(","):
        first, _, last = span.partition("-")
        if not 1 <= int(first) <= int(last or first) <= count:
            yield f"{match[0]} outside file ({count} lines)"
            return


def check_evidence(line, physical=False, steps=None):
    for ref in REFERENCE.finditer(line):
        check_source(ref)
    for reason, joiner in evidence_problems(line, physical, steps):
        fail(reason + joiner + line)


def evidence_problems(line, physical=False, steps=None):
    """Validate one Evidence record. With steps, an Observed Run: must appear in a walkthrough step.

    Yield each reason with the text that joins it to the quoted line.
    """
    match = re.search(r"\bEvidence:\s*(Observed|Predicted|Preference)\b(.*)", line)
    if not match:
        yield "missing Evidence: Observed, Predicted or Preference", " in "
        return
    label, detail = match.groups()
    if label == "Preference":
        if not re.search(r'["“][^"”\n]*\S[^"”\n]*["”]', detail):
            yield "Preference needs a user quote", ": "
        return
    if physical and label == "Observed":
        yield "physical fit pending measurement must be Predicted", ": "
    # An inline prediction cannot borrow fields from an earlier observation.
    parts = re.split(r"\bPredicted\b", detail)
    run = None
    if label == "Observed":
        observed = parts.pop(0)
        run = re.search(r"\bRun:\s*(.+?)\s*(?=\bResult:|$)", observed)
        if not run or not re.search(r"\w", run[1]):
            run = None
            yield "Observed needs Run: the command, call, calculation or user report made in this run", ": "
        elif SOURCE_READ.match(run[1]) or not re.sub(REFERENCE, "", run[1]).strip(" .,;`"):
            run = None
            yield ("Observed Run: names a source read. Run that call, or label the fact Predicted "
                   "with Source, Settle and Blocked by"), ": "
        if not re.search(r"\bResult:\s*\S", observed):
            yield "Observed needs this run's Result", ": "
    for prediction in parts:
        for key in ("Source:", "Settle:", "Blocked by:"):
            value = re.search(r"\b" + key + r"\s*(.+?)(?=\b(?:Source|Settle|Blocked by):|$)", prediction)
            if not value or re.match(r"\s*(?:none\b|n/a\b|$|Source:|Settle:|Blocked by:)", value[1], re.I):
                yield f"Predicted needs {key} Run any available offline check.", " "
    if run and steps is not None and run[1].strip(" .") not in steps:
        yield "Observed Run: is in no Walkthrough step; copy the step's run", ": "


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
    physical = any(line.startswith(QUESTIONS) for line in lines)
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
        for label in QUESTIONS:
            reply.append(label + " " + field(lines, label))
    reply.append("Choose a direction, More, or Pass.")
    reply.append(outcome + " Even if it were easy to use, would you want this result?")
    return "\n\n".join(reply)


def reply_words(reply):
    # A period separating two fields in a saved line is optional at a line break.
    return re.sub(r"\.(?=\s+(?:When|Consequence|Evidence):)", "", reply).split()


def read_rows(text):
    """Return every line as (section, kind, owner, line), with the ideas of each section.

    A section starts at a ## heading. The kind is idea, step or None, and the owner says where a
    problem on that line belongs. A wrapped line keeps the owner of the idea or step above it, until a
    blank line with unindented text after it.
    """
    rows, ideas = [], {}
    section, kind, owner, blank = "", None, "opening lines", False
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        idea = re.match(r"- \[\w+\]\s+(.+?)(?::\s|:?$)", line)
        step = re.match(r"(\d+)[.)]\s+", line) if section.endswith("## Walkthrough") else None
        if line.startswith("#"):
            if line.startswith("## "):
                section = f"{number} {line}"
            kind, owner = None, line.strip("# ")
        elif idea:
            kind, owner = "idea", f'idea "{idea[1]}" (line {number})'
            ideas.setdefault(section, []).append(idea[1])
        elif step:
            kind, owner = "step", f"walkthrough step {step[1]} (line {number})"
        elif line.startswith(("Checked:", "Not checked:", "Outcome:")):
            kind, owner = None, "Walkthrough"
        elif section in ideas and line.startswith(("Why first:", *QUESTIONS)):
            kind, owner = None, batch(ideas[section])
        elif raw.startswith("- ") or blank and line and line[0] == raw[0]:
            kind, owner = None, section.partition("## ")[2] or "opening lines"
        blank = not line
        rows.append((section, kind, owner, line))
    return rows, ideas


def batch(titles):
    return "ideas " + ", ".join(f'"{title}"' for title in titles)


def claim_problems(rows, ideas):
    """Return every claim problem as (owner, reason): line by line, then the missing fields."""
    problems = []
    walkthrough = [(kind, line) for section, kind, _, line in rows if section.endswith("## Walkthrough")]
    steps = "\n".join(line for kind, line in walkthrough if kind == "step") if walkthrough else None
    asked = {}
    for section, _, _, line in rows:
        if section in ideas and line.startswith(QUESTIONS):
            asked.setdefault(section, []).append(line)
    for section, kind, owner, line in rows:
        reasons = [reason for ref in REFERENCE.finditer(line) if not ADDRESS.search(ref[1] or ref[3])
                   for reason in source_problems(ref)]
        records = re.split(r"(?=\bEvidence:)", line)[1:] if kind else []
        if not records and kind == "step" and STALL.search(line):
            records = [line]
        for record in records:
            if not LABEL_ONLY.match(record):
                reasons += [reason for reason, _ in
                            evidence_problems(record, kind == "idea" and section in asked,
                                              steps if kind == "idea" else None)]
        if owner == "Walkthrough" and line.startswith(COVERAGE) and FINDING.search(line):
            reasons.append(f"{line.split(':')[0]}: holds finding fields; move them into saved notes")
        problems += [(owner, reason) for reason in reasons]
    if walkthrough:
        lines = [line for _, line in walkthrough]
        problems += [("Walkthrough", "missing " + label) for label in COVERAGE if not last_value(lines, label)]
        if not steps:
            problems.append(("Walkthrough", "missing numbered walkthrough step"))
    for section, lines in asked.items():
        problems += [(batch(ideas[section]), "pending measurement is missing " + label)
                     for label in QUESTIONS if not last_value(lines, label)]
    return problems


def print_report(text):
    rows, ideas = read_rows(text)
    problems = claim_problems(rows, ideas)
    print(f"Ideas: {sum(map(len, ideas.values()))}\n\nClaim problems: {len(problems)}")
    for owner, reason in problems:
        print(f"- {owner}: {reason}")
    print("\nResume problems: not checked"
          "\nWhether a source supports its claim: not checked. Read the cited lines to judge it.")
    return 1 if problems else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ideas", type=Path)
    parser.add_argument("--reply", type=Path, help="compare a saved reply with the rendered result")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--clean", action="store_true")
    mode.add_argument("--directions", action="store_true")
    mode.add_argument("--report", action="store_true", help="list every claim problem and exit 1 if there is one")
    args = parser.parse_args()
    if args.report and args.reply:
        parser.error("--reply compares a reply, and --report prints none")
    try:
        text = args.ideas.read_text(encoding="utf-8-sig")
    except OSError as error:
        fail(str(error))
    if args.report:
        sys.exit(print_report(text))
    section = re.search(r"^## Walkthrough[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        fail("missing ## Walkthrough")
    lines = [line.strip() for line in section[1].splitlines()]
    checked = field(lines, "Checked:")
    unrun = field(lines, "Not checked:")
    for coverage in (checked, unrun):
        if FINDING.search(coverage):
            fail("move finding fields out of Checked: and Not checked: into saved notes")
    if not any(re.match(r"\d+[.)]\s+\S", line) for line in lines):
        fail("missing numbered walkthrough step")
    for line in lines:
        if re.match(r"\d+[.)]\s+", line):
            # Evidence marks a stall. A trace step without one carries its citations only.
            if "Evidence:" in line or STALL.search(line):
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
