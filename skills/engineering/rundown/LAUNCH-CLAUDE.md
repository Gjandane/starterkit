# Claude Code wave

Paste this block into one session at any model and effort to run the whole wave:

## Launch

```
Open up to <K> parallel sessions, one per ready ticket, each in its retained worktree or, for fresh tickets only, a separate worktree cut from local <base> (user_asked, no confirmation card). Start each with a hold prompt: reply "holding" and end the turn, no tools. The start call caps model and effort at this session's own, so the real brief goes out only after raising them.
For each session, once its hold turn ends: set the ticket's model (full id, e.g. claude-opus-5-5, claude-sonnet-5-5, not a short name) and effort on it, read its model and effort back, and when both match send it the brief below as one message. A raise above this session's own level may need my approval: wait for it. When a set is refused or a readback does not match, stop and tell me; don't keep retrying.
```

## Cleanup

```
After the checks, list each ticket with its session link or ID. Ask me once: "Want to run /starterkit:retro in any of these sessions before cleanup? Run it in whichever sessions you choose, then reply here when done, or reply skip." Keep every session and worktree open until I reply skip or confirm my retros are finished.
Then clean up each fully merged branch whose worktree is clean. Keep and report any session, worktree and branch with uncommitted files or unmerged commits so I can review the retro's changes. For the rest, archive the sessions first to release Windows folder locks, remove their worktrees with git worktree remove, run git worktree prune, then delete their branches with git branch -d.
```
