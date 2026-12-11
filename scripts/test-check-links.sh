#!/usr/bin/env bash
# Tests for the relative-link rule in scripts/check.sh, through its command
# line: a disposable plugin with a valid link, a broken prose link, and broken
# looking links in inline code and a fenced block. Exit 1 on any failure.
# Usage: scripts/test-check-links.sh
# Covers: scripts/check.sh scripts/list-skills.sh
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
cp "$HERE/check.sh" "$HERE/list-skills.sh" "$P/scripts/"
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

if [ "$FAILS" -gt 0 ]; then echo "$FAILS test(s) failed"; exit 1; fi
echo "all link tests passed"
