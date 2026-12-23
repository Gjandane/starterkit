# Feature groups

Keep the discovery map under `## Picked` at the top of the brainstorm's `ideas.md`. A Feature group holds the picks the user wants to plan together for one user outcome. Keep the pitch fields and status tags on their original bucket lines. Refer to each pick by its title in the map.

```md
## Picked

Active group: Seat a party

### Seat a party
- Picks: [Find a booking](#door), [Check in party members](#door)
- Evidence: [Walkthrough step 3](#walkthrough), Observed
- Example: [Check in party members](#door) (its Check, Start, Action and Expected fields)
- Interview effort: [door](./)
- Dependencies: none
- Open questions: Can part of a party check in first?

### Reconcile attendance
- Picks: [Attendance summary (approach open)](#unsorted)
- Evidence: [Walkthrough step 5](#walkthrough), Predicted
- Example: Walkthrough step 5, heavy case
- Interview effort: [attendance](../attendance/)
- Dependencies: Seat a party decides what counts as an arrival.
- Open questions: Who receives the summary? Which arrivals count?
```

**Select.** Group picks by outcome as the user selects them. Keep each selected pitch as a separate member, even when two serve the same outcome. Ask only when the grouping or which group goes first is unclear; otherwise the group holding the recommended or first-named pick goes first. Record each selected group's entry as above, writing `none` for an empty list:

- **Picks**: each linked to its bucket heading, so the user can follow it to the pick's fields and trial.
- **Evidence**: the Walkthrough step where its people stall, with its label.
- **Example**: a link to the pick whose check holds the shared example (starting state, action, expected result), even when the check was skipped. A pick with no check, a problem taken to interview included, uses the Walkthrough step it came from, ordinary or heavy case.

The first group to enter interview can use the brainstorm folder. Reserve a distinct, unused sibling effort for each other group. Keep these assignments on later visits.

**Resume.** Read the active group's linked `interview-log.md` if it exists. Its decisions and open questions take precedence over the map. Show the unanswered question the interview last asked, with its options if any. Before a group's first round, show its first open question or offer to start it. Name the next unfinished group in map order that can start or continue an interview, or say there is none. A dependency defers only the questions that need its answer.

**Dependent groups.** A group can start its interview while a group it depends on is still deciding. Its interview asks every question it can answer now and holds each question that needs an upstream answer as a waiting question (see [Interview log](../interview/INTERVIEW-LOG.md#shape)). Its spec drafts before the upstream decision settles and finalizes after. Its build Issues block only on the upstream Issues delivering the behaviour they use.

**Switch.** When the user chooses another group, save the outgoing group's progress, set the map's active group to the choice, then follow its effort link. Resume its existing log or start its first interview there. Returning to a group follows the same link.

**Ship.** A group with a `Shipped:` spec link is finished. Skip it on resume, switch and "next group". If the map has only shipped groups and ungrouped `[picked]` bucket lines, use Select on those picks. Give each new group an unused interview effort.

**Older files.** With one pick and no group entries, treat the pick as one group. Use its original wording and questions, and reuse its effort and existing log. Read the pick from the old Picked summary or its bucket's `[picked]` line, counting the same pick once. State the goal you take from the log's Concern or the records the pick links, with its source. When no record says what the user wants from the pick (its payoff only repeats its name), ask one focused question that offers the two readings, wait for the answer and save it before anything else. Save the group in the map on the next write. With several ungrouped picks, establish their outcomes with the user and keep any interviews already underway.

## Trials

A trial lets the user try one pitch on a realistic example before or after choosing it. It is optional and needs no group and no Issue.

The checked pitch's own bucket line (`[raw]` or `[picked]`) is the trial record: one line, its fields in the order the [Ideas file](SKILL.md#ideas-file) template gives, each written `Field: value`. `Trial:` is the only field that says where the trial stands, and it reads `skipped`, `pending` or `run`. The recommendation lives in each pitch's `First build` field. Each step below rewrites that one line in place, so it always reads as one current record.

**Offer.** With the recommendation, or after a pick when none was offered, offer one cheap check in one short block, appended to the checked pitch's own line as `Check`, `Start`, `Action` and `Expected`:

- **Check**: the uncertainty it settles, the one most likely to change the choice.
- **Start**: the starting state, concrete (who, what they hold, what is on screen or in the room).
- **Action**: what the user does. For a fit in a space, it measures each clearance the fit depends on (depth, height, width) and the size that must pass through it.
- **Expected**: what should happen if the pitch works.
- **See it**: always the offer's last line: offer an image or an HTML page of the example (a room's floor plan or side view, a page, a form, a sample output), optional. This line stays in the reply only.

Pick the cheapest form that settles it: a **walkthrough** (you narrate the example step by step with the change in place), a **physical rehearsal** (the user acts it out with tape, boxes or the real objects and reports back) or a **demo** (a throwaway prototype). The user may try it, skip it or pick.

**Run.** On acceptance, set `Trial: pending` on the line and keep one line at the top of `## Picked`, above any active group, until the verdict:

```md
## Picked

Pending trial: [Check in party members](#door): can a host seat a party of six when two arrive late? [demo](./prototype-check-in.html)
```

For a demo, load the `prototype` skill, keep the prototype in this effort folder and save the link that opens it on both lines: a file path, or the command and URL for a UI prototype. Run a walkthrough in the reply. For a rehearsal, give the steps and wait. Then ask what the user could do and what they would change. The user may end the session here: the pending line resumes it.

**Judge.** Compare what the user reports with `Expected`. When the gap comes from a misunderstanding (the user read the example differently, or the demo got a detail wrong), fix it and retry the same case once. Once the user gives a verdict, rewrite the bucket line with `Trial: run` and fill `Prototype`, `Result` (what happened, against Expected), `Verdict` (the user's words), `Corrections` (each change the user asked for, kept apart from what the demo did) and `Uncertain` (what the trial left open), then remove the pending line. Keep every field through each tag change.

**Skip.** When the user skips the check, or picks instead of answering an offer already shown, set `Trial: skipped` and keep `Check`, `Start`, `Action` and `Expected`: the interview starts from them.

**Resume.** Before any group, show each pending trial as its saved `Pending trial:` line, one line with its link and nothing added, and ask what the user found. The user may answer, switch or pick. Use the four [pitch answers](SKILL.md#pitches). Explore, More and switches continue while a trial is pending, and a pick leaves it pending. On Pick, leave the question the trial settled out of the group's open questions. On Pass, keep the verdict on the rejected line and use it as the reason unless the user gives another.
