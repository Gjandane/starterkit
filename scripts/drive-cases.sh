#!/usr/bin/env bash
# Drive the first turn of several live cases, side by side in Claude Code or one
# at a time in Codex, each on its own seeded fixture, and say which ones really
# ran on the skill text now on disk. A case that never started, ended in error
# or loaded other text FAILs.
# Usage: scripts/drive-cases.sh <cases-file> <new-folder> [case ...]
#   cases-file  one case per line: name | seed-fixture.sh variant | prompt | setup
#               prompt is as typed in Claude Code. For Codex, a leading
#               /<plugin>:<skill> becomes $<plugin>:<skill>.
#               setup is optional: a script beside the cases file, run with the
#               seeded folder and the case name to add what the variant lacks.
#               Blank lines and lines starting with # are skipped.
#   new-folder  outside this repo; must not exist. Windows ignores case in names,
#               so "round-T" is the same folder as "round-t".
#   case        run only the named cases
# FAIL_FAST=1 runs sequentially and stops scheduling after the first failed case.
# At a quota rejection or 99% usage, finish active cases and report queued names
# as paused. Run those names with a new output folder when capacity returns.
# Env: HARNESS (claude, the default, or codex), JOBS (default 7) Claude cases at
#   once, and the driver's own: MODEL, EFFORT and TOOLS in drive-skill.sh, MODEL, EFFORT and
#   SANDBOX in drive-codex.sh, whose header says which skills need a wider one.
# Writes <new-folder>/<case>.out: the final report, Git history and status, and
# every ticket file. Fixtures are numbered (shop-1, shop-2), so a driven agent
# never reads its case's name in its path. Read a run's steps with
# scripts/read-drive-log.py on the log named in its .out file. Codex sub-agents
# show only in the rollout-*.jsonl files beside that log. Later turns go through
# the same driver with the session or chat id printed there.
# Exit 0 only when every case ran. Whether its result is right is for the reader.
set -uo pipefail
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/.." && pwd)"
[ $# -ge 2 ] || { sed -n '6,18p' "$0"; exit 2; }
CASES="$1"; OUT="$2"; shift 2
[ -f "$CASES" ] || { echo "FAIL no cases file $CASES"; exit 2; }
HARNESS="${HARNESS:-claude}"; JOBS="${JOBS:-7}"
case "$HARNESS" in
  claude) DRIVER="$HERE/drive-skill.sh" ;;
  codex) DRIVER="$HERE/drive-codex.sh"; JOBS=1 ;; # parallel Codex turns stall on Windows
  *) echo "FAIL HARNESS is claude or codex, not '$HARNESS'"; exit 2 ;;
esac
SETUPS="$(cd "$(dirname "$CASES")" && pwd)"
PY=""; for c in python3 python; do "$c" -c "" >/dev/null 2>&1 && { PY="$c"; break; }; done
[ -n "$PY" ] || { echo "FAIL python not found"; exit 1; }
unix() { if command -v cygpath >/dev/null 2>&1; then cygpath -u "$1"; else printf '%s' "$1"; fi; }
mixed() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
trim() { local s="$1"; s="${s#"${s%%[![:space:]]*}"}"; printf '%s' "${s%"${s##*[![:space:]]}"}"; }

NAMES=(); VARIANTS=(); PROMPTS=(); SETUP=()
while IFS='|' read -r name variant prompt setup || [ -n "$name" ]; do
  name="$(trim "$name")"; case "$name" in ''|'#'*) continue ;; esac
  [ $# = 0 ] || case " $* " in *" $name "*) ;; *) continue ;; esac
  case "$name" in *[!A-Za-z0-9_-]*) echo "FAIL case name '$name': use letters, digits, - and _"; exit 2 ;; esac
  case " ${NAMES[*]-} " in *" $name "*) echo "FAIL case '$name' is listed twice"; exit 2 ;; esac
  prompt="$(trim "$prompt")"
  [ "$HARNESS" = codex ] && [[ "$prompt" =~ ^/[a-z0-9-]+:[a-z] ]] && prompt="\$${prompt#/}"
  NAMES+=("$name"); VARIANTS+=("$(trim "$variant")"); PROMPTS+=("$prompt"); SETUP+=("$(trim "$setup")")
done < <(tr -d '\r' <"$CASES")
for want in "$@"; do
  case " ${NAMES[*]-} " in *" $want "*) ;; *) echo "FAIL no case '$want' in $CASES"; exit 2 ;; esac
done
[ ${#NAMES[@]} -gt 0 ] || { echo "FAIL $CASES lists no case"; exit 2; }

# mkdir alone refuses an existing folder, in any letter case on Windows. An old
# round's files would otherwise pass for this one's.
OUT="$(unix "$OUT")"
mkdir -p "$(dirname "$OUT")" && mkdir "$OUT" 2>/dev/null \
  || { echo "FAIL $OUT already exists, perhaps in another letter case, or cannot be made: name a new folder"; exit 1; }
OUT="$(cd "$OUT" && pwd)"
export DRIVE_CASES=1

paused() {
  local marker
  for marker in "$OUT"/shop-*/.drive/quota; do
    [ -f "$marker" ] && return 0
  done
  return 1
}

# run_case <index>: writes the case's .out file, and its verdict as the last step.
run_case() {
  local i="$1" name="${NAMES[$1]}" work="$OUT/shop-$(($1 + 1))" live log id copy why=""
  live="$work.live"
  verdict() { printf '%s\n' "$1" >"$work.verdict"; }
  if paused; then verdict "paused before startup: quota limit"; return; fi
  bash "$HERE/seed-fixture.sh" "${VARIANTS[$i]}" "$work" >"$live" 2>&1 \
    || { verdict "never started, seeding failed: $(tail -n 1 "$live")"; return; }
  if [ -n "${SETUP[$i]}" ]; then
    (cd "$ROOT" && bash "$SETUPS/${SETUP[$i]}" "$work" "$name") >"$live" 2>&1 \
      || { verdict "never started, setup failed: $(tail -n 1 "$live")"; return; }
  fi
  if paused; then verdict "paused after setup: quota limit"; return; fi
  if bash "$DRIVER" "$work" "${PROMPTS[$i]}" >"$live" 2>&1; then
    :
  else
    local rc=$?
    why="$(grep -m 1 '^FAIL' "$live" || tail -n 1 "$live")"
    why="${why:-driver exited unsuccessfully} (exit $rc)"
  fi
  log="$(sed -n 's/^log: //p' "$live" | tail -n 1)"
  # A setup may have driven a session of its own: read this turn's copy by its id.
  id="$(sed -nE 's/^(session|chat): //p' "$live" | tail -n 1)"
  copy="$(cat "$work/.drive/copy-$id" 2>/dev/null)"
  if [ -z "$log" ] || [ ! -s "$log" ]; then why="never started: ${why:-no log was written}"
  elif [ -n "$why" ]; then why="the turn failed: $why"
  elif [ -z "$copy" ]; then why="never started: no session was recorded"
  elif ! diff -rq "$(unix "$copy")/skills" "$ROOT/skills" >"$work.diff" 2>&1; then
    why="loaded skill text that differs from disk: $(head -n 1 "$work.diff")"
  fi
  {
    echo "case $name: ${why:-ran on the skill text on disk}"
    echo "folder $work"; grep -E '^(session|chat|log): ' "$live" | awk '!seen[$0]++'
    echo "--- report"
    if [ -s "$log" ]; then
      "$PY" "$(mixed "$HERE/read-drive-log.py")" "$(mixed "$log")" --last || why="${why:-cannot extract report}"
    fi
    echo "--- git"; git -C "$work" log --stat --format='%h %s' 2>&1; git -C "$work" status --porcelain --untracked-files=all 2>&1
    echo "--- tickets"; (cd "$work" && find . -path '*/issues/*.md' | sort)
  } >"$OUT/$name.out" || why="${why:-cannot write case report}"
  verdict "${why:-ok}"
}

for i in "${!NAMES[@]}"; do
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n; done
  if [ "${FAIL_FAST:-0}" = 1 ]; then
    run_case "$i"
    if [ "$(cat "$OUT/shop-$(($i + 1)).verdict")" != ok ]; then
      echo "FAIL ${NAMES[$i]}: $(cat "$OUT/shop-$(($i + 1)).verdict")"
      exit 1
    fi
  else
    run_case "$i" &
  fi
done
wait

BAD=0
for i in "${!NAMES[@]}"; do
  v="$(cat "$OUT/shop-$((i + 1)).verdict" 2>/dev/null)"
  if [ "$v" = ok ]; then echo "ran  ${NAMES[$i]}: $OUT/${NAMES[$i]}.out"
  else echo "FAIL ${NAMES[$i]}: ${v:-stopped before it finished}"; BAD=$((BAD + 1)); fi
done
echo "$((${#NAMES[@]} - BAD)) of ${#NAMES[@]} cases ran"
[ "$BAD" = 0 ]
