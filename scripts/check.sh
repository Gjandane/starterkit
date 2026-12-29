#!/usr/bin/env bash
# Structural checks for the plugin. Exit 1 if any rule is broken; each failure
# names the file and the rule. Built on scripts/list-skills.sh.
# Usage: scripts/check.sh [plugin-root]   (default: the folder above scripts/)
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "${1:-$HERE/..}" && pwd)"
cd "$ROOT"

FAILS=0
fail() { echo "FAIL $1: $2"; FAILS=$((FAILS + 1)); }

EMDASH=$(printf '\xe2\x80\x94')

# Every file the checks read, minus .git and node_modules. In a git checkout:
# tracked plus untracked-not-ignored, so session worktrees under
# .claude/worktrees/ stay out. Outside git: every file. Git names the deleted
# files in one call: a [ -f ] test per file took seconds on thousands of files.
all_files() {
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    # Dropped too: nested repos (end in /) and names git quotes, which no rule can open.
    awk 'FILENAME == ARGV[1] { gone[$0]; next } !($0 in gone) && !/\/$/ && !/^"/' \
      <(git ls-files -d) <(git ls-files -co --exclude-standard -- . ':(exclude).claude/worktrees')
  else
    find . -type f -not -path './.git/*' | sed 's|^\./||'
  fi | grep -Ev '(^|/)node_modules/' | sort
}

# Pass stamp: a run that passed records a fingerprint of every file it read
# (name and content) plus the check scripts. The next run on identical files
# reports the pass without re-checking, so a manual run before a commit makes
# the pre-commit hook's run instant. Any edit, new or deleted file breaks the
# match. Only in a git checkout. CHECK_FRESH=1 forces a full run.
STAMP=""; PRINT=""
mapfile -t FILES < <(all_files)
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  STAMP="$(git rev-parse --path-format=absolute --git-path starterkit-check-pass 2>/dev/null)"
  # --stdin-paths reads each path from the repo top, not the current folder.
  PREFIX="$(git rev-parse --show-prefix)"
  mapfile -t STAMP_HASHES < <(printf '%s\n' "${FILES[@]}" | sed "s|^|$PREFIX|" | git hash-object --no-filters --stdin-paths 2>/dev/null)
  # A file that failed to hash leaves the counts unequal: no fingerprint, full run.
  if [ "${#FILES[@]}" -gt 0 ] && [ "${#STAMP_HASHES[@]}" -eq "${#FILES[@]}" ]; then
    PRINT="$({ printf '%s\n' "$ROOT"; cat "$HERE/check.sh" "$HERE/list-skills.sh" "$HERE/count-words.py";
      paste <(printf '%s\n' "${FILES[@]}") <(printf '%s\n' "${STAMP_HASHES[@]}"); } | git hash-object --stdin)"
  fi
  if [ "${CHECK_FRESH:-0}" != 1 ] && [ -n "$PRINT" ] && [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$PRINT" ]; then
    echo "all checks passed (no file changed since the last passing run; CHECK_FRESH=1 to re-run)"
    exit 0
  fi
fi

# Speed: starting a process costs tens of milliseconds under Git Bash on
# Windows, so the rules match with bash builtins and run one grep per rule over
# every file, never one per file. A per-file loop over ~230 files took 70s.

declare -A INVOKED # skill name -> user | model
MANIFEST="$(cat .claude-plugin/plugin.json 2>/dev/null)"
TOP_README="$(cat README.md 2>/dev/null)"
declare -A BUCKET_README # bucket -> its README.md text

mapfile -t SKILLS < <(bash "$HERE/list-skills.sh" "$ROOT" 2>/dev/null | grep -E '^skills/' || true)
[ "${#SKILLS[@]}" -gt 0 ] || { fail "skills/" "no SKILL.md found"; }

# Each harness's user-invoked flag, read from every skill in one process.
declare -A FM_USER YAML_USER # SKILL.md or openai.yaml path -> 1
YAMLS=()
for f in "${SKILLS[@]}"; do [ -f "${f%/*}/agents/openai.yaml" ] && YAMLS+=("${f%/*}/agents/openai.yaml"); done
if [ "${#SKILLS[@]}" -gt 0 ]; then
  while IFS= read -r f; do FM_USER[$f]=1; done < <(awk 'FNR == 1 { on = ($0 == "---"); next }
    on && $0 == "---" { on = 0 }
    on && index($0, "disable-model-invocation:") == 1 { on = 0; sub(/^[^:]*: */, ""); if ($0 == "true") print FILENAME }' "${SKILLS[@]}")
fi
if [ "${#YAMLS[@]}" -gt 0 ]; then
  while IFS= read -r f; do YAML_USER[$f]=1; done < <(grep -lE '^[[:space:]]*allow_implicit_invocation:[[:space:]]*false' -- "${YAMLS[@]}")
fi

for f in "${SKILLS[@]}"; do
  dir="${f%/*}"; name="${dir##*/}"; bucket="${dir%/*}"; bucket="${bucket##*/}"
  [ -n "${BUCKET_README[$bucket]+x}" ] || BUCKET_README[$bucket]="$(cat "skills/$bucket/README.md" 2>/dev/null)"

  # Rule: promoted/misc placement against manifest and READMEs
  in_manifest=0; [[ $MANIFEST == *"\"./$dir\""* ]] && in_manifest=1
  if [ "$bucket" = misc ]; then
    [ "$in_manifest" = 1 ] && fail "$f" "misc skill is listed in .claude-plugin/plugin.json"
    [[ $TOP_README == *"skills/misc/$name/SKILL.md"* ]] && fail "README.md" "misc skill '$name' is referenced in the top-level README"
  else
    [ "$in_manifest" = 1 ] || fail "$f" "promoted skill missing from .claude-plugin/plugin.json skills array"
    [[ $TOP_README == *"$dir/SKILL.md"* ]] || fail "$f" "promoted skill not linked to its SKILL.md in README.md"
    [[ ${BUCKET_README[$bucket]} == *"./$name/SKILL.md"* ]] || fail "$f" "promoted skill not linked in skills/$bucket/README.md"
  fi
  if [ "$bucket" = misc ]; then
    [[ ${BUCKET_README[misc]} == *"./$name/SKILL.md"* ]] || fail "$f" "skill not linked in skills/misc/README.md"
  fi

  # Rule: invocation flags in both harnesses agree
  yaml="$dir/agents/openai.yaml"
  has_fm="${FM_USER[$f]:-0}"; has_yaml="${YAML_USER[$yaml]:-0}"
  if [ "$has_fm" = 1 ] || [ "$has_yaml" = 1 ]; then
    INVOKED[$name]=user
    [ "$has_fm" = 1 ] || fail "$f" "user-invoked skill lacks 'disable-model-invocation: true' (set in openai.yaml only)"
    [ "$has_yaml" = 1 ] || fail "$yaml" "user-invoked skill lacks 'allow_implicit_invocation: false' (set in SKILL.md only)"
  else
    INVOKED[$name]=model
  fi
done

# Alternation of every skill name plus the <skill> placeholder, for the Codex prefix rule.
CODEX_BARE="<skill>$(printf '|%s' "${!INVOKED[@]}")"

# grep_in <array name> <grep args>: one grep over every file in the array, and
# no output for an empty array (a grep given no file reads stdin and hangs).
grep_in() { local -n files_="$1"; shift; [ "${#files_[@]}" -gt 0 ] || return 1; grep "$@" -- "${files_[@]}"; }

# split_hit <line>: a "file:text" line from grep -H into HIT_FILE and HIT_TEXT.
# grep 3.0 prints a matching binary file as "Binary file <f> matches", whole.
split_hit() {
  if [[ $1 =~ ^Binary\ file\ (.+)\ matches$ ]]; then HIT_FILE="${BASH_REMATCH[1]}"; HIT_TEXT="$1"
  else HIT_FILE="${1%%:*}"; HIT_TEXT="${1#*:}"; fi
}

# Text files to scan, minus licence text. Every rule after the em-dash skips
# this script (it holds the patterns). README.md, .scratch/ and docs/specs/
# drop out of the rules that name them below.
mapfile -t TEXT < <(printf '%s\n' "${FILES[@]}" | grep -E '\.(md|sh|yaml|json)$' | grep -Ev '(^|/)LICENSE$')
RULED=(); SKILL_TEXT=(); GUIDE_TEXT=(); SHIPPED=(); RENAMED=(); LIVE_MD=()
for f in "${TEXT[@]}"; do
  [ "$f" = scripts/check.sh ] && continue
  RULED+=("$f")
  case "$f" in skills/*) SKILL_TEXT+=("$f") ;; esac
  case "$f" in skills/engineering/guide/*) GUIDE_TEXT+=("$f") ;; esac
  case "$f" in .scratch/*|docs/specs/*|scripts/*) ;; *) SHIPPED+=("$f") ;; esac
  case "$f" in README.md|.scratch/*) ;; *) RENAMED+=("$f") ;; esac
  case "$f" in .scratch/*) ;; *.md) LIVE_MD+=("$f") ;; esac
done

# Rule: no em-dash anywhere in prose or code comments
while IFS= read -r f; do fail "$f" "contains an em-dash"; done < <(grep_in TEXT -lF -e "$EMDASH")

# Rule: no skill-tool chain wording, in any file
while IFS= read -r f; do
  fail "$f" "chain site names the Skill tool (write: Load the \`x\` skill.)"
done < <(grep_in RULED -lE -e '[Cc]alls? the `?"?Skill"?`? tool|Skill tool (twice|with)|[Cc]all the Skill')
while IFS= read -r f; do fail "$f" "names the Skill tool"; done < <(grep_in SKILL_TEXT -lE -e 'Skill tool|`Skill`')

# Rule: no chain to a user-invoked skill
NAME_RE='`([a-z0-9-]+)`'
while IFS= read -r hit; do
  split_hit "$hit"; rest="$HIT_TEXT"
  while [[ $rest =~ $NAME_RE ]]; do
    n="${BASH_REMATCH[1]}"; rest="${rest#*"${BASH_REMATCH[0]}"}"
    [ "${INVOKED[$n]:-}" = user ] && fail "$HIT_FILE" "chains to user-invoked skill '$n' (\"$HIT_TEXT\")"
  done
done < <(grep_in RULED -oHEi -e '\bloads? (the )?`[a-z0-9-]+`( (and|,) `[a-z0-9-]+`)* skills?')

# Rule: dropped names are gone
while IFS= read -r f; do fail "$f" "references dropped name 'domain.md'"; done < <(grep_in RULED -lE -e 'domain\.md')

# Rule: renamed skills keep no old name (grilling, grill-me, grill-with-docs,
# implement, implement-spec) and no word built on grill (Grill log, grilled).
# "implement" is an ordinary verb, so only its skill-name forms count:
# backticked, after / or : (slash command, path), or as a frontmatter name.
# "grill" after a hyphen is part of another name (muji-grill-plate), not ours.
# README.md is exempt: its changes section maps old names to new ones.
# Scratch tickets are records and may quote a project name that contains one.
declare -A OLD=() # file -> its old names, one per line
LEAD_RE='^[^a-zA-Z/:`]'
while IFS= read -r hit; do
  split_hit "$hit"; m="$HIT_TEXT"
  [[ $m =~ $LEAD_RE ]] && m="${m:1}"
  OLD[$HIT_FILE]+="$m"$'\n'
done < <(grep_in RENAMED -oHEi -e '(^|[^a-z-])grill[a-z-]*|\bimplement-spec\b|`implement`|[/:]implement\b|^name: implement\r?$')
for f in "${!OLD[@]}"; do
  old=$(printf '%s' "${OLD[$f]}" | sort -u | tr '\n' ' ')
  fail "$f" "uses a renamed skill's old name: $old(now interview, interview-me, interview-with-docs, builder, builder-spec)"
done

# Rule: a Codex command names the plugin. Codex namespaces plugin skills, so
# `$guide` or `$<skill>` reaches nothing; write `$starterkit:guide`. Scratch
# tickets are records and may quote the bare form.
while IFS= read -r hit; do
  fail "${hit%%:*}" "Codex command without the plugin prefix: ${hit#*:} (write \`\$starterkit:<skill>\`)"
done < <(grep_in LIVE_MD -oHE -e "\`\\\$($CODEX_BARE)([^a-z0-9:-]|\$)" | sort -u)

# Rule: a prefixed command names a shipped skill. `/starterkit:<name>` is what
# the user types, so a misspelt, renamed or misc name there reaches nothing.
# Exempt: .scratch/ and docs/specs/ (records), scripts/ (tests make up names).
while IFS= read -r hit; do
  split_hit "$hit"
  [[ $MANIFEST == *"/${HIT_TEXT#*:}\""* ]] || fail "$HIT_FILE" "command '$HIT_TEXT' names no skill in .claude-plugin/plugin.json"
done < <(grep_in SHIPPED -oHE -e '[/$]starterkit:[a-z0-9][a-z0-9-]*' | sort -u)

# Rule: guide's files write a skill as its bare name (`builder`) or a full
# command (`/starterkit:builder <arg>`), never `/builder`. The model copies the
# form it reads, and its answer holds one command at most. /clear and /compact
# belong to the harness, so they keep the slash.
while IFS= read -r hit; do
  split_hit "$hit"
  fail "$HIT_FILE" "slash name without the plugin prefix: $HIT_TEXT (write \`builder\`, or \`/starterkit:builder <arg>\` for a command)"
done < <(grep_in GUIDE_TEXT -oHE -e "(^|[^a-z0-9:/._>-])/($CODEX_BARE)([^a-z0-9/-]|\$)" | sort -u)

# Rule: a paragraph after a list item starts after a blank line. Text at column
# 0 straight under an item joins that item, so the list around it renders wrong
# (a numbered list after it restarts at 1). Indent it to keep it in the item.
# A line opening with < is a prompt's closing tag. Scratch records are exempt.
if [ "${#LIVE_MD[@]}" -gt 0 ]; then
  while IFS= read -r hit; do
    fail "${hit%:*}" "line ${hit##*:} joins the list item above it (add a blank line before it, or indent it)"
  done < <(awk 'FNR == 1 { prev = ""; fence = 0 }
    /^```/ { fence = !fence; prev = ""; next }
    !fence && prev ~ /^([0-9]+\.|[-*+]) / && /^[^ \t\r0-9*+|>#<-]/ { print FILENAME ":" FNR }
    { prev = fence ? "" : $0 }' "${LIVE_MD[@]}")
fi

# Rule: no reference to the origin repos or their authors, in any file: the
# matt pocock repo (matt pocock / aihero) and pstack (pstack / poteto / lauren tan).
# Exempt: LICENSE (the MIT notice must stay), this script (holds the patterns), the
# top README.md as a whole (credits), .scratch/ (records quote source names) and
# docs/specs/ (specs record provenance and credit, e.g. 0007's pstack lines).
ORIGIN_FILES=()
for f in "${FILES[@]}"; do
  case "$f" in LICENSE|README.md|scripts/check.sh|.scratch/*|docs/specs/*) continue ;; esac
  ORIGIN_FILES+=("$f")
done
declare -A SRC=() # file -> its first origin name
while IFS= read -r hit; do
  split_hit "$hit"; [ -n "${SRC[$HIT_FILE]+x}" ] || SRC[$HIT_FILE]="$HIT_TEXT"
done < <(grep_in ORIGIN_FILES -oHEi -e 'matt[- ]?pocock|aihero|pstack|poteto|lauren tan')
for f in "${!SRC[@]}"; do
  fail "$f" "names an origin repo or author: ${SRC[$f]} (matt pocock / aihero / pstack / poteto / lauren tan)"
done

# Rule: a relative Markdown link in a skill document resolves, from the folder
# of the document that holds it. Fenced blocks and inline code are skipped, so
# they may show broken-looking examples. URLs and mailto: are not files; a
# "title" after the path is dropped; a target in <angle brackets> is a template
# placeholder and is skipped.
# Rule: a #heading in a link inside brainstorm, or from another skill into it,
# names a heading of the linked file, by its GitHub anchor. A heading in a
# fenced block is an example and does not count.
if [ "${#LIVE_MD[@]}" -gt 0 ]; then
  while IFS=$'\t' read -r src target file line heading; do
    [ -n "$src" ] || continue
    if [ ! -e "${src%/*}/$target" ]; then fail "$src" "broken relative link to '$target'"
    elif [ -n "$heading" ]; then fail "$src" "line $line links to '#$heading', which is no heading in '$file'"; fi
  done < <(awk '
    # Drop inline code: a backtick run closes at the next run of the same length.
    function strip(s,   out, i, j, k, m, n, L) {
      out = ""; i = 1; L = length(s)
      while (i <= L) {
        if (substr(s, i, 1) != "`") { out = out substr(s, i, 1); i++; continue }
        j = i; while (substr(s, j, 1) == "`") j++
        n = j - i; k = j
        while (k <= L) {
          if (substr(s, k, 1) != "`") { k++; continue }
          m = k; while (substr(s, m, 1) == "`") m++
          if (m - k == n) break
          k = m
        }
        if (k <= L) i = k + n; else { out = out substr(s, i, n); i = j }
      }
      return out
    }
    # GitHub anchor of a heading line: lowercase text, no punctuation but - and _.
    function anchor(s) {
      sub(/^ *#+[ \t]*/, "", s); sub(/[ \t\r]*$/, "", s); sub(/[ \t]+#+$/, "", s)
      gsub(/\]\([^)]*\)/, "", s); s = tolower(s)
      gsub(/[!-,.\/:-@\[-^`{-~]/, "", s); gsub(/[ \t]/, "-", s)
      return s
    }
    # Path from the plugin root of target t, linked from file src.
    function resolve(src, t,   part, n, i, top, out) {
      sub(/[^\/]*$/, "", src); n = split(src t, part, "/"); top = 0
      for (i = 1; i <= n; i++) {
        if (part[i] == "" || part[i] == ".") continue
        if (part[i] == ".." && top > 0 && part[top] != "..") top--; else part[++top] = part[i]
      }
      out = part[1]; for (i = 2; i <= top; i++) out = out "/" part[i]
      return out
    }
    FNR == 1 { fence = 0 }
    # A fence closes only on its own character, at least as long as it opened,
    # with nothing after it; any other fence-looking line inside is code.
    fence { t = $0; sub(/^[ \t]*/, "", t); sub(/[ \t\r]*$/, "", t)
      if (t != "" && t ~ ("^" fch "+$") && length(t) >= flen) fence = 0
      next }
    /^[ \t]*(```|~~~)/ { t = $0; sub(/^[ \t]*/, "", t); fch = substr(t, 1, 1)
      match(t, /^(`+|~+)/); flen = RLENGTH
      if (fch == "~" || substr(t, flen + 1) !~ /`/) { fence = 1; next } }
    /^ ? ? ?#+[ \t]/ { a = anchor($0); n = SEEN[FILENAME, a]++
      HEADING[FILENAME, (n ? a "-" n : a)] = 1 }
    FILENAME !~ /^skills\// { next }
    { line = $0; if (index(line, "`")) line = strip(line)
      while (match(line, /\]\([^)]*\)/)) {
        t = substr(line, RSTART + 2, RLENGTH - 3); line = substr(line, RSTART + RLENGTH)
        if (t ~ /^</) continue; sub(/[ \t].*$/, "", t)
        if (t == "" || t ~ /^[a-zA-Z][a-zA-Z0-9+.-]*:/) continue
        h = ""; if (match(t, /#.*$/)) { h = substr(t, RSTART + 1); t = substr(t, 1, RSTART - 1) }
        # A same-file link reads as a link to the file by its own name.
        if (t == "") { t = FILENAME; sub(/^.*\//, "", t) }
        SRC[++links] = FILENAME; TARGET[links] = t; WANT[links] = h; LINE[links] = FNR } }
    # A link can precede the file it points to, so headings are compared last.
    END { for (i = 1; i <= links; i++) {
        file = resolve(SRC[i], TARGET[i]); h = WANT[i]
        if (file !~ /\.md$/ || (SRC[i] file) !~ /skills\/[^\/]+\/brainstorm\// || (file, h) in HEADING) h = ""
        print SRC[i] "\t" TARGET[i] "\t" file "\t" LINE[i] "\t" h } }' "${LIVE_MD[@]}")
fi

# Rule: brainstorm keeps to the two Markdown word limits in spec 0020.
PAGES=()
for f in "${FILES[@]}"; do case "$f" in skills/*/brainstorm/*.md) PAGES+=("$f") ;; esac; done
if [ "${#PAGES[@]}" -gt 0 ]; then
  PY=python; command -v python >/dev/null 2>&1 || PY=python3
  if counts="$("$PY" "$HERE/count-words.py" --brainstorm "${PAGES[@]}")"; then
    # The total includes new shared text. Print the full count too.
    while read -r n file; do
      file="${file:-${PAGES[0]}}"
      if [[ "$file" == */brainstorm/SKILL.md ]] && (( n > 1200 )); then
        fail "$file" "$n words, over its limit of 1200"
      fi
      if [[ "$n" == new ]]; then
        fail "$file" "new shared text while the full Markdown budget is exceeded"
        continue
      fi
      if [[ "$file" == including-shared || "$file" == existing-shared ]]; then echo "brainstorm $file: $n"; fi
      if [[ "$file" == total ]] && (( n > 4133 )); then
        fail "${PAGES[0]%%/brainstorm/*}/brainstorm/" "$n words in all its Markdown, over the limit of 4133"
      fi
    done <<<"${counts//$'\r'/}"
  else
    fail "brainstorm" "count-words.py could not count every page"
  fi
fi

# Rule: every test script names, on a "Covers:" line, the files whose staged
# change makes the pre-commit hook run it, and each named path exists (a
# trailing / names a folder). A test nothing runs goes stale unnoticed.
TESTS=()
for f in scripts/test-*.sh scripts/test_*.py; do [ -f "$f" ] && TESTS+=("$f"); done
declare -A COVERS=()
while IFS= read -r hit; do
  split_hit "$hit"; COVERS[$HIT_FILE]="${HIT_TEXT#*Covers:}"
done < <(grep_in TESTS -H -m1 -E '^#? *Covers:')
for f in "${TESTS[@]}"; do
  [ -n "${COVERS[$f]+x}" ] || { fail "$f" "test script lacks a 'Covers:' line naming the files whose change runs it at commit"; continue; }
  for c in ${COVERS[$f]}; do [ -e "$c" ] || fail "$f" "'Covers:' names '$c', which does not exist"; done
done

# Rule: a test script that covers a Python script also covers each skill script
# that one imports, through any number of files. Else a commit of the imported
# script alone skips the test. A script loaded by its path is not seen here.
if [ "${#TESTS[@]}" -gt 0 ]; then
  PY=python; command -v python >/dev/null 2>&1 || PY=python3
  SCRIPTS=()
  for f in "${FILES[@]}"; do case "$f" in scripts/*.py|skills/*.py) [ -f "$f" ] && SCRIPTS+=("$f") ;; esac; done
  gaps="$("$PY" -X utf8 - "${#TESTS[@]}" "${TESTS[@]}" "${SCRIPTS[@]}" <<'PYTHON'
import ast
import re
import sys
from pathlib import Path

count = int(sys.argv[1])
tests, scripts = sys.argv[2:2 + count], sys.argv[2 + count:]


def imports(path):
    try:
        tree = ast.parse(Path(path).read_text(encoding="utf-8-sig"))
    except SyntaxError:
        return []  # the lint names it
    names = {n.name for node in ast.walk(tree) if isinstance(node, ast.Import) for n in node.names}
    names |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
    return [s for s in scripts if s != path and Path(s).stem in names]


uses = {s: imports(s) for s in scripts}
for test in tests:
    line = re.search(r"^#? *Covers:(.*)", Path(test).read_text(encoding="utf-8-sig"), re.M)
    covers = line[1].split() if line else []

    def covered(path):
        return any(path == c or c.endswith("/") and path.startswith(c) for c in covers)

    todo, seen = [s for s in scripts if s == test or covered(s)], set()
    while todo:
        path = todo.pop()
        if path in seen:
            continue
        seen.add(path)
        for used in uses[path]:
            if used.startswith("skills/") and not covered(used) and used not in seen:
                print(test, used, path, sep="\t")
            todo.append(used)
PYTHON
)" || fail "scripts" "the imports of the covered scripts could not be read"
  while IFS=$'\t' read -r f used by; do
    [ -n "$f" ] && fail "$f" "'Covers:' lacks '$used', which '$by' imports"
  done < <(sort -u <<<"${gaps//$'\r'/}")
fi

if [ "$FAILS" -gt 0 ]; then echo "$FAILS check(s) failed"; [ -n "$STAMP" ] && rm -f "$STAMP"; exit 1; fi
[ -n "$STAMP" ] && [ -n "$PRINT" ] && printf '%s\n' "$PRINT" > "$STAMP"
echo "all checks passed"
