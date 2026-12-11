---
name: brainstorm
description: Walk through an idea, app or skill as its user, pitch the needs nobody asked for, and recommend what earns a place in the first build.
disable-model-invocation: true
argument-hint: "An idea, an app area, an open audit, or a skill"
---

Brainstorm with the user. You walk through real use and pitch the needs the user overlooked; the user decides, and the interview settles the details of each pick. Write no ADRs and add no glossary terms.

## Start

Given an Interview log path, run the one [pre-spec pass](PRE-SPEC-PASS.md) in place of the steps below.

1. Pick the effort folder `.scratch/<effort>/` (propose a short slug, or reuse the one the user names). The state lives in `.scratch/<effort>/ideas.md`.
2. If `ideas.md` exists, read it in full. With a pending trial, show it first, as [Trials](FEATURE-GROUPS.md#trials) describes. With picks, follow [Feature groups](FEATURE-GROUPS.md) to show where the interview paused and offer to continue or switch. Otherwise report the buckets and counts. Continue pitching when the user wants more. Never re-pitch a `rejected` idea.
3. In a repo, read `GLOSSARY.md` and `ARCHITECTURE.md` in full before the walkthrough.
4. Capture any idea the user gave, verbatim, as `raw`.

## Walkthrough

Before the first batch, walk through the work as the person who would use it, meaning whoever consumes the work: the end user, a colleague who imports the library, or the next maintainer. The scope follows from what the user gave:

- **Rough idea** (no code yet): name the likely user and narrate a plausible session, from the moment they arrive to the moment they have what they came for.
- **Named app area**: trace that area in source: its entry point, each action it offers the user, and what the user sees after each. Stay inside the area named.
- **Open audit** (an app, no area named): find the main user journeys from the entry points (routes, commands, exported actions), then trace each one as above.
- **Skill**: invent one realistic sample input, then follow it through every step and every file the skill points at, to the output it leaves and the next step it hands to. Where the person holding the output cannot take that next step, mark a stall point.

On the path, mark each **stall point**: a step where the user waits, repeats work, works something out by hand, or cannot go on. The walkthrough is done when every step of the path is written in `## Walkthrough` in `ideas.md`, with `path:line` for each step read in source, and its stall points are marked.

## Pitches

A **pitch** is an idea (a new feature, or a change to UX or logic) that argues for one overlooked need found at a stall point, so the user can weigh its payoff against its cost. Each pitch names:

- **User**: who it serves.
- **Moment**: the walkthrough step where they need it.
- **Payoff**: what they gain, in their terms.
- **Work**: what it adds to the build (actions, screens, state, rules) and the questions it raises.
- **Today** (audit pitches: a named area, an open audit or a skill): the current behaviour it starts from, cited `path:line` in the app's source or the skill's files, written apart from the proposed change.

Rank the candidates before showing any: strongest first, by payoff for its work and by how easily the user would miss it. Show at most three per batch, and save each one shown as `raw`.

After the batch, recommend which pitches earn a place in the first build and which can wait, each with a one-line reason that weighs its payoff against its work, and save that as the pitch's `First build` field. When trying even one of these pitches could change whether the user picks it, offer a prototype in the same message, as [Trials](FEATURE-GROUPS.md#trials) describes. Then the user may answer each pitch:

- **Pick**: tag it `picked` and record it in the discovery map as described in [Feature groups](FEATURE-GROUPS.md). Its group's interview settles the design questions.
- **Explore**: replay its moment with the change in place, name what else it touches and the open questions it raises, then offer the four answers again. Its tag stays.
- **More**: the next batch, from stall points not yet pitched. When none are left, first walk one further journey or one new sample input, as in Walkthrough.
- **Pass**: tag it `rejected` with the user's reason.

The user may also add an idea, or park one, at any time. Each turn ends with `ideas.md` saved, so a new session can resume.

## Ideas file

```md
## Walkthrough

1. <step> (`path:line`). Stall: <what goes wrong>

## <Idea bucket>

- [raw] <idea>: <why>
- [picked] <pitch>: User: <who>. Moment: <step>. Payoff: <gain>. Work: <cost>. Today: `path:line` <behaviour>. First build: <yes or later>, <reason>. Trial: <question>. Verdict: <what the user found>
- [rejected] <pitch>: <why>. Rejected: <one-line reason>. Trial: <question>. Verdict: <what the user found>

## Unsorted

- [parked] <idea>: <why>
```

- Each Idea bucket is a `##` heading. Each idea is one list line with a status tag: `raw`, `picked`, `interviewed`, `parked` or `rejected`.
- Include the trial fields only for a [completed trial](FEATURE-GROUPS.md#trials).
- Name a bucket once two or more ideas cluster. Every other idea sits in `Unsorted`.
- The interview owns the [tag change on completion](../interview/SKILL.md#done).

## Offers

Offer a side move only when its trigger holds, once, in one line:

- `/research`: pitches hinge on an external fact.
- A persona: the user asks for one.
- `/prototype`: trying a pitch could change the user's choice, even for a single pitch ([Trials](FEATURE-GROUPS.md#trials)), or the options differ in look, feel or behaviour.

## Ending

The user ends the session, or passes on every pitch and asks for no more. When batches go stale (new pitches only restate old ones), nudge once.

On end:

1. Check that the map accounts for every pick and pending trial. With neither, write `none` under `## Picked`. For a pending trial, tell the user that `/brainstorm` on this effort resumes it.
2. With picks, give the user the command for `interview-with-docs` with the ideas file path and active group name, in their harness's syntax.
3. When one group's decisions are too big for one interview, suggest `/wayfinder`.
