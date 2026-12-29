#!/usr/bin/env python3
"""Record which sessions built each ticket, and say when a retro is owed.

  sessions.py add [<ticket>] [--session REF]...
  sessions.py list <effort folder or ticket>
  sessions.py codex <chat ID or link>
  sessions.py due <ticket>...
  sessions.py mark <effort folder> --session REF... [--unavailable REF]...
                   [--accept-unrecorded] [--decision-only]
  sessions.py status <effort folder>

A ticket names its sessions on one `**Sessions:**` line under its title. An
effort folder holds its tickets in `issues/`. It reads local tickets only:
on a real tracker the line sits in a comment.

add     Adds each REF to the ticket's line, or `self` when no REF is given.
        Without a ticket it prints the line, for a real tracker.
        On a done ticket that names no session, a bare `add` also writes
        `earlier build unrecorded`: this session came after the build. The
        ticket still counts as naming none until an `add --session` names
        the builder (`--session self` when this session is it).
codex   Prints the rollout paths for a chat, including resumed turns. Exit 1 if missing.
list    Prints each recorded session with its tickets, then the done tickets
        that name none, or not their build.
due     After a build, prints the retro the user owes, or nothing. Two things
        make one due: the last build ticket of the effort is done, or a closed
        ticket has a Repair history. The effort's retro covers both, so it is
        printed alone. A `wontfix` ticket is done, and needs no session. A
        `*-follow-ups` folder is no effort: only repairs count.
mark    Writes the effort's retro-done.md when every build ticket is done and
        the review covers every recorded session. --unavailable names a session
        whose record is gone. A done ticket that names no session blocks the
        marker until its session is added or --accept-unrecorded is passed,
        unless it is `wontfix`, a Prerequisite, or closed as Not run.
        --decision-only is for an effort with no build ticket, once
        COMPLETION-MARKER.md's two skip sources hold.
status  Exit 0 when that marker is current.

A REF is a Claude session ID, `<session ID>/agent-<agent ID>` for one of its
sub-agents, or a Codex chat ID. `self` stands for this session's ID, also in
`self/agent-<agent ID>`. A transcript path or a Codex link is reduced to its ID.

Exit 0: done. Exit 1: mark or status names what is missing. Exit 2: usage error.
Python 3.8 or later, standard library only.
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

UUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
REF = re.compile(r"[\w-]+(?:/agent-[\w-]+)?")
LINE = re.compile(r"^\*\*Sessions:\*\*[ \t]*(.*?)[ \t]*$")
TITLE = re.compile(r"^#\s+(.+?)\s*$")
STATUS = re.compile(r"^\**Status\**\s*:\s*\**\s*([\w-]+)", re.I)
TYPE = re.compile(r"^\**Type\**\s*:", re.I)
PREREQUISITE = re.compile(r"^\*\*Prerequisite:\*\*\s*yes\b", re.I)
NOT_RUN = re.compile(r"^\*\*Not run\.?\*\*", re.I)
NO_REPAIR = re.compile(r"(?:none|no repairs?)(?: yet)?|", re.I)
COMMENT = re.compile(r"<!--.*?-->")
BUILT = re.compile(r"^\s*[-*] \[x\] |\[shown\]\s*$", re.I)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
DROPPED = "wontfix"  # closed without a build, as a real tracker closes it
DONE = ("resolved", "done", "closed", DROPPED)
MARKER = "retro-done.md"
GAP = "earlier build unrecorded"  # on a Sessions line: a missing session, never a reference


def die(message):
    print("sessions: " + message, file=sys.stderr)
    sys.exit(2)


def rollout_id(path):
    """Only the rollout header identifies its chat. A resume can append another UUID to the name."""
    try:
        with path.open(encoding="utf-8-sig") as stream:
            header = json.loads(stream.readline())
    except (OSError, ValueError):
        return None
    if isinstance(header, dict) and header.get("type") == "session_meta":
        meta = header.get("payload")
        if isinstance(meta, dict) and isinstance(meta.get("id"), str):
            return meta["id"]
    return None


def cmd_codex(args):
    chat = checked([args.chat])[0]
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    paths = [path for store in ("sessions", "archived_sessions")
             for path in (home / store).rglob("rollout-*.jsonl") if rollout_id(path) == chat]
    if not paths:
        print("No Codex record for " + chat, file=sys.stderr)
        return 1
    for path in sorted(paths, key=lambda p: p.name):
        print(path)
    return 0


def reduce_ref(text):
    """The ID a reference stands for: a path or a link carries it, a title does not."""
    text = text.strip().strip("`'\"")
    name = re.split(r"[\\/]", text)
    if text.endswith(".jsonl"):
        stem = name[-1][: -len(".jsonl")]
        if stem.startswith("agent-") and len(name) > 2 and name[-2] == "subagents":
            return "%s/%s" % (name[-3], stem)
        if stem.startswith("rollout-"):
            tail = re.search(rf"({UUID})(?:_{UUID})?$", stem)
            return rollout_id(Path(text)) or (tail[1] if tail else stem)
        return stem
    if "://" in text:
        found = re.findall(UUID, text)
        return found[-1] if found else text
    return text


def checked(refs):
    out = []
    for ref in map(reduce_ref, refs):
        if ref == "self" or ref.startswith("self/"):
            ref = own_session() + ref[len("self"):]
        if not REF.fullmatch(ref):
            die("'%s' is no session ID. Pass the ID, or the transcript path that holds it." % ref)
        if ref not in out:
            out.append(ref)
    return out


def split_refs(text):
    return [reduce_ref(part) for part in text.split(",") if part.strip()]


def own_session():
    claude, codex = os.environ.get("CLAUDE_CODE_SESSION_ID"), os.environ.get("CODEX_THREAD_ID")
    if claude and codex:
        die("one harness started the other, so two IDs are set. Pass the one you run in: "
            "--session %s (Claude Code) or --session %s (Codex), in place of self." % (claude, codex))
    if not claude and not codex:
        die("this harness sets no session ID. Pass it with --session, or report the session as unrecorded.")
    return claude or codex


def read_text(path):
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as error:
        die("cannot read %s: %s" % (path, error))


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def unfenced(text):
    """(index, line) for every line outside a fenced block."""
    fence = None
    for index, line in enumerate(text.lstrip("\ufeff").splitlines()):
        mark = re.match(r"^\s*(`{3,}|~{3,})", line)
        if mark and fence is None:
            fence = mark.group(1)
        elif mark and mark.group(1).startswith(fence):
            fence = None
        elif fence is None:
            yield index, line


class Ticket:
    def __init__(self, path, *, text=None):
        self.path = Path(path)
        self.text = read_text(self.path) if text is None else text
        self.title, self.status, self.sessions = self.path.stem, "", []
        self.decision = self.exempt = self.repaired = self.gap = False
        section, depth, not_run, built = None, 0, False, False
        for _, line in unfenced(self.text):
            heading = HEADING.match(line)
            in_repairs = bool(section) and section.startswith("repair history")
            if heading and in_repairs and len(heading.group(1)) > depth:
                self.repaired = True
                continue
            if heading:
                if TITLE.match(line) and section is None:
                    self.title = heading.group(2)
                depth, section = len(heading.group(1)), "" if TITLE.match(line) else heading.group(2).lower()
                continue
            if in_repairs and not NO_REPAIR.fullmatch(COMMENT.sub("", line).strip(" .*_-")):
                self.repaired = True
            not_run = not_run or bool(NOT_RUN.match(line))
            built = built or bool(BUILT.search(line))
            if section:  # the fields sit above the first section
                continue
            if STATUS.match(line) and not self.status:
                self.status = STATUS.match(line).group(1).lower()
            elif LINE.match(line):  # a merge that kept both sides leaves two
                refs = split_refs(LINE.match(line).group(1))
                self.gap = self.gap or GAP in refs
                self.sessions += [r for r in dict.fromkeys(refs) if r != GAP and r not in self.sessions]
            elif TYPE.match(line):
                self.decision = True
            elif PREREQUISITE.match(line):
                self.exempt = True
        self.done = self.status in DONE
        # A step only the user does, or a ticket closed unbuilt, has no session to name.
        # A Not run note on a ticket with built work covers one step, not the ticket.
        self.exempt = self.exempt or not_run and not built
        self.unrecorded = (self.done and (self.gap or not self.sessions)
                           and not self.exempt and self.status != DROPPED)

    @property
    def number(self):
        return re.match(r"[\d_]*", self.path.name).group(0).strip("_") or self.path.stem


class Effort:
    def __init__(self, folder):
        folder = Path(os.path.abspath(folder))
        self.folder = folder.parent if folder.name == "issues" else folder
        issues = self.folder / "issues"
        # Tickets are NN-<slug>.md, so a README beside them is none.
        paths = sorted(issues.glob("[0-9]*.md")) or sorted(issues.glob("*.md"))
        if not paths:
            die("no ticket in %s" % issues)
        tickets = [Ticket(p) for p in paths]
        self.build = [t for t in tickets if not t.decision]
        # With no build ticket the decision tickets are what the retro covers.
        self.covered = self.build or tickets
        self.open = [t for t in self.covered if not t.done]
        self.unrecorded = [t for t in self.covered if t.unrecorded]
        self.marker = self.folder / MARKER

    @property
    def is_effort(self):
        return not self.folder.name.endswith("-follow-ups")

    def missing(self, reviewed):
        """Recorded sessions outside `reviewed`, each with its tickets."""
        return {ref: names for ref, names in by_session(self.covered).items() if ref not in reviewed}

    def faults(self):
        """Why the marker does not count, empty when it is current."""
        if self.open:
            return ["open: " + numbers(self.open)]
        if not self.marker.is_file():
            return ["no %s" % MARKER]
        written = self.marker.stat().st_mtime_ns
        changed = [t for t in self.covered if t.path.stat().st_mtime_ns > written]
        out = ["changed after the review: " + numbers(changed)] if changed else []
        reviewed = []
        for line in read_text(self.marker).splitlines():
            field = re.match(r"^(?:Sessions|Unavailable):(.*)$", line)
            if field:
                reviewed += split_refs(field.group(1))
        return out + not_reviewed(self.missing(reviewed))


def by_session(tickets):
    out = {}
    for ticket in tickets:
        for ref in ticket.sessions:
            out.setdefault(ref, []).append(ticket.number)
    return out


def not_reviewed(missing):
    return ["not reviewed: %s (%s)" % (ref, ", ".join(names)) for ref, names in missing.items()]


def numbers(tickets):
    return ", ".join(t.number for t in tickets)


def shown(path):
    """The path a command takes: from the folder that holds .scratch, the project root."""
    path = Path(os.path.abspath(path))
    parts = path.parts
    if ".scratch" in parts:
        last = len(parts) - 1 - parts[::-1].index(".scratch")
        path = Path(*parts[last:])
    text = path.as_posix()
    return '"%s"' % text if " " in text else text


def retro_command(path):
    claude, codex = "`/starterkit:retro %s`" % shown(path), "`$starterkit:retro %s`" % shown(path)
    in_claude, in_codex = os.environ.get("CLAUDE_CODE_SESSION_ID"), os.environ.get("CODEX_THREAD_ID")
    if bool(in_claude) == bool(in_codex):
        return "%s (Codex: %s)" % (claude, codex)
    return claude if in_claude else codex


def cmd_add(args):
    refs = checked(args.session or ["self"])
    if not args.ticket:
        print("**Sessions:** " + ", ".join(refs))
        return 0
    ticket = Ticket(args.ticket)
    new = [r for r in refs if r not in ticket.sessions]
    # Only a named session can be the missing build, so a bare add keeps the gap.
    gap = not args.session and (ticket.gap or ticket.unrecorded)
    if not new and gap == ticket.gap:
        print("already on %s: %s" % (ticket.number, ", ".join(refs)))
        return 0
    lines = ticket.text.splitlines(keepends=True)
    newline = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    record = "**Sessions:** %s%s" % (", ".join([GAP] * gap + ticket.sessions + new), newline)
    title, found = None, []
    for index, line in unfenced(ticket.text):
        if TITLE.match(line) and title is None:
            title = index
        elif HEADING.match(line):
            break
        elif LINE.match(line):
            found.append(index)
    if found:
        lines[found[0]] = record
        for index in reversed(found[1:]):
            del lines[index]
    elif title is not None:
        # Under the title, away from Status: a held branch that changes Status still merges.
        if not lines[title].endswith(("\n", "\r")):
            lines[title] += newline
        lines[title + 1:title + 1] = [newline, record]
    else:
        lines[:0] = [record, newline]
    write_text(ticket.path, "".join(lines))
    print("recorded on %s: %s" % (ticket.number, ", ".join(new or refs)))
    if gap and not ticket.gap:
        print("%s on %s, which was done already: name it with `add <ticket> --session REF`, "
              "or `--session self` if this session built it" % (GAP, ticket.number))
    return 0


def cmd_list(args):
    path = Path(args.path)
    if path.is_dir():
        effort = Effort(path)
        tickets, unrecorded = effort.covered, effort.unrecorded
    else:
        tickets = [Ticket(path)]
        unrecorded = [t for t in tickets if t.gap or not t.sessions]
    for ref, names in by_session(tickets).items():
        print("%s\t%s" % (ref, ", ".join(names)))
    for ticket in unrecorded:
        print("no session recorded: %s" % ticket.title)
    return 0


def cmd_due(args):
    lines = []
    for path in args.ticket:
        ticket = Ticket(path)
        folder = Path(os.path.abspath(path)).parent
        if not ticket.done:
            continue
        effort = Effort(folder) if folder.name == "issues" else None
        if effort and effort.is_effort and not effort.open:
            if not effort.faults():
                continue
            line = "Retro due: every build ticket of %s is done. In a fresh chat, before `ship`, run %s." % (
                effort.folder.name, retro_command(effort.folder))
            if effort.unrecorded:
                line += " It cannot find the sessions of %s: add their IDs to the command." % numbers(effort.unrecorded)
        elif ticket.repaired:
            line = "Retro due: %s needed repairs. In a fresh chat, run %s." % (
                ticket.number, retro_command(ticket.path))
        else:
            continue
        if line not in lines:
            lines.append(line)
    for line in lines:
        print(line)
    return 0


def cmd_mark(args):
    effort = Effort(args.effort)
    reviewed, unavailable = checked(args.session), checked(args.unavailable)
    faults = ["open: " + numbers(effort.open)] if effort.open else []
    if not effort.build and not args.decision_only:
        faults.append("no build ticket: pass --decision-only once both skip sources in COMPLETION-MARKER.md hold")
    faults += not_reviewed(effort.missing(reviewed + unavailable))
    if effort.build and effort.unrecorded and not args.accept_unrecorded:
        faults.append("no session recorded: %s. Add it with `add <ticket> --session REF`, "
                      "or pass --accept-unrecorded when it cannot be found" % numbers(effort.unrecorded))
    if faults:
        print("no marker written for %s:" % effort.folder.name)
        for fault in faults:
            print("  - " + fault)
        return 1
    lines = ["# Retro done: " + effort.folder.name,
             "Finished: " + datetime.date.today().isoformat(),
             "Sessions: " + ", ".join(reviewed)]
    if unavailable:
        lines.append("Unavailable: " + ", ".join(unavailable))
    if effort.unrecorded:
        lines.append("No session recorded: " + numbers(effort.unrecorded))
    write_text(effort.marker, "\n".join(lines) + "\n")
    print("wrote %s" % effort.marker.as_posix())
    for line in lines[3:]:
        print("  " + line)
    return 0


def cmd_status(args):
    faults = Effort(args.effort).faults()
    print("retro current" if not faults else "retro pending:")
    for fault in faults:
        print("  - " + fault)
    return 1 if faults else 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Track the sessions of an effort's builds.")
    modes = parser.add_subparsers(dest="mode", required=True)
    mode = modes.add_parser("codex")
    mode.add_argument("chat")
    mode.set_defaults(run=cmd_codex)
    mode = modes.add_parser("add")
    mode.add_argument("ticket", nargs="?")
    mode.add_argument("--session", action="append", default=[])
    mode.set_defaults(run=cmd_add)
    mode = modes.add_parser("list")
    mode.add_argument("path")
    mode.set_defaults(run=cmd_list)
    mode = modes.add_parser("due")
    mode.add_argument("ticket", nargs="+")
    mode.set_defaults(run=cmd_due)
    mode = modes.add_parser("mark")
    mode.add_argument("effort")
    mode.add_argument("--session", action="append", required=True)
    mode.add_argument("--unavailable", action="append", default=[])
    mode.add_argument("--accept-unrecorded", action="store_true")
    mode.add_argument("--decision-only", action="store_true")
    mode.set_defaults(run=cmd_mark)
    mode = modes.add_parser("status")
    mode.add_argument("effort")
    mode.set_defaults(run=cmd_status)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
