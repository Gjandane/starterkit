Status: shipped
Reviewed: 2026-11-30

# Brainstorm discovery

## Problem Statement

A developer can finish an interview, build exactly what they asked for, and only then see what a user needed. In the roulette app, a player could screenshot a list of wins. A player who won the same prize three times still had to work out how many they could claim. A list of feature suggestions gives the developer little reason to revisit that moment unless it explains who benefits and what the change would cost.

## Solution

Walk through what someone would do with a rough idea, working app, or skill. Pitch the strongest overlooked need first and recommend whether to address it in the first build. The developer can try an idea, choose related picks for one Feature group, or pass. Each selected group gets its own interview effort, spec, and build Issues. The discovery map keeps the other groups available while one moves ahead.

## User Stories

1. As a developer with a rough idea, I want to hear where a user might get stuck, so that I can choose what belongs in the first build.
2. As an app maintainer, I want brainstorm to trace the area I name, so that I can weigh a proposed change against what users can do there today.
3. As a maintainer asking for an open-ended audit, I want brainstorm to survey the main user journeys, so that I can find a need I did not know to ask about.
4. As a skill author, I want brainstorm to follow an input through the output and handoff, so that I can see where the next step fails the user.
5. As a developer weighing a pitch, I want to know who needs it, when, what they gain, and what it takes to build, so that I can judge whether it earns its cost.
6. As a developer choosing among pitches, I want a short ranked set I can pick from, explore, pass on, or extend, so that I control how far discovery goes.
7. As a developer unsure about one pitch, I want to try a prototype and record my verdict, so that I can make the choice before committing to a build.
8. As a developer selecting several ideas, I want to group them by user outcome and see dependencies, so that I can plan and ship each group separately.
9. As a developer working across sessions, I want to resume the pending question or prototype verdict and see the next available group, so that I can continue or switch deliberately.
10. As a developer finishing an interview, I want one more look at a specific need it uncovered, so that I can consider it before writing the spec.
11. As a developer accepting a late pick, I want to revisit only decisions it affects or start a separate group, so that settled work stays usable.
12. As a developer passing on all late pitches, I want my finished interview ready for spec, so that exploring costs me no repeat interview.
13. As a developer shipping one group, I want to find the remaining groups afterward, so that I can finish the larger effort.
14. As a developer returning to an older single-pick ideas file, I want to continue from my pick, so that I can use the new workflow with work already underway.

## Implementation Decisions

- **Ideas and interviews** owns discovery and the interview handoff. For a new idea, walk through plausible use. For a named area of an app, trace that area in source. For an open audit, survey the main journeys. For a skill, follow its input, output, and handoff. Cite the observed behavior behind each audit pitch and distinguish it from the proposed change.
- Pitch candidate features and improvements to UX or logic. Lead with the strongest pitch and present up to three at a time. Name the user, the moment of need, the payoff, and the added work. Recommend what belongs in the first build and explain why. Let the user pick, explore, ask for more, or pass. The interview settles the specifics of accepted picks.
- Keep the resumable map in `ideas.md`. A Feature group holds picks serving one user outcome. Record dependencies, open questions, the active group, and each selected group's interview effort. Several interview sessions can settle one group's log. On resume, show the active group's pending prototype verdict or interview question and the next available group. Allow switching. Read an existing single-pick file as one group.
- When trying a pitch could change the user's choice, brainstorm offers an optional prototype through **Investigation**, even for a single pitch. Save the question and prototype link with the pitch in the map so the user can resume before choosing a group. Record the user's verdict there. Passing closes the pending verdict without starting an interview effort. This handoff works before a build Issue exists.
- The user can start brainstorm directly before interview or between interview and spec. When an interview uncovers a specific unexplored need, name it and offer one pre-spec discovery pass. A pick for the current outcome reopens only affected questions. Once those questions settle, hand off directly to spec. A distinct outcome can start another group's interview. If the user passes on every pitch, the completed log stays ready for spec.
- A dependent Feature group answers every interview question it can. When only upstream questions remain and the developer confirms the rest, the log takes `Status: waiting`. Draft an unnumbered `.scratch/<effort>/spec-draft.md` with each waiting question and its upstream log under `## Waiting on`. Once those answers settle and the interview finishes, use the draft to write and index the numbered spec, then remove the draft.
- A build Issue depends only on the upstream Issues that deliver behavior it uses. A local cross-effort blocker is a ticket path. Rundown shows that path and skips the blocked step when choosing the next command. The upstream Issue stays in its own effort's waves. Independent Issues can start before the upstream group ships.
- **Spec authoring and review** uses the finished group log to finalize one numbered spec through `to-spec`. The pre-spec pass belongs at the interview handoff. The existing `review-spec` route can still reopen a question after drafting.
- **Issue planning** offers `wayfinder` for decisions spanning several sessions. Its map and child Decision tickets track unresolved decisions. For build planning, `to-tickets` takes each group's spec and publishes that group's build Issues in its effort.
- **Review and delivery** keeps unfinished groups and their pending work reachable from the discovery map when `ship` cleans up a completed effort. This also applies when the shipped group used the original brainstorm folder.
- **Setup and navigation** updates the `guide` Flow map with both discovery entry points, the optional prototype, and the route from a selected group to its interview, spec, and Issues.

## Testing Decisions

Use one test seam across these Modules: run the public skill commands and inspect what the user sees and can resume. **Plugin tooling** provides the existing Claude Code and Codex skill drivers. The fixture walkthroughs in spec 0004 provide prior art for one-turn runs and fresh-session checks.

1. Start separate runs with a bare idea, an existing app, and an existing skill. Withhold the hoped-for improvement. Check whether the strongest pitch identifies a plausible overlooked need, explains why the payoff warrants the work, and helps the user choose a first build. Accept any pitch that meets those criteria. Check the three-pitch limit and exercise pick, explore, more, and pass.
2. Audit a named app area and repeat with an open brief. Check each pitch's cited behavior against the source and the scope the user gave. In the skill audit, follow a sample input through its output to the next step and check the pitch against that handoff.
3. Start with a single pitch the user needs to try before choosing. Verify brainstorm offers a prototype before the user asks. Accept the offer, then resume in a fresh session with no group selected. Check that the map shows the question and opens the prototype. Record the verdict, pick the pitch, and start the first group's interview. In a separate run, pass after trying the prototype and verify that the map records the verdict and no interview effort starts.
4. Continue the interview from test 3 using its recorded verdict. Let the interview reveal a specific need. Check that the invitation names it and offers one discovery pass. During that pass, pick a related idea for the first group and a distinct outcome for a second group. Verify both related picks appear in the first group's log and only affected questions reopen. Settle those questions and check that the handoff goes directly to spec. Check the group dependencies, switch to the second group, and pause its interview at an open question. In a separate pass-all case, go directly from the completed interview to spec.
5. Using the two groups from test 4, take the first group through spec and build Issues. Verify one spec covers both related picks and its build Issues cover both in the same effort. Ship the first group from the original effort. From a fresh session, find the second group, resume its pending question, and take it through its own spec and build Issues in its own effort. Separately, resume a pre-upgrade single-pick file and follow its pick into interview.

6. Give group B one question that needs an open decision in group A and one that B can answer now. Start B's interview and draft, answer the independent question, and leave the dependent question open. Settle A's decision, finish B's interview, and finalize B's spec before A implements the behavior. Plan two B Issues, one independent and one that uses A's behavior. Check that the first can start immediately and the second can start once A implements that behavior, even if A still has other work to ship.

## Out of Scope

The interview parked no items.

## Further Notes

This standalone spec covers the Starterkit brainstorm upgrade. The roulette app supplies a case study. Grouping duplicate prizes raises a claim-count question because delivery is tracked per win. Selling an unwanted win toward a chosen prize would add a player action. Either can illustrate a pitch. The acceptance test withholds both suggestions.
