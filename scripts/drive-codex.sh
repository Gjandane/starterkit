#!/usr/bin/env bash
# Drive one turn of a headless Codex chat with this plugin loaded, for Verify
# steps that need a real skill run in Codex. The Codex counterpart of
# drive-skill.sh: streams text and tool calls as they happen, then prints the
# chat id to pass to the next turn.
# Usage: scripts/drive-codex.sh <workdir> <prompt> [chat-id]
#   workdir  scratch folder outside this repo, as /c/... or C:/...; made if missing
#   chat-id  resume that chat (the last line of the previous turn)
# A skill is invoked as $<plugin>:<skill> in the prompt, e.g. $starterkit:guide.
# One turn at a time per machine: parallel Codex turns stall on Windows, so a
# second run waits for the first.
# Env: MODEL (default gpt-6.1-sol, the standard tier), SANDBOX (default
#   workspace-write, which keeps .git read-only: a prompt running builder or
#   builder-spec, which commit and cut worktrees, needs danger-full-access;
#   auto mode refuses that, so hand such a run's command to the user), CODEX_CLI (the Codex binary; else the one inside the
#   Codex desktop app), DRIVE_HOMES (where private Codex homes live), NO_GIT
#   (1 on the first turn keeps the workdir outside Git on every turn; the
#   workdir must not already sit in a Git working tree).
# Each turn's raw --json events are kept in <workdir>/.drive/ for later checks.
# Every turn loads this checkout's skills as they are on disk, uncommitted edits
# included: edit a skill under test only after its last driven turn.
#
# The run never touches the user's Codex config or installed plugins: each
# workdir gets a private CODEX_HOME (one per workdir, so a resume finds its
# chat) with this checkout installed fresh every turn. Only auth.json is
# shared: copied in before the turn, and copied back if Codex refreshed it.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$(git -C "$ROOT" rev-parse --show-toplevel 2>/dev/null || echo "$ROOT")"
REPO="$(cd "$REPO" && pwd)"

[ $# -ge 2 ] || { sed -n '6,8p' "$0"; exit 2; }
unix() { if command -v cygpath >/dev/null 2>&1; then cygpath -u "$1"; else printf '%s' "$1"; fi; }
native() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else printf '%s' "$1"; fi; }

# Check the folder before anything else, so a mistyped path never lands in the repo.
WARG="$(unix "$1")"
case "$WARG" in /*) WORK="$WARG" ;; *) WORK="$(pwd)/$WARG" ;; esac
command -v realpath >/dev/null 2>&1 && WORK="$(realpath -m "$WORK")"
case "$WORK/" in "$REPO"/*) echo "FAIL workdir must be outside $REPO"; exit 1 ;; esac
PROMPT="$2"; CHAT="${3:-}"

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
# A fixture started with NO_GIT=1 stays outside Git on every later turn, flag or not.
if [ "${NO_GIT:-}" = 1 ] && [ ! -f "$WORK/.drive/no-git" ]; then
  git -C "$WORK" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    && { echo "FAIL NO_GIT=1 but $WORK is already inside a Git working tree"; exit 1; }
  mkdir -p "$WORK/.drive" && : >"$WORK/.drive/no-git"
fi
if [ ! -f "$WORK/.drive/no-git" ]; then
  [ -d "$WORK/.git" ] || git -C "$WORK" init -q
  grep -qxF ".drive/" "$WORK/.git/info/exclude" 2>/dev/null || echo ".drive/" >>"$WORK/.git/info/exclude"
fi
mkdir -p "$WORK/.drive"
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
PLUGIN="$(manifest_name "$ROOT/.claude-plugin/plugin.json")" || { echo "FAIL cannot read $ROOT/.claude-plugin/plugin.json"; exit 1; }
MARKET="$(manifest_name "$ROOT/.claude-plugin/marketplace.json")" || { echo "FAIL cannot read $ROOT/.claude-plugin/marketplace.json"; exit 1; }

# Config written fresh each turn: the user's [windows] table (Codex blocks shell
# commands on Windows without it), then this checkout as the only marketplace.
awk '/^\[/{keep=($0=="[windows]")} keep' "$USER_HOME/config.toml" 2>/dev/null >"$PRIVATE_HOME/config.toml"
rm -rf "$PRIVATE_HOME/plugins/cache/$MARKET"
export CODEX_HOME="$(native "$PRIVATE_HOME")"
"$CLI" plugin marketplace add "$(native "$ROOT")" >"$ERR" 2>&1 \
  && "$CLI" plugin add "$PLUGIN@$MARKET" >>"$ERR" 2>&1 \
  || { echo "FAIL could not install $ROOT into the private Codex home: $(tail -n 1 "$ERR")"; exit 1; }

AUTH_IN=""
if [ -f "$USER_HOME/auth.json" ]; then cp "$USER_HOME/auth.json" "$PRIVATE_HOME/auth.json"; AUTH_IN="$(cksum <"$PRIVATE_HOME/auth.json")"; fi

case "$PROMPT" in *starterkit:builder*)
  [ -n "${SANDBOX:-}" ] || echo "note: builder and builder-spec need SANDBOX=danger-full-access to commit and cut worktrees" ;;
esac
ARGS=(--json --skip-git-repo-check -m "${MODEL:-gpt-6.1-sol}" -c "sandbox_mode=\"${SANDBOX:-workspace-write}\"")
if [ -n "$CHAT" ]; then ARGS=(exec resume "${ARGS[@]}" "$CHAT" "$PROMPT")
else ARGS=(exec "${ARGS[@]}" -C "$(native "$WORK")" "$PROMPT"); fi

(cd "$WORK" && "$CLI" "${ARGS[@]}" </dev/null 2>"$ERR") | tee "$LOG" | "$PY" -u -c '
import json, sys
chat, done, reason = sys.argv[2] or None, False, None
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
    elif t == "item.completed" and kind == "agent_message":
        say(item.get("text", ""))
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
code = 0 if done and not (reason or "").startswith("turn failed") else 1
open(sys.argv[1], "w").write(str(chat))
sys.exit(code)
'  "$(native "$WORK/.drive/turn-$STAMP.chat")" "$CHAT"
PIPE=( "${PIPESTATUS[@]}" ); CODEX_STATUS="${PIPE[0]}"; STREAM_STATUS="${PIPE[2]}"
# Codex exits non-zero on a failed turn; a crash before any event names stderr.
if [ "$CODEX_STATUS" != 0 ] && [ "$STREAM_STATUS" = 0 ]; then
  echo "FAIL codex exited $CODEX_STATUS: $(grep -v '^Reading additional input' "$ERR" | tail -n 1)"
elif [ "$STREAM_STATUS" != 0 ] && ! grep -q '"turn.failed"\|"type":"error"' "$LOG"; then
  echo "FAIL turn ended without turn.completed: $(grep -v '^Reading additional input' "$ERR" | tail -n 1)"
fi

# Codex rotates tokens on refresh; hand a refreshed one back so the user stays signed in.
if [ -n "$AUTH_IN" ] && [ -f "$PRIVATE_HOME/auth.json" ] && [ "$(cksum <"$PRIVATE_HOME/auth.json")" != "$AUTH_IN" ]; then
  cp "$PRIVATE_HOME/auth.json" "$USER_HOME/auth.json"
fi

echo "log: $LOG"
echo "chat: $(cat "$WORK/.drive/turn-$STAMP.chat" 2>/dev/null)"
[ "$CODEX_STATUS" = 0 ] && [ "$STREAM_STATUS" = 0 ]
