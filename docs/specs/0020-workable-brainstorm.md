Status: building
Reviewed: 2026-12-25
Amends: [0005 Brainstorm discovery](0005-brainstorm-discovery.md) and, for the Rank problems replay only, [0017 Verification scope](0017-verification-scope.md)
Supersedes: [0013 Discovery and handoff](0013-discovery-and-handoff.md)
Effort: .scratch/workable-brainstorm/

# Workable brainstorm

## Problem Statement

I use `brainstorm` to find things I have not thought of. Today it shows at most three choices, asks me to choose a problem before it shows a fix, and ends by handing me one group. I cannot see everything it found, I cannot mark the ideas I like in one go, and nothing compares them at the end to tell me what to do with them.

It also mixes up two kinds of mistake. A wrong guess is fine while I am exploring. A made-up fact about my project is not, and neither is a note that says I chose something I only tried.

The last attempt to fix this, 0013, stopped without shipping. Nearly everything I would see sat under its handoff part, so one handoff failure held back the ideas as well.

## Solution

`brainstorm` becomes a partner for exploring. It opens with the big question, whether what I asked for is the best way to my goal, and always brings other ways along. It shows every idea it found, grouped by topic with the strongest first, the obvious ones included. I mark the ones I like in one reply. Small ones go straight to the pile for the spec. Bigger ones wait in a line, and I choose which to dig into first.

I can go round as often as I want. Everything stays saved between rounds, so I can leave and come back in a new session. When I am satisfied, `brainstorm` compares all the saved ideas and recommends a route for each goal: interview for a new spec, interview to amend an existing spec, or research first. No idea reaches a spec without a logged interview.

`ship` also learns to tell the shared ideas file from a local one, so closing one Feature group keeps the other groups and my notes.

## User Stories

### Exploring

1. As a developer with a request, I want the first reply to question whether it is the best way to my goal and to bring other ways along, so that I can find a better answer than the one I asked for.
2. As a developer, I want to see every idea found in a round, the obvious ones included, so that I do the sorting.
3. As a developer with many ideas in front of me, I want them grouped by topic with the strongest first, so that I can scan them.
4. As a developer, I want to pick several ideas across topics in one reply, so that nothing I liked gets lost while I dig into one.
5. As a developer picking a small, clear idea, I want it set aside for the spec without a deep dive, so that I spend my time on the bigger ones.
6. As a developer with several bigger picks, I want to choose which to explore first and to switch later, so that I set the order.
7. As a developer, I want to type my own thoughts at any point and have them steer the next round, so that the listed options never limit me.
8. As a developer who brings my own ideas, I want the hole they share pointed out, so that I can fix it before I plan.
9. As a developer looking at a big idea, I want its size and a small first step, so that I can judge it without planning it.
10. As a developer in a project with nothing strong left to find, I want to be told so and still see the small ideas, so that I can pick them or try another angle.
11. As a developer, I want each idea as a headline with a short plain explanation, so that I can read a full round quickly.
12. As a developer facing a choice that is hard to picture, I want a visual, so that I can compare the options.
13. As a developer whose suggestion led me to a better idea of my own, I want that idea saved like any other, so that the round still counts.

### Facts and guesses

14. As a developer, I want guesses worded as guesses, so that I can tell them from facts.
15. As a developer, I want a statement about my project made only after the source was read, so that I can rely on it.
16. As a developer, I want facts taken from my glossary, Architecture doc and ADRs first, so that ideas start from what is already settled.
17. As a developer correcting an assumption, I want a short round that settles it and then new ideas from the settled fact, so that the next round is not built on the mistake.
18. As a developer whose correction defines a project term, I want to approve the glossary change before it is written, so that shared definitions stay mine.
19. As a developer asking how to make something cheaper, I want ideas first with a rough number and what it depends on, so that I can see which one is worth measuring.
20. As a developer who likes an optimization idea, I want an offer to diagnose or measure it and the result brought back to that idea, so that I can decide with evidence.
21. As a developer whose idea depends on an unknown outside fact, I want an offer to research that one fact while I explore other ideas, so that waiting costs me nothing.
22. As a developer whose single idea has grown into several linked decisions, I want an offer of a Wayfinder map for it, so that the other ideas stay simple.

### Coming back and finishing

23. As a developer returning in a new session, I want to see where I paused, what is queued, what waits on research and what is unexplored, so that I can continue at once.
24. As a developer who tried an idea and left before judging it, I want the partial result, my correction and the open verdict kept apart, so that nobody records a choice I did not make.
25. As a developer who is satisfied, I want all saved ideas compared and a route recommended for each goal, so that I know what to do next.
26. As a developer with picks for two goals, I want a separate interview for each, so that one can move ahead while the other waits.
27. As a developer whose picks fit an existing spec, I want an amendment recommended, so that I do not collect overlapping specs.
28. As a developer who wants one idea interviewed now, I want the other picks and ideas kept, so that I can return to them.
29. As a developer who picked nothing, I want my ideas saved and no interview started, so that stopping is easy.
30. As a developer with a new pick for a goal already interviewed, I want only the affected questions reopened, so that settled decisions stand.
31. As a developer with several small picks, I want them confirmed together in one interview question, so that they take one answer.
32. As a developer with an ideas file from an earlier version, I want to resume it without converting it, so that work underway continues.

### Shipping and maintaining

33. As a developer shipping one Feature group, I want the other groups, pending trials and running research kept, so that I can finish the larger effort.
34. As a developer whose interview parked a note in its own folder, I want that note kept when the group ships, so that I can find it later.
35. As a developer with two ideas files that both seem to own a group, I want `ship` to stop and ask, so that it deletes neither by mistake.
36. As a maintainer, I want one bad citation to affect only its own claim, so that the other ideas still reach the user.
37. As a maintainer, I want handoff paused when a saved record can no longer be resumed correctly, so that an interview never starts from a wrong pick.
38. As a maintainer, I want fixed word limits on the skill, so that repairs do not make it grow again.
39. As a maintainer, I want ideas, final advice and handoff judged separately, so that a failure in one leaves the evidence for the others standing.
40. As a maintainer, I want the extra idea-finding steps kept only if they beat plain chat and the old skill on real projects, so that the skill carries no dead weight.
41. As a maintainer, I want the 22 follow-up Issues from the stopped branch kept, so that its lessons survive the cleanup.
42. As a maintainer, I want to see the exact file list before old records are deleted, so that I can stop a wrong deletion.

## Implementation Decisions

### Base and build order

- Build on the published 0.1.28 text and its supporting files, used together. Take no text from the older version or from the stopped 0013 branch.
- **Ideas and interviews** owns `brainstorm`. Build and test it in two pieces, the ideas loop first and then the final advice with its handoff. After the first piece, `brainstorm` works from start to finish with the ending and handoff of 0.1.28, and can be released that way if the second piece is held.
- The `interview` skill stays as published until the cleanup described under [Replacing 0013](#replacing-0013). `brainstorm` must work with it as it is.
- The first piece already meets the limits below, and they hold after every later change and repair. The check that enforces them lands in the same change that first meets them, because the pre-commit hook would block every commit before that.
- Count words as `count-words.py` does. The total includes the main file once. Count code separately. Code has no limit.

| Word count | 0.1.28 | Limit |
| --- | ---: | ---: |
| Main file | 2,209 | 1,200 |
| All `brainstorm` Markdown, helpers included | 5,142 | 4,133 |

- Moving text between files cannot meet both limits, so at least 1,009 words must go. Cut the text for the problem ranking, the fixed replies and the three-choice limit first. These stay, in fewer words if needed: the records under [What stays saved](#what-stays-saved), the behaviours under [Handoff](#handoff) and these rules of 0.1.28.
  - Run checks only offline on made-up input. Leave live data and real records untouched.
  - Never offer a rejected idea again. Keep parked and rejected ideas out of picks, groups and handoffs until the user brings them back.
  - Honor an explicit pick at once.
- If the limits would force out any other rule that protects the user's data or choices, ask the maintainer first.
- This spec changes these rules of [0005](0005-brainstorm-discovery.md): the limit of three, leading with one strongest pitch, naming the user, moment, payoff, added work and first-build advice for every pitch, and ending on one group. Its dependent groups, waiting drafts, cross-effort blockers, pre-spec pass and optional trials stand.

### Ideas: the loop

1. Take facts from the glossary first, then the Architecture doc, the ADRs linked from the matched Modules and any research files the project holds. Recheck lightly.
2. Open with the big question about the goal, together with concrete other ways to reach it. Never send the bare question.
3. Show every idea found in the round. Group ideas by topic and put the strongest first within each topic. Give each idea its own short title, a short plain explanation and a reference the user can answer with. The title and reference stay the same in later rounds.
4. The user answers in one reply with any mix of picks across topics, one idea to dig into, a new idea of their own, a pass or free text.
5. Dig into the chosen idea, then return to the others. A new round starts when the user asks for more.
6. The loop ends when the user says they are satisfied, asks to interview something now, or stops.

- The limit of three choices goes, everywhere it appears. So does the step that ranks problems and holds back fixes until one is chosen.
- A small, clear pick goes straight to the pile for the spec. A bigger pick joins the queue. Both are tagged `[picked]` at once and can wait without a group until the user agrees one. The user names the order and can change it.
- A big idea comes with its size and a small first step.
- When nothing strong is found, say so, list the small ideas anyway and offer another angle.
- When the user brings their own ideas, look for a gap those ideas share, or the question whose answer changes what to build.
- An idea of the user's that a suggestion sparked is saved and treated like any other.
- Topic headings only help scanning. They do not decide which picks share a spec.
- Show a visual when the user asks, or when the choice is hard to understand without one.

### Ideas: ways of finding them

Four ways can go beyond ordinary idea generation. Use whichever fit the situation, combine them freely and go deeper when a finding changes what the user might try. None is required in a round.

- Follow a result to the next person's decision.
- Look for repeated work.
- Imagine the goal without the proposed product.
- Compare ordinary use with a demanding case.

Write these as a part that can be removed without touching the rest. The [early comparison](#early-comparison) decides whether they ship. The big question with alternatives, the check for a shared gap and the use of project docs always stay.

### Ideas: facts, guesses and corrections

- A guess is welcome when it is worded as one, with "might" or "may". "Traditionally" is only for the standard way. State a plain fact only from the project's docs, a source read in this session or finished research. No idea needs a test to prove it better than another.
- When unsure about the project, look first with one quick check per idea. If that does not settle it, ask a question with options or show a small picture. A skipped question leaves the idea marked as a guess.
- When the user contradicts an assumption, hold a short round to settle it, then make new ideas from the settled fact.
- Save a confirmed correction in the ideas file at once. It guides the next round immediately. When a pick depends on it, also save it with that pick or its Feature group, because Interview reads only those parts of the file.
- When the correction defines a project term, show the proposed glossary change and write it only after explicit approval. If the user skips or declines, the glossary stays as it is. A one-off limit or preference stays in the ideas file. `brainstorm` still writes no ADRs.

### Ideas: optimization, research and complex ideas

- A request for ideas gets ideas first, even after a recent slowdown. Give a rough number from records that already exist and say what it depends on. Without such records, name the missing input and leave the saving unknown. A slowdown alone proves neither its cause nor what a fix would save.
- Then offer the `diagnosing-bugs` skill of **Investigation** to find the cause or measure a chosen change. Start it only when the user asks. Bring the result, or what is still uncertain, back to the original idea.
- When a missing fact could change a choice and neither the docs nor existing research hold it, offer one research ticket for that fact. The offer starts nothing. On acceptance, file the ticket in the form Wayfinder uses for research, with its local Markdown fallback when no tracker is set up. This one stands alone, without a Wayfinder map. Link it from the idea, load the `research` skill to answer it in the background and go on with the other ideas. When the finding arrives, link it to the idea, resolve the ticket and revisit what it changes. If the session ends first, the open ticket stays linked and the next session picks it up.
- When one idea branches into several decisions that depend on each other, offer a Wayfinder map for that idea alone. `wayfinder` is user-invoked, so the offer is its command. Link an accepted map from the idea. After a no, the idea stays available as it was.
- An accepted research ticket or Wayfinder map gets its own sibling effort folder. An open ticket there cannot block the Ship step of an unrelated Feature group, and that Ship step cannot delete it.

### What stays saved

The ideas file is the overview for the whole exploration. It shows the topics and their ideas, what is picked, open or waiting for research, and where the user paused. Save it every turn.

| Point | What a new session needs |
| --- | --- |
| Before a pick | Titles and reasons, topic, choice references, **Idea status**, current focus, queue, return point, preferences, confirmed corrections, and links to sources and research. A trial or pending question stays with its idea, picked or not. |
| After a pick | The goal, the person, the moment and the consequence they suffer today, the members and their tags, the active group, the link to the interview effort and any log, dependencies and open questions. Also the shared example with its starting state, action and expected result, plus the evidence label, its source and the linked walkthrough step. When only a problem was picked, the approach stays open. |
| Trial and interview | Skipped, pending and completed trials, kept distinct. The prototype link, actual result, user's verdict, corrections and remaining uncertainty, each saved separately. An untested agreement keeps its mark. The Interview log governs settled decisions and the pending round. |

- Trying an idea never picks it, and picking it never supplies a verdict.
- "Waiting for research" is a field on the idea's line: `Research: open` with the ticket link, then `Research: done` once the finding is linked. The Ship script reads this field. The five Idea statuses stay as they are.
- Other skills read this file, so these stay unchanged: the `## Picked` section, `Active group:`, `Pending trial:`, `Interview effort:`, `Shipped:`, the trial fields, the status tags and the links from a group to its picks, evidence and example. Keep the helper files and headings that other skills link to. If a heading inside `brainstorm` moves, update every link to it.
- A file from an earlier version resumes as it is. An older single pick counts as one group. Saved directions from 0.1.28 count as ideas.

### Final advice

- Compare every saved idea, picked or not, and recommend a route with its reason. Grouping and route are recommendations until the user agrees. Save an agreed route in the group's open questions, for example "Amend 0005, as agreed?", because the published Interview copies those into its log. Only the user's picks enter an interview.
- Group picks by the goal they serve, even across topics. Each goal is one **Feature group** with one interview.

| What the picks need | Recommended route |
| --- | --- |
| They serve one goal that an existing spec covers | Logged interview, then an amendment of that spec |
| They serve one goal that no spec covers | Logged interview, then a new spec |
| They serve distinct goals | One group and one interview for each goal |
| A fact is unknown | Research. Only the choices that need the answer wait. |
| A preference is unsettled | It becomes a question in the interview. |

- Every route to a spec goes through a logged interview. When asked to "spec it now", start with the interview.
- Interviewing one pick now leaves the other picks and ideas saved. With no picks, save the file and start nothing.
- A late pick for a goal already interviewed reopens only the affected questions in that log. A pick for a new goal gets its own interview.

### Handoff

- Save each group's small picks as one entry in that group's open questions, titled "Small picks", with a proposed default for each, for example "Sort by newest or oldest, newest first by default". The published Interview then asks them as one question. Bigger picks get full rounds.
- Give the paste-ready interview command for the recommended group first, then one for each other agreed group that can start now, in the current harness syntax only.
- Before handing off a group, check that its record can be resumed correctly. A missing pick, a wrong group link, a lost pending verdict or a choice the user did not make pauses that group's handoff until the record is right. The checker finds the mismatches [listed below](#the-checker). Only the agent, reading back what the user said, can catch a choice they never made. Other work goes on.

Superseding 0013 keeps these behaviours of 0.1.28:

- One optional cheap trial, which the user can try, skip or leave pending. A pending trial shows as one line and is asked about on return.
- A problem can go to interview alone, with the approach left open.
- A finished interview with no unmet need goes straight to `to-spec`. An unexplored need gets one offered pre-spec pass. The user can ask for an audit of the decisions, which leaves the log untouched unless they pick a change for the same goal.
- A group that depends on another interviews what it can now and holds the rest as waiting questions.

### The checker

- Keep the walkthrough checker for what a script can decide: cited files and line ranges, evidence fields, coverage and pending measurements. It cannot decide whether a source supports a claim, so that stays with the reviewer.
- It names every problem with the idea it belongs to and does not stop at the first. It reports problems with a claim apart from problems that prevent resuming.
- Before a handoff, it reports these resume problems, all visible in the saved files:
  - A group's `Picks:` link has no matching line under its topic.
  - A group's `Interview effort:` link leads to a log that names another group.
  - An idea says `Trial: pending` with no `Pending trial:` line at the top, or the other way round.
- The checker also lists each `[picked]` line without a group. This is a reminder and pauses nothing, unless the user agreed to that pick as part of the group being handed off.
- A claim problem affects only that claim. Correct it, or remove the citation and mark the claim uncertain. All other ideas stay in the reply.
- It stops enforcing one to three choices and stops supplying a fixed reply that replaces the round.
- If the script cannot run, check what can be checked by hand and leave unsupported details uncertain. A missing script alone does not pause a handoff.
- When the agent keeps missing the same checkable action, add it to the script and remove the prose it replaces.
- Update the checker's tests, the source-only helper and the row in the coding standards with it.

### Review and delivery: the Ship fix

Two ideas files can exist. The shared one holds the Feature groups. A sibling interview can also create a local one for an idea it parks. `ship` looks for the local file first, so it can take that file for the shared one. This comes from reading the instructions. Nobody has seen it lose data.

- Add a small script to `ship` that finds the right file from the effort path, as `continuations.py` does for other builds. It follows the Interview log's link to its discovery map and confirms that the group's `Interview effort:` points back to this folder. Location alone decides nothing.
- It prints the shared file, the group being shipped, any local file with parked notes, and what remains: groups, picks, pending trials, ideas with open research and ideas nobody has explored.
- With one ideas file, `ship` uses that file, as today. With no ideas file, it skips this part.
- An idea with open research keeps the shared file, just as a pending trial does today.
- When the shared file can close, the question about which parked ideas to carry forward also lists the unexplored `raw` ones. Today `ship` deletes those without asking. A carried idea keeps its own tag. Today `ship` rewrites it as `[picked]`, which records a choice the user never made. Carried ideas without a pick resume with `brainstorm`, not with an interview command.
- When ownership is ambiguous, the script names both files and exits with an error. `ship` leaves both as they are and asks the user before any cleanup.
- `ship` closes only the selected group. Before it deletes the folder, it accounts for the local notes. If the shared file stays, the parked notes move into it with their origin. If it closes, they join the same question. Any file a surviving note links to survives as well.
- The Ship plan shows where the notes go before the user approves it.

### Setup and navigation

- Update `guide`'s Flow map. It loses the ranking of three problems and the ending that covers only the first group. It gains the loop, the final advice and the research offer.
- Update the `brainstorm` description in its own frontmatter and in both READMEs, which still promise up to three needs per turn.

### Building

[0017](0017-verification-scope.md) and the repair rules of `builder` ask for the Rank problems owner's full replay after every `brainstorm` change. That replay belonged to 0013, which stopped. This spec retires that one obligation. Remove it from the repair rules at the start of the build, before fixing the list of checks. Every other independent replay obligation stands, and so does the rule to compare each claim with the actual evidence. Do not carry over 0013's test matrix or count it as passed.

### Plugin tooling

`check.sh` fails when either word limit is exceeded, and when a link inside `brainstorm`, or from another skill into it, points to a heading that does not exist. Today it checks the file and ignores the heading.

### Follow-up Issues from the stopped branch

The stopped branch, at commit `9a68c3d`, holds 22 follow-up Issues that `master` lacks. Copy them without merging the branch, before any cleanup.

| Source folder | Destination |
| --- | --- |
| `.scratch/post-0013-fixes/issues/` | Same folder, numbers 01 and 02 |
| `.scratch/retro-follow-ups/issues/` | Same folder, numbers 17 to 35. The incoming 16, about a ticket in another checkout, becomes 36 if that is still free. The existing 16, about skipped code review, stays untouched. |

- Check `master` again at the time of copying. Keep free numbers as they are, then give each clash the next unused number above the occupied range. Match by source commit and path, so nothing is copied twice.
- Keep a transfer record beside the Issues with each original commit, path, number, status, evidence reference and destination. Repair live links and keep old references as history. Keep enough evidence with each Issue to understand it later.
- Record that the decision to stop 0013 settles their old blocker. It resolves none of the 22 findings.
- Mark a finding as branch-specific, with the reason, when it depends on a tool or behaviour that `master` lacks. Do not import the tool.
- Check the wording findings against the current Interview and Guide text. The early-verdict finding assumes an opening rule that `master` lacks, so keep the current Interview behaviour. For the finding about test coverage claims, cite the tests or leave the claim uncertain.
- Fixing the follow-ups is separate work and does not hold up this release.

### Replacing 0013

This is the last build Issue. 0.1.28 stays in place until the new `brainstorm` is released, whole or with only its first piece. The old records stay as evidence until this Issue. The 0013 branch is never merged, 0013 is never shipped, and its Issues 02, 07, 08 and 09 keep `wontfix`.

1. In [0014 Routes to delivery](0014-routes-to-delivery.md), correct the build dependency, the handoff inputs, the late observations and the references to the old comparison and first handoff. Point to this spec. Keep its chosen outcome, shared example and trial history. It stays a separate draft.
2. In [0016 Recurring corrections](0016-recurring-corrections.md), keep the historical baseline and note that 0013 stopped without shipping.
3. In `interview`, remove assumptions that belong only to the abandoned workflow from the group opening, log, orientation and handoff references. Keep the resume records, group boundaries, pending verdicts and corrections. Edit passages, never restore whole files, and keep any Interview change that landed in the meantime.
4. Keep small regression examples outside Scratch for an unsupported claim, a trial mistaken for a pick, a correct resume and two competing ideas files.
5. Verify the 22 follow-ups: 22 distinct sources map to 22 distinct records, content and evidence match, links resolve and the existing number 16 is unchanged. A missing record holds the deletion it affects.
6. Move the Interview decisions of this effort, with their evidence, into their own sibling effort with its own Interview log, as Interview's rule for later builds describes. They live in this effort's folder, and `ship` deletes that folder. The second spec then names the new effort, because two specs on one effort would leave `ship` unsure which one to close. This must be done before this effort ships.
7. Propose the deletion. Only `.scratch/brainstorm-discovery/handoff/` is a candidate, because draft 0014 uses its parent folder. List the actual files in both checkouts, with untracked, ignored and locally changed ones. Leave out anything ambiguous or recently changed until it is reviewed. Show the maintainer the exact paths per checkout and what survives. Delete only after an explicit yes.

`ship` then marks 0013 and its index line `superseded`.

## Testing Decisions

A good test here checks what a user sees and what a new session can resume. It never checks the wording of a skill file. Two existing seams cover everything.

1. **Public skill commands**, driven by **Plugin tooling**'s Claude Code and Codex drivers, one turn per call, on a seeded fixture project. [0005](0005-brainstorm-discovery.md)'s walkthroughs and fresh-session checks are the prior art.
2. **Python suites on temporary folders.** The existing `brainstorm` checker suite covers the checker. The existing planning suite, which already builds small repos for other Ship checks, covers the new Ship script.

### Release checks

Run one Claude Code walkthrough from the first ideas through resuming the interview in a fresh session. Then resume from the same saved checkpoint in one fresh Codex chat that has none of the conversation. An equivalent required check counts once. There is no second full walkthrough. Record the three results separately.

| Part | What passes |
| --- | --- |
| Ideas | Every idea appears, grouped by topic, strongest first. The user picks across topics, explores one idea and returns to the queue. Guesses stay guesses and the user's correction holds. |
| Final advice | It compares the full saved set, groups picks by goal, gives a reason for each route and keeps independent work moving. No unpicked idea enters an interview. |
| Handoff | The user tries an idea before picking it, reports a partial result, corrects it and leaves the verdict open. Another idea is parked. Both resumes open the right group and pending round with the user's actual choices. The trial counts as neither a pick nor a verdict. The unfinished ideas are still there. A logged interview comes before any spec. |

Offline checks:

- **Ship script.** Cover one ideas file, a shared file with a local note and another unfinished group, a file whose only remaining idea waits on open research, a file with only `raw` ideas left, and ambiguous ownership. The script selects the right group, lists the remaining work and the note, and refuses the ambiguous case. A reader checks that the instructions in `ship` act on each output as this spec says. No extra live run for these.
- **Checker.** Six ideas with one bad citation report one problem and keep six ideas. More than three ideas pass. Each of the three resume problems is reported as one, and a clean file reports none. A pick without a group is only listed. An older file with one pick and no groups reports no problem.
- **Repo checks.** Both word limits, the heading links, `check.sh` and every suite covering a changed file.

### When something fails

- One invented fact is a bug. Count it once together with its copies in the notes. Fix it and the notes, then replay only the failing case, once. If the same kind of invention returns, even in other words, block only the affected part. A clean replay clears the block. A clearly marked possibility is a guess and never counts.
- A choice recorded that the user did not make pauses that handoff at once, even the first time.
- Recheck the defect and what it really affects, nothing wider. After two failed fixes for the same requirement and symptom, pause for the root-cause review in [0016](0016-recurring-corrections.md).
- Stop when the checks pass. Do not rerun for a stronger idea.
- These checks are driven cases, not an **Eval**. [0010](0010-skill-eval-method.md) still applies when a line's effect is disputed or when text that loads on every build or review is cut.

### Early comparison

This decides only whether the extra ways of finding ideas ship. It can run any time once the ideas loop exists. The build never waits for it, and its result approves no release. It is an early product choice, not an **Eval**. The three runs per version and the Codex repeat in [0010](0010-skill-eval-method.md) do not apply to it, and it never stands in for an Eval that 0010 requires for another reason.

1. Use two of the maintainer's real projects, one app to improve and one optimization problem. Leave out the prize game, because the text of the old skill contains a hint to its answer. Before seeing any reply, the maintainer notes the goal, the limits, the ideas already considered and what would change their next step.
2. Give the same brief and project snapshot to three approaches: the skill as it was before 0013 (commit `80fb16a`), the new `brainstorm` and plain chat. Use fresh sessions with equal model settings and access, and take one first reply from each. Leave expected answers out of the briefs and the skill text.
3. Show the replies in random order with the sources hidden. Keep their reasoning, uncertainty and costs visible.
4. The new `brainstorm` wins a project when the maintainer finds a useful overlooked idea in its reply, or a better one it sparked, prefers it to both alternatives and can say what it changes. Equivalent ideas tie, however well one is written. A tie is not a win. Score selection, records and presentation separately.

| Wins in the first two projects | Next step | Most first replies |
| --- | --- | ---: |
| Two | Keep the extra ways | 6 |
| One | Try one more project. Keep them only if it wins. | 9 |
| None | Drop them | 6 |

There is no fourth project, no rerun for a better score and no repeat after routine edits. Without two wins by release, `brainstorm` ships without the extra ways.

## Out of Scope

- **Changes to how `interview` asks.** One question at a time, optional batches, lettered choices with a pick, visuals and the defaults shared by its callers get their own spec. They wait so that a failure there cannot hold back `brainstorm`, and so that `brainstorm` cannot hold them back.
- **Saving a trial result once instead of three times.** The maintainer did not pick it. It stays a saved idea.
- **A "stopped" ending for `ship`.** The maintainer looked into it and left it as a saved idea. Superseding 0013 closes the only stopped effort known.
- **Fixing the 22 follow-up Issues.** This spec only moves them to safety.

## Further Notes

- **Why 0013 stopped.** Nothing passed its release checks. An invented detail in one reply blocked the release, and because almost everything the user sees sat under Handoff, the ideas part stopped with it. An earlier 0013 version had scored higher than the old text on three of four tasks, but that comparison rewarded actions such as running a heavy case or labelling claims. It never measured whether a user found a useful idea, and no run compared the skill with plain chat. That is why this spec separates ideas from handoff and asks the maintainer to judge the ideas.
- **Number.** 0019 is taken by the Autopilot builder spec on its own branch. That build also edits `guide`, so whichever lands second reconciles the Flow map.
- **Codex data.** The Codex resume uses a seeded fixture. Sending one of the maintainer's real projects to Codex needs their permission first.
