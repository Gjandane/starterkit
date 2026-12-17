# Deliver an audit readers can act on

Use for reports, dashboards and briefings that present audit findings to people making decisions. Ordinary code audits and internal research stay in their existing flow. Follow the section for the current task. Keep the decisions and evidence in the project's own report. Link them from the work plan so another session can resume without the chat.

## Decision

Before choosing a layout or a list of topics, settle these questions from existing material. Ask for missing business choices. Record assumptions separately from approved decisions.

| In the decision record | What makes it usable |
| --- | --- |
| Audience and action | Who decides what, who investigates, which records they need and what would change the decision |
| Reader tasks | What a first-time reader must explain and find unaided, with expected answers and unacceptable inferences kept from testers |
| Evidence | For each question, the time bounds, population, eligibility, exclusions, unknowns, comparison group and what the available data can establish |
| Terms | For each metric, the public name, counted unit, unique key, numerator, denominator, repeat and overlap rules, source and reproducible calculation |
| Priorities | Rank findings by consequence, reach, confidence and feasible action. Explain the tradeoff when a common pattern ranks below a rarer actionable finding. |

Challenge the proposed list with missing sequences, alternative explanations and counterexamples. Reconcile every eligible unit, retain every qualifying occurrence and link the complete privacy-safe lists. Separate unavailable evidence, untested populations and verified zeroes. A zero requires a detector covering that population. Keep candidates with weaker evidence available below the decision summary.

## Plan

Make comprehension a measurable outcome even when the plan only settles decisions. Keep dependencies explicit in the map or tickets.

1. Prepare the [decision record](#decision), evidence and a short plain-language draft. State what happened, how often, significance, limitations and next action. Put material qualifications beside the claim they limit.
2. [Try the draft](#trial) before building stakeholder files. Analysis, evidence collection and exploratory prototypes can continue independently.
3. [Build](#build) from the tested draft. Make the [independent review](#review) of the actual files a separate dependency of [release](#release). Keep human decisions visible as human tasks. Record approval of layout, findings, usability and release separately.

When the user asks to accelerate a build, preserve skipped checks as pending in the [handoff](#handoff). Identify the candidate as a draft until the release checks pass.

## Trial

Give independent readers only the draft or prototype and neutral tasks. Use fresh sessions without the implementation conversation for simulated reviews. Keep their answers separate from human feedback. Use the [three roles](#review). Test decisions on the draft, then navigation on the first interactive version. Record the actual answer, steps, hints needed and result for each task. Pass only when every required answer is accurate and every assigned task succeeds without hints. Fix misunderstandings and retry with fresh readers.

## Build

Lead with the decision and evidence that could change it. Put investigation lists one step away and full methods and repeated observations beneath them. Use one set of public terms for headings, selectors, tables, tooltips, playback, slides and exports. Explain a new term where it first appears. Preserve the source key through every wording change.

Wire these behavioral checks into the project's normal verification command. Run them against the packaged files. Reproduce each original error or an equivalent failing fixture, then demonstrate the corrected result.

- **Count independently.** Recompute with the recorded distinct keys from source rows. Two customers in one campaign give two customers, one campaign and two customer-campaign matches. Reject a label of "two campaigns" even when the displayed number matches a stored total.
- **Challenge applicability.** Test excluded dates, unknown eligibility, shared evidence, duplicates, intervening events, overlapping rules, a gap in observations, an unrelated event far outside the relevant interval and a population the detector cannot assess. Preserve evidence for excluded cases. Verify each effect on both the total and the qualifying list.
- **Follow the action.** Open each recommendation from a clean start. Compare the exact returned identifiers, units and repeats across all pages with the recommended subset. Include a larger parent group and an equally sized wrong subset. Test changing and clearing filters, empty results, returning to the same record and supported screen sizes.
- **Check the words.** Inspect all rendered surfaces, including conditional and empty states. Seed an internal term in a hidden detail to prove the scan reaches it. Compare each claim and qualification across outputs. Check privacy in embedded content as well as visible text. Keep technical checks separate from reader answers.

## Review

The technical reviewer checks the [build tests](#build), counterexamples and traceability. Separately run the [blind exercise](#trial) on each deliverable meant to stand alone and on the combined walkthrough. Give each reader only the artifacts and their tasks. Withhold sources, expected answers and navigation hints.

| Role | Ask |
| --- | --- |
| Executive | What happened, how often, why does it matter, what remains unknown and what decision follows? |
| Operations | Find the priority cases, identify the owner and records needed, filter and return to a case. Explain why this subset comes first. |
| Skeptical auditor | Explain the units, overlapping counts, excluded cases and missing evidence. Trace a repeated observation and challenge an unsupported causal claim. |

Compare the answers with the decision record after the exercise. Report each wrong inference, failed task or hint. Reopen the affected review after changes. Simulation finds issues early. Obtain independent human feedback before claiming real audience comprehension.

## Handoff

Maintain one dated decision record with a named owner, current artifacts, verification evidence, unresolved reviews, superseded decisions and the next task. Keep it and the supporting checks outside folders deleted on shipping. Check that a fresh reader can reconstruct the goal, priority, limitations and outstanding work from that record alone. Link any temporary handoff to it. Preserve separate statuses for build, technical checks, simulated review, human comprehension, privacy and release approval.

Use [check_audit.py](check_audit.py) from this folder to bind reviews to exact files. Run `python check_audit.py fingerprint FILE ...` on the draft or final files. Save its JSON in the project beside the decision record, once per stage. The file paths are relative to the working directory where the command runs. Run all commands from that directory. For each completed check, add a named entry to `reviews` with `bundle` copied from that run and `evidence` pointing to a local record of the successful check. Keep evidence separate from the files being tested. Never transfer reviews to a changed bundle.

```json
{"executive": {"bundle": "<digest reviewed>", "evidence": "reports/executive-feedback.md"}}
```

Run `python check_audit.py draft RECORD.json` before building. Required review names are `executive`, `operations` and `auditor`. Run `python check_audit.py status RECORD.json` at handoff to identify stale files or missing receipts. Report pending checks as pending. A receipt verifies version and evidence presence only. Read the answers and confirm who reviewed them.

## Release

Repeat the three independent reviews on the final bundle. Require separate receipts for `technical`, `human`, `privacy` and `approval`. Verify human feedback, independent privacy review and the designated owner's explicit approval of these exact files. Run `python check_audit.py release RECORD.json` using the [handoff procedure](#handoff). If any review is missing, stale or unsuccessful, keep release open and name the next check. A local release decision grants no permission to distribute.
