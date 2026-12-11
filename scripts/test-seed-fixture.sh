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
trap 'rm -rf "$BASE"' EXIT

FAILS=0
fail() { echo "FAIL $1: $2"; FAILS=$((FAILS + 1)); }
has() { [ -f "$1/$2" ] || fail "$3" "missing $2"; }
lacks() { [ ! -e "$1/$2" ] || fail "$3" "should not have $2"; }

COMMON_FILES="package.json src/billing/index.js src/orders/index.js AGENTS.md CLAUDE.md
docs/agents/issue-tracker.md docs/agents/context-docs.md docs/agents/model-tiers.md"

seed() { # variant: seeds $BASE/<variant>, output in $BASE/<variant>.out
  bash "$SEED" "$1" "$BASE/$1" >"$BASE/$1.out" 2>&1 || fail "$1" "seeding exited non-zero: $(cat "$BASE/$1.out")"
}

for v in single multi shipped index-only effort base-failure; do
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

# Refusals
mkdir -p "$BASE/full" && touch "$BASE/full/keep.txt"
bash "$SEED" single "$BASE/full" >/dev/null 2>&1 && fail refuse "seeded into a non-empty folder"
[ "$(ls -A "$BASE/full")" = keep.txt ] || fail refuse "touched the non-empty folder"
mkdir -p "$BASE/empty"
bash "$SEED" single "$BASE/empty" >/dev/null 2>&1 || fail refuse "refused an empty existing folder"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
bash "$SEED" single "$REPO/.fixture-test-$$" >/dev/null 2>&1 && fail refuse "seeded inside the repo"
[ ! -e "$REPO/.fixture-test-$$" ] || { rm -rf "$REPO/.fixture-test-$$"; fail refuse "created a folder inside the repo"; }
bash "$SEED" nope "$BASE/nope" >/dev/null 2>&1 && fail refuse "accepted an unknown variant"

if [ "$FAILS" -gt 0 ]; then echo "$FAILS test(s) failed"; exit 1; fi
echo "all seed-fixture tests passed"
