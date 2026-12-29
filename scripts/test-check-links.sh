#!/usr/bin/env bash
# Tests for the relative-link, heading-link, word-limit and test-cover rules in
# scripts/check.sh, through its command line: a disposable plugin with valid
# links, broken prose links, and broken looking links in inline code and fenced
# blocks, then a copy of this plugin at the word limits. Exit 1 on any failure.
# Usage: scripts/test-check-links.sh
# Covers: scripts/check.sh scripts/list-skills.sh scripts/count-words.py
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
CHECK="$HERE/check.sh"
BASE="$(mktemp -d)"
trap 'rm -rf "$BASE"' EXIT

FAILS=0
fail() { echo "FAIL $1: $2"; FAILS=$((FAILS + 1)); }

P="$BASE/plugin"
S="$P/skills/misc/demo"
mkdir -p "$S/refs" "$P/scripts"
cp "$HERE/check.sh" "$HERE/list-skills.sh" "$HERE/count-words.py" "$P/scripts/"
printf '%s\n' '- [demo](./demo/SKILL.md)' > "$P/skills/misc/README.md"
printf 'sibling\n' > "$S/SIBLING.md"
printf 'See [sibling](../SIBLING.md), [section](../SIBLING.md#part), [web](https://example.com/x.md), [here](#top) and [up](../SKILL.md).\n' > "$S/refs/DEEP.md"
cat > "$S/SKILL.md" <<'EOF'
---
name: demo
description: Demo.
---

# Demo

Valid: [sibling](SIBLING.md) and [anchored](SIBLING.md#part) and [deep](refs/DEEP.md).
Broken: [gone](MISSING.md).

Inline example: `[x](NOPE-INLINE.md)` stays quiet.

```
[y](NOPE-FENCE.md)
```
EOF
printf 'Reference doc: [up](../SKILL.md) and [lost](LOST-SIBLING.md).\n' > "$S/refs/BAD.md"

run() { CHECK_FRESH=1 bash "$P/scripts/check.sh" 2>&1; }

out="$(run)"; rc=$?
[ "$rc" -ne 0 ] || fail broken "exit 0 with broken prose links"
grep -qF "skills/misc/demo/SKILL.md" <<<"$out" && grep -qF "MISSING.md" <<<"$out" || fail broken "does not name SKILL.md and MISSING.md: $out"
grep -qF "skills/misc/demo/refs/BAD.md" <<<"$out" && grep -qF "LOST-SIBLING.md" <<<"$out" || fail broken "does not name refs/BAD.md and LOST-SIBLING.md: $out"
grep -qE "NOPE-INLINE|NOPE-FENCE" <<<"$out" && fail broken "flags a link in inline code or a fence"
[ "$(grep -c '^FAIL' <<<"$out")" = 2 ] || fail broken "expected exactly 2 failures: $out"

# Repair only the prose links; examples stay.
sed -i 's/ Broken: \[gone\](MISSING.md)\.//; s/^Broken: .*$/Fixed./' "$S/SKILL.md"
printf 'Reference doc: [up](../SKILL.md) and [ok](DEEP.md).\n' > "$S/refs/BAD.md"
out="$(run)"; rc=$?
[ "$rc" -eq 0 ] || fail repaired "exit $rc after repair: $out"
grep -qF "NOPE-INLINE" "$S/SKILL.md" && grep -qF "NOPE-FENCE" "$S/SKILL.md" || fail repaired "examples were removed"

# Fence and inline-code edge cases, each on its own page. A page is one
# SKILL.md body; pass it a broken link at the end to see whether prose is read.
page() { printf '%s\n' '---' 'name: demo' 'description: Demo.' '---' '' "$@" > "$S/SKILL.md"; rm -f "$S/refs/BAD.md"; run; }

# Double-backtick inline code holds a link example: passes.
out="$(page 'Inline: ``[x](NOPE-DOUBLE.md)`` stays quiet.')"; rc=$?
[ "$rc" -eq 0 ] || fail double-backtick "exit $rc: $out"

# A ~~~ line inside a ``` fence does not close it: the link after it is code.
out="$(page '```' '~~~' '[x](NOPE-TILDE.md)' '```')"; rc=$?
[ "$rc" -eq 0 ] || fail tilde-in-backtick-fence "exit $rc: $out"

# A shorter ``` line inside a ```` fence does not close it: the broken link
# after the real close is prose and must fail, naming source and target.
out="$(page '````' '```' '[x](NOPE-IN-FENCE.md)' '````' 'After: [y](NOPE-PROSE.md).')"; rc=$?
[ "$rc" -ne 0 ] || fail long-fence "exit 0 with a broken prose link after a four-backtick fence"
grep -qF "NOPE-PROSE.md" <<<"$out" && grep -qF "skills/misc/demo/SKILL.md" <<<"$out" || fail long-fence "does not name source and target: $out"
grep -qF "NOPE-IN-FENCE" <<<"$out" && fail long-fence "flags a link inside the fence"

# check.sh given a plugin root checks that root's skills, not the skills
# beside the script: the real check.sh on the clean disposable plugin passes.
page 'Clean.' >/dev/null
out="$(CHECK_FRESH=1 bash "$CHECK" "$P" 2>&1)"; rc=$?
[ "$rc" -eq 0 ] || fail root-arg "exit $rc running $CHECK on $P: $(head -n 3 <<<"$out")"

# Heading links: a link inside brainstorm, or from another skill into it, names
# a heading that exists. Each case starts from the same passing pair of skills,
# adds one line and prints its ID with what check.sh said.
B="$P/skills/misc/brainstorm"
mkdir -p "$B"
printf '%s\n' '- [brainstorm](./brainstorm/SKILL.md)' >> "$P/skills/misc/README.md"

heading_pages() {
  printf '%s\n' '---' 'name: demo' 'description: Demo.' '---' '' '# Demo' '' '## Demo part' > "$S/SKILL.md"
  printf '%s\n' '---' 'name: brainstorm' 'description: Demo.' '---' '' '# Brainstorm' '' '## A pick' '' \
    '```md' '## Only in a fence' '```' '' '## Use `ideas.md`, then *stop*! ##' '' '## Twice' '' '## Twice' > "$B/SKILL.md"
  printf '%s\r\n' '# Groups' '' '## Trials' > "$B/GROUPS.md"
}

# case_passes <id> <file> <line>: the pages stay clean with that line added.
case_passes() {
  heading_pages; printf '\n%s\n' "$3" >> "$2"
  out="$(run)"; rc=$?
  if [ "$rc" -eq 0 ]; then echo "[$1] ${3//$'\n'/ (newline) } -> exit 0: $out"; else fail "[$1]" "exit $rc for '$3': $out"; fi
}

# case_fails <id> <file> <line> <heading> <target file>: that line alone fails,
# naming the file that holds it, the heading and the file that lacks it.
case_fails() {
  heading_pages; printf '\n%s\n' "$3" >> "$2"
  out="$(run)"; rc=$?
  local hit; hit="$(grep '^FAIL' <<<"$out")"
  if [ "$rc" -ne 0 ] && [ "$(grep -c '^FAIL' <<<"$out")" = 1 ] && [[ $hit == "FAIL ${2#"$P/"}: "*"'#$4'"*"'$5'"* ]]; then
    echo "[$1] $3 -> exit $rc: $hit"
  else fail "[$1]" "exit $rc for '$3', expected one failure naming ${2#"$P/"}, #$4 and $5: $out"; fi
}

BS=skills/misc/brainstorm
case_passes good-link "$B/SKILL.md" 'See [pick](#a-pick), [trials](GROUPS.md#trials "Trials"), [demo](../demo/SKILL.md#demo-part).'
case_passes good-link "$B/GROUPS.md" 'See [code](SKILL.md#use-ideasmd-then-stop), [first](SKILL.md#twice), [second](./SKILL.md#twice-1).'
case_passes good-link "$S/SKILL.md" 'See [pick](../brainstorm/SKILL.md#a-pick) and [`trials`](../brainstorm/GROUPS.md#trials).'
case_fails same-file "$B/SKILL.md" 'See [gone](#gone).' gone "$BS/SKILL.md"
case_fails same-file "$B/SKILL.md" 'See [example](#only-in-a-fence).' only-in-a-fence "$BS/SKILL.md"
case_fails other-file "$B/SKILL.md" 'See [gone](GROUPS.md#gone).' gone "$BS/GROUPS.md"
case_fails other-file "$B/GROUPS.md" 'See [gone](../demo/SKILL.md#gone).' gone skills/misc/demo/SKILL.md
case_fails from-other-skill "$S/SKILL.md" 'See [gone](../brainstorm/GROUPS.md#gone).' gone "$BS/GROUPS.md"
case_fails from-other-skill "$S/refs/DEEP.md" 'See [gone](../../brainstorm/SKILL.md#gone).' gone "$BS/SKILL.md"
printf 'See [up](../SKILL.md).\n' > "$S/refs/DEEP.md"
case_passes inside-code "$B/SKILL.md" 'Inline: `[x](#gone)` and ``[y](GROUPS.md#gone)``.'
case_passes inside-code "$B/SKILL.md" $'```md\n[x](#gone) [y](GROUPS.md#gone)\n```'
case_passes inside-code "$S/SKILL.md" $'Inline: `[x](../brainstorm/SKILL.md#gone)`.\n\n~~~\n[y](../brainstorm/SKILL.md#gone)\n~~~'

# A link to a missing file is one failure, not a second one for its heading.
heading_pages; printf '\nSee [lost](LOST.md#gone).\n' >> "$B/SKILL.md"
out="$(run)"
[ "$(grep -c '^FAIL' <<<"$out")" = 1 ] && grep -qF "broken relative link to 'LOST.md'" <<<"$out" || fail missing-file "expected one broken-link failure: $out"
heading_pages

# A test covers each skill script that its covered scripts import, also through
# another script. One it misses is named with the file that imports it.
mkdir -p "$S/scripts"
printf 'import json\nimport reader\n' > "$S/scripts/run.py"
printf 'def load():\n    from words import split\n    return split\n' > "$S/scripts/reader.py"
printf 'split = str.split\n' > "$S/scripts/words.py"
D=skills/misc/demo/scripts
# covers_case <id> <Covers: files> <failures>: that many failures, each a missing import.
covers_case() {
  printf '"""Demo.\nCovers: %s\n"""\n' "$2" > "$P/scripts/test_demo.py"
  out="$(run)"
  [ "$(grep -c '^FAIL' <<<"$out")" = "$3" ] && [ "$(grep -c "^FAIL scripts/test_demo.py: 'Covers:' lacks" <<<"$out")" = "$3" ] || fail "[$1]" "expected $3 missing imports: $out"
}
covers_case imports-missing "$D/run.py" 2
grep -qF "lacks '$D/words.py', which '$D/reader.py' imports" <<<"$out" || fail "[imports-missing]" "does not name words.py and its importer: $out"
covers_case one-missing "$D/run.py $D/reader.py" 1
covers_case all-named "$D/run.py $D/reader.py $D/words.py" 0
covers_case whole-folder "$D/" 0
rm -r "$P/scripts/test_demo.py" "$S/scripts"

# Word limits of brainstorm: 1,200 in its main file, 4,133 in all its Markdown.
# Each case is a copy of the whole plugin. Its brainstorm keeps only the
# frontmatter and the headings that links need, so the real text can grow to the
# limits, and is padded to the counts of the case. Windows line ends, a
# non-breaking space and a file in a subfolder check that check.sh counts as
# count-words.py does, in every folder.
C="$BASE/copy"; W="$C/skills/productivity/brainstorm"; EXTRA="$W/notes/EXTRA.md"
mkdir "$C"; cp -R "$HERE/../.claude-plugin" "$HERE/../skills" "$HERE/../README.md" "$C/"; mkdir "$W/notes"
while IFS= read -r f; do
  awk 'NR == 1 && /^---/ { front = 1; print; next } front { print; if (/^---/) front = 0; next }
    /^```/ { fence = !fence } !fence && /^#/ { print $0 "\r" }' "$f" > "$BASE/bare.md" && cp "$BASE/bare.md" "$f"
done < <(find "$W" -name '*.md')
cp "$W/SKILL.md" "$BASE/main.md"
PY=python; command -v python >/dev/null 2>&1 || PY=python3
main_words() { "$PY" "$HERE/count-words.py" "$W/SKILL.md" | tr -d '\r'; }
all_words() { find "$W" -name '*.md' -exec cat {} + > "$BASE/all.md"; "$PY" "$HERE/count-words.py" "$BASE/all.md" | tr -d '\r'; }
# pad <file> <count>: add that many words in a paragraph of their own, the last
# three separated by a non-breaking space and an em space.
pad() { { echo; for ((i = 3; i < $2; i++)); do printf 'word '; done; printf 'last\302\240two\342\200\203words\n'; } >> "$1"; }
# limit_case <id> <main> <all> <failure>: with these counts check.sh fails with
# that line alone, or passes when it is empty.
limit_case() {
  local m a out rc
  cp "$BASE/main.md" "$W/SKILL.md"; rm -f "$EXTRA"
  pad "$W/SKILL.md" $(($2 - $(main_words))); pad "$EXTRA" $(($3 - $(all_words)))
  m="$(main_words)"; a="$(all_words)"; out="$(CHECK_FRESH=1 bash "$CHECK" "$C" 2>&1)"; rc=$?
  if [ "$m $a" = "$2 $3" ] && [ "$((rc != 0))" = "$((${#4} > 0))" ] && [ "$(grep '^FAIL' <<<"$out")" = "$4" ]; then
    echo "[$1] main file $m, all Markdown $a -> exit $rc: ${out%%$'\n'*}"
  else fail "[$1]" "exit $rc with main file $m of $2, all Markdown $a of $3: $out"; fi
}
limit_case at-limits 1200 4133 ""
limit_case main-over 1201 4133 "FAIL skills/productivity/brainstorm/SKILL.md: 1201 words, over its limit of 1200"
limit_case total-over 1200 4134 "FAIL skills/productivity/brainstorm/: 4134 words in all its Markdown, over the limit of 4133"

if [ "$FAILS" -gt 0 ]; then echo "$FAILS test(s) failed"; exit 1; fi
echo "all link and word-limit tests passed"
