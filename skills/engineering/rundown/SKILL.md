---
name: rundown
description: "Rundown: use when the user asks to refresh or rebuild the effort's checklist of commands. Rebuilds from ticket status and effort records and prints the next step."
argument-hint: "[effort path, e.g. .scratch/<effort>]"
---

# Rundown

Turn the effort's tickets into `.scratch/<effort>/rundown.md`: a checklist of commands in run order, start to finish, that the user pastes one step or one wave at a time. Mechanical work. Tickets in, file out. Pick no tier, give no advice.

Rebuild the whole file on every run. Ticket status ticks the ticket steps; the effort records tick the spec steps, Retro and Ship. A box the user ticked by hand is overwritten.

## Process

### 1. Pick the effort

Choose the entry path from what the user asked this turn:

- **Requested.** The user asked for the rundown, by typing `/rundown` or in words. Take the effort path from the user. Without one, list the folders in `.scratch/`: one folder is the effort, several means ask which, none means tell the user to run `/interview-with-docs` first. Create or overwrite its `rundown.md`, including a hand-written file.
- **Guarded.** Every other load, including a chain after a ticket change, follows these guards in order. Ask nothing; on any failed guard, skip silently and return to the caller without writing a file or printing a next step.
  1. Take the changed ticket supplied by the caller. Read its `**Scratch:**` line as the effort's folder. With no pointer, a local ticket uses the effort folder containing its `issues/` folder; a real-tracker ticket is skipped. Use these exact pointers, never a search of issue text.
  2. Open only that effort's existing `rundown.md`. Its first line must be `# Rundown: <effort>` and the next line must start with `Harness:`. Leave a missing file or any other shape alone.
  3. Read the `Source:` line immediately below `Harness:`. It must name a readable issues folder on a local tracker or a parent issue or spec reference on a real tracker. Use that source for the tickets in step 2. A missing, ambiguous or unreadable source is a failed guard.

The guarded path updates only this file. Keep the refreshed file uncommitted. On a real tracker it stays local; post nothing.

### 2. Read

- **Tickets.** On the requested path, use `.scratch/<effort>/issues/*.md` on a local tracker, or the parent issue or spec reference the user gives on a real tracker. On the guarded path, use only the existing file's `Source:`. Read the source's tickets, their `## Run` sections and their blocking links through the operations in `docs/agents/issue-tracker.md` at the git root. Record that same source in the generated file.
- **Tier table.** `docs/agents/model-tiers.md` at the git root, the column of the harness you are running in.
- **Git.** Whether Workspace sits in a Git working tree: `git -C <Workspace> rev-parse --is-inside-work-tree` prints `true`.
- **Base branch.** On Claude Code inside Git, the branch checked out now (`git branch --show-current`).
- **Workspace.** The absolute project folder against which the ticket and spec paths resolve. For a local tracker, use the folder containing `.scratch/`; for a real tracker, use the current project's repository root. Verify that the local source resolves under this folder.
- **Effort records.** Read them fresh on every run, from the effort folder (on a real tracker, the tickets' `**Scratch:**` line):
  - **Interview log**, `.scratch/<effort>/interview-log.md`: its `Status:` (`open`, `waiting` or `done`), each item under `## Open questions` ("None." means none) and the `D<n>` lines under `## Settled decisions`.
  - **The spec**: the effort's spec, defined below. Read its path, `Status:` and `Reviewed:` lines only. `.scratch/<effort>/spec-draft.md` is a draft, never the spec.
  - The section headings of `.scratch/<effort>/ideas.md`, to see whether it has a Picked section.
  - **The map**, `.scratch/<effort>/map.md` (on a real tracker, the `wayfinder:map` issue): its Destination, Notes, Decisions so far and Not yet specified sections.
- **Retro marker.** Whether `.scratch/<effort>/retro-done.md` exists: the `retro` skill's completion marker. The marker is **current** only when it is newer than the last change to every ticket it covers and every one of them is done. It covers each build ticket of the effort, or, in an effort with no build ticket, each decision ticket. A ticket's last change is a local ticket file's modification time, a tracker issue's last-updated time. A reopened or rebuilt ticket changes after the marker, so the marker is stale: treat Retro as pending and leave the marker where it is. Only a new `retro` review, which writes a newer marker, makes Retro complete again.
- **Nothing else.** Skip the spec body and the code.

Per ticket take: number, title, `Blocked by`, `Status`, `Type:` (wayfinder decision tickets only), `**Spec:**` link, Model tier, Effort, Where, Constraints, `**Prerequisite:** yes`, and the objective number and set folder of a sketchnote content Issue (a ticket with an `## Approved rules` section). A field the ticket lacks prints as `not set`.

Derive each ticket's **Blocks**: the numbers of the tickets that list it in their `Blocked by`.

An **upstream blocker** is a `Blocked by` entry in another effort (a path to its ticket on a local tracker). Read only its status. It prints by its path, plays no part in waves, and while it is not done its ticket's note reads "waits on <path>".

A ticket is **done** when its Status is `resolved` or `done` (local) or the issue is closed (tracker). A ticket with a `Type:` line is a **decision ticket**; every other ticket is a **build ticket**. A build ticket is **ready** when it is not done, is not a Prerequisite, and every blocker it lists, local or upstream, is done.

An effort is **decision-only** when it has no build ticket and both records below prove it. Each is a **skip source**, cited by its path and line:

- **Skip decision**: the Interview log's `Status:` is `done` and one of its Settled decisions, `D<n>`, records the user's choice to skip writing a spec and creating build tickets, in any wording ("skip to-spec → to-tickets").
- **Completed map**: the map credits the decision tickets with producing the deliverable (in its Destination or Notes), its Not yet specified section holds no open item, and every decision ticket is done.

One source alone proves nothing, and neither does a missing spec. Then each spec step keeps the tick and note its own record gives, and no line says the user chose to skip.

The **effort's spec** is the spec the build tickets' `**Spec:**` links name. Resolve a local link against the ticket's own folder and write it relative to Workspace (`../../../docs/specs/0006-x.md` from `.scratch/<effort>/issues/` becomes `docs/specs/0006-x.md`); on a real tracker, use the spec or parent reference the tickets carry. When the links name several specs, the effort's spec is the one whose `Effort:` line names this effort's folder; a ticket linking another spec keeps its own build step and stays out of the whole build. With no build ticket linking a spec yet, it is the file in `docs/specs/` whose `Effort:` line names this effort. The links still find the spec after Ship removes its `Effort:` line.

### 3. Resolve harness, commands and model names

Name the harness you run in: Claude Code or Codex.

| Harness     | Command syntax              | Tier column   |
| ----------- | --------------------------- | ------------- |
| Claude Code | `/starterkit:<skill> <arg>` | Claude Code   |
| Codex       | `$starterkit:<skill> <arg>` | Codex         |

Print the model name from the table in place of the tier. With no tier table, print the bare tier (`heavy`, `standard`, `light`), say "tiers" in place of "model names" in the harness line, and add this line after `Workspace:`: "No model tier table. Run `/setup-skills` to map tiers to model names." Write the setup command and every other command in the file, `/rundown` included, in the harness's own syntax.

### 4. Write the file

Sections in this order, which is the order the user runs them: each under a `##` heading, each wave under a `###` heading inside Build. Every step has the same shape:

````markdown
- [ ] **<NN> <ticket title>**. Blocked by: <numbers>. Blocks: <numbers>. Model: `<model>`, effort: `<effort>`, where: `<where>`. <one-clause note>
  ```
  <command>
  ```
````

- An empty `Blocked by` or `Blocks` prints `nothing`.
- The note appears only for a ticket with Constraints (state them in a clause), an open upstream blocker, a step only a human can do, a Where of `desktop` (say the plugin must be installed in the desktop app, see the README Install section), or a sketchnote content Issue ("Objective <N>, rules in `<set folder>`; cut a fresh worktree from `<base>` and merge its branch back before assembly", with the Base branch; when `git cat-file -e <base>:<set folder>/style.json` fails, the note ends "rules not committed on `<base>`" instead). A step with none of these has no note.
- The command goes in its own code block, one command per block.
- A done step is `[x]`.
- Steps with a ticket tick from its status. Spec steps and Ship tick from their effort records, as listed under their sections; Retro ticks when the Retro marker is current.
- A **build step** is the step of one build ticket, Prerequisite or not. Its command runs the `builder` skill with the ticket reference (file path locally, issue number on a real tracker), then the **completion sentence** on the same line, exactly: "Finish every requirement in the ticket, then tick every checkbox in the ticket. You can use subagents to finish the ticket."
- Steps with no ticket (spec steps, the whole build, Retro, Ship) show the title and the model name only, plus Ship's `low` effort. Drop the fields they do not have.
- Tags ("interview", "same session", "optional", "fresh session") close the line after the note, in parentheses.

A build step on Claude Code:

````markdown
- [ ] **03 Export a report**. Blocked by: 01. Blocks: 05, 06. Model: `sonnet`, effort: `medium`, where: `cli`.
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
- Steps marked "interview" are conversations. Run one at a time.
- The tickets of one wave do not block each other. Run them one at a time, or all at once. On Claude Code the last sentence reads: "To run a wave all at once, paste its launch block into one session; it opens a session per ticket." On Codex: "To run a wave all at once, give each ticket its own session."

**Order.** The whole run at a glance: a code block with one line per section below, in run order. A wave line lists its ticket numbers, tagged "(parallel)" with two or more tickets not done and "(done)" with none. The Retro and Ship lines are tagged "(done)" when their step is ticked. In a decision-only effort the spec line reads "Spec steps: skipped (D<n>)" and the build line "Build: skipped (D<n>, map)".

```
Before you start: 01
Spec steps: done
Wave 1: 02, 03, 04 (parallel)
Wave 2: 05
Wave 3: 06, 07 (done)
Retro
Ship
```

**Before you start.** Only when a ticket carries `**Prerequisite:** yes`. List each Prerequisite ticket as a build step with the note "Prerequisite: finish before the build". Leave Prerequisite tickets out of the build waves.

**Spec steps.** In order, each tagged "same session" except where noted. Tier `heavy` for the interview, `standard` for the rest:

1. Brainstorm, only when `ideas.md` exists and has no Picked section.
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

A step whose record is missing stays unchecked with the note "no <record> found". The optional `review-spec` step is never the next step once a later step is ticked.

In a decision-only effort, the `to-spec`, `review-spec` and `to-tickets` steps are **skipped**: `[x]`, with the **skip note** "skipped: `<log path>` D<n> records the user's choice; `<map path>` credits the decision tickets with the deliverable", each path with its line.

When every spec step is ticked, collapse them to the line "Spec steps: done." When any was skipped, keep every spec step with its skip note instead.

**Build.** When a build ticket that is not done and not a Prerequisite links the effort's spec, open with the **whole build**: the line "Build every open ticket of `<effort's spec>` in dependency order on one branch, in a fresh session (model `<heavy model>`):" and one code block with the `builder-spec` skill command and the effort's spec, nothing else on the line (`/starterkit:builder-spec docs/specs/0006-x.md` on Claude Code). It has no checkbox. Then the line "Or run one wave or one ticket at a time:" and the waves. Otherwise (no build ticket yet, every build ticket done, or none of them linking the effort's spec) leave out the whole build and that line: the section starts with the waves, or with the placeholder below when there is no build ticket. Outside a Git working tree, the whole build follows **Outside Git**.

Compute waves from `Blocked by` over all build tickets, done or not, so a wave keeps its number across runs. Wave 1 is every ticket whose blockers are all Prerequisite tickets or none; wave N is every ticket whose blockers all sit in earlier waves. Within a wave, list every build step in number order, the done ones as `[x]`.

The heading counts the wave's tickets that are not done: "Wave N: one session" for one, "Wave N: up to K sessions in parallel" for K of two or more. A wave whose tickets are all done collapses to one line: "Wave N: done (<ticket numbers>)."

On Claude Code, a wave with two or more tickets not done opens with its **launch block**: the line "Paste this block into one session to run the whole wave:", then one code block built from [LAUNCH-BLOCK.md](LAUNCH-BLOCK.md). After it, the line "Or one ticket at a time:" and the wave's build steps. The launch block has no checkbox; the build steps carry them. On Codex a wave is its build steps alone. Outside a Git working tree, waves follow **Outside Git**.

With no build tickets, write the heading and one placeholder line: "No tickets yet. Run `/rundown` again after `to-tickets`." Never invent build steps. In a decision-only effort, the heading holds one skipped step instead, with no command: `- [x] **Separate build**.` and the skip note.

**Retro.** One step, the `retro` skill with no argument: `heavy`, note "run before clearing the last build session". Below it, with no checkbox, the line "Or later, from a fresh chat, name one or several earlier builds by Claude session ID, Codex chat link or ID, title, or transcript path (`builder-spec` lists one per ticket):" and one code block with the `retro` skill and the placeholder `<reference> <reference>`. In a decision-only effort, the builds are the `wayfinder` sessions of its decision tickets: the note reads "run before clearing the last `wayfinder` session", and the parenthesis "(one `wayfinder` session per decision ticket)".

**Ship.** One step, the `ship` skill with the effort path: `standard`, `low`, tagged "fresh session". `[x]` when the spec's `Status:` is `shipped`. Outside a Git working tree, Ship follows **Outside Git**.

### 5. Print

A guarded run that failed a guard prints nothing, the whole build included. Every other run, guarded or requested, prints as follows.

Print the Workspace folder. When a step under Before you start is unchecked, print the first one, its command included, and the absolute path of the file, and stop. Otherwise, when Workspace is in a Git working tree, a build ticket of the effort's spec is ready and the Interview log's `Status:` is not `open` or `waiting`, print the whole build's line and command as the next step, then the absolute path of the file, and stop. Otherwise print the first unchecked step of the file that waits on no open upstream blocker, its command included, and the absolute path of the file. When every unchecked build step waits on one, print in its place each open upstream blocker's path, to finish in its own effort first. When that step sits under a launch block, print the launch block in its place. When it is Interview, print its open questions with it. When every box is checked, say so.

Done when the file is written and the next step or launch block is printed.
