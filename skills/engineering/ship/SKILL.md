---
name: ship
description: "Close a finished effort in one commit: update the Architecture doc to what now exists, mark the spec shipped, delete Scratch. Or catch the doc up to a named commit."
disable-model-invocation: true
argument-hint: "[effort path, e.g. .scratch/<effort>] or [commit, range or diff]"
---

# Ship

Close one effort. The Architecture doc catches up with the code, the spec freezes as `shipped`, and the effort's Scratch goes, all in **one commit** on the build branch, so one revert undoes the whole ship.

**Commit form.** For ticketless work with no Scratch folder, the user names a commit, range or diff instead of an effort, and ship updates the Architecture doc from that change alone. Missing inputs says what each step does then.

**Questions first.** Every question (the map's owner in step 3, the one approval in step 4, the saved-ideas and ADR-mismatch questions in step 5) is answered before the first write in step 6. A stop at any question leaves the repo exactly as it was. The one exception is a wrong link in step 3, corrected on the user's answer and kept after a later stop.

Paths, each from the git root: the Context docs sit where `docs/agents/context-docs.md` says, else `GLOSSARY.md` and `ARCHITECTURE.md` at the root, specs in `docs/specs/`, the Spec index at `docs/specs/README.md`. The issue tracker is `docs/agents/issue-tracker.md`.

## Process

### 1. Pick the effort

A commit, range or diff from the user selects the commit form. Skip to step 3.

Otherwise take the path from the user. Without one, list the folders in `.scratch/`, leaving out every `*-follow-ups/` folder and every folder holding only an ideas file, files that ideas files link to, or both. One folder is the effort. With several, ask which. With none, say there is nothing to ship and stop.

On a real tracker, also take the parent issue: the reference the user gives, else the `## Parent` section of a ticket.

### 2. Check the tickets

Tickets: `.scratch/<effort>/issues/*.md` on a local tracker, the parent issue's child issues on a real tracker. A ticket is **done** when its Status is `resolved`, `done` or `wontfix` (local) or the issue is closed (tracker).

Any ticket not done: stop. List each open ticket as number, title and status, write nothing. Every build ticket dropped as `wontfix`: stop too and say that nothing was built. No tickets at all passes this check except for a planned build below.

For an Interview log with a `Plan:` header, require a completed build ticket or the [decision-only delivery evidence](../retro/COMPLETION-MARKER.md#when-to-write). Otherwise stop and print the effort's Rundown command. Resolved Decision tickets alone prove only that the questions were answered.

For a local effort with build tickets, run `python <retro folder>/sessions.py status <effort path>` ([script](../retro/sessions.py)). On exit 1, open the step 4 plan with "Retro pending", the reasons it prints and the command `/starterkit:retro <effort path>` (`$starterkit:` in Codex): this ship deletes the tickets and the sessions they name. The user may still approve the ship.

For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#release), for an effort delivering audit files, verify the release record before closing the effort. Keep the evidence and signed versions outside disposable Scratch.

### 3. Read

Read only these:

- **The spec.** The file in `docs/specs/` whose `Effort:` line names this effort, else the spec the tickets link. Take its number, `# Title`, `Status:`, and any `Amends:` or `Supersedes:` line.
- **Build notes.** Every ticket's `## Build notes` section (local), or its Build notes comment (tracker).
- **Changed paths.** File names only, from the branch diff: `git diff --name-only $(git merge-base HEAD <default branch>)..HEAD`. In the commit form, from the named change: `git show --name-only <commit>`, `git diff --name-only <range>`, or the diff given.
- **The Architecture doc**, in full.
- **The discovery map.** Run [`scripts/find_ideas.py`](scripts/find_ideas.py) in this skill's folder with the effort path, by absolute path from the git root. It prints the map (`Shared file`), this effort's Feature group (`Shipping group`), whether the map stays, and everything that remains in it. A `Local file` is a second ideas file in this effort's folder, with the notes its interview parked. Read each printed file in full. `Shared file: none` skips every discovery map rule below. On exit 1 it names the files that may own the group: leave them all as they are, show the reason and ask the user which one holds the group. Propose the corrected links and, once they agree, write them, so that only that file's group has this folder as its `Interview effort:` and the log's Concern links that file. Go on only once the script then exits 0.
- **Other builds.** Run `python <rundown folder>/continuations.py <effort path>` ([script](../rundown/continuations.py)). Stop on error. Compare the list with the Interview log's decisions and Parked, the Wayfinder `map.md` (tracker map on a real tracker) and the spec's Out of Scope. For each agreed later build without a shipped spec, check its log against the linked Decision answers and seeds. Propose [independent logs](../../productivity/interview/INTERVIEW-LOG.md#later-builds) for missing handoffs. Resolve uncertain scope before cleanup. Keep this list separate from discovery groups.
- **Retro follow-ups**, on a local tracker: each file under `.scratch/retro-follow-ups/issues/` that `git status --porcelain --untracked-files=all` shows untracked or changed. Each is a finding the user accepted in `retro` for an owner out of reach, still uncommitted.
- **Specs, ADRs and Interface files**, for the link check in step 4 and the ADR mismatches in step 5: every numbered spec in the specs folder, every ADR, and each Module's Interface file, read as `ARCHITECTURE-SCAN.md` Links says.
- **The diff of a touched Module**, only where Build notes and changed paths leave a question about its `Interface`, `Uses` or a Flow (an export renamed in a file that kept its name, a call with no note). Read that Module's hunks, nothing wider. In the commit form there are no Build notes, so the diff of each touched Module settles `Interface`, `Uses` and Flows.

Other code stays closed, and so does any code-exploring sub-agent. The one exception is a missing Architecture doc: step 4 then drafts the first one from the code, through the shared scan and nothing else.

### 4. Show the plan, wait for one approval

First settle [Saved ideas](#5-saved-ideas-and-adr-mismatches) in step 5, until every idea and note the script printed has a destination for the plan to show.

Load the `domain-modeling` skill. Its `ARCHITECTURE-FORMAT.md` is the shape of every edit below.

A **touched Module** is one whose `Lives in:` path holds a changed file, or one a Build note says was added or changed. A Module that is only called by a new cross-module call is untouched. Draft the Architecture doc edit:

- Module sections added or removed as Build notes say. A new top-level source folder with its own interface in the changed paths is a new Module.
- On each touched Module, the six fields brought up to date (`Does`, `Interface`, `Uses` from Interface renames and new cross-module calls), and the spec link appended to `Specs:` (replacing `none`). The link uses number and title; an amending spec adds what it amends: `[0007 Recurring invoices](docs/specs/0007-recurring-invoices.md), amends 0001`.
- Every name the **Public API check** reports, added to `## Public API` (a library) or its Module's `Interface:` line. The check is `scripts/check_public_api.py` in this skill's folder, run by absolute path from the git root with the first of `python3` or `python` that runs: `--base <merge-base from step 3>`; in the commit form `--base <commit>^ --head <commit>`, or the range's two ends (a bare diff skips it). Exit 1 lists each name added to a Python `__all__` that the doc's `## Public API` and `Interface:` lines lack, or every added name when there is no doc yet; exit 0 is a pass or a skip; exit 2 names the git or usage error, so correct that argument and run again.
- `## Shape` and `## Flows` changed only where a new or removed cross-module call changes them.
- Each Build note mismatch about the Architecture doc fixed in the doc, in a section the format defines. A mismatch the format gives no place (test setup, anything under "Stays out") is left out of the doc and listed in step 9.
- Missing links repaired: run the link check from `ARCHITECTURE-SCAN.md` over every Module, and add each missing link to its `Specs:` or `ADRs:` line, whether or not the Module is touched. Nothing is removed.
- `Last updated: <NNNN Title>`.
- The doc still under 200 lines. Past that, group small Modules.

**First Architecture doc.** With no Architecture doc, draft the whole doc from the working code instead of an edit, by `ARCHITECTURE-SCAN.md` in `domain-modeling`:

- Kind of repo (single app, monorepo, library) from the manifests and the folder tree.
- The Module list: the Module rule applied to the folder tree, grouped into about 12 sections. This approval is what confirms the list.
- The Build notes as the scan's hints. Keep every report in this conversation, so a stop still leaves the repo as it was.
- Each Module's `Specs:` and `ADRs:` lines come from Links in `ARCHITECTURE-SCAN.md`, and this effort's spec is on each touched Module's `Specs:` line. `Last updated: <NNNN Title>`.
- Every name the Public API check reports, placed as in the edit above.

Done when every Module on the list has its six fields.

Show, in one message:

1. The Architecture doc edit as a diff, or the first Architecture doc in full.
2. The other writes, one line each: the spec flip, its index line, the `superseded` flip and its index line (only with `Supersedes:`), the `Effort:` line removed, each retro follow-up committed by path, and the Scratch cleanup. Show each remaining build's title, log and evidence paths, including proposed writes. From Saved ideas, show which group closes, which group, if any, stays active, which files survive, and one line per idea or local note (an idea the script lists twice is one idea) with its destination: the file it stays in, moves to or is carried to, or `deleted`.
3. Verify repairs, only when a Build note names a wrong feature file (a path under `verify-<app>/`, with or without a repair command in the note): one line per distinct App, the App taken from that folder name, giving the command `/starterkit:setup-verify <app>` (`$starterkit:` in Codex) for the user to run, since `setup-verify` is user-invoked. This goes in this message, before the first write, because step 7 deletes the note. With no such note, and in the commit form, leave the line out.

Wait for one approval. The user approves, corrects (apply the correction, show the diff again, wait again), or stops. A stop ends the skill with nothing more written. A first Architecture doc adds a fourth answer: ship without it, which keeps every other write and leaves the doc missing.

### 5. Saved ideas and ADR mismatches

**Saved ideas.** Act on the script's output from step 3. With no map, go to ADR mismatches.

**`Shared file stays: yes`** keeps the map: a remaining group, ungrouped pick, pending trial or open research needs it. Close only the shipping group and leave every other entry as it is. Keep the active group if it is still unshipped, otherwise use the first unshipped group in map order. With none, remove the `Active group:` line. Skip the carry question. Choose the first applicable handoff below. Use the actual path and group name, and the `$starterkit:` prefix in Codex.

1. A pending trial resumes before any group. Print `/starterkit:brainstorm <folder containing ideas.md>` to ask for the verdict on the saved prototype.
2. An active group resumes with `/starterkit:interview-with-docs <map path> "<active group>"`.
3. Only ungrouped picks or open research remain. Print `/starterkit:brainstorm <folder containing ideas.md>` to group the picks or continue the research.

**`Shared file stays: no`** closes the map. Collect every completed trial from its bucket lines for the ship commit, including rejected ideas. For each, keep the idea title, trial question and user's verdict. Then ask the **carry question**: list every `Unexplored idea`, `Parked idea` and `Untagged idea`, numbered, and ask which to carry forward (shorthand like "1 3" or "none"). With none listed, skip the question.

**Local notes** are the `Local file`'s unexplored, parked and untagged ideas. An idea with a pending trial or open research is unfinished work, not a note.

- `Local file stays: yes`: its unfinished work stays in place, and its notes follow the line below that fits the map.
- The map stays: the notes move into it, each under the `##` heading it had when the map has that heading, else `## Unsorted`, keeping its tag and gaining `Origin: <effort>, shipped as <NNNN Title>`.
- The map closes: the notes join the carry question, marked with their folder.

Carried ideas go to a new effort: propose a slug and write `.scratch/<new-effort>/ideas.md` in the brainstorm shape. Each idea keeps its own tag (an untagged one becomes `raw`), why and fields, a local note also gains its `Origin:`, and all sit under `## Unsorted` below a `## Picked` that reads `none`. Ideas not carried are deleted with their file.

**Surviving links.** Every idea, group or trial that survives, in place, moved or carried, keeps each `Linked file to keep` printed under it. Those files stay at their paths. In a moved or carried idea, rewrite each relative link from its new folder, and copy along any section of the old ideas file it links to.

**ADR mismatches.** Collect each Build note mismatch that involves an ADR, plus any code in the diff that contradicts an ADR read in step 3. No mismatch: skip this part. Otherwise list them, numbered, each with the ADR path and the code path, and ask once which to track for follow-up (shorthand like "1 2", "all" or "none"). The ADR stays as it is; it records what was decided then. Each accepted mismatch becomes one **Issue** in step 6. Declined ones go to the step 9 report.

### 6. Write

Every edit, in the working tree:

- The Architecture doc edit, or the approved first Architecture doc at the Architecture doc path.
- The spec: `Status:` to `shipped`, and its `Effort:` line removed.
- Its index line in `docs/specs/README.md`: status word to `shipped`.
- With `Supersedes:`: the superseded spec's `Status:` to `superseded`, and its index line likewise.
- The new effort's ideas file, when step 5 carried ideas, and each local note that step 5 moves into the map.
- Any approved missing logs and evidence from step 3, outside the shipping folder.
- A kept discovery map: on the shipping group's entry, preserve `Picks:` and replace `Interview effort:` and `Open questions:` with `- Shipped: [<NNNN Title>](<spec path relative to the map>)`. For an older single pick with no group entry, create the entry under `## Picked` using the printed group name, link that pick and add the same `Shipped:` line. Apply the active group choice from step 5.
- One Issue per accepted ADR mismatch, in the owning Issue tracker through the tracker doc's create operation, outside the effort being cleaned. On a local tracker that is `.scratch/adr-follow-ups/issues/<NN>-<slug>.md` (next free number), never under this effort's folder, so step 7 leaves it. Status `needs-triage` (the role string from `docs/agents/triage-labels.md` at the git root). It carries a `Needs you` field, by [NEEDS-YOU.md](../NEEDS-YOU.md). The body names the conflicting code path, links the ADR file, and states the decision and how the code differs, so a reader finds both after cleanup.

Then, unless the user shipped without a first Architecture doc, run the Public API check again with the same arguments. Done when it exits 0; a name it lists is a step 4 line that did not land, so apply it as approved and run again. A name the user's step 4 correction dropped goes to step 9's left-out list instead.

These are the only Context doc writes (the Issues are tracker writes). ADRs and the glossary are read-only here, and any other missing Context doc stays missing.

### 7. Delete Scratch

Before deleting anything, stage only the approved handoff files by path. For every remaining build, run `python <wayfinder folder>/check_links.py --without <shipping effort path> <sibling log and linked Markdown evidence paths>` with the [link checker](../wayfinder/check_links.py). Stop on failure. This checks the staged handoffs as if the shipping folder were gone. With no remaining builds skip this check.

For an Effort in Git, run `python <script> cleanup <shipping effort path>` with [autopilot.py](../autopilot-builder/scripts/autopilot.py) by absolute path before removing the folder. This clears both builders' private answers and the run worktree's ignored state. Stop on failure. Private Scratch cannot be restored by reverting the commit.

Exclude the paths step 5 keeps (a kept map or local file, and the files that surviving entries link to) before removing tracked and untracked files in the effort folder, including its ignored `rundown.md` and `evidence/` folder. With no retained paths there, remove the whole folder. When step 5 closes a map in another folder, delete that map too, tracked or not.

### 8. Commit

One commit on the current branch, the branch the tickets were built on, before its PR merges. Stage only the files steps 6 and 7 wrote or deleted, including each new local Issue file and a discovery map in another folder that step 6 edited or step 7 removed, plus each link corrected in step 3, each surviving `Linked file to keep` that Git does not track yet, and each retro follow-up from step 3, so the ship commit holds each accepted finding that Scratch's deletion would otherwise leave uncommitted. Message: `ship: <NNNN Title>`, or `ship: <short hash or range>` in the commit form.

When this ship ends the ideas file, include the trials collected in step 5 in the commit body, one line per idea with its question and verdict.

### 9. Report

On a real tracker, first close the parent issue with a comment linking the spec file, through the tracker doc's close operation. The PR stays as it is.

Then print, in order:

1. List each remaining build and its log path in plan order. When step 5 kept the map, report its path, the remaining trials, groups, picks and open research it holds, and the local notes moved into it. For a kept local file, report its path, its unfinished work and `/starterkit:brainstorm <its folder>` to resume it.
2. ADR mismatches: each accepted one with its Issue path or link; each declined one with the ADR path and the code path. Fixed by nobody here. A reversed decision takes a new ADR through an interview. Write "ADR mismatches: none" when there are none.
3. Retro follow-ups: each committed Issue path. Write "Retro follow-ups: none" when there are none.
4. Mismatches left out of the doc: each Build note mismatch the format gave no place, one line each. Write "Left out of the doc: none" when there are none.
5. On a real tracker: "The PR is ready to mark for review."
6. The next command, one line:
   - Carried ideas: `/starterkit:brainstorm .scratch/<new-effort>`.
   - A kept discovery map: print the handoff chosen in step 5.
   - Other builds remain: print the first command from step 3 with the harness prefix. For a newly seeded log use `/starterkit:interview-with-docs <log path>`.
   - Otherwise: `/starterkit:interview-with-docs` for the next piece of work.

   Use the `$starterkit:` prefix in Codex.

Done when the commit exists and the next command is printed.

## Missing inputs

- **No spec.** Draft the doc edit from the diff and Build notes. Skip every step whose input is the spec: the `Specs:` links, the status flips, the index lines, the `Effort:` line. Write `Last updated: <effort> (no spec)`; a first Architecture doc then has only the `Specs:` links Links verifies.
- **Commit form.** No effort, tickets, spec or Build notes. Steps 2 and 7 are skipped, and step 5 asks only its ADR mismatches part, from the diff. Step 3 reads the changed paths of the named change, the Architecture doc, the specs, ADRs and Interface files for Links, and each touched Module's diff. Step 4 shows only the Architecture doc edit, or a first doc whose links come from Links, and writes `Last updated: <short hash or range>`. Step 6 writes the Architecture doc and one Issue per accepted ADR mismatch. Step 9 skips the tracker close and prints the ADR mismatches line, then the next command, `/interview-with-docs` for the next piece of work, after the No Architecture doc line when that applies.
- **No Architecture doc.** Step 4 offers a first one. When the user ships without it, in step 9, before the next command, print one line: "No Architecture doc. Run `/bootstrap-context` to write one from the code."
