Status: shipped
Reviewed: 2026-12-10
Amends: [0004 Architecture docs and cross-session retrospectives](0004-bootstrap-and-retro.md)

# Review and retro

## Problem Statement

A developer reading a review can see that something "looks wrong" without knowing which input fails or what the spec requires. A PR that rates its impact "low" gives the reader little to check. When the same mistake recurs across builds, another written reminder can leave the faulty path open.

## Solution

`code-review` shows how to reproduce a wrong result and carries unsupported suspicions into the final report. `pr` gives readers a fact they can use to judge the blast radius or identifies the assumption they still need to check. `retro` traces a mistake to its cause and lets the user choose a fix that removes the cause or catches a recurrence at the earliest reliable point.

## User Stories

1. As a developer, I want the command, actual output and required output for a suspected bug so that I can reproduce the discrepancy.
2. As a skill author, I want the quoted instruction and a request it mishandles so that I can see the defect when running the skill would be costly.
3. As a build owner, I want unsupported suspicions preserved verbatim so that I can investigate them later without sending them to the fix agent.
4. As a developer with staged and untracked work, I want the review to leave that work as it found it so that I can commit the intended change.
5. As a maintainer, I want Standards findings to distinguish written rules from baseline smells so that a judgment call stays mine.
6. As an author, I want a comment finding to identify a clearer name, extraction or disabled check so that I know what needs attention and can preserve useful documentation.
7. As a maintainer, I want the reviewer to identify who owns mutable state and which flag combinations are invalid so that I can choose a simpler representation.
8. As a developer, I want a reviewer questioning a retry to name the invalid state it hides so that I can keep legitimate recovery.
9. As a PR reader, I want to see what limits the change's reach or which assumption is unchecked so that I know where to look before merging.
10. As a retro participant, I want to see whether ownership, types or a shared helper could eliminate the faulty path so that future callers can avoid the mistake.
11. As a maintainer adopting a check, I want existing violations to pass and each new occurrence to fail so that I can clean up gradually without allowing the problem to spread.
12. As a reviewer enforcing a written rule, I want to find its automated check in the repo's coding standards so that I can verify what it catches.
13. As a skill owner, I want to replay a missed request against the revised description so that I can tell whether the right skill now triggers.
14. As a future contributor, I want reusable guidance to make sense six months later and the original incident to remain traceable so that I can apply the rule and inspect the evidence.

## Implementation Decisions

### Review and delivery

- Keep the Standards and Spec axes. Spec (c), the "looks wrong" finding, requires the exact command, its actual output and the output the spec requires. For text with no cheap runner, quote the relevant lines and give a concrete input that goes wrong. Put reproduction files outside the repo and restore the working tree to its starting state.
- The Spec reviewer puts each unsupported suspicion under **Unproven**. The final review copies it verbatim alongside **Unread** and **Not verified**. Callers list it unfixed. The existing report carries the evidence directly, without evidence-level tags, a mandatory Dropped line or a new glossary term. The usage audit found no requests for a user-started adversary mode, so the two existing reviewers cover S4.
- Apply the Bar already used by **Building** and **Issue planning**. A Spec (c) finding enters the fix set only when the change introduces a bug a user would hit. A pre-existing bug stays listed unfixed. Repo rules take precedence over baseline smells, which remain judgment calls. The existing callers already apply this rule. [0009 Build discipline](0009-build-discipline.md)
- Move the complete smell baseline into `SMELLS.md`. The Standards reviewer reads it directly. Include comments that merely narrate code when a rename or extraction would make it clear. Keep rationale, licenses, dependency constraints, public API documentation and Issue links. A finding about a suppression must identify the correctness check it disables.
- For mutable or global data, consider returning or deriving the value, then confine necessary state to its narrowest owner. When two booleans describe one lifecycle and can disagree, suggest one explicit state. Independent flags can vary freely.
- For a guard, retry or swallowed error, name the invalid state it conceals before raising a smell. Use **Investigation**'s distinction in diagnosing-bugs between a legitimate triggering state and one that hides a defect. A retry after a transient failure can be legitimate recovery. [0008 Small sharpens](0008-small-sharpens.md)
- In the PR body's Blast Radius field, give one fact that bounds the impact, or name the unchecked assumption that prevents you from bounding it. A rating alone is insufficient.
- Put retro's fix order inline at the point where it proposes a fix. Ask first whether ownership or types could remove the cause or make the invalid state impossible. Use a shared helper when it eliminates the duplicate path responsible for the mistake. For a failure that remains possible, choose the earliest reliable check: lint or CI for a detectable pattern, a behavior test for a wrong result, or a runtime check when only live input reveals the fault.
- When a written rule fails again and the user selects the fix, include an automated check if the failure remains possible and reliably detectable. If the owner's source is in reach, add the check in the same change. Otherwise, use spec 0004's Issue handoff with the proposed check, evidence, destination and reproduction case. For a widespread violation, accept existing occurrences and fail on each new one, even if the overall count falls. Include a concrete failure example with any wording fix.
- Add a rule-to-enforcer row in the repo's `CODING_STANDARDS.md` only when retro gives an existing written rule an automated check. The row identifies the rule and points the reviewer to the check that enforces it.
- Flag a missed trigger when the record shows a model-invoked skill was eligible and should have run. Cite the original request. With the revised description installed, replay the request verbatim in a fresh session with normal skill discovery. Check the session record for an implicit load of the intended skill. Apply the six-month durability test to reusable guidance. Keep dated evidence, including the record that exposed the mistake, in the report and follow-up Issues.

### Passage ownership and navigation

- S4 is wave 1. S2 owns the Eval verdict on the "Why two axes" passage. S4 owns the proof rule and reviewer briefs. Whichever change merges second reconciles the passage with that verdict. [0010 Skill Eval method](0010-skill-eval-method.md)
- **Setup and navigation** updates guide's retro line to cover structural fixes and missed skill triggers. Its two-axis review and PR descriptions still fit. **Issue planning** changes a Rundown line only if S4 makes it false. The current Rundown description still fits. The top README already credits the source. S4 handoff, section "S4 Review and retro" (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/13-spec-handoff-list.md`)

### Growth budget

Apply the branching test to each addition. Keep text inline when every run of that skill needs it. Give the complete smell baseline to the Standards reviewer that uses it. Prune redundant wording in edited passages. The proof rule accounts for about 70 added words before those cuts. Growth budget decision (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/05-growth-budget.md`)

| Text | Current words | Planned words, approximate |
|---|---:|---:|
| code-review skill | 1,357 | 1,060 |
| Complete smell baseline | 388, inside code-review | 490, in SMELLS.md |
| Standards prompt bullets | 129 | 115 |
| Spec prompt bullets | 116 | 170 |
| Shared coverage clause | 62 | 62 |
| retro skill | 2,276 | 2,400 |
| retro reviewer brief | 181 | 190 |
| Descriptions for code-review, retro, pr and guide, respectively | 46, 50, 6, 21 | 46, 50, 6, 21 |

Each description's current word count is its maximum. The briefs and descriptions are included in their enclosing skills' totals. Count whitespace-delimited Markdown words and exclude run-specific paths and inputs from prompt counts. The last build Issue reports actual after-counts against the plan, including what each reviewer reads directly and receives in its brief. [Word-count script](../../scripts/count-words.py), which replaced the interview's one-off probe

## Testing Decisions

Use two real **Review and delivery** skill runs through the existing **Plugin tooling** driver for the chosen host, one turn per call. Judge the reports, repository state and behavior of the resulting check. Spec 0004's cited retro fixture and spec 0008's passage checks provide prior art. [0004](0004-bootstrap-and-retro.md), [0008](0008-small-sharpens.md)

1. **code-review.** Review a change with one reproducible wrong result and one unsupported suspicion. Compare the reported command's output with the spec-required output. Match the suspicion word for word from the Spec reviewer to the final Unproven list. Trace that entry through `builder-spec`'s handoff and reporting instructions. They must exclude it from the fix-agent brief and list it unfixed in the caller's final report. Confirm from the run record that Standards read the complete smell baseline. Compare staged, unstaged and untracked state before and after, including file contents. Reproduction files belong outside the repo.
2. **retro.** Supply a build record citing a repeated breach of a written rule with existing violations. Select its proposed automated check. Run the repo's ordinary check command on the baseline. Remove an old occurrence, introduce a new one elsewhere and rerun the same command. The baseline must pass and the second run must fail and identify the new occurrence. Follow the new rule-to-enforcer row to the same check and verify it arrived with the selected fix.
3. **Read the edited passages against examples.** For text-only proof, trace a quoted instruction and one input that takes the wrong branch. For Standards, compare a narrating comment with a license or rationale, a named suppression with an unexplained one, conflicting lifecycle flags with independent flags, and a retry concealing invalid state with recovery from a transient failure. For retro, trace an eligible missed request through description replay and a dated incident through to guidance that will still apply in six months.
4. **Read both PR cases.** A PR confined to one caller can name that caller and the evidence of its reach. A PR changing a shared field with unknown external readers names the unchecked assumption about those readers. Run `scripts/check.sh` for the repo's mechanical rules.

## Out of Scope

The interview parked no items.

## Further Notes

### Left for S7

S7 owns any cross-skill guide or Rundown integration beyond the retro line. At integration time, read the shipped review and retro behavior alongside the other groups' changes. Guide and Rundown edit policy (`git show a1dfe93:improvement-starterkit/.scratch/pstack-absorb/issues/03-guide-rundown-policy.md`)
