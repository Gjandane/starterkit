"""Shared spending in temporary Git worktrees. Usage: python scripts/test_spending.py [case ...]
Covers: skills/engineering/BUILD-ANSWERS.md skills/engineering/autopilot-builder/ skills/engineering/builder-spec/SKILL.md skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py scripts/test_needs.py scripts/test_autopilot.py scripts/fake_claude.py
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
from pathlib import Path
import subprocess
import sys

import test_autopilot as suite
from test_needs import Box

EFFORT = ".scratch/orders"
CAP = "\n\n- **Approval with a cap**, before launch: carrier checks in credits, including retries."
SCOPE = dict(unit="credits", scope="all carrier checks and retries")
CLI = str(suite.SKILL / "scripts/autopilot.py")


def approval(amount, *nums):
    return dict(requests=[n + "-slug:1" for n in nums], words=f"I approve {amount} credits total for all carrier checks and retries.",
                complete=True, cap=dict(SCOPE, amount=amount))


def save(b, row):
    return b.go("answer", EFFORT, "-", words=json.dumps([row]).encode())


def spend(ticket, action, attended=False, **data):
    args = [sys.executable, CLI, "spend", str(ticket), action]
    if attended:
        args.append("--attended")
    done = subprocess.run(args, input=json.dumps({**SCOPE, **data}), capture_output=True, encoding="utf-8", timeout=20)
    if done.returncode not in (0, 3):
        raise ValueError(done.stderr)
    return done.returncode, json.loads(done.stdout)


def race(b):
    for n in ("01", "02"):
        b.issue(n, needs=CAP)
    b.commit()
    first, second = b.path("01"), b.path("02")
    process = b.open(("attended", str(first), str(second), "--save"), stdout=subprocess.PIPE)
    process.communicate(json.dumps([approval(10, "01", "02")]).encode(), timeout=20)
    yield "attended private approval", process.returncode == 0
    b.commit()
    other = b.root.parent / "other"
    b.git("worktree", "add", "-q", "--detach", str(other))
    tickets = [first, other / second.relative_to(b.root)]

    def reserve(i, maximum=6):
        return spend(tickets[i], "reserve", True, operation=f"check-{i}", maximum=maximum)

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(reserve, [0, 1]))
    codes = [code for code, _ in results]
    yield f"two sixes under ten: {results}", sorted(codes) == [0, 3] and all(r["remaining"] == "4" for _, r in results)
    winner, loser = codes.index(0), codes.index(3)
    yield "restart and replay both hold", reserve(loser)[0] == reserve(winner)[0] == 3

    def settle(i, charge):
        return spend(tickets[i], "settle", True, operation=f"check-{winner}", charge=charge)

    yield "another Issue cannot settle, nor can a charge exceed the bound", settle(loser, 0)[0] == settle(winner, 7)[0] == 3
    yield "five charged once", settle(winner, 5)[0] == settle(winner, 5)[0] == 0 and settle(winner, 0)[0] == 3
    yield "six still waits", reserve(loser)[0] == 3
    yield "five fits", reserve(loser, 5)[0] == 0
    code, balance = spend(first, "balance", True)
    yield f"both Issues share {balance}", code == 0 and balance["remaining"] == "0" and balance["charged"] == balance["reserved"] == "5"


def bounds(b):
    b.issue("01", needs=CAP)
    b.commit()
    ticket = b.path("01")

    def reserve(maximum, **other):
        return spend(ticket, "reserve", operation=str(maximum), maximum=maximum, **other)

    row = approval(0.3, "01")
    yield "no approval", reserve(1)[0] == 3
    yield "go does not supply approval", save(b, dict(row, words="Go!")) == 1
    yield "missing scope refused", save(b, dict(row, cap=dict(amount=2, unit="credits"))) == 1
    yield "explicit approval", save(b, row) == 0
    yield "wrong scope or unit", reserve(0.1, scope="Other")[0] == reserve(0.1, unit="tokens")[0] == 3
    yield "unknown, negative, non-finite and boolean bounds hold", all(reserve(x)[0] == 3 for x in (None, -1, float("inf"), True))
    yield "exact decimal usage", reserve(0.1)[0] == 0 and reserve(0.2)[1]["remaining"] == "0.0"
    yield "replacing an answer never resets the balance", save(b, row) == 0 and reserve(0.01)[0] == 3
    yield "a larger number on the operation cannot increase the ceiling", reserve(0.01, amount=99)[0] == 3
    yield "only an explicit user increase replaces that ceiling", save(b, approval(0.4, "01")) == 0 and reserve(0.09)[1]["remaining"] == "0.01"
    yield "different builder has no access", spend(ticket, "reserve", True, operation="other", maximum=0.01)[0] == 3
    b.issue("01", needs=CAP.replace("carrier", "supplier"))
    yield "changed request invalidates the old approval", reserve(0.001)[0] == 3
    b.issue("01", needs=CAP)
    raw = json.dumps([approval(1, "01")]).replace('"amount": 1', '"amount": 0.99999999999999999')
    yield "refuse ceilings that would round up in the private record", b.go("answer", EFFORT, "-", words=raw.encode()) == 1


def act(fake):
    """The fake implementer reads the approval it received and pays a local service only on success."""
    if not fake.prompt.startswith(("Build this Issue:", "The user replied to the question that set this Issue aside.")):
        return
    ticket = Path(re.search(r"`([^`]+/issues/\d+-slug.md)`", fake.prompt)[1])
    num = ticket.name[:2]
    records = re.findall(r"^- Private answer: `([^`]+)`", fake.prompt, re.M)
    cap = json.loads(fake.read(records[-1]))["cap"] if records else None
    maximum = 5 if num == "01" else json.loads(os.environ["SECOND"])
    with fake.calls.with_name("service.log").open("a", encoding="utf-8") as log:
        print("request", num, maximum, "approval", cap, file=log)
        if not cap:
            fake.end("Missing private approval.\nSTOPPED: needs the user")
        code, result = spend(ticket, "reserve", operation=num, maximum=maximum)
        print(result, file=log)
        if code:
            fake.end(result["hold"] + "\nSTOPPED: needs the user")
        print("start", num, maximum, file=log)
        print("charge", num, maximum, file=log)
        code, receipt = spend(ticket, "settle", operation=num, charge=maximum)
        if code:
            fake.end(str(receipt) + "\nSTOPPED: needs the user")


def dependent(b, case):
    b.env.update(FAKE_MORE=str(Path(__file__).resolve()), SECOND="null" if case == "unbounded" else "2")
    b.issue("01", needs=CAP)
    b.issue("02", blocked="01", needs=CAP)
    b.commit()
    service = b.calls.with_name("service.log")

    def events():
        return service.read_text(encoding="utf-8") if service.exists() else ""

    def totals():
        return spend(b.path("02"), "balance")[1]

    if case == "go-only":
        row = dict(approval(5, "01", "02"), words="go")
        yield "go alone rejected as approval", save(b, row) == 1
        code = b.run(once=False)
        yield f"go exit={code} builds={b.built()} events={events()!r} balance={totals()} plan={b.out}", (
            code == 3 and "carrier checks" in b.out and not b.built() and not events() and "hold" in totals())
        return
    ceiling = 10 if case == "unbounded" else 5
    yield f"one approval for 01 and dependent 02, ceiling {ceiling}", save(b, approval(ceiling, "01", "02")) == 0
    yield "01 runs first", b.run() == 0 and b.built() == ["01"]
    code = b.run(once=False)
    question = "finite nonnegative maximum" if case == "unbounded" else "raise the scoped ceiling"
    balance = totals()
    yield f"exit={code} builds={b.built()} balance={balance}\n{events()}request in report: {question in b.out}", (
        code == 3 and question in b.out and b.built() == ["01", "02"] and events().count("start ") == 1
        and "charge 01 5" in events() and balance["charged"] == "5" and balance["remaining"] == str(ceiling - 5) and balance["reserved"] == "0")
    if case == "raised":
        row = approval(7, "02")
        yield "explicit scoped increase", save(b, row) == 0
        code = b.reply("02", row["words"])
        balance = totals()
        yield f"{row['words']} exit={code} balance={balance}\n{events()}", (
            code == 0 and "'amount': 7" in events() and events().count("start ") == 2 and "charge 02 2" in events()
            and balance["charged"] == "7" and balance["remaining"] == balance["reserved"] == "0")


def combined(b):
    other = "\n\n- **Input**, before launch: shipper name."
    b.issue("01", needs=other + CAP)
    b.issue("02", needs=CAP)
    b.commit()
    ticket = b.path("01")
    caps = ["01-slug:2", "02-slug:1"]
    initial = approval(5)
    initial.update(requests=["01-slug:1", *caps], words="Marigold. " + initial["words"])
    yield "mixed answer accepted", save(b, initial) == 0
    yield "use initial ceiling", spend(ticket, "reserve", maximum=5, operation="first")[0] == 0
    yield "raise only the cap requests", save(b, dict(approval(7), requests=caps)) == 0
    amounts = [spend(b.path(n), "balance")[1]["remaining"] for n in ("01", "02")]
    yield f"both see the increase {amounts}", amounts == ["2", "2"]
    b.issue("01", needs=other)
    yield "the surviving Input cannot authorize a call", spend(ticket, "reserve", maximum=0, operation="another")[0] == 3
    yield "another builder cannot release it", spend(ticket, "settle", True, operation="first", charge=0)[0] == 3
    yield "a receipt remains valid after the request changes", spend(ticket, "settle", operation="first", charge=4)[0] == 0
    yield "02 can use the difference", spend(b.path("02"), "reserve", operation="second", maximum=3)[0] == 0


CASES = {"race": race, "bounds": bounds, "combined": combined}
CASES.update({case: (lambda b, name=case: dependent(b, name))
              for case in ("go-only", "unbounded", "exhausted", "raised")})

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    suite.Box, suite.CASES, suite.RUN_CASES = Box, CASES, CASES
    with ThreadPoolExecutor(suite.PLACES) as pool:
        results = list(pool.map(suite.one, sys.argv[1:] or CASES))
    print("\n".join(text for _, text in results))
    sys.exit(int(any(bad for bad, _ in results)))
