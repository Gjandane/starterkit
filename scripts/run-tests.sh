#!/usr/bin/env bash
# Run every suite as its own program, just as the pre-commit hook does.
set -euo pipefail
cd "$(dirname "$0")/.."
shopt -s nullglob
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
py=python
command -v python >/dev/null || py=python3

run_suites() {
  local interpreter="$1" suite
  shift
  for suite in "$@"; do
    echo "Running $suite"
    "$interpreter" "$suite" || { echo "FAIL $suite" >&2; return 1; }
  done
}

run_suites bash scripts/test-*.sh &
shell_pid=$!
status=0
run_suites "$py" scripts/test_*.py || status=1
wait "$shell_pid" || status=1
exit "$status"
