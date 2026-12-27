"""List claim and resume problems separately in a saved ideas file.

Run it from the project folder, which cited paths start from.
Exit 0: no problems. Exit 1: at least one problem, or the file cannot be read.
"""
import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

# A quoted path can contain spaces. A bare citation needs a filename extension.
SPANS = r"\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*"
REFERENCE = re.compile(rf"`(?!\d+:)([^`\n]+?):({SPANS})`|(?<![\w./])([\w./-]+\.\w+):({SPANS})\b")


# A Run: that starts with a file read is a source read, which is never an Observed result.
SOURCE_READ = re.compile(r"\W*(?:read|reads|reading|reviewed?|source|sources|inspect\w*|code|markup|"
                         r"trace[sd]?|tracing|looked|viewed|cat|grep|sed|head|glob)\b", re.I)

COVERAGE = ("Checked:", "Not checked:")
# Lines that files of 0.1.28 still hold: one about the whole Walkthrough, one about a batch of ideas.
OUTCOME, FIRST = "Outcome:", "Why first:"
FINDING = re.compile(r"\b(?:Minor|Lesser(?: observations)?|Findings):", re.I)
STALL = re.compile(r"\bStall:\s*(?!none\b)\S", re.I)
# The two questions and the assumptions that go with a pending physical measurement.
QUESTIONS = ("Assumptions:", "Can change:", "Measurement:")
# A web address with a port looks like a citation.
ADDRESS = re.compile(r"(?:^|:)//|(?:^|\s)(?:localhost|\d+(?:\.\d+){3})$")
# A problem picked for interview may carry its evidence label without the record.
LABEL_ONLY = re.compile(r"\bEvidence:\s*(?:Observed|Predicted|Preference)\.?\s+Approach: open\b")
IDEA = re.compile(r"- \[(\w+|picked, *interviewed)\]\s+(.+)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def last_value(lines, label):
    values = [line[len(label):].strip() for line in lines if line.startswith(label)]
    return values[-1] if values else ""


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


def evidence_problems(line, physical=False, steps=None):
    """Validate one Evidence record. With steps, an Observed Run: must appear in a walkthrough step."""
    match = re.search(r"\bEvidence:\s*(Observed|Predicted|Preference)\b(.*)", line)
    if not match:
        yield "missing Evidence: Observed, Predicted or Preference"
        return
    label, detail = match.groups()
    if label == "Preference":
        if not re.search(r'["“][^"”\n]*\S[^"”\n]*["”]', detail):
            yield "Preference needs a user quote"
        return
    if physical and label == "Observed":
        yield "physical fit pending measurement must be Predicted"
    # An inline prediction cannot borrow fields from an earlier observation.
    parts = re.split(r"\bPredicted\b", detail)
    run = None
    if label == "Observed":
        observed = parts.pop(0)
        run = re.search(r"\bRun:\s*(.+?)\s*(?=\bResult:|$)", observed)
        if not run or not re.search(r"\w", run[1]):
            run = None
            yield "Observed needs Run: the command, call, calculation or user report made in this run"
        elif SOURCE_READ.match(run[1]) or not re.sub(REFERENCE, "", run[1]).strip(" .,;`"):
            run = None
            yield ("Observed Run: names a source read. Run that call, or label the fact Predicted "
                   "with Source, Settle and Blocked by")
        if not re.search(r"\bResult:\s*\S", observed):
            yield "Observed needs this run's Result"
    for prediction in parts:
        for key in ("Source:", "Settle:", "Blocked by:"):
            value = re.search(r"\b" + key + r"\s*(.+?)(?=\b(?:Source|Settle|Blocked by):|$)", prediction)
            if not value or re.match(r"\s*(?:none\b|n/a\b|$|Source:|Settle:|Blocked by:)", value[1], re.I):
                yield f"Predicted needs {key} Run any available offline check."
    if run and steps is not None and run[1].strip(" .") not in steps:
        yield "Observed Run: is in no Walkthrough step; copy the step's run"


def idea_title(body):
    """Ref marks the end of a modern title, which can itself contain a colon."""
    return body.split(": Ref:", 1)[0] if ": Ref:" in body else body.split(": ", 1)[0].rstrip(":")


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
        idea = IDEA.match(line)
        step = re.match(r"(\d+)[.)]\s+", line) if section.endswith("## Walkthrough") else None
        if line.startswith("#"):
            if line.startswith("## "):
                section = f"{number} {line}"
            kind, owner = None, line.strip("# ")
        elif idea:
            title = idea_title(idea[2])
            kind, owner = "idea", f'idea "{title}" (line {number})'
            ideas.setdefault(section, []).append(title)
        elif step:
            kind, owner = "step", f"walkthrough step {step[1]} (line {number})"
        elif line.startswith((*COVERAGE, OUTCOME)):
            kind, owner = None, "Walkthrough"
        elif section in ideas and line.startswith((FIRST, *QUESTIONS)):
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
                reasons += evidence_problems(record, kind == "idea" and section in asked,
                                             steps if kind == "idea" else None)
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


def anchor(heading):
    return re.sub(r"[^\w -]", "", heading.casefold()).replace(" ", "-")


def pick_key(link, path):
    target, _, fragment = link[2].strip("<>").partition("#")
    if target and Path(os.path.abspath(path.parent / unquote(target))) != Path(os.path.abspath(path)):
        fragment = ""
    title = re.sub(r" \(approach open\)$", "", link[1], flags=re.I)
    return unquote(fragment), title


def log_problem(folder, group, link, groups):
    """Only an explicit group name in the header or Concern identifies a different group."""
    target = unquote(link[2].strip("<>").partition("#")[0])
    if not target or re.match(r"[a-z][\w+.-]+:|[/\\]{2}", target, re.I):
        return f"Interview effort: {link[0]} check by hand"
    path = folder / target
    if path.name != "interview-log.md":
        path /= "interview-log.md"
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return  # The first interview creates the log.
    except (OSError, UnicodeError, ValueError) as error:
        return f"Interview effort: {link[0]} could not check log: {error}"
    for line in text.splitlines():
        if line.startswith("## ") and line != "## Concern":
            break
        match = re.search(r"(?:^|[.!?]\s+)(?:- )?(?:Feature )?Group:\s*(.+)", LINK.sub(r"\1", line), re.I)
        if match:
            name = match[1].strip(' "\u201c\u201d')
            if not re.match(re.escape(group) + r'["”]?(?:\.(?:\s|$)|$)', name, re.I):
                return f"Interview effort: {link[0]} log names {name}"
        for ref in LINK.finditer(line):
            target, _, fragment = ref[2].partition("#")
            if Path(target).name == "ideas.md" and fragment != "picked":
                name = groups.get(unquote(fragment))
                if name and name != group and ref[1].casefold() in (
                        "discovery map", "group", "feature group", name.casefold()):
                    return f"Interview effort: {link[0]} log links to {name}"


def resume_report(rows, path):
    """Match a map link by both topic and title, even when the map precedes the topics."""
    topics = set()
    picked_ideas = []
    trials = {}
    pending = []
    group_links = []
    groups = {}
    efforts = []
    problems = []
    group = None
    for section, kind, owner, line in rows:
        heading = section.partition("## ")[2]
        if heading == "Picked":
            if line.startswith("### "):
                group = line[4:]
                groups[anchor(group)] = group
            elif not group and line.startswith(("Pending trial:", "- Pending trial:")):
                value = line.partition(":")[2].strip()
                if value and value.casefold().rstrip(".") != "none":
                    pending.append(value)
            elif group and line.startswith("- Picks:"):
                group_links.extend((group, link) for link in LINK.finditer(line))
            elif group and line.startswith("- Interview effort:"):
                efforts.extend((group, link) for link in LINK.finditer(line))
        elif kind == "idea":
            if idea := IDEA.match(line):
                key = (anchor(heading), idea_title(idea[2]))
                topics.add(key)
                if idea[1] == "picked":
                    picked_ideas.append((key, owner, "Goal:" in line))
            if re.search(r"\bTrial:\s*pending\b", line):
                trials[key] = owner
    members = set()
    for name, link in group_links:
        key = pick_key(link, path)
        if key not in topics:
            problems.append((name, f"Picks: {link[0]} has no matching idea"))
        else:
            members.add(key)
    for name, link in efforts:
        if reason := log_problem(path.parent, name, link, groups):
            problems.append((name, reason))
    unmatched = []
    for value in pending:
        if link := LINK.match(value):
            key = pick_key(link, path)
        else:
            # An unlinked title identifies a trial only when the topic is unambiguous.
            matches = [key for key in topics if key[1] == value]
            key = matches[0] if len(matches) == 1 else None
        if not trials.pop(key, None):
            unmatched.append((value, "no matching Trial: pending"))
    problems.extend((owner, "missing Pending trial: link") for owner in trials.values())
    problems.extend(unmatched)
    # One older pick without a Goal field is its own group.
    if not groups and len(picked_ideas) == 1 and not picked_ideas[0][2]:
        members.add(picked_ideas[0][0])
    return problems, [owner for key, owner, _ in picked_ideas if key not in members]


def print_report(text, path):
    rows, ideas = read_rows(text)
    problems = claim_problems(rows, ideas)
    resume, reminders = resume_report(rows, path)
    print(f"Ideas: {sum(map(len, ideas.values()))}")
    for label, items in (("Claim problems", problems), ("Resume problems", resume)):
        print(f"\n{label}: {len(items)}")
        for owner, reason in items:
            print(f"- {owner}: {reason}")
    print(f"\nUngrouped picks: {len(reminders)}")
    for owner in reminders:
        print(f"- {owner}")
    print("\nWhether a source supports its claim: not checked. Read the cited lines to judge it.")
    return 1 if problems or resume else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ideas", type=Path)
    path = parser.parse_args().ideas
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        sys.exit(f"{path}: {error}")
    sys.exit(print_report(text, path))


if __name__ == "__main__":
    main()
