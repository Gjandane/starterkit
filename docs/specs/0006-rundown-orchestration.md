Status: shipped
Reviewed: 2026-12-01
Amends: [0004 Architecture docs and cross-session retrospectives](0004-bootstrap-and-retro.md)

# Rundown orchestration

## Problem Statement

Refreshing Rundown can send a user back to Interview after the effort has already produced its deliverable. In an effort with build Issues, the user has to assemble a whole-build command even though Rundown knows which spec the Issues belong to. After the build, a refresh can still offer a Retro the user already finished.

## Solution

Refresh the checklist from the Issue tracker and the effort's records. Show which steps were skipped, why, and what to do next. When build work is ready, offer one command to build the remaining Issues in dependency order. Keep the wave and individual commands available. The user runs Retro and Ship separately.

## User Stories

1. As a user resuming an effort, I want Rundown to read current Issue statuses so that I can see which Issues still need work.
2. As a user who chose to skip a step, I want the checklist to cite that decision so that I can tell why the step is closed.
3. As a user resuming a waiting interview, I want its open questions to remain visible as unfinished interview work so that a scratch spec draft does not send me ahead to build.
4. As a Claude Code or Codex user, I want a whole-build command with my spec already filled in so that I can paste it as my next action.
5. As a user building selectively, I want commands for a wave or one Issue so that I can choose how much work to start.
6. As a user building several Issues, I want independent work to run together so that a slow Issue holds up only its dependents.
7. As a user waiting on a dependency, I want its dependent Issue to start as soon as all its blockers pass verification and merge so that it can run while unrelated work continues.
8. As a user whose input is needed on one Issue, I want the builder to finish independent work and report what is blocked so that I know where to intervene.
9. As a user finishing a build, I want to choose when to run Retro and Ship so that I control both handoffs.
10. As a user reviewing a session mid-build, I want the effort's Retro step to stay open so that I can review the effort again after the last build.
11. As a user finishing that last review, I want my selected sessions to count so that the next refresh recognizes completion even if I reviewed only one session.
12. As a user working outside a Git working tree, I want Ship marked `n/a` so that Rundown only offers actions I can take.

## Implementation Decisions

- **Issue planning** owns the checklist and next action. Rundown reads the Issue tracker for Issue steps. For other steps it reads the effort records owned by **Ideas and interviews**, **Spec authoring and review**, and **Review and delivery**. Use the interview status for Interview, the numbered spec for spec creation, its Reviewed date for review, and its shipped status for Ship. A build Issue's spec reference can locate a shipped spec after Ship removes the effort reference.
- Rundown cites the source of each skip. In the decision-only effort, the interview records the choice to skip writing a spec and creating build Issues. The map shows the resolved Decision tickets produced the deliverable. Together these records explain skipping spec writing, spec review, build Issue creation and a separate build. A missing spec or a finished map alone leaves the skip unproven. A waiting interview's scratch draft leaves Interview open.
- When at least one build Issue is ready, Rundown prints the **Building** module's existing `builder-spec` command as the next action. It supplies the effort's actual spec reference in both Claude Code and Codex syntax. The checklist retains the manual wave and individual Issue commands.
- `builder-spec` builds only Issues belonging to the requested spec. It starts independent ready Issues together and merges verified work one Issue at a time. After each merge, it starts dependents whose local blockers have all passed verification and merged and whose upstream Issues in other efforts are resolved.
- If an Issue needs human input or stops before a verified merge, `builder-spec` leaves it unresolved, holds its dependents, finishes independent work and reports the remaining blockers. A rerun skips resolved Issues. The command ends before Retro and Ship.
- **Review and delivery** owns the Retro completion marker. Retro writes it in the effort folder when the user finishes the review after the last build, for whichever sessions the user selected. A review while build work remains leaves the effort's Retro step open. Rundown reads the marker on refresh. For a decision-only effort whose Decision tickets delivered the work, the completed review counts without a separate build.
- Reopening a build Issue makes the previous Retro marker stale. Retro stays pending through the rebuild until the user finishes another review after the last build.
- Outside a Git working tree, Rundown marks Ship `n/a`. In the reported decision-only effort, Retro is the sole remaining action until its completion marker exists.

## Testing Decisions

Use one user-facing entry point in both hosts. Run Rundown on a fixture effort, follow the commands it prints, and refresh in a fresh session. Use the existing Claude Code and Codex skill drivers, following spec 0004's fixture-based Retro checks. Judge **Issue planning**, **Building**, and **Review and delivery** by the checklist, runnable commands, Issue outcomes and effort records.

1. Give the effort independent build Issues and a dependent Issue. In each host, paste the displayed whole-build command without editing it. Check that it targets the fixture's spec and that wave and individual commands remain available. Keep unrelated work running while the blocker verifies and merges. Check that the dependent starts after that merge and before the unrelated work finishes.
2. Have one Issue request human input. Repeat with an Issue that cannot complete its merge. In each case, check that the Issue stays open, its dependents wait, independent work finishes, and the builder reports the blocker. Resolve the cause and rerun the command. Check that the stopped Issue and its dependents finish, previously resolved Issues are skipped, and Retro and Ship remain for the user.
3. Finish a Retro while build work remains, then refresh. Retro stays open, including after the last build. Start a new Retro for just one selected session. Check that the effort marker appears only when the user finishes the review, then refresh and verify Retro is complete.
4. Reproduce the decision-only effort outside Git with a done interview, seven resolved Decision tickets, the recorded skip decision and the completed map. Refresh and check the citations for all four skipped steps, Ship marked `n/a`, and Retro as the only next action. Finish Retro and refresh again. No action remains.
5. Remove the recorded skip decision and refresh with the finished map and no spec. Verify Rundown no longer claims the user chose to skip spec writing. In a waiting interview with a scratch spec draft, verify Interview stays open. In a shipped effort, verify Rundown can recognize Ship through an Issue's spec reference after the spec's effort reference is removed.
6. Give one Issue two blockers, one local and one in another effort. Run the printed command. After the local blocker merges, check that the dependent still waits and the upstream Issue stays in its own effort. Resolve the upstream Issue there, refresh Rundown, and run the printed command. Check that the dependent now builds.
7. After a completed Retro, reopen a build Issue and refresh. Verify Retro is pending. Rebuild the Issue and refresh again. Retro stays pending until the user finishes a new review, then the next refresh shows it complete.

## Out of Scope

The interview parked no items.

## Further Notes

The regression came from the `muji-grill-plate` manual effort. Its seven Decision tickets delivered the manual. Rundown still showed six open steps and offered Interview again.
