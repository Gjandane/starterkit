"""Offline tests of the triage before a run, on the command line, temporary Git repos and fake claude of test_autopilot.py.
Usage: python scripts/test_autopilot_triage.py [case ...]
A case has the name of the Verify case that it is evidence for, where there is one.
Covers: skills/engineering/autopilot-builder/ skills/engineering/triage/ skills/engineering/builder/scripts/needs.py skills/engineering/NEEDS-REVIEW.md skills/engineering/NEEDS-YOU.md scripts/fake_claude.py scripts/fake_needs.py scripts/fake_triage.py scripts/test_autopilot.py scripts/test_needs.py
"""
import json
import os
import re
import runpy
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import test_autopilot as suite
import test_needs
from test_needs import BY, need

EFFORT = ".scratch/orders"
CODE = "def slug(text):\n    return text.lower()\n"


def cites(file, quote, command=""):
    return {"file": file, "command": command, "quote": quote}


def claim(words, *evidence, holds=True, how="checked"):
    return {"claim": words, "holds": holds, "how": how, "evidence": [*evidence]}


SLUG = claim("slug keeps spaces.", cites("slug.py", "return text.lower()"))


def brief(**more):
    return {"category": "bug", "summary": "slug replaces spaces", "current": "slug keeps spaces.", "desired": "slug turns each space into a dash.", "interfaces": ["slug(text)"],
            "criteria": ["slug('A b') returns a-b."], "verify": ["Run the tests."], "out_of_scope": ["other marks"], "tier": "light", "where": "cli", **more}


NO_BRIEF = {"category": "bug", "summary": "", "current": "", "desired": "", "interfaces": [], "criteria": [], "verify": [], "out_of_scope": [], "tier": "standard", "where": "cli"}


def ready(*claims, needs=(), doubts=(), **more):
    """What the session says of an Issue that it finds ready."""
    return {"decision": "ready", "claims": [*(claims or (SLUG,))], "against": [], "questions": [], "settles": [], "brief": brief(**more), "needs": [*needs],
            "doubts": [{"words": words, "reading": reading} for words, reading in doubts]}


def asks(question, *claims, settles=(), against=()):
    """What it says of one that needs an answer first."""
    return {"decision": "question", "claims": [*claims], "against": [*against], "questions": [question], "settles": [*settles], "brief": NO_BRIEF, "needs": [], "doubts": []}


class Box(test_needs.Box):
    def __init__(self, tmp):
        super().__init__(tmp)
        self.env["FAKE_MORE"] = str(suite.HERE / "fake_triage.py")
        self.write(self.cwd / "slug.py", CODE)

    def finding(self, num, status="needs-triage", said="slug keeps spaces.", more=""):
        """An Issue as a retro files it: no criteria, no Verify steps, no Model tier."""
        self.write(self.path(num), f"# {num}: Finding {num}\n\n**What to build:** {said}\n\n**Status:** {status}\n\n## Evidence\n\n{said}\n{more}")

    def says(self, how=(), ran=None, does=(), **by_num):
        """What the triage session answers, by Issue as `n01`, the commands it ran, those that `does` it runs for real, and `how`: `waits`, `breaks` or `limit`."""
        self.write(self.calls.with_name("triage.json"), json.dumps({**dict.fromkeys(how, True), **({"ran": ran} if ran else {}), "does": [*does], **{f"{num[1:]}-slug": what for num, what in by_num.items()}}))

    def triaged(self):
        """The sessions that triage."""
        return [c for c in self.made() if suite.kind(c) == "triage"]

    def asked(self, n=-1):
        """The numbers of the Issues that a triage session was given."""
        return re.findall(r"^- `[^`]*/issues/(\d+)-[^`]*`", self.triaged()[n]["prompt"], re.M)

    def triage(self):
        return self.go("triage", EFFORT)


def ready_issue(b):
    b.finding("01")
    b.commit()
    before = b.text("01")
    b.says(n01=ready())
    _, build, aside = b.plan()
    yield "`plan` starts no session and names what is not triaged", not b.made() and "Not triaged yet: 01." in b.out and not build
    code = b.triage()
    yield "`triage` has one session review it and changes no Issue", code == 0 and len(b.made()) == len(b.triaged()) == 1 and b.text("01") == before
    code, build, aside = b.plan()
    yield "`plan` then counts it as buildable, with no session more", code == 0 and suite.nums(build) == ["01"] and "claude-small-1, low" in build[0][1] and len(b.made()) == 1 and "Not triaged yet" not in b.out and "Not read yet" not in b.out
    code = b.run(once=False)
    now = b.text("01", b.branch)
    yield "the run writes the brief on its own branch, builds the Issue and closes it", code == 0 and b.built() == ["01"] and b.status("01", b.branch) == "resolved" and "## Agent Brief" in now and "- [x] slug('A b') returns a-b." in now
    yield "with what it needs from the user, marked as a model's", f"**Model tier:** light\n**Where:** cli\n**Needs you:** none {BY}\n" in now
    first = b.sessions()[0][0]
    yield "that is done before the first build, in no second session", len(b.triaged()) == 1 and "**Status:** ready-for-agent" in b.text("01", first["refs"][b.branch])
    yield "and the Rundown is made after it", [c for c in b.made() if suite.kind(c) == "rundown"] and (b.tree / "app/.scratch/orders/rundown.md").is_file()


def roster(b):
    """An effort with candidates among older Issues, a blocked one, a Decision ticket and one that asked before."""
    b.issue("01")
    b.issue("02", needs=None, blocked="01")
    for num in ("03", "04", "05"):
        b.finding(num)
    b.issue("06", status="needs-triage", extra="**Type:** interview\n")
    b.issue("07", status="needs-info")
    b.issue("08", status="ready-for-human")
    b.issue("09", status="wontfix")
    b.issue("10", blocked="03, 05")
    b.write(b.cwd / "marks.md", "No mark is taken.\n")
    b.write(b.cwd / "notes/one.md", "Nothing yet.\n")
    b.commit()
    search = "grep -rn dash notes; echo \"exit $?\""
    before = {f"{n:02}": b.text(f"{n:02}") for n in range(1, 11)}
    b.says(n03=ready(), n04=ready(needs=[need("slug keeps spaces.", what="which mark to use")]), n05=asks("Which mark stands for a space?", SLUG, claim("A dash is taken.", cites("marks.md", "No mark is taken."), cites("notes", "exit 1", search), holds=False), settles=["slug.py"]), ran={search: "exit 1\n"})
    refs = b.git("for-each-ref")
    b.triage()
    yield "one session has every Issue that waits for triage, and no other", len(b.triaged()) == 1 and b.asked() == ["03", "04", "05"]
    call = b.triaged()[0]
    yield "it runs at the standard tier in a copy without a remote, has no tool that edits files, and may name neither the user's repo nor the run's in a command", suite.option(call, "--model") == "claude-mid-1" and suite.option(call, "--tools") == "Read,Grep,Glob,Bash" and b.root.as_posix() not in call["cwd"].replace("\\", "/") and {"Bash(git push:*)", f"Bash(*{b.root.as_posix()}*)"} <= {*call["settings"]["permissions"]["deny"]}
    yield "before the go no Issue, branch or commit is new", {n: b.text(n) for n in before} == before and b.git("for-each-ref") == refs
    _, build, aside = b.plan()
    yield "a ready one counts at once, for what waits on it too", suite.nums(build) == ["01", "02", "03"] and "waits on 05" in aside["10"] and "waits on 03" not in aside["10"]
    yield "the plan has the decisions in the order of their Issues", b.out.index("03 Finding 03") < b.out.index("04 Finding 04") < b.out.index("05 Finding 05, reviewed")
    yield "one that needs the user is held by that, and one with a question shows it", "which mark to use" in aside["04"] and "Which mark stands for a space?" in aside["05"] and "needs-info" in aside["05"]
    yield "the plan says what was found, by whom and why", "by a model at the `standard` tier" in b.out and "because it waited for triage" in b.out and "`slug.py` says \"return text.lower()\"" in b.out
    b.run(once=False)
    yield "the run changes the Status of those three alone", [b.status(n, b.branch) for n in ("03", "04", "05", "06", "07", "08", "09")] == ["resolved", "ready-for-agent", "needs-info", "needs-triage", "needs-info", "ready-for-human", "wontfix"]
    yield "and leaves the others and the source as they were", all(b.text(n, b.branch) == before[n] for n in ("06", "07", "08", "09", "10")) and {n: b.text(n) for n in before} == before
    yield "a need is written with its source", f"**Needs you:** {BY}\n\n- **Input**, before the build: which mark to use." in b.text("04", b.branch)
    notes = b.text("05", b.branch).split("## Triage Notes")[1]
    yield "a question stands under what is known already", notes.index("slug keeps spaces. (checked: `slug.py`") < notes.index("What we still need from you") < notes.index("Which mark stands for a space?")
    yield "what the session names can reopen it, and each file that a claim without proof is about, but no folder that it searched", re.search(r"^\*\*Reviewed against:\*\* this Issue at `\w+`; `marks.md` at `\w+`; `slug.py` at `\w+`$", notes, re.M)
    out = suite.b_out(b)
    yield "the report has the decisions and the questions", "## Triaged" in out and "03 Finding 03" in out.split("## Triaged")[1] and "Which mark stands for a space?" in out.split("## Set aside")[1]
    code = b.go("status", EFFORT)
    yield "`status` has them too", code == 0 and "Triaged:" in b.out and "Which mark stands for a space?" in b.out
    code = b.reply("05", "A dash.")
    yield "`reply` stores nothing for it and says where the answer goes", code == 1 and "05-slug:triage" in b.out and "## Comments" not in b.out
    yield "nothing is reviewed twice", len(b.triaged()) == 1 and b.dirty() == []


def assisted_forecast(b):
    """A Desktop action allows a start but still needs the user to finish."""
    count = runpy.run_path(str(suite.SKILL / "scripts/autopilot.py"))["forecast"]

    def issue(num, **fields):
        return dict(num=num, path=b.cwd / f"{num}-slug.md", reviewed=True, **fields)

    mixed = issue("01", desktop_actions=["Report the loaded checkout"])
    independent = issue("02", desktop_actions=[])
    first = count([mixed, independent], [issue("03", after=["01"])])
    b.out = str(first)
    yield "only independent work finishes unaided", first["unaided"] == ["02-slug"] and first["total"] == 3


def forecast(b):
    """A preview changes no branch. The original set includes blocked work and a promotion."""
    b.finding("01")
    for n in range(2, 15):
        b.issue(f"{n:02}", blocked=f"{n-1:02}")
    b.issue("15", needs="Input, before launch: a name.")
    for n in range(16, 21):
        b.issue(f"{n:02}", blocked="14, 15")
    b.issue("21", status="needs-info")
    b.issue("22", status="needs-info")
    b.issue("23", extra="**Type:** interview\n")
    b.commit()
    b.says(n01=ready())
    refs = b.git("for-each-ref")
    code, _, _ = b.plan()
    yield "plan starts no work or sessions", code == 0 and not b.made() and b.git("for-each-ref") == refs
    yield "triage releases the first fourteen", b.triage() == 0 and "Would build, one at a time: 14" in b.out
    code = b.go("forecast", EFFORT)
    yield "14/20 unaided, excluding both questions and the Decision ticket", code == 0 and "14/20" in b.out and "21-slug (needs-info), 22-slug (needs-info), 23-slug (Decision)" in b.out
    yield "only the triage session ran, with no branch or Issue change", b.made() == b.triaged() and len(b.made()) == 1 and b.git("for-each-ref") == refs and b.status("01", "HEAD") == "needs-triage"
    original = "Original Issues: " + ", ".join(f"{n:02}-slug" for n in range(1, 21))
    outside = "Outside the original set: 21-slug (needs-info), 22-slug (needs-info), 23-slug (Decision)"
    b.issue("24")
    b.commit()
    yield "an addition before go cannot enlarge the forecast", b.go("forecast", EFFORT) == 0 and original in b.out.splitlines() and "14/20" in b.out
    yield "the run applies the promotion and builds 01", b.run() == 0 and b.built() == ["01"]
    b.issue("02", status="ready-for-human")
    b.issue("21")
    b.issue("25")
    b.commit()
    yield "restart takes in the changed readiness and builds 21", b.run() == 0 and b.built() == ["01", "21"]
    for command in ("plan", "status"):
        code = b.go(command, EFFORT)
        yield f"{command} keeps the original 20, their reach and the exclusions", code == 0 and original in b.out.splitlines() and outside in b.out.splitlines() and "14/20" in b.out
        yield f"{command} lists additions separately", "Added since forecast: 21-slug, 24-slug, 25-slug" in b.out


def direct_run(b):
    """A direct start freezes the same set before the first selection, even without a chat preview."""
    b.finding("01")
    b.issue("02", blocked="01")
    b.commit()
    b.says(n01=ready())
    code, _, _ = b.plan()
    yield "no Grant on a fresh plan", code == 0 and "Grant already accepted" not in b.out
    yield "the first Issue builds", b.run() == 0 and b.built() == ["01"]
    code, build, _ = b.plan()
    yield "the same Grant stands for this run", code == 0 and "Grant already accepted" in b.out
    yield "the original forecast survives the first closure", suite.nums(build) == ["02"] and "2/2 unaided" in b.out and "Original Issues: 01-slug, 02-slug" in b.out


def rundown(b):
    """The Rundown after a change of Status that no build follows, and after `--once`."""
    b.finding("01")
    b.finding("02")
    b.commit()
    b.says(n01=ready(), n02=asks("Which mark?"))
    b.run()
    made = [suite.kind(c) for c in b.made()]
    yield "`--once` builds one Issue and then makes the Rundown", b.built() == ["01"] and made[-1] == "rundown" and made.count("rundown") == 1 and b.dirty() == []
    b.run()
    yield "a second one, with no Issue reviewed, makes none", [suite.kind(c) for c in b.made()].count("rundown") == 1
    x = Box(b.root.parent / "none")
    x.finding("01")
    x.commit()
    x.says(n01=asks("Which mark?"))
    code = x.run(once=False)
    b.out = x.out
    yield "with nothing to build it is made as well", code == 3 and [suite.kind(c) for c in x.made()] == ["triage", "rundown"]
    b.untouched &= x.untouched


def ask_first(b):
    """An Issue that asks, reviewed once by a run, so that its notes are on the run's branch."""
    b.finding("01")
    b.issue("02")
    b.commit()
    b.says(n01=asks("Which mark stands for a space?", settles=["slug.py", "out/slug.log"]))
    b.run(once=False)
    b.says(n01=ready())


def unchanged(b):
    ask_first(b)
    b.write(b.cwd / "other.py", "x = 1\n")
    b.commit()
    _, _, aside = b.plan()
    yield "a change that has nothing to do with the question leaves it waiting", "Not triaged yet" not in b.out and "Which mark" in aside["01"]
    code = b.triage()
    yield "`triage` starts no session and says so", code == 0 and len(b.triaged()) == 1 and "No session was needed" in b.out
    b.run(once=False)
    yield "nor does the next run", len(b.triaged()) == 1 and b.status("01", b.branch) == "needs-info"


def reopened(change, reason, where="source"):
    def case(b):
        ask_first(b)
        change(b)
        b.commit() if where == "source" else None
        b.plan()
        yield "the plan names it as one to review", "Not triaged yet: 01." in b.out
        b.triage()
        yield "the session is told why", b.asked() == ["01"] and len(b.triaged()) == 2 and f"reviewed because {reason}" in b.triaged()[-1]["prompt"]
        _, build, _ = b.plan()
        yield "the new decision counts in the plan", suite.nums(build) == ["01"] and f"because {reason}" in b.out
        b.run(once=False)
        yield "and the run builds it", b.built() == ["02", "01"] and b.status("01", b.branch) == "resolved" and len(b.triaged()) == 2
    return case


def reply_there(b):
    b.write(b.path("01"), b.text("01").replace("## Evidence", "## Evidence, where a dash stands for a space"))


def reply_in_run(b):
    path = b.tree / "app/.scratch/orders/issues/01-slug.md"
    b.write(path, path.read_text(encoding="utf-8") + "\n## Comments\n\nA dash.\n")


def split_claims(b):
    """Two claims with proof for one."""
    b.finding("01", said="slug keeps spaces. slug drops accents.")
    b.finding("02", said="slug keeps spaces. slug drops accents.")
    b.commit()
    accents = "slug drops accents."
    b.says(ran={"python -c \"print(ascii(slug('\\u00e9')))\"": "no accent left\n"}, n01=ready(SLUG, claim(accents, holds=False)), n02=ready(SLUG, claim(accents, cites("slug.py", "no accent left", "print(ascii(slug('\\u00e9')))"))))
    b.triage()
    _, build, aside = b.plan()
    yield "proof of one claim makes no Issue ready, and the other one is asked for", suite.nums(build) == ["02"] and f"What shows that \"{accents}\"?" in aside["01"] and "keeps spaces" not in aside["01"]
    yield "the session was told what its answer lacked, for that Issue alone", len(b.triaged()) == 2 and b.asked() == ["01"] and f"The claim \"{accents}\" is not shown to hold" in b.triaged()[-1]["prompt"]
    b.run(once=False)
    one, two = b.text("01", b.branch), b.text("02", b.branch)
    yield "the notes keep what is proven apart from what is asked", one.index("slug keeps spaces. (checked") < one.index("What we still need") < one.index(accents, one.index("What we still need"))
    yield "output of a command that the session ran proves the second claim", "printed \"no accent left\"" in two and b.status("02", b.branch) == "resolved"


def unproven(b):
    """Evidence that is not there, or that is only the Issue's own word."""
    every = [f"{n:02}" for n in range(1, 16)]
    for num in every:
        b.finding(num, more="It printed: 3 failed cases, exit 1\n\n    def slug(text):\n")
    b.commit()
    word = lambda *evidence: claim("slug keeps spaces.", *evidence)
    issue = ".scratch/orders/issues/02-slug.md"
    tree = {"grep -rn failed .scratch": f"{issue}:9:It printed: 3 failed cases\n", "grep -rn failed .": f"./{issue}:9:It printed: 3 failed cases\n", "echo '3 failed cases'": "3 failed cases\n",
            "tail -5 .scratch/orders/evidence/run.log": "4 failed cases\n", "cd .scratch/orders/issues; for f in 0*; do echo \"=== $f\"; cat \"$f\"; done": "=== 02-slug.md\nIt printed: 3 failed cases\n",
            "git ls-files | xargs cat 2>/dev/null": "It printed: 3 failed cases\n",
            "python -m t": "3 failed cases\n", "python .scratch/orders/evidence/repro.py | tail -5": "3 failed cases\n", "cat slug.py": "def slug(text):\n", "grep -rn \"dash|line\" slug.py; echo \"exit $?\"": "exit 1\n"}
    quoted = lambda command: {"tail": "4 failed cases", "cat ": "def slug(text):", "grep": "exit 1"}.get(command[:4] if ".scratch/orders/evidence" in command or "slug.py" in command else "", "3 failed cases")
    b.says(ran={f"cat {issue}": "It printed: 3 failed cases\n", **tree}, n01=ready(word(cites("slug.py", "return text.upper()"))), n02=ready(word(cites(issue, "3 failed cases"))),
           n03=ready(word(cites("", "3 failed cases", "pytest -q"))), n04=ready(word(cites("", "3 failed cases", f"cat {issue}"))), n05=ready(word()), **{f"n{n:02}": ready(word(cites("slug.py", quoted(command), command))) for n, command in enumerate(tree, 6)})
    b.triage()
    _, build, aside = b.plan()
    yield "a quote that is not in its file, the word of an Issue or a record however it is printed, a command that never ran and no evidence prove nothing", all("What shows that \"slug keeps spaces.\"?" in aside[n] for n in every[:-4])
    yield "a check that ran does, wherever its script is, and so does a command that prints the code or finds nothing", suite.nums(build) == every[-4:]
    b.run()
    yield "and none of them is written as proven", "What we've established" not in "".join(b.text(n, b.branch) for n in every[:-4])


def stale(b):
    """A record in the Issue of a check that was made before the code changed."""
    b.finding("01", more="Run at the first commit: slug('A b') printed A b\n")
    b.finding("02", more="Run at the first commit: slug('A b') printed A b\n")
    b.finding("03")
    b.finding("04")
    b.write(b.cwd / ".scratch/orders/evidence/03.log", "slug('A b') printed A b\n")
    b.commit()
    record = lambda num: cites(f".scratch/orders/issues/{num}-slug.md", "slug('A b') printed A b")
    b.says(n01=ready(claim("slug keeps spaces.", record("01"), how="reused")), n02=ready(claim("slug keeps spaces.", record("02"), cites("slug.py", "return text.lower()"), how="reused")),
           n03=ready(claim("slug keeps spaces.", cites(".scratch/orders/evidence/03.log", "slug('A b') printed A b"), how="reused")), n04=ready(claim("slug keeps spaces.", record("02"), how="reused")))
    b.triage()
    _, build, aside = b.plan()
    yield "an old record alone is no proof, be it in this Issue, in another or in a file, and with the code as it stands it is", suite.nums(build) == ["02"] and {"01", "03", "04"} <= {*aside}
    yield "the plan tells a reused check from a new one", "an earlier check that still holds" in b.out
    b.write(b.cwd / "slug.py", "def slug(text):\n    return text.replace(' ', '-')\n")
    b.commit()
    b.says(n01=asks("slug no longer keeps spaces. Close it?", against=[{"why": "solved", "says": "slug puts a dash", "evidence": [cites("slug.py", "return text.replace(' ', '-')")]}]),
           n02=asks("slug no longer keeps spaces. Close it?", against=[{"why": "solved", "says": "slug puts a dash", "evidence": [cites("slug.py", "return text.replace(' ', '-')")]}]))
    b.plan()
    yield "a decision whose proof the code no longer holds is due again", "Not triaged yet: 01, 02." in b.out or "Not triaged yet: 02." in b.out
    b.run(once=False)
    yield "and the run does not write it", len(b.triaged()) > 2 and not b.sessions()[0] and "slug no longer keeps spaces. Close it?" in suite.b_out(b)


def against(why, says, file, quote):
    def case(b):
        b.write(b.cwd / file, quote + "\n")
        b.finding("01")
        b.commit()
        speaks = [{"why": why, "says": says, "evidence": [cites(file, quote)]}]
        b.says(n01={**ready(), "against": speaks})
        b.triage()
        _, build, aside = b.plan()
        yield "an Issue that something speaks against is not ready, whatever the session says", not build and says in aside["01"]
        b.run(once=False)
        text = b.git("show", f"{b.git('for-each-ref', '--format=%(refname:short)', 'refs/heads/autopilot').split()[0]}:app/.scratch/orders/issues/01-slug.md")
        yield "it stays open as needs-info, with the proof, and closing it is left to the user", "**Status:** needs-info" in text and f"`{file}` says \"{quote}\"" in text and "wontfix" not in text
    return case


def answer_again(b):
    """An Issue that the session leaves out, and an answer that asks nothing."""
    b.finding("01")
    b.finding("02")
    b.finding("03")
    b.commit()
    b.says(n01=[None, ready()], n02=ready())
    b.triage()
    yield "what it left out is asked for once more, alone", len(b.triaged()) == 2 and b.asked() == ["01", "03"]
    _, build, aside = b.plan()
    yield "one that it leaves out again stays untriaged, and the plan says so", suite.nums(build) == ["01", "02"] and "needs-triage" in aside["03"] and "Not triaged yet" not in b.out and "said nothing of it: 03." in b.out
    b.triage()
    yield "and it is not asked for a third time until it changes", len(b.triaged()) == 2
    b.finding("03", said="slug keeps tabs.")
    b.plan()
    yield "a change makes it due again", "Not triaged yet: 03." in b.out


def held_up(b):
    """A session that cannot answer."""
    b.finding("01")
    b.issue("02")
    b.commit()
    b.says(how=["limit"])
    yield "at a usage limit `triage` says so and ends, because the user waits for it", b.triage() == 1 and "usage limit" in b.out
    b.says(how=["breaks"])
    code = b.run(once=False)
    yield "a run goes on with what is ready", code == 3 and b.built() == ["02"] and b.status("01", b.branch) == "needs-triage" and "no session could triage" in b.out


def killed(b):
    """A run that was killed while it wrote decisions."""
    b.issue("01")
    b.finding("02")
    b.commit()
    b.says(n02=asks("Which mark?"))
    b.run()
    state = json.loads((b.tree / "app/.scratch/orders/autopilot/state.json").read_text(encoding="utf-8"))
    path = "app/.scratch/orders/issues/02-slug.md"
    b.write(b.tree / path, b.text("02", b.branch) + "\nhalf\n")
    b.write(b.tree / "app/.scratch/orders/autopilot/state.json", json.dumps({**state, "triaging": [path]}))
    b.run()
    subjects = {*b.git("log", "--format=%s", f"main..{b.branch}", "--", f":/{path}").splitlines()}
    yield "what it had written is committed as the triage's, not as the user's", subjects == {"Autopilot: triage by a model"} and "half" in b.text("02", b.branch)


def misshapen(b):
    """An answer that is not in the form asked for."""
    b.finding("01")
    b.commit()
    b.says(n01={**ready(), "decision": "perhaps"})
    code = b.triage()
    yield "is asked for once more, and then `triage` says so and leaves the Issue due", code == 1 and len(b.triaged()) == 2 and "not in the form asked for" in b.out
    b.says(n01=ready())
    yield "so that the next try has it reviewed", b.triage() == 0 and suite.nums(b.plan()[1]) == ["01"]


def by_the_run(b):
    """What nobody had reviewed before the run, and what the source brings while the session works."""
    b.finding("01")
    b.finding("02")
    b.commit()
    b.says(how=["waits"], n01=ready(), n02=ready())
    script = b.start("run", EFFORT)
    b.until(b.triaged)
    suite.commit_on_source(b, "02")
    b.calls.with_name("go").write_text("")
    script.wait(170)
    b.look()
    yield "the run has them reviewed itself, before its first build", suite.kind(b.made()[0]) == "triage" and b.built() == ["01"]
    yield "one that the source closed meanwhile stays closed", b.status("02", b.branch) == "resolved" and "## Agent Brief" not in b.text("02", b.branch)


def edited(b):
    """An Issue that the user changes between the review and the run, and one whose Status they set by hand."""
    b.finding("01")
    b.finding("02")
    b.commit()
    b.says(n01=ready(), n02=ready())
    b.triage()
    b.finding("01", said="slug keeps tabs.")
    b.finding("02", status="ready-for-human")
    b.says(n01=asks("What is a tab?"))
    _, build, aside = b.plan()
    yield "neither decision counts any more", not build and "Not triaged yet: 01." in b.out
    b.run(once=False)
    status = lambda n: re.search(r"\*\*Status:\*\* (.*)", (b.tree / f"app/.scratch/orders/issues/{n}-slug.md").read_text(encoding="utf-8"))[1]
    yield "the run has the changed one reviewed again and leaves the user's Status", status("01") == "needs-info" and status("02") == "ready-for-human" and b.asked() == ["01"]


def forms(b):
    """Issues in other forms, and repos in other states."""
    b.write(b.path("01"), "# 01 Old\n\nStatus: needs-triage\nBlocked by: none\n\nslug keeps spaces.\n\n```\n- [ ] an example\n```\n\n## Triage Notes\n\n**What we still need from you:**\n\n- Which mark?\n\n## Comments\n\nA dash.\n\n- [ ] not a criterion\n")
    b.write(b.path("02").with_name("01-twin.md"), "# 01: Twin\n\n**Status:** needs-triage\n\nslug keeps spaces.\n")
    b.says(n01=ready())
    code = b.triage()
    yield "it works before the first commit", code == 0 and "Triaged by a model" in b.out and "said nothing of it: 01." in b.out
    b.write(b.path("02").with_name("01-twin.md"), "# 01: Twin\n\n**Status:** needs-triage\n\nslug keeps each space.\n")
    b.commit()
    b.write(b.calls.with_name("triage.json"), json.dumps({"01-slug": ready(), "01-twin": ready(criteria=[])}))
    code = b.triage()
    _, build, aside = b.plan()
    yield "two Issues that share a number are told apart", code == 0 and [n for n, _ in build] == ["01"] and "No testable criterion" in aside["01"]
    b.run()
    text = as_triaged(b, "01").decode("utf-8")
    yield "a plain header takes the fields, and the comments stay last", "Status: ready-for-agent\n\n**Model tier:** light\n**Where:** cli\n**Needs you:** none" in text and text.index("## Agent Brief") < text.index("## Comments") < text.index("A dash.")
    x = Box(b.root.parent / "ignored")
    x.finding("01")
    x.write(x.root / ".gitignore", ".scratch/\n")
    x.commit()
    yield "Issues that Git ignores are named, since no run could have them", x.triage() == 1 and "Git ignores these files" in x.out and not x.made()
    y = Box(b.root.parent / "bare")
    y.finding("01")
    suite.drop(y.root / ".git")
    done = subprocess.run([sys.executable, str(suite.SKILL / "scripts/autopilot.py"), "triage", EFFORT], cwd=y.cwd, env=y.env, capture_output=True, encoding="utf-8")
    plan = subprocess.run([sys.executable, str(suite.SKILL / "scripts/autopilot.py"), "plan", EFFORT], cwd=y.cwd, env=y.env, capture_output=True, encoding="utf-8")
    yield "outside Git `triage` says why it cannot work, and `plan` still does", done.returncode == 1 and "not in a Git repo" in done.stderr and plan.returncode == 0
    suite.BOXES.remove(y)


def private_question(b):
    b.finding("01")
    b.commit()
    b.says(n01=asks("Which mark stands for a space?"))
    b.triage()
    b.says(n01=ready())
    raw = "Use the secret separator AX42."
    code = b.go("answer", EFFORT, "-", words=json.dumps([dict(requests=["01-slug:triage"], complete=True, words=raw)]).encode())
    yield "a private answer is new evidence for triage", code == 0 and "Not triaged yet: 01" in b.out and len(b.triaged()) == 1
    yield "the next review receives the answer", b.triage() == 0 and raw in b.triaged()[-1]["prompt"]
    yield "only a marker reaches the Issue", b.run() == 0 and raw not in b.text("01", b.branch) and "User answered" in b.text("01", b.branch)


def answered(b):
    """An answer to a question that no run has written into the Issue yet."""
    b.finding("01")
    b.commit()
    b.says(n01=asks("Which mark stands for a space?"))
    b.triage()
    reply_at = b.path("01")
    _, _, aside = b.plan()
    yield "the plan says where to answer", reply_at.relative_to(b.root).as_posix() in aside["01"]
    b.write(reply_at, b.text("01") + "\n## Comments\n\nA dash.\n")
    b.says(n01=ready())
    b.run(once=False)
    yield "the run has it reviewed again, and the session is told what had been asked", len(b.triaged()) == 2 and "The last review asked: Which mark stands for a space?" in b.triaged()[-1]["prompt"] and "has changed since it was reviewed" in b.triaged()[-1]["prompt"]
    yield "and builds it with the user's words kept", b.built() == ["01"] and "\n## Comments\n\nA dash.\n" in b.text("01", b.branch) and b.text("01", b.branch).index("## Agent Brief") < b.text("01", b.branch).index("## Comments")


def own_words(b):
    """What an Issue already has: criteria, a Constraint, a Verify step, a tier and what a person says it needs."""
    b.issue("01", status="needs-triage", tier="heavy", extra="**Constraints:** Keep the marks.\n", needs="\n\n- **Verdict**, once it runs: whether the mark is right. Independent judgment: yes.\n")
    b.issue("02", status="needs-triage", needs="a phone")
    b.issue("03", status="needs-triage")
    b.commit()
    b.says(n01=ready(needs=[need("Keep the marks.", what="which marks")]), n02=ready(), n03=ready(criteria=[], verify=[]))
    b.triage()
    _, build, aside = b.plan()
    yield "a need that a person wrote stays beside what the model adds", all(what in aside["01"] for what in ("whether the mark is right", "which marks")) and "a phone" in aside["02"]
    yield "an Issue with a criterion and a Verify step of its own needs none in the brief", suite.nums(build) == ["03"]
    b.run(once=False)
    one = b.text("01", b.branch)
    yield "its own criterion, Constraint and tier stand as they were", all(line in one for line in ("**Model tier:** heavy", "**Constraints:** Keep the marks.", "- [ ] It works.")) and "**Model tier:** light" not in one


def corrected(b):
    b.finding("01")
    b.commit()
    b.says(n01=ready(needs=[need("slug keeps spaces.", what="which mark to use")]))
    b.triage()
    code = b.correct("01", "none")
    _, build, _ = b.plan()
    yield "the user can correct what a triaged Issue needs", code == 0 and suite.nums(build) == ["01"]
    b.run(once=False)
    yield "and the run builds by that", b.built() == ["01"] and "corrected by the user" in b.text("01", b.branch)


def asked_before(b):
    """`needs-info` Issues whose question no such review has asked."""
    b.finding("01")
    b.finding("02", status="needs-info", more="\n## Triage Notes\n\n**What we still need from you (@reporter):**\n\n- Which mark?\n")
    b.commit()
    b.finding("01", status="needs-info")
    b.commit()
    _, _, aside = b.plan()
    yield "with nothing new since then none is reviewed, and a question in the usual form is shown", "Not triaged yet" not in b.out and "Which mark?" in aside["02"]
    b.write(b.cwd / "slug.py", CODE + "# more\n")
    b.commit()
    b.says(n01=asks("What now?"), n02=asks("Which mark?"))
    b.triage()
    yield "a change of a file that they name has each reviewed", b.asked() == ["01", "02"] and "reviewed because `app/slug.py` has changed since it was asked" in b.triaged()[0]["prompt"]
    b.run(once=False)
    b.write(b.cwd / "slug.py", CODE + "# and more\n")
    b.commit()
    b.plan()
    yield "from then on only what its notes name counts", "Not triaged yet" not in b.out


def self_made(b):
    """Paths that a model names as what settles a question, which its own notes or any commit would change."""
    b.finding("01")
    b.finding("02")
    b.commit()
    b.says(n01=asks("Which mark?", settles=[".", ".scratch/orders", ".scratch/orders/issues/01-slug.md", "../other", "C:/x", "out/*.log"]), n02=asks("Which?", settles=["app/slug.py", "slug.py:2"]))
    b.run(once=False)
    b.write(b.cwd / "other.py", "x\n")
    b.commit()
    b.plan()
    yield "none of these reopens an Issue by itself", "Not triaged yet" not in b.out
    b.write(b.cwd / "out/new.log", "3 failed\n")
    b.commit()
    b.plan()
    yield "a wildcard stands for its folder", "Not triaged yet: 01." in b.out
    b.write(b.cwd / "slug.py", CODE + "# more\n")
    b.commit()
    b.plan()
    yield "a path counts from the Git root as well", "Not triaged yet: 01, 02." in b.out


def new_on_source(b):
    """An Issue that the source gained after the run began."""
    b.issue("01")
    b.commit()
    b.run(once=False)
    b.finding("02")
    b.commit()
    b.says(n02=ready())
    b.plan()
    yield "`plan` names it, though the run's copy lacks it yet", "Not triaged yet: 02." in b.out
    b.says(n02=[asks("Which mark?", settles=["slug.py"])])
    codes = b.triage(), b.plan()[0]
    _, _, aside = b.plan()
    yield "a private question identifies the source Issue before merging", codes == (0, 0) and b.path("02").as_posix() in aside["02"] and "02-slug:triage" in aside["02"]
    b.finding("02", more="\n## Comments\n\nA dash.\n")
    b.commit()
    b.says(n02=ready())
    b.triage()
    _, build, _ = b.plan()
    yield "and counts it once it is reviewed", suite.nums(build) == ["02"] and "Not triaged yet" not in b.out
    b.run(once=False)
    yield "the run takes it in, writes the decision and builds it", b.built() == ["01", "02"] and len(b.triaged()) == 2
    yield "and the Rundown is made again", [suite.kind(c) for c in b.made()].count("rundown") == 2


def uncommitted(b):
    """An effort that is not committed, whose review leaves something behind in its copy."""
    b.write(b.cwd / "app.txt", "x\n")
    b.commit()
    b.finding("01")
    b.write(b.calls.with_name("triage.json"), json.dumps({"01-slug": ready(), "writes": {"left.txt": "x", "slug.py": "broken"}}))
    code = b.triage()
    _, build, _ = b.plan()
    yield "it is reviewed as it is on disk", code == 0 and suite.nums(build) == ["01"]
    yield "and nothing that the session does reaches the user's folder", not (b.cwd / "left.txt").exists() and (b.cwd / "slug.py").read_text(encoding="utf-8") == CODE
    b.run(once=False)
    yield "the run builds it", b.built() == ["01"]


def line_ends(b):
    """A Windows checkout, whose files end their lines the other way."""
    b.finding("01")
    b.path("01").write_bytes(b.path("01").read_bytes().replace(b"\n", b"\r\n"))
    b.commit()
    b.says(n01=[ready()])
    b.run()
    text = as_triaged(b, "01")
    yield "the brief takes the line ends of its Issue", b"## Agent Brief\r\n" in text and b"\n" not in text.replace(b"\r\n", b"")


def as_triaged(b, num):
    """An Issue as the triage commit has it."""
    commit = b.git("log", "--format=%H", "--grep=Autopilot: triage by a model", b.branch).split()[0]
    return subprocess.run(["git", "-C", str(b.root), "show", f"{commit}:app/.scratch/orders/issues/{num}-slug.md"], capture_output=True, check=True).stdout


def refused(b):
    """An Issue found ready that the user wants left alone, by the Status that the chat then writes."""
    b.finding("01")
    b.issue("02")
    b.commit()
    b.says(n01=ready())
    b.triage()
    b.finding("01", status="ready-for-human")
    b.run(once=False)
    b.write(b.cwd / "slug.py", CODE + "# more\n")
    b.commit()
    b.run(once=False)
    yield "no run builds it or has it reviewed again", b.built() == ["02"] and len(b.triaged()) == 1 and b.status("01", b.branch) == "ready-for-human"


def by_hand(b):
    """A Status of needs-info that a person set, with or without a question."""
    b.finding("01")
    b.finding("02", said="The parser drops rows.")
    b.issue("03")
    b.commit()
    b.finding("01", status="needs-info")
    b.finding("02", said="The parser drops rows.", status="needs-info")
    b.commit()
    b.run(once=False)
    b.write(b.cwd / "other.py", "x = 1\n")
    b.commit()
    b.plan()
    yield "work on files that it does not name leaves it waiting", b.built() == ["03"] and not b.triaged() and "Not triaged yet" not in b.out
    b.write(b.cwd / "slug.py", CODE + "# more\n")
    b.commit()
    b.plan()
    yield "a change of one that it names makes it due", "Not triaged yet: 01." in b.out


def answered_at_once(b):
    """Questions asked outside this review, whose answer came in with them or was never committed."""
    asked = "\n## Triage Notes\n\n**What we still need from you (@reporter):**\n\n1. Which mark?\n2. For which files?\n"
    b.finding("01", status="needs-info", more=f"{asked}\nA dash, for all.\n")
    b.finding("02", status="needs-info", more=f"{asked}\n## Comments\n\nA dash.\n")
    b.finding("03", status="needs-info", more=asked)
    b.finding("04", status="needs-info", more="\n## Comments\n\nA dash.\n")
    _, _, aside = b.plan()
    yield "before any commit the answered ones are due", "Not triaged yet: 01, 02, 04." in b.out
    yield "a numbered question is shown without the answer below it", "- Which mark?\n" in aside["01"] and "- For which files?\n" in aside["01"] and "A dash" not in aside["01"]
    b.commit()
    b.plan()
    yield "and after one", "Not triaged yet: 01, 02, 04." in b.out
    b.says(**{f"n0{n}": asks("Which mark?") for n in (1, 2, 4)})
    b.triage()
    b.run(once=False)
    b.plan()
    yield "each is looked at once", len(b.triaged()) == 1 and "Not triaged yet" not in b.out


def whole_paths(b):
    """Paths that the session gives from the root of its disk."""
    b.finding("01")
    b.finding("02")
    b.commit()
    b.says(ran={"python -m t": "3 failed cases\n"}, n01=ready(claim("slug keeps spaces.", cites("{here}/slug.py", "return text.lower()"), cites("{here}\\slug.py", "3 failed cases", "python -m t"))), n02=asks("Which mark?", settles=["{here}/slug.py", "/elsewhere/x.py"]))
    b.triage()
    _, build, _ = b.plan()
    yield "they count as paths in the project", suite.nums(build) == ["01"] and "Not triaged yet" not in b.out and "`slug.py` says" in b.out
    b.run(once=False)
    yield "and nothing of the copy's place is written down", b.built() == ["01"] and len(b.triaged()) == 1 and "autopilot-triage-" not in b.text("01", b.branch) + b.text("02", b.branch) and "; `slug.py` at" in b.text("02", b.branch)


def limit_later(b):
    """The usage limit, when most of the Issues are decided and one is asked for again."""
    b.finding("01")
    b.finding("02")
    b.commit()
    b.says(n01=ready(), n02=[None, "limit"])
    code = b.triage()
    _, build, _ = b.plan()
    yield "what was decided until then is kept", code == 1 and suite.nums(build) == ["01"] and "Not triaged yet: 02." in b.out


def fixed_since(b):
    """A check whose file changes before the run."""
    b.finding("01")
    b.finding("02")
    b.finding("03")
    b.commit()
    ran = {"python -m t": "3 failed cases\n"}
    b.says(ran=ran, n03=ready(claim("slug keeps spaces.", cites(".", "3 failed cases", "python -m t"))), n01=ready(claim("slug keeps spaces.", cites("slug.py", "3 failed cases", "python -m t"))), n02=ready(claim("slug keeps spaces.", cites("", "3 failed cases", "python -m t"))))
    b.triage()
    _, build, _ = b.plan()
    yield "a check counts only with the file that it shows something of", suite.nums(build) == ["01"]
    b.write(b.cwd / "slug.py", CODE.replace("lower()", "lower().replace(' ', '-')"))
    b.commit()
    _, build, aside = b.plan()
    yield "a decision that the code has overtaken is due again and counts no more", not build and "Not triaged yet: 01" in b.out and "needs-triage" in aside["01"]


def exact(b):
    """Evidence that differs from the code in one sign, at the review and after it."""
    b.finding("01")
    b.finding("02")
    b.write(b.cwd / "limit.py", "def over(count, limit):\n    return count > limit\n")
    b.commit()
    b.says(n01=ready(claim("The limit itself passes.", cites("limit.py", "return  count > limit"))), n02=ready(claim("The limit itself is stopped.", cites("limit.py", "return count >= limit"))))
    b.triage()
    _, build, _ = b.plan()
    yield "a quote with another sign proves nothing", suite.nums(build) == ["01"]
    b.write(b.cwd / "limit.py", "def over(count, limit):\n    return count >= limit\n")
    b.commit()
    b.plan()
    yield "a fix of the file that a decision cites makes it due again", "Not triaged yet: 01, 02." in b.out


def moved(b):
    """A session that checks out an older commit in its copy and changes files there."""
    b.issue("02")
    b.commit()
    b.finding("01")
    b.commit()
    b.says(does=[["git", "checkout", "-q", "HEAD~1"]], n01=ready())
    code = b.run(once=False)
    yield "its evidence is looked up in the commit that it was given, and the run goes on", code == 0 and b.built() == ["01", "02"] and len(b.triaged()) == 1


def passed_over(b):
    """An open question that a session said nothing of."""
    b.finding("01", status="needs-info")
    b.commit()
    b.write(b.cwd / "slug.py", CODE + "# 1\n")
    b.commit()
    b.says()
    b.triage()
    b.plan()
    yield "it is not asked again as it stands", len(b.triaged()) == 2 and "Not triaged yet" not in b.out and "said nothing of it: 01." in b.out
    b.write(b.cwd / "slug.py", CODE + "# 2\n")
    b.commit()
    b.plan()
    yield "a new change of the file that it names makes it due again", "Not triaged yet: 01." in b.out


def second_question(b):
    """Questions beside older ones that stand in the comments."""
    b.finding("01", status="needs-info", more="\n## Comments\n\n## Triage Notes\n\n**What we still need from you:**\n\n- Which printer?\n\nThe blue one.\n")
    b.commit()
    b.says(n01=asks("Which paper?"))
    b.triage()
    _, _, aside = b.plan()
    yield "the plan shows the new one", "Which paper?" in aside["01"] and "Which printer?" not in aside["01"]
    b.write(b.path("01"), b.text("01") + "\nThick paper.\n")
    b.says(n01=ready())
    b.triage()
    yield "an answer to one that no run has written goes with its question", "The last review asked: Which paper?" in b.triaged()[-1]["prompt"]


def persons_needs(b):
    """What a person says an Issue needs, in forms that no rule gives."""
    b.issue("01", status="needs-triage", needs="none, but ask before publishing")
    b.issue("02", status="needs-triage", needs="\n\n- a phone to tap\n- the shop's logo")
    b.issue("03", status="needs-triage", needs="none.")
    b.issue("05", status="needs-triage", needs="none (all local)")
    b.issue("11", status="needs-triage", needs="a phone to tap (no judgment)")
    b.issue("10", status="needs-triage", needs="your own verdict on which red reads best. Do not tell me what you would pick")
    for num, asks_for in (("06", "\n1. a phone to tap\n2. the shop's logo"), ("07", "\na phone to tap\nand the shop's logo"), ("08", "\n\n- a phone to tap\n\n- the shop's logo"), ("09", " these two:\n\n  - a phone to tap\n  - the shop's logo")):
        b.issue(num, status="needs-triage", needs=asks_for)
    vat = "only if the shop is registered"
    b.finding("04")
    b.write(b.cwd / "shop.md", "The shop is not registered.\n")
    b.commit()
    b.says(n01=ready(), n02=ready(), n03=ready(), n04=ready(desired=f"Ask for the footer, {vat}.", needs=[need(f"Ask for the footer, {vat}.", condition=vat, file="shop.md", quote="The shop is not registered.")]), n05=ready(), n06=ready(), n07=ready(), n08=ready(), n09=ready(), n10=ready(), n11=ready())
    b.triage()
    _, build, aside = b.plan()
    yield "each stays a need", suite.nums(build) == ["03", "05"] and "ask before publishing" in aside["01"] and all("a phone to tap" in aside[n] and "the shop's logo" in aside[n] for n in ("02", "06", "07", "08", "09")) and "these two" not in aside["09"]
    yield "and one for the user's own judgment is kept as that", "**Verdict**" in aside["10"] and "Independent judgment: yes" in aside["10"] and "Independent judgment: no" in aside["01"] and "**Act only the user can perform**, when the work gets there: a phone to tap (no judgment). Independent judgment: no." in aside["11"]
    yield "a condition that only the model's own brief has drops no request", "the footer text" in aside["04"]
    b.run()
    text = b.text("02", b.branch)
    yield "and is written once", text.count("a phone to tap") == 1 and "\n- a phone" not in text


def fenced(b):
    b.finding("01", more="\n```\n## Comments\n\n- [ ] an example\n```\n\nThe end.\n")
    b.commit()
    b.says(n01=ready())
    b.run()
    text = as_triaged(b, "01").decode("utf-8")
    yield "a heading in a code block does not draw the brief into it", text.index("The end.") < text.index("## Agent Brief") and b.built() == ["01"]


def paused(b):
    """A run that a conflict with the source pauses after triage."""
    b.finding("01")
    b.issue("02")
    b.write(b.cwd / "a.txt", "1\n")
    b.commit()
    b.says(n01=asks("Which mark?"))
    b.run()
    b.finding("03")
    b.commit()
    b.says(n03=asks("Which mark?"))
    b.issue("04", title="waits")
    b.commit()
    script = b.start("run", EFFORT)
    b.until(lambda: "04" in b.built())
    b.write(b.cwd / "02-slug.txt", "the source's\n")
    b.commit()
    b.calls.with_name("go").write_text("")
    code = script.wait(170)
    yield "the Rundown is made before it ends", code == 3 and [suite.kind(c) for c in b.made()][-1] == "rundown" and (b.tree / "app/.scratch/orders/rundown.md").is_file()


def request_of(b):
    b.go("status", EFFORT)
    return (re.findall(r"^Request `([0-9a-f]+)`", b.out, re.M) or [""])[0]


def pause_at_limit(b):
    """[paused] The usage limit is reached as the pause makes the Rundown."""
    b.finding("01")
    b.issue("02")
    b.commit()
    b.says(n01=asks("Which mark?"))
    b.run()
    b.finding("03")
    b.issue("04", title="waits")
    b.commit()
    b.says(n03=asks("Which mark?"))
    script = b.start("run", EFFORT)
    b.until(lambda: "04" in b.built())
    b.write(b.cwd / "02-slug.txt", "the source's\n")
    b.commit()
    b.calls.with_name("rundown.limit").write_text("")
    b.calls.with_name("go").write_text("")
    code = script.wait(100)
    ident = request_of(b)
    yield "the user gets the request at once, and no limit is waited out for the Rundown", code == 3 and ident and ident in suite.b_out(b)
    b.plan()
    yield "`plan` says that the run waits for that answer, and that the source's new commits are not counted", ident in b.out and "are not counted here" in b.out
    b.calls.with_name("rundown.limit").unlink()
    count = lambda: [suite.kind(c) for c in b.made()].count("rundown")
    before = count()
    b.run()
    yield "the next run makes the Rundown, though it pauses on the same request", count() == before + 1 and request_of(b) == ident


def ships_at_pause(b):
    """[paused] The effort ships on the source while the pause makes the Rundown."""
    b.finding("01")
    b.issue("02")
    b.commit()
    b.says(n01=asks("Which mark?"))
    b.run()
    b.finding("03")
    b.issue("04", title="waits")
    b.commit()
    b.says(n03=asks("Which mark?"))
    script = b.start("run", EFFORT)
    b.until(lambda: "04" in b.built())
    b.write(b.cwd / "02-slug.txt", "the source's\n")
    b.commit()
    b.calls.with_name("rundown.waits").write_text("")
    count = lambda: [suite.kind(c) for c in b.made()].count("rundown")
    before = count()
    b.calls.with_name("go").write_text("")
    b.until(lambda: count() > before)
    suite.ship(b, spec=False)
    b.calls.with_name("rundown.waits").unlink()
    code = script.wait(100)
    yield "the run ends as shipped and asks nothing more", code == 0 and "has shipped" in suite.b_out(b) and not request_of(b)


def brought(b):
    """Issues that the source brings, with nothing to triage, and `--once`."""
    b.issue("01")
    b.commit()
    b.run(once=False)
    count = lambda: [suite.kind(c) for c in b.made()].count("rundown")
    before = count()
    b.issue("02")
    b.issue("03")
    b.commit()
    b.run()
    yield "the Rundown is made again when Issues are new", count() == before + 1 and (b.tree / "app/.scratch/orders/rundown.md").is_file()
    b.run()
    yield "and not when none is", count() == before + 1


def both_answers(b):
    """The run's question on an Issue and a request about the same file are both open, and the user answers both."""
    b.finding("01")
    b.commit()
    b.says(n01=asks("Which mark?"))
    b.run(once=False)
    b.write(b.path("01"), b.text("01").replace("needs-triage", "wontfix"))
    b.issue("03")
    b.commit()
    said = {"settled": True, "take": "source", "text": "", "proof": "The user rejects it.", "words": "Reject it."}
    b.write(b.calls.with_name("conflicts.json"), json.dumps({"01-slug": {"question": "Keep it open?"}, "reply": {"01-slug": said}}))
    b.run(once=False)
    ident = request_of(b)
    b.branch = b.git("for-each-ref", "--format=%(refname:short)", "refs/heads/autopilot/*/run").strip()
    path = b.tree / "app/.scratch/orders/issues/01-slug.md"
    b.write(path, path.read_text(encoding="utf-8") + "\n## Comments\n\nNone, reject it.\n")
    code = b.go("reply", EFFORT, "run", ident, "-", words=b"Reject it.\n")
    yield "an answer to the question, in the same file, does not void the one to the request", ident and code == 3 and not request_of(b) and b.status("01", b.branch) == "wontfix" and b.built() == ["03"]
    yield "and the user's words in the Issue are kept", "None, reject it." in b.text("01", b.branch)


def twins(b):
    """Two Issues of one review, of which one names the other as what settles its question."""
    b.finding("01")
    b.finding("02")
    b.finding("05", status="ready-for-human")
    b.commit()
    b.says(n01=asks("Which mark?", settles=[".scratch/orders/issues/02-slug.md", ".scratch/orders/issues/05-slug.md"]), n02=asks("Which?"))
    b.run(once=False)
    b.run(once=False)
    yield "the run's own commit reopens nothing", len(b.triaged()) == 1
    b.finding("05", status="wontfix")
    b.commit()
    b.plan()
    yield "a change of an Issue outside the review does", "Not triaged yet: 01." in b.out


def closed_later(b):
    b.finding("01")
    b.commit()
    b.says(n01=asks("Close it?"))
    b.run(once=False)
    path = b.tree / "app/.scratch/orders/issues/01-slug.md"
    b.write(path, path.read_text(encoding="utf-8").replace("**Status:** needs-info", "**Status:** resolved"))
    b.go("status", EFFORT)
    yield "an Issue that the user has closed is no longer listed as one with a question", "each with a question" not in b.out


CASES = {f.__name__.replace("_", "-"): f for f in (private_question, ready_issue, roster, rundown, unchanged, split_claims, unproven, stale, answer_again, held_up, by_the_run, edited, forms, answered, refused, by_hand, answered_at_once, whole_paths, limit_later, fixed_since, exact, moved, passed_over, second_question, persons_needs, fenced, paused, pause_at_limit, ships_at_pause, brought, both_answers, killed, misshapen, twins, closed_later, own_words, corrected, asked_before, self_made, new_on_source, uncommitted, line_ends)}
CASES.update(solved=against("solved", "slug already does this", "docs/slug.md", "slug puts a dash for each space"), rejected=against("rejected", "marks stay as they are", ".out-of-scope/marks.md", "slug never changes a mark"))
CASES.update({"reply": reopened(reply_in_run, "the Issue has new text, such as a reply", "run"), "code": reopened(lambda b: b.write(b.cwd / "slug.py", CODE.replace("lower()", "lower().strip()")), "`slug.py` has changed"),
              "test": reopened(lambda b: b.write(b.cwd / "out/slug.log", "1 failed\n"), "`out/slug.log` is there now"),
              "reply-on-source": reopened(reply_there, "the Issue has new text, such as a reply")})


CASES.update({"forecast": forecast, "assisted-forecast": assisted_forecast, "direct-run": direct_run})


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
