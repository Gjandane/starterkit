Review standards for this plugin: the judgement calls no script can make. Read at review, alongside [AGENTS.md](./AGENTS.md).

`scripts/check.sh` already enforces the mechanical rules, each under a `# Rule:` comment. Report a mechanical breach only when the script misses it, and say the script needs the rule.

| Rule | Check | Review |
| --- | --- | --- |
| A finished interview has separate final confirmation | `interview/confirm.py` closes only the matching pending confirmation round with no other open questions | Check that the user confirmed the summary, including any skipped work, after the last design answer. |
| A claim in the ideas file is backed before the reply, and a bad one costs only itself | `brainstorm/scripts/check_walkthrough.py` lists every claim problem with its idea or walkthrough step: cited files and line ranges, evidence fields, coverage and pending physical measurements | Check that the cited lines support the claim, the observed results came from this run and each prediction has a real blocker. Check too that a listed claim was corrected or worded as uncertain, and that every other idea stayed in the reply. |
| An interview starts from the user's picks | `brainstorm/scripts/check_walkthrough.py` reports missing picks, logs naming another group and unmatched pending trials separately from claims. It lists ungrouped picks as reminders. | Compare each group's picks and verdicts with the user's words. Hold only the affected group until corrected, including an ungrouped pick only if agreed for that group. |
| A claimed result matches its input | `builder/scripts/check_verify.py` pairs commands with output and recomputes integer sums of products. `scripts/test_claim_evidence.py` checks repeated observations and argument order in offline reports. | Compare the recorded inputs with the original case and check other calculations independently. |
| Stakeholder audit reviews apply to the files in hand | `wayfinder/check_audit.py` checks file digests and review receipts | Verify the metric definitions, action lists, agent reviews and approval scope in the evidence. |
| Verify records come from this run | `builder/scripts/check_verify.py --base` rejects unchanged records from the integration branch | Check that each run followed the last edit to what it tests. |
| Each named Verify case has evidence | `builder/scripts/check_verify.py` requires a complete record for each ID in a step's `Cases:` list | Compare the list with the spec and check each result through its stopping point. |
| Every acceptance criterion has a record | `builder/scripts/check_verify.py` fails a closed ticket with a ticked criterion that no record copies. The pre-commit hook runs it on each ticket a commit closes. | Check that the record proves every part of the criterion, beyond the sentence it copies. |
| Every Verify clause has a verdict | `builder/scripts/check_verify.py` requires a trailing `[shown]` on each record and rejects unmet clauses and those cut short before a conjunction | Check that the copied words alone prove the clause, including every required mode or repetition, and that no clause drops part of its source sentence. |
| A failed Verify run is settled by the repair rules | `builder/scripts/check_verify.py` fails a closed ticket whose note tells of a failed or varied run while it has no Repair history and no Base failure mark | Check that the entry's failure is the one in the note, and that a repaired intermittent test passed a fresh round. |
| A ticket closes with its Verify record complete | `scripts/check-closed-tickets.py`, in the pre-commit hook, runs `check_verify.py` on each ticket the commit closes | Check that a ticket skipped as **Not run** really had no build. |
| An effort's retro covers every build | `retro/sessions.py mark` refuses the marker while a recorded session is unreviewed | Check that each path that builds a ticket records its session, and that the marker's unrecorded tickets were looked for. |

## Names

- **Distinct trigger word.** A model-invoked skill's name and description lead with a word that is rare in everyday requests, so the skill fires only when meant. Flag a name that doubles as a common word (a skill named after an ordinary verb or noun fires on unrelated requests).
- **One word, one concept.** A skill name, a tag, a status, a ticket type and a role each get their own word unless they are the same thing. Flag a word that now carries two meanings in one file, and two words that name one role.
- **Command or name.** A command the user types carries the plugin prefix: `/starterkit:builder` (Codex `$starterkit:builder`). Everywhere else a skill goes by its bare name in backticks: `builder`. Flag `/builder`, which is neither.
- **Sibling shape.** A new or renamed skill matches the grammatical form of the skills beside it (verb names among verb names).

## Wording

- **Reword for meaning.** A sentence changed to satisfy a check still says what it said before and matches the wording of the rest of its file. Flag a file that now uses two words for one action.
- **Reread after bulk replace.** Every sentence touched by a search-and-replace reads as written by hand: articles agree (`a` / `an`), the verb fits its object, capitalisation fits its position.
- **Skill wording follows `writing-for-agents`.** Positive targets over prohibitions, one source of truth per meaning, every step ending on a checkable completion criterion.

## Flow

- **Flow map is current.** A diff that adds, renames, removes or re-routes a user-reachable skill also updates the Flow map in [`guide`](./skills/engineering/guide/SKILL.md).
