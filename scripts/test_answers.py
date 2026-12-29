"""Early answers in disposable Git repos. Usage: python scripts/test_answers.py [case ...]
Covers: skills/engineering/BUILD-ANSWERS.md skills/engineering/autopilot-builder/ skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py skills/engineering/builder-spec/SKILL.md skills/engineering/ship/SKILL.md scripts/test_needs.py scripts/test_autopilot.py scripts/fake_claude.py
"""
import json
import os
from pathlib import Path
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import test_autopilot as suite
from test_needs import Box

EFFORT = ".scratch/orders"
INPUT = "\n\n- **Input**, before launch: the recipient name and route code."
CAP = "\n- **Approval with a cap**, before launch: carrier checks in credits, including retries."


def answer(b, *rows):
    return b.go("answer", EFFORT, "-", words=json.dumps(rows).encode())


def incomplete(b):
    b.issue("01", needs=INPUT + CAP)
    b.issue("02", blocked="01")
    b.issue("03")
    b.commit()
    b.go("forecast", EFFORT)
    partial = dict(requests=["01-slug:1"], words="Juniper", missing="route code")
    yield "one clarification, no launch", answer(b, partial) == 0 and "Clarify" in b.out and not b.made()
    yield "still incomplete, no repeat", answer(b, partial) == 0 and "Clarify" not in b.out and "waiting" in b.out
    yield "only independent work can start", suite.nums(b.plan()[1]) == ["03"]
    yield "empty completions refused", answer(b, dict(requests=["01-slug:1"], complete=True, words=" ")) == 1
    yield "accept both details", answer(b, dict(requests=["01-slug:1"], complete=True, words="Juniper, OR9")) == 0
    _, build, aside = b.plan()
    yield "cap still holds 01 and its dependent", suite.nums(build) == ["03"] and "carrier checks" in aside["01"] and "recipient" not in aside["01"]
    approval = dict(requests=["01-slug:2"], complete=True, words="Go")
    yield "go supplies no ceiling", answer(b, approval) == 1
    limit = dict(amount=7, unit="credits", scope="all carrier checks and retries")
    yield "an explicit ceiling releases both", answer(b, dict(approval, words="Seven credits total", cap=limit)) == 0 and suite.nums(b.plan()[1]) == ["01", "02", "03"]
    b.issue("01", needs=INPUT.replace("route code", "postcode") + CAP)
    yield "changed request waits again", suite.nums(b.plan()[1]) == ["03"] and not b.made()


def desktop(b):
    action = "\n- **Act only the user can perform**, once ready: load the checkout in Claude Desktop. Independent judgment: no."
    b.issue("01", where="desktop", needs=INPUT + action, verify="- Run the tests. (needs you: report the plugin directory)")
    b.issue("02", blocked="01")
    b.commit()
    row = dict(requests=["01-slug:1"], complete=True, words="Cloud Finch, XR2")
    cmd = ("attended", str(b.path("01")))
    yield "attended separates the early request and Desktop completion check", (
        b.go(*cmd) == 0 and "01-slug:1 open" in b.out and "Desktop check before completion" in b.out and "01-slug:2" not in b.out)
    yield "private input holds launch", not b.plan()[1] and "01-slug:1" in b.out
    yield "a Desktop result cannot be supplied as an early answer", answer(b, dict(row, requests=["01-slug:2"])) == 1
    yield "the answer releases only independent work", answer(b, row) == 0 and suite.nums(b.plan()[1]) == ["01"] and "Independent work only" in b.out
    yield "neither the mixed Issue nor its dependent counts as unaided", b.go("forecast", EFFORT) == 0 and "0/2 unaided" in b.out
    pending = lambda: b.status("01", b.branch) == "ready-for-agent" and "02" not in b.built() and "load the checkout in Claude Desktop" in b.plan()[2].get("01", "")
    yield "private marker and builder pass leave Desktop pending", b.run(once=False) == 3 and b.built() == ["01"] and "**User answered:** yes" in b.text("01", b.branch) and pending()
    yield "restart retains the Desktop question", b.run(once=False) == 3 and pending()
    yield "an unrelated reply cannot count as the reported result", b.reply("01", "Use blue.") == 3 and pending()
    yield "another restart still holds the dependent", b.run(once=False) == 3 and pending()
    yield "only the reported directory releases the dependent", b.reply("01", "Claude Desktop reports /demo.") == 0 and b.status("01", b.branch) == "resolved" and b.built()[-1] == "02"


def desktop_reply(b):
    b.issue("01", verify="- Run the tests. (needs you: report the plugin directory in Claude Desktop)")
    b.issue("02", blocked="01")
    b.commit()
    marker = "**User answered:** yes"
    yield "Desktop step alone requests its result", b.run(once=False) == 3 and "report the plugin directory" in b.out
    yield "unrelated reply leaves the run branch unmarked", b.reply("01", "Use blue.") == 3 and marker not in b.text("01", b.branch)
    yield "restart still waits without marking or starting dependents", (
        b.run(once=False) == 3 and "report the plugin directory" in b.out and marker not in b.text("01", b.branch) and "02" not in b.built())
    code = b.reply("01", "Claude Desktop reports /demo.")
    history = b.git("log", "--reverse", "--first-parent", "--format=%s", b.branch)
    yield "verified result merges first and only then records the marker", (
        code == 0 and b.status("01", b.branch) == "resolved" and marker in b.text("01", b.branch) and "02" in b.built()
        and 0 <= history.find("/01-slug'") < history.find("Record which Issues the user answered"))


def act(fake):
    """A fake implementer uses just the records its build session received."""
    if not fake.prompt.startswith("Build this Issue:"):
        return
    for name in re.findall(r"^- Private answer: `([^`]+)`", fake.prompt, re.M):
        path = Path(name)
        record = json.loads(fake.read(name))
        contents = (path.parent / record["files"][0]).read_bytes()
        fake.calls.with_name(path.parent.name + ".used").write_text(
            json.dumps([record["words"], contents.hex(), record["cap"]]), encoding="utf-8")
        if "Copy the supplied file to public.bin" in fake.read(re.search(r"Build this Issue: `([^`]+)", fake.prompt)[1]):
            Path("public.bin").write_bytes(contents)


def shared(b, copy=False):
    b.issue("01", needs=INPUT + CAP)
    b.commit()
    b.issue("02", blocked="01", needs=CAP, body="- [ ] Copy the supplied file to public.bin" if copy else "- [ ] Read the recipient privately.")
    b.env["FAKE_MORE"] = str(Path(__file__).resolve())
    file = b.cwd / EFFORT / "drop.bin"
    payload = b"ROUTE-8GX\x00"
    file.write_bytes(payload)
    words = "Pepper Kite, RT59. File attached. 6721 credits total."
    cap = dict(amount=6721, unit="credits", scope="all carrier checks and retries")
    row = dict(requests=["01-slug:1", "01-slug:2", "02-slug:1"], words=words, complete=True, files=[str(file.parent / "issues/../drop.bin")], cap=cap)
    if answer(b, row) != 0:
        yield "private intake", False
        return
    used = lambda: list(b.root.parent.glob("*.used"))
    expected = [words, payload.hex(), cap]
    yield "setup and first build use the private answer", b.run() == 0 and b.built() == ["01"] and len(used()) == 1 and json.loads(used()[0].read_text()) == expected
    yield "only the answer marker on both Issues", all("**User answered:** yes" in b.text(n, b.branch) for n in ("01", "02"))
    if not used():
        return
    used()[0].unlink()
    file.unlink()
    yield "restart gives the dependent the same text, private file and shared ceiling", b.run() == 0 and b.built() == ["01", "02"] and json.loads(used()[0].read_text()) == expected
    commits = b.git("rev-list", "--all").splitlines()
    paths = [(rev, p) for rev in commits for p in b.files(rev)]
    yield f"setup and all {len(commits)} commits inspected", "Autopilot setup" in b.git("log", "--all", "--pretty=%s") and len(commits) >= 5
    yield "no original file or private text, file bytes or cap in history outside the required destination", not any(
        "drop.bin" in p or p != "app/public.bin" and any(part in b.git("show", f"{rev}:{p}") for part in ("Pepper Kite", "6721", "ROUTE-8GX"))
        for rev, p in paths)
    yield "file copied only where expressly required" if copy else "file stays private without a copy requirement", (
        b.git("show", f"{b.branch}:app/public.bin") == payload.decode() if copy else all(p != "app/public.bin" for _, p in paths))


def attended(b):
    b.issue("01", needs=INPUT, verify="- Run the tests. (needs you: supply recipient)")
    b.issue("02", needs=INPUT)
    b.commit()
    command = ("attended", str(b.path("01")))
    yield "selected ticket only, both the field and Verify pointer", b.go(*command) == 0 and "01-slug:1" in b.out and "01-slug:2" in b.out and "02-slug" not in b.out
    record = dict(requests=["01-slug:1", "01-slug:2"], complete=True, words="Swift Finch, XR2")
    save = lambda row: b.go(*command, "--save", words=json.dumps([row]).encode())
    yield "answers outside selection refused", save(dict(record, requests=["02-slug:1"])) == 1
    # The attended builder owns its integration checkout. This command intentionally marks the selected Issue there.
    before = b.checkout()
    original = b.text("01")
    done = b.open((*command, "--save"))
    done.communicate(json.dumps([record]).encode(), timeout=20)
    after = b.checkout()
    omit = lambda snapshot: {k: v for k, v in snapshot[0].items() if k != "app/.scratch/orders/issues/01-slug.md"}
    yield "only a marker enters setup", (done.returncode == 0 and omit(before) == omit(after) and before[1:3] == after[1:3]
                                        and after[3] == " M app/.scratch/orders/issues/01-slug.md\0"
                                        and b.text("01").replace("**User answered:** yes\n", "") == original)
    b.commit()
    yield "resumed worktree reads the same private answer", b.go(*command) == 0 and "Private answer" in b.out and "Swift Finch" not in b.out and "waiting" not in b.out
    yield "a different builder has no approval", not b.plan()[1]


def cleanup(b):
    b.issue("01", needs=INPUT)
    b.issue("01", needs=INPUT, effort="other")
    b.commit()
    row = dict(requests=["01-slug:1"], complete=True, words="Swift Finch, XR2")
    answer(b, row)
    b.go("answer", ".scratch/other", "-", words=json.dumps([dict(row, words="Gold Hare, XY4")]).encode())
    b.run()
    home = b.tree / "app" / EFFORT / "autopilot"
    yield "run exists and holds its private state", home.is_dir() and (home / "state.json").is_file()
    yield "Ship clears just the selected run's Scratch", b.go("cleanup", EFFORT) == 0 and not home.exists() and not b.plan()[1] and suite.nums(b.plan(".scratch/other")[1]) == ["01"]
    yield "another Effort alone retains private records", [json.loads(p.read_text(encoding="utf-8"))["words"] for p in (b.root / ".git/autopilot").rglob("answer.json")] == ["Gold Hare, XY4"]


def reuse(b):
    b.issue("01", needs=INPUT, title="needs the user")
    b.commit()
    row = dict(requests=["01-slug:1"], complete=True, words="Swift Finch, XR2")
    answer(b, row)
    code = b.run()
    yield "private record supplied to the reviewer as well as the builder", code == 3 and "Private answer" in b.sessions()[1][0]["prompt"]
    words = "Blue, with Zephyr982."
    yield "later reply resumes the waiting branch", b.reply("01", words) == 0 and words in b.sessions()[0][-1]["prompt"]
    yield "private reply stored and absent from every commit", (
        any(words in p.read_text(encoding="utf-8") for p in (b.tree / "app" / EFFORT / "autopilot/replies").glob("*.txt"))
        and not b.git("log", "--all", "-SZephyr982", "--oneline") and not b.dirty())


def attachment(b):
    b.issue("01")
    b.issue("02", needs=INPUT)
    b.commit()
    b.run()
    file = b.tree / "app" / EFFORT / "inbox.bin"
    b.write(file, "Secret-RF135")
    row = dict(requests=["02-slug:1"], words="Finch, R17", complete=True, files=[str(file)])
    yield "receive a file after setup", answer(b, row) == 0
    code = b.run()
    yield "hold while an unignored original remains in the run checkout", code == 1 and not b.git("log", "--all", "-SSecret-RF135", "--oneline")
    file.unlink()
    yield "missing original does not break private reuse", b.run() == 0 and b.built() == ["01", "02"] and not b.git("log", "--all", "-SSecret-RF135", "--oneline")


def later(b):
    b.issue("01", needs="Input, before launch: upload the route CSV only.")
    b.issue("02")
    b.commit()
    file = b.root.parent / "route.csv"
    b.write(file, "route\nRT1\n")
    row = dict(requests=["01-slug:1"], complete=True, words="", files=[str(file)])
    yield "an attachment can be the entire answer", answer(b, row) == 0 and suite.nums(b.plan()[1]) == ["01", "02"]
    for private in (b.root / ".git/autopilot").rglob("*.csv"):
        private.unlink()
    yield "lost attachment restores its hold and permits clarification", suite.nums(b.plan()[1]) == ["02"] and "already asked" not in b.out
    row = dict(requests=["02-slug:reply"], complete=True, words="Allow 2 MB for Orion.")
    cmd = ("attended", str(b.path("02")))
    process = b.open((*cmd, "--save"))
    process.communicate(json.dumps([row]).encode(), timeout=30)
    yield "unforeseen attended decision stays private on restart", (process.returncode == 0 and b.go(*cmd) == 0 and "02-slug:reply" in b.out
                                                                  and "Private answer" in b.out and "Orion" not in b.out + b.text("02"))


    process = b.open((*cmd, "--save"))
    process.communicate(json.dumps([dict(row, words="Yes, remove alpha.txt too.")]).encode(), timeout=30)
    yield "both distinct decisions survive the next restart", process.returncode == 0 and b.go(*cmd) == 0 and b.out.count("Private answer") == 2


def required_copy(b):
    yield from shared(b, copy=True)


CASES = {"desktop": desktop, "desktop-reply": desktop_reply, "later": later, "attachment": attachment, "reuse": reuse, "attended": attended, "cleanup": cleanup, "incomplete": incomplete, "private": shared, "required-copy": required_copy}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.Box, suite.CASES, suite.RUN_CASES = Box, CASES, CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    sys.exit(int(any(bad for bad, _ in results)))
