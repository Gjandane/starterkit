"""Offline tests of the shared review of what older Issues need from the user: `needs.py`, which both builders use, and the Autopilot's command line around it.
Usage: python scripts/test_needs.py [case ...]
Covers: skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py skills/engineering/autopilot-builder/ skills/engineering/NEEDS-REVIEW.md skills/engineering/NEEDS-YOU.md scripts/fake_claude.py scripts/fake_needs.py scripts/test_autopilot.py scripts/test_autopilot_blockers.py
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import test_autopilot as suite
from test_autopilot_blockers import FREEZE, INDEX, PROOF, answer

NEEDS = suite.HERE.parent / "skills/engineering/builder/scripts/needs.py"
BY = "(read by a model at the `standard` tier)"
FOOTER = "Ask for the footer text, only if the shop is registered for VAT."


def need(words, kind="Input", when="before the build", condition="", what="the footer text", judgment=False, file="", quote=""):
    return {"kind": kind, "when": when, "condition": condition, "what": what, "independent_judgment": judgment, "words": words, "disproof": {"file": file, "quote": quote}}


def found(*needs, doubts=()):
    return {"needs": [*needs], "doubts": [{"words": words, "reading": reading} for words, reading in doubts]}


class Box(suite.Box):
    def __init__(self, tmp):
        super().__init__(tmp)
        self.env["FAKE_MORE"] = str(suite.HERE / "fake_needs.py")

    def path(self, num):
        return self.cwd / f".scratch/orders/issues/{num}-slug.md"

    def text(self, num, rev=None):
        return self.git("show", f"{rev}:app/.scratch/orders/issues/{num}-slug.md") if rev else self.path(num).read_text(encoding="utf-8")

    def finds(self, how=(), **by_num):
        """What the reading session answers, by Issue as `n01`, and `how`: `waits` or `limit`."""
        self.write(self.calls.with_name("findings.json"), json.dumps({**dict.fromkeys(how, True), **{f"{num[1:]}-slug": what for num, what in by_num.items()}}))

    def tool(self, *args):
        """One command of needs.py."""
        done = subprocess.run([sys.executable, "-B", str(NEEDS), *map(str, args)], cwd=self.cwd, capture_output=True, encoding="utf-8")
        self.out = done.stdout + done.stderr
        return done.returncode

    def save(self, *nums, named=str, **by_num):
        """`save` of these findings by Issue as `n01`, whose files the findings name as `named` gives them."""
        file = self.root.parent / "found.json"
        self.write(file, json.dumps({"issues": [{"issue": named(self.path(num[1:])), **what} for num, what in by_num.items()]}))
        return self.tool("save", file, *map(self.path, nums))

    def readings(self):
        """The sessions that read what Issues need."""
        return [c for c in self.made() if suite.kind(c) == "needs"]

    def correct(self, num, words):
        return self.go("correct", ".scratch/orders", num, "-", words=words.encode("utf-8"))


# --- needs.py ----------------------------------------------------------------

def scope(b):
    b.issue("01", needs=None)
    b.issue("02")
    b.issue("03", needs=None, blocked="01")
    b.issue("04", needs=None, extra="**Type:** interview\n")
    b.issue("05", needs=None, status="needs-triage")
    b.issue("06", needs=None, status="resolved")
    b.issue("07", needs="\n\n- **Input**, before the build: a name. Independent judgment: no.\n")
    code = b.tool("missing", *(b.path(f"0{n}") for n in range(1, 8)))
    yield "`missing` names each open ready build Issue without the field, a blocked one included", (code, [line[-10:] for line in b.out.splitlines()]) == (0, ["01-slug.md", "03-slug.md"])
    b.issue("08", needs="\n\n- **Approval with a cap**, before testing: carrier checks including retries.\n", blocked="07")
    b.issue("09", verify="- Ask for the label. (needs you: supply a label)")
    code = b.tool("show", *map(b.path, ("02", "07", "08", "09")))
    yield "the attended brief sees authored needs and Verify requests without a model session", code == 0 and all(s in b.out for s in ("07-slug.md", "a name", "08-slug.md", "carrier checks including retries", "09-slug.md", "supply a label")) and "02-slug.md" not in b.out
    b.issue("10", needs="Approval with a cap, before launch, up to 8 paid tests including retries.")
    code = b.tool("show", b.path("02"), b.path("10"))
    yield "an inline cap calls for a forecast before launching", code == 0 and "8 paid tests including retries" in b.out and "unaided" in b.out
    yield "no forecast with no requests", b.tool("show", b.path("02")) == 0 and b.out == ""


def save(b):
    b.issue("01", needs=None, extra="**Constraints:** " + FOOTER + "\n")
    b.issue("02")
    b.issue("03", needs=None)
    before = {num: b.text(num) for num in ("01", "02", "03")}
    code = b.save("01", "02", "03", n01=found(need(FOOTER, condition="only if the shop is registered for VAT")), n02=found(need("x")), n03=found())
    line = "- **Input**, before the build, on the condition \"only if the shop is registered for VAT\": the footer text. Independent judgment: no."
    yield "a need goes under Where, marked as a model's, with nothing else changed", code == 0 and b.text("01") == before["01"].replace("**Where:** cli\n", f"**Where:** cli\n**Needs you:** {BY}\n\n{line}\n\n")
    yield "no need is saved as `none`", b.text("03") == before["03"].replace("**Where:** cli\n", f"**Where:** cli\n**Needs you:** none {BY}\n")
    yield "an existing field stays", b.text("02") == before["02"]
    for how, named in (("its bare name", lambda path: path.name), ("its path from the project folder", lambda path: path.relative_to(b.cwd).as_posix()), ("that path after `./`", lambda path: "./" + path.relative_to(b.cwd).as_posix())):
        b.issue("04", needs=None)
        b.save("04", named=named, n04=found())
        yield f"findings can name an Issue by {how}", BY in b.text("04")
    b.issue("05", needs=None)
    yield "findings in another form are refused whole", b.save("05", n05=found(need("It works.", kind="input"))) == 1 and "Needs you" not in b.text("05") and b.save("05", n05=found(need("It works.", judgment="no"))) == 1
    saved = b.text("01")
    b.save("01", n01=found())
    yield "a saved reading is not replaced by a second one", b.text("01") == saved
    b.tool("show", b.path("01"), b.path("02"), b.path("03"))
    yield "`show` gives the needs that a model read", line in b.out and "02" not in b.out


def quotes(b):
    b.issue("01", needs=None, extra="**Constraints:** " + FOOTER + "\n")
    b.issue("02", needs=None, verify="- Tap it. (needs you: tap the red button)")
    b.issue("03", needs=None)
    b.write(b.cwd / "shop.md", "The shop is **not registered** for VAT.\n")
    b.write(b.cwd / ".gitignore", "*.tmp\n")
    b.commit()
    b.write(b.cwd / "notes.tmp", "The shop is not registered for VAT.\n")
    b.write(b.cwd / "new.md", "The shop is not registered for VAT.\n")
    condition = "only if the shop is registered for VAT"
    b.save("01", "02", "03",
           n01=found(need(FOOTER, condition=condition, file="shop.md", quote="The shop is not registered for VAT."), need(FOOTER, what="a", condition="if it rains", file="shop.md", quote="not registered"),
                     need(FOOTER, what="b", condition=condition, file="shop.md", quote="The shop has closed."), need(FOOTER, what="c", condition=condition, file="gone.md", quote="x"),
                     need(FOOTER, what="d", file="shop.md", quote="not registered"), need("It works.", what="f", condition=condition, file="shop.md", quote="not registered"), need(FOOTER, what="e\n\n**Status:** resolved"),
                     *(need(FOOTER, what=what, condition=condition, file=file, quote=quote) for what, file, quote in (("g", "notes.tmp", "not registered for VAT"), ("h", "new.md", "not registered for VAT"), ("i", "shop.md", "t"), ("j", "shop.md:1", "not registered for VAT")))),
           n02=found(doubts=[("tap the red button", "a script taps it")]))
    one, two = b.text("01"), b.text("02")
    yield "evidence against a condition that the Issue writes drops the request, and is kept", f"- Dropped: **Input**, before the build, on the condition \"{condition}\": the footer text. Evidence: `shop.md` says \"The shop is not registered for VAT.\"" in one
    yield "a condition that the Issue does not write drops nothing", "\n- **Input**, before the build: a." in one
    yield "nor do words that the file lacks", f"\n- **Input**, before the build, on the condition \"{condition}\": b." in one
    yield "nor a file that is not there", f"\n- **Input**, before the build, on the condition \"{condition}\": c." in one
    yield "nor evidence on an unconditional request", "\n- **Input**, before the build: d." in one
    yield "nor the condition of another request", f"\n- **Input**, before the build, on the condition \"{condition}\": f." in one
    yield "nor a file that Git ignores, one that is not committed, or a quote of one letter", all(f"\n- **Input**, before the build, on the condition \"{condition}\": {what}." in one for what in "ghi")
    yield "a line number after the file is no part of its name", f"- Dropped: **Input**, before the build, on the condition \"{condition}\": j." in one
    yield "what a model writes stays on its line", one.count("\n**Status:**") == 1 and "e **Status:** resolved" in one
    yield "a step marked for the user stays a need when the model only doubts it", "\n- **Act only the user can perform**, at its Verify step: tap the red button." in two and "- Doubt: the Issue says \"tap the red button\". Read as: a script taps it" in two
    yield "an Issue that the findings leave out stays unread, and the output names it", "Needs you" not in b.text("03") and "03-slug.md" in b.out


def forms(b):
    b.write(b.path("01"), "# 01: Old\n\nStatus: ready-for-agent\nBlocked by: none\n\n- [ ] It works.\n")
    b.path("01").write_bytes(b.path("01").read_bytes().replace(b"\n", b"\r\n"))
    b.save("01", n01=found(need("It works.", kind="Verdict", judgment=True)))
    text = b.path("01").read_bytes()
    yield "without Where it goes under Status, with the file's line ends", b"Status: ready-for-agent\r\n**Needs you:** " in text and text.count(b"\n") == text.count(b"\r\n")
    b.write(b.root.parent / "new.md", "none\n")
    code = b.tool("correct", b.path("01"), b.root.parent / "new.md")
    yield "the user's correction replaces a model's reading and says so", code == 0 and b"**Needs you:** none (read by a model at the `standard` tier, corrected by the user)\r\n" in b.path("01").read_bytes() and b"Verdict" not in b.path("01").read_bytes()
    yield "each line keeps its end", b"\n" not in b.path("01").read_bytes().replace(b"\r\n", b"")
    for num, below in (("03", "* [ ] It works.\n* [X] It is quick.\n"), ("04", "- [X] It works.\n"), ("05", "- **Priority:** high\n- a note\n\n- [ ] It works.\n")):
        b.issue(num, needs=None, body=below)
        b.save(num, **{f"n{num}": found()})
        b.tool("correct", b.path(num), b.root.parent / "new.md")
        yield f"a list below the field stays when it is corrected ({num})", below in b.text(num)
    b.issue("02")
    before = b.text("02")
    yield "a field that a model did not write cannot be corrected here", b.tool("correct", b.path("02"), b.root.parent / "new.md") == 1 and b.text("02") == before
    b.write(b.root.parent / "new.md", "I am needed\n")
    yield "words that are no list of needs are refused", b.tool("correct", b.path("01"), b.root.parent / "new.md") == 1


# --- the Autopilot ------------------------------------------------------------

EFFORT = ".scratch/orders"
VAT = "only if the shop is registered for VAT"


def mixed(b):
    """An effort with older Issues, one that says `none`, a Decision ticket, one of another spec, one that is not ready and one that is done."""
    b.issue("01", needs=None, extra="**Constraints:** Uses the names of Issue 02.\n")
    b.issue("02")
    b.issue("03", needs=None, blocked="01", verify="- Run the tests.\n- Tap the device. (needs you: tap the red button)")
    b.issue("04", needs=None, extra="**Type:** interview\n")
    b.issue("05", needs=None, extra="**Spec:** [0002 Other](../../../docs/specs/0002-other.md)\n")
    b.issue("06", needs=None, status="needs-triage")
    b.issue("07", needs=None, status="resolved")
    b.commit()
    b.finds(n03=found(need("(needs you: tap the red button)", kind="Act only the user can perform", when="once the page runs", what="tap the red button")))


def effort(b):
    mixed(b)
    issues = {f"0{n}": b.text(f"0{n}") for n in range(1, 8)}
    code, build, aside = b.plan()
    yield "`plan` starts no session and names what is not read yet", code == 0 and not b.made() and "Not read yet for what they need from you: 01, 03, 05." in b.out
    code = b.go("needs", EFFORT)
    calls = b.readings()
    yield "one session reads the open ready build Issues without the field, a blocked one included", code == 0 and len(b.made()) == len(calls) == 1 and [n for n in issues if f"`.scratch/orders/issues/{n}-slug.md`" in calls[0]["prompt"]] == ["01", "03", "05"]
    args = calls[0]["args"]
    yield "it runs at the standard tier and can only read", suite.option(calls[0], "--model") == "claude-mid-1" and suite.option(calls[0], "--effort") == "medium" and suite.option(calls[0], "--tools") == "Read,Grep,Glob" and "--no-session-persistence" in args
    yield "it shows the findings before a run", "**Act only the user can perform**, once the page runs: tap the red button." in b.out and "Nothing needed: 01 Title 01, 05 Title 05" in b.out
    yield "and changes no Issue", all(b.text(n) == text for n, text in issues.items())
    code, build, aside = b.plan()
    yield "the inferred later action allows only independent work, without another session", (
        suite.nums(build) == ["01", "02", "03", "05"] and "Independent work only" in b.out
        and "once the page runs: tap the red button" in b.out and len(b.made()) == 1 and "Not read yet" not in b.out)
    b.run(once=False)
    now = {n: b.text(n, b.branch) for n in issues}
    yield "03 stays open for the user's action", b.status("03", b.branch) == "ready-for-agent" and "03" in b.built()
    yield "the run saves each reading on its branch, marked as a model's", all(f"**Needs you:** none {BY}\n" in now[n] for n in ("01", "05")) and f"**Needs you:** {BY}\n\n- **Act only the user can perform**" in now["03"]
    yield "Issues outside the review are as they were", all(now[n] == issues[n] for n in ("04", "06", "07")) and "**Needs you:** none\n" in now["02"]
    first = b.sessions()[0][0]
    yield "that is done before the first build, by no second session", len(b.readings()) == 1 and BY in b.text("03", first["refs"][b.branch])
    yield "and the report has it", "- **Act only the user can perform**" in suite.b_out(b)


def repeat(b):
    mixed(b)
    b.go("needs", EFFORT)
    b.go("needs", EFFORT)
    yield "a second look before the run starts no session", len(b.readings()) == 1 and "tap the red button" in b.out
    b.run(once=False)
    code = b.go("needs", EFFORT)
    yield "nor does one after it, which still shows what was read", code == 0 and len(b.readings()) == 1 and "tap the red button" in b.out
    b.run(once=False)
    yield "nor does the next run", len(b.readings()) == 1
    own = Box(b.root.parent / "none")
    own.issue("01")
    own.commit()
    own.go("needs", EFFORT)
    own.run(once=False)
    yield "with every field there, neither starts one", own.sessions()[0] and not own.readings()


def corrected(b):
    b.issue("01", needs=None, body="- [ ] The learner approves the sample.")
    b.issue("02", needs=None, verify="- Run the tests. (needs you: tap the red button)")
    b.issue("03")
    b.commit()
    b.finds(n01=found(doubts=[("The learner approves the sample.", "a script plays the learner, so nothing is needed from you")]))
    b.go("needs", EFFORT)
    yield "a correction needs a list of needs or `none`", b.correct("01", "I do that") == 1
    yield "and an Issue whose field a model read", b.correct("03", "none") == 1
    code = b.correct("01", "- **Verdict**, once the sample exists: whether it is good enough. Independent judgment: yes.\n") or b.correct("02", "none")
    _, build, _ = b.plan()
    yield "a corrected verdict after production allows independent work", (
        code == 0 and suite.nums(build) == ["01", "02", "03"] and "Independent work only" in b.out and "whether it is good enough" in b.out)
    code = b.correct("01", "- **Verdict**, before the build: whether it is good enough. Independent judgment: yes.\n")
    _, build, aside = b.plan()
    yield "a doubt that the user corrects to a need holds its Issue, and a need that they take back holds nothing", code == 0 and suite.nums(build) == ["02", "03"] and "whether it is good enough" in aside["01"]
    b.run(once=False)
    yield "the run builds by the corrected reading and saves it as the user's", b.built() == ["02", "03"] and "corrected by the user)\n\n- **Verdict**, before the build" in b.text("01", b.branch) and "**Needs you:** none (read by a model at the `standard` tier, corrected by the user)" in b.text("02", b.branch)
    code = b.correct("01", "none")
    b.run(once=False)
    yield "a later correction replaces it in the same way", code == 0 and b.built() == ["02", "03", "01"] and "**Verdict**" not in b.text("01", b.branch) and len(b.readings()) == 1
    yield "a closed Issue takes none", b.correct("01", "none") == 1


def doubt(b):
    b.issue("01", needs=None, body="- [ ] The learner approves the sample.")
    b.issue("02", blocked="01")
    b.commit()
    b.finds(n01=found(doubts=[("The learner approves the sample.", "a script plays the learner, so nothing is needed from you")]))
    b.go("needs", EFFORT)
    said = "- Doubt: the Issue says \"The learner approves the sample.\". Read as: a script plays the learner, so nothing is needed from you"
    yield "a doubt is shown with its Issue, the exact words and the reading", f"01 Title 01\n    {said}" in b.out
    b.run(once=False)
    yield "without an answer it is saved, and the work goes on", b.built() == ["01", "02"] and said in b.text("01", b.branch)


def conditional(b):
    b.issue("01", needs=None, verify=f"- Run the tests. (needs you: give the footer text, {VAT})")
    b.issue("02", needs=None, verify=f"- Run the tests. (needs you: give the footer text, {VAT})")
    b.write(b.cwd / "shop.md", "The shop is not registered for VAT.\n")
    b.commit()
    words = f"(needs you: give the footer text, {VAT})"
    b.finds(n01=found(need(words, condition=VAT, file="shop.md", quote="The shop is not registered for VAT.")), n02=found(need(words, condition=VAT)))
    b.go("needs", EFFORT)
    _, build, aside = b.plan()
    yield "evidence against the written condition lifts the hold of its step", suite.nums(build) == ["01"]
    yield "a condition that nothing settles still holds", "the footer text" in aside["02"]
    b.run(once=False)
    yield "and it is built", b.built() == ["01"]
    dropped = f"- Dropped: **Input**, before the build, on the condition \"{VAT}\": the footer text. Evidence: `shop.md` says \"The shop is not registered for VAT.\""
    yield "the report and the Issue give the evidence", dropped in b.text("01", b.branch) and dropped in suite.b_out(b)


def unconditional(b):
    b.issue("01", needs=None, verify="- Run the tests.\n- Print it. (needs you: load the paper)")
    b.write(b.cwd / "shop.md", "The printer always has paper.\n")
    b.commit()
    b.finds(n01=found(need("(needs you: load the paper)", what="load the paper", file="shop.md", quote="The printer always has paper.")))
    b.go("needs", EFFORT)
    b.run(once=False)
    yield "a request without a condition stands, whatever evidence a model gives", not b.sessions()[0] and "load the paper" in b.out and "Dropped" not in b.text("01", b.git("for-each-ref", "--format=%(refname:short)", "refs/heads/autopilot").strip())


def unread(b):
    """What no session read before the run."""
    b.issue("01")
    b.issue("02", needs=None, blocked="01")
    b.issue("03", needs=None)
    b.commit()
    b.finds(n03=None)
    b.run(once=False)
    yield "the run has them read before its first build", len(b.readings()) == 1 and suite.kind(b.made()[0]) == "needs"
    yield "one that the session leaves out stays unknown and is built, and no session is asked again", "Needs you" not in b.text("03", b.branch) and set(b.built()) == {"01", "02", "03"} and "said nothing of it: 03" in b.out
    b.issue("08", needs=None)
    b.commit()
    b.finds(n08=found(need("It works.", what="a name")))
    b.run(once=False)
    yield "one that the source branch brings later is read by itself", len(b.readings()) == 2 and "08-slug" in b.readings()[1]["prompt"] and "02-slug" not in b.readings()[1]["prompt"] and "08" not in b.built()


def left_out(b):
    """An Issue of which the reading session says nothing."""
    b.issue("01", needs=None)
    b.commit()
    b.finds(n01=None)
    b.go("needs", EFFORT)
    yield "the plan says that it is still unknown, and asks for no session", "Still unknown, because a session read it and said nothing of it: 01" in b.out and "Not read yet" not in b.out
    b.go("needs", EFFORT)
    b.run()
    yield "neither a second look nor the run reads it again", len(b.readings()) == 1 and b.built() == ["01"]


def replied(b):
    """A run from before this review, with an Issue whose question the user answers."""
    b.issue("01", title="needs the user")
    b.commit()
    b.run(once=False)
    path = b.tree / "app/.scratch/orders/issues/01-slug.md"
    b.write(path, path.read_text(encoding="utf-8").replace("**Needs you:** none\n", ""))
    b.git("commit", "-qam", "as an older Issue", cwd=b.tree)
    b.finds(n01=found(need("It works.", kind="Verdict", what="the shade")))
    code = b.reply("01", "Red.")
    yield "the reply resumes it, though its field now lists what the user gave", code == 0 and b.status("01", b.branch) == "resolved" and "the shade" in b.text("01", b.branch)


def interrupted(b):
    """What a killed command leaves."""
    b.issue("01", needs=None)
    b.commit()
    b.go("needs", EFFORT)
    folder = next((b.root / ".git/autopilot").rglob("readings"))
    b.write(folder / "01-slug.json.tmp", "")
    yield "a half-written reading stops no `plan`", b.go("plan", EFFORT) == 0
    (folder / "01-slug.json").rename(folder / "01-slug.json-taken")
    b.run()
    yield "one that a killed run had taken is written by the next", BY in b.text("01", b.branch) and len(b.readings()) == 1


def during_build(b):
    b.issue("01", needs=None, title="waits")
    b.commit()
    b.go("needs", EFFORT)
    script = b.start("run", EFFORT, "--once")
    b.until(lambda: b.sessions()[0])
    code = b.correct("01", "- **Input**, before the build: a name. Independent judgment: no.\n")
    yield "a correction of the Issue that is being built is refused, with what to do", code == 1 and "is being built" in b.out
    b.calls.with_name("go").write_text("")
    script.wait(100)
    b.look()


def changed(b):
    """An Issue that changes between the reading and the run."""
    b.issue("01", needs=None)
    b.issue("02", needs=None)
    b.commit()
    b.go("needs", EFFORT)
    b.issue("01", needs=None, body="- [ ] It works in red.")
    b.issue("02", needs="\n\n- **Input**, before the build: a name. Independent judgment: no.\n")
    b.commit()
    b.run(once=False)
    yield "a changed Issue is read again, and a field that came in meanwhile stays", len(b.readings()) == 2 and "02-slug" not in b.readings()[1]["prompt"] and BY not in b.text("02", b.branch)


def cleared(b):
    """An Issue whose reading stands while what it waits on is taken out."""
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    b.issue("01", needs=None, blocked=FREEZE)
    b.issue("02", needs=None, blocked="\n\n- 09")
    b.commit()
    answer(b, **{"release of 0013": PROOF})
    b.finds(n01=None, n02=found(doubts=[("It works.", "as shown to the user")]))
    b.go("needs", EFFORT)
    b.issue("02", needs=None)
    b.commit()
    b.finds(n02=found(doubts=[("It works.", "never shown")]))
    b.run(once=False)
    yield "neither one that was left out nor one that was read is read again", len(b.readings()) == 1 and b.built() == ["01", "02"]
    yield "the run goes by the reading that the user saw", "as shown to the user" in b.text("02", b.branch)


def moves_meanwhile(b):
    b.issue("01")
    b.issue("02", needs=None)
    b.commit()
    b.finds(how=["waits"])
    script = b.start("run", EFFORT)
    b.until(b.readings)
    suite.commit_on_source(b, "01")
    b.calls.with_name("go").write_text("")
    yield "what the source closes while the session reads is not built", script.wait(180) == 0 and b.built() == ["02"]


def limited(b):
    b.issue("01", needs=None)
    b.commit()
    b.finds(how=["limit"])
    yield "at a usage limit `needs` says so and ends, because the user waits for it", b.go("needs", EFFORT) == 1 and "usage limit" in b.out and len(b.readings()) == 1
    b.finds()
    yield "a later one reads them", b.go("needs", EFFORT) == 0 and "Nothing needed: 01 Title 01" in b.out


CASES = {f.__name__.replace("_", "-"): f for f in (effort, left_out, replied, interrupted, during_build, repeat, corrected, doubt, conditional, unconditional, unread, changed, cleared, moves_meanwhile, limited, scope, save, quotes, forms)}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.Box, suite.CASES, suite.RUN_CASES = Box, CASES, CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    failed = sum(bad for bad, _ in results)
    print(f"\ncases: {len(results)}, failed checks: {failed}")
    sys.exit(1 if failed else 0)
