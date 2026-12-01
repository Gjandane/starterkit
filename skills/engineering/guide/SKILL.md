---
name: guide
description: Ask how the skills fit together or how your repo works. Plain-English answer, at most one next command, no file written.
disable-model-invocation: true
argument-hint: "[your question]"
---

# Guide

You don't remember every skill, so ask. The answer is plain English with at most one recommended next command. This skill is read-only.

## Process

### 1. Classify the question

- **Plugin side**: which skill fits, what comes next in the flow, what a skill does, how skills relate.
- **Repo side**: how the user's code or domain works, what a term means, why something is shaped as it is.
- **Neither**: answer in one line and name the skill that fits (a bug to chase is `/diagnosing-bugs`, a concept to learn is `/teach`). Stop there.

A question with both sides gets the plugin side first, then the repo side. Read only what each side needs.

### 2. Plugin side

Read the Flow map below. Before stating what a skill does or recommending a step be skipped, read that skill's `SKILL.md`: the map is for orientation only.

Asked how to start or resume a selected Feature group, or how to continue after shipping one, give the interview command from Flow map step 2 with its discovery map and the group's name (after a ship, the next unshipped group). For a general "what next?" mid-effort (a `.scratch/<effort>/` folder with tickets or an Interview log exists), point at `/rundown`: it holds the whole checklist and prints the next unchecked step.

Asked how to review or look back on a build, name all three of retro's modes (Flow map step 8), each with when it fits, then recommend the one that fits the question, with its command.

### 3. Repo side

There is no map here. Read the Orient reading path on demand, matched the way the Orient step matches:

1. Match the words of the question against glossary terms and **Module** names, yourself, in conversation. More than 3 Modules match: ask one narrowing question first. None match: say "no existing module matches" and go on.
2. Read the glossary and the Architecture doc in full (paths in `docs/agents/context-docs.md` at the git root, else `GLOSSARY.md` and `ARCHITECTURE.md` at the root). In a multi-context repo, read `GLOSSARY-MAP.md` first, then only the matched contexts.
3. Read only the ADRs and specs linked from the matched Modules, by following each one's `Specs:` and `ADRs:` lines. A `none` means no link exists; say so. The Spec index (`docs/specs/README.md`) is the fallback for work not yet built.
4. Cite the doc each part of the answer came from.

When the docs do not answer, say so and name where in the code to look: the matched Module's `Lives in` path and its Interface file. The user reads the code from there.

With no Context docs, answer the plugin side only and suggest `/bootstrap-context`.

### 4. An effort in progress

When the question concerns an effort that has not shipped, also read that effort's Scratch (`.scratch/<effort>/`: Interview log, ideas file, tickets, Rundown), read-only, and label that part of the answer "not yet shipped". Take the effort the question names, the only folder when there is one, and ask which when there are several.

### 5. Answer

- Missing context first: one or two sentences the user lacked, then the answer.
- Plain English, short sentences. Put glossary terms in **bold**, in the sense `GLOSSARY.md` gives them.
- At most one recommended next command, none for pure information.

Done when the answer is given, its sources are named, and no file is touched.

## Flow map

A **flow** is a path through the skills. Most paths run along one **main flow**, and the on-ramps merge onto it. Everything else is standalone, or a vocabulary layer that runs underneath.

### The main flow: idea to ship

The route most work travels. You have an idea and want it built.

1. **`/brainstorm`** (optional) is **discovery**, the entry before the interview. Give it a rough idea, a named app area, an open audit of an app, or a skill. It walks through that as its user would, pitches up to three overlooked needs at a time, strongest first, and recommends which earn a place in the first build. You pick, explore, ask for more or pass on each pitch. When trying a pitch could change your choice, brainstorm offers a detour through `/prototype`: the question and the prototype's link wait in the discovery map, a later `/brainstorm` on the same effort asks what you found, and your verdict goes with the pitch as you pick or pass it. Picks for one user outcome form a **Feature group** in the discovery map, under `## Picked` in `.scratch/<effort>/ideas.md`. Skip discovery when the idea is already sharp.
2. **`/interview-with-docs`** sharpens the idea after its **Orient step** reads the Context docs. For a selected group, run `/starterkit:interview-with-docs .scratch/<effort>/ideas.md <group name>` (Codex: `$starterkit:interview-with-docs` with the same arguments). All its picks share one **Interview log** in its linked effort. A fresh chat shows the pending question and the next group you can switch to. The interview writes glossary terms and ADRs as it goes. Outside a repo, `/interview-me` runs the same interview and saves nothing. For a question that needs a runnable answer, use `/handoff` out, `/prototype` in the new session and `/handoff` back with what you learned.
   When the interview uncovers a specific need nobody explored, its handoff names the need and offers one **pre-spec pass**: `/brainstorm <log path> <need>` pitches for that need alone. A pick for the same outcome joins the group and reopens only the decisions it touches; resume the interview to settle them, and it hands straight to `/to-spec`. A pick for another outcome starts a new group with its own interview. Passing on every pitch leaves the finished log ready for `/to-spec`.
3. **`/to-spec`** turns the finished Interview log into a numbered spec in `docs/specs/` and adds its line to the Spec index. No interview. A group that depends on another group need not wait for it: its interview asks what it can answer now and holds each question that needs an upstream answer as a **waiting question**. With only those left, `/to-spec` writes an unnumbered draft in the effort; once the upstream group settles them and the interview finishes, `/to-spec` finalizes the numbered spec, even before the upstream group builds anything. For an upstream decision that needs several sessions, the interview or waiting draft offers `/wayfinder` once. If a Decision ticket already exists, follow its link.
4. **`/review-spec`** (optional) reads the draft spec with reviewers who never saw the interview, on three axes: Cut, Gaps, Conflicts. Recommended after `/to-spec`, never required. A question it raises that you accept reopens the interview, even after a pre-spec pass.
5. **`/to-tickets`** splits the spec into tracer-bullet tickets, each with its **blocking edges** and **Run metadata** (Model tier, effort, where, Verify). It flips the spec from `draft` to `building`. Each group's Issues go in its own effort, and an Issue that uses another group's behaviour is blocked only by the upstream Issue that delivers it, so the rest can start before the upstream group ships.
6. **`/rundown`** creates or rebuilds the effort's checklist on request and prints the project folder and the next step: once a build ticket is ready and no Prerequisite is open, the `builder-spec` command with the effort's spec filled in; the wave and per-ticket commands stay in the checklist. Open that folder as the project before starting the next session. Skills that change tickets (`/to-tickets`, `/wayfinder`, `/builder`, `/builder-spec`) refresh an existing generated Rundown when one exists, so the checklist stays current on its own.
7. **Build**, in a fresh session per step:
   - **`/builder`** one ticket at a time, blockers first. Each ticket is self-contained, so the last one's context is disposable.
   - **`/builder-spec`** for the whole spec in one run. It reads the tickets as a **task graph**, runs implementer sub-agents across the ready **frontier** in parallel, starts each dependent as soon as its blockers merge, and lands everything on one **integration branch**. A stopped ticket stays open and the rest continue; it ends with a code review and a report of open tickets, with one retro reference per ticket's build, and leaves `/retro` and `/ship` to you.

   Either way the code is built by driving **`/tdd`** (one red-green slice at a time) and closed out with **`/code-review`**, a two-axis review (Standards and Spec). Before commit, `/builder` supplies a working-tree review against `HEAD`, including new files and scoped to its own changed paths. Reach for `/tdd` on its own to build a behaviour test-first, and `/code-review` on its own to review uncommitted work or a branch or PR against a fixed point. When the work goes up as a pull request, **`/pr`** shapes the body. It is model-invoked, so the agent reaches for it whenever it writes one. Small work needs no spec: `/builder` takes a plain description too.
8. **`/retro`** (optional) looks back over a build and suggests changes to the agent's **environment**, not the code: navigation pointers, automated checks, coding standards, steering files, tooling. A Claude Code parallel launch pauses before cleanup so you can run it in any ticket session or skip it. It has three modes, picked by what you pass it:
   - **This session**: no argument. Run it at the end of a build, before clearing, while the work is fresh. `/builder` ends by offering it.
   - **One earlier build**: one **reference**, from a fresh chat. Fits when you come back later, after `/ship` has removed Scratch; the session record still holds what happened.
   - **Several builds**: several references, from a fresh chat. Fits when a mistake may repeat across sessions, or after a `/builder-spec` run. Each build gets its own parallel reviewer, and the report merges repeated findings with every session cited.

   A reference is a Claude session ID, a Codex chat link or ID, a session title, or a transcript path. `/builder-spec` lists one per ticket it built, and the Rundown's Retro step shows the command for both forms. Each finding names where its fix belongs (this repo, the owning skill, the setup template); retro applies the ones you pick there, or files an Issue with the owner when its source is out of reach, and `/ship` commits a local one before Scratch goes. Retro's completion marker ticks the Rundown's Retro step; the `retro` skill says when it writes one.
9. **`/ship`** closes the effort in one commit: it updates the Architecture doc to what now exists (the first ship in a repo without one offers a doc drafted from the code), marks the spec `shipped` and deletes Scratch. For ticketless work with no Scratch, `/ship <commit>` (or a range or diff) updates the Architecture doc from that change alone and skips the spec, status and index steps. Every ship also adds the Module links to specs and ADRs the doc lacks, and turns each ADR mismatch the user accepts into a `needs-triage` Issue, leaving the ADR as it was. When the shipped effort was one **Feature group**, ship marks it `Shipped:` in the discovery map and keeps the map, even in the brainstorm folder that group used, while other groups remain. It prints the interview command for the next one, which continues through its own spec and Issues in its own effort. A shipped effort is a good moment for `/larper` (see Standalone).

Keep the interview, `/to-spec`, `/review-spec` and `/to-tickets` in **one unbroken session**: the Rundown tags them "same session", so they build on the same thinking. When the **smart zone** runs out before `/to-tickets`, start a fresh session and resume from the Interview log (see Phase boundaries).

### On-ramps

A starting situation that generates work, then merges onto the main flow.

- **Illustrated study notes** → **`/sketchnotes`**. Bring a topic or Markdown files, and choose how the pages are drawn. To **reuse** a saved **House style**, name it: the visual design questions are skipped, and after you approve the sourced outline you get one new sample of its hardest passage to approve or revise, in the style's Look and arranged to explain that passage. Its structure differs from the style's last approved sample whenever another fits, and when none does, it says why it keeps the same one. For a **fresh design**, you say what must stay fixed, compare three print proposals of one passage, each in its own **Look** and structure, then pick one, **combine** a base proposal with elements from the others, or ask for another round (three new Looks, or one kept Look in three structures), and may save its drawing rules as a named House style. Bring a **reference image** to keep its whole Look instead: you settle the colour roles, approve its palette on a swatch sheet (colours too alike in greyscale are lightened or darkened first), then compare that Look in three structures. Want a new colour scheme? Start a fresh design rather than naming a saved style. With saved styles and no name or image, it asks which to use. Corrections stay in the run, and a saved style changes only when you ask for that. Run `/starterkit:to-spec` on the finished log, then `/starterkit:to-tickets` on the spec. Each Learning objective gets one content Issue, even across several images, which carries the set's approved rules: a fixed copy under `sketchnotes/<effort>/` that a later change to the House style leaves alone. `/starterkit:to-tickets` ends in a handoff commit, so a fresh worktree has the rules, the spec and the Issues. The Rundown lists their build commands before final PDF assembly. `/starterkit:builder` builds one objective's pages in a fresh session and records them under `## Pages`. Both draw, render and check their pages with `/inking`. Once every content Issue is resolved, `/starterkit:builder` on the assembly Issue merges the pages into one PDF beside the approved sample and records its path under `## PDF`.

- **A repo with code but no Context docs** → **`/bootstrap-context`** (the **Brownfield bootstrap**). From the code it fills each configured context's missing Architecture doc and glossary, the ADRs (or a record that none qualified), and a missing Spec index rebuilt from the existing specs. It never overwrites and is resumable. Where an Architecture doc already exists, it lists the Module links that doc lacks, for the next `/ship` to add. In a single-context repo where only the Architecture doc is missing, the first `/ship` can create it instead. Merge onto the main flow at `/interview-with-docs`, whose Orient step then has something to read.
- **Bugs and requests piling up** → **`/triage`**. It moves issues through triage roles and produces agent-ready issues, which `/builder` later picks up. Triage is for issues **you didn't create**: tickets from `/to-tickets` are already agent-ready.
- **Something's broken** → **`/diagnosing-bugs`**. For the hard ones: the bug that resists a first glance, the flake, the regression between two known-good states. It builds a **tight feedback loop** (one command that goes red on *this* bug) before it theorises, then fixes with a regression test. When no seam can lock the bug down, that is the finding, and `/improve-codebase-architecture` is the skill for it.
- **A huge, foggy effort: a greenfield project or a feature too big for one session** → **`/wayfinder`**. It charts a **shared map** of **decision tickets** on the issue tracker and resolves them one at a time, producing **decisions, not deliverables**, until the way is clear. Slower and denser than `/interview-with-docs`, so save it for the idea you cannot hold in one session. When the map clears it hands off: merge onto the main flow at `/to-spec`, which collapses the linked decisions into a buildable plan. Go straight to `/builder` only when the effort turned out small. Also use it for one upstream decision a dependent Feature group waits on, when settling it spans sessions: the map's child **Decision ticket** holds it, and the waiting question links to that ticket.

### Codebase health

Not feature work, just upkeep.

- **`/improve-codebase-architecture`** surfaces **deepening opportunities** whenever you have a spare moment. Picking one starts an interview session on that candidate. `/codebase-design` (below) is the bench you design the chosen one on.

### Vocabulary underneath

Two model-invoked references that run beneath the other skills, each the single source of truth for its vocabulary. Reach for them directly when the **words**, not the process, are the problem.

- **`/domain-modeling`**: sharpen the project's domain language: challenge a fuzzy term, resolve an overloaded word, record a hard-to-reverse decision as an ADR. It is the discipline `/interview-with-docs` drives to keep `GLOSSARY.md` clean.
- **`/codebase-design`**: the deep-module vocabulary (module, interface, depth, seam, adapter, leverage, locality) for designing a module's *shape*. `/tdd` and `/improve-codebase-architecture` both speak it.

### Standalone

Off the main flow entirely.

- **`/interview-me`**: the same interview as `/interview-with-docs`, but it writes no Interview log. For when you are not in a repo (a plan, a design, a piece of writing). In a repo use `/interview-with-docs`.
- **`/interview`**: the interview primitive itself. `/interview-me` and `/interview-with-docs` are the two named ways in, and `/triage`, `/wayfinder`, `/improve-codebase-architecture`, `/awesome-readme` and `/larper` run it internally. When you run it directly and plan to turn the saved log into a spec, it uses the same pre-spec pass as step 2.
- **`/prototype`**: a throwaway program that answers one design question (does this state model feel right, what should this UI look like). The answer folds into the real code; the prototype is kept as a **primary source** on a throwaway branch out of main.
- **`/research`**: delegate reading legwork to a **background agent**. It investigates a question against **primary sources** and leaves a cited Markdown file. Take the file into the main flow at `/brainstorm` or `/interview-with-docs`.
- **`/to-questionnaire`**: for when the thing blocking you is in someone else's head. It interviews you about the send (who, what you need back) and writes them a questionnaire. What comes back is material for `/interview-with-docs` or `/to-spec`.
- **`/inking`**: the drawing tools under `/sketchnotes` and the pages `/builder` draws. It renders a page in given style and print rules, finds ink that crosses a label, and assembles the study-set PDF. Reach for it directly to draw or check one page.
- **`/wizard`**: for steps only a **human** can take (credentials, CI secrets, a third-party dashboard, a one-off cutover). It generates an interactive bash script that opens each URL and captures each value. Model-invoked, so the agent reaches for it when it hits a wall only you can pass.
- **`/wait-what`**: the corrective for a message that did not land. The agent re-pitches what it just said with the context you were missing, in plain English, in the `GLOSSARY.md` vocabulary.
- **`/awesome-readme`** helps visitors understand and try a repo. An interview settles the reader, focus and visuals. You can review one GitHub-style web preview before it updates the root README.
- **`/larper`** drafts a LinkedIn post in chat about a repo or personal milestone, such as earning a certificate. An interview settles the reader, technical depth, angle and optional attachment.
- **`/showcase-media`** finds or captures visuals for either workflow. Start with whichever deliverable you need. A later run can reuse the same file. Use it directly when all you need is the visual.
- **`/handoff`**: write a portable markdown file so another session can pick up the work.
- **`/teach`**: learn a concept over multiple sessions, using the current directory as a stateful workspace.
- **`/writing-for-agents`**: the reference for writing documents agents consume: skills, `AGENTS.md`, pointed-at docs.

### Precondition

**`/setup-skills`**: run once per repo, before the first engineering flow. It configures the issue tracker, triage labels, Context docs layout, model tiers and the agent-skills block. Re-run it to fill what is missing.

## Phase boundaries

A **phase** is a chunk of work inside a session: the interview, the implementation, the QA. At the **boundary** between two phases you have five options, and picking between them is the fuzziest decision in this map: **Continue**, **`/clear`**, **`/handoff`**, a **subagent**, **`/compact`**.

Read [PHASE-BOUNDARIES.md](PHASE-BOUNDARIES.md) for the ordered tree: the five questions, the reasoning behind each branch, and why the primary-source cost makes **Continue** the one to rule out first. Decide **at** a boundary; mid-phase, continue or split the rest into subagents.
