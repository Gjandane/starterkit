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
# A failing suite leaves the rest running, so one run names every failure.
for half in "test-a.sh test-b.sh test-c.sh" "test_a.py test_b.py test_c.py"; do
  rm -f scripts/test*; read -r a b c <<<"$half"
  for f in "$a" "$b"; do if [[ $f == *.sh ]]; then echo 'exit 1'; else echo 'import sys; sys.exit(1)'; fi >"scripts/$f"; done
  if [[ $c == *.sh ]]; then echo 'echo last ran'; else echo 'print("last ran")'; fi >"scripts/$c"
  if out="$(bash scripts/run-tests.sh 2>&1)"; then echo "FAIL accepted $a and $b"; exit 1; fi
  for want in "FAIL scripts/$a" "FAIL scripts/$b" "last ran"; do
    grep -qF "$want" <<<"$out" || { echo "FAIL no '$want' in: $out"; exit 1; }
  done
done
# One failing suite of each kind: both are named with their output, and the passing one still runs.
echo 'echo "broken shell"; exit 1' >scripts/test-example.sh
echo 'import sys; sys.exit("broken python")' >scripts/test_exit.py
echo 'print("still runs")' >scripts/test_other.py
if out="$(bash scripts/run-tests.sh 2>&1)"; then echo "FAIL accepted two failing suites"; exit 1; fi
for want in "FAIL scripts/test-example.sh" "FAIL scripts/test_exit.py" "broken shell" "broken python" \
  "ok scripts/test_other.py" "still runs"; do
  grep -qF "$want" <<<"$out" || { echo "FAIL missing from the output: $want"; exit 1; }
done
echo "ok standalone test runner"
