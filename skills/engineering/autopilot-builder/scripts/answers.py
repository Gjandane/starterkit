"""Private answers. The chat judges meaning against each request. The builders share
the request IDs, storage and holds. A public marker alone never grants anything.
"""
from decimal import Decimal
import json
import math
from pathlib import Path
import re
import uuid

import needs


BEFORE_START = re.compile(r"\bbefore\s+(?:(?:the|any)\s+)?(?:build(?:ing)?|launch(?:ing)?|start(?:ing)?|work)\b", re.I)
LATER = re.compile(r"(?:only )?(?:after|once|when|at|during|following|upon)\b", re.I)
AT_START = re.compile(r"(?:at (?:the )?(?:start|launch)|when (?:the )?(?:work|build|run) (?:starts|begins))\b", re.I)


def deferred(item):
    """Use the written timing, not a condition or a phrase in the requested answer."""
    kind, _, timing = item.partition(", ")
    when = timing.split(":", 1)[0].split(",", 1)[0].lower()
    if kind == "**Approval with a cap**" or BEFORE_START.match(when) or AT_START.match(when):
        return False
    if when == "when the work gets there":  # unstructured legacy field, no known trigger
        return False
    if kind == "**Input**":
        return bool(LATER.match(when))
    return kind in ("**Verdict**", "**Act only the user can perform**")


def points_to(pointer, item):
    """Short pointers can omit the wording around a request or use a singular noun."""
    def terms(text):
        words = re.findall(r"\w+", text.casefold().replace("never seen", "unseen"))
        return {word.removesuffix("s") for word in words if word not in {
            "a", "an", "the", "one", "your", "is", "are", "it", "to", "say", "send", "supply", "give", "provide", "report"}}

    wanted = terms(pointer)
    what = item.partition(": ")[2].partition("Independent judgment:")[0]
    return bool(wanted) and wanted <= terms(what)


def split_requests(issue):
    """Both builders can start before a later request, but cannot finish without it."""
    inferred = issue["read"]
    items = needs.standing(issue["requests"] if inferred is None else inferred)
    # A model reading already accounts for the Verify pointers, including dropped requests.
    steps = issue["asks"] if inferred is None else []

    def refers_to_action(pointer):
        words = needs.flat(pointer).casefold().rstrip(".")
        if not words:
            return False
        for action in actions:
            if re.search(r"\b" + re.escape(words) + r"\b", action, re.I):
                return True
            if re.search(r"\bcheckout\b", action, re.I) and re.fullmatch(
                    r"(?:confirm|report) (?:the |its )?(?:plugin |loaded |base )*(?:path|directory)", words):
                return True
        return False

    app = re.compile(r"\b(?:desktop(?! browser)|in-app)\b", re.I)
    actions = [ask for ask in items if ask.startswith("**Act only the user can perform**") and not BEFORE_START.search(ask) and app.search(ask)]
    later = [ask for ask in items if ask not in actions and deferred(ask)]
    # Keep the original positions so moving a verdict never renumbers a saved input or cap.
    numbered = [None if ask in later else (ask, "its `Needs you` field asks for this") for ask in items if ask not in actions]
    # Compare short pointers only with the field, never with another step.
    desktop = actions.copy()
    for line, ask in steps:
        before = BEFORE_START.search(line)
        if not before and (app.search(line) or refers_to_action(ask)):
            desktop.append(ask)
            continue
        # "After the freeze and before starting the comparison" is still after the freeze.
        step = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line)
        early_step = AT_START.match(step) or (before and not LATER.match(step))
        if not early_step and any(points_to(ask, item) for item in later):
            numbered.append(None)
        else:
            numbered.append((ask, "a Verify step needs you"))
    early = {f"{issue['path'].stem}:{n}": request for n, request in enumerate(numbered, 1) if request}
    return early, (desktop, later)


def records(home):
    path = home / "answers.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def matching(saved, key, item):
    entry = saved.get(key, {})
    return entry if entry.get("request") == item else {}


def parse(text):
    """A private JSON round trip must preserve the user's exact ceiling."""
    def checked(value):
        number = float(value)
        if not math.isfinite(number) or Decimal(str(number)) != Decimal(value):
            raise needs.Refused("Use a smaller unit so the exact ceiling can be recorded.")
        return number

    return json.loads(text, parse_float=checked)


def validate(row, item):
    if not isinstance(row.get("words"), str) or not (row["words"].strip() or row.get("files")):
        raise needs.Refused("Supply the user's own words.")
    if row.get("complete") is not True:
        if not isinstance(row.get("missing"), str) or not row["missing"].strip():
            raise needs.Refused("Name the missing details.")
        return
    if row.get("missing") or re.fullmatch(r"go[.!]?", row["words"].strip(), re.I):
        raise needs.Refused("An incomplete answer or Grant alone cannot meet a request.")
    if "cap" in row or "approval with a cap" in item.lower():
        if not row["words"].strip():
            raise needs.Refused("Approval needs the user’s words.")
        cap = row.get("cap")
        if not isinstance(cap, dict) or not all(isinstance(cap.get(k), str) and cap[k].strip() for k in ("unit", "scope")):
            raise needs.Refused("Give the approved ceiling, unit and scope.")
        amount = cap.get("amount")
        if type(amount) not in (int, float) or isinstance(amount, float) and not math.isfinite(amount) or amount < 0:
            raise needs.Refused("Give a finite nonnegative ceiling.")


def record_path(home, entry):
    if entry.get("complete"):
        path = home / entry["group"] / "answer.json"
        if path.is_file() and all((path.parent / name).is_file() for name in entry["files"]):
            return path


def waiting(entry):
    if entry.get("missing"):
        return "still waiting, already asked"
    return "waiting for missing file" if entry else "open"


def available(home, saved, early):
    """Only complete, current answers with every attachment still available."""
    for key, (item, _) in early.items():
        entry = matching(saved, key, item)
        if path := record_path(home, entry):
            yield key, path


def triage(home, saved, issue, questions):
    key = issue["path"].stem + ":triage"
    path = record_path(home, matching(saved, key, "\n".join(questions)))
    if path and not path.with_name(issue["path"].stem + ".seen").exists():
        return path


def marker(path):
    text = needs.read(path)
    if needs.field(needs.head_of(text), "User answered"):
        return False
    end = "\r\n" if "\r\n" in text else "\n"
    status = re.search(needs.label("Status") + r"[^\r\n]*", text, re.M | re.I)
    if not status:
        raise needs.Refused("Cannot mark an Issue without Status.")
    needs.write(path, text[:status.end()] + end + "**User answered:** yes" + text[status.end():])
    return True


def save(home, issues, rows, put, *, attended=False):
    current = {key: item for i in issues if i["reviewed"] for key, (item, _) in split_requests(i)[0].items()}
    if attended:
        current.update({f"{i['path'].stem}:reply": "Later decision" for i in issues})
    current.update({f"{i['path'].stem}:triage": "\n".join(i["questions"]) for i in issues
                    if i["status"] == "needs-info" and i["questions"] and not i["decision"]})
    saved, seen, messages = records(home), set(), []
    if not isinstance(rows, list) or not rows:
        raise needs.Refused("Expected a list of answers.")
    pending = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("requests"), list) or not row["requests"]:
            raise needs.Refused("List the matching request IDs.")
        group = uuid.uuid4().hex
        files = row.get("files", [])
        if not isinstance(files, list) or any(not isinstance(f, str) or not Path(f).is_file() for f in files):
            raise needs.Refused("Supply readable files.")
        names = [f"{n}-{Path(f).name}" for n, f in enumerate(files)]
        pending.append((group, {**row, "files": names}, files))
        for key in row["requests"]:
            if key in seen or key not in current:
                raise needs.Refused("Repeated or unknown request. Check the current plan.")
            seen.add(key)
            item = current[key]
            validate(row, item)
            previous = matching(saved, key, item)
            entry = {"request": item, "group": group, "files": names, "complete": row.get("complete") is True,
                     "missing": bool(row.get("missing"))}
            if row.get("complete") is True:
                messages.append(f"{key} met")
            elif previous.get("missing"):
                messages.append(f"{key} still waiting")
            else:
                messages.append(f"Clarify {key}: {row['missing']}")
            if attended and key.endswith(":reply") and entry["complete"]:
                saved[f"{key}:{group}"] = entry
                saved.pop(key, None)
            else:
                saved[key] = entry
    for group, record, files in pending:
        for name, source in zip(record["files"], files):
            put(home / group / name, Path(source).read_bytes())
        put(home / group / "answer.json", json.dumps(record).encode())
    sources = home / "sources.json"
    paths = json.loads(sources.read_text(encoding="utf-8")) if sources.exists() else []
    paths.extend(str(Path(f).resolve()) for _, _, files in pending for f in files)
    put(sources, json.dumps(paths).encode())
    put(home / "answers.json", json.dumps(saved).encode())
    return "\n".join(messages)
