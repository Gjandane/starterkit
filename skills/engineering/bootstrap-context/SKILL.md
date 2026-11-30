---
name: bootstrap-context
description: "Write the missing Context docs (Architecture doc, glossary, ADRs, Spec index) from an existing codebase."
disable-model-invocation: true
---

Brownfield bootstrap: write the Context docs a repo lacks, from its code. Load the `domain-modeling` skill. It owns the three shapes this skill writes (`ARCHITECTURE-FORMAT.md`, `GLOSSARY-FORMAT.md` and `ADR-FORMAT.md`) and `ARCHITECTURE-SCAN.md`, the scan, flow trace and draft rules that steps 4, 5 and 8 follow.

## Rules

- **Fill the gaps only.** A Context doc that exists is input, never a target. Write only missing files.
- **Code wins.** The README, agent files (`AGENTS.md`, `CLAUDE.md`, `docs/agents/`) and existing docs are hints. When a hint and the code disagree, the code goes in the draft and the conflict goes on the conflict list.
- **Review gate.** Context docs stay untouched until the approval record holds (step 8). Everything before that lives in Scratch.
- **Uncommitted.** Leave every written file uncommitted.
- **Tier.** This skill runs at tier `standard`. `ARCHITECTURE-SCAN.md` sets its sub-agents' tiers.

## Inventory

Every path comes from the layout in `docs/agents/context-docs.md` at the git root. With no such file, use the root fallback: one context, `GLOSSARY.md` and `ARCHITECTURE.md` at the root, ADRs in `docs/adr/`, the Spec index at `docs/specs/README.md`.

- **Contexts.** Single-context: one, the repo. Multi-context: each context `GLOSSARY-MAP.md` lists, plus the root `ARCHITECTURE.md` that maps them.
- **Per context:** its Architecture doc and its glossary, at the layout's paths.
- **ADRs**, one item for the whole repo: complete when any ADR folder the layout names holds a numbered ADR (`NNNN-<slug>.md`), or when the system ADR folder (`docs/adr/`) holds the no-ADR record. One record covers every context.
- **Spec index**, its own item: the index file at the layout's path.

The **no-ADR record** is `docs/adr/README.md`, written when a reviewed run kept no ADR:

```markdown
# ADRs

Brownfield bootstrap reviewed this repo's decisions and kept none as an ADR. Record new decisions here as `NNNN-<slug>.md`.
```

## Scratch

State lives in `.scratch/bootstrap/`. Write each file the moment its content arrives:

| File | Written at |
|---|---|
| `plan.md` | step 1: the inventory with each item's path and gap, hint list |
| `modules.md` | steps 2 and 3: kind of repo, confirmed contexts, sections and Modules |
| `reports/<section>.md` | step 4: one per section, ending on its evidence block |
| `flows.md` | step 5: candidate flows and the tracer's report |
| `why.md` | step 6: questions and answers |
| `terms.md` | step 7: terms and verdicts |
| `draft/` | step 8: every drafted file, conflict list in `draft/conflicts.md` |
| `approval.md` | step 8: the approval record |

The **evidence block** is a report's `## Evidence` section: one line `<hash> <path>` for every file under its section's Module paths, the hash from `git hash-object <path>`. That command hashes the file as it is on disk, so an uncommitted edit changes it. Bootstrap writes the block itself as it saves the report.

The **approval record** holds one line `<hash> <path>` per file in `draft/` at the moment the user approved. It is the draft the approval applies to. The record **holds** when it matches every file in `draft/`, hash for hash; a missing record or any mismatch means the user has not approved this draft.

**Resume.** On start, once step 1's check finds a gap, read `.scratch/bootstrap/`. A saved file proves nothing alone; a step is done when its done marker holds against the repo as it is now:

- **Inventory.** Take the Inventory again. An item that is no longer missing (a file made during the pause) drops out of the run: delete its draft and record it in `plan.md` as skipped, for step 11.
- **Reports.** Recompute each report's evidence block. A match is reused. A changed, added or removed file marks the section affected: rescan it (step 4), then redo `flows.md` for its context (step 5) and every draft built from that context's reports.
- **Why-round and glossary.** `why.md` and `terms.md` are done when every question has an answer. A rescan's new decision or term is asked in a short round of its own before drafting.
- **Spec index.** Its draft is rebuilt from the specs folder on every resume.
- **Draft.** Step 8 is done when the approval record holds. Otherwise show the draft again.

Say in one line where the run resumes, in this form: `Resuming at step <N>: reusing <sections>; rescanning <sections>; skipped, now present: <paths>`. Write `none` for an empty list.

## Steps

1. **Check.** Take the Inventory. Every item complete: run the link check (step 10), say the Context docs are complete, name any missing links, and tell the user to run `/interview-with-docs`. Ship repairs the links; this skill does not edit an existing doc. Otherwise save `plan.md`: every item with its path and whether it is missing, and every claim the hints make about structure, terms or decisions. When the Spec index is the only gap, go to step 8.

2. **Kind of repo.** Detect single app, monorepo or library from the manifests (`package.json` workspaces, `pnpm-workspace.yaml`, `Cargo.toml` workspace, `go.work`, `pyproject.toml` and the like) and the folder tree. Propose only these three kinds. The context layout is the configured one; a repo with no configured layout stays single-context.

3. **Module list.** Apply the Module rule (one top-level source folder with its own interface) to the tree, the manifests and the README. Read no source. Where a context's Architecture doc exists, take that context's Modules from it. List only the contexts with a gap; when ADRs are missing, that is every context. Group the Modules into about 12 sections, none spanning two contexts. Show the kind of repo, each context and its grouped Modules in one message; the user corrects them. Save `modules.md`. Done when the user has confirmed the list. No sub-agent reads source before this.

4. **Scan.** Run the scan from `ARCHITECTURE-SCAN.md` over the confirmed sections, passing each section the `plan.md` hints about its Modules. Save each report to `reports/<section>.md` with its evidence block on arrival; when scanning yourself, before the next section starts. Done when every section has a saved report.

5. **Flows.** For each context whose Architecture doc is missing, run the flow trace from `ARCHITECTURE-SCAN.md` over that context's Modules. Skip when every Architecture doc exists. Save the candidates and the trace to `flows.md`.

6. **Why-round.** Skip when ADRs are complete and no Architecture doc is missing. With ADRs complete and a doc missing, ask only about decisions no existing ADR covers, and an approved one becomes a new ADR beside the existing ones (next free number). Gather the unexplained decisions from the reports. Keep those that pass all three ADR tests from `domain-modeling` (hard to reverse, surprising without context, a real trade-off), about 10 at most, most surprising first. Ask them in one round, one question each:

   ```
   ❓ **Q1** - **<decision, a few words>**
   Context: <one line: what the code does and where>

   a) Why: <your best reading of the code> ⭐
   b) Other why (type it)
   c) Don't know
   d) Accident or legacy
   ```

   Glossary terms in bold. Shorthand answers ("1a 2c 3d") are accepted; end the round with one line that says so. Save `why.md`. A given why (a, or b with text) becomes an ADR draft. "Don't know" and "accident or legacy" write nothing. With no decision to ask about, save `why.md` saying so and skip the round.

7. **Glossary seed.** For each context whose glossary is missing: from that context's candidate terms keep the recurring domain terms, about 20 at most, general programming words left out. The user confirms, renames or drops each, in one list per context with shorthand answers. Ask once about each synonym conflict (two words for one concept). Skip when every glossary exists. Save `terms.md`.

8. **Draft and review.** Into `draft/`, under each file's destination path, write each missing item:
   - ADRs from the given whys in `why.md`, each in the folder the layout names for its scope: a context's folder for a decision inside one context, `docs/adr/` otherwise.
   - Each missing Architecture doc by the draft rules in `ARCHITECTURE-SCAN.md`, from its context's reports and `flows.md`. Each Module's `Specs:` and `ADRs:` lines come from Links in `ARCHITECTURE-SCAN.md`, including the ADR drafts above. `Last updated: Brownfield bootstrap (no spec)`. A context's doc points at that context's ADR folder and glossary, as the layout names them. A missing multi-context root `ARCHITECTURE.md` is the short map with `## How contexts talk`.
   - Each missing glossary from `terms.md`.
   - The no-ADR record, when ADRs were missing, the why-round ran and no ADR draft is left.
   - The Spec index, when missing, rebuilt from every numbered spec (`NNNN-<slug>.md`) in the specs folder, under the heading `# Specs`. Each spec gets one line in the to-spec format, `- 0002 [Credit notes](0002-credit-notes.md), shipped: <one-line gist>. Amends [0001 Recurring invoices](0001-recurring-invoices.md)`: status from its `Status:` line, gist from its Problem Statement, the `Amends` or `Supersedes` tail from its header, dropped when it has none. With no numbered specs, the index holds the heading only.
   - `conflicts.md`: each hint the code contradicts, hint against code, with paths.

   Show every drafted file, with its destination path, and the conflict list. The user edits or approves. When the user strikes the last ADR draft, add the no-ADR record to the draft. Apply the user's edits, then save `approval.md` from `draft/` as it now stands. Done when the approval record holds.

9. **Write.** First check the approval record: when it does not hold, go back to step 8. Then copy each approved draft to its destination path, except `conflicts.md`, which the user saw in step 8. Immediately before each copy, check that destination: a file there now is kept byte for byte and listed as skipped. Write no specs for existing code.

10. **Link check.** For each Architecture doc that existed before this run, run the link check from `ARCHITECTURE-SCAN.md`, with no sub-agent. Collect each missing link as `<Module>, <field>, <target>`, or "Links: none missing" when the check finds none. Write nothing: the next `/ship` repairs these links and shows them in its plan.

11. **Done.** Print the files written, the files skipped (every skip from `plan.md` and from step 9; they existed), the missing links from step 10 with the line "the next `/ship` repairs these links", and "run `/interview-with-docs` to start work". Then delete `.scratch/bootstrap/`.
