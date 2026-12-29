#!/usr/bin/env bash
# Run every suite as its own program, just as the pre-commit hook does.
# Two run at once, or as many as JOBS says (JOBS=6 scripts/run-tests.sh).
# A suite that already passed on the same files is skipped (suite_stamp.py). CHECK_FRESH=1 runs every suite.
# With --cover <plugin-relative files...>, run only suites owning those files.
# Report starts, elapsed time every PROGRESS_SECONDS (default 60), and results.
# Then print every suite's whole output. Every suite runs, also after a failure. Exit 1 when any failed.
set -uo pipefail
cd "$(dirname "$0")/.."
shopt -s nullglob
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
export PY=python
command -v python >/dev/null || PY=python3
export PROGRESS_SECONDS="${PROGRESS_SECONDS:-60}"
[[ "$PROGRESS_SECONDS" =~ ^[1-9][0-9]*$ ]] || { echo "PROGRESS_SECONDS must be a positive integer"; exit 2; }
LOGS="$(mktemp -d)" || exit 1
export LOGS
trap 'rm -rf "$LOGS"' EXIT

run_suite() {
  local log="$LOGS/${1##*/}" with=(bash)
  [[ "$1" != *.py ]] || with=("$PY")
  [ ! -f scripts/suite_stamp.py ] || with=("$PY" scripts/suite_stamp.py run)
  local result
  SECONDS=0
  echo "start $1"
  # Only the exit status travels down the pipe. Timeouts leave the suite running.
  while :; do
    read -r -t "$PROGRESS_SECONDS" result && break
    (( $? > 128 )) || break  # EOF without a result is a failure.
    echo "running $1 (${SECONDS}s)"
  done < <( "${with[@]}" "$1" >"$log" 2>&1 </dev/null; echo "$?" )
  if [[ "$result" == 0 ]]; then
    echo "ok $1 (${SECONDS}s)"
  else
    echo "FAIL $1 (${SECONDS}s)"
    return 1
  fi
}
export -f run_suite

suites=(scripts/test-*.sh scripts/test_*.py)
if (( $# )); then
  [[ $1 == --cover && $# -gt 1 ]] || { echo "usage: run-tests.sh [--cover <files...>]"; exit 2; }
  shift
  selected=()
  for suite in "${suites[@]}"; do
    read -ra covers <<<"$(sed -n 's/^#* *Covers: *//p' "$suite" | head -n 1)"
    for target in "$suite" "${covers[@]}"; do
      for path in "$@"; do
        path="${path#./}"
        if [[ "$path" == "$target" || ( "$target" == */ && "$path" == "$target"* ) ]]; then
          selected+=("$suite")
          break 2
        fi
      done
    done
  done
  suites=("${selected[@]}")
fi
[ "${#suites[@]}" -gt 0 ] || { echo "no suites found"; exit 1; }
# Largest file first: the long suites start early, so none is left running alone.
ls -S "${suites[@]}" | tr '\n' '\0' | xargs -0 -n 1 -P "${JOBS:-2}" bash -c 'run_suite "$1"' _
status=$?
for suite in "${suites[@]}"; do
  echo "== $suite"
  cat "$LOGS/${suite##*/}"
done
[ "$status" -eq 0 ]
