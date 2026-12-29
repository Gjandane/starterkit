# starterkit

Agent skills for Claude Code (and Codex) that take a piece of work from idea to shipped commit. You get interview, spec, tickets, build, review and ship, plus a set of docs that carry what you decided from one piece of work to the next. [Install](#install) takes one command, and `/starterkit:guide` then tells you where to start.

starterkit is a fork of [Matt Pocock's skills](https://github.com/mattpocock/skills) (v1.3.1, MIT). Most of the good ideas here are his. I changed the parts that kept breaking for me, and the [changes section](#what-changed-from-mattpocockskills-and-why) explains each one.

## Why this fork

Upstream works well for one piece of work in one session. My work spans many sessions in repos that already exist, and that is where it broke.

| With upstream | What starterkit changed | What I get now |
|---|---|---|
| Every interview in an existing repo started cold | The interview reads the glossary and `ARCHITECTURE.md` before its first question. `bootstrap-context` writes those docs for an older repo | I stopped re-explaining the architecture at the start of each session |
| A long interview died with its context window | `interview-log.md` saves decisions and open questions after every round | A fresh session picks up at the next question |
| Specs sat in a scratch folder and got lost | Specs are numbered files in `docs/specs/` with an index. `ship` closes the effort in one commit and updates the architecture doc | A change to an old feature finds the spec and decisions behind it |
| The agent that wrote a spec reviewed its own gaps | `review-spec` sends the draft to two fresh agents that never saw the interview | Missing cases and contradictions surface before any ticket exists |
| I reread tickets to work out the next command | Tickets record model tier, where to run and how to verify. `rundown` rebuilds the checklist from ticket status and the effort's records, and once build work is ready it prints one command that builds the whole spec | There is always one next step, already typed out, and a finished step stays ticked |
| `implement` stopped at tests and code review, so nothing ran the ticket's own checks | `builder` runs the ticket's verify steps after code review. A failed step keeps the ticket open | A ticket closes only when its own checks pass |
| Retro looked at one session and stopped at suggestions | `retro` reviews this session, an earlier build or a whole effort's builds in parallel, then applies the fixes you pick at their source | A mistake that repeats across builds becomes a check |
| Skills called Claude Code's `Skill` tool, and `AGENTS.md` was a symlink | Skills say "Load the X skill", and `AGENTS.md` is a real file | The same skills run in Codex and on Windows |

## Built with itself

I build starterkit with starterkit. [Spec 0004](./docs/specs/0004-bootstrap-and-retro.md) is a typical run, five days from spec to ship:

1. **26 Nov.** The spec and 14 tickets, each with its verify steps.
2. **26 to 30 Nov.** `builder` built the tickets one by one. Several verify steps drove a real skill run in both Claude Code and Codex, and a ticket stayed open until its run passed.
3. **30 Nov.** `retro` over those builds found that the rundown checklist had carried Codex commands that lacked the `starterkit:` prefix, which Codex needs to find a plugin skill, from ticket 02 to ticket 14. The fix went into [`scripts/check.sh`](./scripts/check.sh), so the commit fails now instead of a reviewer having to remember.
4. **30 Nov.** `ship` updated [`ARCHITECTURE.md`](./ARCHITECTURE.md) and marked the spec shipped, in one commit.

The next feature starts from that architecture doc and the [spec index](./docs/specs/README.md), not from me explaining the repo again.

[Spec 0006](./docs/specs/0006-rundown-orchestration.md) started from a bug in my own use. On an effort whose seven decision tickets had already delivered a manual, `rundown` still showed six open steps and sent me back to the interview. Now it reads the interview log, the spec, the map and retro's marker, and says why each skipped step is closed.

## Install

You need Claude Code 2.1.275 or later. Run this once in a terminal:

```bash
claude plugin install starterkit --marketplace gjandane/starterkit
```

This installs the plugin for your user, so it works in the CLI and in Code tab sessions of the Claude desktop app.

You can also install it from inside a Claude Code session:

```
/plugin marketplace add gjandane/starterkit
/plugin install starterkit@starterkit
```

To check it loaded, type `/starterkit:guide` in a session. You should get the guide skill.

To update later:

```bash
claude plugin marketplace update starterkit
```

## First steps in a repo

1. Run `/starterkit:setup-skills` once per repo. It asks where your issues live (GitHub, GitLab or local markdown files), which triage labels you use and how your docs are laid out, then writes that into `AGENTS.md`.
2. If the repo is older than the skills, run `/starterkit:bootstrap-context`. It reads the code and writes the docs the other skills expect.
3. Not sure what to run next? Ask `/starterkit:guide`. It answers in plain English and suggests one command.

The main flow for a feature looks like this. The steps in brackets are optional.

```
[brainstorm] -> interview-with-docs -> to-spec -> [review-spec] -> to-tickets
     -> rundown -> builder (per ticket), builder-spec (whole spec)
        or autopilot-builder (whole effort, while you are away)
     -> [retro] -> ship
```

## What changed from mattpocock/skills, and why

The [table above](#why-this-fork) is the short version. The workflow changes here fix one of two problems. In an existing repo, every interview started from zero. And across sessions, nothing survived a closed context window. A few new skills cover work outside code that I do in the same sessions.

I kept upstream's folder layout and most skill names, so you can diff the two repos and see what moved.

### New workflow skills

- **brainstorm.** When you're still exploring, brainstorm questions your approach and suggests other ways to reach your goal. It shows every idea it found, by topic with the strongest first. Pick several, dig into one or add your own in one reply. Small picks go on a pile for the spec and bigger ones wait in a queue you order. Everything is saved so you can come back. When you're satisfied, brainstorm compares all saved ideas and explains which goals call for amending a spec or writing a new one. You can change the plan before handoff. Only your picks go into the logged interview for each goal.
- **bootstrap-context.** A repo that never used these skills has no glossary and no architecture doc, so the interview has nothing to read. This skill writes those docs from the existing code. You correct its list of modules before it starts. It never overwrites a doc that already exists.
- **review-spec.** The agent that wrote a spec can't see its own gaps. review-spec starts two fresh agents that never saw the interview. They report what to cut, what's missing and what contradicts itself, as one numbered list. You accept findings by number.
- **rundown.** Upstream left me rereading tickets to work out the next command. Rundown rebuilds the checklist from the tickets, interview log, spec, Wayfinder map and Retro marker. It prints the next action and cites the reason for each skipped step. An open prerequisite comes first. In Git, once a ticket for the effort's spec is ready and the interview is neither open nor waiting, Rundown offers one `builder-spec` command, and in Claude Code with local Markdown tickets an `autopilot-builder` command after it. You can still run a single ticket. On a checked-out branch, each wave with two or more unfinished tickets gets one prompt to paste into a chat. Claude Code opens parallel sessions and Codex starts subagents, each in its own Git worktree. The launcher merges verified branches in ticket order and keeps unmerged work for inspection. Outside Git, it offers one ticket at a time and marks Ship inapplicable. Skills that change tickets refresh an existing generated checklist when they can identify the effort and read its ticket source.
- **setup-verify.** When I checked a change in the running app, each session worked out again how to launch it, how to reach the feature and whether a pass came from a stale build. setup-verify writes a Verify skill for one app into your repo: a Doctor that checks the running instance is worth driving, how to launch and drive it, and one file per feature saying what end state proves it works. Run it again later and it repairs what drifted. A ticket's verify step can cite a feature file, and `builder` then runs the Doctor first.
- **ship.** Upstream had no step that closes a piece of work, so the docs drifted away from the code after every build. ship updates the architecture doc to match what was built, marks the spec as shipped and deletes the scratch folder. All of that lands in one commit, and it asks every question before it writes anything.

### New skills outside the code flow

- **awesome-readme and showcase-media.** awesome-readme agrees on a reader and a focus with you, drafts the root README and can show a GitHub-style preview before it writes. showcase-media finds or captures the screenshot, GIF or diagram, and the same file works in a README and a post.
- **larper.** Drafts a LinkedIn post about a repo or a personal milestone, tuned to the reader you pick.
- **in-your-own-words.** The agent restates your goals and the problem you're trying to solve, so you can correct a misreading early.
- **sketchnotes and inking.** Plan and draw illustrated study notes as one print-ready PDF. inking renders each page and flags ink that crosses a label.

### Changed skills

- **The interview reads the repo first.** Upstream started cold, and I re-explained the architecture every session. Now an Orient step matches what you want to change against the glossary and the module list. It reads only the docs that match, then gives you a summary of at most 10 lines before the first question.
- **The interview saves a log after every round.** A long interview used to die with its context window. Now `interview-log.md` records settled decisions, open questions and parked ideas. A new session picks up where the old one stopped.
- **Questions are easier to read.** I ran `/wait-what` after almost every round, so its rules are now part of the question format. The interview asks one question at a time, or several when you ask for them. Each question has one line of context. When there are choices, each has a letter and a short explanation, and a pick with its reason follows. Reply with a letter, "yes" to take the pick, or your own words.
- **A living architecture doc.** The glossary holds words and ADRs hold single decisions. Nothing described the system as it is today. `ARCHITECTURE.md` fills that gap in at most 200 lines, with one short entry per module.
- **Specs are kept.** Upstream specs lived in a scratch folder and got lost. Now each spec is a numbered file in `docs/specs/` with an index, so a later change to an old feature can find the spec behind it.
- **Tickets say how to run them.** Each ticket now records a model tier (which sets the model and effort), where to run it (CLI, desktop or cloud), the steps that verify it and its constraints. `rundown` turns those into commands.
- **builder reads less and checks more.** It reads the ticket, the spec, the glossary, the architecture doc and the ADRs for the modules it touches, and nothing else. After code review it runs the ticket's verify steps. If one fails, the ticket stays open. It leaves build notes for `ship`.
- **builder-spec keeps going around a stuck ticket.** It builds independent tickets in parallel and merges verified work one ticket at a time. A dependent starts as soon as its last local blocker merges, not when the whole wave ends. A ticket that needs your input or fails its merge stays open with its dependents, the rest finish, and the report says what blocks it. A rerun skips resolved tickets. The run stops before Retro and Ship, which stay yours.
- **retro covers more than one session and applies its fixes.** Upstream reviewed one session and listed suggestions. Now retro has three modes: this session, one earlier build, or several builds. Each build records its session on its ticket, so naming the effort folder reviews them all. `builder` asks for a retro only when a ticket needed repairs or was the effort's last. For several builds, it reviews each in parallel and merges the results into one report that cites its sources. Each fix you pick is applied at its source, and a new check has to fail on the original mistake before it counts. A fix it can't reach becomes an Issue for its owner. A review you finish after the last build (or, in an effort that ended in decisions, once its decision tickets are done) writes `retro-done.md` in the effort folder, so `rundown` ticks Retro. A review that missed a recorded session, or one while tickets are still open, leaves Retro open, and reopening a ticket makes an earlier marker stale.
- **code-review sees new files.** Upstream diffed against a fixed point, which misses files git doesn't track yet. It now reads uncommitted changes and new files too, so `builder` can review before it commits.
- **pr backs its blast radius with a fact.** Upstream's PR template rated blast radius in one word, with optional notes on what could break. Now the rating comes with one fact that bounds the impact, such as the caller it reaches and the search that shows it, or the unchecked assumption that stops you bounding it.
- **writing-for-agents can settle a disputed line by running it.** Authors who disagreed about a sentence used to argue. Its no-op rule now points to `EVAL.md`, a method for comparing two versions of an instruction on the same tasks, with a decision rule and a repeat in a second harness before a cut.
- **Works in Codex too.** Upstream told the agent to call Claude Code's `Skill` tool when one skill loads another, and Codex has no such tool. Those lines now say "Load the X skill". `AGENTS.md` was a symlink, which breaks on Windows, and is now a real file. I test mostly in Claude Code, so treat Codex support as less proven.

### Renamed skills

| Upstream | Here | Why |
|---|---|---|
| `grilling` | `interview` | Says what it does |
| `grill-me` | `interview-me` | Follows `interview` |
| `grill-with-docs` | `interview-with-docs` | Follows `interview` |
| `implement` | `builder` | Pairs with `builder-spec` |
| `implement-spec` | `builder-spec` | Builds a whole spec |
| `ask-matt` | `guide` | It's a guide to this plugin, not Matt |
| `setup-matt-pocock-skills` | `setup-skills` | Shorter, and this is a different plugin |

### Unchanged

`research`, `wizard`, `teach`, and `wait-what` match upstream v1.3.1 file for file.

### Removed

- Upstream's `deprecated` skill folder.
- Upstream's publishing setup (docs site pages, changesets, release workflow, issue templates). This is a smaller project and doesn't need them.

## Skill reference

Skills split by who can start them. **User-invoked** skills run only when you type them, for example `/starterkit:interview-me`. They run a flow. **Model-invoked** skills can be typed too, and the agent also reaches for them by itself when the task fits. They hold the reusable rules. A user-invoked skill may load model-invoked skills but never another user-invoked one.

### Engineering

**User-invoked**

- **[guide](./skills/engineering/guide/SKILL.md).** Ask which skill or flow fits your situation, or how your repo works. Plain-English answer, at most one next command, writes no file. Explains retro's three modes (this session, one earlier build, several builds) and when each fits.
- **[interview-with-docs](./skills/engineering/interview-with-docs/SKILL.md).** An interview that also builds your project's domain model. It sharpens terms and updates `GLOSSARY.md` and ADRs as it goes.
- **[triage](./skills/engineering/triage/SKILL.md).** Move issues through a fixed set of triage states.
- **[improve-codebase-architecture](./skills/engineering/improve-codebase-architecture/SKILL.md).** Scan a codebase for places to simplify, show them in an HTML report, then interview you on the one you pick.
- **[bootstrap-context](./skills/engineering/bootstrap-context/SKILL.md).** Write the missing docs (architecture doc, glossary, ADRs, spec index) from an existing codebase. Resumable, never overwrites.
- **[setup-skills](./skills/engineering/setup-skills/SKILL.md).** Configure a repo for the engineering skills (issue tracker, triage labels, doc layout). Run once per repo before the others.
- **[setup-verify](./skills/engineering/setup-verify/SKILL.md).** Write or repair a skill in your repo that proves changes in one running app, with one live-tested file per feature.
- **[to-spec](./skills/engineering/to-spec/SKILL.md).** Turn a finished interview log into a numbered spec file with an index line. No interview, only synthesis.
- **[review-spec](./skills/engineering/review-spec/SKILL.md).** Two reviewers who never saw the interview check a draft spec for things to cut, gaps and conflicts. One numbered list, accept by number.
- **[to-tickets](./skills/engineering/to-tickets/SKILL.md).** Break a plan, spec or conversation into thin end-to-end tickets. Each lists what blocks it and how to run it (model tier, where, verify steps). Written to a local file or to a real tracker with native blocking links.
- **[builder](./skills/engineering/builder/SKILL.md).** Build one ticket. Prints its run line, drives `tdd` under the ticket's constraints, runs `code-review` and the verify steps before committing, and leaves build notes for `ship`. Records its session on the ticket, and names the retro to run when one is due.
- **[builder-spec](./skills/engineering/builder-spec/SKILL.md).** Build a whole spec on one branch. Shows first what each open ticket needs from you. Sub-agents build every unblocked ticket in parallel under the `builder` rules, and a dependent starts as soon as its last local blocker merges. A stopped ticket stays open with its dependents while the rest continue, and a rerun skips resolved tickets. Ends with `code-review`, a list of open tickets, and every build recorded on its ticket for a later retro.
- **[autopilot-builder](./skills/engineering/autopilot-builder/SKILL.md).** Build an effort one ticket at a time while you are away. You read what will run and what it may decide alone, say go and leave. One session first triages the tickets that wait for it: it checks each claim, writes a brief for what is proven and asks about the rest. Another reads what older tickets need from you, and you can correct it. A ticket that needs you is set aside with its question while independent ones go on, usage limits are waited out, and one alert comes at the end. Claude Code and local Markdown tickets only.
- **[ship](./skills/engineering/ship/SKILL.md).** Close a finished effort in one commit. Updates the architecture doc, marks the spec shipped, deletes scratch. Given a commit instead, updates the architecture doc from that change alone.
- **[wayfinder](./skills/engineering/wayfinder/SKILL.md).** Plan work too big for one session as a map of decision tickets, then settle them one at a time.
- **[retro](./skills/engineering/retro/SKILL.md).** Three modes: this session (no argument, before clearing), one earlier build, or several builds, named from a fresh chat by effort folder, ticket, session ID, Codex chat link or ID, title, or transcript path. Suggests fixes to the agent's setup (navigation, checks, coding standards, steering files, tools), most severe first. Several sessions get parallel reviews merged into one cited report. The fixes you pick are applied at their source, a mechanical one as a wired check, or filed as an Issue with their owner when the source is out of reach. A review finished after the effort's last build (or after the decision tickets of an effort that ended in decisions) writes `retro-done.md`, which ticks the Retro step in `rundown`.

**Model-invoked**

- **[rundown](./skills/engineering/rundown/SKILL.md).** Rebuild the effort's checklist from its records and print the next action, including a whole-spec build when ready in Git or a single ticket outside Git.
- **[prototype](./skills/engineering/prototype/SKILL.md).** Build throwaway code to answer one design or behaviour question. One HTML file for logic and state, several very different UI versions you can switch between, or a probe: the smallest script that shows how a library, API or tool actually behaves.
- **[diagnosing-bugs](./skills/engineering/diagnosing-bugs/SKILL.md).** A strict loop for hard bugs and slowdowns. First build a command that reliably shows the bug, then shrink it, list causes, test them one by one, fix, and keep the repro as a test.
- **[research](./skills/engineering/research/SKILL.md).** A background agent reads primary sources for a question and saves a Markdown file with every claim linked to its source.
- **[tdd](./skills/engineering/tdd/SKILL.md).** Red-green-refactor, one small slice at a time.
- **[domain-modeling](./skills/engineering/domain-modeling/SKILL.md).** Keep the project glossary honest. Challenges fuzzy terms, tests them with edge cases, and updates `GLOSSARY.md` and ADRs inline.
- **[codebase-design](./skills/engineering/codebase-design/SKILL.md).** Rules and vocabulary for deep modules, meaning a lot of behaviour behind a small interface that you can test through that interface.
- **[code-review](./skills/engineering/code-review/SKILL.md).** Two separate reviews of committed changes since a commit or branch, or uncommitted work including new files. Standards checks it against the repo's coding standards and common code smells. Spec checks it against the ticket or spec it came from.
- **[pr](./skills/engineering/pr/SKILL.md).** The shape of a pull request body. A small visual of the change, before/after proof, and a note on how hard it is to undo and how much could break.
- **[wizard](./skills/engineering/wizard/SKILL.md).** Generate an interactive bash script that walks you through steps only a human can do, like setting up credentials or clicking through a third-party dashboard.

### Productivity

**User-invoked**

- **[awesome-readme](./skills/productivity/awesome-readme/SKILL.md).** Write the root README for first-time visitors. Choose the focus and visuals in an interview, then optionally review a GitHub-style web preview.
- **[brainstorm](./skills/productivity/brainstorm/SKILL.md).** Explore ideas by topic, pick several or dig into one, and resume any time. Compare all saved ideas and review the recommended route for each goal before sending your picks to interview.
- **[interview-me](./skills/productivity/interview-me/SKILL.md).** Get interviewed about a plan or design until every open decision is settled. Saves no files.
- **[handoff](./skills/productivity/handoff/SKILL.md).** Compact the current conversation into a handoff document so another agent can continue.
- **[larper](./skills/productivity/larper/SKILL.md).** Draft a LinkedIn post in chat about your repo or a personal milestone. Choose the reader, angle and optional attachment in a short interview.
- **[sketchnotes](./skills/productivity/sketchnotes/SKILL.md).** Plan illustrated study notes from a topic or your Markdown files. A short interview on your goal, what you know and what you must see, then an outline of each learning objective with its sources, study question and proposed drawing. A saved House style then draws one new sample of the hardest passage. A fresh design gives three proposals to compare, each in its own Look and structure. With a reference image, the three try its Look in three structures, once you approve its palette, adjusted where two colours would print too alike in greyscale. The sample you approve sets the drawing rules for the whole set, and you can save a fresh design's rules under a name for the next subject.
- **[teach](./skills/productivity/teach/SKILL.md).** Learn a new skill or concept over several sessions, with the current folder as the lesson workspace.
- **[to-questionnaire](./skills/productivity/to-questionnaire/SKILL.md).** Turn a decision only someone else can make into a Markdown questionnaire for them to fill in.
- **[wait-what](./skills/productivity/wait-what/SKILL.md).** Run it when a reply doesn't make sense. The agent explains again with the context you were missing, using your glossary's words.
- **[in-your-own-words](./skills/productivity/in-your-own-words/SKILL.md).** Run it to check the agent understood you. It restates your goals and the problem you're trying to solve.

**Model-invoked**

- **[inking](./skills/productivity/inking/SKILL.md).** Drawing tools for printable study pages, used by `sketchnotes` and `builder`. Draws a page in your style rules with the fonts it ships, renders it at paper size with Chrome or Edge, finds ink that crosses a label, and assembles the pages into one study-set PDF.
- **[interview](./skills/productivity/interview/SKILL.md).** The interview loop itself, used by `interview-me`, `interview-with-docs`, `triage`, `wayfinder` and `improve-codebase-architecture`.
- **[showcase-media](./skills/productivity/showcase-media/SKILL.md).** Find or capture a screenshot, GIF, architecture diagram or milestone image. Reuse the same file in a README and a post.
- **[writing-for-agents](./skills/productivity/writing-for-agents/SKILL.md).** How to write skills, `AGENTS.md`/`CLAUDE.md` and other docs an agent reads.

## Working on the plugin

Clone the repo and load your checkout in the CLI:

```bash
claude --plugin-dir <path-to-checkout>
```

Rules for editing skills are in [AGENTS.md](./AGENTS.md). Run `bash scripts/check.sh` before committing.

Run all test scripts with `bash scripts/run-tests.sh`. It skips a suite that already passed on the same files (`CHECK_FRESH=1` runs every one). Each runs as a standalone program, including Python tests that exit after their own checks.

For matched read-only Claude reviews, set `READ_ONLY_REVIEW=1` on each call to `scripts/drive-skill.sh`. The driver checks that startup lists only Read and no MCP servers. Discard a failed turn before scoring.

## Credits

Several skills here rewrite ideas from Lauren Tan's [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT) in this kit's words, never copied.

## License

MIT, same as upstream. See [LICENSE](./LICENSE). The fonts in `skills/productivity/inking/fonts/` are under the SIL Open Font License, each with its licence beside it.
