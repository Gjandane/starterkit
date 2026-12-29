Status: building
Reviewed: 2026-12-28
Amends: [0019 Autopilot builder](0019-autopilot-builder.md), [0012 Guide and rundown integration](0012-guide-and-rundown-integration.md) for approved Prerequisites and [0007 Setup-verify](0007-setup-verify.md) for browser checks
Effort: .scratch/autopilot-improvement/

# Autopilot unblocks work and asks when needed

## Problem Statement

I can leave the Autopilot with 20 open Issues and come back to one finished. In Sketchnotes, one obsolete condition held up 13 more. Giving every marked answer up front would have unlocked none of them. In another Effort, a stopped run still offered to build two Issues already finished on the source branch.

I also find out too late that a run needs me. I could have set a budget before leaving. I can only find readers once there is a page to read. If the run skips the entire Issue, I never get that page. If it waits until the end to tell me, I lose the chance to answer while other work continues.

## Solution

Before I leave, Autopilot checks the source branch, triages the Effort, clears blockers it can prove obsolete and finds what each Issue needs from me. The starting chat tells me how much can finish on “go” alone, what each answer unlocks and what I will need to do later. I can give input and limits in one reply. When nothing needs my attention, there is no interview.

The run finishes independent work, including steps later in the same Issue. As soon as that work finishes, the chat sends one request covering everything I can do for that Issue. I can reply from the PC or my phone. If a source merge needs my decision before the run picks an Issue, I can answer in the same chat. Unanswered work stays open.

The report puts my decisions first and compares actual unaided closures with the forecast I saw before leaving. If Autopilot closes 13 of the original 20 Issues unaided and someone else closes one on the source branch, I see 13/20 unaided and 14/20 overall.

When I stay, `builder-spec` shares the check for hidden needs, the brief when help is needed, and the rules for approved Prerequisites and browser checks. Independent work can start while I answer.

## User Stories

1. As a maintainer, I want a resumed run to notice an Effort shipped, so that it never rebuilds work from an old copy.
2. As a contributor, I want new source commits picked up between Issues and after waits, so that my changes reach the next build without interrupting the current one.
3. As a maintainer, I want a conflict resolved only with evidence that both sides survive, so that I can decide ambiguous merges.
4. As a user with many retro findings, I want every eligible Issue reviewed before a run, so that verified work can start while I am away.
5. As a reporter, I want a new test or code change to settle an outstanding question, so that a missing reply need not stall triage.
6. As a maintainer, I want the evidence behind a cleared blocker, so that I can check why dependent work became safe.
7. As a maintainer, I want an unexplained missing file or a rejected Issue to hold only its dependents, so that unrelated work can finish.
8. As an Issue author, I want one place to record every need, so that a limit in Constraints is as visible as a manual Verify step.
9. As a user with older Issues, I want both builders to find needs in blocked work too, so that later work brings fewer surprises.
10. As a user reviewing inferred needs, I want to see the uncertain words and their interpretation, so that I can correct a mistake without answering routine questions.
11. As a user with no decisions to make, I want to skip the interview, so that I can start immediately.
12. As a user about to leave, I want the unaided count first, so that I know whether the run is worth starting.
13. As a user with little time, I want one short list of questions and what each unlocks, so that I can choose which to answer.
14. As a user sharing private material, I want my files and words kept outside Git, so that the setup commit cannot publish them.
15. As a user giving input, I want missing details caught before I leave, so that I can complete the answer while present.
16. As a user funding comparisons, I want one approved ceiling across all related Issues, so that retries and later comparisons cannot silently exceed it.
17. As a test owner, I want unseen material requested only after the candidate freezes, so that the test stays blind.
18. As a reader judging a result, I want to see it before anyone recommends a verdict, so that my judgment stays independent.
19. As a user who approved a Prerequisite, I want either builder to do it first, so that I need only handle my own steps.
20. As a user with browser checks, I want either builder to drive an available browser, so that I need only open Claude Desktop when the App itself matters.
21. As a repo owner, I want to see verified sources before approving tools, so that I can reject an unsafe installation.
22. As a user staying in the chat, I want independent work to start while I answer, so that the attended build keeps moving.
23. As a user whose Issue needs readers, I want the page and every independent check finished first, so that one request covers what remains.
24. As a user away from my PC, I want each request pushed when it arises, so that I can reply while the run is active.
25. As a user answering one of several requests, I want the right Issue resumed from its branch, so that answers and unfinished changes stay separate.
26. As a user unavailable for hours, I want the run to finish its review and accept a later reply, so that neither the run nor my unfinished work is lost.
27. As a maintainer, I want changes to agreements and actions beyond the Grant brought to me, so that I keep control of consequential decisions.
28. As a reviewer, I want evidence covering the actual merged files, so that I can trust the result without paying twice for an identical check.
29. As a returning user, I want the riskiest decisions first and every distinct flagged note tied to its Issue, so that I can act without searching logs.
30. As a user comparing runs, I want unaided closures measured against the original Issues, so that later additions and partial work cannot inflate progress.
31. As a user returning after a rebuild, I want the original and current counts together, so that I can see what finished while I was away.
32. As a Decision ticket author, I want to record whether a choice needs the user, so that readers can distinguish an explicit answer of `none` from an omission.
33. As a user planning a run, I want the forecast to include blocked ready Issues and list unresolved triage separately, so that I can see what an answer might unlock.
34. As a contributor working on the source branch, I want my closures counted separately, so that I can see overall progress and what Autopilot achieved.
35. As a user away from my PC, I want to answer a merge question without an Issue number, so that the run can resume before it has selected any work.

## Implementation Decisions

### Ownership and authority

- **Building** keeps the Autopilot as a script with no model context under [ADR 0004](../../../docs/adr/0004-the-autopilot-is-a-script.md). It reads records, selects one Issue at a time, saves progress and waits out usage limits. The starting chat handles the brief and notifications. Sessions judge evidence. Keep the commands and branch isolation of 0019, including a read-only `plan` that starts no build.
- Autopilot covers one Effort in the local Markdown Issue tracker in Claude Code. It ends with a local branch and report. It neither drafts nor opens a pull request. The attended `builder-spec` retains its selected-spec boundary, parallel work and approval rules.
- Keep common Implementer and end-review rules in `builder-spec`. Both builders refer to the shared Verify rules in `builder/ISSUE-WORK.md`. Each builder owns its exceptions. Apply the same authority limits to review fixes as to builds. Both pause affected work before changing agreed acceptance criteria, Constraints, specs, ADRs or settled decisions.
- The Grant permits ordinary implementation choices and local commits on run branches. The Stand-in reviewer can resolve those choices. The user retains fundamental decisions, tracked removals, pushes, merges out of the run, publishing, spending beyond explicit approval, credentials, new data recipients, extra repairs beyond the limit and Ship. Preserve existing safeguards. No agent supplies a user's answer or verdict.

### Current Issues and blockers

- On resume, before every selection and after every wait, check committed source changes without interrupting the current Issue. Evidence of shipment ends the run even if its copy still lists open Issues. A missing folder alone proves nothing.
- For unfinished work, merge source updates (`master` here) into the run branch. Take clean merges automatically. An agent may resolve a conflict there only with evidence that the result preserves both sides. Otherwise pause the run and ask. Reread the updated Issues and dependencies before selecting work. Skip work already completed elsewhere.
- A conflict before selection belongs to the run. Show the conflicting changes and the decision needed in the starting chat, send the push and list the request ID in `status`. The chat passes the user's words through `reply run <request-id>`. Only a reply matching that outstanding request can authorize the resolution. Apply the decision on the run branch and recheck the merge against the current source. If the conflict remains unresolved, keep selection paused. Otherwise recheck Issues and blockers and resume automatically.
- The script checks local and upstream links. It flags missing files, conditions in words and dependencies on `wontfix` Issues. Skip the `wontfix` Issue itself. For each affected dependency, an agent may clear it on the run branch only with proof the need was met or ceased to apply. Report the change and proof. Otherwise ask and retain the blocker. Preserve all other dependencies and continue unrelated work.
- **Issue planning** supplies the Triage roles and testable brief. Before each Autopilot run, review all `needs-triage` Issues in the Effort together. Revisit `needs-info` when a reply, code change or test result could settle the question. Use a shorter review without invoking the user-only `triage` workflow. Check current code, prior decisions, existing solutions and prior rejections. Reuse current evidence and repeat stale or incomplete checks only.
- Within the Grant the triage agent may set `ready-for-agent` once it verifies the problem and writes a brief with testable criteria. Record missing proof as an outstanding question under `needs-info`. Update user needs against the final brief in the same pass. Refresh the Rundown on Issue creation or status changes. Decision tickets remain outside the build.

### What an Issue needs

- Every new Issue carries one top-level `Needs you` field, including those from **Issue planning** (`to-tickets` and triage), **Building** (Follow-up tickets) and **Review and delivery** (retro findings), whoever writes them. Include Issues filed because of a run. Preserve existing approval rules for filing. Use `none` explicitly when nothing is needed. Keep short `(needs you: ...)` pointers at applicable steps.
- **Issue planning** applies the same rule to every new Decision ticket from `wayfinder`. Record the need or `none` even though Decision tickets never enter a build or its forecast. A missing field means the need is unknown.
- For each need record its kind, what is wanted, when, any written condition and whether the user's own judgment is required. Include criteria and Constraints. One Issue can have several kinds.

| Kind | When to ask |
| --- | --- |
| Input | Before launch unless the Issue specifies a later moment. Preview that need, then have the Issue session verify the moment before collecting anything. |
| Approval with a cap | Before launch, name the unit and scope. Record the user's limit as approval. Check the plan against the remaining allowance and ask before exceeding it. |
| Verdict | Preview it, then show the result when ready. Withhold any recommendation or clue to the suggested verdict when independent judgment matters. |
| Act only the user can perform | Preview it, then ask once the user can act, on or off the PC. |

- Both builders check every open `ready-for-agent` Issue in scope, including blocked ones. For missing fields only, use one `standard` Model tier session across the set. It may consult referenced Issues. Write inferred needs or `none` back once, mark the model as the source and show the findings before starting. Skip this session when all fields exist.
- Show each doubt with the Issue, exact wording and proposed reading. Proceed unless the user corrects it or the build reaches a genuine user-only step. Drop a request only when the Issue gives a condition and evidence shows it does not apply. Include that evidence in the report. An unconditional request stands.

### Brief and answers

- After triage, Autopilot freezes the original set and total for the forecast. Include every open `ready-for-agent` build Issue in the selected Effort, even if it waits on a blocker or the user. Include Issues that triage has verified as ready for the run. List other work separately. Later additions, status changes and restarts leave the original set and total intact.
- After `plan` and before the Grant, the starting chat leads with how many original Issues can finish unaided and what each answer unlocks. Include verified triage results, dependencies and proven clearances in the forecast. Apply run-branch changes under the accepted Grant. Put questions above the supporting evidence. Explain each request in plain words, including why, what to provide and the effect of skipping. Aim for one minute to read and reply. There is no timeout before launch.
- Accept one reply with corrections, early answers, limits and “go”. “Go” alone accepts the Grant and skips optional answers. Silence approves nothing. With no needs or doubts, skip the interview. A new Grant still needs acceptance. An accepted Grant needs no extra confirmation for the brief.
- Before starting, compare each supplied answer with its request. Ask once for missing details. Mark only complete answers as met so `plan` lifts those holds. Skipped or still incomplete answers leave the affected work and its dependents waiting.
- Before either builder starts a paid operation, check the remaining allowance and reserve the operation's maximum cost in one indivisible step. Hold the operation if its cost has no upper bound or exceeds the remaining allowance. Replace the reservation with the actual charge once known. Preserve charges and outstanding reservations across all covered Issues, retries and restarts. Only the user can raise the cap.
- Store early answers, files and approvals in the run's Git-ignored Scratch alongside replies, safe even from the setup commit. Record only that the user answered on the Issue. Other Issues relying on that answer read it from the run. Copy material into tracked files only when the Issue expressly requires it. Ship removes the run's Scratch.
- `builder-spec` forecasts only when help is needed. Use the same counting rule within the selected spec. Lead with the unaided count and what each answer unlocks. Ask up front for available input and limits while starting independent work. Ask later for readers once the page exists. No stand-in answers for the attended user.

### Prerequisites and browser checks

- Both builders can build a Prerequisite approved in the interview or the `to-tickets` quiz. The flag orders it before its dependents. Apply ordinary readiness and verification rules. Only actual user needs prompt a request.
- **Issue planning** changes 0012's Rundown rule only for an approved Prerequisite that is ready for an agent. List it first and offer the `builder-spec` and Autopilot commands wherever each is supported.
- **Issue planning** uses `Where: cli` for browser checks Playwright can perform and names Playwright and the behavior in Verify. Reserve `Where: desktop` for the desktop App itself. Record the exact manual action under `Needs you`. Reassess older labels by the steps. A label alone never holds the whole Issue.
- **Building** gives both builders one Playwright guide through their existing Verify rules. Before a run needing browser checks, prove Playwright works with an available browser. A working setup needs no prompt. For missing tools show the exact downloads and verified sources together and ask once before installing locally.
- The project's Hard constraint applies to every installation, including future Efforts. Verify each exact package or download against the publisher's official documentation or original repository. Never install an unverified download. Without verification or approval leave affected checks open and continue independent work.

### While the user is away

- Before asking, the Issue session completes every independent step, including later steps. Group all requests the user can act on for that Issue into one ask. Keep the Issue open, its unfinished work on its own branch and its dependents waiting. Continue all other ready work.
- Replace the single exit alert with immediate notification of each new ask through the starting chat and a push, plus the end report. Keep unanswered requests visible in `status`. If the chat disconnects, continue independent work and retry undelivered notifications when it reconnects. Use the same route for reserved decisions, including unapproved removals and the repair limit. Report **Needs you** while approval is outstanding.
- Accept the user's own words in that chat on the PC or by phone through Remote Control. Route `reply <NN>` only to the named, set-aside Issue. During a build, keep the answer until the current Issue finishes. Resume the kept branch with the latest work and the usual checks. A numbered reply cannot resolve a run's source conflict.
- When every remaining Issue waits directly or indirectly on the user, start end steps once 30 minutes have elapsed since the last ask. Do not start a new 30-minute wait when independent work ends. A later reply restarts the run under the existing review and resume rules. Waiting never transfers authority.

### Verification and reporting

- Treat checks run beyond an unanswered Verify step as diagnostics only. After the reply, run Verify in the written order on the final revision and record fresh evidence.
- After a merge, Autopilot reuses a passing repo check only when its evidence covers the merged files. Rerun it when files differ or proof is missing. Keep the ordinary Verify evidence, script check and Stand-in review requirements.
- Preserve the end review, retro and Rundown refresh of 0019. **Review and delivery** keeps retro findings filed for later. Report proposed Follow-up tickets separately.
- Lead the Autopilot report with decisions for the user, highest risk first. Give each one line with the recommendation, evidence, risk and question, withholding recommendations for independent judgments. Give each distinct flagged note from builds, merges, fixes and reviews one line naming its Issue. Reuse existing notes without another review.

### Progress against the forecast

Compare closures on “go” alone with the original unaided forecast. Show additions separately. Use the frozen total for both unaided and overall progress. Give each original Issue exactly one state.

| State | What happened | Counts toward |
| --- | --- | --- |
| Closed unaided | Autopilot closed it on “go” alone. | Unaided result, run closures and overall progress |
| Closed with help | Autopilot needed extra input, approval or action to close it, even if supplied before launch. | Run closures and overall progress |
| Closed elsewhere | A committed change on the source branch closed it independently of the run. Skip the work. | Overall progress only |
| Partial | The run started work that remains open, such as a page awaiting readers. | No closures |
| Unstarted | Work has yet to start. | No closures |

Preserve run-end counts beside current counts after replies, reopening or rebuilding. Remove reopened work from current closures. Count it once if it closes again. A closure relying on a late answer is assisted.

## Testing Decisions

Test observable behavior at two existing entry points. Judge **Building**, **Issue planning** and **Review and delivery** by what users see and what changes in Git, Issues and reports. Avoid assertions on prompt wording or internal functions.

### Autopilot command line

Extend **Plugin tooling**'s 0019 temporary Git repos with a fake Claude CLI. Exercise `plan`, `run`, `status`, `reply` and `resume`. Inspect exit codes, session requests, branches, tracked content and reports.

1. Commit source changes during work, during a wait and before resuming. Check that the current build finishes uninterrupted, completed Issues stay skipped and proven shipment ends a stale run. Distinguish a missing folder from shipment. Exercise clean merges, a conflict with proof and one requiring a user decision.
2. Compare a superseded condition with an unexplained missing file and a `wontfix` blocker with unmet criteria. Only supported clearances release work. Retain unrelated blockers and check the proof or request in the report.
3. Supply early text and a file, then inspect the setup and later commits. Only the answer marker is tracked unless copying is required. A dependent Issue uses the same private answer and remaining cap. No spending occurs on “go” alone.
4. Keep a partial Issue off the run branch. Reply while another builds and check the right branch resumes next. With unanswered requests, check just before and at 30 minutes from the latest ask, including independent work lasting longer. Expect **Needs you** and exit 3 after end steps. Reply later and verify recovery.
5. Compare a resumed branch tested with the latest work, an untested combined merge and missing proof. Only the latter two need a fresh repo check. Exercise reserved decisions in builds and review fixes. Check that each of two distinct reviewer notes appears once on its own line with its Issue and a pending removal appears before completed work.
6. Forecast 14 of 20, close 13 on “go” alone and add two Issues. The unaided shortfall remains one. Count a closure that required a prelaunch approval as assisted. Keep a page awaiting readers partial. After a reply, reopening and rebuild, check both sets of counts sum to 20 and only current counts change.
7. Start with 20 ready build Issues after triage, including blocked work and one Issue just marked ready. List two `needs-info` Issues separately. Forecast 14/20. Close 13 unaided and one independently on the source branch. Leave one partial and five unstarted. Check all 20 appear once, the external closure starts no build, and the report shows 13/20 unaided, zero assisted and 14/20 overall. Later readiness of either excluded Issue must leave the comparison unchanged.
8. Force an ambiguous source conflict before the first selection. Check `status` for a request ID and verify no Issue starts. Try a numbered reply, a stale request ID and `resume` alone. None may approve the merge. Send the matching `reply run <request-id>`. Verify the decision on the run branch, recheck a changed blocker and select only eligible work. Replaying the answer must have no effect on another conflict.

### Live builder chats

Use the existing skill drivers on fixture Efforts, one turn per call, following the whole-build checks in [0006 Rundown orchestration](0006-rundown-orchestration.md). Exercise both builders in Claude Code. Use a connected phone for the Remote Control check. A simulated push cannot prove receipt.

1. Replay Sketchnotes at `e17f79e5`. The Spec index shows 0020 superseded 0013. Clearing the conditional release dependency adds 13 to the one reachable Issue. Expect **14 of 20** unaided, a conditional 15th if tests fit an approved limit or prove unnecessary, and five waiting on readers and comparisons. Check the unmarked winter spending limit, the doubtful scripted learner approval and the request for unseen material only after the freeze.
2. Replay Guide and rundown integration at `95e8a80b` with evidence for all 12 link targets. Expect five reachable Issues, no interview and no attended forecast. Repeat with inferred fields saved and check that no further needs session runs. If all checks pass, expect 5/5 closed unaided.
3. Review a mixed Effort with 25 triage candidates, old blocked Issues, new follow-ups and `needs-info` with and without fresh evidence. Verify coverage, testable briefs, explicit needs or `none`, model attribution and correction of doubts. Evidence for one claim cannot substantiate a second. Check the updated Rundown.
4. Refresh Rundown with the approved Offline Save Prerequisite ready for an agent. Follow each displayed whole-build command on a fresh copy. Check that each builder runs the Prerequisite before its dependents. Click Save and type during the save in one Playwright script. Check both slow and fixed behavior. Contrast a step requiring the checkout loaded in Claude Desktop. Test working tools, missing tools, refused installation and an unverifiable source.
5. Try a complete reply, a still-incomplete reply after one clarification and “go” alone. Check the attended builder keeps working. In Autopilot, finish checks on both sides of a reader step, deliver one grouped request immediately and answer from the phone during another Issue. Verify the user sees no recommendation before giving an independent verdict. Check that Verify runs in order on the final revision after the reply, including a fresh run of the later check.
6. Give two parallel `builder-spec` Issues a shared cap of 10 units on a fake service. Have both request 6 units at once. Only one may start. Restart with its reservation outstanding and check the other still waits. Settle the charge at 5 units. A retry for 6 must wait, while a request for 5 can proceed.
7. Disconnect the starting chat before an ask. Check that `status` shows the request and independent work continues. Reconnect and verify the missed notification reaches the user.
8. In a fixture, have `wayfinder` record one Decision ticket that needs the user and another that needs nothing. Check the top-level `Needs you` field on both. Neither enters either builder's work list or forecast.
9. Receive a source conflict request on the phone before any Issue starts. Answer in the starting chat without naming an Issue. Check that the answer reaches the pending run request and selection resumes only after the merge and dependency checks pass.

## Out of Scope

Keep this sequence in both the shared map and this spec so it survives removal of Scratch. Each build has its own Effort and spec and ships before the next starts. Keep questions unique to each later build in its own Interview log.

1. **Delegated decisions, undo and automatic fixes** follow this build. They need recorded needs, replies and dependencies. Substitute answers, provisional changes, expanded removal authority, work awaiting confirmation and automatic new fixes wait for selective undo.
2. **Codex support for Autopilot** follows delegation. Prove usage limits, resume and replies one Issue at a time first.
3. **Parallel Issues** follow Codex support. Scheduling depends on how both harnesses share limits across sessions.
4. **Early retro**, including conditional approval, follows parallel work so it can account for sessions already running.

## Further Notes

This is build 2 of the Autopilot plan and the first of two improvements. The shared map covers early input, delegated decisions, partial builds, hidden needs, desktop checks, stale blockers, triage, late alerts, stale Issue copies and untested behavior, plus Prerequisites and shared builder rules. It records the ten gaps as Decision tickets. Most Efforts had only one or two ready Issues, so clearing holds comes first.

The live proof on 2026-12-28 exercised setting work aside, replying, end review and retro. Push delivery and replies during an active build still need live proof. The Sketchnotes and Guide counts are replay forecasts. No example amount grants approval.
