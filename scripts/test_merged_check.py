"""Post-merge repo checks. Usage: python scripts/test_merged_check.py [case ...]
Covers: skills/engineering/autopilot-builder/ skills/engineering/builder-spec/SKILL.md skills/engineering/builder/scripts/check_verify.py skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py skills/engineering/retro/sessions.py scripts/test_autopilot.py scripts/fake_claude.py
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import test_autopilot as suite


CHECK = """import os, subprocess, sys
from pathlib import Path

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

if "AUTOPILOT_CHECK" in os.environ or "AUTOPILOT_PROOF" in os.environ:
    sys.exit("Nested checks must start without the outer command or its evidence path.")
files = ",".join(p.read_text(encoding="utf-8").strip() for p in sorted(Path(".").glob("*.txt")))
branch = git("branch", "--show-current")
tree = git("rev-parse", "HEAD^{tree}")
code = 7 if files == "built,other" and os.getenv("SCENARIO") == "combined-failure" else 0
if code:
    print("incompatible pair")
with open(os.environ["TRACE"], "a", encoding="utf-8") as log:
    print(branch, tree, files, code, file=log)
print(files)
sys.exit(code)
"""


def setup(b):
    trace = b.calls.with_name("checks")
    trace.touch()
    b.env.update(TRACE=str(trace), AUTOPILOT_CHECK=json.dumps([sys.executable, "check.py"]))
    b.write(b.cwd / "check.py", CHECK)
    b.issue("01")
    b.commit()
    return trace


def dirty(b):
    trace = setup(b)
    b.hook("post-merge", "echo repaired > app/01-slug.txt")
    code = b.run()
    checks = trace.read_text(encoding="utf-8").splitlines()
    yield f"dirty hook exit {code}, committed built, checkout {b.dirty()}, checks {checks}", (
        code == 1 and b.git("show", b.branch + ":app/01-slug.txt").strip() == "built"
        and b.dirty() == [" M app/01-slug.txt"] and not checks and "repo check" in b.out)


def missing(b):
    trace = setup(b)
    code = b.run()
    tree = b.git("rev-parse", b.branch + "^{tree}").strip()
    checks = trace.read_text().splitlines()
    yield f"exit {code}, merged {tree}, no branch proof, {len(checks)} checks {checks}", (
        code == 0 and checks == [f"{b.branch} {tree} built 0"]
        and b.status("01", b.branch) == "resolved" and len(b.sessions()[1]) == 1)


def act(fake):
    if not fake.option("--append-system-prompt-file") or fake.option("--json-schema"):
        return
    if "## End of run" in fake.read(fake.option("--append-system-prompt-file")):
        if os.environ["SCENARIO"] == "combined-failure":
            if fake.once("unsupported"):
                fake.end("## Unfixed findings\n\n- Base failure 01: unknown\n")
            for log in Path(".scratch/orders/autopilot/checks").glob("*.log"):
                if log.name in fake.prompt and "incompatible pair" in fake.read(log):
                    first = next(json.loads(row) for row in fake.read(fake.calls).splitlines() if "Branch for fixes:" in json.loads(row)["prompt"])
                    fixes = re.search(r"Branch for fixes: `([^`]+)`", first["prompt"])[1]
                    fake.git("checkout", "-qb", fixes)
                    Path("01-slug.txt").write_text("repaired", encoding="utf-8")
                    break
        return
    if not fake.git("branch", "--show-current").endswith("/01-slug"):
        return
    ticket = Path(".scratch/orders/issues/01-slug.md")
    if os.environ["SCENARIO"] == "identical":
        if fake.once("draft"):
            Path("draft.txt").write_text("draft", encoding="utf-8")
            fake.end("Ready to publish?\nSTOPPED: needs the user")
        ticket.write_text(fake.read(ticket).replace("**Needs you:**", "**User answered:** yes\n**Needs you:**"), encoding="utf-8")
    if os.environ["SCENARIO"] == "stale" and not fake.once("old"):
        ticket.parent.parent.joinpath("evidence/new.log").write_text("all tests pass\n", encoding="utf-8")
        fake.finish(ticket, record='"all tests pass" (../evidence/new.log) [shown]')
    else:
        fake.finish(ticket)
    Path(os.environ["TRACE"] + ".ready").touch()
    runner = suite.SKILL / "scripts/repo_check.py"
    subprocess.run([sys.executable, str(runner)], check=True, stdout=subprocess.DEVNULL)
    fake.end("Done")


def identical(b):
    trace = setup(b)
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SCENARIO="identical")
    stopped = b.run()
    b.write(b.cwd / "latest.txt", "latest")
    b.commit()
    code = b.reply("01", "Keep the draft.")
    builds, reviews = b.sessions()
    own = builds[0]["branch"]
    merge = b.git("log", "--merges", "--first-parent", "--format=%H", "--grep=01-slug", b.branch).splitlines()[0]
    tree = b.git("rev-parse", merge + "^{tree}").strip()
    checks = trace.read_text().splitlines()
    yield f"stop {stopped}, reply {code}, merged {tree}, {len(checks)} checks {checks}", (
        stopped == 3 and code == 0 and checks == [f"{own} {tree} built,draft,latest 0"]
        and b.git("show", merge + ":app/latest.txt") == "latest"
        and b.status("01", merge) == "resolved")
    reviewed = reviews[0]["refs"][own]
    parent = b.git("rev-parse", merge + "^2").strip()
    yield f"builds {b.built()}, Stand-in reviewed {reviewed}, merge parent {parent}", (
        len(builds) == 2 and builds[0]["sid"] == builds[1]["sid"] and len(reviews) == 1 and reviewed == parent)


def combined(b, fail=False):
    trace = setup(b)
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SCENARIO="combined-failure" if fail else "combined")
    # The run branch advances after the Stand-in has reviewed the Issue branch.
    b.hook("post-checkout", """
case "$(git branch --show-current)" in
    */run)
        if test -f "$TRACE.ready" && ! test -f app/other.txt; then
            echo other > app/other.txt
            git add app/other.txt && git commit -qm "Other work"
            cd app && unset AUTOPILOT_CHECK AUTOPILOT_PROOF && python check.py
        fi ;;
esac""")
    code = b.run()
    own = b.sessions()[0][0]["branch"]
    tree = lambda rev: b.git("rev-parse", rev + "^{tree}").strip()
    merged = tree(b.branch)
    checks = trace.read_text().splitlines()
    yield f"parents {tree(own)} and {tree(b.branch + '^1')}, merged {merged}, {len(checks)} checks {checks}", (
        checks == [f"{own} {tree(own)} built 0", f"{b.branch} {tree(b.branch + '^1')} other 0",
                   f"{b.branch} {merged} built,other {7 if fail else 0}"]
        and b.status("01", b.branch) == "resolved" and b.git("show", b.branch + ":app/other.txt").strip() == "other")
    if not fail:
        yield f"merged exit {code}", code == 0
        return
    home = b.tree / "app/.scratch/orders/autopilot"
    report = (home / "report.md").read_text(encoding="utf-8")
    logs = [p for p in (home / "checks").glob("*.log") if "incompatible pair" in p.read_text(encoding="utf-8")]
    yield f"first exit {code}, persisted failure {[p.name for p in logs]}, report {merged in report}", (
        code != 0 and len(logs) == 1 and logs[0].name in report and merged in report and "exit 7" in report)
    code = b.run(once=False)
    reviews = b.ends("review")
    review = reviews[0]
    checks = trace.read_text().splitlines()
    fixed = tree(b.ends("retro")[0]["refs"][b.branch])  # before the retro commits its marker
    yield f"unsupported Base failure claim, {len(reviews)} review turns, checks after review {checks[3:]}", (
        len(reviews) == 2 and reviews[1]["sid"] == review["sid"] and checks[3].endswith("built,other 7"))
    yield f"review received failure {merged in review['prompt']}, exit {code}, repair {fixed}, last check {checks[-1]}", (
        len(logs) == 1 and logs[0].name in review["prompt"] and merged in review["prompt"]
        and code == 0 and fixed != merged and len(checks) == 5 and checks[-1] == f"{b.branch} {fixed} repaired,other 0"
        and b.git("show", b.branch + ":app/01-slug.txt").strip() == "repaired"
        and logs[0].name in b.out and "exit 7" in b.out and fixed in b.out)


def stale(b):
    trace = setup(b)
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SCENARIO="stale")
    log = "../evidence/01-slug.log"
    b.write(b.cwd / ".scratch/orders/evidence/01-slug.log", "all tests pass\n")
    b.issue("01", verify="- Run the tests.\n" + "\n".join(
        f'  - "{clause}": "all tests pass" ({log}) [shown]' for clause in ("Run the tests.", "It works.")))
    b.commit()
    code = b.run()
    builds, reviews = b.sessions()
    checks = trace.read_text().splitlines()
    own = builds[0]["branch"]
    rejected = b.git("rev-parse", own + "~1^{tree}").strip()
    merged = b.git("rev-parse", b.branch + "^{tree}").strip()
    stale_fault = len(builds) == 2 and "stale record" in builds[1]["prompt"]
    yield f"stale record returned {stale_fault}, {len(reviews)} Stand-in review, exit {code}, checks {checks}", (
        stale_fault and code == 0 and len(reviews) == 1
        and checks == [f"{own} {rejected} built 0", f"{own} {merged} built 0"])
    parent = b.git("rev-parse", b.branch + "^2").strip()
    yield f"reviewed {reviews[0]['refs'][own]}, merged parent {parent}, fresh evidence in {merged}", (
        rejected != merged and reviews[0]["refs"][own] == parent and b.status("01", b.branch) == "resolved"
        and "new.log" in b.git("show", b.branch + ":app/.scratch/orders/issues/01-slug.md"))


CASES = {"dirty": dirty, "identical": identical, "combined": combined, "missing": missing,
         "combined-failure": lambda b: combined(b, True), "stale-verify": stale}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.CASES = suite.RUN_CASES = CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    sys.exit(int(any(bad for bad, _ in results)))
