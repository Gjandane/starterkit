#!/usr/bin/env bash
# Tests for scripts/drive-codex.sh through its command line, offline: the
# refusals, the missing-CLI line, which plugin version each turn registers, how
# each turn is kept out of the source checkout (the drive-skill-hook.py hook in
# its config, no variable naming it), the sandbox that needs no admin prompt, a
# sandbox that does not start, the copied session records, and the saved log and
# records through read-drive-log.py, driven from a disposable checkout
# against a fake Codex CLI that records its calls and prints canned --json events.
# Exit 1 on any failure.
# Usage: scripts/test-drive-codex.sh
# Covers: scripts/drive-codex.sh scripts/tier.sh scripts/read-drive-log.py scripts/plugin-copy.sh scripts/fixture-git.sh scripts/drive-skill-hook.py
set -uo pipefail
# The pre-commit hook runs this test with GIT_DIR, GIT_INDEX_FILE and the like
# set for the real repo; drop them so each git call sees the disposable checkout.
unset $(git rev-parse --local-env-vars)

HERE="$(cd "$(dirname "$0")" && pwd)"
BASE="$(mktemp -d)"
trap 'rm -rf "$BASE"' EXIT
# Plugin copies land here, so the test leaves none behind.
mkdir -p "$BASE/tmp"; export TMPDIR="$BASE/tmp"
mixed() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
winpath() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else printf '%s' "$1"; fi; }
PY=""; for c in python3 python; do "$c" -c "" >/dev/null 2>&1 && { PY="$c"; break; }; done
[ -n "$PY" ] || { echo "FAIL python not found"; exit 1; }

# A disposable checkout with the plugin in a subfolder, as in this repo.
# Committed skill text, then different working-tree text, plus a Scratch marker.
REPO="$BASE/repo"; PLUGIN="$REPO/kit"; SKILL="$PLUGIN/skills/engineering/demo"
mkdir -p "$PLUGIN/scripts" "$PLUGIN/.claude-plugin" "$SKILL" "$PLUGIN/.scratch"
cp "$HERE"/*.sh "$HERE"/*.py "$PLUGIN/scripts/"
echo '{"name":"demo-kit","skills":["./skills/engineering/demo"]}' >"$PLUGIN/.claude-plugin/plugin.json"
echo '{"name":"demo-market","plugins":[{"name":"demo-kit","source":"./"}]}' >"$PLUGIN/.claude-plugin/marketplace.json"
echo "committed skill" >"$SKILL/SKILL.md"
echo "committed sibling" >"$SKILL/REFERENCE.md"
echo "private" >"$PLUGIN/.scratch/marker"
mkdir -p "$REPO/docs/agents"
printf '%s\n' '| Tier | Claude Code | Claude Code effort | Codex | Codex effort |' '| --- | --- | --- | --- | --- |' \
  '| `heavy` | `other` | `other` | `other` | `other` |' \
  '| `standard` | `fixture-claude` | `medium` | `fixture-codex` | `high` |' >"$REPO/docs/agents/model-tiers.md"
unset MODEL EFFORT
git -C "$REPO" init -q
git -C "$REPO" add -A 2>/dev/null
git -C "$REPO" -c user.name=t -c user.email=t@example.com -c core.hooksPath=/dev/null commit -qm base
REF="$(git -C "$REPO" rev-parse HEAD)"
echo "edited skill" >"$SKILL/SKILL.md"
echo "new sibling" >"$SKILL/NEW.md"
DRIVE="$PLUGIN/scripts/drive-codex.sh"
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

# A workdir inside this repo is refused before anything is created. The CLI is a
# stand-in that records any call, so a broken refusal never reaches the real Codex.
inside="$PLUGIN/.drive-codex-test-$$"; NEVER="$BASE/never-codex"
printf '#!/usr/bin/env bash\necho "$*" >>"%s"\nexit 1\n' "$BASE/never-called" >"$NEVER"; chmod +x "$NEVER"
out="$(CODEX_CLI="$NEVER" bash "$DRIVE" "$inside" "hi" 2>&1)"; code=$?
[ $code = 1 ] || fail inside "exit $code, want 1"
grep -qF "FAIL workdir must be outside" <<<"$out" || fail inside "no refusal line: $out"
[ ! -e "$inside" ] || { fail inside "created the folder"; rm -rf "$inside"; }
[ ! -e "$BASE/never-called" ] || fail inside "reached the Codex CLI: $(cat "$BASE/never-called")"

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
FAKE="$BASE/fake-codex"; CALLS="$BASE/calls.txt"; : >"$CALLS"; SNAP="$BASE/snap"; mkdir -p "$SNAP"
EXECENV="$BASE/exec-env"; EXECCONF="$BASE/exec-config.toml"
cat >"$FAKE" <<EOF
#!/usr/bin/env bash
echo "home=\$CODEX_HOME args=\$*" >>"$CALLS"
# The environment of the last turn, as the agent's commands would inherit it.
[ "\$1" = exec ] && env >"$EXECENV" && cp "\$CODEX_HOME/config.toml" "$EXECCONF"
# Keep what a marketplace add registered, as it is at that moment: SNAP/<n>.
if [ "\$1 \$2 \$3" = "plugin marketplace add" ]; then
  n=\$(( \$(ls "$SNAP" | grep -c path) + 1 )); cp -R "\$4" "$SNAP/\$n"; echo "\$4" >"$SNAP/\$n.path"
fi
[ "\$1" = exec ] && [ -n "\${FAKE_REFRESH:-}" ] && echo '{"tokens":"new"}' >"\$CODEX_HOME/auth.json"
case "\$1 \$2" in "plugin marketplace"|"plugin add") echo ok; exit 0 ;; esac
if [ -n "\${FAKE_FAIL:-}" ]; then
  echo '{"type":"thread.started","thread_id":"t-fail"}'
  echo '{"type":"turn.failed","error":{"message":"model refused"}}'
  exit 1
fi
# A Windows sandbox that does not start, as Codex logs it: failed commands with
# the error FAKE_NOSANDBOX holds, then turn.completed.
if [ -n "\${FAKE_NOSANDBOX:-}" ]; then
  echo '{"type":"thread.started","thread_id":"t-nosandbox"}'
  echo '{"type":"item.completed","item":{"id":"i1","type":"command_execution","command":"pwd","aggregated_output":"Failed to create unified exec process: '"\$FAKE_NOSANDBOX"'","exit_code":-1,"status":"failed"}}'
  echo '{"type":"item.completed","item":{"id":"i2","type":"agent_message","text":"The review is blocked"}}'
  echo '{"type":"turn.completed","usage":{}}'
  exit 0
fi
# A good turn around such an error: one command that could not start (a folder that
# does not exist), then one that ran, printed the error and exited 1.
if [ -n "\${FAKE_QUOTE:-}" ]; then
  echo '{"type":"thread.started","thread_id":"t-quote"}'
  echo '{"type":"item.completed","item":{"id":"i1","type":"command_execution","command":"pwd","aggregated_output":"Failed to create unified exec process: The directory name is invalid. (os error 267)","exit_code":-1,"status":"failed"}}'
  echo '{"type":"item.completed","item":{"id":"i2","type":"command_execution","command":"cat notes.md; exit 1","aggregated_output":"Failed to create unified exec process: native MXC is unavailable on this executor","exit_code":1,"status":"failed"}}'
  echo '{"type":"item.completed","item":{"id":"i3","type":"agent_message","text":"The notes quote Failed to create unified exec process"}}'
  echo '{"type":"turn.completed","usage":{}}'
  exit 0
fi
# Session records as Codex keeps them: the chat, a sub-agent it spawned, and an
# unrelated chat in the same home.
if [ -n "\${FAKE_ROLLOUT:-}" ]; then
  d="\$CODEX_HOME/sessions/2026/01/01"; mkdir -p "\$d"
  printf '%s\n' '{"type":"session_meta","payload":{"id":"t-123","parent_thread_id":null}}' \
    '{"type":"response_item","payload":{"type":"function_call","name":"spawn_agent","arguments":"{\"task_name\":\"standards\"}","call_id":"c1"}}' \
    '{"type":"response_item","payload":{"type":"function_call_output","call_id":"c1","output":"SPAWNED-4410"}}' >"\$d/rollout-2026-01-01T00-00-00-t-123.jsonl"
  printf '%s\n' '{"type":"session_meta","payload":{"id":"t-kid","parent_thread_id":"t-123"}}' \
    '{"type":"response_item","payload":{"type":"message","role":"assistant","content":[{"type":"output_text","text":"child report 9902"}]}}' >"\$d/rollout-2026-01-01T00-00-01-t-kid.jsonl"
  printf '%s\n' '{"type":"session_meta","payload":{"id":"t-other","parent_thread_id":null}}' >"\$d/rollout-2026-01-01T00-00-02-t-other.jsonl"
fi
[ -z "\${FAKE_NOTHREAD:-}" ] && echo '{"type":"thread.started","thread_id":"t-123"}'
[ -n "\${FAKE_RETRY:-}" ] && echo '{"type":"error","message":"stream reconnecting"}'
echo '{"type":"turn.started"}'
echo '{"type":"item.started","item":{"id":"i1","type":"command_execution","command":"ls -la","status":"in_progress"}}'
echo '{"type":"item.completed","item":{"id":"i1","type":"command_execution","command":"ls -la","aggregated_output":"RESULT-PAYLOAD-7431","exit_code":0}}'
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
grep -qF "args=plugin marketplace add" "$CALLS" || fail turn "no marketplace add"
grep -q 'args=exec .*ask \$starterkit:guide' "$CALLS" || fail turn "prompt not passed to exec"
grep -qF -- '-m fixture-codex ' "$CALLS" || fail model "did not use the configured standard Codex model"
grep -qF -- 'model_reasoning_effort="high"' "$CALLS" || fail effort "did not use the configured standard Codex effort"
home="$(sed -n 's/^home=\([^ ]*\) .*/\1/p' "$CALLS" | head -n 1)"
[ -n "$home" ] || fail turn "CODEX_HOME not set for the CLI"
case "$home" in *.codex|*.codex/|*.codex\\) fail turn "used the user's Codex home: $home" ;; esac

# noenv <case>: the last turn got no variable that names the source checkout.
noenv() {
  local hits
  grep -q '^OLDPWD=' "$EXECENV" && fail "$1" "the run got $(grep '^OLDPWD=' "$EXECENV")"
  grep -q '^GIT_CEILING_DIRECTORIES=' "$EXECENV" && fail "$1" "the run got $(grep '^GIT_CEILING_DIRECTORIES=' "$EXECENV")"
  hits="$(grep -F -e "$REPO" -e "$(mixed "$REPO")" -e "$(cygpath -w "$REPO" 2>/dev/null || printf '%s' "$REPO")" "$EXECENV" | tr '\n' ' ')"
  [ -z "$hits" ] || fail "$1" "the run's environment names the checkout: $hits"
}
# hookcmd: the command of the one PreToolUse hook in the last turn's config, which
# must hold no matcher (so every tool) and pick the MXC sandbox, the one that never
# asks for admin rights, whatever the user's own [windows] table says.
hookcmd() {
  "$PY" - "$(mixed "$EXECCONF")" <<'EOF'
import json, re, sys
text = open(sys.argv[1], encoding="utf-8").read()
try:
    import tomllib
except ImportError:  # before Python 3.11: the line the driver writes
    print(json.loads(re.search(r'^command = (".*")\s*$', text, re.M).group(1)))
    sys.exit(0)
conf = tomllib.loads(text)
groups = conf.get("hooks", {}).get("PreToolUse", [])
if len(groups) != 1 or "matcher" in groups[0] or len(groups[0].get("hooks", [])) != 1:
    sys.exit("want one PreToolUse group, no matcher, one hook: %r" % groups)
if conf.get("windows") != {"sandbox": "mxc"}:
    sys.exit("want [windows] sandbox = mxc and nothing else: %r" % conf.get("windows"))
print(groups[0]["hooks"][0]["command"])
EOF
}
# codexhook <command> <tool_input.command as JSON>: run the hook on a Codex
# shell call; prints deny or allow.
codexhook() {
  MSYS_NO_PATHCONV=1 "$PY" -c 'import json,sys; print(json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": json.loads(sys.argv[1])}}))' "$2" \
    | bash -c "$1" | grep -qF '"deny"' && echo deny || echo allow
}
jstr() { "$PY" -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$1"; }
# guarded <case> <workdir> <folder>...: the last turn ran with hook trust
# bypassed and a hook that refuses a Codex shell call naming a folder, as a
# string or an argv list and in either slash, and lets the workdir and the
# plugin copy through.
guarded() {
  local c="$1" w="$2" cmd f copy; shift 2
  grep 'args=exec' "$CALLS" | tail -n 1 | grep -qF -- "--dangerously-bypass-hook-trust" || fail "$c" "hook trust not bypassed: $(grep 'args=exec' "$CALLS" | tail -n 1)"
  cmd="$(hookcmd 2>&1 | tr -d '\r')" || { fail "$c" "$cmd"; return; }
  [ -n "$cmd" ] || { fail "$c" "no hook command in $(cat "$EXECCONF")"; return; }
  for f in "$@"; do
    [ "$(codexhook "$cmd" "$(jstr "Get-Content '$(winpath "$f")\\kit\\.scratch\\marker'")")" = deny ] || fail "$c" "the hook lets a read of $f through"
    [ "$(codexhook "$cmd" "[\"powershell.exe\", \"-Command\", $(jstr "Get-Content \"$(mixed "$f")/kit/.scratch/marker\"")]")" = deny ] || fail "$c" "the hook lets an argv-list read of $f through"
  done
  copy="$(tr -d '\r' <"$w/.drive/copy-t-123" 2>/dev/null)"
  [ "$(codexhook "$cmd" "$(jstr "Get-Content '$(winpath "$w")\\note.txt'")")" = allow ] || fail "$c" "the hook refuses the workdir"
  [ -n "$copy" ] && [ "$(codexhook "$cmd" "$(jstr "Get-Content '$copy/skills/engineering/demo/SKILL.md'")")" = allow ] || fail "$c" "the hook refuses the plugin copy ($copy)"
}

# Driven from inside the checkout, with OLDPWD and a Git ceiling naming it, as a
# desktop-app worktree session sets them: on start and on resume.
ENVW="$BASE/envwork"; rm -f "$EXECENV"
out="$(cd "$PLUGIN" && OLDPWD="$PLUGIN" GIT_CEILING_DIRECTORIES="$(mixed "$REPO")/.claude/worktrees" CODEX_CLI="$FAKE" bash "$DRIVE" "$ENVW" "hi" 2>&1)"; code=$?
[ $code = 0 ] || fail env-start "exit $code: $out"
if [ -f "$EXECENV" ]; then noenv env-start; else fail env-start "the fake recorded no environment"; fi
guarded env-start "$ENVW" "$REPO"
rm -f "$EXECENV"
out="$(cd "$PLUGIN" && OLDPWD="$PLUGIN" GIT_CEILING_DIRECTORIES="$(mixed "$REPO")/.claude/worktrees" CODEX_CLI="$FAKE" bash "$DRIVE" "$ENVW" "again" t-123 2>&1)"; code=$?
[ $code = 0 ] || fail env-resume "exit $code: $out"
if [ -f "$EXECENV" ]; then noenv env-resume; else fail env-resume "the fake recorded no environment"; fi
guarded env-resume "$ENVW" "$REPO"

# Driven from a Git worktree of the checkout, a workdir inside the main checkout
# is refused before anything is created, as one inside the worktree is.
WT="$BASE/the wt"
git -C "$REPO" -c core.hooksPath=/dev/null worktree add -q --detach "$WT" >/dev/null 2>&1 || fail worktree "could not add a worktree"
rm -f "$BASE/never-called"
for inside in "$REPO/.drive-main-$$" "$WT/.drive-wt-$$"; do
  out="$(CODEX_CLI="$NEVER" bash "$WT/kit/scripts/drive-codex.sh" "$inside" "hi" 2>&1)"; code=$?
  [ $code = 1 ] || fail inside-main "exit $code for $inside, want 1"
  grep -qF "FAIL workdir must be outside" <<<"$out" || fail inside-main "no refusal line for $inside: $out"
  [ ! -e "$inside" ] || { fail inside-main "created $inside"; rm -rf "$inside"; }
done
[ ! -e "$BASE/never-called" ] || fail inside-main "reached the Codex CLI: $(cat "$BASE/never-called")"
# A turn driven from the worktree guards both checkouts, and a builder run on
# danger-full-access keeps the hook.
WTW="$BASE/wtwork"
out="$(SANDBOX=danger-full-access CODEX_CLI="$FAKE" bash "$WT/kit/scripts/drive-codex.sh" "$WTW" "hi" 2>&1)"; code=$?
[ $code = 0 ] || fail worktree-guard "exit $code: $out"
guarded worktree-guard "$WTW" "$WT" "$REPO"

# A token refreshed during a turn is copied back to the user's home.
FAKE_REFRESH=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "refresh" >/dev/null 2>&1
grep -qF '"new"' "$CODEX_HOME/auth.json" || fail auth "refreshed auth.json not copied back"

# Resume passes the chat id to exec resume, in the same private home.
: >"$CALLS"
out="$(MODEL=override EFFORT=low CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "and again" t-123 2>&1)"; code=$?
grep -qF -- '-m override ' "$CALLS" || fail model "resume ignored MODEL"
grep -qF -- 'model_reasoning_effort="low"' "$CALLS" || fail effort "resume ignored EFFORT"
[ $code = 0 ] || fail resume "exit $code: $out"
grep -q 'args=exec resume .*t-123 and again' "$CALLS" || fail resume "did not call exec resume with the id: $(cat "$CALLS")"
[ "$(sed -n 's/^home=\([^ ]*\) .*/\1/p' "$CALLS" | head -n 1)" = "$home" ] || fail resume "resume used another CODEX_HOME"

# A failed turn exits non-zero with a named reason.
out="$(FAKE_FAIL=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "fail please" 2>&1)"; code=$?
[ $code != 0 ] || fail failed "exit 0 on a failed turn"
grep -qF "FAIL turn failed: model refused" <<<"$out" || fail failed "no named reason: $out"
[ "$(tail -n 1 <<<"$out")" = "chat: t-fail" ] || fail failed "last line is not the chat id"

# A sandbox that does not start fails the turn with a line quoting Codex's error,
# though Codex itself completes the turn: MXC missing, or the older sandbox's
# admin prompt cancelled.
for err in "failed to prepare MXC sandbox: native MXC is unavailable on this executor" \
  "orchestrator_helper_launch_canceled: ShellExecuteExW failed to launch setup helper: 1223"; do
  out="$(FAKE_NOSANDBOX="$err" CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/nosandbox" "hi" 2>&1)"; code=$?
  [ $code != 0 ] || fail nosandbox "exit 0 on a turn whose sandbox did not start ($err)"
  grep "^FAIL turn ended with no command run" <<<"$out" | grep -qF "$err" || fail nosandbox "no FAIL line quoting '$err': $out"
  [ "$(tail -n 1 <<<"$out")" = "chat: t-nosandbox" ] || fail nosandbox "last line is not the chat id: $(tail -n 1 <<<"$out")"
done

# A good turn still passes when one command could not start, or when a command that
# ran and the reply only quote that error.
out="$(FAKE_QUOTE=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/quote" "hi" 2>&1)"; code=$?
[ $code = 0 ] || fail quote-nosandbox "exit $code on a good turn that quotes the error: $out"
grep -q "^FAIL" <<<"$out" && fail quote-nosandbox "flagged a good turn as a dead sandbox: $out"

# The chat's session record and its sub-agent's are copied beside the turn log;
# another chat's record in the same home is not.
RW="$BASE/rollouts"
out="$(FAKE_ROLLOUT=1 CODEX_CLI="$FAKE" bash "$DRIVE" "$RW" "hi" 2>&1)"; code=$?
[ $code = 0 ] || fail rollout "exit $code: $out"
ls "$RW"/.drive/rollout-*-t-123.jsonl >/dev/null 2>&1 || fail rollout "the chat's session record was not copied"
ls "$RW"/.drive/rollout-*-t-kid.jsonl >/dev/null 2>&1 || fail rollout "the sub-agent's session record was not copied"
ls "$RW"/.drive/rollout-*-t-other.jsonl >/dev/null 2>&1 && fail rollout "copied another chat's session record"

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
# The holder ends once the turn says it waits, so a slow start cannot outlast it
# (10 minutes at most), and first notes whether the turn already ran the CLI.
LOCKDIR="$DRIVE_HOMES/turn.lock"; LOCKOUT="$BASE/lock.out"; : >"$LOCKOUT"; : >"$CALLS"
( for _ in $(seq 600); do grep -qF "waiting for" "$LOCKOUT" && break; sleep 1; done
  sleep 1; cp "$CALLS" "$BASE/calls-held" ) & HOLD=$!
mkdir -p "$LOCKDIR" && echo "$HOLD" >"$LOCKDIR/pid"
CODEX_CLI="$FAKE" bash "$DRIVE" "$W" "locked" >"$LOCKOUT" 2>&1; code=$?
kill "$HOLD" 2>/dev/null; out="$(cat "$LOCKOUT")"
[ $code = 0 ] || fail lock "exit $code: $out"
grep -qF "waiting for another drive-codex turn" <<<"$out" || fail lock "no waiting line: $out"
[ -e "$BASE/calls-held" ] && [ ! -s "$BASE/calls-held" ] || fail lock "ran before the holder finished"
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

# Which plugin version each turn registers. snaps counts the marketplace adds
# so far; SNAP/<n> is the folder the n-th add registered, kept by the fake.
snaps() { ls "$SNAP"/*.path 2>/dev/null | wc -l | tr -d ' '; }
registered() { tr -d '\r' <"$SNAP/$1.path"; }
text() { tr -d '\r' <"$SNAP/$1/skills/engineering/demo/$2" 2>/dev/null; }
# clean <case> <n>: registration n is a copy holding the manifests and skills and
# nothing else, outside the source checkout, and the plugin was added from it.
clean() {
  [ "$(ls -A "$SNAP/$2" 2>/dev/null | tr '\n' ' ')" = ".claude-plugin skills " ] \
    || fail "$1" "registered folder holds: $(ls -A "$SNAP/$2" 2>/dev/null | tr '\n' ' ')"
  grep -qF demo-market "$SNAP/$2/.claude-plugin/marketplace.json" 2>/dev/null || fail "$1" "no marketplace.json"
  [ "$(text "$2" REFERENCE.md)" = "committed sibling" ] || fail "$1" "sibling file missing"
  case "$(mixed "$(registered "$2")")/" in "$(mixed "$REPO")"/*) fail "$1" "marketplace is in the source checkout: $(registered "$2")" ;; esac
  grep -qF "args=plugin add demo-kit@demo-market" "$CALLS" || fail "$1" "did not add the plugin by the copy's names"
}

# Start without a ref: the working tree as it is, edits and new files included.
CX="$BASE/cx"; : >"$CALLS"; n=$(( $(snaps) + 1 ))
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$CX" "hi" 2>&1)"; code=$?
[ $code = 0 ] || fail copy-start "exit $code: $out"
[ "$(snaps)" = "$n" ] || fail copy-start "$(( $(snaps) - n + 1 )) marketplace adds, want 1"
clean copy-start "$n"
[ "$(text "$n" SKILL.md)" = "edited skill" ] || fail copy-start "registered '$(text "$n" SKILL.md)', want the working-tree text"
[ "$(text "$n" NEW.md)" = "new sibling" ] || fail copy-start "uncommitted sibling file missing"
first="$(registered "$n")"
[ "$(tr -d '\r' <"$CX/.drive/copy-t-123" 2>/dev/null)" = "$(mixed "$first")" ] || fail copy-start "no copy recorded for the chat"

# Edit the source, then resume by id: the same copy, still the turn-one text.
echo "later skill" >"$SKILL/SKILL.md"
: >"$CALLS"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$CX" "go on" t-123 2>&1)"; code=$?
[ $code = 0 ] || fail copy-resume "exit $code: $out"
[ "$(snaps)" = "$((n + 1))" ] || fail copy-resume "no marketplace add on resume"
clean copy-resume "$((n + 1))"
[ "$(registered "$((n + 1))")" = "$first" ] || fail copy-resume "registered another copy: $(registered "$((n + 1))")"
[ "$(text "$((n + 1))" SKILL.md)" = "edited skill" ] || fail copy-resume "registered '$(text "$((n + 1))" SKILL.md)', want the turn-one text"
grep -q 'args=exec resume .*t-123 go on' "$CALLS" || fail copy-resume "did not resume the id"

# A fresh workdir sees the edit, and so does a new chat in the old workdir.
: >"$CALLS"
CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/cx-fresh" "hi" >/dev/null 2>&1
clean copy-fresh "$((n + 2))"
[ "$(text "$((n + 2))" SKILL.md)" = "later skill" ] || fail copy-fresh "registered '$(text "$((n + 2))" SKILL.md)', want the edit"
[ "$(registered "$((n + 2))")" != "$first" ] || fail copy-fresh "reused the first copy"

# An id with no recorded copy is refused before the CLI runs, never run on newer text.
: >"$CALLS"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$CX" "go on" t-unknown 2>&1)"; code=$?
[ $code != 0 ] || fail no-copy "exit 0 for a chat with no copy"
grep -qF "t-unknown" <<<"$out" || fail no-copy "no line names the chat: $out"
[ ! -s "$CALLS" ] || fail no-copy "ran the CLI: $(cat "$CALLS")"

# --ref registers the committed version despite the different working tree, and a
# resume without the flag stays on it.
before="$(snaps)"; : >"$CALLS"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/cx-ref" "hi" --ref "$REF" 2>&1)"; code=$?
[ $code = 0 ] || fail ref "exit $code: $out"
clean ref "$((before + 1))"
[ "$(text "$((before + 1))" SKILL.md)" = "committed skill" ] || fail ref "registered '$(text "$((before + 1))" SKILL.md)', want the committed text"
[ ! -e "$SNAP/$((before + 1))/skills/engineering/demo/NEW.md" ] || fail ref "holds a file the ref does not have"
CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/cx-ref" "go on" t-123 >/dev/null 2>&1
clean ref-resume "$((before + 2))"
[ "$(text "$((before + 2))" SKILL.md)" = "committed skill" ] || fail ref-resume "registered '$(text "$((before + 2))" SKILL.md)', want the committed text"

# An unknown or missing ref, and a ref on a resume, fail before any CLI call and
# leave no copy behind.
: >"$CALLS"; copies="$(ls "$TMPDIR" | wc -l)"
out="$(CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/cx-bad" "hi" --ref no-such-ref 2>&1)"; code=$?
[ $code != 0 ] || fail bad-ref "exit 0"
grep -qF "no-such-ref" <<<"$out" || fail bad-ref "no line names the ref: $out"
CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/cx-bad" "hi" --ref >/dev/null 2>&1 && fail no-ref-value "exit 0"
CODEX_CLI="$FAKE" bash "$DRIVE" "$BASE/cx-bad" "hi" --ref "" >/dev/null 2>&1 && fail empty-ref "exit 0"
CODEX_CLI="$FAKE" bash "$DRIVE" "$CX" "go on" t-123 --ref "$REF" >/dev/null 2>&1 && fail resume-ref "exit 0"
[ ! -s "$CALLS" ] || fail bad-ref "ran the CLI: $(cat "$CALLS")"
[ "$(ls "$TMPDIR" | wc -l)" = "$copies" ] || fail bad-ref "left a copy behind"

# The saved Codex log reads back through read-drive-log.py: agent text under TEXT,
# the tool and command under CALL, the result payload under RES.
READ="$PLUGIN/scripts/read-drive-log.py"
log="$(ls "$CX"/.drive/turn-*.jsonl | head -n 1)"
read_out="$("$PY" "$(mixed "$READ")" "$(mixed "$log")" 2>&1 | tr -d '\r')"
grep -qE '^[0-9]+ MAIN TEXT hello from fake$' <<<"$read_out" || fail read-codex "no TEXT line with the agent text: $read_out"
grep -qE '^[0-9]+ MAIN CALL shell ls -la$' <<<"$read_out" || fail read-codex "no CALL line with the command: $read_out"
grep -qE '^[0-9]+ MAIN RES RESULT-PAYLOAD-7431$' <<<"$read_out" || fail read-codex "no RES line with the result payload: $read_out"
[ "$(grep -c 'CALL' <<<"$read_out")" = 1 ] || fail read-codex "the call printed more than once: $read_out"
grep -q 'RES.*ls -la\|TEXT.*PAYLOAD\|CALL.*PAYLOAD' <<<"$read_out" && fail read-codex "a label carries another label's content: $read_out"
hit="$("$PY" "$(mixed "$READ")" "$(mixed "$log")" 'PAYLOAD-7431' | tr -d '\r')"
grep -qE '^[0-9]+ MAIN RES RESULT-PAYLOAD-7431$' <<<"$hit" || fail read-codex-regex "regex did not find the result: $hit"

# Codex session records read back: a spawn as a CALL with its result in the
# chat's record, the sub-agent's report delivered there as SUB while the chat's
# own message to it stays MAIN, and the sub-agent's text as SUB in its own record.
RC="$BASE/rollout-chat.jsonl"; RK="$BASE/rollout-kid.jsonl"
cat >"$RC" <<'LOG'
{"type":"session_meta","payload":{"id":"t-123","parent_thread_id":null}}
{"type":"response_item","payload":{"type":"function_call","name":"spawn_agent","arguments":"{\"task_name\":\"standards\"}","call_id":"c1"}}
{"type":"response_item","payload":{"type":"function_call_output","call_id":"c1","output":"SPAWNED-4410"}}
{"type":"response_item","payload":{"type":"agent_message","author":"/root/standards","recipient":"/root","content":[{"type":"input_text","text":"verdict 5521"}]}}
{"type":"response_item","payload":{"type":"agent_message","author":"/root","recipient":"/root/standards","content":[{"type":"input_text","text":"follow-up 6630"}]}}
LOG
cat >"$RK" <<'LOG'
{"type":"session_meta","payload":{"id":"t-kid","parent_thread_id":"t-123"}}
{"type":"response_item","payload":{"type":"message","role":"assistant","content":[{"type":"output_text","text":"child report 9902"}]}}
LOG
read_out="$("$PY" "$(mixed "$READ")" "$(mixed "$RC")" 2>&1 | tr -d '\r')"
grep -qE '^2 MAIN CALL spawn_agent task_name: standards$' <<<"$read_out" || fail read-rollout "no spawn CALL: $read_out"
grep -qE '^3 MAIN RES SPAWNED-4410$' <<<"$read_out" || fail read-rollout "no spawn RES: $read_out"
grep -qE '^4 SUB TEXT verdict 5521$' <<<"$read_out" || fail read-rollout "sub-agent report not shown as SUB: $read_out"
grep -qE '^5 MAIN TEXT follow-up 6630$' <<<"$read_out" || fail read-rollout "the chat's own message not shown as MAIN: $read_out"
read_out="$("$PY" "$(mixed "$READ")" "$(mixed "$RK")" 2>&1 | tr -d '\r')"
grep -qE '^2 SUB TEXT child report 9902$' <<<"$read_out" || fail read-rollout "no SUB text: $read_out"

# The same CLI still reads a Claude log: text, call and result.
CL="$BASE/claude.jsonl"
cat >"$CL" <<'LOG'
{"type":"system","subtype":"init","session_id":"s-1"}
{"type":"assistant","message":{"content":[{"type":"text","text":"claude says hi"},{"type":"tool_use","id":"u1","name":"Read","input":{"file_path":"/tmp/x.md"}}]}}
{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"u1","content":"CLAUDE-RESULT-5521"}]}}
LOG
read_out="$("$PY" "$(mixed "$READ")" "$(mixed "$CL")" 2>&1 | tr -d '\r')"
grep -qE '^2 MAIN TEXT claude says hi$' <<<"$read_out" || fail read-claude "no TEXT line: $read_out"
grep -qE '^2 MAIN CALL Read file_path: /tmp/x.md$' <<<"$read_out" || fail read-claude "no CALL line: $read_out"
grep -qE '^3 MAIN RES CLAUDE-RESULT-5521$' <<<"$read_out" || fail read-claude "no RES line: $read_out"

# --calls lists every tool call whole, past the --max cut, and nothing else.
"$PY" -c 'import json; print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "u2", "name": "Bash", "input": {"command": "x" * 3000 + " >out.txt"}}]}}))' >>"$CL"
read_out="$("$PY" "$(mixed "$READ")" "$(mixed "$CL")" --calls 2>&1 | tr -d '\r')"
[ "$(wc -l <<<"$read_out")" = 2 ] || fail read-calls "want the two calls alone: $(cut -c1-200 <<<"$read_out")"
grep -qE '^2 MAIN CALL Read file_path: /tmp/x.md$' <<<"$read_out" || fail read-calls "no first call: $(cut -c1-200 <<<"$read_out")"
grep -qE '^4 MAIN CALL Bash command: x+ >out\.txt$' <<<"$read_out" || fail read-calls "the long call is cut: $(tail -c 100 <<<"$read_out")"

# --last prints the main agent's text after its last tool call, and nothing else;
# --files lists what the main agent opened, in order, from tool fields and shell words.
FL="$BASE/files.jsonl"
cat >"$FL" <<'LOG'
{"type":"assistant","message":{"content":[{"type":"text","text":"starting out"},{"type":"tool_use","id":"u1","name":"Read","input":{"file_path":"C:\\work dir\\one.md"}}]}}
{"type":"assistant","message":{"content":[{"type":"tool_use","id":"u2","name":"Bash","input":{"command":"cd /tmp/w && cat BASE-FAILURE.md issues/0[23]*.md | head -5; cat > out.txt <<'X'\nnot/opened.md\nX"}}]}}
{"type":"assistant","parent_tool_use_id":"u9","message":{"content":[{"type":"tool_use","id":"u3","name":"Read","input":{"file_path":"sub.md"}},{"type":"text","text":"sub-agent text"}]}}
{"type":"assistant","message":{"content":[{"type":"tool_use","id":"u4","name":"Skill","input":{"skill":"kit:demo"}},{"type":"tool_use","id":"u5","name":"Bash","input":{"command":"git status"}}]}}
{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"u5","content":"clean"}]}}
{"type":"user","message":{"content":[{"type":"text","text":"Base directory for this skill: x"}]}}
{"type":"assistant","message":{"content":[{"type":"text","text":"Report line 1\nline 2"}]}}
{"type":"assistant","message":{"content":[{"type":"text","text":"Closing line"}]}}
LOG
read_out="$("$PY" "$(mixed "$READ")" "$(mixed "$FL")" --last 2>&1 | tr -d '\r')"
[ "$read_out" = $'Report line 1\nline 2\n\nClosing line' ] || fail read-last "want the final report alone: $read_out"
read_out="$("$PY" "$(mixed "$READ")" "$(mixed "$FL")" --files 2>&1 | tr -d '\r')"
want='1 MAIN CALL Read C:\work dir\one.md
2 MAIN CALL Bash BASE-FAILURE.md  issues/0[23]*.md  out.txt
4 MAIN CALL Skill kit:demo'
[ "$read_out" = "$want" ] || fail read-files "want the three opening calls: $read_out"

[ $FAILS = 0 ] && echo "ok drive-codex" || exit 1
