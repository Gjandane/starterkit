---
name: to-tickets
description: Break a spec, plan, or the current conversation into tracer-bullet tickets, each declaring its blocking edges and Run metadata (Model tier, where, Verify), published to the configured tracker.
disable-model-invocation: true
---

# To Tickets

Break a spec, plan, or conversation into a set of **tickets**: tracer-bullet vertical slices, each declaring the tickets that **block** it and its **Run metadata** (how to run it).

The issue tracker and triage label vocabulary should have been provided to you. If not, tell the user to run `/setup-skills`.

For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#plan), assign verification to agents. Keep in-chat design feedback optional and preserve independent privacy review and release approval.

## Process

### 1. Gather context

Work from whatever is already in the conversation context. If the user passes a reference (a spec path, an issue number or URL) as an argument, fetch it and read its full body and comments.

When the source is a spec file, read the spec, the glossary and the Architecture doc in full. The spec carries the settled decisions, so the Interview log stays closed. When the spec has no `Reviewed:` line, say so in one line ("Spec not reviewed; proceeding.") and carry on.

### 2. Explore the codebase (optional)

If you have not already explored the codebase, do so to understand the current state of the code. Ticket titles and descriptions should use the project's domain glossary vocabulary, and respect ADRs in the area you're touching.

Look for opportunities to prefactor the code to make the implementation easier. "Make the change easy, then make the easy change."

### 3. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any prefactoring should be done first

</vertical-slice-rules>

When the spec names a Feature group's picks, every pick is delivered by at least one ticket.

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers can start immediately.

**Shared files.** Two tickets are **parallel** when neither waits for the other, directly or through other tickets: they may be built at the same time, each blind to the other's work. When two parallel tickets would change the same file, even if each writes a different field of it, they share that file. First split it: look for separately written pieces that can be combined where they are read, so each ticket writes its own piece. When that fails, block one ticket on the other. When all they share is one rule or definition, you may instead keep it in one ticket and name that ticket in the other's Constraints. When both change the file's code, even if one only adds to it, always block one on the other. If you think parallel builds are worth the merge conflicts, offer that in the quiz. After each edge you add or drop, compare again every pair that is still parallel, except one the user chose to keep so. For example, when B and C each wait for A and all three change one loop, block C on B too.

**Upstream edges.** When the spec uses behaviour another Feature group delivers, read that group's Issues in its effort and find the one delivering each behaviour. Block each ticket that uses the behaviour on that Issue alone; a ticket that uses none of it gets no upstream blocker and can start before the upstream group ships. When no upstream Issue delivers the behaviour yet, say so in the quiz and keep the ticket's other edges.

For a sketchnote study set (a spec with numbered Learning objectives and a set folder), draft its Issues by [STUDY-SET.md](STUDY-SET.md): one content Issue per objective, then one assembly Issue.

**Prerequisites come first.** Each entry in the spec's `## Prerequisites` section becomes its own ticket, marked `Prerequisite`, numbered before every other ticket, and listed in the blockers of every ticket that touches its Module, even one another blocker already gates. An entry that names no Module becomes no ticket; say so in one line: "Prerequisite '<entry>' names no Module; no ticket made."

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket, keeping CI green batch to batch because the old form still exists. The first batch's ticket proves the script: do the batch by hand, build the script and rerun it from that batch's state before the hand edit. Compare its complete change set with the hand migration, new files and deletions included; the ticket resolves only when paths and contents match. The first batch is blocked by the expand, and every other migrate batch is blocked by the first. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket; green is promised only there.

Give each ticket its Run metadata by the rules below.

<run-metadata>

- **Model tier**: `light`, `standard`, `heavy` or `exacting`. Default `standard`. `light` for mechanical work. `heavy` when the ticket touches a Module boundary, creates an interface other tickets depend on, is hard to undo, or has acceptance criteria that leave design open. `exacting`, ahead of `heavy`, when the builder must hold many requirements at the same time: a review or audit against a list of rules, several Constraints that bear on one another, or one rule kept true across many places. Difficulty alone is `heavy`. The tier sets the model and the effort, so record the tier only.
- **Where**: `desktop`, `cli` or `cloud`, the least-capable place that works. `desktop` only when Verify needs the browser (the plugin must then be installed in the Claude desktop app, since `--plugin-dir` is CLI only), `cloud` only when the ticket is safe to run unattended, otherwise `cli`.
- **Verify**: the steps that show the ticket works, each one a thing to run or check. For a step covering several named cases or table rows, end the step with one distinct ID per case, for example `Cases: [local] [external] [cleanup]`. Use letters, digits, dots, underscores or hyphens inside brackets. A step may cite `.claude/skills/verify-<app>/features/<feature>.md` when that Verify skill exists. Verify sits apart from the acceptance criteria: criteria say what must be true, Verify says how to see it.
- **Constraints** (optional): limits the builder must respect that the criteria do not state, each a state the finished work can show. An order of work is not one: "finish every edit before the first test run" breaks on the first fix a run prompts, and the builder already reruns a step after a later edit.

</run-metadata>

**Every check runs somewhere.** `Where` names the harness surface; the **environment** is what a check runs against (a test command, a dev server, a deploy target, seeded data, a device, an operating system). For each Verify step, and each acceptance criterion that asks for a run or a recorded result, find that environment in the repo (scripts, config files, README, deploy config) and on the build machine. A check with an environment it can run against passes. A check whose environment neither provides (a UI that only runs once deployed, a seeded database nothing seeds, a device with no emulator, "works on Linux" on a Windows machine with no WSL, container or CI job) has a **missing environment**. Collect each one per ticket. A step that runs but needs a person there each time (an admin prompt, a sign-in, a device to tap) is a need for the field below, and its ticket is never `cloud`. A script's header or README is where such a need is written.

A missing environment becomes a proposed **environment ticket**: a ticket that sets it up, numbered before the tickets it serves and listed in the blockers of every ticket whose Verify or criteria need it. Its own Verify shows the environment up (the server answers, the deploy loads), or reads "the Doctor of `verify-<app>` passes" when that App's Verify skill exists. Do not mark it `Prerequisite` until the user approves it in the quiz.

**Every ticket says what it needs from the user.** Once a ticket's criteria, Constraints and Verify steps are drafted, write its `Needs you` field and the pointers on its steps by [NEEDS-YOU.md](../NEEDS-YOU.md), environment tickets and Prerequisites included.

### 4. Quiz the user

Present the proposed breakdown as a numbered list. For each ticket, show:

- **Title**: short descriptive name
- **Blocked by**: which other tickets (if any) must complete first. Beside an edge that a shared file caused, name the file, here in the quiz only (for example `01 (both change sync.py)`)
- **Run**: Model tier and where, on one line (for example `heavy · cli`)
- **Needs you**: each need in a few words with its kind and when, or `none`
- **What it delivers**: the end-to-end behaviour this ticket makes work

Ask the user:

- Does the granularity feel right? (too coarse / too fine)
- Are the blocking edges correct: does each ticket only depend on tickets that genuinely gate it, or that change the same file?
- Should any tickets be merged or split further?
- Any tier, effort or where to change? (for example "3 light")

For a sketchnote study set, replace the granularity and merge-or-split questions with one check: does each content Issue cover one whole objective and include all its images? Add one line: publishing ends in a handoff commit on the current branch, so that a fresh worktree has the rules, the spec and the Issues.

To offer parallel builds for two tickets that change the same file's code, name the file and give your reason beside the edge. Drop the edge only when the user picks that offer; a plain approval keeps it.

For each missing environment, name it per ticket ("03 and 04 Verify against a deployed web app; the repo has no deploy config or local server") and show the proposed environment ticket beside it. Ask: add the ticket as a Prerequisite, or keep the Verify steps and criteria as written? On approval, mark the environment ticket `Prerequisite: yes`. When the user keeps them as written, publish them unchanged. With no missing environment, say nothing about environments.

Overrides ride in the same reply; there is no separate Run metadata round. Iterate until the user approves the breakdown, and publish the Run metadata as last approved.

### 5. Publish the tickets to the configured tracker

Publish the approved tickets. **How** depends on the tracker `/setup-skills` configured; the tickets are the same either way, only the shape of the blocking edges and Run metadata changes:

- **Local files** → write one file per ticket under `.scratch/<effort>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order (Prerequisites, then other blockers, first). Each file's "Blocked by" lists the numbers/titles it depends on, and each upstream Issue by its path, `.scratch/<upstream effort>/issues/<NN>-<slug>.md`. Use the local ticket template below: one ticket per file, never a single combined file.
- **A real issue tracker (GitHub, Linear, …)** → publish one issue per ticket in dependency order (Prerequisites, then other blockers, first) so each ticket's blocking edges can reference real identifiers. Use the platform's native blocking relationship where it has one; otherwise set each ticket's "Blocked by" to the blocking issues. If the source was an existing issue, make each ticket its sub-issue (tracker doc's operation). Apply the `ready-for-agent` triage label unless instructed otherwise; the tickets are agent-grabbable by construction. Run metadata, Verify included, lives in the issue body's `## Run` section; labels carry triage state only.

Every ticket, on either tracker, names its Effort's Scratch folder on a `**Scratch:**` line, so a refresh finds the right `rundown.md`. The `<effort>` folder is the spec's `Effort:` header line, else the slug already used for the issues folder. Never ask the user for it.

When the source is a spec, every ticket also links it on a `**Spec:**` line under `**Scratch:**`, so `rundown` and `builder-spec` find the ticket's spec.

Work the **frontier**: any ticket whose blockers are all done. For a purely linear chain that means top to bottom.

Do NOT close or modify any parent issue.

<local-ticket-template>

# <NN>: <Ticket title>

**What to build:** the end-to-end behaviour this ticket makes work, from the user's perspective, not a layer-by-layer implementation list.

**Blocked by:** the numbers/titles of the tickets that gate this one, or "None (can start immediately)".

**Status:** ready-for-agent

**Scratch:** .scratch/<effort>/
**Spec:** [<spec number and title>](<spec path, relative to this ticket's folder>) (only when the source is a spec; omit otherwise)

**Model tier:** standard
**Where:** cli
**Needs you:** none, or a list with one item per need
**Constraints:** the limits, or omit the line when none
**Prerequisite:** yes (only on a Prerequisite ticket; omit otherwise)

- [ ] Acceptance criterion 1
- [ ] Acceptance criterion 2

**Verify:**

- Verify step 1
- Verify step 2

</local-ticket-template>

<issue-template>

**Scratch:** .scratch/<effort>/
**Spec:** `<repo-relative spec path>` (only when the source is a spec; omit otherwise)
**Needs you:** none, or a list with one item per need

## Parent

A reference to the parent issue on the tracker (if the source was an existing issue, otherwise omit this section).

## What to build

The end-to-end behaviour this ticket makes work, from the user's perspective, not layer-by-layer implementation.

## Run

**Model tier:** standard
**Where:** cli
**Constraints:** the limits, or omit the line when none
**Prerequisite:** yes (only on a Prerequisite ticket; omit otherwise)

**Verify:**

- Verify step 1
- Verify step 2

## Acceptance criteria

- [ ] Criterion 1
- [ ] Criterion 2

## Blocked by

- A reference to each blocking ticket, or "None (can start immediately)". Omit this section when blockers were set as native edges.

</issue-template>

In either form, avoid implementation file paths or code snippets: they go stale fast. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

### 6. Flip the spec to `building`

When the source is a spec file, change its `Status:` line from `draft` to `building`, and change `draft` to `building` in its line in the Spec index (`docs/specs/README.md`). When the status is anything other than `draft`, leave the spec and its index line as they are.

For a sketchnote study set, then make the handoff commit in [STUDY-SET.md](STUDY-SET.md).

### 7. End

When this run changed tickets and `.scratch/<effort>/rundown.md` exists with a first line of `# Rundown: <effort>` and a next line starting `Harness:` (a generated file), pass a published ticket to the guarded refresh. Load the `rundown` skill. If it prints a next step, end with that step.

If no refresh ran or its guard skipped the file, end with: "For build commands in dependency order, run `/starterkit:rundown <effort path>`."
