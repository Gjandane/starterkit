"""Run the Builder comment check on a local ticket outside Git.
Usage: python scripts/test_check_comments.py
Covers: skills/engineering/builder/scripts/check_comments.py skills/engineering/builder/SKILL.md
"""
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/engineering/builder/scripts/check_comments.py"
BODY = "# Example\n\n~~~md\n## Comments\n- Example, not history.\n~~~\n\n"
HISTORY = "## Comments\n\n- Candidate only. Keep it out of the shipping skill pending two wins.\n- Restart approved."
APPEND = "\n- Two wins recorded.\n"


def run(mode, status=0, message="", path=None):
    result = subprocess.run([sys.executable, str(SCRIPT), mode, str(path or ticket), str(snapshot)],
                            capture_output=True, encoding="utf-8")
    output = result.stdout + result.stderr
    if result.returncode != status or message not in output:
        sys.exit("FAIL %s, expected %d and %r, got %d\n%s" % (mode, status, message, result.returncode, output))


with tempfile.TemporaryDirectory() as tmp:
    ticket = Path(tmp) / "example ticket.md"
    snapshot = Path(tmp) / "before.json"

    def write(text):
        ticket.write_bytes(text.encode("utf-8"))

    write(BODY + HISTORY)
    run("save")
    rewritten = HISTORY.replace("Candidate only.", "Original candidate procedure.").replace(
        "Keep it out of the shipping skill", "The insertion was held")
    write(BODY + rewritten + APPEND)
    run("check", 1, "changed earlier comments")
    run("save", 2, "exists")
    run("check", 1, "changed earlier comments")
    for changed in ["", HISTORY + " edited", HISTORY.split("\n- Restart")[0],
                    HISTORY.replace("- Restart", "- Inserted\n- Restart"), HISTORY.replace("Comments", "Notes")]:
        write(BODY + changed + APPEND)
        run("check", 1, "changed earlier comments")
    write(("## Build notes\n\nDone.\n" + HISTORY + APPEND).replace("\n", "\r\n"))
    run("check")
    other = Path(tmp) / "other.md"
    other.write_bytes(ticket.read_bytes())
    run("check", 2, "another ticket", other)

    snapshot = Path(tmp) / "empty.json"
    write(BODY)
    run("check", 2)
    run("save")
    write(BODY + HISTORY)
    run("check")

    snapshot = Path(tmp) / "nested.json"
    nested = HISTORY + "\n### Detail\n```\n## Example\n```\nText.\n"
    write(BODY + nested + "\n## Build notes\nOld.\n")
    run("save")
    write(BODY + nested.replace("Text.", "Changed.") + "\n## Build notes\nNew.\n")
    run("check", 1, "changed earlier comments")
    write(BODY + nested + APPEND + "\n## Build notes\nNew.\n")
    run("check")

print("test_check_comments: all passed")
