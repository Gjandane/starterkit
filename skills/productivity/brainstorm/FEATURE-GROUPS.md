# Feature groups

Keep the discovery map under `## Picked` at the top of the brainstorm's `ideas.md`. A Feature group holds the picks the user wants to plan together for one user outcome. Keep the pitch fields and status tags on their original bucket lines. Refer to each pick by its title in the map.

```md
## Picked

Active group: Seat a party

### Seat a party
- Picks: Find a booking, Check in party members
- Interview effort: [door](./)
- Dependencies: none
- Open questions: Can part of a party check in first?

### Reconcile attendance
- Picks: Attendance summary
- Interview effort: [attendance](../attendance/)
- Dependencies: Seat a party decides what counts as an arrival.
- Open questions: Who receives the summary? Which arrivals count?
```

**Select.** Group picks by outcome as the user selects them. Keep each selected pitch as a separate member, even when two serve the same outcome. Ask only when the grouping or which group goes first is unclear. Record each selected group's picks, effort link, dependencies and open questions, writing `none` for an empty list. The first group to enter interview can use the brainstorm folder. Reserve a distinct, unused sibling effort for each other group. Keep these assignments on later visits.

**Resume.** Read the active group's linked `interview-log.md` if it exists. Its decisions and open questions take precedence over the map. Show the unanswered question the interview last asked, with its options if any. Before a group's first round, show its first open question or offer to start it. Name the next unfinished group in map order that can start or continue an interview, or say there is none. A dependency defers only the questions that need its answer.

**Dependent groups.** A group can start its interview while a group it depends on is still deciding. Its interview asks every question it can answer now and holds each question that needs an upstream answer as a waiting question (see [Interview log](../interview/INTERVIEW-LOG.md#shape)). Its spec drafts before the upstream decision settles and finalizes after. Its build Issues block only on the upstream Issues delivering the behaviour they use.

**Switch.** When the user chooses another group, save the outgoing group's progress, set the map's active group to the choice, then follow its effort link. Resume its existing log or start its first interview there. Returning to a group follows the same link.

**Ship.** When `ship` closes a group's effort, the group's entry keeps its picks and replaces its effort and open-question links with `- Shipped: [<NNNN Title>](<spec path>)`. A shipped group is finished: resume, switch and "next group" skip it. The map stays while any other group is unshipped, so it may sit alone in the folder the first group used.

**Older files.** With one pick and no group entries, treat the pick as one group. Use its original wording and questions, and reuse its effort and existing log. Read the pick from the old Picked summary or its bucket's `[picked]` line, counting the same pick once. Save the group in the map on the next write. With several ungrouped picks, establish their outcomes with the user and keep any interviews already underway.

## Trials

A trial lets the user try one pitch in a throwaway prototype before choosing it. It needs no group and no Issue. While it waits for a verdict, keep it at the top of `## Picked`, above any active group:

```md
## Picked

Pending trial: Claim count per prize
- Question: Can a player who won one prize three times tell how many they can still claim?
- Prototype: [claim-count.html](./prototype-claim-count.html)
- Verdict: pending
```

**Start.** When the user accepts the prototype offer, write the entry with the question whose answer would change their choice, then build. Load the `prototype` skill. Keep the prototype in this effort folder, and save the link that opens it on the entry: a file path, or the command and URL for a UI prototype. The pitch keeps its tag. The user may end the session here.

**Resume.** Show each pending trial before any group: its pitch, its question and its link. Ask what the user found.

**Verdict.** While the user is still testing, keep the question, link and observations in the pending entry. Once they give a verdict, copy `Trial: <question>. Verdict: <what the user found>` to the pitch's bucket line and remove the entry. Keep both fields through every tag change.

Use the four [pitch answers](SKILL.md#pitches). On Pick, leave the question the trial settled out of the group's open questions. On Pass, keep the verdict on the rejected line and use it as the reason unless the user gives another. Explore and More can continue while a trial is pending.
