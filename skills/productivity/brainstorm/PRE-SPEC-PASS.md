# Pre-spec pass

One discovery pass between a finished interview and its spec, aimed at one **unexplored need**. Settled decisions stay settled unless a pick touches them.

## Start

1. Read the Interview log in full. The need is the one the user gave, else the log's `Discovery pass:` line. With no `Discovery pass:` line, add `Discovery pass: <need>` under `Status:`.
2. The ideas file is `ideas.md` in the log's folder, or the one the Concern links. Read it in full; create it when absent. When the Concern names a Feature group, that is the **current group**; otherwise the log's concern is.
3. In a repo, read `GLOSSARY.md` and `ARCHITECTURE.md` in full.

Skip the discovery map's resume and switch offer: this pass stays on the current group.

## Walkthrough and pitches

Replay only the moment where the need arises, with every Settled decision in place. Append its steps and stall points to `## Walkthrough`. Then pitch as in Pitches, every pitch serving this need, with the same four answers. **More** draws only on this moment.

## A pick

Sort each pick before recording it:

- **Related**: it serves the current group's outcome. Tag it `picked` and add it to the group's Picks in the map. In the log, add it to the Concern's member list, then add each question it raises to Open questions, tagged `brainstorm`. For each Settled decision the pick changes, add a question citing `D<n>`. Leave every other decision as it is. Set the log's `Status:` to `open` and point the map's `Open questions:` at the first new question, as in [Saving](../interview/INTERVIEW-LOG.md#saving).
- **Distinct**: it serves another outcome. Record it as a new group by the Select rule in [Feature groups](FEATURE-GROUPS.md), with its own effort and any dependency on the current group. The current log stays as it is.

Without a discovery map yet, create `## Picked` with the current concern as the first group, linked to the log's folder, so a distinct pick has a map to join.

## Ending

The pass ends once the user has answered every pitch and asks for no more. Save `ideas.md` and the log, then give the commands in the user's harness syntax:

- **Questions reopened**: `/starterkit:interview-with-docs <log path>`. The interview asks only the reopened questions, and its Done step goes straight to spec.
- **Nothing reopened** (every pitch passed, or only distinct picks): the log stays `done` and ready. Give `/starterkit:to-spec <log path>`.
- **Each distinct group**: `/starterkit:interview-with-docs <ideas file path> <group name>`, for when the user is ready to switch.
