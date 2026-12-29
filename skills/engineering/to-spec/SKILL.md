---
name: to-spec
description: "Turn a finished Interview log into a numbered spec file at docs/specs/ and add its index line. No interview, just synthesis."
disable-model-invocation: true
---

Turn the Interview log into a spec. Synthesize; the only question for the user is the one seam and `Amends:`/`Supersedes:` check in step 3.

Use the glossary's vocabulary throughout and respect ADRs in the area.

For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#decision), carry agent checks and the evidence for each claim into the spec. Separate public terms from glossary keys.

## Process

1. Read the Interview log first: the path given, else the one in `.scratch/<effort>/interview-log.md` the user means (ask when several). When its `Status:` is `open`, stop: write nothing, tell the user to resume the interview. When it is `waiting`, follow [Draft while waiting](#draft-while-waiting) in place of steps 4 to 6.

   For done logs with a `Decision sources:` line, run `python <interview folder>/confirm.py <log>` before synthesis and again before writing. On failure return to Interview to reconcile the source answers and confirm the updated summary. For legacy logs without a stamp, compare the linked answers manually and resume Interview on any mismatch.

   For interactive trials check the [owning record](../../productivity/TRIALS.md#find-the-record) read-only. If ownership is unclear, feedback awaits reconciliation or a verdict is still pending for these picks, return this log to Interview before synthesis. Only a completed interview yields a numbered spec. An agreed route alone settles no design question.

2. Read the Orient reading path for the Modules the log names: glossary and Architecture doc in full, then only the ADRs and specs linked from those Modules. Fall back to the Spec index (`docs/specs/README.md`) for work not yet built. Facts found in the log stands in for code exploration.

3. Sketch the seams at which you will test the feature. Prefer existing seams, at the highest point possible. The fewer seams across the codebase, the better; the ideal number is one. Explore code only as far as this needs.

   From the specs on matched Modules, and the index's `draft` or `building` specs touching them, propose `Amends:` or `Supersedes:` when one applies. Ask the user to confirm the proposed seams and that line, and wait for the answer. Step 4 starts only after they reply. Leave the old spec alone.

4. Write the spec to `docs/specs/NNNN-<slug>.md`, whatever the tracker. A tracker issue only links to the file.
   - `NNNN` is the highest number in `docs/specs/` plus one, 4 digits, `0001` when empty. Slug is short kebab-case.
   - Header lines, in order: `Status: draft`, `Amends: <link>` or `Supersedes: <link>` (only when one applies), `Effort: .scratch/<effort>/`. Then a blank line and `# <Title>`.
   - Include every current Settled decision once, including agreed refinements for this log’s picks. Exclude superseded and other picks’ terms even from an earlier draft. Trial comments and verdicts alone establish no design decision. Preserve unverified status on skipped revisions. Never cite `D` numbers.
   - For a Feature group log, name every member pick from `## Concern` in the Solution, each served by at least one user story.
   - For a sketchnote study set, read the approved outline linked from the log. Under `## Implementation Decisions`, record:
     - **Approved rules:** the set folder and its three rules files, each by repo-relative path: `style.json` and `principles.md` (drawing rules), `print.json` (print rules). They are the set's fixed copy, and the only rules a builder reads: a House style the log names is where they came from, so give its name without its path. Open all three; when one is missing, stop, write nothing and name it.
     - **Set choices:** paper, margins, any bleed or safe zone, density with its words per page, lettering, palette, and each colour role: its cue by the name in `style.json`, its meaning and its symbol.
     - **Approved sample:** its repo-relative image path, as the rules drawn on one passage. Each page chooses its own structure, orientation and drawings.
     - **Learning objectives:** each in study order with its number, study question, proposed drawing (including any planned images), must-see details and quoted source passages with their original locators. Keep open gaps outside the objectives.
   - Parked items become the Out of Scope list.
   - Implementation Decisions name Modules (as the Architecture doc names them) and their interfaces. Facts found lists files; translate each to its owning Module.
   - When `.scratch/<effort>/spec-draft.md` exists, start from it: fold in the decisions settled since, then delete the draft once the spec is written.
   - For a Feature group that depends on another group, add one Implementation Decision per upstream behaviour it uses: what the upstream group delivers, its spec or effort link, and which of this spec's behaviour needs it. The spec does not wait for the upstream build.
   - Copy each `Prerequisite` decision that names a Module into `## Prerequisites`, with its Module. A `Prerequisite` decision that names no Module goes to Implementation Decisions as a plain decision; tell the user in one line. Omit the section when no entry names a Module.
   - Use the template below.

5. In the same step, append the index line to `docs/specs/README.md`, creating the index if absent (heading `# Specs`). One list line:

   ```
   - 0002 [Credit notes](0002-credit-notes.md), draft: <one-line gist>. Amends [0001 Recurring invoices](0001-recurring-invoices.md)
   ```

   Drop the trailing `Amends`/`Supersedes` part when none applies.

6. End with this line, exactly: "Spec saved to `<path>`. Optional: run `/starterkit:review-spec <path>` in this session. Then run `/starterkit:to-tickets <path>`."

## Draft while waiting

A `waiting` log belongs to a Feature group whose remaining questions wait on another group. Draft its spec now, unnumbered, so the group's thinking is on paper:

1. Write `.scratch/<effort>/spec-draft.md` from the template, as in step 4, with `Status: draft` and the `Effort:` line. Take no number and add no index line.
2. After the template's sections, add `## Waiting on`: each waiting question, the group it waits on and the upstream log link. Write no decision for them anywhere else in the draft.
3. For a multi-session upstream decision or a linked Decision ticket, follow the Interview log's [Wayfinder offer](../../productivity/interview/INTERVIEW-LOG.md#wayfinder-offer).
4. End with this line, exactly: "Draft saved to `<path>`. Resume the interview once <group> settles, then run `/starterkit:to-spec <log path>` again to finalize."

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A LONG, numbered list of user stories. Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

This list of user stories should be extremely extensive and cover all aspects of the feature.

## Prerequisites

Each `Prerequisite` decision from the Interview log that names a Module. Omit when none.

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Omit implementation file paths and code snippets. They may go stale as the code changes.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

The log's Parked items, each with why it waits.

## Further Notes

Any further notes about the feature.

</spec-template>
