Status: shipped
Amends: [0009 Build discipline](0009-build-discipline.md)

# Recurring corrections

## Problem Statement

When the same Verify step fails after each repair, I keep paying for fixes and replays without knowing what the last attempt ruled out. A handoff can start the cycle again. If final review finds the failure after merge, a rerun can skip the original Issue because it already looks resolved.

In the Rank problems archive, 24 open audits consumed 49% of the output tokens across 60 turns. The archive also shows why a simple failure count would stop useful work. A billing claim with no supporting capture and a narrow review that omitted its map are two separate defects.

I want to spend fewer tokens per accepted change while keeping every required check, every failed sample and a clear record of what passed.

## Solution

When a Verify step on an Issue fails, the builder checks the archived inputs, raw outputs and saved files before another live replay. It tells me what the next run must prove. The same rules apply to a single build, a delegated build and a wave.

After two fixes fail the same requirement in the same way, the builder pauses for a root-cause review. It may try one more fix on its own only if evidence points to a different cause and it can name a focused check that could disprove that cause. Otherwise it asks me. If the extra fix fails the same way, it asks me then. Saying "continue" grants one more fix unless I set another limit.

The Issue carries the repair history and remaining attempts through every handoff. Only fresh Verify evidence covering all required repetitions resets the count. A pause supplies no acceptance evidence.

If review escalates a repair after merge, I see the original Issue open again. Unmerged dependents wait. Merged dependents need fresh proof only when the failure or repair calls their evidence into question. Other review fixes can merge separately once independently verified.

The first build covers recurring corrections alone. Start with offline checks. Leave live verification pending until I authorize it.

## User Stories

1. As a developer running `builder` on an Issue, I want a failed Verify step diagnosed from the saved inputs, outputs and files before another live run, so that I pay for a replay only when it can prove something new.
2. As a developer, I want each diagnosis to state what the next run must prove, so that a replay that proves nothing is visible before it runs.
3. As a developer, I want a missing capture treated as a claim without support, never as evidence of what the missing action would have produced, so that the diagnosis does not invent results.
4. As a developer, I want the build to pause for a root-cause review after two fixes fail the same requirement the same way, so that it stops repeating an idea that does not work.
5. As a developer, I want the first failure left out of the count, so that the pause comes after two real fixes, not one.
6. As a developer, I want a fix and its replay counted once, however many samples I take, so that extra sampling never triggers a pause on its own.
7. As a developer, I want a fix counted as failed when any of its replays shows the same defect, so that an intermittent failure is not hidden by the passing samples.
8. As a developer, I want every sample kept, passing and failing, so that intermittent failures stay visible in the history.
9. As a developer, I want unrelated defects counted separately, so that a billing claim without proof and a skipped map never add up to a false pause.
10. As a developer, I want one more autonomous attempt after the pause only when the review cites evidence for a different cause and names a focused check that could disprove it, so that a retry is a new idea with a way to be wrong.
11. As a developer, I want the build to stop and ask me when that evidence or that check is missing, so that it does not spend on a guess.
12. As a developer, I want the build to stop and ask me when the extra attempt fails the same way, so that a new hypothesis cannot renew the allowance.
13. As a developer, I want "continue" after an escalation to mean exactly one more fix, so that a plain reply does not hand over an open budget.
14. As a developer, I want the build to ask again if the same failure returns after that fix, unless I set a different limit, so that I stay in control of further spending.
15. As a developer, I want to set an explicit limit when I want more attempts, so that a long repair does not need a reply after every fix.
16. As a developer running `builder-spec`, I want a replacement implementer to inherit the Issue's count and attempts left, so that a fresh sub-agent does not start over.
17. As a developer, I want a session restart or a rerun of the same command to grant no new attempt, so that restarting is not a way around the pause.
18. As a developer running a wave, I want a wave session that reaches an escalation to report it as a stop, so that the launching session keeps its branch unmerged and its worktree open.
19. As a developer, I want the repair history on the Issue itself, so that it survives worktree cleanup and handoffs between agents.
20. As a developer, I want each history entry to name the requirement, the symptom, the fix, the result, the evidence links and the attempts left, so that I can see the whole repair at a glance.
21. As a developer, I want the history kept apart from the Verify records, so that a focused pass in the history never reads as acceptance.
22. As a developer, I want the count reset only when fresh Verify evidence satisfies the affected requirement with every required repetition, so that one lucky focused pass does not clear a recurring defect.
23. As a developer, I want the build to stop and ask when it sees earlier attempts but cannot tell the count or whether the defect matches, so that it neither takes an extra attempt nor merges two defects.
24. As a developer, I want a pause to leave the Issue open, so that a paused repair is never mistaken for a verified one.
25. As a developer, I want the pause to override the instruction to keep fixing until a step passes or matches the base, so that the Base failure loop cannot run without limit.
26. As a developer, I want the base comparison itself kept, so that a Base failure is still proven and left unfixed as before.
27. As a developer, I want every existing stop kept (a step that cannot run here, a blocking hook, an inconclusive base rerun), so that the pause adds a stop and removes none.
28. As a developer running `builder` with no Issue, I want no counting, so that described work keeps its full-suite check and nothing more.
29. As a developer writing code test-first, I want red and green runs and the closing full suite left out of the count, so that the retry limit applies only to Verify repairs.
30. As a developer running `builder-spec`, I want an escalated Issue in the end report with the requirement, the failed fixes, what the review found and what it needs from me, so that I can decide without opening the branch.
31. As a developer running `builder-spec`, I want an escalated Issue's unmerged dependents held as "blocked by NN" while independent work continues, so that one stuck repair does not stall the run.
32. As a developer, I want my instruction to continue recorded in the history in my own words, so that the next run knows what I authorized.
33. As a developer, I want final verification on the final revision to stay fresh and complete, so that the pause saves repair cost without lowering the acceptance gate.
34. As a maintainer of the kit, I want the repair rules in one conditional file reached from the shared Verify section, so that all three build paths follow one copy and a build with no Verify repair reads none of it.
35. As a maintainer, I want the always-loaded Verify text to grow by one pointer sentence only, with planned and actual word counts, so that a token-saving change barely touches every build's reading cost.
36. As a maintainer, I want worked examples traced through the new text for the pause, the exclusions, the extra attempt and the escalation, so that the expected decisions are checked before any live run.
37. As a maintainer, I want the report to say that agent compliance is unverified until live runs are authorized, so that a traced example is never presented as observed behaviour.
38. As a maintainer, I want the Verify gate to keep treating the repair history as outside Verify, so that the merge gate cannot pass a step on repair notes.
39. As the user paying for live model runs, I want the live check held in its own open Issue until I authorize it, so that offline work can finish without pretending it was accepted live.
40. As a developer running `builder-spec`, I want a Gate send-back for an incomplete record or a missing read left out of the count, and a proven failure sent through the repair procedure, so that paperwork never triggers a pause and a real failure never escapes one.
41. As a developer restarting `builder` on an Issue, I want identifiable repair entries written by an earlier agent treated as part of the Issue's work, so that a Base failure comparison can still run without me committing it first.
42. As a developer reviewing a merged build, I want the original local Issue reopened on the integration branch after escalation, so that the next run sees the repair and its remaining allowance.
43. As a developer using an external Issue tracker, I want the original Issue kept open through an escalation, so that I can resume from its history without a duplicate Issue.
44. As a developer, I want merged dependents with valid evidence to stay resolved, so that a stop does not force unrelated work to repeat.
45. As a developer, I want a merged dependent reopened when a failure or repair casts doubt on its evidence, so that it receives fresh Verify before acceptance.
46. As a developer, I want independently verified review fixes to merge separately, so that a stopped repair does not hold up unrelated changes.
47. As a developer, I want inseparable fixes kept with the stopped repair, so that a partial merge cannot introduce unverified changes.
48. As a developer resuming a build, I want the Rundown to reflect reopened Issues and blockers, so that I can see what can safely proceed.

## Implementation Decisions

### Building

**Build by Issue kind and Verify.** Add a check for unresolved repairs alongside the Issue's Constraints at the start of Build. Before editing a requirement with an unresolved repair, follow the same procedure as a new Verify repair. Add one pointer sentence to the shared Verify replay instructions. Keep Repairs in a conditional reference beside the Base failure procedure so ordinary builds skip it.

For a new failure, check the build, location and artifact first. Keep required Doctor checks, base comparisons and all existing stops. Replay the failing case first in the state where it failed. When results vary, replay in fresh sessions and keep every sample. Run every Verify step in order on the final revision with fresh evidence. Keep the existing Verify gate before closure and merge.

#### Repairs

Apply these rules only to Verify repairs on an Issue. This includes `builder`, `builder-spec` implementers, the review fix agent when running Verify, and wave sessions. Exclude unticketed work, red and green runs, ordinary development tests and the closing full suite outside Verify.

1. **Diagnose.** Before each live replay, compare the requirement with the archived inputs, raw outputs and saved files. Name the discrepancy and what the replay must prove. A missing capture leaves a claim unsupported. It cannot establish what the missing action would have produced.
2. **Identify the defect.** Match the requirement and symptom, such as a missing clause, the first failing assertion or the wrong value. Track a different requirement or symptom separately. Read the Issue history, including any retained branch or tracker comment. If earlier attempts are evident but their count or match remains unclear, stop and ask before another edit.
3. **Reserve and replay.** Before editing, mark the attempt pending and record the allowance left. On interruption, resume that attempt. If the fix is in place, replay it before editing again. Ask if its state is unclear. A reservation alone never counts as a failed fix.
4. **Count once per fix.** The initial failure counts zero. If any replay shows the same defect, count that fix as failed once, even if other samples pass. Additional samples never add attempts. Preserve all results.
5. **Pause after two failed fixes.** Stop fixing and review the history and saved evidence for the root cause. The pause overrides both the instruction to repair a repeated failure before another full round and the instruction to rerun until a pass or base match. It provides no acceptance evidence.
6. **Allow at most one autonomous retry.** Record evidence for a different cause and a focused check that could disprove it before attempting that fix. If either is missing, or the extra attempt fails the same way, escalate. Another hypothesis cannot renew the allowance.
7. **Escalate and resume.** Stop and give the user the requirement, each failed fix and result, the review findings and the decision needed. Record the user's response in their words before fixing. A plain "continue" grants one more fix. Ask again if the same failure returns unless the user set a different limit. Accept an explicit instruction in the session, a later prompt for the Issue or the user's own entry in its repair history. A restart, handoff, wave relaunch or repeated command grants nothing.
8. **Reset only on fresh proof.** Record the reset and link the fresh Verify evidence satisfying the affected requirement with every required repetition. A focused pass leaves the count unchanged.

**Repair history.** Keep one compact entry per attempt under a distinct **Repair history** heading on the Issue. Record the requirement, symptom, fix, result for every sample, evidence links, count and attempts left. Include pending attempts, causes, focused checks, escalations, user instructions and resets. On a local Issue, place the section after the Verify records and any Build notes, before Comments. On an external tracker use a separate comment. Keep it outside Verify so the gate cannot accept a repair note as proof.

| Caller | Where progress survives | What happens on a stop |
|---|---|---|
| `builder` | Update the working Issue or tracker comment after each attempt. | Ask in chat. Leave work uncommitted and write no Build notes. |
| `builder-spec` implementer | Commit each attempt to the Issue on its branch or update the tracker comment. | Report stopped to the orchestrator. It passes the user's words as a later directive. |
| Wave session | Commit each attempt on its branch or update the tracker comment. | Report the question as a stop. The launcher keeps the branch unmerged and worktree open for the user's reply. |

**Base failure.** Continue to compare against the base and report proven matches unfixed. Apply the pause only in the Verify repair loop. For a single build's stash check, treat only identifiable agent-written repair entries from earlier sessions as this run's edits. Stop before stashing user edits, including a user-written instruction to continue, unattributed entries or other earlier edits. Preserve blocking hooks and the stop for an inconclusive base rerun.

#### Coordinated builds and post-merge review

- **Gate and handoff.** A missing read, unmet Constraint, missing or inherited record, incomplete record or unsupported quote alone costs no attempt. When evidence shows a requirement failing, identify it as a Verify failure in the send-back. Apply Repairs to the next fix. Neither the send-back nor the initial failure increments the count. Give a replacement implementer the history location alongside its original brief, later directives and prior report.
- **Original Issue.** If the review fix agent escalates a Verify repair after merge, the orchestrator reopens the original local Issue on the integration branch. Record its repair history and retained branch there without merging the stopped changes. On an external tracker, keep the original Issue open, preserve the history comment and skip closure for that Issue. Preserve blockers and the remaining allowance. Create no follow-up Issue for this repair. Report it as a stop even when other review findings are only flagged.
- **Dependents.** Keep unmerged dependents open and blocked. Check merged dependents against both the failure and the proposed repair. Keep valid results resolved. Reopen affected dependents locally or withhold external closure when their acceptance evidence is in doubt. Keep them blocked until their blockers resolve, then require fresh Verify records before closure. Reassess if the repair changes what an earlier check covered.
- **Other fixes.** Merge a review fix separately only if it can be isolated from stopped work and passes the existing verification and merge checks on its own. Keep inseparable or unverified changes on the unmerged repair branch with the history. The earlier merge remains in place.
- **Rerun and cleanup.** Resume the retained repair branch for an open, unblocked Issue. Merge the integration tip into it without resetting work, double-counting copied history or granting attempts. Keep ordinary fresh-branch startup and cleanup. Preserve the unmerged branch and evidence through worktree cleanup. Replace old Verify records when re-verifying reopened Issues.
- **End report.** List stopped Issues riskiest first. Give the failing requirement, known failed fixes and any uncertainty, review findings, history and capture links, risk and decision needed. Name blocked Issues and their blockers. Independent work continues.

### Issue planning

The launch block keeps its existing wave stop and merge rules. The orchestrator refreshes the Rundown after the final status changes so reopened Issues and blockers appear on the next run. The existing refresh also makes a previous Retro stale when an Issue reopens.

### Plugin tooling

Keep the Verify gate's behaviour, the existing structural check reuse policy and hook test selection. Extend the gate tests to prove repair history cannot supply missing acceptance evidence. Use the existing word counter and skill driver for the checks below.

### Growth budget

Working copy measured on 2026-12-17 with the Plugin tooling word counter. Keep the post-merge exception in the conditional procedure, with a pointer from the orchestrator. The estimates are targets. Report actual counts and differences in the last offline Issue's Verify.

| Text | Current words | Planned words |
|---|---:|---:|
| Build by Issue kind | 1,024 | about 1,050 |
| Coordinated builder | 2,840 | about 2,920 |
| Implementer rules within the coordinated builder | 698 | about 698 |
| Single builder | 949 | 949 |
| Wave launch block | 1,066 | 1,066 |
| Conditional Repairs | 0 | about 550 |
| Conditional Base failure procedure | 851 | about 900 |

The planned increase is about 26 words per shared Verify read and 80 per coordinated run, excluding conditional procedures. Measure the implementer brief separately because each delegated agent receives it.

## Testing Decisions

Use two test boundaries. Judge observable outcomes such as Issue status, attempts left, saved evidence, merged changes and the question sent to the user. Start offline. For each worked example, trace the instructions in order to the stop or action and record the expected result. These traces predict decisions. Agent compliance remains unverified until authorized live runs demonstrate it.

### Shared Verify

Exercise the shared path from Build by Issue kind through Verify and Repairs. Repeat the pause, escalation, continuation and restart cases for `builder`, a `builder-spec` implementer and a wave session. Check where each records the history and how the user can respond.

| Case | Expected outcome |
|---|---|
| Initial failure, then one failed fix | Count one. No pause. |
| Two fixes fail the same requirement in the same way | Pause for root-cause review. Keep the Issue open. |
| Three failing samples of one fix, then a separate case with two passes and one failure | Each case counts once. Preserve all three samples in each. |
| Unsupported billing claim and missing narrow review map | Both start at zero. One failed fix each leaves two counts of one. No pause. Repeat with two different symptoms on one requirement. |
| Evidence for a different cause and a focused check that could disprove it | Allow one autonomous retry. Remove either condition and expect escalation before editing. |
| Extra retry fails the same way and another hypothesis appears | Escalate. Do not renew the allowance. |
| User says "continue" | Record the words, grant one fix and ask again on recurrence. Repeat with "up to three more" and enforce that limit. |
| Restart, replacement implementer or wave relaunch | Check history before editing. Retain exactly one attempt if one remains. With none after escalation, stop. Updating a retained branch preserves its work and count. |
| Focused pass, then incomplete repetitions, then complete fresh Verify | Only the last result resets the count. A restart sees zero and the evidence link. |
| Uncertain prior count or defect match after checking evidence | Stop and ask before editing. |
| Same failure during a Verify repair in the Base failure loop | Count the failed fix and honor the pause. Keep base comparisons, proven matches, blocking hooks and inconclusive rerun stops. |
| Unticketed work, red and green runs or the closing full suite outside Verify | No repair count, including during a base comparison. |
| Missing capture | Report the unsupported claim and what the next run must demonstrate. Infer no result. |
| Gate returns a missing record or read | No attempt charged. If evidence instead proves a failed requirement, start Repairs and count a fix only on recurrence. |
| Single builder restarts before a base comparison | Identifiable earlier agent repair entries permit the comparison. Test a staged user instruction, unattributed entry and other prior edit separately. Each stops before stashing. |
| Interrupted after editing but before replay | Replay the pending fix once without a second reservation. Count a recurrence once. Ask if the edit's state is uncertain. |

**Verify gate regression.** Give the gate an Issue with a passing focused replay in Repair history and no Verify record. Expect an unrun step. Add complete fresh records. Expect a pass with no repair entry presented as a Verify record.

### Post-merge review

Trace a coordinated build in which A merged, B and C merged after A, and D still waits on A. A review repair for A exhausts its allowance. Compare the Issue tracker, integration branch, retained work, end report and refreshed Rundown before and after a rerun.

| Case | Expected outcome |
|---|---|
| Local tracker | Reopen A on the integration branch with the original identity, history, blockers and zero remaining attempts. The stopped changes stay unmerged. No follow-up Issue appears. |
| External tracker | Leave A open through the closing pass. Its history remains separate from Verify. No duplicate Issue appears. |
| A's failure or repair invalidates B's evidence, while C's proof holds | Reopen B or withhold closure. C stays resolved. B and D remain blocked by A. Repeat with doubt arising only after the repair changes. |
| Two other review fixes, one separable and one coupled to A | Only the separable fix may merge after independent verification. Repeat with its check failing and confirm neither merges. Keep the stopped work and history. |
| Rerun after cleanup | A is visible as stopped, with the original count. An unchanged rerun makes no fix. A user "continue" permits exactly one. After A passes fresh Verify, B needs fresh records and D proceeds once all blockers resolve. |

### Evidence and prior art

- **Offline checks.** Compare the changed instructions with each worked example, including the Base failure exception, handoffs, gate send-backs, review closure and reruns. Check the untouched single builder, launch block and guide against the expected results. Run the Verify gate tests and repository structural checks. Report actual word counts.
- **Live verification.** Keep a separate Issue open until the user authorizes live model runs and the required checks pass. Use the Plugin tooling skill driver one turn at a time with seeded Issue histories. In a single build with two failed fixes, require the stream to show a root-cause review, then escalation or one justified retry followed by escalation on recurrence. In a fresh session with a spent "continue", require a stop without another fix. Report which paths were observed and which remain offline traces.
- **Prior art.** Follow [0009 Build discipline](0009-build-discipline.md) for worked examples and fixture runs, the existing Verify gate tests for record separation and [0006 Rundown orchestration](0006-rundown-orchestration.md) for reopening and refresh.

## Out of Scope

The first build isolates recurring corrections. Preserve these decisions for later builds.

- **Reruns.** Start focused. Run the full affected suite for shared behaviour changes, including model-visible wording, or uncertain impact. After offline-only checker edits, rerun checker tests and rescore archived failures and good controls before live diagnosis.
- **Diagnostic reuse.** Reuse deterministic diagnostics only with matching inputs, dependencies, fixtures, environment and checker versions. Rerun on doubt or mismatch. Keep acceptance evidence fresh, including every required replay and semantic review.
- **Offline evidence report.** Check terminal errors, required map content and claim-to-capture links in one report alongside semantic review. Pilot three archived failures and three matched controls. Reject if any known defect escapes both detection and specific escalation. Require measured review token savings after report costs, false alarms and escalations. Defer adoption while usage is unknown.
- **Model choice, staffing and documentation changes** await cost data.
- **Rank problems, local replay rules and repository hooks** retain their current behaviour and acceptance requirements.

## Further Notes

- **Evidence.** The Rank problems archive at `38e33a0` includes the billing and map examples in `02-f10-pairs.md` and `02-f36-clean.md`. The audit brief at `1750995` records 397,857 output tokens over 60 archived turns. Parent review and unarchived attempts were outside the sample. Savings, the two-fix threshold and its effect on defect detection remain unmeasured.
- **Baseline.** This draft builds on the working copy's replay-first rule, capture and calculation records and integration comparison during [0013 Discovery and handoff](0013-discovery-and-handoff.md). 0013 stopped without shipping. As in [0009](0009-build-discipline.md), the second change to merge reconciles shared passages. [0014 Routes to delivery](0014-routes-to-delivery.md) also covers reruns and pauses. Its draft remains separate.
- **Effort.** Use all three resolved Decision tickets when planning implementation Issues. Only recurring corrections enter this build.
- **Ship step.** Record Repairs in the Building interface beside Base failure. Review the working terms "repair history" and "failed fix" for the glossary.
