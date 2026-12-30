---
name: builder
description: "Build one ticket (or whatever the user describes): read the right context, run the ticket's Verify steps before committing, leave Build notes."
disable-model-invocation: true
---

Build the ticket the user names, or the work the user describes when no ticket is given.

The issue tracker should have been provided to you (`docs/agents/issue-tracker.md` at the git root). If a ticket reference is given and the tracker is not, tell the user to run `/setup-skills`.

## Read

This is the skill's own reading rule, not the Orient step. Read, in this order:

1. The ticket, fetched from the issue tracker. For a local build ticket run `python <rundown folder>/handoff.py --check <ticket>` from its Workspace before editing. Missing path? Use the rundown's Workspace or the project's registered checkout. On a blocker stop and report it. Verify unfamiliar blocker formats manually. In an isolated worktree check against its own refreshed rundown. State its title. When the reference is ambiguous, ask. Of each local ticket in its `Blocked by`, read the `## Build notes` alone: they say what it left for later tickets, while its Verify records only prove that it was done.
2. Scan the linked spec's headings and links. Read its shared constraints, the sections governing the ticket and every example its Verify steps cover. Follow cross-references. Read the full spec when scope is unclear.
3. Glossary entries for terms in that work, the Architecture overview and the modules it touches, including their dependencies and ADR links (paths in `docs/agents/context-docs.md` at the git root, else `GLOSSARY.md` and `ARCHITECTURE.md` at the root). Expand as new terms or modules surface. Skip missing docs.
4. Only the ADRs the spec links and those linked from the `ADRs:` field of the Modules the ticket text names or touches. A spec's new ADR joins that field only at ship, so the spec's link is the one that reaches it.

Stop reading there: the Spec index, other specs and a code-exploring sub-agent all stay closed. The code the ticket touches is read as the work needs it.

With no ticket, apply the same rule to whatever of items 2 to 4 exists for the described work. There is no run line, no Verify and no Build notes, and the full test suite is the only check.

## Start

Before browser work or any installation follow the setup rules in [Verify](ISSUE-WORK.md#verify).

Print the ticket's run line, `<Model tier> · <Where>`, and proceed. A missing field prints `not set`.

For concurrent Git builds, before the first edit run `python <builder folder>/scripts/isolate.py <ticket>` from the project workspace. Use the returned worktree for ticket, code, Verify and commits. After interruption verify the earlier writer stopped, then use `--resume` for the same branch. Retain the worktree and report its branch for integration. An already isolated wave keeps its assigned worktree. If inputs exist only in another checkout, reconcile them first. Never copy over a changing checkout.

Before editing a local ticket, run [`check_comments.py`](scripts/check_comments.py) `save <ticket> <snapshot>` with Python and a new private path outside the repo. Keep the same snapshot through handoff. It includes uncommitted comments.

Record this session on the ticket, on a resumed ticket too: run [`sessions.py`](../retro/sessions.py) `add <ticket>`, by absolute path and with the first of `python3` or `python` that runs. The effort's retro finds each build through that `**Sessions:**` line. On a real tracker, run `add` alone and post the line it prints as a comment.

For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#build), before producing stakeholder files, check the draft review. Run the project checks on the rendered outputs, including ticketless work. Record the release checks still owed.

## Build

Follow [Build by Issue kind](ISSUE-WORK.md) for the ticket or described work. For content pages, run Finish step 1 after rendering and before the first page-check round so the rounds cover any review fixes. Resume Finish at step 2.

Use the repo's existing check commands before writing a verification helper. Edit one-off ticket and Rundown changes directly. When a reusable runner is needed, stream child-process output as it runs so progress and failures stay visible.

## Contradictions

While reading and building, compare what you find with the docs and the ticket.

- A contradiction outside the ticket's path, or a stale doc while the ticket is still buildable: note it for Build notes and carry on.
- The ticket cannot be built without breaking an ADR or a Rule across modules, or the ticket's design is wrong: stop, state the contradiction with the ADR, Rule or criterion it hits, and ask.

Context docs (glossary, ADRs, Architecture doc, specs, Spec index) are read-only here. Record a mismatch in Build notes; `ship` reconciles the docs.

## Finish

For local tickets, commit by path so Git takes the working copy. Before each ticket commit and each handoff, even if the ticket stays open, run `check_comments.py check <ticket> <snapshot>` with the Start snapshot. On failure, restore the earlier comments, append any correction and check again. Proceed only on exit 0.

1. Load the `code-review` skill. When the harness lists two by that name, use this plugin's own, with its Standards and Spec reviewers. Every change gets this review, a three-line diff included: the agent that wrote it is the wrong one to review it. Supply working-tree mode against `HEAD`, the ticket or described work, and the changed paths owned by this run. Once both reviewers have reported, run or trace the case of each **Unproven** entry that would leave the bar unmet, then fix each finding where this change leaves the bar unmet, adds a bug a user would hit or makes a comment untrue. When those fixes rewrite a reviewed function or file, or change a rule the spec or ticket sets, send their diff back to both reviewers for one last pass before step 2: is each finding settled, and what did the fixes break? For example, a reviewer calls a rule vague, and the clearer rule now asks for more than the spec does. Fix what that pass finds by the same test. Whether it took one pass or two, before step 2 compare each finding still unfixed, **Unproven** ones included, with every line of the bar, and fix any where this change leaves that line unmet. Name each fix made after the last pass in the report as not reviewed. List each other finding in the report in one line under its number, unfixed, including any problem the base already has, beside the skill's `Review:` line. The **bar** is the spec's requirements, the ticket's acceptance criteria, Constraints and Verify steps, the repo's written rules and its check command; with no ticket, the described work, the written rules and the check command. The report is the final message.
2. For code, first run the [closing suite](ISSUE-WORK.md). A fix it forces goes back to both reviewers when it meets step 1's test for a last pass, else the report names it as not reviewed. Then run the ticket's **Verify** steps by the [Verify rules](ISSUE-WORK.md#verify). A sub-agent that runs a step starts on the `standard` tier: the model and effort `docs/agents/model-tiers.md` at the git root maps it to. For a browser or Desktop gap finish independent checks as those rules say. If a required place, tool, service or permission is unavailable, commit nothing, write no Build notes, leave the ticket open and say which step needs what. For a refused permission, give the user the exact command to run it themselves. With no ticket, the closing suite is this whole step.
3. Settle [follow-ups](ISSUE-WORK.md#follow-ups) for each finding with evidence that this run leaves unfixed, every Base failure included. When this ticket has a `Follow-up of:` line, each one is a report line: report `Follow-up: none` and go to step 4. Otherwise, when one looks essential, read every other open ticket of the effort whole, and every open one in `.scratch/build-follow-ups/issues/`, before you choose a case. Name the ones that would fail without the fix, and the one that already covers it. Then take the first case that fits each finding:
   - **An open ticket already covers it**, for example by fixing the cause: read [FOLLOW-UP.md](FOLLOW-UP.md) and add your evidence to that ticket. Report `Follow-up: evidence added to <ticket path> in <commit, when git tracks it>. Needed by: <each ticket that would fail, and whether its Blocked by names the covering one>`. For each one that does not wait, the `Blocked by` edit is a proposed follow-up: offer it in part 2 of the closing list.
   - **It is essential**: read [FOLLOW-UP.md](FOLLOW-UP.md) and propose a ticket.
   - **Neither**: it stays a report line. Report `Follow-up: none` only when every finding ends here.
4. Commit the work to the current branch.
5. Write `## Build notes` on the ticket: appended to the ticket file on a local tracker, a comment on a real tracker. Choose them by the [Build notes rules](ISSUE-WORK.md#build-notes). Then tick the acceptance criteria that are met and, when every one is ticked, resolve the ticket the way the issue tracker closes work. A criterion left unticked keeps the ticket open: name it in your report. The ticket closes only once [`check_verify.py`](scripts/check_verify.py) exits 0 on it, run as the [Verify rules](ISSUE-WORK.md#verify) say, also when an earlier session did the work. On exit 1, for example "notes beneath it, but no record line", complete the records and run it again, or set the ticket back to open and report what is missing. A ticket with no Verify step exits 2: judge its acceptance criteria instead. When git tracks the ticket file, commit it so that a merge of this branch carries the notes and the status. Skip this step when there is no ticket.
6. When this run changed a ticket, pass the resolved ticket to `rundown` for its guarded refresh, after Build notes and resolution. Load the `rundown` skill. Leave its refreshed `rundown.md` uncommitted and local, including on a real tracker.

The final message also lists each Base failure. It closes with these parts, in this order, with nothing between or after them:

1. **Next step.** When a refresh happened, print the next step `rundown` printed. When a guard skipped the refresh, print this line, exactly, unless [FOLLOW-UP.md](FOLLOW-UP.md) has a proposal's new or changed step replace it: "Tickets changed. Run `/rundown` to refresh the checklist." A run that changed no ticket loads nothing and prints neither.
2. **Proposed follow-up**, when there is one: the new ticket or the `Blocked by` edit, ending in its question.
3. **Retro line**, only when a retro is due. Run `sessions.py due <ticket>` and copy the line it prints. Most tickets print none: the effort's own retro reads their sessions later. Leave the line out when the next step above already is that retro. On a real tracker, judge it by [When a retro is due](../retro/COMPLETION-MARKER.md#when-a-retro-is-due). Retro is user-invoked, so the line is the whole step: the user runs it.
