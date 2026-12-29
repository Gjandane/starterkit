"""Tests for the retro skill's sessions.py through its command line.
Usage: python scripts/test_sessions.py
Covers: skills/engineering/retro/sessions.py skills/engineering/retro/COMPLETION-MARKER.md skills/engineering/ship/SKILL.md skills/engineering/setup-skills/issue-tracker-local.md skills/engineering/builder-spec/SKILL.md
"""
import os
import re
import runpy
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ENGINEERING = Path(__file__).resolve().parents[1] / "skills" / "engineering"
SCRIPT = ENGINEERING / "retro" / "sessions.py"
FAILURES = []
A = "aaaaaaaa-1111-4111-8111-111111111111"
B = "bbbbbbbb-2222-4222-8222-222222222222"
C = "cccccccc-3333-4333-8333-333333333333"


def run(*args, claude=A, codex=None):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID")}
    if claude:
        env["CLAUDE_CODE_SESSION_ID"] = claude
    if codex:
        env["CODEX_THREAD_ID"] = codex
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", env=env)
    return done.returncode, done.stdout + done.stderr


def check(name, got, code, *wanted, absent=()):
    status, out = got
    wrong = [w for w in wanted if w not in out] + ["not " + w for w in absent if w in out]
    if status != code or wrong:
        FAILURES.append(name)
        print("FAIL %s: exit %s, wanted %s, problems %s\n%s" % (name, status, code, wrong, out))


def same(name, got, wanted):
    if got != wanted:
        FAILURES.append(name)
        print("FAIL %s:\n%r\nwanted\n%r" % (name, got, wanted))


def ticket(title, status="ready-for-agent", sessions="", extra="", end=""):
    line = "**Sessions:** %s\n\n" % sessions if sessions else ""
    return "# %s\n\n%s**What to build:** x\n\n**Status:** %s\n%s\n- [ ] A\n%s" % (title, line, status, extra, end)


REPAIR = "\n## Repair history\n\n- \"adds up\": one failed fix.\n"


class Project:
    """A project folder with one effort, its tickets given as {file name: text}."""

    def __init__(self, root, effort="ship-it", **files):
        self.effort = Path(root) / ".scratch" / effort
        (self.effort / "issues").mkdir(parents=True)
        for number, text in files.items():
            self.put(number.strip("t"), text)

    def path(self, number):
        return self.effort / "issues" / (number + "-work.md")

    def put(self, number, text):
        self.path(number).write_text(text, encoding="utf-8", newline="")

    def read(self, number):
        return self.path(number).read_bytes().decode("utf-8")


with tempfile.TemporaryDirectory() as tmp:
    def project(name, effort="ship-it", **files):
        return Project(Path(tmp) / name, effort, **files)

    # add: the line sits under the title, a resume joins it, a repeat changes nothing.
    p = project("add", t01=ticket("01: Ship"))
    check("first session", run("add", p.path("01")), 0, "recorded on 01", A)
    same("under the title", p.read("01"), ticket("01: Ship", sessions=A))
    check("same session again", run("add", p.path("01")), 0, "already on 01")
    check("resumed in Codex", run("add", p.path("01"), claude=None, codex=B), 0, B)
    same("both sessions on one line", p.read("01"), ticket("01: Ship", sessions=A + ", " + B))
    p.put("02", ticket("02: Windows").replace("\n", "\r\n"))
    run("add", p.path("02"))
    same("line ends kept", p.read("02"), ticket("02: Windows", sessions=A).replace("\n", "\r\n"))
    p.put("03", "```\n# not a title\n**Sessions:** x\n```\n\n# 03: Real\n\ntext\n")
    run("add", p.path("03"))
    same("a fenced example is skipped", p.read("03"),
         "```\n# not a title\n**Sessions:** x\n```\n\n# 03: Real\n\n**Sessions:** " + A + "\n\ntext\n")
    p.put("04", "# 04: Title only")
    run("add", p.path("04"))
    same("title without a line end", p.read("04"), "# 04: Title only\n\n**Sessions:** " + A + "\n")
    p.put("05", "Status: open\n")
    run("add", p.path("05"))
    same("no title", p.read("05"), "**Sessions:** " + A + "\n\nStatus: open\n")
    check("no ticket prints the line", run("add"), 0, "**Sessions:** " + A)
    check("no session ID", run("add", p.path("01"), claude=None), 2, "sets no session ID", "--session")
    check("one harness inside the other", run("add", p.path("01"), codex=B), 2, A, B, "--session")
    check("named session settles it", run("add", p.path("01"), "--session", C, codex=B), 0, C)

    # A merge that keeps both sides leaves two lines: each counts, and the next add joins them.
    p.put("06", ticket("06: Merged", sessions=A).replace("**Sessions:** " + A, "**Sessions:** %s\n**Sessions:** %s, %s" % (A, B, A)))
    check("both lines count", run("list", p.path("06")), 0, A + "\t06", B + "\t06")
    check("joined by the next add", run("add", p.path("06"), "--session", C), 0, C)
    same("one line again", p.read("06"), ticket("06: Merged", sessions=", ".join((A, B, C))))

    # A bare add on a ticket that closed without a session keeps the gap in sight.
    gap = "earlier build unrecorded"
    p = project("gap", t01=ticket("01: Late", "resolved"))
    out = run("add", p.path("01"))
    check("a bare add after closing", out, 0, "recorded on 01: " + A, gap + " on 01", "--session self")
    same("said in one line", out[1].count(gap), 1)
    same("the gap is on the line", p.read("01"), ticket("01: Late", "resolved", gap + ", " + A))
    for target in (p.effort, p.path("01")):
        check("listed as a gap", run("list", target), 0, A + "\t01", "no session recorded: 01: Late", absent=(gap,))
    check("mark still refuses", run("mark", p.effort, "--session", A), 1, "no session recorded: 01", absent=("not reviewed",))
    check("unless accepted", run("mark", p.effort, "--session", A, "--accept-unrecorded"), 0, "No session recorded: 01")
    check("the same bare add again", run("add", p.path("01")), 0, "already on 01", absent=(gap,))
    check("a second later session", run("add", p.path("01"), claude=B), 0, "recorded on 01: " + B, absent=(gap,))
    same("one gap stays", p.read("01"), ticket("01: Late", "resolved", ", ".join((gap, A, B))))
    check("the builder is named", run("add", p.path("01"), "--session", C), 0, "recorded on 01: " + C, absent=(gap,))
    same("the gap is gone", p.read("01"), ticket("01: Late", "resolved", ", ".join((A, B, C))))
    check("and mark counts it", run("mark", p.effort, *(x for r in (A, B, C) for x in ("--session", r))), 0, "wrote",
          absent=("No session recorded",))
    for ref in (A, "self"):
        p.put("01", ticket("01: Late", "resolved", gap + ", " + A))
        check("a listed session is the builder: " + ref, run("add", p.path("01"), "--session", ref), 0, "recorded on 01: " + A)
        same("gap removed: " + ref, p.read("01"), ticket("01: Late", "resolved", A))
    p.put("01", ticket("01: Late", "resolved"))
    run("add", p.path("01"), "--session", "self")
    same("a late builder leaves no gap", p.read("01"), ticket("01: Late", "resolved", A))
    run("add", p.path("01"), claude=B)
    same("nor does a session after a recorded build", p.read("01"), ticket("01: Late", "resolved", A + ", " + B))
    for name, fields in (("open", {}), ("wontfix", {"status": "wontfix"}),
                         ("Prerequisite", {"status": "resolved", "extra": "\n**Prerequisite:** yes\n"}),
                         ("Not run", {"status": "resolved", "end": "\n**Not run.** Nothing ships.\n"})):
        p.put("02", ticket("02: Other", **fields))
        check("no gap, %s" % name, run("add", p.path("02")), 0, "recorded on 02", absent=(gap,))
        same("line, %s" % name, p.read("02"), ticket("02: Other", sessions=A, **fields))

    # References: an ID, a sub-agent, a transcript path and a Codex link.
    for given, wanted in (
            (r"C:\Users\x\.claude\projects\p" + "\\" + A + ".jsonl", A),
            ("/home/x/.claude/projects/p/%s/subagents/agent-a1b2.jsonl" % A, A + "/agent-a1b2"),
            (A + "/agent-a1b2", A + "/agent-a1b2"),
            ("self", A),
            ("self/agent-a1b2", A + "/agent-a1b2"),
            ("sessions/2026/12/25/rollout-2026-12-25T01-02-03-%s.jsonl" % B, B),
            ("codex://threads/" + B, B)):
        check("reference " + given[:20], run("add", "--session", given), 0, "**Sessions:** %s\n" % wanted)
    check("a title is no reference", run("add", "--session", "Build the export"), 2, "no session ID")

    # list: every session once, then the done tickets that name none.
    p = project("list", t01=ticket("01: One", "resolved", A), t02=ticket("02: Two", "resolved", B + ", " + A),
                t03=ticket("03: Lost", "resolved"), t04=ticket("04: Later"),
                t05=ticket("05: By hand", "resolved", extra="\n**Prerequisite:** yes\n"),
                t06=ticket("06: Dropped", "resolved", end="\n## Answer\n\n**Not run.** Nothing ships.\n"),
                t07=ticket("07: Asked", "resolved", extra="\nType: interview\n"))
    (p.effort / "issues" / "README.md").write_text("# Notes\n", encoding="utf-8")
    check("effort sessions", run("list", p.effort), 0, A + "\t01, 02", B + "\t02", "no session recorded: 03: Lost",
          absent=("04", "05", "06", "07"))
    check("one ticket's sessions", run("list", p.path("02")), 0, B + "\t02", A + "\t02", absent=("01", "03"))
    check("no such effort", run("list", Path(tmp) / "nowhere"), 2, "cannot read")

    built = "\n**Not run.** The optional live drive.\n"
    p.put("08", ticket("08: Built", "resolved", end=built).replace("- [ ] A", "- [x] A"))
    p.put("09", ticket("09: Proven", "resolved", end='  - "a": "b" (`c`) [shown]\n' + built))
    check("a built ticket with a Not run note", run("list", p.effort), 0,
          "no session recorded: 08: Built", "no session recorded: 09: Proven", absent=("06",))

    # due: quiet mid-effort, early after a repair, the whole effort after its last ticket.
    p = project("due", t01=ticket("01: One", "resolved", A), t02=ticket("02: Two", sessions=B))
    same("quiet mid-effort", run("due", p.path("01")), (0, ""))
    p.put("01", ticket("01: One", "resolved", A, end=REPAIR))
    check("early after a repair", run("due", p.path("01")), 0, "01 needed repairs",
          "`/starterkit:retro .scratch/ship-it/issues/01-work.md`", absent=("Codex",))
    p.put("01", ticket("01: One", "resolved", A, end="\n## Repair history\n\nnone\n\n## Comments\n\nhi\n"))
    same("an empty history is no repair", run("due", p.path("01")), (0, ""))
    for empty in ("- none", "_none_", "None yet.", "No repairs.", "<!-- none -->"):
        p.put("01", ticket("01: One", "resolved", A, end="\n## Repair history\n\n%s\n" % empty))
        same("no repair: " + empty, run("due", p.path("01")), (0, ""))
    p.put("01", ticket("01: One", "resolved", A, end="\n## Repair history\n\n### \"adds up\"\n"))
    check("a history in subsections", run("due", p.path("01")), 0, "01 needed repairs")
    p.put("01", ticket("01: One", end=REPAIR))
    same("a stopped ticket waits", run("due", p.path("01")), (0, ""))
    p.put("01", ticket("01: One", "resolved", A, end=REPAIR))
    p.put("02", ticket("02: Two", "resolved", B))
    (p.effort / "issues" / "README.md").write_text("# Notes\n", encoding="utf-8")
    status, out = run("due", p.path("01"), p.path("02"), claude=None, codex=B)
    check("the effort's retro stands alone", (status, out), 0, "every build ticket of ship-it is done",
          "`$starterkit:retro .scratch/ship-it`", absent=("needed repairs", "cannot find"))
    same("printed once", out.count("Retro due"), 1)
    p.put("02", ticket("02: Two", "resolved"))
    check("a lost session is named", run("due", p.path("02")), 0, "cannot find the sessions of 02")
    p = project("follow-ups", "build-follow-ups", t01=ticket("01: Fix", "resolved", A))
    same("follow-ups are no effort", run("due", p.path("01")), (0, ""))
    p.put("01", ticket("01: Fix", "resolved", A, end=REPAIR))
    check("a repaired follow-up", run("due", p.path("01")), 0, "01 needed repairs")
    p = project("spaced", "ship it", t01=ticket("01: One", "resolved", A))
    check("a path with a space", run("due", p.path("01")), 0, '`/starterkit:retro ".scratch/ship it"`')

    # due, one effort with a dropped ticket: `wontfix` closes a ticket, and nobody built it.
    p = project("dropped", t01=ticket("01: One", "resolved", A), t02=ticket("02: Dropped", "wontfix"),
                t03=ticket("03: Three", sessions=B))
    same("a clean ticket prints nothing", run("due", p.path("01")), (0, ""))
    p.put("01", ticket("01: One", "resolved", A, end=REPAIR))
    check("a repair still fires early", run("due", p.path("01")), 0, "01 needed repairs", absent=("every build ticket",))
    p.put("03", ticket("03: Three", "resolved", B))
    check("a dropped ticket leaves the effort's retro due", run("due", p.path("03")), 0,
          "every build ticket of ship-it is done", absent=("needed repairs", "cannot find"))
    p.put("03", ticket("03: Three", "wontfix", B))
    check("dropping the last ticket makes it due too", run("due", p.path("03")), 0, "every build ticket of ship-it is done")
    check("a dropped ticket's session is still read", run("mark", p.effort, "--session", A), 1,
          "not reviewed: %s (03)" % B, absent=("open:", "no session recorded"))
    time.sleep(0.02)
    check("a dropped ticket needs no session", run("mark", p.effort, "--session", A, "--session", B), 0, "wrote",
          absent=("No session recorded",))
    check("and the marker counts", run("status", p.effort), 0, "retro current")

    # mark and status: only a review of every recorded session finishes the effort.
    p = project("mark", t01=ticket("01: One", "resolved", A), t02=ticket("02: Two", sessions=B),
                t03=ticket("03: Lost", "resolved"))
    marker = p.effort / "retro-done.md"
    check("an open ticket blocks", run("mark", p.effort, "--session", A, "--session", B), 1, "open: 02")
    p.put("02", ticket("02: Two", "resolved", B))
    check("nothing reviewed yet", run("status", p.effort), 1, "no retro-done.md")
    check("the last session alone", run("mark", p.effort, "--session", B), 1, "not reviewed: %s (01)" % A)
    same("a refused mark writes nothing", marker.exists(), False)
    time.sleep(0.02)
    check("a ticket with no session blocks", run("mark", p.effort, "--session", A, "--session", B), 1,
          "no session recorded: 03", "--accept-unrecorded", absent=("not reviewed",))
    check("full coverage", run("mark", p.effort, "--session", A, "--session", B, "--accept-unrecorded"), 0,
          "No session recorded: 03")
    same("marker text", marker.read_text(encoding="utf-8").splitlines()[0::2],
         ["# Retro done: ship-it", "Sessions: %s, %s" % (A, B)])
    check("current", run("status", p.effort), 0, "retro current")
    same("a finished retro is not due", run("due", p.path("02")), (0, ""))
    # Git can write the tickets and the marker of one merge in the same instant.
    tied = marker.stat().st_mtime_ns
    os.utime(p.path("02"), ns=(tied, tied))
    check("a ticket as old as the marker", run("status", p.effort), 0, "retro current")
    os.utime(p.path("02"), ns=(tied + 1_000_000, tied + 1_000_000))
    check("a ticket newer than the marker", run("status", p.effort), 1, "changed after the review: 02")
    os.utime(p.path("02"), ns=(tied, tied))
    time.sleep(0.02)
    run("add", p.path("02"), "--session", C)
    check("a later build reopens it", run("status", p.effort), 1, "changed after the review: 02", C + " (02)")
    time.sleep(0.02)
    check("a lost record is named", run("mark", p.effort, "--session", A, "--session", B, "--unavailable", C,
                                        "--accept-unrecorded"), 0, "Unavailable: " + C)
    check("and counts", run("status", p.effort), 0, "retro current")
    marker.write_text("# Retro done: ship-it\nFinished: 2026-12-01\nSessions: %s\n" % A, encoding="utf-8")
    check("an older marker of one session", run("status", p.effort), 1, "not reviewed: " + B)

    # An effort of decisions alone needs its two skip sources checked by the reader.
    p = project("decisions", t01=ticket("01: Ask", "resolved", extra="\nType: interview\n"))
    check("decisions need the flag", run("mark", p.effort, "--session", A), 1, "--decision-only")
    time.sleep(0.02)
    check("decisions with it", run("mark", p.effort, "--session", A, "--decision-only"), 0, "wrote")
    check("decisions current", run("status", p.effort), 0, "retro current")

# Each skill that says which local statuses close a ticket names the ones the
# script counts. `closed` is a real tracker's word, so the docs leave it out.
CLOSED = sorted(set(runpy.run_path(str(SCRIPT))["DONE"]) - {"closed"})
for doc, opening in (("retro/COMPLETION-MARKER.md", "A ticket is done when"),
                     ("ship/SKILL.md", "A ticket is **done** when"),
                     ("setup-skills/issue-tracker-local.md", "A ticket is unblocked when"),
                     ("builder-spec/SKILL.md", "A ticket is done, and never rebuilt, when")):
    rule = re.search(re.escape(opening) + r"[^.]*", (ENGINEERING / doc).read_text(encoding="utf-8"))
    same("%s names the closed statuses" % doc, sorted(re.findall(r"`(\w+)`", rule[0])) if rule else "no such rule", CLOSED)

if FAILURES:
    print("%d failed" % len(FAILURES))
    sys.exit(1)
print("test_sessions: all passed")
