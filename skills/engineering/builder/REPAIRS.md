# Repairs

Only Issue Verify repairs count, including review fixes under Verify. Skip unticketed work, red and green runs, development tests and closing suites outside Verify, even during base comparisons.

## Diagnose

Check the build, location and artifact first. Keep all required Doctor checks, [Base failure comparisons](BASE-FAILURE.md) and stops, including approval for live runs where required. Leave proven base matches unfixed and report them.

Before **each live replay**, compare the requirement with archived inputs, raw outputs and saved files. State the discrepancy, what the evidence rules out and what this run must prove. A missing capture leaves the claim unsupported. Infer no result.

When a model judged the failure, compare its prompt with the violated requirement before you open Repair history. A prompt that asks for more, less or something else gives no verdict on the requirement. Rewrite it to quote the requirement word for word, and judge the same saved evidence three times in fresh sessions. Keep the first verdict and all three in the evidence. All three clear: go on with Verify, open no Repair history and add this note beneath the step: `Void verdict: <first log>, its prompt asked <the difference>. Exact prompt, 3 of 3 clear: <log>.` Any one fails: open the repair. For example, a rule held back a question only when another answer would add or remove a choice, move the recommendation or drop the question, and the judge was asked whether an answer "would change which choices make sense". Its one verdict cost 24 live turns before the exact prompt cleared the same evidence three times.

When a run broke an instruction (a skill, a prompt, an `AGENTS.md`), read its log and list the files it had opened, in order, up to the wrong decision. Name the last one that bears on that decision, and put the fix there: a run that has already decided never reaches a better sentence in a later file. Example: three rewrites of a skill's closing step failed, because each failing run had settled the matter while reading the procedure for failed tests.

Save the failing evidence and record the violated requirement and symptom (first failing assertion, missing clause or wrong value) in Repair history. Match both across the Issue, retained branch and tracker comments. If the requirement, prior count, match or pending state is unclear, record what is known and stop to ask before editing or charging an attempt. Start each new pair at zero failed fixes with two fixes available. Carry each pair's count and allowance across handoffs, counting copied entries once.

## Repair history

Under each pair, keep the initial failure and one compact entry per attempt. Place `## Repair history` after Verify and any Build notes, before Comments, or use a separate tracker comment. Record the proposed fix, pending or applied state, every sample result, evidence links, failed fix count and attempts left. Update the entry at each transition, including cause, focused check, escalation, user instructions and reset when applicable.

- Single build. Update the working Issue or tracker comment. On a stop ask in chat, commit nothing and write no Build notes.
- Delegated or wave build. Commit the initial failure, each reservation and each outcome on the working branch or update the tracker comment. Report any question as a stop to the orchestrator or wave launcher. On wave relaunch, resume in the retained worktree with its branch history and any tracker directives.

## Decide before editing

1. **Resume** a pending attempt even with zero left. Apply the fix if needed and go straight to replay without another reservation. If all focused samples passed without recurrence, resume [Coverage](#coverage) and any outstanding Verify steps. With no pending work or allowance, resume the pause or escalation below.
2. **Reserve** one available fix before editing. Mark it pending and deduct it from attempts left. A reservation alone adds no failed fix.

   Before each edit, including a resumed fix, clear the evidence and verdicts for each Verify step it affects. Keep the clauses in place and link the old results in history. On an append-only tracker, start a replacement Verify comment with those clauses empty. Changing replay order invalidates every caller trace through that order, even if the prediction stays the same.
3. **Replay** the original failure as the first focused diagnostic after each repair. For an offline-only scorer change, test it and rescore archived failures and good controls before the first live replay. Keep the original failure first among live cases. Restore the failing state and run the case afresh. If outcomes vary, repeat in fresh sessions. Retain every sample in history, separate from Verify records. End the pending state after replay. If all focused samples pass, proceed to [Coverage](#coverage). If any diagnostic or formal sample shows the same defect, update that fix's entry and count it once for that pair across all samples, even among passes. Return to Diagnose before another edit or full round, honoring the remaining allowance, pause and escalation below.
4. **Pause** at two failed fixes for root-cause review. Keep the Issue open. This overrides both repairing before another full round and rerunning until pass or base match. Review saved evidence and history. Before reserving the sole autonomous retry, record evidence for a different cause and a focused check that could disprove it. Escalate if either is missing or that retry fails the same way.
5. **Escalate**: write the review findings and the escalation into Repair history, then stop with the requirement, fixes, results, findings and decision needed. Before resuming, record the user's exact words from this session, a later prompt for this Issue or their history entry. “Continue” grants one fix. Honor explicit limits instead. Ask again on recurrence once spent. No new hypothesis, restart, repeated command, handoff or wave relaunch renews any allowance.

## Coverage

Choose diagnostics by what the repair affects. Treat model-visible wording and checkers that change the interaction as behavior.

- For comments or formatting outside all model and runtime inputs, check the affected files and applicable repository rules.
- For isolated behavior, cover the failure and its known impact.
- For shared behavior, include broad and narrow cases in the coverage plan below.
- For uncertain impact, include every potentially affected scenario.

List each affected scenario and required starting state before running more checks. Stop diagnostic runs once all are covered. For example, if the narrow replay passes on the final revision and Verify covers the rest in three broad runs, the entire sequence is **narrow once, then broad three times**. Skip both the extra broad diagnostic and a second narrow run unless conditions change or another rule requires it.

1. For a case Verify omits, mark it covered for diagnosis by a fresh focused pass during this repair on the final revision under unchanged conditions.
2. Run every Verify step and repetition afresh in order on the final revision, including any required focused case. Credit only the cases and states those runs actually exercise.
3. For remaining cases, reuse an earlier repair's diagnostic pass only if existing records prove the check is deterministic and all six conditions match: operation and options, inputs actually consumed, dependencies used, fixture starting state, execution environment and checker version. A structural pass alone cannot prove another suite's environment. Archived responses can feed deterministic scorers. Run the model afresh whenever a response is required, even for identical prompts.
4. Run each uncovered case separately. If any condition changed or lacks proof, rerun the affected checks and reassess scope. Complete each cleared clause from a fresh run or trace on the final revision.

Honor independent replay requirements even for covered cases. Keep repository hooks and structural pass records intact. Check each claim against the actual evidence even when the checker passes. For any new regression, including one in an extra case, keep the Issue open under [Verify](ISSUE-WORK.md#verify) and return to Diagnose for that requirement and symptom.

## Reset

Only complete fresh Verify proof of the affected requirement, including all repetitions, resets its count and allowance. Link that proof in history. Diagnostics supply no acceptance evidence. A diagnostic pass, an unrelated pass or a pause leaves the count unchanged. Keep all closure and merge gates.

## Review repairs

1. Follow the delegated repair procedure above on the original Issue. On any repair stop, including unclear ownership or escalation, report **stopped** even when other findings are flags and take the steps below. Commit stopped work and its evidence on the retained review branch before worktree cleanup. Keep the earlier merge.
2. The orchestrator reopens the same local Issue on the integration branch. Commit only the tracker update there. Preserve its blockers, uncheck affected criteria and copy the repair history with its remaining allowance, branch and durable evidence links. On an external tracker keep the original Issue open with those details in its history comment. Exclude held Issues from closure, including draft PR closing references.
3. Hold unmerged dependents. For each merged dependent, compare its Verify evidence with both the failure and the proposed repair. Keep valid proof resolved (eligible for normal external closure). If proof is in doubt, reopen the original local Issue on integration, or keep the external Issue open, reopening it if already closed. Record its blockers and the evidence in doubt. Follow dependencies transitively. Repeat this assessment whenever the proposed repair changes, including on rerun.
4. Isolate any separable fix on a clean branch from integration. Run its affected Issues' full Verify there and apply the orchestrator's Gate and Merge checks independently. Only a passing fix lands. Keep coupled or unverified changes and their evidence on the stopped branch, including the evidence of a failed isolation check. Preserve the branch and every cited artifact when removing its worktree.
5. On rerun use Implementer Start on the recorded branch. When bringing in the integration tip, reconcile the Issue's open status, blockers and history. Count copied entries once and honor the recorded allowance. Keep unrelated stopped work out of the eventual merge. On either tracker the fresh verified merge clears that blocker for scheduling. Once all blockers resolve, replace a reopened Issue's old records with fresh Verify on the final revision before closure.
