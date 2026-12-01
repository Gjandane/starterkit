#!/usr/bin/env bash
# Tests for scripts/drive-codex.sh through its command line, offline: the
# refusals, the missing-CLI line, and one turn and one resume against a fake
# Codex CLI that records its calls and prints canned --json events.
# Exit 1 on any failure.
# Usage: scripts/test-drive-codex.sh
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DRIVE="${DRIVE:-$HERE/drive-codex.sh}"
BASE="$(mktemp -d)"
trap 'rm -rf "$BASE"' EXIT
# A stand-in user Codex home, and private homes kept inside the temp folder.
export CODEX_HOME="$BASE/user-codex" DRIVE_HOMES="$BASE/homes"
mkdir -p "$CODEX_HOME"
printf 'model = "x"
[windows]
sandbox = "elevated"
' >"$CODEX_HOME/config.toml"
echo '{"tokens":"old"}' >"$CODEX_HOME/auth.json"
CONFIG_BEFORE="$(cat "$CODEX_HOME/config.toml")"

FAILS=0
fail() { echo "FAIL $1: $2"; FAILS=$((FAILS + 1)); }

# Usage with too few arguments.
bash "$DRIVE" >/dev/null 2>&1; [ $? = 2 ] || fail usage "no arguments should exit 2"

# A workdir inside this repo is refused before anything is created.
inside="$HERE/../.drive-codex-test-$$"
out="$(bash "$DRIVE" "$inside" "hi" 2>&1)"; code=$?
[ $code = 1 ] || fail inside "exit $code, want 1"
grep -qF "FAIL workdir must be outside" <<<"$out" || fail inside "no refusal line: $out"
[ ! -e "$inside" ] || { fail inside "created the folder"; rm -rf "$inside"; }

# No Codex CLI found: one line naming where it looked, and no workdir made.
out="$(env -u CODEX_CLI CODEX_APP_PACKAGE=NoSuch.CodexPackage bash "$DRIVE" "$BASE/nocli" "hi" 2>&1)"; code=$?
[ $code = 1 ] || fail nocli "exit $code, want 1"
[ "$(wc -l <<<"$out")" = 1 ] || fail nocli "want one line, got: $out"
grep -qF "FAIL Codex CLI not found" <<<"$out" || fail nocli "no not-found line: $out"
grep -qF "NoSuch.CodexPackage" <<<"$out" || fail nocli "line does not name the app package it looked in: $out"
[ ! -e "$BASE/nocli" ] || fail nocli "created the workdir"

# A CODEX_CLI that does not exist is named in the same line.
out="$(CODEX_CLI="$BASE/missing.exe" bash "$DRIVE" "$BASE/nocli" "hi" 2>&1)"
grep -qF "$BASE/missing.exe" <<<"$out" || fail nocli-env "line does not name CODEX_CLI: $out"

# Fake CLI: records argv and CODEX_HOME, answers plugin calls, prints canned events.
FAKE="$BASE/fake-codex"; CALLS="$BASE/calls.txt"; : >"$CALLS"
cat >"$FAKE" <<EOF
#!/usr/bin/env bash
echo "home=\$CODEX_HOME args=\$*" >>"$CALLS"
[ "\$1" = exec ] && [ -n "\${FAKE_REFRESH:-}" ] && echo '{"tokens":"new"}' >"\$CODEX_HOME/auth.json"
case "\$1 \$2" in "plugin marketplace"|"plugin add") echo ok; exit 0 ;; esac
if [ -n "\${FAKE_FAIL:-}" ]; then
  echo '{"type":"thread.started","thread_id":"t-fail"}'
  echo '{"type":"turn.failed","error":{"message":"model refused"}}'
  exit 1
fi
[ -z "\${FAKE_NOTHREAD:-}" ] && echo '{"type":"thread.started","thread_id":"t-123"}'
[ -n "\${FAKE_RETRY:-}" ] && echo '{"type":"error","message":"stream reconnecting"}'
echo '{"type":"turn.started"}'
echo '{"type":"item.started","item":{"id":"i1","type":"command_execution","command":"ls -la","status":"in_progress"}}'
echo '{"type":"item.completed","item":{"id":"i1","type":"command_execution","command":"ls -la","exit_code":0}}'
echo '{"type":"item.completed","item":{"id":"i2","type":"agent_message","text":"hello from fake"}}'
echo '{"type":"turn.completed","usage":{}}'
EOF
chmod +x "$FAKE"

W="$BASE/fixture"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$W" 'ask $starterkit:guide' 2>&1)"; code=$?
[ $code = 0 ] || fail turn "exit $code: $out"
grep -qF "hello from fake" <<<"$out" || fail turn "agent text not streamed"
grep -qF "> shell ls -la" <<<"$out" || fail turn "command not streamed"
[ "$(tail -n 1 <<<"$out")" = "chat: t-123" ] || fail turn "last line is not the chat id: $(tail -n 1 <<<"$out")"
ls "$W"/.drive/turn-*.jsonl >/dev/null 2>&1 || fail turn "raw log not kept under the fixture"
grep -q 'thread.started' "$W"/.drive/turn-*.jsonl 2>/dev/null || fail turn "raw log lacks the events"
grep -qxF ".drive/" "$W/.git/info/exclude" 2>/dev/null || fail turn ".drive/ not excluded from the fixture's git"
grep -qF "args=plugin marketplace add" "$CALLS" && grep -qF "$(basename "$(cd "$HERE/.." && pwd)")" "$CALLS" || fail turn "did not add this checkout as the marketplace"
grep -q 'args=exec .*ask \$starterkit:guide' "$CALLS" || fail turn "prompt not passed to exec"
home="$(sed -n 's/^home=\([^ ]*\) .*/\1/p' "$CALLS" | head -n 1)"
[ -n "$home" ] || fail turn "CODEX_HOME not set for the CLI"
case "$home" in *.codex|*.codex/|*.codex\\) fail turn "used the user's Codex home: $home" ;; esac

# A token refreshed during a turn is copied back to the user's home.
FAKE_REFRESH=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "refresh" >/dev/null 2>&1
grep -qF '"new"' "$CODEX_HOME/auth.json" || fail auth "refreshed auth.json not copied back"

# Resume passes the chat id to exec resume, in the same private home.
: >"$CALLS"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "and again" t-123 2>&1)"; code=$?
[ $code = 0 ] || fail resume "exit $code: $out"
grep -q 'args=exec resume .*t-123 and again' "$CALLS" || fail resume "did not call exec resume with the id: $(cat "$CALLS")"
[ "$(sed -n 's/^home=\([^ ]*\) .*/\1/p' "$CALLS" | head -n 1)" = "$home" ] || fail resume "resume used another CODEX_HOME"

# A failed turn exits non-zero with a named reason.
out="$(FAKE_FAIL=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "fail please" 2>&1)"; code=$?
[ $code != 0 ] || fail failed "exit 0 on a failed turn"
grep -qF "FAIL turn failed: model refused" <<<"$out" || fail failed "no named reason: $out"
[ "$(tail -n 1 <<<"$out")" = "chat: t-fail" ] || fail failed "last line is not the chat id"

# A recoverable error before turn.completed is shown but does not fail the turn.
out="$(FAKE_RETRY=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "retry" 2>&1)"; code=$?
[ $code = 0 ] || fail retry "exit $code on a completed turn: $out"
grep -qF "! error stream reconnecting" <<<"$out" || fail retry "recoverable error not shown"

# A resume whose events carry no thread id still prints the chat id it was given.
out="$(FAKE_NOTHREAD=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "again" t-123 2>&1)"
[ "$(tail -n 1 <<<"$out")" = "chat: t-123" ] || fail resume-id "last line: $(tail -n 1 <<<"$out")"

# NO_GIT=1 keeps a fixture outside Git on start and on every resume, even one that omits it.
outside_git() { [ ! -e "$1/.git" ] && ! git -C "$1" rev-parse --is-inside-work-tree >/dev/null 2>&1; }
N="$BASE/nogit"; : >"$CALLS"
out="$(NO_GIT=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$N" "remember" 2>&1)"; code=$?
[ $code = 0 ] || fail nogit "exit $code: $out"
[ "$(tail -n 1 <<<"$out")" = "chat: t-123" ] || fail nogit "last line is not the chat id: $(tail -n 1 <<<"$out")"
outside_git "$N" || fail nogit "start turn put the fixture in Git"
nohome="$(sed -n 's/^home=\([^ ]*\) .*/\1/p' "$CALLS" | head -n 1)"
: >"$CALLS"
out="$(NO_GIT=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$N" "recall" t-123 2>&1)"; code=$?
[ $code = 0 ] || fail nogit-resume "exit $code: $out"
grep -q 'args=exec resume .*t-123 recall' "$CALLS" || fail nogit-resume "did not resume the id: $(cat "$CALLS")"
[ "$(sed -n 's/^home=\([^ ]*\) .*/\1/p' "$CALLS" | head -n 1)" = "$nohome" ] || fail nogit-resume "resume used another CODEX_HOME"
outside_git "$N" || fail nogit-resume "resume turn put the fixture in Git"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$N" "recall again" t-123 2>&1)"; code=$?
[ $code = 0 ] || fail nogit-sticky "exit $code: $out"
outside_git "$N" || fail nogit-sticky "a resume without NO_GIT put the fixture in Git"

# NO_GIT=1 refuses a folder that is already in Git, before the CLI runs.
: >"$CALLS"
out="$(NO_GIT=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "hi" 2>&1)"; code=$?
[ $code = 1 ] || fail nogit-repo "exit $code, want 1"
grep -qF "FAIL NO_GIT" <<<"$out" || fail nogit-repo "no refusal line: $out"
grep -q 'args=exec' "$CALLS" && fail nogit-repo "ran the CLI in a Git fixture"

# A second turn waits while another holds the machine-wide turn lock, then takes it.
LOCKDIR="$DRIVE_HOMES/turn.lock"
sleep 4 & HOLD=$!
mkdir -p "$LOCKDIR" && echo "$HOLD" >"$LOCKDIR/pid"
start=$(date +%s)
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "locked" 2>&1)"; code=$?
waited=$(( $(date +%s) - start ))
[ $code = 0 ] || fail lock "exit $code: $out"
grep -qF "waiting for another drive-codex turn" <<<"$out" || fail lock "no waiting line: $out"
[ $waited -ge 3 ] || fail lock "ran after ${waited}s, before the holder finished"
[ ! -e "$LOCKDIR" ] || fail lock "lock left behind"
wait "$HOLD" 2>/dev/null

# A lock whose holder has exited is stale: taken over without waiting.
DEAD="$(bash -c 'echo $$')"
mkdir -p "$LOCKDIR" && echo "$DEAD" >"$LOCKDIR/pid"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "stale" 2>&1)"; code=$?
[ $code = 0 ] || fail stale-lock "exit $code: $out"
grep -qF "waiting for" <<<"$out" && fail stale-lock "waited on a dead holder: $out"
[ ! -e "$LOCKDIR" ] || fail stale-lock "lock left behind"

# A builder prompt on the default sandbox gets the sandbox note.
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$W" 'run $starterkit:builder-spec docs/specs/x.md' 2>&1)"
grep -qF "note: builder and builder-spec need SANDBOX=danger-full-access" <<<"$out" || fail sandbox-note "no note: $out"

[ $FAILS = 0 ] && echo "ok drive-codex" || exit 1
