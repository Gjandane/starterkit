Status: draft
Amends: [0006 Rundown orchestration](0006-rundown-orchestration.md), [0009 Build discipline](0009-build-discipline.md) and [0012 Guide and rundown integration](0012-guide-and-rundown-integration.md)
Effort: .scratch/brainstorm-discovery/

# Routes to delivery

## Problem Statement

I may want advice about a desk, a picture to compare styles, a layout I can print or a planner several people will build. Today the interview points me toward the same planning steps for all four. A small build can skip the very check that motivated it. A larger build can pass every separate check and still fail when I try the whole thing.

When I change a design, I need to know which spec governs the work, what still holds and which results I can trust. After handover I need somewhere to record what happened in real use, even in a plain folder.

## Solution

Choose a practical plan, trial, direct build or coordinated build by what I intend to do with the result. Give me one next command. Carry the example agreed in the design interview into a named success check. Reuse the current spec where it applies and write a standalone one for a new outcome.

Show what the finished result proves, what still needs a person and what to watch next. Keep that record available after cleanup so a later observation can close a check, identify a bug or reopen discovery.

## User Stories

1. As a new user, I want a starting point for an unnamed need, so that I can explore before committing to a solution.
2. As a returning user, I want to start from a known spec or my current effort, so that I can skip decisions already made.
3. As a room planner, I want placement advice and a clearance check, so that I can act without commissioning a design file.
4. As a gardener, I want a phased plan with owners, dependencies and checks, so that I can decide whether to proceed with installation.
5. As a user comparing styles, I want an optional image or HTML trial, so that I can judge the idea before choosing a deliverable.
6. As a user who likes a trial, I want to decide whether to keep it, so that my preference alone starts no build.
7. As a user requesting a final image, I want a suitable trial file reused, so that I can keep what I approved.
8. As a user printing a layout, I want dimensions and page size checked, so that I can use the printout.
9. As a user commissioning a small planner, I want one request to cover design, build and verification, so that I can receive a tested file directly.
10. As a user switching from print to interaction, I want my measurements and choices retained, so that I revisit only changed requirements.
11. As a project lead, I want one breakdown of coordinated work, so that I can see who owns each result and what it depends on.
12. As a user working in a plain folder, I want local plans, specs and Issues when needed, so that I can resume without setting up Git or an external tracker.
13. As a maintainer, I want the rules for one behavior traced across specs, so that an obsolete title cannot determine the change.
14. As a developer revising a draft, I want to keep its number, so that reviewers and builders follow the same document.
15. As a user changing shipped work, I want a linked change that preserves unaffected rules, so that I can distinguish available behavior from plans.
16. As a user with an uncovered outcome, I want a first standalone spec, so that a one-off idea has a clear finish line.
17. As a builder, I want changed instructions and checks to reach affected work, so that independent work can continue safely.
18. As a reviewer, I want substantive changes to invalidate earlier review and evidence where appropriate, so that old results cannot certify new behavior.
19. As a user correcting a demo, I want my agreed example to govern the build, so that I can skip a repeat demo.
20. As a buyer, I want a physical check and explicit approval before a costly order, so that a convincing drawing cannot authorize spending.
21. As a user returning after a trial, I want to see the pending verdict and one way back to interview, so that I can change course.
22. As a user resuming older work, I want its current steps preserved, so that I can finish without migrating the log.
23. As a Claude Code or Codex user, I want a command I can paste unchanged, so that each handoff works in my session.
24. As a user receiving a build, I want the whole result replayed against our example, so that passing parts cannot hide a failure between them.
25. As a user reviewing evidence, I want my verdict separated from measurements, so that I can tell what still needs human judgment.
26. As a user missing a runnable environment, I want the next observation identified, so that I know what remains unverified.
27. As a user closing an effort, I want to preview changes and deletions, so that evidence and unresolved choices survive cleanup.
28. As a user reporting a later result, I want it classified and dated, so that I can close a check or get the right help without diagnosing it myself.

## Implementation Decisions

### From discovery to a route

Build these routes after the [group handoff in 0020 Workable brainstorm](0020-workable-brainstorm.md#handoff) is available. Use the selected group's [saved records](0020-workable-brainstorm.md#what-stays-saved) and its Interview log for three inputs.

- **Chosen outcome.** Use the Feature group's goal, the user's picks and their evidence. A problem picked alone leaves the approach open. **Ideas and interviews** uses that outcome to choose the route. **Spec authoring and review** uses it to find the governing rules.
- **Shared example.** Carry forward the starting state, action, expected result and agreed corrections. Keep untested corrections marked. The interview settles any remaining disagreement before **Building** relies on the example. Reuse exact prior agreement. A corrected example can replace another demo.
- **Trial history.** Distinguish a skipped trial, a pending verdict and a completed trial. Keep the prototype link, actual or partial result, user's verdict, corrections and remaining uncertainty separate. **Issue planning** needs that distinction to resume a trial. **Review and delivery** needs it to preserve open work through cleanup.

**Setup and navigation** updates the `guide` Flow map. Start an unnamed need with `brainstorm`, a known change with `interview-with-docs` and the spec path, and a mid-effort question with `rundown`. Ask about intended use only if unclear. Start rooms and gardens with practical advice. Offer images and HTML as optional ways to compare or keep a result.

**Ideas and interviews** owns `Route:` at interview completion. Print one complete command with real arguments in the current harness syntax only. **Issue planning** derives the Rundown from that route. On resume show completed work, blockers and one next action.

| Route | Interview handoff | Rundown and resume |
| --- | --- | --- |
| Practical plan | `to-spec` with the log | Show plan creation, then the outstanding checks in `plan.md`. Advice can finish here. |
| Trial | `prototype` with the log and trial question | Show the pending verdict. Return through `interview-with-docs` with the log to record judgment or change route. |
| Direct build | `builder` with the log | Show one build step. Resume from notes beside the short spec. |
| Coordinated build | `to-spec` with the log | Retain the applicable review, `to-tickets`, `builder-spec`, Retro and Ship steps. Resume from Issues and their Rundown. |

- **Investigation** supports a walkthrough, physical rehearsal or prototype for the uncertain part. Keep each trial with its idea in `ideas.md`, even before a pick. The group's Interview log governs settled decisions and the pending round. A positive verdict records preference. Wait for the user's choice of what to keep or build. Reuse an accepted trial file if it passes the chosen deliverable's checks.
- On a switch, `interview-with-docs` updates `Route:`, preserves the example, measurements and verdict, reopens affected requirements only, sets dropped work aside and prints the new command. Treat an older log without `Route:` as coordinated until the interview reopens. Only then ask for the route.
- A single person who can make and check the whole result in one pass can build directly, including an interactive planner. Recommend Issues when independently checkable parts require coordination across people, sessions or dependencies. Increase verification for costly mistakes independently of the number of Issues.
- All routes work in a plain folder. Keep decisions, any spec and the result there. Use local Markdown Issues when coordination warrants them. Resuming requires neither Git nor tracker setup.

### Spec authoring and review

- Make `to-spec` model-invoked so `builder` can use the same writer within one authorized request. Keep direct human invocation available. It owns full specs, short specs, practical and phased plans, and the named success check.
- Write a practical plan as unnumbered `plan.md` in the effort, outside the Spec index. Give the placement or phases, limits and checks. For a phased plan name owners and dependencies. Put the agreed example first as an outstanding user check. The plan is its own delivery record.
- For a deliverable, record intended use, agreed example, limits and success checks. Include dimensions and paper size for print. Propose one observation to watch after delivery beside the named success check. Use a short spec for a direct build. In a plain folder it can live beside the result.
- Trace the requested behavior from the named spec or example through Architecture doc links, the Spec index, later amendments and replacements, drafts and builds underway. Compare rules with observed behavior. Show conflicts and have the user settle them. Keep unrelated decisions and parked options outside the change.
- Confirm the target and action, before and after examples, preserved rules, affected Issues and checks together. Reuse explicit approval covering the exact change. A discovery pick leaves design open.

| Work found | Where the change goes |
| --- | --- |
| No governing spec, including an existing project or one-off idea | Create a standalone spec. Use the project index where available. |
| Same outcome in draft | Revise the file and index entry in place, retaining the number. A waiting draft stays unnumbered until the interview finishes. |
| Same release under construction | Revise the active spec and record the change. Link a later release separately. |
| Partial change to shipped work | Link every affected spec with `Amends:`. Identify each changed rule and preserve the rest. |
| Complete replacement | Use `Supersedes:` only when the replacement includes every requirement still in force. |

- Preserve shipped files. An approved change governs its own build. The previously shipped rules describe available behavior until delivery. Reflect the delivered relationship in the index. An abandoned draft displaces nothing.
- Clear the active spec's `Reviewed:` date for a changed requirement, changed check or reopened design question. Keep it for wording alone. Offer fresh Spec review after settlement. Recommend independent review for high costs or conflicts. Review remains optional. Resolve outcome conflicts before affected work starts.
- Pause affected work and its dependents while revising instructions, dependencies and checks. Compare work in progress, including a direct build, with the revised spec. Keep prior evidence. Reopen affected completed work or add a follow-up. Rerun changed and dependent checks. Reuse results only while inputs, behavior and check still match.

### Issue planning and Building

- One authorized direct request covers the short spec, build, checks and handover. The agent decides reversible implementation details. A changed outcome, spending or irreversible action requires explicit user approval. Reuse approval for that exact action.
- For coordinated work, `to-tickets` accepts a spec or phased plan. Show one breakdown into Issues by phase or part, with owner, dependencies and checks together. Ask only about unresolved choices or missing authorization. Start when the outcome, owner and check are clear and dependencies are verified and available. Run independent work together and give shared changes one owner. A print view can proceed while reopening a layout waits for storage.
- `to-tickets` and `builder` copy the named success check word for word into Verify. A direct build uses the short spec's Verify step. Each coordinated Issue also identifies the part it exercises. A partial check against a stand-in stays partial. Before handover, compare the whole result with the spec or phased plan. Only a full replay on the assembled result closes the example.
- If expectations differ, show both outcomes and pause the affected work and dependents. For three mugs owed, claiming two should leave one. Clearing all three would change the agreement. A confirmed correction can settle the question while the quantity control remains untested.

| Result | Evidence that closes a check | What stays open |
| --- | --- | --- |
| Software | Replay from the agreed start. For a planner, save, close, reopen and compare dimensions and positions. For ten wins and two deliveries at 320 x 568, check one screenshot for the claim code, three stickers and five mugs owed. | Whether a player reads it correctly needs the player's verdict. |
| Finished image or HTML | Render against the agreed use or check dimensions and preview on the requested paper, such as A4. | Physical clearance still needs measurement or rehearsal. |
| Physical plan | Verify calculations and identify remaining measurements. Track installation and later maintenance separately as observed. | A skipped rehearsal allows a printable layout. A custom order waits for fit and spending approval. Recommend independent measurement for costly work. |

- Label judgment evidence as a verdict and quote the user's words separately from observations. Hand over with checks needing a person visibly outstanding. Hold dependent spending and irreversible steps.
- When no environment can run the check, propose an environment Issue as a Prerequisite for coordinated work. For a direct build, artifact or plan, record a labelled prediction and the smallest decisive observation. Predictions close no acceptance criteria.
- Confirm a failed check used the right state and artifact. Fix a defect and rerun where it failed. A disputed expectation follows the spec change rules above.

### Review and delivery

- At handover, **Building** writes `delivery.md` in the effort with the result, exact example, verdicts, check results, essential evidence and outstanding checks. Confirm or adjust the proposed observation to watch. Offer optional Retro after surprises, repeated mistakes or costly rework. Delivery can proceed independently.
- Keep handover separate from closure. `ship` previews documentation updates and proposed deletions for approval. Move the record to `docs/specs/<NNNN>-<slug>-delivery.md` and link it from the spec at closure. In a plain folder, keep it beside the result, finalize the record and commit nothing. Preserve the plan where it serves as the record. Keep essential evidence, pending trials and unresolved ideas through cleanup without turning them into approved work.
- **Ideas and interviews** adds support in `brainstorm` for a delivery record and a later observation. Append a dated result to the record, including to a plan that serves as its record. Leave the shipped spec intact. A pass closes the outstanding check. A miss against the agreed example is a bug. If the result matches the example but the user wants something different, reopen exploration under [0020's evidence rules](0020-workable-brainstorm.md#ideas-facts-guesses-and-corrections). Keep the user's report with its source and label any proposed explanation as a guess. The user can report the result without choosing a category.

## Testing Decisions

Use the public skill commands as the single seam across the Modules above. Follow [0006's fresh-session checks](0006-rundown-orchestration.md), [0009's evidence rules](0009-build-discipline.md) and [0012's driven cases](0012-guide-and-rundown-integration.md). Inspect replies, commands, saved records and actual results. [0020's early comparison](0020-workable-brainstorm.md#early-comparison) judges ways of finding ideas only. These routes have no baseline for comparison.

Plan cases before running. Put the relevant cases in each build Issue's Verify. Use **Plugin tooling**'s drivers one turn per call. Replay each route's handoff command and one trial in Codex, scheduling one turn at a time. Require one valid candidate run per case with evidence for every check. Supply scripted user verdicts for judgment. Fix failures and rerun from the failing state.

| Case | What the user can verify |
| --- | --- |
| R1 Practical plan | The unindexed plan lists the exact example first and outstanding. Calculations can pass while physical fit remains open. A phased plan distinguishes installation from maintenance. |
| R2 Trial | The printed prototype command includes log and question. Rundown shows the pending verdict. Liking the result starts no build. Reopen the log, change route and retain the example, measurements and verdict. |
| R3 Direct build | One command produces the short spec, Verify replay and delivery record. Check a printable artifact and a planner reopened after saving. A preview establishes page fit only. |
| R4 Coordinated build | Exercise spec and phased-plan inputs. Each Issue names its share of the example. A partial check leaves it open. One assembled replay closes it. Ship moves the record and keeps its evidence reachable. |
| R5 Spec variants | Try a draft, work underway, overlapping shipped specs, an uncovered project and a one-off. Check the file, links, review date, dependent work, retained evidence and one next command. A trial alone authorizes no build. |
| R6 Older log | Without `Route:`, resume coordinated work without a migration question. Reopen the interview to choose a different route. |
| R7 Plain folder | Resume local work without Git. Ship previews changes and deletions, leaves the record beside the result and makes no commit. |
| R8 Late result | Report a pass, a missed expectation and an unwanted result. Check dated entries, closure, bug handling and discovery respectively. The shipped spec stays unchanged. |
| R9 Continuity | Script a word-for-word comparison from the interview example through R1's first plan check and R3 and R4's named success check, every applicable Verify step and delivery record. A single-win substitution for the ten-win example must fail. |

## Out of Scope

Implementing the prize game, furnishing a room or installing a garden. These examples exercise the workflow. Exploring ideas, comparing them and handing each agreed group to its first interview belong to [0020](0020-workable-brainstorm.md#final-advice).

## Further Notes

This changes [0006](0006-rundown-orchestration.md)'s fixed checklist and Git-only closure, [0009](0009-build-discipline.md)'s direct-build requirements and scope of Verify, and [0012](0012-guide-and-rundown-integration.md)'s route guidance and handoffs. Retain coordinated dependency ordering, evidence requirements, optional Verify skill setup and repair guidance.
