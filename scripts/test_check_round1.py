"""Tests for scripts/check-round1.py through its command line.
Usage: python scripts/test_check_round1.py
Covers: scripts/check-round1.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check-round1.py"
FAILURES = []

ON_AGENDA = """**Opening**
- Example: a booking for six, four at the door.
- Choice: Check in party members.
- Trial: run. The demo showed "2 to come".
- Uncertain: door width; who seats the late pair

---

❓ **Q1** - **Door width**
Door width: __ cm

---

❓ **Q2** - **Who seats the late pair**
Why now: the host may be busy.
Does the host seat them?

➡️ Yes. Answer in shorthand: `1 <value> 2 yes`.
Saved to `.scratch/door/interview-log.md`. Safe to continue in a new session.
"""

STRAY = ON_AGENDA.replace("Saved to", """---

❓ **Q3** - **Morning routine**
Do you clear the desk?

Saved to""")

FIRST = """- Trial: pending. You have not opened the demo.
- Uncertain: door width; who seats the late pair

❓ **Q1** - **Door width**
Saved to `.scratch/door/interview-log.md`. Safe to continue in a new session.

❓ **Q8** - **Morning routine**
"""
SECOND = """❓ **Q2** - **Who seats the late pair**

❓ **Q3** - **Trial verdict**
Saved to `.scratch/door/interview-log.md`. Safe to continue in a new session.

❓ **Q9** - **Evening routine**
"""


def run(*args):
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), *args],
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout, done.stderr.strip()


def expect(name, ok):
    if not ok:
        FAILURES.append(name)
        print(f"FAIL {name}")


with tempfile.TemporaryDirectory() as tmp:
    def reply(name, text):
        path = Path(tmp) / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    code, out, _ = run(reply("ok.out", ON_AGENDA))
    expect("every question on the line passes", code == 0 and "0 flagged" in out
           and "Q1 Door width -> door width" in out)

    code, out, _ = run(reply("stray.out", STRAY))
    expect("a question off the line is flagged", code == 1 and "1 flagged" in out
           and "Q3 Morning routine -> NOT ON UNCERTAIN LINE" in out)

    bold = ON_AGENDA.replace("- Uncertain: ", "- **Uncertain:** ")
    expect("bold label with colon inside", run(reply("bold.out", bold))[0] == 0)
    bold2 = ON_AGENDA.replace("- Uncertain: ", "**Uncertain**: ")
    expect("bold label without list dash", run(reply("bold2.out", bold2))[0] == 0)

    commas = ON_AGENDA.replace("door width; who", "door width, who")
    expect("only a semicolon separates items", run(reply("commas.out", commas))[0] == 1)

    cased = ON_AGENDA.replace("**Door width**", "**DOOR WIDTH?**")
    expect("case and edge punctuation aside, the title is the item", run(reply("cased.out", cased))[0] == 0)

    short = ON_AGENDA.replace("**Who seats the late pair**", "**Late pair**")
    code, out, _ = run(reply("short.out", short))
    expect("a title inside an item is flagged", code == 1 and "Q2 Late pair -> NOT ON UNCERTAIN LINE" in out)

    longer = ON_AGENDA.replace("**Door width**", "**Door width at the entrance**")
    expect("an item inside a title is flagged", run(reply("longer.out", longer))[0] == 1)

    letter = ON_AGENDA.replace("**Who seats the late pair**", "**a**")
    code, out, _ = run(reply("letter.out", letter))
    expect("a stray one-letter title is flagged", code == 1 and "1 flagged" in out
           and "Q2 a -> NOT ON UNCERTAIN LINE" in out)

    near = ON_AGENDA.replace("**Who seats the late pair**", "**Who seats late pair**")
    expect("a near-miss paraphrase is flagged", run(reply("near.out", near))[0] == 1)

    para = ON_AGENDA.replace("**Who seats the late pair**", "**Seating latecomers**")
    expect("a paraphrased title is flagged", run(reply("para.out", para))[0] == 1)

    verdict = ON_AGENDA.replace("- Trial: run. The demo showed \"2 to come\".",
                                "- Trial: pending. You have not opened the demo.").replace(
        "**Door width**", "**Trial verdict**")
    code, out, _ = run(reply("verdict.out", verdict))
    expect("verdict question maps to a pending Trial line",
           code == 0 and "Q1 Trial verdict -> Trial: pending" in out)
    ran = verdict.replace("- Trial: pending. You have not opened the demo.", "- Trial: run.")
    expect("verdict question is flagged after a run trial", run(reply("ran.out", ran))[0] == 1)
    loose = verdict.replace("**Trial verdict**", "**Verdict on the demo**")
    expect("only the title Trial verdict maps to a pending Trial line", run(reply("loose.out", loose))[0] == 1)

    before = "❓ **Q9** - **Folder name**\nOld round.\n\n" + ON_AGENDA
    expect("questions before the Uncertain line are ignored", run(reply("before.out", before))[0] == 0)

    later = ON_AGENDA + "\n❓ **Q3** - **Morning routine**\nNext reply.\n"
    expect("questions after the Saved line are ignored", run(reply("later.out", later))[0] == 0)

    code, out, err = run(reply("none.out", "❓ **Q1** - **Door width**\n"))
    expect("missing Uncertain line is an error", code == 2 and "Uncertain" in err)
    code, out, err = run(reply("noq.out", ON_AGENDA.split("---")[0]))
    expect("no round 1 question is an error", code == 2 and "question" in err)

    # One opening spread over several replies. Each case ID is one of ticket 01's.
    first = reply("spread-1.out", FIRST)
    second = reply("spread-2.out", SECOND)
    code, out, _ = run(first, second)
    expect("[spread-passes] titles in every reply match the first reply's lines, one count",
           (code, out) == (0, "Q1 Door width -> door width\n"
                              "Q2 Who seats the late pair -> who seats the late pair\n"
                              "Q3 Trial verdict -> Trial: pending\n"
                              "3 questions, 0 flagged\n"))

    # Its own Uncertain line names the stray title, which must not count.
    stray = reply("spread-stray.out", "- Uncertain: evening routine\n" + SECOND.replace(
        "**Trial verdict**", "**Evening routine**"))
    code, out, _ = run(first, stray)
    expect("[stray-in-later-reply] a title off the first reply's line is flagged",
           code == 1 and "Q3 Evening routine -> NOT ON UNCERTAIN LINE" in out
           and out.endswith("3 questions, 1 flagged\n"))

    resumed = reply("spread-resumed.out", "❓ **Q1** - **Door width**\n\n" + SECOND)
    code, out, _ = run(first, resumed)
    expect("[repeat-after-resume] a repeated question has its own line and counts again",
           code == 0 and out.count("Q1 Door width -> door width\n") == 2
           and out.endswith("4 questions, 0 flagged\n"))

    code, out, err = run(second, first)
    expect("[no-uncertain-in-first] an Uncertain line in a later reply does not count",
           (code, out) == (2, "") and "spread-2.out: no Opening Uncertain line" in err)

    lines_only = reply("spread-lines.out", FIRST.split("\n\n")[0] + "\n")
    after_saved = reply("spread-after.out", "Saved to `log.md`.\n" + SECOND)
    code, out, err = run(lines_only, after_saved)
    expect("[no-question-in-any] no opening question in any reply is an error",
           (code, out) == (2, "") and "no round 1 question" in err)
    expect("a first reply without a question passes when a later one has it",
           run(lines_only, second)[0] == 0)

    code, out, err = run(first)
    expect("[one-reply] one reply gives its lines and count",
           (code, out, err) == (0, "Q1 Door width -> door width\n1 questions, 0 flagged\n", ""))

for flag in ("--help", "-h"):
    code, out, err = run(flag)
    expect(f"{flag} prints the usage", code == 0 and
           "Usage: python scripts/check-round1.py <reply file> [<reply file> ...]\n" in out)

if FAILURES:
    print(f"{len(FAILURES)} test(s) failed")
    sys.exit(1)
print("all tests passed")
