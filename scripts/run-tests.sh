#!/usr/bin/env bash
# Run every suite as its own program, just as the pre-commit hook does.
# Two run at once. Prints a line as each one ends, then every suite's whole
# output. Every suite runs, also after a failure. Exit 1 when any failed.
set -uo pipefail
cd "$(dirname "$0")/.."
shopt -s nullglob
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
export PY=python
command -v python >/dev/null || PY=python3
LOGS="$(mktemp -d)"
export LOGS
trap 'rm -rf "$LOGS"' EXIT

run_suite() {
  local log="$LOGS/${1##*/}" with=bash
  [[ "$1" != *.py ]] || with="$PY"
  SECONDS=0
  if "$with" "$1" >"$log" 2>&1 </dev/null; then echo "ok $1 (${SECONDS}s)"; else
    echo "FAIL $1 (${SECONDS}s)"
    return 1
  fi
}
export -f run_suite

suites=(scripts/test-*.sh scripts/test_*.py)
[ "${#suites[@]}" -gt 0 ] || { echo "no suites found"; exit 1; }
# Largest file first: the long suites start early, so none is left running alone.
ls -S "${suites[@]}" | tr '\n' '\0' | xargs -0 -n 1 -P 2 bash -c 'run_suite "$1"' _
status=$?
for suite in "${suites[@]}"; do
  echo "== $suite"
  cat "$LOGS/${suite##*/}"
done
[ "$status" -eq 0 ]
