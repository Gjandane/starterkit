"""What older Issues need from the user, as a model read it. Both builders use this file to find the Issues without
a `Needs you` field, check a model's findings on them and write the field once.

  python needs.py missing <issue.md>...                 print those that a model has to read: open, ready-for-agent build Issues without the field
  python needs.py save <findings.json> <issue.md>...    check the findings and write the field of each of these Issues that lacks it
  python needs.py show <issue.md>...                    print authored requests and model readings for the attended brief
  python needs.py correct <issue.md> <file>             put the field in the file, as the user corrected it, in place of what a model read

NEEDS-YOU.md defines the field, and NEEDS-REVIEW.md says what a model returns and how it is saved. The Autopilot imports this file.
Exit codes: 0 done, 1 refused.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

KINDS = ("Input", "Approval with a cap", "Verdict", "Act only the user can perform")
MODEL = "read by a model at the `standard` tier"
CORRECTED = "corrected by the user"
STANDING = re.compile(rf"- \*\*(?:{'|'.join(KINDS)})\*\*")
ENTRY = re.compile(rf"{STANDING.pattern}|- (?:Doubt|Dropped): ")

TEXT = {"type": "string"}


def shape(**properties):
    return {"type": "object", "additionalProperties": False, "required": [*properties], "properties": properties}


FINDINGS = shape(issues={"type": "array", "items": shape(
    issue=TEXT,
    needs={"type": "array", "items": shape(kind={"type": "string", "enum": [*KINDS]}, when=TEXT, condition=TEXT, what=TEXT, independent_judgment={"type": "boolean"},
                                           words=TEXT, disproof=shape(file=TEXT, quote=TEXT))},
    doubts={"type": "array", "items": shape(words=TEXT, reading=TEXT)})})


class Refused(Exception):
    """What was given cannot be used. The message says why."""


# --- an Issue's header --------------------------------------------------------

def up(folder):
    """The folder and those above it, up to the Git root."""
    for f in (folder, *folder.parents):
        yield f
        if (f / ".git").exists():
            return


def label(name):
    """A header field's name at the start of a line: emphasized or plain, in any case, as a list item or not. A `Blocked by`
    in a form that is not read here would count as no blocker, and its Issue would be built too early."""
    return rf"^[ \t]*(?:[-*+][ \t]+)?(?:\*+{name}(?::\*+|\*+[ \t]*:)|{name}[ \t]*:)"


def field(head, name, default=""):
    m = re.search(label(name) + r"[ \t]*(.*)$", head, re.M | re.I)
    return m[1].strip() if m else default


def head_of(text):
    """The part that holds the fields. Below it, an Issue may quote another one's."""
    return re.split(r"^(?:## |[-*+] \[.\])", text, maxsplit=1, flags=re.M)[0]


def status_of(head):
    return field(head, "Status").strip("`").lower()


def prerequisite(head):
    """Planning publishes 'yes' only after approval. A proposal can still be pending."""
    value = field(head, "Prerequisite", "no").strip("*`").lower()
    return None if value == "no" else value == "yes"


def steps_for_user(text):
    """What the Verify steps marked `(needs you: ...)` ask. A marker quoted as code is not one."""
    return [ask for _, ask in marked_steps(text)]


def marked_steps(text):
    """Keep each short request alongside the Verify step that explains it."""
    # An Issue that was triaged can have a second list of steps, in its agent brief.
    verify = "\n\n".join(re.findall(r"^(?:\*\*Verify(?::\*\*|\*\*:)|## Verify)(.*?)(?=^## |\Z)", text, re.M | re.S))
    asks = []
    # Each list item or paragraph as one line, because an ask may wrap.
    parts = re.split(r"\n(?=[ \t]*(?:[-*+]|\d+[.)])[ \t])|\n[ \t]*\n", verify)
    for line in (" ".join(part.split()) for part in parts):
        plain = re.sub(r"`[^`]*`", lambda m: "x" * len(m[0]), line)  # same length, so positions match
        for m in re.finditer(r"\(needs you:", plain, re.I):
            depth, end = 1, m.end()
            while depth and end < len(plain):
                depth += {"(": 1, ")": -1}.get(plain[end], 0)
                end += 1
            asks.append((line, line[m.end():end - (not depth)].strip()))
    return asks


def reviewed(text):
    """Whether the review covers the Issue: an open build Issue that is ready for an agent."""
    head = head_of(text)
    return status_of(head) == "ready-for-agent" and not field(head, "Type")


# --- the field ----------------------------------------------------------------

def flat(text):
    return " ".join(text.split())


def find_field(text):
    """Its `Needs you` field as (start, end, first line, the items below it), or None. Each item is one line here. Any other list below the field is not the field's."""
    head = head_of(text)
    m = re.search(label("Needs you") + r"[ \t]*([^\r\n]*)", head, re.M | re.I)
    if not m:
        return None
    items, end, at = [], m.end(), m.end()
    for line in head[m.end():].splitlines(keepends=True):
        at += len(line)
        if not line.strip():
            continue
        if re.match(r"[-*+] ", line) and ENTRY.match(item := "- " + flat(line[2:])):
            items.append(item)
        elif items and line[0] in " \t":
            items[-1] += " " + flat(line)
        else:
            break
        end = at - (len(line) - len(line.rstrip("\r\n")))
    return m.start(), end, m[1].strip(), items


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


def model_read(text):
    """The items of a field that a model read, or None for any other field and for none."""
    found = find_field(text)
    return found[3] if found and MODEL in found[2] else None


def standing(items):
    """The requests that wait for the user. A doubt and a dropped request hold nothing."""
    return [item[2:] for item in items if STANDING.match(item)]


def with_field(text, items, corrected=False):
    """The Issue with this field, in place of the one it has or where NEEDS-YOU.md puts a new one."""
    line_end = "\r\n" if "\r\n" in text else "\n"
    by = f"({MODEL}{', ' + CORRECTED if corrected else ''})"
    active = any(not item.startswith("- Dropped: ") for item in items)
    new = f"**Needs you:** {by if active else 'none ' + by}" + (line_end * 2 + line_end.join(items) if items else "")
    if found := find_field(text):
        start, end = found[:2]
        before = text[:start]
    else:
        head = head_of(text)
        above = next((m for name in ("Where", "Status") if (m := re.search(label(name) + r"[^\r\n]*", head, re.M | re.I))), None) or re.search(r"^# [^\r\n]*", head, re.M)
        if not above:
            raise Refused("it has no header to put the field in")
        start = end = above.end()
        before = text[:start] + line_end
    after = text[end:]
    if items and not re.match(r"\r?\n[ \t]*(?:\r?\n|\Z)|\Z", after):
        after = line_end + after
    return before + new + after


# --- a model's findings -------------------------------------------------------

def fits(value, wanted, where="the findings"):
    """Refuse findings that are not in the form of FINDINGS. A sub-agent's answer has no schema of its own."""
    kind = {"object": dict, "array": list, "string": str, "boolean": bool}[wanted["type"]]
    if not isinstance(value, kind) or value not in wanted.get("enum", [value]):
        raise Refused(f"{where} must be {' or '.join(wanted.get('enum', [wanted['type']]))}, not {value!r}")
    for name in wanted.get("required", []):
        if name not in value:
            raise Refused(f"{where} lacks {name}")
        fits(value[name], wanted["properties"][name], f"{where}: {name}")
    for one in value if kind is list else []:
        fits(one, wanted["items"], where)


def plain(text):
    """A text as a quote of it is compared: without marks, line breaks and the form of quote signs."""
    return flat(re.sub(r"[*_`]", "", text).translate(str.maketrans("\u2018\u2019\u201c\u201d", "''\"\""))).casefold()


def quotes(text, words):
    return bool(plain(words)) and plain(words) in plain(text)


def words_of(text):
    """The words of a text, in a form that holds those of a quote only whole and in order."""
    return " ".join(["", *re.findall(r"\w+", plain(text)), ""])


def file_named(source):
    """The file that a model cites, without the marks and line numbers it may add."""
    return re.sub(r":\d+(?:-\d+)?$", "", source["file"].strip("`<> "))


def cited(folder, source):
    """The path from the Git root of the file that a model cites, when its last commit holds the quote, else "". The cited path starts in this folder or one above it.
    What is not committed proves nothing: neither a run's worktree nor anyone else has it."""
    quote, name = words_of(source["quote"]), file_named(source)
    if len(quote.split()) < 2 or not name:
        return ""
    *_, root = folders = [*up(folder.resolve())]
    for start in folders:
        path = (start / name).resolve()
        if root in path.parents:
            there = subprocess.run(["git", "-C", str(root), "cat-file", "blob", f"HEAD:{path.relative_to(root).as_posix()}"], capture_output=True)
            if not there.returncode and quote in words_of(there.stdout.decode("utf-8", "replace")):
                return path.relative_to(root).as_posix()
    return ""


def as_items(issue, text, found):
    """One Issue's findings as the items of its field. A request is dropped only when the Issue writes its condition in the passage that asks, and a file shows that it does not hold."""
    items, dropped, doubts = [], [], []
    for need in found["needs"]:
        condition = flat(need["condition"]) if quotes(text, need["condition"]) else ""
        said = f"**{need['kind']}**, {flat(need['when'])}" + (f", on the condition \"{condition}\"" if condition else "") + f": {flat(need['what']).rstrip('.')}."
        if condition and quotes(text, need["words"]) and quotes(need["words"], condition) and cited(issue.parent, need["disproof"]):
            dropped.append(f"- Dropped: {said} Evidence: `{flat(need['disproof']['file'])}` says \"{flat(need['disproof']['quote'])}\"")
        else:
            items.append(f"- {said} Independent judgment: {'yes' if need['independent_judgment'] else 'no'}.")
    for ask in steps_for_user(text):
        if not any(quotes(need["words"], ask) for need in found["needs"]):
            items.append(f"- **{KINDS[-1]}**, at its Verify step: {flat(ask).rstrip('.')}. Independent judgment: no.")
    for doubt in found["doubts"]:
        exact = "" if quotes(text, doubt["words"]) else ", though not in these exact words"
        doubts.append(f"- Doubt: the Issue says \"{flat(doubt['words'])}\"{exact}. Read as: {flat(doubt['reading'])}")
    return items + doubts + dropped


def read_findings(findings, issues):
    """The items by Issue, for each of these paths that the findings cover."""
    fits(findings, FINDINGS)
    given = {}
    for one in findings["issues"]:
        name = one["issue"].strip("` ").replace("\\", "/").removeprefix("./")
        named = [path for path in issues if name and (f"/{path.as_posix()}".endswith("/" + name) or path.resolve() == Path(name).resolve())]
        if len(named) == 1:
            given.setdefault(named[0], one)
    return {path: as_items(path, read(path), one) for path, one in given.items()}


def as_corrected(words):
    """The items of a field that the user corrected: `none`, or a list in the form of NEEDS-REVIEW.md."""
    if re.fullmatch(r"\s*none\.?\s*", words, re.I):
        return []
    items = []
    for line in filter(str.strip, words.splitlines()):
        if re.match(r"[-*+] ", line):
            items.append("- " + flat(line[2:]))
        elif items and line[0] in " \t":
            items[-1] += " " + flat(line)
        else:
            items.append(line)
    if wrong := next((item for item in items if not ENTRY.match(item)), None if items else "it is empty"):
        raise Refused(f"The field is `none` or a list whose items each begin with a kind of need, `Doubt:` or `Dropped:`. This is neither: {wrong}")
    return items


def read(path):
    return path.read_bytes().decode("utf-8")


def write(path, text):
    path.write_bytes(text.encode("utf-8"))


def listing(readings):
    """What a model read, for the user: pairs of an Issue's name and its items."""
    nothing = [name for name, items in readings if not items]
    lines = [line for name, items in readings if items for line in (name, *(f"  {item}" for item in items))]
    return "\n".join(lines + ([f"Nothing needed: {', '.join(nothing)}"] if nothing else []))


def title(path, text):
    m = re.search(r"^# +(.*?)\s*$", text, re.M)
    return f"{path.name}: {m[1]}" if m else path.name


# --- commands -----------------------------------------------------------------

def show(paths, *, launch=False):
    authored, readings = [], []
    for path in paths:
        text = read(path)
        name = title(path, text)
        if (items := model_read(text)) is not None:
            readings.append((name, items))
            continue  # the reading already accounts for Verify pointers, including dropped requests
        found = find_field(text)
        requests = found[3] if found else []
        if found and not requests and not NONE.fullmatch(found[2]):
            asks, _ = asks_of(text, found[1], found[2])
            requests = [f"- {ask}" for ask in asks]
        requests += [f"- Verify: {ask}" for ask in steps_for_user(text)]
        if requests:
            authored.append((name, requests))
    if authored:
        print("Requested by the Issues:\n" + listing(authored))
    if readings:
        print("Read by a model:\n" + listing(readings))
    if launch and (authored or any(standing(items) for _, items in readings)):
        print("In Claude Code, use the background wake-up in Needs review step 4. End this turn with the build brief. Launch on the next turn.\n"
              f"Send the user the unaided count out of {len(paths)}, what each answer unlocks and the questions for now before any implementer call.")


def save(file, paths):
    findings = json.loads(Path(file).read_text(encoding="utf-8-sig"))
    lacking = [path for path in paths if find_field(read(path)) is None]
    done = read_findings(findings, lacking)
    for path, items in done.items():
        write(path, with_field(read(path), items))
    show(done)
    if left := [path.name for path in lacking if path not in done]:
        print(f"Still unknown, because the findings leave them out: {', '.join(left)}")


def correct(path, file):
    text = read(path)
    if model_read(text) is None:
        raise Refused(f"{path.name} has no `Needs you` field that a model read. Edit its field by hand.")
    write(path, with_field(text, as_corrected(Path(file).read_text(encoding="utf-8-sig")), corrected=True))
    show([path])


def main(args):
    command, *rest = args or [""]
    if command == "missing" and rest:
        for name in rest:
            if reviewed(text := read(Path(name))) and find_field(text) is None:
                print(name)
    elif command == "show" and rest:
        show([*map(Path, rest)], launch=True)
    elif command == "save" and len(rest) > 1:
        save(rest[0], [*map(Path, rest[1:])])
    elif command == "correct" and len(rest) == 2:
        correct(Path(rest[0]), rest[1])
    else:
        raise Refused(__doc__)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        main(sys.argv[1:])
    except (Refused, OSError, ValueError, KeyError, TypeError) as refused:
        print(f"{type(refused).__name__}: {refused}", file=sys.stderr)
        sys.exit(1)
