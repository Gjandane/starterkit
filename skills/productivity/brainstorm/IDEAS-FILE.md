# Ideas file

`ideas.md` is the overview of the whole exploration. A new session goes on from it alone.

```md
## Focus

Goal: <as assumed, or as the user confirmed it>
Now: <the round or idea in hand>
Return: <where to go back to, or none>
Queue: <bigger picks still to dig into, in the user's order>
Unresolved: <the choice last offered>
Preferences: <what the user wants or rules out, quoted>
Corrections: <each assumption they corrected, as confirmed>

## Walkthrough

1. <what someone does today> (`path:line`). Stall: <what goes wrong>. Evidence: <record from Inspection>

Checked: <cases>
Not checked: <cases and what blocks each>

## <Topic>

- [raw] <title>: Ref: 1. <what and why>. Size: big, <what it takes>. First step: <step>. Open: <question>
- [picked] <title>: Ref: 2. <what and why>. Size: small. Goal: <goal>. Who: <person>. When: <Walkthrough step>. Consequence: <what they suffer today>. Start: <state>. Action: <what they do>. Expected: <result>
- [picked] <problem>: Ref: 3. <the same fields>. Approach: open
- [rejected] <title>: Ref: 4. <what and why>. Rejected: <their reason>
```

- Each topic is an **Idea bucket** with one line per idea, tagged `raw`, `picked`, `interviewed`, `parked` or `rejected`. The interview owns the [change on completion](../interview/SKILL.md#done). An idea without a topic goes under `## Unsorted`.
- `Ref:` is the number shown in the round. The next idea takes the highest number plus one.
- Cite a source as `path:line`, or link a research file, on the line it supports.
- Write each pick's moment as a Walkthrough step with its [Evidence](INSPECTION.md#evidence). Fill its fields from what the user said and you read, word what you assume as a guess, and write `unknown` for the rest. A [trial](FEATURE-GROUPS.md#trials) and [Settling](SETTLING.md) add their fields to the same line.
- A pick with `Size: small` is on the pile for the spec. A bigger one leaves `Queue:` once dug into and stays `picked`.
- `## Picked` goes above the topics once there is a group or a pending trial.

**Older files** continue as they are. Their directions and pitches count as ideas and keep their titles, and each gets the next free number when shown.
