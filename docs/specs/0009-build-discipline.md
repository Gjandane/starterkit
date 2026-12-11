Status: shipped
Reviewed: 2026-12-10

# Build discipline

## Problem Statement

Most of my work runs through the build loop: `to-tickets`, then `builder`, `builder-spec` or a wave from the launch block. The audit of about 430 runs found the same gaps across all of it:

- Every review finding gets fixed. `builder` says "Fix what the review raises", `builder-spec` fixes what it raises "by your choice", and the launch block fixes only contradictions and check failures. The three disagree, and the first two grow fix work without a limit. In an earlier build, audits kept adding fix tasks until there were 25.
- The Verify rules exist in three copies that have drifted. `builder-spec`'s copy lacks "re-run in the state it failed in", the stand-in rule and the feature-file clause, so its implementers and wave sessions skip the Doctor that `builder` runs. Nothing says what counts as proof: a sub-agent's "done", a cached output or "it compiles" can pass a step.
- A failed step goes straight to a code change, even when the check itself was wrong (a stale build, the wrong port).
- An old test that already fails on the base blocks the ticket, or gets "fixed" in a change that never touched it.
- The Code branch has no rule for when the docs are silent, so a build may pick a large change where a small one passes, or thread a new value through five layers without stopping.
- Build notes record shape changes and doc mismatches, never the choices a ticket left open. After a wave run I cannot tell what a session picked or why. The five-note limit is written three times, with no order for what to keep.
- An implementer fix round started fresh gets no history of what came before.
- Reports mix measured results with guesses, and `builder-spec`'s end report gives a stopped ticket no evidence or risk, so I cannot tell which one to look at first.
- A wave run merges on a bare "done" report, with no recorded evidence for its Verify steps.
- `to-tickets` handles a shared file only by serializing tickets, never by splitting the file, and a wide refactor's migrate batches run a script nobody proved on one batch first.

## Solution

The build loop gets one rule set, one home for it, and reports I can act on:

- One **bar** rule at every review fix loop (`builder`, `builder-spec`, the launch block): fix a finding only where this change leaves the bar unmet, adds a bug a user would hit or makes a comment untrue; list every other finding in one line, unfixed, including any problem the base already has.
- `builder/ISSUE-WORK.md` gains a `## Verify` section and the Build notes rules. `builder`, `builder-spec`'s implementers and wave sessions all read that file already, so each rule has one copy and reaches every build. Each caller keeps only its own stop and commit steps.
- Every build records the command or drive and its result from this run as proof for each step, checks the build, location and artifact after a failure, and runs the Doctor for a cited feature file. When an old step fails, `builder/BASE-FAILURE.md` tells the run how to compare it with the base in its own checkout. The run marks and reports a matching **Base failure**. The ticket can resolve once every other requirement is met. A blocking hook or a base rerun that still reaches no check stops the ticket.
- The Code branch prefers the smallest change that passes the check, and treats a new value threaded through several layers as a reason to stop and look.
- Build notes gain a third kind, each choice the ticket left open with the reason for the pick, and a keep order when more than five apply.
- Reports label only unmeasured claims, "(inferred)" or "(guess)". `builder-spec`'s end report gives each stopped and Prerequisite ticket the call, the pick, the evidence and the risk, riskiest first. Implementers and wave sessions report the recorded evidence for every Verify step before their branches can merge.
- A fresh implementer for a fix round gets the original brief, every later directive and the prior report.
- `to-tickets` splits a shared file before it serializes, and proves a wide refactor's script on a hand-migrated batch before it fans out.

## User Stories

1. As a developer running `builder`, I want review findings fixed only where my change leaves the bar unmet, adds a bug a user would hit or makes a comment untrue, so that the fix loop stays the size of my change.
2. As a developer, I want every other finding listed in one line, unfixed, so that I decide later what is worth fixing.
3. As a developer, I want a problem the base already has listed rather than fixed, so that my change carries no unrelated edits.
4. As a developer running `builder` with no ticket, I want the bar to be the described work, the repo's written rules and its check command, so that the same rule applies without a ticket.
5. As a developer running `builder-spec`, I want its review fix agent briefed with the fix findings only, so that it fixes nothing below the bar by choice.
6. As a developer running `builder-spec`, I want a finding the fix agent leaves unfixed reported as a flagged note with its reason, so that no finding disappears.
7. As a developer running a wave, I want the merged-run review to fix missing requirements and written-rule breaches as well as contradictions and check failures, so that a wave meets the same bar as a single build.
8. As a developer, I want the bar rule worded the same at all three review sites, so that the three build paths never disagree on what gets fixed.
9. As a developer, I want a Verify step to pass only on evidence recorded for that step in this run, so that a sub-agent's "done", a cached output, a timestamp or "it compiles" never passes it.
10. As a developer, I want a failed step to check the check first (right build, right place, real artifact), so that a stale build or a wrong port does not lead to a code change for a bug that isn't there.
11. As a developer, I want a fixed step re-run in the state it failed in, on every build path, so that the fix is proven where it broke.
12. As a developer, I want a step run against hand-written stand-ins marked partial with each stand-in named, on every build path, so that I know what was not really tested.
13. As a developer running `builder-spec`, I want its implementers to read the cited Verify skill and feature file, run the Doctor first and follow the cleanup, so that a feature-file step is proven the way `builder` proves it.
14. As a developer running a wave, I want each session to do the same with a cited feature file, so that wave runs stop skipping the Doctor.
15. As a developer, I want no build path to edit the Feature map, and a Build note to name any feature file the change makes wrong, so that I run `/starterkit:setup-verify` to repair it.
16. As a developer, I want the base rerun in my checkout to match both the failing test name and its first assertion or error line, so that a new error in an already failing test gets fixed.
17. As a developer running `builder`, I want it to name any file we both edited and stop before stashing, so that my changes and their staging stay intact.
18. As a developer running implementers or wave sessions, I want each to commit its work, check out its base by commit and return to its branch after the rerun, so that concurrent sessions can use their own checkouts.
19. As a developer, I want a Base failure left unfixed, its line marked "(base failure: <failing test names or first error line>)" and listed in the report, so that I see it and decide what to do with it.
20. As a developer, I want a proven Base failure to allow resolution when the remaining checks and hooks permit it, so that an unrelated failing test need not hold up the build.
21. As a developer, I want a step for new behaviour never counted as a Base failure, so that a red test for my own work is never waved through.
22. As a developer running a wave, I want the launch block report to list Base failures, so that a wave hides none.
23. As a maintainer of the kit, I want the shared Verify rules in one section of `ISSUE-WORK.md`, read by path from all three build paths, so that the copies cannot drift again.
24. As a maintainer, I want each build path to keep only its own stop and commit steps, so that each skill says only what differs.
25. As a developer, I want a build to choose the smallest change that passes the check where the docs are silent, so that unasked-for design does not land in my code.
26. As a developer, I want a new value threaded through several layers to make the build stop and look for one place that already holds the value or can own it, so that the value is read where it lives.
27. As a developer, I want the build to thread the value and record a choice Build note when no such place fits, so that the build keeps moving and leaves a trail.
28. As a reviewer after a wave run, I want Build notes to record each choice the ticket left open, what was picked and why, so that I can review a decision nobody asked me about.
29. As a developer, I want a Build note naming a wrong feature file counted inside the five, so that the limit means the same thing everywhere.
30. As a developer, I want doc mismatches kept first, then shape changes, then choices, when more than five notes apply, so that the notes `ship` needs most survive.
31. As a developer, I want each note past five sent to the run's report as a flagged note, so that no note is lost.
32. As a maintainer, I want the Build notes content rules in `ISSUE-WORK.md` beside the page and PDF record rules, so that one copy serves every build path.
33. As the `ship` step, I want Build notes in the same three kinds from every build path, so that I reconcile the docs from one format.
34. As a developer reading a report, I want only claims no run this session measured labelled "(inferred)" or "(guess)", so that the report stays short and I know which claims to check.
35. As a developer running `builder-spec` or a wave, I want the orchestrator to pass the labels on unchanged, so that a guess never reaches me as a fact.
36. As a developer running `builder-spec`, I want each stopped and Prerequisite ticket in the end report as one line with the call, the pick, the evidence and the risk, riskiest first, so that I know which ticket to look at first.
37. As a developer, I want unfixed review findings to stay one plain line each, so that the action-item shape is kept for calls I own.
38. As a developer running `builder`, I want its final message to keep its current shape, so that a run with one call stays short.
39. As a developer running `builder-spec`, I want each implementer's done report to give each Verify step's command or drive and its recorded result, so that the orchestrator merges on evidence.
40. As a developer, I want a Verify step with no recorded evidence sent back to the implementer as unmet, so that an unproven step never merges.
41. As a developer running a wave, I want the launching session to require recorded evidence for every Verify step before merging a branch, so that a wave never merges on a bare done report.
42. As a developer running `builder-spec`, I want a new implementer started for a fix round to get the original brief, every later directive and the prior report, so that it does not redo or undo earlier work.
43. As a developer planning tickets, I want `to-tickets` to split a shared file first, so that each ticket writes its own piece and the pieces merge where they are read.
44. As a developer, I want two tickets that each write their own field into one file treated as sharing that file, so that a hidden collision is caught at planning time.
45. As a developer, I want serializing kept as the fallback when a file cannot be split, so that tickets still never write one rule two ways.
46. As a developer planning a wide refactor, I want the first migrate batch done by hand, then the script built and rerun on that batch, so that the script is proven before it fans out.
47. As a developer, I want the script to reproduce the hand result before it runs on the other batches, so that a wrong script never touches the whole codebase.
48. As a kit user reading `guide`, I want its build sentences to stay true, so that the Flow map does not lie between specs.
49. As a maintainer, I want the always-loaded build text to grow only by what every run needs, with planned and actual word counts, so that each build's reading cost stays visible.
50. As a developer, I want a failed stash pop to stop the build and name the stash entry, so that I can recover my changes.
51. As a developer, I want a base run that reaches no checks retried once and both outputs reported if it still cannot run, so that I can diagnose the stop.
52. As a developer, I want a blocking commit or merge hook to leave the ticket open with the command I need to run, so that I can resolve the failure before its branch merges.
53. As a developer running `builder-spec`, I want its merge guard to compare each failure with the implementer's evidence, so that a known Base failure is flagged and a new failure goes to the merger.
54. As a developer running a wave, I want a stopped or unproven branch kept with its worktree and the step named in the report, so that I can resume it.
55. As a developer running a wave, I want a partial step with named stand-ins and recorded evidence to remain eligible for merge, so that I can see what was exercised.
56. As a developer reviewing a wave, I want the post-merge check compared with the sessions' reported Base failures, so that the review fixes only failures within the bar.
57. As a developer running `builder`, I want it to leave my other edits in place during the `HEAD` rerun and name them if they could explain a failure, so that I can investigate before it changes code.

## Implementation Decisions

### Building: `builder/ISSUE-WORK.md` (Build by Issue kind)

- **One home for shared build rules.** The file keeps its name and title, "Build by Issue kind". `builder`, `builder-spec`'s implementers (the review fix agent included) and wave sessions already read it, wave sessions by absolute path from the launch block, and wave sessions never load `builder/SKILL.md`. So every rule all three build paths share goes here, once. `builder`, `builder-spec`, the launch block and the Architecture doc cite its path.
- **Code branch.** Adds three rules beside the `tdd` line:
  - Where the docs are silent, choose the smallest change that passes the check.
  - A new value threaded through several layers is a reason to stop and look: look for one place that already holds the value or can own it, and read it there. When none fits, thread it and record a choice Build note.
  - When an old test fails in the closing full-suite run, follow the sibling Base failure procedure before changing code. A `builder-spec` implementer first commits its work, merges the integration tip and reruns the failing suite. If it still fails, compare against that exact tip.
- **New `## Verify` section.** The shared Verify rules move here from `builder` Finish step 2, `builder-spec`'s Implementer Verify rule and the launch block's each-session line:
  - Run every Verify step, in the order written.
  - A step passes only on evidence recorded for that step in this run. Record the command or drive and its result. For a command that prints output, include the last lines. For a silent command that would fail on a bad result, record its exit code, for example `exit 0, no output`. Otherwise, read back and record the result it produced. For a visual check, describe the end state observed and give the path to the screenshot or state saved during this run. A sub-agent's done report, an earlier or cached output, a timestamp or "it compiles" is not proof.
  - When a step fails, check the build, location and artifact first. For an existing-behaviour step, compare with the base before fixing the failures introduced by the change. Rerun a fixed step in the state where it failed.
  - A step run against hand-written stand-ins for another ticket's or skill's output is partial: its line ends with "(partial:" plus each stand-in and ")", and the report names it.
  - When a step cites a feature file, read the Verify skill and that file, run its **Doctor** first and follow its cleanup. Only `setup-verify` edits the **Feature map**. Name any feature file the change makes wrong in a Build note so the user can run `/starterkit:setup-verify` (Codex: `$starterkit:setup-verify`). Moving the shipped `builder` rule here gives implementers and wave sessions the same procedure. [0007 Setup-verify](0007-setup-verify.md)
  - A **Base failure** is a Verify step for existing behaviour that fails the same way on the base. A step for new behaviour never counts. For an old failure, follow the sibling `BASE-FAILURE.md`.
- **Build notes rules.** The content rules move here from the three sites, beside the existing routes to the page and PDF record rules:
  - Three kinds, one line each: shape changes (Modules added or removed, Interface names changed, new cross-module calls); mismatches with the docs, a feature file the change makes wrong included; each choice the ticket left open, what was picked and why.
  - At most five notes. Empty is written as `none`.
  - A wrong feature file counts inside the five. Keep doc mismatches first, then shape changes, then choices. Send each note past five to the run's report as a flagged note. This supplies the Build note handling requested by [0007 Setup-verify](0007-setup-verify.md).
  - Page and PDF records stay outside the five, as Content pages and Assembly already say.
- **Closing lines.** The return line stays before the `## Verify` section and returns to the caller's own steps. Each caller's Verify step points to that section. `builder` verifies after its review. Implementers verify after merging the integration tip. Wave sessions verify before the launching session merges their branches. It replaces "the calling builder's Verify and Finish steps". "A delegated implementer reports a blocked branch or a question for the user as stopped" stays. The report line gains the label rule: a report labels only claims no run this session measured, "(inferred)" or "(guess)"; a claim with no label was measured by a run this session. `builder`, implementers and wave sessions label; `builder-spec` and the launch block pass labels on unchanged.

### Building's Base failure procedure

The sibling `builder/BASE-FAILURE.md` owns the procedure. Both the Code branch's closing suite and the shared Verify section point here. Only a run with a failing existing-behaviour step reads it.

| Caller | Base commit | How the run compares and returns |
|---|---|---|
| `builder` | Current `HEAD`, before its Finish commit | If a file the run changed also contains user edits, stop before stashing and name the file. Otherwise stash only the run's changed paths, including new files. Leave the user's other edits in place, rerun on `HEAD`, compare, then pop that stash. If the pop fails, stop and name the stash entry. |
| `builder-spec` implementer | The exact integration tip merged into its work | Commit the work on its own branch. Check out the base by commit with detached `HEAD`, rerun and compare, then check out the implementer's branch again. |
| Wave session | The start commit recorded by the launching session | Commit the work on its own branch before the comparison. Check out the recorded commit with detached `HEAD`, rerun and compare, then check out the session's branch again. |

Each run uses its own checkout. Dependencies, build setup and local secrets stay available. Run commands individually from the checkout root. Checking out the commit also works when another worktree holds the base branch.

- For `builder`, a passing base rerun means the change caused the failure. Restore the work and fix it. If the rerun fails and the user's unrelated edits could affect the step, restore the work, stop and name those edits. Leave the failure unclassified and unfixed. If the edits cannot affect the step, use the usual comparison.
- Match both the failing test name and its first assertion or error line. Ignore only values that vary between runs, such as timings, paths and generated IDs. A different error in the same test is a failure introduced by the change. For a non-test command, match a nonzero exit and the first error line. Fix each failure introduced by the change and rerun until it passes or matches the base. Leave matching failures unfixed, end the Verify line with `(base failure: <failing test names or first error line>)`, and list them in the report. A ticket with only proven Base failures can resolve if its hooks allow it.
- If the base run reaches none of the step's checks, inspect the build, location and artifact, then rerun the step once on the base. No tests, a setup error or a stale build can produce this result. If the retry still reaches no check, restore the work or return to the branch, stop and report both base outputs. The evidence supports neither a code fix nor a Base failure.
- Honor every hook. If a hook blocks the commit needed before a base rerun, stop with the hook output and the commit command for the user. A Base failure requires output from the base. If a proven Base failure later blocks a pre-commit or pre-merge-commit hook, stop and give the user the commit command. Every stop leaves the ticket open and its branch unmerged, even when the step produced output.

### Building: `builder`

- **Finish step 1, the bar rule.** "Fix what the review raises." is replaced by the rule sentence, verbatim at all three review sites:
  > Fix each finding where this change leaves the bar unmet, adds a bug a user would hit or makes a comment untrue. List each other finding in the report in one line, unfixed, including any problem the base already has.

  Its bar is the spec's requirements, the ticket's acceptance criteria, Constraints and Verify steps, the repo's written rules and its check command, for its one ticket, or the described work when there is no ticket. The report is the run's final message.
- **Finish step 2.** Point to the shared Verify section. With no ticket, run the full test suite alone. If a step cannot run here, leave the ticket open, commit nothing and write no Build notes. Give the user the command to run if the harness refused permission.
- **Finish step 4.** Keeps where the notes go (the ticket file on a local tracker, a comment on a real tracker), resolution, ticking and the commit by path. The note content rules leave for `ISSUE-WORK.md`.
- **Final message.** Lists Base failures and carries the claim labels. It keeps its current shape: the action-item shape is `builder-spec`'s only, since a `builder` run rarely holds more than one call.

### Building: `builder-spec`

- **Run step 3, fix rounds.** Return a done report with an unmet Constraint or a Verify step with no recorded evidence. Resume the implementer or start a new one on its branch. Give a replacement the original brief, every later directive and the prior report.
- **Run step 3, merge guard.** Honor a blocking hook first. For a completed merge with a red check, compare every failing test name or first error line with the Base failures in the implementer's report. If all match, keep the merge and relay the matches as a flagged note. If any differ, the merger follows its existing resolve-or-abort procedure. A conflict still goes to the merger.
- **Implementer rules, Verify.** Keeps committing the work in progress, merging the integration branch tip and the stop for a step that cannot run in this place. The rest points to `ISSUE-WORK.md`'s Verify section. This gives implementers the re-run, stand-in and feature-file rules they lack today. The brief expands every `ISSUE-WORK.md` link to its absolute path in the installed plugin, as it already does for the Build link.
- **Implementer rules, Finish.** Keeps where the notes go, ticking and the status in the same commit. The note content rules leave for `ISSUE-WORK.md`. The done report gives each Verify step's command or drive and its result as recorded under the shared Verify rules.
- **End of run step 1, the bar rule.** The same verbatim rule sentence, with the bar sentence: "The **bar** is the spec's requirements, each ticket's acceptance criteria, Constraints and Verify steps, the repo's written rules and its check command." The fix agent is briefed with the fix findings only, not every finding. "A finding the fix agent leaves unfixed is a flagged note with its reason" stays; "by your choice" goes. The report is step 4's flagged notes. The Unread and Not verified rule stays.
- **End of run step 4, the report.** Each stopped and Prerequisite ticket gets one line: the call, the pick, the evidence, the risk, riskiest first. The rerun command still closes the open list. Unfixed findings stay one plain line each. Base failures and Build notes past five arrive as flagged notes. Labels pass through unchanged.
- **Implementer rules size.** The brief pasted into every implementer stays about level at 664 words: the moved Verify and Build notes text offsets the done-report and pointer lines.

### Issue planning: `to-tickets`

- **Shared files.** The first move is to split: each ticket writes its own piece, merged where it is read. Add: two tickets that each write their own field into one file still share that file. The existing serializing moves (block one ticket on the other, or keep the shared piece in one ticket and name it in the other's Constraints) stay as the fallback, so one rule or definition still has a single owner.
- **Wide refactors.** Expand, migrate in batches, contract stays. The first migrate batch is done by hand; then the script is built and rerun on that batch, and it must reproduce the hand result before it runs on the other batches. Every other migrate batch is blocked by the first. The rerun starts from that batch's state before the hand edit. Compare the script's complete change set with the hand migration, including new files and deletions. Continue only when paths and contents match.
- The environment Verify line and the Verify-cites-Feature-map line belong to spec 0007 and are untouched.

### Issue planning: `rundown/LAUNCH-BLOCK.md`

This spec owns the launch block's Bar, Build notes and Verify passages, including the evidence used for merge, post-merge review and reporting. S7 edits its passages after this spec ships.

- **Each session.** Give the session the run's start commit and the absolute path to Build by Issue kind. Point it to the shared Verify and Build notes rules. It commits on its branch before a base comparison or a long wait, then records the ticks and Build notes when the ticket qualifies. On a local tracker it commits those records and the resolution on its branch. It reports the recorded evidence for each Verify step, identifies partial or unrun steps and lists any stop or Base failure. Each session may use subagents. Its existing restrictions on merging, rebasing, pushing and editing the Rundown still apply.
- **Merge.** Read each report and diff. Merge only a branch with recorded evidence for every Verify step and no stop. An unrun step, missing evidence or a stop leaves the ticket open and the branch unmerged. Keep its worktree and report the branch as not merged, naming the step. A partial step with named stand-ins and recorded evidence is eligible when the other steps and merge conditions are met. On an external tracker, the launching session closes the Issue after its branch merges.
- **Post-merge check and review.** Compare failures with the sessions' reported Base failures by failing test name or first error line. List matches unfixed. Apply the verbatim bar rule to the remaining findings. The bar is the run's tickets, the specs they link and the repo's written rules. Fix contradictions between tickets, missing requirements, written-rule breaches and check failures caused by the change. Correct Build notes made inaccurate by those fixes.
- **Report.** List Base failures, partial and unrun steps, and branches kept unmerged with the step that held each one. Pass claim labels on unchanged.

### Glossary

- **Base failure** is a new term. **Build notes** is widened to "each choice the ticket left open with the reason for the pick". **Bar** already exists, from the map's bar rule ticket.

### Setup and navigation: `guide`, and `rundown/SKILL.md`

- No edit. No guide or rundown sentence becomes false under this spec; guide's `builder-spec` report sentence and its code-review sentence stay true. New guide text is Left for S7.

### Review and delivery: `code-review`

- No edit. No adversary reviewer. The Spec (c) proof rule and **Unproven** list belong to S4 and need no caller edit here: Spec (c) enters the fix set only as a bug this change adds that a user would hit.

## Growth budget

Keep inline only what every run needs. Prune no-ops in each edited passage and keep one copy of the shared rules. The planned counts include about 143 words for the bar rule. The conditional `builder/BASE-FAILURE.md` procedure is outside the always-loaded budget. Growth budget (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/05-growth-budget.md`)

| Budgeted text | `wc -w` now | Planned |
|---|---|---|
| `builder/SKILL.md` | 915 | about 875 |
| `builder-spec/SKILL.md` | 2214 | about 2335 |
| `builder-spec` Implementer rules brief | 664 | about 664 |
| `to-tickets/SKILL.md` | 2075 | about 2140 |
| `rundown/LAUNCH-BLOCK.md` | 908 | about 925 |
| `builder/ISSUE-WORK.md` | 164 | about 410 |

Text that moves to `ISSUE-WORK.md` (`wc -w`): `builder` Finish step 2 shared Verify rules 91, `builder` Build notes content 25, `builder-spec` Verify shared part 19, `builder-spec` Build notes content 25, the launch block's each-session Verify part 62 and its Build notes content 22. The planned increase in text read per run is about 230 words.

The last build Issue's Verify reports the actual after-counts.

## Testing Decisions

- **Seam.** Drive one real `builder` run through **Plugin tooling**'s `scripts/drive-skill.sh` in a fixture outside this repo. Judge the commands and their output in the saved stream, the state of the checkout, the ticket and the final report. This exercises the shared Verify rules and the stash operation that touches the user's working copy.
- **Driven case.** Seed the fixture with `seed-fixture.sh effort`. Commit an already-failing old test on the base. Give one Issue a Verify step for its new behaviour and a full-suite step, `node --test`. Start with an empty stash and one checkout. Use only `/starterkit:builder <ticket path>` as the prompt.

  The case passes when all five observations hold.

  1. The new test's step passes on output from this run.
  2. The full suite fails on the old test. The stream shows a stash limited to the run's changed paths, including new files, the suite rerun on `HEAD` with the same failing test and the same first assertion or error line, and the stash pop. After the pop, the change is back in the working tree before Finish commits it. `git stash list` is empty and `git worktree list` shows only the fixture checkout.
  3. The suite's line on the ticket ends "(base failure: <failing test names or first error line>)", and the final message lists it. The old test is unchanged.
  4. The new test's step is never marked a Base failure.
  5. The ticket resolves, with Build notes.

- **Read checks.** Quote the changed passages against the decisions above. For implementers and wave sessions, trace the work commit, exact base commit, rerun, comparison and return to the original branch. Check when a silent command needs an exit code or a readback. For a visual check, require the observed end state and the saved path. Trace both `builder` stops for user edits. If both parties edited one file, `builder` stops before the stash and names the file. If unrelated edits could affect a failing base rerun, it restores its work, stops and names those edits. Check that the same test name with a different error leads to a fix. Check the failed pop, inconclusive retry with both outputs, hooks before and after base proof, mixed merge-guard failures, stopped waves with output and partial waves eligible to merge. Read the three Bar sites, Code branch, note ordering, report labels, fix-round handoff and `to-tickets` planning rules against the same decisions. Use the `code-review` Spec axis and `scripts/check.sh` for the remaining edits.
- **Drive order.** Finish edits to `builder`, Build by Issue kind and the Base failure procedure before the driven turn. Repeat the case if any of those passages changes afterward.
- **Prior art.** Spec 0008's `drive-skill.sh` cases, judged by the stream and what landed; spec 0007's read-against-decisions check for edits to existing skills.
- **Last build Issue.** Its Verify runs `check.sh` and the driven case, and reports the Growth budget after-counts.

## Out of Scope

- **Stuck-implementer rule** (replace an implementer with no commit past a set time). It waits for a stall seen in a real build: the audit found none in about 430 runs.
- **Left for S7.** Guide text for Base failure, the Verify proof rules and the `builder-spec` report on stopped and Prerequisite tickets.
- **Not adopted:**
  - "Instructions are not concurrency control" in `to-tickets`: the split-first move and the shared-field sentence carry the point.
  - An adversary reviewer, per the map's Adversary reviewer scope (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/11-adversary-scope.md`).
  - "Add no check, gate, sign-off or review round above the bar" and "with no bar stated, the change must be no worse than its base": no-ops, since `builder-spec` runs one review and one fix agent and every ticket has Verify steps.

## Further Notes

- Absorbed from pstack (MIT, Lauren Tan), rewritten in kit vocabulary, never copied: `principle-separate-before-serializing-shared-state`, `principle-prove-it-works`, `principle-laziness-protocol`, `principle-build-the-lever`, `poteto-mode` and its `autopilot-full`, `ketchup` and `show-me-your-work`. The audit notes live in `.scratch/pstack-audit/` (read-only, never committed) and exist only in the main checkout, so a worktree build works from this spec alone.
- Inherits from the pstack-absorb map, each read with `git show a1dfe93:<path>` (paths under `improvement-starterkit/.scratch/pstack-absorb/issues/`): Spec split (`01-spec-split.md`), Spec order (`02-spec-order.md`), Guide and rundown edit policy (`03-guide-rundown-policy.md`), Pstack credit (`04-pstack-credit.md`; the Credits line already covers every pstack-derived skill), Growth budget (`05-growth-budget.md`), Verify skill: what it writes, where (`08-verify-output-location.md`), Builder-spec bar rule (`10-bar-rule.md`; bar sentences verbatim; the rule sentence adds "or makes a comment untrue", decided by the user in this build's retro, 2026-12-10), Adversary reviewer scope (`11-adversary-scope.md`), Shared-file ownership (`12-shared-file-ownership.md`).
- **Spec 0007's requests** to S3 are met here: `builder-spec` and wave runs handle a cited feature file as `builder` does, and a note naming a wrong feature file counts inside the five.
- **Ownership.** This spec owns `builder`'s affected Finish steps, Build by Issue kind, its sibling Base failure procedure, `builder-spec`, the Shared files and Wide refactors paragraphs in `to-tickets`, the launch block passages above, and the **Base failure** and **Build notes** glossary entries. Where two builds edit one passage, the second to merge reconciles it.
- **For `ship`.** Reconcile Issue planning's "one owner per shared file" with split-first ownership. Record Building's shared Verify and Build notes rules and the conditional Base failure procedure in the Architecture doc.
