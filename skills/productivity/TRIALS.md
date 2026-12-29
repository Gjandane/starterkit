# Interactive trials

Use in `brainstorm` and logged interviews for unclear experiences, choices that depend on trying an interaction, and every return to those trials. Respect caller limits including chat-only use. Keep simple wording in chat and ordinary question visuals disposable.

## Prepare

- **Problem unclear** but the user can recognize it by trying it? Show labeled simulations of possible experiences now. Hold affected proposals and diagnosis until the match is confirmed. Continue independent work unless the overall goal is unclear. Use a stable problem reference like `Save-P1` in Focus or Facts found before ideas exist. For a standalone interview assign stable references in Facts found. Offer Neither and a comment box. Correct the simulation from the description and repeat that example until the user confirms the match. Record only their report. The simulation establishes no fact about the app and selects no fix.
- **Choice** once goals and constraints are clear. After applicable [review](brainstorm/SKILL.md#independent-review) and before the first reply with ideas, automatically prepare working HTML whenever trying the interaction could change the choice. Do this on later rounds and revisions too. Participation is optional. Show every eligible idea in chat with the full comparison, even if the trial cannot run. Keep the exact idea number and name together in every visual and lettered choice.
- **Permission** stays on this trial alone. Record the exact exception, scope and expiry conditions. Recheck before each use. Postponement preserves it across sessions. “Move Save higher and let me retry” continues the same trial within permission. Ask before expanding scope. Expire it immediately on a final verdict needing no revision, explicit exit (“Stop testing this”), skip, passing on the idea or withdrawal. Record the ending. Later use requires fresh permission. Leave the app and project rules as found.

For each new version, load the `prototype` skill. Use its [interactive branch](../engineering/prototype/SKILL.md#interactive-trial). Share the running link with steps to try or answer in chat. Save before sending.

## Find the record

Resolve a supplied `Ref:` before selecting a group, even from an old prompt. Match number and name in the named map, or follow the named log's Concern back to its map. For a renamed idea verify the old label in its trial history. A standalone trial stays with its reference in Focus or Facts found.

1. For an interviewed group or one underway, follow the pick's `Interview log:` link and its group's `Interview effort:`. Verify one unshipped group owns the pick by topic and title, both paths lead to the same log, and its Concern links back to this map and names this group and pick. Check older records by membership, effort and Concern when explicit links or numbers are absent. A missing expected log, conflicting references or multiple owners pause only this handoff. Explain the mismatch and continue independent work.
2. Before interview, stay with the idea in the map. At first entry or a late pick, add `Interview log: [group](./interview-log.md)` on the idea's `Ref:` line using the actual path. Link Concern back to the map with group, number and title. Carry over trial history and applied IDs, rebasing links. Verify both ways after saving. Retarget the relaunch command's `--record` to the log. For pages still pointing at the map, recover saved JSON against the verified log.
3. Use the verified log's latest version, original feedback JSON and pending round even when the prompt named an older version or the map. Reconcile below first. Show the exact comment and next step. From brainstorm give the owning log's interview prompt and stop discovery for that pick. In Interview resume its [saved round](interview/INTERVIEW-LOG.md#resuming).

## Recover feedback

Before questions, handoff or resuming, check every relevant version's `feedback/` beside the HTML, including old pages, the map and the owning log. Read originals in creation order. Clarify uncertain order between conflicting choices. Treat comments as feedback only.

- **Retry or pasted JSON.** Use the original version's saved command with the current plugin, original labels and verified active record. For chat append `--recover "<copy.json>"` with the pasted JSON preserved verbatim in a temporary file. Never interpolate feedback into a command. If JSON exists without its record entry, recover from that original. Compare ID, action, version, idea references or simulations, choice and exact comment including whitespace. Keep originals intact. For an ID conflict pause that answer. For a broken receipt link, verify the original and repair just the link before retrying. A deliberate edit or fresh submission gets a new UUID even for identical content. In chat assign it once before saving and reuse it on retry.
- **Received** means the JSON and its link were saved. Before ordering a batch, exclude all IDs already applied in either record or reflected in earlier history. Check `Feedback applied:` and the recovery command's “Already applied” notice. Restore only missing links or fields for those IDs. Keep the first occurrence of each remaining ID. For example, with B applied yesterday, a paste of A then yesterday's B applies only A. Keep B before A in history and A picked. Only a fresh B on that version restores B.
- **Apply** each new ID once under [On every turn](#on-every-turn). In the same write as its effects change that record's `- Feedback received:` to `- Feedback applied:`, keeping the ID, action and link. Keep these lines in Focus or Facts found across rewrites. Reconcile each affected record separately, preserving later answers. Reread JSON and each updated record before claiming success. On failure say “Not saved”, keep the answer and ID available for Retry or Copy answer, and finish only missing work before asking again.

## On every turn

Match the saved version and letter to the original reference and title. Check against today's mapping before acting. Clarify ambiguous choices.

1. Check late feedback against the latest version first. If addressed, explain the change and ask for a retry there. Otherwise carry forward the concern. An older choice or verdict cannot decide the current version.
2. **Save feedback** alone makes no selection, even with a letter or a suggested change. **Pick B and save feedback** is an explicit pick. In `brainstorm` apply [Pick](brainstorm/SKILL.md#answers) immediately, including review offers. Keep the usual group handoff. A standalone interview records choices only in its log. A pick supplies no verdict. For a tentative switch retain the pick and ask why. On an explicit switch between alternatives on this version, immediately replace the old pick in applicable records (picks, queue, group and log). Keep its history and specific refinements with it. For example, “Maybe A is better” retains B. Switching to permanent label A excludes message B’s five-second duration from A’s decisions and spec. [Reopen only dependencies](LINKED-ANSWERS.md). Preserve unrelated picks.
3. **Comment on a pick** including one just made? Keep the pick. In the very next reply follow up before moving on. Clarify what they missed. Agree refinements before spec. Save each agreed change separately with its scope and source. On every change to the solution, make a fresh version, retain earlier feedback and offer the same case again.
4. Ask what they saw and would change without suggesting a verdict. Only their verdict on the latest version can clear that revision. Hold the revised solution and dependent decisions meanwhile. Continue independent work. Silence and postponement leave the verdict open. Withdrawing permission alone ends only the exception. Stop using the exception immediately and keep the verdict open for testing within the rules. On skip, exit or pass without a verdict close the affected trial unverified. Record `Trial: skipped` with the actual reason, remove its pending line and close only its verdict question. Ask separately how to proceed before relying on an unverified change.

## Save every iteration

Update each affected idea in `ideas.md` or, during interview, its active `interview-log.md` automatically. Keep stable ref, version, prototype file link and relaunch command, feedback links (none yet if empty), confirmations, open points, permission and exact next step together. Keep actual Result, user's Verdict, agreed Corrections and remaining Uncertain items separate. Preserve prior versions.

For ideas in `brainstorm` or a group follow [Trials](brainstorm/FEATURE-GROUPS.md#trials) for pending lines and states. In a group interview follow [Group log](interview/INTERVIEW-LOG.md#group-log), including updates to the linked idea. For a standalone interview keep these fields in Facts found and decisions in Settled decisions.

After **each** save give one paste-ready prompt in chat, even when continuing here. Substitute the active skill, record path and stable reference. The user decides when to switch.

- `/starterkit:brainstorm .scratch/save/ideas.md "Ref: 2 Message"`
- `/starterkit:interview-with-docs .scratch/save/interview-log.md "Ref: 2 Message"`

Use `$starterkit:` in Codex. For a simulation use its problem reference.
