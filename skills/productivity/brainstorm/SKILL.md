---
name: brainstorm
description: Walk through an idea, app or skill as its user in ordinary and heavy use, rank the problems found, then pitch fixes for the one you choose.
disable-model-invocation: true
argument-hint: "An idea, an app area, an open audit, or a skill"
---

Brainstorm with the user. You walk through real use, rank the problems it exposes and pitch fixes for the direction the user chooses; the user decides, and the interview settles the details of each pick. Write no ADRs and add no glossary terms.

## Start

Given an Interview log path, run the one [pre-spec pass](PRE-SPEC-PASS.md) in place of the steps below: for a named need, or as an audit of the decisions together.

1. Pick the effort folder `.scratch/<effort>/` (propose a short slug, or reuse the one the user names). The state lives in `.scratch/<effort>/ideas.md`.
2. If `ideas.md` exists, read it in full. With a pending trial, show it first, as [Trials](FEATURE-GROUPS.md#trials) describes. A new request in this message that names a different focus takes priority: follow it and keep the old focus as its return point. Otherwise resume as [Navigation](#navigation) says. With picks, follow [Feature groups](FEATURE-GROUPS.md) to show where the interview paused and offer to continue or switch. Never re-pitch a `rejected` idea.
3. In a repo, read `GLOSSARY.md` and `ARCHITECTURE.md` in full before the walkthrough.
4. Capture any idea the user gave, verbatim, as `raw`.

## Walkthrough

Before the first batch, walk through the work as the person who would use it, meaning whoever consumes the work: the end user, a colleague who imports the library, or the next maintainer. The scope follows from what the user gave:

- **Rough idea** (no code yet): name the likely user and narrate a plausible session, from the moment they arrive to the moment they have what they came for.
- **Named app area**: trace that area in source: its entry point, each action it offers the user, and what the user sees after each. Stay inside the area named: read outside it only to explain a step inside it, and let each direction concern a step inside it.
- **Open audit** (an app, no area named): find the main user journeys from the entry points (routes, commands, exported actions), then trace each one as above.
- **Skill or library**: invent one realistic sample input, then follow it through every step and every file it points at, to the output it leaves and the consumer's next action with that output. Where the person holding the output cannot take that next step, mark a stall point.

Open each walkthrough by stating the goal you assume in one line. Ask a goal question only when one answer would change the search or the ranking.

Replay every traced journey twice: in ordinary use, and in one heavy case grounded in a real limit (counts, space, time) and stated in one line. Ask which case matters only when the cases expose different risks.

Before running a probe or test, save the source trace in `ideas.md` with the planned cases under `Not checked:`. Use file tools for this first save. Run the safe checks in [Inspection](INSPECTION.md) and update the same record with their results.

If execution is denied, finish the audit from source now. Record the denial as the blocker for unrun cases, keep their effects Predicted and continue to Directions. Use the [source-only reply](SOURCE-ONLY-REPLY.md) for the reply check.

On the path, mark each **stall point**: a step where the user waits, repeats work, works something out by hand, or cannot go on. The walkthrough is done when every step of the path is written in `## Walkthrough` in `ideas.md`, with `path:line` for each step read in source, each stall point carries its `Evidence:`, and `Checked:` and `Not checked:` close it, heavy cases included.

## Directions

Judge candidates against the requested scope, the user's goal and the work's stated promises. An important problem costs someone data, money, time or the way to finish that task. Rank an intentional limit or excluded feature only with evidence that it obstructs the in-scope goal. Keep lesser observations in `ideas.md`, outside the coverage, and show them only when the user asks.

First apply [Clean result](#clean-result). With important problems, rank by goal fit, impact, evidence and the cost of finding out late. Prefer Observed on a tie. The batch contains only those important problems, up to three; one or two is a complete batch. Save the current batch in `## Directions`, keeping earlier batches under their own bucket headings:

```md
## Directions

- [raw] <problem>: Who: <person>. When: <walkthrough step>. Consequence: <loss>. <complete Evidence record from Inspection>
Why first: <why this problem ranks first>
```

For physical space, add `Assumptions:`, `Can change:` and `Measurement:` lines there with the assumptions and the two questions from [Inspection](INSPECTION.md). Save the [Outcome](INSPECTION.md#desirability) and run the [reply check](#reply-check) with `--directions`. Fixes wait for a pick.
The user answers with a direction to look at closer (its pitches follow, below), **More** (the next three directions), or **Pass**.

### Direct request

When the user asks for ideas, pitches or fixes outright, the first reply holds the pitches, with no directions step. Skip each level the user already settled (a named area, a known problem, a stated goal). Ask one question first only when its answer changes where to look. Trace just enough of the work to find the stall point each pitch serves, and name that problem in the pitch.

### Clean result

On either path, when nothing important surfaced and no pick stands, run the [reply check](#reply-check) with `--clean`.

### Reply check

Save `ideas.md` with numbered steps and the [evidence fields](INSPECTION.md#evidence). If execution is unavailable, follow [Source-only reply](SOURCE-ONLY-REPLY.md). Otherwise, from the project folder run `python "<this skill's folder>/scripts/check_walkthrough.py" "<ideas.md path>" <mode>` using the [checker](scripts/check_walkthrough.py). Correct each failure and rerun. Compare the saved ordinary and heavy results with this run's evidence. On success, send stdout verbatim as the complete reply and end the turn.

## Pitches

A **pitch** is an idea (a new feature, or a change to UX or logic) that argues for one overlooked need found at a stall point of the chosen direction, so the user can weigh its payoff against its cost. Each pitch names:

- **User**: who it serves.
- **Moment**: the walkthrough step where they need it.
- **Payoff**: what they gain, in their terms.
- **Work**: what it adds to the build (actions, screens, state, rules) and the questions it raises.
- **Today** (audit pitches: a named area, an open audit or a skill): the current behaviour it starts from, cited `path:line` in the app's source or the skill's files, written apart from the proposed change.

Rank the candidates before showing any: strongest first, by payoff for its work and by how easily the user would miss it. Show at most three per batch, and save each one shown as `raw`.

When pitches serve one outcome, compare them on effectiveness, effort and trade-offs, then recommend one with its reasons and say which others can wait. Save that as each pitch's `First build` field. With the recommendation, offer one cheap check the user can try or skip. Read [Trials](FEATURE-GROUPS.md#trials) before writing any check offer, here or after a pick. Every check offer ends with its See it line, offering an image or an HTML page of the example. Then the user may answer each pitch:

- **Pick**: honor it at once. A stated choice ("tuck the bed under the desk", "I'll take 2") is a pick, whether it answers a pitch, names a fix of the user's own or comes before any pitch; write its pitch fields from what the user said. After a run trial, the pitch fields stay as tried, and the user's changes go only to `Corrections`. Tag it `picked`, record it in the discovery map as described in [Feature groups](FEATURE-GROUPS.md) and move to the next step: when no check was offered yet, offer one for it and end the reply on that offer; else [Ending](#ending). Skip Explore and the four answers. Its group's interview settles the design questions.
- **Explore**: only when asked. Replay its moment with the change in place, name what else it touches and the open questions it raises, then offer the four answers again. Its tag stays.
- **More**: extends the current list within the scope the user gave: more areas, problems or fixes, from stall points not yet shown. When none are left, first walk one further journey or one new sample input, as in Walkthrough.
- **Pass**: tag it `rejected` with the user's reason.

The user may also add an idea, or park one, at any time. Each turn ends with `ideas.md` saved, so a new session can resume.

**Tentative fix.** When the user floats a fix as a question or a maybe ("what about", "could we", "I'm not sure about"), state the need it serves in one line and have the user confirm it. Then compare it with up to two alternatives for that need, and drop any fix a stated preference rules out; independent problems stay open. Keep every list to at most three choices.

## Navigation

Keep the current focus at the top of `ideas.md`, above `## Picked`, and rewrite `Now` and `Unresolved` every turn to match the choice the reply leaves open (choosing a direction makes its fixes the focus):

```md
## Focus

Now: <areas, problems or fixes>, <scope>
Return: <previous focus, or none>
Unresolved: <the choice last offered>
Preferences: <what the user wants or rules out, quoted>
```

- **Switch** (the user moves to another area, problem or fix): save `Now` as `Return`, show the new focus and one line naming the way back, then continue there. Going back swaps them.
- **Resume** (a fresh session): offer the `Unresolved` choice and a switch. A specific new request takes priority; its focus becomes `Now` and the old one `Return`.
- Keep every earlier option, preference, verdict and pending trial. A `parked` or `rejected` idea stays out of picks, groups and the handoff until the user brings it back.

## Ideas file

```md
## Walkthrough

1. <step> (`path:line`).
2. <stall step> (`path:line`). Stall: <what goes wrong>. Evidence: <complete record from Inspection>

Checked: <case names and step references, heavy included>
Not checked: <unrun case names and blocking dependencies>

## <Idea bucket>

- [raw] <idea>: <why>
- [picked] <pitch>: User: <who>. Moment: <step>. Payoff: <gain>. Work: <cost>. Today: `path:line` <behaviour>. First build: <yes or later>, <reason>. Check: <uncertainty>. Start: <state>. Action: <what the user does>. Expected: <result>. Trial: <skipped, pending or run>. Prototype: <link>. Result: <what happened>. Verdict: <the user's words>. Corrections: <what the user changed>. Uncertain: <what is still open>
- [picked] <problem>: Who: <who>. When: <step>. Consequence: <cost>. Evidence: <label>. Approach: open
- [rejected] <pitch>: <why>. Rejected: <one-line reason>. Check: ... Verdict: <the user's words>

## Unsorted

- [parked] <idea>: <why>
```

- Each Idea bucket is a `##` heading. Each idea is one list line with a status tag: `raw`, `picked`, `interviewed`, `parked` or `rejected`.
- The check fields follow [Trials](FEATURE-GROUPS.md#trials). A problem taken to interview on its own is a pick with `Approach: open`.
- Name a bucket once two or more ideas cluster. Every other idea sits in `Unsorted`.
- The interview owns the [tag change on completion](../interview/SKILL.md#done).

## Offers

Offer a side move only when its trigger holds, once, in one line:

- `/research`: pitches hinge on an external fact.
- A persona: the user asks for one.

## Ending

On every stop, check that the map accounts for every pick and pending trial. With neither, write `none` under `## Picked`. Then:

- **Pause**: save and stop. Start no interview and give no interview command. For a pending trial, say that `/starterkit:brainstorm` on this effort resumes it (Codex: `$starterkit:brainstorm`).
- **Pass on everything**, or **options run out with no pick** (new pitches only restate old ones, nudge once): save the coverage (`Checked:` and `Not checked:`) and stop, unless the user wants to broaden the search.
- **A pick stands** (honored, its check run, pending or skipped; or options ran out with one), or the user asks to interview a problem itself: hand off. With a pick standing, offer no broadening.

**Handoff.** A problem taken to interview on its own becomes a pick with the approach left open: save it on its direction's line with `Approach: open`. Then:

1. Group the picks as [Feature groups](FEATURE-GROUPS.md) Select says, each entry linking its picks, evidence and example.
2. Recap the first group in four lines: **Problem** (who struggles, when), **Outcome** (what they get, even with the approach open: the problem's consequence undone), **Approach** (the picks, or "open"), **Check** (its result and verdict, `pending` with its one line, or `skipped`).
3. Print one paste-ready command for that group, in this harness's syntax only: `/starterkit:interview-with-docs <ideas file path> "<group name>"` in Claude Code, `$starterkit:interview-with-docs <ideas file path> "<group name>"` in Codex. Name any other groups in one line, with no command, as available later. This command is the only one in the reply: a pending trial stays in the map and its group's interview asks for the verdict. Stop there.

When one group's decisions are too big for one interview, say so and name `wayfinder` as the place for them, with no command.
