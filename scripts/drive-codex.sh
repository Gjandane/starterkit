#!/usr/bin/env bash
# Drive one turn of a headless Codex chat with this plugin loaded, for Verify
# steps that need a real skill run in Codex. The Codex counterpart of
# drive-skill.sh: streams text and tool calls as they happen, then prints the
# chat id to pass to the next turn.
# Usage: scripts/drive-codex.sh <workdir> <prompt> [--ref <git-ref>]   first turn
#        scripts/drive-codex.sh <workdir> <prompt> <chat-id>           later turns
#   workdir  scratch folder outside this repo, as /c/... or C:/...; made if missing
#            For a fresh replay use scripts/seed-fixture.sh --from <fixture> <branch> <workdir>.
#   --ref    load the plugin as of that commit, branch or tag; without it, the
#            working tree as it is on disk, uncommitted edits included
#   chat-id  resume that chat (the last line of the previous turn)
# A skill is invoked as $<plugin>:<skill> in the prompt, e.g. $starterkit:guide.
# One turn at a time per machine: parallel Codex turns stall on Windows, so a
# second run waits for the first.
# Env: MODEL and EFFORT (default: this checkout's standard Codex tier), SANDBOX (default
#   workspace-write, which keeps .git read-only: a prompt running builder or
#   builder-spec, which commit and cut worktrees, needs danger-full-access;
#   auto mode refuses that, so hand such a run's command to the user), CODEX_CLI (the Codex binary; else the one inside the
#   Codex desktop app), DRIVE_HOMES (where private Codex homes live), NO_GIT
#   (1 on the first turn keeps the workdir outside Git on every turn; the
#   workdir must not already sit in a Git working tree).
# Each turn's raw --json events are kept in <workdir>/.drive/ for later checks:
# read them with `python scripts/read-drive-log.py <log> [regex]`, or every tool
# call whole with `--calls`. Those events
# omit sub-agents, so Codex's own records of the chat and of every sub-agent it
# spawned (rollout-*.jsonl, with the spawn_agent calls) are copied there too;
# the same reader prints them.
# The first turn copies the plugin's manifests and skills (plugin-copy.sh) and
# every later turn of that chat loads the same copy, so a skill can be edited
# between turns; a new chat picks up the edit.
#
# The run never touches the user's Codex config or installed plugins: each
# workdir gets a private CODEX_HOME (one per workdir, so a resume finds its
# chat) with that copy installed fresh every turn. Only auth.json is
# shared: copied in before the turn, and copied back if Codex refreshed it.
# On Windows that home picks Codex's MXC sandbox, whatever the user's own config
# says, so no turn raises an admin prompt. The older "elevated" sandbox raises one
# for every new home, and each of those setups resets the passwords of the two
# sandbox accounts that all Codex homes on the PC share, the user's own included.
# MXC needs no setup; where Windows lacks it, commands fail instead of falling
# back to the prompt. It stops whatever a command leaves running, so start and
# use a server in one command. A turn in which Codex could start no command ends
# with a FAIL line and exit 1, so a caller stops before starting more runs.
#
# The run may not read this checkout, nor the main checkout when this is a Git
# worktree: the sandbox bounds writes, not reads, so a PreToolUse hook
# (drive-skill-hook.py) refuses any tool call whose input names one, under every
# SANDBOX. The run also gets no OLDPWD or Git ceiling that points there, and a
# workdir inside either is refused. The hook reads only the literal text of a
# call, so a path the call builds (joined pieces, a cd and a relative path, a
# glob, a variable) gets through: this guards .scratch/ against an accidental
# read, it is not a sandbox. Codex's deny-read permission profiles would stop a
# built path too. They are not used: untried under MXC, and the elevated sandbox
# left their deny on the checkout, which locked the user's own Codex out of it.
set -uo pipefail
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$(git -C "$ROOT" rev-parse --show-toplevel 2>/dev/null || echo "$ROOT")"
REPO="$(cd "$REPO" && pwd)"
command -v realpath >/dev/null 2>&1 && REPO="$(realpath -m "$REPO")"
# Folders the run may not read: this checkout and, from a Git worktree, the
# main checkout, whose .scratch/ is just as private.
DENY=("$REPO")
MAIN="$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)"
case "$MAIN" in */.git)
  MAIN="$(cd "${MAIN%/.git}" 2>/dev/null && pwd)" && {
    command -v realpath >/dev/null 2>&1 && MAIN="$(realpath -m "$MAIN")"
    [ "$MAIN" != "$REPO" ] && DENY+=("$MAIN")
  } ;;
esac
. "$HERE/plugin-copy.sh"
. "$HERE/fixture-git.sh"
. "$HERE/tier.sh"

usage() { sed -n '6,7p' "$0"; exit 2; }
CHAT=""; REF=""
case "$#:${3:-}" in
  2:|3:) ;;
  4:--ref) REF="$4"; [ -n "$REF" ] || usage ;;
  3:-*) usage ;;
  3:*) CHAT="$3" ;;
  *) usage ;;
esac
unix() { if command -v cygpath >/dev/null 2>&1; then cygpath -u "$1"; else printf '%s' "$1"; fi; }
native() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else printf '%s' "$1"; fi; }
mixed() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }

# Check the folder before anything else, so a mistyped path never lands in the repo.
WARG="$(unix "$1")"
case "$WARG" in /*) WORK="$WARG" ;; *) WORK="$(pwd)/$WARG" ;; esac
command -v realpath >/dev/null 2>&1 && WORK="$(realpath -m "$WORK")"
for d in "${DENY[@]}"; do case "$WORK/" in "$d"/*) echo "FAIL workdir must be outside $d"; exit 1 ;; esac; done
PROMPT="$2"

# Use the same mapping for both sides of a --ref comparison.
MODEL_NAME="${MODEL:-$(standard_tier "$REPO" "$ROOT" Codex)}"
if [[ ! "$MODEL_NAME" =~ ^[^[:space:]]+$ ]]; then
  echo "FAIL set MODEL or configure the standard Codex tier in $(tier_table "$REPO" "$ROOT")"
  exit 1
fi
EFFORT_LEVEL="${EFFORT:-$(standard_tier "$REPO" "$ROOT" "Codex effort")}"

# Codex desktop ships its CLI inside the app, off PATH. Look there, never on PATH.
CLI=""
if [ -n "${CODEX_CLI:-}" ]; then
  [ -x "$(unix "$CODEX_CLI")" ] && CLI="$(unix "$CODEX_CLI")"
  LOOKED="CODEX_CLI ($CODEX_CLI)"
else
  PKG="${CODEX_APP_PACKAGE:-OpenAI.Codex}"; MAC="/Applications/Codex.app/Contents/Resources/codex"
  LOOKED="the $PKG app package (app/resources/codex.exe) and $MAC"
  if command -v powershell.exe >/dev/null 2>&1; then
    LOC="$(powershell.exe -NoProfile -Command "(Get-AppxPackage -Name '$PKG' | Select-Object -First 1).InstallLocation" 2>/dev/null | tr -d '\r')"
    [ -n "$LOC" ] && [ -x "$(unix "$LOC")/app/resources/codex.exe" ] && CLI="$(unix "$LOC")/app/resources/codex.exe"
  fi
  [ -z "$CLI" ] && [ -x "$MAC" ] && CLI="$MAC"
fi
[ -n "$CLI" ] || { echo "FAIL Codex CLI not found: looked in $LOOKED"; exit 1; }
# First interpreter that runs: on Windows, python3 can be a Store stub that only prints a hint.
PY=""; for c in python3 python; do "$c" -c "" >/dev/null 2>&1 && { PY="$c"; break; }; done
[ -n "$PY" ] || { echo "FAIL python not found"; exit 1; }

mkdir -p "$WORK" || exit 1
WORK="$(cd "$WORK" && pwd)"
prepare_fixture_git "$WORK" || exit 1
mkdir -p "$WORK/.drive"
# The plugin version this chat loads: a new copy on the first turn, the recorded
# one on a resume. An unknown ref or an unrecorded chat stops here, before any CLI call.
if [ -n "$CHAT" ]; then COPY="$(find_plugin_copy "$WORK" "$CHAT")"; else COPY="$(take_plugin_copy "$ROOT" "$REF")"; fi   || exit 1
STAMP="$(date +%Y%m%d-%H%M%S)"; LOG="$WORK/.drive/turn-$STAMP.jsonl"; ERR="$WORK/.drive/turn-$STAMP.stderr"

# Private home, outside the workdir so the agent never sees the copied token.
USER_HOME="$(unix "${CODEX_HOME:-$HOME/.codex}")"
HOMES="$(unix "${DRIVE_HOMES:-${TMPDIR:-/tmp}/starterkit-drive-codex}")"
PRIVATE_HOME="$HOMES/$(printf '%s' "$WORK" | cksum | cut -d' ' -f1)"
mkdir -p "$PRIVATE_HOME" || exit 1

# Machine-wide turn lock (a directory, so taking it is atomic). A lock whose
# holder has exited is stale and taken over.
LOCK="$HOMES/turn.lock"; SAID=""
until mkdir "$LOCK" 2>/dev/null; do
  HOLDER="$(cat "$LOCK/pid" 2>/dev/null)"
  if [ -n "$HOLDER" ] && ! kill -0 "$HOLDER" 2>/dev/null; then rm -rf "$LOCK"; continue; fi
  [ -n "$SAID" ] || { echo "waiting for another drive-codex turn (pid ${HOLDER:-unknown}) to finish"; SAID=1; }
  sleep 2
done
echo $$ >"$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT
manifest_name() { "$PY" -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["name"])' "$(native "$1")"; }
PLUGIN="$(manifest_name "$COPY/.claude-plugin/plugin.json")" || { echo "FAIL cannot read $COPY/.claude-plugin/plugin.json"; exit 1; }
MARKET="$(manifest_name "$COPY/.claude-plugin/marketplace.json")" || { echo "FAIL cannot read $COPY/.claude-plugin/marketplace.json"; exit 1; }

# Config written fresh each turn: the Windows sandbox (Codex blocks shell commands
# on Windows without one; see the header for why MXC), a PreToolUse hook on every
# tool that refuses a call naming a folder in DENY (drive-skill-hook.py, as drive-skill.sh uses it;
# a bare interpreter name first, so cmd, PowerShell and sh all run it), then the
# plugin copy as the only marketplace.
HOOK_CMD="$PY \"$(mixed "$HERE/drive-skill-hook.py")\""
for d in "${DENY[@]}"; do HOOK_CMD+=" \"$(mixed "$d")\""; done
{ printf '[windows]\nsandbox = "mxc"\n'
  printf '\n[[hooks.PreToolUse]]\n\n[[hooks.PreToolUse.hooks]]\ntype = "command"\ntimeout = 30\ncommand = '
  "$PY" -c 'import json, sys; print(json.dumps(sys.argv[1]))' "$HOOK_CMD"
} >"$PRIVATE_HOME/config.toml" || { echo "FAIL could not write $PRIVATE_HOME/config.toml"; exit 1; }
rm -rf "$PRIVATE_HOME/plugins/cache/$MARKET"
export CODEX_HOME="$(native "$PRIVATE_HOME")"
"$CLI" plugin marketplace add "$(native "$COPY")" >"$ERR" 2>&1 \
  && "$CLI" plugin add "$PLUGIN@$MARKET" >>"$ERR" 2>&1 \
  || { echo "FAIL could not install $COPY into the private Codex home: $(tail -n 1 "$ERR")"; exit 1; }

AUTH_IN=""
if [ -f "$USER_HOME/auth.json" ]; then cp "$USER_HOME/auth.json" "$PRIVATE_HOME/auth.json"; AUTH_IN="$(cksum <"$PRIVATE_HOME/auth.json")"; fi

case "$PROMPT" in *starterkit:builder*)
  [ -n "${SANDBOX:-}" ] || echo "note: builder and builder-spec need SANDBOX=danger-full-access to commit and cut worktrees" ;;
esac
# The driver writes the hook itself, so it runs without Codex's stored hook trust.
ARGS=(--json --skip-git-repo-check -m "$MODEL_NAME" -c "sandbox_mode=\"${SANDBOX:-workspace-write}\""
  --dangerously-bypass-hook-trust)
[ -n "$EFFORT_LEVEL" ] && ARGS+=(-c "model_reasoning_effort=\"$EFFORT_LEVEL\"")
if [ -n "$CHAT" ]; then ARGS=(exec resume "${ARGS[@]}" "$CHAT" "$PROMPT")
else ARGS=(exec "${ARGS[@]}" -C "$(native "$WORK")" "$PROMPT"); fi

(cd "$WORK" && env -u OLDPWD -u GIT_CEILING_DIRECTORIES "$CLI" "${ARGS[@]}" </dev/null 2>"$ERR") | tee "$LOG" | "$PY" -u -c '
import json, os, re, sys
chat, done, reason, unstarted, ran = sys.argv[2] or None, False, None, None, False
def say(s):
    print(s, flush=True)
for line in sys.stdin:
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    t = ev.get("type")
    item = ev.get("item") or {}
    kind = item.get("type")
    if t == "thread.started":
        chat = ev.get("thread_id")
        # Record the copy at the first event, so a turn cut short can still be resumed.
        if chat:
            with open(sys.argv[3] + chat, "w", encoding="utf-8") as f:
                f.write(sys.argv[4])
    elif t == "item.completed" and kind == "agent_message":
        say(item.get("text", ""))
    elif t == "item.completed" and kind == "command_execution":
        # A sandbox that cannot start fails every command this way, yet the turn still
        # completes. One command that ran, whatever it exited with, proves it can.
        out = str(item.get("aggregated_output", ""))
        if item.get("exit_code") == -1 and out.startswith("Failed to create unified exec process"):
            unstarted = out
        elif item.get("exit_code") is not None:
            ran = True
    elif t == "item.started" and kind == "command_execution":
        say("> shell " + str(item.get("command", ""))[:160])
    elif t == "item.started" and kind not in (None, "reasoning", "agent_message"):
        say("> " + kind + " " + json.dumps({k: v for k, v in item.items() if k not in ("id", "type")})[:160])
    elif t == "turn.completed":
        done = True
    elif t == "turn.failed":
        reason = "turn failed: " + str((ev.get("error") or {}).get("message"))
    elif t == "error":
        # Codex also reports recoverable errors (a retried stream); only a turn without turn.completed fails.
        say("! error " + str(ev.get("message")))
        reason = reason or str(ev.get("message"))
if reason and (not done or reason.startswith("turn failed")):
    say("FAIL " + reason)
    if os.getenv("DRIVE_CASES") == "1" and re.search(r"(usage|spend|rate) limit|quota exceeded|insufficient_quota", reason, re.I):
        open(os.path.join(os.path.dirname(sys.argv[1]), "quota"), "a").close()
code = 0 if done and not (reason or "").startswith("turn failed") else 1
if unstarted and not ran:
    say("FAIL turn ended with no command run, because Codex could not start one: " + unstarted[:400])
    code = 3
open(sys.argv[1], "w").write(str(chat))
sys.exit(code)
'  "$(native "$WORK/.drive/turn-$STAMP.chat")" "$CHAT" "$(native "$WORK/.drive/copy-")" "$COPY"
PIPE=( "${PIPESTATUS[@]}" ); CODEX_STATUS="${PIPE[0]}"; STREAM_STATUS="${PIPE[2]}"
# Codex exits non-zero on a failed turn; a crash before any event names stderr.
# The stream exits 3 when it has already named the cause.
if [ "$CODEX_STATUS" != 0 ] && [ "$STREAM_STATUS" = 0 ]; then
  echo "FAIL codex exited $CODEX_STATUS: $(grep -v '^Reading additional input' "$ERR" | tail -n 1)"
elif [ "$STREAM_STATUS" != 0 ] && [ "$STREAM_STATUS" != 3 ] && ! grep -q '"turn.failed"\|"type":"error"' "$LOG"; then
  echo "FAIL turn ended without turn.completed: $(grep -v '^Reading additional input' "$ERR" | tail -n 1)"
fi

# Codex's own records of this chat and of every sub-agent it spawned, found by
# the parent thread each record names, copied beside the turn log.
CHAT_ID="$(cat "$WORK/.drive/turn-$STAMP.chat" 2>/dev/null)"
if [ -n "$CHAT_ID" ] && [ "$CHAT_ID" != None ] && [ -d "$PRIVATE_HOME/sessions" ]; then
  "$PY" -c '
import glob, json, os, shutil, sys
sessions, chat, dest = sys.argv[1:4]
threads = {}
for path in glob.glob(os.path.join(sessions, "**", "rollout-*.jsonl"), recursive=True):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "session_meta":
                meta = ev.get("payload") or {}
                threads[path] = (meta.get("id"), meta.get("parent_thread_id"))
                break
keep, grew = {chat}, True
while grew:
    grew = False
    for ident, parent in threads.values():
        if parent in keep and ident not in keep:
            keep.add(ident)
            grew = True
for path, (ident, _) in threads.items():
    if ident in keep:
        shutil.copy2(path, os.path.join(dest, os.path.basename(path)))
' "$(native "$PRIVATE_HOME/sessions")" "$CHAT_ID" "$(native "$WORK/.drive")" \
    || echo "note: could not copy the Codex session records for $CHAT_ID"
fi

# Codex rotates tokens on refresh; hand a refreshed one back so the user stays signed in.
if [ -n "$AUTH_IN" ] && [ -f "$PRIVATE_HOME/auth.json" ] && [ "$(cksum <"$PRIVATE_HOME/auth.json")" != "$AUTH_IN" ]; then
  cp "$PRIVATE_HOME/auth.json" "$USER_HOME/auth.json"
fi

echo "log: $LOG"
echo "chat: $(cat "$WORK/.drive/turn-$STAMP.chat" 2>/dev/null)"
[ "$CODEX_STATUS" = 0 ] && [ "$STREAM_STATUS" = 0 ]
