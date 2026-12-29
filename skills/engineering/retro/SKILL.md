---
name: retro
description: "Conduct a retrospective on the current coding session, or on earlier builds named by effort folder, ticket, Claude session ID, Codex chat link or ID, title, or transcript path. Several builds get parallel reviews combined into one cited report. Applies the fixes you pick where they belong, or files them with their owner."
argument-hint: "[effort folder, ticket, or one or more session IDs, Codex chat links or IDs, titles, or transcript paths]"
disable-model-invocation: true
---

The user has asked for a **retrospective**. You find improvements to the coding agent's **environment** to improve future runs, and hand each one the user picks to its **owner**: applied at the owner's source, or filed as an Issue the owner will read.

## Steps

1. Load the `writing-for-agents` skill for the writing style guide.

2. **Pick the records.** With no argument, the build is the current session: this conversation, cited through its record, the newest record for this working folder in your own harness's store. A current session that holds no build (a fresh chat whose only request is this retro) points to the previous one: offer the newest earlier record for this working folder, with its ID, title and last date, and wait for the user's yes or other pick. Otherwise each argument is one **reference**, and retro reviews only the builds they name. Resolve each to exactly one record, an effort or ticket to one per session it names, searching both harnesses' stores whichever harness you run in:

   - **Effort folder or ticket**: every session recorded on its tickets. Run `python <this skill's folder>/sessions.py list <path>` and resolve each ID it prints. For a ticket it prints as `no session recorded`, search both stores for the session whose `builder` command or brief names that ticket, and record it with `sessions.py add <ticket> --session <ID>`. With none found, the ticket's build is unavailable. On a real tracker, read the `**Sessions:**` lines in the comments of the issue and its child issues.
   - **Claude session ID**: the file `<id>.jsonl` in any folder under `~/.claude/projects/`.
   - **Claude sub-agent**, `<session ID>/agent-<agent ID>`: the file `<session ID>/subagents/agent-<agent ID>.jsonl` in any folder under `~/.claude/projects/`.
   - **Codex chat ID or link** (take the ID from the link): the file `rollout-*-<id>.jsonl` under `sessions/` or `archived_sessions/` in the Codex home. Read the `CODEX_HOME` environment variable before searching: the home is its value, and `~/.codex` only when it is empty.
   - **Transcript path**: that file.
   - **Title**: the `customTitle`, `agentName` and `aiTitle` entries inside Claude records, and the `thread_name` lines in the Codex home's `session_index.jsonl`. Exactly one session matching is that session. Several sessions matching gets a question listing each one (harness, ID, working folder, last date), and you wait for the user's pick.

   A reference resolves by file name, or for a title by those entries alone; the ID appearing as text inside some other record is a mention, not a match. A reference with no record is **unavailable**: name it, and what happened in it stays unknown. When no reference resolves, end the retro there. Done when every reference has one record or is named unavailable, and every ambiguous title has the user's pick.

3. **Gather the evidence.** The record is the evidence of what the agent did. Commits in the build's repo and surviving tracker notes can corroborate an outcome, which matters once ship has removed Scratch; they back up the record and never stand in for it.

   - **One record**: read it end to end yourself, through `read-record.py` (below).
   - **Several records**: start one read-only **reviewer** sub-agent per available record, all in parallel, on the `exacting` tier (the model and effort `docs/agents/model-tiers.md` at the git root maps it to, or `heavy` when the table has no `exacting` row), or review each record yourself, one at a time, where there are none. Each reviewer's prompt is the **Reviewer brief** below, word for word, plus its record's path, its build's repo folder and the reader command (`python <this skill's folder>/read-record.py <record>`, with the folder written out in full). Done when every available record has a reviewer's returned observations.

4. Look for candidates for improvement in these categories.

- **Navigation**: how easy was it for the agent to find the right files? Are there hidden dependencies between files? Would a **navigation pointer** make it easier? _Use when_ the session took a long time to find a piece of information.
- **Automated checks**: read the repo's own check command first (its `package.json`/build-tool `lint`/`check` scripts, its CI workflow), so a check that already exists but sits unwired or silently broken is the finding, not a reinvention. A repo with no **guardrail** (no pre-commit hook and no CI job running its lint/typecheck/test command) is itself a finding. _Use when_ the agent made a mistake an automated check could have caught, or the repo has no guardrail.
- **Coding standards**: should the **reviewer agent** be given a new rule to enforce? Should an existing rule be removed or clarified? A **mechanical** violation (a fixed syntactic pattern, a banned API, an import shape, a file-location rule) gets a check, as **Form** in step 5 orders. `CODING_STANDARDS.md`, read during review and not implementation, holds genuine **judgement calls** (cross-file consistency, "matches the surrounding style"), plus a row for each rule a check replaced. Past 1,000 lines, it needs **navigation pointers** to docs folders. _Use when_ the reviewer agent failed to catch a mistake.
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
   - **Form**, for a mistake the first that fits:
     1. **Structure**: ownership or types that remove the faulty path or make the invalid state impossible (a shared helper counts when it replaces the duplicate path behind the mistake).
     2. **Check**, the earliest reliable one: lint for a detectable pattern, a behavior test for a wrong result, a runtime check when only live input reveals it. Name its **trigger**, one that fires whatever the agent does: a hook, a CI job or the program itself. Name any written rule it replaces. A repo with no guardrail gets one proposed with the check. Only for a mistake none of those can reach, use a script in a skill's folder that one of its steps runs: an agent can skip a step.
     3. **New wording**, for a repeated or costly mistake no check can catch. State why no check can, the repeat or cost, a concrete failure example, and the text it replaces or trims, or "none".

     A mistake that fits none of these stays in the report as "no fix". Other findings skip the order: a deletion, a tooling or access change, a missed trigger's revised description.
   - **Reach**: the owner's source is **in reach** when it is a git working tree this session can write. A plugin's source is the folder its skills were read from, except a plugin cache or install folder: an update overwrites those, so an installed plugin is out of reach.

   Done when every candidate carries its citations and its destination or "no fix", and, with several records, every observation sits in one finding and the coverage line is written.

6. **Pick.** List the candidates that have a fix by number, each with its destination, reason and reach, and ask once which to apply (shorthand like "1 3", "all" or "none"). The user may name another destination for a pick. Write nothing before the answer. Unpicked candidates stay in the report. On "none", go to step 8. In [the Autopilot's retro](#the-autopilots-retro), the Stand-in reviewer answers for the user. Done when the user has answered.

7. **Hand off** each pick to its owner, one at a time.

   - **In reach**: apply the fix at the owner's source. An edit to `setup-skills` keeps its second-run rule.
   - **A check** is a script or test that exits non-zero on the mistake and names it. Wire it to the trigger its **Form** names; the repo's check command or test suite counts once a hook or CI job runs it. A check at a shared source reads what it checks from the project it runs in, since a fresh project has none of this one's docs. Run it on the original case: it fails on the cited mistake and passes on the fixed code. When the original code is gone, recreate the mistake from the cited commit or record line in a scratch copy.
   - **A widespread violation**: the check records the old occurrences by identity (file and matched text) and passes on them, and fails naming each new one, even when the total falls.
   - **A written rule's enforcer**: a rule breached again gives way to a check when the breach is reliably detectable. In one change, add the check, its wiring and a `CODING_STANDARDS.md` row naming rule and check. Once the check is proven, delete the rule's text everywhere the owner states it. Keep only the part the check misses, or all of it when the trigger is a skill step.
   - **A missed trigger**: revise the skill's description. Tell the owner to verify: install it, replay the request the finding quotes in a fresh session with normal skill discovery, and find the model's own load of the skill in that record. Until then the fix is unverified.
   - **Out of reach**: file one **Issue** in the owner's tracker, the one the owner's `docs/agents/issue-tracker.md` at the git root names or the `repository` in a plugin's manifest. A tracker other than this repo's is outside it: show the Issue and create it on the user's yes. On a no, or with that tracker out of reach too, file it in this repo's tracker, with the owner named in Destination.
   - **A local follow-up Issue** is `.scratch/retro-follow-ups/issues/<NN>-<slug>.md` (next free number), outside every effort's folder, so shipping an effort leaves it. Status `needs-triage` (the role string from `docs/agents/triage-labels.md` at the git root). Scratch goes when its effort ships, so the body carries its own evidence:
     - **Evidence**: each citation, dated, with the record line quoted and commits by hash.
     - **Destination**: the owner, the file or skill, and the proposed check or wording.
     - **Reproduction case**: the steps that make the mistake again in a fresh project, and what the fix should then catch.

   Every Issue filed here, in either tracker, carries a `Needs you` field for its proposed fix, by [NEEDS-YOU.md](../NEEDS-YOU.md).

   A lesson goes into the check, skill, template or doc that the step needing it already reads, adding nothing to `AGENTS.md`, `CLAUDE.md` or the block `setup-skills` writes into them: those load into every session. Reusable guidance must read right six months on: rule and failure example, no dates or session IDs; dated evidence stays in the report and Issue. Changes stay uncommitted for the user to review; `ship` commits a local follow-up Issue with its effort.

   **Review the applied picks.** Once all are applied, and when any changed a file, start one fresh read-only sub-agent on the `exacting` tier (step 3 says how it maps), or reread the diff yourself where there are none. Give it the diff of the paths you changed, new files included, the findings they answer and the repo's written rules. For each pick it reports whether the finding is settled on every path that reaches the changed text or code, a resumed session included, what the fix breaks beside it, and each written rule it breaches. It numbers its findings and proves each one with the quoted line and an input that goes wrong. Fix what it proves, rerun the checks those fixes touch, and report the last fixes as not reviewed. For example, a fix made a skill state a choice and wait for the reply, but saved no open question: a resumed session went on without the answer.

   Done when every pick is applied or filed, every new check is proven on its original case, as **A check** says, and every finding of that review is fixed or listed. Report each pick's changed paths or Issue, and for a fix at a shared source, the reproduction case to run in a fresh project that loads the updated source.

8. **Mark the effort.** The review is now **finished**. Each selected build belongs to an **effort**: the folder named by the `**Scratch:**` line of the ticket its record gave to `builder` or `builder-spec`, or of the Issue the Autopilot gave its session (`Build this Issue: <path>`), or the ticket or map its record gave to `wayfinder`; for a local ticket with no such line, the effort folder containing its `issues/` folder. Resolve the path from the build's working folder. When the user passed an effort folder or a ticket, that is the effort, and every session reviewed for it counts. Any other build whose record names no ticket marks no effort. For each effort, read [the completion marker rules](COMPLETION-MARKER.md).

   On a local tracker, run `python <this skill's folder>/sessions.py mark <effort folder> --session <ID>`, with one `--session` per session this review covered (`self` for a current-session review) and one `--unavailable <ID>` per recorded session whose record is gone. A decision-only effort adds `--decision-only` once the rules' two skip sources hold. Exit 1 writes nothing and names what is missing: relay it, and when sessions are left to review, give the user the `retro` command with the effort folder. Pass `--accept-unrecorded` only after step 2's search found no session for each ticket it names.

   On a real tracker, write or replace the marker by hand when the rules allow it:

   ```markdown
   # Retro done: <effort>
   Finished: <YYYY-MM-DD>
   Sessions: <reviewed IDs for this effort>
   ```

   Report each marker path. For every effort left unmarked, name the reason.

## Reference

### Reviewer brief

> You review one build's session record for a retrospective. Read only: change no file, run nothing that writes. Read the record end to end through the reader command you were given: it prints to stdout, so no temp file is needed, and other reviewers share any folder you could write to. It prints one page at a time. While the last line is `more: --from N`, run it again from there. Add `--from N --to M` for a line range, `--find REGEX` to filter and `--text 0 --call 0 --result 0` to print entries whole. Look for moments where the agent lost time finding information, made a mistake an automated check, a reviewer rule or a steering file could have caught, made an expensive tool call, lacked information it needed, or did by hand what a model-invoked skill covers (user-invoked ones are out). Then read the diff of every commit the build made in its repo: a mistake can sit in the code while the record's narrative never mentions it. For each observation, return:
>
> - **Action**: what the agent did.
> - **Consequence**: what that caused.
> - **Source**: the record path and line, plus any commit hash. For a missed skill, the user's original request verbatim.
> - **Fix seen**: any later repair in this build, what it changed and where it landed (this build's repo only, or a shared source such as a plugin, template or global config); "none" when there is none.
>
> Where the record's account of an event disagrees with the repo (a claim the commit contradicts), report both and the place each sits.

### The Autopilot's retro

The Autopilot starts one retro for its whole run while the user is away, and the system prompt says so. Follow the steps with these changes:

- **Step 6.** End your turn with the numbered list as the last part of your message. The Stand-in reviewer picks up to 3 for the user, and the picks, or "none", come as your next message.
- **Step 7.** File every pick as a local follow-up Issue, in reach or not, or add its evidence to the Issue the Stand-in reviewer names. That is all you write for it: the fix waits for the user, and the Autopilot commits the files.
- **Step 8.** The review is finished once the picks are filed, or at once on "none".

### Record reader

`read-record.py` prints a Claude Code record or a Codex rollout as one line per message, attachment (the skill listing among them), tool call and tool result, each led by its record line number, with long entries cut (`--text`, `--call`, `--result` set the cuts; 0 keeps all). It prints one page of about 28 KB, which one tool call can show whole, and ends it with `more: --from N` while the record goes on. The record is read end to end once a page ends without that line. An attachment with the text of an earlier one is left out and counted at the end of the page. It writes nothing. Cite the numbers it prints.
