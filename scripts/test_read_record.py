"""Tests for the retro skill's read-record.py through its command line.
Usage: python scripts/test_read_record.py
Covers: skills/engineering/retro/read-record.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "engineering" / "retro" / "read-record.py"
FAILURES = []

CLAUDE = [
    {"type": "queue-operation"},
    {"type": "user", "message": {"content": "hello café"}},
    {"type": "attachment", "attachment": {"type": "skill_listing", "content": "- unslop: Cut AI tells"}},
    {"type": "assistant", "message": {"content": [
        {"type": "text", "text": "Reading it"},
        {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}},
    {"type": "user", "message": {"content": [
        {"type": "tool_result", "content": [{"type": "text", "text": "No such file"}]}]}},
]
CODEX = [
    {"type": "session_meta", "payload": {"id": "x"}},
    {"type": "response_item", "payload": {"type": "message", "role": "developer",
                                          "content": [{"type": "input_text", "text": "You are Codex"}]}},
    {"type": "response_item", "payload": {"type": "message", "role": "user",
                                          "content": [{"type": "input_text", "text": "/review-spec"}]}},
    {"type": "response_item", "payload": {"type": "reasoning", "encrypted_content": "zzz"}},
    {"type": "response_item", "payload": {"type": "function_call", "name": "exec", "arguments": "{\"cmd\": \"ls\"}"}},
    {"type": "response_item", "payload": {"type": "function_call_output", "output": "a.md"}},
    {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "apply_patch", "input": "*** Begin"}},
    {"type": "event_msg", "payload": {"type": "token_count"}},
    {"type": "response_item", "payload": {"type": "message", "role": "assistant",
                                          "content": [{"type": "output_text", "text": "Done"}]}},
]


def run(*args):
    # Runs inside the temp folder, so a file the reader wrote would show there.
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], cwd=WORK,
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout.splitlines(), done.stderr.strip()


def expect(name, ok):
    if not ok:
        FAILURES.append(name)
        print(f"FAIL {name}")


def write(path, rows, extra=""):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows) + extra,
                    encoding="utf-8")


with tempfile.TemporaryDirectory() as tmp:
    WORK = tmp
    claude, codex = Path(tmp) / "claude.jsonl", Path(tmp) / "rollout.jsonl"
    write(claude, CLAUDE, extra="not json\n")
    write(codex, CODEX)
    before = sorted(Path(tmp).iterdir())

    code, out, err = run(str(claude))
    expect("claude record prints each entry with its record line", (code, out, err) == (0, [
        "2 USER hello café",
        "3 ATTACHMENT skill_listing - unslop: Cut AI tells",
        "4 ASSISTANT Reading it",
        '4 CALL Bash {"command": "ls"}',
        "5 RESULT No such file",
    ], ""))

    code, out, err = run(str(codex))
    expect("codex rollout prints developer, calls and outputs, skips reasoning", (code, out, err) == (0, [
        "2 DEVELOPER You are Codex",
        "3 USER /review-spec",
        '5 CALL exec {"cmd": "ls"}',
        "6 RESULT a.md",
        "7 CALL apply_patch *** Begin",
        "9 ASSISTANT Done",
    ], ""))

    expect("line range keeps only lines 3 to 4",
           [r.split()[0] for r in run(str(claude), "--from", "3", "--to", "4")[1]] == ["3", "4", "4"])
    expect("find keeps only matching rows", run(str(claude), "--find", "^[0-9]+ (CALL|RESULT)")[1] == [
        '4 CALL Bash {"command": "ls"}', "5 RESULT No such file"])
    expect("text cut names the full length", run(str(claude), "--to", "2", "--text", "5")[1] == [
        "2 USER hello... [10 chars]"])
    expect("zero cut keeps the entry whole", run(str(claude), "--to", "2", "--text", "0")[1] == [
        "2 USER hello café"])
    expect("reader writes no file", sorted(Path(tmp).iterdir()) == before)

with tempfile.TemporaryDirectory() as tmp:
    WORK = tmp
    big = Path(tmp) / "big.jsonl"
    write(big, CLAUDE * 20000)
    # A reader that stops after one line (`| head -1`) closes the pipe mid-write.
    p = subprocess.Popen([sys.executable, "-I", str(SCRIPT), str(big)], cwd=WORK,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdout.readline()
    p.stdout.close()
    err = p.stderr.read().decode("utf-8", "replace")
    expect("closed pipe ends quietly", (p.wait(), err) == (0, ""))
    code, out, err = run(str(Path(tmp) / "missing.jsonl"))
    expect("missing record still fails", code != 0 and "missing.jsonl" in err)

with tempfile.TemporaryDirectory() as tmp:
    # One session, two records: it moved to another folder, so the second goes on.
    WORK = tmp
    early, late = Path(tmp) / "repo-worktree" / "s1.jsonl", Path(tmp) / "repo" / "s1.jsonl"
    for path, rows, when in ((early, CLAUDE[:2], 1000), (late, CLAUDE, 2000)):
        path.parent.mkdir()
        write(path, rows)
        os.utime(path, (when, when))
    code, out, err = run(str(early))
    expect("an early copy names the later one first",
           code == 0 and out[0].startswith("WARNING") and str(late) in out[0] and out[1] == "2 USER hello café")
    expect("the latest copy prints no warning", run(str(late))[1][0] == "2 USER hello café")
    os.utime(early, (2000, 2000))
    expect("copies of the same age print no warning", run(str(early))[1][0] == "2 USER hello café")

if FAILURES:
    sys.exit(f"{len(FAILURES)} read-record test(s) failed")
print("read-record tests passed")
