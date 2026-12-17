# Interview log

The file holds the current state of the interview, so a new session resumes from it alone. It is state, not a transcript: it holds outcomes, never the conversation.

## Location

`.scratch/<effort>/interview-log.md`, one per effort folder.

- For a brainstorm [Feature group](../brainstorm/FEATURE-GROUPS.md), use its linked effort. In Concern, link back to the discovery map, name the outcome and list every member pick. Seed Open questions from that group's entry. Use this log for every session on the group.
- Otherwise, propose a short kebab-case effort folder name.

The Orient step creates the file at its end, before round 1, with Concern, Facts found and Open questions. Record the effort on the `Folder:` line. When proposing a new folder, make its name the first question of round 1. If the user renames it, move the log and update its links in both directions. The folder is never a Prerequisite.

## Shape

```markdown
Status: open

## Concern
<what the interview is about, in a few lines>
Folder: .scratch/<effort>/

## Settled decisions
- D1: <decision>. <one-line reason>. [ADR 0003](<path>), **<Term>**
- D2 (Prerequisite): <work> on **<Module>**, before the build. <one-line reason>.

## Open questions
- Q1 (interview, pending): <question as asked>. <lettered options if offered>. Recommended: <answer>.
- Q2 (brainstorm): <question>
- Q3 (interview, waits on <upstream group>): <question>. Needs: <the upstream answer>. Upstream: [log](../<upstream effort>/interview-log.md#open-questions). Decision ticket: <link, when wayfinder holds it>

## Parked
- <decision the user deferred>. <one line on why it waits>.

## Facts found
- `<path>`: <finding>
```

- `Status:` is `open`, `waiting` or `done`. Set `waiting` when every remaining Open question waits on another group and the user confirms the rest. Set `done` only after the user confirms shared understanding with no question left.
- `Discovery pass: <need>` sits under `Status:` once the interview's Done step has offered its one pre-spec discovery pass. Keep it, so a later Done step goes straight to spec.
- A brainstorm Open question that cites `D<n>` reopens that decision. Until it is answered, `D<n>` stays settled. An answer that changes it settles a new `D` with `(replaces D<n>)` and removes `D<n>`; an answer that keeps it closes the question with no new `D`.
- A **waiting question** needs an answer another [Feature group](../brainstorm/FEATURE-GROUPS.md) has not settled. Tag it `waits on <group>`, name the answer it needs and link that group's log. It stays off the frontier, and the questions that depend on it wait with it; every other question is asked as usual.
- Settled decisions are `D1`, `D2`, in the order they settle. A `D` number is never reused or renumbered. Each decision has a one-line reason and links to any ADR or glossary term it produced.
- Open questions are `Q1`, `Q2`, each tagged with its source: `brainstorm`, `interview` or `Spec review`. List every known unsettled question of this effort, also the ones not yet on the frontier. Questions the interview finds get the `interview` tag.
- An accepted **Prerequisite** is a Settled decision tagged `Prerequisite`. It names a Module and the work on it that must finish before the build starts. A decision without both gets no tag.
- A decision the user defers goes to Parked, as `<decision>. <one line on why it waits>.` The reason names what it waits for, never who parked it.
- A settled decision the user takes back (moves out of scope, or defers) leaves Settled decisions and goes to Parked as `Was D<n>: <decision>. <one line on why it waits>.` Its `D` number stays retired.
- Before parking a settled decision, check whether a remaining decision or Open question depends on it. If one does, ask the user before parking.
- A fact a sub-agent finds goes to Facts found, as a path plus a finding.
- An off-topic idea goes to the ideas file, `.scratch/<effort>/ideas.md`, as a list line tagged `parked` under its Idea bucket or `Unsorted`. Create the file if absent. Then go back to the round.

## Later builds

When the user chooses to build one part first and deliver the rest later, split the plan on that round. A resolved Decision ticket settles the answer. Delivery still needs its own build. Leave rejected ideas, undecided options, existing Feature groups and Prerequisite tickets within one build on their usual paths.

Give each agreed build its own sibling effort under `.scratch/`. Keep the current folder for the first build. Under `Status:` in each Interview log, keep `Plan: <shared-slug> <order> <title>` on every save, e.g. `Plan: export 2 Filter rows`. Use the original effort slug and number from 1. Reuse existing logs for the same build.

Seed each new log as `open` with its own Concern, Folder, agreed decisions, dependencies, next question and Facts found. Carry the relevant Decision answers, evidence, case identifiers and acceptance criteria into that folder. Link local evidence there or to durable project files. A fresh session must be able to resume without another effort's files, chat or Git history. Leave implementation and ticket creation for that session.

Keep only the scope boundary in the current log for work moved out. Record the other titles under Parked and in the Wayfinder map's Out of scope when present. Show the paths at confirmation.

## Wayfinder offer

During the interview or while drafting a waiting spec, check the waiting questions for the same upstream decision. If one links a Decision ticket, point the user to that ticket. Otherwise, when the decision needs several sessions and has no `Wayfinder offered` marker, offer `/starterkit:wayfinder` on that decision (Codex: `$starterkit:wayfinder`). Append `Wayfinder offered` to its waiting question in the log before sending the offer. Keep the marker on later saves, including after a decline. When the user charts the decision, replace the marker with the Decision ticket link.

## Saving

Save before you send each round. Rewrite the whole file to the current state:

1. Move each answered question from Open questions to Settled decisions, or to Parked if the user deferred it. The folder answer is the exception (see Location).
2. Update `## Concern` when the scope changes. Split [later builds](#later-builds) when the user chooses a first build. Keep questions for every pick in this group. Other groups keep their own questions in the map and their own logs.
3. Add the questions of the new round to Open questions. Mark those asked this round as pending and keep the wording, options and recommendation so a short answer still works after a pause.
4. Add new facts to Facts found.

For a group interview, replace its entire `Open questions:` entry in the map with `Open questions: [<first pending question>](<log path>#open-questions)`. The link leads to every remaining question. Set the active group before sending the round. When the frontier is empty, save the pending request for confirmation until the user answers it.

Every round ends with this line, after the shorthand line: "Saved to `<path>`. Safe to continue in a new session." It is the only note about sessions. Add no warning about context size.

## Resuming

Read the whole log. For a group interview, follow its link to the [discovery map](../brainstorm/FEATURE-GROUPS.md) to show the pending question and next available group. Selecting this log makes its group active. On a switch, use the chosen group's log for all further answers. Resume the pending round with its original numbering. If the user already supplied an answer, apply it once before asking the remaining frontier. For older logs without a marked round, recompute the frontier from Open questions. Settled decisions stay settled.

Before the round, read the upstream log of each waiting question. When it settled the needed answer, drop the `waits on` tag, add the upstream decision to the question's context line and return the question to the frontier, with `Status: open`. Otherwise it keeps waiting.
