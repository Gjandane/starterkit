Status: shipped
Reviewed: 2026-12-18
Amends: [0016 Recurring corrections](0016-recurring-corrections.md)

# Verification scope and diagnostic reuse

## Problem Statement

After a repair, I can pay for an entire suite before learning that the original failure still occurs. When the repair works, I can pay twice for the same checks during diagnosis and final Verify. But a broad pass can hide a narrow failure, and an old result can look current even after a fixture or dependency changes.

I want to spend fewer tokens per accepted change while keeping every required check and enough evidence to judge the result.

## Solution

Replay the failure first. If it recurs, return to diagnosis under the existing repair limits. After a focused pass, use the reach of the change to decide what else to check. For shared or uncertain changes, cover the full affected suite.

Suppose a shared instruction affects broad reviews and a narrow plan review. The narrow review passes during diagnosis on the final revision. If Verify requires three broad reviews, run all three fresh. The narrow review has already served its diagnostic purpose. If Verify also requires the narrow review, run it again in the prescribed order.

If the narrow review exposes a regression, keep the **Issue** open even when all three broad reviews pass. Record the requirement and symptom in **Repair history**. If the responsible requirement is unclear, stop and ask.

Reuse a deterministic diagnostic only when existing evidence proves the same check ran under identical conditions. When evidence is incomplete, rerun it. Every acceptance decision still rests on fresh Verify evidence and semantic review.

## User Stories

1. As a developer repairing a failed Issue, I want the first replay to reproduce the original state, so that I learn quickly whether the fix addressed the failure.
2. As a developer, I want a recurrence to stop expansion into a full round, so that I can diagnose the remaining defect first.
3. As a reviewer, I want every sample retained when results vary, so that a later pass cannot hide an intermittent failure.
4. As a developer, I want an inert formatting change checked against the affected files and repository rules, so that I avoid unrelated diagnostic work.
5. As a skill author, I want wording the model reads treated as behavior, so that a prose edit cannot bypass affected scenarios.
6. As a developer making an isolated change, I want diagnosis focused on the known impact, so that I can check the repair quickly.
7. As a maintainer changing shared behavior, I want broad and narrow cases covered, so that a general success cannot hide a scoped failure.
8. As a maintainer unsure of the impact, I want every potentially affected scenario included, so that uncertainty cannot silently narrow coverage.
9. As a checker author, I want offline scoring changes tested against known failures and good controls, so that I can detect misses and false alarms before spending a live run.
10. As a checker author, I want checks that influence a live interaction treated as behavior, so that rescoring an archive cannot stand in for that interaction.
11. As a developer, I want to reuse a deterministic diagnostic when existing records prove all six comparisons, so that I avoid repeating identical work.
12. As a reviewer, I want any changed or unproved comparison to trigger a rerun, so that a matching file alone cannot conceal a changed runtime.
13. As a developer, I want fresh Verify runs to cover the affected scenarios they exercise, so that I avoid a second identical suite.
14. As a reviewer, I want uncovered scenarios run separately, so that partial overlap never loses a case.
15. As a reviewer, I want ordered, fresh proof of every required repetition after the last relevant edit, so that diagnostic results cannot close an Issue.
16. As a developer resuming a delegated, wave or review repair, I want the same scope and retry rules as a single build, so that changing who runs the check cannot renew an allowance.
17. As a repository owner, I want local replay requirements, hooks and structural checks preserved, so that the project keeps control of its acceptance rules.
18. As a developer, I want a fresh focused pass on the final revision to cover that diagnostic case once, so that I avoid a duplicate run when Verify omits it.
19. As a reviewer, I want a narrow case repeated when its conditions change or a separate rule requires it, so that the evidence covers the right state and every required run.
20. As a reviewer, I want a regression outside the listed Verify steps to keep the Issue open, so that three broad passes cannot hide a broken case.
21. As a developer, I want each regression recorded against its requirement and symptom in Repair history, so that I can resume with the correct repair allowance.
22. As an Issue owner, I want the builder to ask when it cannot identify the violated requirement, so that it cannot charge a fix to the wrong requirement.
23. As a maintainer, I want offline checks first and live model runs held for authorization, so that I control the cost of testing the change.

## Implementation Decisions

### Where the rules apply

**Building** owns the decision in its shared Issue Verify repair procedure. Apply it to a single builder, a delegated implementer, a wave session and a review fix under Verify, including a reopened Issue. **Issue planning** continues to direct wave sessions to that procedure. Keep one rule for all callers.

Preserve [0016's repair rules](0016-recurring-corrections.md#solution). Check the build, location and artifact. Keep Doctor checks, Base failure comparisons and existing stops. Before each live replay, inspect the archived inputs, raw output and saved files. State the discrepancy, what the evidence rules out and what the replay must prove.

After each repair, replay the failing case first in its failing state. Never substitute a previous result for this replay. Retain every sample. If outcomes vary, repeat the case in fresh sessions. On recurrence, return to diagnosis before a full round. Honor the pause, escalation and remaining allowance in **Repair history**. Count the same **Failed fix** once across focused and formal samples. Only complete fresh Verify proof of the affected requirement resets the count.

### Choose the diagnostic scope

| What changed | What to check |
| --- | --- |
| Comments or formatting outside all model and runtime inputs | Check the affected files and applicable repository rules. Treat text reaching the model as behavior. |
| Isolated behavior with known impact | Focus on the failed case and the affected behavior. Keep all required final checks. |
| Shared behavior, shared model-visible wording or uncertain impact | After focused checks pass, cover the full affected suite, including broad and narrow cases. When the boundary is unknown, include every potentially affected scenario. |
| Offline-only checker | After an offline-only scorer change, test it and rescore archived failures and good controls before the first live replay. Replay the original failure first among live cases. If a checker affects the interaction, apply the behavior rules too. |
| Changed or unknown check, input, dependency, fixture, environment or checker version | Rerun each affected check. Expand to full affected coverage for shared or uncertain impact. |

### Reuse during diagnosis

Use existing records only. Add no cache. First establish that the diagnostic is deterministic. Require positive evidence of a match for each of the following.

1. The check itself, including the operation and options.
2. The inputs actually consumed.
3. The dependencies used.
4. The fixtures and their relevant starting state.
5. The execution environment.
6. The checker version.

A mismatch or missing comparison requires a rerun. A structural pass record alone cannot establish another suite's environment. An archived model response may serve as input to a deterministic checker. It cannot replace a new model response.

### Cover the full suite without duplicating Verify

After focused checks pass, account for each affected scenario and its starting state.

1. Keep every required Verify step and repetition. Use fresh ordered Verify runs to cover the affected cases they actually exercise.
2. If Verify omits a case that passed during this repair on the final revision, count that fresh focused run once for diagnosis. Repeat it only if relevant conditions change or another rule requires a replay. To reuse a result from an earlier repair, establish determinism and all six matches.
3. Run each remaining uncovered case separately. Preserve independent replay requirements, including the Rank problems owner's full replay after brainstorm changes.

Keep [0009's acceptance rules](0009-build-discipline.md) intact. Run every Verify step in order on the final revision, record fresh evidence for each step and repeat any step after a later edit to what it tests. Keep required live repetitions and semantic review. Neither a focused result nor a reused diagnostic supplies acceptance evidence. Preserve closure and merge checks.

Starterkit maintainers own shared Builder Verify. Repository maintainers control hook selection and **Plugin tooling**'s structural pass record. Both policies remain in force.

### When an extra case fails

If an affected case outside the listed Verify steps exposes a regression, keep the **Issue** open even if every listed step passes. Preserve the failing evidence. Record the violated requirement and symptom in **Repair history**. If ownership is unclear, stop and ask which requirement applies before editing or assigning an attempt.

Track each requirement and symptom pair separately in the same **Repair history**. The initial failure counts as zero **Failed fixes**. A recurrence after a fix counts once against the matching pair. Passing unrelated steps or a focused replay cannot reset the count.

## Testing Decisions

Use one test point, **Building**'s shared Issue Verify repair procedure. Judge the checks selected, their order and repetitions, the evidence used, the Issue state and the remaining repair allowance. Follow [0016's worked examples](0016-recurring-corrections.md#testing-decisions) and [0009's fixture checks](0009-build-discipline.md#testing-decisions).

Start offline. Trace the same isolated repair, shared change and recurrence through single, delegated, wave and review builds. In each path, check both a passing focused case omitted from Verify and a regression found outside Verify. Record expected actions separately from observed runs. Use the existing Verify gate tests and repository checks. Keep required live verification pending until the user authorizes it.

After authorization, drive one shared repair with partial overlap and one recurrence. Confirm the recorded commands match both expected outcomes. Use **Plugin tooling**'s skill drivers one turn per call and inspect commands, captures and Issue records. Report which paths were observed.

| Case | Expected outcome |
| --- | --- |
| Original failure recurs after repair, with another sample passing | Replay first in the original state. Retain both samples, count one Failed fix, honor any pause and avoid another full round. |
| Unticketed work, development test or closing suite outside Verify | Existing behavior continues without applying Issue repair rules. |
| Inert comment, isolated behavior and shared model instructions | Check affected files and rules for the comment. Focus diagnosis for isolated behavior. Cover broad and narrow cases for shared wording. |
| Impact cannot be bounded | Cover every potentially affected scenario after a focused pass. |
| Offline scorer changes, then a checker that changes the interaction | Run scorer tests and rescore a known failure and good control before live diagnosis. Apply behavior coverage to the interactive change. |
| Deterministic result with all six matches proved | Reuse for diagnosis only. Still replay the repaired failure and run fresh Verify. |
| Change one comparison at a time, then remove proof of each in turn | Rerun in all twelve cases. A file match with an unknown environment still requires a run. |
| Identical prompt or archived model output | Permit offline rescoring. Keep every required fresh model run. |
| Verify requires three broad runs and a narrow case that already passed during diagnosis | Run all four formal checks fresh in order, including the narrow case. Skip a duplicate diagnostic suite. |
| Verify requires three broad runs and the affected narrow case has yet to run | Run all three fresh and run the narrow case separately. |
| The narrow case passed during diagnosis on the final revision. Verify requires only three broad runs. Conditions stay the same. | Observe one narrow run and three fresh broad runs. The narrow pass supplies no Verify evidence and leaves the Failed fix count unchanged. |
| Change the narrow case's fixture after its focused pass | Repeat the narrow case with the new fixture. Repeat any Verify step affected by the change. |
| Keep the fixture unchanged but require a separate full replay | Include the narrow case again in the required replay. |
| All three broad runs pass but an extra narrow review omits a required map for the first time | Keep the Issue open. Record the map requirement, missing map and failing evidence in Repair history. Start this pair at zero failed fixes. |
| The same map is missing in two samples after one repair | Keep both samples. Count one Failed fix for the map requirement and symptom. Leave other counts unchanged. |
| The extra case exposes a regression with unclear ownership | Keep the Issue open. Stop and ask which requirement applies before editing or charging an attempt. |
| Focused or reused result alone, then a complete Verify record, then a relevant edit | The step starts unrun, passes only on fresh proof and needs another run after the edit. |
| Required local full replay, base comparison or approval stop | Preserve the owner's replay, the base decision and the stop. Scope selection grants no extra attempt or live authorization. |

## Out of Scope

- The six-case offline evidence report has a separate build so its coverage and review costs can be assessed independently.
- Model choice, staffing and broader documentation changes await cost data.
- Unticketed work, development tests and closing suites outside Issue Verify retain their existing procedures. No new cache, changes to retry limits, acceptance gates or repository hooks.

## Further Notes

The Rank problems archive at `38e33a0` explains the coverage rule. In f36, three broad reviews passed the clean check while the narrow review omitted its map and offered an unsolicited edit. In f10, a checker passed despite a claim about billing an order that the probe only created. Keep semantic review even when mechanical checks pass.

The audit at `7dca659` counted 397,857 output tokens over 60 archived driver turns. Parent review and unarchived attempts were outside the sample. Savings per accepted change remain unmeasured.

[0016 Recurring corrections](0016-recurring-corrections.md) shipped first. Keeping this amendment separate lets maintainers measure how diagnostic scope and reuse affect cost and defect detection. [0014 Routes to delivery](0014-routes-to-delivery.md) covers reuse after a plan changes. Direct builds and plan revision rules stay unchanged.
