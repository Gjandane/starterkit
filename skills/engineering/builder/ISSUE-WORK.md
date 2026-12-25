# Build by Issue kind

Read the Issue's Constraints before starting. They bind every branch. Check for unresolved Verify repairs and follow Repairs below before editing affected requirements. Choose the work from the deliverable:

- **Content pages.** An Issue with `## Approved rules`, or an older one naming a Learning objective, a study question and an approved sample, follows [Content pages](CONTENT-PAGES.md) through its check rounds and ordered page record.
- **Study-set PDF.** An Issue assembling a PDF from content Issues' `## Pages` follows [Assembly](ASSEMBLY.md) through the render checks and PDF record.
- **Code.** For other Issues or work described without a ticket, use the ticket's Verify tests or the agreed seams. Load the `tdd` skill. Supply the Constraints with the invocation. Run each new test red before its first production edit, typecheck when the repo has a command for it, run individual tests as you build and the full suite at the end, its output and exit code saved as [Verify](#verify) says.
  - Where the docs are silent, choose the smallest change that passes the check.
  - Before threading a new value through several layers, look for one place that holds or can own it, and read it there. When none fits, thread it and record why in a choice Build note.
  - When an old test fails in the closing suite, even once, follow [Base failure](BASE-FAILURE.md) before changing code.

Return to the caller's next step. A delegated implementer reports a blocked branch or a question for the user as stopped. A report labels only claims no run this session measured, `(inferred)` or `(guess)`; an unlabelled claim was measured.

## Verify

When Verify needs permission to send project data, name the recipient and the data in the first request. For example, ask whether both reviews may send logs and code to Anthropic, with the report included only for the assisted review. Wait for authorization covering those inputs before sending them.

For any Issue Verify failure, including a regression in an extra case outside the listed steps, follow [Repairs](REPAIRS.md) before replaying or fixing it. An unresolved regression keeps the Issue open and blocks merge even when every listed step passes.

Run every Verify step in order on the final revision. A step passes only on evidence recorded for it in this run, taken after the last edit to what it tests: a later edit reruns the step. Record it beneath the step's Verify line on the ticket, in the commit that closes the ticket (a comment on a real tracker): a step with no evidence beneath it is unrun. Before running a step, list its clauses there, one line each: every result the step, the acceptance criteria it covers and the spec require of that case, each copied word for word as a whole sentence or list item. Split one only across lines that together keep all of it. An acceptance criterion that no step covers gets its line under the closest step. For example, a README sentence that no drive reaches still needs its own line. Then complete each line:

`- "<clause>": "<words copied from the source>" (<the command, saved log path or file:line they came from>) [shown]`

For a step ending in `Cases: [local] [external] [cleanup]`, prefix each record with its case ID, for example `- [local] "Reopen A": "A reopened" (trace.md) [shown]`. Record every listed case separately, repeating its ID for each clause. A summary cannot cover an omitted row.

Judge each clause from its copied words alone. Append `[shown]` only when those words prove it. Otherwise write `- "<clause>": not shown, <what is missing>` and keep the Issue open. When another open ticket owns a part, first add that part to its acceptance criteria, then write `- "<part>": owned by <NN>, "<that criterion>" (<that ticket's file>) [shown]`. For example, "broad cancelled" leaves the narrow result missing for "both review modes show cancelled".

Choose the evidence by result type.

- **Result that depends on the exact command arguments:** capture the exact input and output together. For a one-line result, save `$ <command with arguments>` and its output on consecutive lines in a `.log` file beside the ticket or under its evidence folder. Use `(capture: <relative log path>)` as the source. A passing test for a different input proves nothing.
- **Calculated total:** for a sum of whole-number products, copy the inputs from the case and show the equation in a `(calculation)` record. For other arithmetic, capture a separate calculation.
- **Other output or a drive:** the lines that show the clause, else the last lines. For each reported measurement, check the saved claim against the matching input and raw output before calling it observed.
- **A case traced through text:** each instruction the case reaches, in order, to the one where it stops.
- **An absence** (no label, no write): the search that finds nothing, with its exit code, or the whole text.
- **Silent, but fails on a bad result:** the exit code, e.g. `exit 0, no output`.
- **Silent otherwise:** a readback of what it produced.
- **Visual:** the end state observed and the path to the screenshot or state this run saved.

For example, these records check the exact greeting and recompute the total:

```md
  - "uppercase with both words": `node greet.js Ada 7 --upper` -> "HELLO, ADA 7!" (capture: ../evidence/greeting.log) [shown]
  - "invoice total in cents": "2 x 1250 + 500 = 3000" (calculation) [shown]
```

On a reopened ticket, replace the old Verify records. When output repeats, cite this run's log path or tested commit alongside the command.

Before the ticket closes, run `scripts/check_verify.py` from this file's folder on it, by absolute path and with the first of `python3` or `python` that runs. On a local tracker, set the Status to resolved first and commit after: the check for unticked boxes reads that Status. On a real tracker, run it on the file that holds your Verify comment. For a local ticket on an implementer branch add `--base <integration branch>` to catch inherited records. Fix each reported fault and run it again. Read the complete output and confirm each verdict before closure.

A bare done report, cached output, a timestamp or "it compiles" is not proof. Save a full check's whole output to a file and record the command's own exit code: a filter such as `tail` can drop the failing test's name and return its own exit code.

A test that failed once has failed, whatever a rerun shows and whoever saw it, a reviewer included. Record a result that varied between runs as it varied, leave a criterion it contradicts unticked, and follow [Base failure](BASE-FAILURE.md), which says how to treat an intermittent test, old or new.

When a step fails, check the build, location and artifact first. Keep the failing input as its own case: when a step goes green because its input changed and the product did not, the original input must pass too, or the product's docs must state it as a limit. A **Base failure** is a Verify step for existing behaviour, never new, that fails the same way on the base: test for it by [this procedure](BASE-FAILURE.md) before changing code.

Run a command the product prints exactly as printed. A step is partial when it changes that command, or runs against hand-written stand-ins for another ticket's or skill's output, or for data the spec wants recorded or live. End its Verify line with `(partial: <each change or stand-in>)` and name them in the report.

When a step cites a feature file, read its Verify skill and that file, run the Doctor first and follow the cleanup. Only `setup-verify` edits the Feature map. Name a feature file the change makes wrong in a Build note, for the user to run `/starterkit:setup-verify` (Codex: `$starterkit:setup-verify`).

## Build notes

At most five, one line each, `none` when empty. Keep them in this order:

1. Doc mismatches, a wrong feature file included.
2. Shape changes: Modules added or removed, Interface names changed, new cross-module calls.
3. Choices the ticket left open: the pick and why.

Flag each note past five in the report. Page and PDF records stay outside the five.

## Follow-ups

Decide once per run, at the end, whether one unfixed finding needs a ticket of its own. `builder`, the `builder-spec` orchestrator or the wave's launching session decides. An implementer or wave session only reports its candidates, each with its evidence. Findings from the build of a ticket with a `Follow-up of:` line are only listed, so follow-ups never chain.

A finding is **essential** only when all three hold:

1. **Evidence.** A failing run, or a quoted line plus the input that goes wrong.
2. **Harm.** A named open ticket would fail or build on the bug, or a user gets a wrong result, lost data or a security hole. A ticket would fail when it cannot meet a criterion or a Verify step even with a known workaround. An old test that already fails counts only when a user gets a wrong result or a named ticket cannot close. A Base failure still closes its own ticket.
3. **Not this ticket's job.** `builder` Finish step 1 leaves it unfixed.

A finding looks essential when it has its evidence and could do such harm, to a user or to a later ticket that uses the same code. Only then read the effort's other open tickets and the open ones in `.scratch/build-follow-ups/issues/`, to see which would fail without the fix and whether one already covers it. This is the one exception to `builder`'s reading rule. [FOLLOW-UP.md](FOLLOW-UP.md) holds the rest: a covered finding, a proposal, and a tidy-up ticket the user asks for. Every other finding stays one report line, including wording, smells and unproven suspicions.
