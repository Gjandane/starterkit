# Repairs

Only Issue Verify repairs count, including review fixes under Verify. Skip unticketed work, red and green runs, development tests and closing suites outside Verify, even during base comparisons.

## Diagnose

Check the build, location and artifact first. Keep all required Doctor checks, Base failure comparisons and stops. Leave proven base matches unfixed and report them.

Before **each live replay**, compare the requirement with archived inputs, raw outputs and saved files. State the discrepancy, what the evidence rules out and what this run must prove. A missing capture leaves the claim unsupported. Infer no result.

Match both requirement and symptom (first failing assertion, missing clause or wrong value) across the Issue, retained branch and tracker comments. Count each distinct pair separately, counting copied entries once. If prior count, match or pending state is unclear, stop and ask before editing.

## Repair history

Keep one compact entry per attempt under `## Repair history` after Verify and any Build notes, before Comments, or in a separate tracker comment. Record requirement, symptom, proposed fix, pending or applied state, every sample result, evidence links, failed fix count and attempts left. Update the entry at each transition, including cause, focused check, escalation, user instructions and reset when applicable.

- Single build. Update the working Issue or tracker comment. On a stop ask in chat, commit nothing and write no Build notes.
- Delegated or wave build. Commit each reservation and outcome on the working branch or update the tracker comment. Report the escalation question as a stop to the orchestrator or wave launcher. On wave relaunch, resume in the retained worktree with its branch history and any tracker directives.

## Decide before editing

1. **Resume** a pending attempt even with zero left. If applied, replay before editing again. Otherwise finish that same fix. Skip reservation and go to replay. With no pending attempt or allowance, resume the pause or escalation below.
2. **Reserve** one of two initial fixes or an authorized extension before editing. Mark it pending and deduct it from attempts left. The initial failure and reservation count zero failed fixes.
3. **Replay** the failing case first in its failing state. Use fresh sessions for varying results. Count the fix once on any recurrence across focused or formal samples, even among passes. More samples add nothing. Close the pending entry after replay. On success proceed to formal Verify. On recurrence use any remaining allowance, otherwise pause or escalate.
4. **Pause** at two failed fixes for root-cause review. Keep the Issue open. This overrides both repairing before another full round and rerunning until pass or base match. Review saved evidence and history. Before reserving the sole autonomous retry, record evidence for a different cause and a focused check that could disprove it. Escalate if either is missing or that retry fails the same way.
5. **Escalate**: write the review findings and the escalation into Repair history, then stop with the requirement, fixes, results, findings and decision needed. Before resuming, record the user's exact words from this session, a later prompt for this Issue or their history entry. “Continue” grants one fix. Honor explicit limits instead. Ask again on recurrence once spent. No new hypothesis, restart, repeated command, handoff or wave relaunch renews any allowance.

## Reset

Only complete fresh Verify proof of the affected requirement, including all repetitions, resets its count and allowance. Link that proof in history. Neither a focused pass nor a pause supplies acceptance evidence. Run every Verify step in order on the final revision and keep all closure and merge gates.

## Review repairs

1. Follow the delegated repair procedure above on the original Issue. On escalation report **stopped**, including when other findings are flags, and take the steps below. Commit stopped work and its evidence on the retained review branch before worktree cleanup. Keep the earlier merge.
2. The orchestrator reopens the same local Issue on the integration branch. Commit only the tracker update there. Preserve its blockers, uncheck affected criteria and copy the repair history with its remaining allowance, branch and durable evidence links. On an external tracker keep the original Issue open with those details in its history comment. Exclude held Issues from closure, including draft PR closing references.
3. Hold unmerged dependents. For each merged dependent, compare its Verify evidence with both the failure and the proposed repair. Keep valid proof resolved (eligible for normal external closure). If proof is in doubt, reopen the original local Issue on integration, or keep the external Issue open, reopening it if already closed. Record its blockers and the evidence in doubt. Follow dependencies transitively. Repeat this assessment whenever the proposed repair changes, including on rerun.
4. Isolate any separable fix on a clean branch from integration. Run its affected Issues' full Verify there and apply the orchestrator's Gate and Merge checks independently. Only a passing fix lands. Keep coupled or unverified changes and their evidence on the stopped branch, including the evidence of a failed isolation check. Preserve the branch and every cited artifact when removing its worktree.
5. On rerun use Implementer Start on the recorded branch. When bringing in the integration tip, reconcile the Issue's open status, blockers and history. Count copied entries once and honor the recorded allowance. Keep unrelated stopped work out of the eventual merge. On either tracker the fresh verified merge clears that blocker for scheduling. Once all blockers resolve, replace a reopened Issue's old records with fresh Verify on the final revision before closure.
