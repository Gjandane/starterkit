---
name: retro
description: "Conduct a retrospective on the current coding session, or on earlier builds named by Claude session ID, Codex chat link or ID, title, or transcript path. Several builds get parallel reviews combined into one cited report. Applies the fixes you pick where they belong, or files them with their owner."
argument-hint: "[one or more session IDs, Codex chat links or IDs, titles, or transcript paths]"
disable-model-invocation: true
---

The user has asked for a **retrospective**. You find improvements to the coding agent's **environment** to improve future runs, and hand each one the user picks to its **owner**: applied at the owner's source, or filed as an Issue the owner will read.

## Steps

1. Load the `writing-for-agents` skill for the writing style guide.

2. **Pick the records.** With no argument, the build is the current session: this conversation, cited through its record, the newest record for this working folder in your own harness's store. A current session that holds no build (a fresh chat whose only request is this retro) points to the previous one: offer the newest earlier record for this working folder, with its ID, title and last date, and wait for the user's yes or other pick. Otherwise each argument is one **reference**, and retro reviews only the builds they name. Resolve each to exactly one record, searching both harnesses' stores whichever harness you run in:

   - **Claude session ID**: the file `<id>.jsonl` in any folder under `~/.claude/projects/`.
   - **Codex chat ID or link** (take the ID from the link): the file `rollout-*-<id>.jsonl` under `sessions/` or `archived_sessions/` in the Codex home. Read the `CODEX_HOME` environment variable before searching: the home is its value, and `~/.codex` only when it is empty.
   - **Transcript path**: that file.
   - **Title**: the `customTitle`, `agentName` and `aiTitle` entries inside Claude records, and the `thread_name` lines in the Codex home's `session_index.jsonl`. Exactly one session matching is that session. Several sessions matching gets a question listing each one (harness, ID, working folder, last date), and you wait for the user's pick.

   A reference resolves by file name, or for a title by those entries alone; the ID appearing as text inside some other record is a mention, not a match. A reference with no record is **unavailable**: name it, and what happened in it stays unknown. When no reference resolves, end the retro there. Done when every reference has one record or is named unavailable, and every ambiguous title has the user's pick.

3. **Gather the evidence.** The record is the evidence of what the agent did. Commits in the build's repo and surviving tracker notes can corroborate an outcome, which matters once ship has removed Scratch; they back up the record and never stand in for it.

   - **One record**: read it end to end yourself, through `read-record.py` (below).
   - **Several records**: start one read-only **reviewer** sub-agent per available record, all in parallel, on the `exacting` tier (the model and effort `docs/agents/model-tiers.md` at the git root maps it to, or `heavy` when the table has no `exacting` row), or review each record yourself, one at a time, where there are none. Each reviewer's prompt is the **Reviewer brief** below, word for word, plus its record's path, its build's repo folder and the reader command (`python <this skill's folder>/read-record.py <record>`, with the folder written out in full). Done when every available record has a reviewer's returned observations.

4. Look for candidates for improvement in these categories.

- **Navigation**: how easy was it for the agent to find the right files? Are there hidden dependencies between files? Would a **navigation pointer** make it easier? _Use when_ the session took a long time to find a piece of information.
- **Automated checks**: are there automated checks that could catch errors the agent made? Linting, typing, tests, filesystem linters? Read the repo's own check command first (its `package.json`/build-tool `lint`/`check` scripts, its CI workflow), so a check that already exists but sits unwired or silently broken is the finding, not a reinvention. A repo with no **guardrail** (no pre-commit hook and no CI job running its lint/typecheck/test command) is itself a finding. _Use when_ the agent made a mistake an automated check could have caught, or the repo has no guardrail.
- **Coding standards**: should the **reviewer agent** be given a new rule to enforce? Should an existing rule be removed or clarified? Classify the violation first: a **mechanical** one (a fixed syntactic pattern, a banned API, an import shape, a file-location rule) gets a deterministic check, full stop: a custom linter rule, pre-commit hook or CI job, whichever the repo's language and existing guardrail make cheapest. `CODING_STANDARDS.md` holds genuine **judgement calls** (cross-file consistency, "matches the surrounding style," anything no guardrail could ever substitute for), plus a row naming the check for a written rule that gained one. _Use when_ the reviewer agent failed to catch a mistake.
- **Global AGENTS.md**: are there any steering instructions that should be moved to coding standards (or automated checks) instead? _Use when_ the AGENTS.md file is particularly large - in the repo OR the user's global scope.
- **Missed trigger**: did the agent do by hand what a model-invoked skill covers, never loading it itself? User-invoked skills are out. Show the original request verbatim. _Use when_ an eligible skill should have run.
- **Tool economy**: did the agent make expensive tool calls that could be streamlined? Is there any custom tooling (CLI's, MCP's) that is particularly token-inefficient? _Use when_ the agent made an expensive tool call.
- **No-ops**: look for instructions in steering files that don't modify the agent's behavior. _Use when_ the steering files are large and unwieldy.
- **Information access**: look for opportunities to increase the agent's access to information. Teeing dev server logs, readonly access to third-party services. _Use when_ a crucial piece of information was not available to the agent.

5. Present these candidates to the user, in order of severity. Each one **cites** the session (its ID, or the transcript path), its date and the line in its record where the evidence sits; corroboration is cited too: a commit by hash, a tracker note by path, and repo state you checked now by the `HEAD` hash it was checked at. With several records, combine the reviewers' observations first:

   - **Merge**: observations of the same mistake in different sessions are one finding, carrying every session's citation. Before a finding says a session lacks the mistake, check that session's commits for it yourself.
   - **Fix scope**: check where each later fix landed. A repair in one build's own repo is **local**: credit it to that session, and name the **shared** fix still owed (the owning skill, check or template that would catch it in every project).
   - **Conflict**: where two accounts of one event disagree, cite both and name the evidence that would settle it (a commit's diff, a record line, a test run).
   - **Coverage**: name each unavailable reference, and say which findings the remaining sessions support and which they cannot.

   Each candidate also proposes a **destination**, with one line of reason:

   - **Owner**, whose source the fix changes: this repo, for a lesson only this project needs; the owning skill, for a reusable workflow change; the setup template in `setup-skills`, for a default it generates into every repo.
   - **Form**, the first that fits: ownership or types that remove the faulty path or make the invalid state impossible (a shared helper counts when it replaces the duplicate path behind the mistake); for a failure that stays possible, the earliest reliable **check** (lint or CI for a detectable pattern, a behavior test for a wrong result, a runtime check when only live input reveals it); otherwise wording, with a concrete failure example.
   - **Reach**: the owner's source is **in reach** when it is a git working tree this session can write. A plugin's source is the folder its skills were read from, except a plugin cache or install folder: an update overwrites those, so an installed plugin is out of reach.

   Done when every candidate carries its citations and its destination, and, with several records, every observation sits in one finding and the coverage line is written.

6. **Pick.** List the candidates by number, each with its destination, reason and reach, and ask once which to apply (shorthand like "1 3", "all" or "none"). The user may name another destination for a pick. Write nothing before the answer. Unpicked candidates stay in the report. On "none", go to step 8. Done when the user has answered.

7. **Hand off** each pick to its owner, one at a time.

   - **In reach**: apply the fix at the owner's source. An edit to `setup-skills` keeps its second-run rule.
   - **A check** is a script or test that exits non-zero on the mistake and names it. Wire it into the step that would have caught it, so that step runs it unprompted: the repo's check command, test suite, pre-commit hook or CI job; for a skill, a script in its folder that one of its own steps runs. A check at a shared source reads what it checks from the project it runs in, since a fresh project has none of this one's docs. Run it on the original case: it fails on the cited mistake and passes on the fixed code. When the original code is gone, recreate the mistake from the cited commit or record line in a scratch copy.
   - **A widespread violation**: the check records the old occurrences by identity (file and matched text) and passes on them, and fails naming each new one, even when the total falls.
   - **A written rule's enforcer**: a rule breached again keeps its wording and gains the check when the breach stays reliably detectable. Add the check, its wiring and a `CODING_STANDARDS.md` row naming rule and check in one change. A check for no written rule gets no row.
   - **A missed trigger**: revise the skill's description. Tell the owner to verify: install it, replay the request the finding quotes in a fresh session with normal skill discovery, and find the model's own load of the skill in that record. Until then the fix is unverified.
   - **Out of reach**: file one **Issue** in the owner's tracker, the one the owner's `docs/agents/issue-tracker.md` at the git root names or the `repository` in a plugin's manifest. A tracker other than this repo's is outside it: show the Issue and create it on the user's yes. On a no, or with that tracker out of reach too, file it in this repo's tracker, with the owner named in Destination.
   - **A local follow-up Issue** is `.scratch/retro-follow-ups/issues/<NN>-<slug>.md` (next free number), outside every effort's folder, so shipping an effort leaves it. Status `needs-triage` (the role string from `docs/agents/triage-labels.md` at the git root). Scratch goes when its effort ships, so the body carries its own evidence:
     - **Evidence**: each citation, dated, with the record line quoted and commits by hash.
     - **Destination**: the owner, the file or skill, and the proposed check or wording.
     - **Reproduction case**: the steps that make the mistake again in a fresh project, and what the fix should then catch.

   A lesson goes into the check, skill, template or doc that the step needing it already reads, leaving `AGENTS.md`, `CLAUDE.md` and the block `setup-skills` writes into them as they were: those load into every session. Reusable guidance must read right six months on: rule and failure example, no dates or session IDs; dated evidence stays in the report and Issue. Changes stay uncommitted for the user to review; `ship` commits a local follow-up Issue with its effort.

   Done when every pick is applied or filed and every new check is proven on its original case, as **A check** says. Report each pick's changed paths or Issue, and for a fix at a shared source, the reproduction case to run in a fresh project that loads the updated source.

8. **Mark the effort.** The review is now **finished**. Each selected build belongs to an **effort**: the folder named by the `**Scratch:**` line of the ticket its record gave to `builder` or `builder-spec`, or the ticket or map its record gave to `wayfinder`; for a local ticket with no such line, the effort folder containing its `issues/` folder. Resolve the path from the build's working folder. A build whose record names no ticket marks no effort. For each effort, read [the completion marker rules](COMPLETION-MARKER.md) to decide whether this finished review qualifies.

   For each qualifying effort, write or replace its marker with the references selected for that effort. For a current-session review, use the ID of the build record selected in step 2.

   ```markdown
   # Retro done: <effort>
   Finished: <YYYY-MM-DD>
   Sessions: <reviewed references for this effort>
   ```

   Report each marker path. For every effort left unmarked, name the reason and any open tickets that prevented completion.

## Reference

### Reviewer brief

> You review one build's session record for a retrospective. Read only: change no file, run nothing that writes. Read the record end to end through the reader command you were given: it prints to stdout, so no temp file is needed, and other reviewers share any folder you could write to. Add `--from N --to M` for a line range, `--find REGEX` to filter and `--text 0 --call 0 --result 0` to print entries whole. Look for moments where the agent lost time finding information, made a mistake an automated check, a reviewer rule or a steering file could have caught, made an expensive tool call, lacked information it needed, or did by hand what a model-invoked skill covers (user-invoked ones are out). Then read the diff of every commit the build made in its repo: a mistake can sit in the code while the record's narrative never mentions it. For each observation, return:
>
> - **Action**: what the agent did.
> - **Consequence**: what that caused.
> - **Source**: the record path and line, plus any commit hash. For a missed skill, the user's original request verbatim.
> - **Fix seen**: any later repair in this build, what it changed and where it landed (this build's repo only, or a shared source such as a plugin, template or global config); "none" when there is none.
>
> Where the record's account of an event disagrees with the repo (a claim the commit contradicts), report both and the place each sits.

### Record reader

`read-record.py` prints a Claude Code record or a Codex rollout as one line per message, attachment (the skill listing among them), tool call and tool result, each led by its record line number, with long entries cut (`--text`, `--call`, `--result` set the cuts; 0 keeps all). It writes nothing. Cite the numbers it prints.

### Implementation vs Review

Work goes through implementation and review. The implementation agent carries the most **context pressure** (exploration, writing code, debugging); the review agent receives a diff and carries the least. The review agent therefore imposes coding standards, not the implementation agent.

### Files

- `CLAUDE.md`/`AGENTS.md`: these files are pushed to the context window of any agent working in this repo. Retro reads them for no-ops and for steering to move into checks or coding standards.
- `CODING_STANDARDS.md`: this file is read during review, not implementation. Add **navigation pointers** to docs folders if the standards file gets more than 1,000 lines long.
