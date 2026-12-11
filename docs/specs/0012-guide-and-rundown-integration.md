Status: shipped
Reviewed: 2026-12-11
Amends: [0001 The starterkit skills plugin](../../../docs/specs/0001-starterkit-skills-plugin.md)

# Guide and rundown integration

## Problem Statement

The kit has grown, and the places I go to find my way have not caught up:

- `guide`'s **Flow map** repeats internals that each skill's `SKILL.md` already holds, so what I came for (which skill to pick, what hands off to what) is buried. Some of its sentences are false or partial.
- `guide` has no route for a run that went wrong.
- Its answers open with background and can end in a command whose placeholders I have to fill.
- The **Rundown** never mentions a **Verify skill**, so I reach a `Where: desktop` Issue with nothing to prove it with. `to-tickets` proposes an environment Issue only when a Verify step has nothing to run against.
- A build can leave a **Build note** naming a feature file it made wrong. `ship` deletes that note with **Scratch**, and the repair command goes with it.
- Shipped specs link into the pstack-absorb effort's Scratch, which that effort's `ship` will delete.

## Solution

- `guide`'s Flow map is trimmed to orientation and gains a "Close calls" list and the places where `setup-verify` matters.
- `guide` gains a troubleshoot route: a symptom-to-fix table, read only when a run went wrong.
- `guide` answers short, offers depth and gives a command I can paste as is.
- The Rundown lists an optional `setup-verify` step before the build when an open Issue needs the desktop app, and ticks it once a Verify skill exists.
- `ship` prints the `setup-verify` command before it deletes the note that carried it.
- The links into the pstack-absorb folder are pinned to a commit.

## User Stories

1. As a kit user, I want the Flow map to show which skill to pick and what hands off to what, so that I find my route without reading each skill's internals.
2. As a kit user, I want each Flow map section to open with one line on what it covers, so that I can skip to the one I need.
3. As a kit user torn between similar skills, I want one "Close calls" list with a line per set, so that "which of these" has one place to look.
4. As a kit user with something slow, I want it routed to `diagnosing-bugs` like something broken, so that I know the skill handles both.
5. As a kit user unsure how a library or tool behaves, I want the `prototype` and `research` close call to name the probe, so that I run code when reading would not settle it.
6. As a kit user, I want to know the interview probes a fact a short script settles, so that I start no separate prototype for it.
7. As a skill author, I want the `writing-for-agents` line to name the **Eval**, so that I know where to settle a disputed line.
8. As a kit user, I want `setup-verify` shown as a precondition and again under Codebase health, so that I know when to create a Verify skill and when to repair it.
9. As a kit user on the main flow, I want `setup-verify` named at the `to-tickets`, `rundown` and `ship` steps, so that I meet it where it matters.
10. As a kit user, I want every Flow map sentence to be true, so that the map routes me right.
11. As a kit user whose run went wrong, I want `guide` to give me a fix now, so that I can carry on.
12. As a kit user, I want `/retro` named when the problem may repeat, so that I can fix its cause.
13. As a kit user, I want a table fix checked against the skill's current text before I get it, so that an old row does not mislead me.
14. As a kit user whose symptom is not in the table, I want an answer from the skill's own text and `/retro` for the cause, so that I still get a fix.
15. As a kit user asking anything else, I want the table left unread, so that ordinary answers cost no extra reading.
16. As a maintainer, I want rows to name a skill rather than a line number, so that they survive edits.
17. As a maintainer, I want rows changed by ordinary edits like any skill text, so that `retro` gains no duty.
18. As a kit user, I want the smallest complete answer first, with the context I lacked folded into it, so that I can stop reading early.
19. As a kit user, I want `guide` to stop there and offer further layers, so that depth is one reply away.
20. As a kit user asking what a term means, I want its plain definition and common name first and then how my repo uses it, so that the word connects to something I know.
21. As a kit user, I want the common name to appear once and the bold glossary term to stay the name used, so that I learn my repo's word.
22. As a kit user, I want answers with no framing labels, so that every line carries content.
23. As a kit user asking about something with three or more parts, I want a diagram series only when I ask for it, so that the default stays short.
24. As a kit user, I want the recommended command in my harness's syntax with real arguments read from my repo, so that I can paste it as is.
25. As a developer asking why code is shaped as it is, where no ADR says, I want `guide` to read that path's git history and label what it infers, so that I get an answer and know how far to trust it.
26. As a kit user browsing the slash menu, I want `guide`'s description to name the troubleshoot route, so that I learn it can help with a bad run.
27. As a developer with an open `Where: desktop` Issue and no Verify skill, I want an optional setup step under "Before you start", so that I can set up verification before a build needs it.
28. As a developer, I want that step on the `heavy` tier and tagged "interview", so that I know it is a conversation.
29. As a developer, I want the step named beside the next step and the next step left as it is, so that an optional step never holds up the build.
30. As a developer, I want the step ticked once a Verify skill exists, so that the checklist shows it is done.
31. As a developer, I want the step gone once the desktop Issues are done, so that a finished effort stops suggesting setup.
32. As a developer with a Prerequisite Issue, I want the Rundown to keep printing it first and stopping, so that real blockers behave as before.
33. As a developer shipping an effort whose Build note names a wrong feature file, I want `ship` to print the `setup-verify` command before it deletes Scratch, so that the repair is not lost with the note.
34. As a developer with no such note, I want `ship`'s messages as they are today, so that nothing is added to an ordinary ship.
35. As a maintainer reading a shipped spec, I want its map links to open after the pstack-absorb folder is gone, so that the decisions it inherited stay readable.
36. As a maintainer, I want `guide` no longer than today and `rundown` grown only by what the new step needs, so that reading costs stay level.

## Implementation Decisions

### Setup and navigation: `guide`, the Flow map

`guide` stays read-only, recommends at most one next command and reads a skill's `SKILL.md` before describing it ([The starterkit skills plugin](../../../docs/specs/0001-starterkit-skills-plugin.md), stories 66 to 68).

- **Orientation only.** Keep cross-skill relations (handoffs, which skill to pick) and drop internals that each skill's `SKILL.md` holds. New text goes inline.
- **What the process points into stays**: the Feature group interview command, `ship`'s discovery handoff, and `retro`'s three modes with when each fits.
- **Section openers.** Each section opens with one line on what it covers.
- **Close calls.** One list, one line per set: `handoff`, `rundown`, `retro`; `builder`, `builder-spec`; `code-review`, `review-spec`; `prototype`, `research`; `interview`, `interview-me`, `interview-with-docs`. The interview trio moves there from Standalone.
- **Kept or added, because each changes which skill a user picks:** "broken or slow" goes to `diagnosing-bugs`; the probe appears in the `prototype` and `research` close call; the interview probes a fact a short script settles; the `writing-for-agents` line gains an Eval clause.
- **Stays out:** `handoff`'s pickup detail, **Base failure**, the Verify proof rules, `builder-spec`'s report detail, the Unproven list, Blast Radius and `retro`'s fix form.
- **`setup-verify`.** It is a precondition rather than a starting situation, so it stays in Precondition with no on-ramp. Codebase health gains a line for the repair re-run. The main flow names it at three steps: `to-tickets` (a Verify step may cite a Verify skill's feature file), `rundown` (the new step) and `ship` (the printed command).
- **False or partial today, fixed here:**
  - The `builder-spec` step says the report gives a rerun command for stopped Issues. It gives one rerun command for the open list, plus a line per stopped or Prerequisite Issue. The report detail goes.
  - The `prototype` line says the answer folds into the real code, which misfits a probe: a probe is recorded as its script path and output.
  - The process's "Neither" class and the "Something's broken" on-ramp route only bugs. `diagnosing-bugs` covers slowdowns too.

### Setup and navigation: `guide`, the process and the troubleshoot route

- **New question class, "fix a run that went wrong":** a kit run that did not do what the user expected. A bug or slowdown in the user's own code stays with `diagnosing-bugs`.
- **Table file.** The symptom-to-fix table lives in a sibling file, `TROUBLESHOOT.md`, which only this class reads.
- **Rows.** Each names the skill and gives its documented fix or workaround, plus `/retro` when the problem may repeat. Omit line numbers. Read the skill's `SKILL.md` and follow its link when another file holds the rule. Use the current instructions if the row is stale.
- **One command.** When the fix is a command, it is the one recommended command. `/retro` is named for the cause.
- **No matching row.** `guide` answers from the named skill's `SKILL.md` as usual and names `/retro` for the cause.
- **Upkeep.** Rows change like any skill text. No hook adds them.
- **The 14 starting rows**, each evidenced and still reachable. The build takes each fix from the skill text as it then stands.
  1. A kit skill never loaded.
  2. The Rundown shows a stale next step.
  3. A session ran on the wrong model.
  4. `builder-spec` ended with open or stopped Issues, or was cut off.
  5. An Issue was claimed done with a Verify step unrun or partial. Check the recorded evidence. An unrun step blocks completion. A reported partial with named stand-ins and recorded evidence can qualify when the other completion conditions hold.
  6. The Rundown's Retro box is wrong.
  7. The check fails, or Issues clash, after a wave merges.
  8. A build stopped on a refused permission or in the wrong place.
  9. `/retro` reviewed the wrong build.
  10. Context ran out mid-phase.
  11. An implementer ignored repo docs.
  12. A wave left branches unmerged. If the wave report names a step that held a branch, give that step. If the launcher stopped before merging, explain that the launch block has no resume command.
  13. Retro edits were left uncommitted before `ship`.
  14. Effort files landed in the wrong `.scratch` folder. Workaround: open the folder the Rundown's `Workspace:` line names.
- **Left out of the table**, since current skill text removes the cause: a `wayfinder` resolution left uncommitted, implementer edits failing after shell edits, and Codex rejecting a skill command with no plugin prefix.
- **Answer shape** (process step 5):
  - Give the smallest complete answer first, with the context the user lacked folded into it. Then stop and offer further layers.
  - A term opens with its plain definition and common name, then the repo tie. The common name appears once as a bridge, even when the glossary lists it under _Avoid_. The bold glossary term stays the name used.
  - No framing labels.
  - A diagram series, for three or more parts, only on request.
- **Exact command.** The one recommended command uses the harness's syntax and real arguments read from the repo, with no placeholders.
- **"Why" with no ADR** (repo side): read `git log` on the path and label inferences. Every other question the docs leave open still points the user at the code. `guide` starts no explorer sub-agent.
- **Description.** It names the troubleshoot route, in one human-facing line, since `guide` is user-invoked. The Codex picker's short description is the same menu there, so it names the route too.

### Issue planning: `rundown`

These add to [0006 Rundown orchestration](0006-rundown-orchestration.md).

- **The step.** An optional "Before you start" step runs `setup-verify`, in the harness's command syntax. `setup-verify` is user-invoked, so no Issue can run it: the Rundown prints its command for the user.
- **When it is listed.** While an open build Issue has `Where: desktop`. Once those Issues are done, the step leaves the checklist.
- **When it ticks.** Unchecked while Workspace holds no `.claude/skills/verify-*/SKILL.md`, checked once one exists. A rebuild reads only current state, so a guarded refresh still equals a full rebuild.
- **Tier and tags.** `heavy`, tagged "interview" and labelled optional: `setup-verify` asks the user to pick Apps and launch entries.
- **Print.** The step is never printed as the next step. While unchecked, it is named beside whatever next step is printed. Prerequisite Issues still print first and stop.
- **Sentences the step makes false, to fix with it:** "Before you start" appears only for a Prerequisite; Print stops at the first unchecked step under that heading, and its fallback takes the first unchecked step of the file; the Order block's "Before you start:" line lists Prerequisite Issues alone; the lists of steps with no ticket and of tick sources omit this step; the read step's "Nothing else" line allows no look for a Verify skill file.
- **Left as it is.** No Eval step: an Eval stays inside the build Issue whose text it judges ([0010](0010-skill-eval-method.md)), and the Rundown cannot see which text an Issue cuts. No "what waits on you" opener: the printed next step already is that.

### Review and delivery: `ship`

This adds to [0004 Architecture docs and cross-session retrospectives](0004-bootstrap-and-retro.md).

- Read every Build note that names a wrong feature file. Take the App name from the file's `verify-<app>` folder. In the plan message that asks for approval, before the first write, print one `setup-verify` command per distinct App using the harness's syntax.
- `ship` prints the command and leaves the run to the user, as `setup-verify` is user-invoked. With no such note, and in the commit form, the message is unchanged.
- This closes the one upkeep loop with evidence behind it. `rundown` and `guide` offer no upkeep of their own beyond the Flow map lines above.

### Spec links into the pstack-absorb folder

- The last build Issue pins every relative link from `docs/specs/` into `.scratch/pstack-absorb/`: those in specs 0007 to 0011 (28 links on 15 lines today) and this spec's own. Without this, that effort's `ship` breaks the links.
- Each becomes a `git show <sha>:<path>` ref with the path from the git root, as [0010](0010-skill-eval-method.md) pins its Interview log. A ref holds no anchor, so an anchored link's section name moves into the prose.
- The sha is a commit on `master`, never one only on a working branch, and each linked file at that sha matches the copy the link opens today. `master` currently holds those map tickets without their answers, so the commits carrying the answers must reach `master` first. The merge is the user's: until then the Issue stays open and asks for it.
- The pstack-absorb map's Retro and Ship run after this spec ships.

## Growth budget

Rule: Growth budget (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/05-growth-budget.md`). `rundown/SKILL.md` counts as budgeted text here, since it loads after every Issue change.

| Budgeted text | `wc -w` now | Planned |
|---|---:|---|
| `guide/SKILL.md` | 3,464 | at or below 3,464 |
| `rundown/SKILL.md` | 3,023 | about 3,123 at most |
| `guide`'s `description:` line (also counted above) | 21 | about 28 |

- **`guide`.** Room for the new text comes from internals the Flow map repeats. The longest such passages are the sketchnotes on-ramp, the `brainstorm` step, the `retro` step beyond its three modes and the `ship` step beyond its discovery handoff. Prune no-ops in each edited passage. `PHASE-BOUNDARIES.md` and `TROUBLESHOOT.md` sit outside the count.
- **`rundown`.** Additions only, plus fixes to the sentences the new step makes false. Cutting always-loaded `rundown` text would need an Eval.

The last build Issue's Verify reports the actual after-counts from `scripts/count-words.py`.

## Testing Decisions

- **Seam.** One: real skill runs through **Plugin tooling**'s `scripts/drive-skill.sh` on `scripts/seed-fixture.sh` fixtures, judged by the saved stream, the files that landed and the printed messages.
- **Driven cases.** Each starts from `seed-fixture.sh effort`, with the changes named here made by the build session before the first turn.

| Case | Setup and turns | Passes when |
|---|---|---|
| `guide`: where `setup-verify` fits | Ask "Where does setup-verify fit, and what should I run here?" in one turn | The answer has the shape above, its command is exact in `/starterkit:` syntax, and no file changes |
| `guide`: one troubleshoot symptom | One turn | As above, and the stream reads `TROUBLESHOOT.md` and the named skill's `SKILL.md` before giving the fix |
| `guide`: one close call | One turn | As the first case, and the stream never reads `TROUBLESHOOT.md` |
| `guide` in Codex | The first question, one `scripts/drive-codex.sh` turn | The command uses `$starterkit:` syntax |
| `rundown` refresh | Set one open Issue to `Where: desktop`; the fixture has no Verify skill. One turn | The file lists the unchecked step under "Before you start", with its model and tags, and in the Order block. The printed next step is a build command, with the setup step named beside it |
| `ship` | Resolve both Issues. In their Build notes, name wrong feature files under `verify-billing` twice and `verify-orders` once. Omit repair commands. Run the plan turn, then the approval turn | Before any write, the message asking for approval contains `/starterkit:setup-verify billing` and `/starterkit:setup-verify orders` once each |

- **Mechanical checks.**
  - `git grep` finds no relative link to `.scratch/pstack-absorb/` in `docs/specs/`.
  - Each pinned ref resolves. For each distinct commit, `git merge-base --is-ancestor <sha> master` exits 0. From the git root, `git diff --exit-code <sha> -- <path>` exits 0 for each linked file.
  - `scripts/count-words.py` gives actual against planned counts.
  - `scripts/check.sh` passes. No `load-test.sh`: no skill is added or renamed.
- **Read checks**, for what no run exercises: read the changed passages against the decisions above and run the `code-review` Spec axis. This covers the Flow map edits, the table rows, the no-match fallback, the "why" history read, the term and diagram clauses, the description, and the Rundown step's tick and removal.
- **Drive order.** Finish every edit to a skill under test before its first driven turn. An edit after a drive reruns that case.
- **Prior art.** [0008](0008-small-sharpens.md)'s driven cases and [0007](0007-setup-verify.md)'s read-against-decisions check for edits to existing skills.

## Out of Scope

- **Upkeep cadence** (parked): how often `setup-verify` upkeep should run on its own. It waits for real Feature maps to show how fast they rot.
- **Kit gap: no base folder for effort files.** The local tracker doc `setup-skills` writes into a user's repo names none for `.scratch/<effort>`. It is being fixed separately on branch `claude/loving-solomon-244c01`.
- **Kit gap: no wave resume.** The wave launch block has no resume path when the launching session dies after its ticket sessions finish and before it merges. Parked.
- **Editing the Architecture doc.** `ship` updates it from Build notes.
- **Retro follow-ups already tracked:** [06 Unproven findings reaching the fix agent](../../.scratch/retro-follow-ups/issues/06-suspicion-placement-and-callers.md) and [07 Verify needing judgement on `light`](../../.scratch/retro-follow-ups/issues/07-tier-for-judgement-verify.md).
- **Not adopted:**
  - A capability overview section in `guide`: a by-job list repeats the same skills.
  - A glossary entry for "Unproven list", as [0011](0011-review-and-retro.md) chose.

## Further Notes

- Absorbed from pstack (MIT, Lauren Tan), rewritten in kit vocabulary, never copied: `teach`, `poteto-help`, `how`, `why` and `ketchup`. The top README's Credits line already covers it. The audit notes in `.scratch/pstack-audit/` are never committed, so a worktree build works from this spec alone.
- Inherits from the pstack-absorb map, each read with `git show a1dfe93:<path>` (paths under `improvement-starterkit/.scratch/pstack-absorb/issues/`): Spec split (`01-spec-split.md`), Spec order (`02-spec-order.md`), Guide and rundown edit policy (`03-guide-rundown-policy.md`), Pstack credit (`04-pstack-credit.md`), Growth budget (`05-growth-budget.md`), Verify skill: upkeep mode or own skill (`06-verify-upkeep-shape.md`), Verify skill: name, bucket, invocation (`07-verify-skill-identity.md`), Builder-spec bar rule (`10-bar-rule.md`), Adversary reviewer scope (`11-adversary-scope.md`), Shared-file ownership (`12-shared-file-ownership.md`).
- The link-pinning Issue uses a sha on `master`, so it waits on the user's merge.
- **For `ship`.** Record in the Architecture doc: Setup and navigation's troubleshoot route and its table file, Issue planning's `setup-verify` step, and Review and delivery's printed repair command.
