Review standards for this plugin: the judgement calls no script can make. Read at review, alongside [AGENTS.md](./AGENTS.md).

`scripts/check.sh` already enforces the mechanical rules, each under a `# Rule:` comment. Report a mechanical breach only when the script misses it, and say the script needs the rule.

| Rule | Check | Review |
| --- | --- | --- |
| Stakeholder audit reviews apply to the files in hand | `wayfinder/check_audit.py` checks file digests and review receipts | Verify the metric definitions, action lists, unaided reader answers and approval scope in the evidence. |
| A claimed result matches its input | `builder/scripts/check_verify.py` pairs commands with output and recomputes integer sums of products. `scripts/test_claim_evidence.py` checks repeated observations and argument order in offline reports. | Compare the recorded inputs with the original case and check other calculations independently. |
| Verify records come from this run | `builder/scripts/check_verify.py --base` rejects unchanged records from the integration branch | Check that each run followed the last edit to what it tests. |
| Each named Verify case has evidence | `builder/scripts/check_verify.py` requires a complete record for each ID in a step's `Cases:` list | Compare the list with the spec and check each result through its stopping point. |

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
