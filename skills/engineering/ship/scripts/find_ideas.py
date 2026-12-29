#!/usr/bin/env python3
"""Find the ideas file that holds the Feature group being shipped, and list what remains.

  find_ideas.py <effort path>

The Interview log's Concern links the ideas file, and the group's `Interview
effort:` points back at the effort folder. Where a file sits proves nothing.

Prints the shared file, the shipping group, whether the shared file stays, and
one line per remaining group, ungrouped pick, pending trial, open research,
unexplored, parked or untagged idea. The same follows for a second ideas file in the
effort folder. An indented line continues an entry, or names a file inside the
effort folder that the entry links to.

Exit 0: the owner is certain, or there is no ideas file.
Exit 1: ownership is ambiguous; names every file involved.
Exit 2: usage or read error.
Python 3.8 or later, standard library only.
"""
import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote


FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
TAG = "(?:raw|picked|interviewed|parked|rejected)"
ITEM = r"\s*(?:[-*+]|\d+[.)]) +"
IDEA = re.compile(rf"{ITEM}\[({TAG}(?:, *{TAG})*)\](?!\() *(.*)", re.I)
NOT_IDEAS = ("focus", "walkthrough")
LINK = re.compile(r"\[([^\]]*)\]\(\s*(?:<([^>]+)>|((?:[^()\s]|\([^()]*\))+))")


def shown(path):
    try:
        return Path(os.path.relpath(path)).as_posix()
    except ValueError:  # another drive
        return path.as_posix()


def title(text):
    """A pick's name without its approach mark, Markdown emphasis or case."""
    text = re.sub(r"\s*\(approach open\)\s*$", "", text, flags=re.I)
    return re.sub(r"[*`]", "", text).strip().casefold()


def pick_title(block):
    """A numbered title can contain colons before the Ref field."""
    return block[0].split(": Ref:" if ": Ref:" in block[0] else ":", 1)[0].strip()


def name_of(block):
    return title(pick_title(block))


def status(tags):
    """The one tag that decides what happens to an idea with several."""
    tags = re.split(r", *", tags.casefold())
    return next(tag for tag in ("rejected", "parked", "interviewed", "picked", "raw") if tag in tags)


def slug(heading):
    """The heading's Markdown anchor."""
    return re.sub(r"[^\w\- ]", "", heading.casefold()).replace(" ", "-")


def read_lines(path):
    """The file's lines outside code fences."""
    fence = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        mark = FENCE.match(line)
        if fence:
            if mark and mark[1].startswith(fence) and not line.strip(" `~"):
                fence = None
        elif mark:
            fence = mark[1]
        else:
            yield line


def links(lines, folder):
    """Each local link as (label, resolved path). Links within the file are left out."""
    for line in lines:
        for label, angled, plain in LINK.findall(line):
            target = unquote(re.split(r"[?#]", angled or plain, maxsplit=1)[0])
            if target and not re.match(r"[a-z][\w+.-]+:|//", target, re.I):
                yield label, (folder / target).resolve()


class Ideas:
    """One ideas file: its groups, trial lines and ideas, each kept as its own lines."""

    def __init__(self, path):
        self.path = path
        self.groups, self.trials, self.ideas = {}, [], []
        section, block = "", None
        for line in read_lines(path):
            heading = re.match(r"(#{2,3}) +(.*?)\s*#*$", line)
            idea = IDEA.match(line)
            if heading:
                block = None
                if heading[1] == "##":
                    section = heading[2].casefold()
                elif section == "picked":
                    block = self.groups.setdefault(heading[2], [])
            elif re.match(r"(?:[-*] )?Pending trial:", line):
                trial = re.sub(r"^.*?Pending trial: *", "", line)
                self.trials += [trial] if trial and trial.casefold().strip(" .") != "none" else []
            elif idea:
                block = [idea[2]]
                self.ideas.append((section, status(idea[1]), block))
            elif section == "picked" and self.groups and block is not None:
                block.append(line)
            elif re.match(ITEM, line) and (block is None or line[0] != " "):
                # Every other item is an idea too: skipping it would let `ship` delete it unseen.
                block = [re.sub("^" + ITEM, "", line)]
                if section not in NOT_IDEAS:
                    self.ideas.append((section, "", block))
            elif block is not None and line.strip():
                block.append(line)

    def claims(self, effort):
        """The unshipped groups whose `Interview effort:` points at this folder."""
        return [name for name, lines in self.open_groups()
                if any(path in (effort, effort / "interview-log.md")
                       for _, path in links((l for l in lines if "Interview effort:" in l),
                                            self.path.parent))]

    def open_groups(self):
        return [(name, lines) for name, lines in self.groups.items()
                if not any(re.match(r"[-*] Shipped:", line) for line in lines)]

    def members(self):
        """The group of each idea, by index. The link's anchor decides between equal titles."""
        found = {}
        for group, lines in self.groups.items():
            for label, *target in LINK.findall(" ".join(l for l in lines if re.match(r"[-*] Picks:", l))):
                same = [i for i, (_, _, block) in enumerate(self.ideas)
                        if (title(block[0]) + ":").startswith(title(label) + ":")]
                anchor = "".join(target).partition("#")[2]
                exact = [i for i in same if slug(self.ideas[i][0]) == anchor]
                found.update((i, group) for i in (exact if len(same) > 1 else same))
        return found

    def loose(self, members):
        """A tagged bucket entry governs a repeated older Picked summary."""
        names = {name_of(block) for section, tag, block in self.ideas if section != "picked" and tag}
        return [(tag, block) for i, (section, tag, block) in enumerate(self.ideas)
                if i not in members and not (section == "picked" and name_of(block) in names)]

    def older_pick(self):
        """One pick without a Goal predates explicit groups."""
        picks = [block for tag, block in self.loose({}) if tag in ("picked", "interviewed")]
        if not self.groups and len(picks) == 1 and not any("Goal:" in line for line in picks[0]):
            return pick_title(picks[0])

    def remaining(self, shipping):
        """(kind, lines, whether it keeps the file) for all that outlives the shipping group."""
        found, members = [], self.members()
        for name, lines in self.open_groups():
            if name != shipping:
                picks = [line for i, idea in enumerate(self.ideas) if members.get(i) == name
                         for line in idea[2]]
                found.append(("Remaining group", [name], True, lines + picks))
        loose = self.loose(members)
        shipped_pick = title(shipping) if shipping and not self.groups else None
        for tag, block in loose:
            if tag == "picked" and name_of(block) != shipped_pick:
                found.append(("Ungrouped pick", block, True, block))
        waiting = [title(match[1]) for match in map(LINK.search, self.trials) if match]
        found += [("Pending trial", [line], True, [line]) for line in self.trials]
        for _, tag, block in self.ideas:
            text = " ".join(block)
            if (re.search(r"\bTrial: *pending\b", text, re.I) and tag != "rejected"
                    and name_of(block) not in waiting):
                found.append(("Pending trial", block, True, block))
        for _, _, block in self.ideas:
            if re.search(r"\bResearch: *open\b", " ".join(block), re.I):
                found.append(("Open research", block, True, block))
        for kind, wanted in (("Unexplored idea", "raw"), ("Parked idea", "parked")):
            found += [(kind, block, False, block) for _, tag, block in self.ideas if tag == wanted]
        found += [("Untagged idea", block, False, block) for tag, block in loose if not tag]
        return found


def report(role, ideas, shipping, effort):
    remaining = ideas.remaining(shipping)
    print(f"{role} stays: {'yes' if any(keeps for _, _, keeps, _ in remaining) else 'no'}")
    for kind, lines, _, sources in remaining:
        print(f"{kind}: {lines[0]}")
        for line in lines[1:]:
            print("  " + line.strip())
        kept = {path for _, path in links(sources, ideas.path.parent)
                if effort in path.parents and path.exists() and path != ideas.path}
        for path in sorted(kept):
            print("  Linked file to keep: " + shown(path))


def concern_lines(log):
    """Read the map and pick from the same Concern."""
    lines, concern = [], False
    for line in read_lines(log):
        if line.startswith("## "):
            concern = line[3:].strip().casefold() == "concern"
        elif concern:
            lines.append(line)
    return lines


def refuse(effort, reason, files):
    sys.exit(f"Ambiguous ownership of {shown(effort)}: {reason}\n"
             + "\n".join("  " + shown(path) for path in sorted(files)))


def find(effort):
    """(shared file, shipping group, second ideas file), or exit 1 naming the candidates."""
    local, log = effort / "ideas.md", effort / "interview-log.md"
    concern = concern_lines(log) if log.is_file() else []
    linked = {path for _, path in links(concern, effort) if path.name == "ideas.md"}
    files = {path: Ideas(path) for path in effort.parent.glob("*/ideas.md")}
    files.update((path, Ideas(path)) for path in linked if path.is_file())
    claims = {path: ideas.claims(effort) for path, ideas in files.items()}
    owners = [path for path in files if claims[path]]
    candidates = linked | set(owners) | ({local} & set(files))
    if not candidates:
        return None, None, None
    if len(owners) > 1:
        refuse(effort, "more than one file has a group whose Interview effort is this folder.", candidates)
    if owners:
        owner = owners[0]
        if len(claims[owner]) > 1:
            refuse(effort, "these groups share this folder: " + ", ".join(claims[owner]) + ".", candidates)
        # Without a log link, a lone file in the effort's own folder is still the only choice.
        if owner not in linked and candidates != {local}:
            refuse(effort, "the Interview log does not link the file whose group points here.", candidates)
        return files[owner], claims[owner][0], files.get(local) if owner != local else None
    # Older maps have no back link. Only a matching log can retire their single pick.
    if len(linked) == 1 and candidates == linked and linked <= set(files):
        ideas = files[next(iter(linked))]
        if not ideas.groups:
            pick = ideas.older_pick()
            if pick:
                plain = LINK.sub(r"\1", " ".join(concern)).replace("**", "")
                match = re.search(r"\bPicks?:\s*(.+)", plain, re.I)
                if match and not re.match(re.escape(title(pick)) + r"(?:\.(?:\s|$)|$)",
                                          title(match[1]), re.I):
                    refuse(effort, "the log names a different pick from " + pick + ".", candidates)
                if not match:
                    pick = None
            return ideas, pick, None
    # Local notes without a map link stay separate from any shipping group.
    if candidates == {local} and local in files and not files[local].open_groups():
        return files[local], None, None
    refuse(effort, "no group in a linked file has this folder as its Interview effort, "
           "or the linked file is missing.", candidates)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("effort", type=Path)
    effort = parser.parse_args().effort.resolve()
    if not effort.is_dir():
        parser.error(f"{effort}: no such folder")
    try:
        shared, group, local = find(effort)
        if not shared:
            print("Shared file: none")
            return
        print("Shared file: " + shown(shared.path))
        print("Shipping group: " + (group or "none"))
        report("Shared file", shared, group, effort)
        if local:
            print("Local file: " + shown(local.path))
            report("Local file", local, None, effort)
    except (OSError, UnicodeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
