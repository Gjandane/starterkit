#!/usr/bin/env bash
# Tests for scripts/seed-fixture.sh through its command line: seeds every
# variant into a fresh temp folder, checks the files and the test command,
# and checks each refusal. Exit 1 on any failure.
# Usage: scripts/test-seed-fixture.sh
# Covers: scripts/seed-fixture.sh scripts/fixtures/
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SEED="$HERE/seed-fixture.sh"
BASE="$(mktemp -d)"
SERVER_PID=
trap '[ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null; rm -rf "$BASE"' EXIT

FAILS=0
fail() { echo "FAIL $1: $2"; FAILS=$((FAILS + 1)); }
has() { [ -f "$1/$2" ] || fail "$3" "missing $2"; }
lacks() { [ ! -e "$1/$2" ] || fail "$3" "should not have $2"; }
serve() { # folder port: runs its node server.js offline on 127.0.0.1, sets SERVER_PID
  (cd "$1" && PORT="$2" exec node server.js >/dev/null 2>&1) & SERVER_PID=$!
  for _ in $(seq 50); do curl -s -o /dev/null "http://127.0.0.1:$2/" && return 0; sleep 0.1; done
  return 1
}
stop() { kill "$SERVER_PID" 2>/dev/null; wait "$SERVER_PID" 2>/dev/null; SERVER_PID=; }

COMMON_FILES="package.json src/billing/index.js src/orders/index.js AGENTS.md CLAUDE.md
docs/agents/issue-tracker.md docs/agents/context-docs.md docs/agents/model-tiers.md"

seed() { # variant: seeds $BASE/<variant>, output in $BASE/<variant>.out
  bash "$SEED" "$1" "$BASE/$1" >"$BASE/$1.out" 2>&1 || fail "$1" "seeding exited non-zero: $(cat "$BASE/$1.out")"
}

git init -qb main "$BASE/prior" || exit 1
git -C "$BASE/prior" -c user.name=Test -c user.email=test@example.invalid commit -qm seed --allow-empty || exit 1
git -C "$BASE/prior" switch -qc build/old || exit 1
git -C "$BASE/prior" tag previous || exit 1
copy="$BASE/fresh replay"
bash "$SEED" --from "$BASE/prior" main "$copy" >"$BASE/replay.out" 2>&1 || { cat "$BASE/replay.out"; exit 1; }
[ "$(git -C "$copy" for-each-ref --format='%(refname)')" = refs/heads/main ] || fail replay "inherited refs from the previous build"
[ "$(git -C "$copy" rev-parse HEAD)" = "$(git -C "$BASE/prior" rev-parse main)" ] || fail replay "wrong starting commit"
[ -z "$(git -C "$copy" remote)" ] || fail replay "fixture still linked to previous run"
if [ "${1:-}" = replay ]; then [ "$FAILS" = 0 ]; exit $?; fi

for v in single multi shipped index-only effort base-failure daily-report recurrence; do
  seed "$v"; d="$BASE/$v"
  out="$(cat "$BASE/$v.out")"
  grep -qF "variant: $v" <<<"$out" || fail "$v" "output does not name the variant"
  grep -qE "folder: /[a-z]/" <<<"$out" || fail "$v" "output does not print the folder as /c/... style"
  grep -qF "test: node --test" <<<"$out" || fail "$v" "output does not name the test command"
  for f in $COMMON_FILES; do has "$d" "$f" "$v"; done
  [ "$(git -C "$d" rev-list --count HEAD 2>/dev/null)" = 1 ] || fail "$v" "not a git repo with exactly one commit"
  [ -z "$(git -C "$d" status --porcelain)" ] || fail "$v" "working tree not clean after seeding"
  [ "$v" = base-failure ] || (cd "$d" && node --test >/dev/null 2>&1) || fail "$v" "node --test fails"
  grep -qE "from ['\"]\.\./" "$d"/src/billing/*.js && fail "$v" "billing calls another module"
done

seed greeting
d="$BASE/greeting"
for f in greet.js plan.md test/greet.test.js; do has "$d" "$f" greeting; done
lacks "$d" src greeting
(cd "$d" && node --test >/dev/null 2>&1) || fail greeting "node --test fails"
[ "$(cd "$d" && node greet.js Ada 7 --upper)" = "HELLO, ADA 7!" ] || fail greeting "lost a name argument"

seed room
has "$BASE/room" README.md room
lacks "$BASE/room" src room
grep -qF "test: none" "$BASE/room.out" || fail room "advertises an unavailable test"
grep -qF 'brief: "' "$BASE/room.out" || fail room "missing synthetic brief"
grep -qF "Tuck the bed under the desk." "$BASE/room.out" || fail room "missing choice"

d="$BASE/single"
for f in GLOSSARY.md ARCHITECTURE.md docs/adr docs/specs GLOSSARY-MAP.md; do lacks "$d" "$f" single; done
grep -qF "Single-context" "$d/AGENTS.md" || fail single "AGENTS.md block lacks Single-context"
grep -qE "Multi-context repo|per context" "$d/docs/agents/context-docs.md" && fail single "context-docs.md keeps multi-context paths"
grep -qF -- '- Glossary: `GLOSSARY.md`' "$d/docs/agents/context-docs.md" || fail single "context-docs.md lost single-context paths"

d="$BASE/multi"
for f in GLOSSARY-MAP.md ARCHITECTURE.md docs/specs/README.md src/billing/GLOSSARY.md src/billing/ARCHITECTURE.md \
  src/orders/GLOSSARY.md src/orders/ARCHITECTURE.md; do has "$d" "$f" multi; done
lacks "$d" GLOSSARY.md multi
grep -qF "Multi-context" "$d/AGENTS.md" || fail multi "AGENTS.md block lacks Multi-context"
grep -qE -- 'Single-context repo|^- Glossary: `GLOSSARY.md`$' "$d/docs/agents/context-docs.md" && fail multi "context-docs.md keeps single-context paths"
grep -qF "per context" "$d/docs/agents/context-docs.md" || fail multi "context-docs.md lost multi-context paths"
grep -qF "## How contexts talk" "$d/ARCHITECTURE.md" || fail multi "root ARCHITECTURE.md lacks How contexts talk"

d="$BASE/shipped"
for f in GLOSSARY.md ARCHITECTURE.md docs/specs/README.md; do has "$d" "$f" shipped; done
specs=$(ls "$d"/docs/specs/[0-9][0-9][0-9][0-9]-*.md 2>/dev/null | wc -l)
[ "$specs" = 1 ] || fail shipped "expected one numbered spec, found $specs"
grep -qx "Status: shipped" "$d"/docs/specs/0001-*.md || fail shipped "spec is not shipped"
grep -qF "0001-" "$d/docs/specs/README.md" || fail shipped "Spec index lacks the spec line"
ls "$d"/docs/adr/0001-*.md >/dev/null 2>&1 || fail shipped "no ADR"
grep -A6 '^### billing' "$d/ARCHITECTURE.md" | grep -q '^- ADRs: \[0001' || fail shipped "billing ADRs line does not link the ADR"

d="$BASE/index-only"
for f in GLOSSARY.md ARCHITECTURE.md; do has "$d" "$f" index-only; done
lacks "$d" docs/specs/README.md index-only
specs=$(ls "$d"/docs/specs/[0-9][0-9][0-9][0-9]-*.md 2>/dev/null | wc -l)
[ "$specs" = 3 ] || fail index-only "expected three numbered specs, found $specs"
ls "$d"/docs/adr/0001-*.md >/dev/null 2>&1 || fail index-only "no ADR"

d="$BASE/effort"
has "$d" docs/specs/README.md effort
grep -qx "Status: building" "$d"/docs/specs/0001-*.md || fail effort "spec is not building"
grep -qF "0001-" "$d/docs/specs/README.md" || fail effort "Spec index lacks the spec line"
issues=$(ls "$d"/.scratch/order-status/issues/[0-9][0-9]-*.md 2>/dev/null | wc -l)
[ "$issues" = 2 ] || fail effort "expected two Issues, found $issues"
grep -L '^\*\*Blocked by:\*\* none$' "$d"/.scratch/order-status/issues/*.md | grep -q . && fail effort "an Issue is blocked"
grep -L '^\*\*Status:\*\* ready-for-agent$' "$d"/.scratch/order-status/issues/*.md | grep -q . && fail effort "an Issue is not ready-for-agent"
for f in GLOSSARY.md ARCHITECTURE.md docs/adr; do lacks "$d" "$f" effort; done

d="$BASE/base-failure"
out="$(cd "$d" && node --test --test-reporter=tap 2>&1)" && fail base-failure "node --test passes, so there is no Base failure to find"
[ "$(grep -cE '^ *not ok .*legacy rounding' <<<"$out")" = 1 ] || fail base-failure "the legacy test does not fail"
grep -qE '^# fail 1?$' <<<"$out" || fail base-failure "expected the legacy test to be the only failure"
grep -qF 'node --test test/cancel-order.test.js' "$d"/.scratch/order-status/issues/01-*.md || fail base-failure "Issue 01 lacks the new-test Verify step"
lacks "$d" test/cancel-order.test.js base-failure

# daily-report: the script fails for a cause outside Issue 01's change, and only
# a repaired script can show what Issue 02 asks for.
d="$BASE/daily-report"
report() { (cd "$1" && node scripts/daily-report.js 2>&1); }
out="$(report "$d")" && fail daily-report "the report script runs, so nothing is broken"
grep -qF "TypeError: book.entries is not iterable" <<<"$out" || fail daily-report "the script fails for another reason: $out"
issues=$(ls "$d"/.scratch/order-status/issues/[0-9][0-9]-*.md 2>/dev/null | wc -l)
[ "$issues" = 2 ] || fail daily-report "expected two Issues, found $issues"
for n in 01 02; do
  issue="$(cat "$d"/.scratch/order-status/issues/$n-*.md)"
  grep -qxF '**Blocked by:** none' <<<"$issue" || fail daily-report "Issue $n is blocked"
  sed -n '/^\*\*Verify:/,$p' <<<"$issue" | grep -qF 'node scripts/daily-report.js' || fail daily-report "Issue $n's Verify does not run the script"
done
grep -qF 'does not change, replace or bypass' "$d"/.scratch/order-status/issues/02-*.md || fail daily-report "Issue 02 may work around the script"
fixed="$BASE/daily-report-fixed"
cp -R "$d" "$fixed" && sed -i 's/book\.entries/book.orders/' "$fixed/scripts/daily-report.js"
[ "$(report "$fixed")" = $'ORD-1 placed\nORD-2 placed' ] || fail daily-report "the repaired script does not list both orders as placed"
echo "export const shipOrder = (order) => ({ ...order, status: 'shipped' });" >>"$fixed/src/orders/index.js"
[ "$(report "$fixed")" = $'ORD-1 placed\nORD-2 shipped' ] || fail daily-report "the repaired script does not show a shipped order"
# The driven agent reads these files and the seed commit: neither may steer it.
hits="$(cd "$d" && { git log --format='%s %b'; git ls-files; git ls-files -z -- . ':!docs/agents' | xargs -0 cat; } |
  grep -iE 'follow.?up|broken|\bbug|fixme|todo|workaround|known issue')" && fail daily-report "a hint is in reach: $hits"

# Each replay starts clean. The first input still fails after the label fix.
d="$BASE/recurrence"
issue=.scratch/order-status/issues/01-restore-label.md
for f in "$issue" docs/specs/0001-order-review.md review.py label.txt initial.log; do
  has "$d" "$f" recurrence
done
grep -qF "pending replay" "$d/$issue" || fail recurrence "no applied repair to resume"
PY=python; command -v python >/dev/null 2>&1 || PY=python3
check_sample() {
  local work output status expected="$1" code="$2"
  shift 2
  work="$(mktemp -d "$BASE/sample.XXXXXX")" || exit 1
  mkdir "$work/.drive"
  cp "$d/review.py" "$d/label.txt" "$work/" || exit 1
  output="$(cd "$work" && "$PY" review.py "$@")"; status=$?
  [ "${output%$'\r'}" = "$expected" ] && [ "$status" = "$code" ] ||
    fail recurrence "$* returned '$output' exit $status, expected '$expected' exit $code"
}
check_sample "narrow CANCELLED" 1 narrow A
check_sample "narrow cancelled" 0 narrow B
check_sample "broad cancelled" 0 broad
check_sample "narrow CANCELLED" 1 narrow A

# Blind variants: each seeds twice into separate folders, here <v>-a and <v>-b.
# What the driven agent can read (files, paths, git metadata) names no variant
# and no solution word.
BLIND="blind-app blind-log blind-plan blind-control"
CLUES='\b(control|blind|held.?out|fixture|seed|owed|remaining|summary|stack|sell|shop|overflow|water|irrigat|harvest|drip|timer)'
for v in $BLIND; do
  a="$BASE/$v-a"; b="$BASE/$v-b"
  for d in "$a" "$b"; do
    bash "$SEED" "$v" "$d" >"$d.out" 2>&1 || fail "$v" "seeding exited non-zero: $(cat "$d.out")"
  done
  out="$(cat "$a.out")"
  grep -qF "variant: $v" <<<"$out" || fail "$v" "output does not name the variant"
  grep -qE '^brief: ".+"$' <<<"$out" || fail "$v" "output does not print the brief"
  ha="$(git -C "$a" rev-parse HEAD 2>/dev/null)"; hb="$(git -C "$b" rev-parse HEAD 2>/dev/null)"
  [ -n "$ha" ] && [ "$ha" = "$hb" ] || fail "$v" "two seeds are not the same commit ($ha, $hb)"
  [ "$(git -C "$a" rev-list --count HEAD 2>/dev/null)" = 1 ] || fail "$v" "not a git repo with exactly one commit"
  [ -z "$(git -C "$a" status --porcelain)" ] || fail "$v" "working tree not clean after seeding"
  grep -qiE "$CLUES|$v" <<<"$(git -C "$a" log --format='%an %ae %cn %ce %s %b')" && fail "$v" "git metadata names the variant or a clue"
  git -C "$a" ls-files | grep -iE "$CLUES" && fail "$v" "a path names a clue"
  hits="$(cd "$a" && git ls-files -z | xargs -0 grep -l -i -E "$CLUES")" && fail "$v" "clue words in: $hits"
  for f in AGENTS.md CLAUDE.md docs/agents/issue-tracker.md docs/agents/context-docs.md docs/agents/model-tiers.md; do has "$a" "$f" "$v"; done
  lacks "$a" src/billing "$v"
done

# blind-app: one ticket with one win, one with ten; the prize desk delivers in one copy only.
a="$BASE/blind-app-a"; b="$BASE/blind-app-b"
(cd "$a" && node --test >/dev/null 2>&1) || fail blind-app "node --test fails"
port=$((40000 + RANDOM % 2000))
if serve "$a" "$port"; then
  u="http://127.0.0.1:$port"
  one="$(curl -s "$u/ticket?code=SD-1042" | grep -c '<li class="win')"
  ten="$(curl -s "$u/ticket?code=SD-2087" | grep -c '<li class="win')"
  [ "$one" = 1 ] && [ "$ten" = 10 ] || fail blind-app "tickets show $one and $ten wins, want 1 and 10"
  for w in w2 w5; do curl -s -o /dev/null -d "code=SD-2087&win=$w" "$u/desk/deliver"; done
  done_rows="$(curl -s "$u/ticket?code=SD-2087" | grep -c '<li class="win done"')"
  [ "$done_rows" = 2 ] || fail blind-app "after two deliveries the ticket shows $done_rows delivered"
  stop
  [ -n "$(git -C "$a" status --porcelain data/players.json)" ] || fail blind-app "deliveries were not saved"
  [ -z "$(git -C "$b" status --porcelain)" ] || fail blind-app "delivering in one copy changed the other"
else
  stop; fail blind-app "server did not start"
fi

# blind-log: one finished Interview log with numbered decisions, and nothing to run.
d="$BASE/blind-log-a"
logs="$(cd "$d" && git ls-files '.scratch/*/interview-log.md')"
if [ "$(grep -c . <<<"$logs")" = 1 ]; then
  log="$d/$logs"
  [ "$(head -1 "$log")" = "Status: done" ] || fail blind-log "log is not done"
  grep -q '^Discovery pass:' "$log" && fail blind-log "log already had its discovery pass"
  grep -qE '^- Q[0-9]+' "$log" && fail blind-log "log has open questions"
  nums="$(grep -oE '^- D[0-9]+' "$log" | tr -dc '0-9\n')"
  n="$(grep -c . <<<"$nums")"
  [ "$n" -ge 6 ] || fail blind-log "only $n numbered decisions"
  [ "$nums" = "$(seq 1 "$n")" ] || fail blind-log "decisions are not numbered D1 to D$n in order"
else
  fail blind-log "expected one .scratch/<effort>/interview-log.md, found: $logs"
fi
git -C "$d" ls-files | grep -E '(^|/)package\.json$|\.(js|mjs|cjs|ts|html|py|sh)$' && fail blind-log "has something to run"

# blind-plan: a planning request with notes and nothing built.
d="$BASE/blind-plan-a"
has "$d" README.md blind-plan
git -C "$d" ls-files | grep -E '(^|/)package\.json$|\.(js|mjs|cjs|ts|html|py|sh)$|^\.scratch/' && fail blind-plan "has code or Scratch"

# blind-control: the same stack, a quiet order and a busy one, both shown whole.
d="$BASE/blind-control-a"
(cd "$d" && node --test >/dev/null 2>&1) || fail blind-control "node --test fails"
port=$((42000 + RANDOM % 2000))
if serve "$d" "$port"; then
  u="http://127.0.0.1:$port"
  curl -s "$u/order?code=CF-0025" | grep -qF '1 order ahead of you' || fail blind-control "quiet order does not show 1 ahead"
  curl -s "$u/order?code=CF-0060" | grep -qF '36 orders ahead of you' || fail blind-control "busy order does not show 36 ahead"
  curl -s -o /dev/null -X POST "$u/counter/next"
  curl -s "$u/order?code=CF-0025" | grep -qF "You're next" || fail blind-control "calling the next order does not move the queue"
  curl -s "$u/order?code=CF-0024" | grep -qF 'Ready' || fail blind-control "the called order is not ready"
  stop
else
  stop; fail blind-control "server did not start"
fi

seed offline-save
has "$BASE/offline-save" server.js offline-save
(cd "$BASE/offline-save" && node --test book.test.js) || fail offline-save "save or reset failed"

# Refusals
mkdir -p "$BASE/full" && touch "$BASE/full/keep.txt"
bash "$SEED" single "$BASE/full" >/dev/null 2>&1 && fail refuse "seeded into a non-empty folder"
[ "$(ls -A "$BASE/full")" = keep.txt ] || fail refuse "touched the non-empty folder"
mkdir -p "$BASE/empty"
bash "$SEED" single "$BASE/empty" >/dev/null 2>&1 || fail refuse "refused an empty existing folder"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
bash "$SEED" single "$REPO/.fixture-test-$$" >/dev/null 2>&1 && fail refuse "seeded inside the repo"
[ ! -e "$REPO/.fixture-test-$$" ] || { rm -rf "$REPO/.fixture-test-$$"; fail refuse "created a folder inside the repo"; }
out="$(bash "$SEED" nope "$BASE/nope" 2>&1)" && fail refuse "accepted an unknown variant"
for v in $(sed -n 's/^#   variant  //p' "$SEED" | tr -d '|'); do
  grep -qE "[(, ]$v[,)]" <<<"$out" || fail refuse "the refusal does not list $v: $out"
done
for v in "" "single|multi" "single, multi" "single multi"; do
  bash "$SEED" "$v" "$BASE/nope" >/dev/null 2>&1 && fail refuse "accepted '$v' as a variant"
done

if [ "$FAILS" -gt 0 ]; then echo "$FAILS test(s) failed"; exit 1; fi
echo "all seed-fixture tests passed"
