#!/usr/bin/env bash
# The whole check: the structural check, the Python lint, every suite and the manifest check.
# Run it after the last merge on a branch. The pre-commit hook picks suites by staged file,
# and after a merge nothing is staged.
# Usage: bash scripts/full-check.sh
# Every part runs, also after a failure. A missing tool fails its part. The last line names each
# part and suite that failed, and the exit code is then 1. JOBS and CHECK_FRESH work as in run-tests.sh.
# It leaves out the ticket records, which the hooks check at every commit and merge.
set -uo pipefail
cd "$(dirname "$0")/.."
OUT="$(mktemp)" || exit 1
trap 'rm -f "$OUT"' EXIT
failed=()

part() { # <name> <command...>
  echo "== $1"
  "${@:2}" || failed+=("$1")
}

part scripts/check.sh bash scripts/check.sh
part "ruff check" ruff check --no-cache --quiet --output-format concise scripts skills
echo "== suites"
if ! bash scripts/run-tests.sh 2>&1 | tee "$OUT"; then
  # The results come before the first `== <suite>`, and below it a suite's own text can say FAIL too.
  mapfile -t suites < <(sed -nE '/^== /q; s/^FAIL (scripts\/[^ ]+) \([0-9]+s\)$/\1/p' "$OUT" | sort)
  failed+=("${suites[@]:-scripts/run-tests.sh}")
fi
part "claude plugin validate" claude plugin validate . --strict

if [ "${#failed[@]}" -gt 0 ]; then
  names="$(printf ', %s' "${failed[@]}")"
  echo "full check FAILED: ${names:2}"
  exit 1
fi
echo "full check passed"
