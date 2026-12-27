---
name: brainstorm
description: Explore ideas by topic, pick several or dig into one. Come back any time for advice on each goal.
disable-model-invocation: true
argument-hint: "A goal, an idea, an app area or a skill"
---

Explore with the user. They pick. The interview settles details. Write no ADRs. Change the glossary only with approval of the exact text.

## Start

Given an Interview log path, run the one [pre-spec pass](PRE-SPEC-PASS.md) in place of the steps below.

1. Pick the effort folder `.scratch/<effort>/`: the one the user names, else a short new slug. Its `ideas.md` holds the state. Read [the file's shape](IDEAS-FILE.md) before the first save.
2. If `ideas.md` exists, read it in full and follow [Coming back](#coming-back).
3. In a repo, read the glossary, then the Architecture doc, the ADRs linked from the Modules the request touches and any research files on it. `docs/agents/context-docs.md` at the git root names their paths, else look there for `GLOSSARY.md` and `ARCHITECTURE.md`.
4. Save each idea the user brought as `raw`, in their words. A choice they already made is a [pick](#answers).

## Finding ideas

- **Question the request.** Open the first round with whether it is the best way to the goal you assume, together with concrete other ways there. Those ways are ideas like the rest.
- **Other angles.** Follow a result to the next person's decision, look for repeated work, imagine reaching the goal without the proposed product, or compare ordinary use with a demanding case. Combine any that fit or skip all four. Dig deeper when a finding could change what the user tries next.
- **Start from what is settled**: the docs read at Start, then only the source an idea rests on.
- **Word each idea as sure as it is.** A guess is welcome and says "might" or "may". "Traditionally" is for the standard way alone. A plain fact about the project comes from its docs, a source read in this session or finished research. No idea needs a test to prove it better than another.
- **Look, then ask.** On an unsure point, make one quick check per idea: read the source, run a case offline on made-up input or calculate a fit, as [Inspection](INSPECTION.md) says. Still unsure, ask a question with options or show a small picture. A skipped question leaves the idea a guess.
- **Test the user's own ideas.** Point out the gap they share, or the question whose answer changes what to build.
- **Cheaper or faster**: give ideas first, each with a rough number from existing records and what it depends on. Without records, name the missing input and leave the saving unknown. A slowdown proves neither its cause nor what a fix would save.
- **Nothing strong**: say so, list the small ideas anyway and offer another angle.

For each requested area and each idea the user brought, give the ideas you found or say why none emerged.

## The round

Show every idea found, the obvious ones included, by topic, strongest first in each. Leave out only what the user has ruled out.

```md
**At the door**

- **4. Search by phone number**: a host might find a party faster when the name is misspelled.
- **1. Check in party members** (big): people are seated as they arrive. Size: a new state for each booking. First step: count arrivals on paper for one evening.
```

- Number ideas consecutively across topics and rounds. Keep each number and title forever. Copy titles verbatim from `ideas.md` in every reply.
- A big idea also gives its size and one small first step.
- Show a visual when the user asks, or when a choice is hard to understand without one.
- Close by inviting any mix in one reply: numbers to pick, one idea to dig into, their own idea, one to pass on or park, or plain words.

**Before every reply**, save `ideas.md` and run `python "<this skill's folder>/scripts/check_walkthrough.py" "<ideas.md path>"` from the project folder. Read both reports even on exit 1. [Check](FEATURE-GROUPS.md#check) resume problems before handoff. Reread cited lines for support. Correct each bad claim or drop its citation and mark it uncertain, in file and reply. Keep every other idea. If the script cannot run, follow [Source-only reply](SOURCE-ONLY-REPLY.md).

## Answers

Act on every part of a mixed reply in the same turn.

- **Pick**: tag it `[picked]` at once and save its fields, be it a shown idea, their own or a problem alone. A small, clear pick goes on the pile for the spec, with no deep dive. A bigger one joins the queue, in the order the user sets and changes. Neither needs a group yet.
- **Dig in**: take the one idea they name, or ask which comes first. Replay its moment with the change in place, name what else it touches and what is still open, and offer one [trial](FEATURE-GROUPS.md#trials) when it could change the choice. Then return to the queue and the unexplored ideas. Trying an idea never picks it, and picking it never supplies a verdict.
- **Own idea**: save it as `raw`, a short title with their words, also when one of yours sparked it.
- **Plain words** steer the next round. Save what they want or rule out under `Preferences:`. A maybe ("what about", "could we") is an idea, not a pick.
- **Pass**: tag it `[rejected]` with their reason and never offer it again. A pass on the whole round rejects nothing: offer another angle or a stop.
- **Park**: tag it `[parked]` with what it waits for. A parked or rejected idea stays out of picks, groups and handoffs until the user brings it back.
- **More**: a new round of ideas not shown yet.

When an idea rests on a contradicted assumption, an unmeasured cost, a missing outside fact or several linked decisions, follow [Settling](SETTLING.md).

## Coming back

Follow up each `Research: open` as [Settling](SETTLING.md) says. A new request in the message goes first, with the old focus as `Return:`. Otherwise show any pending trial, what waits on research, where the user paused, the queue, the pile, any other pick and the unexplored ideas, by saved number and title, and offer the `Unresolved` choice. With a pick or a pending trial, follow [Feature groups](FEATURE-GROUPS.md), older files included.

## Ending

End the loop when the user is satisfied, asks for an interview or spec now, or stops. Naming something for interview picks it, even a problem alone.

- **Satisfied, interview now or "spec it now"**: give [Final advice](FEATURE-GROUPS.md#final-advice), even without picks.
- **Stopping or no picks**: save, writing `none` under `## Picked` only without picks or pending trials. Start nothing. The only command is `/starterkit:brainstorm <effort folder>` (Codex: `$starterkit:brainstorm`) to resume.
