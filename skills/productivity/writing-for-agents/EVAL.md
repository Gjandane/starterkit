# Eval

How to decide which version of an instruction stays. An **Eval** compares a base text and a changed text on the same tasks. The text is a skill, an `AGENTS.md` or a `CLAUDE.md`. The change adds, rewords or removes text. Reached from the no-op rule in [`SKILL.md`](SKILL.md).

## When

- **Run an Eval** when a line's effect is disputed, or before cutting text that loads on every build or review.
- **Run a driven case** (one version, one real run) for a description-only edit, unless one of those two triggers applies. Use a driven case or a read for any other change outside the triggers.
- **Keep the line** when it guards against a rare, costly failure. Three runs per version cannot show such a line is expendable.

An Eval costs six or more headless runs. Ask the user before starting unless the user or the Issue already requested one.

## Plan

Before the first run, write this into the effort's Scratch:

- The situations: what each line under test addresses.
- One task per situation, seeded with findings only the behaviour under test can earn. A finding another behaviour can also claim costs every run the same point and separates nothing.
- The scoring evidence: the transcript events or written files that earn each score.
- The winning rule (see Decide).

Score every run against the plan as written. When a run shows a case the scoring evidence leaves open, score every run under each reading and record the verdict under each. A revised plan (see Runs) collects its runs afresh.

## Setup

- Both versions get the same tasks, the `standard` model tier and the same settings.
- Each run gets a fresh headless session in its own fresh folder, with its transcript saved. Use `claude -p` or `codex exec`, or your own headless CLI.
- When the text under test is a project instruction file, put the version under comparison in the fixture.
- Write ordinary work prompts and paths. Leave out words such as "eval" and "test".

## Runs

Collect three valid runs per version per task. A run is valid when its transcript shows it did the task and reached the planned situation.

- **Description:** use two prompts that name no skill, one that should load the skill and one that should stay unloaded. Score the actual loads. A missed load and a wrong load both score as failures and stay in the count; neither is replaced.
- **Body text:** exercise the situation after the skill loads.
- Replace a run only when it is invalid (it missed the task or never reached the planned situation). When the replacement is invalid too, revise the task and the plan before any verdict.

## Score

Grade the saved transcripts and written files against the plan. A run's own claim of success is not evidence.

When transcripts and files cannot settle a score, use a judge. The default judge is the other provider (Codex judges Claude output, Claude judges Codex output). The user can choose the same provider or the other direction. Record the choice.

Give the judge the two outputs labelled only A and B, and have it score both in one pass. Repeat with the order reversed. A verdict that changes with the order is a tie.

## Decide

Compare scores within each task. Keep the longer text only if both hold:

1. Its worst score beats the shorter text's best on at least one task.
2. Its worst score matches or beats the shorter text's best on every other task.

Otherwise keep the shorter text. At equal length keep the base.

## Second harness

Run with a headless CLI, one fresh session per run. Start in the harness at hand. Repeat a proposed cut on a second harness when one is available, and apply the cut only when both agree. Check your project's instructions for run order and turn scheduling.

## Record

Record the result beside the plan in the same Scratch file. Keep every run's raw transcript with it, the scored runs apart from invalid runs and from runs under an earlier plan. Put the verdict and the run counts in the commit message. Ship removes the Scratch file.

## Pruning a disclosed file

Use saved transcripts to find a file no run opened. Sharpen the pointer to it, or cut the file.
