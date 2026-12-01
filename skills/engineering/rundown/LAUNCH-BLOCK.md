# Launch block

The prompt that runs a whole wave at once: pasted into one Claude Code session, it opens a session per ticket, then merges and cleans up. Copy the block below into the rundown and fill its placeholders:

- `<K>`: the number of ticket lines.
- `<base>`: the Base branch.
- The ticket lines: one per ticket of the wave that is not done, in number order, each with the ticket reference (file path locally, issue number on a real tracker), the model name from the tier table and the effort. The session that runs the block turns the name into a full model id.

Keep every other word as written.

```
Before starting: every ticket below and the spec it links are committed on local <base>, and git status shows no tracked changes besides rundown.md. When either fails, stop and ask me whether to commit them. Record <base>'s commit as the run's start commit.
Open <K> parallel sessions, one per ticket below, each in its own worktree cut from local <base> (user_asked, no confirmation card).
Start prompt for each session: implement the ticket directly, starting immediately, no questions. Never tell a session to invoke /starterkit:builder or any slash command: those are user-only and the session will stall. Use the ticket's content as the spec. Name the other tickets below in each start prompt: they are built at the same time, unseen, so a rule or definition a sibling also adds is named in a Build note, never written a second way.
A ticket with an `## Approved rules` section (or an older one that names a Learning objective, a study question and an approved sample) is a sketchnote content Issue: find the `builder` skill's SKILL.md once (under the plugin install, else search for the skill) and tell that session to read its "Sketchnote content Issue" section by absolute path and follow it for the pages, their render, the page checks and `## Pages`, in place of tdd. Every other ticket is implemented directly.
Pass each ticket's model and effort in the start call itself, using full model ids (e.g. claude-opus-5-5, claude-sonnet-5-5), not short names: a model or effort set after starting applies only from the session's next turn. If a call fails, stop and tell me; don't keep retrying.
Each session: finish every requirement in the ticket, run the ticket's Verify steps, tick every checkbox that is met (a Verify step that failed and was fixed is met only once it passes re-run in the state it failed in; a step run against hand-written stand-ins for another ticket's or skill's output is partial: end its line with "(partial:" plus each stand-in and ")", and name it in the report), write ## Build notes on the ticket (at most five one-line notes: Modules added or removed, Interface names changed, new cross-module calls, mismatches with the docs; none when empty), mark the ticket resolved once all are ticked, commit on its branch, report anything unrun. Commit the work on its branch before any long wait (a Codex Verify run, a background build), then commit the ticks and Build notes after it. A session can use subagents. Sessions never merge, rebase or push. Sessions never touch rundown.md; only the launching session writes it.
When all sessions report done, read each one's report and its whole diff (open any output saved to a file), and record the files each branch changed since the start commit (git diff --name-only). Then merge one at a time in ticket order: rebase the branch onto local <base>, fast-forward <base> to it. On conflicts, keep both sides' additions. No push. Run every command for a worktree as git -C <worktree> from the main checkout, so your shell's working directory stays there.
After the last merge, run the project's check command on <base> (its pre-commit hook, or the commands its CI job runs): a rebase runs no hook. Each failure is a finding for the review below.
After the checks, list each ticket with its session link or ID. Ask me once: "Want to run /starterkit:retro in any of these sessions before cleanup? Run it in whichever sessions you choose, then reply here when done, or reply skip." Keep every session and worktree open until I reply skip or confirm my retros are finished.
Then clean up each fully merged branch whose worktree is clean. Keep and report any session, worktree and branch with uncommitted files or unmerged commits so I can review the retro's changes. For the rest, archive the sessions first to release Windows folder locks, remove their worktrees with git worktree remove, run git worktree prune, then delete their branches with git branch -d.
Then review the merged run as one change: since the start commit, against the run's tickets. Load the `code-review` skill. Every file two or more branches changed is one change, read whole. Fix every contradiction between tickets (a name one ticket renamed or removed that another still uses, a state one ticket adds that another's code or text does not handle, two wordings of one rule) and every check failure, correct each Build note that states a rule the fixes changed, and commit the fixes on <base>. List each other finding in the report, unfixed.
After the last merge, when the run changed a ticket: Load the `rundown` skill. Once, in this launching session. When the run changed the rundown skill, follow its SKILL.md on disk: a load shows the text from this session's start.
Report: commit per ticket, unrun and partial Verify steps, conflicts resolved, review fixes, unfixed findings, anything not cleaned up. End with the next step rundown printed.

Tickets:
- <ticket reference> | model: <model> | effort: <effort>
```
