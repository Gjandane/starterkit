# Feature groups

In `ideas.md`, link picks by title to their topic. Leave fields and tags there.

```md
## Picked

Active group: Seat a party

### Seat a party
- Picks: [Check in party members](#door), [Late guests wait (approach open)](#door)
- Interview scope: Ask about these picks only. Keep unpicked ideas out of questions and options.
- Evidence: [Walkthrough step 3](#walkthrough), Observed
- Example: [Check in party members](#door) (its Start, Action and Expected fields)
- Interview effort: [door](./)
- Dependencies: Take bookings decides who counts as a member.
- Open questions: Who seats late guests?
```

**Select.** Save agreed groups as shown, including `Interview scope:` (`none` for empty lists). Always link labelled stall and shared example, even after skips. Substitute the Walkthrough step for missing examples. Keep assigned folders. Only the first interview may use this folder. Others need unused sibling efforts.

Under `Open questions:` save the agreed route ("Amend 0005, as agreed?") and outstanding questions. One `Small picks` entry proposes defaults per small pick. Bigger picks get separate questions and full rounds.

**Resume.** [Trial references](../TRIALS.md#find-the-record) select their owner first. Otherwise follow the active group's linked `interview-log.md` for decisions and questions. Show its last unanswered round with options. Without a log, show the first open question or offer to start. Name the next available unfinished group in map order or say none.

**Dependent groups.** Interview now, holding only questions needing another group's decision as [waiting questions](../interview/INTERVIEW-LOG.md#shape). Its spec can be drafted meanwhile.

**Switch.** Save progress, activate the chosen group and follow its effort link to start or resume.

**Ship.** Skip groups with a `Shipped:` spec link on resume, switch and "next group". Send ungrouped picks through [Final advice](#final-advice).

**Older files** have picks lacking `Goal:`. Count a pick once across the Picked summary and `[picked]` line. For one pick without groups, save one group on next write, retaining wording, questions, effort and log. State the goal citing the log's Concern or linked records. If unclear, offer both readings in one question and save the answer first. For several ungrouped picks confirm outcomes with the user, preserving interviews underway.

## Final advice

Compare every saved idea, including unpicked ones. Respect passes and parks. Explain why each route fits.

- Across topics propose one Feature group and logged interview per picked goal, first-named pick first by default. For immediate interview on one pick, propose only that, preserving everything else.
- Check existing specs. Even for "spec it now", interview before amending the covering spec or creating one if absent.
- Recommend research for unknown facts. Only dependent choices wait. Interview on unsettled preferences.

Without picks, end after advice. Otherwise ask for agreement or changes to groups and routes. On agreement follow Select for new groups, [merge only late picks](PRE-SPEC-PASS.md#a-pick) into existing interviews for their goals, then [hand off](#handoff).

## Check

[Save and run the checker](SKILL.md#the-round). Verify each effort link against the log's Concern if present. Read back each group's picks and trial verdicts against the user's words. For a missing pick, wrong link, lost pending verdict or choice never made, explain why and pause only that group's log changes and handoff until corrected. Ungrouped picks are reminders unless agreed for that group.

## Handoff

1. [Check](#check) every group and [verify trial ownership](../TRIALS.md#find-the-record). Explain waits, including [picks pending revision](../LINKED-ANSWERS.md). If none can start, stop.
2. Recap the first ready group in four lines. **Problem** (who struggles, when), **Outcome** (consequence undone), **Approach** (picks or "open"), **Trial** (result and verdict, pending line, skipped or none). Pending trials stay for interview.
3. Print `/starterkit:interview-with-docs <ideas file path> "<group name>"` for **every agreed group ready now**, recommended first. Use only this harness's syntax (Codex `$starterkit:interview-with-docs`), ready to paste.

## Trials

[Interactive trials](../TRIALS.md) run automatically when trying an interaction could change the choice. Keep participation optional. No group or Issue needed.

**Other trials.** Before or after picking, offer one cheap walkthrough (narrate in chat), physical rehearsal (give steps and wait) or demo. On acceptance of a demo, load the `prototype` skill. Keep it in the effort folder. Declining or picking instead of accepting skips this optional offer.

**Record.** On the idea's line save Check (deciding uncertainty), Start (person, items and view), Action (steps), Expected (intended outcome). For physical fit measure every required clearance and what must pass through. Save `Prototype:` link and command when applicable. On preparing interactive HTML or accepting another trial set `Trial: pending`. Add one matching line per pending idea atop `## Picked`:

```md
Pending trial: [Check in party members](#door): can a host seat a party of six when two arrive late? [demo](./prototype-check-in.html)
```

**Judge.** Ask what worked and what they'd change. Compare with Expected. Correct misunderstandings and retry that case. Save immediately. Across tag changes keep Result (actual), Verdict (user's words), Corrections (agreed changes alongside original) and Uncertain (open points) separate. Only a verdict sets `Trial: run`. A skip sets `Trial: skipped`. Remove the corresponding pending line for either. Retain fields for interview.

**Come back.** Before groups repeat each pending line verbatim and ask for findings when due. Switching groups, picking or exploring leaves it pending. Omit settled questions. Preserve verdicts on rejected lines as default reasons.
