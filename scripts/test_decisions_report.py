"""What the Autopilot's report puts first and which flagged notes it keeps. Usage: python scripts/test_decisions_report.py [case ...]
Covers: skills/engineering/autopilot-builder/ skills/engineering/builder-spec/SKILL.md skills/engineering/builder/scripts/check_verify.py skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py skills/engineering/retro/sessions.py scripts/test_autopilot.py scripts/fake_claude.py
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import sys

import test_autopilot as suite

ISSUES = Path(".scratch/orders/issues")
RESERVED = "\n\n`STOPPED: needs the user`"
VERDICT = "\n\n- **Verdict**, once both pages exist: which page is easier to follow. Independent judgment: yes."
TWO_VERDICTS = VERDICT + "\n- **Verdict**, once both titles exist: which title is clearer. Independent judgment: yes."
REPAIR = "Both fixes left the total one cent off.\n\nDECISION high: May 03 have a third fix? | Evidence: `03-slug.txt:1` after two fixes | Risk: wrong totals reach the export | Recommended: one more fix in the rounding"


# --- what the sessions of these cases do. The fake CLI runs this file for them.

def act(fake):
    system, scenario = fake.read(fake.option("--append-system-prompt-file")), os.environ["SCENARIO"]
    if scenario == "notes" and "verdict" in (fake.option("--json-schema") or "") and "/01-slug.md" in fake.prompt.split("## Read")[0]:
        fake.end(data={"verdict": "passed", "message": f"NOTE user: {STAND_IN}\nNOTE user: {SLOW}", "reason": "The log shows it."})
    if scenario == "ends":
        if "picks" in (fake.option("--json-schema") or ""):
            fake.end(data={"picks": [2], "reason": "It cost time."})
        return
    if scenario == "ticket" and fake.option("--json-schema") is None and "## End of run" in system:
        reopen(fake, "03")
        reopen(fake, "04")
        fake.end(f"## Unfixed findings\n\nnone\n\n## Reopened Issues\n\n### 02\n\nBlue is cheaper.\n\nDECISION medium: Which store? | Evidence: `price.md` | Risk: a rebuild | Recommended: blue\n\n### 03\n\n{REPAIR}")
    if scenario in ("ticket", "cap"):
        return
    if system and not fake.option("--json-schema") and "retro/SKILL.md" not in system:
        {"mixed": mixed_session, "notes": notes_session, "verdict": verdict_session, "lists": lists_session}[scenario](fake, "## End of run" in system)


def reopen(fake, num):
    """As REPAIRS.md says: open, its criteria unticked and its evidence cleared."""
    path = ISSUES / f"{num}-slug.md"
    text = re.sub(r"(?m)^\*\*Status:\*\* .*", "**Status:** ready-for-agent", fake.read(path))
    path.write_text(re.sub(r"(?m)^- \[x\]", "- [ ]", re.sub(fake.RECORD, "", text)), encoding="utf-8", newline="\n")
    fake.git("commit", "-qam", "Reopen it")


def mixed_session(fake, review):
    if review:
        reopen(fake, "03")
        fake.end(f"## Unfixed findings\n\nnone\n\n## Reopened Issues\n\n### 03\n\n{REPAIR}")
    branch = fake.git("branch", "--show-current")
    if branch.endswith("/01-slug"):
        fake.end("Page A and page B are in `pages/`. Which one is easier to follow?\n\n"
                 "DECISION medium: Which page is easier to follow? | Evidence: four readers finished page B | Risk: page A loses half of them | Recommended: page B" + RESERVED)
    if branch.endswith("/02-slug"):
        fake.git("rm", "-q", ":/legacy.txt")


SLOW = "The suite takes 40 seconds longer."
STAND_IN = "No test covers an empty order."
FOR_02 = "The parser returns -1 for a bad row."
WAITING = "The draft page has no title yet."
KEPT = "Both branches sorted the orders, and the merge kept the sort of 02."
FLAG = "The fix leaves the old flag `-x` in place."
PAIR = ("`sort.py:4` is untested for `-x`.", "`sort.py:4` is untested for `-X`.")
FOUND = "`app/02-slug.txt:1` says built twice, which the base does too."


def notes_session(fake, review):
    """Each author leaves its notes. The end review repeats one of its own, one of a build and one of its findings."""
    branch = fake.git("branch", "--show-current")
    if review:
        fixes = re.search(r"Branch for fixes: `([^`]+)`", fake.prompt)[1]
        fake.git("checkout", "-qb", fixes)
        Path("fix.txt").write_text("a fix\n", encoding="utf-8")
        fake.git("add", "-A")
        fake.git("commit", "-qm", "fix")
        fake.git("checkout", "-q", branch)
        fake.git("merge", "-q", "--no-ff", "--no-edit", fixes)
        fake.end(f"## Unfixed findings\n\nReview: 1 finding, 0 fixed.\n- 02, review, finding 1: {FOUND}\n\n## Flagged notes\n\n- 02, merge: {KEPT}\n- 01, fix: {FLAG}\n"
                 f"- 01, review: {PAIR[0]}\n- 01, review: {PAIR[1]}\n- 01, review: {PAIR[0].replace(' is ', '  is ')}\n- 01, review: {SLOW}\n- 02, review: {FOUND}")
    said = {"/01-slug": f"NOTE user: {SLOW}\nNOTE 02: {FOR_02}", "/02-slug": "", "/03-slug": f"NOTE user: {WAITING}\nWhich title?{RESERVED}"}
    num = next(end for end in said if branch.endswith(end))
    if num != "/03-slug":
        fake.finish(ISSUES / f"{num[1:]}.md")
    fake.end(f"Done.\n\n{said[num]}")


def verdict_session(fake, review):
    """It asks for the verdict, then for a fix past the limit."""
    if review:
        return
    if fake.once("verdict"):
        if os.environ["FORM"] == "bare":
            fake.end("Both pages are in `pages/`. I recommend page B. Which page is easier?" + RESERVED)
        if os.environ["FORM"] == "lines":
            fake.end("Both pages are in `pages/`.\n\n**DECISION medium:** Which page is easier?\n- **Evidence:** four readers finished page B\n  and none finished page A\n\n- **Risk:**\n  - page A loses half\nRecommended: page B\n\nNOTE all: The pages share one style." + RESERVED)
        more = "DECISION high: May the page be published? | Evidence: `publish.md` | Risk: it cannot be recalled | Recommended: not yet\n\n" if os.environ["FORM"] == "asked" else ""
        fake.end(f"Both pages are in `pages/`.\n\n{more}DECISION medium: Which page is easier? | evidence: four readers finished page B | Risk: page A loses half | Recommended: "
                 + ("withheld" if os.environ["FORM"] in ("asked", "two") else "page B") + RESERVED)
    if os.environ["FORM"] == "two" and fake.once("second"):
        fake.end("DECISION medium: Which title is clearer? | Evidence: four readers chose page B | Risk: page A loses half | Recommended: page B" + RESERVED)
    fake.end(f"{REPAIR}\n\n`STOPPED: repair limit`")


def lists_session(fake, review):
    """As models write lists: numbered questions, and findings below a line that names their Issue."""
    if review:
        fake.end("## Unfixed findings\n\n- 02, review:\n  - `a.py:1` has no test.\n  - `b.py:2` has\n    no name.\n- 02, review, finding 3: `c.py:3` is slow.\n  - It takes 4 seconds.\n- 02, review, finding 4: `d.py:4` drops orders in one case:\n  - an empty one.\n- 02, review:\n\n  - `e.py:5` leaks.\n\n  - `f.py:6` leaks.\n\n## Flagged notes\n\nnone")
    if fake.git("branch", "--show-current").endswith("/01-slug"):
        fake.git("rm", "-q", ":/legacy.txt")
        fake.git("commit", "-qm", "tidy")
        fake.end("1. DECISION high: May the export go to a new host? | Evidence: `export.py:3` | Risk: orders leave the shop | Recommended: no\n"
                 "2. DECISION low: May the page be called Orders? | Evidence: `page.md` | Risk: a rename | Recommended: yes\n"
                 "3. DECISION low: May not-legacy.txt be sent? | Evidence: `mail.py` | Risk: a wrong mail | Recommended: yes\n"
                 "4. DECISION medium: May legacy.txt go? | Evidence: nothing reads it | Risk: a restore | Recommended: approve" + RESERVED)


# --- the cases

def section(text, title):
    return (re.findall(rf"(?ms)^## {re.escape(title)}\n\n(.*?)(?=^## |\Z)", text) or [""])[0].strip()


def mixed(b):
    """One run with a judgment to give, a removal, a repair limit, an input to supply and one Issue that is built."""
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SCENARIO="mixed")
    b.write(b.root / "legacy.txt", "old\n")
    b.issue("01", needs=VERDICT)
    b.issue("02")
    b.issue("03")
    b.issue("04")
    b.issue("05", needs="\n\n- **Input**, before the build: the shop's name. Independent judgment: no.")
    b.commit()
    code = b.run(once=False)
    said = suite.b_out(b)
    return code, said, section(said, "Needs you").splitlines()


def about(lines, num):
    return next((line for line in lines if re.search(rf"\*\* {num} ", line)), "")


def in_order(said, lines):
    """The decisions open the report, the riskiest first, one line each."""
    return (re.match(r"# Autopilot report[^\n]*\n\n## Needs you\n\n- \*\*High risk\*\* 02 ", said) is not None
            and [re.match(r"- \*\*(\w+) risk\*\* (\d+) ", line).groups() for line in lines] == [("High", "02"), ("High", "03"), ("Medium", "01"), ("Low", "05")]
            and said.index("## Needs you") < said.index("## Built\n\n- 04 Title 04\n"))


def removal(b):
    code, said, lines = mixed(b)
    line = about(lines, "02")
    yield "the report opens with\n" + "\n".join(lines), in_order(said, lines)
    yield f"exit {code}, the removal: {line}", code == 3 and all(words in line for words in ("`legacy.txt`", "Evidence: ", "Risk: ", "?", "Recommended: refuse"))
    yield "it is not merged", "legacy.txt" in b.files(b.branch) and b.status("02", b.branch) == "ready-for-agent"
    b.write(b.tree / "app/.scratch/orders/issues/06-slug.md", (b.cwd / ".scratch/orders/issues/04-slug.md").read_text(encoding="utf-8").replace("04", "06"))
    code = b.run()
    yield f"a later `--once` builds 06 and still exits {code}", code == 3 and b.built()[-1] == "06" and about(section(suite.b_out(b), "Needs you").splitlines(), "02") == line


def repair(b):
    code, said, lines = mixed(b)
    line = about(lines, "03")
    yield "the report opens with\n" + "\n".join(lines), in_order(said, lines)
    yield f"exit {code}, the repair limit: {line}", code == 3 and line == (
        "- **High risk** 03 Title 03: May 03 have a third fix? Evidence: `03-slug.txt:1` after two fixes. Risk: wrong totals reach the export. Recommended: one more fix in the rounding.")
    yield "the review reopened it, and its text below leaves the line out", b.status("03", b.branch) == "ready-for-agent" and (
        "one cent off" in section(said, "Set aside") and "DECISION" not in said and said.count("May 03 have a third fix?") == 1)


def verdict_box(b, form, field):
    box = suite.Box(b.root.parent / form)
    small(box, "verdict", FORM=form)
    box.issue("01", needs=field)
    box.commit()
    box.run(once=False)
    return box


def clue_free(text):
    return not any(clue in text for clue in ("page A", "page B", "loses half", "four readers"))


def blind_verdict(b):
    code, said, lines = mixed(b)
    line = about(lines, "01")
    yield "the report opens with\n" + "\n".join(lines), in_order(said, lines)
    yield f"exit {code}, the verdict: {line}", code == 3 and all(words in line for words in ("Which page is easier to follow?", "Evidence: ", "Risk: ", "Recommended: withheld"))
    clues = ("four readers", "loses half", "Recommended: page B")
    b.go("status", ".scratch/orders")
    yield f"clues in the whole report {[c for c in clues if c in said]}, in `status` {[c for c in clues if c in b.out]}", not any(c in said + b.out for c in clues)
    yield "the user still gets the question in full", "Page A and page B are in `pages/`." in section(said, "Set aside")
    box = verdict_box(b, "lines", VERDICT)
    said, line = suite.b_out(box), needs_you(box)[-1]
    box.go("status", ".scratch/orders")
    yield f"with each part on lines of its own: {line}", clue_free(said + box.out) and "Which page is easier?" in line and "The pages share one style." in said
    box = verdict_box(b, "two", TWO_VERDICTS)
    box.reply("01", "Page A.")
    said, line = suite.b_out(box), needs_you(box)[-1]
    box.go("status", ".scratch/orders")
    yield f"the second verdict, once the first is given: {line}", clue_free(said + box.out) and "Which title is clearer?" in line and "Recommended: withheld" in line


def noted(b):
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SCENARIO="notes")
    for num in ("01", "02", "03"):
        b.issue(num)
    b.commit()
    b.run(once=False)
    said = suite.b_out(b)
    return said, section(said, "Flagged notes").splitlines()


def said_by(b, stem):
    """The saved last messages of a session, from which the report's lines come."""
    return "\n".join(p.read_text(encoding="utf-8") for p in (b.tree / "app/.scratch/orders/autopilot/reports").glob(f"{stem}*"))


def once(said, lines, line, text):
    return line in lines and said.count(text) == 1


def note_case(*wanted):
    """Each wanted line as (the line, its words, the session that wrote them)."""
    def case(b):
        said, lines = noted(b)
        yield "the notes, one line each\n" + "\n".join(lines), len(lines) == len(set(lines)) == 8 and all(re.match(r"- 0[123] Title 0[123] \(", line) for line in lines)
        for line, text, stem in wanted:
            source = said_by(b, stem)
            yield f"{stem} wrote it, and the report has it once: {line}", once(said, lines, line, text) and text in source
    return case


def duplicate(b):
    said, lines = noted(b)
    wrote = {stem: said_by(b, stem).replace("  is ", " is ") for stem in ("01-slug-turn", "01-slug-verdict", "end-review-1")}
    counts = {text: {stem: source.count(text) for stem, source in wrote.items()} for text in (SLOW, PAIR[0], PAIR[1], FOUND)}
    yield f"copies by source {counts}", [sum(by.values()) for by in counts.values()] == [3, 2, 1, 2]
    yield "one line for all copies, with each source\n" + "\n".join(lines), all(said.count(text) == 1 for text in counts) and f"- 01 Title 01 (build; review): {SLOW}" in lines
    findings = section(said, "Unfixed review findings").splitlines()
    yield "a finding that is also a note stays with the findings\n" + "\n".join(findings), findings == ["Review: 1 finding, 0 fixed.", f"- 02 Title 02 (review, finding 1; review): {FOUND}"]
    yield f"end steps {[suite.kind(c) for c in b.ends()]}", [suite.kind(c) for c in b.ends()] == suite.EFFORT_END


def small(b, scenario, **env):
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SCENARIO=scenario, **env)


def needs_you(b):
    return section(suite.b_out(b), "Needs you").splitlines()


def lists(b):
    small(b, "lists")
    b.write(b.root / "legacy.txt", "old\n")
    b.issue("01")
    b.issue("02")
    b.commit()
    b.run(once=False)
    lines = needs_you(b)
    yield "each question of a numbered list, and one line for the removal\n" + "\n".join(lines), len(lines) == 4 and all(
        words in line for line, words in zip(lines, ("May the file `legacy.txt` go?", "new host?", "called Orders?", "not-legacy.txt be sent?"))) and "refuse" in lines[0] and "approve" in lines[0]
    found = section(suite.b_out(b), "Unfixed review findings").splitlines()
    yield "each finding below a line that names the Issue\n" + "\n".join(found), found == [
        "- 02 Title 02 (review): `a.py:1` has no test.", "- 02 Title 02 (review): `b.py:2` has no name.", "- 02 Title 02 (review, finding 3): `c.py:3` is slow. It takes 4 seconds.",
        "- 02 Title 02 (review, finding 4): `d.py:4` drops orders in one case: an empty one.", "- 02 Title 02 (review): `e.py:5` leaks.", "- 02 Title 02 (review): `f.py:6` leaks."]


def ticket(b):
    small(b, "ticket")
    b.write(b.cwd / ".scratch/orders/issues/02-pick.md", "# 02: Pick a store\n\nType: interview\nStatus: open\nBlocked by: none\n\n## Question\n\nWhich?\n")
    b.issue("03")
    b.issue("04")
    b.issue("05", tier="unheard")
    b.commit()
    code = b.run(once=False)
    lines = needs_you(b)
    yield f"exit {code}, a question on a Decision ticket, a reopened Issue without its own, and an unknown tier\n" + "\n".join(lines), code == 3 and [re.match(r"- \*\*(\w+) risk\*\* (\d+)", line).groups() for line in lines] == [
        ("High", "03"), ("Unrated", "04"), ("Medium", "02"), ("Low", "05")]
    yield "the decision of 03 is listed under 03 alone", sum("third fix" in line for line in lines) == 1 and "DECISION" not in suite.b_out(b)


def verdict(b):
    """A field in a person's own words is asked for before the build, so that one has an early answer."""
    for form, field in (("steers", "your own view on which page is easier, with no hint"), ("asked", VERDICT), ("bare", VERDICT)):
        box = suite.Box(b.root.parent / form)
        small(box, "verdict", FORM=form)
        box.issue("01", needs=field)
        box.commit()
        if form == "steers":
            box.go("answer", ".scratch/orders", "-", words=json.dumps([{"requests": ["01-slug:1"], "complete": True, "words": "Ask me again once both pages exist."}]).encode())
        box.run(once=False)
        b.out, first = box.out, needs_you(box)
        yield f"{form}: " + "\n".join(first), "page B" not in box.out and "page A" not in box.out and "Which page is easier?" in first[-1] and "Recommended: withheld" in first[-1] and (
            form != "asked" or "Evidence: `publish.md`. Risk: it cannot be recalled. Recommended: not yet." in first[0])
        if form == "bare":
            continue
        box.reply("01", "Page A.")
        b.out, lines = box.out, needs_you(box)
        yield f"{form}, then the repair limit: " + "\n".join(lines), "Recommended: one more fix in the rounding" in lines[0]


def cap(b):
    small(b, "cap")
    b.issue("01")
    b.issue("02", needs="\n\n- **Approval with a cap**, before the build: up to 8 paid runs. Independent judgment: no.")
    b.commit()
    code = b.run()
    yield f"`--once` built {b.built()}, exit {code} with the cap unapproved\n" + "\n".join(needs_you(b)), code == 3 and b.built() == ["01"] and "up to 8 paid runs" in needs_you(b)[0]


def held(b):
    """What keeps an effort open without a question of a session."""
    b.issue("01")
    b.issue("02", extra="**Prerequisite:** proposed\n")
    b.commit()
    code = b.run()
    yield f"`--once` with an unapproved Prerequisite: exit {code}\n" + "\n".join(needs_you(b)), code == 3 and "lacks approval" in needs_you(b)[0]
    box = suite.Box(b.root.parent / "rejected")
    box.issue("01")
    box.issue("02", status="wontfix")
    box.commit()
    code = box.run(once=False)
    b.out = box.out
    yield f"only a rejected Issue is left: exit {code}\n" + "\n".join(needs_you(box)), code == 3 and "02 Title 02" in needs_you(box)[0]


def ended(b):
    """The built-in fake proposes one Follow-up ticket in the end review. Its retro files the one pick."""
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SCENARIO="ends")
    b.issue("01", title="has an unfixed finding")
    b.issue("02")
    b.commit()
    code = b.run(once=False)
    calls = [suite.kind(c) for c in b.made()]
    said = suite.b_out(b)
    yield f"exit {code}, calls {calls}", code == 0 and calls == ["build", "verdict"] * 2 + suite.EFFORT_END
    changed = b.git("log", "--name-only", "--format=", f"{b.ends('retro')[0]['refs'][b.branch]}..{b.branch}").split()
    filed = "app/.scratch/retro-follow-ups/issues/02-finding.md"
    yield f"the retro committed {changed}", sorted(set(changed)) == sorted([filed, suite.MARKER])
    yield "sections " + ", ".join(re.findall(r"(?m)^## (.*)", said)), re.findall(r"(?m)^## (.*)", said) == [
        "Needs you", "How it ended", "Built", "Set aside", "Still blocked", "Flagged notes", "Unfixed review findings", "Proposed Follow-up tickets", "Filed retro findings", "Kept branches", "Retro references"]
    return said, filed


def proposed(b):
    said, filed = yield from ended(b)
    line = section(said, "Proposed Follow-up tickets")
    yield f"the proposal: {line}", said.count("the parser drops a row") == 1 and line.endswith("Write it?") and "Finding" not in line
    files = sorted(path for path in b.files(b.branch) if "build-follow-ups" in path)
    yield f"no ticket is written for it {files}, and the decisions are: {section(said, 'Needs you')}", files == [] and section(said, "Needs you") == "none" and not (b.tree / "app/.scratch/build-follow-ups").exists()


def filed(b):
    said, filed = yield from ended(b)
    line = section(said, "Filed retro findings")
    yield f"the filed finding: {line}", line == f"- 02: Finding 2: `{filed}`" and "drops a row" not in line
    status = re.search(r"\*\*Status:\*\* .*", b.git("show", f"{b.branch}:{filed}"))[0]
    built = b.git("diff", "--name-only", f"main..{b.branch}", "--", "app", ":!app/.scratch").split()
    yield f"it waits as {status}, and outside Scratch the run changed only {built}", status == "**Status:** needs-triage" and built == ["app/01-slug.txt", "app/02-slug.txt"]


CASES = {"removal": removal, "repair": repair, "blind-verdict": blind_verdict,
         "build": note_case((f"- 01 Title 01 (build; review): {SLOW}", SLOW, "01-slug-turn"), (f"- 01 Title 01 (build, for 02): {FOR_02}", FOR_02, "01-slug-turn"),
                            (f"- 03 Title 03 (build): {WAITING}", WAITING, "03-slug-turn")),
         "merge": note_case((f"- 02 Title 02 (merge): {KEPT}", KEPT, "end-review-1")),
         "fix": note_case((f"- 01 Title 01 (fix): {FLAG}", FLAG, "end-review-1")),
         "review-pair": note_case(*((f"- 01 Title 01 (review): {text}", text, "end-review-1") for text in PAIR), (f"- 01 Title 01 (review): {STAND_IN}", STAND_IN, "01-slug-verdict")),
         "duplicate": duplicate, "proposed": proposed, "filed": filed,
         "lists": lists, "ticket": ticket, "verdict": verdict, "cap": cap, "held": held}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.CASES = suite.RUN_CASES = CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    sys.exit(int(any(bad for bad, _ in results)))
