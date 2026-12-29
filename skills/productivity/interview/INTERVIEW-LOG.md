# Interview log

The file holds the current state of the interview, so a new session resumes from it alone. It is state, not a transcript: it holds outcomes, never the conversation.

## Location

`.scratch/<effort>/interview-log.md`, one per effort folder.

- For a brainstorm [Feature group](../brainstorm/FEATURE-GROUPS.md), use its linked effort and write the first entry as [Group log](#group-log) says. Use this log for every session on the group.
- Otherwise, propose a short kebab-case effort folder name.

The Orient step creates the file at its end, before round 1, with Concern, Facts found and Open questions. Record the effort on the `Folder:` line. When proposing a new folder, its name is the only question of round 1, asked under the Orient summary when there is one. Offer two names as choices. If the user renames it, move the log and update its links in both directions. The folder is never a Prerequisite.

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
- Q1 (interview, pending): <title>. <context>. <each choice as asked, if offered: letter, headline, explanation>. <if choices were offered: Recommended: <letter>, <reason>>.
- Q2 (brainstorm): <question>
- Q3 (interview, waits on <upstream group>): <question>. Needs: <the upstream answer>. Upstream: [log](../<upstream effort>/interview-log.md#open-questions). Decision ticket: <link, when wayfinder holds it>

## Parked
- <decision the user deferred>. <one line on why it waits>.

## Facts found
- `<path>`: <finding>
```

- `Status:` is `open`, `waiting` or `done`. Set `waiting` when every remaining Open question waits on another group and the user confirms the rest. Set `done` only after the user confirms shared understanding with no question left.
- `Pace: <number>` or `Pace: all ready` sits under `Status:` while a [pace](SKILL.md#pace) the user set for the rest of the interview holds. Write the line on the save after they set it, keep it on every save, update it when they change the pace and remove it when they go back to one question. No line means one question per message, so a request for one batch writes none.
- `Discovery pass: <need>` sits under `Status:` once the interview's Done step has offered its one pre-spec discovery pass, or a [pre-spec pass](../brainstorm/PRE-SPEC-PASS.md#a-pick) has reopened the log. Keep it, so a later Done step goes straight to spec.
- An Open question that cites `D<n>` reopens that decision: a brainstorm question, or a **conflict**, where later evidence (a verdict, a trial, a fact found) contradicts `D<n>`. For a conflict, cite `D<n>` to the user, show the evidence beside it and reopen only the questions that depend on it. Until it is answered, `D<n>` stays settled. An answer that changes it settles a new `D` with `(replaces D<n>)` and removes `D<n>`; an answer that keeps it closes the question with no new `D`. A decision that rested on the replaced one stays in Settled decisions while a question citing it is open.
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

## Group log

On first entry, use the [selected group's records](ORIENT.md#3-read) to write one log a new session can resume from alone. Take picks from that group's member list and verdicts from the user's trial feedback.

For interactive trials [find the record](../TRIALS.md#find-the-record) at entry, on late picks and on resume. Carry the [current trial fields](../TRIALS.md#save-every-iteration) into Facts found. Keep any unanswered comment on a pick first among trial uncertainties.

Before deriving the opening, [carry over scoped answers](../LINKED-ANSWERS.md#in-a-group-interview). Leave settled points out of Uncertain. Use links for outstanding questions so their original Issue remains the single active record.

- **Concern**: the person, the moment, the consequence they suffer and the goal, then every pick by title, linked to the discovery map and the shared Example in `ideas.md`. Mark each problem picked without an approach `Approach: open`.
- **Facts found**: copy the Example's `Start`, `Action` and `Expected` even after a skip or immediate pick. When the group uses a Walkthrough step instead, copy that step and keep gaps explicit. Keep each `Evidence:` entry with its step, label and source. For each pick record its trial state (`none`, `skipped`, `pending` or `run`). Keep the prototype link if present, actual or partial Result, user's Verdict and remaining Uncertain items separate. In the trial entry, mark only what the trial showed as Observed.
- **Settled decisions**: record only the user's choices. Keep each chosen approach as picked and each agreed correction from the group or its picks as a separate `D`. Scope each agreed refinement to its pick. Tag an untested correction `(agreed, untested)` until a trial or build shows it. A problem picked alone settles no approach.
- **Open questions**: every opening question, then every held question, as the Opening defines them. An opening question has its title from the Uncertain line, its whole text from its source, and that source as its tag, such as `(brainstorm)`. When it depends on another question or on a verdict, end its line with `Depends on: Q<n>.` Each pending trial adds one `Trial verdict` question naming its pick, tagged `(brainstorm, verdict pending)` until a message asks it, then `(brainstorm, pending)`.

```markdown
## Concern
A host at the door when a party of six arrives in two halves: the late pair waits while the host searches again. Goal: seat the party as members arrive. Picks: Check in party members. [Example](./ideas.md#door), [discovery map](./ideas.md#picked)

## Settled decisions
- D1: Check in party members one by one. Picked after the trial.
- D2 (agreed, untested): The host can seat the first four before the rest arrive. The user's correction; the demo seated whole parties only.

## Facts found
- Example: Start: a booking for six, four at the door. Action: check in the four. Expected: the booking shows two still to come.
- Evidence: Walkthrough step 3, Observed: the late pair waited 4 minutes in the timed replay (`door.js:40`).
- Trial run, Observed: the demo showed "2 to come" after four check-ins. [demo](./prototype-check-in.html)
```

**Opening.** Before round 1, show the **Example** (start, action, expected or the saved Walkthrough step), the **Choice** (the group's picks and any open approaches), the **Trial** (each result and verdict, pending line with any partial result, `skipped` or `none`) and what is still **Uncertain**, one line each. Write the Uncertain line first, before drafting any question, from exactly three sources: these picks' trial uncertainties, the group's open questions and each open approach. Each item is a short title (`Door width; Who seats the late pair`), separated by `;`.

The **opening questions** are one question per item on the Uncertain line, its title the item word for word, plus a saved `Trial verdict` question for each pending verdict an item depends on. Every other question you find, before round 1 or while the opening runs (an assumed number, a term, wording, who acts, a routine), is a **held question**: save it in Open questions tagged `(interview, round 2)`. The tag means "after the opening", however many messages the opening takes, so an opening question never gets it, also when it has to wait. Before sending, match the title of each opening question to an item on the line; a title with no item, other than `Trial verdict`, is a held question.

Round 1 shows these lines and the first opening question. The others follow at the interview's [pace](SKILL.md#pace). The questions a [partial reply](SKILL.md#pace) left open come before any other. Then, before each round, choose its questions in this order:

1. The items whose every dependency has an answer, in the order of the line.
2. `Trial verdict`, when an item still waits for it and the user has not said they have no verdict yet.
3. Held questions, at the same pace but never in a round with an opening question. They start only when no opening question can be asked now: each one has an answer, is parked, depends on something that has no answer yet, or is the verdict that the user does not have yet.

A `Small picks` entry from `brainstorm` is one item and stays one question. Choice a takes every default and names each pick with its default. Choice b changes the picks the user names and keeps the other defaults.

An item that needs a measurement is an open question, as the [Question format](SKILL.md#question-format) says: name its unit in the context line. An item that needs a decision, such as a policy, gets choices and a recommendation.

**Pending verdict.** Before any decision the Check, Expected or prototype could change, ask what the user saw and would change as its own open question. Suggest no answer. For other trials, the Opening’s Trial line is enough until the verdict is due. On a verdict for the latest version, record it separately from Result, prototype, corrections and uncertainty in Facts found and the linked ideas file on the same save. Follow [Trials](../brainstorm/FEATURE-GROUPS.md#trials) for that pick only. Set `Trial: run` and remove its `Pending trial:` line for that version. Verify both records agree. A revision starts a fresh pending verdict.

A partial result, silence or postponement leaves the question tagged `verdict pending` with `No verdict yet.` Keep the interview open, continue independent questions and ask again when the rest is settled. For a skip or other exit without a verdict apply [trial closure](../TRIALS.md#on-every-turn) in both records. Put each dependent decision to the user with the verdict or gap in context. Settle only on the user’s answer. For conflicts follow [Shape](#shape).

## Wayfinder offer

During the interview or while drafting a waiting spec, check the waiting questions for the same upstream decision. If one links a Decision ticket, point the user to that ticket. Otherwise, when the decision needs several sessions and has no `Wayfinder offered` marker, offer `/starterkit:wayfinder` on that decision (Codex: `$starterkit:wayfinder`). Append `Wayfinder offered` to its waiting question in the log before sending the offer. Keep the marker on later saves, including after a decline. When the user charts the decision, replace the marker with the Decision ticket link.

## Saving

For each answer to a linked question, [update its source and dependent ideas](../LINKED-ANSWERS.md#on-each-answer-and-before-resuming) immediately.

Save before you send each round. Rewrite the whole file to the current state:

1. Move answered design questions from Open questions to Settled decisions, or to Parked if deferred. Keep folder answers in Concern and trial evidence in Facts found. On an explicit switch between alternatives update the group’s picks and Concern. Retire superseded decisions and refinements to that pick’s history in Facts found. Revisit only affected questions and clear stale confirmation.
2. Update `## Concern` when the scope changes. Split [later builds](#later-builds) when the user chooses a first build. Keep questions for every pick in this group. Other groups keep their own questions in the map and their own logs.
3. Add the questions of the new round to Open questions. Tag as `pending` exactly the questions this message asks, and save each as shown, with its wording, choices and recommendation, so a short answer still works after a pause. That line is the only record of what its letters mean. After a partial reply, the round is the questions the reply left open: keep their lines unchanged. A question not sent yet keeps its own tag until a round sends it.
4. Add new facts to Facts found. Preserve the question number and any chosen letter with the answer, including the exact idea number and name when applicable. Keep verdicts here and design answers with their decisions.

For a group interview, replace its entire `Open questions:` entry in the map with `Open questions: [<first pending question>](<log path>#open-questions)`. The link leads to every remaining question. Set the active group before sending the round.

For [final confirmation](SKILL.md#done), keep `Status: open`. Save one line under Open questions, `- Q<n> (interview, confirmation pending): <summary and question>`. On resume, ask it again unless the user already answered it. The closing command records `Final confirmation: Q<n>` under `Status: done` and replaces the question with `None.`. Remove the confirmation line whenever the interview reopens.

After an interactive trial save, end with the [trial prompt](../TRIALS.md). Otherwise every logged round ends with this line after the one on how to answer: "Saved to `<path>`. Safe to continue in a new session." It is the only note about sessions. Add no warning about context size.

## Resuming

Read the whole log. Its Concern, Facts found and decisions govern. Keep each `(agreed, untested)` tag. For a group interview, follow its [discovery map](../brainstorm/FEATURE-GROUPS.md), [reconcile linked answers and conflicts](../LINKED-ANSWERS.md) before asking, then show the pending question and next available group. Selecting this log makes its group active. On a switch, use the chosen group's log for all further answers. Settled decisions stay settled.

1. For an interactive trial, check [feedback](../TRIALS.md) before repeating questions. For a letter identifying an idea, verify it still maps to the saved idea number and name. Clarify a mismatch. Apply each supplied answer once.
2. Read the upstream log of each waiting question. When it settled the needed answer, drop the `waits on` tag, add the upstream decision to the question's context line and return the question to the frontier, with `Status: open`. Otherwise it keeps waiting.
3. Ask the questions still tagged `pending` or `confirmation pending`, all of them and only them, together in one message at any pace. `verdict pending` is another tag, for a verdict that no message is asking: it waits for its turn in step 4. An older version could save a decision that depends on that verdict as `pending`: ask it after the verdict. Show each with its saved number, wording, letters and recommendation. A question whose choices an older version saved without letters keeps its number, wording and recommendation, and gets its choices lettered now.
4. After that round, ask from the frontier at the pace the log's `Pace:` line sets, as [Shape](#shape) says. A log with no `pending` question starts here, with the frontier recomputed from Open questions. In a group log, the [Opening](#group-log) says which question comes next.
