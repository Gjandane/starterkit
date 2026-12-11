Status: shipped
Reviewed: 2026-12-10

# Skill Eval method

## Problem Statement

When two authors disagree about a line of agent instructions, a successful run with that line tells them little about what happens without it. The existing driven cases exercise one version. User settings, skill edits between turns and access to the plugin's Scratch can also affect what the agent does.

## Solution

Give authors one method for deciding which version of an instruction to keep. An **Eval** compares the base and changed text on the same tasks. The change can add, reword or remove text in a skill, `AGENTS.md` or `CLAUDE.md`. Authors reach the method from the no-op rule in `writing-for-agents`. In this repo, the existing Claude Code and Codex drivers supply the versions and save the evidence.

## User Stories

1. As a skill author, I want to know when a disputed line warrants six or more runs, so that routine edits stay cheap.
2. As a plugin user, I want to approve that cost unless my request or Issue already calls for an Eval, so that the agent runs it only when authorized.
3. As an author, I want both versions to face the same realistic task and settings, so that a change in behaviour can be traced to the text.
4. As a maintainer, I want evidence that each run reached the situation the line addresses, so that an irrelevant task cannot justify a cut.
5. As a skill author, I want to check both missed and unwanted skill loads, so that improving a description for one prompt does not hide a regression on another.
6. As a reviewer, I want to inspect tool calls, results and written files, so that I can score what the agent did.
7. As a maintainer, I want a reproducible base version and a stable copy on resume, so that I can keep editing during a driven session.
8. As a plugin user, I want a procedure I can run with my own headless CLI, so that I can compare instructions outside this repo.
9. As a Codex user, I want a proposed cut repeated in Codex, so that evidence from Claude alone cannot remove text I rely on.
10. As a maintainer, I want the winning rule recorded before the runs and the verdict preserved after Ship, so that I can explain why a passage stayed or went.
11. As a skill author, I want a broken relative link caught by the repo check, so that an agent can follow the pointer when it needs the instructions.

## Implementation Decisions

### Teaching and authoring

- Keep the definition of **Eval** in the git-root glossary. A check of one version is a driven case. The only entry point in the skills is the no-op line in `writing-for-agents`, which points to one harness-neutral sibling, `EVAL.md`.
- Run an Eval when a line's effect is disputed or before cutting text loaded on every build or review. A description-only edit gets a driven case unless either trigger applies. For other changes outside those triggers, use a driven case or a read. Retain instructions guarding against rare, costly failures. Three runs per version cannot establish that those instructions are expendable.
- Ask before starting an Eval unless the user or the Issue already requested one. Write the plan and winning rule in the effort's Scratch before the first run. Name the situation each line addresses, one task per situation, and the transcript or file evidence that earns each score.
- Give both versions the same tasks, model tier and settings. Use the `standard` tier. Run each task in a fresh headless session with its own folder and save its transcript. Plugin users can use `claude -p` or `codex exec`. Put the version of a project's instruction file under comparison in the fixture. Use ordinary work prompts and paths that omit words such as “eval” and “test”.
- For a description Eval, use two prompts that name no skill. One should trigger the skill and one should leave it unloaded. Grade the actual loads. For a body passage, exercise the situation after the skill loads.
- Collect three valid runs per version for each task. Count a run when its transcript shows it did the task and reached the planned situation. On a description prompt, a missed or unwanted load counts as a scored failure. Replace a run only if it failed to exercise the task. If its replacement also misses the situation, revise the task and plan before drawing a verdict.
- Grade the saved transcripts and files against the plan. A run's claim that it succeeded supplies no evidence. Use a judge only when those checks cannot settle the score. By default, Codex judges Claude output and Claude judges Codex output. The user can keep the current provider or switch in either direction. Record the choice with the result. Give the chosen judge outputs labelled only A and B. Have it score both in one pass, then repeat with the order reversed. An order-dependent verdict counts as a tie.
- Compare scores within each task. Keep the longer text if its worst score beats the shorter text's best on at least one task and at least matches the shorter text's best on every other task. A consistent gain on the should-load prompt and a tie on the should-stay-unloaded prompt therefore qualifies. Otherwise keep the shorter text. At equal length keep the base.
- Start in Claude Code here. Repeat a proposed cut in Codex and apply it only if both harnesses agree. Plugin users with a second harness follow the same repeat rule. Schedule Codex turns one at a time.
- Record the result beside the plan in the same Scratch file. Put the verdict and run counts in the commit message. Ship removes the Scratch file.
- Add two rules to Pruning. Move a mechanically enforceable rule into a check and remove the prose it replaces. Work a new branch into the section by rewriting it. In `EVAL.md`, use transcript evidence to identify a file no run opened, then sharpen its pointer or cut it.

### Plugin tooling

- Use `drive-skill.sh` and `drive-codex.sh`. The plugin's `AGENTS.md` gets one line naming this repo's scripts. The top-level README drops `writing-for-agents` from the list of skills identical to upstream and retains the existing pstack credit.
- Both drivers accept `<workdir> <prompt> [--ref <git-ref>]` on the first turn. Copy the plugin manifests and skills from that ref, or from the current working tree including edits when the flag is omitted. If the ref cannot be resolved, exit nonzero before launching the CLI. Resume with the existing positional session or chat ID and reuse the first-turn copy. Keep the source checkout and its `.scratch/` out of the plugin paths supplied to either CLI. A later workdir can pick up newer text.
- Apply this rule to every driven case as well as Evals. Claude receives `--setting-sources project,local` so the user's settings, personal `CLAUDE.md` and installed plugins stay out of the run. The fixture's own instructions still apply. This work closes [retro follow-up Issue 02](../../.scratch/retro-follow-ups/issues/02-drive-skill-scratch-exposure.md).
- Extend `read-drive-log.py` to print text, tool calls and results from saved Codex logs through its existing CLI. Keep Claude log support. Extend `check.sh` to resolve relative Markdown links in skills against the containing document, skipping fenced blocks and inline code.

### Review and delivery

The last build Issue runs the Eval on the 59-word “Why two axes” section of `code-review` and applies its verdict. Step 5 already instructs the reviewer to report Standards and Spec separately. A cut also removes the reference to the deleted heading in step 5. S4 owns other edits to this skill. The second spec to merge reconciles the passage. S4 handoff (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/13-spec-handoff-list.md`)

### Growth budget

| Budgeted file | Current words | Planned change |
|---|---:|---|
| `skills/engineering/code-review/SKILL.md` | 1,420 | Add 0. Keep the passage or cut its 59 words and its step 5 pointer. |

The last build Issue reports the actual after-count. The Eval procedure loads only when an author follows its pointer. Growth budget (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/05-growth-budget.md`)

## Testing Decisions

### 1. Real Eval of “Why two axes”

Use the existing driven-case setup from [spec 0008](0008-small-sharpens.md). Give both versions the same review task with independently checkable Standards and Spec findings. Before the first run, record the expected findings and how to score separate reporting, including whether one axis masks or reranks the other. Keep the plan outside the fixtures.

Read the saved tool events to confirm each run reached the two-axis review, then score its actual review output. Whether headless Codex starts both reviewers is unverified. If it misses the situation, apply the replacement and replan rule. Use the three-per-version decision rule, repeat a proposed cut in Codex, and apply the supported verdict in the last Issue.

### 2. Relative links in skill documents

Exercise `check.sh` on a fixture with a working relative link, a broken link in prose, and broken-looking examples inside inline code and a fenced block. With the broken prose link present, require failure identifying its source and target. Repair only that link and require success with both examples still present. The interview probe found that strict plugin validation accepted a broken body link.

### 3. Offline driver and log-reader checks

Extend `scripts/test-drive-codex.sh` and its fake Codex CLI. Cover `scripts/drive-skill.sh` the same way with a fake Claude CLI. Invoke each real driver through its command line. Have the fakes record the arguments and inspect the plugin directory actually supplied to them. Use a disposable source checkout with a known commit, distinct working-tree skill text, a sibling reference file and a `.scratch/` marker.

| Action | Required observation |
|---|---|
| Start each driver without a ref | The CLI loads a separate copy containing the manifests, current skill text and sibling file. The copy contains no `.scratch/`. Replace the existing Codex assertion that this checkout is the marketplace with an assertion that the registered marketplace is that clean copy. |
| Edit the source skill after turn one and resume in the same workdir | Each CLI still sees its first-turn copy and original skill text. A fresh workdir sees the edit. |
| Start each driver in a fresh workdir with `--ref <git-ref>` | The loaded copy contains the committed skill text despite the distinct working-tree text. Scratch is absent. |
| Start each driver with an unknown ref | The driver exits nonzero. The fake CLI records zero calls. |
| Inspect fake Claude calls on start and resume | `--setting-sources` has value `project,local`. `--plugin-dir` points at the clean copy. If supplied, every `--add-dir` points at the copy or a directory inside it. |
| Read the saved fake Codex JSONL with `read-drive-log.py` | The reader prints the known agent text, the tool call with its command, and its distinct result payload under `TEXT`, `CALL` and `RES`. Give the fake's completed call recognizable output so this assertion checks the result itself. |

## Out of Scope

Use the two existing drivers for individual turns. A batch runner, a separate pruning playbook, and new entry points in `retro` or `to-tickets` are outside this effort. Retro already reaches the method through `writing-for-agents`.

**Left for S7.** Guide text about the method and a possible Rundown step. Guide and Rundown policy (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/03-guide-rundown-policy.md`)

## Further Notes

The interview settled reversible authoring and tooling choices. They require no ADR. Interview log and probe findings (`git show 59045e8:improvement-starterkit/.scratch/pstack-s2-eval-method/interview-log.md`)
