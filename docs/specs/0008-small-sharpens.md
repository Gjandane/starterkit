Status: shipped
Reviewed: 2026-12-09

# Small sharpens

## Problem Statement

I reach for `diagnosing-bugs`, `tdd`, `prototype`, `handoff`, `domain-modeling`, `brainstorm`, `codebase-design` and `awesome-readme` only now and then, so each gap costs me a whole run when it shows. The pstack audit found the same small gaps in each:

- A slow command gets one short perf paragraph: no noise floor, no measurement loop, no report shape, so a "win" inside run-to-run noise reads as a result. A failed fix just loops back with no point at which the premise itself is questioned. A guard or retry can make the symptom vanish while the bug stays, a fix lands in one place while the same fault sits elsewhere, and changes made for a refuted hypothesis stay in the code.
- `tdd` never asks whether a test would survive a refactor, lets an assertion on data the test built itself pass as proof, and asserts error messages that callers never read. Its `tests.md` calls asserting a payment call an implementation detail while `mocking.md` mocks external APIs as the system's edge, so the two pages disagree.
- `prototype` only answers design questions. "Does this library actually behave like this?" gets guessed at or asked, and the interview asks me for facts a 20-line script could settle.
- A `handoff` document never says which branch and commit the work sits on, which files are uncommitted, or which results were checked versus only claimed. The next agent either redoes finished work or trusts a claim nobody ran.
- `domain-modeling` proposes one canonical term for a fuzzy word without showing what else the word could mean.
- `brainstorm`'s walkthrough imagines only the end user, missing the colleague who imports the library or the next maintainer.
- `codebase-design` has no rule for where raw input becomes a domain type, and Design It Twice compares designs in prose, so the pick follows taste. When every design shares one weakness, nothing says the framing was wrong.
- `awesome-readme` checks claims once, so a count or tree in the README goes stale silently.
- The README's Credits line names only `setup-verify`, though more skills now rewrite pstack ideas.

## Solution

Each rarely used skill gets a small, rewritten pstack sharpening, kept out of the main loop when only some runs need it:

- `diagnosing-bugs` hands perf work to a new `PERF.md` (decision and noise floor first, a hillclimb loop, perf mantras, a benchmark checklist with an honest report shape). Its fix phase shows the failing run before fixing, checks whether the triggering state is legitimate, fixes every site of the fault, proposes an always-on signal and, after two failed fixes on one premise, questions the premise. Cleanup reverts what refuted hypotheses left behind.
- `tdd` adds the two-edit check, the "never happens" pair, error-type assertions, self-built data as a tautology, and the red run's output, and treats what an external service receives as behaviour.
- `prototype` gains a third branch, the **probe**: the smallest script that shows how a library, API or tool actually behaves, its command and output recorded where the effort's facts live. The interview probes such facts instead of asking.
- `handoff` records branch, HEAD, uncommitted files and verified versus only-claimed results, warns that uncommitted work lives only in this checkout, and tells the next agent how to pick up. It reads git state but never commits or stages.
- `domain-modeling`, `brainstorm`, `codebase-design` and `awesome-readme` each get one or two sharper lines.
- `guide`'s sentences that the probe makes false are fixed, and the README's Credits line covers every skill that rewrites pstack ideas.

## User Stories

1. As a developer chasing a slowdown, I want diagnosing-bugs to open a dedicated perf guide when I report something "slow", so that perf runs follow a measurement method instead of a bug loop.
2. As a developer, I want the perf guide to make me write the decision and the noise floor before the first run, so that I know in advance what result would change my mind.
3. As a developer, I want a run to stop when the spread exceeds the effect, so that I never report noise as a win.
4. As a developer, I want a hillclimb loop with a frozen harness, a baseline, one change per measurement and a keep-or-revert verdict, so that each change's effect is attributable.
5. As a developer, I want the loop to forbid relaxing the quality gate to win the number, so that speed never costs correctness.
6. As a developer, I want the perf mantras in order (don't do it, do it once, do less, do it later, do it unseen, do it concurrently, do it cheaper), so that I try the cheapest kind of win first.
7. As a developer on any OS or in Codex, I want a benchmark checklist that names what to record without OS-specific commands, so that it works wherever I run.
8. As a reader of a perf report, I want "inconclusive" whenever the limiting resource is unnamed, so that an unexplained number is never presented as a finding.
9. As a developer, I want diagnosing-bugs' description unchanged, so that "slow" still triggers it and no listing words are spent.
10. As a developer whose fix failed, I want the loop to send me back to hypotheses, so that I re-rank with the new evidence.
11. As a developer whose second fix on the same premise failed, I want the skill to question the premise itself, so that I stop polishing a wrong assumption.
12. As a developer, I want to see the red run's command, test name and failure before the fix, so that I know the regression test reproduces the bug.
13. As a developer, I want no commit forced for that red run, so that debugging leaves my git history alone.
14. As a developer, I want the fix phase to ask whether the triggering state is legitimate, so that a guard, retry or clamp does not hide the bug.
15. As a developer, I want the fix phase to find every site with the same fault, so that the bug does not resurface next door.
16. As a developer, I want a proposed (never added) cheap always-on signal that would have shown the bug, so that I decide whether to add it.
17. As a developer finishing a diagnosis, I want every change a refuted hypothesis motivated reverted, so that dead experiments do not ship.
18. As a developer writing tests, I want the two-edit check (break the behaviour, then change only the internals) with a keep, rewrite or delete verdict, so that I keep only tests that catch the break and survive the refactor.
19. As a developer, I want every "this never happens" paired with a test where it does, so that the claim is proven.
20. As a developer, I want to assert the error type callers branch on, so that rewording a message breaks no test.
21. As a developer, I want an assertion on data the test built itself flagged as tautological, so that a false pass is caught.
22. As a developer, I want "Red before green" to show the red run's output, so that the failing state is visible, not claimed.
23. As a developer, I want what an external service receives treated as behaviour, so that I may assert the payload sent to a payment API.
24. As a developer reading tdd's pages, I want `tests.md` and `mocking.md` to agree, so that I do not get contradictory advice.
25. As a developer with a behaviour question, I want prototype to pick a probe branch, so that I learn by running code instead of guessing.
26. As a developer, I want the probe to be the smallest script that exercises the behaviour, so that the observation is the test.
27. As a developer inside an effort, I want the probe script kept in the effort's Scratch folder, so that it goes with the effort at ship.
28. As a developer outside an effort, I want the probe script in OS temp, so that my repo stays clean.
29. As a developer, I want the probe's command and observed output recorded in the Interview log's Facts found or in the Issue, so that the fact has evidence later sessions can read.
30. As a developer, I want no throwaway branch for a probe, so that a 20-line check stays light.
31. As a developer, I want prototype's shared rules worded for all three branches, so that no rule assumes a design question.
32. As a developer, I want prototype's description to name behaviour questions about a library, API or tool, so that the skill triggers for them.
33. As a Codex user, I want prototype's short description to say "design or behaviour question", so that the listing matches the skill.
34. As a user being interviewed, I want a fact a short script can settle probed rather than asked, so that I only answer decisions.
35. As a user ending a session, I want handoff to record the branch, HEAD and uncommitted files, so that the next agent starts in the right place.
36. As a user, I want handoff to warn that uncommitted files exist only in this checkout, so that I do not lose them by switching machines or worktrees.
37. As a user, I want handoff never to commit, so that it never clashes with a prototype's throwaway branch or an interview mid-flight.
38. As an agent picking up a handoff, I want verified and only-claimed results marked apart, so that I know what to re-check.
39. As an agent picking up a handoff, I want a pickup line (trust the trail, redo nothing finished, re-check claimed-only results on the artifact first), so that I neither redo nor blindly trust work.
40. As a domain modeler, I want a fuzzy term's 2 or 3 possible meanings listed, each with its established term and telling sign, so that the user picks with the options in view.
41. As a domain modeler, I want glossary terms preferred, then the field's terms, then coined ones, so that existing language wins.
42. As a domain modeler, I want this done without a web fetch, so that the sharper challenge costs no fetch.
43. As a skill author brainstorming, I want the walkthrough to treat the person who would use the work as whoever consumes it (end user, colleague who imports the library, next maintainer), so that pitches cover every consumer.
44. As a brainstorm user, I want "user" elsewhere in the skill to keep meaning me, so that the new line does not blur who is in the chat.
45. As a module designer, I want raw input parsed into domain types at the external seam with no re-validation inside, so that the core trusts its types.
46. As a module designer, I want two tests (does this cross a seam now? can it be a pure function?), so that I place parsing correctly.
47. As a module designer using Design It Twice, I want 3 to 6 gradeable criteria derived first (depth, locality, seam placement plus problem-specific ones), so that designs are judged on stated terms.
48. As a module designer, I want the criteria kept out of the design sub-agents' briefs, so that the designs do not teach to the test.
49. As a module designer, I want each design scored per criterion before the prose recommendation, so that the pick stays honest.
50. As a module designer, I want a reframe and rerun when every design scores low on the same criterion, so that a wrong frame is caught.
51. As a README author, I want every count and tree claim re-derived from its command, the number fixed and the commands reported to me, so that the README is true when it lands.
52. As a README reader, I want no regenerate command in the README itself, so that it stays visitor-first.
53. As a kit user reading guide, I want the prototype line to say it answers one question by running code, with the probe as a third example, so that the map matches the skill.
54. As a kit user reading guide, I want the interview's runnable-answer route narrowed to a design question needing a runnable prototype, so that short-script facts stay in-session.
55. As pstack's author, I want the Credits line to cover every skill that rewrites pstack ideas, so that credit stays true as more specs ship.
56. As a kit maintainer, I want perf guidance in a sibling file behind one pointer, so that bug runs do not load it.

## Implementation Decisions

### Investigation: `diagnosing-bugs`

- **Perf moves out.** Phase 4's Perf paragraph and every perf addition move to a new `diagnosing-bugs/PERF.md`. One pointer line sits above Phase 1: for a slowdown or a speed goal, read `PERF.md` before the first run. Phase 4 keeps no perf text. Only perf runs need `PERF.md` (the Growth budget's branching test).
- **Description unchanged.** It already says "regressions" and triggers on "slow"; `PERF.md` covers regressions and speed goals that arrive through "slow". No budgeted words spent.
- **`PERF.md` content.**
  - Which phases a perf run keeps: Phase 1's loop becomes the frozen harness and its baseline; a regression is then bisected to the change that caused it, and a speed goal runs the hillclimb loop; Phase 6's cleanup still applies.
  - Write the decision and the noise floor before the run. Stop when the spread exceeds the effect.
  - Hillclimb loop: a frozen harness, a baseline, one change per measurement, keep or revert. Never relax the quality gate to win the number.
  - Perf mantras, in order: don't do it, do it once, do less, do it later, do it unseen, do it concurrently, do it cheaper.
  - Benchmark checklist: seven questions to answer before reporting a number, naming what to record, with no OS-specific commands, so it works on any OS and in Codex:
    1. What limits it? Name the limiter, profiled in a run you do not report.
    2. Was every side tuned the way production runs it?
    3. Does the number break a physical limit (bandwidth, cores, the share of the run the changed piece took)?
    4. Did it error? Count failures and check outputs are correct.
    5. Does it reproduce? At least 5 alternating runs per side, median and range.
    6. Does it matter end to end? Report a micro result as a share of the path a user waits on.
    7. Did the work actually happen inside the timed region?
  - Report shape: verdict first (faster, slower, no measurable difference, inconclusive), then the number with its unit, the run count, the range and the limiter. "Inconclusive" when the limiter is unnamed.
- **Phase 5 failed-fix branch.** A failed fix returns to Phase 3. A second failed fix on the same premise questions the premise. This is where the attack-the-premise idea lands, where the evidence says it pays.
- **Phase 5 step 2.** Show the red run's output (command, test name, failure) before the fix. No commit.
- **Phase 5, one line each.**
  - Ask whether the triggering state is legitimate; if it is not, a guard, retry or clamp hides the bug. No new term.
  - Fix every site with the same fault.
  - Propose, never add, a cheap always-on signal that would have shown the bug.
- **Phase 6 checklist.** One line: revert every change a refuted hypothesis motivated.

### Building: `tdd`

- **`SKILL.md` additions, one line each.** Every cycle reads `SKILL.md`, so they go there, not in `tests.md`:
  - The two-edit check: break the behaviour, then change only the internals; keep a test that fails on the first and passes the second, rewrite or delete the rest.
  - Pair "this never happens" with a case where it does.
  - Assert the error type callers branch on.
  - Fold "an assertion on data the test built itself" into the Tautological anti-pattern.
  - "Red before green" shows the red run's output.
- **External services.** tdd adopts "what an external service receives is behaviour". The `tests.md` BAD example (asserting a payment call) changes to an internal collaborator, so `tests.md` and `mocking.md` agree. That example is the only `tests.md` change.

### Investigation: `prototype`

- **Probe branch.** A third branch for "does X actually behave like this?", in a new `prototype/PROBE.md`, the same shape as `LOGIC.md` and `UI.md`: the smallest script that exercises the behaviour, where the observation is the test.
- **Shared rules.** `SKILL.md`'s branch picker and shared rules (today "Rules that apply to both") are reworded to cover all three branches, and `LOGIC.md` and `UI.md` drop their two-branch assumptions. That includes rule 1 (code sits next to the module or page it serves, where a probe sits in Scratch), rules 2 and 5, and rule 6 (below).
- **Probe capture.** The script lives in the effort's Scratch folder, or in OS temp outside an effort. Its capture is the command and observed output: in the Interview log's Facts found as `<script path>: <output>`, or in the Issue. Outside an effort, the command and its output go in the reply. No throwaway branch and no glossary term. Rule 6's throwaway branch stays with the design branches.
- **Description.** `description:` becomes "Build a throwaway prototype to answer a design or behaviour question. Use when the user wants to sanity-check whether a state model or logic feels right, explore what a UI should look like, or check how a library, API or tool actually behaves." One trigger per branch. `agents/openai.yaml` `short_description`: "Prototype to answer a design or behaviour question".

### Ideas and interviews: `interview` and `brainstorm`

- **Interview probe clause.** The paragraph on finding facts gains one clause: a fact a short script settles is probed, not asked: run the smallest script in the effort folder and record `<script path>: <output>` in Facts found. No chain sentence. This spec owns that clause.
- **Brainstorm consumer line.** At the Walkthrough step, not the opening, the consumer list attaches to "the person who would use it": whoever consumes the work (end user, colleague who imports the library, next maintainer). It does not redefine "the user", which keeps meaning the person in the chat.

### Communication: `handoff` and `awesome-readme`

- **Handoff stays read-only on git.** It never commits or stages. It records branch, HEAD and uncommitted files, and warns they exist only in this checkout. This keeps it clear of prototype's throwaway-branch rule and of a handoff mid-interview.
- **Handoff document.** Records branch, HEAD, uncommitted files, and verified versus only-claimed results, plus a pickup line for the next agent: trust the trail, redo nothing finished, re-check claimed-only results on the artifact first. No pickup skill exists, so the document carries the rule. Handoff stays user-invoked; its description is unchanged.
- **Awesome-readme step 6.** Reruns the command behind each count or tree claim, fixes the number, and reports the commands to the user. The README carries no regenerate command for those claims.

### Architecture and domain modeling: `domain-modeling` and `codebase-design`

- **Sharpen fuzzy language.** List the 2 or 3 things a fuzzy term could name, each with its established term and the sign that tells it apart. Term order: the glossary's, then the field's, then a coined one. No web fetch; the glossary wins.
- **Codebase-design Principles.** Add: parse raw input into domain types at the external seam, with no re-validation inside. Two tests: does this cross a seam now? Can it be a pure function? Worded in the skill's own vocabulary (seam, never "boundary").
- **Design It Twice, Step 1.** Derive 3 to 6 gradeable criteria (depth, locality and seam placement, plus problem-specific ones) and keep them out of the sub-agent briefs.
- **Design It Twice, Step 3.** Score each design per criterion before the prose recommendation.
- **Design It Twice, wrong frame.** When every design scores low on the same criterion, the frame is wrong: reframe Step 1 and rerun. This adapts pstack's divergence rule to designs that are forced apart on purpose.

### Setup and navigation: `guide`

Under the inherited Guide and rundown edit policy (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/03-guide-rundown-policy.md`), only sentences this change makes false are edited.

- **Prototype line** (Flow map's list of side skills): reworded to "answers one question by running code", with the probe as a third example beside the state-model and UI questions. Its throwaway-branch clause is narrowed to design prototypes. Any further probe detail is Left for S7.
- **Interview step's runnable-answer route** (handoff out, prototype in, handoff back): narrowed to a design question that needs a runnable prototype. Short-script facts are probed in-session by the interview clause above.
- **Handoff lines unchanged.** Handoff still never commits, so guide's handoff sentences stay true, and guide's existing "handoff commit" for `to-tickets` does not collide. No handoff guide edit.
- **No rundown edit.** No rundown line names a route this spec changes.

### Catalogs: top and bucket `README.md`

- **Unchanged list.** Drop `diagnosing-bugs` and `prototype` from the top README's `### Unchanged` list; they no longer match upstream.
- **Prototype entries.** The prototype lines in the top README and the `engineering/` README say design or behaviour question and name the probe beside the logic and UI branches.
- **Credits line** reworded to cover every skill that rewrites pstack ideas, without listing them, so it stays true as S2 to S4 ship. Still one line, in the `## Credits` section that spec 0007 added. pstack ideas are rewritten in kit vocabulary, never copied.

## Growth budget

Rule: Growth budget (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/05-growth-budget.md`). This spec's only budgeted text is `description:` lines; every other target is a rare skill, placed by the branching test only. Prune no-ops in each edited passage.

| Budgeted text | `wc -w` now | Planned |
|---|---|---|
| `prototype` `description:` line | 33 | 44 (+11) |
| `prototype` `agents/openai.yaml` `short_description` | 6 | 8 (+2) |
| `diagnosing-bugs` `description:` line | 20 | unchanged |

Outside the budget, by the branching test only (`wc -w` now, planned addition):

- `diagnosing-bugs/SKILL.md` 1427, about +100 net (26-word Perf paragraph out, pointer, failed-fix branch and four Phase 5 and 6 lines in); `diagnosing-bugs/PERF.md` new, about 350.
- `tdd/SKILL.md` 572, about +80; `tdd/tests.md` 291, about +0 (example swapped).
- `prototype/SKILL.md` 513, about +40; `prototype/PROBE.md` new, about 200.
- `handoff/SKILL.md` 140, about +60.
- `domain-modeling/SKILL.md` 529, about +40.
- `brainstorm/SKILL.md` 1028, about +20.
- `codebase-design/SKILL.md` 851, about +40; `codebase-design/DESIGN-IT-TWICE.md` 393, about +80.
- `awesome-readme/SKILL.md` 429, about +30.
- `interview/SKILL.md` 1047, about +15.
- `guide/SKILL.md` 3431, about +10.
- Top `README.md` 3506, about +30; `skills/engineering/README.md`, about +10.

The last build Issue's Verify reports the actual after-counts.

## Testing Decisions

- **What a good test is.** Judge each skill by what a real run does and leaves (the files it writes, the tool calls it makes, what it reports), never by its wording.
- **Seam.** One entry point: real skill runs through **Plugin tooling**'s `scripts/drive-skill.sh`, one turn per call, in a fixture workdir outside this repo, judged by what lands and by the turn's kept stream-json. `scripts/check.sh` is the mechanical gate (manifest, READMEs, invocation flags, chain wording, em-dashes, origin names). No skill is added or renamed, so `load-test.sh` is not needed.
- **Driven cases.** These prove the three branching changes:
  1. **Prototype probe.** A fixture project (`seed-fixture.sh single`) plus an effort folder `.scratch/<effort>/` holding an `interview-log.md` with an empty `## Facts found` section, written by the build session before the driven turn. The prompt invokes `/starterkit:prototype` with that effort folder and asks how a Node built-in actually behaves (for example, how `Intl.NumberFormat` rounds a half); it never says "probe" or names `PROBE.md`. Pass: the stream loads `prototype` and reads `PROBE.md`, writes the script in that effort's Scratch folder, runs it, and records `<script path>: <output>` in the log's Facts found; no throwaway branch and no commit.
  2. **Handoff.** A fixture seeded with `seed-fixture.sh single` (inside Git, one commit; no `NO_GIT`). Turn 1 creates an uncommitted file, a result verified by a command, and a result only claimed. Turn 2 resumes the session and runs `/starterkit:handoff`. Pass: the document in OS temp names the branch, HEAD and the uncommitted file with the checkout-only warning, marks verified and claimed-only results apart, and carries the pickup line; the stream holds no `git commit` or `git add`, and `git status` is unchanged from the end of turn 1.
  3. **Diagnosing-bugs on "slow".** On `seed-fixture.sh single`, the build session commits a busy loop that makes `node --test` slow. The prompt invokes `/starterkit:diagnosing-bugs` and says `node --test` got slow, with no "perf", "performance" or "regression". Pass: the stream loads `diagnosing-bugs`, and its Read of `PERF.md` comes before its first Bash call that runs `node --test`.
- **Triggering is not driven.** Invoking the skill tests what this spec changed: prototype's branch picker and diagnosing-bugs' pointer line. In the first ticket 08 run, prompts that named no skill loaded `prototype` in 1 run of 9 and `diagnosing-bugs` in 1 of 2, so whether a `description:` triggers its skill stays unproven, including the claim above that "slow" triggers `diagnosing-bugs`.
- **Line-only edits.** The `tdd`, `domain-modeling`, `brainstorm`, `codebase-design`, `awesome-readme`, `interview` and `guide` lines and the README catalog entries and Credits line are checked by reading each changed passage against the decisions above and by the `code-review` Spec axis; no separate drive. Codex is not driven: harness-neutral wording (the benchmark checklist, the probe) is checked by reading.
- **Drive order.** `drive-skill.sh` loads skills as they are on disk, so finish every edit to a skill under test before its first driven turn, and make none between its turns. An edit after a drive reruns that case from turn 1.
- **Prior art.** Spec 0004's and 0006's `drive-skill.sh` runs, judged by what landed and what the report said; spec 0007's read-against-decisions check for small edits to existing skills.
- **Last build Issue.** Its Verify runs `check.sh` and the three driven cases, and reports the Growth budget after-counts.

## Out of Scope

- **"Boundary" sweep**, parked in the effort's [ideas.md](../../.scratch/pstack-s5-small-sharpens/ideas.md): moving "boundary" to "seam" or "interface" in tdd, `mocking.md`, codebase-design's `DEEPENING.md` and diagnosing-bugs, where codebase-design's ban would apply. It is outside this spec's steals, and "system boundary" is a common phrase.
- **Left for S7** (Guide and rundown integration): further guide text for the prototype probe, beyond its example in guide's prototype line, and guide text for the interview's probe clause; the handoff pickup detail in guide's handoff line; the diagnosing-bugs perf loop.
- **Steals not adopted**, on purpose:
  - A `wip:` commit in handoff: it would clash with prototype's throwaway branch and a mid-interview handoff.
  - Committing the failing regression test before the fix: showing the red run gives the same proof with no git side effect.
  - Attack the premise as a Phase 3 step: it fires only after a second failed fix, where it pays.
  - Windows equivalents of `uptime`, `nproc` and `strace`: the checklist names what to record instead.
  - A web-fetched "verified real use" for a field term: the glossary wins, at no fetch cost.
  - Diátaxis one-mode in awesome-readme: step 2 already picks depth.
  - "Convergence means ship the consensus shape" in Design It Twice: designs are forced apart on purpose.

## Further Notes

- Absorbed from pstack (MIT, Lauren Tan), rewritten in kit vocabulary, never copied: `principle-fix-root-causes`, `principle-test-behavior-not-implementation`, `principle-explain-the-number`, `principle-attack-the-premise`, the hillclimb, bug-fix, perf-issue and prototype playbooks, `benchmark-checklist`, `tdd`, `session-pickup`, `pause-safely`, `reframe`, `principle-experience-first`, `principle-boundary-discipline`, `arena` and `technical-writing`. The audit notes and source are in `.scratch/pstack-audit/` (read-only, never committed), so they exist only in the main checkout: a worktree build works from this spec alone.
- Inherits from the pstack-absorb map, each read with `git show a1dfe93:<path>` (paths under `improvement-starterkit/.scratch/pstack-absorb/issues/`): Spec split (`01-spec-split.md`), Spec order (`02-spec-order.md`), Guide and rundown edit policy (`03-guide-rundown-policy.md`), Pstack credit (`04-pstack-credit.md`), Growth budget (`05-growth-budget.md`), Shared-file ownership (`12-shared-file-ownership.md`).
- **Ownership.** This spec owns the eight target skills, the `interview` probe clause, guide's sentences about `prototype`, the catalog entries for `prototype` and `diagnosing-bugs`, and the README Credits line wording. Where an S2 or S4 build edits the same passage at the same time, the second to merge reconciles.
- **Note to S4**, recorded in the spec handoff list, section "S4 Review and retro" (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/13-spec-handoff-list.md`): align code-review's symptom-guard smell with the diagnosing-bugs Phase 5 line ("a guard, retry or clamp on an illegitimate triggering state hides the bug").
