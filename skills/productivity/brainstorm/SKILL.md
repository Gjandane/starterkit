---
name: brainstorm
description: Explore ideas by topic, pick several or dig into one. Come back any time for advice on each goal.
disable-model-invocation: true
argument-hint: "A goal, an idea, an app area or a skill"
---

Only the user picks. Write no ADRs. Glossary edits need exact-text approval.

Before Start resolve [trial prompts](../TRIALS.md#find-the-record) and recover feedback, including pastes. Follow those rules for unclear experiences and interactive choices.

Before asking or postponing follow [Settling](SETTLING.md). [Apply answers immediately](../LINKED-ANSWERS.md). Pause all proposals for an unclear overall goal or one conflicting with project rules. Otherwise pause only dependent ideas.

Recommend one choice or step (including measuring or keeping current). Weigh payoff, effort and risk. Explain why and what would change it. Leave verdicts unsuggested.

## Independent review

**Before showing any affected idea**, even a preview or tiny edit, automatically request and await review for:

- Permanent work loss (crash before Finish).
- Hard-to-undo action on a wrong result (shipping on false Paid).
- Seriously disruptive reversal (shipping stops for a day despite intact records).
- Serious harm from unintended disclosure (someone sees a private invoice).

Otherwise offer for significant effort or when review could materially change a choice between priorities. For costly uncertain gains, first run any authorized quick safe comparison. Offer only if still worthwhile. Decorative counts, quick verified rollback with intact records and equally good layouts alone need review only on request.

- **Offer once** per qualifying idea when explicitly named a finalist or picked (immediate or queued). Exploring, trying or commenting alone never qualifies. Offer alongside handoff without waiting.
- **Save** `Review: unanswered` on the idea’s line when offered. Append responses immediately. Preserve history across sessions. Silence, postponement and decline trigger neither calls nor repeat offers. Repeat “Independent review declined” beside resumed advice and trade-offs too.
- **Call once** per clearly accepted outstanding offer. With multiple offers, “yes” or “yes to review” authorizes none, even alongside a pick. Clarify which ideas before calling. Continue handoff.
- **Requests**: immediately review only named ideas each time. Completed requested Independent review replaces the unchanged idea's optional offer. Incomplete attempts leave unmade offers due. Serious risks still apply.

Use a fresh agent without inherited history. Supply only goals, priorities, constraints, alternatives, evidence and uncertainties. Ask them to use only this brief, check evidence and seek a way to satisfy both priorities. Withhold favored answers and votes until they recommend and explain. Link ordered inputs and response from the idea. Record trigger, outcome and remaining budget there. Disclose prior exposure. Label an author's second pass a self-check. Without proof report independence unverified.

Progress reports only completion. Check updates with `--progress`. Present recommendations together, explaining disagreements, trade-offs and what would change your advice. Users decide.

If unavailable or over budget, skip calling, explain why and mark incomplete. For automatic review show idea and risk with only a safe next step. Continue unrelated work. Optional review never delays handoff.

## Start

Before proposing (including resumes and retries), read root `CONSTRAINTS.md` and follow [Project rules](../interview/PROJECT-RULES.md). Given an Interview log path, run the single [pre-spec pass](PRE-SPEC-PASS.md) instead of the steps below.

1. Use the given file, folder or new `.scratch/<effort>/`. Read [ideas.md format](IDEAS-FILE.md) before saving.
2. Read existing `ideas.md` fully. Preserve picks, reviews and trials. [Reconcile](../LINKED-ANSWERS.md) before [Coming back](#coming-back).
3. Reuse answers. Ask whatever could change proposals before fixes or deeper checks. For vague requests like “Improve this screen”, briefly offer cleaner layout, keeping your place typing, investigating slow Save or another goal. Defer diagnosis, audits and benchmarks until clear. Then follow [Settling](SETTLING.md) directly for requested diagnosis, timing or supplied performance fixes. Otherwise give requested ideas immediately after one sentence combining task, outcome, check and exclusions.
4. In repos read the glossary, Architecture doc, relevant Modules' ADRs and research, in order. Use git-root `docs/agents/context-docs.md`, else root `GLOSSARY.md` and `ARCHITECTURE.md`.
5. Apply [Answers](#answers) to supplied ideas, requests and picks.

## Finding ideas

- Challenge with concrete alternatives. Consider downstream decisions, repetition, forgoing the product or demanding use. Investigate what could change the next move.
- After Start read only supporting source. Ground project facts in docs, sources read this session or finished research. Guesses say "might" or "may". Reserve "Traditionally" for standard practice. Ideas need no superiority test.
- **Inspect** [layout, behavior or uncertainty](INSPECTION.md) within scope. After one inconclusive quick check per idea, ask with options or illustrate. Show visuals on request or for hard choices. Skipped questions leave guesses.
- Show the user's ideas' shared gap or deciding question.
- **Cheaper or faster**: give ideas first. Estimate each saving from records with assumptions, otherwise name missing inputs. Slowness proves neither cause nor savings.
- **Nothing strong**: say so, list the small ideas anyway and offer another angle.

Cover each requested area and supplied idea or say why not.

## The round

Apply [Independent review](#independent-review), then [prepare trials](../TRIALS.md#prepare) automatically. Show every eligible idea, obvious ones included, strongest first per topic. Enforce scope, rules and rejection reasons.

Number consecutively across topics and rounds. Keep numbers and titles.

**Before every reply**, read [Reply](REPLY.md), save `ideas.md` and run `python "<this skill's folder>/scripts/check_walkthrough.py" "<ideas.md path>"` from the project folder. Read both reports even on exit 1. [Check](FEATURE-GROUPS.md#check) resume problems before handoff. Reread cited lines for support. Correct each bad claim, or uncite it and mark it uncertain, in file and reply. Keep every other idea. If the script cannot run, follow [Source-only reply](SOURCE-ONLY-REPLY.md).

Close with one question asking which risk or interruption they'd accept. Invite any mix of numbered picks, deeper exploration, suggestions and passes. Repeat risks with ideas. Save the reply, check with `--reply`, then send it alone.

## Answers

Handle every part this turn, including [review](#independent-review) requests, responses and finalists.

- **Pick**: immediately save explicit choices (including problems alone) as `[picked]` with fields. Put small clear picks on the spec pile. Queue bigger ones in user order. Check for due offers.
- **Dig in**: clarify which, replay the change, explain effects and uncertainties. Follow [Trials](FEATURE-GROUPS.md#trials). Return to queue and unexplored ideas.
- **Unpicked user ideas**: save `raw` with short titles and exact words, including suggestions yours sparked.
- **Preferences:** save wants and exclusions under `Preferences:` to steer later rounds. Tentative suggestions stay unpicked.
- **Pass**: save `[rejected]` with reason. A whole-round pass rejects nothing. Offer another angle or stop.
- **Park**: save `[parked]` with its wait. Exclude parked and rejected ideas from offers, picks, groups and handoffs until the user revives them.
- **More**: another round of unseen ideas.

For corrections, costs, incidental concerns or outside facts follow [Settling](SETTLING.md).

## Coming back

Before proposals repeat Start step 3. Follow [Settling](SETTLING.md) for each `Research: open`. Prioritize new requests, saving previous focus as `Return:`. Otherwise show pending trials, research waits, pause point, queue, pile, other picks and unexplored ideas. Offer the `Unresolved` choice except review offers. For picks or pending trials follow [Feature groups](FEATURE-GROUPS.md), including older files.

## Ending

End only on satisfaction, immediate interview or spec request, or stopping. Naming something for interview picks it.

- **Satisfied, interview now or "spec it now"**: give [Final advice](FEATURE-GROUPS.md#final-advice), even without picks.
- **Stopping**: save outstanding questions first. Write `none` under `## Picked` only without picks or pending trials. End with the trial prompt or `/starterkit:brainstorm <effort folder>` (Codex `$starterkit:brainstorm`).
