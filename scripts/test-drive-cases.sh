#!/usr/bin/env bash
# Tests for scripts/drive-cases.sh through its command line, offline, against a
# fake Claude CLI and a fake Codex CLI: cases that run, one whose setup drove a
# session of its own, a folder that exists in another letter case, a case whose
# seeding or setup fails, a turn that ends in error, and a run that loaded skill
# text other than the text on disk. Codex cases also go one at a time and find
# no CLI. Exit 1 on any failure.
# Usage: scripts/test-drive-cases.sh
# Covers: scripts/drive-cases.sh scripts/drive-skill.sh scripts/drive-codex.sh
set -uo pipefail
unset $(git rev-parse --local-env-vars)
HERE="$(cd "$(dirname "$0")" && pwd)"; BASE="$(mktemp -d)"; trap 'rm -rf "$BASE"' EXIT
mkdir -p "$BASE/tmp" "$BASE/bin"; export TMPDIR="$BASE/tmp"
FAILS=0; fail() { echo "FAIL $1: $2"; FAILS=$((FAILS + 1)); }

cat >"$BASE/bin/claude" <<'EOF'
#!/usr/bin/env bash
while [ $# -gt 0 ]; do case "$1" in --plugin-dir) copy="$2" ;; -p) prompt="$2" ;; esac; shift; done
err=false
case "$prompt" in *STALE*) echo old >>"$copy/skills/engineering/ship/SKILL.md" ;; *BROKEN*) err=true ;; esac
echo '{"type":"system","subtype":"init","session_id":"s-1"}'
case "$prompt" in
  WARN) echo '{"type":"rate_limit_event","rate_limit_info":{"status":"allowed_warning","unifiedWindows":{"seven_day":{"utilization":0.99}}}}' ;;
  LIMIT) echo '{"type":"rate_limit_event","rate_limit_info":{"status":"rejected"}}'; err=true ;;
esac
echo '{"type":"assistant","message":{"content":[{"type":"text","text":"working"},{"type":"tool_use","name":"Bash","input":{"command":"ls"}}]}}'
echo '{"type":"assistant","message":{"content":[{"type":"text","text":"final words: '"$(cat extra.txt 2>/dev/null)"'"}]}}'
echo '{"type":"result","is_error":'$err',"subtype":"x","session_id":"s-1"}'
EOF
chmod +x "$BASE/bin/claude"; export PATH="$BASE/bin:$PATH"
[ "$(command -v claude)" = "$BASE/bin/claude" ] || { echo "FAIL the fake claude is not first on PATH"; exit 1; }

# A stand-in for Codex, which loads the plugin from the marketplace folder that
# drive-codex.sh registers. Homes and the user's sign-in stay in the temp folder.
cat >"$BASE/bin/fake-codex" <<'EOF'
#!/usr/bin/env bash
case "$1 $2 $3" in "plugin marketplace add") echo "$4" >"$CODEX_HOME/copy"; exit 0 ;; "plugin add "*) exit 0 ;; esac
prompt="${!#}"; code=0; end='{"type":"turn.completed","usage":{}}'
case "$prompt" in
  *STALE*) echo old >>"$(cat "$CODEX_HOME/copy")/skills/engineering/ship/SKILL.md" ;;
  *BROKEN*) code=1; end='{"type":"turn.failed","error":{"message":"model refused"}}' ;;
  LIMIT) code=1; end='{"type":"turn.failed","error":{"message":"You have hit your usage limit"}}' ;;
esac
echo '{"type":"thread.started","thread_id":"t-1"}'
echo '{"type":"item.completed","item":{"id":"i1","type":"agent_message","text":"working"}}'
echo '{"type":"item.completed","item":{"id":"i2","type":"command_execution","command":"ls","aggregated_output":"x","exit_code":0}}'
echo '{"type":"item.completed","item":{"id":"i3","type":"agent_message","text":"codex got: '"$prompt"'"}}'
echo "$end"; exit $code
EOF
chmod +x "$BASE/bin/fake-codex"; mkdir -p "$BASE/user-codex"
export CODEX_CLI="$BASE/bin/fake-codex" CODEX_HOME="$BASE/user-codex" DRIVE_HOMES="$BASE/homes"
unset HARNESS JOBS MODEL

# The second session's copy file stands for a setup that drove a turn of its own.
echo 'echo "added for $2" >"$1/extra.txt"; mkdir -p "$1/.drive"; printf /no/such/copy >"$1/.drive/copy-zz"' >"$BASE/add.sh"
echo 'echo "no such ticket"; exit 1' >"$BASE/bad.sh"
cat >"$BASE/cases" <<'EOF'
# name | variant | prompt | setup
plain  | effort | /starterkit:builder one
extra  | effort | /starterkit:builder two | add.sh

noseed | no-such-variant | /starterkit:builder three
nosetup | effort | /starterkit:builder four | bad.sh
stale  | effort | STALE
broken | effort | BROKEN
EOF
run() { bash "$HERE/drive-cases.sh" "$BASE/cases" "$@" 2>&1; }

quota() {
  local dir="$BASE/$1-$2"
  printf 'first | effort | %s\nnext | effort | normal\n' "$2" >"$BASE/quota"
  HARNESS="$1" JOBS=1 bash "$HERE/drive-cases.sh" "$BASE/quota" "$dir" >"$dir.log" 2>&1
  [ $? = 1 ] && [ -s "$dir/first.out" ] && [ ! -e "$dir/shop-2.live" ] && grep -q "next.*quota" "$dir.log" \
    || fail quota "$1 $2 scheduled another fixture or lost the first result: $(cat "$dir.log")"
}
quota claude WARN
if [ "${1:-}" = warning ]; then [ "$FAILS" = 0 ]; exit $?; fi
quota claude LIMIT
quota codex LIMIT
if [ "${1:-}" = quota ]; then [ "$FAILS" = 0 ]; exit $?; fi

FAIL_FAST=1 run "$BASE/early" noseed broken >"$BASE/early.txt"
[ $? = 1 ] && [ ! -e "$BASE/early/shop-2.live" ] || fail early "started a case after bad seed"

# The good round, and the round with every way to fail, side by side.
run "$BASE/round-t" plain extra >"$BASE/good" & good=$!
run "$BASE/mixed" >"$BASE/bad" & bad=$!
HARNESS=codex run "$BASE/codex" >"$BASE/codex.txt" & codex=$!
HARNESS=codex CODEX_CLI="$BASE/none" run "$BASE/nocli" plain >"$BASE/nocli.txt" & nocli=$!
wait $good; code=$?
[ $code = 0 ] || fail good "exit $code: $(cat "$BASE/good")"
grep -q '^2 of 2 cases ran$' "$BASE/good" || fail good "no count: $(cat "$BASE/good")"
grep -q '^final words: added for extra$' "$BASE/round-t/extra.out" || fail good "setup or report missing: $(cat "$BASE/round-t/extra.out")"
grep -q '^working$' "$BASE/round-t/extra.out" && fail good "the report holds text from before the last tool call"
grep -q '^\./\.scratch/order-status/issues/02-' "$BASE/round-t/plain.out" || fail good "no ticket list"

wait $bad; code=$?; out="$(cat "$BASE/bad")"
[ $code = 1 ] || fail mixed "exit $code, want 1"
grep -q '^2 of 6 cases ran$' <<<"$out" || fail mixed "want 2 of 6: $out"
grep -q "^FAIL noseed: never started, seeding failed: FAIL unknown variant" <<<"$out" || fail mixed "seeding: $out"
grep -q "^FAIL nosetup: never started, setup failed: no such ticket" <<<"$out" || fail mixed "setup: $out"
grep -q "^FAIL stale: loaded skill text that differs from disk: .*ship" <<<"$out" || fail mixed "stale copy: $out"
grep -q "^FAIL broken: the turn failed: FAIL turn ended in error" <<<"$out" || fail mixed "turn error: $out"

# The same cases in Codex: the same verdicts, its own form of the skill name, and
# no case that had to wait for another one's turn.
wait $codex; code=$?; out="$(cat "$BASE/codex.txt")"
[ $code = 1 ] || fail codex "exit $code, want 1"
grep -q '^2 of 6 cases ran$' <<<"$out" || fail codex "want 2 of 6: $out"
grep -q "^FAIL noseed: never started, seeding failed: FAIL unknown variant" <<<"$out" || fail codex "seeding: $out"
grep -q "^FAIL stale: loaded skill text that differs from disk: .*ship" <<<"$out" || fail codex "stale copy: $out"
grep -q "^FAIL broken: the turn failed: FAIL turn failed: model refused" <<<"$out" || fail codex "turn error: $out"
grep -qF 'codex got: $starterkit:builder one' "$BASE/codex/plain.out" || fail codex "no report, or the wrong prompt: $(cat "$BASE/codex/plain.out")"
grep -q '^working$' "$BASE/codex/plain.out" && fail codex "the report holds text from before the last tool call"
grep -q '^chat: t-1$' "$BASE/codex/plain.out" || fail codex "no chat id for a later turn"
grep -q '^waiting for another' "$BASE"/codex/*.live && fail codex "two cases ran at once"
wait $nocli; code=$?; out="$(cat "$BASE/nocli.txt")"
[ $code = 1 ] && grep -q "^FAIL plain: never started: FAIL Codex CLI not found" <<<"$out" || fail nocli "exit $code: $out"
out="$(HARNESS=other run "$BASE/harness" plain)"; code=$?
[ $code = 2 ] && grep -q "HARNESS" <<<"$out" && [ ! -e "$BASE/harness" ] || fail harness "exit $code: $out"

# An existing round is refused whole. Where names ignore case, so is round-T.
again="$BASE/round-t"; [ -d "$BASE/ROUND-T" ] && again="$BASE/round-T"
out="$(run "$again" plain)"; code=$?
[ $code = 1 ] && grep -q "already exists" <<<"$out" || fail clash "exit $code: $out"
out="$(run "$BASE/other" nope)"; code=$?
[ $code = 2 ] && grep -q "no case 'nope'" <<<"$out" && [ ! -e "$BASE/other" ] || fail unknown "exit $code: $out"

[ $FAILS = 0 ] && echo "ok drive-cases" || exit 1
