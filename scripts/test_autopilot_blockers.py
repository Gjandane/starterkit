"""Offline tests of how the Autopilot clears a dependency only on proof, on the command line, temporary Git repos and fake claude of test_autopilot.py.
Usage: python scripts/test_autopilot_blockers.py [case ...]
A case has the name of the Verify case that it is evidence for, where there is one.
Covers: skills/engineering/autopilot-builder/ skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py scripts/fake_claude.py scripts/test_autopilot.py
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import test_autopilot as suite

FREEZE = "the release of 0013 (only if it ships)"
INDEX = "- 0013 Handoff, superseded\n- 0020 Workable, shipped: supersedes 0013\n"
PROOF = {"cleared": True, "proof": "0020 shipped and superseded 0013, so 0013 never ships.", "evidence": [{"file": "docs/specs/README.md", "quote": "0020 Workable, shipped: supersedes 0013"}], "question": ""}
UPSTREAM = ".scratch/other/issues/07-store.md"


def answer(b, **by_words):
    """What the fake session says of each dependency that holds these words. Of any other it says that nothing proves it."""
    b.write(b.calls.with_name("proofs.json"), json.dumps(by_words))


def box(b, name):
    b2 = suite.Box(b.root.parent / name)
    b2.write(b2.cwd / "docs/specs/README.md", INDEX)
    return b2


def judged(b):
    return [c for c in b.made() if suite.kind(c) == "blockers"]


def blocked(b, num, rev=""):
    text = b.git("show", f"{rev or b.branch}:app/.scratch/orders/issues/{num}-slug.md")
    return re.search(r"\*\*Blocked by:\*\*(.*?)\n\n\*\*Status", text, re.S)[1].strip()


def part(b, title):
    """A part of the saved report."""
    return suite.b_out(b).split(f"## {title}\n")[1].split("\n## ")[0] if f"## {title}\n" in suite.b_out(b) else ""


def upstream(b, status, num="07-store", body="- [ ] It keeps orders."):
    b.write(b.cwd / f".scratch/other/issues/{num}.md", f"# 07: Store\n\n**Status:** {status}\n\n{body}\n")


def superseded(b):
    for name, blocker, key in (("local", FREEZE, "release of 0013"), ("upstream", f"{UPSTREAM} (0013's release. If it ships, wait until it is on `main`)", "07-store")):
        x = box(b, name)
        x.issue("01", blocked=blocker)
        x.issue("02", blocked="01")
        x.issue("03")
        x.commit()
        answer(x, **{key: PROOF})
        code = x.run(once=False)
        b.out = x.out
        yield f"{name}: the condition is cleared, and what waited behind it is built", code == 0 and x.built() == ["01", "02", "03"]
        yield f"{name}: one session judged it, that can only read", len(judged(x)) == 1 and suite.option(judged(x)[0], "--tools") == "Read,Grep,Glob" and "claude-mid-1" in judged(x)[0]["args"]
        yield f"{name}: the report names the Issue, the dependency and the proof", all(word in part(x, "Cleared dependencies") for word in ("01 Title 01", blocker, PROOF["proof"], "docs/specs/README.md", "supersedes 0013"))
        yield f"{name}: the Issue changed on the run's branch alone", blocked(x, "01") == "None" and blocked(x, "01", "main") == blocker and blocked(x, "02") == "01"
        yield f"{name}: in a commit of its own, which holds the proof", PROOF["proof"] in x.git("log", "--format=%B", "--grep=Autopilot: clear", x.branch)


def missing(b):
    for name, blocker in (("local", "09"), ("upstream", UPSTREAM)):
        x = box(b, name)
        x.issue("01", blocked=blocker)
        x.issue("02", blocked="01")
        x.issue("03")
        x.commit()
        answer(x, **{blocker: {"cleared": False, "question": "Where did the store go?"}})
        code = x.run(once=False)
        b.out = x.out
        yield f"{name}: it keeps its dependents waiting while the independent one is built", code == 3 and x.built() == ["03"]
        yield f"{name}: the question stands in the report under its Issue, with what the user can do", all(word in part(x, "Set aside") for word in ("01 Title 01", "Where did the store go?", "`Blocked by`", blocker)) and "waits on 01" in part(x, "Still blocked")
        yield f"{name}: `status` shows it too", x.go("status", ".scratch/orders") == 0 and "Where did the store go?" in x.out
        yield f"{name}: the dependency stands, and nothing is reported as cleared", blocked(x, "01") == blocker and not part(x, "Cleared dependencies")
        yield f"{name}: a reply is refused with the way to answer", x.reply("01", "Go.") == 1 and "Blocked by" in x.out
        count = len(judged(x))
        yield f"{name}: with nothing new, a later run asks no session again", x.run(once=False) == 3 and len(judged(x)) == count
        x.write(x.tree / "app/.scratch/orders/issues/01-slug.md", (x.tree / "app/.scratch/orders/issues/01-slug.md").read_text(encoding="utf-8").replace(f"**Blocked by:** {blocker}", "**Blocked by:** None"))
        yield f"{name}: once the user takes the dependency out there, the rest is built", x.run(once=False) == 0 and x.built() == ["03", "01", "02"]

    x = box(b, "deleted")
    upstream(x, "resolved", body="- [x] It keeps orders.")
    x.issue("01", blocked=UPSTREAM)
    x.commit()
    x.git("rm", "-qr", "app/.scratch/other")
    x.git("commit", "-qm", "ship: 0002 Store")
    answer(x, **{"07-store": {"cleared": True, "proof": "It was resolved before Ship took it away.", "evidence": [{"file": "history", "quote": "**Status:** resolved"}]}})
    code = x.run(once=False)
    b.out = x.out
    yield "deleted: the session gets the commit that removed the file and its last text, and may quote them", "ship: 0002 Store" in judged(x)[0]["prompt"] and code == 0 and x.built() == ["01"]


def reject(x, where, met):
    """An Issue behind a rejected one, whose need another file may meet."""
    if where == "local":
        x.issue("05", status="wontfix", body="- [ ] It keeps orders.")
    else:
        upstream(x, "wontfix")
    blocker = "05" if where == "local" else UPSTREAM
    x.issue("01", blocked=blocker)
    x.issue("03")
    x.write(x.cwd / "store.md", "The archive keeps orders for ten years.\n")
    x.commit()
    answer(x, **{blocker: {"cleared": True, "proof": "The archive keeps them.", "evidence": [{"file": "store.md", "quote": "archive keeps orders"}]} if met else {"cleared": False, "question": "Who keeps the orders now?"}})
    return blocker, x.run(once=False)


def wontfix_unmet(b):
    for where in ("local", "upstream"):
        x = box(b, where)
        blocker, code = reject(x, where, False)
        b.out = x.out
        yield f"{where}: the dependent waits with its question, and the independent one is built", code == 3 and x.built() == ["03"] and "Who keeps the orders now?" in part(x, "Set aside").split("### 01")[1].split("### ")[0]
        yield f"{where}: the dependency stands", blocked(x, "01") == blocker
        yield f"{where}: the session is told that it was rejected", "wontfix" in judged(x)[0]["prompt"]


def wontfix_met(b):
    for where in ("local", "upstream"):
        x = box(b, where)
        _, code = reject(x, where, True)
        b.out = x.out
        yield f"{where}: the dependent is built, and the rejected Issue never is", x.built() == ["01", "03"] and code == (3 if where == "local" else 0)
        yield f"{where}: the report has the proof", "The archive keeps them." in part(x, "Cleared dependencies") and "store.md" in part(x, "Cleared dependencies")
        if where == "local":
            yield f"{where}: it is still `wontfix`", x.status("05", x.branch) == "wontfix"


def two_blockers(x):
    """01 waits on an obsolete condition and on an open Issue. 03 is independent."""
    x.issue("01", blocked=f"{FREEZE}, 02")
    x.issue("02", status="needs-info")
    x.issue("03")
    x.commit()
    answer(x, **{"release of 0013": PROOF})


def preview(b):
    two_blockers(b)
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    b.commit()
    refs = b.git("for-each-ref")
    code, build, aside = b.plan()
    yield "`plan` names the dependency that it would clear, and the proof", code == 0 and FREEZE in b.out.split("Would clear")[1] and PROOF["proof"] in b.out
    yield "and what still holds the Issue then", suite.nums(build) == ["03"] and "waits on 02" in aside["01"] and "condition in words" not in aside["01"]
    yield "it writes no file and makes no commit, branch or worktree", b.untouched and b.git("for-each-ref") == refs and b.git("worktree", "list").count("\n") == 1 and not b.git("status", "--porcelain")
    yield "it starts one session, which can only read, and no build", len(b.made()) == len(judged(b)) == 1
    b.issue("02")
    b.commit()
    yield "an Issue that a clearance would free counts as one to build", suite.nums(b.plan()[1]) == ["01", "02", "03"]
    answer(b, limit=True)
    _, build, aside = b.plan()
    yield "at a usage limit `plan` waits for nothing, keeps the dependency and says so", suite.nums(build) == ["02", "03"] and "condition in words" in aside["01"] and "could not be checked" in b.out
    count = len(b.made())
    yield "the list of efforts starts no session", b.go("plan") == 0 and b.listed() and len(b.made()) == count


def one_edge(b):
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    two_blockers(b)
    code = b.run(once=False)
    yield "only the proven dependency goes", blocked(b, "01") == "02" and code == 3 and b.built() == ["03"]
    diff = b.git("log", "-p", "--format=", "--grep=Autopilot: clear", b.branch)
    yield "the commit changes that one line of that one file", [line for line in diff.splitlines() if re.match(r"[-+](?![-+])", line)] == [f"-**Blocked by:** {FREEZE}, 02", "+**Blocked by:** 02"]
    yield "the source branch and checkout stand as they were", blocked(b, "01", "main") == f"{FREEZE}, 02" and b.untouched
    forms = {"listed": (f"\n\n- 02\n- {FREEZE}\n- 04", "- 02\n- 04"), "first": (f"{FREEZE} and 02", "02"), "last": (f"02, {FREEZE}.", "02"), "only item": (f"\n\n- {FREEZE}", "None"),
             "sentence item": (f"\n\n- {FREEZE}.\n- 02", "- 02"), "comma item": (f"\n\n- {FREEZE},\n- 02", "- 02"), "spaced items": (f"\n\n- 04.\n\n- {FREEZE}\n\n- 02", "- 04.\n\n- 02")}
    for name, (field, left) in forms.items():
        x = box(b, name.replace(" ", "-"))
        x.issue("01", blocked=field)
        x.issue("02", status="needs-info")
        x.issue("04", status="needs-info")
        x.commit()
        answer(x, **{"release of 0013": PROOF})
        x.go("run", ".scratch/orders")
        b.out = x.out
        yield f"{name}: the others stand as written", blocked(x, "01", x.git("for-each-ref", "--format=%(refname:short)", "refs/heads/autopilot/*/run").strip()) == left


def independent(b):
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    two_blockers(b)
    b.issue("04", blocked="09")
    b.commit()
    code = b.run(once=False)
    yield "the independent Issue is built after the clearance and before any question is answered", code == 3 and b.built() == ["03"]
    kinds = [suite.kind(c) for c in b.made()]
    yield "one session judges all of them, before the build", kinds.index("blockers") < kinds.index("build") and "release of 0013" in judged(b)[0]["prompt"] and "09" in judged(b)[0]["prompt"]
    yield "the unproven one keeps its question", "04 Title 04" in part(b, "Set aside")


def false_proof(b):
    wrong = {"made-up": {"file": "docs/specs/README.md", "quote": "0013 will never ship"}, "no-file": {"file": "docs/none.md", "quote": "supersedes 0013"}, "outside": {"file": "../../calls.jsonl", "quote": "session"},
             "itself": {"file": ".scratch/orders/issues/01-slug.md", "quote": "the release of 0013"}, "nothing": None, "ignored": {"file": "notes.tmp", "quote": "0013 is dead for good"}, "not committed": {"file": "notes.md", "quote": "0013 is dead for good"}}
    for name, one in wrong.items():
        x = box(b, name.replace(" ", "-"))
        x.issue("01", blocked=FREEZE)
        x.write(x.cwd / ".gitignore", "*.tmp\n")
        x.write(x.cwd / "notes.tmp", "0013 is dead for good\n")
        x.commit()
        x.write(x.cwd / "notes.md", "0013 is dead for good\n")
        answer(x, **{"release of 0013": {**PROOF, "evidence": [one] if one else []}})
        code, build, aside = x.plan()
        b.out = x.out
        yield f"{name}: evidence that cannot be found clears nothing, and the user is asked", not build and FREEZE in aside["01"] and "Would clear" not in x.out and "?" in aside["01"]


def named_inside(b):
    """A condition that names a blocker of its own goes only once that one is done."""
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    upstream(b, "ready-for-agent")
    b.issue("01", blocked="the release of 0013 once 02 is done")
    b.issue("02", status="needs-info")
    b.issue("03", blocked=f"the release of 0013 after {UPSTREAM}")
    b.issue("04", blocked="the release of 0013 once 05 is done")
    b.issue("05", status="resolved")
    b.issue("13", status="needs-info")
    b.commit()
    answer(b, **{"release of 0013": PROOF})
    code = b.run(once=False)
    yield "proof of the condition does not release what else it names", code == 3 and b.built() == ["04"] and "02" in blocked(b, "01") and UPSTREAM in blocked(b, "03")
    yield "the user is told which one is open", "02 is still open" in part(b, "Set aside") and f"{UPSTREAM} is still open" in part(b, "Set aside")


def twice(b):
    """The same dependency named twice, beside another Issue's that has proof."""
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    b.issue("01", blocked="09, 02, 09")
    b.issue("02", status="needs-info")
    b.issue("04", blocked="the audit by Kim")
    b.issue("04_01", blocked="the audit by Kim")
    b.issue("05", blocked=FREEZE)
    b.commit()
    answer(b, **{"release of 0013": PROOF})
    code = b.run(once=False)
    yield "a reply names such an Issue by its number in any form", b.reply("4_1", "Go.") == 1 and "Blocked by" in b.out
    yield "each proof counts for its own Issue alone", code == 3 and b.built() == ["05"] and blocked(b, "04") == "the audit by Kim" and "05 Title 05 no longer waits on \"the release" in part(b, "Cleared dependencies")
    answer(b, **{"09": PROOF})
    b.issue("06")
    b.git("add", "-A")
    b.git("commit", "-qm", "more")
    b.run(once=False)
    yield "a proven one goes wherever it stands in the field", blocked(b, "01") == "02"


def lost_files(b):
    """What is missing in a way of its own: a local number that Git remembers, and a path that is on no drive here."""
    b.issue("09", status="resolved", body="- [x] It keeps orders.")
    b.issue("01", blocked="9 (Store)")
    b.issue("02", blocked="09")
    b.issue("03")
    b.issue("04", blocked="Q:/notes/x.md")
    b.issue("05", blocked="//srv/share/x.md")
    b.commit()
    b.git("rm", "-q", "app/.scratch/orders/issues/09-slug.md")
    b.git("commit", "-qm", "ship: 09")
    answer(b, **{"9": {"cleared": True, "proof": "It was resolved before it went.", "evidence": [{"file": "history:3", "quote": "**Status:** resolved"}]}})
    code = b.run(once=False)
    yield "Git's last text of a local Issue proves that it was resolved", code == 3 and b.built() == ["01", "02", "03"] and judged(b)[0]["prompt"].count("removed `app/.scratch/orders/issues/09-slug.md`") == 2
    yield "a path on another drive or share holds its own Issue and nothing else", all(f"### 0{n}" in part(b, "Set aside") for n in (4, 5))


def spaced(b):
    b.issue("02", status="resolved")
    b.issue("03", status="resolved")
    b.issue("04")
    b.issue("01", blocked="[02](02-slug.md) [03](03-slug.md)")
    b.issue("05", blocked="docs/none.md 04")
    b.commit()
    _, build, aside = b.plan()
    yield "two resolved links with a space between hold nothing", suite.nums(build) == ["01", "04"]
    yield "a missing file beside an open Issue is a dependency of its own", "\"docs/none.md\"" in aside["05"]


def unjudged(b):
    b.issue("01", blocked=FREEZE)
    b.issue("03")
    b.commit()
    answer(b, breaks=True)
    code, build, aside = b.plan()
    yield "a session that fails leaves `plan` whole, with the reason", code == 0 and suite.nums(build) == ["03"] and "529 overloaded" in b.out and "01" in aside
    good, b.env["AUTOPILOT_CLAUDE"] = b.env["AUTOPILOT_CLAUDE"], '["no-such-claude"]'
    code, build, _ = b.plan()
    yield "so does a claude that cannot start", code == 0 and suite.nums(build) == ["03"] and "could not be checked" in b.out
    b.env["AUTOPILOT_CLAUDE"] = good
    code = b.run(once=False)
    yield "in a run the dependency stands, the user is asked and the independent Issue is built", code == 3 and b.built() == ["03"] and "01 Title 01" in part(b, "Set aside") and FREEZE in part(b, "Set aside")
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    b.commit()
    answer(b, **{"release of 0013": PROOF})
    yield "the next run asks again", b.run(once=False) == 0 and b.built() == ["03", "01"]


def line_ends(b):
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    for num, change in (("01", lambda text: text.replace("\n", "\r\n")), ("02", lambda text: text.replace("\n", "\r\n", 3))):
        b.issue(num, blocked=f"{FREEZE}, 03")
        path = b.cwd / f".scratch/orders/issues/{num}-slug.md"
        path.write_bytes(change(path.read_text(encoding="utf-8")).encode())
    b.issue("03", status="needs-info")
    b.issue("04")
    b.commit()
    answer(b, **{"release of 0013": PROOF})
    b.run(once=False)
    for num, kind in (("01", "all"), ("02", "some")):
        yield f"with {kind} lines ending as on Windows, only the one line changes", b.git("diff", "--numstat", "main", b.branch, "--", f"app/.scratch/orders/issues/{num}-slug.md").split()[:2] == ["1", "1"]


def later_proof(b):
    b.issue("01", blocked="09")
    b.issue("02")
    b.issue("03")
    b.commit()
    b.run()
    yield "the first choice asks", len(judged(b)) == 1 and b.built() == ["02"]
    answer(b, **{"09": {"cleared": True, "proof": "02 made it.", "evidence": [{"file": "02-slug.txt", "quote": "built by 02"}]}})
    b.run()
    yield "while others can be built, no session looks again", len(judged(b)) == 1 and b.built() == ["02", "03"]
    b.write(b.tree / "app/02-slug.txt", "built by 02\n")
    yield "once none can, what is new since then is looked at, and the Issue is built", b.run(once=False) == 0 and len(judged(b)) == 2 and b.built() == ["02", "03", "01"]


def restored(b):
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    two_blockers(b)
    b.run(once=False)
    path = b.tree / "app/.scratch/orders/issues/01-slug.md"
    b.write(path, path.read_text(encoding="utf-8").replace("**Blocked by:** 02", f"**Blocked by:** {FREEZE}, 02"))
    count = len(judged(b))
    yield "a cleared dependency that the user puts back is kept, and no session judges it again", b.run(once=False) == 3 and blocked(b, "01") == f"{FREEZE}, 02" and len(judged(b)) == count
    yield "`plan` promises no clearance of it either", b.go("plan", ".scratch/orders") == 0 and "Would clear" not in b.out
    yield "the report no longer calls it cleared and says why it stands", not part(b, "Cleared dependencies") and "again" in part(b, "Set aside")


def moves_meanwhile(b):
    b.write(b.cwd / "docs/specs/README.md", INDEX)
    b.issue("01", blocked=FREEZE)
    b.issue("02")
    b.commit()
    answer(b, waits=True, **{"release of 0013": PROOF})
    script = b.start("run", ".scratch/orders")
    b.until(lambda: judged(b))
    suite.commit_on_source(b, "02")
    b.calls.with_name("go").write_text("")
    yield "what the source closes while the session reads is not built", script.wait(180) == 0 and b.built() == ["01"]


CASES = {"superseded": superseded, "missing": missing, "wontfix-unmet": wontfix_unmet, "wontfix-met": wontfix_met, "preview": preview, "one-edge": one_edge, "independent": independent,
         "false-proof": false_proof, "later-proof": later_proof, "restored": restored, "moves-meanwhile": moves_meanwhile, "twice": twice, "named-inside": named_inside, "lost-files": lost_files, "spaced": spaced, "unjudged": unjudged, "line-ends": line_ends}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.CASES = suite.RUN_CASES = CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    failed = sum(bad for bad, _ in results)
    print(f"\ncases: {len(results)}, failed checks: {failed}")
    sys.exit(1 if failed else 0)
