---
name: builder-spec
description: "Build every ticket of a spec on one integration branch with implementer sub-agents. A stopped ticket stays open and the rest of the frontier continues. Ends with code review and a report of open tickets."
disable-model-invocation: true
---

Build the spec the user names, or the one the tickets link. The result is the spec's tickets built on a single **integration branch**.

The issue tracker should have been provided to you (`docs/agents/issue-tracker.md` at the git root). If not, tell the user to run `/setup-skills`.

The tickets are a **task graph** with blocking relationships. The **frontier** is every open ticket whose local blockers are all resolved and whose upstream blockers are all resolved. Implementer sub-agents run in the background, one per frontier ticket, for maximum concurrency.

## Read

You are the orchestrator. Read once, in this order, and hold it for the whole run:

1. The spec, in full.
2. Every ticket of the spec, fetched from the issue tracker. A ticket belongs to the spec when its `**Spec:**` link resolves to the spec file (or, on a real tracker, names the spec or its parent issue). A ticket of another spec, even one in the same issues folder, is never started, never resolved and left out of the report.
3. The glossary and the Architecture doc, in full (paths in `docs/agents/context-docs.md` at the git root, else `GLOSSARY.md` and `ARCHITECTURE.md` at the root). A missing one is skipped without comment.

An **upstream blocker** is a `Blocked by` entry in another effort, as `rundown` defines it; on a real tracker it is the issue reference. Read only its status, resolved or not, at the start and again before each frontier recompute. It is never built, edited or resolved here: it belongs to its own effort, and a run never starts work on it.

The Spec index, other specs, ADRs and a code-exploring sub-agent stay closed. A ticket's **Status** is the only record of progress: resolved tickets are done and never rebuilt. A re-run therefore picks up from the open tickets, on the integration branch the earlier run left.

A **Prerequisite** ticket is a task for the user, never for a sub-agent. Leave it open and report it.

## Run

1. Create the integration branch, or check it out when it exists. Its **base branch** is the branch it is cut from, read from git (`git branch --show-current` before the cut; `master` in some repos). Before step 2 cuts any worktree, run `git status` on the spec, its ticket files on a local tracker, and the context docs, and commit the uncommitted ones on the integration branch as one **setup commit**, leaving `rundown.md` out, so every worktree sees them. Ask the user about any other uncommitted change. When the tracker closes work through PRs, or the user asks for one, open a **draft** PR after the first merge (a branch with no commits ahead of the base branch cannot open one), marked as closing the spec and tickets. The PR stays draft for the whole run.
2. Start one implementer sub-agent per frontier ticket, on the model its Model tier maps to in `docs/agents/model-tiers.md` at the git root, with its Effort as the reasoning effort. Each gets its own worktree on its own branch, and a brief of the **Implementer rules** below plus three pointers: the ticket path, the spec path, the integration branch. The brief also carries every **sibling flag** reported so far: a flagged note an earlier implementer addressed to other tickets (a test-harness trap, a shared helper's quirk), one line each. Everything else in the tickets and the spec stays out of the brief. A frontier ticket whose stopped merge left a verified branch is merged as in step 3 instead, so a rerun re-merges the work rather than rebuilding it.
3. Act on each implementer's report as it arrives, while the others keep running. A done report that flags a Constraint as unmet is not done: send the flag back to that implementer (resume it, or start a new one on its branch), which meets the Constraint and reports again, or reports stopped. When one reports done, merge its branch into the integration branch yourself, `git merge --no-ff <branch>`, and run the repo's merge guard on the result **once**: a merge hook that ran on that merge commit is the run, else run the check command the repo's docs name. A clean merge with a green check is done. A conflict or a red check goes to a **merger sub-agent**, which resolves it, or aborts the merge, leaving the integration branch as it was, and reports stopped with the conflict or failed check. Merge one at a time; a report that arrives during a merge waits its turn. A local blocker counts as resolved once its verified branch has merged, since the merge carries its status, so a dependent starts right after its last local blocker's merge, not after the rest of the frontier. It also needs every upstream blocker resolved: when its local blockers have all merged and an upstream one is still open, it stays open.
4. When an implementer or a merger reports stopped, the ticket stays open with the reason given, even when its branch verified. Every ticket that waits on it, directly or through other tickets, stays open as "blocked by NN". A ticket held only by an open upstream blocker stays open as "waits on <reference>", naming that blocker by its path or issue reference. Nothing else pauses: recompute the frontier after each merge and each stop, and start implementers for the new frontier tickets.
5. The run is over when the frontier is empty and no implementer is running. It ends before Retro and Ship: the report hands both to the user.

## Implementer rules

Pass these rules to each implementer, including the review fix agent. In its brief, expand the Build link below to the absolute path in this installed plugin so the worktree can read it.

**Worktree.** The harness guards your worktree by reading each shell command and refuses one it cannot verify. Write and edit files, ticket files included, with your file tools (Write, Edit). Run each shell command, git included, as one plain command per call from the worktree root: no `;`, `&&`, pipes, `cd` prefix or heredocs.

**Start.** Confirm the worktree is based on the integration branch tip, and reset onto it when not. Read, in this order: the ticket, the spec it links in full, the glossary and the Architecture doc in full (a missing one is skipped), then only the ADRs the spec links and those linked from the `ADRs:` field of the Modules the ticket text names or touches (a spec's new ADR joins that field only at ship). Stop reading there. The code the ticket touches is read as the work needs it. Start is done when each of those reads is made. Your final report opens with the ticket's run line, `<Model tier> · <Effort> · <Where>` (a missing field prints `not set`), then lists those reads on a `Read:` line (ticket, spec, glossary, Architecture doc, each ADR by number, `none` for a missing one). Report "no doc mismatches" only after those reads.

**Build.** Follow [Build by Issue kind](../builder/ISSUE-WORK.md) in your worktree. For code, pin each Constraint with a test of when it fires, its order or its count. Put the ticket's new tests in their own file following the repo's layout so parallel branches can merge independently. Report an absent typecheck command. For pages or PDF assembly, carry the branch's required Issue record into Finish.

**Contradictions.** Compare what you find with the docs and the ticket.

- A contradiction outside the ticket's path, or a stale doc while the ticket is still buildable: note it for Build notes and carry on.
- The ticket cannot be built without breaking an ADR or a Rule across modules, or its design is wrong: stop. Commit nothing, write no Build notes, and report stopped with the contradiction and the ADR, Rule or criterion it hits.
- A Constraint your build does not meet is this stop, never a flag on `done`: fix it so every Constraint holds, or stop and name the Constraint. A Constraint holds when the state it asks for holds, whoever made it: cite the commit or check that shows it.

Context docs (glossary, ADRs, Architecture doc, specs, Spec index) are read-only. Never touch `rundown.md`: the orchestrator alone refreshes it, so no worktree carries its own copy back. Record a mismatch in Build notes; `ship` reconciles the docs.

**Verify.** Commit the work in progress to your branch (every worktree shares one stash, so commit rather than stash), merge the integration branch tip into it, then run the ticket's **Verify** steps, every step, in the order written. A failed step is fixed and re-run. A step that cannot run in this place (the ticket's Where is not here, a needed tool or service is missing, the harness refuses a permission it needs such as a wider sandbox) is a stop: commit nothing, write no Build notes, and report stopped with which step needs which place, plus the exact command for the user to run when a permission was refused.

**Finish.** Commit the work to your branch. Write `## Build notes` on the ticket: appended to the ticket file on a local tracker, a comment on a real tracker. At most five one-line notes, covering Modules added or removed, Interface names changed, new cross-module calls, and the mismatches found. Empty is written as `none`. On a local tracker, tick the acceptance criteria that are met and set the ticket's status the way the tracker closes work, in the same commit, so the merge carries it. Report done.

## End of run

1. Load the `code-review` skill and review the integration branch against its base branch, covering what merged. Each **Unread** path and **Not verified** requirement a reviewer lists goes back to that axis's reviewer once, scoped to them, before any fix; what stays unread is a flagged note. Fix what it raises in a single implementer sub-agent, on the highest Model tier and Effort among the tickets its findings touch, briefed with the **Implementer rules** and every finding. A finding left unfixed, by your choice or the fix agent's, is a flagged note with its reason. Its Finish rewrites every Build note its fix makes untrue, on that note's ticket, in the same commit. Then merge it.
2. On a real tracker, close each ticket that merged the way the tracker closes work, ticking its met acceptance criteria first. On a local tracker the merge already did it.
3. When this run changed a ticket, load the `rundown` skill, once, after the last merge and after closing tickets on a real tracker. Leave its refreshed `rundown.md` uncommitted and local.
4. Report the integration branch, the tickets built, and each open ticket with its reason: the stop an implementer or merger reported, "blocked by NN", "waits on <reference>", or "Prerequisite, needs you". Open tickets are never forced. For each stopped ticket, say what the user must fix, then end the open list with the command that ran, to rerun unchanged: resolved tickets are skipped. Then relay every **flagged note**: each thing an implementer, the review's fix agent or a merger reported beyond done (a slower suite, an untested path, a process slip, a ticket field missing, a doc mismatch), one line each with its ticket number, or `none`. A note left only in a sub-agent's report is lost. Then list the **retro references**. The first line is `Run: <reference>`, naming this session's own record, which holds the merges, the review and its fixes: its Claude session ID, or its Codex chat ID. Then one line per ticket an implementer worked on, built or stopped, naming its latest implementer, `NN <ticket title>: <reference>`; one for the review's fix agent, `Review fix: <reference>`; and one per merger sub-agent, `Merge NN: <reference>`. Each reference names that sub-agent's session record in the form retro accepts:
   - **Claude Code**: the absolute path of its transcript, `agent-<agent ID>.jsonl` in the `subagents/` folder of this session's folder under `~/.claude/projects/`. A sub-agent has no session ID of its own, so the path is its reference.
   - **Codex**: its thread ID, the ID its start returned. Each sub-agent is a chat of its own, recorded as `rollout-*-<thread ID>.jsonl` under `sessions/` in the Codex home (the `CODEX_HOME` value, else `~/.codex`).

   Close the list with the command that reviews them from a fresh chat, in your harness's syntax: `/starterkit:retro <reference> <reference> ...` in Claude Code, `$starterkit:retro <reference> <reference> ...` in Codex. Done when the run, every ticket an implementer worked on, and every sub-agent that committed to the integration branch have a line, the command names them all, and each line's record file exists.
5. Clean up every implementer worktree, then delete each implementer branch that has merged into the integration branch (`git branch -d`), so a re-run can cut its branch again.

When a refresh happened, end with the next step `rundown` printed. When a guard skipped the refresh, end with this line, exactly: "Tickets changed. Run `/rundown` to refresh the checklist." A run that changed no ticket loads nothing and prints neither ending.
