# Pre-spec pass

One discovery pass on a finished interview before its spec. It runs one of two ways:

- **Need**: aimed at one **unexplored need**, the one the user gave, else the log's `Discovery pass:` line.
- **Audit**: no need named, and the user asks how the settled decisions work together ("what might we regret", "review the decisions").

The log is read-only here. Only a related pick writes it ([A pick](#a-pick)); an audit, a pass and a distinct pick leave it byte for byte as it was.

## Start

1. Read the Interview log in full.
2. The ideas file is `ideas.md` in the log's folder, or the one the Concern links. Read it in full; create it when absent. When the Concern names a Feature group, that is the **current group**; otherwise the log's concern is.
3. In a repo, read `GLOSSARY.md` and `ARCHITECTURE.md` in full.

Skip the discovery map's resume and switch offer: this pass stays on the current group.

## Walkthrough

- **Need**: replay only the moment where the need arises, with every Settled decision in place. Append its steps and stall points to `## Walkthrough`. Then give pitches at once, as in Direct request, every pitch serving this need, with the same four answers. **More** extends the list from this moment only.
- **Audit**: follow the audit row of [INSPECTION.md](INSPECTION.md). Open `## Walkthrough` with `Audit of <log path>` and the scenario in one line, then write each step with the `D<n>` it replays, each stall point with its `Evidence:`, and close with `Checked:` and `Not checked:`. Then continue as [Directions](SKILL.md#directions) says, Desirability question included. A chosen direction gets pitches and the four answers.

## A pick

Sort each pick before recording it. The current outcome is the one its Settled decisions serve; a pick that changes or completes one of them is related. When a pick could read either way, ask one question naming both outcomes and record nothing until the answer.

- **Related**: it serves the current group's outcome. Tag it `picked` and add it to the group's Picks in the map. Then merge it into the log, once: before each addition, look for the pick's title in that section and add only what is missing, so a repeated pass or a resumed session never adds it twice.
  - Concern: the pick in the member list.
  - Facts found: its Walkthrough `Evidence:` line and its trial state (`skipped`, `pending` with its link, or `run` with its Result), each opening with the pick's title.
  - Settled decisions: each Correction the user made in a trial, as its own `D` tagged `(agreed, untested)`, unless it contradicts a decision.
  - Open questions: each question the pick raises, tagged `brainstorm`; a pending verdict as `(brainstorm, verdict pending)`; and for each Settled decision the pick or a Correction changes, one question citing `D<n>`, as the conflict rule in [Shape](../interview/INTERVIEW-LOG.md#shape) says. `D<n>` stays settled until the user answers. Every other decision stays as it is.
  - Status: add `Discovery pass: <need, or audit>` under `Status:` when absent, set `Status:` to `open` and point the map's `Open questions:` at the first new question, as in [Saving](../interview/INTERVIEW-LOG.md#saving).
- **Distinct**: it serves another outcome. Record it as a new group by the Select rule in [Feature groups](FEATURE-GROUPS.md), with its own unused sibling effort, never the log's folder, and any dependency on the current group. Its interview creates that group's own log there.

Without a discovery map yet, create `## Picked` with the current concern as the first group, linked to the log's folder, so a distinct pick has a map to join.

## Ending

The pass ends once the user has answered every pitch or direction and asks for no more. Save `ideas.md`, then give the commands in the user's harness syntax:

- **Questions reopened** (a related pick): `/starterkit:interview-with-docs <log path>`. The interview asks only the reopened questions, and its Done step goes straight to spec.
- **Nothing reopened** (every pitch or direction passed, or only distinct picks): the log stays `done` and ready. Give `/starterkit:to-spec <log path>`.
- **Each distinct group**: `/starterkit:interview-with-docs <ideas file path> "<group name>"`, for when the user is ready to switch.
