Status: shipped
Reviewed: 2026-12-25
Amends: [0006 Rundown orchestration](0006-rundown-orchestration.md)

# Autopilot builder

## Problem Statement

Building an effort still needs me at the PC. I copy a command, wait, answer a question, paste the next command, and stop when the usage limit runs out. `builder-spec` starts the Issues for me, but it runs in a chat, so it stops at the same limit as its Issues.

I ran the 0013 Issues with a script that lives outside the repo. It worked, but it is tied to that one effort and it was expensive: $202.57 at list prices for 8 Issues. Retros took 18% of that. Fourteen extra review passes cost $27.67 and changed no verdict. One Issue stopped the whole run for me four times, and notes passed between Issues grew to 190 entries that disagreed.

I need this as a skill I can use on any effort now, at a lower token cost.

## Solution

I type `/starterkit:autopilot-builder` with an effort. The skill shows which Issues it will build, which it will set aside for me, and the **Grant**: what it decides alone and what it keeps for me. When I say go, it starts the **Autopilot** and I can leave.

The Autopilot is a script. It builds one Issue at a time, each on its own branch and in its own Claude Code session. A script check and one pass by the **Stand-in reviewer** decide whether an Issue passes. An Issue that needs me is set aside with its question, and the run goes on with every Issue that does not depend on it. Usage limits are waited out.

At the end the run does one code review of the whole branch and one retro, refreshes the Rundown and sends me one alert. The report lists what was built, what was set aside and what each set-aside Issue asks. Merging, pushing and `ship` stay mine.

## User Stories

1. As a user leaving the PC, I want one command to build an effort's remaining Issues, so that I stop pasting commands.
2. As a user about to start, I want to see the Issues that will run and the ones that will be set aside, so that I can fix a missing Prerequisite before I leave.
3. As a user about to start, I want to read the Grant before the run begins, so that I know what I am approving.
4. As a user who is away, I want the Autopilot to decide every build question that Git can undo, so that a small choice does not stop the run.
5. As a repo owner, I want pushes, merges into other branches, removals, publishing, spending, credentials and `ship` kept for me, so that nothing I cannot easily undo happens while I am away.
6. As a user with one stuck Issue, I want it set aside with its question, so that independent Issues still get built.
7. As a user with a stuck Issue, I want its dependents held, so that nothing builds on unfinished work.
8. As a user returning to a set-aside Issue, I want to answer it by number, so that it resumes from its kept branch.
9. As a user answering several Issues, I want each answer to reach only the Issue I name, so that answers do not mix.
10. As a user on a limited plan, I want the run to wait for a limit to reset and go on, so that a limit costs time and not the run.
11. As a user near a limit, I want the session to hand over while some allowance is left, so that no work is cut off halfway.
12. As a user whose limit reset early, I want to end the wait myself, so that the run goes on at once.
13. As a user whose PC restarted, I want `run` to continue from saved state, so that finished Issues are not rebuilt.
14. As a user who leaves the PC on, I want it kept awake during a run, so that sleep does not stop the build.
15. As a user checking in, I want a status command, so that I can see the current Issue, the set-aside Issues and the latest log lines.
16. As a user who wants to stop at a point, I want to name the last Issue to build, so that the run ends there and can continue later.
17. As a first-time user, I want to run a single Issue, so that I can judge the result before I leave the rest to it.
18. As a user paying for tokens, I want one reviewer pass per Issue and one code review at the end, so that I do not pay twice for the same check.
19. As a user paying for tokens, I want sessions started, resumed or replaced by what each costs, so that a long wait does not rewrite a large context.
20. As a user paying for tokens, I want one retro for the whole run, so that the retro share of the cost drops.
21. As a reviewer of the branch, I want each Issue's cited evidence opened before it passes, so that a bare "done" cannot close an Issue.
22. As a reviewer of the branch, I want failed and set-aside work kept off the run's branch, so that the branch holds only Issues that passed.
23. As a maintainer, I want retro findings filed and never applied by the run, so that skills do not change under it.
24. As a builder of a later Issue, I want only new notes that name my Issue or all Issues, so that I do not read repeats that disagree.
25. As a user who edits an Issue or the tier table during a run, I want the change used from the next Issue on, so that I need not restart.
26. As a user in Claude Code, I want the Rundown to print the Autopilot command beside the whole build, so that I can choose whether to stay.
27. As a user returning to the PC, I want one alert and one report, so that I learn the result without reading logs.
28. As a user who prefers to be present, I want `builder-spec` unchanged, so that I keep the parallel build.
29. As a user on Codex, I want no Autopilot command printed there, so that I am not offered one that cannot run.
30. As a user closing the effort, I want the run's state and logs removed with the Scratch, so that nothing is left to clean up by hand.

## Implementation Decisions

### Modules

- **Building** gains the user-invoked skill `autopilot-builder`: a short `SKILL.md`, the Autopilot script, its limit hook and its prompt files. It starts from the 0013 script. `builder` and `builder-spec` keep their behaviour.
- **Issue planning** changes `rundown` to print the Autopilot command.
- **Setup and navigation** adds the skill to `guide`'s Flow map, including when to pick it over `builder-spec`.
- **Review and delivery** changes the Retro completion marker rule, as described under End of run.
- **Plugin tooling** registers the skill in the manifest and both catalogs and gains the ported test suite.

Write the skill and its prompts with `writing-for-agents`, and keep them short. Take text from the Opus and Sonnet prompting guides only for a behaviour seen in the 0013 run. Where a script can enforce a lesson, make it script behaviour and leave it out of the prompt.

### The Autopilot is a script

[ADR 0004](../../../docs/adr/0004-the-autopilot-is-a-script.md) decides this. The script is Python, holds no model context, waits out usage limits and restarts from saved state. It works in Claude Code only, because it depends on that command line and its limit signals. It supports the local Markdown tracker only. On another tracker every command exits 1 and names `builder-spec`.

| Command | What it does |
| --- | --- |
| `plan` | Shows the Issues in order with model and effort, and what will be set aside. Starts nothing. |
| `run` | Starts the run, or continues it from saved state. |
| `run --once` | Builds one Issue, then stops. |
| `stop-after <NN>` | Ends the run after that Issue. Works while a run is active. |
| `status` | Shows the current Issue, the set-aside Issues with their questions, and the latest log lines. |
| `reply <NN> -` | Passes the user's exact words, read from standard input, to one set-aside Issue. |
| `resume` | Ends the current wait. |

Every command takes the effort first, for example `run .scratch/<effort> --once`. Exit code 0 means every Issue is closed, or the stop the user asked for was reached. Exit code 3 means the user is needed. Exit code 1 is a fault. `--once` and `stop-after` leave the end review, the retro and the Rundown refresh to the `run` that finishes the effort.

### Choosing the effort

- The user types `/starterkit:autopilot-builder <path>`. The path is the effort folder or its `rundown.md`. A Rundown path only names the effort; its content is never read.
- With no path, `plan` lists every effort under `.scratch/`, at any depth, that has an open build Issue or an unfinished run. The user picks by number. A `*-follow-ups/` folder is listed when it has a `rundown.md`. Each line shows the path, how many Issues would build and how many would be set aside.
- An unknown path prints the same list and exits 1. One run builds one effort.
- After the path the user can add `--once`, `status`, `stop-after <NN>`, `reply <NN> <words>` or `resume`. Typed with only the path on an effort that has a run, the skill shows `status`, and the user's go continues a stopped run under the same Grant.
- `stop-after` ends the run once no open Issue numbered NN or lower can still be built.

### Start

1. The skill runs `plan`, shows its output and the Grant, and starts the script in the background when the user says go. That go accepts the Grant.
2. `plan` lists what the run will set aside: each Prerequisite, each Issue whose Where is `desktop`, each Issue with a Verify step marked `(needs you: ...)`, and each Issue held by its Status or by a condition in words. It also names their dependents.
3. The run gets its own branch, cut from the current branch, in a worktree of its own. A later `run` on the same effort finds both and continues there.
4. A new worktree holds only committed files. So the script copies the uncommitted spec, Issues, effort records and Context docs into it and commits them by path as one setup commit, without `rundown.md`. The user's checkout stays as it was. When Git ignores the Issues, the script stops before the first session and says so.
5. From then on the run's worktree holds the live copy of the Issues and docs. `plan`, `status` and the report print its path. The script commits the user's edits there by path before it cuts the next Issue's branch, including a Prerequisite or `desktop` Issue the user closed by hand. An edit in the user's own checkout does not reach the run. The report warns that this checkout still holds the old uncommitted copies, because Git refuses to merge the run's branch over them.
6. State, reports and raw logs live in an `autopilot/` folder inside the effort's Scratch in the run's worktree. The folder ignores itself in Git, so no review sees it, and `ship` deletes it with the Scratch. Nothing is written to the plugin's own folder, which is a cache for an installed plugin.

### Choosing the next Issue

- The script reads the Issues and `docs/agents/model-tiers.md` directly, never the Rundown. It reads them afresh before each Issue and after each wait.
- An Issue is done when its Status is `resolved` or `done`. Only a `ready-for-agent` Issue is built. `plan` sets aside every other open Issue, `wontfix` included, with its Status as the reason. A Decision ticket is never built.
- A blocker is a local number or a path into another effort. Any other condition written in words holds the Issue, and `plan` prints it.
- An Issue's model and effort come from its Model tier.
- The next Issue is the first open build Issue, in number order, that is not set aside and whose blockers are all done. An entry that points into another effort is an upstream blocker. The script reads its status only, and never takes it for a local Issue number.
- Every build Issue in the effort counts, including one that links another spec. The end review checks each Issue against the spec it links.
- Issues build one at a time.

### Building an Issue

- Each Issue gets its own branch, cut from the run's branch. The run's branch moves forward only when the Issue passes.
- The session follows the Implementer rules of `builder-spec`, read from that file in the installed plugin, so the rules have one source. The script takes the orchestrator's part. The session resolves its own read list by the rule `builder-spec` gives for it. No code review runs per Issue.
- Bulk reading goes to sub-agents.
- A note reaches a later Issue only when it is new and names that Issue or all Issues.

### Checking an Issue

1. **Script check.** The Status is closed, every criterion is ticked, and `check_verify.py` passes on the Issue's branch against the run's branch. The script also checks that the Issue removed no tracked file, commit or branch, apart from removals the user approved for it.
2. **Stand-in reviewer.** One pass at `standard`, in a read-only session. It opens the evidence that each Verify record cites, then returns one verdict: passed, an answer for the session, or a question for the user. There is no second look, advisor or skeptic.

A removal the user has not approved sets the Issue aside at once, with its question. Any other failed check, and any answer, goes back to the Issue's session. The Stand-in reviewer answers a question by taking the option it would recommend, within the Grant. As a guard against a loop, an Issue still open after 6 answers is set aside.

### The Grant

- **The Autopilot decides** every build question that Git can undo, and local commits on the run's branches.
- **The user keeps** pushes, merges into another branch, removing a tracked file, branch or commit, publishing, spending, credentials and `/ship`. Sending project data to a recipient the user has not authorized stays with the user too, since Git cannot undo it.
- Every session that can write runs with deny rules, the end review, its fix agent and the retro included. The rules cover the Git and GitHub commands behind the kept list. When the user approves a removal, the script lifts the matching deny rule for that Issue only.
- The repair limit in **Building** stays as [0016 Recurring corrections](0016-recurring-corrections.md) sets it. When it asks for the user's words, the Issue is set aside. The Stand-in reviewer cannot grant another fix.

### Setting an Issue aside

- An Issue that needs the user is set aside with its question, the options and a recommendation. The script commits any unfinished work to the Issue's branch, keeps that branch, and returns to a clean run's branch. The Issue stays open.
- The run builds every Issue that does not depend on it, directly or through other Issues. It ends early only when nothing else can be built.
- `reply` names the Issue, because several can be waiting. The user's words reach the session verbatim and count as the user's words under the repair rules. The Issue's branch first takes in the run's latest work. The Issue then passes the same two checks as any other. When the reply approves a removal, the script records it for that Issue and the check accepts only what was approved.
- While a run is active, a reply is stored and that Issue resumes after the current one. Otherwise `reply` continues the run itself.
- An Issue that passes after the end review, through a reply or because the user finished a Prerequisite and ran `run` again, gets another end review over the new commits only. The retro does not repeat. The user can run it by hand.

### Models and sessions

| Job | Model and effort | Session |
| --- | --- | --- |
| Build an Issue | The Issue's Model tier | Full session, 1-hour cache |
| Stand-in reviewer, and picking retro findings | `standard` | Stripped read-only session, 5-minute cache |
| End code review | `exacting` | Fresh full session |
| Retro | `exacting` | Fresh full session |
| Finding and extracting | Haiku 5.5 | Returns paths and lines, never a verdict |

- No job uses Sonnet. Sessions start with a full model ID. For sub-agents, the script sets the full ID behind each family name in the session's environment, because a bare `opus` meant 5.5 on the CLI of the 0013 run.
- An Issue goes on in the same session when less than an hour has passed. After a longer wait or a compaction it goes on in a fresh session with a handoff.

### Limits, faults and leftovers

- When 5% of a usage limit is left, a hook tells the session to stop and hand over. The script waits for the reset and goes on.
- A limit reached without that warning is waited out. A short fault is retried.
- When an Issue ends, the script stops every process the Issue left running.
- The PC is kept awake while the script lives. A PC restart ends the run, and `run` continues it.

### End of run

The end steps start when no Issue can be built any more, in this order:

1. **Code review.** A fresh session follows the End of run section of `builder-spec` and the rules it refers to for review fixes, read from that file, over what the run merged. It starts no open Issue, and set-aside Issues go in as stopped. It skips the branch cleanup, because the Grant keeps removals for the user. The report lists the branches. A proposed Follow-up ticket goes in the report and is not written. A failed review repair can reopen an Issue, so the script reads every Status again afterwards. A reopened Issue counts as set aside.
2. **Retro.** One fresh session runs `retro` over the run's Issue sessions. The Stand-in reviewer picks up to 3 findings. They are filed under the retro follow-ups, committed by path and never applied.
3. **Rundown.** The script sends the typed `rundown` command with the effort. That is the requested path. The guarded refresh would skip, because the new worktree has no `rundown.md`.
4. **Alert.** The chat that started the script sends one alert when the script exits, with one report: Issues built, each set-aside Issue with its question, dependents still blocked, unfixed review findings, filed retro findings, proposed Follow-up tickets, the kept branches and the retro references.

This amends 0006's rule that Retro counts only when the user finishes it. The Autopilot's retro also writes the completion marker, under the existing condition that every build Issue is done. `retro` also accepts the Issue an Autopilot session was given. This also amends 0006's rule that the user runs Retro. With an Issue set aside, there is no marker and Retro stays open.

### Rundown

In Claude Code, inside a Git working tree and on the local Markdown tracker, `rundown` prints the Autopilot command directly after the whole-build command, wherever it prints that one: the line "Or let it build them one at a time while you are away:" and one code block with `/starterkit:autopilot-builder` and the effort's path. `builder-spec` stays the first command. Codex, other trackers and folders outside Git show no Autopilot command.

### What the 0013 script loses

Remove the state pins, the blind-comparison rules, the dropped-discovery check, the live-session budget, the second reviewers, the per-Issue retro and the fixed branch and effort. Remove its reading of `rundown.md`, which broke when the layout changed.

## Testing Decisions

Keep verification cheap. The user wants the skill in use soon, and bugs found in use become Issues in the build follow-ups.

**One seam:** the Autopilot's command line. Each test runs a command on a temporary Git repo with a fake `claude`. It asserts on Git state, Issue Status, saved state, the exit code and the calls the fake received. It never asserts on internal functions.

**Prior art:** the 0013 suite and its fake `claude`, and the offline session tests in **Plugin tooling**. Port the 0013 cases that still apply and register the suite so the pre-commit hook runs it. Drop the cases for removed parts.

The suite covers:

| Case | Expected outcome |
| --- | --- |
| Clean run over dependent Issues | Issues build in order, one session and one reviewer pass each, then one code review, one retro and one Rundown refresh. Exit code 0. |
| `plan` with a Prerequisite, a `desktop` Issue and a `(needs you: ...)` step | All three and their dependents are listed. No session starts. |
| `plan` with no path, a wrong path, a `rundown.md` path and a nested effort | The first two print the list, and the wrong path exits 1. The others select the right effort. No session starts. |
| A `needs-info` Issue, a `wontfix` Issue, a Decision ticket and a blocker written in words | None is built. `plan` names the reason for each. |
| An Issue needs the user | It is set aside, its branch is kept, the run's branch is clean, independent Issues build and dependents wait. Exit code 3. |
| `reply` to one of two set-aside Issues | Only that Issue resumes, with the run's latest work and the exact words. The end review covers only the new commits. |
| The script check fails | The run's branch does not move, and the session gets the fault. |
| An Issue removes a tracked file, then the user approves it | It is set aside with its question. After the reply it passes. A second, unapproved removal sets it aside again. |
| The end review reopens an Issue | It is reported as set aside, with no retro marker. Exit code 3. |
| The user closes a Prerequisite in the run's worktree | The edit is committed and its dependents build. |
| An upstream blocker with a local-looking number | It is not read as a local Issue. |
| Tier table or Issue edited during a wait | The next session uses the new values. |
| 5% of a limit left, and a limit reached without warning | Both wait for the reset. The first stops with its handoff written. Each goes on in the same session within an hour, and in a fresh one with a handoff after a longer wait. |
| A wait over an hour, and a compaction | A fresh session starts with a handoff. |
| Script killed mid-Issue | `run` continues without rebuilding a finished Issue. |
| An Issue leaves a process running | It is stopped when the Issue ends. |
| `run --once` and `stop-after` | The run stops there, with no end steps. |
| Repeated notes, and a note for another Issue | Neither reaches the session. |
| Uncommitted spec and Issues, and Issues that Git ignores | The first get the setup commit. The second stops before any session. |

Beyond the suite, run `check.sh`, `load-test.sh` and `plan` on a real effort. The first real Issue with `run --once` is the live proof. No Eval and no driven skill runs in this build.

## Out of Scope

- Parallel Issues are a later build, `.scratch/autopilot-parallel/`. It waits for this one to ship.
- Codex support is a later build, `.scratch/autopilot-codex/`. It waits for this one to ship.

## Further Notes

- The spec and the Issues are each written in a fresh session, to keep each context focused.
- The installed plugin gets the skill only after a push and a plugin update, and the push needs the user's yes. Until then the script runs by its path.
- The cost figures come from the 0013 run at list prices, as a stand-in for the share of the usage limit. About 59% was new text entering sessions, 24% output and 17% re-reading context. That is why the design limits session starts and repeated reviews more than context length.
- Draft [0014 Routes to delivery](0014-routes-to-delivery.md) also amends 0006. Whichever ships second reconciles its Rundown changes with the first.
