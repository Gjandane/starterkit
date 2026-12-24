# Sourced by drive-skill.sh and drive-codex.sh: read the standard tier from the
# model-tiers table, this checkout's own copy first, else the setup-skills seed.
# Usage: standard_tier <repo> <plugin-root> <column heading>
# Prints the cell, or nothing when the table has no such column.
tier_table() {
  if [ -f "$1/docs/agents/model-tiers.md" ]; then printf '%s' "$1/docs/agents/model-tiers.md"
  else printf '%s' "$2/skills/engineering/setup-skills/model-tiers.md"; fi
}
standard_tier() {
  awk -F'|' -v want="$3" '
    BEGIN { gsub(/ /, "", want) }
    { gsub(/[`[:space:]]/, "") }
    $2 == "Tier" { for (i = 3; i <= NF; i++) if ($i == want) col = i }
    col && $2 == "standard" { print $col }
  ' "$(tier_table "$1" "$2")" 2>/dev/null
}
