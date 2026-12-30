"""Autopilot's reply deadline. Usage: python scripts/test_user_wait.py [case ...]
Covers: skills/engineering/autopilot-builder/ skills/engineering/builder-spec/SKILL.md skills/engineering/builder/scripts/check_verify.py skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py skills/engineering/retro/sessions.py scripts/test_autopilot.py scripts/fake_claude.py
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
import time

import test_autopilot as suite

EFFORT = ".scratch/orders"

# Control the CLI's wall clock across processes. Keep real sleeps short and
# leave the harness's own timeouts on real time.
CLOCK = """
import os, sys, time
from pathlib import Path
if sys.argv[0].endswith("autopilot.py"):
    folder = Path(os.environ["FAKE_CALLS"]).parent
    epoch = int(os.environ["EPOCH"])
    time.time = lambda: epoch + int((folder / "seconds").read_text(encoding="utf-8"))
    sleep = time.sleep
    time.sleep = lambda delay: sleep(min(delay, 0.05))
"""


def advance(calls, seconds):
    path = calls.with_name("seconds")
    new = path.with_suffix(".new")
    new.write_text(str(seconds), encoding="utf-8")
    for attempt in range(10):
        try:
            return new.replace(path)
        except PermissionError:  # Windows may still have the old file open for a read
            if attempt == 9:
                raise
            time.sleep(0.01)


def act(fake):
    """Each partial Issue leaves a draft on its branch. Ask five minutes apart."""
    with fake.calls.with_name("times").open("a", encoding="utf-8") as log:
        print(fake.read(fake.calls.with_name("seconds")), file=log)
    if fake.option("--json-schema") or not fake.option("--append-system-prompt-file"):
        return
    branch = fake.git("branch", "--show-current")
    if branch.endswith(("/01-slug", "/02-slug")):
        num = branch.split("/")[-1][:2]
        draft = Path(num + ".page")
        if not draft.exists():
            draft.write_text("draft " + num, encoding="utf-8")
            advance(fake.calls, 0 if num == "01" else 300)
            fake.end(f"Page {num}: which line? Send one unseen recipe.\nSTOPPED: needs the user")
    if branch.endswith("/03-slug"):
        if os.environ.get("INTERRUPT_03") and fake.once("interrupt"):
            advance(fake.calls, 1200)
            fake.kill_the_script()
        advance(fake.calls, int(os.environ["FINISH"]))


def launch(b):
    with b.calls.with_name("run.txt").open("ab") as out:
        return b.open(["run", EFFORT], stdout=out, stderr=out)


def start(b, finish, restart=False, chain=False):
    b.out = ""
    b.write(b.calls.with_name("sitecustomize.py"), CLOCK)
    b.env.update(PYTHONPATH=str(b.calls.parent), EPOCH=str(int(time.time())), FINISH=str(finish),
                 AUTOPILOT_FAST="0", FAKE_MORE=str(Path(__file__).resolve()))
    advance(b.calls, 0)
    b.issue("01")
    b.issue("02")
    if restart:
        b.env["INTERRUPT_03"] = "1"
    b.issue("03")
    b.issue("04", blocked="02")
    if chain:
        b.issue("06", blocked="04")
        b.issue("07", needs="\n\n- **Input**, before launch: display name.")
        b.issue("08", status="wontfix")
    b.commit()
    return launch(b)


def steps(b):
    return [suite.kind(c) for c in b.ends()]


def pending_lines(output):
    return [line.strip() for line in output.splitlines() if "which line?" in line or "waits on 02" in line]


def first_end(b):
    times = b.calls.with_name("times").read_text(encoding="utf-8").splitlines()
    return int(times[b.made().index(b.ends()[0])])


def wait_for_prompt(b, run, log, count):
    b.until(lambda: run.poll() is not None or b.ends() or log.read_text(encoding="utf-8").count("Waiting for replies") == count)


def waiting(b, run):
    b.until(lambda: run.poll() is not None or b.ends() or "03" in b.built())
    b.look()
    log = b.tree / "app" / EFFORT / "autopilot/log.md"
    wait_for_prompt(b, run, log, 1)
    return log


def timing(b, finish, restart=False, chain=False):
    run = start(b, finish, restart, chain)
    if restart:
        code = run.wait(90)
        b.out = b.calls.with_name("run.txt").read_text(encoding="utf-8")
        yield f"interrupted at 1200 exit {code} builds {b.built()} end {steps(b)}", (
            code != 0 and b.built() == ["01", "02", "03"] and not b.ends())
        run = launch(b)
    log = waiting(b, run)
    builds = ["01", "02", "03"] + (["03"] if restart else [])
    if finish < 2100:
        yield f"03 finished at {finish}, end {steps(b)} builds {b.built()}", (
            run.poll() is None and not b.ends() and b.built() == builds)
        advance(b.calls, 2099)
    status = b.go("status", EFFORT)
    pending = pending_lines(b.out)
    if finish < 2100:
        yield f"asks 0,300 at 2099 status {status} builds {b.built()} end {steps(b)} pending {pending}", (
            status == 0 and run.poll() is None and not b.ends() and b.built() == builds
            and all(s in b.out for s in ("Page 01:", "Page 02:", "waits on 02"))
            and (not chain or "waits on 04" in b.out and "display name" in b.out))
        advance(b.calls, 2100)
    code = run.wait(120)
    report = (log.parent / "report.md").read_text(encoding="utf-8")
    first = first_end(b)
    waits = log.read_text(encoding="utf-8").count("Waiting for replies")
    yield f"asks 0,300 finish {finish} waits {waits} first end {first} exit {code} builds {b.built()} end {steps(b)} report {report.splitlines()[2]}", (
        code == 3 and steps(b) == suite.EFFORT_END and b.built() == builds
        and first == max(2100, finish) and waits == int(finish < 2100)
        and all(s in report for s in ("Needs you", "Page 01:", "Page 02:", "waits on 02")))
    status = b.go("status", EFFORT)
    left = pending_lines(b.out)
    yield f"after exit status {status} pending {left}", status == 0 and left == pending and len(left) == 3
    if restart:
        # A new process can see an earlier wall time after a clock correction.
        advance(b.calls, 1500)
        b.env["AUTOPILOT_FAST"] = "1"
        code = b.run(once=False)
        waits = log.read_text(encoding="utf-8").count("Waiting for replies")
        yield f"clock back to 1500 after exit, total waits {waits}, exit {code}", (
            code == 3 and waits == 1 and steps(b) == suite.EFFORT_END)


def dependency(b):
    run = start(b, 900)
    log = waiting(b, run)
    b.issue("05", blocked="the release of spec 0015")
    b.commit()
    advance(b.calls, 2100)
    wait_for_prompt(b, run, log, 2)
    status = b.go("status", EFFORT)
    yield f"new blocker at 2100 status {status} end {steps(b)}", (
        status == 0 and "the release of spec 0015" in b.out and not b.ends())
    advance(b.calls, 3900)
    code = run.wait(120)
    first = first_end(b)
    yield f"new dependency question at 2100, first end {first}, exit {code}", first == 3900 and code == 3


def recovery(b):
    run = start(b, 900)
    log = waiting(b, run)
    if b.ends() or run.poll() is not None:
        yield f"already ended at 900: {steps(b)}", False
        return
    first, second = [call["branch"] for call in b.sessions()[0][:2]]
    kept = b.git("rev-parse", second).strip()
    b.issue("05")
    b.commit()
    source = b.git("rev-parse", "main").strip()
    advance(b.calls, 1950)
    code = b.reply("01", "Line one. Recipe Fir.")
    wait_for_prompt(b, run, log, 2)
    yield f"source {source} at 900, reply 01 at 1950 exit {code}, builds {b.built()} end {steps(b)}", (
        code == 0 and "Stored." in b.out and b.built() == ["01", "02", "03", "01", "05"]
        and not b.ends() and b.sessions()[0][3]["branch"] == first)
    advance(b.calls, 2100)
    code = run.wait(120)
    before = b.git("rev-parse", b.branch).strip()
    reviewed = suite.reviewed(b.ends("review")[0])
    pages = sorted(f for f in b.files(b.branch) if f.endswith(".page"))
    yield f"at 2100 exit {code} reviewed/open {reviewed} merged {pages} retained {second} {kept}", (
        code == 3 and reviewed == [["01", "03", "05"], ["02", "04"]] and pages == ["app/01.page"]
        and b.git("rev-parse", second).strip() == kept and "app/02.page" in b.files(kept)
        and b.status("02", before) == b.status("04", before) == "ready-for-agent")
    advance(b.calls, 2400)
    words = "Line two. Recipe Cedar."
    code = b.reply("02", words)
    builds, verdicts = b.sessions()
    resumed = builds[5]
    tip = resumed["refs"][second]
    supplied = [c["prompt"].split("<user_words>\n")[1].split("\n</user_words>")[0]
                for c in builds if "<user_words>\n" in c["prompt"]]
    yield f"at 2400 exit {code} builds {b.built()} user words {supplied} resumed {resumed['branch']} {tip}", (
        code == 0 and b.built() == ["01", "02", "03", "01", "05", "02", "04"]
        and supplied == ["Line one. Recipe Fir.", words] and resumed["branch"] == second
        and resumed["sid"] == builds[1]["sid"] and "app/02.page" in b.files(tip)
        and all(b.git("merge-base", "--is-ancestor", rev, tip) == "" for rev in (kept, source, before)))
    review = b.ends("review")[1]
    start_at = suite.range_of(b, review)[0]
    checked = [c["refs"][second] for c in verdicts if words in c["prompt"]]
    yield f"Stand-in {checked} end {steps(b)} reviewed/open {suite.reviewed(review)} previous {before} from {start_at}", (
        steps(b) == [*suite.EFFORT_END, "review", "rundown"] and start_at == before
        and suite.reviewed(review) == [["02", "04"], []] and len(checked) == 1
        and b.status("02", checked[0]) == b.status("04", b.branch) == "resolved"
        and b.git("merge-base", "--is-ancestor", checked[0], b.branch) == "")


CASES = {"dependency": dependency, "recovery": recovery, "boundary": lambda b: timing(b, 2099), "short": lambda b: timing(b, 900, chain=True),
         "long": lambda b: timing(b, 2400), "restart": lambda b: timing(b, 1500, restart=True)}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.CASES = suite.RUN_CASES = CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    sys.exit(int(any(bad for bad, _ in results)))
