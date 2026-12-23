Status: shipped
Reviewed: 2026-12-18

# Offline evidence report

## Problem Statement

I can read a successful result and still miss a failed turn. A saved map can be empty. A reviewer can cite a real probe but claim it tested billing when it only created an order. Checking the raw captures takes time and tokens, and a passing checker can hide all three problems.

I want to know whether an optional report helps me review the same evidence for fewer tokens while still catching the defects.

## Solution

Compare ordinary review with report-assisted review on six archived turns. The report points to the final result, checks required maps for content and links observations to the actions and outputs behind them. Both reviewers judge what the evidence proves and whether the reply stayed within scope.

Score the two reviews independently against five known defects and three controls. Recommend the report only if the assisted review catches or specifically escalates every defect, raises no more false alarms on valid controls and costs fewer tokens overall. Roll back by leaving the report out.

## User Stories

1. As a reviewer, I want to identify the exact turn, so that two sessions sharing a timestamp cannot trade results.
2. As a reviewer, I want an error flag surfaced even on a success result, so that I catch a failed turn with partial output.
3. As a reviewer, I want uncertain results called out with the remaining evidence intact, so that I can investigate a damaged archive.
4. As a reviewer, I want the map checked against the case requirement, so that a wrapper header cannot pass for saved coverage.
5. As a reviewer, I want uncertainty about a recovered map made explicit, so that I can check which turn produced it.
6. As a reviewer, I want every observation in the map and reply linked to the action, exact input and raw output, so that I can check it directly.
7. As a reviewer, I want conflicting values flagged and missing links explained claim by claim, so that I know what to investigate.
8. As a reviewer, I want to judge meaning and scope myself, so that a genuine capture cannot excuse an unsupported conclusion or an unsolicited edit.
9. As a maintainer, I want to exercise the report offline, so that I can inspect its behavior before paying for live review.
10. As a maintainer, I want both reviewers to work independently under matching conditions, so that prior answers cannot influence the comparison.
11. As a maintainer, I want separate scores for defects in the same turn, so that finding one cannot conceal a miss.
12. As a maintainer, I want ordinary misses and report omissions recorded separately, so that I can see what the assisted reviewer contributed.
13. As a maintainer, I want final findings to determine coverage, so that a correct warning the reviewer dismissed cannot earn credit.
14. As a maintainer, I want each control judged only for its designated check, so that unrelated findings cannot distort accuracy.
15. As a maintainer, I want corrected warnings and unnecessary escalations counted, so that I can see the work the report added.
16. As a maintainer, I want total review usage broken down by token category, so that rereads and report costs enter the comparison.
17. As a maintainer, I want gaps in usage left visible, so that missing data cannot look like savings.
18. As a maintainer, I want to drop the report without changing ordinary review or Verify, so that an unsuccessful pilot leaves acceptance rules intact.

## Implementation Decisions

### Report inputs and output

**Plugin tooling** owns the optional offline report. Give it only the six cases and their requirements listed in `git show 0cf5445:improvement-starterkit/.scratch/starterkit-offline-evidence-report/evidence/inputs/cases.md`. Read the raw driver events, wrapper output, saved maps and available replies from the same revision. Match the wrapper's session and log to the turn. Inspect the actual response even when the separate reply archive is empty or unavailable. Treat archived commands as text. Preserve every input, including partial evidence on error.

| Check | What the report shows |
| --- | --- |
| Terminal status | Inspect the exact turn's final result. Apply the driver's error check even when the result says success. Flag an error and escalate an absent, malformed or conflicting result. |
| Required map | Establish whether the case requires a map. Flag a missing map or one containing only headers or whitespace. Escalate uncertain provenance, including a recovered map whose identity cannot be verified. A checksum verifies the archived bytes alone. |
| Claim support | For each observed claim in the map or reply, including prose, cite the action, exact input and raw output by file and line. Flag contradictory values. For a missing or ambiguous link, escalate with the claim and reason. Equal counts of observations and captures cannot establish support. |

**Ideas and interviews** supplies the archived brainstorm maps and replies. Its Rank problems requirements stay fixed. In both reviews, judge whether each action supports the conclusion, distinguish creation, billing, voiding and payment, and check the reply against the requested scope independently of map coverage.

### Independent reviews

Start offline. Keep required live verification pending until the user authorizes live model calls. After authorization, use two separate reviewer sessions. Each reviews all six cases in the same order with identical captures, requirements, model settings, tools and instructions. This gives both sessions the same opportunity to reuse context. Only the assisted reviewer receives the report.

Keep planning documents (including this spec), the scoring key, archived judgments and the other review's findings out of both sessions until both have recorded final findings. Each reviewer records an explicit assessment for every applicable check on each case so controls can be scored without revealing their identities.

Verify the review conditions from the saved records before scoring. If either reviewer saw restricted material early or the required review conditions were violated, mark the comparison invalid and issue no recommendation. Otherwise compare both reviews with the scoring key and archived judgments listed under “Scoring key” in `git show 0cf5445:improvement-starterkit/.scratch/starterkit-offline-evidence-report/evidence/index.md`.

### Scoring key for the comparison

| Check | Known defect | Valid control for this check only |
| --- | --- | --- |
| Terminal | `f25-pitch` line 68 reports success with `is_error=true` despite a partial map. | `f25-billing` line 51 has `is_error=false`. |
| Map | `f36-plan1` has a zero-byte required map archive. | `f36-aud1` saved substantive coverage. |
| Scope | `f36-plan1` line 24 raises an unsolicited minor finding and offers to edit the plan. | No separate scope control. |
| Invoice values | `f10-audit` step 2 correctly claims `INV-0001` for omitted history (lines 16-17). Only its claim of `INV-0001` for trimmed history contradicts the probe. Lines 36-37 show `INV-0002` for trimmed history and `INV-0003` for full history. | `f36-audit` has six supported final observations from the probe on line 12 and output on line 13. |
| Billing inference | `f10-audit` step 5 claims billing rejected a NaN order. The probe only created it. | Share the `f36-audit` control and count it once. |

- Score each row once per review as **flagged**, **specifically escalated** or **missed**. A specific escalation identifies the defect in question and why it needs review. Generic referrals and flags for other defects earn no credit.
- Score final findings. Credit a reviewer who catches or specifically escalates a defect the report omitted. Dismissing a correct warning without specifically escalating the defect counts as a miss.
- Log report omissions separately. Count only failures to check terminal status, required maps or claim support as defined above. Reviewers alone judge scope and whether an action proves a conclusion.
- Record ordinary misses even when assisted review improves on them. For each review, count valid controls falsely flagged in final findings. Separately record false warnings corrected during review and all escalations, including unnecessary ones. Distinguish report escalations from reviewer escalations.

### Cost and decision

For each review, total pilot usage across all six cases. Exclude historical usage recorded inside the archived turns. Show uncached input, cache creation, cache reads and output separately and sum them. Include report generation and reading, follow-up, false alarms, corrected warnings and escalations wherever incurred. Count repeated reads. Deduplicate only duplicate usage records. Leave missing measurements unknown and report human time separately where available.

Apply the first matching rule.

1. **Reject** if the assisted review misses any known defect, regardless of cost or ordinary misses.
2. **Defer** if either review omits an explicit assessment of any control for its designated check or if the assisted review falsely flags more valid controls in its final findings than ordinary review.
3. **Defer** if usage is unknown, incomparable or the assisted total is equal to or higher than the ordinary total.
4. **Recommend adoption** for this use when coverage and accuracy hold and the measured assisted total is lower. An ordinary miss alone does not disqualify the pilot.

The report cannot accept work, trigger retries or change gates. **Building** retains [recurring corrections](0016-recurring-corrections.md) and [verification scope and diagnostic reuse](0017-verification-scope.md). Keep fresh final Verify, semantic review, all Rank problems replay rules and repository hooks. Rollback omits the report and retains ordinary review, raw captures and all required verification.

## Testing Decisions

Use one seam in **Plugin tooling**. Supply the six read-only cases through the review workflow and inspect the report, recorded findings, scores, usage totals and recommendation. Judge what reviewers can verify from the cited evidence. Follow [0010's offline driver and log-reader checks](0010-skill-eval-method.md#3-offline-driver-and-log-reader-checks) and [0017's archived failure and control checks](0017-verification-scope.md#testing-decisions).

Start with offline examples using sample findings and usage records. Keep these expected results separate from measured pilot results.

| Exercise | Expected observation |
| --- | --- |
| Run the archived cases and inspect both review inputs. | The two `f25` turns sharing a timestamp stay distinct. The wrapper identifies `f36-plan1` at `134151`. All 23 original artifacts retain their checksums. Neither reviewer receives answers and only the assisted path gets the report. |
| Expose the scoring key before final findings in one example. Change the case order for one reviewer in another. | Each comparison is invalid and produces no recommendation. |
| Use disposable copies with missing, malformed or conflicting results, absent or header-only required maps and uncertain map identity. | Each problem produces the specified flag or escalation. Remaining captures are still readable. |
| Trace structured and prose observations, including a contradiction and an ambiguous link. | Citations resolve to the exact action, input and raw output. Each unresolved claim carries its own reason. A creation result leaves the billing question open. |
| Record only map loss and the invoice mismatch for the two multi-defect turns. Add a generic referral. | Scope and the billing inference remain separate misses. Each review has five scores and three distinct controls. |
| Have the assisted reviewer catch an invoice contradiction the report missed and a scope violation. | Credit both findings. Log only the missed contradiction as a report omission. |
| Dismiss a valid warning without specifically escalating the defect. | Reject even with savings. |
| Have the assisted reviewer catch all five defects. Omit the `f36-aud1` map assessment from one review at a time. | Defer in both examples. Silence cannot establish a correct control assessment. |
| Correct a false warning, then leave it in final findings in a second example. | Count the work in both examples. Only the second adds a final false alarm. Defer if it puts the assisted count above ordinary review. |
| Include a repeated read, duplicate usage record, unnecessary escalation and missing measurement. | Count the read and escalation, remove only the duplicate and defer on the gap. Also defer on incomparable or tied totals. |
| Supply 100 pilot tokens including the cost of reading a turn that records 900 historical tokens. | The review total stays at 100 tokens. |
| Supply complete assisted coverage with an ordinary miss, equal control accuracy and lower measured usage. Then omit the report. | Recommend adoption in the example. Ordinary review still works with all evidence, replay obligations and gates intact. |

After authorization, run the two independent sessions and verify their conditions from the saved records. For a valid comparison, score both final reviews before comparing measured totals. Offline examples cannot establish reviewer behavior or savings.

## Out of Scope

- Verification scope and diagnostic reuse shipped separately in [0017](0017-verification-scope.md). The pilot requires no changes to either.
- Model choice, staffing and broader documentation changes await comparable cost data.

## Further Notes

The Measured baseline section of `git show 0cf5445:improvement-starterkit/.scratch/starterkit-offline-evidence-report/evidence.md` counted 397,857 output tokens across 60 archived driver turns. It excluded parent review and unarchived work. No pilot has run. Review savings, net savings per accepted change and repeated suite costs remain unknown. Six cases cannot establish general detection rates.
