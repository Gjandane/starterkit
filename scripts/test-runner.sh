#!/usr/bin/env bash
# Covers: scripts/run-tests.sh
set -euo pipefail
base="$(mktemp -d)"
trap 'rm -rf "$base"' EXIT
mkdir "$base/scripts"
cp "$(dirname "$0")/run-tests.sh" "$base/scripts/"
cd "$base"
printf 'import sys\nprint("standalone")\nsys.exit(0)\n' >scripts/test_exit.py
echo 'echo shell' >scripts/test-example.sh
out="$(bash scripts/run-tests.sh)"
grep -q standalone <<<"$out"
grep -q shell <<<"$out"
for bad in scripts/test_exit.py scripts/test-example.sh; do
  cp "$bad" "$base/original"
  if [[ "$bad" == *.sh ]]; then echo 'exit 1' >"$bad"; else echo 'import sys; sys.exit(1)' >"$bad"; fi
  if out="$(bash scripts/run-tests.sh 2>&1)"; then echo "FAIL accepted $bad"; exit 1; fi
  grep -qF "FAIL $bad" <<<"$out"
  cp "$base/original" "$bad"
done
echo "ok standalone test runner"
