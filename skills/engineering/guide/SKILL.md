---
name: guide
description: Ask how the skills fit together, how your repo works, or how to fix a kit run that went wrong. Plain-English answer, at most one next command, no file written.
disable-model-invocation: true
argument-hint: "[your question]"
---

# Guide

You don't remember every skill, so ask. The answer is plain English with at most one recommended next command. This skill is read-only.

## Process

### 1. Classify the question

- **Plugin side**: which skill fits, what comes next in the flow, what a skill does, how skills relate.
- **Repo side**: how the user's code or domain works, what a term means, why something is shaped as it is.
- **A run that went wrong**: a kit run that did not do what the user expected (a skill that never loaded, a stale next step, a build left open, a wave left unmerged).
- **Neither**: answer in one line and name the skill that fits (a bug or slowdown in the user's own code is `diagnosing-bugs`, a concept to learn is `teach`). Stop there.

A question with both sides gets the plugin side first, then the repo side. Read only what each side needs.

### 2. Plugin side

Read the Flow map below. Before stating what a skill does, comparing two skills or recommending a step be skipped, read each named skill's `SKILL.md`: the map is for orientation only, and a close-call line does not stand in for the read.

Asked how to start or resume a selected Feature group, give the interview command from Flow map step 2 with its discovery map and group name. After shipping a group, read the kept map and use Ship's handoff in step 9 of the Flow map. For a general "what next?" mid-effort (a `.scratch/<effort>/` folder with tickets or an Interview log exists), point at `rundown`: it reads the effort's records and tells you what can run next.

Asked how to review or look back on a build, name all three of retro's modes (Flow map step 8), each with when it fits, then recommend the one that fits the question, with its command.

### 3. A run that went wrong

Read [TROUBLESHOOT.md](TROUBLESHOOT.md), for this class only. Read its matching row, then that skill's whole `SKILL.md` (a grep or partial read does not count) and the file it links for the rule, before giving the fix: current instructions beat a stale row. With no matching row, answer from the named skill's `SKILL.md`. A fix that is a command is the one recommended command. Name `retro` for a cause that may repeat, a missing row included.

### 4. Repo side

There is no map here. Read the Orient reading path on demand, matched the way the Orient step matches:

1. Match the words of the question against glossary terms and **Module** names, yourself, in conversation. More than 3 Modules match: ask one narrowing question first. None match: say "no existing module matches" and go on.
2. Read the glossary and the Architecture doc in full (paths in `docs/agents/context-docs.md` at the git root, else `GLOSSARY.md` and `ARCHITECTURE.md` at the root). In a multi-context repo, read `GLOSSARY-MAP.md` first, then only the matched contexts.
3. Read only the ADRs and specs linked from the matched Modules, by following each one's `Specs:` and `ADRs:` lines. A `none` means no link exists; say so. The Spec index (`docs/specs/README.md`) is the fallback for work not yet built.
4. Cite the doc each part of the answer came from.

For a "why is it shaped this way" question that no ADR answers, read `git log` on the matched Module's `Lives in` path and label each inference as one. For any other gap, say the docs do not answer and name where in the code to look: the Module's `Lives in` path and its Interface file. The user reads the code from there. Start no explorer sub-agent.

With no Context docs, answer the plugin side only and suggest `bootstrap-context`.

### 5. An effort in progress

When the question concerns an effort that has not shipped, also read that effort's Scratch (`.scratch/<effort>/`: Interview log, ideas file, tickets, Rundown), read-only, and label that part of the answer "not yet shipped". Take the effort the question names, the only folder when there is one, and ask which when there are several.

### 6. Answer

- Give the smallest complete answer first, with the context the user lacked folded into it, in a few sentences. Order: answer, then the command on its own line, then a final line that is a question offering the next layer of explanation, naming it (for example "Want the repair flow too?"). Nothing follows that question.
- A term opens with its plain meaning and its common name, once, as a bridge (even when the glossary lists that name under _Avoid_). Then tie it to the repo with the **bold** glossary term, in the sense `GLOSSARY.md` gives it. The bold term stays the name used.
- Plain English, short sentences, every line carrying content: no framing labels (no lead-ins such as "Next:", "Fix:", "Run:" or "Caveat:", no "Sources:" line; name a source inside the sentence that uses it).
- For three or more parts, offer a diagram series only when the user asks for one.
- Exactly one command appears in the whole answer, none for pure information. Every other skill, an alternative you mention included, goes by its bare name as in the Flow map, never as a second command. Write the command in the harness's syntax (`/starterkit:<skill>`, Codex `$starterkit:<skill>`) and complete: add the argument the skill takes, read from the repo (list the folders with `ls`; a glob can miss a directory), such as `/starterkit:rundown .scratch/export-csv`, so the user pastes it as is: no `<placeholder>`, no missing argument.

Done when the answer is given, its sources are named, and no file is touched.

## Flow map

A **flow** is a path through the skills. Most paths run along one **main flow**, and the on-ramps merge onto it. Everything else is standalone, or a vocabulary layer underneath.

For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#plan), explain how agents verify the work and show optional draft comparisons in chat before release.

### The main flow: idea to ship

The route most work travels, from an idea to a shipped build.

1. **`brainstorm`** (optional) is **discovery**, the entry before the interview. Give it a goal, a rough idea, an app or one area of it, or a skill. For a broad request such as "how do I improve this app", start here: it asks what matters before proposing fixes or investigating. A fresh look can mean layout, keeping your place, a slow Save or another goal. With enough context it states the task, outcome, check and exclusions in one sentence and gives ideas immediately. Each round shows every idea found, by topic with the strongest first, and each idea keeps its number and title. You answer in one reply with any mix: several picks across topics, one idea to dig into, an idea of your own, one to pass on or park, or plain words. A small, clear pick goes on the pile for the spec, and a bigger one waits in a queue you order. Go round as often as you like: the loop ends when you are satisfied, ask to interview something now, or stop. Everything is saved every turn, so a later `brainstorm` on the same effort shows where you paused, the queue and what is unexplored. For an unclear experience, try labeled simulations. Choose Neither and describe what happened. Correct the same example until it matches your report. That confirms only the problem you describe.

   When trying an interaction could change your choice, `prototype` automatically prepares HTML comparing the same task today and with each idea. You can decide from chat alone. Simple wording stays there. Other choices may get an optional walkthrough, rehearsal or demo. Save feedback alone or explicitly pick with feedback. A comment on your pick gets a follow-up next reply. Retry each revision on the same case. Only your latest-version verdict clears it. Postpone or say nothing to leave it open. Skip to leave it unverified. Other decisions can continue. On “Not saved”, use Retry or Copy answer and paste into chat. Both keep the same ID. Editing starts a new submission. Resume with the prompt from any save, even after switching groups. Before handoff use `/starterkit:brainstorm .scratch/<effort>/ideas.md "Ref: 2 Message"`. After handoff even that old prompt finds the latest feedback and next step in the owning log. Continue with `/starterkit:interview-with-docs .scratch/<group>/interview-log.md "Ref: 2 Message"` (Codex uses `$starterkit:` for both). Ambiguous ownership holds only that handoff. A trial exception stays in scope across retries and pauses. It ends on a final verdict, exit, skip, pass or withdrawal.

   When one idea rests on something unsettled, brainstorm settles that alone while the other ideas go on. It checks a wrong assumption with you, and asks before it changes a glossary term. It uses screenshots for layout and replays tasks when behavior matters. It offers measurement after ideas. If it spots a freeze during another review, it finishes that review before offering timing and waits for permission. Asking why Save is slow starts scoped diagnosis with `diagnosing-bugs`. Timing alone covers only the agreed comparison. A fix supplied for that investigation triggers automatic replay of both waits (saved and typing again). App changes need separate permission. It offers one **research ticket** for a missing outside fact. Say yes and `research` answers that ticket in the background, in its own effort folder. The idea reads `Research: open` until the finding is linked, and a later `brainstorm` picks up an open ticket. Skip discovery when the idea is already sharp.

   A simple clarification stays in chat. For linked questions or even one postponed question, `brainstorm` opens a **Standalone interview ticket** in a sibling effort. Rundown takes you back to `brainstorm` outside build waves. Only linked decisions spanning sessions prompt a `wayfinder` command. Decline and continue in order, or run it to move only open questions to Decision tickets. Answers follow every affected idea. Changed answers hold affected picks for your review. Only explicit picks take relevant decisions and sources into their interview.

   On each start and resume, brainstorm and logged interviews consult one project-root `CONSTRAINTS.md` across glossaries. They clarify scope and duration, then save confirmed lasting rules immediately. Screen rules can last across efforts. Local preferences and rejection reasons stay with the effort. Single-user excludes planning for extra users. A copy and a second sign-in have different consequences. You decide before a rule changes. The skill rereads the file to preserve unrelated edits and flags new conflicts. If the file disappears, it compares recoverable decisions and asks before restoring. A failed save leaves the rule active here, warns that other efforts may miss it and retries automatically until verified. Glossary edits need separate approval of the exact text.

   When you're satisfied, `brainstorm` compares all saved ideas and explains its recommendation for each goal. Only your picks enter a **Feature group**, one per goal across topics, with one logged interview before amending a spec that covers the goal or writing a new one. Even "spec it now" starts with that interview. Only choices needing a missing fact wait for research. Open preferences become interview questions. You can interview one pick now, even a problem with the approach open, and keep the rest saved. With no picks, nothing starts.

   You confirm or change the groups and routes before handoff. Each group in `.scratch/<effort>/ideas.md` links its picks, evidence and example under `## Picked` and keeps the agreed route in its open questions. Its small picks share one question with a proposed default for each. You get a recap of the first ready group and an `interview-with-docs` command for every ready group, recommended first (step 2). A wrong record holds only its group's command until corrected. Resume a trial in `brainstorm` or take it into the group interview while still pending. An interview already underway resumes its saved round and records a verdict in both the log and the ideas file.
2. **`interview-with-docs`** sharpens the idea after its **Orient step** reads the Context docs. For a selected group, run `/starterkit:interview-with-docs .scratch/<effort>/ideas.md "<group name>"` (Codex: `$starterkit:interview-with-docs` with the same arguments). All its picks share one **Interview log** in its linked effort. It writes glossary terms and ADRs as it goes. For a runnable prototype outside these trials, use `handoff` out, `prototype` in the new session and `handoff` back with what you learned.
   A finished interview with no unmet need hands you the `to-spec` command (step 3) straight away. When it uncovers a specific need nobody explored, its handoff offers one **pre-spec pass** instead: `/starterkit:brainstorm <log path> <need>`. To review how the finished decisions work together, ask for it yourself: `/starterkit:brainstorm <log path> --audit` replays them in one scenario citing their decision numbers and saves the audit in `ideas.md`, leaving the log untouched. After either pass, a pick for the same outcome reopens the log, merges into it once and reopens only the decisions it touches; a pick for another outcome starts a new group with its own interview and log. Passing, or picking only for another outcome, leaves the finished log ready for `to-spec`.
3. **`to-spec`** turns the finished Interview log into a numbered spec in `docs/specs/` and adds its line to the Spec index. A group that depends on another group need not wait for it: its interview holds each question that needs an upstream answer as a **waiting question**, and `to-spec` writes an unnumbered draft in the effort until the upstream group settles them. For an upstream decision that needs several sessions, the interview or waiting draft offers `wayfinder` once. If a Decision ticket already exists, follow its link.
4. **`review-spec`** (optional) reads the draft spec with reviewers who never saw the interview, on three axes: Cut, Gaps, Conflicts. A question it raises that you accept reopens the interview.
5. **`to-tickets`** splits the spec into tracer-bullet tickets, each with a link to the spec, its **blocking edges** and **Run metadata** (Model tier, where, Verify). It flips the spec from `draft` to `building`. A Verify step may cite a **Verify skill**'s feature file (see Precondition). Each group's Issues go in its own effort, and an Issue that uses another group's behaviour is blocked only by the upstream Issue that delivers it.
6. **`rundown`** rebuilds the effort's checklist and prints the project folder and next action. Open that folder for the next session. It lists approved Prerequisites first. Either whole build can start with one, even if it is the only ready ticket. While an open ticket requires the desktop App itself and no Verify skill exists, it also names an optional `/starterkit:setup-verify` step beside the next action. In a Git working tree it offers `builder-spec` when an ordinary ticket or approved Prerequisite linked to the effort's spec is `ready-for-agent` with no outstanding blockers and the interview is neither open nor waiting. In Claude Code on the local Markdown tracker it then offers `autopilot-builder` as well. Outside Git, build one ticket at a time and skip Ship. Skills that change tickets refresh it themselves. When you split a plan into builds, each gets its own Interview log. Rundown shows the other builds beside Ship so you can continue one now or after shipping.
7. **Build**, in a fresh session per step. A Prerequisite approved in the interview or `to-tickets` quiz follows ordinary needs and verification checks. Only its dependents wait for its verified merge. Both whole builds use Playwright for browser checks, even on older desktop tickets. You handle the steps that need the desktop App itself. Both whole builds finish independent work before grouping the requests you can act on for each ticket. After your reply they resume its branch with current work and repeat Verify from the start.
   - **`builder`** one ticket at a time, blockers first. Use the complete Builder command from that ticket’s rundown block as the fresh-session prompt. This records the build session and triggers the guarded refresh.
   - **One wave** with two or more unfinished tickets on a checked-out branch. Paste its launch block from `rundown` into one chat. Claude Code opens parallel sessions and Codex starts parallel subagents. Each ticket gets its own worktree. The launcher merges verified branches in ticket order on a branch of the wave's own, checks and reviews the result there, then lands it on your branch in one step.
   - **`builder-spec`** builds the spec's ready **frontier** in parallel on one **integration branch**. When it needs help, it forecasts what can finish unaided and asks for input and limits while starting independent work. A stopped ticket and its dependents stay open. The report gives one rerun command for the open list, plus a line per stopped ticket. You choose when to run `retro` and `ship`.
   - **`autopilot-builder`** builds the effort one ticket at a time while you are away from the PC. Use `/starterkit:autopilot-builder .scratch/<effort>` in Claude Code with Git and the local Markdown tracker. After triage it forecasts what can finish on “go” alone and what each optional answer unlocks. Accept the Grant with “go” and include any answers in that reply. Use `reply <NN>` for one set-aside ticket. If another build is running, it finishes first. Autopilot waits out usage limits and alerts you once at the end.

   `builder` and `builder-spec` draw and check sketchnote pages or assemble their PDF with `inking`. For code, each uses **`tdd`** and reviews the work with **`code-review`** (Standards and Spec axes). Reach for `tdd` or `code-review` on its own to build test-first or to review uncommitted work, a branch or a PR. When the work goes up as a pull request, **`pr`** shapes the body; the agent reaches for it whenever it writes one. Small work needs no spec: `builder` takes a plain description too.
8. **`retro`** looks back over builds and suggests changes to the agent's **environment**, not the code: structural fixes and missed skill triggers. Skip it for most tickets. Run it once per effort, before `ship`, and early for a ticket that closed after Verify repairs. `builder` prints the command when one is due, and `rundown` lists the effort's. It has three modes, picked by what you pass it:
   - **This session**: no argument, before clearing. Fits a session you saw go wrong. It covers that session alone.
   - **One earlier build**: one **reference**, from a fresh chat. Fits when you come back later, after `ship` has removed Scratch; the session record still holds what happened.
   - **Several builds**: the effort folder, which stands for every session its tickets name, or several references, from a fresh chat. Fits the end of an effort, or a mistake that may repeat across sessions. Each build gets its own parallel reviewer, and the report merges repeated findings.

   A reference is a ticket, a Claude session ID, a Codex chat link or ID, a session title, or a transcript path. Every build records its session on the ticket's `**Sessions:**` line.
9. **`ship`** closes the effort in one commit: it updates the Architecture doc to what now exists, marks the spec `shipped` and deletes Scratch. When a Build note names a wrong feature file, its approval message prints the `/starterkit:setup-verify <app>` repair command first, since Scratch takes the note with it. For ticketless work, `/starterkit:ship <commit>` (or a range or diff) updates the Architecture doc from that change alone. Ship checks the other builds can resume independently and lists their logs. When it cannot tell which ideas file holds the group, it asks you before it changes anything. The ideas file stays in its original folder while it holds another group, an ungrouped pick, a pending trial or an idea with open research. A pending trial comes first: resume its prototype with `/starterkit:brainstorm <map folder>`. Otherwise resume the active group with the interview command in step 2. If only ungrouped picks or open research remain, use the brainstorm command to group the picks or continue the research. When the ideas file can close, ship asks which unexplored, parked and untagged ideas to carry into a new effort, and those resume with `/starterkit:brainstorm .scratch/<new-effort>`. Such notes in a second ideas file, in the shipped effort's own folder, move into the ideas file that stays, or join that question when it closes. In Codex, use the `$starterkit:` prefix. A shipped effort is a good moment for `larper` (see Standalone).

The interview, `to-spec`, `review-spec` and `to-tickets` normally share a session. Without sub-agents, run `review-spec` in a fresh session so the reviewer reads the spec cold. If the **smart zone** runs out before `to-tickets`, resume from the Interview log in a fresh session (see Phase boundaries).

### On-ramps

Starting situations that generate work, then merge onto the main flow.

- **Illustrated study notes** → **`sketchnotes`**. Bring a topic or Markdown files, and choose how the pages are drawn: reuse a saved **House style** by name, design a fresh one, or keep a **reference image**'s whole Look. Run `/starterkit:to-spec` on the finished log, then `/starterkit:to-tickets` on the spec. Rundown offers `/starterkit:builder` by Issue and, in Git, `/starterkit:builder-spec` for the set. The assembly Issue records the finished study-set PDF.
- **A repo with code but no Context docs** → **`bootstrap-context`** (the **Brownfield bootstrap**). It fills a missing Architecture doc and glossary, the ADRs and a missing Spec index from the code, never overwrites, and is resumable. Merge onto the main flow at `interview-with-docs`, whose Orient step then has something to read.
- **Bugs and requests piling up** → **`triage`**. It moves issues through triage roles and produces agent-ready issues, which `builder` later picks up. Triage is for issues **you didn't create**: tickets from `to-tickets` are already agent-ready. `autopilot-builder` does a shorter review of its own effort before each run, without you, and leaves closing a ticket to you.
- **Something's broken or slow** → **`diagnosing-bugs`**. For the hard ones: the bug that resists a first glance, the flake, the regression, the slowdown. It builds a **tight feedback loop** before it theorises, then fixes with a regression test. When no seam can lock the bug down, `improve-codebase-architecture` is the skill for it.
- **An effort too large for one session** → **`wayfinder`**. It charts a **shared map** of **Decision tickets** and resolves them one at a time. When the map is complete, use `rundown` for the next step. You can review the Wayfinder sessions with `retro`.

### Codebase health

Upkeep, not feature work.

- **`improve-codebase-architecture`** surfaces **deepening opportunities**. Picking one starts an interview session on that candidate. `codebase-design` (below) is the bench you design the chosen one on.
- **`/starterkit:setup-verify <app>`** re-run repairs a **Verify skill** as the app's features change.

### Vocabulary underneath

Two model-invoked references that run beneath the other skills, each the single source of truth for its vocabulary. Reach for them directly when the **words**, not the process, are the problem.

- **`domain-modeling`**: sharpen the project's domain language: challenge a fuzzy term, resolve an overloaded word, record a hard-to-reverse decision as an ADR. `interview-with-docs` drives it to keep `GLOSSARY.md` clean.
- **`codebase-design`**: the deep-module vocabulary (module, interface, depth, seam, adapter, leverage, locality) for designing a module's *shape*. `tdd` and `improve-codebase-architecture` both speak it.

### Standalone

Off the main flow entirely.

- **`prototype`**: an inline comparison for simple wording or visual choices, or a throwaway program for behavior questions. A runnable design prototype is kept as a **primary source** on a throwaway branch out of main; a probe is recorded as its script path and output.
- **`research`**: delegate reading legwork to a **background agent**. It investigates a question against **primary sources** and leaves a cited Markdown file. Take the file into the main flow at `brainstorm` or `interview-with-docs`. `brainstorm` also offers it for one fact an idea waits on.
- **`to-questionnaire`**: for when the thing blocking you is in someone else's head. It interviews you about the send and writes them a questionnaire.
- **`inking`**: the drawing tools under `sketchnotes` and the pages `builder` and `builder-spec` draw. Reach for it directly to draw or check one page.
- **`wizard`**: for steps only a **human** can take (credentials, CI secrets, a third-party dashboard, a one-off cutover). It generates an interactive bash script. Model-invoked, so the agent reaches for it when it hits a wall only you can pass.
- **`wait-what`**: the corrective for a message that did not land. The agent re-pitches what it just said with the context you were missing, in the `GLOSSARY.md` vocabulary.
- **`in-your-own-words`**: the check that the agent understood you. It restates your goals and the problem you're trying to solve (`wait-what` re-pitches the agent's own message).
- **`awesome-readme`** helps visitors understand and try a repo, with one GitHub-style web preview before it updates the root README.
- **`larper`** drafts a LinkedIn post in chat about a repo or personal milestone.
- **`showcase-media`** finds or captures visuals for either workflow. Use it directly when all you need is the visual.
- **`teach`**: learn a concept over multiple sessions, using the current directory as a stateful workspace.
- **`writing-for-agents`**: the reference for writing documents agents consume: skills, `AGENTS.md`, pointed-at docs. It also holds the **Eval**, which settles a disputed line or proposed cut by comparing two versions.

### Close calls

Skills easily confused, one line per set.

- **`handoff`, `rundown`, `retro`**: `handoff` carries this session's context to another session; `rundown` prints the effort's next command from its tickets; `retro` reviews a finished build and fixes the agent's environment.
- **`builder`, `builder-spec`, `autopilot-builder`**: `builder` builds one ticket or a plain description. For the whole build, pick `autopilot-builder` when you are leaving the PC (one ticket at a time, Claude Code only) and `builder-spec` when you are staying for a parallel build.
- **`code-review`, `review-spec`**: `code-review` reviews code (a branch, a PR or uncommitted work); `review-spec` reviews a draft spec before tickets.
- **`prototype`, `research`**: `prototype` compares drafts in chat or runs code, including a probe script for how a library, API or tool behaves when reading would not settle it; `research` reads primary sources and leaves a cited note.
- **`interview-with-docs`, `interview-me`, `interview`**: in a repo, `interview-with-docs` keeps an Interview log and writes glossary terms and ADRs; outside one, `interview-me` saves nothing. `interview` is the primitive both run, and it probes a fact a short script settles instead of asking you.

### Precondition

What a repo needs before the flows above.

- **`setup-skills`**: run once per repo, before the first engineering flow. It configures the issue tracker, triage labels, Context docs layout, model tiers and the agent-skills block. Re-run it to fill what is missing.
- **`/starterkit:setup-verify [<app>]`** (Codex: `$starterkit:setup-verify`): run once per **App** you want to prove changes in. It writes a **Verify skill** at `.claude/skills/verify-<app>/`, with a **Doctor** and a **Feature map**, and leaves changes uncommitted for you to commit. It has no on-ramp: `rundown` offers it when a desktop ticket needs it.

## Phase boundaries

A **phase** is a chunk of work inside a session: the interview, the implementation, the QA. At the **boundary** between two phases you have five options, and picking between them is the fuzziest decision in this map: **Continue**, **`/clear`**, **`handoff`**, a **subagent**, **`/compact`**.

Read [PHASE-BOUNDARIES.md](PHASE-BOUNDARIES.md) for the ordered tree: the five questions, the reasoning behind each branch, and why the primary-source cost makes **Continue** the one to rule out first. Decide **at** a boundary; mid-phase, continue or split the rest into subagents.
