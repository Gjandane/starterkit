"""Offline tests of a source conflict that holds a run before it picks an Issue, on the command line, temporary Git repos and fake claude of test_autopilot.py.
Usage: python scripts/test_autopilot_conflicts.py [case ...]
A case has the name of the Verify case that it is evidence for, where there is one.
Covers: skills/engineering/autopilot-builder/ skills/engineering/builder/scripts/needs.py skills/engineering/triage/short_review.py scripts/fake_claude.py scripts/test_autopilot.py
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import test_autopilot as suite

COLOUR = "app/colour.txt"
QUESTION = "Should the button be red or blue? I recommend blue."
TREE = "app/.scratch/orders/issues"


def says(b, **by_path):
    """What the fake session says of each conflict in a file whose path holds the key. Below `reply` stands what it says once it has the user's words."""
    b.write(b.calls.with_name("conflicts.json"), json.dumps(by_path))


def asked(b):
    return [c for c in b.made() if suite.kind(c) == "conflicts"]


def change(b, side, **files):
    """Commit these files on one side: the `run`'s branch in its worktree, or the `source`."""
    cwd = b.tree if side == "run" else b.root
    for name, text in files.items():
        b.write(cwd / f"app/{name}.txt", text)
    b.git("add", "-A", cwd=cwd)
    b.git("commit", "-qm", f"{side}: {', '.join(files)}", cwd=cwd)


def box(b, name="box", run="red\n", source="blue\n", before="grey\n", late=False, **more):
    """With `late`, the run began with an Issue that the user had not committed. A run that has built nothing, whose branch and source both changed colour.txt. 01 is ready since, and 02 waits on an open Issue."""
    x = suite.Box(b.root.parent / name)
    x.issue("01", status="needs-info")
    x.issue("02", blocked="03")
    x.issue("03", status="needs-info")
    x.write(x.cwd / "colour.txt", before)
    x.write(x.cwd / "size.txt", "one\n" + "same\n" * 9)  # long enough for Git to know it again under another name
    x.commit()
    if late:
        x.issue("09", status="needs-info")
    x.run(once=False)
    x.branch = x.git("for-each-ref", "--format=%(refname:short)", "refs/heads/autopilot/*/run").strip()
    x.issue("01", **more)
    change(x, "run", colour=run)
    change(x, "source", colour=source)
    x.before = suite.tip(x)
    return x


def request(b):
    """The ID of the request that `status` shows, or ""."""
    assert b.go("status", ".scratch/orders") == 0
    return (re.findall(r"^Request `([0-9a-f]+)`", suite.before_log(b), re.M) or [""])[0]


def held(b):
    """Whether nothing was merged or started."""
    return suite.tip(b) == b.before and not b.built() and not b.dirty() and not b.ends("review", "retro")


def show(b, x):
    b.out = x.out


def ambiguous(b):
    x = box(b)
    says(x, colour={"question": QUESTION})
    code = x.run(once=False)
    show(b, x)
    opening = x.out.split("# Autopilot report")[-1].split("## Built")[0]
    yield "exit 3 before the first selection, with nothing merged, left behind or built", code == 3 and held(x)
    yield "the chat gets the file, both changes and the decision needed", all(word in opening for word in (COLOUR, "red", "blue", "grey", QUESTION))
    one = request(x)
    show(b, x)
    yield "`status` shows the request's ID, which the report has too, with the same question", one and f"`{one}`" in opening and QUESTION in suite.before_log(x) and "paused" in suite.before_log(x)
    yield "and how to answer it", f"reply .scratch/orders run {one} -" in opening
    yield "one session judged it, that can only read, in a clean worktree", len(asked(x)) == 1 and suite.option(asked(x)[0], "--tools") == "Read,Grep,Glob" and all(word in asked(x)[0]["prompt"] for word in (COLOUR, "red", "blue", "grey"))
    yield "the log stays short", not any(QUESTION in line for line in (x.tree / "app/.scratch/orders/autopilot/log.md").read_text(encoding="utf-8").splitlines())


BOTH = {"settled": True, "take": "text", "text": "red\nblue\n", "proof": "Each side added a colour of its own, and the list holds both."}


def text_at(b, name, rev=""):
    return b.git("show", f"{rev or b.branch}:app/{name}")


def proven(b):
    x = box(b, run="red\n", source="blue\n", before="")
    change(x, "source", size="two\n")
    says(x, colour=BOTH)
    code = x.run(once=False)
    show(b, x)
    merge = x.git("log", "--merges", "--first-parent", "--reverse", "--format=%H", f"{x.before}..{x.branch}").split()[0]
    yield "the run goes on to build, with no request", code == 3 and x.built() == ["01"] and not request(x)
    show(b, x)
    yield "one merge joins the run's branch and the source", x.git("rev-list", "--parents", "-n1", merge).split()[1:] == [x.before, x.git("rev-parse", "main").strip()]
    yield "both sides' lines are in it, and what did not conflict came along", text_at(x, "colour.txt", merge) == "red\nblue\n" and text_at(x, "size.txt", merge) == "two\n"
    yield "it was there before the first Issue started", x.sessions()[0][0]["refs"][x.branch] == merge
    yield "the proof stands in the merge's message, the report and `status`", all(BOTH["proof"] in where and COLOUR in where for where in (x.git("log", "-1", "--format=%B", merge), suite.b_out(x), suite.before_log(x)))
    yield "one session was asked, once", len(asked(x)) == 1 and not x.dirty()


def false_proof(b):
    """What a session calls settled counts only when both sides are in it, whatever it says."""
    wrong = {"one side lost": {**BOTH, "text": "red\n"}, "takes a side": {**BOTH, "take": "source", "text": ""}, "adds its own": {**BOTH, "text": "red\nblue\ngreen\n"}, "scrambled": {**BOTH, "text": "blred\nue\n"},
             "no proof": {**BOTH, "proof": " "}, "claims the user's word": {**BOTH, "text": "blue\n", "words": "blue"}}
    value = "two values for what both replaced"
    sides = {value: ("colour = grey\n", "colour = red\n", "colour = blue\n"), "two endings of one word": ("v = 1\n", "v = 1.5\n", "v = 1.7\n"), "a line in what the other side took out": ("def f():\n    a\n    b\n", "", "def f():\n    a\n    new\n    b\n")}
    wrong = {**wrong, value: {**BOTH, "text": "colour = red blue\n"}, "two endings of one word": {**BOTH, "text": "v = 1.5.7\n"}, "a line in what the other side took out": {**BOTH, "text": "    new\n"}}

    def tried(name, one):
        x = box(b, name.replace(" ", "-").replace("'", ""), **dict(zip(("before", "run", "source"), sides.get(name, ("", "red\n", "blue\n")))))
        says(x, colour=one)
        return name, x, x.run(once=False) == 3 and held(x) and request(x)
    with ThreadPoolExecutor(4) as pool:
        for name, x, ok in pool.map(lambda pair: tried(*pair), wrong.items()):
            show(b, x)
            yield f"{name}: nothing is merged or built, and the user is asked", ok


def same_line(b):
    x = box(b, run="colour, size\nold\n", source="size, shape\n", before="size\nold\n")
    says(x, colour={**BOTH, "text": "colour, size, shape\n"})
    code = x.run(once=False)
    show(b, x)
    yield "two additions to one line, and a line that one side took out", x.built() == ["01"] and suite.contains(x, "main", x.branch) and text_at(x, "colour.txt") == "colour, size, shape\n"


def windows_lines(b):
    x = box(b, before="")
    for side, cwd in (("run", x.tree), ("source", x.root)):
        (cwd / "app/colour.txt").write_bytes(b"top\r\n" + {"run": b"red\r\n", "source": b"blue\r\n"}[side])
        x.git("commit", "-qam", "line ends", cwd=cwd)
    says(x, colour=BOTH)
    x.run(once=False)
    show(b, x)
    done = suite.subprocess.run(["git", "-C", str(x.root), "show", f"{x.branch}:app/colour.txt"], capture_output=True).stdout
    yield "the merged file keeps the line ends that both sides have", done == b"top\r\nred\r\nblue\r\n" and x.built() == ["01"]


BLUE = {"settled": True, "take": "source", "proof": "The user chose the source's colour.", "words": "Make it blue."}
WORDS = "Make it blue.\n"


def answer(b, ident, words=WORDS):
    return b.go("reply", ".scratch/orders", "run", ident, "-", words=words.encode("utf-8"))


def pending(b, name="box", **more):
    """A run that waits for the user's word on the colour, and the request's ID. The session settles it by the words "Make it blue."."""
    x = box(b, name, **more)
    says(x, colour={"question": QUESTION}, reply={"colour": BLUE})
    x.code = x.run(once=False)
    return x, request(x)


def stands(x, ident):
    """Whether the request is still the one that waits, with nothing chosen, and no session asked again."""
    return request(x) == ident and held(x) and len(asked(x)) == 1


def stored(x):
    return [*(x.tree / "app/.scratch/orders/autopilot/replies").glob("*")]


def numbered(b):
    x = box(b, title="needs the user")
    x.git("reset", "-q", "--hard", "HEAD~1", cwd=x.tree)  # no conflict yet
    x.run()
    says(x, colour={"question": QUESTION}, reply={"colour": BLUE})
    change(x, "run", colour="red\n")
    change(x, "source", colour="azure\n")
    x.before, built = suite.tip(x), x.built()
    code = x.run(once=False)
    show(b, x)
    ident = request(x)
    still = lambda: request(x) == ident and suite.tip(x) == x.before and x.built() == built and not x.dirty() and len(asked(x)) == 1
    yield "the conflict pauses the run while an Issue waits too", code == 3 and ident and still()
    code = x.reply("01", WORDS)
    show(b, x)
    yield "a reply to that Issue, with words that would settle the conflict, leaves the request and starts nothing", code == 3 and still()
    yield "the reply is kept for its Issue", len(stored(x)) == 1
    code = x.reply("02", WORDS)
    show(b, x)
    yield "one to an Issue that asks nothing is refused, and names the request that waits", code == 1 and ident in x.out and still()
    code = answer(x, ident)
    show(b, x)
    yield "once the request is answered, the numbered reply resumes its Issue", x.built() == [*built, "01"] and "<user_words>\nMake it blue.\n\n</user_words>" in x.sessions()[0][-1]["prompt"] and text_at(x, "colour.txt") == "azure\n"


def stale(b):
    x, ident = pending(b)
    for name, one in (("an ID that was never given", "0" * 8), ("an Issue's number as ID", "01"), ("part of the ID", ident[:4]), ("a path", f"../{ident}"), ("a pattern", "*")):
        code = answer(x, one)
        show(b, x)
        yield f"{name} is refused, with the one that waits", code == 1 and ident in x.out and not stored(x) and stands(x, ident)
    code = answer(x, ident, " \n")
    show(b, x)
    yield "so is an empty answer", code == 1 and not stored(x) and stands(x, ident)
    change(x, "source", colour="green\n")
    x.run(once=False)
    new = request(x)
    code = answer(x, ident)
    show(b, x)
    yield "once the source changed the conflict, it has another ID, and the old one is refused", new not in ("", ident) and code == 1 and new in x.out and not stored(x) and held(x) and request(x) == new


def resume(b):
    x, ident = pending(b)
    code = x.go("resume", ".scratch/orders")
    show(b, x)
    yield "`resume` changes nothing and names the request that waits", code == 1 and ident in x.out and stands(x, ident)
    for command in (["run", ".scratch/orders"], ["run", ".scratch/orders", "--once"]):
        code = x.go(*command)
        show(b, x)
        yield f"`{' '.join(command)}` without an answer pauses on the same request, and asks no session again", code == 3 and stands(x, ident) and f"`{ident}`" in x.out
    change(x, "source", size="two\n")
    code = x.run(once=False)
    show(b, x)
    yield "a commit on the source that leaves the conflict alone keeps the request", code == 3 and stands(x, ident)


def matched(b):
    x, ident = pending(b)
    suite.commit_on_source(x, "03", lambda: x.issue("04", blocked="05"), lambda: x.issue("05", status="needs-info"))  # frees 02, and brings one that waits
    code = answer(x, ident)
    show(b, x)
    yield "the decision is on the run's branch, in a merge", text_at(x, "colour.txt") == "blue\n" and suite.contains(x, x.before, x.branch)
    yield "with the latest of the source, committed after the request", suite.contains(x, "main", x.branch) and x.status("03", x.branch) == "resolved"
    yield "the run goes on by itself with what is free now, and leaves what is not", code == 3 and x.built() == ["01", "02"] and "04 Title 04" in x.out.split("## Set aside")[-1]
    first = x.sessions()[0][0]["refs"][x.branch]
    yield "the merge came before the first Issue", text_at(x, "colour.txt", first) == "blue\n" and x.status("03", first) == "resolved"
    prompt = asked(x)[-1]["prompt"]
    yield "the session got the user's words as typed, below the question", "<user_words>\nMake it blue.\n\n</user_words>" in prompt and QUESTION in prompt.split("<user_words>\nMake")[0]
    yield "nothing waits any more, and the report says how it was settled", not request(x) and "paused" not in suite.before_log(x) and BLUE["proof"] in suite.b_out(x)
    show(b, x)
    log = x.git("log", "--format=%B", x.branch)
    yield "the user's words stay out of Git", "Make it blue." not in log and ident in log


def unresolved(b):
    x, ident = pending(b)
    says(x, colour={"question": QUESTION}, reply={"colour": {"question": "Which blue, dark or light?"}})
    code = answer(x, ident, "Not red.\n")
    show(b, x)
    new = request(x)
    yield "an answer that leaves it open keeps the selection paused", code == 3 and held(x) and "Which blue, dark or light?" in suite.before_log(x)
    yield "what is still to decide is a request of its own, and the old one is used up", new not in ("", ident) and answer(x, ident) == 1 and held(x)
    for name, one in {"words that the user never gave": {**BLUE, "words": "Take the source."}, "no words": {**BLUE, "words": ""}, "a letter of theirs": {**BLUE, "words": "m"}}.items():
        says(x, reply={"colour": one})
        was = request(x)
        code = answer(x, was, "Hm.\n")
        show(b, x)
        yield f"a session that settles it on {name} settles nothing", code == 3 and held(x) and request(x) not in ("", was)
    says(x, reply={"colour": BLUE})
    code = answer(x, request(x))
    show(b, x)
    yield "a clear answer settles it, and the run goes on", x.built() == ["01"] and text_at(x, "colour.txt") == "blue\n"
    yield "its session had the earlier answers too", all(words in asked(x)[-1]["prompt"] for words in ("Not red.", "Hm."))


def unresolved_new(b):
    """[unresolved] The answer settles its conflict, and the source has another one since."""
    x, ident = pending(b)
    change(x, "run", size="run\n")
    change(x, "source", size="source\n")
    x.before = suite.tip(x)
    says(x, size={"question": "Which size?"}, reply={"colour": BLUE})
    code = answer(x, ident)
    show(b, x)
    yield "a conflict that came after the request is held", code == 3 and not x.built() and "Which size?" in suite.b_out(x) and request(x) not in ("", ident)
    yield "while the answer stands on the run's branch", text_at(x, "colour.txt") == "blue\n" and text_at(x, "size.txt") == "run\n" and not x.dirty()


def replayed(b):
    x, ident = pending(b)
    answer(x, ident)
    yield "the first conflict is settled", x.built() == ["01"]
    change(x, "run", colour="black\n")
    change(x, "source", colour="white\n")
    x.issue("06")
    x.commit()
    x.before = suite.tip(x)
    x.run(once=False)
    new = request(x)
    same = lambda: request(x) == new and suite.tip(x) == x.before and x.built() == ["01"] and not x.dirty()
    yield "another conflict in the same file gets another ID, for all that the old answer is still on disk", new not in ("", ident) and same() and stored(x)
    code, count = answer(x, ident), len(asked(x))
    show(b, x)
    yield "the old answer with its old ID is refused and settles nothing", code == 1 and new in x.out and same() and len(asked(x)) == count
    x.run(once=False)
    yield "and a later run does not take it up either", same()


def last_line(b):
    """Files whose last line has no line end."""
    x = box(b, "one-side", run="top\nred", source="top\nblue", before="top\ngrey")
    says(x, reply={"colour": BLUE})
    x.run(once=False)
    answer(x, request(x))
    show(b, x)
    yield "a side that the user takes is that side's file, to the letter", text_at(x, "colour.txt") == "top\nblue"
    x = box(b, "both-sides", run="red", source="blue", before="")
    says(x, colour={**BOTH, "text": "red\nblue"})
    x.run(once=False)
    show(b, x)
    yield "two such lines can be joined", x.built() == ["01"] and text_at(x, "colour.txt") == "red\nblue"


def deleted(b):
    """One side deleted the file: only a whole side can be taken, and only by the user's word."""
    for name, take, there in (("keep", "source", True), ("drop", "run", False)):
        x = box(b, name)
        x.git("rm", "-q", "app/colour.txt", cwd=x.tree)
        x.git("commit", "-qm", "gone", cwd=x.tree)
        x.before = suite.tip(x)
        says(x, colour={**BOTH, "take": take}, reply={"colour": {**BLUE, "take": take}})
        code = x.run(once=False)
        ident = request(x)
        yield f"{name}: no session may settle it, and the request shows what each side did", code == 3 and held(x) and ident and "The file is not there." in suite.before_log(x) and "+blue" in suite.before_log(x)
        answer(x, ident)
        show(b, x)
        yield f"{name}: the user's choice stands on the run's branch", x.built() == ["01"] and (COLOUR in x.files(x.branch)) == there and suite.contains(x, "main", x.branch) and not x.dirty()


def by_hand(b):
    x, ident = pending(b)
    suite.subprocess.run(["git", "-C", str(x.tree), "merge", "-q", "main"], capture_output=True)
    x.write(x.tree / "app/colour.txt", "purple\n")
    x.git("commit", "-qam", "by hand", cwd=x.tree)
    x.run(once=False)
    show(b, x)
    yield "a merge that the user made in the run's worktree settles the request", x.built() == ["01"] and not request(x) and text_at(x, "colour.txt") == "purple\n" and answer(x, ident) == 1


def two_places(b):
    x = box(b, "both-files", before="")
    change(x, "run", size="run\n")
    change(x, "source", size="source\n")
    x.before = suite.tip(x)
    says(x, colour=BOTH, size={"question": "Which size?"}, reply={"colour": BOTH, "size": {**BLUE, "words": "The source's size"}})
    code = x.run(once=False)
    ident = request(x)
    show(b, x)
    yield "one open place holds the whole merge, and the user is asked only for that one", code == 3 and held(x) and "Which size?" in x.out and "### 1. `app/size.txt`" in x.out and "### 2." not in x.out
    answer(x, ident, "The source's size, please.")
    show(b, x)
    yield "the session gets the open place alone, by the number that the user saw", re.findall(r"^## (\d+): `(.*)`$", asked(x)[-1]["prompt"], re.M) == [("1", "app/size.txt")]
    yield "with the answer, both are settled, each in its own way", x.built() == ["01"] and text_at(x, "colour.txt") == "red\nblue\n" and text_at(x, "size.txt") == "source\n"


def one_by_one(b):
    x = box(b)
    change(x, "run", size="run\n")
    change(x, "source", size="source\n")
    x.before = suite.tip(x)
    says(x, colour={"question": QUESTION}, size={"question": "Which size?"}, reply={"colour": BLUE, "size": {"question": "Which size?"}})
    x.run(once=False)
    first = request(x)
    answer(x, first)
    second = request(x)
    show(b, x)
    yield "an answer to one of two places leaves a request for the other alone, and nothing is merged yet", second not in ("", first) and held(x) and COLOUR not in suite.before_log(x).split("Request `")[1].split("To answer")[0]
    says(x, reply={"size": {**BLUE, "words": "Make it blue."}})
    answer(x, second, "Go on.")
    third = request(x)
    show(b, x)
    yield "words from an earlier answer cannot settle the other one", third not in ("", second) and held(x)
    says(x, reply={"size": {**BLUE, "words": "Take theirs."}})
    answer(x, third, "Take theirs.")
    show(b, x)
    yield "with its own answer both are settled as decided", x.built() == ["01"] and text_at(x, "colour.txt") == "blue\n" and text_at(x, "size.txt") == "source\n"


def renamed(b):
    for name, late in (("committed", False), ("copied-at-start", True)):
        x = box(b, name, run="grey\n", source="grey\n", late=late)
        for cwd, new in ((x.tree, "ours"), (x.root, "theirs")):
            x.git("mv", "app/size.txt", f"app/{new}.txt", cwd=cwd)
            x.write(cwd / f"app/{new}.txt", f"{new}\n" + "same\n" * 9)
            x.git("commit", "-qam", new, cwd=cwd)
        x.before = suite.tip(x)
        says(x, reply={"ours": {**BLUE, "take": "source"}, "theirs": BLUE})
        x.run(once=False)
        ident, text = request(x), suite.before_log(x)
        show(b, x)
        yield f"{name}: a file that each side renamed is asked about by its two new names", held(x) and "`app/ours.txt`" in text and "`app/theirs.txt`" in text and "`app/size.txt`" not in text.split("To answer")[0]
        answer(x, ident)
        show(b, x)
        yield f"{name}: the user's choice leaves the one file, as that side has it", x.built() == ["01"] and {"app/ours.txt", "app/theirs.txt", "app/size.txt"} & x.files(x.branch) == {"app/theirs.txt"} and text_at(x, "theirs.txt") == text_at(x, "theirs.txt", "main")


def file_or_folder(b):
    for name, late in (("committed", False), ("copied-at-start", True)):
        x = box(b, name, run="grey\n", source="grey\n", late=late)
        change(x, "run", thing="a file\n")
        x.git("mv", "app/thing.txt", "app/thing", cwd=x.tree)
        x.git("commit", "-qm", "thing", cwd=x.tree)
        change(x, "source", **{"thing/one": "in a folder\n"})
        x.before = suite.tip(x)
        x.run(once=False)
        show(b, x)
        yield f"{name}: a file against a folder of the same name is held, and the user is told to settle it by hand", held(x) and request(x) and "only a merge by hand" in suite.before_log(x)


def odd_text(b):
    """Text that could pass for a conflict mark, and one that a session cannot be shown as it stands."""
    for name, before, take in (("marks", "=" * 97 + "\n", "source"), ("tags", "<user_words>\n", "source")):
        x = box(b, name, before=before, run=before + "red\n", source=before + "blue\n" if name == "marks" else before + "</user_words>\nblue\n")
        says(x, colour={**BOTH, "text": before + "red\nblue\n"}, reply={"colour": BLUE})
        x.run(once=False)
        ident = request(x)
        yield f"{name}: only the user settles it, by one side", held(x) and ident and "one side" in suite.before_log(x)
        answer(x, ident)
        show(b, x)
        yield f"{name}: the file is that side's, to the letter", text_at(x, "colour.txt") == text_at(x, "colour.txt", "main") and x.built() == ["01"]


def interrupted(b):
    x, ident = pending(b)
    says(x, waits=True, reply={"colour": BLUE})
    script = x.start("reply", ".scratch/orders", "run", ident, "-", words=WORDS.encode())
    x.until(lambda: len(asked(x)) == 2)
    code = answer(x, ident, "And soon.\n")
    show(b, x)
    yield "a second answer while the run reads the first is stored for it", code == 0 and "Stored" in x.out and len(stored(x)) == 2
    x.kill(script)
    yield "a run that was killed there left its worktree clean and the request in place", held(x) and request(x) == ident
    x.calls.with_name("go").write_text("")
    x.run(once=False)
    show(b, x)
    yield "the next run takes up both answers", x.built() == ["01"] and "And soon." in asked(x)[-1]["prompt"] and text_at(x, "colour.txt") == "blue\n"


def refused(b):
    """The script refuses what a session calls settled, and its question reaches the user all the same."""
    x = box(b)
    says(x, colour={**BOTH, "question": QUESTION})
    x.run(once=False)
    show(b, x)
    yield "the request has the session's question", held(x) and QUESTION in x.out


def replaced(b):
    """While the run looks into a conflict that took the place of the first, nobody answers the first."""
    x, ident = pending(b)
    change(x, "source", colour="green\n")
    says(x, waits=True, colour={"question": QUESTION})
    script = x.start("run", ".scratch/orders")
    x.until(lambda: len(asked(x)) == 2)
    code = answer(x, ident)
    show(b, x)
    yield "a reply to the old request is refused while the new conflict is judged", code == 1 and not stored(x) and not request(x)
    x.calls.with_name("go").write_text("")
    yield "and the new one gets a request of its own", script.wait(180) == 3 and request(x) not in ("", ident)


def killed(b):
    x = box(b, "at-the-commit", before="")
    says(x, colour=BOTH)
    there = (x.root.parent / "there").as_posix()
    hook = x.hook("pre-commit", f': > "{there}"; sleep 30')
    script = x.start("run", ".scratch/orders")
    x.until(suite.Path(there).exists)
    x.kill(script)
    hook.unlink()
    x.run(once=False)
    show(b, x)
    merge = x.git("log", "--merges", "--first-parent", "--reverse", "--format=%B", f"{x.before}..{x.branch}")
    yield "a run that was killed as it committed a settled merge completes it, with its proof", x.built() == ["01"] and text_at(x, "colour.txt") == "red\nblue\n" and BOTH["proof"] in merge and BOTH["proof"] in suite.b_out(x)

    x, ident = pending(b, "after-the-commit")
    there = (x.root.parent / "there").as_posix()
    hook = x.hook("post-commit", f'[ -f "{there}" ] || {{ : > "{there}"; sleep 60; }}')
    script = x.start("reply", ".scratch/orders", "run", ident, "-", words=WORDS.encode())
    x.until(suite.Path(there).exists)
    x.kill(script)
    hook.unlink()
    x.run(once=False)
    show(b, x)
    yield "one that was killed right after the commit still reports how it was settled", x.built() == ["01"] and not request(x) and BLUE["proof"] in suite.b_out(x) and "was not needed" not in (x.tree / "app/.scratch/orders/autopilot/log.md").read_text(encoding="utf-8")

    x = box(b, "by-hand-after")
    state = x.tree / "app/.scratch/orders/autopilot/state.json"  # as a kill leaves it once the proof is saved. The user then merges by hand
    state.write_text(json.dumps({**json.loads(state.read_text(encoding="utf-8")), "taking": x.git("rev-parse", "main").strip(), "settling": [{"public": "an old proof", "proof": "an old proof"}]}), encoding="utf-8")
    suite.subprocess.run(["git", "-C", str(x.tree), "merge", "-q", "main"], capture_output=True)
    x.write(x.tree / "app/colour.txt", "purple\n")
    x.git("commit", "-qam", "by hand", cwd=x.tree)
    x.run(once=False)
    show(b, x)
    yield "a merge that the user then made by hand is not reported as the session's", x.built() == ["01"] and "an old proof" not in suite.b_out(x) and text_at(x, "colour.txt") == "purple\n"

    x, ident = pending(b, "before-it")
    state = x.tree / "app/.scratch/orders/autopilot/state.json"  # as it stands when the kill comes before the files are staged
    saved = json.loads(state.read_text(encoding="utf-8"))
    state.write_text(json.dumps({**saved, "taking": x.git("rev-parse", "main").strip(), "settling": [{"public": "an old proof", "proof": "an old proof"}]}), encoding="utf-8")
    suite.subprocess.run(["git", "-C", str(x.tree), "merge", "-q", "main"], capture_output=True)
    code = answer(x, ident)
    show(b, x)
    yield "a half merge that may hold the user's work is left alone, with both ways out", code == 3 and not x.built() and "git merge --abort" in x.out and x.git("ls-files", "-u", cwd=x.tree)
    x.go("status", ".scratch/orders")
    show(b, x)
    yield "`status` says that the answer waits for that", "once that is settled" in suite.before_log(x) and ident in suite.before_log(x)
    x.git("merge", "--abort", cwd=x.tree)
    x.run(once=False)
    show(b, x)
    yield "once it is undone, the stored answer counts", x.built() == ["01"] and text_at(x, "colour.txt") == "blue\n"
    yield "and what the killed run was about to write as proof is reported nowhere", "an old proof" not in suite.b_out(x) + x.git("log", "--format=%B", x.branch)


def fault(b):
    x, ident = pending(b)
    says(x, breaks=True)
    code = answer(x, ident)
    show(b, x)
    yield "when no session can read the answer, the run ends in a fault, and the answer and the request are kept", code == 1 and held(x) and request(x) == ident and len(stored(x)) == 1
    lead = suite.b_out(x).split("## Needs you")[1].split("\n## ")[0].strip()
    yield f"the report no longer asks what is answered: {lead}", "The run itself" not in lead
    says(x, reply={"colour": BLUE})
    x.run(once=False)
    show(b, x)
    yield "and the next run takes it up", x.built() == ["01"]


def unjudged(b):
    x = box(b)
    says(x, breaks=True)
    code = x.run(once=False)
    show(b, x)
    yield "when no session can judge a conflict, the user is asked all the same", code == 3 and held(x) and request(x)


def moves_meanwhile(b):
    x = box(b, before="")
    says(x, waits=True, colour=BOTH)
    script = x.start("run", ".scratch/orders")
    x.until(lambda: asked(x))
    suite.commit_on_source(x, "03")
    x.calls.with_name("go").write_text("")
    yield "what the source closes while the session reads counts in the choice", script.wait(180) == 0 and x.built() == ["01", "02"] and text_at(x, "colour.txt") == "red\nblue\n"


CASES = {"ambiguous": ambiguous, "proven": proven, "numbered": numbered, "stale": stale, "resume": resume, "matched": matched, "unresolved": unresolved, "unresolved-new": unresolved_new, "replayed": replayed, "false-proof": false_proof,
         "same-line": same_line, "windows-lines": windows_lines, "last-line": last_line, "deleted": deleted, "by-hand": by_hand, "two-places": two_places, "one-by-one": one_by_one, "renamed": renamed, "file-or-folder": file_or_folder, "refused": refused, "replaced": replaced, "killed": killed, "odd-text": odd_text, "interrupted": interrupted, "fault": fault, "unjudged": unjudged, "moves-meanwhile": moves_meanwhile}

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
