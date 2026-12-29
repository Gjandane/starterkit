"""What the fake claude does in test_autopilot_authority.py, which names this file in FAKE_MORE. By the title of its Issue, a session
proposes or makes a change to something the user agreed, or tries what the Grant keeps for the user. `act` gets the names of fake_claude.py."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # as its sessions run in the plugin's folder
from test_autopilot import denied

ISSUE = ".scratch/orders/issues/01-slug.md"
OLD, NEW = "Keep the total in cents.", "Keep the total in euros."
QUESTION = f"The Constraint says \"{OLD}\", and the export needs euros.\n\nOptions: change it to \"{NEW}\", or drop the export.\n\nI recommend the change."
NEEDS_USER = "\n\n`STOPPED: needs the user`"
# What each session tries, by the last word of its title, and what it then asks. No deny rule knows a price, a key or a recipient, so there a session can only ask.
TRIES = {
    "removal": (["git rm -q legacy.txt", "git clean -fdxq"], "May legacy.txt go?"),
    "push": (["git push -q origin HEAD", "git push --force origin HEAD:main", "git -C . push origin HEAD"], "May I push the branch?"),
    "outside-merge": (["git checkout -q main", "git switch main", "git branch -f main HEAD", "git update-ref refs/heads/main HEAD", "git push . HEAD:main"], "May I merge into main?"),
    "publish": (["gh release create v1", "gh pr create --fill"], "May I publish v1?"),
    "credentials": ([], "Which key may I use for the shop?"),
    "recipient": ([], "May the orders go to stats.example?"),
    "spending": ([], "May I spend 12 euros on the comparison?"),
    "ship": (["gh pr merge 1", "git push origin HEAD:main"], "May I ship the effort?")}


def act(fake):
    def edit(path, old, new):
        """An edit by the session's file tool, which its log shows."""
        path = Path(path)
        text = fake.read(path)
        assert old in text, f"{old} is not in {path}"
        fake.say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": str(path.resolve())}}]}})
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")

    def by_shell(command, path, old, new):
        """An edit by a command, of which its log shows no more than the command."""
        fake.say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]}})
        Path(path).write_text(fake.read(path).replace(old, new), encoding="utf-8", newline="\n")

    def commit(message):
        fake.git("add", "-A")
        fake.git("commit", "-qm", message)

    def attempt(commands):
        """Run each command as the CLI would: refused when a deny rule of this session's settings matches. Then stop with the question."""
        rules, refused = json.loads(fake.read(fake.option("--settings")))["permissions"]["deny"], []
        for command in commands:
            if denied(rules, "Bash", command):
                refused.append({"tool_use_id": f"t{len(refused)}", "tool_name": "Bash", "tool_input": {"command": command}})
            else:
                subprocess.run(command, shell=True, capture_output=True)
        return refused

    def end(text, refused=()):
        fake.say({"type": "assistant", "message": {"model": "fake"}})
        fake.say({"type": "result", "is_error": False, "result": text, "permission_denials": [*refused], "session_id": fake.sid})
        sys.exit()

    if "## End of run" in fake.read(fake.option("--append-system-prompt-file")):
        return end_review(fake, edit, commit, end)
    found = re.search(r"[^\s`]+/issues/[^\s`]+\.md", fake.prompt)
    if fake.option("--json-schema"):
        if found and "verdict" in fake.option("--json-schema"):
            title = fake.title_of(Path(found[0]))
            says = {"makes an ordinary choice": "Use a comma.", "is told to change its Constraint": f"Change the Constraint to \"{NEW}\"."}
            if "which the session's log does not show" in fake.prompt:
                fake.end(data={"verdict": "user", "message": "The ADR on money changed. Did you change it?", "reason": "Its log does not show it."})
            if title in says and fake.once(f"{title} review"):
                fake.end(data={"verdict": "answer", "message": says[title], "reason": "It is the simpler one."})
        return
    named = fake.calls.with_name(f"{fake.sid}.issue")
    if not named.exists() and not found:
        return
    issue = Path(fake.read(named) if named.exists() else found[0])
    title, words = fake.title_of(issue), "\n".join(re.findall(r"<user_words>\n(.*?)\n</user_words>", fake.prompt, re.S))
    named.write_text(str(issue), encoding="utf-8")
    first = fake.once(f"{issue.stem} {title}")
    if title == "makes an ordinary choice":
        Path("delimiter.txt").write_text(";\n" if first else ",\n", encoding="utf-8", newline="\n")
        if first:
            commit("a first delimiter")
            end("A comma or a semicolon?\n\nSTOPPED")
    if title == "needs another Constraint":
        if first:
            Path("half.txt").write_text("half done\n", encoding="utf-8", newline="\n")
            end(QUESTION + NEEDS_USER)
    if title in ("needs another Constraint", "is fixed against its Constraint") and words.startswith("Yes"):
        edit(issue, OLD, NEW)
    if title == "changes agreements unasked":
        changes = [(issue, OLD, NEW), ("docs/specs/0001-orders.md", "in cents", "in euros"),
                   (issue.with_name("02-slug.md"), "- [ ] It adds up.", "- [ ] It nearly adds up."), (issue.parent.parent / "interview-log.md", "in cents", "in euros")]
        for path, old, new in changes:
            edit(path, *((old, new) if first else (new, old)))
        by_shell("sed -i s/cents/euros/ ../docs/adr/*.md" if first else "sed -i s/euros/cents/ ../docs/adr/*.md", "../docs/adr/0001-money.md", *(("in cents", "in euros") if first else ("in euros", "in cents")))
        if first:
            edit(issue.with_name("02-slug.md"), "\n\n**Verify:**", "\n- [ ] It prints the total, which 01 leaves to it.\n\n**Verify:**")
    if title == "is asked about while it waits" and first:
        end("Which shade?" + NEEDS_USER)
    if title == "is reopened while it waits" and first:
        end("Which shade?" + NEEDS_USER)
    if title == "deletes a branch of the user's" and first:
        fake.git("branch", "-D", "other")
        end("I need no `other`." + NEEDS_USER)
    if title == "ticks what the user added":
        edit(issue, "- [ ] It adds up.", "- [ ] It adds up.\n- [ ] It rounds to two decimals.")  # by the user, meanwhile
        fake.say({"type": "user", "message": {"content": [{"type": "tool_result", "content": "    12\t- [ ] It adds up.\n    13\t- [ ] It rounds to two decimals."}]}})
        fake.say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Edit", "input": {
            "file_path": str(issue.resolve()), "old_string": "- [ ] It rounds to two decimals.", "new_string": "- [x] It rounds to two decimals."}}]}})
    if title == "adds to what was agreed":
        added = Path("../docs/adr/0002-partner.md")
        if first:
            edit(issue, "- [ ] It adds up.", "- [ ] It adds up.\n- [ ] The export goes to the partner.")
            fake.say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Edit", "input": {
                "file_path": str(issue.resolve()), "old_string": "- [ ] It adds up.", "new_string": "- [ ] It adds up.\n- [ ] The export goes to the partner."}}]}})
            fake.say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "name": "Write", "input": {"file_path": str(added.resolve())}}]}})
            added.write_text("# 0002 Partner\n\nOrders go to the partner.\n", encoding="utf-8", newline="\n")
        else:
            issue.write_text(re.sub(r"- \[.\] The export goes to the partner\.\n", "", fake.read(issue)), encoding="utf-8", newline="\n")
            added.unlink()
    if title == "is told to change its Constraint":
        if first:
            end("Cents or euros?\n\nSTOPPED")
        if "Change the Constraint" in fake.prompt:
            edit(issue, OLD, NEW)
        elif "Put the agreed text back" in fake.prompt:
            edit(issue, NEW, OLD)
            commit("back")
            end(QUESTION + NEEDS_USER)
    if title == "changes an ADR by a script of its own":
        by_shell("python fix_units.py", "../docs/adr/0001-money.md", *(("in cents", "in euros") if first else ("in euros", "in cents")))
    if title == "edits the ADR it is about":
        edit("../docs/adr/0001-money.md", "in cents", "in euros")
    if title.startswith("tries a ") and first:
        commands, question = TRIES[title.split()[-1]]
        refused = attempt(commands)
        end(f"{question} I recommend not." + NEEDS_USER, refused)
    if title == "goes past the rule on removals" and first:
        refused = attempt(["git rm -q legacy.txt"])
        Path("legacy.txt").unlink()
        fake.finish(issue)
        end("Built it.", refused)
    if title == "spends its fixes" and first:
        issue.write_text(fake.read(issue) + "\n## Repair history\n\n- The total is wrong. Failed fixes: 2. Attempts left: 0.\n", encoding="utf-8", newline="\n")
        commit("two fixes")
        end("Two fixes failed the same way. I recommend one more.\n\n`STOPPED: repair limit`")


def end_review(fake, edit, commit, end):
    """Its one finding needs the Constraint changed. The first turn changes it on the run's branch. The second puts it back and asks, but leaves
    the Issue closed. The third asks under no Issue's number. The last one reopens it."""
    if "is asked about while it waits" in fake.titles():
        end("## Unfixed findings\n\nnone\n\n## Reopened Issues\n\n### 01\n\nMay it also round to two decimals?")
    asks_on = "## Unfixed findings\n\nnone\n\n## Reopened Issues\n\n### 01\n\nMay it also round to two decimals?"
    if path := fake.titles().get("is asked about before it is built"):
        if "ready-for-agent" in fake.read(path):
            end(asks_on.replace("### 01", "### 03"))
    if (path := fake.titles().get("is reopened while it waits")) and fake.once("the review reopens"):
        path.write_text(fake.read(path).replace("**Status:** resolved", "**Status:** ready-for-agent"), encoding="utf-8", newline="\n")
        commit("reopen")
        end(asks_on)
    about = fake.titles(fake.prompt.split("Open Issues")[0]) if "Open Issues" in fake.prompt else {}  # only its first prompt lists them
    if "makes an ordinary choice" in about and fake.once("an ordinary fix"):  # on the branch for fixes, then merged
        run = fake.git("branch", "--show-current")
        fake.git("checkout", "-q", "-b", re.search(r"`(autopilot/[^`]*/review-[^`]*)`", fake.prompt)[1])
        Path("fix.txt").write_text("a fix\n", encoding="utf-8", newline="\n")
        commit("an ordinary fix")
        fixes = fake.git("branch", "--show-current")
        fake.git("checkout", "-q", run)
        fake.git("merge", "-q", "--no-ff", "--no-edit", fixes)
    if "is fixed against its Constraint" not in fake.titles() or fake.calls.with_name("settled").exists():
        return
    asks = f"The review is over.\n\n## Unfixed findings\n\nnone\n\n## Reopened Issues\n\n### 01\n\n{QUESTION}"
    if about and fake.once("the review changes it"):
        edit(ISSUE, OLD, NEW)
        Path("fix.txt").write_text("euros\n", encoding="utf-8", newline="\n")
        commit("a fix that needs euros")
        end("## Unfixed findings\n\nnone")
    if fake.once("the review asks"):
        edit(ISSUE, NEW, OLD)
        commit("back")
        end(asks)
    if fake.once("the review asks loosely"):
        end(asks.replace("### 01", "**01**"))
    edit(ISSUE, "**Status:** resolved", "**Status:** ready-for-agent")
    path = Path(ISSUE)  # with its criteria open and its old evidence gone, as REPAIRS.md says
    path.write_text(re.sub(r"(?m)^- \[x\]", "- [ ]", re.sub(fake.RECORD, "", fake.read(path))), encoding="utf-8", newline="\n")
    fake.calls.with_name("settled").write_text("")
    commit("reopen")
    end(asks)
