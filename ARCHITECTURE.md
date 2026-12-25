# Starterkit architecture

Starterkit is a library of agent skills that takes work from an idea through implementation and delivery.

Kind of repo: library (a Claude Code plugin with Codex metadata). ADRs: `.agents/adr/` and `../docs/adr/` at the git root (new ones go there). Specs: [docs/specs/README.md](docs/specs/README.md). Terms: [GLOSSARY.md](GLOSSARY.md).

Last updated: essential-follow-ups (no spec)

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
- Interface: `setup-skills` previews config changes and writes the local tracker doc (cross-effort `Blocked by:`, a `Base:` line naming the folder `.scratch/` paths resolve against); `bootstrap-context` shows drafts and resumes against current source; `guide` answers in chat, smallest complete answer first, with at most one paste-ready command, from the Flow map (Feature groups, dependent groups, close calls, launching a wave in Claude Code or Codex), from `TROUBLESHOOT.md` (symptom-to-fix table, read only for a kit run that went wrong) or, for a "why" no ADR answers, from `git log`; `setup-verify [<app>]` writes `.claude/skills/verify-<app>/` (**Doctor**, **Feature map**; `VERIFY-SKILL.md`, `FEATURE-EXAMPLE.md`) and a Codex stub, runs upkeep (`UPKEEP.md`) when one exists, commits nothing; `setup-skills` prints its command for a runnable App with no Verify skill; `guide` describes it.
- Uses: domain-modeling
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md), [0002 setup-verify writes a project skill](../docs/adr/0002-setup-verify-writes-a-project-skill.md)
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0003 Sketchnotes variety](docs/specs/0003-sketchnotes-variety.md), amends 0001 and 0002, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin, [0016 Recurring corrections](docs/specs/0016-recurring-corrections.md), amends 0009

### Ideas and interviews

- Does: walks through real use to pitch overlooked needs, keeps a discovery map of **Feature groups** and trials, settles open design decisions.
- Lives in: `skills/productivity/brainstorm/`, `skills/productivity/interview/`, `skills/productivity/interview-me/`, `skills/engineering/interview-with-docs/`
- Interface: `brainstorm` keeps `ideas.md` (walkthrough, ranked pitches, Feature groups, trials; `FEATURE-GROUPS.md`, `PRE-SPEC-PASS.md`); `interview` owns the loop, log (`done` or `waiting`) and `ORIENT.md` reading path, probes a fact a short script settles instead of asking, checks each draft and the closing summary against earlier answers, and closes a log only through `confirm.py` after a separate confirmation round; `interview-with-docs` records terms and ADRs; `interview-me` runs without a log.
- Uses: brainstorm uses prototype; interview-me and interview-with-docs use interview; interview-with-docs uses domain-modeling
- ADRs: none
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0003 Sketchnotes variety](docs/specs/0003-sketchnotes-variety.md), amends 0001 and 0002, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin, [0017 Verification scope and diagnostic reuse](docs/specs/0017-verification-scope.md), amends 0016, [0018 Offline evidence report](docs/specs/0018-offline-evidence-report.md)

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
- Interface: `triage` applies roles; `wayfinder` works a map, gives a ticket a `Seed:` line naming the seed-doc sections its resolution reads, keeps a research branch local with a `git show` pointer when the repo has no remote, commits each resolution by path after `check_links.py` checks its staged Markdown links against the index, links waiting questions to Decision tickets, reports a complete map; `to-tickets` publishes Issues with a `**Spec:**` link to their spec, upstream edges to other efforts, a shared file split first (one owner when it cannot split) and a migration script proven on a hand-migrated first batch and a `Cases: [id] ...` list ending a Verify step that covers named cases; `rundown` rebuilds the checklist (`REBUILD.md`) from Issue status, the Interview log, the spec's `Status:` and `Reviewed:` lines and `retro-done.md` (a guarded refresh equals a full rebuild), recognizes a decision-only effort, lists an optional `setup-verify` step while an open build Issue needs the desktop app (ticked once a **Verify skill** exists, printed beside the next action, never as it), shows Ship, the whole build and launch blocks `n/a` outside Git, prints the whole-build `builder-spec` command as next action with wave and single-Issue commands kept, keeps upstream blockers outside the waves, in each harness's syntax; on a checked-out branch, `rundown` prints one launch prompt per wave with at least two unfinished tickets. Claude Code opens parallel sessions and Codex starts subagents, each in its own ticket worktree; before launching, the launcher resumes a held ticket in its retained worktree and branch with its pending fix, failed fix count and remaining allowance (a relaunch grants no attempts; an ambiguous match is held). The launcher merges in ticket order only with recorded evidence for every Verify step and no stop, keeps the worktree of one it holds, lists a post-merge failure that matches a reported **Base failure** unfixed, and reviews the merged run by the **Bar** rule both builders use; a `to-tickets` Verify step may cite a feature file, and an environment Issue's Verify may be "the Doctor passes". Rundown lists remaining builds through `continuations.py`, and names each open ticket in `.scratch/build-follow-ups/issues/` in one line after Ship. The launcher settles follow-ups once, after the last merge.
- Uses: triage uses interview, domain-modeling; wayfinder uses research, prototype, interview, rundown, and domain-modeling when a question turns on a term or a hard-to-reverse decision; to-tickets uses rundown; the launch block gives its sessions [Build by Issue kind](skills/engineering/builder/ISSUE-WORK.md) and uses code-review
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md), [0001 Ticket changes refresh the Rundown](../docs/adr/0001-ticket-changes-refresh-the-rundown.md)
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin, [0016 Recurring corrections](docs/specs/0016-recurring-corrections.md), amends 0009, [0017 Verification scope and diagnostic reuse](docs/specs/0017-verification-scope.md), amends 0016

### Building

- Does: builds one Issue or all ready Issues of a spec in dependency order; proves each Verify step with evidence from the run; records doc mismatches, shape changes and open choices as **Build notes**.
- Lives in: `skills/engineering/builder/`, `skills/engineering/builder-spec/`, `skills/engineering/tdd/`
- Interface: `builder` takes an Issue or description, reads only the spec sections and Modules it touches, stops with the user's command on a refused permission, records its session on the Issue, closes it only when `check_verify.py` passes, ends with a retro line when one is due; `builder-spec` selects Issues by their `**Spec:**` link (headers first, open Issues in full), runs implementer sub-agents on one branch, each with a read list of exact paths and editing files only with file tools, merges one at a time on recorded evidence, holds an Issue on an open upstream blocker, reports stopped and Prerequisite Issues riskiest first with the rerun command (a rerun re-merges a kept verified branch), records every build, merge and review session on its Issue; `tdd`; `ISSUE-WORK.md` holds the Verify and Build notes rules for `builder`, implementers and wave sessions (each step's clauses completed with copied evidence and its source, the form checked by `scripts/check_verify.py`, which `builder-spec` runs before every merge with `--base` to reject records copied from the integration branch; a `(capture: <log>)` source binds a command to its output, a `(calculation)` record recomputes an integer sum of products, a `Cases:` list needs one record per ID; after a repair the failing case replays first; a cited feature file's Doctor and cleanup run, the Feature map is never edited, a Build note names a wrong feature file); `BASE-FAILURE.md` reruns a failing old step on the base, and a proven **Base failure** stays unfixed and reported; `FOLLOW-UP.md` holds where a **Follow-up ticket** goes and what it says: `builder` before its commit, `builder-spec` and a wave's launcher once at the end of the run, add evidence to an open ticket that covers a finding or propose at most one new ticket, written only after the user's yes; `REPAIRS.md`, read on an Issue Verify failure or unresolved repair, keeps a `## Repair history`, pauses after two failed fixes of one requirement and symptom for root-cause review, escalates for the user's words before another fix, carries the count and allowance through handoffs, restarts and wave relaunches, and on a post-merge review escalation reopens the original Issue and holds its dependents; every `builder` diff, however small, gets this plugin's own `code-review`; a review in both builders fixes only what leaves the **Bar** unmet, adds a bug a user would hit or makes a comment untrue. After replaying the failure, builders cover affected scenarios and reuse deterministic diagnostics only when the operation and options, inputs, dependencies, fixture state, environment and checker version all match. Verify runs fresh in order. Transfer permission requests name the recipient and the data. Regressions in extra cases keep the **Issue** open and enter **Repair history**.
- Uses: both builders select Issue work through [Build by Issue kind](skills/engineering/builder/ISSUE-WORK.md) and use tdd, inking, code-review and rundown. Tdd uses codebase-design.
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md)
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin, [0016 Recurring corrections](docs/specs/0016-recurring-corrections.md), amends 0009, [0017 Verification scope and diagnostic reuse](docs/specs/0017-verification-scope.md), amends 0016, [0018 Offline evidence report](docs/specs/0018-offline-evidence-report.md)

### Investigation

- Does: reproduces bugs, measures slowdowns against a noise floor, tests design choices, probes how a library, API or tool behaves, answers research questions.
- Lives in: `skills/engineering/diagnosing-bugs/`, `skills/engineering/prototype/`, `skills/engineering/research/`
- Interface: `diagnosing-bugs` loop from a failing command, `PERF.md` for a slowdown or speed goal; `prototype` two wording or visual alternatives compared in chat, else a throwaway artifact, kept at its saved link for a brainstorm trial, or a probe (`PROBE.md`) recorded as script path and output, with no branch; `research` cited Markdown note.
- Uses: none
- ADRs: [0001 Explicit setup pointer only for hard dependencies](.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md)
- Specs: [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Review and delivery

- Does: reviews changes and proves each wrong result, drafts PR bodies, closes an effort against the docs, reviews finished builds and fixes a repeat mistake at its cause.
- Lives in: `skills/engineering/code-review/`, `skills/engineering/pr/`, `skills/engineering/ship/`, `skills/engineering/retro/`
- Interface: `code-review` Standards and Spec axes (Standards reads the smell baseline in `SMELLS.md`; a wrong result carries its command, actual and required output; an unprovable suspicion goes to the Unproven list, which callers list unfixed; each reviewer closes with a per-path Coverage list); `pr` (Blast Radius: rating plus a bounding fact or the unchecked assumption); `ship` (effort form, commit form, first Architecture doc, ADR-mismatch Issues, retro follow-ups, a `setup-verify` command in the plan per App whose Build note names a wrong feature file, discovery map kept until its last group ships, untracked Scratch and `evidence/` removed); `retro` (this session, one earlier build, several builds, each record read through `read-record.py`, line-numbered to stdout so parallel reviewers write no file, with a warning when the session continues in a later record; fix form: remove the faulty path, else the earliest reliable check, fired by a hook, CI or the program before a skill step, else new wording for a repeated or costly mistake; a breached written rule gives way to its check and a `CODING_STANDARDS.md` row; a missed skill trigger gets a description fix and a replay; hands each pick to its owner; `sessions.py` records each build's session on its ticket, says when a retro is due and writes `retro-done.md` once a review covers them all, current only while newer than its tickets). Ship checks staged handoff links with `check_links.py --without` before deleting Scratch.
- Uses: ship uses domain-modeling; retro uses writing-for-agents
- ADRs: [0003 Two scripted triggers recommend a retro](../docs/adr/0003-two-triggers-recommend-a-retro.md)
- Specs: [0002 Ticket changes refresh the Rundown](../docs/specs/0002-rundown-auto-tick.md), amends 0001 The starterkit skills plugin, [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Sketchnotes

- Does: plans illustrated study notes in a House style, draws, renders and checks printable pages.
- Lives in: `skills/productivity/sketchnotes/`, `skills/productivity/inking/`
- Interface: `sketchnotes` (`HOUSE-STYLE.md`, `REFERENCE-LOOK.md`); `inking` (`scripts/`, `fonts/`, `RULES.md`)
- Uses: sketchnotes uses inking, interview
- ADRs: none
- Specs: [0001 Sketchnotes](docs/specs/0001-sketchnotes.md), [0002 Sketchnotes house style](docs/specs/0002-sketchnotes-house-style.md), amends 0001, [0003 Sketchnotes variety](docs/specs/0003-sketchnotes-variety.md), amends 0001 and 0002, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin

### Communication

- Does: carries context to another session, writes a visitor-first root README, drafts a LinkedIn post about a repo or personal milestone, finds or captures visuals for both, collects outside decisions, re-pitches a reply, restates the user's goals.
- Lives in: `skills/productivity/handoff/`, `skills/productivity/awesome-readme/`, `skills/productivity/larper/`, `skills/productivity/showcase-media/`, `skills/productivity/to-questionnaire/`, `skills/productivity/wait-what/`, `skills/productivity/in-your-own-words/`
- Interface: `handoff` temp Markdown with branch, HEAD, uncommitted files, verified versus claimed results and a pickup line, never commits; `awesome-readme` root `README.md` with optional GitHub-style preview (`PREVIEW.md`, `scripts/preview.py`); `larper` draft in chat with optional attachment; `showcase-media` file path and alt text; `to-questionnaire` question file; `wait-what` re-pitch; `in-your-own-words` restated goals and problem.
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

- Does: registers skills, checks structure, drives real skill runs in both harnesses against a pinned plugin copy and seeds fixture projects.
- Lives in: `.claude-plugin/`, `scripts/`
- Interface: `plugin.json`, `marketplace.json`; `check.sh` (pass stamp, `CHECK_FRESH=1`; rejects origin repo and author names, broken relative links in skills (code skipped), a prefixed command naming no shipped skill, and a slash name in `guide`), `load-test.sh`, `list-skills.sh`, `drive-skill.sh` and `drive-codex.sh` (`--ref <git-ref>`; each session keeps its first-turn copy from `plugin-copy.sh`; `fixture-git.sh` sets up the fixture's Git and keeps `.drive/` logs out of it; `NO_GIT=1`: fixture outside Git; `drive-skill.sh` leaves out user settings and checks for Read alone with no MCP servers under `READ_ONLY_REVIEW=1`; both, through `drive-skill-hook.py` as a PreToolUse hook, refuse calls naming the source checkout, not a sandbox), `test-drive-skill.sh`, `test-drive-codex.sh`, `test-check-links.sh`, `seed-fixture.sh` (`single|multi|shipped|index-only|effort|base-failure|daily-report`), `drive-cases.sh` (several live cases, each on its own fixture, side by side in Claude Code or one at a time with `HARNESS=codex`; fails a case that did not run on the skill text on disk), `test-drive-cases.sh`, `drive-codex.sh` runs in Codex's MXC sandbox and uses the checkout's standard Codex tier, model and effort, for both sides of a `--ref` comparison (`MODEL` and `EFFORT` override it); `drive-skill.sh` defaults to the standard Claude Code tier the same way (`tier.sh` reads the table), `read-drive-log.py` (Claude and Codex logs; `--calls` prints every tool call whole, `--last` the final report, `--files` the files a run opened), `count-words.py` (words in files with a total, or an anchored passage, for a spec's Growth budget), `test_count_words.py`, `test_read_record.py`, `test_check_verify.py`, `test_planning.py`, `test_audit_delivery.py`.
- Uses: none
- ADRs: none
- Specs: [0004 Architecture docs and cross-session retrospectives](docs/specs/0004-bootstrap-and-retro.md), [0005 Brainstorm discovery](docs/specs/0005-brainstorm-discovery.md), [0006 Rundown orchestration](docs/specs/0006-rundown-orchestration.md), amends 0004, [0007 Setup-verify: a Verify skill per app](docs/specs/0007-setup-verify.md), [0008 Small sharpens](docs/specs/0008-small-sharpens.md), [0009 Build discipline](docs/specs/0009-build-discipline.md), [0010 Skill Eval method](docs/specs/0010-skill-eval-method.md), [0011 Review and retro](docs/specs/0011-review-and-retro.md), amends 0004, [0012 Guide and rundown integration](docs/specs/0012-guide-and-rundown-integration.md), amends 0001 The starterkit skills plugin, [0016 Recurring corrections](docs/specs/0016-recurring-corrections.md), amends 0009, [0017 Verification scope and diagnostic reuse](docs/specs/0017-verification-scope.md), amends 0016, [0018 Offline evidence report](docs/specs/0018-offline-evidence-report.md)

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

1. `retro` resolves an effort folder, a ticket or other references (session ID, chat, transcript) to records and starts one reviewer per record.
2. It ranks findings and hands each pick to its owner; an out-of-reach pick becomes a `needs-triage` Issue.
3. `ship` commits uncommitted retro follow-ups on a local tracker.
4. After the last build, `retro` writes `retro-done.md` when every recorded session was reviewed; `rundown` ticks Retro from it until a ticket changes again.

## Rules across modules

- Engineering and productivity skills ship in the manifest and both catalogs; `misc/` stays in its own catalog.
- A skill chains only to a model-invoked skill; user-invoked skills are reachable only by the human.
- Only `setup-skills` writes the agent-skills block and agent docs in a user's repo, and a second run keeps existing settings.
- `guide` owns the Flow map; a change to how a user reaches a skill updates it.
