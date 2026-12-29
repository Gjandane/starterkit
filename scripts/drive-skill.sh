#!/usr/bin/env bash
# Drive one turn of a headless Claude Code session with this plugin loaded, for
# Verify steps that need a real skill run. Prints the prompt on one line, streams
# text and tool calls as they happen, then prints the session id to pass to the
# next turn.
# Usage: scripts/drive-skill.sh <workdir> <prompt> [--ref <git-ref>]   first turn
#        scripts/drive-skill.sh <workdir> <prompt> <session-id>        later turns
#   workdir     scratch folder outside this repo, as /c/... or C:/...; made if missing
#               For a fresh replay use scripts/seed-fixture.sh --from <fixture> <branch> <workdir>.
#   --ref       load the plugin as of that commit, branch or tag; without it, the
#               working tree as it is on disk, uncommitted edits included
#   session-id  resume that session (the "session:" line of the previous turn)
# Env: MODEL and EFFORT (default: this checkout's standard Claude Code tier), TOOLS (space-separated preapprovals), NO_GIT
#   (1 on the first turn keeps the workdir outside Git on every turn; the
#   workdir must not already sit in a Git working tree).
#   READ_ONLY_REVIEW=1 overrides TOOLS for this turn. Require Read alone
#   and no MCP servers in the CLI startup record before accepting the review.
# Each turn's raw stream-json is kept in <workdir>/.drive/ for later checks:
# read it with `python scripts/read-drive-log.py <log> [regex]`, every tool call
# whole with `--calls`, the final report with `--last`, or the files the run
# opened with `--files`. For several cases at once, use scripts/drive-cases.sh.
# The first turn copies the plugin's manifests and skills (plugin-copy.sh) and
# every later turn of that session loads the same copy, so a skill can be edited
# between turns; a new session picks up the edit. The user's own settings,
# CLAUDE.md and installed plugins stay out of the run; the workdir's still apply.
# The run may not touch this checkout, nor the main checkout when this is a Git
# worktree: deny rules keep the file tools out whatever TOOLS allows, and the
# drive-skill-hook.py hook refuses any call, Bash included, whose input names
# one. The run also gets no OLDPWD or Git ceiling that points there. The hook
# reads only the literal text of a call, so a path the call builds (a cd and a
# relative path, a glob, a variable, code that joins pieces) gets through: this
# guards .scratch/ against an accidental read, it is not a sandbox.
# A case's prompt invokes its skill by name (/starterkit:<skill>). A prompt that
# names none rarely loads the skill here (spec 0008: prototype in 1 run of 9,
# diagnosing-bugs in 1 of 2), so a driven case tests what a loaded skill does;
# whether a description triggers its skill stays unproven.
set -uo pipefail
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$(git -C "$ROOT" rev-parse --show-toplevel 2>/dev/null || echo "$ROOT")"
REPO="$(cd "$REPO" && pwd)"
mixed() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
# Folders the run may not touch: this checkout and, from a Git worktree, the
# main checkout, whose .scratch/ is just as private.
DENY=("$REPO")
MAIN="$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)"
case "$MAIN" in */.git) MAIN="$(cd "${MAIN%/.git}" 2>/dev/null && pwd)" && [ "$MAIN" != "$REPO" ] && DENY+=("$MAIN") ;; esac
. "$HERE/plugin-copy.sh"
. "$HERE/fixture-git.sh"
. "$HERE/tier.sh"

usage() { sed -n '6,11p' "$0"; exit 2; }
SID=""; REF=""
case "$#:${3:-}" in
  2:|3:) ;;
  4:--ref) REF="$4"; [ -n "$REF" ] || usage ;;
  3:-*) usage ;;
  3:*) SID="$3" ;;
  *) usage ;;
esac
command -v claude >/dev/null 2>&1 || { echo "FAIL claude CLI not found"; exit 1; }
# First interpreter that runs: on Windows, python3 can be a Store stub that only prints a hint.
PY=""; for c in python3 python; do "$c" -c "" >/dev/null 2>&1 && { PY="$c"; break; }; done
[ -n "$PY" ] || { echo "FAIL python not found"; exit 1; }

# Check the folder before creating it, so a mistyped path never lands in the repo.
# On Windows, turn C:/... or C:\... into /c/... first, or it reads as relative.
WARG="$1"; command -v cygpath >/dev/null 2>&1 && WARG="$(cygpath -u "$1")"
case "$WARG" in /*) WORK="$WARG" ;; *) WORK="$(pwd)/$WARG" ;; esac
for d in "${DENY[@]}"; do case "$WORK/" in "$d"/*) echo "FAIL workdir must be outside $d"; exit 1 ;; esac; done
mkdir -p "$WORK" || exit 1
WORK="$(cd "$WORK" && pwd)"; PROMPT="$2"
prepare_fixture_git "$WORK" || exit 1

if [ -n "$SID" ]; then COPY="$(find_plugin_copy "$WORK" "$SID")"; else COPY="$(take_plugin_copy "$ROOT" "$REF")"; fi || exit 1

# Deny rules (//c/Users/... on Windows) outrank the allowed tools; the hook,
# passed with --settings so it runs beside the workdir's settings, covers the rest.
RULES=(); HOOK=("$PY" "$(mixed "$HERE/drive-skill-hook.py")")
for d in "${DENY[@]}"; do
  m="$(mixed "$d")"
  case "$m" in ?:/*) r="//$(printf %s "${m%%:*}" | tr 'A-Z' 'a-z')/${m#?:/}" ;; *) r="/$m" ;; esac
  for t in Read Edit Write Glob Grep; do RULES+=("$t($r/**)"); done
  HOOK+=("$m")
done
SETTINGS="$("$PY" -c 'import json, sys
cmd = " ".join("\"%s\"" % a for a in sys.argv[1:])
sys.stdout.write(json.dumps({"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": cmd}]}]}}))' "${HOOK[@]}")" || exit 1

MODEL_NAME="${MODEL:-$(standard_tier "$REPO" "$ROOT" "Claude Code")}"
[[ "$MODEL_NAME" =~ ^[^[:space:]]+$ ]] \
  || { echo "FAIL set MODEL or configure the standard Claude Code tier in $(tier_table "$REPO" "$ROOT")"; exit 1; }
EFFORT_LEVEL="${EFFORT:-$(standard_tier "$REPO" "$ROOT" "Claude Code effort")}"

ARGS=()
if [ "${READ_ONLY_REVIEW:-0}" = 1 ]; then
  TOOLS=Read
  ARGS+=(--strict-mcp-config --tools Read)
fi
ARGS+=(--plugin-dir "$COPY" --add-dir "$COPY" --setting-sources project,local -p "$PROMPT"
  --model "$MODEL_NAME" --permission-mode acceptEdits
  --allowedTools "${TOOLS:-Read Write Edit Glob Grep WebSearch WebFetch Agent Bash}"
  --disallowedTools "${RULES[@]}" --settings "$SETTINGS"
  --output-format stream-json --verbose)
[ -n "$EFFORT_LEVEL" ] && ARGS+=(--effort "$EFFORT_LEVEL")
[ -n "$SID" ] && ARGS+=(--resume "$SID")

mkdir -p "$WORK/.drive"
LOG="$WORK/.drive/turn-$(date +%Y%m%d-%H%M%S).jsonl"
# A saved output shows what the user typed as well as the reply.
TYPED="${PROMPT//$'\r'/}"; printf 'prompt: %s\n' "${TYPED//$'\n'/ }"

(cd "$WORK" && env -u OLDPWD -u GIT_CEILING_DIRECTORIES claude "${ARGS[@]}" </dev/null) | tee "$LOG" | "$PY" -u -c '
import json, os, re, sys
code, kept = 0, None
review = sys.argv[3] == "1"
initialized = completed = False
for line in sys.stdin:
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    if os.getenv("DRIVE_CASES") == "1":
        info = ev.get("rate_limit_info") or {}
        windows = [info, *(info.get("unifiedWindows") or {}).values()]
        limited = ev.get("type") == "rate_limit_event" and any(
            w.get("status") == "rejected" or (w.get("utilization") or 0) >= 0.99
            for w in windows if isinstance(w, dict))
        if limited or (ev.get("is_error") and re.search(r"(usage|spend|rate) limit|quota exceeded", str(ev.get("result")), re.I)):
            open(os.path.join(os.path.dirname(sys.argv[1]), "quota"), "a").close()
    if review and ev.get("type") == "system" and ev.get("subtype") == "init":
        initialized = True
        if ev.get("tools") != ["Read"] or ev.get("mcp_servers") != []:
            print("FAIL review inventory: expected Read alone and no MCP servers", flush=True)
            code = 1
    # Record the copy at the first event, so a turn cut short can still be resumed.
    if ev.get("session_id") not in (None, kept):
        kept = ev["session_id"]
        with open(sys.argv[1] + kept, "w", encoding="utf-8") as f:
            f.write(sys.argv[2])
    if ev.get("type") == "assistant" and not ev.get("parent_tool_use_id"):
        message = ev.get("message")
        if not isinstance(message, dict):
            continue
        for c in message.get("content") or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "text":
                print(c["text"], flush=True)
            elif c.get("type") == "tool_use":
                arg = json.dumps(c.get("input", {}))[:160]
                print("> " + c.get("name", "?") + " " + arg, flush=True)
    elif ev.get("type") == "result":
        completed = True
        for d in ev.get("permission_denials") or []:
            print("DENIED " + d.get("tool_name", "?"), flush=True)
        if ev.get("is_error"):
            print("FAIL turn ended in error: " + str(ev.get("subtype")), flush=True)
            code = 1
        print("session: " + str(ev.get("session_id")), flush=True)
if review and not initialized:
    sys.exit("FAIL review inventory: missing startup record")
if not completed:
    sys.exit("FAIL missing final result")
sys.exit(code)
' "$WORK/.drive/copy-" "$COPY" "${READ_ONLY_REVIEW:-0}"
STATUS=$?
echo "log: $LOG"
exit $STATUS
