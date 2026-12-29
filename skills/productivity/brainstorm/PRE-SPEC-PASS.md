# Pre-spec pass

The [finished interview](../interview/SKILL.md#done) decides whether to offer a pass before `to-spec`. With a log path:

- **Audit** with `--audit` after the log path or an explicit request to review the decisions together. This takes precedence over a saved need.
- **Need** otherwise. Use the need the user names, else the log's `Discovery pass:` line. If neither names a need, ask whether to audit or explore a new need.

The log is read-only here: only a related [pick](#a-pick) writes it.

## Start

1. Read in full the Interview log and, in a repo, the glossary and the Architecture doc.
2. Read in full the [ideas file](IDEAS-FILE.md) the Concern links, else `ideas.md` in the log's folder. Create it when absent. The **current group** is the Feature group the Concern names, else the log's concern.

Stay on this group. [Check linked answers](../LINKED-ANSWERS.md) read-only first. On pending revision or conflict print the [interview command](#ending) and stop.

## Walkthrough

- **Need**: replay only the moment where the need arises, with every Settled decision in place, and append its steps and stall points to `## Walkthrough`. Then show [a round](SKILL.md#the-round) of ideas for this need. **More** stays with this moment.
- **Audit**: open `## Walkthrough` with `Audit of <log path>` and one concrete scenario in one line. Replay the Settled decisions together in it, in ordinary and heavy use, and cite each decision's `D<n>` at the step it governs. A problem they leave is a stall point with a Predicted [record](INSPECTION.md#evidence): `D<n>` is its Source, and Blocked by names why nothing can be observed here, such as nothing built yet. Close with `Checked:` and `Not checked:`. Then show [a round](SKILL.md#the-round): every problem found, with its `D<n>` and the ideas for it.

The log settles the goal, so neither round questions it. The user [answers](SKILL.md#answers) as in any round.

## A pick

Sort picks by goal. If unclear, offer both readings and await the answer. Without a map, create `## Picked` with the current concern first, linked to the log's folder.

- **Related**: same goal. Tag it `picked`, add it to the group's Picks and [check](FEATURE-GROUPS.md#check) before writing its log. Merge only missing entries under the pick's title:
  - Concern: the pick in the member list.
  - Facts found: its Walkthrough `Evidence:` line and its trial state (`skipped`, `pending` with its link, or `run` with its Result), each opening with the pick's title.
  - Settled decisions: [scoped answers](../LINKED-ANSWERS.md#in-a-group-interview) and each nonconflicting trial Correction as its own `D` tagged `(agreed, untested)`.
  - Open questions: new `brainstorm` questions (combine small picks as in [Select](FEATURE-GROUPS.md)), pending verdicts `(brainstorm, verdict pending)` and one question citing `D<n>` per decision the pick or correction affects. Leave all decisions settled [until answered](../interview/INTERVIEW-LOG.md#shape).
  - Set `Status: open` and remove `Final confirmation:`. Only during a pre-spec pass, add `Discovery pass: <need, or audit>` if absent. [Link](../interview/INTERVIEW-LOG.md#saving) the map's `Open questions:` to the first new question.
- **Distinct**: another goal. Follow [Final advice](FEATURE-GROUPS.md#final-advice) through agreement and Select, preserving the current group's folder and recording dependencies.

## Ending

When satisfied or stopping, [check](FEATURE-GROUPS.md#check) and give only ready commands in the user's syntax (Codex `$starterkit:`):

- **Questions reopened** (a related pick): `/starterkit:interview-with-docs <log path>`.
- **Nothing reopened** (no pick, or only distinct ones): the log stays `done`. Give `/starterkit:to-spec <log path>`.
- **Distinct groups**: use [Handoff](FEATURE-GROUPS.md#handoff).
