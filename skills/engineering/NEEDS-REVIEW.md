# Needs review

Read what each listed Issue needs from the user, for Issues written before the `Needs you` field existed. The user sees your findings before work starts. [NEEDS-YOU.md](NEEDS-YOU.md) defines a need, its kinds and when each is due.

## Read

1. Read each listed Issue whole: criteria, Constraints and Verify steps.
2. Open another Issue, spec or file when an Issue you review names it and its needs depend on that text. Report findings only for the listed Issues.

Done when every criterion, Constraint and Verify step of every listed Issue has its needs listed, is a doubt, or needs nothing.

## Judge

Classify by the actual steps, including on older Issues. For browser checks use `Where: cli`. Name Playwright, the actions and the observable result in Verify. A browser check alone needs nothing from the user. Missing tools are a setup check at build time. Reserve `Where: desktop` for a step requiring the desktop App itself, even when other checks run in a browser. Name the App in the step pointer. Record the exact manual action and result under `Needs you` as **Act only the user can perform**, for example, once the checkout is ready, load it in Claude Desktop and report the plugin's base directory.

- **Need.** The words of the Issue ask for something that only the user can supply. Every step marked `(needs you: ...)` is one, and so is a person's approval or judgment when no text lets anything stand in for that person. A condition without proof either way keeps the need. A prompt or permission that you know only from a tool's own files is not a need: the build asks if it comes up.
- **Doubt.** The words can be read as asking the user or as asking nothing of them, and the texts you read support both. Report the words and the reading you propose, in place of a need. In particular, when a test role “approves the sample” alongside a real pending approval, record the distinction as a doubt. Quote the approval words, explain how the plan scripts the role and leave the user's approval untouched. For other wording settled by the spec or a linked Issue, there is no doubt left to report.
- **Disproved condition.** The Issue writes a condition for the request, and a file in the repo shows that it does not hold. Report the need with that condition and the proof. A script then drops the request and shows the user your evidence. Leave the proof empty when the request has no written condition, when you only expect the outcome, or when the work itself will decide it, as in "if a prompt changed".

## Answer

Give one JSON object with an entry for every listed Issue. One that needs nothing has two empty lists.

```json
{"issues": [{
  "issue": "07-receipt.md",
  "needs": [{
    "kind": "Input",
    "when": "before the build",
    "condition": "only if the shop is registered for VAT",
    "what": "the exact text of the legal footer",
    "independent_judgment": false,
    "words": "(needs you: give the footer text, only if the shop is registered for VAT)",
    "disproof": {"file": "docs/shop.md", "quote": "The shop is not registered for VAT."}
  }],
  "doubts": [{
    "words": "The learner approves the sample.",
    "reading": "a script plays the learner, as Issue 05 sets it up, so nothing is needed from you"
  }]
}]}
```

- `issue`: its path as listed.
- `kind`, `when`, `what` and `independent_judgment`: as NEEDS-YOU.md says. Write `what` for someone who reads this line alone.
- `words`: the one passage that asks, copied exactly and with its condition. For a marked step, the whole `(needs you: ...)`.
- `condition`: the condition's words, copied exactly from that passage, or `""`.
- `disproof`: the committed file, by its path from the project folder or the Git root, and the words in it that disprove the condition, copied exactly. Both are `""` without proof. A script looks the quotes up, this one in the last commit, and the request stands when one is not found or when the passage lacks the condition.
- `reading`: what you take the words to mean, and why, in plain words to the user.

## The saved field

[`needs.py`](builder/scripts/needs.py) writes your findings into each Issue once, in this form:

```markdown
**Needs you:** (read by a model at the `standard` tier)

- **Verdict**, once both pages exist: which page is easier to follow. Independent judgment: yes.
- Doubt: the Issue says "The learner approves the sample." Read as: a script plays the learner, so nothing is needed from you
- Dropped: **Input**, before the build, on the condition "only if the shop is registered for VAT": the footer text. Evidence: `docs/shop.md` says "The shop is not registered for VAT."
```

With no need and no doubt, the first line says `none` before the mark. The mark ends in `, corrected by the user` once the user has corrected the reading. A **doubt** holds nothing up: work goes on by the reading given. A **dropped** request asks nothing of the user, because the evidence shows that its written condition does not hold. This field covers the pointers on the steps, so a pointer whose request it drops asks nothing either.
