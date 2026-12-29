"""The short triage review of an effort before an Autopilot run: the form in which a model answers, the proof it has to give, and what the answer changes in an Issue.

SHORT-REVIEW.md tells the model how to review. The Autopilot imports this file, starts the session, looks up what it cites and writes the result on its run's branch.
Only two of the Triage roles come out of it: `ready-for-agent`, with an agent brief, and `needs-info`, with a question. Everything else waits for the user.
"""
import datetime as dt
import hashlib
import re

import needs
from needs import MODEL, field, flat, head_of, label

READY, OPEN = "ready-for-agent", "needs-info"
WAITING = "needs-triage"
AGAINST = {"solved": "It looks solved already", "rejected": "It was rejected before", "decided": "A settled decision speaks against it"}
CLAIMS = 200  # the most characters of a quote that the user is shown

TEXTS = {"type": "array", "items": needs.TEXT}
EVIDENCE = {"type": "array", "items": needs.shape(file=needs.TEXT, command=needs.TEXT, quote=needs.TEXT)}


def choice(*words):
    return {"type": "string", "enum": [*words]}


ONE = needs.FINDINGS["properties"]["issues"]["items"]["properties"]
ANSWER = needs.shape(reviews={"type": "array", "items": needs.shape(
    issue=needs.TEXT, decision=choice("ready", "question"),
    claims={"type": "array", "items": needs.shape(claim=needs.TEXT, holds={"type": "boolean"}, how=choice("reused", "checked"), evidence=EVIDENCE)},
    against={"type": "array", "items": needs.shape(why=choice(*AGAINST), says=needs.TEXT, evidence=EVIDENCE)},
    questions=TEXTS, settles=TEXTS,
    brief=needs.shape(category=choice("bug", "enhancement"), summary=needs.TEXT, current=needs.TEXT, desired=needs.TEXT, interfaces=TEXTS, criteria=TEXTS, verify=TEXTS, out_of_scope=TEXTS,
                      tier=choice("light", "standard", "heavy", "exacting"), where=choice("cli", "desktop", "cloud")),
    needs=ONE["needs"], doubts=ONE["doubts"])})


# --- what an Issue says of an earlier review -----------------------------------

NOTES = "## Triage Notes"
WANTED = re.compile(r"^\*\*What we still need[^\n]*\*\*[^\n]*\n((?:[ \t]*\n|(?:[-*+]|\d+[.)])[ \t]+[^\n]*(?:\n|\Z)|[ \t]+\S[^\n]*(?:\n|\Z))*)", re.M)  # the list below it and no more, since a reply may follow
REVIEWED = re.compile(r"^\*\*Reviewed against:\*\* this Issue at `(\w+)`(.*)$", re.M)
SEEN = re.compile(r"; `([^`]+)`(?: at `(\w+)`|, not there)")
BOX = re.compile(r"^\s*[-*+] \[.\] +\S", re.M)
VERIFY = re.compile(r"^(?:\*\*Verify(?::\*\*|\*\*:)|## Verify)[^\n]*\n+[ \t]*[-*+\d]", re.M)
RECORDS = re.compile(r"^#{1,6}\s+(?:Build notes|Comments|Repair history)\b", re.I | re.M)  # as check_verify.py has it: what stands from there on is no criterion


def whole(text):
    """The print of an Issue's whole text, by which a decision made on it is known to fit."""
    return hashlib.sha256(flat(text).encode("utf-8")).hexdigest()


def words_print(text):
    """The print of what an Issue says, apart from its Status and from this line itself. A reply, an edit and new output pasted into it all change it."""
    return hashlib.sha256(flat(re.sub(rf"{label('Status')}.*$", "", REVIEWED.sub("", text), count=1, flags=re.M | re.I)).encode("utf-8")).hexdigest()[:10]


def masked(text):
    """The text with its code blocks blanked out, each character in its place, so that an example in one is taken for nothing."""
    return re.sub(r"^[ \t]*(```|~~~).*?^[ \t]*\1", lambda block: re.sub(r"[^\r\n]", " ", block[0]), text, flags=re.M | re.S)


def latest_questions(text):
    """Where the latest triage notes ask, as a match. The notes of this review stand above the comments, so older ones can stand below them."""
    ours = [*REVIEWED.finditer(text)]
    found = [*WANTED.finditer(text, 0, ours[-1].start() if ours else len(text))] or [*WANTED.finditer(text)]
    return found[-1] if found else None


def open_questions(text):
    """What the latest triage notes still ask, one line each."""
    found = latest_questions(text.replace("\r\n", "\n"))
    return [flat(one) for one in re.split(r"^(?:[-*+]|\d+[.)])[ \t]+", found[1], flags=re.M) if one.strip()] if found else []


def below_question(text):
    """Whether anything stands below the question of an Issue, or in its comments when it has none: it may be a reply that came in along with the question."""
    text = text.replace("\r\n", "\n")
    found = latest_questions(text) or re.search(r"^#+[ \t]+Comments\b[^\n]*$", masked(text), re.M | re.I)
    return bool(found and re.sub(r"^#.*$", "", text[found.end():], flags=re.M).strip())


def seen_in(text):
    """The paths whose change could settle the Issue's question, as its last review has them. None without one."""
    said = [*REVIEWED.finditer(text)]
    return [path for path, _ in SEEN.findall(said[-1][2])] if said else None


def news(text, print_of):
    """What has changed since the Issue's question was asked and could settle it, for the user. None when no review has said what could.
    `print_of` gives the print of a file or folder as it is now, "" when it is not there."""
    said = [*REVIEWED.finditer(text)]
    if not said:
        return None
    mark, seen = said[-1].groups()
    found = [] if words_print(text) == mark else ["the Issue has new text, such as a reply"]
    for path, was in SEEN.findall(seen):
        now = print_of(path)
        if now != was:
            found.append(f"`{path}` " + ("has changed" if now and was else "is there now" if now else "is gone"))
    return found


# --- the model's answer --------------------------------------------------------

def bare(line):
    """A list item on one line, without the mark that a model may put before it."""
    return re.sub(r"^(?:[-*+] |\d+[.)] )?(?:\[.\] )?", "", flat(line))


def shown(evidence, brief=False):
    """Evidence as the Issue has it. In `brief`, for the chat, a check gives only what it printed."""
    quote = flat(evidence["quote"])
    quote = quote if len(quote) <= CLAIMS else quote[:CLAIMS] + " ..."
    ran = "a check" if brief else f"`{flat(evidence['command']).replace('`', '')}`"
    return f"{ran} printed \"{quote}\"" if evidence["command"].strip() else f"`{needs.file_named(evidence)}` says \"{quote}\""


def settle(path, said, why, stands, own):
    """What comes of one Issue's answer, and what is wrong with the answer, in words for the model. An Issue is ready only when each of its claims is proven, nothing speaks against it and nothing is asked.
    `why` is the reason for the review. `stands` says where a piece of evidence was found: its file, its command in code marks, or "" for nowhere. `own` is the Issue's file, which alone proves nothing."""
    text, wrong, by = with_kinds(needs.read(path).replace("\r\n", "\n")), [], f"Reviewed on {dt.date.today().isoformat()} {MODEL.removeprefix('read ')}, because {why}."

    def proof(what, evidence, weak):
        places = [stands(one) for one in evidence]
        for one, place in zip(evidence, places):
            if not place:
                wrong.append(f"{what}: this evidence is not there: {shown(one)}")
        if evidence and all(places) and all(map(weak, places)):
            wrong.append(f"{what}: only the Issue itself, another one or a record is cited. Show from the code, a doc or a command that it still holds")
        elif not evidence:
            wrong.append(f"{what}: no evidence is given")
        return bool(evidence) and all(places) and not all(map(weak, places))

    recorded = lambda place: not place.startswith("`") and ".scratch" in place.split("/")  # which was true when it was written. For a claim of today that is not enough
    claims = [{"claim": bare(one["claim"]), "how": one["how"], "proven": one["holds"] and proof(f"The claim \"{bare(one['claim'])}\"", one["evidence"], recorded), "evidence": one["evidence"]} for one in said["claims"]]
    against = [{**one, "proven": proof(AGAINST[one["why"]], one["evidence"], own.__eq__)} for one in said["against"]]
    questions = [bare(one) for one in said["questions"] if one.strip()]
    lost = [one["claim"] for one, was in zip(claims, said["claims"]) if was["holds"] and not one["proven"]]
    brief = {name: [bare(one) for one in what if one.strip()] if isinstance(what, list) else flat(what) for name, what in said["brief"].items()}
    final = with_brief(text, by, brief, claims) if said["decision"] == "ready" else text
    if said["decision"] == "ready":
        if not claims:
            wrong.append("It is ready without a claim, so nothing shows that the problem is there")
        wrong += [f"The claim \"{one['claim']}\" is not shown to hold, so the Issue is not ready" for one, was in zip(claims, said["claims"]) if not was["holds"]]
        if not (brief["summary"] and brief["desired"]):
            wrong.append("The brief lacks its summary or the desired behavior")
        counted = RECORDS.split(masked(final))[0]
        if not BOX.search(counted):
            wrong.append("The Issue has no acceptance criterion, and the brief gives none")
        if not VERIFY.search(counted):
            wrong.append("The Issue has no Verify step, and the brief gives none")
    ready = said["decision"] == "ready" and not wrong and not against and not questions
    if not ready:
        questions += [f"What shows that \"{claim}\"? A session took it for proven, but what it cited could not be found or does not show it." for claim in lost]
        if not questions:
            questions = [f"What shows that \"{one['claim']}\"?" for one in claims if not one["proven"]] or [f"{AGAINST[one['why']]}: {bare(one['says'])} Close it, or what is still missing?" for one in against]
        if not questions:
            questions = ["How can someone tell that this is done? No testable criterion and Verify step could be written for it." if said["decision"] == "ready" else "What should happen here? The review could not tell."]
            if said["decision"] == "question":
                wrong.append("It is not ready, and no question says what is missing")
    items = [*(needs.find_field(text) or [()])[-1]]  # what it asks already stands. A model may add to it and take nothing away
    if ready:
        for need in said["needs"]:
            if not needs.quotes(text, need["condition"]):  # a condition of the model's own making lets no request go
                need["disproof"] = {"file": "", "quote": ""}
        items += [item for item in needs.as_items(path, final, said) if item not in items]
    return {"status": READY if ready else OPEN, "hash": whole(needs.read(path)), "why": why, "by": by, "claims": claims, "against": against, "questions": [] if ready else questions, "brief": brief, "items": items}, wrong


NONE = re.compile(r"(?:none|nothing|no|n/?a|-+)[\s.]*(?:\([^()]*\)[\s.]*)?", re.I)
ITEM = re.compile(r"[ \t]*(?:[-*+]|\d+[.)])[ \t]+")
FIELD = re.compile(r"[ \t]*(?:[-*+][ \t]+)?(?:\*\*[^*\n]+(?::\*\*|\*\*[ \t]*:)|(?:Status|Type|Blocked by|Model tier|Where|Scratch|Spec|Follow-up of|Prerequisite)[ \t]*:)|#", re.I)


def asks_of(text, end, first):
    """What a person wrote in a `Needs you` field in a form of their own, as (one text for each thing asked, where it ends): the paragraph, and a list below it with or without blank lines."""
    asks, at, pos, gap = [first] if first else [], end, end, False
    for n, line in enumerate(text[end:len(head_of(text))].splitlines(keepends=True)):
        pos += len(line)
        if not line.strip():
            gap = n > 0  # the first is the end of the field's own line
            continue
        item = ITEM.match(line)
        if FIELD.match(line) or gap and not item and line[0] not in " \t":
            break
        if item or not asks:
            asks.append(line[item.end() if item else 0:])
        else:
            asks[-1] += " " + line
        at, gap = pos, False
    asks = [flat(one) for one in asks]
    return (asks[1:] if len(asks) > 1 and asks[0].endswith(":") else asks), at


JUDGES = re.compile(r"(?<!\bno )(?<!\bwithout )\b(?:verdict|judge|judge?ment|opinion|your own (?:view|pick|choice))\b", re.I)


def with_kinds(text):
    """The Issue with what a person wrote in its `Needs you` field in the form of NEEDS-YOU.md, so that none of it is lost."""
    found = needs.find_field(text)
    if not found or found[3] or MODEL in found[2] or NONE.fullmatch(found[2]):
        return text
    start, end, first, _ = found
    asks, at = asks_of(text, end, first)
    if not asks:
        return text
    items = [f"- **{'Verdict' if JUDGES.search(ask) else needs.KINDS[-1]}**, when the work gets there: {ask.rstrip('.')}. Independent judgment: {'yes' if JUDGES.search(ask) else 'no'}." for ask in asks]
    break_ = line_end(text)
    return text[:start] + "**Needs you:**" + break_ * 2 + break_.join(items) + (text[at:] if at == end else break_ * (2 if text[at:].strip() and text[at] not in "\r\n" else 1) + text[at:])


# --- what it changes in the Issue ----------------------------------------------

def line_end(text):
    return "\r\n" if "\r\n" in text else "\n"


def with_fields(text, **fields):
    """The Issue with these header fields under its Status, where it lacks them."""
    head = head_of(text)
    lacking = [f"**{name.replace('_', ' ')}:** {value}" for name, value in fields.items() if not re.search(label(name.replace("_", " ")), head, re.M | re.I)]
    status = re.search(label("Status") + r"[^\r\n]*", head, re.M | re.I)
    if not lacking:
        return text
    end = line_end(text)
    return text[:status.end()] + end * 2 + end.join(lacking) + text[status.end():]


def with_section(text, section):
    """The Issue with this section above its comments and build records, else at its end."""
    end, later = line_end(text), RECORDS.search(masked(text))
    at = later.start() if later else len(text)
    return text[:at].rstrip() + end * 2 + section.strip().replace("\n", end) + end + (end + text[at:] if later else "")


def with_status(text, status):
    return re.sub(rf"({label('Status')}[ \t]*)[^\r\n]*", lambda m: m[1] + status, text, count=1, flags=re.M | re.I)


def listed(lines):
    return "\n".join(f"- {line}" for line in lines)


def proven(claims, brief=False):
    return [f"{one['claim']} ({'an earlier check that still holds' if one['how'] == 'reused' else 'checked'}: {'; '.join(shown(e, brief) for e in one['evidence'])})" for one in claims if one["proven"]]


SAID = "> *This was generated by AI during triage.*"  # which the triage skill puts on all that it writes


def with_brief(text, by, brief, claims):
    """The Issue with its agent brief, in the form of AGENT-BRIEF.md, with the Verify steps that a builder needs last."""
    parts = [("Current behavior", brief["current"]), ("Desired behavior", brief["desired"]), ("Key interfaces", listed(brief["interfaces"])), ("Shown to hold", listed(proven(claims))),
             ("Acceptance criteria", "\n".join(f"- [ ] {one}" for one in brief["criteria"])), ("Out of scope", listed(brief["out_of_scope"])), ("Verify", listed(brief["verify"]) and "\n" + listed(brief["verify"]))]
    section = f"## Agent Brief\n\n{SAID}\n\n{by}\n\n**Category:** {brief['category']}\n**Summary:** {brief['summary']}\n\n" + "\n\n".join(f"**{name}:**\n{what}" for name, what in parts if what)
    return with_section(with_fields(text, Model_tier=brief["tier"], Where=brief["where"]), section)


def with_notes(text, verdict):
    """The Issue with triage notes that hold its question, and what this review went by."""
    known = proven(verdict["claims"]) + [f"{AGAINST[one['why']]}: {bare(one['says'])} ({'; '.join(map(shown, one['evidence']))})" for one in verdict["against"] if one["proven"]]
    section = "\n\n".join([NOTES, SAID, verdict["by"],
                           *(["**What we've established so far:**\n\n" + listed(known)] if known else []), "**What we still need from you:**\n\n" + listed(verdict["questions"])])
    seen = "".join(f"; `{path}`" + (f" at `{mark}`" if mark else ", not there") for path, mark in verdict["prints"].items())
    return with_section(text, f"{section}\n\n**Reviewed against:** this Issue at `{words_print(with_section(text, section))}`{seen}")


def applied(text, verdict):
    """The Issue as the decision leaves it."""
    text = with_kinds(text)
    if verdict["status"] == READY:
        return with_status(needs.with_field(with_brief(text, verdict["by"], verdict["brief"], verdict["claims"]), verdict["items"]), READY)
    return with_status(with_notes(text, verdict), OPEN)


def told(decisions):
    """The decisions for the user, one after another: triples of an Issue's number, its title and what was decided. A question is shown with its Issue, so here that Issue is only named."""
    lines, asking = [], []
    for num, title, one in decisions:
        if one["status"] == READY:
            lines += [f"{num} {title}", f"  Ready for an agent, reviewed because {one['why']}. {one['brief']['category'].capitalize()}: {one['brief']['summary']}", *(f"  - {line}" for line in proven(one["claims"], brief=True))]
        else:
            asking.append(f"  {num} {title}, reviewed because {one['why']}")
    return "\n".join(lines + (["Not ready, each with a question for you:", *asking] if asking else []))
