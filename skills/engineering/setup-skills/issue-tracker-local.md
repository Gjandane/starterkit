# Issue tracker: Local Markdown

Issues for this repo live as markdown files in `.scratch/`. Specs are files in `docs/specs/` (see `context-docs.md`); a ticket links to its spec and never holds it.

## Conventions

- Base: every `.scratch/` path, in a ticket, on a `**Scratch:**` line or in this doc, resolves against the folder that holds `docs/agents/`; `.scratch/` sits beside `docs/`
- One feature per directory: `.scratch/<effort>/`
- Implementation issues are one file per ticket at `.scratch/<effort>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- `Blocked by:` lists ticket numbers from the same folder. For a blocker in another effort, use its path, `.scratch/<upstream effort>/issues/<NN>-<slug>.md`. A ticket is unblocked when every listed blocker has status `resolved`, `done` or `wontfix`.
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## Ticket template

```markdown
# NN: <title>

**What to build:** ...

**Blocked by:** NN, NN

**Status:** ready-for-agent

**Scratch:** .scratch/<effort>/
**Spec:** [NNNN <spec title>](../../../docs/specs/NNNN-<slug>.md) (only when the ticket comes from a spec)

**Model tier:** standard
**Where:** cli
**Needs you:** none, or a list with one item per need
**Constraints:** (optional)
**Prerequisite:** yes (only when it applies)

- [ ] Acceptance criterion

**Verify:**

- How to check the work
```

Model tier is `light`, `standard`, `heavy` or `exacting`; it sets the model and effort. Where is `desktop`, `cli` or `cloud`. No model names.

`Needs you` says what the work needs from the user, on every new ticket. Write `none` only after reading the criteria, Constraints and Verify steps. Otherwise list one item per need, such as `- **Input**, before the build: the footer's exact text. Independent judgment: no.` An item gives the kind (Input, Approval with a cap, Verdict or Act only the user can perform), when, any written condition, what to give or do, and whether the user must judge independently. A cap names its amount, unit and scope. End each Verify step a need affects with `(needs you: <what to do>)`, after any `Cases:` list and with nothing behind it. A missing field means that nobody has checked.

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<effort>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `.scratch/<effort>/map.md` (the Notes / Decisions-so-far / Fog body). It carries `**Scratch:** .scratch/<effort>/` as the first line of its body, above `## Destination`.
- **Child ticket**: `.scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`interview`/`task`), followed by a `Model tier:` line, with a `Scratch:` line and a `**Needs you:**` field beside it; a `Status:` line records `claimed`/`resolved`.
- **Blocking**: use the `Blocked by:` convention above.
- **Frontier**: scan `.scratch/<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.
