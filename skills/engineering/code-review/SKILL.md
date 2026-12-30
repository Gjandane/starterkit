---
name: code-review
description: "Review committed changes since a fixed point or uncommitted work, including new files, along two axes: Standards and Spec. Use when reviewing a branch, PR, work in progress, or a builder's changes before commit. Runs both reviews in parallel sub-agents and reports them side by side."
---

Two-axis review of committed changes or the working tree:

- **Standards**: does the code conform to this repo's documented coding standards?
- **Spec**: does the code faithfully build the originating issue / spec?

Both axes run as **parallel sub-agents** so they don't pollute each other's context, then this skill aggregates their findings.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-skills`.

## Process

### 1. Pin the scope

Choose the mode from the request or caller:

- **Committed**: a branch, PR or "since X" request. Resolve the supplied fixed point, then capture `git diff <fixed-point>...HEAD` and `git log <fixed-point>..HEAD --oneline`. With no fixed point, ask for one.
- **Working tree**: work in progress or a builder's pre-commit review. The base is `HEAD`, unless the caller supplies another base. Resolve it, then capture `git diff <base> --` for tracked changes, staged and unstaged together, and `git ls-files --others --exclude-standard` for new files. Read every new file in scope. A new file counts as a change even when the tracked diff is empty. No commit list is needed.

When the caller supplies paths, apply them after `--` to both commands. Record the exact commands, base SHA, changed paths and new-file list once. Pass the same scope to both reviewers, leaving unrelated edits outside it. A bad ref or no changes in scope stops here with an explanation, before spawning reviewers.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. The ticket, spec or described work supplied by the caller.
2. Issue references in committed-mode commit messages (`#123`, `Closes #45`, GitLab `!67`, etc.), fetched via the workflow in the tracker doc.
3. A spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available".

### 3. Identify the standards sources

Search the repo for every file that documents how code should be written. When `CODING_STANDARDS.md` or `CONTRIBUTING.md` exists, it must be on the list.

The Standards axis also carries the **smell baseline** in [SMELLS.md](SMELLS.md), which applies even when a repo documents nothing. Resolve that file's full path for the Standards brief.

For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#review), include claim and action checks in the Spec brief. Check agent review evidence. Stakeholder preferences are optional.

### 4. Spawn both sub-agents in parallel

A request for this review is the user's request for both sub-agents, on a one-line diff too: the agent that wrote the change is the wrong one to review it. Issue both calls together, in the foreground, and aggregate the reports they return. Start both on the `exacting` tier: the model and effort `docs/agents/model-tiers.md` at the git root maps it to (`heavy` when the table has no `exacting` row).

Complete this step when every applicable reviewer has returned its report with its closing lists: both with a spec, Standards alone when Spec was explicitly skipped below. A report without them has not returned yet: ask that reviewer to finish, or dispatch it again with its notes file to start from.

Both prompts carry the **notes**, **numbering**, **coverage** and **test clauses** below, pasted verbatim, with a different new file outside the repo as each reviewer's `<notes file>`; the Spec prompt adds its **Not verified** line:

> Notes: append each finding to `<notes file>` as soon as you have it, and each path once you have read it. A usage limit can end you before you report, and then that file is all the caller has. If it already holds notes, go on from there: check its findings and read the paths it lacks.
>
> Numbering: number your findings through the whole report, `S1`, `S2` on the Standards axis and `P1`, `P2` on the Spec axis, one number per finding. When you are sent back for another pass, go on from your last number.
>
> Coverage: read every path in the changed-path and new-file lists you were given, a new file whole and any other path's whole diff. Close your report with `**Coverage**:`, one line for every listed path, none grouped: `<path>: full`, or `<path>: part, <what you skipped and why>`. A skim, a sample or a line count is `part`. The closing lists sit outside the word limit.
>
> Tests: run only the tests a finding needs, and leave the full check to the caller. Save their output to a file outside the repo and read the command's own exit code. A test that fails once is a finding even when a rerun passes: give its name, command, first assertion line and how many runs failed. The caller classifies it.

**Standards sub-agent prompt** should include:

- The recorded review scope: exact commands, base SHA, changed paths, new-file list, and commit list in committed mode. Read new files as additions; inspect tracked changes through the diff.
- The list of standards-source files you found in step 3, plus the full path to `SMELLS.md` for the reviewer to read.
- The brief: "Report, per file/hunk where relevant, (a) every place the diff violates a documented standard: cite the standard (file + the rule); and (b) any smell from SMELLS.md you spot: name it, quote the hunk and give the fix or reason it names. Documented-standard breaches can be hard; smells are judgement calls, and a written repo rule overrides them. Skip anything tooling enforces. Under 400 words."

**Spec sub-agent prompt** should include:

- The same recorded review scope and new-file reading instructions as the Standards sub-agent.
- The path or fetched contents of the spec.
- The brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements implemented wrongly, each proven by the exact command, its actual output and the output the spec requires; for prose with no cheap runner, such as skill text, quote the instruction and give a concrete input that takes the wrong branch. When the diff claims a verified result, match the cited case, input and revision to its raw output. Read through any qualification. A timing on synthetic data alone cannot establish what drives a production bill. List unsupported conclusions under **Not verified**. Quote the spec line for each finding. Reproduce in a copy outside the repo and treat the repo as read-only: no stash, checkout or reset. Write each suspicion you cannot prove in the closing **Unproven** list only, one line each. Under 400 words."
- The **Not verified** line, after the coverage clause: "You are done when every spec requirement is verified against the diff, or named under **Not verified** with its spec line quoted and the reason. Close your report with `**Not verified**:`, then `**Unproven**:`, each followed by its list, or `none`."

If the spec is missing, skip the Spec sub-agent and note this in the final report.

### 5. Aggregate

Paste each reviewer's report under `## Standards` or `## Spec`, character for character as it returned, with one change: compare its **Coverage** lines with the recorded path lists, and put `**Unread**:` in their place, naming each path marked `part` or missing, with the reason, or `none`. A calling skill passes the **Unread**, **Not verified** and **Unproven** lists, `none` included, to the user, who matches each entry against the reviewer's record. Do **not** merge or rerank findings, because the two axes are deliberately separate. An **Unproven** entry is a finding without proof: a caller lists it unfixed until running or tracing its case proves it.

A caller that acts on the findings accounts for every number. Its final report holds the line `Review: <total> findings. Fixed: <numbers>. Listed: <numbers>.`, where the two lists together hold each number once, and gives each listed one its own line. For example, seven findings with S6 in neither list means S6 was dropped. A finding counts as fixed only when the reviewer's proof, run again, gives the result that the reviewer required, or the new text meets the rule it cites when the proof is a quoted line: a probe that must exit 0 and now prints exit 3 leaves its finding open.

End with a one-line summary: total findings per axis, the worst issue _within each axis_ (if any), the **Unproven** count, and coverage: `full`, or the count of **Unread** paths and **Not verified** requirements. Don't pick a single winner across axes: that's the reranking the separation exists to prevent.
