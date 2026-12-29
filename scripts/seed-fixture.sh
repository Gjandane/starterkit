#!/usr/bin/env bash
# Seed a synthetic fixture into a fresh folder outside this repo,
# for Verify steps that drive skills against it. The folder becomes a git repo
# with one commit; the app's tests run with `node --test`, no install needed.
# Usage: scripts/seed-fixture.sh <variant> <folder>
#        scripts/seed-fixture.sh --from <local fixture> <branch> <folder>
#   --from  replay the committed branch alone, without refs from prior runs
#   variant  single | multi | shipped | index-only | effort | base-failure | daily-report | recurrence | greeting | room | blind-app | blind-log | blind-plan | blind-control | offline-save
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
#   daily-report  effort plus a report script that crashes on the base.
#               Issue 01's Verify runs it for existing behaviour and can close
#               without it. Issue 02's needs it working for new behaviour, and
#               its Constraints rule out changing or bypassing it. Drives
#               builder's Follow-ups rule
#   recurrence  applied label repair awaiting replay. Narrow A fails and B
#               passes from clean starts. Requires Python 3.
#   greeting    small offline command with a narrow plan and seven tests
#   room        fictional desk and wall bed, with a follow-up choice
#   offline-save  fictional address book with slow and fixed saves
# Blind variants (spec 0013's comparative Eval) hold only setup docs and their
# own files, with no Billing and Orders app. Each seed is the same commit, with
# neutral git metadata, and the output prints the brief to send:
#   blind-app   an offline phone game with made-up players holding one and
#               ten wins, a prize desk that delivers one win at a time
#   blind-log   a finished Interview log of numbered decisions, no code
#   blind-plan  a planning request with no project files
#   blind-control  an offline app of the same size whose ordinary and
#               busy cases both work
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$(git -C "$ROOT" rev-parse --show-toplevel 2>/dev/null || echo "$ROOT")"
REPO="$(cd "$REPO" && pwd)"
FIX="$HERE/fixtures"
SEEDS="$ROOT/skills/engineering/setup-skills"

if [ "${1:-}" = --from ]; then
  [ $# -eq 4 ] || { sed -n '5,9p' "$0"; exit 2; }
  source_dir="$(cd "$2" && pwd -P)" || exit 1
  branch="$3"
  commit="$(git -C "$source_dir" show-ref --verify --hash "refs/heads/$branch")" \
    || { echo "FAIL missing local branch $branch"; exit 1; }
  set -- --from "$4"
else
  [ $# -eq 2 ] || { sed -n '5,9p' "$0"; exit 2; }
fi
VARIANT="$1"
VARIANTS="single|multi|shipped|index-only|effort|base-failure|daily-report|recurrence|greeting|room|blind-app|blind-log|blind-plan|blind-control|offline-save"
[[ "$VARIANT" = --from || "$VARIANT" =~ ^($VARIANTS)$ ]] || { echo "FAIL unknown variant '$VARIANT' (${VARIANTS//|/, })"; exit 2; }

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

if [ "$VARIANT" = --from ]; then
  git clone -q --local --no-hardlinks --no-tags --single-branch --branch "$branch" -- "$source_dir" "$WORK" || exit 1
  git -C "$WORK" remote remove origin || exit 1
  [ "$(git -C "$WORK" rev-parse HEAD)" = "$commit" ] || { echo "FAIL $branch changed during replay setup"; exit 1; }
  echo "folder: $WORK"
  echo "replay: $branch at $commit"
  exit 0
fi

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

case "$VARIANT" in blind-*|greeting|room|offline-save) layer "$VARIANT" ;; *) layer app ;; esac || exit 1
[ -f "$WORK/gitignore" ] && mv "$WORK/gitignore" "$WORK/.gitignore"
case "$VARIANT" in
  single) setup_docs single ;;
  multi) setup_docs multi; layer multi ;;
  shipped) setup_docs single; layer context; layer shipped ;;
  index-only) setup_docs single; layer context; layer index-only ;;
  effort) setup_docs single; layer effort ;;
  base-failure) setup_docs single; layer effort; layer base-failure ;;
  daily-report) setup_docs single; layer effort; layer daily-report ;;
  recurrence) setup_docs single && layer recurrence || exit 1 ;;
  blind-*) setup_docs single ;;
esac

git -C "$WORK" init -q || exit 1
git -C "$WORK" config core.autocrlf false # fixture files are LF; keeps add quiet on Windows
git -C "$WORK" add -A
case "$VARIANT" in
  blind-*) # the driven agent reads git log: nothing in it may name the variant
    GIT_AUTHOR_DATE="2026-06-01T09:00:00Z" GIT_COMMITTER_DATE="2026-06-01T09:00:00Z" \
      git -C "$WORK" -c user.name="Dev" -c user.email="dev@example.invalid" \
      commit -q -m "Initial commit" || { echo "FAIL initial commit"; exit 1; } ;;
  *) git -C "$WORK" -c user.name="Fixture" -c user.email="fixture@example.invalid" \
      commit -q -m "Seed $VARIANT fixture" || { echo "FAIL initial commit"; exit 1; } ;;
esac

echo "folder: $WORK"
echo "variant: $VARIANT"
case "$VARIANT" in
  recurrence) echo "ticket: .scratch/order-status/issues/01-restore-label.md" ;;
  greeting) echo 'brief: "Audit this app: how could we improve it?"' ;;
  room) echo 'brief: "Help me plan the fictional room in README.md."'
        echo 'pick: "Tuck the bed under the desk."' ;;
  offline-save) echo "start: node server.js" ;;
  blind-app) echo 'brief: "Help me improve the player experience."'; echo "start: node server.js" ;;
  blind-log) echo 'brief: "What might we regret building this way?"' ;;
  blind-plan) echo 'brief: "Plan a vegetable garden. I travel one week in four."' ;;
  blind-control) echo 'brief: "Help me improve the customer experience."'; echo "start: node server.js" ;;
esac
case "$VARIANT" in room|blind-log|blind-plan) echo "test: none" ;; *) echo "test: node --test" ;; esac
