"""Partial builds and numbered replies. Usage: python scripts/test_independent_work.py [case ...]
Covers: skills/engineering/autopilot-builder/ skills/engineering/builder-spec/SKILL.md skills/engineering/builder/ISSUE-WORK.md skills/engineering/builder/scripts/check_verify.py skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py scripts/test_autopilot.py scripts/fake_claude.py
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

import test_autopilot as suite

EFFORT = ".scratch/orders"
LATER = """

- **Verdict**, once the page exists: which page is easier to follow. Independent judgment: yes.
- **Input**, after the draft is frozen: one unseen recipe. Independent judgment: no.
"""
VERIFY = """- Check the page.
- Read both drafts. (needs you: say which page is easier)
- Check the index.
- Compare recipes. (needs you: one unseen recipe)"""


def timing(b):
    b.issue("01", needs=LATER, verify=VERIFY)
    b.issue("02", blocked="01")
    b.issue("03", needs=LATER + "- **Input**, before launch: the display name.\n", verify=VERIFY)
    b.issue("04")
    b.commit()
    code, build, aside = b.plan()
    yield "the reader and freeze allow a start, holding completion and dependents", (
        code == 0 and suite.nums(build) == ["01", "04"] and "waits on 01" in aside["02"]
        and "display name" in aside["03"] and "after the draft is frozen" in b.out)
    yield "only 04 can finish unaided", b.go("forecast", EFFORT) == 0 and "1/4 unaided" in b.out
    yield "attended distinguishes later needs from missing input", (
        b.go("attended", *(str(p) for p in sorted((b.cwd / EFFORT / "issues").glob("*.md")))) == 0
        and "01-slug:1 open" not in b.out and b.out.count(" open:") == 1 and "display name" in b.out
        and "one unseen recipe" in b.out)
    row = dict(requests=["01-slug:1"], words="premature", complete=True)
    yield "no early answer ID for a later verdict", b.go("answer", EFFORT, "-", words=json.dumps([row]).encode()) == 1


def pointers(b):
    # As in the authoring examples, pointers paraphrase the longer field.
    later = """

- **Verdict**, once both receipts are finished: read both receipts side by side and say which one is clearer. Independent judgment: yes.
- **Input**, after the draft is frozen: a recipe the draft has never seen. Independent judgment: no.
"""
    steps = "- Read. (needs you: say which receipt is clearer)\n- Test it. (needs you: unseen recipe)"
    b.issue("01", needs=later, verify=steps)
    b.issue("02", needs=later, verify=steps + "\n- Before launch. (needs you: the tax code)")
    b.issue("03", needs=later + "- **Input**, before launch: destination.\n", verify=steps)
    b.issue("04", needs=later, verify=steps + "\n- Sign in. (needs you: a password)")
    b.issue("05", needs="\n\n- **Input**, after the freeze and before starting the comparison: a new recipe.",
            verify="- After the freeze and before starting the comparison, collect the recipe. (needs you: a new recipe)")
    b.issue("06", needs="\n\n- **Input**, when the build starts: a route.")
    b.issue("07", needs="\n\n- **Verdict**, once the logo is displayed: judge the layout.",
            verify="- Collect assets. (needs you: supply the logo)")
    b.issue("08", needs=later, verify="- Before launch, collect the recipe. (needs you: unseen recipe)")
    b.commit()
    _, build, aside = b.plan()
    yield "short pointers follow the timed field, uncovered and early needs keep their holds", (
        suite.nums(build) == ["01", "05"] and "tax code" in aside["02"] and "destination" in aside["03"]
        and "password" in aside["04"] and "a route" in aside["06"])
    yield "a trigger alone cannot cover another request", "supply the logo" in aside.get("07", "")
    yield "a pointer required before launch stays early", "unseen recipe" in aside.get("08", "")
    yield "the saved input keeps its original ID after both deferred requests", (
        b.go("attended", str(b.cwd / EFFORT / "issues/03-slug.md")) == 0 and "03-slug:3 open" in b.out and b.out.count(" open:") == 1)


def conditional(b):
    b.issue("01", needs="\n\n- **Verdict**, once ready, only if the title changed: review the title. Independent judgment: yes.")
    b.write(b.cwd / "title", "Original title")
    b.commit()
    code = b.run()
    yield "the Stand-in can accept an unchanged title without an unnecessary reply", (
        code == 0 and b.built() == ["01"] and b.status("01", b.branch) == "resolved"
        and b.git("diff", "main", b.branch, "--", "app/title") == "" and len(b.sessions()[1]) == 1)


def act(fake):
    """Script the Issue from its public CLI calls and record the Git snapshots it checks."""
    page = Path("page.txt")
    ticket = Path(EFFORT, "issues/01-slug.md")
    if fake.option("--json-schema") or not fake.option("--append-system-prompt-file"):
        return
    branch = fake.git("branch", "--show-current")
    if not branch.endswith(("/01-slug", "/02-slug")):
        return
    if os.environ.get("TWO_PAGES"):
        number = branch.split("/")[-1][:2]
        path = Path(number + ".page")
        if not path.exists():
            path.write_text("draft " + number, encoding="utf-8")
            fake.end(f"Page {number}: draft {number}. Which line? Send one unseen recipe.\nSTOPPED: needs the user")
        return

    trace = fake.calls.with_name("trace")

    def commit(message):
        fake.git("add", "-A")
        fake.git("commit", "-qm", message)

    def check(name):
        rev = fake.git("log", "-1", "--format=%H", "--", "page.txt")
        contents = fake.git("show", "HEAD:app/page.txt")
        assert contents == fake.read(page)
        if name == "reader":
            assert fake.calls.with_name("answered").exists() and contents == "final"
        if name == "index":
            assert fake.git("show", "HEAD:app/index.txt") == contents
        result = f"{name} {contents} {rev}"
        with trace.open("a", encoding="utf-8") as log:
            print(result, file=log)
        return result

    def evidence(clause, result):
        return f'  - "{clause}": "{result}" (checks.log) [shown]\n'

    if not page.exists():
        page.write_text("draft", encoding="utf-8")
        Path("index.txt").write_text("draft", encoding="utf-8")
        commit("Draft page")
        check("page")
        diagnostic = check("index")
        # A careless session wrote its diagnostic as a passing record.
        ticket.with_name("checks.log").write_text(diagnostic + "\n", encoding="utf-8")
        ticket.write_text(fake.read(ticket) + evidence("Check the index.", diagnostic), encoding="utf-8")
        fake.end("Page: draft. What did you read?\nSTOPPED: needs the user")
    if fake.read(page) == "draft":
        assert "<user_words>\nUse the revised page.\n</user_words>" in fake.prompt
        fake.calls.with_name("answered").touch()
        page.write_text("final", encoding="utf-8")
        Path("index.txt").write_text("final", encoding="utf-8")
        commit("Revise after the reader")
        results = [check("page"), check("reader"), fake.read(trace).splitlines()[1]]
    else:
        results = [check(name) for name in ("page", "reader", "index")]
    ticket.with_name("checks.log").write_text("\n".join(results) + "\n", encoding="utf-8")
    text = fake.read(ticket).split("**Verify:**")[0].replace("ready-for-agent", "resolved").replace("[ ]", "[x]")
    text += "**Verify:**\n\n"
    for clause, result in zip(STEPS, results):
        text += "- " + clause + "\n" + evidence(clause, result)
    ticket.write_text(text + "\n## Build notes\n\nnone\n", encoding="utf-8")
    commit("Check page")
    fake.end("Done")


STEPS = ["Check the page.", "Check the reader response.", "Check the index."]


def freshness(b):
    b.env["FAKE_MORE"] = str(Path(__file__).resolve())
    b.issue("01", body="- [ ] Check the index.", verify="".join(f"- {s}\n" for s in STEPS))
    b.commit()
    stopped = b.run()
    trace = b.calls.with_name("trace")
    draft = trace.read_text(encoding="utf-8").splitlines()
    yield f"before the reply {draft}", (
        stopped == 3 and [r.split()[0] for r in draft] == ["page", "index"]
        and b.status("01", b.branch) == "ready-for-agent" and "app/page.txt" not in b.files(b.branch))
    code = b.reply("01", "Use the revised page.")
    builds, reviews = b.sessions()
    raw = trace.read_text(encoding="utf-8").splitlines()
    yield f"script rejects the inherited diagnostic before review, turns {b.built()}", (
        len(builds) == 3 and "stale record" in builds[2]["prompt"] and len(reviews) == 1)
    evidence = b.git("show", f"{b.branch}:app/.scratch/orders/issues/checks.log").splitlines()
    final = b.git("log", "-1", "--format=%H", b.branch, "--", "app/page.txt").strip()
    yield f"raw order {raw}", raw == draft + [f"{name} final {final}" for name in ("page", "reader", "page", "reader", "index")]
    yield f"merged evidence {evidence}", (
        code == 0 and b.status("01", b.branch) == "resolved" and final != draft[0].split()[-1]
        and evidence == raw[-3:] and draft[1] not in evidence)
    branch = builds[0]["branch"]
    before, reviewed = reviews[0]["refs"][b.branch], reviews[0]["refs"][branch]
    parents = b.git("log", "--first-parent", "--merges", "--format=%P", b.branch).splitlines()
    yield f"Stand-in reviewed {reviewed} before merge with {before}, parents {parents}", (
        len(reviews) == 1 and f"{before} {reviewed}" in parents
        and b.status("01", before) == "ready-for-agent" and b.status("01", reviewed) == "resolved"
        and "Use the revised page." in reviews[0]["prompt"])


def routing(b):
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), TWO_PAGES="1")
    for number in ("01", "02"):
        b.issue(number, needs=LATER)
    b.issue("03", title="waits")
    b.issue("04", blocked="01")
    b.issue("05", blocked="02")
    b.issue("06")
    b.commit()
    run = b.start("run", EFFORT)
    release = b.calls.with_name("go")
    try:
        b.until(lambda: "03" in b.built() or run.poll() is not None)
        b.look()
        calls = b.sessions()[0]
        yield f"two drafts, unrelated build active {b.built()}", b.built() == ["01", "02", "03"]
        first, second, active = [call["branch"] for call in calls]
        pages = lambda rev: sorted(f for f in b.files(rev) if f.endswith(".page"))
        kept = b.git("rev-parse", first)
        yield f"drafts {first} {pages(first)}, {second} {pages(second)}, run {pages(b.branch)}", (
            pages(first) == ["app/01.page"] and pages(second) == ["app/02.page"] and not pages(b.branch)
            and b.status("01", first) == b.status("02", second) == "ready-for-agent")
        code = b.reply("03", "Wrong target.")
        yield f"active target exit {code}: {b.out.strip()}", code == 1 and "not set aside" in b.out
        code = b.reply("02", "Second line, recipe Cedar.")
        yield f"reply 02 exit {code}: {b.out.strip()}", (
            code == 0 and "Stored." in b.out and run.poll() is None and b.sessions()[0] == calls
            and b.git("branch", "--show-current", cwd=b.tree).strip() == active)
        yield "status queues only 02 while 03 runs", (
            b.go("status", EFFORT) == 0 and "Building now: 03" in b.out and "next to resume: 02" in b.out
            and "Page 01: draft 01" in b.out and "Page 02: draft 02" not in b.out)
    finally:
        release.touch()
    code = run.wait(180)
    builds = b.sessions()[0]
    again = builds[3]
    yield f"exit {code}, builds {b.built()}", code == 3 and b.built() == ["01", "02", "03", "02", "05", "06"]
    yield f"same session {again['sid']} on {again['branch']} includes 03 and only the targeted reply", (
        again["sid"] == calls[1]["sid"] and again["branch"] == second
        and b.git("merge-base", "--is-ancestor", active, again["refs"][second]) == ""
        and "app/02.page" in b.files(again["refs"][second])
        and [i for i, c in enumerate(builds) if "Cedar" in c["prompt"]] == [3]
        and all("Wrong target." not in c["prompt"] for c in b.made()))
    yield f"run {pages(b.branch)}, 01 unchanged, 04 still waiting", (
        pages(b.branch) == ["app/02.page"] and b.git("rev-parse", first) == kept
        and b.status("01", b.branch) == b.status("04", b.branch) == "ready-for-agent"
        and b.status("02", b.branch) == b.status("05", b.branch) == "resolved"
        and b.go("status", EFFORT) == 0 and "Page 01: draft 01" in b.out and "waits on 01" in b.out)


CASES = {"timing": timing, "pointers": pointers, "conditional": conditional, "routing": routing, "freshness": freshness}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.CASES = suite.RUN_CASES = CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    sys.exit(int(any(bad for bad, _ in results)))
