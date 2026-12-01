---
name: retro
description: "Conduct a retrospective on the current coding session, or on earlier builds named by Claude session ID, Codex chat link or ID, title, or transcript path. Several builds get parallel reviews combined into one cited report. Applies the fixes you pick where they belong, or files them with their owner."
argument-hint: "[one or more session IDs, Codex chat links or IDs, titles, or transcript paths]"
disable-model-invocation: true
---

The user has asked for a **retrospective**. You find improvements to the coding agent's **environment** to improve future runs, and hand each one the user picks to its **owner**: applied at the owner's source, or filed as an Issue the owner will read.

## Steps

1. Load the `writing-for-agents` skill for the writing style guide.

2. **Pick the records.** With no argument, the build is the current session: this conversation, cited through its record, the newest record for this working folder in your own harness's store. Otherwise each argument is one **reference**, and retro reviews only the builds they name. Resolve each to exactly one record, searching both harnesses' stores whichever harness you run in:

   - **Claude session ID**: the file `<id>.jsonl` in any folder under `~/.claude/projects/`.
   - **Codex chat ID or link** (take the ID from the link): the file `rollout-*-<id>.jsonl` under `sessions/` or `archived_sessions/` in the Codex home. Read the `CODEX_HOME` environment variable before searching: the home is its value, and `~/.codex` only when it is empty.
   - **Transcript path**: that file.
   - **Title**: the `customTitle`, `agentName` and `aiTitle` entries inside Claude records, and the `thread_name` lines in the Codex home's `session_index.jsonl`. Exactly one session matching is that session. Several sessions matching gets a question listing each one (harness, ID, working folder, last date), and you wait for the user's pick.

   A reference resolves by file name, or for a title by those entries alone; the ID appearing as text inside some other record is a mention, not a match. A reference with no record is **unavailable**: name it, and what happened in it stays unknown. When no reference resolves, end the retro there. Done when every reference has one record or is named unavailable, and every ambiguous title has the user's pick.

3. **Gather the evidence.** The record is the evidence of what the agent did. Commits in the build's repo and surviving tracker notes can corroborate an outcome, which matters once ship has removed Scratch; they back up the record and never stand in for it.

   - **One record**: read it end to end yourself.
   - **Several records**: start one read-only **reviewer** sub-agent per available record, all in parallel, on the `standard` tier (the model `docs/agents/model-tiers.md` at the git root maps it to), or review each record yourself, one at a time, where there are none. Each reviewer's prompt is the **Reviewer brief** below, word for word, plus its record's path and its build's repo folder. Done when every available record has a reviewer's returned observations.

4. Look for candidates for improvement in these categories.

- **Navigation**: how easy was it for the agent to find the right files? Are there hidden dependencies between files? Would a **navigation pointer** make it easier? _Use when_ the session took a long time to find a piece of information.
- **Automated checks**: are there automated checks that could catch errors the agent made? Linting, typing, tests, filesystem linters? Read the repo's own check command first (its `package.json`/build-tool `lint`/`check` scripts, its CI workflow), so a check that already exists but sits unwired or silently broken is the finding, not a reinvention. A repo with no **guardrail** (no pre-commit hook and no CI job running its lint/typecheck/test command) is itself a finding: an un-linted repo is a standing missed opportunity, not a neutral default. _Use when_ the agent made a mistake an automated check could have caught, or the repo has no guardrail at all.
- **Coding standards**: should the **reviewer agent** be given a new rule to enforce? Should an existing rule be removed or clarified? Classify the violation first: a **mechanical** one (a fixed syntactic pattern, a banned API, an import shape, a file-location rule) gets a deterministic check, full stop: a custom rule in the repo's own linter, a new pre-commit hook, or a new CI job, whichever the repo's language and existing guardrail make cheapest. Default to building the check over writing the rule. Reserve `CODING_STANDARDS.md` for genuine **judgement calls** (cross-file consistency, "matches the surrounding style," anything no guardrail could ever substitute for). _Use when_ the reviewer agent failed to catch a mistake.
- **Global AGENTS.md**: are there any steering instructions that should be moved to coding standards (or automated checks) instead? _Use when_ the AGENTS.md file is particularly large - in the repo OR the user's global scope.
- **Tool economy**: did the agent make expensive tool calls that could be streamlined? Is there any custom tooling (CLI's, MCP's) that is particularly token-inefficient? _Use when_ the agent made an expensive tool call.
- **No-ops**: look for instructions in steering files that don't modify the agent's behavior. _Use when_ the steering files are large and unwieldy.
- **Information access**: look for opportunities to increase the agent's access to information. Teeing dev server logs, readonly access to third-party services. _Use when_ a crucial piece of information was not available to the agent.

5. Present these candidates to the user, in order of severity. Each one **cites** the session (its ID, or the transcript path) and the line in its record where the evidence sits; corroboration is cited too: a commit by hash, a tracker note by path, and repo state you checked now by the `HEAD` hash it was checked at. With several records, combine the reviewers' observations first:

   - **Merge**: observations of the same mistake in different sessions are one finding, carrying every session's citation. Before a finding says a session lacks the mistake, check that session's commits for it yourself.
   - **Fix scope**: check where each later fix landed. A repair in one build's own repo is **local**: credit it to that session, and name the **shared** fix still owed (the owning skill, check or template that would catch it in every project).
   - **Conflict**: where two accounts of one event disagree, cite both and name the evidence that would settle it (a commit's diff, a record line, a test run).
   - **Coverage**: name each unavailable reference, and say which findings the remaining sessions support and which they cannot.

   Each candidate also proposes a **destination**, with one line of reason:

   - **Owner**, whose source the fix changes: this repo, for a lesson only this project needs; the owning skill, for a reusable workflow change; the setup template in `setup-skills`, for a default it generates into every repo.
   - **Form**: a deterministic **check** for a mechanical mistake (Coding standards above), wording otherwise.
   - **Reach**: the owner's source is **in reach** when it is a git working tree this session can write. A plugin's source is the folder its skills were read from, except a plugin cache or install folder: an update overwrites those, so an installed plugin is out of reach.

   Done when every candidate carries its citations and its destination, and, with several records, every observation sits in one finding and the coverage line is written.

6. **Pick.** List the candidates by number, each with its destination, reason and reach, and ask once which to apply (shorthand like "1 3", "all" or "none"). The user may name another destination for a pick. Write nothing before the answer. Unpicked candidates stay in the report. On "none", go to step 8. Done when the user has answered.

7. **Hand off** each pick to its owner, one at a time.

   - **In reach**: apply the fix at the owner's source. An edit to `setup-skills` keeps its second-run rule.
   - **A check** is a script or test that exits non-zero on the mistake and names it. Wire it into the workflow step that would have caught it, so that step runs it unprompted: this repo's check command, test suite, pre-commit hook or CI job; for a skill, a script in that skill's folder that one of its own steps runs. A check at a shared source reads what it checks from the project it runs in (its source tree and manifests), since a fresh project has none of this one's docs. Run it on the original case: it fails on the cited mistake and passes on the fixed code. When the original code is gone, recreate the mistake from the cited commit or record line in a scratch copy.
   - **Out of reach**: file one **Issue** in the owner's tracker, the one the owner's `docs/agents/issue-tracker.md` at the git root names or the `repository` in a plugin's manifest. A tracker other than this repo's is outside it: show the Issue and create it on the user's yes. On a no, or with that tracker out of reach too, file it in this repo's tracker, with the owner named in Destination.
   - **A local follow-up Issue** is `.scratch/retro-follow-ups/issues/<NN>-<slug>.md` (next free number), outside every effort's folder, so shipping an effort leaves it. Status `needs-triage` (the role string from `docs/agents/triage-labels.md` at the git root). An effort's Scratch goes when it ships, so the body carries its evidence in itself:
     - **Evidence**: each citation, with the record line quoted and commits by hash.
     - **Destination**: the owner, the file or skill, and the form.
     - **Reproduction case**: the steps that make the mistake again in a fresh project, and what the fix should then catch.

   A lesson goes into the check, skill, template or doc that the step needing it already reads, leaving `AGENTS.md`, `CLAUDE.md` and the block `setup-skills` writes into them as they were: those load into every session. Changes stay uncommitted for the user to review; `ship` commits a local follow-up Issue with its effort.

   Done when every pick is applied or filed and every new check has failed on the original case and passed on the fixed code. Report each pick's changed paths or Issue, and for a fix at a shared source, the reproduction case to run in a fresh project that loads the updated source.

8. **Mark the effort.** The review is now **finished**. Each selected build belongs to an **effort**: the folder named by the `**Scratch:**` line of the ticket its record gave to `builder` or `builder-spec`, or the ticket or map its record gave to `wayfinder`; for a local ticket with no such line, the effort folder containing its `issues/` folder. Resolve the path from the build's working folder. A build whose record names no ticket marks no effort. For each effort, read its tickets through the operations in `docs/agents/issue-tracker.md` at the git root. A ticket is **done** when its Status is `resolved` or `done` (local) or the issue is closed (tracker). A ticket with a `Type:` line is a **decision ticket**; every other ticket is a **build ticket**. Take the first case that fits:

   - **Shipped** (the effort folder is gone, because `ship` deleted it): write no marker and leave the folder deleted. Nothing reads a marker after Ship.
   - **Decision-only** (the effort is **decision-only** by the rule in the `rundown` skill's step 2, both skip sources present): write the completion marker below. Its decision tickets delivered the work, so the review counts without a separate build.
   - **No build ticket** (none exists yet, as before `to-tickets`): write no marker.
   - **Mid-build** (any build ticket open): write no marker. The effort's Retro step stays open for a review after its last build. An earlier marker goes stale once a ticket changes after it (`rundown` reads it as not current), and finishing the rebuild never revives it. The same holds for a decision-only effort whose decision ticket reopens. A ticket `builder-spec` stopped stays open too, so its effort stays mid-build until that ticket is built and resolved and a later review finishes.
   - **After the last build** (every build ticket done): write the **completion marker** `.scratch/<effort>/retro-done.md`, replacing any earlier one. `rundown` reads it to tick the effort's Retro step.

     ```markdown
     # Retro done: <effort>
     Finished: <YYYY-MM-DD>
     Sessions: <each selected reference, or this session's ID>
     ```

   Done when every effort of the selected builds has a marker or is named with the case that left it unmarked: shipped, no build ticket, or mid-build with its open tickets. Report each marker path, or each unmarked effort and its case.

## Reference

### Reviewer brief

> You review one build's session record for a retrospective. Read only: change no file, run nothing that writes. Read the record end to end. Look for moments where the agent lost time finding information, made a mistake an automated check, a reviewer rule or a steering file could have caught, made an expensive tool call, or lacked information it needed. Then read the diff of every commit the build made in its repo: a mistake can sit in the code while the record's narrative never mentions it. For each observation, return:
>
> - **Action**: what the agent did.
> - **Consequence**: what that caused.
> - **Source**: the record path and line, plus any commit hash.
> - **Fix seen**: any later repair in this build, what it changed and where it landed (this build's repo only, or a shared source such as a plugin, template or global config); "none" when there is none.
>
> Where the record's account of an event disagrees with the repo (a claim the commit contradicts), report both and the place each sits.

### Implementation vs Review

Remember that all work goes through two stages: implementation and review. The implementation agent has the most **context pressure**. They are responsible for exploration, writing code, and debugging failures.

The review agent has the least context pressure - it receives a diff, so no exploration needed. It often does not need to write code or debug.

This means that the review agent should be responsible for imposing coding standards, not the implementation agent.

### Files

You have access to several files in the repo:

- `CLAUDE.md`/`AGENTS.md`: these files are pushed to the context window of any agent working in this repo. Retro reads them for no-ops and for steering to move into checks or coding standards.
- `CODING_STANDARDS.md`: this file is read during review, not implementation. Add **navigation pointers** to docs folders if the standards file gets more than 1,000 lines long.
- Docs: use docs as references files, pointed to by other files. Look for existing docs before writing new ones.
- Skills: use skills for docs (since their description goes into the agent's context window), or for user-invoked commands. Follow the advice in the `writing-for-agents` skill.
