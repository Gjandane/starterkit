# Feature groups

Keep the discovery map under `## Picked` in `ideas.md`. Link each pick by title to its topic. Its fields and tag stay there.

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
- Open questions: Can part of a party check in first? Who seats late guests?
```

**Select.** Save each agreed group as above, including the `Interview scope:` line (`none` for empty lists). Link the labelled stall and shared example even after a skipped trial. Substitute the Walkthrough step for a missing example. The first interview may use this folder. Give each other group an unused sibling effort. Keep existing assignments.

Under `Open questions:` save the agreed route ("Amend 0005, as agreed?") and outstanding questions. Combine all small picks into one `Small picks` entry with a proposed default per pick. Bigger picks get separate questions and full rounds.

**Resume.** Read the active group's linked `interview-log.md`. It governs decisions and questions. Show its last unanswered round with options. Without a log, show the first open question or offer to start. Name the next available unfinished group in map order, or say none.

**Dependent groups.** Interview now, holding only questions needing another group's decision as [waiting questions](../interview/INTERVIEW-LOG.md#shape). Its spec can be drafted meanwhile.

**Switch.** Save progress, activate the chosen group and follow its effort link to start or resume.

**Ship.** A group with a `Shipped:` spec link is finished. Skip it on resume, switch and "next group". Ungrouped picks beside it go through [Final advice](#final-advice).

**Older files** have picks without a `Goal:`. One pick and no group entries there make one group, saved on the next write. Keep its wording, questions, effort and log. Read the pick from the old Picked summary or its `[picked]` line, counting it once. State the goal you take from the log's Concern or the records the pick links, with its source. When none says it (the payoff only repeats the pick's name), ask one question that offers the two readings and save the answer before anything else. With several ungrouped picks, establish their outcomes with the user and keep any interviews already underway.

## Final advice

Compare every saved idea, including unpicked ones. Respect passes and parks. A recommendation never picks an idea. Explain why each route fits.

- Group the user's picks across topics by goal. Propose one Feature group and one logged interview per goal, first-named pick's group first by default. For an interview on one pick now, propose that alone and leave everything else saved.
- Check existing specs. After interview, amend the spec covering that goal or write a new one if none does. Even "spec it now" starts with the logged interview.
- Recommend research for unknown facts. Only choices needing the answer wait. Take unsettled preferences to interview as questions.

Without picks, end after advice. Otherwise ask the user to confirm or change groups and routes. Wait for agreement. Follow Select for new groups. For late picks serving an interviewed goal, [merge only those picks](PRE-SPEC-PASS.md#a-pick) into its log. Then proceed to [Handoff](#handoff).

## Check

[Save and run the checker](SKILL.md#the-round). Verify each effort link against the log's Concern if present. Read back each group's picks and trial verdicts against the user's words. For a missing pick, wrong link, lost pending verdict or choice never made, explain why and pause only that group's log changes and handoff until corrected. Ungrouped picks are reminders unless agreed for that group.

## Handoff

1. [Check](#check) every group. Explain each wait. For decisions too big for one interview, name `wayfinder` without a command. If none can start, stop.
2. Recap the first ready group in four lines. **Problem** (who struggles, when), **Outcome** (consequence undone), **Approach** (picks or "open"), **Trial** (result and verdict, pending line, skipped or none). Pending trials stay for interview.
3. Print `/starterkit:interview-with-docs <ideas file path> "<group name>"` for **every agreed group ready now**, recommended first. Use only this harness's syntax (Codex `$starterkit:interview-with-docs`), ready to paste.

## Trials

One optional trial per idea, before or after picking, without needing a group or Issue. Update the idea's line in place.

**Offer.** Save one cheap trial on the idea's line, in place of its earlier example, and show it in one short block:

- **Check**: the uncertainty it settles, the one most likely to change the choice.
- **Start**: the concrete starting state (who, what they hold, what is on screen or in the room).
- **Action**: what the user does. For a fit in a space, they measure each clearance it depends on and the size that must pass through it.
- **Expected**: what should happen if the idea works.
- **See it**, in the reply only: an optional image or HTML page of the example.

Pick the cheapest form that settles it: a **walkthrough** (you narrate the example with the change in place), a **physical rehearsal** (the user acts it out and reports back) or a **demo** (a throwaway prototype).

**Run.** On acceptance, set `Trial: pending` and keep one line at the top of `## Picked`, above any active group, until the verdict:

```md
Pending trial: [Check in party members](#door): can a host seat a party of six when two arrive late? [demo](./prototype-check-in.html)
```

For a demo, load the `prototype` skill, keep the prototype in this effort folder and save what opens it on both lines (`Prototype:` on the idea's): a file path, or the command and URL. Run a walkthrough in the reply. For a rehearsal, give the steps and wait. Then ask what the user could do and would change.

**Judge.** Compare the user's report with `Expected`. When the gap comes from a misunderstanding (they read the example differently, or the demo got a detail wrong), fix it and retry the same case once. Keep each field apart, through every tag change: `Result` (what happened), `Verdict` (the user's words), `Corrections` (each change they asked for; the idea stays as tried) and `Uncertain` (what is still open). A report without a verdict is saved and stays pending. On the verdict, set `Trial: run` and remove the pending line.

**Skip.** If they decline the offer or pick instead of accepting, set `Trial: skipped`. Keep the offer's fields for interview.

**Come back.** Before any group, show each saved `Pending trial:` line as it is and ask what the user found. They may answer, switch, pick or explore meanwhile, and a pick leaves it pending. Leave a question the trial settled out of the group's open questions. On a pass, keep the verdict on the rejected line and use it as the reason unless the user gives another.
