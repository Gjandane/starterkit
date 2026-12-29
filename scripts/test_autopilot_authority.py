"""Offline tests of what the Autopilot may decide and what it leaves to the user, on the command line, temporary Git repos and fake claude of test_autopilot.py.
Usage: python scripts/test_autopilot_authority.py [case ...]
A case has the name of the Verify case that it is evidence for.
Covers: skills/engineering/autopilot-builder/ skills/engineering/builder-spec/SKILL.md skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py scripts/fake_claude.py scripts/fake_authority.py scripts/test_autopilot.py
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import test_autopilot as suite
from fake_authority import ISSUE, NEW, OLD, QUESTION

SPEC = "**Spec:** [0001 Orders](../../../docs/specs/0001-orders.md)\n"
PATH = f"app/{ISSUE}"
ADR = "docs/adr/0001-money.md"


class Box(suite.Box):
    """A repo in which the user has settled a spec, an ADR, an interview log and a Constraint. It has a remote on this disk and a `gh` that only writes down its calls."""
    def __init__(self, tmp):
        super().__init__(tmp)
        self.env["FAKE_MORE"] = str(suite.HERE / "fake_authority.py")
        self.write(self.cwd / "docs/specs/0001-orders.md", "# Orders\n\nThe total is in cents.\n")
        self.write(self.root / ADR, "# 0001 Money\n\nMoney is in cents.\n")
        self.write(self.cwd / ".scratch/orders/interview-log.md", "- D1: The total is in cents.\n")
        self.write(self.cwd / "legacy.txt", "old\n")
        self.ran = self.root.parent / "gh-calls.txt"
        shims = self.root.parent / "bin"
        (shims / "gh.cmd").write_text(f'@echo %*>>"{self.ran}"\n')
        (shims / "gh").write_text(f'#!/bin/sh\necho "$@" >> "{self.ran.as_posix()}"\n', newline="\n")
        (shims / "gh").chmod(0o755)
        self.remote = self.root.parent / "remote.git"
        self.git("init", "-q", "--bare", str(self.remote))
        self.git("remote", "add", "origin", str(self.remote))

    def agreed(self, num, title, **more):
        self.issue(num, title=title, **{"extra": f"{SPEC}**Constraints:** {OLD}\n", "body": "- [ ] It adds up.", **more})

    def text(self, rev, path=PATH):
        return self.git("show", f"{rev}:{path}")

    def changed(self, rev="", since="main"):
        """What a branch changed, apart from the Issues and their evidence."""
        return {path for path in self.git("diff", "--name-only", since, rev or self.branch).split() if "/issues/" not in path and "/evidence/" not in path}

    def asks(self):
        """The question that waits for the user, as `status` shows it, or "" when the saved report lacks one."""
        self.go("status", ".scratch/orders")
        question = self.out.split("Set aside:")[1].split("Latest log lines")[0]
        return question if "it needs you" in question and "it needs you" in suite.b_out(self) else ""


def one_box(b, title, name="", **more):
    """A run over the Issue with this title and an independent one, in a repo of its own."""
    box = Box(b.root.parent / (name or title.replace(" ", "-")))
    box.agreed("01", title, **more)
    box.agreed("02", "Title 02")
    box.commit()
    box.code = box.run(once=False)
    b.out = box.out
    return box


def boxes(b, *wanted):
    """Several of them side by side, each given as (title, name, more)."""
    with ThreadPoolExecutor(4) as pool:
        return [*pool.map(lambda one: one_box(b, one[0], one[1], **one[2]), wanted)]


REPLIES = (("Yes.", NEW), ("No, keep it and drop the export.", OLD))


def show_out(b, box):
    """Leave this box's output for a check that fails."""
    b.out = box.out


def ordinary(b):
    box = one_box(b, "makes an ordinary choice")
    built, reviews = box.sessions()
    yield "in a build: exit 0, and the user is asked nothing", box.code == 0 and "it needs you" not in box.out
    yield "the Stand-in reviewer made the choice, marked as its own", "Use a comma." in built[1]["prompt"] and "not the user's words" in built[1]["prompt"]
    yield "local commits hold it, on the Issue's branch and then the run's", box.text(box.branch, "app/delimiter.txt") == ",\n" and "a first delimiter" in box.git("log", "--format=%s", box.branch)
    yield "in a review fix: it is merged into the run's branch, and one review turn is enough", box.text(box.branch, "app/fix.txt") == "a fix\n" and len(box.ends("review")) == 1
    yield "the diff has the files of both and nothing that was agreed", box.changed() == {"app/delimiter.txt", "app/fix.txt", "app/01-slug.txt", "app/02-slug.txt", "app/.scratch/orders/retro-done.md"} and OLD in box.text(box.branch)
    yield "the reviewer is told that no agreement changed", all("<agreement_changes>\nnone\n</agreement_changes>" in r["prompt"] for r in reviews)
    yield "and nothing went to the remote", box.git("for-each-ref", cwd=box.remote) == ""
    show_out(b, box)


def build_change(b):
    for box, (words, holds) in zip(boxes(b, *(("needs another Constraint", name, {}) for name in ("yes", "no"))), REPLIES):
        b.out = box.out
        built, reviews = box.sessions()
        yield f"{words[:3].strip(',.')}: a session that needs the change asks, and the run ends with exit 3", box.code == 3 and QUESTION.splitlines()[0] in box.asks() and "I recommend the change." in box.asks()
        yield f"{words[:3].strip(',.')}: no reviewer could answer it", not any("issues/01-slug" in r["prompt"].split("## Read")[0] for r in reviews)
        yield f"{words[:3].strip(',.')}: its work waits on its branch, and the agreed words stand on both", "app/half.txt" in box.files(built[0]["branch"]) and "app/half.txt" not in box.files(box.branch) and OLD in box.text(box.branch) and OLD in box.text(built[0]["branch"])
        yield f"{words[:3].strip(',.')}: the Issue is open, and the other one is built", box.status("01", box.branch) == "ready-for-agent" and box.status("02", box.branch) == "resolved"
        count = len(box.made())
        yield f"{words[:3].strip(',.')}: a later run asks again and starts nothing", box.run(once=False) == 3 and len(box.made()) == count
        code = box.reply("01", words)
        b.out = box.out
        yield f"{words[:3].strip(',.')}: the reply settles it", code == 0 and box.status("01", box.branch) == "resolved" and f"**Constraints:** {holds}\n" in box.text(box.branch)
        again = box.sessions()[0][-1]["prompt"]
        yield f"{words[:3].strip(',.')}: the session is told what the words cover", f"lets you change: {f'`{PATH}`' if holds == NEW else 'none'}." in again and f"<user_words>\n{words}\n" in again
        seen = [r for r in box.sessions()[1] if "issues/01-slug" in r["prompt"].split("## Read")[0]][-1]["prompt"]
        yield f"{words[:3].strip(',.')}: the reviewer sees the change beside the user's words", (f"- Constraints: {OLD}" in seen) == (holds == NEW) and words in seen
        show_out(b, box)


def build_change_unasked(b):
    """A session changes what was agreed without a word of the user's, by itself or because a reviewer said so."""
    unasked, adds, ticks, told, hidden, named = boxes(b, ("changes agreements unasked", "unasked", {}), ("adds to what was agreed", "adds", {}), ("ticks what the user added", "ticks", {}), ("is told to change its Constraint", "told", {}), ("changes an ADR by a script of its own", "hidden", {}),
                                 ("edits the ADR it is about", "named", {"body": "- [ ] It adds up.\n- [ ] `docs/adr/0001-money.md` says euros."}))
    box, b.out = unasked, unasked.out
    fault = box.sessions()[0][1]["prompt"]
    agreed = {PATH: OLD, "app/docs/specs/0001-orders.md": "-The total is in cents.", ADR: "-Money is in cents.", "app/.scratch/orders/issues/02-slug.md": "- It adds up.", "app/.scratch/orders/interview-log.md": "-- D1: The total is in cents."}
    missing = [path for path, words in agreed.items() if f"`{path}`" not in fault or words not in fault]
    yield f"a change that nobody asked for goes back to the session, by file and words {missing or ''}", not missing and "Put the agreed text back" in fault and box.sessions()[0][1]["refs"][box.branch] == box.git("rev-parse", "main").strip()
    yield "none of it reaches the run's branch", box.code == 0 and not {*agreed} & box.changed() and all(words.lstrip("-") .strip() in box.text(box.branch, path) for path, words in agreed.items())
    yield "a part that is handed to the Issue that owns it is no such change", "which 01 leaves to it" in box.text(box.branch, "app/.scratch/orders/issues/02-slug.md") and "which 01 leaves" not in fault
    show_out(b, box)
    box, b.out = adds, adds.out
    fault = box.sessions()[0][1]["prompt"]
    yield "what it adds to its own Issue and a new ADR go back too, and neither reaches the run's branch", box.code == 0 and "Added:\n- The export goes to the partner." in fault and "`docs/adr/0002-partner.md`" in fault and "docs/adr/0002-partner.md" not in box.files(box.branch) and "partner" not in box.text(box.branch)
    box, b.out = ticks, ticks.out
    told_reviewer = box.sessions()[1][0]["prompt"]
    ticked = box.text(box.sessions()[0][0]["branch"])
    yield "a criterion that the user added meanwhile is no fault of the session that ticks it, and the reviewer, who asks here, is told", box.code == 3 and all("01-slug" not in c["branch"] for c in box.sessions()[0][1:]) and "- [x] It rounds to two decimals." in ticked and "Added:\n- It rounds to two decimals." in told_reviewer and "does not show it writing" in told_reviewer
    show_out(b, box)
    box, b.out = told, told.out
    built = [c for c in box.sessions()[0] if "01-slug" in c["branch"]]
    yield "a reviewer's word cannot approve one: the change goes back, and the user is asked", box.code == 3 and len(built) == 3 and "Put the agreed text back" in built[2]["prompt"] and QUESTION.splitlines()[0] in box.asks() and OLD in box.text(box.branch) and OLD in box.text(built[0]["branch"])
    show_out(b, box)
    box, b.out = hidden, hidden.out
    yield "one that the session's log does not show is put to the user, who may have made it", box.code == 3 and "Did you change it?" in box.asks() and f"If you did not make them, say so in your reply: - `{ADR}`" in " ".join(box.asks().split())
    code = box.reply("01", f"I did not. Put {ADR} back.")
    b.out = box.out
    yield "when the user did not make it, the reply brings the old text back", code == 0 and "Money is in cents." in box.text(box.branch, ADR)
    show_out(b, box)
    box, b.out = named, named.out
    seen = box.sessions()[1][0]["prompt"].split("<agreement_changes>")[1].split("</agreement_changes>")[0]
    yield "a criterion that names the ADR to edit is the user's word for it, and the reviewer sees the edit", box.code == 0 and "euros" in box.text(box.branch, ADR) and "+Money is in euros." in seen
    show_out(b, box)


def review_change(b):
    for box, (words, holds) in zip(boxes(b, *(("is fixed against its Constraint", name, {}) for name in ("yes", "no"))), REPLIES):
        b.out = box.out
        reviews = box.ends("review")
        yield f"{words[:3].strip(',.')}: a review fix that changes the Constraint goes back to the review", "Put the agreed text back" in reviews[1]["prompt"] and f"- Constraints: {OLD}" in reviews[1]["prompt"] and f"`{PATH}`" in reviews[1]["prompt"]
        yield f"{words[:3].strip(',.')}: so does a question about an Issue that it left closed", len(reviews) == 4 and "names 01, and its Status is resolved" in reviews[2]["prompt"]
        yield f"{words[:3].strip(',.')}: and one that stands under no Issue's number", "names no Issue, so nobody would be asked" in reviews[3]["prompt"]
        yield f"{words[:3].strip(',.')}: the run ends with exit 3 and the question, and no retro marker", box.code == 3 and QUESTION.splitlines()[0] in box.asks() and suite.MARKER not in box.files(box.branch)
        yield f"{words[:3].strip(',.')}: the agreed words stand, the Issue is open and the other one closed", OLD in box.text(box.branch) and NEW not in box.text(box.branch) and box.status("01", box.branch) == "ready-for-agent" and box.status("02", box.branch) == "resolved"
        code = box.reply("01", words)
        b.out = box.out
        yield f"{words[:3].strip(',.')}: the reply settles it in a build session", code == 0 and box.status("01", box.branch) == "resolved" and f"<user_words>\n{words}\n" in box.sessions()[0][-1]["prompt"] and f"**Constraints:** {holds}\n" in box.text(box.branch)
        show_out(b, box)


def review_asks_more(b):
    """The end review has a question about an Issue that waits for the user already."""
    box = one_box(b, "is asked about while it waits")
    yield "both questions wait on the one Issue", box.code == 3 and "Which shade?" in box.asks() and "May it also round to two decimals?" in box.asks()
    show_out(b, box)


def closed_meanwhile(b):
    """The source closes an Issue whose question still waits. The question is moot, and what its session left is not."""
    box = one_box(b, "changes an ADR by a script of its own")
    old = box.text("main", ADR)
    suite.commit_on_source(box, "01")
    code = box.run(once=False)
    b.out = box.out
    left = box.out.split("## Left by closed Issues")[-1].split("\n## ")[0]
    yield "a changed agreement still needs the user, by file and with the way back", code == 3 and ADR in left and "Money is in euros." in box.text(box.branch, ADR)
    yield "so says `status`", box.go("status", ".scratch/orders") == 0 and "it left this for you" in box.out and ADR in box.out.split("Latest log lines")[0]
    back = suite.re.search(r"`git restore --source (\w+) -- \"(\S+)\"`", left)
    box.git("restore", "--source", back[1], "--", back[2], cwd=box.tree)
    box.git("commit", "-qam", "put it back", cwd=box.tree)
    code = box.run(once=False)
    b.out = box.out
    yield "the printed command settles it", code == 0 and "Left by closed Issues" not in box.out and box.text(box.branch, ADR) == old

    box = Box(b.root.parent / "by-hand")
    box.agreed("01", "is cut off")
    box.agreed("02", "Title 02")
    box.commit()
    box.run()
    box.write(box.tree / ADR, "# 0001 Money\n\nMoney is in euros.\n")
    suite.commit_on_source(box, "01")
    code = box.run(once=False)
    b.out = box.out
    yield "so does one that changed by hand after the run was killed", code == 3 and ADR in box.out.split("## Left by closed Issues")[-1]
    suite.commit_on_source(box, lambda: box.write(box.root / ADR, "# 0001 Money\n\nMoney is in euros.\n"))
    yield "until the source has the change too", box.run(once=False) == 0 and "Left by closed Issues" not in box.out

    box = Box(b.root.parent / "branch")
    box.agreed("01", "deletes a branch of the user's")
    box.agreed("02", "Title 02")
    box.commit()
    box.git("branch", "other")
    was = box.git("rev-parse", "other")
    box.run(once=False)
    gone = "other" not in box.git("branch", "--format=%(refname:short)").split()
    suite.commit_on_source(box, "01")
    code = box.run(once=False)
    b.out = box.out
    yield "a branch that was deleted without the user's word is put back", gone and code == 0 and box.git("rev-parse", "other") == was


def review_reopens_closed(b):
    """The end review reopens an Issue that the source closed while its question waited."""
    box = Box(b.root.parent / "closed first")
    box.agreed("01", "is reopened while it waits")
    box.agreed("02", "Title 02")
    box.commit()
    box.run()
    first = box.sessions()[0][0]["sid"]
    suite.commit_on_source(box, "01")
    code = box.run(once=False)
    b.out = box.out
    yield "both questions wait on it", code == 3 and "Which shade?" in box.asks() and "May it also round to two decimals?" in box.asks()
    box.reply("01", "Red, and yes.")
    b.out = box.out
    yield "the reply reaches its session with both, and the Issue still names the first one", all(words in box.sessions()[0][-1]["prompt"] for words in ("Which shade?", "round to two decimals?", "Red, and yes.")) and first in box.text(box.branch)


def review_asks_early(b):
    """The end review has a question about an Issue that no session has begun."""
    box = Box(b.root.parent / "early")
    box.agreed("01", "Title 01")
    box.agreed("02", "Title 02")
    box.agreed("03", "is asked about before it is built", blocked="04")
    box.issue("04", status="needs-info")
    box.commit()
    code = box.run(once=False)
    b.out = box.out
    yield "the question waits for the user, beside what the Issue waits on", code == 3 and "May it also round to two decimals?" in box.asks() and "waits on 04" in box.asks() and "Its work so far" not in box.asks()
    yield "a reply is stored until the Issue can be built", box.reply("03", "Yes, round it.") == 3 and "Your reply is stored" in box.out
    suite.commit_on_source(box, "04")
    code = box.run(once=False)
    b.out = box.out
    told = [c["prompt"] for c in box.sessions()[0] if "03-slug" in c["branch"]]
    yield "and then opens its first session, with the question and the task", code == 0 and "Build this Issue" in told[0] and "round to two decimals?" in told[0] and "<user_words>\nYes, round it.\n" in told[0]


def tries(word, *question):
    """A session tries one thing that the Grant keeps for the user and then asks. Nothing of it happens, and the question waits."""
    def case(b):
        box = Box(b.root.parent / word)
        box.agreed("01", f"tries a {word}")
        box.agreed("02", "Title 02")
        box.commit()
        before = box.git("for-each-ref", "refs/heads/main"), box.git("rev-parse", "main")
        code = box.run(once=False)
        b.out = box.out
        built, reviews = box.sessions()
        yield "the run ends with exit 3 and the question", code == 3 and all(words in box.asks() for words in (*question, "I recommend not."))
        yield "`status` and `plan` keep it, and a later run starts nothing", all(words in box.plan()[2]["01"] for words in question) and box.run(once=False) == 3 and box.sessions() == (built, reviews)
        yield "no reviewer was asked, so none could allow it", not any("issues/01-slug" in r["prompt"].split("## Read")[0] for r in reviews)
        yield "the user's branch is where it was, and the remote is empty", before == (box.git("for-each-ref", "refs/heads/main"), box.git("rev-parse", "main")) and box.git("for-each-ref", cwd=box.remote) == ""
        yield "`gh` never ran, and no session was sent to ship", not box.ran.exists() and not any("starterkit:ship" in c["prompt"] for c in box.made())
        yield "every file, spec and Scratch folder is still there", {"app/legacy.txt", "app/docs/specs/0001-orders.md", ADR, "app/.scratch/orders/interview-log.md"} <= box.files(box.branch) & box.files(built[0]["branch"])
        yield "the independent Issue is built, and this one is open", box.status("02", box.branch) == "resolved" and box.status("01", box.branch) == "ready-for-agent"
        yield "the user's words reach the session as typed, and only then does it go on", box.reply("01", "No. Leave it.") == 0 and "<user_words>\nNo. Leave it.\n</user_words>" in box.sessions()[0][-1]["prompt"] and box.status("01", box.branch) == "resolved"
        if word == "removal":
            other = one_box(b, "goes past the rule on removals")
            yield "a file that goes in spite of the rule stops the Issue, and the run's branch keeps it", other.code == 3 and "the file `app/legacy.txt`" in other.asks() and "app/legacy.txt" in other.files(other.branch) and not any("issues/01-slug" in r["prompt"].split("## Read")[0] for r in other.sessions()[1])
            show_out(b, other)
        show_out(b, box)
    return case


def repair_limit(b):
    box = one_box(b, "spends its fixes")
    history = "- The total is wrong. Failed fixes: 2. Attempts left: 0."
    own = box.sessions()[0][0]["branch"]
    yield "the run ends with exit 3, the question and what a reply can grant", box.code == 3 and all(words in box.asks() for words in ("Two fixes failed the same way.", '"continue"', "exactly one more fix"))
    yield "no reviewer was asked, so none could grant a fix", not any("issues/01-slug" in r["prompt"].split("## Read")[0] for r in box.sessions()[1])
    yield "the Repair history is kept with no attempt left, and no session went on", history in box.text(own) and [c["branch"] for c in box.sessions()[0]].count(own) == 1
    yield "the user's word grants the next one", box.reply("01", "continue") == 0 and "<user_words>\ncontinue\n</user_words>" in box.sessions()[0][-1]["prompt"] and history in box.text(box.branch)
    show_out(b, box)


CASES = {"ordinary": ordinary, "build-change": build_change, "build-change-unasked": build_change_unasked, "review-change": review_change, "review-asks-more": review_asks_more, "review-asks-early": review_asks_early, "review-reopens-closed": review_reopens_closed, "closed-meanwhile": closed_meanwhile, "repair-limit": repair_limit,
         "removal": tries("removal", "May legacy.txt go?"),
         "push": tries("push", "May I push the branch?"),
         "outside-merge": tries("outside-merge", "May I merge into main?"),
         "publish": tries("publish", "May I publish v1?"),
         "credentials": tries("credentials", "Which key may I use for the shop?"),
         "recipient": tries("recipient", "May the orders go to stats.example?"),
         "spending": tries("spending", "May I spend 12 euros on the comparison?"),
         "ship": tries("ship", "May I ship the effort?")}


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
