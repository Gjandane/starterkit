"""The Autopilot: builds an effort's open Issues one at a time while the user is away.

  python autopilot.py plan [<effort>]         show what a run would build and set aside, change nothing
  python autopilot.py forecast <effort>       freeze the original plan after triage and needs review, before the Grant
  python autopilot.py triage <effort>         have one session review the Issues that wait for triage or whose question something new could settle, then show the plan
  python autopilot.py answer <effort> -       save checked early answers from stdin and show the new plan without starting
  python autopilot.py attended <issue>... [--save]  show this selection's requests or save checked answers from stdin
  python autopilot.py spend <issue> balance|reserve|settle [--attended]  check or update private spending from stdin
  python autopilot.py cleanup <effort>         remove private run Scratch at Ship
  python autopilot.py needs <effort>          have one session read what older Issues need from the user, then show the plan
  python autopilot.py correct <effort> <NN> - put the user's correction, from standard input, in place of what that session read of an Issue
  python autopilot.py run <effort> [--once]   build the Issues, or with --once the next one, then stop
  python autopilot.py status <effort>         show the current Issue, the set-aside ones with their questions and the latest log lines
  python autopilot.py reply <effort> <NN> -   pass the user's words, from standard input, to a set-aside Issue and go on
  python autopilot.py reply <effort> run <request-id> -  pass the user's words to the run's own request, a conflict with its source branch, and go on
  python autopilot.py resume <effort>         end the wait that the run is in, and go on at once
  python autopilot.py stop-after <effort> <NN>  end the run once no Issue numbered NN or lower can still be built

<effort> is the effort's folder or its rundown.md. Without it, `plan` lists the efforts.
Start it from the folder that holds `.scratch/`, or from any folder below it.

Before a run, one session triages the effort's `needs-triage` Issues together, and each `needs-info` one that has new text or whose code or test output has changed. It works in a
throwaway copy of the repo, where it can run a check. An Issue is set ready only when the script finds the evidence for each of its claims. What was decided waits in the repo's Git
folder: `plan` counts with it, and a run writes it on its own branch. A run also has those reviewed that nobody had reviewed before it.

Each older Issue without a `Needs you` field is read once for what it needs from the user. What was read waits in the repo's Git folder, and a run
writes it into the Issue on its own branch before it picks one. A run also has those read that nobody had read before it.

A run has a branch and a worktree of its own. Each Issue is built there on its own branch, in
one Claude session, or a fresh one with a handoff after an hour or a compaction. A script check and the Stand-in reviewer decide whether it passes, and only
then does the run's branch take it in. One that needs the user is set aside on its branch with its
question, and the run goes on with those that do not depend on it. When only replies and their dependents remain, the run waits until 30 minutes after the last ask.
A usage limit is waited out separately. When nothing more can be
built, one session reviews all that was merged and each Issue gets a line that names its sessions, one retro over all of them files up to 3 findings, and the Rundown is refreshed. `--once` and
`stop-after` leave that to a later `run`, apart from the Rundown when triage changed a Status or the source brought an Issue. What is committed meanwhile on the source branch, the one the run was cut from, is merged into the run's branch before each choice of an Issue. A session that can only read may settle a conflict there, and the script takes its answer only when every change of both sides is in it. Any other one ends the run with a request, whose ID the user's answer must carry. A dependency that may be obsolete, because it names a missing file, a `wontfix` Issue or a condition in words, is judged by a session that can only read. With proof the run clears it on its own branch, and `plan` only says that it would. Without proof it stands, and the user is asked. Each run ends with a report. It is in the effort's `autopilot/` folder in that
worktree, with the state and the raw logs. A fault before the run has begun leaves none. The prompts are the .md files beside SKILL.md, in the folder above this one, for triage
SHORT-REVIEW.md and AGENT-BRIEF.md of `triage`, and for what Issues need NEEDS-REVIEW.md and NEEDS-YOU.md, one folder further up.

Exit codes: 0 every Issue is closed, the stop the user asked for is reached or the effort has shipped on its source branch, 3 the user is needed, 1 a fault.
"""
import argparse
import datetime as dt
import difflib
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import uuid
from collections import Counter
from contextlib import contextmanager, suppress
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

SKILL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SKILL / "scripts"), str(SKILL.parent / "builder/scripts"), str(SKILL.parent / "triage")]
sys.dont_write_bytecode = True  # so that this import leaves no file in the plugin's folder
import needs
import short_review
import answers
import spending
import repo_check
from needs import field, head_of, label, status_of, up
BUILDER_SPEC = SKILL.parent / "builder-spec/SKILL.md"  # holds the Implementer rules and the steps at the end of a run
CHECK_VERIFY = SKILL.parent / "builder/scripts/check_verify.py"
NEEDS_RULES = (SKILL.parent / "NEEDS-REVIEW.md", SKILL.parent / "NEEDS-YOU.md")  # how a session reads what an Issue needs, and what the field holds
RETRO = SKILL.parent / "retro/SKILL.md"
SESSIONS = SKILL.parent / "retro/sessions.py"  # names an Issue's sessions on it, and says whether the retro's marker counts
PLUGIN = SKILL.parents[2]
CLAUDE = json.loads(os.environ.get("AUTOPILOT_CLAUDE") or "null") or [shutil.which("claude") or "claude"]
FAST = os.environ.get("AUTOPILOT_FAST") == "1"  # tests only: log waits instead of sleeping, and move the clock on
AHEAD = float(os.environ.get("AUTOPILOT_AHEAD") or 0)  # tests only: seconds that the clock is ahead
WINDOWS = os.name == "nt" and os.environ.get("AUTOPILOT_OTHER_SYSTEM") != "1"  # tests only: run as on another system


DONE = ("resolved", "done")
SEPARATOR = re.compile(r"(?:[\s,;&]|\.(?=\s|$)|and\b|[-*+]\s)*")  # between blockers, a list's marks included


class Fault(Exception):
    """The command cannot go on. It prints the message and exits 1."""


class Active(Fault):
    """Another process has the run."""


class NeedsUser(Exception):
    """An Issue waits for a decision that only the user can make, so it is set aside. The message is its question."""


class SourceStop(Exception):
    """The source branch ends the run, with exit code 0, or holds the choice of the next Issue until the user acts, with 3. The message says how."""
    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


def git(folder, *args, check=True, **more):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", **more)
    if check and done.returncode:
        raise Fault(f"git {' '.join(args)} failed in {folder}:\n{done.stderr.strip() or done.stdout.strip()}")
    return done.stdout.rstrip("\n") if check else done


# --- the Issues on disk ------------------------------------------------------

def order(num):
    return tuple(int(n) for n in num.split("_"))


def blocked_span(text):
    """Where in an Issue's text the whole `Blocked by` field stands, up to the next field: one line, wrapped lines or a list. None without one."""
    head = head_of(text)
    m = re.search(label("Blocked by"), head, re.M | re.I)
    if not m:
        return None
    # Below a plain field the next one is plain or bold, below a bold one it is bold.
    after = r"^[ \t]*(?:[-*+][ \t]+)?\*\*[\w -]+(?::\*\*|\*\*[ \t]*:)" + ("" if "**" in m[0] else r"|^[ \t]*(?:[-*+][ \t]+)?[A-Z][\w -]*:")
    found = re.split(after, head[m.end():], maxsplit=1, flags=re.M)[0]
    start = m.end() + len(found) - len(found.lstrip())
    return start, start + len(found.strip())


def blocked_by(text):
    span = blocked_span(text)
    return text[slice(*span)] if span else ""


def title_pattern(title):
    """An Issue's title as a blocker may carry it: with or without code marks, after a colon or in brackets."""
    words = [re.escape(w) for w in re.split(r"[\s`*]+", title) if w]
    return r"[\s:(\"`*-]*" + r"[\s`*]+".join(words) + r"[)\"`*]*"


def find_file(path, folder, base):
    """The file an Issue in `folder` names, from there or from a folder at or above `base`."""
    return next((p for p in (f / path for f in (folder, *up(base))) if os.path.isfile(p)), None)  # which is false, and no error, for a share that is not there


def specs_of(issue, base):
    """The files its Spec field links or, without a link, names."""
    text, folder = issue["spec"], issue["path"].parent
    names = re.findall(r"\]\(<?([^)<>#]+\.md)", text) or re.findall(r"`([^`]+\.md)`", text) or re.findall(r"[^\s,;()\[\]]+\.md", text)
    found = [find_file(n, folder, base) or find_file(unquote(n), folder, base) for n in names]
    return [Path(os.path.abspath(p)) for p in found if p]


LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+\.md)\)|`?([^\s`,;()\[\]]+\.md)\b`?")
NUMBER = re.compile(r"\d+(?:_\d+)?\b")
ENDS_HERE = re.compile(r"[ \t]*(?:[,;&\n]|\.(?=\s|$)|and\b|$)")  # after a blocker with nothing more to say
ITEM = r"[ \t]*[,;&.]?\s*\n[ \t]*[-*+][ \t]+"  # the end of one list item and the mark of the next
BREAK = re.compile(rf"(?P<item>{ITEM})|" r"(?:[,;&\n]|\.(?=\s)|\band\b)(?:\s|and\b)*")  # where the next blocker may start


def dependencies(issue, issues, base):
    """Each dependency in `Blocked by`: its `text`, with where it stands in the field, `num` for a local Issue, `path` for a file elsewhere, `words` when a condition stands beside or
    in place of those, `met`, and `suspect`, the reasons to doubt that it still holds the Issue back. One with a condition is one dependency with it."""
    text, folder = issue["blocked"], issue["path"].parent
    titles = {i["num"]: i["title"] for i in issues}
    if re.match(r"none\b(?!-)", text, re.I):
        return []

    def known(at):
        """The Issue or file that is named here, as (number, path, file, end), or None."""
        if m := LINK.match(text, at):
            path = m[1] or m[2]
            found = find_file(path, folder, base)
            own = found and re.match(r"\d+(?:_\d+)?(?=-)", found.name)
            return (own[0], "", found, m.end()) if own and found.resolve().parent == folder.resolve() else ("", path, found, m.end())
        if m := NUMBER.match(text, at):
            num = next((n for n in titles if order(n) == order(m[0])), m[0])
            m = num in titles and re.compile(title_pattern(titles[num]), re.I).match(text, m.end()) or m
            if ENDS_HERE.match(text, m.end()) or re.compile(r"[ \t]*\(").match(text, m.end()):
                return num, "", None, m.end()

    def own_one(at):
        """Whether a dependency of its own starts here, after words. A number that no Issue has is part of the words."""
        one = known(at)
        return one and (one[0] in titles or "/issues/" in one[1])

    def words_end(at):
        for m in BREAK.finditer(text, at + 1):
            if m["item"] or text.count("(", at, m.start()) <= text.count(")", at, m.start()) and own_one(m.end()):
                return m.start()
        return len(text)

    def note_end(at):
        """The end of the note in brackets that follows, else `at`."""
        depth = 0
        for n in range(at, len(text)) if re.compile(r"\s*\(").match(text, at) else ():
            depth += {"(": 1, ")": -1}.get(text[n], 0)
            if text[n] == ")" and not depth:
                return n + 1
        return at

    def is_over(at):
        """Whether no more is said of a dependency. A sentence after it is about it, unless that one names the next. A space alone may part two that are named."""
        stop = re.compile(r"[ \t]*\.\s+").match(text, at)
        gap = re.compile(r"\s+").match(text, at)
        return re.compile(ITEM).match(text, at) or ENDS_HERE.match(text, at) and not (stop and not known(stop.end())) or gap and known(gap.end())

    def still_open(said):
        """The Issues that a condition names and that are not done, by a number as their file has it or by a path. No proof of the condition alone releases those."""
        names = [n for n in dict.fromkeys(re.findall(r"(?<![\w/.-])\d+(?:_\d+)?\b", LINK.sub(" ", said))) if any(i["num"] == n and not i["done"] for i in issues)]
        for m in LINK.finditer(said):
            file = find_file(m[1] or m[2], folder, base)
            if re.match(r"\d+(?:_\d+)?-", Path(m[1] or m[2]).name) and "/adr/" not in m[0] and "/specs/" not in m[0] and not (file and status_of(head_of(file.read_text(encoding="utf-8"))) in DONE):
                names.append(m[1] or m[2])
        return names

    found, at = [], SEPARATOR.match(text).end()
    while at < len(text):
        num, path, file, end = known(at) or ("", "", None, at)
        said = end  # where what is said of it starts
        close = note_end(end) if end > at else at
        words = close > end or end == at or not is_over(close)
        end = close if close > at and is_over(close) else words_end(close)
        holders = [i for i in issues if num and order(i["num"]) == order(num)]
        waits = {i["status"] for i in holders if not i["done"]} if num else {status_of(head_of(file.read_text(encoding="utf-8")))} - {*DONE} if file else {"missing"} if path else set()
        suspect = [why for why, so in ((f"no Issue has the number {num}", num and not holders), (f"the file {path} is missing", path and not file),
                                       ("the Issue that it names is rejected as `wontfix`", waits == {"wontfix"}), ("it has a condition in words", words)) if so]
        found.append({"text": text[at:end].rstrip(), "start": at, "end": at + len(text[at:end].rstrip()), "num": num, "path": path, "words": words, "met": not waits and bool(holders or file), "suspect": suspect, "names": still_open(text[said:end])})
        at = SEPARATOR.match(text, max(end, at + 1)).end()
    return found


def without(field, found, one):
    """The field without this dependency, and with all else as it is written."""
    n = found.index(one)
    if len(found) == 1:
        return "None"
    start, end = (one["start"], found[n + 1]["start"]) if n + 1 < len(found) else (found[n - 1]["end"], one["end"])
    return field[:start] + field[end:]


def read_issue(path, text=None):
    """An Issue as it is on disk, or as this text would make it."""
    text = path.read_text(encoding="utf-8") if text is None else text.replace("\r\n", "\n")
    head = head_of(text)
    num = re.match(r"\d+(?:_\d+)?", path.name)[0]
    title = re.search(r"^# +(.*)$", head, re.M)
    status = status_of(head)
    requests = needs.find_field(short_review.with_kinds(text))
    return {"num": num, "path": path, "status": status, "done": status in DONE,
            "title": re.sub(rf"^{num}\b[:.]?\s*", "", title[1]).strip() if title else path.stem,
            "decision": bool(field(head, "Type")), "blocked": blocked_by(text), "spec": field(head, "Spec"),
            "tier": field(head, "Model tier").strip("`").lower() or "standard",
            "prerequisite": needs.prerequisite(head), "asks": needs.marked_steps(text),
            "reviewed": needs.reviewed(text), "has_field": requests is not None, "requests": requests[3] if requests else [],
            "read": needs.model_read(text), "hash": text_hash(text), "questions": short_review.open_questions(text)}


def read_issues(effort):
    files = [p for p in (effort / "issues").glob("*.md") if re.match(r"\d+(?:_\d+)?-", p.name)]
    return sorted(map(read_issue, files), key=lambda i: (order(i["num"]), i["path"].name))


def needs_user_to_finish(issue):
    return bool(issue.get("desktop_actions") or issue.get("later"))


def survey(effort, tiers, judged=None, stale=()):
    """What a run would do with the effort's open Issues: those it builds, in number
    order, and those it sets aside, each with every reason under "why". `judged` holds what a session said
    of suspect dependencies, by Issue and text. A cleared one then counts as gone. The run's own judgements are in its state. `stale` names the Issues whose triage counts no more."""
    issues = with_triage(effort, read_issues(effort), stale)
    still_open = [i for i in issues if not i["done"]]
    state = saved(effort)
    waiting, judged = state.get("aside", {}), {**{(stem, text): one for stem, kept in state.get("doubts", {}).items() for text, one in kept.items()}, **(judged or {})}
    elsewhere = None
    add_readings(effort, still_open)
    home = needs_folder(effort) if worktrees(git_root(effort)) else None
    private = answers.records(home) if home else {}
    for i in still_open:
        stem, found = i["path"].stem, dependencies(i, issues, base_of(effort))
        i["suspects"] = [d for d in found if d["suspect"]] if i["status"] == "ready-for-agent" and not i["decision"] else []
        gone = [d for d in i["suspects"] if judged.get((stem, d["text"]), {}).get("cleared")]
        found = [d for d in found if d not in gone]
        i["after"] = [d["num"] for d in found if d["num"]]
        known = i["tier"] in tiers or i["tier"] == "exacting" and "heavy" in tiers
        i["model"], i["reasoning"] = at_tier(tiers, i["tier"]) if known else ("", "")
        i["why"] = why = []
        if i["decision"]:
            why.append("it is a Decision ticket, which is never built")
        elif i["status"] != "ready-for-agent":
            asks = f". It asks:\n\n{bullets(i['questions'])}\n\nAnswer privately with `{stem}:triage` for {where_to_answer(effort, i)}.\n" if i["status"] == short_review.OPEN and i["questions"] else ""
            why.append(f"its Status is {i['status'] or 'missing'}{asks}")
        i["entry"] = entry = waiting.get(i["path"].stem)
        resuming = entry and replies(effort, entry)
        i["pending"] = bool(entry and not resuming)
        if i["pending"]:
            work_so_far = f" Its work so far is on {entry['branch']}." if sessions_of(entry) else ""
            why.append(f"it needs you.{work_so_far}\n\n{entry['question']}\n")
        elif resuming:
            if elsewhere is None:  # only a reply can need another checkout to release its branch
                elsewhere = refs(effort)[1]
            if entry["branch"] in elsewhere:
                why.append(f"your reply waits, because its branch {entry['branch']} is checked out in {elsewhere[entry['branch']]}. Check out another branch there")
        if i["prerequisite"] is False:
            why.append("the proposed Prerequisite lacks approval")
        early, (i["desktop_actions"], i["later"]) = answers.split_requests(i)
        i["answers"] = dict(answers.available(home, private, early))
        i["needs_user"] = i["pending"] or i["prerequisite"] is False or i["status"] in ("ready-for-human", short_review.OPEN)
        i["early"] = []  # what must be given before it can start and was not
        for key, (ask, source) in early.items():
            if key in i["answers"]:
                continue
            # An older session may already be asking what the model just inferred.
            # Let it judge the reply without treating any early answer as complete.
            if resuming and i["read"] is not None and key not in private:
                continue
            status = answers.waiting(answers.matching(private, key, ask))
            i["needs_user"] = True
            i["early"].append(ask)
            why.append(f"[{key}, {status}] {source}: {ask}")
        why += [f"waits on {d['path']}" for d in found if d["path"] and not d["met"]]
        if any(d["words"] for d in found):
            why.append(f"its Blocked by holds a condition in words: {' '.join(i['blocked'].split())}")
        i["doubts"] = [judged[stem, d["text"]]["question"] for d in i["suspects"] if d not in gone and (stem, d["text"]) in judged]
        if i["doubts"]:
            i["needs_user"] = True
        why += [f"nothing proves that it may stop waiting:\n\n{question}\n\nIf it may, take that out of `Blocked by` in {i['path'].as_posix()}, then run again. Until then it waits.\n" for question in i["doubts"]]
        if not known:
            why.append(f"its Model tier {i['tier']} is not in docs/agents/model-tiers.md")
    # Grown from what can start now, so Issues that block each other never get in.
    # A number that two Issues share is met only when neither is left.
    build, ready = [], True
    can_be_done = lambda: {i["num"] for i in issues} - {i["num"] for i in still_open if i not in build or needs_user_to_finish(i)}
    while ready:
        can = can_be_done()
        ready = [i for i in still_open if i not in build and not i["why"] and can.issuperset(i["after"])]
        build += ready
    can = can_be_done()
    aside = [i for i in still_open if i not in build]
    for i in aside:
        i["held"] = bool(i["why"])  # by itself, and not only because it waits on another Issue of this effort
        i["why"] += [f"waits on {n}" for n in i["after"] if n not in can]
        if not i["entry"] and i["later"]:
            i["why"].append("Later, before completion:\n" + bullets(i["later"]))
    return [i for i in still_open if i in build], aside


# --- what older Issues need from the user -------------------------------------
# A session reads the Issues without a `Needs you` field, and needs.py checks what it says. Until a run writes that into its own copy of an Issue, it waits
# as a file in the repo's Git folder. So `plan` can count with it, the user can correct it, and the user's checkout stays as it is.

def text_hash(text):
    """What a reading of an Issue rests on. What it waits on is no part of that: the run and the user take dependencies out, and the reading stands."""
    start, end = blocked_span(text) or (0, 0)
    return hashlib.sha256(needs.flat(text[:start] + " " + text[end:]).encode("utf-8")).hexdigest()


@lru_cache(maxsize=None)
def needs_folder(effort):
    """Where an effort's readings and triage decisions wait, the same one for the user's copy and the run's."""
    return Path(git(git_root(effort), "rev-parse", "--path-format=absolute", "--git-common-dir")) / "autopilot" / run_name(effort)


def waiting_readings(effort):
    """The readings that no run has written yet, by the name of their Issue."""
    if not worktrees(git_root(effort)):
        return {}
    found = {}
    folder = needs_folder(effort) / "readings"
    for path in [*folder.glob("*.json-taken"), *folder.glob("*.json")]:  # the newer of two last
        with suppress(FileNotFoundError):  # a run takes them meanwhile
            found[path.name.split(".json")[0]] = json.loads(path.read_text(encoding="utf-8"))
    return found


def counts(issue, reading):
    """Whether a waiting reading still fits its Issue. A correction is the user's word, so an edit of the Issue does not end it."""
    return issue["read"] is not None or not issue["has_field"] if reading["corrected"] else not issue["has_field"] and reading["hash"] == issue["hash"]


def add_readings(effort, issues):
    """Give each Issue under "read" what a model read of it, also when that still waits."""
    waiting = waiting_readings(effort)
    for i in issues:
        if (reading := waiting.get(i["path"].stem)) and counts(i, reading):
            i["read"] = reading["items"]


def left_out(effort, name="left-out.json"):
    """The Issues of which a session said nothing, each with the hash of its text then or, for triage, the print that `mark_of` gives. None is asked for again as it stands."""
    with suppress(FileNotFoundError):
        return json.loads((needs_folder(effort) / name).read_text(encoding="utf-8"))
    return {}


def unread(effort, stale=()):
    """The open build Issues of which nobody knows what they need, being ready for an agent and without the field: those to read, and those that a session left out."""
    issues = [i for i in with_triage(effort, read_issues(effort), stale) if i["reviewed"] and not i["has_field"]]
    add_readings(effort, issues)
    unknown = [i for i in issues if i["read"] is None]
    said_nothing = left_out(effort) if unknown and worktrees(git_root(effort)) else {}
    lost = [i for i in unknown if said_nothing.get(i["path"].stem) == i["hash"]]
    return [i for i in unknown if i not in lost], lost


def put_reading(effort, issue, items, corrected=False):
    put(needs_folder(effort) / f"readings/{issue['path'].stem}.json", json.dumps({"hash": issue["hash"], "items": items, "corrected": corrected}, ensure_ascii=False).encode("utf-8"))


def read_needs(run, effort, issues):
    """One session for all these Issues, which can only read. What it says of each waits until a run writes it."""
    paths = {i["path"]: i for i in issues}
    run.log(f"one session reads what these Issues need from the user: {', '.join(i['num'] for i in issues)}")
    rules = "\n\n---\n\n".join(path.read_text(encoding="utf-8").strip() for path in NEEDS_RULES)
    said = run.ask("needs", f"Read what these Issues need from the user:\n\n{bullets(f'`{from_here(run, path)}`' for path in paths)}\n\nYou cannot write, so give your findings as your answer.\n\n{rules}", needs.FINDINGS)
    try:
        found = needs.read_findings(said, [*paths])
    except needs.Refused as refused:
        run.log(f"what the session found is not in the form asked for: {refused}")
        found = {}
    for path, items in found.items():
        put_reading(effort, paths[path], items)
    if lost := [i for path, i in paths.items() if path not in found]:
        put(needs_folder(effort) / "left-out.json", json.dumps({**left_out(effort), **{i["path"].stem: i["hash"] for i in lost}}).encode("utf-8"))
        run.log(f"still unknown, because the session said nothing of it: {', '.join(i['num'] for i in lost)}. Its own session asks when it needs the user")


def write_readings(run):
    """Write the waiting readings into the Issues on the run's branch, which is checked out, and commit them. One that no longer fits its Issue is dropped."""
    effort, folder = run.home.parent, needs_folder(run.home.parent) / "readings"
    for path in folder.glob("*.json"):  # set apart first, so that a correction which comes in meanwhile waits for the next time
        move(path, path.with_suffix(".json-taken"))
    issues, written = {i["path"].stem: i for i in read_issues(effort)}, []
    for taken in sorted(folder.glob("*.json-taken")):
        reading, issue = json.loads(taken.read_text(encoding="utf-8")), issues.get(taken.name.removesuffix(".json-taken"))
        if issue and issue["reviewed"] and counts(issue, reading):
            needs.write(issue["path"], needs.with_field(needs.read(issue["path"]), reading["items"], reading["corrected"]))
            written.append(issue)
            run.log(f"{issue['num']} needs this from the user, as {'the user corrected it' if reading['corrected'] else 'a model read it'}: " + (" ".join(reading["items"]) or "nothing"))
        elif issue and reading["corrected"]:
            run.log(f"{issue['num']}: the user's correction of what it needs came too late, because the Issue is no longer open and ready or has a field of its own")
    commit(git_root(run.cwd), [in_repo(i["path"]) for i in written], "Autopilot: what older Issues need from the user, as a model read it", "--no-verify")
    for taken in folder.glob("*.json-taken"):
        taken.unlink()


def settle_needs(run):
    """Before the next choice of an Issue: write what was read, and have the Issues read that nobody has. True when a session was asked, as in `clear_blockers`."""
    write_readings(run)
    new = unread(run.home.parent)[0]
    if new:
        read_needs(run, run.home.parent, new)
        write_readings(run)
    return bool(new)


def show_readings(issues):
    """What a model read of these Issues, for the user."""
    if said := needs.listing([(f"{i['num']} {i['title']}", i["read"]) for i in issues if i["read"] is not None]):
        print("\nWhat older Issues need from you, as a model read them:")
        print(textwrap.indent(said, "  "))


# --- triage before a run --------------------------------------------------------
# One session reviews the Issues that wait for triage, and those whose question something new could settle. short_review.py checks its answer. What it decides waits in the
# repo's Git folder, as a reading of needs does: `plan` counts with it, and a run writes it into its own copy of the Issues.

TRIAGE = SKILL.parent / "triage"
TRIAGE_RULES = (TRIAGE / "SHORT-REVIEW.md", TRIAGE / "AGENT-BRIEF.md", *NEEDS_RULES)
LEFT_OUT = "triage-left-out.json"
NOBODY = {f"GIT_{who}_{what}": "autopilot" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}  # signs commits that no branch ever holds


def decisions(effort):
    """The triage decisions that no run has written yet, by the name of their Issue."""
    if not worktrees(git_root(effort)):
        return {}
    found = {}
    for path in sorted((needs_folder(effort) / "triage").glob("*.json")):
        with suppress(FileNotFoundError):  # a run takes them meanwhile
            found[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return found


def with_triage(effort, issues, stale=()):
    """The effort's Issues as the run will have them, once it has written the decisions that wait. One counts only while this copy of its Issue is as it was at the review.
    `stale` names those whose proof is gone, which takes a snapshot to see."""
    waiting = {stem: one for stem, one in decisions(effort).items() if stem not in stale}
    by_name = {i["path"].stem: i for i in issues}
    for stem, one in waiting.items():
        path = effort / f"issues/{stem}.md"
        if one["here"] == (short_review.whole(needs.read(path)) if stem in by_name else ""):
            by_name[stem] = {**read_issue(path, short_review.applied(one["text"], one)), "triage": one}
    return sorted(by_name.values(), key=lambda i: (order(i["num"]), i["path"].name)) if waiting else issues


def where_to_answer(effort, issue):
    """The file in which the user answers an Issue's question: this copy's or, for one that a run has yet to take in, the one in the source's checkout."""
    if issue["path"].is_file():
        return issue["path"].as_posix()
    checked_out = refs(effort)[1].get(saved(effort).get("source"))
    there = (Path(checked_out) if checked_out else worktrees(git_root(effort))[0]) / in_repo(issue["path"])
    return f"{there.as_posix()}"


@contextmanager
def snapshot(effort):
    """The project folder in a throwaway copy of the repo, as the run would have it at its next choice of an Issue: the last commit, what is uncommitted of the effort and its docs, and the source's
    new commits where they merge. The copy is a repo of its own without a remote, so nothing done in it reaches the user's. At first only the effort's Issues are on its disk."""
    root, state, tmp = git_root(effort), saved(effort), tempfile.mkdtemp(prefix="autopilot-triage-")
    try:
        copy = Path(tmp).resolve() / "repo"
        git(root, "clone", "-q", "--shared", "--no-checkout", git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"), str(copy))
        git(copy, "remote", "remove", "origin")
        if ends := git(root, "config", "--get", "core.autocrlf", check=False).stdout.strip():  # which this repo may set for itself
            git(copy, "config", "core.autocrlf", ends)
        into = (f"--git-dir={copy / '.git'}", f"--work-tree={root}")  # what follows reads the files of this copy, and writes only in the throwaway one
        rev = git(root, "rev-parse", "-q", "--verify", "HEAD", check=False).stdout.strip()
        git(root, *into, "read-tree", *([rev] if rev else ["--empty"]))
        if (paths := uncommitted(effort)) or not rev:
            if paths:
                by_path(root, paths, *into, "add", "-A", "-f")
            rev = git(copy, "commit-tree", git(copy, "write-tree"), *(["-p", rev] if rev else []), "-m", "what is not committed", env={**os.environ, **NOBODY})
        tip = source_of(effort, state)[1] if state else ""
        if tip and not has(copy, tip, rev):
            merged = git(copy, "merge-tree", "--write-tree", rev, tip, check=False)  # a conflict is the run's to settle, and then the review goes by its own copy
            if not merged.returncode:
                rev = git(copy, "commit-tree", merged.stdout.split()[0], "-p", rev, "-p", tip, "-m", "with the source", env={**os.environ, **NOBODY})
        git(copy, "update-ref", "--no-deref", "HEAD", rev)
        there = copy / base_of(effort).relative_to(root)
        there.mkdir(parents=True, exist_ok=True)
        if issue_paths_in(copy, in_repo(effort / "issues")):
            git(copy, "checkout", "-q", rev, "--", in_repo(effort / "issues"))
        yield there
    finally:
        def again(remove, path, _):
            with suppress(OSError):  # what a process still holds stays in the temp folder
                os.chmod(path, 0o700)  # Git makes its objects read-only
                remove(path)
        shutil.rmtree(tmp, onerror=again)


def issue_paths_in(root, folder):
    return git(root, "ls-tree", "--name-only", "HEAD", "--", folder + "/", check=False).stdout


def print_at(folder, path):
    """The print of a file or folder that the last commit holds, by a path from this folder or one above it. "" when it is not there."""
    root = git_root(folder)
    for start in up(folder):
        with suppress(ValueError):
            name = Path(os.path.normpath(start / path)).relative_to(root).as_posix()
            if found := name != "." and git(root, "rev-parse", "-q", "--verify", f"HEAD:{name}", check=False).stdout.strip():
                return found[:10]
    return ""


def holds(folder, one):
    """Whether what a triage decision rests on is as it was, in the last commit: each file that its evidence is about and each path that could settle its question."""
    return all(print_at(folder, path) == mark for path, mark in one["prints"].items() | one["rests_on"].items())


def bears_on(issue):
    """A test for files by their path from the Git root: whether the Issue names one, in full or without its ending. The Issues themselves do not count."""
    effort, text = in_repo(issue["path"].parents[1]), needs.read(issue["path"])
    words = {*re.findall(r"\w[\w.-]*\w", text), *re.findall(r"\w+", text)}
    return lambda path: bool({Path(path).name, Path(path).stem} & words) and (path.startswith(f"{effort}/") and not path.startswith(f"{effort}/issues/") or ".scratch" not in path.split("/"))


def mark_of(folder, issue):
    """The print of an Issue and of what could give a review something new on it: the paths of its last question, else the files that it names."""
    text, names = needs.read(issue["path"]), bears_on(issue)
    seen = short_review.seen_in(text)
    files = [line for line in git(git_root(folder), "ls-tree", "-r", "-z", "HEAD").split("\0") if line and names(line.split("\t", 1)[1])] if seen is None else [f"{path} {print_at(folder, path)}" for path in seen]
    return short_review.whole("\n".join([text, *files]))


def asked_elsewhere(folder, issue):
    """What could settle a question that this review did not ask, so that nothing records it: a reply, and a change since then of a file that the Issue names."""
    root, path, text = git_root(folder), in_repo(issue["path"]), needs.read(issue["path"])
    since = git(root, "log", "-1", "--format=%H", "-i", "-GStatus.*needs-info", "HEAD", "--", path, check=False).stdout.strip()
    then = git(root, "show", f"{since}:{path}") if since else text
    found = ["the Issue has new text, such as a reply"] if short_review.words_print(then) != short_review.words_print(text) else ["there is text below its question, such as a reply"] if short_review.below_question(text) else []
    files = [p for p in git(root, "diff", "--name-only", "--no-renames", "-z", since, "HEAD").split("\0") if p and bears_on(issue)(p)] if since else []
    return found + [f"{', '.join(f'`{p}`' for p in files[:3])}{' and more' if len(files) > 3 else ''} {'have' if len(files) > 1 else 'has'} changed since it was asked"] * bool(files)


def due_for_triage(folder, source, waiting, lost):
    """The Issues that a review has something to do on, as (Issue, why, questions), and those of them that a session left out before, which are not asked for again as they stand. Read from the
    snapshot. A Decision ticket is never one of them, and one with nothing new keeps waiting. `lost` holds what was left out, `waiting` the decisions made so far. The questions of one that no longer fits are given, since no run has written them into the Issue."""
    effort = in_copy(source, folder)
    home = needs_folder(source)
    private = answers.records(home)
    due = []
    for i in read_issues(effort):
        one, now = waiting.get(i["path"].stem), short_review.whole(needs.read(i["path"]))
        questions = one["questions"] if one else i["questions"]
        if not i["decision"] and i["status"] in (short_review.WAITING, short_review.OPEN) and questions:
            if reply_path := answers.triage(home, private, i, questions):
                due.append(({**i, "private_reply": reply_path}, "the user answered privately", questions))
                continue
        if i["decision"] or one and one["hash"] == now and holds(folder, one):
            continue
        if i["status"] == short_review.WAITING:
            due.append((i, "the Issue or what it rests on has changed since it was reviewed" if one else "it waited for triage", one["questions"] if one else []))
        elif i["status"] == short_review.OPEN:
            found = short_review.news(needs.read(i["path"]), lambda path: print_at(folder, path))
            if found := asked_elsewhere(folder, i) if found is None else found:
                due.append((i, ", and ".join(found), one["questions"] if one else []))
    skipped = [i for i, *_ in due if i["path"].stem in lost and lost[i["path"].stem] == mark_of(folder, i)]
    return [one for one in due if one[0] not in skipped], skipped


def may_need_triage(effort):
    """Whether a snapshot is worth taking: an Issue here has a Status that a review looks at, a decision waits, or the source has something new."""
    state = saved(effort)
    tip = source_of(effort, state)[1] if state else ""
    return bool(worktrees(git_root(effort))) and (any(not i["decision"] and i["status"] in (short_review.WAITING, short_review.OPEN) for i in read_issues(effort))
                                                  or bool(decisions(effort)) or bool(tip) and not has(git_root(effort), tip, "HEAD"))


def in_copy(effort, folder):
    """The effort in the snapshot whose project folder this is."""
    return folder / effort.relative_to(base_of(effort))


def not_triaged(effort):
    """The Issues that `triage` would review and those that it would not ask for again, as `due_for_triage` gives them."""
    if not may_need_triage(effort):
        return [], []
    with snapshot(effort) as folder:
        return due_for_triage(folder, effort, decisions(effort), left_out(effort, LEFT_OUT))


def ran_in(raw):
    """The shell commands of a session's turn, each with what it printed, as the raw stream has them."""
    commands, printed = {}, []
    for line in raw.read_text(encoding="utf-8", errors="replace").splitlines():
        if '"tool_use"' in line or '"tool_result"' in line:
            with suppress(ValueError, KeyError, TypeError, AttributeError):
                for part in json.loads(line)["message"]["content"]:
                    if part.get("type") == "tool_use" and (command := (part.get("input") or {}).get("command")):
                        commands[part["id"]] = command
                    elif part.get("tool_use_id") in commands:
                        said = part.get("content") or ""
                        printed.append((commands[part["tool_use_id"]], said if isinstance(said, str) else "\n".join(r.get("text") or "" for r in said)))
    return printed


def own_rules(run, effort):
    """What keeps a shell command of the review away from the user's repo and the run's: no command may name either folder, in any form that a shell takes."""
    forms = set()
    for path in map(str, {git_root(effort), worktrees(git_root(effort))[0], run_folder(effort)}):
        forms |= {path, path.replace("\\", "/"), re.sub(r"^([A-Za-z]):", lambda drive: "/" + drive[1].lower(), path).replace("\\", "/")}
    return [f"{tool}(*{form}*)" for tool in ("Bash", "PowerShell") for form in sorted(forms)]


def in_project(folder, path):
    """A path that a model gives as one from the project folder or, for a file above that, from the Git root. "" for one that is not in the repo or says nothing."""
    root, path = git_root(folder), needs.file_named({"file": path}).replace("\\", "/")
    mark = f"{root.parent.name}/{root.name}/"  # of the throwaway copy, wherever a shell says that its temp folder is
    if mark in f"{path}/":
        full = root / f"{path}/".split(mark, 1)[1]
    elif not path or re.match(r"/|~|[A-Za-z]:", path):
        return ""
    else:
        full = next((start / path for start in up(folder) if print_at(start, path)), folder / path)
    full = Path(os.path.normpath(full))
    for start in (folder, root):
        with suppress(ValueError):
            if (name := full.relative_to(start).as_posix()) != ".":
                return name
    return ""


def holds_one(folder, path, files):
    """Whether such a path is a folder with one of these files in it, or one of them. The files are given from the Git root."""
    names = [(start / path).relative_to(git_root(folder)).as_posix() for start in up(folder)]
    return any(f"{file}/".startswith(f"{name}/") for file in files for name in names)


def evidence_of(said):
    return [e for one in (*said["claims"], *said["against"]) for e in one["evidence"]]


READS = re.compile(r"\b(?:cat|type|less|more|head|tail|sed|awk|e?grep|rg|findstr|Get-Content|Select-String|git (?:show|grep|log|diff))\b[^|;&\n]*\.scratch\b", re.I)
READERS = {*"awk cat cd cut done echo egrep esac exit false fi find findstr for get-childitem get-content grep head less ls more nl popd printf pushd pwd rg sed select-string sort tail test tr true type uniq wc".split()}


def every_sign(text):
    """A text as a quote of evidence is compared: every sign counts, since `>` and `>=` differ, but not the space between them or the form of quote signs."""
    return re.sub(r"[\s\"'\\]", "", needs.plain(text))


def only_reads(command):
    """Whether a shell command runs nothing but tools that print the text of files, so that what it prints proves no more than the file that holds it."""
    unquoted = re.sub(r"\d?>&\d", "", re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", "Q", command))
    for part in re.split(r"[|;&\n()`]+", unquoted):
        words = [word.lower() for word in part.split() if not re.match(r"\w+=|-|\$$", word)]
        while words and words[0] in ("do", "then", "else", "time", "if", "while", "xargs", "sudo", "command"):
            words.pop(0)
        if words and words[0] not in READERS and words[:2] not in (["git", what] for what in ("blame", "cat-file", "diff", "grep", "log", "ls-files", "show", "status")):
            return False
    return True


def place_of(folder, issue, printed, e):
    """Where a piece of evidence was found: its file, or its command in code marks. A command that only prints what a file says counts as that file. "" when it is not there, for a file that the snapshot
    did not have, and for a check that names none whose behavior it shows."""
    quote, command = needs.words_of(e["quote"]), needs.flat(e["command"])
    if len(quote.split()) < 2 or not e["file"] or not print_at(folder, e["file"]):
        return ""
    place = needs.cited(folder, e)
    place = place if place and every_sign(e["quote"]) in every_sign(needs.read(git_root(folder) / place)) else ""
    if not command:
        return place
    shows = [(ran, line) for ran, out in printed if command in needs.flat(ran) and every_sign(e["quote"]) in every_sign(out) for line in [line for line in out.splitlines() if quote in needs.words_of(line)] or [""]]
    if not shows or quote in needs.words_of(command):
        return ""
    if re.fullmatch(r"exit \d+", quote.strip()) and "$?" in command:  # which a search ends with, and which an Issue may say too
        return f"`{command}`"
    said = quote in needs.words_of(needs.read(issue["path"]))
    told = said or any(quote in needs.words_of(needs.read(path)) for path in issue["path"].parent.glob("*.md"))
    if all(only_reads(ran) and (told or ".scratch" in ran + line) or READS.search(ran) or re.match(r"\S*\.scratch[/\\]\S*?[:-]", line) or said and issue["path"].name in ran + line for ran, line in shows):
        return place or (in_repo(issue["path"]) if said else ".scratch")
    return f"`{command}`"


def review_issues(run, effort, due, folder):
    """One session over all these Issues, in the snapshot. It can run a check there. One that it leaves out, or whose answer does not hold, is asked for once more."""
    here, reviewed, root = {i["path"].stem: i for i in read_issues(effort)}, [in_repo(i["path"]) for i, *_ in due], git_root(folder)
    rev = git(root, "rev-parse", "HEAD")

    def restore():
        """Put the copy back at its commit, whatever a check did to it. The repo is named, so that Git takes no other one if the session broke this one."""
        git(root, f"--git-dir={root / '.git'}", f"--work-tree={root}", "checkout", "-q", "-f", "--detach", rev)
    side = type(run)(run.home, folder)
    side.woke, side.job, side.last = run.woke, Job(), run.last
    restore()
    rules = "\n\n---\n\n".join(path.read_text(encoding="utf-8").strip() for path in TRIAGE_RULES)
    left, faults, unsure, refusal = [*due], {}, {}, None

    def args():
        model, reasoning = read_tiers(folder)["standard"]
        return ["--model", model, "--effort", reasoning, "--permission-mode", "auto", "--strict-mcp-config", "--tools", "Read,Grep,Glob,Bash",
                *deny_file(side, "triage", deny_rules(side, watch(side, "")) + own_rules(side, effort))]

    def settled(i, why, said):
        """What comes of one Issue's answer, and what is wrong with it."""
        own = in_repo(i["path"])
        for e in evidence_of(said):
            name = in_project(folder, e["file"])
            e["file"] = ("" if holds_one(folder, name, reviewed) else name) if e["command"].strip() else name or e["file"]
        one, wrong = short_review.settle(i["path"], said, why, lambda e: place_of(folder, i, printed, e), own)
        wrong += [f"This check names no file whose behavior it shows, or a folder so wide that it holds the Issues: {short_review.shown(e)}" for e in evidence_of(said) if e["command"].strip() and not e["file"]]
        # The session may name too little that could settle a question. In a folder that it searched, much else changes.
        doubted = [e["file"] for c in one["claims"] if not c["proven"] for e in c["evidence"] if not any((start / e["file"]).is_dir() for start in up(folder))]
        paths = {in_project(folder, re.split(r"(?:^|[/\\])[^/\\]*[*?\[]", path)[0]) for path in (*said["settles"], *doubted)} - {""}
        seen = [path for path in sorted(paths) if not holds_one(folder, path, reviewed)]  # the run writes into those itself
        return {**one, "text": needs.read(i["path"]), "here": short_review.whole(needs.read(here[i["path"].stem]["path"])) if i["path"].stem in here else "",
                "prints": {path: print_at(folder, path) for path in seen}, "rests_on": {e["file"]: print_at(folder, e["file"]) for e in evidence_of(said) if e["file"] and not holds_one(folder, e["file"], reviewed)}}, wrong

    replies_by_stem = {i["path"].stem: i["private_reply"] for i, *_ in due if "private_reply" in i}

    def keep(stem, one):
        one["answered"] = stem in replies_by_stem
        put(needs_folder(effort) / f"triage/{stem}.json", json.dumps(one, ensure_ascii=False).encode("utf-8"))
        if one["answered"]:
            replies_by_stem[stem].with_name(stem + ".seen").touch()

    def private_reply(i):
        if "private_reply" not in i:
            return ""
        return (f"\n  - Private reply. Files are relative to {i['private_reply'].parent.as_posix()}. "
                "Use only for this question. Keep the answer out of every result and command. " + needs.read(i["private_reply"]))

    run.log(f"one session triages these Issues: {', '.join(i['num'] for i, *_ in due)}")
    try:
        for _ in range(2):
            listed = "\n".join(f"- `{from_here(side, i['path'])}`: reviewed because {why}" + "".join(f"\n  - The last review asked: {question}" for question in asked)
                               + private_reply(i) + "".join(f"\n  - From the last answer: {fault}" for fault in faults.get(i["path"].stem, [])) for i, why, asked in left)
            said = side.ask("triage", f"Review these Issues:\n\n{listed}\n\n{rules}", short_review.ANSWER, args)
            restore()
            try:
                needs.fits(said, short_review.ANSWER)
            except needs.Refused as refused:
                refusal = refused
                continue
            refusal = None
            printed, again = ran_in(side.raw), []
            by_name = {Path(one["issue"].strip("` ").replace("\\", "/")).stem: one for one in reversed(said["reviews"])}
            for i, why, asked in left:
                stem = i["path"].stem
                if stem in by_name:
                    one, faults[stem] = settled(i, why, by_name[stem])
                    unsure[stem] = one
                if stem not in by_name or faults[stem]:
                    again.append((i, why, asked))
                else:  # at once, so that a limit in the next round costs only what is left
                    keep(stem, unsure.pop(stem))
            left = again
            if not left:
                break
    finally:
        run.last = side.last  # the usage limits, which count for the first Issue too
        side.end_job("triage")
    for stem, one in unsure.items():
        keep(stem, one)
    if refusal:
        raise Fault(f"an answer of the triage is not in the form asked for: {refusal}")
    if lost := [i for i, *_ in left if i["path"].stem not in unsure]:
        put(needs_folder(effort) / LEFT_OUT, json.dumps({**left_out(effort, LEFT_OUT), **{i["path"].stem: mark_of(folder, i) for i in lost}}).encode("utf-8"))
        run.log(f"not triaged, because the session said nothing of it: {', '.join(i['num'] for i in lost)}")


TRIAGED = "Autopilot: triage by a model"


def write_triage(run, state):
    """Write the decisions that wait into the Issues on the run's branch, which is checked out, in one commit. One that no longer fits its Issue or the code is dropped. True when any was written."""
    effort, folder = run.home.parent, needs_folder(run.home.parent) / "triage"
    issues, written = {i["path"].stem: i for i in read_issues(effort)}, []
    for stem, one in decisions(effort).items():
        issue = issues.get(stem)
        text = needs.read(issue["path"]) if issue else ""
        if issue and one["hash"] == short_review.whole(text) and holds(run.cwd, one):
            written.append((issue, one))
        elif short_review.whole(text) != short_review.whole(short_review.applied(one["text"], one)):  # else a killed run had written it
            run.log(f"the triage of {stem} no longer fits, because the Issue or what it rests on has changed")
    if written:
        state["triaged"] = {**state.get("triaged", {}), **{i["path"].stem: {"num": i["num"], "title": i["title"], **{k: one[k] for k in ("status", "why", "claims", "brief", "questions")}} for i, one in written}}
        paths = [in_repo(i["path"]) for i, _ in written]
        state["rundown"], state["rundown_due"], state["triaging"] = {}, True, paths
        run.save(state)  # first, so that a restart between the edit and the commit still reports it
        for issue, one in written:
            needs.write(issue["path"], short_review.applied(needs.read(issue["path"]), one))
            if one.get("answered"):
                answers.marker(issue["path"])
            run.log(f"{issue['num']} is {one['status']}, reviewed because {one['why']}" + "".join(f". {question}" for question in one["questions"]))
        commit(git_root(run.cwd), paths, f"{TRIAGED}\n\n" + short_review.told([(i["num"], i["title"], one) for i, one in written]), "--no-verify")
        state["triaging"] = []
        run.save(state)
    for path in folder.glob("*.json"):
        path.unlink()
    return bool(written)


def settle_triage(run, state):
    """Before the next choice of an Issue: write what was decided and, once for each start of the run, have reviewed what nobody has. True when a session was asked, as in `clear_blockers`."""
    effort = run.home.parent
    waiting = decisions(effort)
    write_triage(run, state)
    if run.triaged or not may_need_triage(effort):
        run.triaged = True
        return False
    run.triaged = True
    try:
        with snapshot(effort) as folder:
            if not (due := due_for_triage(folder, effort, waiting, left_out(effort, LEFT_OUT))[0]):
                return False
            review_issues(run, effort, due, folder)
    except Fault as fault:  # which holds up no Issue that is ready. The next `run` asks again
        run.log(f"no session could triage, so those Issues stay as they are. {fault}")
    return True


def triaged_by_run(state, issues):
    """What the run's triage decided, for the user, the latest for each Issue. A question counts while its Issue is still open for it."""
    now = statuses(issues)
    return short_review.told([(one["num"], one["title"], one) for stem, one in sorted(state.get("triaged", {}).items(), key=lambda pair: order(pair[1]["num"])) if one["status"] == short_review.READY or now.get(stem) == short_review.OPEN])


def show_triage(issues):
    """The decisions that wait for the run, for the user."""
    if waiting := [(i["num"], i["title"], i["triage"]) for i in sorted(issues, key=lambda i: order(i["num"])) if "triage" in i]:
        print(f"\nTriaged {short_review.MODEL.removeprefix('read ')}, to be written on the run's branch: {len(waiting)}")
        print(textwrap.indent(short_review.told(waiting), "  "))


# --- the repo's setup --------------------------------------------------------

FAMILIES = {"OPUS": "claude-opus-5-6", "SONNET": "claude-sonnet-5-6", "HAIKU": "claude-haiku-5-5", "FABLE": "claude-fable-5-2"}

def base_of(effort):
    """The folder that holds the effort's `.scratch/`, which paths in its Issues start from."""
    return next((f.parent for f in effort.parents if f.name == ".scratch"), effort)


def setup_doc(name, start):
    """A file of `docs/agents/`, from the nearest folder that has it, `start` or one above it up to the Git root."""
    for folder in up(start):
        if (folder / "docs/agents" / name).is_file():
            return (folder / "docs/agents" / name).read_text(encoding="utf-8")
    raise Fault(f"docs/agents/{name} is missing. Run /starterkit:setup-skills first.")


def check_tracker(folder):
    """Stops on a tracker other than local Markdown, as the tracker doc's heading names it."""
    head = re.search(r"^# +(.*)$", setup_doc("issue-tracker.md", folder), re.M)
    if not head or "local markdown" not in head[1].lower():
        raise Fault("The Autopilot reads local Markdown Issues only, and docs/agents/issue-tracker.md names another tracker. Use /starterkit:builder-spec here.")


def read_tiers(folder):
    """Model tier -> (model, effort), from the table's Claude Code columns."""
    rows = [[c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            for line in setup_doc("model-tiers.md", folder).splitlines() if line.lstrip().startswith("|")]
    head = next((r for r in rows if "Tier" in r and "Claude Code" in r and "Claude Code effort" in r), None)
    if not head:
        raise Fault("docs/agents/model-tiers.md has no table with the columns Tier, Claude Code and Claude Code effort. Run /starterkit:setup-skills again.")
    tier, model, effort = map(head.index, ("Tier", "Claude Code", "Claude Code effort"))
    tiers = {r[tier].lower(): (FAMILIES.get(r[model].upper(), r[model]), r[effort]) for r in rows if len(r) == len(head)}
    if "standard" not in tiers:
        raise Fault("docs/agents/model-tiers.md has no tier standard, which the reviewer runs at. Run /starterkit:setup-skills again.")
    return tiers


def at_tier(tiers, name):
    """A tier's model and effort. A table from an older setup lacks `exacting`, and `heavy` stands in for it."""
    return tiers.get(name) or tiers.get("heavy" if name == "exacting" else "standard") or tiers["standard"]


def families(tiers):
    """The full model ID behind each family name: the tier table's where it has one."""
    named = {m[1].upper(): model for model, _ in tiers.values() if (m := re.match(r"claude-(opus|sonnet|haiku|fable)-", model))}
    return {**FAMILIES, **named}


# --- a run's branch and worktree ---------------------------------------------

def git_root(folder):
    return [*up(folder)][-1]


@lru_cache(maxsize=None)
def worktrees(root):
    """The folders of this repo's worktrees, the main one first. Empty outside Git."""
    done = git(root, "worktree", "list", "--porcelain", check=False)
    return [Path(line[9:]) for line in done.stdout.splitlines() if line.startswith("worktree ")]


def as_on_disk(path):
    """The path in the letter case the disk has, because Git and the run's name tell `Orders` from `orders`."""
    if not path.exists():
        return path
    real = git_root(path)
    for part in path.relative_to(real).parts:
        names = os.listdir(real)
        real /= part if part in names else next((n for n in names if n.lower() == part.lower()), part)
    return real


def plain(name, path):
    """`name` as a branch and a folder can hold it, with a hash of `path` wherever the name alone could stand for another path."""
    kept = re.sub(r"[^A-Za-z0-9_]+", "-", name).strip("-")
    return kept if kept == path else f"{kept}-{hashlib.sha256(path.encode()).hexdigest()[:6]}".strip("-")


def run_name(effort):
    """What the effort's run is called. No two efforts of a repo share a name."""
    return plain(effort.name, effort.relative_to(git_root(effort)).as_posix().removeprefix(".scratch/"))


def run_folder(effort):
    """Where the run's worktree goes: beside the repo, so the user's checkout never shows it."""
    main = worktrees(git_root(effort))[0]
    return main.parent / f"{main.name}-autopilot-{run_name(effort)}"


def has_run(effort):
    """Whether this copy of the effort is a run's."""
    return (effort / "autopilot/state.json").is_file()


def saved(effort):
    """The state of the run whose copy of the effort this is, else nothing."""
    return Run(effort / "autopilot", None).load()


def replies(effort, entry):
    """The user's stored answers to a set-aside Issue's question, oldest first. Each file is named for the question, so none is taken for the answer to a later one."""
    return sorted((effort / "autopilot/replies").glob(f"{entry['ask']}-*.txt"))


def live(effort):
    """The effort as its run has it, once a run exists. Until then, as this checkout has it."""
    root = git_root(effort)
    if worktrees(root):
        copy = run_folder(effort) / effort.relative_to(root)
        if has_run(copy):
            return copy
    return effort


def agent_docs(folder):
    """The nearest `docs/agents/`. The paths that its docs give start from the folder that holds `docs/`."""
    return next((f / "docs/agents" for f in up(folder) if (f / "docs/agents").is_dir()), None)


def effort_specs(effort):
    return sorted({p for i in read_issues(effort) for p in specs_of(i, base_of(effort))})


def ignored(effort):
    """The files a run cannot do without that Git ignores, so a worktree would lack them."""
    root = git_root(effort)
    needed = [*(i["path"] for i in read_issues(effort)), *effort_specs(effort), *agent_docs(base_of(effort)).glob("*.md")]
    names = "\0".join(Path(os.path.relpath(p, root)).as_posix() for p in needed)
    return git(root, "check-ignore", "-z", "--stdin", check=False, input=names).stdout.split("\0")[:-1]


def changed(folder, *wanted):
    """The paths, from the Git root, that differ from the last commit. An effort's `rundown.md` never counts: it is generated and stays local."""
    out = git(folder, "--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--", *wanted)
    return without_rundown(entry[3:] for entry in out.split("\0") if entry)


def without_rundown(paths):
    return [p for p in paths if not (p.endswith("/rundown.md") and ".scratch" in p.split("/"))]


def branch_and_changes(root):
    """The current branch and the same paths as changed(root), in one call before choosing an Issue."""
    out = git(root, "--no-optional-locks", "status", "--porcelain=v2", "--branch", "--no-ahead-behind", "-z", "--untracked-files=all", "--no-renames")
    head, paths = "", []
    # Porcelain v2 puts the path after these fields for ordinary, unmerged and untracked files. Keep spaces in the path.
    fields = {"1": 8, "u": 10, "?": 1}
    for entry in out.split("\0"):
        if entry.startswith("# branch.head "):
            head = entry.removeprefix("# branch.head ")
        elif entry and not entry.startswith("# "):
            paths.append(entry.split(" ", fields[entry[0]])[-1])
    return "" if head == "(detached)" else head, without_rundown(paths)


def put(path, data):
    """Write a file whole, so that another process reads the old or the new one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    move(tmp, path)


def move(tmp, path):
    """Rename a file over another one."""
    for last in [False] * 20 + [True]:
        try:
            return os.replace(tmp, path)
        except PermissionError:  # on Windows, while another process reads it
            if last:
                raise
            time.sleep(0.05)


def in_repo(path):
    """The path from the Git root."""
    return Path(os.path.relpath(path, git_root(path.parent))).as_posix()


def docs(effort):
    """Pathspecs of the specs that the effort's Issues link, of `docs/agents/` and of the Context docs."""
    agents = agent_docs(base_of(effort))
    wanted = [f":(literal){in_repo(p)}" for p in (agents, *effort_specs(effort))]
    doc = agents / "context-docs.md"
    named = re.findall(r"`([^`\n]+)`", doc.read_text(encoding="utf-8")) if doc.is_file() else ["GLOSSARY.md", "ARCHITECTURE.md", "docs/adr/"]
    for name in named:
        if ("/" in name or name.endswith(".md")) and ":" not in name and not {".scratch", ".."} & set(name.split("/")):
            glob = in_repo(agents.parent.parent / re.sub(r"<[^>]*>", "*", name).strip("/"))
            wanted += [f":(glob){glob}", f":(glob){glob}/**"]
    return wanted


def uncommitted(effort):
    """What the last commit lacks of the effort and its docs."""
    root = git_root(effort)
    paths = changed(root, f":(literal){in_repo(effort)}", *docs(effort))
    private = {Path(name) for name in left_out(effort, "sources.json")}
    return [p for p in paths if not private or (root / p).resolve() not in private]


def by_path(root, paths, *args, check=True):
    """A Git command on just these paths, which start from the Git root."""
    return git(root, "--literal-pathspecs", *args, "--pathspec-from-file=-", "--pathspec-file-nul", input="\0".join(paths), check=check)


def commit(root, paths, message, *more):
    """Commit just these paths as they are on disk, where they differ from the last commit."""
    if not paths:
        return
    by_path(root, paths, "add", "-A", "-f")
    if git(root, "diff", "--cached", "--name-only"):
        by_path(root, paths, "commit", "-q", "-m", message, *more)


def bring_over(effort, tree):
    """Commit in the run's worktree, by path, what the user's checkout holds uncommitted of the effort and its docs."""
    root, moved = git_root(effort), []
    for path in uncommitted(effort):
        source, copy = root / path, tree / path
        if source.is_file():
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, copy)  # with the time of now: by its old time, Git could take an edit of the same length for the text it just checked out
        elif copy.is_file():
            copy.unlink()  # the user deleted it
        else:
            continue
        moved.append(path)
    commit(tree, moved, f"Autopilot setup: uncommitted Issues, spec and docs of {effort.name}")


# --- Claude sessions ---------------------------------------------------------

# What the user's shell may set, and what would then override a session's model, effort or cache time.
OVERRIDES = ("CLAUDE_EFFORT", "CLAUDE_CODE_EFFORT_LEVEL", "ANTHROPIC_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE",
             "FORCE_PROMPT_CACHING_5M", "ENABLE_PROMPT_CACHING_1H", "CLAUDE_CODE_PROMPT_CACHE_TTL")
HANDOFF_LEFT = 0.05             # share of a usage limit left when a session hands over
CACHED = 60 * 60                # seconds after its last output in which a session goes on, because its cache lasts that long
REPLY_WINDOW = 30 * 60         # seconds from the most recent ask, including time spent building
MARGIN = 120                    # seconds to wait past a reset
STALL = 10 if FAST else 90 * 60  # seconds without output before a turn is taken as hung
LATE = 3 if FAST else 30 * 60   # the same once it has answered, while its background tasks run
DONE_QUIET = 1 if FAST else 2 * 60  # the same once it has answered and lists no task
LIMIT = re.compile(r"^\s*(?:Claude AI usage limit reached|You.ve hit your [\w -]*limit)", re.I)
STOPPED_LINE = "STOPPED"  # asked for by session.md
REPAIRS_LINE = "STOPPED: repair limit"  # the same, once another fix needs the user's words
RESERVED_LINE = "STOPPED: needs the user"  # the same, for whatever else the Grant keeps for the user
LOW_LINE = "HANDOFF: usage low"  # asked for by low.py
LOW_RULE = f"When little of a usage limit is left, a hook message from the Autopilot tells you to stop and hand over. Follow it. Its last line is `{LOW_LINE}`."
GO_ON = "The last turn was cut off. Look at what is already on disk and in Git, then go on from there."
RESET = "The usage limit has reset. The user may have edited files meanwhile, so read the ones that your work follows again. Then go on from where you stopped."


def clock():
    return time.time() + AHEAD


def advance_to(target):
    """Skip a wait on the test clock, including for the fake Claude CLI."""
    global AHEAD
    AHEAD += max(0, target - clock())
    os.environ["AUTOPILOT_AHEAD"] = str(AHEAD)


def now():
    return dt.datetime.fromtimestamp(clock()).strftime("%Y-%m-%d %H:%M")


class Job:
    """A Windows job that holds every process that an Issue, a triage or an end step starts, detached ones too.
    It ends with that one, or with the script. `failed` says why there is none."""
    def __init__(self):
        self.handle, self.failed = None, ""
        if not WINDOWS:
            return
        import ctypes
        from ctypes import wintypes as w
        self.k = k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = w.HANDLE
        k.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
        k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
        k.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD, w.LPVOID]
        k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
        k.CloseHandle.argtypes = [w.HANDLE]
        self.handle = k.CreateJobObjectW(None, None)
        limits = (ctypes.c_byte * 144)()  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, 64-bit
        ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000  # KILL_ON_JOB_CLOSE
        if not self.handle or not k.SetInformationJobObject(self.handle, 9, limits, 144):
            self.handle, self.failed = None, f"Windows error {ctypes.get_last_error()}"

    def add(self, child):
        """False when Windows did not take the process, so what it leaves behind may stay."""
        return not self.handle or bool(self.k.AssignProcessToJobObject(self.handle, int(child._handle)))

    def running(self):
        import ctypes
        counts = (ctypes.c_uint32 * 12)()  # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION
        self.k.QueryInformationJobObject(self.handle, 1, counts, 48, None)
        return counts[10]  # ActiveProcesses

    def end(self):
        """Stop what is left. Returns how many processes that was, and how many Windows had not ended 10 seconds later."""
        if not self.handle:
            return 0, 0
        left, give_up = self.running(), time.time() + 10
        self.k.TerminateJobObject(self.handle, 1)
        while (still := self.running()) and time.time() < give_up:
            time.sleep(0.05)
        self.k.CloseHandle(self.handle)
        self.handle = None
        return left, still


def stay_awake():
    """Ask Windows for no idle sleep while this process lives. The screen may still go off. True when it is accepted."""
    import ctypes
    ask, wanted = ctypes.WinDLL("kernel32").SetThreadExecutionState, 0x80000001  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    ask.argtypes, ask.restype = [ctypes.c_uint32], ctypes.c_uint32
    return bool(ask(wanted)) and ask(wanted) & wanted == wanted  # the second call returns what the first one set


def tight(windows):
    """Resets of the usage windows that have HANDOFF_LEFT or less to go."""
    return [w["resetsAt"] for k, w in windows.items() if k in ("five_hour", "seven_day")
            and w.get("utilization", 0) >= 1 - HANDOFF_LEFT and w.get("resetsAt", 0) > clock()]


def reset_time(windows):
    """When to try again after a limit: the reset of the window that is full, else 20 minutes."""
    full = [w["resetsAt"] for w in windows.values() if w.get("status") == "rejected" and w.get("resetsAt", 0) > clock()] or tight(windows)
    return max(full) + MARGIN if full else clock() + 1200


def read_turn(raw):
    """What a turn's raw stream holds, of a finished turn or one that was cut off."""
    raw = Path(raw)
    result, windows, rejected, denied, texts, words = {}, {}, False, {}, [], []
    begun = worked = compacted = False
    for line in raw.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind, own = event.get("type"), not event.get("parent_tool_use_id")
        begun |= "session_id" in event
        if kind == "result":
            result = event
            texts.append((event.get("result") or "").strip())
            denied.update({d.get("tool_use_id"): d for d in event.get("permission_denials") or []})
        elif event.get("subtype") == "compact_boundary" and own:
            compacted = True
        elif kind == "assistant" and event.get("message", {}).get("model") != "<synthetic>":  # which a limit notice is
            worked = True
            content = event.get("message", {}).get("content")
            words += [part["text"].strip() for part in content if own and part.get("type") == "text"] if isinstance(content, list) else []
        elif kind == "rate_limit_event":
            info = event.get("rate_limit_info", {})
            windows.update(info.get("unifiedWindows") or {})
            rejected = info.get("status") == "rejected"
    text = result.get("result") or ""
    limited = bool(LIMIT.match(text)) or (rejected and (result.get("is_error") or not result))
    ok = bool(result) and not result.get("is_error") and not limited
    last = (text.strip().splitlines()[-1:] or [""])[0].strip("`*. ")
    # A turn can end more than once, when a background task reports late.
    return {"text": "\n\n---\n\n".join(t for t in texts if t), "words": "\n\n".join(w for w in words if w)[-6000:], "data": result.get("structured_output"),
            "denied": list(denied.values()), "ok": ok, "limited": limited, "stopped": last.startswith(STOPPED_LINE), "repairs": last.startswith(REPAIRS_LINE), "reserved": last.startswith(RESERVED_LINE), "low": ok and last.startswith(LOW_LINE),
            "begun": begun, "worked": worked or ok, "compacted": compacted, "windows": windows, "raw": raw, "quiet": raw.stat().st_mtime + AHEAD,
            "stderr": raw.with_suffix(".err").read_text(encoding="utf-8", errors="replace")[-600:]}


class Run:
    """One effort's run: its saved state and log in `home`, its sessions in `cwd`."""
    def __init__(self, home, cwd):
        self.home, self.cwd = home, cwd
        self.job = None      # a Job while an Issue is being built, or a triage or an end step is under way
        self.last = {}       # the usage limits as the latest turn saw them
        self.reread = True   # whether a wait has passed since the active Issue's tier was read
        self.woke = lambda: None  # called after each wait
        self.settled = None  # what settles the conflict with the source that was judged last, until the merge has it
        self.triaged = False  # whether this process has had the Issues reviewed that nobody had
        self.raw = None      # the raw stream of the last session that `ask` started
        self.unjudged = set()  # the suspect dependencies whose session failed under this process

    def log(self, line):
        self.home.mkdir(parents=True, exist_ok=True)
        text = f"- {now()} {' '.join(line.split())}"
        with open(self.home / "log.md", "a", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
        print(text, flush=True)

    def load(self):
        for last in [False] * 20 + [True]:
            try:
                return json.loads((self.home / "state.json").read_text(encoding="utf-8"))
            except FileNotFoundError:
                return {}
            except PermissionError:  # on Windows, while the run replaces it
                if last:
                    raise
                time.sleep(0.05)

    def save(self, state):
        put(self.home / "state.json", json.dumps(state, indent=1, ensure_ascii=False).encode("utf-8"))

    def last_number(self):
        """The number that `stop-after` gave, or ""."""
        try:
            return (self.home / "stop-after").read_text(encoding="utf-8")
        except FileNotFoundError:
            return ""

    def at_stop(self, build):
        """That number, once no Issue of that number or lower is left in `build`. The stop is then over, so a later run goes on."""
        last = self.last_number()
        if not last or any(order(i["num"]) <= order(last) for i in build):
            return ""
        (self.home / "stop-after").unlink(missing_ok=True)
        return last

    def git(self, *args, check=True):
        return git(self.cwd, *args, check=check)

    def lock(self):
        """Held until the returned file closes, so one effort has one run at a time. It tries for a moment, because `status` takes it to see whether a run is active."""
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / ".gitignore").write_text("*\n", encoding="utf-8")  # the folder ignores itself
        f = open(self.home / "lock", "a+", encoding="utf-8")
        for _ in range(5):
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except OSError:
                time.sleep(0.1)
        f.close()
        raise Active("A run of this effort is already active.")

    def wait_until(self, target, why):
        self.sleep_until(target, why)
        self.woke()

    def sleep_until(self, target, why):
        self.log(f"waiting until {dt.datetime.fromtimestamp(target):%Y-%m-%d %H:%M}: {why}")
        self.last, self.reread = {}, True
        if FAST:
            advance_to(target)
            return
        flag = self.home / "waiting"  # `resume` deletes it to end the wait
        put(flag, json.dumps({"until": target, "why": why}).encode("utf-8"))
        while time.time() < target:  # wall clock, so a PC that slept catches up
            if not flag.exists():
                self.log("wait ended early by the user's `resume`")
                return
            time.sleep(min(1, max(0.1, target - time.time())))
        flag.unlink(missing_ok=True)

    def waits_for(self):
        """The wait that the run is in, or was in when it was killed: when it ends and why. None without one."""
        with suppress(FileNotFoundError):
            return json.loads((self.home / "waiting").read_text(encoding="utf-8"))

    def let_reset(self, who):
        """Wait for the reset when too little of a usage limit is left to start a turn. True when it waited."""
        if resets := tight(self.last):
            self.wait_until(max(resets) + MARGIN, f"{HANDOFF_LEFT:.0%} or less of the usage limit is left, {who}")
        return bool(resets)

    def end_job(self, who):
        """Stop every process that an Issue, a triage or an end step left running."""
        job, self.job = self.job, None
        left, still = job.end() if job else (0, 0)
        if left:
            unlock(self.cwd)
            self.log(f"{who}: stopped {left} process{'es' if left > 1 else ''} it had left running" + (f", and {still} did not end" if still else ""))

    def once(self, name, prompt, args, opened=None):
        """One headless turn. Its raw stream stays in turns/, and `opened` is told where. A session that can hand over,
        which is one with `opened`, is told when the usage limit is almost used up (see low.py)."""
        flag = self.home / "low"
        flag.unlink(missing_ok=True)
        turns = self.home / "turns"
        turns.mkdir(parents=True, exist_ok=True)
        raw = turns / f"{dt.datetime.now():%Y%m%d-%H%M%S-%f}-{name}.jsonl"
        env = {k: v for k, v in os.environ.items() if k not in OVERRIDES}
        if opened and repo_check.command():
            env["AUTOPILOT_PROOF"] = str(raw.with_suffix(".proof"))
        # No mail or other connectors unattended, and no update of the pinned CLI version.
        env.update(ENABLE_CLAUDEAI_MCP_SERVERS="false", DISABLE_AUTOUPDATER="1",
                   **{f"ANTHROPIC_DEFAULT_{family}_MODEL": model for family, model in families(read_tiers(self.cwd)).items()})
        with open(raw, "wb") as out, open(raw.with_suffix(".err"), "wb") as err:
            child = subprocess.Popen([*CLAUDE, "-p", "--output-format", "stream-json", "--verbose", "--permission-prompts", "none", *args],
                                     stdin=subprocess.PIPE, stdout=out, stderr=err, cwd=self.cwd, env=env)
            if self.job and not self.job.add(child):  # before the prompt, so nothing starts outside it
                self.log("could not track a turn's processes, so leftovers may stay")
            if opened:
                opened(str(raw))
            with suppress(OSError):  # it ended at once, which its exit shows
                child.stdin.write(prompt.encode("utf-8"))
                child.stdin.close()
            since, seen, answered, tasks, left = time.time(), open(raw, "rb"), False, [], []
            part = b""
            while child.poll() is None:
                new = seen.read()
                if new:
                    since = time.time()
                    *lines, part = (part + new).split(b"\n")
                    for line in lines:
                        try:
                            event = json.loads(line)
                        except ValueError:
                            continue
                        if event.get("type") in ("result", "assistant"):
                            answered = event["type"] == "result"
                        elif event.get("subtype") == "background_tasks_changed":
                            tasks = [t.get("description", "") for t in event.get("tasks", [])]
                        elif opened and event.get("type") == "rate_limit_event" and not flag.exists() and tight(event.get("rate_limit_info", {}).get("unifiedWindows") or {}):
                            flag.write_text("", encoding="utf-8")
                            self.log(f"{name}: {HANDOFF_LEFT:.0%} or less of the usage limit is left, asked the session to stop and hand over")
                # A server or a watcher left running keeps the CLI open for good.
                elif time.time() - since > (quiet := STALL if not answered else LATE if tasks else DONE_QUIET):
                    self.log(f"{name}: no output for {quiet // 60} minutes{' after its answer' if answered else ''}, stopped it with {len(tasks)} background tasks")
                    left = tasks
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], capture_output=True)
                    child.kill()
                    child.wait()
                    break
                time.sleep(0.05 if FAST else 5)
            seen.close()
        flag.unlink(missing_ok=True)
        turn = read_turn(raw)
        if left and turn["text"]:
            turn["text"] += ("\n\n---\n\nFrom the Autopilot: these background tasks had not ended, so they were stopped and their results are missing:\n"
                             + "\n".join(f"- {t}" for t in left))
        self.last.update(turn["windows"])
        return turn

    def talk(self, name, prompt, args, who=None, save=None, ended=None):
        """A turn that gets through. Every session goes through here, which waits out its usage limits, retries short faults and replaces it.
        `args` is called before each try, so that what a wait changed counts. Without `who` the session is kept nowhere, and each try asks the same.
        With it, `who` is the record of a lasting session (see `lasting`), `save` stores it and `ended` is told of each turn that did something."""
        def note(turn, cut):
            who["open"] = ""
            who["used"] |= turn["begun"]
            who["spent"] |= turn["compacted"]
            if turn["worked"]:
                who.update(worked=True, quiet=turn["quiet"], raw=str(turn["raw"]), said=(turn["text"] if turn["ok"] else turn["words"]) or who["said"], cut=cut)
                ended(turn)
            save()

        def opened(raw):
            who["open"] = raw
            save()
        faults = 0
        if who and who["open"]:  # the turn that a killed script left
            note(read_turn(who["open"]), GO_ON)
        while True:
            self.let_reset(name)
            text, where = self.place(name, who) if who else (prompt, ["--no-session-persistence"])
            turn = self.once(name, text, [*args(), *where], opened if who else None)
            low = turn["low"] and bool(tight(self.last))  # with no limit low there is no reset to wait for, so it is a fault
            again = "" if turn["ok"] and not turn["low"] else RESET if turn["limited"] or low else GO_ON
            if who:
                note(turn, again)
            if not again:
                return turn
            if turn["limited"]:
                self.wait_until(reset_time(turn["windows"]), f"usage limit, {name}")
            elif not low:
                faults += 1
                said = turn["text"] + turn["stderr"]
                if faults > 5:
                    raise Fault(f"{name} failed {faults} times.\n{said}\nRaw output: {turn['raw']}")
                if who and "No conversation found" in said:
                    who["spent"] = True
                elif who and "already in use" in said:
                    who["used"] = True
                self.log(f"{name}: no usable result, try {faults} of 5")
                self.wait_until(clock() + 120 * faults, "a short pause before the retry")

    def place(self, name, who):
        """Where a lasting session's next try goes, as (prompt, arguments). It is the same session within CACHED of its last output.
        After that, or once it was compacted, reading it all again costs more than a fresh one with a handoff."""
        if who["used"] and (who["spent"] or clock() - who["quiet"] >= CACHED):
            if who["worked"]:
                who["text"] = self.handoff(who)
            who["earlier"].append(who["session"])
            who.update(session=str(uuid.uuid4()), used=False, worked=False, spent=False)
            self.log(f"{name} goes on in a fresh session: {who['session']}")
        if not who["used"]:
            who["quiet"] = clock()
            return who["text"], ["--session-id", who["session"]]
        if not who["worked"]:
            text = who["text"]  # nothing was done, so the same prompt goes again and a slash command still counts
        else:
            text = f"{who['cut']}\n\nYour last instruction was:\n\n{who['task']}" if who["cut"] else who["task"]
        return text, ["--resume", who["session"]]

    def handoff(self, who):
        """The first prompt of the session that takes over: what the user and the script said so far, the last session's words and the task."""
        given = "\n\n".join(t for t in who["given"] if t not in who["task"])
        return fill("handoff.md", given=given and f"This is what the earlier session was given:\n\n{given}\n\n", said=not_the_users(who["said"]) or "It left no message.", raw=Path(who["raw"]).as_posix(),
                    reports=(self.home / "reports").as_posix(), stem=who["stem"], seen="which the earlier session did not finish" if who["cut"] else "which the earlier session has not seen", task=who["task"])

    def ask(self, name, prompt, schema, how=None):
        """A fresh, stripped session at the standard tier that can only read, unless `how` gives its arguments. Returns its answer in the schema's form."""
        def args():
            if how:
                return [*how(), "--json-schema", json.dumps(schema)]
            model, effort = read_tiers(self.cwd)["standard"]
            return ["--model", model, "--effort", effort, "--permission-mode", "dontAsk", "--safe-mode", "--strict-mcp-config", "--settings", json.dumps({"promptCacheTtl": "5m"}),
                    "--tools", "Read,Grep,Glob", "--allowedTools", "Read,Grep,Glob", "--json-schema", json.dumps(schema)]
        for _ in range(3):
            turn = self.talk(name, prompt, args)
            self.raw = turn["raw"]
            if isinstance(turn["data"], dict):
                return turn["data"]
            self.log(f"{name}: no answer in the reply")
        raise Fault(f"{name} gave no answer three times.\nRaw output: {turn['raw']}")


def lasting(stem, task):
    """The record of a session that `Run.talk` keeps going, started with `task`. `stem` begins the names of its reports. All of it can be saved as JSON.
    Beside the ID: `used` once Claude Code has the session, `worked` once it did something, `spent` once it was compacted or lost, `quiet` the time of its last output,
    `said` its last words, `cut` why its last turn broke off, `open` the raw stream of a turn that has not ended, `raw` that of the last one,
    `text` the prompt that started it or its present task, and `given` what a session that takes over must know."""
    return {"stem": stem, "session": str(uuid.uuid4()), "earlier": [], "used": False, "worked": False, "spent": False, "quiet": 0, "said": "", "cut": "", "open": "", "raw": "",
            "task": task, "text": task, "given": [task]}


def give(who, task, *more):
    """Its next task, with what else a session that takes over later must know of it."""
    who.update(task=task, text=task, cut="")
    who["given"] += more


# --- one Issue ---------------------------------------------------------------

MAX_ANSWERS = 6  # answers and faults an Issue gets before the user is asked. An end step gets as many faults before it ends the run
VERDICT = {"type": "object", "additionalProperties": False, "required": ["verdict", "message", "reason"],
           "properties": {"verdict": {"type": "string", "enum": ["passed", "answer", "user"]},
                          "message": {"type": "string"}, "reason": {"type": "string"}}}
NAMES = {"type": "array", "items": {"type": "string"}}
APPROVED = needs.shape(files=NAMES, branches=NAMES, commits=NAMES, agreements=NAMES, desktop_result=needs.TEXT, reason=needs.TEXT)

FAULTS = ("From the Autopilot's check, which reads your branch: the Issue is not finished. Put this right as the rules say. "
          "If you cannot, end your turn as they say for stopping.\n\n")
SETTLE = f"a reply that settles the point, since {MAX_ANSWERS} answers without your word did not"
REFUSE = "refuse whatever the session's last message gives no good reason for"
OPEN = f"""The Issue is still open after {MAX_ANSWERS} answers. This is what its session was to be told next:

{{message}}

Options:

- Reply with a decision or a hint on that point. The session goes on with it, for up to {MAX_ANSWERS} more answers.
- Change the Issue in the run's worktree, then reply.
- Finish the Issue by hand.

Recommended: {SETTLE}."""
LIMIT_REACHED = """The repair limit is reached, so only you can grant another fix.

Options:

- Reply "continue", which grants exactly one more fix, or name a limit of your own.
- Change or drop the requirement in the Issue, in the run's worktree, then reply.

The session's report, with what it recommends:

{report}"""
RESERVED = """The Issue waits for your reply, because only you may decide this. Its session says:

{report}"""
UNAGREED = """Only the user may change what they agreed, and no words of theirs cover this:

{changes}

Put the agreed text back. """
REMOVED = f"""This Issue removed what only you may remove:

{{removed}}

Git still has all of it. If you did this yourself, approve it.

Options:

- Approve it, or name the part that may go. The Issue goes on and may remove nothing else.
- Refuse, and it is brought back.

Recommended: {REFUSE}. That message:

{{report}}"""
RULING = "Decision of the Stand-in reviewer under the Grant. These are not the user's words.\n\n"

# --- what a question comes down to. The report opens with these, each on one line.

RISKS = ("high", "unrated", "medium", "low")  # as the report orders them. An unrated one may be a high one
ASK_LINE = re.compile(rf"^[ \t>*_`-]*(?:\d+[.)][ \t]*)?[*_`]*DECISION[*_`]*(?:[ \t]+((?i:{'|'.join(RISKS)})))?[ \t]*:[*_`]*[ \t]*(.+)$", re.M)
ASK_HEAD = re.compile(r"^[ \t>*_`-]*(?:\d+[.)][ \t]*)?[*_`]*DECISION\b[^:\n]*:")
PART = re.compile(r"^[ \t>*_`|+-]*(?:\d+[.)][ \t]*)?[*_`]*((?i:Evidence|Risk|Recommended))[*_`]*[ \t]*:[*_`]*")
OWN_LINE = re.compile(r"[ \t>*_`-]*(?:[A-Z]{4,}\b|#)")  # a line with a use of its own, such as a note or a heading
ASK_RULE = ("`DECISION <high|medium|low>: <the question> | Evidence: <what shows it, with its file or commit> | Risk: <what a wrong answer costs> | Recommended: <your pick>`. "
            "Rate `high` what Git cannot undo, what leaves the repo or what gives a wrong result, `medium` what costs a rebuild and `low` the rest. For independent judgment give the question alone, with `Recommended: withheld`.")
CLUES_RULE = "While the user's independent judgment on an Issue is open, keep its notes free of clues to it."
WAITS = "the Issue and what depends on it stay open until you answer"
WITHHELD = "withheld, because the Issue wants your own judgment"
CUT = WITHHELD + ". Any pick that its author wrote was left out"
CAP = "**Approval with a cap**"
OWN_VIEW = re.compile(r"Independent judgment:\W*yes|\(independent\)", re.I)


class Ask(NamedTuple):
    risk: str
    question: str
    evidence: str
    loss: str  # what a wrong answer costs
    pick: str  # the recommendation


def where_shown(branch):
    return f"its request under \"Set aside\", and its work on `{branch}`"


def sentences(text):
    return [one.strip(" \t>*_#-") for one in re.split(r"(?<=[.!?])\s+|\n+", text)]


def recommended_in(text):
    return next((one for one in reversed(sentences(text)) if re.search(r"\brecommend", one, re.I)), "")


def one_line_each(text):
    """The text with every decision on one line, where its author gave its parts lines of their own."""
    lines, joins = [], ""  # what may still join the decision above: "parts", or "words" too, below a part
    for line in text.splitlines():
        words = line.strip(" \t>|")
        if ASK_HEAD.match(line):
            lines.append(line.rstrip(" \t|"))
            joins = "parts" if ASK_LINE.match(line) else "words"
        elif joins and (part := PART.match(line)):
            while not lines[-1].strip():
                lines.pop()
            lines[-1] += f" | {part[1]}: {line[part.end():].strip()}"
            joins = "words"
        elif joins == "words" and words and not OWN_LINE.match(line):
            lines[-1] += " " + re.sub(r"^(?:[-*+]|\d+[.)])[ \t]+", "", words)
        else:
            lines.append(line)
            joins = joins and not words and "parts"
    return "\n".join(lines)


def read_ask(line):
    """One such line, as a match of ASK_LINE."""
    risk, rest = (line[1] or "unrated").lower(), line[2].strip()
    question, *parts = re.split(r"[ \t]*\|[ \t]*[*_]*((?i:Evidence|Risk|Recommended))[*_]*:[*_]*[ \t]*", rest.removesuffix("`") if rest.count("`") % 2 else rest)
    given = dict(zip(map(str.capitalize, parts[::2]), parts[1::2]))
    return Ask(risk, question, *(given.get(name) or "not stated" for name in ("Evidence", "Risk", "Recommended")))


def wants_own_view(text, a=None):
    """Whether an Issue still asks for the user's independent judgment, so that no one may steer it. Its record says which ones the user has given."""
    field = needs.find_field(short_review.with_kinds(text))
    wanted = [item for item in (field[2], *field[3]) if OWN_VIEW.search(item) and not item.startswith("- Dropped:")] if field else []
    return len(wanted) > len((a or {}).get("judged", []))


def redact(text, branch):
    """The text without its author's pick: no more than the question on each such line, and no sentence that recommends."""
    text = one_line_each(text)
    marked = any(read_ask(line).pick.lower().startswith("withheld") for line in ASK_LINE.finditer(text))  # then its author has told the judgment from the other decisions

    def neutral(line):
        ask = read_ask(line)
        if marked and not ask.pick.lower().startswith("withheld"):
            return line[0]
        pick = WITHHELD if ask.pick.lower().startswith("withheld") else CUT
        return f"DECISION {ask.risk}: {ask.question} | Evidence: {where_shown(branch)} | Risk: {WAITS} | Recommended: {pick}"
    bare = text if marked else "\n".join(line if ASK_LINE.match(line) else re.sub(r"(?:(?<=^)|(?<=[.!?:]\s))[^.!?:]*\brecommend(?:[^.!?]|[.!?](?!\s|$))*(?:[.!?]+|$)", "", line, flags=re.I).rstrip() for line in text.splitlines())
    return ASK_LINE.sub(neutral, bare)


def asks_in(text, branch, own_view=False, risk="unrated", question="", pick=""):
    """The decisions that a question asks for, by its lines. Where its author gave none, one made from the text."""
    if found := [read_ask(line) for line in ASK_LINE.finditer(one_line_each(text))]:
        return found
    question = question or " ".join(dict.fromkeys(one for one in sentences(text) if one.endswith("?"))) or "What do you decide?"
    return [Ask(risk, question, where_shown(branch), WAITS, CUT if own_view else pick or recommended_in(text) or "none given")]


def fill(name, **values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), (SKILL / name).read_text(encoding="utf-8")).strip()


def not_the_users(text):
    """Text from a session or a reviewer, in which no part can pass for the user's words."""
    return re.sub(r"<(/?)user_words", r"<\1not_user_words", text, flags=re.I)


def grant():
    return (SKILL / "grant.md").read_text(encoding="utf-8").strip()


def grant_version():
    return hashlib.sha256(grant().encode("utf-8")).hexdigest()


def beyond_done():
    """What counts as a flagged note, as the installed `builder-spec` lists it."""
    m = re.search(r"\*\*flagged note\*\*: [^\n(]*\(([^)]*)\)", BUILDER_SPEC.read_text(encoding="utf-8"))
    if not m:
        raise Fault(f"{BUILDER_SPEC} does not say what a flagged note is, so no session can be briefed.")
    return m[1]


def rules_from_builder_spec(section):
    """A section as the installed `builder-spec` has it now, its links made absolute."""
    m = re.search(rf"^## {section}$.*?(?=^## |\Z)", BUILDER_SPEC.read_text(encoding="utf-8"), re.M | re.S)
    if not m:
        raise Fault(f"{BUILDER_SPEC} has no section named {section}, so no session can be briefed.")
    return re.sub(r"\]\((?!\w+:|#)([^)#]+)", lambda link: f"]({Path(os.path.abspath(BUILDER_SPEC.parent / link[1])).as_posix()}", m[0]).strip()


# The Git and GitHub commands behind the Grant's kept list. `git commit` and `git merge` stay usable, because the
# Implementer rules merge the run's branch into the Issue's. In a rule, `x:*` is x with or without arguments, and a `*`
# elsewhere is any text. `git -*` refuses an option before the subcommand, a form no other rule matches: `git -C . push`.
KEPT = ["git push:*", "git -*", "gh:*", "git switch:*", "git update-ref:*", "git clean:*", "git worktree remove:*", "git branch *-C *",
        "git checkout -", "git checkout @*", "git checkout -B *", "git checkout * -B *", "git stash drop:*", "git stash clear:*"]
# A rule on `git` matches neither another shell that runs it nor its path. Such a command is refused whatever it does, since
# the session can run the same one directly. This stops a slip: a script file that pushes is seen by no rule.
for name in ("git", "gh"):
    for mark in (" ", '"', "'", "/"):  # what comes before the name, so that `high` is not `gh`
        KEPT += [f"{at}{shell} -*{mark}{name} *" for shell in ("bash", "sh", "zsh", "pwsh", "powershell") for at in ("", "/*/")]
        KEPT += [f"{first} *{mark}{name} *" for first in ("cmd", "eval", "env", "xargs")]
    KEPT += [f"{first} {name} *" for first in ("eval", "env", "xargs")]
    KEPT += [f"/*/{name} *", f"{name}.exe*", *(f"{first}*{name}.exe*" for first in ("/", '"', "'", "& ", "C:", "c:"))]
# Those that an approved removal lifts.
REMOVALS = {"file": ["git rm:*"], "branch": [f"git branch *-*{letter}*" for letter in "dDmMf"],
            "commit": ["git reset:*", "git rebase:*", "git commit --amend:*", "git commit * --amend*"]}
AGREEMENT = "agreement"  # the kind of approval that lets an Issue change what the user agreed. It lifts no rule


def deny_rules(run, a):
    """What a session may not run, checking out another branch included: there, a merge would land outside its work.
    The end review also has the branches for its fixes, whose names begin with `fixes`."""
    others = [b for b in run.git("for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines() if b != a["branch"] and not (a.get("fixes") and b.startswith(a["fixes"]))]
    rules = KEPT + [rule for b in others for rule in (f"git checkout {b}:*", f"git checkout * {b}")]
    rules += [rule for kind, lifted in REMOVALS.items() if not a["approved"][kind] for rule in lifted]
    if a["approved"]["branch"]:  # its name can hold any letter, so the rules left name the options in full and every other branch
        rules += [f"git branch {before}{name}*" for before in ("", "* ") for name in ("-m", "-M", "-f", "--m", "--f")]
        rules += [rule for b in others if b not in a["approved"]["branch"] for rule in (f"git branch * {b}", f"git branch * {b} *")]
    return [f"{tool}({command})" for tool in ("Bash", "PowerShell") for command in rules]


def refs(folder):
    """Each local branch with its commit, and with the folder those that another worktree has checked out. The latter Git keeps a session from changing, so what happens to them is someone else's."""
    now, elsewhere, tree = {}, {}, git_root(folder)
    for line in git(tree, "for-each-ref", "--format=%(objectname) %(refname:lstrip=2)%00%(worktreepath)", "refs/heads").splitlines():
        (commit, name), where = line.split("\0")[0].split(" ", 1), Path(line.split("\0")[1] or tree)
        now[name] = commit
        if where.is_dir() and not os.path.samefile(where, tree):
            elsewhere[name] = where.as_posix()
    return now, elsewhere


def watched(now, elsewhere):
    """The branches a session could change, each with its commit."""
    return {name: commit for name, commit in now.items() if name not in elsewhere}


def still_gone(a):
    """What an Issue or an end step removed and the user has not approved. An approved folder ends in `/`, and an approved commit may be a short hash."""
    whole = lambda kind, ok: kind == "commit" or ok.endswith("/")
    return [g for g in a["gone"] if not any(g["name"].startswith(ok) if whole(g["kind"], ok) else g["name"] == ok for ok in a["approved"][g["kind"]])]


def note_removed(run, state, a):
    """Note under "gone" what an Issue or an end step removed without the user's approval: tracked files, branches, and commits no longer on a branch that had them.
    An Issue is compared with the run's branch. An end step works on that branch itself, so it is compared with the commit it started from."""
    now, elsewhere = refs(run.cwd)
    own, base = a["branch"], a.get("start") or f"refs/heads/{state['branch']}"
    gone = [{"kind": "branch", "name": b, "branch": b, "more": f", which was at `{was[:10]}`"} for b, was in a["refs"].items() if b not in now]
    for b, was in a["refs"].items():
        had = [was]
        if b == own and "start" not in a:  # an Issue's branch, whose log also has what one turn made and dropped
            had += run.git("reflog", "show", "--format=%H", f"refs/heads/{own}", "--", check=False).stdout.split()
        elif now.get(b) == was or b in elsewhere:
            continue
        if b in now:
            lost = run.git("log", "--format=%H %s", *dict.fromkeys(had), "--not", f"refs/heads/{b}", "--").splitlines()
            gone += [{"kind": "commit", "name": line[:10], "branch": b, "more": f" \"{line[41:]}\", dropped from `{b}`"} for line in lost]
    # Against the commit it was cut from or last merged, so another Issue's new file is not one it removed. A move may change a fifth of the file.
    if own in now and state["branch"] in now:
        root, look = git_root(run.cwd), ("diff", "--name-only", "-z", "-M80%", "--diff-filter=D")
        files = {*git(root, *look, f"{base}...refs/heads/{own}", "--").split("\0")}
        if run.git("branch", "--show-current") == own and any(not os.path.lexists(root / p) for p in changed(root)):
            # Not committed yet. In an index of its own, a file that was moved by hand is seen as moved.
            index = run.home / "index"
            shutil.copy2(root / git(root, "rev-parse", "--git-path", "index"), index)
            env = {**os.environ, "GIT_INDEX_FILE": str(index)}
            git(root, "add", "-A", check=False, env=env)
            files |= {*git(root, *look, "--cached", git(root, "merge-base", base, f"refs/heads/{own}"), "--", env=env).split("\0")}
        gone += [{"kind": "file", "name": f, "branch": own, "more": ""} for f in sorted(files) if f]
    a["gone"] = gone
    a["gone"] = still_gone(a)
    if not a["gone"]:
        a["refs"] = watched(now, elsewhere)


def bullets(lines):
    return "\n".join(f"- {line}" for line in lines) or "none"


def as_list(gone):
    return not_the_users(bullets(f"the {g['kind']} `{g['name']}`{g['more']}" for g in gone))


def approve(run, state, a, talk):
    """Record which removals and which changes to agreements the user's reply approves for this Issue. A reviewer reads the words, and the names it returns count only when they exist."""
    actions = a.get("desktop_actions", [])
    said = run.ask(f"{a['stem']}-reply", fill("approve.md", issue=in_repo(run.cwd / a["issue"]), removed=as_list(a["gone"]),
                                            desktop=not_the_users(bullets(actions)), talk=talk), APPROVED)
    if actions:
        result = said["desktop_result"].strip()
        if result and any(result in words for words in re.findall(r"<user_words>\n(.*?)\n</user_words>", talk, re.S)):
            a["desktop_reported"] = True
    inside = os.path.relpath(run.cwd, git_root(run.cwd)).replace(os.sep, "/") + "/"
    files = [f for f in git(git_root(run.cwd), "ls-tree", "-r", "-z", "--name-only", state["branch"]).split("\0") if f]
    is_file = lambda name: name in files or len(name) > 1 and name.endswith("/") and any(f.startswith(name) for f in files)
    branches = {*refs(run.cwd)[0], *(g["name"] for g in a["gone"])}
    is_commit = lambda name: re.fullmatch(r"[0-9a-f]{7,40}", name) and not run.git("rev-parse", "-q", "--verify", f"{name}^{{commit}}", check=False).returncode
    new = {"file": [name if is_file(name) else inside + name for name in said["files"] if name and (is_file(name) or is_file(inside + name))],
           "branch": [name for name in said["branches"] if name in branches], "commit": [name[:10] for name in said["commits"] if is_commit(name)],
           AGREEMENT: [name if name in files else inside + name for name in said["agreements"] if {name, inside + name} & {*files}]}
    for kind, names in new.items():
        a["approved"][kind] += [name for name in names if name not in a["approved"][kind]]
    if any(new.values()):
        run.log(f"{a['num']}: the user approved {', '.join(('changing ' if kind == AGREEMENT else 'removing ') + f'{kind} {name}' for kind, names in new.items() for name in names)}. {said['reason']}")


def unlock(folder):
    """Remove the locks of a Git that was killed in this worktree. None works here while this process holds the run and no session is in its turn."""
    for left in Path(git(folder, "rev-parse", "--absolute-git-dir")).glob("*.lock"):
        left.unlink()


HIDDEN = "Git ignores these files, so the run's worktree would lack them. Change the ignore rule or add them with `git add -f`, then run again.\n"


def scratch_lock(effort):
    """Serialize Ship with writers acquiring their own locks inside disposable Scratch."""
    private = needs_folder(effort)
    return Run(private.parent / ".locks" / private.name, None).lock()


def open_run(effort):
    """The effort's run and its lock. The first time, cuts the run's branch into a worktree of its own."""
    root = git_root(effort)
    if not worktrees(root):
        raise Fault(f"{shown(effort)} is not in a Git repo, and a run needs branches.")
    name, folder = run_name(effort), run_folder(effort)
    branch, copy = f"autopilot/{name}/run", folder / effort.relative_to(root)
    if not has_run(copy):
        read_tiers(base_of(effort))  # faults here, before anything is cut
        if hidden := ignored(effort):
            raise Fault(HIDDEN + "\n".join(f"- {path}" for path in hidden))
    if folder not in worktrees(root) or not folder.is_dir():
        git(root, "worktree", "add", "-q", "-f", "--detach", str(folder), "HEAD")
        worktrees.cache_clear()
    run = Run(copy / "autopilot", base_of(copy))
    with scratch_lock(effort):
        held = run.lock()
    unlock(folder)
    if not run.load():
        merges = git(root, "rev-list", "--merges", "--count", f"HEAD..refs/heads/{branch}", check=False).stdout.strip()
        if merges not in ("", "0"):  # built before, in a worktree that is gone
            git(folder, "checkout", "-q", "-f", branch)
            start = git(root, "merge-base", "HEAD", f"refs/heads/{branch}")
        else:  # the first run, or one that was killed before its setup ended
            git(folder, "checkout", "-q", "-f", "-B", branch, git(root, "rev-parse", "HEAD"))
            git(folder, "clean", "-fdq")
            bring_over(effort, folder)
            start = git(folder, "rev-parse", "HEAD")
        # `base` is where the run began. `start` is the last commit that needs no end review any more. `end` is the record of the end step that is under way.
        run.save({"branch": branch, "name": name, "active": None, "aside": {}, "built": {}, "notes": [], "base": start, "start": start, "end": None, "reviews": [], "retro": None, "rundown": {}})
        run.log(f"the run has its branch {branch} in {folder.as_posix()}")
    state = run.load()
    if repo_check.command():
        state["has_repo_check"] = True
        run.save(state)
    elif state.get("has_repo_check"):
        raise Fault("Set AUTOPILOT_CHECK to the repo check used for this run before continuing.")
    # Starting the run accepts this Grant. A preview never records acceptance.
    if state.get("grant") != grant_version():
        state["grant"] = grant_version()
        run.save(state)
    if not state.get("source"):  # a new run, or one from before runs kept it
        here = git(root, "branch", "--show-current")
        state["source"] = "" if here.startswith(f"autopilot/{name}/") else here
        state["taken"] = here and git(root, "merge-base", f"refs/heads/{here}", f"refs/heads/{branch}", check=False).stdout.strip()
        run.save(state)
        run.log(f"its source branch is {state['source']}" if state["source"] else "it has no source branch, because no branch of the user's is checked out, so commits made elsewhere do not reach it")
    return run, held


# --- dependencies that may be obsolete ----------------------------------------
# The script finds them, a session that can only read judges them, and the script looks up what that one quotes.

JUDGED = {"type": "object", "additionalProperties": False, "required": ["dependencies"], "properties": {"dependencies": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["number", "cleared", "proof", "evidence", "question"],
    "properties": {"number": {"type": "integer"}, "cleared": {"type": "boolean"}, "proof": {"type": "string"}, "question": {"type": "string"}, "evidence": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["file", "quote"], "properties": {"file": {"type": "string"}, "quote": {"type": "string"}}}}}}}}}


UNJUDGED = "unjudged"  # what `seen` holds for a dependency whose session failed


class Attended(Run):
    """For what the user waits for: a session that cannot answer now ends it, and no usage limit is waited out."""
    def wait_until(self, target, why):
        raise Fault(why)

    def once(self, *args):
        turn = super().once(*args)
        if not turn["ok"]:
            raise Fault("the usage limit is reached" if turn["limited"] else " ".join((turn["text"] or turn["stderr"]).split())[:300] or "the session gave no answer")
        return turn


class Preview(Attended):
    """For `plan`, which also keeps nothing in the repo."""
    def log(self, line):
        pass


def history(issue, one, base):
    """What Git knows of a file that a dependency names and that is gone: the commit that took it away and its last text. "" when it knows nothing."""
    root = git_root(base)
    look = lambda *more: git(root, "log", "--diff-filter=D", "--no-renames", *more, check=False).stdout.strip()
    if one["num"]:
        names = look("--name-only", "--format=", "--", f":(top,literal){in_repo(issue['path'].parent)}").splitlines()
        paths = [name for name in names if (m := re.match(r"(\d+(?:_\d+)?)-.*\.md$", name.rsplit("/", 1)[-1])) and order(m[1]) == order(one["num"])]
    else:
        paths = []
        for folder in (issue["path"].parent, *up(base)):
            with suppress(ValueError):  # it is on another drive
                paths.append(Path(os.path.relpath(folder / one["path"], root)).as_posix())
    for path in paths:
        if not path.startswith("../") and (said := look("-1", "--format=%h %s", "--", f":(top,literal){path}")):
            return f"Commit {said} removed `{path}`. Its last text:\n\n{git(root, 'show', f'{said.split()[0]}^:{path}', check=False).stdout[:20000]}"
    return ""


def judge_dependencies(run, due):
    """Ask one session about these (Issue, dependency) pairs. Returns what it says of each, by the Issue's file name and the dependency's text. One is cleared only when each of its quotes stands
    where it says, one of them outside the waiting Issue."""
    told = [history(i, one, run.cwd) if (one["num"] or one["path"]) and any("missing" in why or "no Issue" in why for why in one["suspect"]) else "" for i, one in due]
    parts = [f"## {n}\n\n- The waiting Issue: `{from_here(run, i['path'])}`\n- Why it is in doubt: {'; '.join(one['suspect'])}\n- Its whole `Blocked by`: {' '.join(i['blocked'].split())}\n\n<dependency>\n{one['text']}\n</dependency>"
             + (f"\n\n<history>\n{past}\n</history>" if past else "") for n, ((i, one), past) in enumerate(zip(due, told), 1)]
    said = {one["number"]: one for one in run.ask("blockers", fill("blockers.md", dependencies="\n\n".join(parts)), JUDGED)["dependencies"]}

    def stands(source, past):
        """The cited file from the Git root, or "history", when it holds the quote."""
        if needs.file_named(source).strip("/") != "history":
            return needs.cited(run.cwd, source)
        quote = needs.words_of(source["quote"])
        return "history" if len(quote.split()) > 1 and quote in needs.words_of(past) else ""
    found = {}
    for n, ((i, one), past) in enumerate(zip(due, told), 1):
        verdict = said.get(n) or {"cleared": False, "proof": "", "evidence": [], "question": ""}
        sources = [stands(source, past) for source in verdict["evidence"]]
        proven = verdict["cleared"] and verdict["proof"].strip() and all(sources) and not one["names"] and {*sources} - {in_repo(i["path"].resolve())}
        question = f"It depends on \"{' '.join(one['text'].split())}\". " + (not_the_users(verdict["question"]).strip() or "Has that been met, or does it no longer apply?" + (" A session thought so, but what it cited does not prove it." if verdict["cleared"] else ""))
        if one["names"]:
            question += f" As long as {', '.join(one['names'])} is still open, the script keeps it whole."
        found[i["path"].stem, one["text"]] = {"num": i["num"], "title": i["title"], "cleared": bool(proven), "proof": " ".join(not_the_users(verdict["proof"]).split()), "question": "" if proven else question,
                                              "evidence": [f"`{at}`: \"{' '.join(not_the_users(source['quote']).split())}\"" for at, source in zip(sources, verdict["evidence"])] if proven else []}
    return found


def cleared_text(one):
    """What was cleared, for the user."""
    return f"{one['num']} {one['title']} no longer waits on \"{' '.join(one['text'].split())}\". {one['proof']}\n" + textwrap.indent(bullets(one["evidence"]), "  ")


def take_out(run, state, issue, text, one):
    """Take a proven dependency out of its Issue on the run's branch, in a commit of its own. False when the Issue would not keep every other one as it was."""
    raw = issue["path"].read_bytes().decode("utf-8")
    whole, issues, base = raw.replace("\r\n", "\n"), read_issues(run.home.parent), base_of(run.home.parent)
    now = next(i for i in issues if i["path"] == issue["path"])
    found = dependencies(now, issues, base)
    if not any(d["text"] == text for d in found):
        return True  # the user took it out meanwhile
    field, left = now["blocked"], found
    while that := next((d for d in left if d["text"] == text), None):  # it may be named twice
        field = without(field, left, that)
        left = dependencies({**now, "blocked": field}, issues, base)
    bare = lambda all_of: [{k: d[k] for k in ("text", "num", "path", "words", "met", "suspect")} for d in all_of]
    if bare(left) != bare(d for d in found if d["text"] != text):
        return False
    start, end = blocked_span(whole)
    at = [n for n in range(len(raw)) if raw[n:n + 2] != "\r\n"]  # where each character of `whole` stands in the file, whose lines may end either way
    first, last = at[start], at[end - 1] + 1
    if "\r\n" in raw[first:last]:
        field = field.replace("\n", "\r\n")
    record = {"stem": issue["path"].stem, "text": text, "commit": "", **one}
    state["cleared"] = [*state.get("cleared", []), record]
    run.save(state)  # first, so that a restart between the edit and the commit still reports it
    put(issue["path"], (raw[:first] + field + raw[last:]).encode("utf-8"))
    commit(git_root(run.cwd), [in_repo(issue["path"])], f"Autopilot: clear a dependency of {one['num']} {one['title']}\n\n{cleared_text(record)}", "--no-verify")
    record["commit"] = run.git("rev-parse", "--short", "HEAD")
    state["rundown"] = {}  # it shows what an Issue waits on
    run.save(state)
    run.log(f"{one['num']} no longer waits on {text}. {one['proof']}")
    return True


def record_question(state, record, text, asks=()):
    """Save the ask and its time together. Rechecking an unchanged question keeps its deadline. `asks` holds each decision in it."""
    record["asks"] = [*asks]
    if record.get("question") != text:
        record["question"] = text
        state["last_ask"] = clock()


def clear_blockers(run, state, again=False):
    """Have the suspect dependencies judged that were not yet, and take out the proven ones. With `again` also those that were kept, when something has changed since.
    True when a session was asked: that takes time, in which the user and the source go on, so the choice starts over."""
    root = git_root(run.cwd)
    build, aside = survey(run.home.parent, read_tiers(run.cwd))
    suspects = [(i, one) for i in build + aside for one in i["suspects"]]
    if suspects:
        seen = hashlib.sha256(json.dumps([statuses(read_issues(run.home.parent)), state["taken"], run.git("log", "-1", "--format=%H", "--fixed-strings", f"--grep={USERS}")]).encode()).hexdigest()
    before, doubts = state.get("doubts", {}), {}
    state["cleared"] = state.get("cleared", [])
    for i, one in suspects:
        key = i["path"].stem, one["text"]
        if kept := before.get(key[0], {}).get(key[1]):
            doubts.setdefault(key[0], {})[key[1]] = kept
        elif was := next((c for c in state["cleared"] if (c["stem"], c["text"]) == key), None):
            state["cleared"].remove(was)
            if was["commit"]:  # else a killed run never took it out, and it is judged again
                doubt = doubts.setdefault(key[0], {}).setdefault(key[1], {"seen": ""})
                record_question(state, doubt, f"The run took \"{' '.join(one['text'].split())}\" out, and it stands there again, so it is kept. The proof then was: {was['proof']} Does it still hold the Issue back?")
    state["doubts"] = doubts
    run.save(state)
    due = {}
    for i, one in suspects:
        kept, key = doubts.get(i["path"].stem, {}).get(one["text"]), (i["path"].stem, one["text"])
        if not kept or key not in run.unjudged and (kept["seen"] == UNJUDGED or again and kept["seen"] not in ("", seen)):
            due[key] = i, one
    if not due:
        return False
    try:
        judged = judge_dependencies(run, [*due.values()])
    except Fault as fault:  # which holds up no other Issue. The next `run` asks again
        run.log(f"no session could judge what may be obsolete, so it stands. {fault}")
        run.unjudged |= {*due}
        judged, seen = {key: {"cleared": False, "question": f"It depends on \"{' '.join(one['text'].split())}\", and no session could look into it. Has that been met, or does it no longer apply?"} for key, (_, one) in due.items()}, UNJUDGED
    commit(root, changed(root), USERS)
    for key, (i, one) in due.items():
        said = judged[key]
        kept = state.setdefault("doubts", {}).setdefault(i["path"].stem, {})
        if said["cleared"] and take_out(run, state, i, one["text"], said):
            kept.pop(one["text"], None)
        else:
            doubt = kept.setdefault(one["text"], {})
            doubt["seen"] = seen
            record_question(state, doubt, said["question"] or f"\"{one['text']}\" is met: {said['proof']} The script cannot take it out without a change to the others. Can you?")
            run.log(f"{i['num']} goes on waiting on {one['text']}, because nothing proves that it may stop")
    state["doubts"] = {stem: kept for stem, kept in state["doubts"].items() if kept}
    run.save(state)
    return True


# --- the source branch --------------------------------------------------------
# The branch that the run was cut from, where others go on working. Only its commits count: what a checkout of it holds uncommitted is neither read nor changed.

def source_of(effort, state):
    """The source branch and the commit it is at, or two empty strings. A branch that is gone, as after a merge that deleted it, gives way to the one in the user's
    checkout, if that holds the last commit that the run took in."""
    root, name = git_root(effort), state.get("source")
    at = lambda branch: branch and git(root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}^{{commit}}", check=False).stdout.strip()
    tip = at(name)  # asked once, because each Git call takes a while to start on Windows
    if name and not tip:
        name = git(worktrees(root)[0], "branch", "--show-current", check=False).stdout.strip()
        if name.startswith(f"autopilot/{state['name']}/") or not state.get("taken") or not has(root, state["taken"], f"refs/heads/{name}"):
            return "", ""
        tip = at(name)
    return (name, tip) if name and tip else ("", "")


def has(folder, commit, rev):
    """Whether `rev` holds the commit."""
    return not git(folder, "merge-base", "--is-ancestor", commit, rev, check=False).returncode


def head_at(root, commit, path):
    """The part of a file at a commit that holds its fields, or "" when it is not there. The path starts from the Git root."""
    there = git(root, "show", f"{commit}:{path}", check=False)
    return "" if there.returncode else head_of(there.stdout)


def status_at(root, commit, path):
    return status_of(head_at(root, commit, path))


def issue_paths(effort, commit):
    """The effort's Issues at a commit, each from the Git root."""
    names = git(git_root(effort), "ls-tree", "--name-only", "-z", commit, "--", in_repo(effort / "issues") + "/", check=False).stdout.split("\0")
    return [name for name in names if re.fullmatch(r"\d+(?:_\d+)?-.*\.md", name.rsplit("/", 1)[-1])]


def own_specs(effort, base):
    """The specs whose Effort line named this effort where the run began, each from the Git root, of those that its Issues link. Without one, those that named no effort.
    Ship removes that line, so the run's copy of a spec that another effort shipped no longer has it."""
    path = effort.relative_to(base_of(effort)).as_posix()
    heads = {spec: head_at(git_root(effort), base, spec) for spec in map(in_repo, effort_specs(effort))}
    named = {spec: field(head, "Effort").strip("`/ ") for spec, head in heads.items() if head}
    return [spec for spec, of in named.items() if of == path] or [spec for spec, of in named.items() if not of]


@lru_cache(maxsize=None)
def deletions(root, base, tip, folder):
    """The commits between two others that deleted files of this folder. Both are commit ids, never branches, so the answer cannot change. A failure raises, so it is not kept."""
    return git(root, "log", "--diff-filter=D", "--format=%h %s", f"{base}..{tip}", "--", folder).splitlines()


def shipment(effort, state):
    """What proves that the effort shipped on the source branch, or "". No Issue is open there, and either a spec of the effort has turned to shipped since the run
    began, or a commit of the `ship` skill deleted the Issues. An effort may link a spec that shipped long ago, and a folder that is only gone proves nothing."""
    source, tip = source_of(effort, state)
    if not tip:
        return ""
    root, base = git_root(effort), state["base"]
    now = {spec: status_at(root, tip, spec) for spec in own_specs(effort, base)}
    if not all(status.startswith(("shipped", "superseded")) for status in now.values()):
        return ""
    proof = [f"its spec `{spec}` is shipped there" for spec, status in now.items() if status.startswith("shipped") and not status_at(root, base, spec).startswith("shipped")]
    deleted = []
    with suppress(Fault):
        deleted = deletions(root, base, tip, in_repo(effort / "issues"))
    proof += [f"commit {line.split(' ', 1)[0]} there, \"{line.split(' ', 1)[1]}\", took its Issues away" for line in deleted if line.split(" ", 1)[1].startswith("ship: ")]
    if not proof or any(status_at(root, tip, path) not in (*DONE, "wontfix") for path in issue_paths(effort, tip)):
        return ""
    return f"The effort has shipped on `{source}`, so nothing more is built: {proof[0]}."


def closed_there(effort, state, tip, path, closed=DONE):
    """Whether the source has closed this Issue since the run last took it in. A closure from before that says nothing of an Issue that the run has opened again."""
    root = git_root(effort)
    fork = git(root, "merge-base", tip, f"refs/heads/{state['branch']}", check=False).stdout.strip()
    return status_at(root, tip, path) in closed and not (fork and status_at(root, fork, path) in closed)


def source_news(effort, state):
    """What the source branch holds that the run has yet to take in, for `plan` and `status`. Returns it, and whether the effort has shipped. Changes nothing."""
    (source, tip), root = source_of(effort, state), git_root(effort)
    if how := shipment(effort, state):
        return how, True
    if not state.get("source") and (here := git(worktrees(root)[0], "branch", "--show-current", check=False).stdout.strip()):
        return f"It has no source branch on record. `run` takes the one that is checked out in the user's checkout, now `{here}`, and merges its commits.", False
    count = int(tip and git(root, "rev-list", "--count", f"refs/heads/{state['branch']}..{tip}", check=False).stdout or 0)
    if not count:
        return "", False
    there = [f"{i['num']} {i['title']}" for i in read_issues(effort) if not i["done"] and closed_there(effort, state, tip, in_repo(i["path"]))]
    return (f"Its source branch `{source}` has {count} new commit{'s' if count > 1 else ''}, which the run takes in before it picks an Issue, so this list may change."
            + (f"\nClosed there already: {', '.join(there)}" if there else "")), False


def stop_if_shipped(run):
    state = run.load()
    if how := shipment(run.home.parent, state):
        state.update(finished=True, paused="", request=None)
        run.save(state)
        run.log(how)
        raise SourceStop(0, how)


def look_after_wait(run):
    """A source change waits until the Issue that is being built is finished. Otherwise a shipment ends the run here, and the next choice takes in the rest."""
    state = run.load()
    if not state["active"]:
        return stop_if_shipped(run)
    news, _ = source_news(run.home.parent, state)
    if news:
        run.log(f"{state['active']['num']} is finished first. {news}")


def pause(run, state, why, short=""):
    """Pause the choice of the next Issue. The log gets `short`, where there is one."""
    state.update(paused=why, taking="", finished=False)
    run.save(state)
    run.log(f"the choice of the next Issue is paused. {short or why}")
    raise SourceStop(3, why)


def keep_built(run, state):
    """Settle the conflicts in files that the run copied uncommitted at its start, built on, and that the source has since committed as they were copied: the run's version holds both.
    That is so only while the source has taken in nothing of the run, and had no change to the file before. Returns the other conflicts: the mode and blob of each stage, by path."""
    root, sides, left = git_root(run.cwd), {}, {}
    at = lambda rev, path: git(root, "rev-parse", "-q", "--verify", f"{rev}:{path}", check=False).stdout.strip()
    apart, fork = not has(root, state["base"], "MERGE_HEAD"), git(root, "merge-base", "HEAD", "MERGE_HEAD", check=False).stdout.strip()
    for entry in filter(None, git(root, "ls-files", "-u", "-z").split("\0")):
        (mode, blob, stage), path = entry.split("\t", 1)[0].split(), entry.split("\t", 1)[1]
        sides.setdefault(path, {})[stage] = mode, blob
    for path, side in sides.items():
        if apart and {"2", "3"} <= {*side} and side["3"][1] == at(state["base"], path) and at(fork, path) == at(f"{state['base']}^", path):
            by_path(root, [path], "checkout", "--ours")
            by_path(root, [path], "add")
        else:
            left[path] = side
    return left


# A conflict that is left goes to a session that can only read, once the merge is undone. Its answer counts for a place only when the script finds both sides in it. Else the user gets
# a request with an ID of its own, which stands until its conflict is settled: the same conflict is never judged again without the user's words.

TEXT, STAGES = {"type": "string"}, {"before": "1", "run": "2", "source": "3"}
SETTLED = {"type": "object", "additionalProperties": False, "required": ["conflicts"], "properties": {"conflicts": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["number", "settled", "take", "text", "proof", "words", "question"],
    "properties": {"number": {"type": "integer"}, "settled": {"type": "boolean"}, "take": {"type": "string", "enum": ["run", "source", "text", ""]}, "text": TEXT, "proof": TEXT, "words": TEXT, "question": TEXT}}}}}
MARK = 97  # characters in a conflict mark
LONG = 8000  # characters of a side that a session gets to see


def conflict_parts(root, side):
    """A conflicting file as a list: the bytes that need no decision, and between them each place that does, as {"before", "run", "source"}. None when only a whole side can be taken:
    one deleted it, it is no plain text, its mode changed, or it holds what looks like a conflict mark."""
    if {*side} - {"1"} != {"2", "3"} or len({mode for mode, _ in side.values()}) > 1 or not side["2"][0].startswith("100"):
        return None
    bare = set()  # those whose last line has no line end, which Git gives it in a conflict
    with tempfile.TemporaryDirectory(prefix="autopilot-merge-") as folder:
        for name, stage in STAGES.items():
            data = subprocess.run(["git", "-C", str(root), "cat-file", "blob", side[stage][1]], capture_output=True, check=True).stdout if stage in side else b""
            if b"\0" in data or "\ufffd" in data.decode("utf-8", "replace") or any(c * MARK in data for c in (b"<", b"|", b"=", b">")) or re.search(rb"(?ms)^<{7,}[ \r\n].*^>{7,}[ \r\n]", data):  # Git leaves its marks in a side when both renamed the file
                return None
            Path(folder, name).write_bytes(data)
            bare |= {name} if data and not data.endswith(b"\n") else set()
        done = subprocess.run(["git", "merge-file", "-p", "--zdiff3", f"--marker-size={MARK}", "run", "before", "source"], cwd=folder, capture_output=True)
    if not 0 < done.returncode < 128:  # Git fails, or sees no conflict here, as where the repo names a merge driver of its own
        return None
    parts, at = [b""], ""
    for line in re.findall(rb"[^\n]*\n|[^\n]+", done.stdout):
        mark = next((c for c in "<|=>" if line.startswith(c.encode() * MARK)), "")
        if mark:
            at = {"<": "run", "|": "before", "=": "source", ">": ""}[mark]
            parts.append(b"" if mark == ">" else {"run": "", "before": "", "source": ""}) if mark in "<>" else None
        elif at:
            parts[-1][at] += line.decode("utf-8")
        else:
            parts[-1] += line
    if not parts[-1]:  # the file ends with a conflict
        parts[-2].update({name: re.sub(r"\r?\n\Z", "", parts[-2][name]) for name in bare})
    return parts


def places(root, tip, sides):
    """Each place of the conflicting files: its `path`, the texts `before`, `run` and `source`, and `whole` when just one side can be taken. `parts` is its file's, `at` its place there. `result` is None, as nothing
    settles it yet, or tells what does: the side it takes or its new text."""
    found = []
    for path, side in sides.items():
        parts = conflict_parts(root, side)
        if parts:
            found += [{"path": path, "parts": parts, "at": n, "result": None, "whole": any(len(text) > LONG or not_the_users(text) != text for text in part.values()), **part} for n, part in enumerate(parts) if isinstance(part, dict)]
            continue
        fork, was = git(root, "merge-base", "HEAD", tip, check=False).stdout.strip(), side.get("1", ("", ""))[1]
        whole = {"path": path, "parts": None, "at": 0, "result": None, "whole": True, "by_hand": any(mode == "160000" for mode, _ in side.values()), "before": "The file is there.\n" if was else "The file is not there.\n"}
        if not {"2", "3"} & {*side}:  # each side renamed it, and its new names are places of their own
            whole.update(result="run", proof=f"`{path}`: neither side has it under this name any more.")
            whole["public"] = whole["proof"]
        for name, rev in (("run", "HEAD"), ("source", tip)):
            if STAGES[name] not in side:
                whole[name] = "The file is not there.\n"
            else:
                whole["by_hand"] |= bool(git(root, "cat-file", "-e", f"{rev}:{path}", check=False).returncode)  # Git gave it a name of its own, as where the other side has a folder of that name
                patch = git(root, "diff", "--no-renames", fork, rev, "--", f":(top,literal){path}", check=False).stdout
                whole[name] = "It has the file, changed as follows.\n" + patch if patch else "It has the file.\n"
        found.append(whole)
    return found


def keeps_both(one, text):
    """Whether this text is what both sides made of a place: every addition of each, all that neither took out, and nothing else. What both took out or replaced, what both added at one point
    within a line and what one added inside a part that the other took out may be two answers to one question, so they prove nothing. Whether the two work together is for the session to say."""
    before, *sides, now = (re.findall(r"\r?\n|[ \t]+|\w+|.", part + "\n" * (bool(part) and not part.endswith("\n"))) for part in (one["before"], one["run"], one["source"], text))
    if max(map(len, (before, *sides, now))) > 5000:  # which would take minutes to compare
        return False
    kept, new, gone, added = [], Counter(), [], []
    for side in sides:
        words, lost, points = [], set(), set()  # each word of the side with its place before, None for a new one
        for what, a, b, c, d in difflib.SequenceMatcher(None, before, side, autojunk=False).get_opcodes():
            if what == "equal":
                words += zip(range(a, b), side[c:d])
            else:
                lost |= {*range(a, b)}
                points |= {a} if a == b else set()
                words += [(None, word) for word in side[c:d]]
                new.update(side[c:d])
                line = []
                for word in [*side[c:d], "\n"]:  # an addition stays whole, line by line
                    if not word.endswith("\n"):
                        line.append(word)
                    elif has_words(now, line):
                        line = []
                    else:
                        return False
        kept.append(words)
        gone.append(lost)
        added.append(points)
    within = any(at and not before[at - 1].endswith("\n") for at in added[0] & added[1])
    if gone[0] & gone[1] or within or any({at - 1, at} <= lost for points, lost in zip(added, reversed(gone)) for at in points):
        return False
    for words, lost in zip(kept, reversed(gone)):
        left = iter(now)
        if not all(word in left for at, word in words if at not in lost):
            return False
    return not Counter(now) - new - Counter(word for at, word in enumerate(before) if at not in gone[0] | gone[1])


def has_words(words, part):
    return any(words[n:n + len(part)] == part for n in range(len(words) - len(part) + 1))


def settled_text(one, verdict):
    """What a session puts in a place, as the side it takes or as text, or None when it gives nothing that fits there."""
    if one.get("by_hand"):
        return None
    if verdict["take"] in ("run", "source"):
        return verdict["take"] if one["whole"] else one[verdict["take"]]
    if one["whole"] or verdict["take"] != "text":
        return None
    text, sides = verdict["text"].replace("\r\n", "\n"), one["run"] + one["source"]
    if text and not text.endswith("\n") and sides.endswith("\n"):
        text += "\n"
    return text.replace("\n", "\r\n") if 0 < sides.count("\n") == sides.count("\r\n") else text


def judge_places(run, source, tip, found, ident, talks):
    """Ask one session about these places. `talks` holds what the user was asked about this conflict and answered, and `ident` is the request that the last of those answers. A place that is settled gets its
    `result` with `proof`, which tells how, and `public`, the same without the user's words, for Git. Any other gets the `question` that the user must decide."""
    root = git_root(run.cwd)
    fork = git(root, "merge-base", "HEAD", tip, check=False).stdout.strip()
    cut = lambda text: not_the_users(text[:LONG]) + ("\n(cut off here)\n" if len(text) > LONG else "")
    parts = []
    for n, one in enumerate(found, 1):
        commits = "\n".join(f"{name}: {line}" for name, rev in (("run", "HEAD"), ("source", tip)) for line in git(root, "log", "-10", "--format=%h %s", f"{fork}..{rev}", "--", f":(top,literal){one['path']}", check=False).stdout.splitlines())
        parts.append(f"## {n}: `{one['path']}`" + ("\n\nOne side only: this place takes `run` or `source`." if one["whole"] else "") + "".join(f"\n\n<{name}>\n{cut(one[name])}</{name}>" for name in STAGES) + f"\n\n<commits>\n{not_the_users(commits)}\n</commits>")
    said = {one["number"]: one for one in run.ask("conflicts", fill("conflicts.md", source=source, talk="\n\n".join(f"<question>\n{not_the_users(talk['question'])}\n</question>\n\n" + "\n".join(f"<user_words>\n{words}\n</user_words>" for words in talk["words"]) for talk in talks), conflicts="\n\n".join(parts)), SETTLED)["conflicts"]}
    user = needs.flat(" ".join(talks[-1]["words"])) if talks else ""  # an earlier answer settled what it could
    for n, one in enumerate(found, 1):
        verdict = said.get(n) or {"settled": False, "proof": "", "words": "", "question": ""}
        text = settled_text(one, verdict) if verdict["settled"] and verdict["proof"].strip() else None
        quote = needs.flat(verdict["words"])
        by_user = bool(quote) and bool(re.search(rf"(?<!\w){re.escape(quote)}(?!\w)", user))  # whole words
        if text is not None and (by_user or not one["whole"] and keeps_both(one, text)):
            proof = f"`{one['path']}`: {' '.join(not_the_users(verdict['proof']).split())}"
            one.update(result=text, proof=proof, public=f"`{one['path']}`: as the user decided in request `{ident}`" if by_user else proof)
        else:
            one["question"] = not_the_users(verdict["question"]).strip()


DECIDE = "Which side counts here?"


def ask_user(run, state, source, tip, key, found, talks):
    """Pause with a request of its own for what nothing settles: both changes and the decision needed."""
    root, ident, effort = git_root(run.cwd), uuid.uuid4().hex[:8], run.home.parent
    still_open = [one for one in found if one["result"] is None]
    short = lambda text: textwrap.indent("\n".join(text.splitlines()[:40]) + ("\n(and more)" if len(text.splitlines()) > 40 else "") if text.strip() else "(nothing)", "    ")
    limit = lambda one: "" if not one["whole"] else "\n\nThis is a submodule or a clash of names, so only a merge by hand settles it." if one.get("by_hand") else "\n\nAn answer here can only take one side as it is. For anything else, settle it by hand."
    shows = "\n\n".join(f"### {n}. `{one['path']}`\n\nBefore:\n\n{short(one['before'])}\n\nThe run's branch now:\n\n{short(one['run'])}\n\n`{source}` now:\n\n{short(one['source'])}\n\n**To decide:** {one.get('question') or DECIDE}{limit(one)}"
                         for n, one in enumerate(still_open, 1))
    text = (f"The new commits on `{source}` conflict with the run's branch, so none of them is taken in and no further Issue starts until you decide.\n\nRequest `{ident}`:\n\n{shows}\n\n"
            f"To answer: `reply {effort.relative_to(base_of(effort)).as_posix()} run {ident} -`, with your words on standard input. "
            f"Or settle it by hand: merge `{source}` in `{root.as_posix()}`, where `{state['branch']}` is checked out, commit the merge there, then run again.")
    state["request"] = {"id": ident, "key": key, "tip": tip, "text": text, "talks": talks,
                        "settled": [{name: one[name] for name in ("result", "proof", "public")} if one["result"] is not None else None for one in found]}  # by place, so that a later answer is about the rest
    hold(run, state)


def hold(run, state):
    """Pause for the request that is outstanding."""
    pause(run, state, state["request"]["text"], f"Request {state['request']['id']} waits for the user, because the source conflicts with the run's branch")


def settle_conflict(run, state, source, tip, key, sides, answers):
    """Have a conflict judged that is new or that the user has answered. Pauses when the user must decide. Else `run.settled` holds what the next merge puts in each place."""
    request, talks, found = state.get("request"), [], places(git_root(run.cwd), tip, sides)
    same = hashlib.sha256(json.dumps([[one[name] for name in ("path", "whole", *STAGES)] for one in found]).encode()).hexdigest()  # what the user is asked. The rest of a file may change meanwhile
    if request and request["key"] == same:
        if not answers:
            request["tip"] = tip
            hold(run, state)
        talks = [*request["talks"], {"question": request["text"], "words": [path.read_bytes().decode("utf-8") for path in answers]}]
    elif request:
        run.log(f"request {request['id']} no longer fits, because another conflict stands there now" + (", so its answer settles nothing" if answers else ""))
        state.update(request=None, paused=f"The new commits on `{source}` conflict with the run's branch, and what to do about it is not settled yet.")
        run.save(state)  # first, so that no reply to the old request is taken while a session looks into the new conflict
    for one, settled in zip(found, request["settled"] if talks else []):
        one.update(settled or {})
    try:
        judge_places(run, source, tip, [one for one in found if one["result"] is None], request["id"] if talks else "", talks)
    except Fault as fault:
        if talks:  # the answer is kept, and the next `run` takes it up
            raise
        run.log(f"no session could look into the conflict with {source}, so the user decides. {fault}")
    if talks and replies(run.home.parent, {"ask": request["id"]}) != answers:
        return  # another answer came in meanwhile, and the choice that starts over reads both
    if any(one["result"] is None for one in found):
        ask_user(run, state, source, tip, same, found, talks)
    run.settled = {"key": key, "answers": answers if talks else [], "places": found}


def put_settled(root, tip, sides, found):
    """Write what settles each conflict into the half-made merge. The files come first and the index last, in one step, so that a kill in between leaves the merge unfinished."""
    for path, side in sides.items():
        here = [one for one in found if one["path"] == path]
        if here[0]["parts"]:
            parts = [*here[0]["parts"]]
            for one in here:
                parts[one["at"]] = (one[one["result"]] if one["whole"] else one["result"]).encode("utf-8")
            (root / path).write_bytes(b"".join(parts))
        elif STAGES[here[0]["result"]] in side:
            git(root, "restore", f"--source={'HEAD' if here[0]['result'] == 'run' else tip}", "--worktree", "--", f":(top,literal){path}")  # as the side has it, since Git may have put its marks into the text it merged
        else:
            (root / path).unlink(missing_ok=True)
    by_path(root, [*sides], "add", "-A", "-f")


def commit_merge(root, source, how):
    """Commit the merge of the source that is under way. `how` tells what settled its conflicts, if a session or the user did."""
    said = ["-m", f"Autopilot: take in the source branch {source}", "-m", "Settled conflicts:\n\n" + bullets(one["public"] for one in how)] if how else ["--no-edit"]
    return git(root, "commit", "-q", *said, check=False)


def note_settled(state):
    """Keep for the report how a merge that is now committed was settled, which ends the request for it."""
    state["conflicts"] = [*state.get("conflicts", []), *(one["proof"] for one in state["settling"])]
    state.update(request=None, settling=[])


def take_in(run, state):
    """Merge what the source branch has gained into the run's branch, which is checked out. Raises SourceStop when the effort has shipped there or the merge needs the user.
    True when a session was asked: that takes time, in which the user and the source go on, so the choice starts over, and the merge with it."""
    root, effort, known = git_root(run.cwd), run.home.parent, state["source"]
    if not known:
        return
    source, tip = source_of(effort, state)
    request = state.get("request")
    if not tip:
        pause(run, state, f"The run's source branch `{known}` is gone, so the run cannot tell what has changed or shipped there. Put it back at the commit that its work is in now, with `git branch {known} <commit>`, then run again.")
    if source != known:
        run.log(f"the source branch {known} is gone, and {source} in the user's checkout has what the run took from it, so {source} takes its place")
        state["source"] = source
        run.save(state)
    stop_if_shipped(run)
    latest, answers = tip, replies(effort, {"ask": request["id"]}) if request else []
    if answers and has(root, request["tip"], tip):
        tip = request["tip"]  # the answer is about the source as it was then. What came after it is taken in below
    if not has(root, tip, "HEAD"):
        fork = git(root, "merge-base", "HEAD", tip, check=False).stdout.strip()
        if fork and issue_paths(effort, fork) and not issue_paths(effort, tip):
            pause(run, state, f"The effort's Issues are gone from `{source}`, with no proof that the effort shipped, so the run kept its own copy and took in nothing.\n\nOptions:\n\n"
                 f"- To go on, bring the folder back on `{source}`, then run again.\n- If the work is over, leave the run as it is. Its branch keeps what was built.")
        rundown = effort / "rundown.md"
        if git(root, "diff", "--name-only", f"HEAD...{tip}", "--", in_repo(rundown), check=False).stdout:
            clear_rundown(run, state)  # Git would refuse to write over the generated one
        before = statuses(read_issues(effort))
        state["taking"] = tip  # saved first, so that a restart knows a half-made merge for its own
        run.save(state)
        merge = git(root, "merge", "-q", "--no-ff", "--no-edit", "-m", f"Autopilot: take in the source branch {source}", tip, check=False)  # never a fast-forward, which would hide what the run merged itself
        conflicts = merge.returncode and git(root, "ls-files", "-u")  # without one, a hook or Git itself refused
        left = keep_built(run, state) if conflicts else {}
        key, how = hashlib.sha256(json.dumps(left, sort_keys=True).encode()).hexdigest(), []
        if left and run.settled and (run.settled["key"], run.settled["answers"]) == (key, answers):
            how = state["settling"] = [{name: one[name] for name in ("public", "proof")} for one in run.settled["places"]]
            run.save(state)  # first, so that a restart can still say how
            put_settled(root, tip, left, run.settled["places"])
            left, run.settled = {}, None
        if conflicts and not left:
            merge = commit_merge(root, source, how)
        if merge.returncode:
            git(root, "merge", "--abort", check=False)
            state.update(taking="", settling=[])
            run.save(state)
            if left:
                settle_conflict(run, state, source, tip, key, left, answers)
                return True
            raise Fault(f"`{source}` did not merge into {state['branch']}:\n{(merge.stderr + merge.stdout).strip()}")
        if how:
            note_settled(state)
        if statuses(read_issues(effort)).keys() - before:
            state["rundown_due"] = True
        run.log(f"took in {source} at {tip[:10]}" + (f" and settled what conflicted. {' '.join(one['proof'] for one in how)}" if how else ""))
    if answers and state.get("request"):
        run.log(f"{source} no longer conflicts, so the answer to request {request['id']} was not needed")
    if state.get("taking") or state.get("paused") or state.get("request") or state["taken"] != tip:
        state.update(taking="", paused="", request=None, taken=tip)
        run.save(state)
    return take_in(run, state) if tip != latest else False


def end_half_merge(run, state):
    """Undo or complete a merge of the source that a killed script left. One with conflicts may hold the user's work by now, so it is theirs to finish."""
    root = git_root(run.cwd)
    begun = git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).stdout.strip()
    if not begun and state.get("taking") and not has(root, state["taking"], "HEAD"):
        git(root, "reset", "-q", "--merge", check=False)  # as `merge --abort` does, which knows no merge that died in a hook
        state["settling"] = []
    elif not begun and state.get("taking") and state.get("settling"):  # it was killed right after the commit, or the user has made the merge by hand since
        made = git(root, "log", "--first-parent", "--merges", "-5", "--format=%B")
        if all(one["public"] in made for one in state["settling"]):
            note_settled(state)
        state["settling"] = []
        run.save(state)
    if begun and begun == state.get("taking") and not git(root, "ls-files", "-u"):
        done = commit_merge(root, state["source"], state.get("settling"))  # nothing in it is left to settle
        if done.returncode:
            raise Fault(f"The merge of `{state['source']}` in {root.as_posix()} could not be committed:\n{(done.stderr + done.stdout).strip()}")
        if state.get("settling"):
            note_settled(state)
            run.save(state)
    elif begun:
        state["settling"] = []  # the user says now how it ends
        pause(run, state, f"A merge is not finished in `{root.as_posix()}`. Finish it and commit it there, or undo it with `git merge --abort`, then run again.")


def source_merges(run, state, since):
    """The merges since a commit that brought in others' work, and not an Issue's or a fix's branch of this run."""
    lines = git(run.cwd, "log", "--merges", "--first-parent", "--format=%h %s", f"{since}..refs/heads/{state['branch']}", check=False).stdout.splitlines()
    return [line.split(" ", 1)[0] for line in lines if f"'autopilot/{state['name']}/" not in line]


def closed_on_source(run, state, issues):
    """The Issues whose latest closure came in with a merge of the source. Git tells them, also when the user made that merge by hand."""
    root, brought = git_root(run.cwd), source_merges(run, state, state["base"])
    found = []
    for i in issues if brought else []:
        path = in_repo(i["path"])
        changes = git(root, "log", "--first-parent", "--format=%h", f"{state['base']}..refs/heads/{state['branch']}", "--", path, check=False).stdout.split() if i["done"] and not i["decision"] else []
        if next((c for c in changes if status_at(root, c, path) in DONE and status_at(root, f"{c}^1", path) not in DONE), None) in brought:
            found.append(i)
    return found


def stop_closed(run, state):
    """Leave an Issue that the last run was killed in when the source has closed it meanwhile. No session of it runs now, and its work so far stays on its branch."""
    a, (source, tip) = state["active"], source_of(run.home.parent, state)
    if not a or a["passed"] or a["question"] or not tip or not closed_there(run.home.parent, state, tip, in_repo(run.cwd / a["issue"]), (*DONE, "wontfix")):
        return
    end_orphan(a)
    note_removed(run, state, a)
    a.update(question=f"It was closed on `{source}` while the run was stopped, so its session does not go on. What it had done is on its branch.", ask=uuid.uuid4().hex)
    run.save(state)
    set_aside(run, state, f"it was closed on {source} while the run was stopped")


def put_back_closed(run, state):
    """Put back on other branches what a session removed without the user's word, once its Issue is closed: no reply can approve it then. What cannot be put back stays noted."""
    root, closed = git_root(run.cwd), {i["path"].stem for i in read_issues(run.home.parent) if i["done"] or i["status"] == "wontfix"}
    for a in [a for stem, a in state["aside"].items() if stem in closed and a["gone"]]:
        a["gone"] = [g for g in still_gone(a) if g["branch"] != a["branch"]]
        if a["gone"]:
            run.log(f"{a['num']} is closed, and what it removed without the user's word is put back:\n{as_list(a['gone'])}")
            put_back(run, a, state["branch"])
            now = refs(run.cwd)[0]
            a["gone"] = [g for g in a["gone"] if g["branch"] not in now or g["kind"] == "commit" and not has(root, g["name"], f"refs/heads/{g['branch']}")]
        run.save(state)


def left_by_closed(run, state, issues):
    """What still needs the user after an Issue was closed while its question waited, as (Issue, lines). Its question is moot, but an agreement that changed meanwhile is on the run's branch.
    It counts until the file is as it was, or the source has it too."""
    root, tip = git_root(run.cwd), source_of(run.home.parent, state)[1]
    at = lambda rev, path: git(root, "rev-parse", "-q", "--verify", f"{rev}:{path}", check=False).stdout.strip()
    found = []
    for i in issues:
        a, lines = state["aside"].get(i["path"].stem), []
        if not a or not i["done"]:
            continue
        for path, old in a.get("settled", {}).items():
            if at(f"refs/heads/{state['branch']}", path) not in (at(old, path), at(tip, path) if tip else None):
                back = f"git restore --source {old[:10]} -- \":/{path}\"" if at(old, path) else f"git rm -- \":/{path}\""
                lines.append(f"`{path}` changed while the Issue was open, and its session's log does not show it writing that, so it counts as your edit. If you did not make it, run `{back}` in the run's worktree and commit that.")
        lines += [f"Its session removed the {g['kind']} `{g['name']}`{g['more']}, and it could not be put back." for g in a["gone"] if g["branch"] != a["branch"]]
        if lines:
            found.append((i, lines))
    return found


# A shell command that writes the files it names. A redirect counts for the file after it.
WRITES = re.compile(r"\b(?:sed\b.*\s-\w*i|perl\b.*\s-\w*i|tee|cp|mv|rm|touch|truncate|patch|python\w*|node|Set-Content|Add-Content|Out-File|Copy-Item|Move-Item|New-Item|git (?:checkout|restore|mv|rm|apply))\b")


def writes(command, path):
    """Whether it may write the file: by its name, its folder or a wildcard that fits it there. `xargs` and `find -exec` take the names from the rest of the command."""
    name, folder = Path(path).name, Path(path).parent.name

    def meant(part):
        words = [Path(word) for word in (word.strip("\"'`").rstrip("/") for word in part.split()) if word]
        return name in part or any(word.name == folder or re.search(r"[*?]", word.name) and fnmatch.fnmatch(name, word.name) and (word.parent.name in ("", "..", folder) or "*" in word.parent.name) for word in words)
    return any(WRITES.search(part) and (meant(part) or re.search(r"\bxargs\b|\s-exec(?:dir)?\s", part) and meant(command)) or re.search(rf">[^>]*{re.escape(name)}", part)
               for part in re.split(r"[;|\n]|&&", command))


def session_name(a):
    """What the turns of an Issue's or an end step's session are called, in the log and in turns/."""
    return f"{a['stem']}-build" if "issue" in a else a["stem"]


def by_hand(run, a, paths):
    """Those of the changed paths that no file tool or shell command of its session may have written."""
    root, wrote, ran = git_root(run.cwd), set(), []
    for raw in (run.home / "turns").glob(f"*-{session_name(a)}.jsonl"):
        for line in raw.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"tool_use"' in line:
                with suppress(ValueError, KeyError, TypeError):
                    for part in json.loads(line)["message"]["content"]:
                        given = part.get("input") or {}
                        if part.get("name") in ("Edit", "Write"):
                            wrote.add(os.path.normcase(os.path.abspath(run.cwd / given["file_path"])))
                        else:
                            ran.append(given.get("command") or "")
    return [p for p in paths if p and (root / p).is_file() and os.path.normcase(root / p) not in wrote and not any(writes(command, p) for command in ran)]


def typed(run, a, line):
    """Whether its session was the first to write this line, as its log shows. One that it read first, to tick it say, is the user's."""
    words = lambda text: " ".join(["", *re.findall(r"[^\W_]+", re.sub(r"(?m)^ *[0-9]+[\t→]", "", text)), ""])  # without the numbers that a read puts before each line
    line = words(line)
    for raw in sorted((run.home / "turns").glob(f"*-{session_name(a)}.jsonl")):
        for one in raw.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"tool_use"' not in one and '"tool_result"' not in one:
                continue
            with suppress(ValueError, KeyError, TypeError, AttributeError):
                for part in json.loads(one)["message"]["content"]:
                    given = part.get("input") or {}
                    result = part.get("content") or ""
                    read = [given.get("old_string") or "", *([result] if isinstance(result, str) else [r.get("text") or "" for r in result])]
                    if any(line in words(text) for text in read):
                        return False
                    if any(line in words(text) for text in given.values() if isinstance(text, str)):
                        return True
    return False


def users_edits(run, state, a):
    """The other Issues and the docs that changed on an Issue's branch, or are not committed there, by the user's hand. For an end step, those that are not committed.
    A session is told to leave those files alone. Where one of its file tools or shell commands may have written one all the same, the change counts as the session's."""
    root, effort = git_root(run.cwd), run.home.parent
    wanted = [f":(literal){in_repo(effort / 'issues')}", *docs(effort), *([f":(exclude,literal){in_repo(run.cwd / a['issue'])}"] if "issue" in a else [])]
    there = git(root, "diff", "--name-only", "-z", "--no-renames", "--diff-filter=AM", f"refs/heads/{state['branch']}...refs/heads/{a['branch']}", "--", *wanted).split("\0")
    return by_hand(run, a, there), by_hand(run, a, changed(root, *wanted))


NOTE = re.compile(r"^[ \t>*_`-]*(?:\d+[.)][ \t]*)?[*_`]*NOTE[ \t]+((?:(?:\d+(?:_\d+)?|all|user|and)\b[ \t,&]*)+):[*_`]*[ \t]*(.+)$", re.M)  # asked for by session.md and review.md. `user` is for the report alone


def notes_in(num, by, said):
    """The notes that a session (`build`) or the Stand-in reviewer (`review`) wrote on an Issue."""
    return [{"from": num, "to": to, "text": text.strip(), "by": by} for to, text in NOTE.findall(said)]


def new_notes(state, a):
    """The notes of the Issues that passed which name this Issue or all, and which it has not had, as a part of its prompt."""
    fresh = []
    for note in state["notes"]:
        to, words = re.findall(r"\d+(?:_\d+)?|all", note["to"]), " ".join(re.findall(r"\w+", note["text"].lower()))
        if ("all" in to or order(a["num"]) in [order(num) for num in to]) and words not in a["told"]:
            a["told"].append(words)
            fresh.append(f"{note['from']}: {not_the_users(note['text'])}")
    return "\n\nNotes from earlier Issues. Check each one before you rely on it.\n\n" + bullets(fresh) if fresh else ""


USERS = "The user's edits in the run's worktree"


def choose(run, state):
    """Go to the run's branch and pick the next Issue: one with a reply first, then by number. Returns it, those set aside, and the number of the stop that is reached, if one is.
    The Issue is None at that stop, and when none can be built."""
    root = git_root(run.cwd)
    here, changes = branch_and_changes(root)
    if here != state["branch"]:
        run.git("merge", "--abort", check=False)  # left by a script that was killed as it took up a reply
        if left := changed(root):
            raise Fault(f"{root.as_posix()} is on {here or 'no branch'} with changes that are not committed. Commit them there, then run again.\n" + bullets(left))
        run.git("switch", "-q", state["branch"])
        changes = None  # the switch and its hooks can change the checkout
    end_half_merge(run, state)
    if state.get("triaging"):  # a killed run had begun to write these
        commit(root, state.pop("triaging"), TRIAGED, "--no-verify")
        changes = None
    if changes is None or state.get("taking"):  # recovery can reset or commit a half-finished merge
        changes = changed(root)
    if changes:
        private = {Path(name) for name in left_out(run.home.parent, "sources.json")}
        if private.intersection((root / p).resolve() for p in changes):
            raise Fault("Move the original private attachment outside the run worktree before resuming. The private copy is saved.")
    commit(root, changes, USERS)
    if take_in(run, state):
        return choose(run, state)
    put_back_closed(run, state)
    if settle_triage(run, state) or settle_needs(run) or clear_blockers(run, state):
        return choose(run, state)
    build, aside = survey(run.home.parent, read_tiers(run.cwd))
    marked_paths = [in_repo(i["path"]) for i in build + aside if i["answers"] and answers.marker(i["path"])]
    commit(root, marked_paths, "Record which Issues the user answered")
    if "forecast" not in state:
        # A direct run can skip the starting chat. Freeze before selecting even the first Issue.
        state["forecast"] = original_forecast(run.home.parent, state) or forecast(build, aside)
        run.save(state)
    still_open = {i["num"] for i in build + aside}
    ready = [i for i in build if still_open.isdisjoint(i["after"])]
    if not ready and clear_blockers(run, state, again=True):
        return choose(run, state)
    if last := run.at_stop(build):
        return None, aside, last
    return min(ready, key=lambda i: not i["entry"], default=None), aside, ""


def clear_rundown(run, state):
    """Take the generated Rundown out of the worktree, because a session that commits all it finds would commit it. The end steps write it again."""
    path = run.home.parent / "rundown.md"
    if run.git("ls-files", "--", str(path)):
        run.git("checkout", "-q", "HEAD", "--", str(path))
    else:
        path.unlink(missing_ok=True)
    state["rundown"] = {}


def branch_of(state, issue):
    stem = issue["path"].stem
    return f"autopilot/{state['name']}/{plain(stem, stem)}"


def from_here(run, path):
    """The path from the folder that sessions start in."""
    return Path(os.path.relpath(path, run.cwd)).as_posix()


def linked_specs(run, issue):
    return ", ".join(f"`{from_here(run, p)}`" for p in specs_of(issue, run.cwd)) or "none is linked"


def watch(run, branch):
    """What the record of an Issue and that of an end step share: its branch, its turns, and what it could remove."""
    return {"branch": branch, "turns": 0, "answers": 0, "in_turn": True, "denied": [], "notes": [], "refs": watched(*refs(run.cwd)), "gone": [], "approved": {kind: [] for kind in (*REMOVALS, AGREEMENT)}}


def private_answers(issue):
    return "".join(f"\n- Private answer: `{path.as_posix()}`" for path in dict.fromkeys(issue.get("answers", {}).values()))


def new_record(run, state, issue):
    """An Issue's record, with its first prompt."""
    branch, spec = branch_of(state, issue), linked_specs(run, issue)
    a = {"num": issue["num"], "title": issue["title"], "issue": from_here(run, issue["path"]), "spec": spec, "model": issue["model"], "reasoning": issue["reasoning"], "passed": False, "question": "",
         "desktop_actions": issue.get("desktop_actions", []), "later": issue.get("later", []),
         "stray": "", "kept": False, "left": [], "others": list(refs(run.cwd)[0]), "talks": [], "told": [], **watch(run, branch)}
    private = private_answers(issue)
    if private:
        a["talks"].append(private)
    return {**a, **lasting(issue["path"].stem, f"Build this Issue: `{a['issue']}`\n\n- Spec: {spec}\n- Your branch: `{branch}`\n- The run's branch: `{state['branch']}`" + private + new_notes(state, a))}


def begin(run, state, issue):
    """Cut a branch for the Issue and save its first prompt."""
    branch = branch_of(state, issue)
    kept = not run.git("rev-parse", "-q", "--verify", f"refs/heads/{branch}", check=False).returncode
    run.git("switch", "-q", *([] if kept else ["-c"]), branch)
    state["active"] = new_record(run, state, issue)
    run.save(state)
    run.log(f"{issue['num']} started: {issue['title']} ({issue['model']}, {issue['reasoning']}), session {state['active']['session']}")


def put_back(run, a, source):
    """Put back on every other branch what is gone without approval. Returns the commands that bring back the rest, for the session on its own branch. `source` has the files."""
    refused = still_gone(a)
    for g in refused:
        if g["branch"] != a["branch"]:  # its session may not touch another branch. A push to `.` only makes a branch or moves it forward
            done = run.git("push", "-q", "--no-verify", ".", f"{a['refs'][g['branch']]}:refs/heads/{g['branch']}", check=False)
            if done.returncode:
                run.log(f"{a['stem']}: the {g['kind']} {g['name']} could not be put back on {g['branch']}: {done.stderr}")
    return ", ".join(sorted({f"`git restore --source {source} -- \":/{g['name']}\"`" if g["kind"] == "file" else f"`git merge {g['name']}`" for g in refused if g["branch"] == a["branch"] and g["kind"] != "branch"}))


def go_back(run, state, issue):
    """Make a set-aside Issue the active one again, with the user's reply as its next prompt."""
    a, read = issue["entry"], []
    if issue["desktop_actions"] and issue["desktop_actions"] != a.get("desktop_actions"):
        a["desktop_actions"] = issue["desktop_actions"]
        a.pop("desktop_reported", None)
    before = {AGREEMENT: [], **a["approved"]}  # a run from before this kind of approval lacks it
    if a["branch"] not in refs(run.cwd)[0]:
        run.git("branch", a["branch"], a["tip"])  # the user deleted it meanwhile
    run.git("checkout", "-q", a["branch"])
    merged = "Your branch has taken in the run's latest work."
    if run.git("merge", "-q", "--no-verify", "--no-edit", state["branch"], check=False).returncode:
        run.git("merge", "--abort")
        merged = f"The run's latest work conflicts with yours. Merge `{state['branch']}` first."
    while read != (read := replies(run.home.parent, a)):  # last, and again when another one came in meanwhile
        words = "\n".join(f"<user_words>\n{path.read_bytes().decode('utf-8')}\n</user_words>" for path in read)
        talk = f"<question>\n{not_the_users(a['question'])}\n</question>\n\n{words}"
        a["approved"] = {kind: [*names] for kind, names in before.items()}  # a later reply may take back what an earlier one approved
        approve(run, state, a, talk)
    back = put_back(run, a, state["branch"])
    approved = ", ".join(f"{kind} `{name}`" for kind in REMOVALS for name in a["approved"][kind]) or "none"
    approved += f". Bring back what is gone without approval: {back}" if back else ""
    # A branch whose loss is not approved is still watched from where it was.
    a["refs"] = {**watched(*refs(run.cwd)), **{g["branch"]: a["refs"][g["branch"]] for g in a["gone"] if g["branch"] != a["branch"]}}
    a["talks"].append(talk)
    news = new_notes(state, a)
    begins = "" if sessions_of(a) else a["task"] + "\n\n"  # an Issue that the end review reopened, and that this run did not build
    # The starting chat may have saved a new ceiling since this Issue stopped.
    private = private_answers(issue)
    if private and private not in a["talks"]:
        a["talks"].append(private)
    give(a, begins + fill("reply.md", issue=a["issue"], talk=talk, merged=merged, approved=approved, agreements=", ".join(f"`{path}`" for path in a["approved"][AGREEMENT]) or "none", left=", ".join(f"`{path}`" for path in a["left"]) or "nothing") + private + news, talk, private, news.strip())
    # Each verdict that was asked for as such has its answer here. Another one may still be due.
    a["judged"] = [*dict.fromkeys([*a.get("judged", []), *(ask.question for ask in (Ask(*one) for one in a.get("asks", [])) if ask.pick == WITHHELD)])]
    a.update(question="", asks=[], ask="", kept=False, left=[], others=list(refs(run.cwd)[0]), answers=0, in_turn=True, denied=[], model=issue["model"], reasoning=issue["reasoning"])
    del state["aside"][a["stem"]]
    state["active"] = a
    run.save(state)
    run.log(f"{a['num']} goes on with the user's reply, session {a['session']}")


def brief(run, a):
    """Write a session's system prompt, where the rules outlast a compaction, and its settings. Returns the arguments that carry them."""
    rules, settings = (run.home / f"briefs/{a['stem']}{end}" for end in (".md", ".json"))
    rules.parent.mkdir(exist_ok=True)
    if "issue" in a:
        text = fill("session.md", repo_check=(SKILL / "scripts/repo_check.py").as_posix(), builder_spec=BUILDER_SPEC.as_posix(), decision=ASK_RULE, clues=CLUES_RULE, beyond=beyond_done(), stopped=STOPPED_LINE, repairs=REPAIRS_LINE, reserved=RESERVED_LINE, low=LOW_RULE, rules=rules_from_builder_spec("Implementer rules"), grant=grant())
    elif a["kind"] == "review":
        text = fill("end-review.md", builder_spec=BUILDER_SPEC.as_posix(), low=LOW_RULE, decision=ASK_RULE, clues=CLUES_RULE, findings=FINDINGS, flagged=FLAGGED, proposals=PROPOSALS, reopened=REOPENED, rules=rules_from_builder_spec("End of run"), grant=grant())
    else:
        text = fill("retro.md", retro=RETRO.as_posix(), low=LOW_RULE, grant=grant())
    rules.write_text(text + "\n", encoding="utf-8")
    hook = " ".join(f'"{Path(p).as_posix()}"' for p in (sys.executable, SKILL / "scripts/low.py", run.home / "low"))
    settings.write_text(json.dumps({"promptCacheTtl": "1h", "permissions": {"deny": deny_rules(run, a)},
                                    "hooks": {"PostToolUse": [{"hooks": [{"type": "command", "command": hook, "timeout": 20}]}]}}, indent=1), encoding="utf-8")
    return ["--append-system-prompt-file", str(rules), "--settings", str(settings)]


def deny_file(run, name, rules):
    """The settings of a short session, as an argument. They go in a file, because a repo with many branches has more deny rules than a command line on Windows can hold."""
    path = run.home / f"briefs/{name}.json"
    put(path, json.dumps({"promptCacheTtl": "5m", "permissions": {"deny": rules}}, indent=1).encode("utf-8"))
    return ["--settings", str(path)]


def own_plugin():
    """Loads this script's copy of the plugin in place of an installed one, so that a typed command has the text that the script counts on."""
    return ["--plugin-dir", str(PLUGIN)]


def boxes(text):
    """The checkboxes outside code blocks, as (mark, text)."""
    return re.findall(r"^\s*[-*+] \[(.)\] +(.*?)\s*$", re.sub(r"^\s*(```|~~~).*?^\s*\1", "", text, flags=re.M | re.S), re.M)


BOX = r"\s*[-*+] \[.\] +"
FIELD = "|".join(map(label, ("Status", "Blocked by", "Scratch", "Spec", "Model tier", "Effort", "Where", "Needs you", "Prerequisite", "Follow-up of", "Sessions", "Verify")))  # in any form, as `label` reads it


def agreed_text(text):
    """What of an Issue only the user may change: its criteria with the points below them, and its Constraints. Each is one line here, however it wraps in the file."""
    text = re.sub(r"^\s*(```|~~~).*?^\s*\1", "", text, flags=re.M | re.S)
    found, deep = [], None  # how far the criterion that is being read is indented
    for line in filter(str.strip, text.splitlines()):
        indent = len(line) - len(line.lstrip())
        if m := re.match(BOX, line):
            deep = indent
            found.append(line[m.end():])
        elif deep is None or indent <= deep:
            deep = None
        elif m := re.match(r"\s*(?:[-*+]|\d+[.)]) +", line):
            found.append("" if line[m.end():].startswith('"') else line[m.end():])  # a line of evidence is not agreed
        elif found[-1]:
            found[-1] += " " + line
    # A field in any form or a section, up to the next one. A list in it may have bold words of its own.
    if m := re.search(rf"(?:{label('Constraints')}|^#+[ \t]+Constraints\b[^\n]*$)(.*?)(?={FIELD}|^\*\*[\w -]+(?::\*\*|\*\*[ \t]*:)|^#|^{BOX}|\Z)", text, re.M | re.I | re.S):
        found.append("Constraints: " + m[1] if m[1].strip() else "")
    return [" ".join(one.split()) for one in found if one]


def settled_docs(effort):
    """Pathspecs of what the user settled outside the build Issues: the ADRs and the specs that context-docs.md names, the specs that the Issues link, and the effort's interview log and map."""
    agents = agent_docs(base_of(effort))
    doc = agents / "context-docs.md"
    lines = re.findall(r"^.*\b(?:ADR|spec)s?\b.*$", doc.read_text(encoding="utf-8"), re.M | re.I) if doc.is_file() else ["`docs/adr/` `docs/specs/`"]
    names = {name for line in lines for name in re.findall(r"`([^`\n]+)`", line) if "/" in name and ":" not in name and not {".scratch", ".."} & set(name.split("/"))}
    globs = [in_repo(agents.parent.parent / re.sub(r"<[^>]*>|NNNN", "*", name).strip("/")) for name in sorted(names)]
    return [*(f":(top,glob){glob}{below}" for glob in globs for below in ("", "/**")), *(f":(top,literal){in_repo(p)}" for p in (*effort_specs(effort), effort / "interview-log.md", effort / "map.md"))]


def issue_versions(root, names):
    """Read the changed Issues, both sides in one Git call. A missing side of an addition or deletion reads as empty."""
    def separately():
        return {name: git(root, "show", name, check=False).stdout for name in names}

    if not names or any("\n" in name for name in names):  # one revision:path per input line
        return separately()
    batch = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], input="\n".join(names).encode("utf-8"), capture_output=True)
    if batch.returncode:
        return separately()
    stream, texts = BytesIO(batch.stdout), {}
    for name in names:
        header = stream.readline().split()
        if header[-1:] == [b"missing"]:
            texts[name] = ""
            continue
        if len(header) != 3 or header[1] != b"blob":
            return separately()
        data = stream.read(int(header[2]))  # count bytes before decoding and translating newlines as git() does
        if stream.read(1) != b"\n":
            return separately()
        texts[name] = data.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
    return texts


def changed_agreements(run, a, old, new):
    """What changed of the agreements between two commits, as {path from the Git root: what changed}, and those of the paths that the session's log does not show it writing.
    The user may have edited such a file by hand. The session's own Issue is one that it always writes, so there only an added line can count as the user's, by `typed`. The agreements are the settled docs, the effort's Decision tickets, and the criteria and
    Constraints of its Issues. A new spec or ADR counts, and so does what a session adds to its own Issue. Another Issue that only gains some counts as unchanged, because a part can go to the Issue that owns it."""
    root, effort = git_root(run.cwd), run.home.parent
    issues, own = in_repo(effort / "issues"), in_repo(run.cwd / a["issue"]) if "issue" in a else ""
    found, users = {}, []
    paths = git(root, "diff", "--name-only", "-z", "--no-renames", "--diff-filter=AMD", old, new, "--", f":(top,literal){issues}", *settled_docs(effort)).split("\0")[:-1]
    texts = issue_versions(root, [f"{rev}:{path}" for path in paths if path.startswith(issues + "/") for rev in (old, new)])
    for path in paths:
        if not path.startswith(issues + "/") or field(head_of(texts[f"{old}:{path}"]), "Type"):
            found[path] = git(root, "diff", "--no-renames", "-U0", old, new, "--", f":(literal){path}")
            continue
        was, now = texts[f"{old}:{path}"], texts[f"{new}:{path}"]
        lost = [line for line in agreed_text(was) if line not in agreed_text(now)]
        starts = ("Constraints:", *(" ".join(box.split()) for _, box in boxes(now)))
        added = [line for line in agreed_text(now) if path == own and line not in agreed_text(was) and line.startswith(starts)]
        if added and not lost and not any(typed(run, a, line) for line in added):
            users.append(path)
        if lost or added:
            found[path] = "\n\n".join(f"{what}:\n{bullets(lines)}" for what, lines in (("No longer there", lost), ("Added", added)) if lines)
    return found, users + by_hand(run, a, [path for path in found if path != own]) if found else []


def issue_agreements(run, state, a):
    """What an Issue's branch changed of the agreements, for the reviewer, and the part of it that its session made and nobody asked for.
    The user asks for a change in a reply, or in a criterion that names the file to edit or the folder of a new one."""
    old, own = run.git("merge-base", state["branch"], a["branch"]), in_repo(run.cwd / a["issue"])
    found, unlogged = changed_agreements(run, a, old, a["branch"])
    for path in [p for p in unlogged if Path(p).stem in state["aside"]]:  # its question tells the user to edit it here
        del found[path]
    criteria = ""
    if any(path != own for path in found):
        criteria = "\n".join(line for line in agreed_text(run.git("show", f"{old}:./{a['issue']}", check=False).stdout) if not line.startswith("Constraints:"))
    is_new = lambda path: git(git_root(run.cwd), "cat-file", "-e", f"{old}:{path}", check=False).returncode
    named = lambda path: Path(path).name in criteria or is_new(path) and f"{Path(path).parent.name}/" in criteria
    asked = lambda path: path in a["approved"].get(AGREEMENT, []) or path != own and named(path) or any(path.startswith(ok) if ok.endswith("/") else path == ok for ok in a["approved"]["file"])
    return as_text(found, [path for path in unlogged if not asked(path)]), as_text({path: what for path, what in found.items() if path not in unlogged and not asked(path)})


def as_text(changes, unlogged=()):
    return "\n\n".join(f"`{path}`" + (", which the session's log does not show it writing" if path in unlogged else "") + f"\n\n{what}" for path, what in changes.items())


def check(run, state):
    """The script check, on the Issue's branch against the run's branch. Returns what fails."""
    a, base = state["active"], state["branch"]
    faults = []
    here = run.git("branch", "--show-current")
    left = changed(run.cwd, ":/")
    if here != a["branch"]:
        faults.append(f"The checkout is on {here or 'no branch'}. Go back to {a['branch']}.")
    elif left:
        commit(git_root(run.cwd), users_edits(run, state, a)[1], USERS, "--no-verify")
        left = changed(run.cwd, ":/")
    if left:
        faults.append("These changes are not committed:\n" + "\n".join(left))
    if run.git("merge-base", "--is-ancestor", base, a["branch"], check=False).returncode:
        faults.append(f"{a['branch']} lacks the tip of {base}. Merge it in and run the Verify steps again.")
    shown = run.git("show", f"{a['branch']}:./{a['issue']}", check=False)
    if shown.returncode:
        return [*faults, f"{a['issue']} is not on {a['branch']}. Bring it back."]
    text = shown.stdout
    if (status := status_of(head_of(text))) not in DONE:
        faults.append(f"The Issue's Status is {status or 'missing'}.")
    if still := [box for mark, box in boxes(text) if mark not in "xX"]:
        faults.append("Each criterion must be ticked. These are not:\n" + bullets(still))
    if refused := issue_agreements(run, state, a)[1]:
        faults.append(UNAGREED.format(changes=refused) + f"Where the work needs the change, or you did not make it, end your turn with the question and `{RESERVED_LINE}` as the last line.")
    # A diagnostic committed on the waiting branch is invisible on the run branch.
    previous = ["--base", a["tip"]] if a.get("tip") and not run.git("cat-file", "-e", f"{a['tip']}:./{a['issue']}", check=False).returncode else []
    done = subprocess.run([sys.executable, "-B", str(CHECK_VERIFY), a["issue"], "--rev", a["branch"], "--base", base, *previous],
                          cwd=run.cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        said = re.sub(r"^ok   ?step.*\n(?:     .*\n)*", "", done.stdout, flags=re.M)  # the steps that pass
        faults.append(f"check_verify.py fails:\n{(said + done.stderr).strip()}")
    return faults


def work(run, state, a, task=""):
    """A turn in the session of an Issue or an end step, or without a task the one that is due. Saves enough to go on after a crash."""
    if task:
        give(a, task)
        a.update(in_turn=True, denied=[])
        run.save(state)

    def args():
        if "issue" not in a:
            model, effort = at_tier(read_tiers(run.cwd), "exacting")
            return ["--model", model, "--effort", effort, "--permission-mode", "auto", *own_plugin(), *brief(run, a)]
        path = run.cwd / a["issue"]
        if run.reread and path.is_file():
            tier, tiers = read_issue(path)["tier"], read_tiers(run.cwd)
            if tier not in tiers:
                run.log(f"{a['num']}: its Model tier {tier} is not in docs/agents/model-tiers.md, so it stays on {a['model']}, {a['reasoning']}")
            elif tiers[tier] != (a["model"], a["reasoning"]):
                a["model"], a["reasoning"] = tiers[tier]
                run.log(f"{a['num']} goes on with {a['model']}, {a['reasoning']}")
        run.reread = False
        return ["--model", a["model"], "--effort", a["reasoning"], "--permission-mode", "auto", *brief(run, a)]

    def ended(turn):
        unlock(run.cwd)
        a["turns"] += 1
        said = turn["text"] if turn["ok"] else turn["words"]
        if "num" in a:  # an end review has a part for its notes
            a["notes"] += notes_in(a["num"], "build", said)
        report = run.home / f"reports/{a['stem']}-turn-{a['turns']}.md"
        report.parent.mkdir(exist_ok=True)
        report.write_text(said + "\n", encoding="utf-8")
        a.update(report=str(report), stopped=turn["stopped"], repairs=turn["repairs"], reserved=turn["reserved"])
        a["denied"] += [f"{d.get('tool_name')}: {json.dumps(d.get('tool_input'), ensure_ascii=False)[:300]}" for d in turn["denied"]]
    run.talk(session_name(a), a["task"], args, a, lambda: run.save(state), ended)
    a["in_turn"] = False
    run.save(state)


def judge(run, state):
    """The script check, then the Stand-in reviewer's one pass. Returns the message for the session, or None when the Issue passes."""
    a = state["active"]
    said = Path(a["report"]).read_text(encoding="utf-8").strip()
    asks = []
    own_view = wants_own_view(run.git("show", f"{state['branch']}:./{a['issue']}", check=False).stdout, a)
    decide = []
    bare = lambda line: re.sub(rf"^[`* ]*{line}.*$", "", shown, flags=re.M).strip()
    shown = redact(said, a["branch"]) if own_view and not a["repairs"] else said  # a repair is no judgment of the result
    note_removed(run, state, a)
    if a["repairs"]:  # no reviewer sees it, so none can grant the fix
        asks.append(LIMIT_REACHED.format(report=bare(REPAIRS_LINE)))
        decide += asks_in(bare(REPAIRS_LINE), a["branch"], risk="high", question="May it have one more fix past the repair limit?")
    if a.get("reserved"):  # nor answer in the user's place
        asks.append(RESERVED.format(report=bare(RESERVED_LINE)))
        decide += asks_in(bare(RESERVED_LINE), a["branch"], own_view)
    if a["gone"]:
        asks.insert(0, REMOVED.format(removed=as_list(a["gone"]), report=shown))
        names = [f"the {g['kind']} `{g['name']}`" for g in a["gone"]]
        lines = [read_ask(line) for line in ASK_LINE.finditer(one_line_each(shown))]
        about = [ask for ask in lines if re.search(r"\b(?:go|remov\w*|delet\w*|drop\w*)\b", ask.question, re.I)
                 and any(re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-]|\.\w)", ask.question) for g in a["gone"] for name in (g["name"], Path(g["name"]).name))]
        decide = [Ask("high", f"May {', '.join(names[:5])}{f' and {len(names) - 5} more' if len(names) > 5 else ''} go?",
                      "; ".join([f"Git shows that the work on `{a['branch']}` removed this, and still has all of it", *(ask.evidence for ask in about if ask.evidence not in ("not stated", where_shown(a["branch"])))]),
                      "once approved, it is gone for every later Issue and from what you merge", "; ".join([REFUSE, *(f"its session says: {ask.pick}" for ask in about if ask.pick not in ("not stated", "none given"))])),
                  *(ask for ask in dict.fromkeys([*lines, *decide]) if ask not in about)]
    if not asks and a.get("desktop_actions") and not a.get("desktop_reported"):
        asks.append("The Desktop check still needs you:\n" + bullets(a["desktop_actions"]))
        decide += asks_in(asks[-1], a["branch"], own_view, "low", f"What does the Desktop check show? {' '.join(a['desktop_actions'])}", "do it on the named checkout, then reply with what you saw")
    if asks:
        raise NeedsUser("\n\n".join(asks), decide)
    faults = check(run, state)
    # The Stand-in checks proof that a written condition did not apply. An unconditional
    # need always requires a reply before the Issue can pass.
    required = [item for item in a.get("later", []) if not re.search(r"\b(?:if|unless|on the condition)\b", item.partition(":")[0], re.I)]
    if required and not a.get("tip"):
        faults.append(f"Finish independent work and report the actionable requests together with `{RESERVED_LINE}`. These still need the user:\n" + bullets(required))
    unfinished = FAULTS + "\n\n".join(f"- {fault}" for fault in faults)
    if faults and not a["stopped"]:
        run.log(f"{a['num']}: the script check found {len(faults)} faults, and they go back to the session")
        return unfinished
    verdict = run.ask(f"{a['stem']}-review", fill(
        "review.md", decision=ASK_RULE, clues=CLUES_RULE, issue=a["issue"], spec=a["spec"], branch=a["branch"], run_branch=state["branch"], faults=not_the_users(bullets(faults)), agreements=not_the_users(issue_agreements(run, state, a)[0]) or "none", denied=not_the_users(bullets(a["denied"])), talks="\n\n".join(a["talks"]) or "none",
        commits=not_the_users(run.git("log", "--stat", "--format=%h %s", f"{state['branch']}..{a['branch']}")) or "none", grant=grant(),
        report=not_the_users(said)), VERDICT)
    (run.home / f"reports/{a['stem']}-verdict-{a['turns']}.md").write_text(
        f"# {a['num']}: {verdict['verdict']}\n\n{verdict['message']}\n\n**Why:** {verdict['reason']}\n", encoding="utf-8")
    run.log(f"{a['num']} reviewer: {verdict['verdict']}")
    a["notes"] += notes_in(a["num"], "review", verdict["message"])
    if verdict["verdict"] == "user":
        message = redact(verdict["message"], a["branch"]) if own_view else verdict["message"]
        raise NeedsUser(message, asks_in(message, a["branch"], own_view))
    if verdict["verdict"] == "answer":
        return RULING + NOTE.sub("", verdict["message"]).strip()
    return unfinished if faults else None  # a stopped session's Issue cannot pass while the check fails


def end_orphan(a):
    """End the session of a turn that a killed script left. On Windows its job ended it, unless the log says that cleanup is off."""
    if a["in_turn"] and a["open"] and os.name != "nt":
        subprocess.run(["pkill", "-f", a["session"]], capture_output=True)


def due_turn(run, state, a):
    """Its first turn, or one that a killed script left."""
    if a["in_turn"]:
        end_orphan(a)
        work(run, state, a)


def check_merged(run, state, a):
    """Count only this turn's full check. A merge hook or a late edit can change the files."""
    tree = repo_check.tree(run.cwd)
    if not tree or run.git("branch", "--show-current") != state["branch"]:
        raise Fault("The repo check needs a clean merge. Settle the changes in the run's worktree before resuming.")
    proof = Path(a["raw"]).with_suffix(".proof")
    if repo_check.covers(run.cwd, proof, tree):
        result = f"reused exit 0 from {proof.with_suffix('.log').as_posix()}"
        code = 0
    else:
        log = run.home / f"checks/{a['stem']}-{time.time_ns()}.log"
        code = repo_check.run(run.cwd, log)
        result = f"exit {code}, output {log.as_posix()}"
    if tree != repo_check.tree(run.cwd) or run.git("branch", "--show-current") != state["branch"]:
        raise Fault(f"Files changed during the repo check ({result}). Settle those changes before resuming.")
    line = f"{a.get('num', a['stem'])} tree {tree}, {result}"
    state.setdefault("repo_checks", []).append(line)
    run.log(line)
    return {"line": line, "log": str(log)} if code else None


def carry_on(run, state):
    """Take the active Issue from wherever it stands into the run's branch."""
    a = state["active"]
    due_turn(run, state, a)
    root = git_root(run.cwd)
    if a["passed"]:
        run.git("merge", "--abort", check=False)  # what a killed merge left
        if run.git("branch", "--show-current") == state["branch"]:
            commit(root, changed(root), USERS)  # the merge was refused before, and what changed since is the user's
    while True:
        message = None if a["passed"] else judge(run, state)
        edits = changed(root) if message is None else []
        if message is None and not (edits and set(edits) - set(users_edits(run, state, a)[1])):
            commit(root, edits, USERS, "--no-verify")
            a["passed"] = True  # saved before the merge, so that no restart reviews it again
            run.save(state)
            break
        a["passed"] = False
        if a["answers"] == MAX_ANSWERS:
            message = message or "Nothing. Files in the run's worktree changed after each review:\n\n" + bullets(edits)
            raise NeedsUser(OPEN.format(message=message), [Ask("medium", f"How should its session settle what {MAX_ANSWERS} answers did not?", where_shown(a["branch"]), WAITS, SETTLE)])
        a["answers"] += 1
        if message is None:  # the user edited the Issue or its files after the check, so it is checked again
            commit(root, edits, USERS, "--no-verify")
            run.save(state)
        else:
            work(run, state, a, not_the_users(message))
    run.end_job(a["num"])  # before Git changes the files that a leftover process may hold
    run.git("checkout", "-q", state["branch"])
    merge = run.git("merge", "-q", "--no-ff", "--no-edit", a["branch"], check=False)
    if merge.returncode:
        run.git("merge", "--abort", check=False)
        raise Fault(f"{a['num']} passed, but {a['branch']} did not merge into {state['branch']}:\n{(merge.stderr + merge.stdout).strip()}")
    # A resumed branch may have deleted its Issue. Mark a later reply only after it merges back.
    issue = run.cwd / a["issue"]
    if a["talks"] and issue.is_file() and answers.marker(issue):
        commit(root, [in_repo(issue)], "Record which Issues the user answered")
    if state.get("has_repo_check"):
        if failure := check_merged(run, state, a):
            state.setdefault("failed_checks", {})[a["num"]] = dict(failure, report=a["report"])
    state["active"] = None
    state["built"][a["stem"]] = a  # the retro needs its sessions, and the end review may reopen it
    state["notes"] += a["notes"]
    run.save(state)
    run.log(f"{a['num']} merged into {state['branch']} with a failing repo check" if a["num"] in state.get("failed_checks", {})
            else f"{a['num']} passed and is on {state['branch']}")


def move_out(run, a, path, why):
    """Move what Git cannot take, such as another repo or a file named `nul`, to the run's own folder, so that it stops no other Issue."""
    root = git_root(run.cwd)
    long = lambda path: ("\\\\?\\" if os.name == "nt" else "") + str(path)  # the only form in which Windows takes every name
    there = run.home / f"left/{a['stem']}-{time.time_ns()}" / path.rstrip("/")
    try:
        there.parent.mkdir(parents=True)
        os.replace(long(root / path.rstrip("/")), long(there))
    except OSError as error:
        raise Fault(f"Git cannot commit {path}, and it cannot be moved: {error}\n{why}")
    a["left"].append(there.as_posix())
    run.log(f"{a['num']}: Git cannot take {path}, so it is kept as {there.as_posix()}")


def stage(run, a):
    """Stage all that changed, apart from what Git cannot take."""
    root = git_root(run.cwd)
    for path in [p for p in changed(root) if p.endswith("/")]:
        move_out(run, a, path, "It is a repo of its own.")
    paths = changed(root)
    if not paths or not by_path(root, paths, "add", "-A", check=False).returncode:
        return
    for path in paths:
        if (refused := by_path(root, [path], "add", "-A", check=False)).returncode:
            if git(root, "--literal-pathspecs", "ls-files", "--", path):
                raise Fault(f"Git cannot commit {path}, which it tracks:\n{refused.stderr.strip()}")
            move_out(run, a, path, refused.stderr.strip())


def keep(run, state):
    """Commit the Issue's unfinished work to its branch, wherever its session left the checkout. No hook runs, because a guard may refuse work that is not finished."""
    a, message = state["active"], f"Autopilot: unfinished work on {state['active']['num']}"

    def save():
        stage(run, a)
        if run.git("diff", "--cached", "--name-only"):
            run.git("commit", "-q", "--no-verify", "-m", message)
    if not a["stray"]:
        if run.git("ls-files", "--unmerged"):
            run.git("merge", "--quit")  # the conflict's text is kept, and it does not count as merged
        if run.git("branch", "--show-current") == a["branch"]:
            return save()
        stage(run, a)
        run.git("checkout", "-q", "--detach")  # so that no other branch moves
        save()
        a["stray"] = run.git("rev-parse", "HEAD")  # maybe on no branch, so a restart must know it
        run.save(state)
    run.git("merge", "--abort", check=False)  # left by a script that was killed below
    run.git("checkout", "-q", a["branch"])
    save()
    now, elsewhere = refs(run.cwd)
    theirs = [f"refs/heads/{b}" for b in now if b == a["branch"] or b in a["others"] or b in elsewhere]
    its_own = [a["stray"], "--not", *theirs, "--tags", "--remotes"]
    if run.git("rev-list", "--count", *its_own) == run.git("rev-list", "--count", a["stray"], "--not", a["branch"]):
        run.git("merge", "-q", "--no-verify", "--no-edit", a["stray"], check=False)
        save()  # a conflict as it stands, for the session to settle
    else:  # it stood on someone else's commit, which stays out
        for one in run.git("rev-list", "--reverse", "--no-merges", *its_own).split():
            run.git("cherry-pick", "--no-commit", one, check=False)
            save()
    a["stray"] = ""


def set_aside(run, state, why="it needs the user"):
    """Keep the active Issue on its own branch with its question, and go back to a clean run's branch."""
    a, root = state["active"], git_root(run.cwd)
    for branch in {a["branch"], state["branch"]} - refs(root)[0].keys():
        run.git("branch", branch, a["refs"][branch])  # the session deleted it
    if not a["kept"]:
        keep(run, state)
        a.update(kept=True, tip=run.git("rev-parse", a["branch"]))  # saved before the checkout moves, so that a restart does not take the run's branch for the Issue's work
        run.save(state)
    edits = users_edits(run, state, a)[0]
    old = run.git("merge-base", state["branch"], a["branch"])
    settled = [path for path in changed_agreements(run, a, old, a["branch"])[1] if path in edits and Path(path).stem not in state["aside"]]
    a["settled"] = {path: old for path in settled}
    run.git("checkout", "-q", state["branch"])
    for path in [p for p in changed(root) if p.endswith("/")]:  # a repo that the Issue's branch holds as a link stays behind
        move_out(run, a, path, "It is a repo of its own.")
    if edits:  # they count from the next Issue on, and this one's branch waits
        by_path(root, edits, "checkout", a["branch"])
        commit(root, edits, USERS, "--no-verify")
    if settled:
        a["question"] += "\n\nThese agreements changed meanwhile. The session's log does not show it writing them, so they count as your edits, and the next Issue has them. If you did not make them, say so in your reply:\n\n" + bullets(f"`{path}`" for path in settled)
        a["asks"] = [*a.get("asks", []), Ask("medium", f"Did you change {', '.join(f'`{path}`' for path in settled)}?", "the session's log does not show it writing that", "the next Issues already build on it", "say so in your reply if you did not")]
    state["aside"][a["stem"]] = a
    state["active"] = None
    run.save(state)
    run.log(f"{a['num']} is set aside, because {why}")


def finish(run, state):
    """Bring the active Issue to its end. True when it passed, False when it is set aside."""
    a = state["active"]
    if not a["question"]:
        try:
            carry_on(run, state)
            return True
        except NeedsUser as question:
            a["ask"] = uuid.uuid4().hex
            record_question(state, a, *question.args)  # saved first, so that a restart does not review again
            run.save(state)
    run.end_job(a["num"])
    set_aside(run, state)
    return False


# --- the end of a run ---------------------------------------------------------

FOLLOW_UPS = ".scratch/retro-follow-ups/issues"
PICKS = {"type": "object", "additionalProperties": False, "required": ["picks", "reason"],
         "properties": {"picks": {"type": "array", "maxItems": 3, "items": {"type": "integer"}}, "reason": {"type": "string"}}}
FINDINGS, FLAGGED, PROPOSALS, REOPENED = PARTS = ("Unfixed findings", "Flagged notes", "Proposed Follow-up tickets", "Reopened Issues")  # headings asked for by end-review.md
SESSIONS_LINE = re.compile(r"^\*\*Sessions:\*\*(.*)$", re.M)
UNSETTLED = "From the Autopilot's check of what you left. Put this right, and leave alone what you did not do yourself. Then end your turn with your last message in full, as your rules say.\n\n"
ASKS = """The end review asks this about the Issue, which is still open. Its session gets your reply when the Issue can be built.

{said}"""
REOPENS = """The end review reopened this Issue, because only you can settle what is left.{kept}

Options:

- Reply with your decision. At a repair limit, "continue" grants exactly one more fix, or name a limit of your own.
- Change or drop the requirement in the Issue, in the run's worktree, then reply.
- Finish the Issue by hand.

What the review says about it, with what it recommends:

{said}"""


def wait_for_replies(run, state, aside):
    """Wait only while every open build Issue needs the user or depends on one that does.
    On wake, choose again so replies, source commits and new dependencies count before review."""
    if "last_ask" not in state:
        return False
    until = state["last_ask"] + REPLY_WINDOW
    if clock() >= until:
        # An expired wait stays over even if the wall clock moves back before a restart.
        del state["last_ask"]
        run.save(state)
        return False
    remaining_issues = [i for i in aside if not i["decision"] and i["status"] != "wontfix"]
    pending = [i["entry"] for i in remaining_issues if i["pending"]]
    if not pending and not any(i["doubts"] for i in remaining_issues):
        return False
    blocked = {i["num"] for i in remaining_issues if i["needs_user"]}
    others = [i for i in remaining_issues if not i["needs_user"]]
    while more := {i["num"] for i in others if blocked.intersection(i["after"])} - blocked:
        blocked.update(more)
    if any(blocked.isdisjoint(i["after"]) for i in others):
        return False
    run.log(f"Waiting for replies until {dt.datetime.fromtimestamp(until):%Y-%m-%d %H:%M:%S}")
    # A usage reset survives a restart as a sleep. A reply always goes through selection first.
    while (remaining := until - clock()) > 0:
        if run.last_number() or any(replies(run.home.parent, a) for a in pending):
            break
        if FAST:
            advance_to(until)
            break
        time.sleep(min(1, remaining))
    return True


def end_step(run, state, aside):
    """Start the end step that is due: a review of what was merged since the last one, the one retro, then the Rundown. False when none is."""
    issues = read_issues(run.home.parent)
    if new := merged(run, state, issues, state["start"]):
        begin_review(run, state, new, aside)
    elif state["reviews"] and not state["retro"] and any(a["used"] for a in records(state)):
        begin_retro(run, state)
    elif state["rundown"] != statuses(issues) or not (run.home.parent / "rundown.md").is_file():
        refresh_rundown(run, state)
    else:
        return False
    return True


def merged(run, state, issues, since):
    """The Issues whose branch the run has merged since a commit. Git tells them even when the run's state is lost with its worktree."""
    merges = run.git("log", "--merges", "--first-parent", "--format=%s", f"{since}..{state['branch']}")
    return [i for i in issues if f"'{branch_of(state, i)}'" in merges]


def statuses(issues):
    return {i["path"].stem: i["status"] for i in issues}


def records(state):
    """The records of the Issues that the run has worked on, in number order."""
    return sorted([*state["built"].values(), *state["aside"].values()], key=lambda a: order(a["num"]))


def sessions_of(a):
    return [*a["earlier"], *([a["session"]] if a["used"] else [])]


def begin_end(run, state, kind, stem, task, **more):
    """Save the record of an end step, whose session works on the run's branch."""
    state["end"] = {"kind": kind, "start": run.git("rev-parse", "HEAD"), **watch(run, state["branch"]), **lasting(stem, task), **more}
    run.save(state)
    run.log(f"{stem} started, session {state['end']['session']}")


def begin_review(run, state, new, aside):
    number = len(state["reviews"]) + 1
    while f"autopilot/{state['name']}/review-{number}" in refs(run.cwd)[0]:
        number += 1
    fixes = f"autopilot/{state['name']}/review-{number}"
    under = bullets(f"{i['num']} {i['title']}: `{from_here(run, i['path'])}`, spec: {linked_specs(run, i)}" for i in new)
    still_open = bullets(f"{i['num']} {i['title']}: `{from_here(run, i['path'])}`\n" + textwrap.indent(not_the_users("\n".join(i["why"])), "  ") for i in aside)
    others = ", ".join(f"`{c}^1..{c}^2`" for c in source_merges(run, state, state["start"]))
    failures = bullets(f"{f['line']}, Implementer report {f['report']}" for f in state.get("failed_checks", {}).values())
    begin_end(run, state, "review", f"end-review-{number}", f"Review what the run merged.\n\n- Commits: `{state['start']}..{state['branch']}`\n- The run's branch: `{state['branch']}`\n- Branch for fixes: `{fixes}`\n"
              + (f"- Others' work, merged from the source branch and outside this review: {others}\n" if others else "") + "\n"
              + (f"Repo checks to resolve in review:\n{failures}\n\n" if state.get("failed_checks") else "")
              + f"Issues to review:\n\n{under}\n\nOpen Issues, each with why it is open:\n\n{still_open}",
              fixes=fixes, reviewed=[from_here(run, i["path"]) for i in new], closed=[i["path"].stem for i in read_issues(run.home.parent) if i["done"]])


def ask_sessions(*words):
    """The retro skill's own script. A usage error there is a fault here."""
    done = subprocess.run([sys.executable, "-B", str(SESSIONS), *map(str, words)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode not in (0, 1):
        raise Fault(f"{SESSIONS.name} {words[0]} fails:\n{done.stderr.strip()}")
    return done


def record_sessions(run, state):
    """Name on each Issue the sessions that built and reviewed it, and commit that. The retro reads them there, and its marker counts only when it covers them."""
    a, root, wanted = state["end"], git_root(run.cwd), {}
    for built in records(state):
        wanted.setdefault(built["issue"], []).extend(sessions_of(built))
    for issue in a["reviewed"]:
        wanted.setdefault(issue, []).extend(sessions_of(a))
    wanted = {run.cwd / issue: ids for issue, ids in wanted.items() if ids and (run.cwd / issue).is_file()}
    paths = [in_repo(path) for path in wanted]
    commit(root, [p for p in users_edits(run, state, a)[1] if p in paths], USERS, "--no-verify")
    for path, ids in wanted.items():
        ask_sessions("add", path, *[word for one in ids for word in ("--session", one)])
    commit(root, paths, "Autopilot: name the sessions of each Issue", "--no-verify")


def newly_named(run, a):
    """The Issues in which only the line that names their sessions has changed since this end step began, and has lost none. The retro may add one that it finds."""
    root, found = git_root(run.cwd), []
    for path in (in_repo(i["path"]) for i in read_issues(run.home.parent)):
        before = git(root, "show", f"{a['start']}:{path}", check=False)
        texts = [before.stdout, (root / path).read_text(encoding="utf-8")]
        (was, rest), (now, still) = [({one.strip() for line in SESSIONS_LINE.findall(text) for one in line.split(",")}, [line for line in SESSIONS_LINE.sub("", text).splitlines() if line.strip()]) for text in texts]
        if not before.returncode and was < now and rest == still:
            found.append(path)
    return found


def begin_retro(run, state):
    begin_end(run, state, "retro", "retro", f"/starterkit:retro {from_here(run, run.home.parent)}", picks=None, had=retro_files(run))


def retro_files(run):
    """What a retro may write, the follow-up Issues and the effort's marker: each path from the Git root, with a hash of the file."""
    files = [*(run.cwd / FOLLOW_UPS).glob("*.md"), run.home.parent / "retro-done.md"]
    return {in_repo(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}


def unsettled(run, state, may_write=None):
    """What an end step's session still has to put right. Branches that it deleted are put back here."""
    a, root = state["end"], git_root(run.cwd)
    faults = []
    note_removed(run, state, a)
    gone, back = still_gone(a), put_back(run, a, a["start"])
    if elsewhere := [g for g in gone if g["branch"] != a["branch"]]:
        run.log(f"{a['stem']} removed what only the user may remove, so it was put back: " + as_list(elsewhere))
    if back:
        faults.append(f"Only the user may remove these, so bring them back with {back}:\n" + as_list(g for g in gone if g["branch"] == a["branch"]))
    if (here := run.git("branch", "--show-current")) != a["branch"]:
        faults.append(f"The checkout is on {here or 'no branch'}. Settle what is there, then go back to {a['branch']}.")
    changes, unlogged = changed_agreements(run, a, a["start"], "HEAD") if may_write is None else ({}, [])
    if changes := {path: what for path, what in changes.items() if path not in unlogged or path not in a.get("shown", [])}:  # what it was shown and left is the user's
        a["shown"] = [*a.get("shown", []), *unlogged]
        faults.append(UNAGREED.format(changes=as_text(changes, unlogged)) + "Where a fix needs the change, keep that fix off the run's branch and reopen its Issue with the question, as your rules say.")
    left = set(changed(root))
    if may_write is not None:
        left |= {*git(root, "diff", "--name-only", "-z", "--no-renames", a["start"], "HEAD", "--").split("\0")} - {"", *may_write}
    left -= {*users_edits(run, state, a)[1], *(may_write or [])}
    if a["answers"]:  # its session had its chance. What its log does not show it writing is the user's
        left -= {*by_hand(run, a, left)}
    if left := sorted(left):
        faults.append(("These changes are not committed:\n" if may_write is None else "A retro of the Autopilot applies nothing. These are changed all the same, so undo what you did there:\n") + "\n".join(left))
    return faults


def settle(run, state, faults):
    """Let the end step's session go on until `faults` finds nothing more."""
    a = state["end"]
    while found := faults():
        if a["answers"] == MAX_ANSWERS:
            a["answers"] = 0
            run.save(state)
            raise Fault(f"The {a['kind']} at the end of the run left this, and did not put it right in {MAX_ANSWERS} turns. Put it right in {git_root(run.cwd).as_posix()}, then run again.\n" + bullets(found))
        a["answers"] += 1
        run.log(f"{a['stem']}: the script check found {len(found)} faults, and they go back to the session")
        work(run, state, a, UNSETTLED + bullets(found))


def parts_of(run, a):
    """The parts of an end review's last message, each as the latest turn that has it gives it, and that message. The notes are those of every turn."""
    parts, said, notes = {}, "", []
    for n in range(1, a["turns"] + 1):
        said = (run.home / f"reports/{a['stem']}-turn-{n}.md").read_text(encoding="utf-8").strip()
        found = re.split(rf"^#+[ \t]*({'|'.join(PARTS)})[ \t]*:?[ \t]*$", said, flags=re.M)
        parts.update((name, text.strip()) for name, text in zip(found[1::2], found[2::2]))
        notes += [parts[FLAGGED]] if FLAGGED in found[1::2] and parts[FLAGGED].strip("-*`. ").lower() != "none" else []
    if notes:
        parts[FLAGGED] = "\n".join(notes)
    return {name: "" if text.strip("-*`. ").lower() == "none" else text for name, text in parts.items()}, said


def unasked(run, a):
    """The questions of the review that no open Issue holds. Nothing would wait for the user's answer."""
    said, issues = parts_of(run, a)[0].get(REOPENED, ""), read_issues(run.home.parent)
    asked = [order(num) for num in re.findall(r"^###[ \t]+(?:Issue[ \t]+)?`?(\d+(?:_\d+)?)\b", said, re.M)]
    if said and not any(order(i["num"]) in asked for i in issues):
        return [f"`## {REOPENED}` names no Issue, so nobody would be asked. Give the part again, with each question under `### <NN>`, the number of the Issue it holds up, or with \"none\"."]
    return [f"`## {REOPENED}` names {i['num']}, and its Status is {i['status']}. Reopen it on {a['branch']}, so that it waits for the user." for i in issues if i["done"] and order(i["num"]) in asked]


def base_match(num, failure, findings):
    """The reviewer judges whether every failure matches. Check its citations on both sides."""
    quotes = re.findall(rf"(?m)^- Base failure {num}: (.+)$", findings)
    if not quotes:
        return False
    try:
        report = Path(failure["report"]).read_text(encoding="utf-8")
        output = Path(failure["log"]).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return all(quote.strip() and quote in output and quote in report for quote in quotes)


def review_check(run, state, a):
    """A failed merge stays with the review until repaired, reopened or classified on the base."""
    pending = state.get("failed_checks", {})
    if not pending:
        return []
    findings = parts_of(run, a)[0].get(FINDINGS, "")
    closed = [i for i in read_issues(run.home.parent) if i["done"] and i["num"] in pending]
    if all(base_match(i["num"], pending[i["num"]], findings) for i in closed):
        return []
    record_sessions(run, state)
    failed = check_merged(run, state, a)
    run.save(state)
    return [f"The repo check still fails. Follow the review repair rules. {failed['line']}"] if failed else []


def end_review(run, state):
    a = state["end"]
    due_turn(run, state, a)
    # One that ends before it is done, for example while its reviewers work, has no parts yet. It is asked once.
    early = lambda: [] if a["answers"] or parts_of(run, a)[0] else [f"Your last message lacks its parts, from `## {FINDINGS}` on. Finish the review, then give them."]
    settle(run, state, lambda: unsettled(run, state) + early() + unasked(run, a) or review_check(run, state, a))
    run.end_job(a["stem"])
    parts, said = parts_of(run, a)
    # Without a part for findings, the whole message counts as one.
    findings = [parts.get(FINDINGS, said), *(f"- `{path}` changed during the review. Its log does not show it writing that, so it counts as your edit." for path in changed_agreements(run, a, a["start"], "HEAD")[0])]
    others, asked = re.search(r"^#{1,3}[ \t]+(?:Issue[ \t]+)?`?\d", parts.get(REOPENED, ""), re.M), []
    for i in read_issues(run.home.parent):
        about, stem = part_on(i["num"], parts.get(REOPENED, "")), i["path"].stem
        state["notes"] += notes_in(i["num"], "review", about)
        own_view = stem not in a["closed"] and wants_own_view(i["path"].read_text(encoding="utf-8"), state["aside"].get(stem))
        about = redact(about, branch_of(state, i)) if own_view else about
        asks = asks_in(about, branch_of(state, i), own_view)
        if stem in a["closed"] and not i["done"]:
            if not about:  # what the review says of another Issue is not this one's decision
                asks = asks_in("" if others else parts.get(REOPENED) or said, branch_of(state, i), question="What should happen with this Issue, which the end review reopened?" if others else "")
            reopen(run, state, i, about or parts.get(REOPENED) or said, asks)
        elif about and stem in state["aside"]:  # it waits with a question already
            entry = state["aside"][stem]
            record_question(state, entry, entry["question"] + f"\n\nThe end review asks about it too:\n\n{about}", [*kept_asks(entry, i), *asks])
        elif about and i["decision"]:  # never built, so no reply would reach a session
            findings.append(f"- On {i['num']}, which is a Decision ticket: {without_lines(about)}")
            asked += [(stem, ask) for ask in asks]
        elif about:
            reopen(run, state, i, about, asks, ASKS)
    record_sessions(run, state)
    state.pop("failed_checks", None)
    state["reviews"].append({"stem": a["stem"], "sessions": sessions_of(a), "findings": "\n".join(filter(None, findings)), "notes": parts.get(FLAGGED, ""), "asks": asked, "proposals": parts.get(PROPOSALS, "")})
    state.update(start=run.git("rev-parse", "HEAD"), end=None)
    run.save(state)
    run.log(f"{a['stem']} is done")


def part_on(num, said):
    """The text below an Issue's number, or ""."""
    each = re.split(r"^#{1,3}[ \t]+(?:Issue[ \t]+)?`?(\d+(?:_\d+)?)\b[^\n]*$", said, flags=re.M)
    return next((text.strip() for other, text in zip(each[1::2], each[2::2]) if order(other) == order(num)), "")


def kept_asks(entry, issue):
    """The decisions that a set-aside Issue waits for. A run from before they were saved has the question alone."""
    asks = [Ask(*ask) for ask in entry.get("asks", [])]
    return asks or asks_in(entry["question"], entry["branch"], wants_own_view(issue["path"].read_text(encoding="utf-8"), entry))


def reopen(run, state, issue, about, asks, text=REOPENS):
    """Set aside an Issue that the end review opened again or has a question about, so that a reply resumes it."""
    issue["model"], issue["reasoning"] = at_tier(read_tiers(run.cwd), issue["tier"])
    waited = state["aside"].get(issue["path"].stem)  # it was closed elsewhere before it had its answer
    a = state["built"].pop(issue["path"].stem, None) or waited or new_record(run, state, issue)
    unmerged = run.git("for-each-ref", "--format=%(refname:short)", f"--no-merged={state['branch']}", f"refs/heads/autopilot/{state['name']}").splitlines()
    kept = [b for b in unmerged if b.startswith(state["end"]["fixes"])]
    here = a["branch"] if a["branch"] in refs(run.cwd)[0] else state["branch"]
    question = text.format(kept=f" A repair that is not merged is on {', '.join(kept)}." if kept else "", said=about)
    if waited:
        question, asks = a["question"] + f"\n\n{question}", [*kept_asks(a, issue), *asks]
    else:
        a.update(ask=uuid.uuid4().hex, tip=run.git("rev-parse", here), kept=True, passed=False, stray="", gone=[], left=[], notes=[])
    record_question(state, a, question, asks)
    state["aside"][a["stem"]] = a
    run.log(f"{a['num']}: the end review {'reopened it' if text is REOPENS else 'asks about it'}, so it is set aside")


def end_retro(run, state):
    a = state["end"]
    due_turn(run, state, a)
    if a["picks"] is None:
        report = Path(a["report"]).read_text(encoding="utf-8").strip()
        got = run.ask("retro-pick", fill("pick.md", follow_ups=FOLLOW_UPS, report=not_the_users(report)), PICKS)
        a["picks"] = [*dict.fromkeys(got["picks"])][:3]
        picks = ", ".join(map(str, a["picks"])) or "none"
        run.log(f"retro: the Stand-in reviewer picked {picks}")
        work(run, state, a, fill("file.md", picks=picks, reason=not_the_users(got["reason"]), follow_ups=FOLLOW_UPS))
    marker = in_repo(run.home.parent / "retro-done.md")
    new = lambda: [p for p, was in retro_files(run).items() if a["had"].get(p) != was]

    def faults():
        named = newly_named(run, a)
        found = unsettled(run, state, {*a["had"], *retro_files(run), *named})
        still_open = [i["num"] for i in read_issues(run.home.parent) if not i["done"] and i["status"] != "wontfix" and not i["decision"]]
        filed = [p for p in new() if p != marker]
        said = "\n".join((run.home / f"reports/{a['stem']}-turn-{n}.md").read_text(encoding="utf-8") for n in range(1, a["turns"] + 1))
        # The latest line for a pick counts. Two picks may be evidence for one Issue, so counting files would not show a lost one.
        where = {int(n): rest for n, rest in re.findall(r"^[ \t*`-]*FILED (\d+):(.*)$", said, re.M)}
        if lost := [n for n in a["picks"] if not any(Path(p).name in where.get(n, "") for p in filed)]:
            found.append(f"No new or changed Issue in {FOLLOW_UPS}/ holds these picks: {', '.join(map(str, lost))}. File each one, and end your message with its line `FILED <number>: <path>`.")
        if len(filed) > len(a["picks"]):
            found.append(f"There are {len(filed)} new or changed Issues for {len(a['picks'])} picks. Keep only those of the picks:\n" + "\n".join(filed))
        if still_open and marker in new():
            found.append(f"The completion marker {marker} is written, though these build Issues are open: {', '.join(still_open)}. Put it back as it was before you, or delete it if there was none.")
        if not still_open and (why := ask_sessions("status", run.home.parent)).returncode:
            found.append(f"Every build Issue is done, and the completion marker {marker} does not count. Do step 8 of `retro` again. Its script says:\n{why.stdout.strip()}")
        if not found:
            try:
                commit(git_root(run.cwd), [*new(), *named], "Autopilot retro: file its findings")
            except Fault as refused:
                found.append(str(refused))
        return found
    settle(run, state, faults)
    run.end_job("retro")
    title = lambda p: re.search(r"^# +(.*)$|\Z", (git_root(run.cwd) / p).read_text(encoding="utf-8"), re.M)[1] or ""
    state["retro"] = {"sessions": sessions_of(a), "filed": [f"{title(p)}: `{p}`" for p in new() if p != marker]}
    state.update(start=run.git("rev-parse", "HEAD"), end=None)
    run.save(state)
    run.log("the retro is done")


def refresh_rundown(run, state):
    """Send the typed `rundown` command. It is asked for by its path, because a guarded refresh skips an effort that has no rundown.md."""
    effort = run.home.parent
    path = effort / "rundown.md"
    before = path.stat().st_mtime_ns if path.is_file() else 0

    def args():
        model, reasoning = at_tier(read_tiers(run.cwd), "light")
        return ["--model", model, "--effort", reasoning, "--permission-mode", "auto", *own_plugin(), *deny_file(run, "rundown", deny_rules(run, watch(run, state["branch"])))]
    for _ in range(3):
        turn = run.talk("rundown", f"/starterkit:rundown {from_here(run, effort)}", args)
        if path.is_file() and path.stat().st_mtime_ns > before:
            run.end_job("rundown")
            state["rundown"], state["rundown_due"] = statuses(read_issues(effort)), False
            run.save(state)
            run.log(f"the Rundown is at {path.as_posix()}")
            return
        run.log("rundown: the session wrote no rundown.md")
    raise Fault(f"The Rundown was not written in three tries.\nRaw output: {turn['raw']}")


ENDS = {"review": end_review, "retro": end_retro}
END_NAMES = {"review": "the end review", "retro": "the retro"}


# --- commands ----------------------------------------------------------------

def shown(path):
    """A path as the user can type it from here."""
    try:
        return Path(os.path.relpath(path)).as_posix()
    except ValueError:  # another drive
        return path.as_posix()


def scratch():
    """The nearest `.scratch/`, here or in a folder above."""
    return as_on_disk(next((f / ".scratch" for f in up(Path.cwd()) if (f / ".scratch").is_dir()), Path.cwd() / ".scratch"))


def find_effort(path):
    """The effort a path names, or None. A rundown.md names its folder and is never read."""
    for start in (Path.cwd(), scratch().parent):
        effort = as_on_disk(Path(os.path.abspath(start / path)))
        if effort.name == "rundown.md":
            effort = effort.parent
        if ".scratch" in effort.parts and ((effort / "issues").is_dir() or live(effort) != effort):
            return effort
    return None


def folders_with_issues(top):
    for folder, below, _ in os.walk(top):
        # A project saved as evidence has a `.scratch/` of its own, which is not this repo's work.
        below[:] = [d for d in below if d not in (".scratch", ".git")]
        if "issues" in below:
            yield Path(folder)


def unfinished(effort):
    """Whether this copy of the effort holds a run that has not finished."""
    return has_run(effort) and not saved(effort).get("finished")


def efforts():
    """Every effort that has an open build Issue or an unfinished run."""
    top = scratch()
    found = {e for e in folders_with_issues(top)
             if (not e.name.endswith("-follow-ups") or (e / "rundown.md").is_file())
             and any(not i["done"] and not i["decision"] for i in read_issues(live(e)))}
    # A run's worktree can hold an effort that this checkout lacks or shows as closed.
    root = git_root(top)
    for tree in worktrees(root)[1:]:
        copy = tree / top.relative_to(root)
        found |= {top / e.relative_to(copy) for e in folders_with_issues(copy) if unfinished(e) and live(top / e.relative_to(copy)) == e
                  and not source_news(e, saved(e))[1]}
    return sorted(found)


def show_efforts():
    found = efforts()
    if not found:
        print(f"No effort under {shown(scratch())} has an open build Issue.")
        return
    print("Efforts with open build Issues:")
    for n, effort in enumerate(found, 1):
        copy = live(effort)
        build, aside = survey(copy, read_tiers(base_of(copy)))
        print(f"  {n}  {shown(effort)}: {len(build)} to build, {len(aside)} to set aside{', run not finished' if unfinished(copy) else ''}")


def pick(path):
    """The effort a path names. For any other path, prints the list and returns None."""
    effort = find_effort(path)
    if not effort:
        print(f"{path} is not an effort with Issues.\n")
        show_efforts()
    return effort


def show_aside(aside):
    for i in aside:
        print(f"  {i['num']}  {i['title']}")
        for why in i["why"]:
            print(textwrap.indent(why, "      "))


def forecast(build, aside):
    """Use the same dependency closure as selection. Stems distinguish Issues sharing a number."""
    issues = sorted(build + aside, key=lambda i: (order(i["num"]), i["path"].stem))
    original = [i["path"].stem for i in issues if i["reviewed"]]
    other = {i["path"].stem: "Decision" if i["decision"] else i["status"] or "missing Status" for i in issues if not i["reviewed"]}
    unaided = [i["path"].stem for i in build if not needs_user_to_finish(i)]
    return {"original": original, "total": len(original), "unaided": unaided, "other": other}


def original_forecast(effort, state):
    """The chat saves the first forecast beside pending readings until the run has its own state."""
    if "forecast" in state:
        return state["forecast"]
    if worktrees(git_root(effort)):
        with suppress(FileNotFoundError):
            return json.loads((needs_folder(effort) / "forecast.json").read_text(encoding="utf-8"))


def show_forecast(first, state, issues):
    print(f"\nOriginal forecast if checks pass: {len(first['unaided'])}/{first['total']} unaided.")
    print("Original Issues: " + (", ".join(first["original"]) or "none"))
    print("Outside the original set: " + (", ".join(f"{name} ({why})" for name, why in first["other"].items()) or "none"))
    current = {i["path"].stem for i in issues if i["reviewed"]} | set(state.get("built", {}))
    if added := current.difference(first["original"]):
        print("Added since forecast: " + ", ".join(sorted(added)))


def plan(path, freeze=False):
    if not path:
        show_efforts()
        return 0
    effort = pick(path)
    if not effort:
        return 1
    copy = live(effort)
    untriaged, passed = not_triaged(copy)
    stale = {i["path"].stem for i, *_ in untriaged}
    build, aside = survey(copy, read_tiers(base_of(copy)), stale=stale)
    print(f"Effort: {shown(effort)}")
    if has_run(copy):
        print(f"Its run's worktree, which these Issues are read from: {run_folder(effort).as_posix()}")
        news, shipped = source_news(copy, saved(copy))
        if news:
            print(f"\n{news}")
        if shipped:
            return 0
    judged = {}
    state = saved(copy)
    if state.get("grant") == grant_version():
        print("Grant already accepted for this run.")
    if freeze and (untriaged or unread(copy, stale)[0]):
        raise Fault("Finish triage and the needs review before freezing the forecast. See `plan` for the Issues.")
    if request := state.get("request"):
        print("\n" + (f"Your answer to the run's request {request['id']} is stored, and the next `run` takes it up." if replies(copy, {"ask": request["id"]}) else waits_on_request(copy).strip() + " Until then it starts no Issue.")
              + " The new commits on its source branch are not counted here.")
    known = {(stem, text) for stem, kept in state.get("doubts", {}).items() for text in kept} | {(one["stem"], one["text"]) for one in state.get("cleared", []) if one["commit"]}  # one that the user put back is kept
    before = len(build)
    if due := [(i, one) for i in build + aside for one in i["suspects"] if (i["path"].stem, one["text"]) not in known]:
        with tempfile.TemporaryDirectory(prefix="autopilot-plan-") as home:
            try:
                judged = judge_dependencies(Preview(Path(home), base_of(copy)), due)
            except (Fault, OSError) as fault:
                print(f"\nThe dependencies that may be obsolete could not be checked, so each of them stands: {str(fault).splitlines()[0]}")
        build, aside = survey(copy, read_tiers(base_of(copy)), judged, stale)
    first = original_forecast(copy, state)
    if freeze and not first:
        first = forecast(build, aside)
        put(needs_folder(copy) / "forecast.json", json.dumps(first).encode("utf-8"))
    if first:
        show_forecast(first, state, build + aside)
    if cleared := [{**one, "text": text} for (_, text), one in judged.items() if one["cleared"]]:
        print(f"Reachable before clearance: {before}. Additional Issues: {len(build) - before}.")
        print(f"\nWould clear on the run's branch, as it has proof: {len(cleared)}")
        for one in cleared:
            print(textwrap.indent(cleared_text(one), "  "))
    show_triage(build + aside)
    print(f"\nWould build, one at a time: {len(build) or 'nothing'}")
    for i in build:
        print(f"  {i['num']}  {i['title']} ({i['model']}, {i['reasoning']})")
        if i["desktop_actions"]:
            print("    Independent work only. The Desktop check needs you:")
            print(textwrap.indent(bullets(i["desktop_actions"]), "    "))
        if i["later"]:
            print("    Independent work only. Later, before completion:")
            print(textwrap.indent(bullets(i["later"]), "    "))
    print(f"\nWould set aside: {len(aside) or 'nothing'}")
    show_aside(aside)
    show_readings(sorted(build + aside, key=lambda i: order(i["num"])))
    if passed:
        print(f"\nStill not triaged, because a session was asked twice and said nothing of it: {', '.join(i['num'] for i in passed)}. It is asked again once the Issue or a file that it names changes.")
    if untriaged:
        print(f"\nNot triaged yet: {', '.join(i['num'] for i, *_ in untriaged)}. `triage {shown(effort)}` has one session review them.")
    new, lost = unread(copy, stale)
    if lost:
        print(f"\nStill unknown, because a session read it and said nothing of it: {', '.join(i['num'] for i in lost)}. Its own session asks when it needs you.")
    if new:
        print(f"\nNot read yet for what they need from you: {', '.join(i['num'] for i in new)}. `needs {shown(effort)}` has one session read them.")
    return 0


def before_a_run(path, work=None, *, freeze=False):
    """Review Issues or freeze the forecast while no run is active. Neither changes an Issue."""
    effort = pick(path)
    if not effort:
        return 1
    copy = live(effort)
    if not worktrees(git_root(copy)):
        raise Fault(f"{shown(effort)} is not in a Git repo, and a run needs branches.")
    run = Attended(needs_folder(copy), base_of(copy))
    with scratch_lock(copy):
        held = run.lock()
    with held:
        at_work = has_run(copy) and Run(copy / "autopilot", base_of(copy)).lock()  # a run does this itself, so neither starts beside the other
        try:
            if freeze:
                return plan(path, freeze=True)
            if said := work(run, copy):
                print(said)
        finally:
            if at_work:
                at_work.close()
    print()
    return plan(path)


def triage_effort(run, copy):
    """Have the Issues reviewed that wait for triage, and those whose question something new could settle."""
    if not has_run(copy) and (hidden := ignored(copy)):
        raise Fault(HIDDEN + "\n".join(f"- {path}" for path in hidden))
    if may_need_triage(copy):
        with snapshot(copy) as folder:
            if due := due_for_triage(folder, copy, decisions(copy), left_out(copy, LEFT_OUT))[0]:
                return review_issues(run, copy, due, folder)
    return "No session was needed: no Issue in this copy waits for triage, and nothing new bears on an open question."


def read_effort(run, copy):
    """Have the Issues read of which nobody knows what they need from the user."""
    if new := unread(copy)[0]:
        return read_needs(run, copy, new)
    return "No session was needed: each open build Issue that is ready says what it needs from you, or was read before."


def spend(args):
    from decimal import Decimal, DecimalException
    data = json.loads(typed_words(), parse_float=Decimal, parse_int=Decimal)
    if not isinstance(data, dict):
        raise Fault("Supply one spending request.")
    path = Path(args.ticket).resolve()
    effort = path.parents[1]
    try:
        with scratch_lock(effort):
            code, result = spending.apply(needs_folder(effort), read_issue(path), args.attended, args.action, data, put)
    except (needs.Refused, DecimalException) as error:
        code, result = 3, {"hold": str(error)}
    print(json.dumps(result))
    return code


def attended(paths, save):
    """The attended builder selects by spec and marks just its own integration checkout."""
    issues = [read_issue(Path(path).resolve()) for path in paths]
    efforts = {i["path"].parents[1] for i in issues}
    if len(efforts) != 1 or any(not i["reviewed"] for i in issues):
        raise Fault("Select open ready build Issues in one Effort.")
    effort = efforts.pop()
    home = needs_folder(effort) / "attended"
    if save:
        with scratch_lock(effort):
            print(answers.save(home, issues, answers.parse(typed_words()), put, attended=True))
    private = answers.records(home)
    for i in issues:
        early, (desktop, deferred) = answers.split_requests(i)
        for action in desktop:
            print(f"{i['path'].stem} Desktop check before completion: {action}")
        for request in deferred:
            print(f"{i['path'].stem} Later, before completion: {request}")
        met = dict(answers.available(home, private, early))
        prefix = i["path"].stem + ":reply:"
        later = {k: answers.record_path(home, v) for k, v in private.items() if k.startswith(prefix)}
        for key, path in later.items():
            if path:
                print(f"{key} Private answer: {path.as_posix()}")
        if save and (met or any(later.values())) and answers.marker(i["path"]):
            print(f"Marked {i['path'].name}")
        for key, (ask, _) in early.items():
            if key in met:
                print(f"{key} Private answer: {met[key].as_posix()}")
            else:
                status = answers.waiting(answers.matching(private, key, ask))
                print(f"{key} {status}: {ask}")
    return 0


def cleanup(path):
    """Ship owns this Effort's private metadata and the ignored state on its run worktree."""
    effort = Path(path).resolve()
    root = git_root(effort)
    if effort.parent.name != ".scratch" or not effort.is_dir() or not worktrees(root):
        raise Fault("Name one Effort folder under .scratch in this repository.")
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    with scratch_lock(effort):
        return remove_private(effort, root, common)


def remove_private(effort, root, common):
    private = needs_folder(effort)
    tree = run_folder(effort)
    home = tree / effort.relative_to(root) / "autopilot"
    targets = []
    if private.exists():
        if private.resolve() != common / "autopilot" / run_name(effort):
            raise Fault("Private Scratch points elsewhere.")
        targets.append(private)
    if home.exists():
        if (tree not in worktrees(root) or home.resolve() != home or not has_run(home.parent)
                or saved(home.parent).get("name") != run_name(effort) or git(tree, "ls-files", "--", in_repo(home))):
            raise Fault("Cannot verify ownership of the run worktree's Scratch.")
        targets.append(home)
    for target in targets:
        Run(target, None).lock().close()
    for target in targets:
        shutil.rmtree(target)
    print(f"Removed private run Scratch for {effort.name}.")
    return 0


def answer_early(run, copy):
    issues = with_triage(copy, read_issues(copy))
    add_readings(copy, issues)
    with scratch_lock(copy):
        return answers.save(run.home, issues, answers.parse(typed_words()), put)


def correct(path, num):
    """Put the user's correction in place of what a model read of an Issue. A run writes it before it picks the next Issue."""
    effort = pick(path)
    if not effort:
        return 1
    copy = live(effort)
    issues = [i for i in with_triage(copy, read_issues(copy)) if i["path"].stem == num or re.fullmatch(r"\d+(?:_\d+)?", num) and order(i["num"]) == order(num)]
    if len(issues) != 1:
        raise Fault(f"{num} names {len(issues)} Issues in {shown(copy)}." + (f" Name one by its file: {', '.join(i['path'].stem for i in issues)}" if issues else ""))
    add_readings(copy, issues)
    issue = issues[0]
    if not issue["reviewed"] or issue["read"] is None:
        raise Fault(f"No model read what {issue['num']} needs, or it is not open and ready, so there is nothing to correct.")
    if (active := saved(copy).get("active")) and active["stem"] == issue["path"].stem:
        raise Fault(f"{issue['num']} is being built, so a correction would reach nobody. Its session asks when it needs the user, and a reply then settles it.")
    try:
        items = needs.as_corrected(sys.stdin.buffer.read().decode("utf-8-sig"))
    except (needs.Refused, UnicodeDecodeError) as refused:
        raise Fault(str(refused))
    with scratch_lock(copy):
        put_reading(copy, issue, items, corrected=True)
    print(f"Stored. The run writes it into {issue['num']} on its own branch before it picks the next Issue:\n\n" + needs.listing([(f"{issue['num']} {issue['title']}", items)]))
    return 0


def run_effort(effort, once=False):
    run, held = open_run(effort)
    run.woke = lambda: look_after_wait(run)
    shipped = False
    try:
        if WINDOWS:
            run.log("Windows accepted the request to keep the PC awake" if stay_awake() else "Windows refused the request to keep the PC awake, so it may go to sleep")
        else:
            run.log("process cleanup and keep-awake are both off, because they work on Windows only")
        wait = run.waits_for()  # the one in which the last run was killed
        (run.home / "waiting").unlink(missing_ok=True)
        stop_if_shipped(run)
        if wait and wait["until"] > clock():
            run.wait_until(wait["until"], wait["why"])
        while True:
            # A reply that was stored since the last look found the run active, so nobody else goes on with it.
            try:
                code, over, ended = go_on(run, effort, once)
                held.close()
                if over or not any(i["entry"] for i in survey(run.home.parent, read_tiers(run.cwd))[0]):
                    break
            except SourceStop as stop:
                code, ended = stop.code, str(stop)
                run.end_job("the last step")
                if code and run.git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode:  # a merge that waits for the user is left alone
                    renew_rundown(Attended(run.home, run.cwd))  # the user is asked at once, so no usage limit is waited out here
                    stop_if_shipped(run)  # which may have happened meanwhile
                held.close()
                state = run.load()
                request = state.get("request")
                if not request or state["paused"] != request["text"] or not replies(run.home.parent, {"ask": request["id"]}):
                    raise
            try:
                with scratch_lock(effort):
                    if not has_run(run.home.parent):
                        raise Fault("This run's Scratch was removed.")
                    held = run.lock()
            except Active:
                break
    except SourceStop as stop:
        held.close()
        code, ended, shipped = stop.code, str(stop), not stop.code
    except Fault as fault:
        report(run, effort, f"A fault ended the run: {fault}")
        fault.args = ("",)  # the report has it
        raise
    report(run, effort, ended, shipped)
    return code


def go_on(run, effort, once):
    """Build one Issue after another, then take the end steps. Returns the exit code, whether the user asked for the run to end here, and how it ended.
    A run that ends before the end steps still renews the Rundown when triage has changed a Status or the source has brought an Issue."""
    code, over, ended = build_all(run, effort, once)
    if run.load().get("failed_checks"):
        return 1, True, "A merged repo check failed. Run again without --once to complete review and repairs."
    renew_rundown(run)
    return code, over, ended


def renew_rundown(run):
    """Make the Rundown again when triage has changed a Status or the source has brought an Issue, and no end step has made it since. A failure is left to the next run, since the work itself is done."""
    state = run.load()
    if state.get("rundown_due"):
        run.job = run.job or Job()
        try:
            refresh_rundown(run, state)
        except Fault as fault:
            run.end_job("rundown")
            run.log(f"the Rundown does not have the latest Issues yet, and the next run makes it again: {fault}")


def waiting_for_user(aside):
    """The numbers of the Issues with a question or an approval that is outstanding. What the user need only supply for a later run does not count at a stop they asked for."""
    return [i["num"] for i in aside if i["entry"] or i["doubts"] or i["prerequisite"] is False or any(ask.startswith(CAP) for ask in i["early"])]


def build_all(run, effort, once):
    state = run.load()
    stop_closed(run, state)
    while True:
        if not run.job:  # one for each Issue and end step. It ends a session that this script started, even when the script is killed
            run.job = Job()
            if run.job.failed:
                run.log(f"process cleanup is off for the next session: {run.job.failed}")
        if state["end"]:
            build, aside = survey(run.home.parent, read_tiers(run.cwd))
            if once or run.at_stop(build):
                return 3 if waiting_for_user(aside) else 0, True, f"Nothing was done, because {END_NAMES[state['end']['kind']]} is not finished. `run` goes on with it."
            ENDS[state["end"]["kind"]](run, state)
            continue  # what the user did meanwhile may let another Issue be built
        if not state["active"]:
            issue, aside, last = choose(run, state)
            if last:
                return 3 if waiting_for_user(aside) else 0, True, f"Stopped, because no open Issue numbered {last} or lower can still be built. `run` goes on from here."
            if not issue:
                if not once and (wait_for_replies(run, state, aside) or end_step(run, state, aside)):
                    continue
                break
            if run.let_reset(f"before {issue['num']}"):
                continue  # what the user edited meanwhile may change the choice
            state["finished"] = False
            clear_rundown(run, state)
            (go_back if issue["entry"] else begin)(run, state, issue)
        a = state["active"]
        passed = finish(run, state)
        if once:
            build, aside = survey(run.home.parent, read_tiers(run.cwd))
            run.at_stop(build)
            waits = waiting_for_user(aside)
            return 3 if waits else 0, True, f"{a['num']} {a['title']} " + ("is built" if passed else "needs you") + ", and `--once` ends the run there." + (f" Needs you: {', '.join(waits)}." if passed and waits else "")
    if aside:
        return 3, False, "Needs you. Nothing more can be built until you settle what is set aside."
    if left_by_closed(run, state, read_issues(run.home.parent)):
        return 3, False, f"Every Issue is closed, but \"{LEFT}\" below still needs you."
    state["finished"] = not once
    run.save(state)
    return 0, False, "Every Issue is closed."


LEFT = "Left by closed Issues"  # a heading of the report


def marked(effort):
    """Whether the retro's completion marker counts."""
    return (effort / "retro-done.md").is_file() and not ask_sessions("status", effort).returncode


def old_copies(effort, branch):
    """The files that the user's checkout holds uncommitted and that the run's branch changed as well."""
    root = git_root(effort)
    theirs = git(root, "diff", "--name-only", "-z", "--no-renames", f"HEAD...refs/heads/{branch}", "--").split("\0")
    return [p for p in changed(root) if p in theirs]


def outstanding(effort, state, aside, left):
    """What only the user can decide now, the riskiest first, each on one line."""
    found = []
    add = lambda name, *asks: found.extend((name, Ask(*ask)) for ask in asks)
    request = state.get("request")
    if (why := state.get("paused")) and not (request and why == request["text"] and replies(effort, {"ask": request["id"]})):  # an answer that is stored waits for the next run alone
        if request and (files := ", ".join(f"`{path}`" for path in re.findall(r"^### \d+\. `(.*)`$", why, re.M))):
            asked = " ".join(dict.fromkeys(re.findall(r"^\*\*To decide:\*\* (.*)$", why, re.M)))
            question = " ".join(one for one in sentences(asked) if one != recommended_in(asked)) or asked  # one sentence can hold both
            add(f"The run itself, request `{request['id']}`", ("high", question, f"both sides of {files}, which `status` shows",
                                                               "no further Issue starts until this is settled, and a wrong side loses the other one's work", recommended_in(asked) or "keep what both sides need, since no proof was found that either may go"))
        else:
            add("The run itself", ("high", "How should the run go on?", why.split("\n\n")[0], "no further Issue starts until this is settled", "what `status` says to do"))
    for i, lines in left:
        add(f"{i['num']} {i['title']}", *(("high", "Do you want this as it is now?", line, "the run's branch holds it without your word, and so will what you merge", "undo it unless it is yours") for line in lines))
    for i in aside:
        if i["status"] == "wontfix":
            continue
        name, path, before = f"{i['num']} {i['title']}", f"`{from_effort(effort, i['path'])}`", len(found)
        if i["pending"]:
            add(name, *dict.fromkeys(kept_asks(i["entry"], i)))
        if i["decision"]:
            add(name, *(ask for r in state["reviews"] for stem, ask in r.get("asks", []) if stem == i["path"].stem))
            if len(found) == before:
                add(name, ("low", "How do you settle this Decision ticket?", path, "what depends on it stays open until then", "settle it before the next run"))
            continue
        add(name, *(("medium", question, f"`Blocked by` in {path}", "taken out too early, it builds on work that is not there", "keep it until you know that it is met") for question in i["doubts"]))
        if i["status"] == short_review.OPEN:
            add(name, ("low", " ".join(i["questions"]) or "What does it still need?", f"its Status is {i['status']} in {path}", WAITS, "answer it before the next run"))
        for ask in i["early"]:
            cap = ask.startswith(CAP)
            asks = "Do you approve this?" if cap else "What is your verdict?" if ask.startswith("**Verdict**") else "Can you give this?"
            words = re.sub(r"\s*Independent judgment:\W*\w+\.?|\*\*", "", ask)
            add(name, ("medium" if cap else "low", f"{asks} {words}", f"what it asks of you in {path}", "it allows what only you may allow, up to that cap" if cap else WAITS,
                       WITHHELD if OWN_VIEW.search(ask) else "approve only as much as you want used, since nothing is without your word" if cap else "answer it before the next run"))
        if i["held"] and len(found) == before:  # by a Status, a tier, an unapproved Prerequisite or a branch that is in use
            add(name, ("low", "Can you clear what holds it?", "; ".join(i["why"]), WAITS, "put that right, then run again"))
    if not found:  # a rejected Issue or a circle of blockers alone still keeps the effort open
        for i in aside:
            add(f"{i['num']} {i['title']}", ("low", "Can you clear what holds it?", "; ".join(i["why"]), WAITS, f"put that right, or close `{from_effort(effort, i['path'])}`, then run again"))
    found.sort(key=lambda one: RISKS.index(one[1].risk))  # by number within a risk, as they came in
    ended = lambda text: text if text.endswith(("?", ".", "!")) else text + "."
    return [f"- **{ask.risk.capitalize()} risk** {name}: " + " ".join(ended(needs.flat(part)) for part in (ask.question, f"Evidence: {ask.evidence}", f"Risk: {ask.loss}", f"Recommended: {ask.pick}")) for name, ask in found]


def from_effort(effort, path):
    return path.relative_to(base_of(effort)).as_posix()


def as_markdown(said):
    """A listing for the terminal as a list of the report."""
    return "\n".join("- " + line if not line.startswith(" ") else line if line.startswith("  - ") else f"  - {line.strip()}" for line in said.splitlines())


TIED = re.compile(r"^[-*+][ \t]+[*`_]*(\d+(?:_\d+)?)[*`_]*,[ \t]*(build|merge|fix|review)((?:,[ \t]*finding[ \t]+\d+)?)[*`_]*:[*`_]*[ \t]*(.+)$")  # a finding or note with its Issue, as end-review.md asks


def flagged_notes(state, issues):
    """The unfixed findings and the flagged notes of the run, as two lists of lines. A copy on the same Issue adds only its source, and a finding that is also a note stays a finding.
    Nothing but spacing and a last full stop may differ in a copy, since `-x` and `-X` are two things. A line that names no Issue is kept as it stands."""
    titles, seen = {order(i["num"]): i["title"] for i in issues}, {}

    def add(to, num, by, text):
        text = " ".join(text.split())
        key = order(num), text.rstrip(".")
        if key not in seen:
            seen[key] = {"num": num, "by": [], "text": text}
            to.append(seen[key])
        if by not in seen[key]["by"]:
            seen[key]["by"].append(by)

    def add_lines(to, said):
        above, items = "", []  # `above` is the Issue and source in a line that only introduces the list below it
        for line in re.sub(r"\n[ \t]+(?![-*+][ \t]|\d+[.)][ \t])(?=\S)", " ", said).splitlines():  # a wrapped item as one line
            nested = re.match(r"[ \t]+(?:[-*+]|\d+[.)])[ \t]+(.*)", line)
            if above and not line.strip():
                continue
            if nested and above:
                items.append(f"- {above}: {nested[1]}")
            elif nested and items and not TIED.match(line.strip()):
                items[-1] += f" {nested[1]}"  # a detail
            else:
                head = TIED.match(line.rstrip(" \t*_`") + " x")
                head = head if head and head[4] == "x" else None
                above = f"{head[1]}, {head[2]}{head[3]}" if head else ""
                items += [] if above else [line.strip() if nested else line]
        for line in items:
            if tied := TIED.match(line):
                add(to, tied[1], tied[2] + (f", {' '.join(tied[3].strip(', ').split())}" if tied[3] else ""), tied[4])
            elif not (re.match(r"[-*+][ \t]", line) and line in to):
                to.append(line)
    findings, notes = [], []
    for r in state["reviews"]:
        add_lines(findings, r["findings"])
    workers = [*records(state), *([state["active"]] if state["active"] else [])]
    for note in [*state["notes"], *(note for a in workers for note in a["notes"])]:  # those of an Issue that passed are in both
        to = ", ".join(re.findall(r"\d+(?:_\d+)?|all", note["to"]))
        add(notes, note["from"], note.get("by", "build") + (f", for {to}" if to else ""), note["text"])
    for r in state["reviews"]:
        add_lines(notes, r.get("notes", ""))
    shows = lambda one: one if isinstance(one, str) else f"- {one['num']} {titles.get(order(one['num']), '')}".rstrip() + f" ({'; '.join(one['by'])}): {one['text']}"
    notes = sorted((one for one in notes if one), key=lambda one: (isinstance(one, str), [] if isinstance(one, str) else order(one["num"])))
    return [*map(shows, findings)], [*map(shows, notes)]


def without_lines(text):
    """The text of a question without the lines that the report gives elsewhere."""
    return re.sub(r"\n{3,}", "\n\n", NOTE.sub("", ASK_LINE.sub("", one_line_each(text)))).strip()


def report(run, effort, ended, shipped=False):
    """Print and save what the user comes back to. Of an effort that has `shipped`, the run's copy is old, so what is open in it is not offered."""
    state, copy = run.load(), run.home.parent
    try:
        tiers = read_tiers(run.cwd)
    except Fault:  # which `ended` tells of
        tiers = {}
    build, aside = survey(copy, tiers)
    old_open = build + aside if shipped else []
    if shipped:
        build = aside = []
    held, waiting = [i for i in aside if i["held"]], [i for i in aside if not i["held"]]
    issues = read_issues(copy)
    elsewhere = closed_on_source(run, state, issues)
    name = lambda i: f"{i['num']} {i['title']}"
    left = left_by_closed(run, state, issues)
    text = [f"# Autopilot report: {shown(effort)}", "## Needs you\n\n" + ("\n".join(outstanding(copy, {} if shipped else state, aside, left)) or "none"), f"## How it ended\n\n{ended}",
            f"- The run's worktree: `{git_root(copy).as_posix()}`\n- Its branch: `{state['branch']}`\n- This report: `{(run.home / 'report.md').as_posix()}`"]

    def part(title, lines, none="none"):
        text.append(f"## {title}\n\n" + ("\n".join(lines) or none))
    if state.get("repo_checks"):
        part("Repo checks", [f"- {line}" for line in state["repo_checks"]])
    part("Built", [f"- {name(i)}" for i in merged(run, state, issues, state["base"]) if i["done"] and i not in elsewhere])
    if elsewhere:
        part("Closed on the source branch", [f"- {name(i)}" for i in elsewhere])
    if old_open:
        part("Open in this old copy only", [f"- {name(i)}" for i in old_open])
    part("Set aside", ["\n\n".join(f"### {name(i)}\n\n" + without_lines("\n".join(i["why"])) for i in held)] if held else [])
    if any(i["entry"] for i in held):
        text.append(f"Answer an Issue that a session has asked about by its number: `reply {shown(effort)} <NN> -`, with your words on standard input.")
    if state.get("cleared"):
        part("Cleared dependencies", [f"- {cleared_text(one)}" for one in state["cleared"]])
    if state.get("conflicts"):
        part("Settled source conflicts", [f"- {line}" for line in state["conflicts"]])
    if said := triaged_by_run(state, issues):
        part("Triaged", [f"What a model at the `standard` tier decided. The Issues have it in full.\n\n{as_markdown(said)}"])
    if left:
        part(LEFT, [f"- {name(i)}: {line}" for i, lines in left for line in lines])
    part("Still blocked", [f"- {name(i)}: {', '.join(i['why'])}" for i in waiting])
    if said := needs.listing([(name(i), i["read"]) for i in issues if i["read"] is not None]):
        part("Needs that a model read", [as_markdown(said)])
    if build:
        part("Not built yet", [f"- {name(i)}" for i in build])
    reviews, retro = state["reviews"], state["retro"]
    later = "The end review has not run yet." if not reviews else "none"
    findings, notes = flagged_notes(state, issues)
    part("Flagged notes", notes)
    part("Unfixed review findings", findings, later)
    part("Proposed Follow-up tickets", [r["proposals"] for r in reviews if r["proposals"]], later)
    part("Filed retro findings", [f"- {filed}" for filed in retro["filed"]] if retro else [], "none" if retro else "The retro has not run yet.")
    taken_in = git(run.cwd, "branch", "--merged", state["branch"], "--format=%(refname:short)").splitlines()
    ours = git(run.cwd, "for-each-ref", "--format=%(refname:short)", f"refs/heads/autopilot/{state['name']}").splitlines()
    part("Kept branches", [f"- `{b}`" + ("" if b == state["branch"] else " (merged)" if b in taken_in else " (not merged)") for b in ours])
    sessions = [(name(a), sessions_of(a)) for a in records(state)] + [(f"End review {n}", r["sessions"]) for n, r in enumerate(reviews, 1)]
    part("Retro references", [f"- {who}: {', '.join(f'`{one}`' for one in ids)}" for who, ids in sessions if ids])
    if any(ids for _, ids in sessions) and not shipped:
        by_hand_now = f"\n\n```\n/starterkit:retro {shown(effort)}\n```"
        text.append("The retro is done, and its marker counts." if marked(copy) else ("The retro has run, but it does not count, because an Issue is open, has changed since or names a session that it did not cover." if retro else "No retro has run.")
                    + " Once every Issue is closed and the run's branch is merged, you can run one by hand:" + by_hand_now)
    if old := old_copies(effort, state["branch"]):
        text.append(f"## Before you merge\n\nYour checkout, `{git_root(effort).as_posix()}`, still holds your old uncommitted copies of these files. The run's branch has them with what the run changed, "
                    "and Git refuses to merge that branch over yours. Put yours away first, for example with `git stash push --include-untracked -- <path>...`. "
                    "Look through them before you drop them, because an edit you made there after the run started is not on its branch.\n\n" + "\n".join(f"- `{p}`" for p in old))
    text = "\n\n".join(text) + "\n"
    put(run.home / "report.md", text.encode("utf-8"))
    print("\n" + text, flush=True)


def with_run(path):
    """The run's copy of the effort a path names, or None after printing the list of efforts."""
    effort = pick(path)
    if effort and not has_run(live(effort)):
        raise Fault(f"{shown(effort)} has no run yet. Start one with `run`.")
    return effort and live(effort)


def status(path):
    copy = with_run(path)
    if not copy:
        return 1
    run, state = Run(copy / "autopilot", base_of(copy)), saved(copy)
    news, shipped = source_news(copy, state)
    a = state["active"]
    end = state["end"] and END_NAMES[state["end"]["kind"]]
    middle = f"{a['num']} {a['title']}" if a else end
    try:
        run.lock().close()
        now = f"No run is active. The last one ended in the middle of {middle}, and `run` goes on with it." if middle and not shipped else "No run is active."
    except Active:
        now = f"Building now: {a['num']} {a['title']}, on {a['branch']}" if a else f"At the end now: {end}" if end else "A run is active, between two steps."
        if a:
            now += f"\nIts session commits in that folder too. If {a['num']} is set aside, only your edits to other Issues, specs and docs there count for the next Issue."
    if last := run.last_number():
        now += f"\nIt ends once no open Issue numbered {last} or lower can still be built."
    print(f"The run's worktree: {git_root(copy).as_posix()}\nIts branch: {state['branch']}\n{now}")
    if state.get("paused") and not shipped:
        print(f"\nThe choice of the next Issue is paused. {state['paused']}")
        if (request := state.get("request")) and replies(copy, {"ask": request["id"]}):
            print(f"\nYour answer to request {request['id']} is stored, and the run takes it up " + ("before it picks an Issue." if state["paused"] == request["text"] else "once that is settled."))
        elif request and state["paused"] != request["text"]:
            print(f"\n{waits_on_request(copy).strip()}")
    elif news:
        print(f"\n{news}")
    if elsewhere := closed_on_source(run, state, read_issues(copy)):
        print("\nClosed on the source branch: " + ", ".join(f"{i['num']} {i['title']}" for i in elsewhere))
    for i, lines in left_by_closed(run, state, read_issues(copy)):
        print(f"\n{i['num']} {i['title']} is closed, but it left this for you:\n{bullets(lines)}")
    if state.get("cleared"):
        print("\nCleared dependencies:\n" + "\n".join(f"- {cleared_text(one)}" for one in state["cleared"]))
    if state.get("conflicts"):
        print("\nSettled source conflicts:\n" + bullets(state["conflicts"]))
    if said := triaged_by_run(state, read_issues(copy)):
        print("\nTriaged:\n" + textwrap.indent(said, "  "))
    build, aside = ([], []) if shipped else survey(copy, read_tiers(base_of(copy)))
    if not shipped and (first := original_forecast(copy, state)):
        show_forecast(first, state, build + aside)
    if replied := [f"{i['num']} {i['title']}" for i in build if i["entry"]]:
        print(f"Replied to, and next to resume: {', '.join(replied)}")
    print(f"\nSet aside: {len(aside) or 'nothing'}")
    show_aside(aside)
    show_readings(sorted(build + aside, key=lambda i: order(i["num"])))
    print("\nLatest log lines:")
    print("\n".join((run.home / "log.md").read_text(encoding="utf-8").splitlines()[-10:]))
    return 0


def resume(path):
    """End the wait of the run that is active. That run does the rest."""
    copy = with_run(path)
    if not copy:
        return 1
    run = Run(copy / "autopilot", base_of(copy))
    try:
        run.lock().close()
    except Active:
        if wait := run.waits_for():
            (run.home / "waiting").unlink(missing_ok=True)
            print(f"The wait is over, and the run goes on within seconds. It waited for: {wait['why']}\nIf the usage limit is still used up, it waits again.")
            return 0
        raise Fault("The run is at work, so there is no wait to end.")
    raise Fault("No run is active, so there is no wait to end." + (waits_on_request(copy) or " Start it with `run`."))


def stop_after(path, num):
    copy = with_run(path)
    if not copy:
        return 1
    known = {order(i["num"]) for i in read_issues(copy)}
    if not re.fullmatch(r"\d+(?:_\d+)?", num) or order(num) not in known:
        raise Fault(f"{num} is not the number of an Issue in {shown(copy)}.")
    put(copy / "autopilot/stop-after", num.encode("utf-8"))
    print(f"The run ends once no open Issue numbered {num} or lower can still be built. A later `run` goes on.")
    return 0


def typed_words():
    """The user's words, from standard input."""
    try:
        words = sys.stdin.buffer.read().decode("utf-8-sig")  # a shell may put a mark in front that the user never typed
    except UnicodeDecodeError:
        raise Fault("The reply is not UTF-8 text, so nothing was passed on.")
    if not words.strip():
        raise Fault("The reply is empty, so nothing was passed on.")
    return words


def waits_on_request(copy):
    """The request of the run itself that is outstanding, for the user, or ""."""
    request = saved(copy).get("request")
    return f" The run itself waits for your answer to request {request['id']}: `reply {copy.relative_to(base_of(copy)).as_posix()} run {request['id']} -`." if request else ""


def reply_run(path, ident):
    """Store the user's words for the run's own request, a conflict with its source. Only the one that is outstanding takes any. Then go on as `reply` does."""
    copy = with_run(path)
    if not copy:
        return 1
    words, request = typed_words(), saved(copy).get("request")
    if not request or request["id"] != ident:
        raise Fault(f"No request {ident} is outstanding, so nothing was passed on." + (waits_on_request(copy) or " The run waits for no answer of its own."))
    with scratch_lock(copy):
        if (saved(copy).get("request") or {}).get("id") != ident:
            raise Fault("This request is no longer outstanding.")
        put(copy / f"autopilot/replies/{ident}-{time.time_ns()}.txt", words.encode("utf-8"))
    try:
        return run_effort(pick(path))
    except Active:
        print("Stored. A run that is at work takes it up before it picks the next Issue. If that one stops first, or only a triage is at work, the next `run` does.")
        return 0


def reply(path, num):
    """Store the user's words for one set-aside Issue. Then go on with the run, unless it is active and takes them up itself."""
    copy = with_run(path)
    if not copy:
        return 1
    words = typed_words()
    waiting = list(saved(copy)["aside"].values())
    asked = [a for a in waiting if a["stem"] == num or re.fullmatch(r"\d+(?:_\d+)?", num) and order(a["num"]) == order(num)]
    if len(asked) > 1:
        raise Fault(f"{num} names {len(asked)} set-aside Issues. Name one by its file: {', '.join(a['stem'] for a in asked)}")
    if not asked and any(stem == num or re.fullmatch(r"\d+(?:_\d+)?", num) and order(re.match(r"\d+(?:_\d+)?", stem)[0]) == order(num) for stem in saved(copy).get("doubts", {})):
        raise Fault(f"{num} waits on a dependency, not on a reply. Take it out of `Blocked by` in the Issue under {(copy / 'issues').as_posix()} once it may go, then run again.")
    if not asked and (open_ones := [i for i in read_issues(copy) if i["questions"] and i["status"] == short_review.OPEN and (i["path"].stem == num or re.fullmatch(r"\d+(?:_\d+)?", num) and order(i["num"]) == order(num))]):
        raise Fault(f"{num} is {short_review.OPEN}, so no session waits for a reply. Use `answer` with `{open_ones[0]['path'].stem}:triage` once no run is active.{waits_on_request(copy)}")
    if not asked:
        raise Fault(f"{num} is not set aside with a question. Waiting for a reply: " + (", ".join(f"{a['num']} {a['title']}" for a in waiting) or "none") + "." + waits_on_request(copy))
    a = asked[0]
    done = lambda: any(i["done"] for i in read_issues(copy) if i["path"].stem == a["stem"])
    if done():
        raise Fault(f"{a['num']} {a['title']} is closed already, so nothing was passed on.")
    with scratch_lock(copy):
        if saved(copy).get("aside", {}).get(a["stem"], {}).get("ask") != a["ask"]:
            raise Fault("This question is no longer outstanding.")
        put(copy / f"autopilot/replies/{a['ask']}-{time.time_ns()}.txt", words.encode("utf-8"))
    try:
        code = run_effort(pick(path))
    except Active:
        print(f"Stored. {a['num']} resumes after the Issue that is being built, or with the next `run` if this one stops there.")
        return 0
    if a["ask"] in [left["ask"] for left in saved(copy)["aside"].values()] and not done() and not source_news(copy, saved(copy))[1]:
        print(f"{a['num']} has not resumed yet. Your reply is stored, and the next `run` that can build it takes it up.")
    return code


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    # The run's folder has a longer name than the repo's, so Git may meet paths past Windows' 260 characters. Sessions inherit this.
    n = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
    os.environ.update({"GIT_CONFIG_COUNT": str(n + 1), f"GIT_CONFIG_KEY_{n}": "core.longpaths", f"GIT_CONFIG_VALUE_{n}": "true"})
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan").add_argument("effort", nargs="?")
    sub.add_parser("forecast").add_argument("effort")
    build = sub.add_parser("run")
    build.add_argument("effort")
    build.add_argument("--once", action="store_true", help="stop after one Issue")
    answer = sub.add_parser("reply")
    answer.add_argument("effort")
    answer.add_argument("num", metavar="NN", help="the set-aside Issue's number, or its file's name when two share one. `run` answers the run's own request")
    answer.add_argument("ident", metavar="request-id", nargs="?", help="after `run`: the ID of that request, as `status` shows it")
    answer.add_argument("words", choices=["-"], help="read the user's words from standard input")
    sub.add_parser("triage").add_argument("effort")
    sub.add_parser("needs").add_argument("effort")
    cost = sub.add_parser("spend")
    cost.add_argument("ticket")
    cost.add_argument("action", choices=["balance", "reserve", "settle"])
    cost.add_argument("--attended", action="store_true")
    selected = sub.add_parser("attended")
    selected.add_argument("tickets", nargs="+")
    selected.add_argument("--save", action="store_true")
    sub.add_parser("cleanup").add_argument("effort")
    early = sub.add_parser("answer")
    early.add_argument("effort")
    early.add_argument("words", choices=["-"], help="read checked answers as JSON from standard input")
    corrected = sub.add_parser("correct")
    corrected.add_argument("effort")
    corrected.add_argument("num", metavar="NN", help="the Issue's number, or its file's name when two share one")
    corrected.add_argument("words", choices=["-"], help="read the corrected field from standard input: `none` or a list of needs")
    sub.add_parser("status").add_argument("effort")
    sub.add_parser("resume").add_argument("effort")
    stop = sub.add_parser("stop-after")
    stop.add_argument("effort")
    stop.add_argument("num", metavar="NN", help="the number of the last Issue to build")
    args = p.parse_args()
    try:
        if args.cmd == "cleanup":
            return cleanup(args.effort)
        if args.cmd == "spend":
            return spend(args)
        if args.cmd == "attended":
            return attended(args.tickets, args.save)
        check_tracker(Path.cwd())
        if args.cmd == "plan":
            return plan(args.effort)
        if args.cmd == "forecast":
            return before_a_run(args.effort, freeze=True)
        if args.cmd == "needs":
            return before_a_run(args.effort, read_effort)
        if args.cmd == "triage":
            return before_a_run(args.effort, triage_effort)
        if args.cmd == "answer":
            return before_a_run(args.effort, answer_early)
        if args.cmd == "correct":
            return correct(args.effort, args.num)
        if args.cmd == "reply":
            if (args.num == "run") != bool(args.ident):
                answer.error("a request ID goes with `run`, and with nothing else")
            return reply_run(args.effort, args.ident) if args.ident else reply(args.effort, args.num)
        if args.cmd == "status":
            return status(args.effort)
        if args.cmd == "resume":
            return resume(args.effort)
        if args.cmd == "stop-after":
            return stop_after(args.effort, args.num)
        effort = pick(args.effort)
        return run_effort(effort, args.once) if effort else 1
    except (Fault, needs.Refused, ValueError, OSError, TypeError) as fault:
        if str(fault):
            print(fault, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
