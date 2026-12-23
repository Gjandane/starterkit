"""PreToolUse hook that scripts/drive-skill.sh (with --settings) and
scripts/drive-codex.sh (in the private Codex config) hand a driven run:
refuse any tool call, shell included, whose input names one of the folders given
as arguments (the source checkout). It matches every spelling Windows and Git
Bash accept for the same folder: C:\\ or C:/ or /c/ or /cygdrive/c/, mixed or
doubled slashes, any case, ~ or $HOME or %USERPROFILE% for the home folder,
quotes or escaped spaces inside the path.
It also rejects shell redirections and file edits to fixed names directly
under /tmp, where parallel fixture runs can overwrite each other's probes.
It reads only the literal text of the call, so a path the call builds gets
through: a cd followed by a relative path, a glob, a variable, or code that
joins pieces. It guards against an accidental read; it is not a sandbox.
Usage, as the hook's command: python scripts/drive-skill-hook.py <folder>...
Reads the hook event (JSON) on stdin. Prints a deny decision, or nothing to let
the call run. An error inside this script, or no folder given, refuses the call;
an interpreter that cannot start does not, and the CLI then runs the call.
"""
import json
import os
import re
import sys

TAG = "drive-skill guard"
SHARED_FILE = r"/tmp/[\w.-]+(?=\s|[;&|<>)]|$)"


def canon(text, home):
    """Lowercase text with one spelling for every path: /c/users/..., no quotes."""
    t = text.replace("\\ ", " ")
    t = re.sub(r"[\"']", "", t)
    t = t.replace("\\", "/").lower()
    t = re.sub(r"\$\{home\}|\$home(?!\w)|%userprofile%|\$env:userprofile(?!\w)", home, t)
    t = re.sub(r"(?<![\w.~-])~(?=/|\s|$)", home, t)
    t = re.sub(r"/{2,}", "/", t)
    t = re.sub(r"/(?:cygdrive|mnt)/([a-z])(?=/|\s|$)", r"/\1", t)
    return re.sub(r"(?<![\w.-])([a-z]):(?:/|(?=\s|$))", r"/\1/", t)


def strings(value):
    """Every string inside a JSON value."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def refusal(why):
    return json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": TAG + ": " + why}})


def decide(event, folders):
    """A refusal for the event, or None to let the call run."""
    home = canon(os.path.expanduser("~"), "").rstrip("/")
    denied = [canon(f, home).rstrip("/") for f in folders]
    if not denied or not all(denied):
        return refusal("no folder to guard was given, so every call is refused")
    inputs = event.get("tool_input") or {}
    for s in strings(inputs):
        t = canon(s, home)
        if (("command" in inputs or "cmd" in inputs) and re.search(r">+\s*" + SHARED_FILE, t)
                or event.get("tool_name") in ("Write", "Edit") and s == inputs.get("file_path")
                and re.fullmatch(SHARED_FILE, t)):
            return refusal("shared /tmp filename: use a fresh fixture-local probe folder (mktemp -d .probes.XXXXXX)")
        for d in denied:
            if re.search(re.escape(d) + r"(?![\w.-])", t):
                return refusal("this run may not touch the source checkout")
    return None


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
        out = decide(event, sys.argv[1:])
    except Exception as e:  # an error here must not let the call run
        out = refusal("hook error, call refused: " + type(e).__name__)
    if out:
        print(out)


main()
