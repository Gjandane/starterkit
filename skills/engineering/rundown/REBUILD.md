# Rebuild the checklist

### 2. Read

- **Tickets.** On the requested path, use `.scratch/<effort>/issues/*.md` on a local tracker, or the parent issue or spec reference the user gives on a real tracker. On the guarded path, use only the existing file's `Source:`. Read the source's tickets, their `## Run` sections and their blocking links through the operations in `docs/agents/issue-tracker.md` at the git root. Record that same source in the generated file.
- **Tier table.** `docs/agents/model-tiers.md` at the git root, the model and effort columns of the harness you are running in.
- **Git.** Whether Workspace sits in a Git working tree: `git -C <Workspace> rev-parse --is-inside-work-tree` prints `true`.
- **Base branch.** Inside Git, read the current branch with `git -C <Workspace> branch --show-current` in either harness.
- **Workspace.** The absolute project folder against which the ticket and spec paths resolve. For a local tracker, use the folder containing `.scratch/`; for a real tracker, use the current project's repository root. Verify that the local source resolves under this folder.
- **Effort records.** Read them fresh on every run, from the effort folder (on a real tracker, the tickets' `**Scratch:**` line):
  - **Interview log**, `.scratch/<effort>/interview-log.md`: its `Status:` (`open`, `waiting` or `done`), each item under `## Open questions` ("None." means none), the `D<n>` lines under `## Settled decisions` and later builds under `## Parked`.
  - **The spec**: the effort's spec, defined below. Read its path, `Status:` and `Reviewed:` lines only. `.scratch/<effort>/spec-draft.md` is a draft, never the spec.
  - In `.scratch/<effort>/ideas.md`, read `## Picked` for unshipped groups and `Pending trial:` entries. Ignore empty entries and `none`. Count [an older single pick](../../productivity/brainstorm/FEATURE-GROUPS.md#feature-groups) as one group.
  - **The map**, `.scratch/<effort>/map.md` (on a real tracker, the `wayfinder:map` issue): its Destination, Notes, Decisions so far, Not yet specified and Out of scope sections.
  - **Other builds.** Run `python <rundown folder>/continuations.py <effort path>` ([script](continuations.py)). For any agreed [later build](../../productivity/interview/INTERVIEW-LOG.md#later-builds) in the log or map missing from the list, check the Spec index for delivery. Flag a missing handoff when neither record exists. A resolved Decision settles planning only.
- **Retro marker and skip sources.** Read [the completion marker rules](../retro/COMPLETION-MARKER.md) to classify the effort's tickets and identify a decision-only effort. On a local tracker the marker is current when `python <retro folder>/sessions.py status <effort path>` ([script](../retro/sessions.py)) exits 0. On a real tracker, judge it by those rules.
- **Verify skill.** Whether Workspace holds `.claude/skills/verify-*/SKILL.md`.
- **Build follow-ups**, on a local tracker: the number, title and `Status` of each ticket in `.scratch/build-follow-ups/issues/`.
- **Nothing else.** Skip the spec body and the code.

Per ticket take: number, title, `Blocked by`, `Status`, `Type:`, `**Spec:**` link, Model tier, Where, Constraints, the `Prerequisite` field, and the objective number and set folder of a sketchnote content Issue (a ticket with an `## Approved rules` section). A field the ticket lacks prints as `not set`.

Before listing a desktop ticket, check its steps by [Browser or Desktop?](../NEEDS-REVIEW.md#judge). For a browser-only check use `cli` throughout the checklist, leaving the Issue itself unchanged.

Check for the `Standalone interview ticket` marker first. Read its `Origin:` link. List it once under **Questions** before Spec steps, outside build waves and Wayfinder, with its title and the `brainstorm` command on the originating ideas folder. Tick on resolution only. For an effort containing only these Issues, write just the header, Rules, Order and Questions. Print the first open question's command or report all settled or transferred. A Decision ticket marked `Transfer from` stays off the checklist until the source links to it.

Before listing a local transferred child as available, run `python <wayfinder folder>/transfer.py <child>`. On failure keep it off the frontier.

Derive each ticket's **Blocks**: the numbers of the tickets that list it in their `Blocked by`.

An **upstream blocker** is a `Blocked by` entry in another effort (a path to its ticket on a local tracker). Read only its status. It prints by its path, plays no part in waves, and while it is not done its ticket's note reads "waits on <path>".

`Prerequisite: yes` records approval in the interview or planning quiz. An absent field or `no` means an ordinary ticket. Any other value leaves a proposal awaiting approval. A build ticket is **ready** when it is ordinary or approved, open, `ready-for-agent` and every listed blocker, local or upstream, is done.

For a decision-only effort, cite each skip source by path and line. When either source is missing, derive each spec step from its own record.

The **effort's spec** is the spec the build tickets' `**Spec:**` links name. Resolve a local link against the ticket's own folder and write it relative to Workspace (`../../../docs/specs/0006-x.md` from `.scratch/<effort>/issues/` becomes `docs/specs/0006-x.md`); on a real tracker, use the spec or parent reference the tickets carry. When the links name several specs, the effort's spec is the one whose `Effort:` line names this effort's folder; a ticket linking another spec keeps its own build step and stays out of the whole build. With no build ticket linking a spec yet, it is the file in `docs/specs/` whose `Effort:` line names this effort. The links still find the spec after Ship removes its `Effort:` line.

### 3. Resolve harness, commands, models and efforts

Use the harness running this rebuild for commands, models, efforts and launch blocks, even when the previous header names another harness.

| Harness     | Command syntax              | Tier table columns                     |
| ----------- | --------------------------- | -------------------------------------- |
| Claude Code | `/starterkit:<skill> <arg>` | `Claude Code` and `Claude Code effort` |
| Codex       | `$starterkit:<skill> <arg>` | `Codex` and `Codex effort`             |

Print the model and effort the table gives for the tier, in place of the tier. The table decides the effort, whatever `Effort:` line an older ticket carries. In a table from an older setup, `exacting` uses the `heavy` row, and with no effort columns a ticket's `Effort:` line sets its effort. With no tier table, print the bare tier (`light`, `standard`, `heavy`, `exacting`), say "tiers" in place of "model names" in the harness line, and add this line after `Workspace:`: "No model tier table. Run `/setup-skills` to map tiers to models and efforts." Write the setup command and every other command in the file, `/rundown` included, in the harness's own syntax.

### 4. Write the file

Sections in this order, which is the order the user runs them: each under a `##` heading, each wave under a `###` heading inside Build. Every step has the same shape:

````markdown
- [ ] **<NN> <ticket title>**. Blocked by: <numbers>. Blocks: <numbers>. Model: `<model>`, effort: `<effort>`, where: `<where>`. <one-clause note>
  ```
  <command>
  ```
````

- An empty `Blocked by` or `Blocks` prints `nothing`.
- The note appears only for a ticket with Constraints (state them in a clause), an open upstream blocker, a step only a human can do, a Where of `desktop` (name the in-app action), or a sketchnote content Issue ("Objective <N>, rules in `<set folder>`; cut a fresh worktree from `<base>` and merge its branch back before assembly", with the Base branch; when `git cat-file -e <base>:<set folder>/style.json` fails, the note ends "rules not committed on `<base>`" instead). A step with none of these has no note.
- The command goes in its own code block, one command per block.
- A done step is `[x]`.
- A step with a ticket ticks from its status, Retro while the Retro marker is current, and every other step as its own section says.
- A **build step** is the step of one build ticket, Prerequisite or not. Its command runs the `builder` skill with the ticket reference (file path locally, issue number on a real tracker), then the **completion sentence** on the same line, exactly: "Finish every requirement in the ticket, then tick every checkbox in the ticket. You can use subagents to finish the ticket."
- Steps with no ticket (spec steps, the Verify setup, the whole build, Retro, Ship) show the title, model and effort only. Drop any field with no value, effort included.
- Tags ("interview", "same session", "optional", "fresh session") close the line after the note, in parentheses.

A build step on Claude Code:

````markdown
- [ ] **03 Export a report**. Blocked by: 01. Blocks: 05, 06. Model: `claude-opus-5-6`, effort: `medium`, where: `cli`.
  ```
  /starterkit:builder .scratch/<effort>/issues/03-export-a-report.md Finish every requirement in the ticket, then tick every checkbox in the ticket. You can use subagents to finish the ticket.
  ```
````

**Outside Git.** When Workspace is not in a Git working tree, every step that needs a branch or a worktree is **n/a**, with no checkbox and no command:

- **Rules**: the wave bullet reads "The tickets of one wave do not block each other. Run them one at a time."
- **Whole build**: where it would open Build, the line "Whole build n/a: Workspace is not in a Git working tree. Run one ticket at a time." takes its place and the "Or run one wave or one ticket at a time:" line.
- **Launch block**: where one would open a wave, the line "Launch block n/a: Workspace is not in a Git working tree. Run its tickets one at a time." takes its place and the "Or one ticket at a time:" line.
- **Waves**, in either harness: a wave with K of two or more tickets not done is headed "Wave N: K tickets, one at a time", and its Order line carries no "(parallel)" tag.
- **Ship**: the line `- **Ship**: n/a, Workspace is not in a Git working tree.`, and its Order line reads "Ship (n/a)".

**Header.** Keep title, harness and source as the first three lines, followed by Workspace, with no blank lines between them:

```markdown
# Rundown: <effort>
Harness: <Claude Code or Codex>. Commands in its syntax, model names from its column of the tier table.
Source: <issues folder path, or parent issue or spec reference>
Workspace: <absolute project folder>
```

Use the issues folder path on a local tracker, or the parent issue or spec reference on a real tracker.

`Workspace:` is a local handoff pointer, not a portable path to commit. The first three lines keep their existing shape so guarded refreshes accept older generated files too.

**Rules.** A short list:

- One session per step: start a fresh session before each command, unless the step says "same session".
- Open the folder named by `Workspace:` as the project before starting each session; commands below use paths relative to it.
- Set the model and effort before you paste the command.
- For a single ticket, paste its complete Builder command unchanged into the fresh session. A generic implementation request can skip session recording and checklist refresh.
- Steps marked "interview" are conversations. Run one at a time.
- The tickets of one wave do not block each other. When the file has launch blocks, add "To run a wave all at once, paste its launch block into one session." On Claude Code append "It opens a session per ticket." On Codex append "It starts a subagent per ticket."

**Order.** The whole run at a glance: a code block with one line per section below, in run order. A wave line lists its ticket numbers, tagged "(parallel)" with two or more tickets not done and "(done)" with none. The Retro and Ship lines are tagged "(done)" when their step is ticked. Before you start lists "Verify setup (optional)", "(done)" when ticked. In a decision-only effort the spec line reads "Spec steps: skipped (D<n>)" and the build line "Build: skipped (D<n>, map)".

```
Before you start: 01, Verify setup (optional)
Spec steps: done
Wave 1: 02, 03, 04 (parallel)
Wave 2: 05
Wave 3: 06, 07 (done)
Retro
Ship
```

**Before you start.** Only for Prerequisites, pending proposals or Verify setup. List Prerequisites as individual build steps, ready ones first. Mark each "Prerequisite for its dependents". List pending proposals and human-only Prerequisites with the reason in place of a command. Keep these steps out of manual waves.

**Verify setup.** Last under Before you start, only while a build ticket not done has Where `desktop`. The `setup-verify` skill, user-invoked so only its command prints: `heavy`, tagged "interview" and "optional". `[x]` when that Verify skill read finds one.

**Spec steps.** In order, each tagged "same session" except where noted. Tier `heavy` for the interview, `exacting` for `review-spec` and `to-tickets`, `standard` for the rest:

1. Brainstorm, with the effort folder, when `ideas.md` exists, there is no Interview log and either a `Pending trial:` remains or no group is ready. Resume the trial before the first group. With an existing log, Interview resumes its saved round.
2. Interview, marked "interview": the `interview-with-docs` skill.
3. The `to-spec` skill with `.scratch/<effort>/interview-log.md`.
4. The `review-spec` skill, labelled optional, with `<spec path>`.
5. The `to-tickets` skill with `<spec path>`. Until the spec exists these two steps carry the placeholder; then they carry its path.

With decision tickets, list each before step 2 as its own step: command is the `wayfinder` skill with the ticket reference, tagged "interview" when its type is `interview` or `prototype`.

Each spec step ticks from its own record, never from another step's:

- Interview: `[x]` when the log's `Status:` is `done`. With `open` or `waiting` it stays unchecked, a scratch spec draft or not, and lists each open question beneath it as an indented bullet.
- `to-spec`: `[x]` when the spec exists.
- `review-spec`: `[x]` when the spec has a `Reviewed:` line.
- `to-tickets`: `[x]` when a build ticket exists.

A step whose record is missing stays unchecked with the note "no <record> found". Of the five numbered steps, an unticked one with a later one ticked is **passed**: never the next step, except Interview while its log is `open` or `waiting`.

In a decision-only effort, the `to-spec`, `review-spec` and `to-tickets` steps are **skipped**: `[x]`, with the **skip note** "skipped: `<log path>` D<n> records the user's choice; `<map path>` credits the decision tickets with the deliverable", each path with its line.

When every spec step is ticked, collapse them to the line "Spec steps: done." When any was skipped, keep every spec step with its skip note instead.

**Build.** When the effort's spec has an open ordinary build ticket or a ready Prerequisite, even a lone one, open with the **whole build**. Print the line "Build the ready tickets of `<effort's spec>` in dependency order on one branch, in a fresh session (model `<exacting model>`, effort `<exacting effort>`):" and one code block with the `builder-spec` skill command and the effort's spec, nothing else on the line (`/starterkit:builder-spec docs/specs/0006-x.md` on Claude Code). It has no checkbox. In Claude Code on a local tracker, the whole build ends with the **Autopilot command**: the line "Or let it build them one at a time while you are away:" and one code block with the `autopilot-builder` skill command and the effort's path, nothing else on the line (`/starterkit:autopilot-builder .scratch/<effort>`). When waves follow, introduce them with "Or run one wave or one ticket at a time:". When neither kind of ticket links this spec, omit the whole build. With build tickets but neither a whole build nor waves, point to their steps under Before you start. Outside a Git working tree, the whole build follows **Outside Git**.

For numbering manual waves only, count edges between ordinary build tickets of this effort, done or not. Wave 1 takes those with no such blockers. Each subsequent wave takes the remaining tickets whose counted blockers all sit in earlier waves. Keep every blocker for readiness. Within a wave, list every build step in number order, the done ones as `[x]`.

The heading counts the wave's tickets that are not done: "Wave N: one session" for one, "Wave N: up to K sessions in parallel" for K of two or more. A wave whose tickets are all done collapses to one line: "Wave N: done (<ticket numbers>)."

On a checked-out branch, open each wave with two or more unfinished tickets with one **launch block**. Read [LAUNCH-BLOCK.md](LAUNCH-BLOCK.md) and the current harness's template afresh on every rebuild. The previous checklist supplies only the guarded header. Follow the block with "Or one ticket at a time:" and the wave's build steps. Only the build steps carry checkboxes. With a detached HEAD, use the one-at-a-time headings and Order tags from **Outside Git** and replace the block with "Check out a branch and rebuild the checklist to launch this wave." Outside Git, follow **Outside Git**.

With no build tickets, write the heading and one placeholder line: "No tickets yet. Run `/rundown` again after `to-tickets`." Never invent build steps. In a decision-only effort, the heading holds one skipped step instead, with no command: `- [x] **Separate build**.` and the skip note.

**Retro.** One step, the `retro` skill with the effort path, or on a real tracker the reference from `Source:`: `exacting`, tagged "fresh session", note "reviews every session the tickets name". On a local tracker run `python <retro folder>/sessions.py list <effort path>`. When it prints `no session recorded` lines, add one indented bullet beneath the step: "No session recorded for <ticket numbers>: add their session IDs to the command." In a decision-only effort the command carries the placeholder `<reference> <reference>` instead of the path, and the note reads "name the `wayfinder` session of each decision ticket".

**Ship.** One step, the `ship` skill with the effort path: `light`, tagged "fresh session". `[x]` when the spec's `Status:` is `shipped`. Outside a Git working tree, Ship follows **Outside Git**.

**Other builds**, only when found. Immediately before Ship in Order and the checklist, show each returned title in plan order with its command in harness syntax to continue now or after Ship. For a missing handoff, name the source decision and flag it for Ship. These are alternatives without checkboxes. They never join this build's waves or block Ship.

**Build follow-ups.** Only while a ticket in `.scratch/build-follow-ups/issues/` is open: one line after Ship, without a checkbox, naming each open one, whichever effort it came from: "Open build follow-ups in `.scratch/build-follow-ups/issues/`: 01 <title>, 02 <title>."

### 5. Print

A guarded run that failed a guard prints nothing, the whole build included. Every other run, guarded or requested, prints as follows.

Print the Workspace folder and the absolute path of the file. While the Verify setup is unchecked, print beside the next action "Optional, before a desktop build:" and its command. Choose the first applicable action below.

1. While the Interview log is `open` or `waiting`, print Interview and its open questions.
2. In Git, when a ticket of the effort's spec is ready, name its ready Prerequisites first, then print the whole build's line and command, including the Autopilot alternative wherever offered. This applies even when only a Prerequisite remains.
3. Otherwise print the first unchecked step with its command, skipping Verify setup, passed steps and build tickets that are not ready. Use the launch block when the step sits under one. Outside Git a ready Prerequisite gets its individual Builder command. If this would advance to Retro or Ship while build tickets remain open, report the holds instead, including each open upstream blocker’s path to finish in its own effort.
4. When only Verify setup and passed steps are unchecked, say so.

When printing Ship, print Other builds with it. Done when the file is written and the next action, outstanding holds or lack of remaining work is printed.
