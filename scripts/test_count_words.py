"""Tests for scripts/count-words.py through its command line.
Usage: python scripts/test_count_words.py
Covers: scripts/count-words.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "count-words.py"
TEXT = "alpha beta\nSTART gamma delta\nepsilon STOP zeta\n"
FAILURES = []


def run(*args):
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), *args],
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def expect(name, ok):
    if not ok:
        FAILURES.append(name)
        print(f"FAIL {name}")


def expect_error(name, result, path, anchor):
    code, out, err = result
    expect(name, code != 0 and out == "" and len(err.splitlines()) == 1
           and path in err and (anchor is None or anchor in err))


with tempfile.TemporaryDirectory() as tmp:
    doc = Path(tmp) / "doc.md"
    doc.write_text(TEXT, encoding="utf-8")
    path = str(doc)

    expect("whole file equals split count", run(path) == (0, "8", ""))
    expect("passage start included, end left out", run(path, "START", "STOP") == (0, "4", ""))
    expect("passage runs to end without end anchor", run(path, "START") == (0, "6", ""))
    expect_error("missing file", run(str(Path(tmp) / "none.md")), "none.md", None)
    expect_error("missing start anchor", run(path, "NOPE"), "doc.md", "NOPE")
    expect_error("missing end anchor", run(path, "START", "NOPE"), "doc.md", "NOPE")

    twice = Path(tmp) / "twice.md"
    twice.write_text("a START b START c\n", encoding="utf-8")
    expect_error("repeated start anchor", run(str(twice), "START"), "twice.md", "START")
    expect_error("repeated end anchor", run(path.replace("doc.md", "twice.md"), "a", "START"),
                 "twice.md", "START")

    early = Path(tmp) / "early.md"
    early.write_text("END a b START c d END e\n", encoding="utf-8")
    expect("end anchor searched after start", run(str(early), "START", "END") == (0, "3", ""))

    uni = Path(tmp) / "uni.md"
    uni.write_text("café → naïve 日本\n", encoding="utf-8")
    expect("non-ASCII text", run(str(uni)) == (0, "4", ""))

    # Every argument an existing file: one count per file, then the total.
    code, out, err = run(path, str(uni), str(early))
    lines = [line.split(" ", 1) for line in out.splitlines()]
    expect("several files counted, with a total", (code, lines, err) == (0, [
        ["8", path], ["4", str(uni)], ["8", str(early)], ["20", "total"]], ""))
    expect_error("second file missing", run(path, str(Path(tmp) / "none.md")), "doc.md", "none.md")

for flag in ("--help", "-h"):
    code, out, err = run(flag)
    expect(f"{flag} prints the usage", code == 0 and err == ""
           and "Usage: python scripts/count-words.py <file>" in out)

if FAILURES:
    print(f"{len(FAILURES)} test(s) failed")
    sys.exit(1)
print("all tests passed")
