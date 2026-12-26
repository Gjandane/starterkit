#!/usr/bin/env bash
# Tests for scripts/drive-skill.sh through its command line, offline: which
# plugin version each turn loads, and how each turn is kept out of the source
# checkout (deny rules, the drive-skill-hook.py hook, no variable naming it),
# driven from a disposable checkout against a fake Claude CLI that records its
# arguments and environment and keeps what it was given.
# Exit 1 on any failure.
# Usage: scripts/test-drive-skill.sh
# Covers: scripts/drive-skill.sh scripts/tier.sh scripts/plugin-copy.sh scripts/fixture-git.sh scripts/drive-skill-hook.py
set -uo pipefail
# The pre-commit hook runs this test with GIT_DIR, GIT_INDEX_FILE and the like
# set for the real repo; drop them so each git call sees the disposable checkout.
unset $(git rev-parse --local-env-vars)

HERE="$(cd "$(dirname "$0")" && pwd)"
BASE="$(mktemp -d)"
trap 'rm -rf "$BASE"' EXIT
# Plugin copies land here, so the test leaves none behind.
mkdir -p "$BASE/tmp"; export TMPDIR="$BASE/tmp"

FAILS=0
fail() { echo "FAIL $1: $2"; FAILS=$((FAILS + 1)); }
mixed() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
PY=""; for c in python3 python; do "$c" -c "" >/dev/null 2>&1 && { PY="$c"; break; }; done
[ -n "$PY" ] || { echo "FAIL python not found"; exit 1; }

# A disposable checkout with the plugin in a subfolder and a space in its path,
# as in this repo.
# Committed skill text, then different working-tree text, plus a Scratch marker.
REPO="$BASE/the repo"; PLUGIN="$REPO/kit"; SKILL="$PLUGIN/skills/engineering/demo"
mkdir -p "$PLUGIN/scripts" "$PLUGIN/.claude-plugin" "$SKILL" "$PLUGIN/.scratch"
cp "$HERE"/*.sh "$HERE/drive-skill-hook.py" "$PLUGIN/scripts/"
echo '{"name":"demo-kit","skills":["./skills/engineering/demo"]}' >"$PLUGIN/.claude-plugin/plugin.json"
echo '{"name":"demo-market","plugins":[{"name":"demo-kit","source":"./"}]}' >"$PLUGIN/.claude-plugin/marketplace.json"
echo "committed skill" >"$SKILL/SKILL.md"
echo "committed sibling" >"$SKILL/REFERENCE.md"
echo "private" >"$PLUGIN/.scratch/marker"
mkdir -p "$REPO/docs/agents"
printf '%s\n' '| Tier | Claude Code | Claude Code effort | Codex | Codex effort |' '| --- | --- | --- | --- | --- |' \
  '| `heavy` | `other` | `other` | `other` | `other` |' \
  '| `standard` | `fixture-claude` | `medium` | `fixture-codex` | `high` |' >"$REPO/docs/agents/model-tiers.md"
unset MODEL EFFORT
git -C "$REPO" init -q
git -C "$REPO" add -A 2>/dev/null
git -C "$REPO" -c user.name=t -c user.email=t@example.com -c core.hooksPath=/dev/null commit -qm base
REF="$(git -C "$REPO" rev-parse HEAD)"
echo "edited skill" >"$SKILL/SKILL.md"
echo "new sibling" >"$SKILL/NEW.md"
echo '{"name":"demo-kit","version":"edited","skills":["./skills/engineering/demo"]}' >"$PLUGIN/.claude-plugin/plugin.json"
DRIVE="$PLUGIN/scripts/drive-skill.sh"

# Fake CLI: one folder per call, holding its arguments (one per line) and a copy
# of the plugin folder it was given. Answers with the resumed id or a new one.
CALLS="$BASE/calls"; mkdir -p "$CALLS" "$BASE/bin"; export CALLS
cat >"$BASE/bin/claude" <<'EOF'
#!/usr/bin/env bash
n=$(( $(ls "$CALLS" | wc -l) + 1 )); me="$CALLS/$n"; mkdir "$me"
printf '%s\n' "$@" >"$me/args"
env >"$me/env"
sid="s-$n"
while [ $# -gt 0 ]; do
  case "$1" in
    --plugin-dir) cp -R "$2" "$me/plugin" ;;
    --resume) sid="$2" ;;
  esac
  shift
done
inventory='"tools":[],"mcp_servers":[]'
printf '{"type":"system","subtype":"init","session_id":"%s",%s}\n' "$sid" "${FAKE_INVENTORY:-$inventory}"
echo '{"type":"assistant","message":{"content":[{"type":"text","text":"hello from fake"}]}}'
echo '{"type":"result","is_error":false,"session_id":"'"$sid"'"}'
EOF
chmod +x "$BASE/bin/claude"
export PATH="$BASE/bin:$PATH"
[ "$(command -v claude)" = "$BASE/bin/claude" ] || { echo "FAIL the fake claude is not first on PATH"; exit 1; }

calls() { ls "$CALLS" | wc -l | tr -d ' '; }
# Values of a flag in call <n>, one per line.
flag() { awk -v f="$2" 'hit{print; hit=0} $0==f{hit=1}' "$CALLS/$1/args"; }
session() { sed -n 's/^session: //p' <<<"$1" | tr -d '\r'; }
text() { tr -d '\r' <"$CALLS/$1/plugin/skills/engineering/demo/$2" 2>/dev/null; }
# Every value of a list flag in call <n>, one per line.
values() { awk -v f="$2" '$0==f{hit=1; next} hit&&/^-/{hit=0} hit' "$CALLS/$1/args"; }
# The permission-rule spelling of an absolute folder: //c/Users/... on Windows.
rule_path() {
  local m; m="$(mixed "$1")"
  case "$m" in ?:/*) printf '//%s/%s' "$(printf %s "${m%%:*}" | tr 'A-Z' 'a-z')" "${m#?:/}" ;; *) printf '/%s' "$m" ;; esac
}
# hook <command> <tool> <field> <value>: run a hook command on one tool call
# whose input holds that field; prints deny or allow.
hook() {
  MSYS_NO_PATHCONV=1 "$PY" -c 'import json,sys; print(json.dumps({"tool_name": sys.argv[1], "tool_input": {sys.argv[2]: sys.argv[3]}}))' "$2" "$3" "$4" \
    | bash -c "$1" | grep -qF '"deny"' && echo deny || echo allow
}

# guarded <case> <n> <folder>...: call n denies the file tools each folder, gets
# no variable that names one, and runs a hook that refuses a call naming one but
# lets the workdir and the plugin copy through.
guarded() {
  local c="$1" n="$2" f t cmd dir hits; shift 2
  dir="$(flag "$n" --plugin-dir)"
  grep -q '^OLDPWD=' "$CALLS/$n/env" && fail "$c" "the run got $(grep '^OLDPWD=' "$CALLS/$n/env")"
  for f in "$@"; do
    for t in Read Edit Write Glob Grep; do
      values "$n" --disallowedTools | tr -d '\r' | grep -qxF "$t($(rule_path "$f")/**)" || fail "$c" "no deny rule $t($(rule_path "$f")/**)"
    done
    hits="$(grep -F -e "$f" -e "$(mixed "$f")" -e "$(cygpath -w "$f" 2>/dev/null || printf '%s' "$f")" "$CALLS/$n/env" | tr '\n' ' ')"
    [ -z "$hits" ] || fail "$c" "the run's environment names $f: $hits"
  done
  cmd="$("$PY" -c 'import json,sys; print(json.loads(sys.argv[1])["hooks"]["PreToolUse"][0]["hooks"][0]["command"])' "$(flag "$n" --settings)" 2>/dev/null | tr -d '\r')"
  [ -n "$cmd" ] || { fail "$c" "no PreToolUse hook in --settings '$(flag "$n" --settings)'"; return; }
  for f in "$@"; do
    [ "$(hook "$cmd" Read file_path "$(mixed "$f")/kit/.scratch/marker")" = deny ] || fail "$c" "the hook lets a Read of $f through"
  done
  [ "$(hook "$cmd" Bash command "cat '$(mixed "$WORKDIR")/note.txt'")" = allow ] || fail "$c" "the hook refuses the workdir"
  [ "$(hook "$cmd" Bash command "cat > /tmp/t.mjs <<'EOF'")" = deny ] || fail "$c" "shared probe /tmp/t.mjs allowed"
  [ "$(hook "$cmd" Bash command "cat > .probes/t.mjs")" = allow ] || fail "$c" "fixture probe refused"
  [ "$(hook "$cmd" Read file_path "$dir/skills/engineering/demo/SKILL.md")" = allow ] || fail "$c" "the hook refuses the plugin copy"
}

# clean <case> <n>: call n got the user's settings left out, and only a copy that
# holds the manifests and skills and nothing else.
clean() {
  local dir add
  [ "$(flag "$2" --setting-sources)" = "project,local" ] || fail "$1" "--setting-sources is '$(flag "$2" --setting-sources)'"
  dir="$(flag "$2" --plugin-dir)"
  [ -n "$dir" ] || fail "$1" "no --plugin-dir"
  [ "$(ls -A "$CALLS/$2/plugin" 2>/dev/null | tr '\n' ' ')" = ".claude-plugin skills " ] \
    || fail "$1" "plugin folder holds: $(ls -A "$CALLS/$2/plugin" 2>/dev/null | tr '\n' ' ')"
  grep -qF demo-kit "$CALLS/$2/plugin/.claude-plugin/plugin.json" 2>/dev/null || fail "$1" "no plugin.json"
  grep -qF demo-market "$CALLS/$2/plugin/.claude-plugin/marketplace.json" 2>/dev/null || fail "$1" "no marketplace.json"
  [ "$(text "$2" REFERENCE.md)" = "committed sibling" ] || fail "$1" "sibling file missing"
  case "$(mixed "$dir")/" in "$(mixed "$REPO")"/*) fail "$1" "--plugin-dir is in the source checkout: $dir" ;; esac
  while IFS= read -r add; do
    [ -z "$add" ] && continue
    case "$(mixed "$add")/" in "$(mixed "$dir")"/*) ;; *) fail "$1" "--add-dir is outside the copy: $add" ;; esac
  done < <(flag "$2" --add-dir)
  guarded "$1" "$2" "$REPO"
}

# Start without a ref: the working tree as it is, edits and new files included.
# Both are driven from inside the checkout, with a Git ceiling that names it,
# as a desktop-app worktree session sets one.
W="$BASE/work"; WORKDIR="$W"
export GIT_CEILING_DIRECTORIES="$(mixed "$REPO")/.claude/worktrees"
out="$(cd "$PLUGIN" && bash "$DRIVE" "$W" "hi" 2>&1)"; code=$?
[ $code = 0 ] || fail start "exit $code: $out"
[ "$(calls)" = 1 ] || fail start "$(calls) CLI calls, want 1"
grep -qF "hello from fake" <<<"$out" || fail start "agent text not streamed: $out"
[ "$(session "$out")" = s-1 ] || fail start "session id not printed: $out"
clean start 1
# A saved turn is evidence only with the words that were typed, on one line.
[ "$(sed -n 's/^prompt: //p' <<<"$out" | tr -d '\r')" = hi ] || fail prompt "typed words not printed: $out"
[ "$(flag 1 --model)" = fixture-claude ] || fail model "used '$(flag 1 --model)', want the configured standard model"
[ "$(flag 1 --effort)" = medium ] || fail effort "used '$(flag 1 --effort)', want the configured standard effort"
[ "$(text 1 SKILL.md)" = "edited skill" ] || fail start "loaded '$(text 1 SKILL.md)', want the working-tree text"
[ "$(text 1 NEW.md)" = "new sibling" ] || fail start "uncommitted sibling file missing"
grep -qF '"edited"' "$CALLS/1/plugin/.claude-plugin/plugin.json" || fail start "manifest is not the working-tree one"

# Edit the source, then resume by id: the same copy, still the turn-one text.
echo "later skill" >"$SKILL/SKILL.md"
out="$(cd "$PLUGIN" && MODEL=override EFFORT=low bash "$DRIVE" "$W" "go on" s-1 2>&1)"; code=$?
[ $code = 0 ] || fail resume "exit $code: $out"
[ "$(flag 2 --resume)" = s-1 ] || fail resume "did not resume the id: $(flag 2 --resume)"
[ "$(session "$out")" = s-1 ] || fail resume "session id not printed: $out"
clean resume 2
[ "$(flag 2 --model) $(flag 2 --effort)" = "override low" ] || fail model "resume ignored MODEL or EFFORT"
[ "$(flag 2 --plugin-dir)" = "$(flag 1 --plugin-dir)" ] || fail resume "loaded another copy: $(flag 2 --plugin-dir)"
[ "$(text 2 SKILL.md)" = "edited skill" ] || fail resume "loaded '$(text 2 SKILL.md)', want the turn-one text"

# A fresh workdir sees the edit, and so does a new session in the old workdir,
# which leaves the first session on its own copy.
unset GIT_CEILING_DIRECTORIES
WORKDIR="$BASE/fresh"; bash "$DRIVE" "$BASE/fresh" "hi" >/dev/null 2>&1
clean fresh 3
[ "$(text 3 SKILL.md)" = "later skill" ] || fail fresh "loaded '$(text 3 SKILL.md)', want the edit"
bash "$DRIVE" "$W" "hi" >/dev/null 2>&1
[ "$(text 4 SKILL.md)" = "later skill" ] || fail second-session "loaded '$(text 4 SKILL.md)', want the edit"
out="$(bash "$DRIVE" "$W" $'go\nsession: on' s-1 2>&1)"
[ "$(sed -n 's/^prompt: //p' <<<"$out" | tr -d '\r')" = "go session: on" ] || fail prompt "a later turn's typed words not on one line: $out"
[ "$(session "$out")" = s-1 ] || fail prompt "the typed words hide the session id: $out"
[ "$(text 5 SKILL.md)" = "edited skill" ] || fail second-session "the first session now loads '$(text 5 SKILL.md)'"

# An id with no recorded copy is refused before the CLI runs, never run on newer text.
before="$(calls)"
out="$(bash "$DRIVE" "$W" "go on" s-unknown 2>&1)"; code=$?
[ $code != 0 ] || fail no-copy "exit 0 for a session with no copy"
[ "$(calls)" = "$before" ] || fail no-copy "ran the CLI"

# --ref loads the committed version despite the different working tree, and a
# resume without the flag stays on it.
WORKDIR="$BASE/ref"; out="$(bash "$DRIVE" "$BASE/ref" "hi" --ref "$REF" 2>&1)"; code=$?
[ $code = 0 ] || fail ref "exit $code: $out"
clean ref 6
[ "$(text 6 SKILL.md)" = "committed skill" ] || fail ref "loaded '$(text 6 SKILL.md)', want the committed text"
[ ! -e "$CALLS/6/plugin/skills/engineering/demo/NEW.md" ] || fail ref "holds a file the ref does not have"
grep -qF '"edited"' "$CALLS/6/plugin/.claude-plugin/plugin.json" && fail ref "manifest is not the committed one"
bash "$DRIVE" "$BASE/ref" "go on" s-6 >/dev/null 2>&1
clean ref-resume 7
[ "$(text 7 SKILL.md)" = "committed skill" ] || fail ref-resume "loaded '$(text 7 SKILL.md)', want the committed text"

# An unknown or missing ref, and a ref on a resume, fail before the CLI runs
# and leave no copy behind.
before="$(calls)"; copies="$(ls "$TMPDIR" | wc -l)"
out="$(bash "$DRIVE" "$BASE/bad" "hi" --ref no-such-ref 2>&1)"; code=$?
[ $code != 0 ] || fail bad-ref "exit 0"
grep -qF "no-such-ref" <<<"$out" || fail bad-ref "no line names the ref: $out"
bash "$DRIVE" "$BASE/bad" "hi" --ref >/dev/null 2>&1 && fail no-ref-value "exit 0"
bash "$DRIVE" "$BASE/bad" "hi" --ref "" >/dev/null 2>&1 && fail empty-ref "exit 0"
bash "$DRIVE" "$W" "go on" s-1 --ref "$REF" >/dev/null 2>&1 && fail resume-ref "exit 0"
[ "$(calls)" = "$before" ] || fail bad-ref "ran the CLI"
[ "$(ls "$TMPDIR" | wc -l)" = "$copies" ] || fail bad-ref "left a copy behind"

# NO_GIT=1 keeps a fixture outside Git on start and on a resume that omits it.
NO_GIT=1 bash "$DRIVE" "$BASE/nogit" "hi" >/dev/null 2>&1 || fail nogit "start failed"
sid="s-$(calls)"
[ ! -e "$BASE/nogit/.git" ] || fail nogit "start turn put the fixture in Git"
bash "$DRIVE" "$BASE/nogit" "go on" "$sid" >/dev/null 2>&1 || fail nogit "resume failed"
[ ! -e "$BASE/nogit/.git" ] || fail nogit "resume turn put the fixture in Git"
[ -d "$W/.git" ] || fail git "a default fixture is not in Git"
before="$(calls)"
NO_GIT=1 bash "$DRIVE" "$W" "hi" >/dev/null 2>&1 && fail nogit-repo "accepted a folder already in Git"
[ "$(calls)" = "$before" ] || fail nogit-repo "ran the CLI"

# The driver's own logs stay out of the fixture's Git view on every turn: in a
# fresh fixture, in a folder that was already a repo, and where .git is a file.
mkdir -p "$BASE/oldrepo"; git -C "$BASE/oldrepo" init -q
git -C "$REPO" -c core.hooksPath=/dev/null worktree add -q --detach "$BASE/wtfix" 2>/dev/null || fail git-view "git worktree add failed"
for f in "$W" "$BASE/oldrepo" "$BASE/wtfix"; do
  bash "$DRIVE" "$f" "hi" >/dev/null 2>&1 || fail git-view "turn failed in $f"
  [ -d "$f/.drive" ] || fail git-view "no .drive in $f, so the case proves nothing"
  git -C "$f" status --porcelain | grep -qF .drive && fail git-view "$(basename "$f"): git status shows .drive"
done

# Driven from a Git worktree: the main checkout is denied too, and a workdir
# inside it is refused before the CLI runs.
git -C "$REPO" -c core.hooksPath=/dev/null worktree add -q "$BASE/tree" 2>/dev/null || fail worktree "git worktree add failed"
WORKDIR="$BASE/twork"; bash "$BASE/tree/kit/scripts/drive-skill.sh" "$BASE/twork" "hi" >/dev/null 2>&1 || fail worktree "start failed"
guarded worktree "$(calls)" "$BASE/tree" "$REPO"
before="$(calls)"
bash "$BASE/tree/kit/scripts/drive-skill.sh" "$REPO/inside" "hi" >/dev/null 2>&1 && fail worktree-main "accepted a workdir in the main checkout"
[ "$(calls)" = "$before" ] || fail worktree-main "ran the CLI"
[ ! -e "$REPO/inside" ] || fail worktree-main "made the workdir"

# The hook alone: every spelling of a guarded folder is refused, in any field of
# any tool; a sibling with a longer name, the workdir and a bad call are not.
M="$(mixed "$REPO")"; H="\"$PY\" \"$(mixed "$PLUGIN/scripts/drive-skill-hook.py")\""
G="$H \"$M\""; D="${M%%:*}"; P="kit/.scratch/marker"
[ "$D" != "$M" ] && U="/$(printf %s "$D" | tr 'A-Z' 'a-z')/${M#?:/}" || U="$M"
HOME_M="$(mixed "$HOME")"
for s in "Read file_path $M/$P" "Read file_path ${M//\//\\}\\${P//\//\\}" "Read file_path $U/$P" \
    "Glob path $(printf %s "$M" | tr 'a-z' 'A-Z')" "Grep path $(sed 's|/|\\|1; s|/|//|2' <<<"$M")/kit" \
    "Bash command cat \"${M%/*}\"/${M##*/}/$P" "Bash command cat ${M// /\\ }/$P" "Write content see $M/$P" \
    "Agent prompt read $U"; do
  read -r t k v <<<"$s"
  [ "$(hook "$G" "$t" "$k" "$v")" = deny ] || fail hook "let through $t $k: $v"
done
[ "$(hook "$G" Write file_path /tmp/t.mjs)" = deny ] || fail hook "shared probe write allowed"
[ "$(hook "$G" Write content 'cat > /tmp/t.mjs')" = allow ] || fail hook "refused sample text"
[ "$(hook "$G" Bash command 'cat > /tmp/unique/t.mjs')" = allow ] || fail hook "refused nested probe"
case "$M/" in "$HOME_M"/*) [ "$(hook "$G" Bash command "cat ~${M#"$HOME_M"}/$P")" = deny ] || fail hook "let through ~${M#"$HOME_M"}/$P" ;; esac
for s in "Read file_path $M-other/$P" "Bash command ls $(mixed "$W")" "Read file_path $(flag 1 --plugin-dir)/skills/engineering/demo/SKILL.md"; do
  read -r t k v <<<"$s"
  [ "$(hook "$G" "$t" "$k" "$v")" = allow ] || fail hook "refused $t $k: $v"
done
[ "$(hook "$H" Bash command "ls")" = deny ] || fail hook "no folder given, but the call ran"
[ "$(echo 'not json' | bash -c "$G" | grep -c '"deny"')" = 1 ] || fail hook "a bad event was not refused"

# Preapproval alone left Grep and connected servers available in a pilot.
grep -qxF -- '--tools' "$CALLS/1/args" && fail default "unexpected tool restriction"
review() {
  READ_ONLY_REVIEW=1 TOOLS="Read Grep" FAKE_INVENTORY="$1" bash "$DRIVE" "$BASE/review" "hi"
}
review '"tools":["Read"],"mcp_servers":[]' >/dev/null || fail review "Read alone rejected"
n="$(calls)"
[ "$(values "$n" --tools)" = Read ] || fail review "expected --tools Read"
[ "$(values "$n" --allowedTools)" = Read ] || fail review "expected only Read preapproved"
grep -qxF -- '--strict-mcp-config' "$CALLS/$n/args" || fail review "MCP configuration unrestricted"
for inventory in '"tools":["Read","Grep"],"mcp_servers":[]' '"tools":["Read"],"mcp_servers":[{}]' '"tools":["Read"]'; do
  out="$(review "$inventory" 2>&1)" && fail review "accepted $inventory"
  grep -qF 'FAIL review inventory' <<<"$out" || fail review "missing inventory error for $inventory"
done

[ $FAILS = 0 ] && echo "ok drive-skill" || exit 1
