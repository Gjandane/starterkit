# Starterkit architecture

Starterkit is a library of agent skills that takes work from an idea through implementation and delivery.

Kind of repo: library (a Claude Code plugin with Codex metadata). ADRs: `.agents/adr/` and `../docs/adr/` at the git root (new ones go there). Specs: [docs/specs/README.md](docs/specs/README.md). Terms: [GLOSSARY.md](GLOSSARY.md).

Last updated: bbecf46..63eed04

## Shape

```text
marketplace.json -> plugin.json -> promoted skill folders -> host loads SKILL.md
                                         |
              +--------------------------+-------------------------+
              v                                                    v
   named skills + local references                 consumer repo and Issue tracker
                                                   ideas -> log -> spec -> Issues
                                                                            |
                                                      Architecture doc <- Build notes
```

## Public API

The manifest ships 38 skills (engineering, productivity). Claude Code runs `/starterkit:<name>`, Codex `$starterkit:<name>`. Each folder has a `SKILL.md` and `agents/openai.yaml`. A skill chains only to a model-invoked skill by name; a printed command is a handoff to the human. The interview log, spec file and Issues carry state across handoffs. Catalog: [README.md](README.md).

## Modules

### Setup and navigation

- Does: seeds consumer config, writes and repairs one **Verify skill** per **App**, fills gaps in Context docs (Architecture doc, glossary, ADRs, Spec index) from existing code, answers how skills and the repo fit together and how to fix a kit run that went wrong.
- Lives in: `skills/engineering/setup-skills/`, `skills/engineering/setup-verify/`, `skills/engineering/bootstrap-context/`, `skills/engineering/guide/`
- Interface: `setup-skills` previews config changes and writes the local tracker doc (cross-effort `Blocked by:`, a `Base:` line naming the folder `.scratch/` paths resolve against); `bootstrap-context` shows drafts and resumes against current source; `guide` answers in chat, smallest complete answer first, with at most one paste-ready command, from the Flow map (Feature groups, dependent groups, close calls), from `TROUBLESHOOT.md` (symptom-to-fix table, read only for a kit run that went wrong) or, for a "why" no ADR answers, from `git log`; `setup-verify [<app>]` writes `.claude/skills/verify-<app>/` (**Doctor**, **Feature map**; `VERIFY-SKILL.md`, `FEATURE-EXAMPLE.md`) and a Codex stub, runs upkeep (`UPKEEP.md`) when one exists, commits nothing; `setup-skills` prints its command for a runnable App with no Verify skill; `guide` describes it.
- Uses: domain-modeling
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md), [0002 setup-verify writes a project skill](../docs/adr/0002-setup-verify-writes-a-project-skill.md)
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0003 Sketchnotes variety](docs/specs/0003-sketchnotes-variety.md), amends 0001 and 0002, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Ideas and interviews

- Does: walks through real use to pitch overlooked needs, keeps a discovery map of **Feature groups** and trials, settles open design decisions.
- Lives in: `skills/productivity/brainstorm/`, `skills/productivity/interview/`, `skills/productivity/interview-me/`, `skills/engineering/interview-with-docs/`
- Interface: `brainstorm` keeps `ideas.md` (walkthrough, ranked pitches, Feature groups, trials; `FEATURE-GROUPS.md`, `PRE-SPEC-PASS.md`); `interview` owns the loop, log (`done` or `waiting`) and `ORIENT.md` reading path, probes a fact a short script settles instead of asking, and checks each draft and the closing summary against earlier answers; `interview-with-docs` records terms and ADRs; `interview-me` runs without a log.
- Uses: brainstorm uses prototype; interview-me and interview-with-docs use interview; interview-with-docs uses domain-modeling
- ADRs: none
- Specs: [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0003 Sketchnotes variety](docs/specs/0003-sketchnotes-variety.md), amends 0001 and 0002, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Architecture and domain modeling

- Does: defines Context doc formats (glossary, ADR, Architecture doc, shared scan and link check) and deep-module vocabulary; finds deepening candidates.
- Lives in: `skills/engineering/domain-modeling/`, `skills/engineering/codebase-design/`, `skills/engineering/improve-codebase-architecture/`
- Interface: `domain-modeling` (`ARCHITECTURE-FORMAT.md`, `ARCHITECTURE-SCAN.md`, `GLOSSARY-FORMAT.md`, `ADR-FORMAT.md`); `codebase-design` references; `improve-codebase-architecture` HTML report.
- Uses: improve-codebase-architecture uses codebase-design, interview, domain-modeling
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md)
- Specs: [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md)

### Spec authoring and review

- Does: turns a finished interview log into a numbered spec, or a waiting log into a draft; reviews drafts with fresh readers.
- Lives in: `skills/engineering/to-spec/`, `skills/engineering/review-spec/`
- Interface: `to-spec` writes spec and index line, or `spec-draft.md` with `## Waiting on` for a waiting log; `review-spec` returns one numbered list and can reopen the log.
- Uses: none
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md)
- Specs: [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Issue planning

- Does: triages Issues, maps Decision tickets, publishes ordered Issues, keeps the effort's checklist from Issue status and effort records.
- Lives in: `skills/engineering/triage/`, `skills/engineering/wayfinder/`, `skills/engineering/to-tickets/`, `skills/engineering/rundown/`
- Interface: `triage` applies roles; `wayfinder` works a map, gives a ticket a `Seed:` line naming the seed-doc sections its resolution reads, keeps a research branch local with a `git show` pointer when the repo has no remote, commits each resolution by path, links waiting questions to Decision tickets, reports a complete map; `to-tickets` publishes Issues with a `**Spec:**` link to their spec, upstream edges to other efforts, a shared file split first (one owner when it cannot split) and a migration script proven on a hand-migrated first batch; `rundown` rebuilds the checklist from Issue status, the Interview log, the spec's `Status:` and `Reviewed:` lines and `retro-done.md` (a guarded refresh equals a full rebuild), recognizes a decision-only effort, lists an optional `setup-verify` step while an open build Issue needs the desktop app (ticked once a **Verify skill** exists, printed beside the next action, never as it), shows Ship, the whole build and launch blocks `n/a` outside Git, prints the whole-build `builder-spec` command as next action with wave and single-Issue commands kept, keeps upstream blockers outside the waves, in each harness's syntax; `LAUNCH-BLOCK.md` merges a wave branch only with recorded evidence for every Verify step and no stop, keeps the worktree of one it holds, lists a post-merge failure that matches a reported **Base failure** unfixed, and reviews the merged run by the **Bar** rule both builders use; a `to-tickets` Verify step may cite a feature file, and an environment Issue's Verify may be "the Doctor passes".
- Uses: triage uses interview, domain-modeling; wayfinder uses research, prototype, interview, rundown, and domain-modeling when a question turns on a term or a hard-to-reverse decision; to-tickets uses rundown; the launch block gives its sessions [Build by Issue kind](skills/engineering/builder/ISSUE-WORK.md) and uses code-review
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md), [0001 Ticket changes refresh the Rundown](../docs/adr/0001-ticket-changes-refresh-the-rundown.md)
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Building

- Does: builds one Issue or all ready Issues of a spec in dependency order; proves each Verify step with evidence from the run; records doc mismatches, shape changes and open choices as **Build notes**.
- Lives in: `skills/engineering/builder/`, `skills/engineering/builder-spec/`, `skills/engineering/tdd/`
- Interface: `builder` takes an Issue or description, stops with the user's command on a refused permission, ends with a one-line retro offer; `builder-spec` selects Issues by their `**Spec:**` link, runs implementer sub-agents on one branch, each with a read list of exact paths and editing files only with file tools, merges one at a time on recorded evidence, holds an Issue on an open upstream blocker, reports stopped and Prerequisite Issues riskiest first with the rerun command (a rerun re-merges a kept verified branch), lists a retro reference per build; `tdd`; `ISSUE-WORK.md` holds the Verify and Build notes rules for `builder`, implementers and wave sessions (each step's clauses completed with copied evidence and its source, the form checked by `scripts/check_verify.py`, which `builder-spec` runs before every merge; a cited feature file's Doctor and cleanup run, the Feature map is never edited, a Build note names a wrong feature file); `BASE-FAILURE.md` reruns a failing old step on the base, and a proven **Base failure** stays unfixed and reported; a review in both builders fixes only what leaves the **Bar** unmet, adds a bug a user would hit or makes a comment untrue.
- Uses: both builders select Issue work through [Build by Issue kind](skills/engineering/builder/ISSUE-WORK.md) and use tdd, inking, code-review and rundown. Tdd uses codebase-design.
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md)
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Investigation

- Does: reproduces bugs, measures slowdowns against a noise floor, tests design choices, probes how a library, API or tool behaves, answers research questions.
- Lives in: `skills/engineering/diagnosing-bugs/`, `skills/engineering/prototype/`, `skills/engineering/research/`
- Interface: `diagnosing-bugs` loop from a failing command, `PERF.md` for a slowdown or speed goal; `prototype` throwaway artifact, kept at its saved link for a brainstorm trial, or a probe (`PROBE.md`) recorded as script path and output, with no branch; `research` cited Markdown note.
- Uses: none
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md)
- Specs: [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Review and delivery

- Does: reviews changes and proves each wrong result, drafts PR bodies, closes an effort against the docs, reviews finished builds and fixes a repeat mistake at its cause.
- Lives in: `skills/engineering/code-review/`, `skills/engineering/pr/`, `skills/engineering/ship/`, `skills/engineering/retro/`
- Interface: `code-review` Standards and Spec axes (Standards reads the smell baseline in `SMELLS.md`; a wrong result carries its command, actual and required output; an unprovable suspicion goes to the Unproven list, which callers list unfixed; each reviewer closes with a per-path Coverage list); `pr` (Blast Radius: rating plus a bounding fact or the unchecked assumption); `ship` (effort form, commit form, first Architecture doc, ADR-mismatch Issues, retro follow-ups, a `setup-verify` command in the plan per App whose Build note names a wrong feature file, discovery map kept until its last group ships, untracked Scratch and `evidence/` removed); `retro` (this session, one earlier build, several builds, each record read through `read-record.py`, line-numbered to stdout so parallel reviewers write no file; fix form: remove the faulty path, else the earliest reliable check; a breached written rule gains its check and a `CODING_STANDARDS.md` row; a missed skill trigger gets a description fix and a replay; hands each pick to its owner; writes `retro-done.md` after the last build, current only while newer than its tickets).
- Uses: ship uses domain-modeling; retro uses writing-for-agents
- ADRs: none
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Sketchnotes

- Does: plans illustrated study notes in a House style, draws, renders and checks printable pages.
- Lives in: `skills/productivity/sketchnotes/`, `skills/productivity/inking/`
- Interface: `sketchnotes` (`HOUSE-STYLE.md`, `REFERENCE-LOOK.md`); `inking` (`scripts/`, `fonts/`, `RULES.md`)
- Uses: sketchnotes uses inking, interview
- ADRs: none
- Specs: [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0003 Sketchnotes variety](docs/specs/0003-sketchnotes-variety.md), amends 0001 and 0002, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Communication

- Does: carries context to another session, writes a visitor-first root README, drafts a LinkedIn post about a repo or personal milestone, finds or captures visuals for both, collects outside decisions, re-pitches a reply.
- Lives in: `skills/productivity/handoff/`, `skills/productivity/awesome-readme/`, `skills/productivity/larper/`, `skills/productivity/showcase-media/`, `skills/productivity/to-questionnaire/`, `skills/productivity/wait-what/`
- Interface: `handoff` temp Markdown with branch, HEAD, uncommitted files, verified versus claimed results and a pickup line, never commits; `awesome-readme` root `README.md` with optional GitHub-style preview (`PREVIEW.md`, `scripts/preview.py`); `larper` draft in chat with optional attachment; `showcase-media` file path and alt text; `to-questionnaire` question file; `wait-what` re-pitch.
- Uses: awesome-readme and larper use interview, showcase-media
- ADRs: none
- Specs: [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Teaching and authoring

- Does: teaches in a workspace, generates a Bash wizard, holds agent-writing rules.
- Lives in: `skills/productivity/teach/`, `skills/engineering/wizard/`, `skills/productivity/writing-for-agents/`
- Interface: `teach`; `wizard` script template; `writing-for-agents` (`SKILL-MECHANICS.md`; `EVAL.md`, an **Eval** of base against changed instruction text, reached from the no-op rule).
- Uses: none
- ADRs: none
- Specs: [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0003 Sketchnotes variety](docs/specs/0003-sketchnotes-variety.md), amends 0001 and 0002, [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Unshipped skills

- Does: standalone workflows for git hooks, test assertions, exercises, pre-commit.
- Lives in: `skills/misc/`
- Interface: each folder's `SKILL.md`; catalog `skills/misc/README.md`
- Uses: none
- ADRs: none
- Specs: none

### Plugin tooling

- Does: registers skills, checks structure, drives real skill runs in both harnesses against a pinned plugin copy, seeds fixture projects.
- Lives in: `.claude-plugin/`, `scripts/`
- Interface: `plugin.json`, `marketplace.json`; `check.sh` (pass stamp, `CHECK_FRESH=1`; rejects origin repo and author names, broken relative links in skills (code skipped), a prefixed command naming no shipped skill, and a slash name in `guide`), `load-test.sh`, `list-skills.sh`, `drive-skill.sh` and `drive-codex.sh` (`--ref <git-ref>`; each session keeps its first-turn copy from `plugin-copy.sh`; `fixture-git.sh` sets up the fixture's Git and keeps `.drive/` logs out of it; `NO_GIT=1`: fixture outside Git; `drive-skill.sh` leaves out user settings; both, through `drive-skill-hook.py` as a PreToolUse hook, refuse calls naming the source checkout, not a sandbox), `test-drive-skill.sh`, `test-drive-codex.sh`, `test-check-links.sh`, `seed-fixture.sh` (`single|multi|shipped|index-only|effort|base-failure`), `drive-codex.sh` runs in Codex's MXC sandbox, `read-drive-log.py` (Claude and Codex logs; `--calls` prints every tool call whole), `count-words.py` (words in files with a total, or an anchored passage, for a spec's Growth budget), `test_count_words.py`, `test_read_record.py`, `test_check_verify.py`
- Uses: none
- ADRs: none
- Specs: [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

## Flows

### Register a skill

1. `marketplace.json` resolves the plugin root; `plugin.json` lists skill folders.
2. The host reads each `SKILL.md` and its invocation flag.
3. `check.sh` checks structure; `load-test.sh` checks registered commands.

### Idea to spec to Issues

1. `brainstorm` walks through real use, ranks pitches, can try one through `prototype`, and saves picks as Feature groups; the user runs `interview-with-docs` per group, which loads `interview` and `domain-modeling`.
2. `to-spec` writes the numbered spec, or a draft while the log waits on another group; `review-spec` optionally audits it.
3. `to-tickets` publishes Issues and marks the spec `building`; `rundown` keeps the checklist.

### Build and ship

1. Both builders use `tdd` for code and `inking` for sketchnote pages and PDF assembly. They record Build notes and any page or PDF paths on each resolved Issue.
2. `ship` reads Build notes and changed paths, updates the Architecture doc (or drafts the first one via `ARCHITECTURE-SCAN.md`), flips the spec to `shipped`, deletes Scratch, in one commit.

### Review finished builds

1. `retro` resolves one or several references (session ID, chat, transcript) to records and starts one reviewer per record.
2. It ranks findings and hands each pick to its owner; an out-of-reach pick becomes a `needs-triage` Issue.
3. `ship` commits uncommitted retro follow-ups on a local tracker.
4. After the last build, `retro` writes `retro-done.md`; `rundown` ticks Retro from it until a ticket changes again.

## Rules across modules

- Engineering and productivity skills ship in the manifest and both catalogs; `misc/` stays in its own catalog.
- A skill chains only to a model-invoked skill; user-invoked skills are reachable only by the human.
- Only `setup-skills` writes the agent-skills block and agent docs in a user's repo, and a second run keeps existing settings.
- `guide` owns the Flow map; a change to how a user reaches a skill updates it.
