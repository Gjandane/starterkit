"""List claim and resume problems separately in a saved ideas file.

Run it from the project folder, which cited paths start from.
With --reply it checks a drafted reply instead, in three lists:
- Idea numbers and titles that stand alone. The agent leaves plain amounts.
- Missing from the reply, which holds it back: an empty draft, compared ideas without a paragraph, a
  risk or a cost row, free amounts beside real work, compared waits without a table or a row per idea or any pair, cells
  that skip what the reader can do, no retry after a failure, unknowns far from the table, daily totals
  without their check, signs, lead-ins and technical names.
- Wording to judge, which the agent may leave: paragraphs that seem to open with the change or to skip
  what stays, big ideas without size and first step, pairs without a row and
  clipped notes. Costs and paragraphs land here when no "Pick one" heads the reply.
Exit 0: no problems. Exit 1: at least one problem, or the file cannot be read.
"""
import argparse
from itertools import combinations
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
SECONDS, MINUTES, HOURS = r"(?:ms|s|secs?|seconds?)\b", r"(?:mins?|minutes?)\b", r"(?:hrs?|hours?)\b"
TIME = rf"(?:{SECONDS}|{MINUTES}|{HOURS})"
UNIT = rf"(?:{TIME}|(?:days?|of)\b)"
# What an idea's paragraph must say, found by the words people use for it.
STAYS = re.compile(r"\b(?:still|stays?|same|unchanged|nothing (?:else )?(?:would )?changes?|"
                   r"you(?:'d| would)? keep|as (?:it|they|you) (?:is|are|does|do|works?|looks?) (?:now|today)|as (?:before|now|today))\b", re.I)
RISK = re.compile(r"\b(?:unless|might|may|risk|wrong|lost|los[es]|fail(?:s|ed|ure)?|(?:could|can) (?:lose|fail|miss|vanish))\b", re.I)
CHANGE = re.compile(r"\b(?:would|could|will|at once|sooner|instantly|no longer)\b|\w'(?:d|ll)\b|"
                    r"^This (?:adds|gives|is|keeps|lets|makes|moves|puts|removes|shows|suits|takes|uses)\b", re.I)
# "You could lose your place" and "You can't share any sooner" tell the problem.
TROUBLE = re.compile(r"\b(?:can|could|may|might) (?:(?:\w+ )?(?:lose|miss|forget|overwrite|mistake|confuse)|[^.]*\bwrong)\b|\bcan(?:'t|not)\b", re.I)
# Work that needs nobody, and an amount of nothing.
IDLE = re.compile(r"(?:none|nothing|no|zero|free|[$€£]?0|(?:leave|keep) (?:it|things|everything) as|as (?:it )?is|unchanged)\b", re.I)
FREE = re.compile(r"(?:none|nothing|no|zero|free|[$€£]?0)\b", re.I)
COSTS = "||Work|Time to build and test|Money up front|Money to run it|"
# Arrows, long dashes and math signs, then "**Word:**" at the start of a line. A handoff recap keeps its four.
# "Catch:" and its kind introduce a clipped note where a person would write the sentence.
SIGN = re.compile("[\u2190-\u21ff\u2013\u2014\u2260\u2248\u00d7]")
LEAD_IN = re.compile(r"^\W*\*\*(?!(?:Problem|Outcome|Approach|Trial)\b)([^*\n]{1,40}:)\*\*", re.M)
CLIPPED = re.compile(r"(?:^|[.!?] |\| ?)\W*((?:The )?(?:[Cc]atch|Scope|Benefit|Gain|Price|Risk|Safeguard|Changes|Stays|Work|Cost|Trade-off|Downside|Upside):)", re.M)
# How a line opens on an idea's label, such as "- " or "### ".
OPENING = r"^[ ]*(?:[-#]+ )?"
# A sentence that starts like a note, without its subject or without any verb.
SUBJECTLESS = re.compile(r"(?:Might|May(?! is\b)|Could|Would|Says|Shows|Adds|Gives|Keeps|Needs|Makes|Takes|Removes|Lets|Goes|Avoids|"
                         r"Puts|Helps|Serves|Comes|Uses|Fits|Catch is|Short,)\s[^.!?]*")
VERBLESS = re.compile(r"(?:Fewer|Same|Still|No|Not)\s(?!.*(?:\b(?:is|are|was|were|has|have|had|can|could|will|would|may|might|"
                      r"do|does|did|gets?|needs?|changes?|costs?|loses?|minds?|knows?)\b|\w'(?:s|re|ve|d|ll)\b))[^.!?]*")
NUMBER_WORDS = "one|two|three|four|five|six|seven|eight|nine|ten"
AMOUNT = rf"\b(?:\d+(?:\.\d+)?|{NUMBER_WORDS})"
# "One minute, 30 seconds" is one wait.
WAIT = re.compile(rf"({AMOUNT})[\s-]?({TIME})(?:,?(?: and)? {AMOUNT}[\s-]?{TIME})?", re.I)
DURATION = re.compile(rf"(?:{AMOUNT}|\ban?|\bhalf an)[\s-]?{TIME}", re.I)
SAVING = re.compile(r"=|\b(?:sav(?:es?|ed|ing)|fewer|less|down|shorter|versus)\b", re.I)
JARGON = re.compile(r"\.scratch/\S*|\b[\w-]+\.(?:md|js|ts|tsx|jsx|py|html|css|json|ya?ml|toml|csv|txt|sh|sql|xml)\b|(?<![\w/:.<])/[a-z][\w-]+|\d+ ?ms\b")
AS_IS = re.compile(r"starterkit:|Not saved to |Pending trial:")
DAILY = re.compile(r"(?:/|\b(?:per|a|an|each|every) )\s?day\b|\bdaily\b", re.I)
IDEA = re.compile(r"[-*] \[(\w+(?:, *\w+)*)\]\s+(.+)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]*)\)")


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
    if not fragment or (target and Path(os.path.abspath(path.parent / unquote(target))) != Path(os.path.abspath(path))):
        return None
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
        plain = LINK.sub(r"\1", line).replace("**", "")
        match = re.search(r"(?:^|[.!?]\s+)(?:[-*] )?(?:Feature )?Group:\s*(.+)", plain, re.I)
        if match:
            name = match[1].strip(' "\u201c\u201d')
            # Prefer the longest complete group name before any following sentence.
            named = max((g for g in groups.values()
                         if re.match(re.escape(g) + r'["”]?(?:\.(?:\s|$)|$)', name, re.I)),
                        key=len, default=None)
            if named != group:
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
    eligible = set()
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
            elif group and line.startswith(("- Picks:", "* Picks:")):
                value = line.partition(":")[2].strip()
                unlinked = LINK.sub("", value).strip(" ,;.")
                if unlinked.casefold() not in ("", "none", "and") or not value:
                    problems.append((group, f"Picks: missing link for {unlinked or 'pick'}"))
                group_links.extend((group, link) for link in LINK.finditer(value))
            elif group and line.startswith(("- Interview effort:", "* Interview effort:")):
                if not LINK.search(line):
                    problems.append((group, "Interview effort: missing link"))
                efforts.extend((group, link) for link in LINK.finditer(line))
        elif kind == "idea":
            if idea := IDEA.match(line):
                key = (anchor(heading), idea_title(idea[2]))
                topics.add(key)
                if idea[1].replace(" ", "") in ("picked", "interviewed", "picked,interviewed"):
                    eligible.add(key)
                if idea[1] == "picked":
                    picked_ideas.append((key, owner, "Goal:" in line))
            if re.search(r"\bTrial:\s*pending\b", line):
                trials[key] = owner
    members = set()
    for name, link in group_links:
        key = pick_key(link, path)
        if key not in topics:
            problems.append((name, f"Picks: {link[0]} has no matching idea"))
        elif key not in eligible:
            problems.append((name, f"Picks: {link[0]} is not a pick"))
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


def numbered_ideas(rows, holding=""):
    """Yield the tags, number and exact title of each idea whose line holds the text. Older files can lack numbers."""
    for _, kind, _, line in rows:
        idea = IDEA.match(line) if kind == "idea" else None
        ref = re.search(r": Ref:\s*(\d+)", line)
        if idea and ref and holding in line:
            yield set(re.split(r", *", idea[1])), ref[1], idea_title(idea[2])


def reply_text(rows, reply):
    """Return the reply without bold and code marks, each "3. Title" as "3 Title", and a pattern for any whole label."""
    text = strip_marks(reply)
    labels = sorted(((ref, strip_marks(title)) for _, ref, title in numbered_ideas(rows)),
                    key=lambda label: len(label[1]), reverse=True)
    for ref, title in labels:
        text = re.sub(rf"(?<!\d){ref}[.)] (?={re.escape(title)}(?!\w))", f"{ref} ", text)
    return text, "|".join(re.escape(f"{ref} {title}") for ref, title in labels)


def short_references(rows, reply):
    """Yield (line number, mentions, line) for each reply line with an idea number or title on its own.

    Amounts with a unit are left out. A bare amount such as "1 instead of 50" can still be listed.
    """
    titles = {ref: strip_marks(title) for _, ref, title in numbered_ideas(rows)}
    if not titles:
        return
    text, whole = reply_text(rows, reply)
    # One number, or several joined as in 2/3. A title of one word is too common to search for alone.
    one = f"(?:{'|'.join(titles)})"
    names = [re.escape(title) + r"(?!\w)" for title in titles.values() if " " in title]
    number = re.compile("|".join([rf"(?<![\w.,:/-]){one}(?:[,/-]{one})*(?!\w|%|[.,:/-]\d|[\s-]?{UNIT})", *names]))
    for count, (line, shown) in enumerate(zip(text.splitlines(), reply.splitlines()), 1):
        if "Pending trial:" in line:
            continue
        if short := number.findall(re.sub(rf"(?<!\d)(?:{whole})(?!\w)", "label", line)):
            yield count, short, shown.strip()


def cells(row):
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def is_heading(name, line):
    return re.match(rf"[ ]*(?:#+ |\*\*|#+ \*\*){name}\b", line, re.I)


def compared_ideas(text, whole, deciding):
    """Return {title: (its label line, its paragraph)}, the paragraph None when the idea has none.

    Below a "Pick one" heading every idea is compared, however it is laid out.
    """
    # A label opens a paragraph when it has a line to itself. A blank line may follow it.
    paragraphs = {}
    for label in re.finditer(rf"{OPENING}({whole})(?: \(.*\))?:?[ ]*\n\s*", text, re.M):
        body = re.split(rf"\n\s*\n|{OPENING}(?:{whole})", text[label.end():], maxsplit=1, flags=re.M)[0]
        if body.strip():
            paragraphs[label[1]] = label[0], body.strip()
    for title in re.findall(rf"{OPENING}({whole})", text, re.M) if deciding else []:
        paragraphs.setdefault(title, None)
    return paragraphs


def cost_rows(text):
    """Return {first cell: the other cells} for the table of what each idea would take."""
    table = re.search(r"^[ ]*\|.*\bbuild.*\bup front\b.*\brun(?:ning)?\b.*\n((?:[ ]*\|.*\n?)+)", text, re.M | re.I)
    return {row[0]: row[1:] for row in map(cells, table[1].splitlines()[1:])} if table else {}


def decision_groups(reply, text, whole, compared):
    """Return one (choices, extras) pair of title lists per "Pick one" heading, in reply order."""
    groups, part, seen = [([], [])], 0, set()
    for shown, line in zip(reply.splitlines(), text.splitlines()):
        if is_heading("pick one", shown):
            groups.append(([], []))
            part = 0
        elif is_heading("extras", shown):
            part = 1
        elif (label := re.match(rf"{OPENING}({whole})", line)) and label[1] in compared and label[1] not in seen:
            seen.add(label[1])
            groups[-1][part].append(label[1])
    return groups


def account_gaps(rows, compared, costs):
    """Return (missing, to judge) for the paragraph and the row of costs each compared idea needs."""
    big = {f"{ref} {strip_marks(title)}" for _, ref, title in numbered_ideas(rows, "Size: big")}
    missing, judge = [], []
    for title, parts in compared.items():
        if title in big and parts and (gaps := [part for part in ("big", "first step") if part not in "".join(parts).lower()]):
            judge.append(f"{title}: {', '.join(gaps)}")
    for name, values in costs.items():
        if len(values) != 4 or not all(values):
            missing.append(f"{name}: incomplete cost row. Give work, build time, up-front and running costs")
    if len(compared) < 2:
        return missing, judge
    for title, parts in compared.items():
        if not parts:
            missing.append(f"{title}: put the label on its own line with a paragraph below it")
            continue
        if not RISK.search(parts[1]):
            missing.append(f"{title}: what could go wrong and what helps")
        gaps = [] if STAYS.search(parts[1]) else ["what stays the same"]
        opening = re.split(r"(?<=[.!?])\s", parts[1], maxsplit=1)[0]
        if CHANGE.search(opening) and not TROUBLE.search(opening):
            gaps.insert(0, "the reader's problem today as its first sentence")
        if gaps:
            judge.append(f"{title}: {', '.join(gaps)}")
    if unpriced := [title for title in compared if not any(re.match(rf"{re.escape(title)}(?!\w)", name) for name in costs)]:
        missing.append(f"What each would take: under {COSTS} add a row for {', '.join(unpriced)}, "
                       "even when the user wants no estimates. Then the amounts are Unknown")
    for name, values in costs.items():
        if len(values) != 4 or not all(values):
            continue
        work, *amounts = values
        if not IDLE.match(work) and any(FREE.match(amount) and "unknown" not in amount.lower() for amount in amounts):
            missing.append(f"{name}: it needs work, so write Unknown for each amount nobody has measured")
    return missing, judge


def wait_rows(timelines, groups, whole, costs):
    """Return (missing, to judge) for the ideas and pairs the tables of waits leave out."""
    named = [re.findall(whole, cells(row)[0]) for table in timelines for row in table[2].splitlines()] if whole else []
    singles = {labels[0] for labels in named if len(labels) == 1}
    pairs = [set(labels) for labels in named if len(labels) > 1]
    shown = {title for labels in named for title in labels}
    # A decision about wording needs no waits. One idea with a row shows that its whole decision has them.
    waiting = [group for group in groups if shown.intersection(*[group[0] + group[1]])] or groups
    missing, judge = [], []
    if absent := [title for choices, extras in waiting for title in choices + extras if title not in singles]:
        missing.append(f"waits table: add a row for each of these alone: {', '.join(absent)}")
    idle = {title for title in shown if any(name.startswith(title) and row and IDLE.match(row[0]) for name, row in costs.items())}
    for _, extras in waiting:
        for left, right in combinations(extras, 2):
            if not any({left, right} == pair for pair in pairs):
                judge.append(f"waits table: no row for {left} with {right}. Add it if compatible")
    if lone := [f"{choice} with {extra}" for choices, extras in waiting for extra in extras for choice in choices
                if choice not in idle and not any({choice, extra} == pair for pair in pairs)]:
        if pairs and costs:  # The costs tell which choice is today's, whose pairs match the extra alone.
            judge.append(f"waits table: no row for {', '.join(lone)}. Add each pair that works together")
        elif not pairs:
            missing.append("waits table: add a row for each pair that works together, such as a choice with an extra")
    return missing, judge


def reply_gaps(rows, reply):
    """Return what a reply to a nontechnical reader lacks or should not hold, and the wording to judge."""
    if not reply.strip():
        return ["the reply is empty"], []
    text, whole = reply_text(rows, reply)
    # Titles are permanent, and commands, links and two status lines are shown as they are.
    prose = re.sub(r"\]\([^)]*\)", "]", re.sub(whole, "label", text) if whole else text)
    deciding = any(is_heading("pick one", line) for line in reply.splitlines())
    compared = compared_ideas(text, whole, deciding) if whole else {}
    costs = cost_rows(text)
    missing, judge = account_gaps(rows, compared, costs)
    # A timeline is a table whose heading row holds two or more moments.
    timelines = [table for table in re.finditer(r"^[ ]*(\|.*)\n[ ]*\|[ :|-]+\n?((?:[ ]*\|.*\n?)*)", text, re.M)
                 if len(WAIT.findall(table[1])) + len(re.findall(r"right away", table[1], re.I)) > 1]
    waits = {(NUMBER_WORDS.split("|").index(number.lower()) + 1 if number.isalpha() else float(number), unit[0].lower())
             for number, unit in WAIT.findall(re.sub(r"[^.\n]*\bbuild\b.*(?:\n[ ]*\|.*)*", "", prose))}
    # Two ideas that each open a line are being compared, as paragraphs or in a list.
    side_by_side = set(re.findall(rf"{OPENING}({whole})", text, re.M)) if whole else set()
    if len(waits) > 1 and len(side_by_side) > 1 and not timelines:
        missing.append("waits: show the compared waits in one table with a column per time. Skip durations nobody waits for")
    if not deciding:
        # An idea dug into again needs no second account, and only the agent knows what it sent before.
        missing, judge = [], [*missing, *judge]
    if timelines:
        said = [cell for table in timelines for row in table[2].splitlines() for cell in cells(row)[1:]]
        if bare := list(dict.fromkeys(cell for cell in said if not re.search(r"\bcan(?:'t|not)?\b", cell, re.I))):
            missing.append(f"cells of the waits table: say what you can and can't do then, instead of {'; '.join(bare)}")
        absent, lone = wait_rows(timelines, decision_groups(reply, text, whole, compared) if whole else [], whole, costs)
        missing += absent
        judge += lone
        after = text[timelines[0].end():]
        if re.search(r"\bfail", text, re.I) and not re.search(r"\bretry\b|\b(?:try|press|save|send|upload|attach)\w*\b.{0,40}\bagain\b", text, re.I):
            missing.append("after the waits table: say whether the reader can retry after a failure, and until when")
        block = re.search(rf"{OPENING}(?:{whole})", after, re.M) if whole else None
        if block and "unknown" not in after[:block.start()].lower():
            missing.append("Unknown: list the unknown facts and guesses directly below the table of waits")
    if any(all(part.search(line) for part in (DURATION, DAILY, SAVING)) for line in text.splitlines()) \
            and not re.search(r"typical day", text, re.I):
        missing.append("daily total: add \"To check, count and time a typical day's <uses>.\"")
    jargon = {name[0] for line in prose.splitlines() if not AS_IS.search(line) for name in JARGON.finditer(line)}
    if signs := sorted(set(SIGN.findall(prose))):
        missing.append(f"signs to write as words: {' '.join(signs)}")
    if leads := list(dict.fromkeys([*LEAD_IN.findall(reply), *CLIPPED.findall(prose)])):
        missing.append(f"lead-ins to turn into sentences or headings: {' '.join(leads)}")
    if jargon:
        missing.append(f"names a shop owner won't know, to say in plain words: {', '.join(sorted(jargon))}")
    sentences = [sentence for line in prose.splitlines() if not re.match(r"\s*(?:\||#|[-*] )", line) and not AS_IS.search(line)
                 for sentence in re.split(r"(?<=[.!?])\s+", line.strip()) if not sentence.endswith("?")]
    notes = [found[0].strip() for sentence in sentences for part in re.split(r"(?<=:)\s+", sentence)
             if (found := SUBJECTLESS.match(part) or VERBLESS.match(part))]
    if notes:
        judge.append(f"notes to write as whole sentences, with a subject and a verb: {'; '.join(notes)}")
    return missing, judge


def strip_marks(text):
    return re.sub(r"[*`]", "", text)


def review_gaps(rows, reply, updates=()):
    """Review state survives a new session. Progress is public too."""
    for update in updates:
        if re.search(r"\breview(?:er|['’]s)?\b.{0,150}\b(?:recommend\w*|prefer\w*|favor\w*|advis\w*|suggest\w*|would|chose|pick\w*)\b",
                     update, re.I | re.S):
            yield "review recommendation in progress. Give both views together in the checked reply"
    for _, kind, _, line in rows:
        if kind != "idea" or "Review:" not in line:
            continue
        history = line.rsplit("Review:", 1)[1]
        status = re.findall(r"\b(declined|completed|accepted|unanswered|postponed)\b", history, re.I)
        if not status or status[-1].lower() != "declined":
            continue
        labels = list(numbered_ideas([(0, kind, "", line)]))
        if not labels:
            continue
        _, ref, title = labels[0]
        label = f"{ref} {strip_marks(title)}"
        plain, whole = reply_text(rows, reply)
        # A label for a different idea cannot satisfy this one.
        entries = re.split(rf"(?m)(?=^{OPENING}(?:{whole})(?!\w))", plain)
        sections = [entry for entry in entries if re.search(rf"(?<!\w){re.escape(label)}(?!\w)", entry)]
        if sections and not any("independent review declined" in part.lower() for part in sections):
            yield label + ": keep Independent review declined beside its advice"


def print_reply_check(text, reply, updates=(), sent=None):
    rows, _ = read_rows(text)
    found = list(short_references(rows, reply))
    print(f"Lines with an idea number or title on its own: {len(found)}")
    for count, short, line in found:
        print(f"- line {count}: {', '.join(short)} in: {line}")
    missing, judge = reply_gaps(rows, reply)
    missing.extend(review_gaps(rows, reply, updates))
    if sent is not None and sent.rstrip("\n") != reply.rstrip("\n"):
        missing.append("sent reply differs from the checked draft")
    for title, gaps in (("Missing from the reply", missing), ("Wording to judge", judge)):
        print(f"\n{title}: {len(gaps)}")
        for gap in gaps:
            print(f"- {gap}")
    if missing:
        print("An amount nobody can support is still written, as Unknown. Skip a duration nobody waits for.")
    if found:
        print("\nNOT READY TO SEND while a number or title above means an idea without its whole label. Letter any other "
              "list. Leave plain amounts.")
    if judge:
        print("\nRead each line to judge as the reader would. Fix what they would stumble on, and leave a sentence that already "
              "reads well. Skip ideas an earlier reply compared in full. If this reply is the first to compare them, head the "
              "decision **Pick one**.")
    if missing:
        print("\nNOT READY TO SEND while anything is missing. Fix it in the file, then run this again.")
        return 1
    # An agent likes to announce the reply first, which the reader never asked for.
    print("\n" + ("After that, send" if found or judge else "Send") + " the file alone, as it is, with no status "
          "line first. The reader never sees these checks, so \"Checks done\" would puzzle them. Your first words are: "
          + " ".join(reply.split()[:8]))
    return 1 if found or judge else 0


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
    # Last on purpose: the reply is written right after this output.
    labels = [f"{ref} {title}" for tags, ref, title in numbered_ideas(rows) if not tags & {"parked", "rejected"}]
    if labels:
        print("\nNow save the whole reply as reply.md beside the ideas file and run this script again with "
              "--reply \"<reply.md path>\" added. Copy the whole label at every mention, in tables, "
              "conditions and questions too. Use letters for any other list, since these numbers belong to ideas:")
        print("\n".join(labels))
    return 1 if problems or resume else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ideas", type=Path)
    parser.add_argument("--reply", type=Path, help="check a drafted reply instead")
    parser.add_argument("--sent", type=Path, help="compare public reply against --reply")
    parser.add_argument("--progress", type=Path, action="append", default=[], help="one public update before --reply")
    args = parser.parse_args()
    if not args.reply and (args.progress or args.sent):
        parser.error("--progress and --sent require --reply")
    path = args.ideas
    try:
        text = path.read_text(encoding="utf-8-sig")
        if args.reply:
            path = args.reply
            updates = [file.read_text(encoding="utf-8-sig") for file in args.progress]
            sent = args.sent.read_text(encoding="utf-8-sig") if args.sent else None
            sys.exit(print_reply_check(text, path.read_text(encoding="utf-8-sig"), updates, sent))
    except (OSError, UnicodeError) as error:
        sys.exit(f"{path}: {error}")
    sys.exit(print_report(text, path))


if __name__ == "__main__":
    main()
