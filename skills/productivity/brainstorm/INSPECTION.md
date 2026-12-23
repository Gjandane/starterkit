# Inspection

Back every step and direction with evidence before showing it. Pick the row for the evidence available. Interrupt inspection only for access, a side effect, or a goal that changes the search, and tie each question to a concrete risk.

| Available evidence | Minimum inspection |
| --- | --- |
| Runnable app | Run synthetic ordinary and heavy cases offline. Capture or measure both. Keep live data and real records untouched. A case that cannot run safely offline follows the source-only row and goes under `Not checked:`. |
| A finished Interview log, the user asks for an audit with no need named | Replay the Settled decisions together in one concrete scenario, ordinary and heavy, and cite each decision's `D<n>` at the step it governs. A problem the decisions leave is Predicted, in the full record under Evidence: `D<n>` is the Source, and Blocked by names why nothing can be observed here, such as nothing built yet. Save the audit in `ideas.md` and leave the log untouched. |
| Source only | Trace entry, actions and visible result with `path:line` references. Label effects on people Predicted. A fact the lines show is a citation, never Observed. |
| Physical space | Calculate conflicts from the supplied dimensions and record the calculation as Observed in the Walkthrough. Keep stated alignments and fixed constraints. State missing dimensions as assumptions. Show Predicted fit directions, ask which routine or constraint can change and ask for one measurement in the same message. Name a single missing dimension the user can measure directly (never one they supplied) and say what value would change first place. Save other measurements for the chosen direction. |

Split a prediction into the result of a synthetic input and whether real users supply it. First run each safe synthetic input offline, including incomplete inputs and inconsistent related values when those cause the suspected failure. Record its result as Observed. Then label real-world occurrence Predicted if it remains unknown, with the observation that would settle it. A missing consumer, storage or preference can block that second observation; the synthetic call remains runnable. List remaining blockers under `Not checked:`.

## Evidence

End each stall step and each direction with one of these records. A trace step without a stall carries its `path:line` citations only. Copy the supporting evidence from the step into its direction, including its `Run:`. For physical space, keep calculated overlap in the step. While a clearance question is open, label fit Predicted.

- **Observed**: `Evidence: Observed. Run: <command, call, calculation or user report made in this run>. Result: <its output>`. Copy each Result from the output printed; a case the output does not show is Predicted. The reply check rejects a `Run:` that is a file read. What reading a file shows (markup, a handler, a redirect) is Source: run the page or call to Observe it, or label it Predicted. A test definition is source evidence. Its case counts as run only with captured execution output.
- **Predicted**: `Evidence: Predicted. Source: <line, decision or assumption>. Settle: <smallest decisive observation>. Blocked by: <specific missing access, input, interface or side effect preventing that observation here>`. An available offline call has no blocker and is run before this step is complete.
- **Preference**: `Evidence: Preference. "<the user’s words>"`.

Keep each step and its evidence on one line. Cite each source in backticks as `path:line` or `path:first-last`, numbering each file from 1. Close the walkthrough with `Checked:` and `Not checked:`, heavy cases included. Coverage lists terse case names and step references only; an unrun case also names its blocking dependency. Put outputs, explanations and judgments in the numbered steps or idea buckets.

## Desirability

Before ranking, write one `Outcome:` sentence in the Walkthrough naming what the person receives today. For example, "The bookkeeper gets a numbered invoice for each order." Who should check the amount belongs in a later pitch. Ask only about that outcome. Honor the answer by dropping fixes whose premise it rules out and keeping independent problems open.
