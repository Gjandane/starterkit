#!/usr/bin/env bash
# Covers: scripts/run-tests.sh scripts/suite_stamp.py
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
unset CHECK_FRESH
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
echo '# Covers: skills/example/' >>scripts/test-example.sh
out="$(bash scripts/run-tests.sh --cover skills/example/run.py)"
grep -q shell <<<"$out"
if grep -q standalone <<<"$out"; then echo 'FAIL ran unrelated suite'; exit 1; fi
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
# Progress appears before completion, even when the suite itself is silent.
rm -f scripts/test_a.py scripts/test_b.py
echo 'print("fast")' >scripts/test_exit.py
echo 'sleep 3' >scripts/test-example.sh
out="$(PROGRESS_SECONDS=1 bash scripts/run-tests.sh)"
for message in "start scripts/test-example.sh" "running scripts/test-example.sh (" "ok scripts/test-example.sh ("; do
  grep -qF "$message" <<<"$out" || { echo "FAIL missing $message: $out"; exit 1; }
done
# JOBS: each suite waits for the other two, so all pass only when three run at once.
rm -f scripts/test*
for n in 1 2 3; do
  cat >"scripts/test-meet$n.sh" <<'SUITE'
touch "met-${0##*/}"
for _ in $(seq 100); do met=(met-*); [ "${#met[@]}" -lt 3 ] || exit 0; sleep 0.1; done
exit 1
SUITE
done
out="$(JOBS=3 bash scripts/run-tests.sh 2>&1)" || { echo "FAIL JOBS=3 did not run three suites at once: $out"; exit 1; }
# A suite that passed on the same files is skipped, and CHECK_FRESH=1 runs it again.
rm -f scripts/test* met-*
cp "$HERE/suite_stamp.py" scripts/
git init -q . && echo '.scratch/' >.git/info/exclude && mkdir .scratch
echo 'echo ran >>.scratch/runs' >scripts/test-count.sh
echo 'exit 1' >scripts/test-broken.sh
runs() { wc -l <.scratch/runs | tr -d ' '; }
bash scripts/run-tests.sh >/dev/null 2>&1 && { echo "FAIL accepted the broken suite"; exit 1; }
out="$(bash scripts/run-tests.sh 2>&1)" && { echo "FAIL a failed suite was skipped"; exit 1; }
[ "$(runs)" = 1 ] && grep -qF "not run again" <<<"$out" || { echo "FAIL ran a passed suite again: $out"; exit 1; }
CHECK_FRESH=1 bash scripts/run-tests.sh >/dev/null 2>&1 || true
[ "$(runs)" = 2 ] || { echo "FAIL CHECK_FRESH=1 skipped a suite"; exit 1; }
echo x >new.txt
bash scripts/run-tests.sh >/dev/null 2>&1 || true
[ "$(runs)" = 3 ] || { echo "FAIL a new file did not run the suite again"; exit 1; }
echo "ok standalone test runner"
