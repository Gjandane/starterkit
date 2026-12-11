#!/usr/bin/env bash
# Every SKILL.md under a plugin root, one relative path per line, sorted.
# Usage: scripts/list-skills.sh [plugin-root]   (default: the folder above scripts/)
set -euo pipefail

REPO="$(cd "${1:-$(dirname "$0")/..}" && pwd)"

cd "$REPO"
find . -name SKILL.md -not -path '*/node_modules/*' | sed 's|^\./||' | sort
