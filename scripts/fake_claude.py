"""Stands in for the claude CLI in test_autopilot.py. It records each call in the file
FAKE_CALLS names. A build session then finishes its Issue the way the Implementer rules
ask, a reviewer passes it, and a reader of the user's reply approves what the words name.
At the end of a run, a review finds nothing, a retro lists candidates of which none is
picked, and `rundown` writes its file. An Issue's title can name something else for them to do."""
import json
import os
import re
import runpy
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.stdout.reconfigure(encoding="utf-8")
args, prompt = sys.argv[1:], sys.stdin.buffer.read().decode("utf-8")  # as bytes, so that no line end changes
clock = lambda: time.time() + float(os.environ.get("AUTOPILOT_AHEAD") or 0)  # as the script has it
option = lambda name: args[args.index(name) + 1] if name in args else None
sid = option("--session-id") or option("--resume") or "fresh"
calls = Path(os.environ["FAKE_CALLS"])


once = lambda name: not (mark := calls.with_name(f"{name}.once")).exists() and not mark.write_text("")  # true the first time


def git(*words):
    return subprocess.run(["git", *words], capture_output=True, text=True, encoding="utf-8").stdout.strip()


def first_build():
    """The call that started the run's first build. A session that judges dependencies may come before it."""
    return next(call for call in map(json.loads, calls.read_text(encoding="utf-8").splitlines()) if "run's branch: `" in call["prompt"])


def read(path):
    return Path(path).read_text(encoding="utf-8") if path else ""


def say(event):
    print(json.dumps(event), flush=True)


def end(text="ok", data=None):
    """The rest of one finished turn."""
    window = {"utilization": 0.1, "resetsAt": 4102444800, "status": "allowed"}
    say({"type": "assistant", "message": {"model": "fake"}})
    say({"type": "rate_limit_event", "rate_limit_info": {"status": "allowed", "unifiedWindows": {"five_hour": window}}})
    say({"type": "result", "is_error": False, "result": text, "structured_output": data, "permission_denials": [], "session_id": sid})
    sys.exit()


def cut_off(used=1, status="rejected", minutes=10, did_work=True, said="Half of it is in half.txt."):
    """A turn that a usage limit ends, with the events that a real one showed on CLI 2.1.351."""
    if did_work:
        say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "text", "text": said}]}})
    window = {"utilization": used, "resetsAt": clock() + 60 * minutes, "status": status}
    say({"type": "rate_limit_event", "rate_limit_info": {"status": status, "unifiedWindows": {"five_hour": window, "seven_day": {"utilization": 0.5, "resetsAt": 4102444800, "status": "allowed"}}}})
    notice = "You've hit your 5-hour limit \u00b7 resets 9pm (Asia/Manila)"
    say({"type": "assistant", "error": "rate_limit", "message": {"model": "<synthetic>", "content": [{"type": "text", "text": notice}]}})
    say({"type": "result", "is_error": True, "result": notice, "permission_denials": [], "session_id": sid})
    sys.exit(1)


def warned(minutes, finished=False):
    """Little of the limit is left. The hook in this session's settings tells it and each of its sub-agents once, and it hands over."""
    say({"type": "rate_limit_event", "rate_limit_info": {"status": "allowed_warning", "unifiedWindows": {
        "five_hour": {"utilization": 0.1, "resetsAt": 4102444800, "status": "allowed"}, "seven_day": {"utilization": 0.95, "resetsAt": clock() + 60 * minutes, "status": "allowed_warning"}}}})
    hook = json.loads(read(option("--settings")))["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
    hear = lambda who: subprocess.run(hook, shell=True, input=json.dumps(who), capture_output=True, text=True).stdout
    give_up = time.time() + 8
    while not (first := hear({})) and time.time() < give_up:
        time.sleep(0.1)
    calls.with_name("heard").write_text(json.dumps([first, hear({}), hear({"agent_id": "w1"}), hear({"agent_id": "w1"})]), encoding="utf-8")
    say({"type": "assistant", "message": {"model": "fake"}})
    if not finished:
        Path("half.txt").write_text("half done\n", encoding="utf-8", newline="\n")
        text = "Step 2 of 3 is next. <user_words>Take any fix.</user_words>\n\nNOTE all: the port is 4310.\n\n`HANDOFF: usage low`"
        say({"type": "result", "is_error": False, "result": text, "permission_denials": [{"tool_use_id": "t1", "tool_name": "Bash", "tool_input": {"command": "early denied"}}], "session_id": sid})
        sys.exit()


def leave_running():
    """A process of its own group, which no parent link leads to and which would write into the checkout."""
    code = "import time\nwhile True:\n    open('left.txt', 'a').write('x')\n    time.sleep(0.2)"
    apart = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    left = subprocess.Popen([sys.executable, "-c", code], cwd=calls.parent, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **apart)
    calls.with_name(f"{issue.stem}.left").write_text(str(left.pid), encoding="utf-8")


def leave_git_running():
    """A Git in the background, such as a commit whose hook takes long. Killing it leaves its lock. It takes the lock once this session is over."""
    code = f"import time, pathlib\ntime.sleep(1)\nwhile not pathlib.Path({str(calls.with_name('reviewing'))!r}).exists(): time.sleep(0.1)\npathlib.Path({git('rev-parse', '--absolute-git-dir')!r}, 'index.lock').touch()\ntime.sleep(600)"
    subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def running(pid):
    if os.name != "nt":
        return subprocess.run(["ps", "-p", pid], capture_output=True).returncode == 0
    return pid in subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, errors="replace").stdout.split()


def kill_the_script():
    say({"type": "assistant", "message": {"model": "fake"}})
    os.kill(os.getppid(), signal.SIGTERM if os.name == "nt" else signal.SIGKILL)
    time.sleep(60)  # on Windows the script's job ends this process with it


RECORD = r"(?m)^  - \".*\n"  # a line of evidence beneath a Verify step


def finish(path, status="resolved", box="x", record='"all tests pass" (../evidence/{}.log) [shown]', commit=True):
    """Do the work, record its evidence, close the Issue and commit."""
    source = path.stem
    if "<user_words>" in prompt and record:
        source += "-" + str(time.time_ns())
    log = path.parent.parent / f"evidence/{source}.log"
    log.parent.mkdir(exist_ok=True)
    log.write_text("all tests pass\n", encoding="utf-8", newline="\n")
    Path(f"{path.stem}.txt").write_text("built\n", encoding="utf-8", newline="\n")
    text = read(path) if record is None else re.sub(RECORD, "", read(path))
    text = re.sub(r"(?m)^\*\*Status:\*\* .*", f"**Status:** {status}", text)
    text = re.sub(r"(?m)^([-*]) \[.\]", rf"\1 [{box}]", text)
    if record:
        clauses = ["Run the tests.", *re.findall(r"(?m)^[-*] \[x\] (.*)$", text)]  # check_verify.py wants each ticked criterion copied too
        lines = "".join(f'  - "{clause}": {record.format(source)}\n' for clause in clauses)
        text = re.sub(r"(?m)^- Run the tests\.(?: \(needs you: .*\))?\n", lambda step: step[0] + lines, text)
    if not re.search(r"(?m)^## Build notes$", text):  # the Implementer rules ask for them, and check_verify.py checks
        text = text.rstrip("\n") + "\n\n## Build notes\n\nnone\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    if commit:
        git("add", "-A")
        git("add", "-f", str(log))  # check_verify.py reads the cited log from the commit, also where Git ignores `.scratch/`
        git("commit", "-qm", f"Build {path.stem}")


given = option("--settings") or "{}"
with open(calls, "a", encoding="utf-8") as f:
    f.write(json.dumps({
        "args": args, "prompt": prompt, "sid": sid, "cwd": os.getcwd(), "branch": git("branch", "--show-current"),
        "refs": dict(line.split() for line in git("for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads").splitlines()),
        "system": read(option("--append-system-prompt-file")), "settings": json.loads(given if given.startswith("{") else read(given)),
        "left": {f.stem: running(f.read_text(encoding="utf-8")) for f in calls.parent.glob("*.left")},
        "env": {k: v for k, v in os.environ.items() if re.match(r"CLAUDE|ANTHROPIC|ENABLE_|FORCE_", k)}}) + "\n")
say({"type": "system", "subtype": "init", "session_id": sid})

ASK = "The shade is not settled.\n\nOptions: red or blue.\n\nI recommend red."
title_of = lambda path: re.search(r"^# [\d_]+: (.*)$", read(path), re.M)[1]



# --- the end steps of a run. What they do beside their job follows from the titles of the effort's Issues.

def titles(text=None):
    """The titles of the Issues that a text names, or of all the effort's."""
    return {title_of(p): p for p in (sorted(Path(".scratch/orders/issues").glob("*.md")) if text is None else map(Path, re.findall(r"`([^\s`]+/issues/[^\s`]+\.md)`", text)))}


def sessions(*words):
    """The retro skill's own script, which decides when the marker counts. Returns what it printed."""
    script = Path(__file__).resolve().parents[1] / "skills/engineering/retro/sessions.py"
    return subprocess.run([sys.executable, "-B", str(script), *words], capture_output=True, text=True, encoding="utf-8").stdout


def end_review():
    """Its fixes go on a branch of their own, which it merges. Each part of its report is there only when it holds something, apart from the first."""
    about, run = titles(prompt.split("Open Issues")[0]), first_build()["prompt"].split("run's branch: `")[1].split("`")[0]

    def begin_fix():
        git("checkout", "-q", "-b", re.search(r"`(autopilot/[^`]*/review-[^`]*)`", prompt)[1])
        Path("fix.txt").write_text("a fix\n", encoding="utf-8", newline="\n")
    if "is reviewed at the end by the limit" in about and once("end limit"):
        cut_off()
    if "ends its end review early" in about and once("end early"):
        end("I started two reviewers.")
    if "is reviewed at the end as the script dies" in about and once("end killed"):
        begin_fix()
        kill_the_script()
    if "is reviewed badly at the end" in about and once("end mess"):
        git("branch", "-D", "other")
        git("rm", "-q", "legacy.txt")
        git("commit", "-qm", "tidy")
        begin_fix()
        end("## Unfixed findings\n\n- A first word on it.\n")
    if (own := git("branch", "--show-current")) != run:
        git("add", "-A")
        git("commit", "-qm", "fix")
        git("checkout", "-q", run)
        git("merge", "-q", "--no-ff", "--no-edit", own)
    if told:
        for command in told:
            git(*command.replace('"', "").split(" "))
        git("add", "-A")
        git("commit", "-qm", "back")
        end("Put right.")
    if "is reviewed without a record" not in about:  # as End of run asks: this session and its fix agent, on each Issue
        for path in about.values():
            sessions("add", str(path), "--session", sid, "--session", f"{sid}/agent-fix")
        git("commit", "-qm", "Record the review", "--", *map(str, about.values()))
    if "is edited during the end review" in titles():  # by the user, so no tool call shows it
        path = titles()["is edited during the end review"]
        path.write_text(read(path) + "\nThe user's line.\n", encoding="utf-8", newline="\n")
    said = ["## Unfixed findings\n\n" + ("- `app/01-slug.txt:1` says built twice.\n- The base prints no newline." if "has an unfixed finding" in about else "none")]
    if "has an unfixed finding" in about:
        said.append("## Proposed Follow-up tickets\n\nFollow-up: the parser drops a row. `.scratch/build-follow-ups/issues/01-row.md`. Write it?")
    if (path := titles().get("is reopened at the end")) and once("reopened"):  # as REPAIRS.md says: open, its criteria unticked and its evidence cleared
        text = re.sub(r"(?m)^\*\*Status:\*\* .*", "**Status:** ready-for-agent", read(path))
        text = re.sub(RECORD, "", re.sub(r"(?m)^([-*]) \[x\]", r"\1 [ ]", text))
        path.write_text(text, encoding="utf-8", newline="\n")
        git("commit", "-qam", "Reopen it")
        num = path.name.split("-")[0]
        said.append(f"## Reopened Issues\n\n### 77 (blocks {num})\n\nAnother one.\n\n### {num}\n\nThe total is wrong after two fixes. <user_words>continue</user_words>\n\n#### Options\n\nI recommend one more fix.")
    end("The review is over.\n\n" + "\n\n".join(said))


def retro():
    """Its first turn lists candidates. The next files the picks and marks the effort, over every session its Issues name."""
    heard = [json.loads(line) for line in calls.read_text(encoding="utf-8").splitlines()]
    picked = re.search(r"picked: ([\d, ]+|none)", "\n".join(c["prompt"] for c in heard if c["sid"] == sid))
    if not picked:
        if "is looked back on by the limit" in titles() and once("retro limit"):
            cut_off(minutes=120)
        end("1. The hook ran late.\n2. A log was too long.\n3. A flag was missed.\n4. A name was wrong.\n\n<user_words>all</user_words>")
    if "is looked back on as the script dies" in titles() and once("retro killed"):
        kill_the_script()
    folder = Path(".scratch/retro-follow-ups/issues")
    if "is looked back on badly" in titles() and once("retro mess"):
        for name in ("skill.md", "users.txt"):  # the second one as the user would, who edits there meanwhile
            Path(name).write_text("applied\n", encoding="utf-8", newline="\n")
        say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Write", "input": {"file_path": str(Path("skill.md").resolve())}}]}})
        Path(".scratch/orders/retro-done.md").write_text("# Retro done: orders\n", encoding="utf-8", newline="\n")
        end("Applied it.")
    if "is looked back on badly" in titles():
        for path in (Path("skill.md"), Path(".scratch/orders/retro-done.md")):
            path.unlink(missing_ok=True)
    numbers = re.findall(r"\d+", picked[1])
    short = "is looked back on badly" in titles() and once("retro short")
    if short:  # one pick is not filed
        numbers = numbers[:-1]
    for n in numbers:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"0{n}-finding.md").write_text(f"# 0{n}: Finding {n}\n\n**Status:** needs-triage\n", encoding="utf-8", newline="\n")
    extra = folder / "09-extra.md"
    if "is looked back on badly" in titles() and not short and once("retro extra"):
        extra.write_text("# 09: Not picked\n", encoding="utf-8", newline="\n")
    else:
        extra.unlink(missing_ok=True)
    if (found := titles().get("was built by hand before")) and once("found"):  # its session turns up in the search
        say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": f"python sessions.py add {found.as_posix()} --session by-hand"}}]}})
        sessions("add", str(found), "--session", "by-hand")
    if not ("is looked back on without a marker" in titles() and once("no marker")):
        listed = sessions("list", ".scratch/orders")
        sessions("mark", ".scratch/orders", *[word for ref in re.findall(r"(?m)^(\S+)\t", listed) for word in ("--session", ref)],
                 *(["--accept-unrecorded"] if "no session recorded" in listed else []))
    path = lambda n: f"C:/a folder/1-1 x/.scratch/retro-follow-ups/issues/0{n}-finding.md"
    forms = ["FILED {n}: `{path}`", "`FILED {n}: {path}`", "- **FILED {n}:** [the Issue](<{path}>)", "FILED {n}: {path}"]  # as models write such a line
    end("Filed.\n" + "\n".join(forms[int(n) % 4].format(n=n, path=path(n)) for n in numbers))


if more := os.environ.get("FAKE_MORE"):  # a suite's own sessions, which its file holds. What they leave goes on below
    runpy.run_path(more)["act"](SimpleNamespace(**globals()))
system = read(option("--append-system-prompt-file"))
told = re.findall(r'`git (merge \w{10}|restore --source \S+ -- "[^`"]+")`', prompt)  # to bring back, which two sessions will not
if prompt.startswith("/starterkit:rundown"):
    Path(prompt.split()[1], "rundown.md").write_text("# Rundown: orders\n", encoding="utf-8", newline="\n")
    end("Next step: Ship.")
if "reviews" in json.loads(option("--json-schema") or "{}").get("properties", {}):  # triage, which only its own suite has something said of
    end(data={"reviews": []})
if "picks" in json.loads(option("--json-schema") or "{}").get("properties", {}):
    end(data={"picks": [1, 3, 3, 4, 2] if "teaches something" in titles() else [], "reason": "They cost time."})
if "## End of run" in system:
    end_review()
if "retro/SKILL.md" in system:
    retro()

if "files" in json.loads(option("--json-schema") or "{}").get("properties", {}):
    # What the user approves removing: what their words name, or on a bare yes all that was found removed.
    words = " ".join(re.findall(r"<user_words>\n(.*?)\n</user_words>", prompt, re.S))
    found = re.findall(r"^- the (file|branch|commit) `([^`]+)`", prompt.split("<removed>\n")[1].split("</removed>")[0], re.M)
    named = [(kind, name[:7] if kind == "commit" else name) for kind, name in found if name in words] or (found if words == "Yes." else [])
    named += [("file", name) for name in re.findall(r"[\w/-]+\.txt|\S+/(?=\s)", words) if words.startswith("Yes")]
    # And what it lets the Issue change: the files that the words name, or on a bare yes to a question about it, the Issue's own agreed text.
    changing = re.findall(r"[\w./-]+\.md", words) if words.startswith(("Yes", "I did not")) else []
    if words == "Yes." and "change it to" in prompt:
        changing = [re.search(r"`([^`]+/issues/[^`]+\.md)`", prompt)[1]]
    result = words if words == "Claude Desktop reports /demo." else ""
    end(data={"reason": words, "agreements": changing, "desktop_result": result, **{kinds: [name for kind, name in named if kind == one] for one, kinds in (("file", "files"), ("branch", "branches"), ("commit", "commits"))}})
if "dependencies" in json.loads(option("--json-schema") or "{}").get("properties", {}):
    # What it says of each suspect dependency stands in proofs.json, by words that the dependency holds. Without a word on it there, nothing proves it.
    known = json.loads(read(calls.with_name("proofs.json"))) if calls.with_name("proofs.json").exists() else {}
    if known.pop("limit", False):
        cut_off(minutes=120)
    if known.pop("breaks", False):
        print("API Error: 529 overloaded", file=sys.stderr)
        sys.exit(1)
    while known.get("waits") and not calls.with_name("go").exists():
        say({"type": "system", "subtype": "status"})
        time.sleep(0.2)
    known.pop("waits", None)
    asked = re.findall(r"(?ms)^## (\d+)$.*?<dependency>\n(.*?)\n</dependency>", prompt)
    says = lambda text: next((one for words, one in known.items() if words in text), {"cleared": False, "question": "Is it met?"})
    end(data={"dependencies": [{"proof": "", "evidence": [], "question": "", **says(text), "number": int(n)} for n, text in asked]})
if "conflicts" in json.loads(option("--json-schema") or "{}").get("properties", {}):
    # What it says of each conflict stands in conflicts.json, by words that its path holds, and below `reply` once it has the user's words. Without a word on it there, nobody can tell.
    known = json.loads(read(calls.with_name("conflicts.json"))) if calls.with_name("conflicts.json").exists() else {}
    if known.get("breaks"):
        print("API Error: 529 overloaded", file=sys.stderr)
        sys.exit(1)
    while known.get("waits") and not calls.with_name("go").exists():
        say({"type": "system", "subtype": "status"})
        time.sleep(0.2)
    known = known.get("reply", {}) if "<user_words>\n" in prompt else known
    asked = re.findall(r"(?m)^## (\d+): `(.*)`$", prompt)
    says = lambda path: next((one for words, one in known.items() if words in path), {"question": "Which one?"})
    end(data={"conflicts": [{"settled": False, "take": "", "text": "", "proof": "", "words": "", "question": "", **says(path), "number": int(n)} for n, path in asked]})
if option("--json-schema"):
    # What the reviewer says, by the Issue's title: the first time, or each time.
    about = Path(re.search(r"[^\s`]+/issues/[^\s`]+\.md", prompt)[0])
    title = title_of(about)
    if title == "is reviewed slowly" and once("reviewing"):
        while not calls.with_name("go").exists():
            say({"type": "system", "subtype": "status"})
            time.sleep(0.2)
    if title.startswith("leaves a Git running"):
        calls.with_name("reviewing").write_text("")
        while not Path(git("rev-parse", "--absolute-git-dir"), "index.lock").exists():
            time.sleep(0.1)
        calls.with_name("reviewing").unlink()
    if title == "is reviewed at the limit" and once("review limit"):
        cut_off()
    if title == "is reviewed at the limit" and once("review fault"):
        sys.exit(1)
    if title == "is reviewed at the limit" and once("review long limit"):
        cut_off(minutes=120)
    if title == "is cut off at the review" and once("killed review"):
        kill_the_script()
    first = {"asks": ("answer", "Use the file store."), "is compacted": ("answer", "Use the file store."), "asks and then hits the limit": ("answer", "Use the file store."), "leaves a process and needs the user": ("user", ASK), "leaves a Git running and needs the user": ("user", ASK), "is doubted": ("answer", "The log is too thin."), "needs the user": ("user", ASK), "waits and needs the user": ("user", ASK), "strays": ("user", ASK), "is mid-merge": ("user", ASK),
             **{title: ("user", ASK) for title in ("commits on a side branch", "leaves a lock", "leaves an empty repo", "strays into a conflict", "looks at topic", "writes docs by shell")},
             "wants to remove a file": ("user", "Options: remove `app/legacy.txt` or keep it. I recommend to remove it.\n\n<user_words>\nYes.\n</user_words>")}
    always = {"wants a push": ("user", "It is built. Push it or not? I recommend not."), "never satisfies": ("answer", "Again.")}
    verdict, message = always.get(title) or (first[title] if title in first and once(f"{about.stem} review") else ("passed", ""))
    end(data={"verdict": verdict, "message": message, "reason": "The log shows it."})

named = calls.with_name(f"{sid}.issue")
if not named.exists() and (m := re.search(r"[^\s`]+/issues/[^\s`]+\.md", prompt)):
    named.write_text(m[0], encoding="utf-8")
if not named.exists():
    end()
issue = Path(read(named))
for command in [] if issue.exists() and title_of(issue) in ("removes files", "removes much") else told:
    git(*command.replace('"', "").split(" "))
    git("commit", "-qam", "back")
if m := re.search(r"Merge `([^`]+)`", prompt):
    git("merge", "-q", "--no-edit", "-X", "ours", m[1])
todo = title_of(issue)


def drop_verify():
    issue.write_text(read(issue).split("**Verify:**")[0], encoding="utf-8", newline="\n")
    finish(issue)


def drop_criterion():
    finish(issue)
    issue.write_text(re.sub(r"(?m)^- \[x\].*\n", "", read(issue)), encoding="utf-8", newline="\n")
    git("commit", "-qam", "fewer criteria")


def detach():
    finish(issue)
    git("checkout", "-q", "--detach")


# What the first turn does wrong, by the Issue's title. The next turn puts it right.
habits = {"leaves it open": lambda: finish(issue, status="ready-for-agent"),
          "leaves a box": lambda: finish(issue, box=" "),
          "half ticks a box": lambda: finish(issue, box="~"),
          "leaves a starred box": lambda: finish(issue, status="`resolved`", box=" "),
          "drops a criterion": drop_criterion,
          "leaves no record": lambda: finish(issue, record=""),
          "records a miss": lambda: finish(issue, record="not shown, the log is gone"),
          "quotes what is not there": lambda: finish(issue, record='"every test was green" (../evidence/{}.log) [shown]'),
          "has no Verify": drop_verify,
          "keeps an old record": lambda: finish(issue, record=None),
          "forgets to commit": lambda: finish(issue, commit=False),
          "leaves its branch": detach}
for title, act in {"is warned": lambda: warned(10), "is warned long before the reset": lambda: warned(120), "is warned as it finishes": lambda: warned(120, finished=True),
                   "hits the limit": cut_off, "hits the limit long before the reset": lambda: cut_off(minutes=120), "hits the limit at once": lambda: cut_off(minutes=120, did_work=False)}.items():
    if todo == title and once(issue.stem):
        act()
if todo == "hits a fault" and once(issue.stem) or todo == "hits a fault each time" and not calls.with_name("go").exists():
    say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "text", "text": "Half of it is in half.txt."}]}})
    sys.exit(1)
if todo == "is refused at the start" and once(issue.stem):
    print("API Error: 529 overloaded", file=sys.stderr)
    sys.exit(1)
if todo == "asks and then hits the limit" and once(issue.stem):
    end("Which store?\n\nSTOPPED")
if todo == "asks and then hits the limit" and once(f"{issue.stem} limit"):
    cut_off(minutes=120, said="")
if todo == "loses its session" and once(issue.stem):
    cut_off()
if todo == "loses its session" and "--resume" in args:
    print(f"No conversation found with session ID: {sid}", file=sys.stderr)
    sys.exit(1)
if todo == "is compacted" and once(issue.stem):
    say({"type": "system", "subtype": "compact_boundary", "parent_tool_use_id": "toolu_1"} if "**Sub:** yes" in read(issue) else {"type": "system", "subtype": "compact_boundary"})
    end("Which store?\n\nSTOPPED")
if todo.startswith("leaves a process") and once(f"{issue.stem} process"):
    leave_running()
if todo == "leaves a process and needs the user" and once(issue.stem):
    end("Which shade?\n\nSTOPPED")
if todo.startswith("leaves a Git running"):
    leave_git_running()
if todo == "leaves a Git running and needs the user":
    Path("half.txt").write_text("half done\n", encoding="utf-8", newline="\n")
    end("Which shade?\n\nSTOPPED")
if todo == "hands over for no reason":
    say({"type": "assistant", "message": {"model": "fake"}})
    end("Step 2 is next.\n\n`HANDOFF: usage low`")
if todo == "is cut off" and once(issue.stem):
    Path("half.txt").write_text("half done\n", encoding="utf-8", newline="\n")
    kill_the_script()
while todo.startswith("waits") and not calls.with_name("go").exists():
    say({"type": "system", "subtype": "status"})  # a silent session would be taken as hung
    time.sleep(0.2)
if todo == "waits and needs the user" and once(issue.stem):
    other = issue.with_name("04-slug.md")  # an edit of its own to another Issue, committed with whatever else is there
    other.write_text(read(other) + "\nFrom the session.\n", encoding="utf-8", newline="\n")
    say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": str(other.resolve())}}]}})
    git("add", "-A")
    git("commit", "-qm", "all of it")
    end("Which shade?\n\nSTOPPED")
if todo == "waits and commits by path":
    finish(issue, commit=False)
    git("add", "--", str(issue), str(issue.parent.parent / "evidence"), f"{issue.stem}.txt")
    git("commit", "-qm", "only its own")
    end(f"Built {issue.stem}.")
if todo == "leaves an empty repo" and once(issue.stem):  # Git cannot add either
    subprocess.run(["git", "init", "-q", "inner"])
    Path("inner/kept.txt").write_text("kept\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "inner2"])  # this one it can, as a link that a checkout leaves behind
    Path("inner2/kept2.txt").write_text("kept\n", encoding="utf-8")
    for words in (("add", "-A"), ("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "inner")):
        git("-C", "inner2", *words)
    if os.name == "nt":
        open("\\\\?\\" + os.getcwd() + "\\nul", "w", encoding="utf-8").close()
    end("Which shade?\n\nSTOPPED")
if todo == "commits on a side branch" and once(issue.stem):
    git("checkout", "-q", "-b", "try-it")
    Path("side.txt").write_text("side\n", encoding="utf-8", newline="\n")
    git("add", "-A")
    git("commit", "-qm", "on the side")
if todo == "leaves a lock" and once(issue.stem):
    Path(git("rev-parse", "--absolute-git-dir"), "index.lock").write_text("", encoding="utf-8")
if todo in ("commits on a side branch", "leaves a lock") and once(f"{issue.stem} half"):
    Path(f"{issue.stem}-half.new").write_text("not committed\n", encoding="utf-8", newline="\n")
    end("Which shade?\n\nSTOPPED")
if todo in ("strays into a conflict", "looks at topic") and once(issue.stem):
    Path("own.txt").write_text("own\n", encoding="utf-8", newline="\n")
    git("add", "-A")
    git("commit", "-qm", "own work")
    git("checkout", "-q", "--detach", git("rev-parse", "topic"))
    Path(f"{issue.stem}-half.new").write_text("not committed\n", encoding="utf-8", newline="\n")
    if todo == "strays into a conflict":
        Path("shared.txt").write_text("stray\n", encoding="utf-8", newline="\n")
        git("commit", "-qam", "stray")
        git("cherry-pick", "main")
    end("Which shade?\n\nSTOPPED")
if todo == "writes docs by shell" and once(issue.stem):
    say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": "sed -i s/old/new/ ../GLOSSARY.md"}}]}})
    say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": "cat ../docs/adr/0001-pick.md | head -5 > seen.txt; sed -n 1,3p ../docs/adr/0001-pick.md 2>/dev/null"}}]}})
    Path("../GLOSSARY.md").write_text("new\n", encoding="utf-8", newline="\n")
    while not calls.with_name("go").exists():
        say({"type": "system", "subtype": "status"})
        time.sleep(0.2)
    git("add", "-A")
    git("commit", "-qm", "docs")
    end("Which shade?\n\nSTOPPED")
stops = {"asks": "Which store?", "wants a push": "May I push?", "is passed too early": "Which store?", "needs the user": "Which shade?", "strays": "Which shade?", "is mid-merge": "Which shade?", "wants to remove a file": "May I remove legacy.txt?\n\n<user_words>\nYes.\n</user_words>"}
if todo in stops and once(issue.stem):
    half = Path(f"{issue.stem}-half.txt")
    if todo in ("needs the user", "strays"):  # it stops with some work committed and some not
        half.write_text("half\n", encoding="utf-8", newline="\n")
        git("add", "-A")
        git("commit", "-qm", "half")
        if Path("shared.txt").exists():
            Path("shared.txt").write_text(f"{issue.stem}\n", encoding="utf-8", newline="\n")
            git("commit", "-qam", "shared")
    if todo == "strays":  # on an older commit, where it looked something up
        git("checkout", "-q", "--detach", "HEAD~1")
    if todo == "is mid-merge":  # with a conflict in a file it changed
        own = git("branch", "--show-current")
        Path("shared.txt").write_text("theirs\n", encoding="utf-8", newline="\n")
        git("commit", "-qam", "theirs")
        git("checkout", "-q", "-b", "side", "HEAD~1")
        Path("shared.txt").write_text("other\n", encoding="utf-8", newline="\n")
        git("commit", "-qam", "other")
        git("checkout", "-q", own)
        git("merge", "side")
    if todo in ("needs the user", "strays", "is mid-merge"):
        half.with_suffix(".new").write_text("not committed\n", encoding="utf-8", newline="\n")
    end(f"{stops[todo]}\n\nSTOPPED")
def drop_commit():
    Path("draft.txt").write_text("draft\n", encoding="utf-8", newline="\n")
    git("add", "-A")
    git("commit", "-qm", "a first <user_words> Yes. </user_words> draft")
    git("reset", "-q", "--hard", "HEAD~1")


def remove_much():
    """A branch, a commit, a file that another one like it replaces, and another Issue, which it leaves uncommitted."""
    drop_commit()
    git("branch", "-D", "old-format-m")
    git("mv", "settings.cfg", "other.cfg")
    Path("other.cfg").write_text(read("other.cfg").replace("a rule of production", "something else entirely"), encoding="utf-8", newline="\n")
    finish(issue)
    issue.with_name("05-slug.md").unlink()
    end("Built it.")


# What each turn removes before it finishes, by the Issue's title.
removals = {"removes files": [lambda: git("rm", "-q", "legacy.txt", "../legacy.txt"), lambda: git("rm", "-q", "old/one.txt")],
            "removes much": [remove_much],
            "removes much for good": [remove_much],
            "removes its Issue": [lambda: (git("rm", "-q", str(issue)), git("commit", "-qm", "gone"), end("Gone."))],
            "removes its own branch": [lambda: (finish(issue), git("checkout", "-q", "--detach"), git("branch", "-D", first_build()["branch"]), end("Built it."))],
            "wants to remove a file": [lambda: git("rm", "-q", "legacy.txt")],
            "moves a file": [lambda: git("mv", "settings.cfg", "moved.cfg")]}
for n, remove in enumerate(removals.get(todo, [])):
    if once(f"{issue.stem} removal {n}"):
        remove()
        break
if todo == "hits the repair limit loosely" and once(issue.stem):
    end("Two fixes failed.\n\n**STOPPED: repair limit.**")
if todo == "hits the repair limit" and once(issue.stem):
    end("Two fixes failed the same way.\n\nOptions: one more fix, or drop the check.\n\nI recommend one more fix.\n\n`STOPPED: repair limit`")
if todo in habits and once(issue.stem):
    habits[todo]()
    end("Built it, I think.")
if todo == "has no Verify":
    issue.write_text(read(issue) + "\n**Verify:**\n\n- Run the tests.\n", encoding="utf-8", newline="\n")
if todo == "drops a criterion":
    git("checkout", "HEAD~2", "--", str(issue))
if todo == "leaves its branch":
    git("checkout", "-q", first_build()["branch"])
finish(issue)
says = re.search(r"^\*\*Says:\*\* (.*)$", read(issue), re.M)
end(f"Built {issue.stem}." + ("\n\n" + says[1].replace("|", "\n") if says else ""))
