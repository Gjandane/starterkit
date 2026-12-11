# Build by Issue kind

Read the Issue's Constraints before starting. They bind every branch. Choose the work from the deliverable:

- **Content pages.** An Issue with `## Approved rules`, or an older one naming a Learning objective, a study question and an approved sample, follows [Content pages](CONTENT-PAGES.md) through its check rounds and ordered page record.
- **Study-set PDF.** An Issue assembling a PDF from content Issues' `## Pages` follows [Assembly](ASSEMBLY.md) through the render checks and PDF record.
- **Code.** For other Issues or work described without a ticket, use the ticket's Verify tests or the agreed seams. Load the `tdd` skill. Supply the Constraints with the invocation. Run each new test red before its first production edit, typecheck when the repo has a command for it, run individual tests as you build and the full suite at the end.
  - Where the docs are silent, choose the smallest change that passes the check.
  - Before threading a new value through several layers, look for one place that holds or can own it, and read it there. When none fits, thread it and record why in a choice Build note.
  - When an old test fails in the closing suite, follow [Base failure](BASE-FAILURE.md) before changing code.

Return to the caller's next step. A delegated implementer reports a blocked branch or a question for the user as stopped. A report labels only claims no run this session measured, `(inferred)` or `(guess)`; an unlabelled claim was measured.

## Verify

Run every Verify step, in order. A step passes only on evidence recorded for it in this run. Record it beneath the step's Verify line on the ticket, in the commit that closes the ticket (a comment on a real tracker): a step with nothing beneath it is unrun. Give the command or drive and the result:

- **Output:** the last lines.
- **Silent, but fails on a bad result:** the exit code, e.g. `exit 0, no output`.
- **Silent otherwise:** a readback of what it produced.
- **Visual:** the end state observed and the path to the screenshot or state this run saved.

A bare done report, cached output, a timestamp or "it compiles" is not proof. Record a result that varied between runs as it varied, and leave a criterion it contradicts unticked.

When a step fails, check the build, location and artifact first. A **Base failure** is a Verify step for existing behaviour, never new, that fails the same way on the base: test for it by [this procedure](BASE-FAILURE.md) before changing code. Rerun a fixed step in the state where it failed.

A step run against hand-written stand-ins for another ticket's or skill's output is partial: end its Verify line with `(partial: <each stand-in>)` and name them in the report.

When a step cites a feature file, read its Verify skill and that file, run the Doctor first and follow the cleanup. Only `setup-verify` edits the Feature map. Name a feature file the change makes wrong in a Build note, for the user to run `/starterkit:setup-verify` (Codex: `$starterkit:setup-verify`).

## Build notes

At most five, one line each, `none` when empty. Keep them in this order:

1. Doc mismatches, a wrong feature file included.
2. Shape changes: Modules added or removed, Interface names changed, new cross-module calls.
3. Choices the ticket left open: the pick and why.

Flag each note past five in the report. Page and PDF records stay outside the five.
