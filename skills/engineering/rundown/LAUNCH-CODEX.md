# Codex wave

Paste this block into one Codex chat to run the whole wave:

## Launch

```
Run up to <K> tickets in parallel. Each ticket session is a separate Codex subagent. Match the listed model and effort to the ticket's tier in docs/agents/model-tiers.md at the Git root (Codex columns) and the subagent settings available here. Skip and report any ticket with missing, stale or unsupported settings.
For each fresh ticket create a unique branch and separate Git worktree from the recorded start commit with git worktree add -b. Map each ticket to its absolute worktree path and branch. Preserve the Workspace subdirectory within each checkout. Hold a ticket if isolation fails.
Spawn one subagent per ready ticket with its exact model and reasoning effort, using a fresh context and the brief below. Start them before waiting, in batches if capacity requires. Give each its absolute worktree and branch. Require it to verify the checkout root and branch before editing, run commands there and target only files there, even if it starts in the main checkout. A refused launch, mismatched checkout or unavailable permission is a stop for that ticket. Keep other tickets running. Wait for all launched agents and treat a missing report as a stop.
```

## Cleanup

```
For each merged local ticket whose Sessions line lacks its subagent's thread ID, run python <path to sessions.py> add <ticket> --session <thread ID> and commit the ticket by path. A later retro finds the build through that line. Release finished agents before removing worktrees. For this wave only, check git status including untracked files and confirm the branch tip is an ancestor of <base>. Remove only clean, fully merged worktrees with git worktree remove, then their branches with git branch -d. Keep and report held, dirty, locked or unmerged worktrees and branches.
```
