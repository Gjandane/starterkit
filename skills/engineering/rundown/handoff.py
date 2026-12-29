"""Print the exact Builder handoff from a local rundown, refusing stale or rewritten prompts."""
import argparse
import subprocess
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "builder/scripts"))
sys.dont_write_bytecode = True
from needs import field, head_of, prerequisite

FINISH = ("Finish every requirement in the ticket, then tick every checkbox in the ticket. "
          "You can use subagents to finish the ticket.")


def workspace_of(ticket):
    return next((p.parent for p in ticket.parents if p.name == ".scratch"), ticket.parent.parent.parent)


def conflicts(ticket):
    """Report missing tickets and completed copies in registered sibling worktrees."""
    root = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if root.returncode:
        return []
    base = Path(root.stdout.strip()).resolve()
    if not ticket.is_relative_to(base):
        return []
    output = subprocess.run(["git", "worktree", "list", "--porcelain", "-z"], capture_output=True,
                            encoding="utf-8", errors="replace", check=True)
    matches = []
    for entry in output.stdout.split("\0"):
        if not entry.startswith("worktree "):
            continue
        other = Path(entry[9:]).resolve() / ticket.relative_to(base)
        if other == ticket or not other.is_file():
            continue
        state = STATUS.search(other.read_text(encoding="utf-8-sig").split("\n## ", 1)[0])
        if not ticket.is_file() or (state and state[1].lower() in DONE):
            matches.append(f"{other} ({state[1] if state else 'unknown'})")
    return matches


def entry(ticket, text):
    """Return (checked, command) for this ticket only. Ignore prose and launch blocks."""
    folder = ticket.parent.parent
    source = ticket.parent.relative_to(workspace_of(ticket)).as_posix() + "/"
    lines = text.splitlines()
    if (len(lines) < 3 or lines[0] != "# Rundown: " + folder.name
            or lines[2].rstrip("/") != "Source: " + source.rstrip("/")):
        return None
    for i, line in enumerate(lines[:-3]):
        box = re.match(r"^- \[([ xX])\] ", line)
        if box and lines[i+1].strip() == lines[i+3].strip() == "```":
            cmd = lines[i+2].strip()
            if any(cmd.startswith(p + "starterkit:builder " + source + ticket.name + " ") for p in "$/"):
                return box[1] != " ", cmd
    return None


STATUS = re.compile(r"^\**Status\**\s*:\s*\**\s*([\w-]+)", re.I | re.M)
DONE = {"resolved", "done", "closed", "wontfix"}


def archived(path, workspace):
    """Only a deletion with a closed last version counts as a shipped blocker."""
    def git(*args):
        result = subprocess.run(["git", "-C", str(workspace), *args], capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
        return result.stdout.strip() if not result.returncode else ""
    name = path.relative_to(workspace).as_posix()
    deleted = git("log", "-1", "--diff-filter=D", "--format=%H", "--", name)
    if not deleted or git("ls-files", "--", name):
        return ""
    return git("show", deleted + "^:./" + name)


def readiness(ticket, text):
    workspace = workspace_of(ticket)
    declared = re.search(r"^Workspace:\s*(.+)$", text, re.M)
    if declared and Path(declared[1].strip()).resolve() != workspace:
        raise ValueError("wrong Workspace: " + declared[1].strip() + ". Refresh the rundown in the intended checkout")
    if workspace != Path.cwd().resolve():
        raise ValueError("open Workspace: " + str(workspace))
    body = head_of(ticket.read_text(encoding="utf-8-sig"))
    status = STATUS.search(body)
    if not status:
        raise ValueError("check missing ticket status")
    if status[1].lower() in DONE:
        raise ValueError("ticket is closed")
    approved = prerequisite(body)
    if approved is False:
        raise ValueError("proposed Prerequisite lacks approval")
    if approved and status[1].lower() != "ready-for-agent":
        raise ValueError("Prerequisite is not ready-for-agent")
    blockers = field(body, "Blocked by", "none")
    if not blockers:
        raise ValueError("verify empty or multiline blocker list manually")
    if re.match(r"^(?:none\b|[-.]+$)", blockers, re.I):
        return
    for item in blockers.split(","):
        value = item.strip(" `.")
        if item.strip(" `").startswith(".scratch/"):
            value = "." + value
        if value.isdigit():
            targets = list(ticket.parent.glob(value.zfill(2) + "-*.md"))
            if len(targets) != 1:
                raise ValueError("missing or ambiguous blocker " + value)
            path = targets[0]
        elif value.startswith(".scratch/") and value.endswith(".md"):
            path = (workspace / value).resolve()
            if not path.is_relative_to(workspace):
                raise ValueError("blocker outside workspace")
        else:
            raise ValueError("verify blocker manually: " + value)
        data = path.read_text(encoding="utf-8-sig") if path.is_file() else archived(path, workspace)
        state = STATUS.search(data.split("\n## ", 1)[0])
        if not state or state[1].lower() not in DONE:
            raise ValueError("open or unreadable blocker " + value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket", type=Path)
    parser.add_argument("--check", action="store_true", help="check readiness only")
    args = parser.parse_args()
    ticket = args.ticket.resolve()
    if alternatives := conflicts(ticket):
        parser.error("check other workspace before building: " + ", ".join(alternatives))
    if not ticket.is_file():
        parser.error("missing ticket. Open the Workspace named in the rundown: " + str(ticket))
    path = ticket.parent.parent / "rundown.md"
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    try:
        readiness(ticket, text)
    except (OSError, ValueError) as error:
        parser.exit(1, f"FAIL handoff: {error}\n")
    if args.check:
        print("Ready:", ticket)
        return
    match = entry(ticket, text)
    harness = re.search(r"^Harness: (Codex|Claude Code)\b", text, re.M)
    if not match or match[0] or not harness:
        parser.error("refresh the rundown before handing off this ticket")
    prefix = "$" if harness[1] == "Codex" else "/"
    expected = f"{prefix}starterkit:builder {ticket.relative_to(workspace_of(ticket)).as_posix()} {FINISH}"
    if match[1] != expected:
        parser.error("refresh the rundown to restore the complete Builder command")
    print(match[1])


if __name__ == "__main__":
    main()
