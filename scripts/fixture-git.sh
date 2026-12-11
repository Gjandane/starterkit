#!/usr/bin/env bash
# The Git setup of a driven fixture. Sourced by drive-skill.sh and
# drive-codex.sh, so a fix to one driver's setup reaches the other.

# prepare_fixture_git <workdir>: a fixture started with NO_GIT=1 stays outside
# Git on every later turn; any other fixture is a repo whose .drive/ logs stay
# out of its Git view. Prints a FAIL line and returns 1 when it cannot.
prepare_fixture_git() {
  local work="$1" ex
  if [ "${NO_GIT:-}" = 1 ] && [ ! -f "$work/.drive/no-git" ]; then
    git -C "$work" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
      && { echo "FAIL NO_GIT=1 but $work is already inside a Git working tree"; return 1; }
    mkdir -p "$work/.drive" && : >"$work/.drive/no-git"
  fi
  [ -f "$work/.drive/no-git" ] && return 0
  # .git is a file in a worktree, so test for any entry, not a folder.
  [ -e "$work/.git" ] || git -C "$work" init -q
  # --git-path finds the exclude file for a folder or a worktree's .git file; it may print a path relative to the workdir.
  ex="$(git -C "$work" rev-parse --git-path info/exclude 2>/dev/null)" && [ -n "$ex" ] \
    || { echo "FAIL cannot find the Git exclude file for $work"; return 1; }
  case "$ex" in /*|?:*) ;; *) ex="$work/$ex" ;; esac
  mkdir -p "$(dirname "$ex")" || return 1
  grep -qxF ".drive/" "$ex" 2>/dev/null || echo ".drive/" >>"$ex" \
    || { echo "FAIL cannot write $ex"; return 1; }
}
