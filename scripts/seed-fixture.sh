#!/usr/bin/env bash
# Seed a Billing and Orders fixture app into a fresh folder outside this repo,
# for Verify steps that drive skills against it. The folder becomes a git repo
# with one commit; the app's tests run with `node --test`, no install needed.
# Usage: scripts/seed-fixture.sh <variant> <folder>
#   variant  single | multi | shipped | index-only | effort | base-failure
#   folder   absent or empty, outside this repo, as /c/... or C:/...
# Variants:
#   single      billing and orders Modules, setup docs (local tracker,
#               single-context, model tiers), no Context docs
#   multi       Billing and Orders as two configured contexts, each with its
#               own Architecture doc and glossary, a root context map
#               (GLOSSARY-MAP.md and ARCHITECTURE.md) and a shared Spec index
#   shipped     single plus Context docs, one shipped Billing spec in the
#               Spec index and one ADR that governs Billing
#   index-only  single plus glossary, ADRs, Architecture doc and three
#               numbered specs, with no Spec index
#   effort      single plus a building Orders spec in the Spec index and its
#               effort, .scratch/order-status/, with two unblocked Issues
#   base-failure  effort plus an old test that already fails on the base
#               (`node --test` exits 1) and Issue 01's Verify split into a
#               new-test step and a full-suite step. Drives builder's Base
#               failure procedure (spec 0009) and its bar rule: the new function
#               makes the header comment of src/orders/index.js stale, a nit the
#               reviewers flag in some runs
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$(git -C "$ROOT" rev-parse --show-toplevel 2>/dev/null || echo "$ROOT")"
REPO="$(cd "$REPO" && pwd)"
FIX="$HERE/fixtures"
SEEDS="$ROOT/skills/engineering/setup-skills"

[ $# -eq 2 ] || { sed -n '5,7p' "$0"; exit 2; }
VARIANT="$1"
case "$VARIANT" in single|multi|shipped|index-only|effort|base-failure) ;; *) echo "FAIL unknown variant '$VARIANT' (single, multi, shipped, index-only, effort, base-failure)"; exit 2 ;; esac

# Turn any form (C:/..., C:\..., /tmp/...) into /c/... so drive-skill.sh accepts it.
to_unix() {
  local p="$1"
  if command -v cygpath >/dev/null 2>&1; then
    p="$(cygpath -m "$p")"
    case "$p" in [A-Za-z]:/*) p="/$(printf '%s' "${p:0:1}" | tr 'A-Z' 'a-z')${p:2}" ;; esac
  fi
  case "$p" in /*) ;; *) p="$(pwd)/$p" ;; esac
  printf '%s' "${p%/}"
}
WORK="$(to_unix "$2")"; REPO_U="$(to_unix "$REPO")"

# Every refusal runs before anything is created.
case "$WORK/" in "$REPO_U"/*) echo "FAIL folder must be outside $REPO_U"; exit 1 ;; esac
[ -e "$WORK" ] && [ ! -d "$WORK" ] && { echo "FAIL $WORK is a file"; exit 1; }
[ -d "$WORK" ] && [ -n "$(ls -A "$WORK")" ] && { echo "FAIL $WORK exists and is not empty"; exit 1; }
mkdir -p "$WORK" || exit 1

layer() { cp -R "$FIX/$1/." "$WORK/"; }

# Setup docs, from setup-skills' own seeds, with context-docs.md cut to one layout.
setup_docs() { # single | multi
  local keep="$1" drop
  [ "$keep" = single ] && drop="Multi-context repo" || drop="Single-context repo"
  mkdir -p "$WORK/docs/agents"
  cp "$SEEDS/issue-tracker-local.md" "$WORK/docs/agents/issue-tracker.md"
  cp "$SEEDS/model-tiers.md" "$WORK/docs/agents/model-tiers.md"
  # Drop the other layout's paragraph: its heading line through the blank line after its list.
  awk -v d="$drop" 'index($0,d)==1{skip=1;next} skip&&/^- /{list=1;next} skip&&list&&/^$/{skip=0;list=0;next} !skip' \
    "$SEEDS/context-docs.md" >"$WORK/docs/agents/context-docs.md"
  local summary; [ "$keep" = single ] && summary="Single-context" || summary="Multi-context"
  cat >"$WORK/AGENTS.md" <<EOF
## Agent skills

When a skill says "Load the \`X\` skill" and this harness has no skill tool, find that skill's \`SKILL.md\` and read it.

### Issue tracker

Local markdown under .scratch/<feature>/. See \`docs/agents/issue-tracker.md\`.

### Context docs

$summary. See \`docs/agents/context-docs.md\`.

### Model tiers

Tickets record a Model tier, never a model name. See \`docs/agents/model-tiers.md\`.
EOF
  printf '@AGENTS.md\n' >"$WORK/CLAUDE.md"
}

layer app
mv "$WORK/gitignore" "$WORK/.gitignore"
case "$VARIANT" in
  single) setup_docs single ;;
  multi) setup_docs multi; layer multi ;;
  shipped) setup_docs single; layer context; layer shipped ;;
  index-only) setup_docs single; layer context; layer index-only ;;
  effort) setup_docs single; layer effort ;;
  base-failure) setup_docs single; layer effort; layer base-failure ;;
esac

git -C "$WORK" init -q || exit 1
git -C "$WORK" config core.autocrlf false # fixture files are LF; keeps add quiet on Windows
git -C "$WORK" add -A
git -C "$WORK" -c user.name="Fixture" -c user.email="fixture@example.invalid" \
  commit -q -m "Seed $VARIANT fixture" || { echo "FAIL initial commit"; exit 1; }

echo "folder: $WORK"
echo "variant: $VARIANT"
echo "test: node --test"
