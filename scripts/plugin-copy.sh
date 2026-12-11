#!/usr/bin/env bash
# The plugin version a driven session loads: a clean copy, taken on its first
# turn, holding only the manifests and skills. Sourced by the driver scripts.
# The driver records each session's copy by writing its path to
# <workdir>/.drive/copy-<session-id>; find_plugin_copy reads it back on resume.
# Copies sit outside the workdir, so a fixture's searches and commits miss them.
# Both functions print the copy's path, or a FAIL line on stderr and return 1.

# take_plugin_copy <plugin-root> [git-ref]: copy the plugin into a new temp
# folder, from that commit, or from the working tree with its uncommitted edits.
take_plugin_copy() {
  local root="$1" ref="${2:-}" copy
  if [ -n "$ref" ] && ! git -C "$root" rev-parse --verify --quiet --end-of-options "$ref^{commit}" >/dev/null; then
    echo "FAIL unknown git ref: $ref" >&2; return 1
  fi
  copy="$(mktemp -d "${TMPDIR:-/tmp}/starterkit-plugin.XXXXXX")" || return 1
  if [ -n "$ref" ]; then (set -o pipefail; git -C "$root" archive "$ref^{commit}" .claude-plugin skills | tar -x -C "$copy")
  else cp -R "$root/.claude-plugin" "$root/skills" "$copy/"; fi \
    || { echo "FAIL could not copy the plugin from $root${ref:+ at $ref}" >&2; rm -rf "$copy"; return 1; }
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$copy"; else printf '%s\n' "$copy"; fi
}

# find_plugin_copy <workdir> <session-id>: the copy that session started with.
find_plugin_copy() {
  local copy
  copy="$(cat "$1/.drive/copy-$2" 2>/dev/null)"
  [ -n "$copy" ] && [ -d "$copy/skills" ] \
    || { echo "FAIL no plugin copy for session $2 in $1: start a new session" >&2; return 1; }
  printf '%s\n' "$copy"
}
