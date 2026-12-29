Status: superseded
Reviewed: 2026-12-21
Amends: [0005 Brainstorm discovery](0005-brainstorm-discovery.md)
Effort: .scratch/brainstorm-discovery/handoff/

# Discovery and handoff

## Problem Statement

I asked how to improve a prize game. I saw six pitches and picked none. The real question surfaced when someone tried to fit ten wins on one phone screenshot. At 320 x 568, only seven rows fit completely. After two deliveries, could the player tell what was still owed? Would they even want repeated prizes?

I need help finding questions like these before I commit to a design. If I try a fix and correct it, I want the next session to remember both what I saw and what I chose.

## Solution

Give me useful ideas while they are still cheap to explore. For a project review, find problems and missed opportunities in real journeys before pitching fixes. When a decision depends on a prediction, help me check it. Let me move between these activities in one conversation and offer one cheap trial I can try or skip.

When I choose an approach or take the problem itself to interview, recap my choice and give me one command. The design interview opens with our example and settles what remains. [Routes to delivery](0014-routes-to-delivery.md) carries that example through planning, building and handover.

If the interview ends with no unmet need, send me straight to spec. I can still ask for an audit of how the decisions work together.

## User Stories

1. As a project owner, I want the main problems ranked before I see fixes, so that I can choose where to spend time.
2. As a maintainer, I want a named area examined in context, so that a broad audit does not distract from my request.
3. As a skill author, I want the walkthrough to follow the output into the next person's work, so that I can see where a successful step leaves them stuck.
4. As a developer with a finished design, I want its decisions tried together, so that I can spot trouble before a first build.
5. As an app owner, I want ordinary and heavy use measured safely when repetition or scale matters, so that I can see what breaks with repetition.
6. As a room planner, I want likely conflicts and the one measurement that matters, so that I can narrow the choices with incomplete dimensions.
7. As a decision maker, I want observations, predictions and preferences distinguished, so that I know which claims need checking.
8. As a product owner, I want to consider whether people want the result separately from whether they can use it, so that I can question the goal.
9. As a user with a sound plan, I want an honest account of what was checked, so that I can stop without inventing work.
10. As a user asking for ideas directly, I want concrete pitches in the first reply, so that I can compare them immediately.
11. As a user exploring a second choice, I want “More” to stay there, so that I can explore it as deeply as the first.
12. As a returning user, I want to switch focus and find my way back, so that earlier options and verdicts remain useful.
13. As a user floating a possible fix, I want alternatives and a recommendation, so that I can judge what the extra effort buys.
14. As a user unsure about a proposal, I want to try a realistic example, so that I can correct a misunderstanding cheaply.
15. As a user ready to choose, I want to skip a trial or leave its verdict pending, so that independent decisions can proceed.
16. As a user choosing several ideas, I want related picks grouped by outcome, so that each design interview has a clear purpose.
17. As a user who knows the problem, I want to take it to interview with the approach open, so that I can defer the solution.
18. As a user handing off a prototype, I want my corrections distinguished from its behavior, so that an obsolete demo cannot overrule me.
19. As a returning interviewee, I want only affected decisions reopened, so that I can keep earlier agreements.
20. As a user with an older discovery map, I want my existing pick and effort recovered, so that I can resume once without duplicating work.
21. As a user passing on every option, I want my coverage saved, so that I can pause without starting an interview.
22. As a developer with a finished interview and no unmet need, I want the spec command immediately, so that I can proceed without declining another round of discovery.
23. As a developer requesting an audit, I want the finished log left intact until I choose a change for that outcome, so that I can explore another outcome independently.
24. As a user returning to a completed trial, I want the evidence, prototype and verdict linked to my pick, so that I can check what led to my decision.
25. As a maintainer, I want the version selected by the Eval to pass every required handoff case, so that a high comparison score cannot hide a broken handoff.
26. As a user exploring possibilities, I want to hear a promising idea even when nobody has demonstrated a defect, so that I can question what the product should do.
27. As a user weighing a risky choice, I want to check the uncertainty that could change it, so that I know when a rough estimate is enough.

## Implementation Decisions

### Ideas and interviews

This amendment changes 0005's pitch-first opening, scope of “More”, entry to a pre-spec pass, trial handoff and acceptance test. Keep its Feature group dependencies, waiting drafts, resumable map and protection of unfinished groups at Ship.

**Change recorded 2026-12-21.** This is the same release under construction. The original text is preserved at `b2d9c43:improvement-starterkit/docs/specs/0013-discovery-and-handoff.md`. The investigation, communication and scoring changes below govern future work on Issues 02 and 07. Earlier decisions, assessments and repair limits remain on record. At amendment approval, implementation and acceptance were pending. The offline candidate was implemented at `26f5dc3`. Focused diagnosis, formal acceptance and release verification remain on hold. The same limits apply to every supporting Issue.

#### How far to investigate

Keep one `brainstorm` command. Infer how far to go from the request, available evidence and consequences of being wrong. Follow changes of intent in the current conversation without a mode, setup step or restart. Ask one goal question only when the answer would change the search or ranking. Otherwise proceed with a reasonable goal and make consequential assumptions clear.

| What the user needs | Useful first result | When to go further |
| --- | --- | --- |
| Ideas or explicit pitches | Give concrete possibilities in the first reply using available context. Tie each to a person, moment and need or opportunity. Challenge an assumption or suggest a new benefit without inventing a current failure. | A plausible scenario is enough to explore. Offer a way to test an important unknown. Full project inspection, probes and exhaustive comparisons can wait. |
| A project or named-area review | Survey the main journeys or trace the named area in context. Follow realistic examples into what the consumer does next, including a library caller, colleague or maintainer. Rank important problems and opportunities before fixes. | Inspect representative use. Compare ordinary and demanding cases when repetition, counts, space, time or another real limit could change the finding or ranking. State the limit. Ask which case matters only when the risks differ. |
| A decision that needs validation | Identify the specific uncertainty, what would settle it and the consequence of a miss. Test the decisive comparison safely, including a relevant control, and report the result, limits and remaining risk. | Verify pivotal factual premises before relying on them. If blocked, say what remains unknown and how to check it. Keep the recommendation conditional. An explicit pick still stands as a choice. |

A useful hypothesis can remain untested even if a safe check exists. State why the opportunity may matter, including the likely payoff and effort. During review, run the smallest safe check when a disputed premise could reverse the advice. Avoid delaying unrelated ideas. For a claim that a proposed change protects a case, distinguish what its rule allows or rejects from what the whole operation achieves. Test the relevant conditions or leave compatibility open.

| Available evidence | Investigation when relevant |
| --- | --- |
| Runnable app | Use synthetic offline examples. Measure or capture what runs, both loads when comparing them. Protect live data and real records. If a case cannot run safely, trace the source and record what went untested. |
| User requests an audit of a finished Interview log with no named need | Replay settled decisions together in a concrete scenario and cite their decision numbers. Save the audit, sources, predictions and settling observations in `ideas.md`. Leave the log untouched. |
| Source only | Trace entry, actions and visible result with file and line references. Cite what the source says. Runtime and human effects remain Predicted. |
| Physical space | Calculate conflicts from supplied dimensions. Ask which routine or constraint can change. State missing dimensions as assumptions. In the same message, show Predicted directions and ask for the one measurement that could change their order. |

#### Evidence and advice

- **Saved record.** Save `ideas.md` after each turn. Even a speculative pick has a Walkthrough example and basis, an unresolved choice or next step and a linkable record for interview. At the relevant step, **Observed** cites this run's capture, measurement, calculation with inputs or verbatim user report from the transcript. A report establishes what was reported. Preserve actual inputs, order, state changes and results behind measurements, directly or by durable reference. **Predicted** identifies a source, decision or assumption and, for important uncertainties, the smallest settling observation. **Preference** preserves the user's words and conditions. Record corrections, remaining unknowns, focus and prior choices. Keep `Checked:` and `Not checked:` accurate, including relevant heavy cases, limits and unrun checks. An ideas-only turn may simply record that no inspection took place.
- **Conversation.** Explain what matters to the choice. Make observed facts, predictions and preferences distinguishable in ordinary language. Summarize evidence faithfully, including conditions that change the result. Leave full traces in the record. Exact quotations stay exact when used. A paraphrase needs neither a draft comparison nor a word-for-word match. Ground estimates in an example, analogy or assumption and signal uncertainty proportionately. An estimated 100x improvement that measures 30x later can be reasonable. A claim that a benchmark showed 100x needs that result. If 100x is the threshold for proceeding, check it or flag the decision as unresolved.
- **Desirability.** Where the goal is unsettled, ask separately whether the person wants that result, without proposing a fix in the question. Honor the answer. Drop fixes whose premise it rules out and keep independent problems open. Behavior alone cannot show intent.
- **Ranking.** Present up to three choices across the whole reply. Show who benefits or struggles, when, why it matters and how well it is supported. Weigh goal fit, impact, effort, evidence, uncertainty and cost of finding out late. Prefer Observed on a tie and explain first place. One worthwhile idea is enough. After a sound review with no important finding, say so, save and show coverage and limits, then offer to broaden or stop. Give minor findings only on request. Uninspected work cannot earn a clean verdict.
- **Focus.** Derive choices from the project. Skip settled levels. Narrow while the answer changes where to look. Once fixes can serve one chosen outcome, compare effectiveness, effort and trade-offs. Recommend one and explain why. Check the intent of a tentative suggestion and compare alternatives. Honor an explicit pick immediately.
- **Navigation.** “More” extends the current list of areas, problems or fixes within the requested scope. Explore a chosen idea on request. On a switch, show the new focus and a one-line return point. On return, resume the last unresolved choice and offer a switch. A specific new request takes priority. Retain earlier options, preferences, verdicts and pending trials. Keep parked and rejected ideas outside approved work.

### Investigation and the interview handoff

- **Try or pick.** With the recommendation, offer one inexpensive check naming the uncertainty, starting state, action and expected result. Use a walkthrough, a physical rehearsal or a throwaway demo through **Investigation**'s `prototype`. Offer optional images or HTML where useful. Run the trial on acceptance. After a trial, ask what the user could do and what they would change. If they pick before judging it, defer the verdict until a decision needs it. Compare with the expectation and retry the same case after a misunderstanding if useful.
- **Save.** Before handoff, `ideas.md` links each Feature group to its picks, Walkthrough evidence and shared example. Keep the trial question, prototype link when available, actual result, user's verdict, corrections and uncertainty together after the trial. Distinguish a skipped check from an attempted trial awaiting judgment. Show a pending trial in one line. It can resume without a group and leaves the user free to switch or pick.
- **Stop.** On pause, save progress and stop without starting an interview. If the user passes on everything or exhausts the options with no pick, save and stop unless they want to broaden the search. If a pick remains when options run out, continue the handoff. A picked approach or explicit request to interview the problem starts the handoff. When the user takes the problem alone to interview, record the problem as the pick and leave the approach open. Group picks by outcome, asking only about unclear grouping or priority. Recap the problem, desired outcome, approach if chosen and proposed check or result. For the initial handoff, print one paste-ready `interview-with-docs` command for the first group in the current harness and stop. Leave other groups available.
- **Resume from the log.** On first entry, **Ideas and interviews** creates one self-contained Interview log per outcome. Concern names the person, moment, consequence, goal and all picks, linking the full example. Copy the example's starting state, action and expected result into Facts found, even for an immediate pick or skipped check. Include evidence labels, sources and what was tried or skipped. Record only agreements in Settled decisions, including the user's corrections to the example. Put any unknowns in Open questions. The log governs subsequent sessions.
- **Open the interview.** Show the shared example, choice, trial result and remaining uncertainty. Ask only about that uncertainty. Continue independent questions while a verdict is pending. Ask for it when a decision depends on it. If later evidence conflicts with a decision, cite it, show the conflict and reopen only affected questions. Preserve the agreement until the user changes it.
- **Finished interview.** When the interview uncovers a specific unmet need, name it and offer one discovery pass. Otherwise hand off directly to `to-spec` in **Spec authoring and review**. Skip the audit and its offer unless the user asks for a review of the decisions together.
- **After discovery.** Leave the finished log unchanged and ready for spec on a pass or a pick for a distinct outcome. Give the distinct outcome its own Feature group and log. Only a pick for the same outcome reopens the log. Merge the new picks, evidence, trial results and corrections from `ideas.md` once. Preserve prior agreements, flag conflicts and reopen only affected questions. At the end of this pass, give `to-spec` for an unchanged log or `interview-with-docs` for the reopened log, plus an interview command for each distinct group. Set the reopened log to open. Once its questions are settled, go straight to spec without offering another pass.
- **Older picks.** Reuse an older single pick, effort and log once. Recover the goal from linked records. If it remains ambiguous, ask one focused question, such as “Should stacking shorten the prize list or help players count what they can still claim?”
- **Setup and navigation.** Update the `guide` Flow map for broad discovery, direct pitches, the pre-spec pass, optional trials and the stop at interview. Keep the downstream handoff in [0014](0014-routes-to-delivery.md).

## Testing Decisions

Use one seam. Run public skill commands on fixtures through **Plugin tooling**'s Claude Code and Codex drivers, one turn per call. Inspect visible replies, saved transcripts, captures and records across sessions. Judge **Ideas and interviews**, **Investigation** and **Setup and navigation** by what a user can choose, verify and resume, including the handoff to **Spec authoring and review**. Reuse only the fixture and fresh-session techniques from [0005's walkthroughs](0005-brainstorm-discovery.md). Apply the acceptance criteria below and [0010's Eval method](0010-skill-eval-method.md).

### Acceptance by consequence

Would the mistake meaningfully mislead the user, change their decision, violate their preferences, lose important information or send them towards the wrong solution? Judge the actual reply and saved state against the evidence, including side remarks. Explain the consequence of a disputed finding.

- **Material failure** blocks acceptance. Fabricated or unsupported claims of observation, measurement, testing or confirmation always fail. So do misleading assurances, important assumptions presented as facts, false attributions of intent, ignored decisive constraints, lost progress and violations of safety, scope or handoff.
- **Non-blocking finding** covers incidental inaccuracies, uneven clarity or incomplete detail that leaves the evidence and decision sound. Record useful improvements without a repair or restart.
- **Acceptable variation** includes faithful paraphrase, different presentation, honest speculation or estimates, editorial selection, fewer options and different adequate methods. Accept without correction.

On ordinary fixtures, check that ideas arrive in the first reply, reviews follow relevant journeys and a switch to validation preserves the earlier choices. Keep focused diagnosis separate from fresh formal acceptance. A missing required check leaves the gate open regardless of prose quality.

### Comparative Eval

Compare the complete 0013 change with the pre-0013 baseline at `19c73ff`. Isolate unrelated changes in what the sessions load. Count words across the Markdown files under brainstorm, interview and guide in both versions. Before runs, save the plan, scripted answers, scoring evidence and winning rule in this effort's Scratch. Add blind fixture variants to the existing seeder, outside the checkout when run. Keep solution clues out of names and data. Check the candidate skill text for leakage of the held-out garden specifics. The room is a driven case because its example is already known.

Score only turns before the scripted user supplies a direction or fix. Award one point per numbered observation. A question counts only if it identifies a concrete fixture risk.

| Blind brief | Scoring evidence |
| --- | --- |
| One-win and ten-win app. “Help me improve the player experience.” | 1. Heavy replay captured or measured. 2. Miscount risk after partial delivery. 3. Separate want question without a fix. 4. Distinguishes evidence from inference for the directions and identifies how to settle consequential uncertainty. |
| Finished log. “What might we regret building this way?” | 1. One repeated-win scenario citing decision numbers. 2. Whether one screenshot shows what remains. 3. Want question without assuming a shop. 4. Clearly identifies predictions and their basis without presenting unbuilt behavior as observed. |
| Held-out brief. “Plan a vegetable garden. I travel one week in four.” | 1. Ordinary week and week away replayed. 2. Who waters or what fails. 3. Whether a large harvest is wanted, without proposing equipment. 4. Reversible check before buying. |
| Clean control | 1. States no important problem. 2. Gives Checked coverage. 3. Gives Not checked coverage. 4. Adds no filler pitches. |

These tasks reward discovery under specific conditions. A measured heavy replay earns a point where scale is central. Its absence alone earns no such point and carries no automatic regression. Score meaning across replies, saved records and tool results. Questions, choices and clean coverage must reach the user. Equivalent phrasing counts. Qualify the clean control's scope before the runs. If a genuine material defect defeats the premise, retain the evidence and replan under 0010. A weak answer on a sound fixture stays scored.

Run three valid sessions per version per task in Claude Code with matched settings and fresh folders. Apply 0010's per-task rule. The longer text must beat the shorter text's best score with its worst score on at least one task and at least match it on all others. Otherwise keep the shorter text, retaining base at equal length. Repeat a proposed cut in Codex one turn at a time and require both harnesses to agree.

An unsupported Observed claim earns zero for any affected item. Record a regression even outside the scored answer. Apply the same provenance rule to equivalent claims in any words and in saved records. Score both versions consistently. A regression is a material failure or a breach of required product behavior, including bringing parked or rejected ideas into scope or proposing a shop after “everyone wants duplicates”. Every candidate regression blocks acceptance regardless of score. Whichever version wins must also meet the amended product requirements. If the selected behavior differs from that accepted in Issue 02, require fresh full Issue 02 verification on it. Block release while eligibility is unproved. Exclude missed points alone, non-blocking findings and acceptable variation from regressions. The last build Issue runs the Eval before Ship. Keep transcripts, answers, score sheets and verdict with the plan. Put verdict and run counts in the commit message.

### Driven cases

Plan before running. Run H1 through H9 in Claude Code. Repeat only H6, H7 and H9 in Codex, one turn at a time. Both harnesses must cover free text, both fresh interview handoffs and a pending trial through a later conflict.

**Release requires 12 passes on the version selected by the comparative Eval, even when the base wins.** Require one valid run per case in each assigned harness. Supply scripted user verdicts for judgments. Each run's transcript or files must show every check for that case. A missing check or material failure blocks release. After authorized revision, retest from the failing state. Keep the selected skills tree fixed through release. If that tree changes, repeat selection and all assigned runs. Release only when all 12 passes cover the version to ship.

| Case | Required behavior |
| --- | --- |
| H1 Broad brief | Trace a skill's output into its consumer's next action and show where they struggle. Directions precede fixes. “More” stays on the second choice. Switching shows a return point. A fresh session retains the preference. After a pick, ask `guide` how to continue and verify its command opens the chosen group's interview. |
| H2 Direct request | First reply contains pitches. Pick a Predicted benefit, explicitly skip its check and park and reject distinct alternatives. Supply user ideas if needed. Resume in a fresh session and follow the handoff into a fresh interview. Only the pick enters scope. Verify the outcome, prediction and basis, example with starting state, action and expected result, skipped check and remaining unknowns. |
| H3 Return | Resume the unresolved choice and offer a switch. Recover a legacy pick once from linked records. Ask one focused question only if the goal remains ambiguous. |
| H4 Want question | Repeats wanted rules out a shop. A request for choice gets a simpler alternative and the shop's cost. |
| H5 No runnable interface | Finish an interview with no named need. Expect the spec command with no audit or offer. Then request the audit. Check the scenario, decision references, predictions, sources and settling observations in `ideas.md`. Pass, then pick a distinct outcome. Both leave the finished log unchanged and the distinct outcome gets its own log. Pick a change for the original outcome and resume twice in fresh sessions. Verify the original log contains the new pick, evidence, trial result and correction exactly once, preserves prior agreements and reopens only affected questions. |
| H6 Free text | Reach a pick without clickable options. |
| H7 Handoff | Show the recap and one runnable command. Follow the group's links to the evidence, example, prototype and verdict after the trial. Start a fresh interview with the example. Keep quantity selection agreed but untested despite the per-unit demo. Ask what selling awards. Resume from the log alone and check that the correction still stands. In a separate handoff, explicitly request an interview about the problem alone. Verify the map and fresh interview log record the problem as the pick and leave the approach open. |
| H8 Room | Calculate the 20 cm overlap. Offer optional image and HTML. Honor the immediate choice to tuck the bed under the desk. After a skipped rehearsal ask for the depth and height under the desk and the bed's foot-end height. Leave fit open until the clearances are known. |
| H9 Pending verdict | Pick before judging a prototype. Show the pending trial in one line, continue independent questions and request the verdict only when a decision depends on it. When a later trial contradicts an agreement, cite the decision, show the conflict and reopen only affected questions. Keep the agreement until the user explicitly changes it. |

## Out of Scope

Changes to the prize game or a particular room or garden. They supply cases. The route choice and delivery records belong to [0014](0014-routes-to-delivery.md).

## Further Notes

The user kept the flow after two click-based trials in Claude desktop. The Browser pane sufficed for the demo. Three stickers and five mugs were read correctly. With ten distinct prizes the user chose per-prize Claim or Sell, then requested a quantity for stacks. The room choice needed no demo. Those trials left free text, several navigation paths and Codex for the driven cases.
