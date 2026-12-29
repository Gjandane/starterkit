# Follow-up ticket

## Report

Take the first case that fits each finding:

1. **An open ticket already covers the finding.** Append the evidence under its `## Comments`, commit that file on its own unless git ignores the tracker's files, and name the ticket and any commit in the report. This needs no yes. An open ticket that would fail without the fix must wait for the covering one. When its `Blocked by` leaves that one out, propose the edit as below, naming a covering ticket outside the effort by its path.
2. **The finding is essential.** Propose one ticket per run, for the most harmful finding. Findings with the same cause share it. Mark the report line of any other essential finding "also qualifies".
3. **The user asks for a tidy-up ticket.** One ticket bundles the findings they name. It goes outside the effort unless they name a place. Their request is the yes.

A proposal opens with `Follow-up:` and gives the finding, its harm, any new ticket's path and each `Blocked by` edit, then asks whether to go ahead. A `Blocked by` edit alone is a proposal too. It goes at the end of the report: in `builder` just above the retro line, below the next step, in `builder-spec` just above the retro line, in a wave just above the next step. Write no ticket file until the user says yes. Without an answer the finding stays a report line.

**A rundown edited by hand.** A `rundown.md` that exists and that `rundown`'s guard skips counts as edited by hand. Leave it alone. The report with the proposal prints each new or changed step, ready to paste, and where it goes. That replaces the "Tickets changed. Run `/rundown`" line, which would lead to an overwrite. With no `rundown.md`, print that line as usual.

## Place

Take the first row that fits.

| Case | Place |
| --- | --- |
| The user, the repo or another effort has frozen the file the fix is in. A Constraint that only limits one ticket's own change is no freeze. | Outside the effort, waiting. `Blocked by` says in words when the freeze ends. When an open ticket would fail before then, say so and ask whether to lift the freeze. |
| The build had no ticket | Outside the effort. |
| An open ticket would fail, even from a bug older than the effort | In the effort, numbered before the first ticket that would fail: `10_05` between 10 and 11, then `10_06`. Add it to the `Blocked by` of every open ticket that would fail. Every existing number stays. |
| No open ticket would fail, and this effort caused the bug | In the effort, next free number, so it holds Ship. |
| No open ticket would fail, and the bug is older than the effort | Outside the effort, so it never holds Ship. |

Outside the effort means the next free number in `.scratch/build-follow-ups/issues/`. On a real tracker, file an issue and use blocking links in place of `_05` numbers.

## Contents

Fill in the ticket template from `docs/agents/issue-tracker.md` at the git root. In an effort with a spec, include the `**Spec:**` line, since `builder-spec` finds tickets by it. Add:

- `**Needs you:**`, by [NEEDS-YOU.md](../NEEDS-YOU.md). A `needs-info` question that the user must answer is an Input.
- The evidence, the harm and why the ticket sits where it does.
- `**Follow-up of:** NN`, the ticket whose build found it. Outside the effort, also name the effort and the commit, because Ship deletes ticket NN. A build with no ticket names its commit.
- Status `ready-for-agent` when the fix is clear, else `needs-info` with the question.

## After the yes

1. Write any new ticket and edit each `Blocked by`.
2. Commit those files alone, by path, unless git ignores the tracker's files. A new file needs `git add <path>` first.
3. Load the `rundown` skill. Supply a ticket inside the effort, since its guard skips one from `build-follow-ups`. For a rundown edited by hand, point to what the report printed. A build with no ticket has no rundown to refresh.
