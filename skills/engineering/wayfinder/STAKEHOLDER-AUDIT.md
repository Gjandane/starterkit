# Deliver an audit readers can act on

Use for reports, dashboards and briefings that present audit findings to people making decisions. Ordinary code audits and internal research stay in their existing flow. Follow the section for the current task. Keep the decisions and evidence in the project's own report. Link them from the work plan so another session can resume without the chat.

## Decision

Before choosing a layout or a list of topics, settle these questions from existing material. Ask for missing business choices. Record assumptions separately from approved decisions.

| In the decision record | What makes it usable |
| --- | --- |
| Audience and action | Who decides what, who investigates, which records they need and what would change the decision |
| Agent checks | Which claims to verify, which records each action should open and which unsupported conclusions to flag |
| Evidence | For each question, the time bounds, population, eligibility, exclusions, unknowns, comparison group and what the available data can establish |
| Terms | For each metric, the public name, counted unit, unique key, numerator, denominator, repeat and overlap rules, source and reproducible calculation |
| Priorities | Rank findings by consequence, reach, confidence and feasible action. Explain the tradeoff when a common pattern ranks below a rarer actionable finding. |

Challenge the proposed list with missing sequences, alternative explanations and counterexamples. Reconcile every eligible unit, retain every qualifying occurrence and link the complete privacy-safe lists. Separate unavailable evidence, untested populations and verified zeroes. A zero requires a detector covering that population. Keep candidates with weaker evidence available below the decision summary.

## Plan

Assign verification to agents. Reserve stakeholder time for choices and approval. Keep dependencies explicit in the map or tickets.

1. Prepare the [decision record](#decision), evidence and a short plain-language draft. State what happened, how often, significance, limitations and next action. Put material qualifications beside the claim they limit.
2. [Try the draft](#trial) before building stakeholder files. Analysis, evidence collection and exploratory prototypes can continue independently.
3. [Build](#build) from the tested draft. Make the [independent review](#review) of the actual files a separate dependency of [release](#release). Keep human decisions visible as human tasks. Keep preferences separate from approvals.

When the user asks to accelerate a build, preserve skipped checks as pending in the [handoff](#handoff). Identify the candidate as a draft until the release checks pass.

## Trial

When a choice matters, show two short paragraphs or two inline visuals in chat. Change one thing and keep the underlying facts, denominator and caveats the same. Ask one question, such as "Which version is clearer, A, B or neither?" Record the preference and revise the draft. If no choice is needed, proceed. A preference is optional and gives no evidence of comprehension or release approval.

Keep the work with the agent. Never ask stakeholders to open files, locate records or explain findings to prove understanding. Run the [three agent reviews](#review) on the draft and test navigation once it works. Fix issues and repeat affected checks.

## Build

Lead with the decision and evidence that could change it. Put investigation lists one step away and full methods and repeated observations beneath them. Use one set of public terms for headings, selectors, tables, tooltips, playback, slides and exports. Explain a new term where it first appears. Preserve the source key through every wording change.

Wire these behavioral checks into the project's normal verification command. Run them against the packaged files. Reproduce each original error or an equivalent failing fixture, then demonstrate the corrected result.

- **Count independently.** Recompute with the recorded distinct keys from source rows. Two customers in one campaign give two customers, one campaign and two customer-campaign matches. Reject a label of "two campaigns" even when the displayed number matches a stored total.
- **Challenge applicability.** Test excluded dates, unknown eligibility, shared evidence, duplicates, intervening events, overlapping rules, a gap in observations, an unrelated event far outside the relevant interval and a population the detector cannot assess. Preserve evidence for excluded cases. Verify each effect on both the total and the qualifying list.
- **Follow the action.** Open each recommendation from a clean start. Compare the exact returned identifiers, units and repeats across all pages with the recommended subset. Include a larger parent group and an equally sized wrong subset. Test changing and clearing filters, empty results, returning to the same record and supported screen sizes.
- **Check the words.** Inspect all rendered surfaces, including conditional and empty states. Seed an internal term in a hidden detail to prove the scan reaches it. Compare each claim and qualification across outputs. Check privacy in embedded content as well as visible text. Keep technical checks separate from design feedback.

## Review

The technical reviewer checks the [build tests](#build), counterexamples and traceability. Agents review each standalone deliverable and the combined walkthrough from the three perspectives below. Use fresh contexts where available. Record the evidence, problems and corrections for each role.

| Agent perspective | Check |
| --- | --- |
| Executive | What happened, how often, why does it matter, what remains unknown and what decision follows? |
| Operations | Find the priority cases, identify the owner and records needed, filter and return to a case. Explain why this subset comes first. |
| Skeptical auditor | Explain the units, overlapping counts, excluded cases and missing evidence. Trace a repeated observation and challenge an unsupported causal claim. |

Compare findings with the decision record. Correct misleading wording and broken actions, then rerun affected reviews. Describe simulated reviews as such. Stakeholders need no questionnaire or review assignment.

## Handoff

Maintain one dated decision record with a named owner, current artifacts, verification evidence, unresolved reviews, superseded decisions and the next task. Keep it and the supporting checks outside folders deleted on shipping. Check that a fresh agent can reconstruct the goal, priority, limitations and outstanding work from that record alone. Link any temporary handoff to it. Preserve separate statuses for build, technical checks, agent review, optional design feedback, privacy and release approval.

Use [check_audit.py](check_audit.py) from this folder to bind reviews to exact files. Run `python check_audit.py fingerprint FILE ...` on the draft or final files. Save its JSON in the project beside the decision record, once per stage. The file paths are relative to the working directory where the command runs. Run all commands from that directory. For each completed check, add a named entry to `reviews` with `bundle` copied from that run and `evidence` pointing to a local record of the successful check. Keep evidence separate from the files being tested. Never transfer reviews to a changed bundle.

```json
{"executive": {"bundle": "<digest reviewed>", "evidence": "reports/executive-feedback.md"}}
```

Run `python check_audit.py draft RECORD.json` before building. Required review names are `executive`, `operations` and `auditor`. Run `python check_audit.py status RECORD.json` at handoff to identify stale files or missing receipts. Report pending checks as pending. A receipt verifies version and evidence presence only. Inspect the evidence and identify the reviewer.

## Release

Repeat the three agent reviews on the final bundle. Require separate receipts for `technical`, `privacy` and `approval`. Verify the technical results, independent privacy review and the designated owner's explicit approval of these exact files. Design feedback is optional. Run `python check_audit.py release RECORD.json` using the [handoff procedure](#handoff). If any review is missing, stale or unsuccessful, keep release open and name the next check. A local release decision grants no permission to distribute.
