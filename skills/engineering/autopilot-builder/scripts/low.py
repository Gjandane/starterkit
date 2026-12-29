"""PostToolUse hook of a session that can hand over. While the flag file exists (autopilot.py
writes it when little of a usage limit is left), tell each agent once to stop."""
import json
import sys
from pathlib import Path

try:
    flag = Path(sys.argv[1])
    call = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    who = call.get("agent_id") or "main"
    if flag.exists() and who not in flag.read_text(encoding="utf-8").split():
        with open(flag, "a", encoding="utf-8") as f:
            f.write(who + "\n")
        if who == "main":
            text = ("From the Autopilot: the usage limit is almost used up. Start no new live run, subagent or edit. "
                    "Let a run in progress end if it needs only a minute or two; otherwise stop it and record it as cut off by the limit. "
                    "Write what you have into the files that record your work, commit only what is complete and checked, and stop what you started. "
                    "Then end your turn. If your whole task is finished, report as usual. If not, your last message is the handoff to a fresh session that has seen nothing else: "
                    "say what is done and where it is recorded, what is half done, the next step, and each choice or problem that bears on it. End it with this as the last line:\n"
                    "HANDOFF: usage low")
        else:
            text = ("From the Autopilot: the usage limit is almost used up. Start nothing new, stop what you started, "
                    "and return now with what you have. Say plainly what is unfinished.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))
except Exception:  # a broken notice must not disturb the session
    pass
