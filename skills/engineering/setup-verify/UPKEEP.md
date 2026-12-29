# Upkeep

Runs when the App's Verify skill folder exists. It leaves every feature file true and driven. [SKILL.md](SKILL.md) step 1 already picked the App and its name.

Upkeep edits only `.claude/skills/verify-<app>/` and its Codex stub `.agents/skills/verify-<app>/`, plus evidence, product-gap Issues and marked scaffolding that cleanup removes. Product code stays untouched and nothing is committed. After any change to the Claude copy's `name` or `description`, copy the frontmatter to the stub. When step 1 matched the Verify skill by a launch entry alone, set its `Source folder` line to the App's source folder.

## 1. Fill gaps

The Verify skill is half-written when any of these holds: no `SKILL.md`; no Codex stub; the index lists a feature with no file, or a feature file has no index line; the Feature map is empty; the index has no `Synced:` line.

Fill each gap the way create writes it ([SKILL.md](SKILL.md) steps 2 and 3), keeping what exists:

- no `SKILL.md`: explore the App, then write `SKILL.md`, the stub and the index
- no Codex stub: write it with the Claude copy's frontmatter and a pointer to that copy
- a listed feature with no file: write the file from source
- a feature file with no index line: add the line
- an empty Feature map: seed features as create does

Done when `SKILL.md`, the stub and the index exist and every indexed feature has a file. The fill writes no `Synced:` line: [step 6](#6-outcome) sets it once a feature is proven. Every feature file the fill wrote is driven in step 5 like a drift-edited one.

## 2. Find churn

With a synced sha, run `git diff --name-status <sha>` (that commit against the working tree) and `git ls-files --others --exclude-standard` (untracked files). Ignore paths inside the two Verify skill folders and `.scratch/`. Without a usable sha, read the source for features the map lacks instead.

Churn finds the features added or removed since the sync. A route, command, screen or menu entry the map lacks is a new feature: list it now, and write its file (shaped like [FEATURE-EXAMPLE.md](FEATURE-EXAMPLE.md)) and index line after step 3, from its sub-agent's report. A feature whose source is gone loses its file and index line. Every other feature is read and driven too, whether or not churn touched it.

## 3. Read source

Start one read-only sub-agent per feature file, plus one per feature churn added, all at once. Give each this brief, with the `<...>` filled in:

```text
Read-only: edit no file, start nothing.
Feature: <feature name>. Its recipe: <path to the feature file, or none>.
Changed since the last sync: <churn paths>.
Read the source behind this feature, those changes included, and the tests that cover it. Report in under 150 words:
- whether the recipe still matches source: every route, command, accessible name and expected end state, one by one
- what changed: removed, renamed or new sub-features and steps, and each sub-feature the source still supports
- anything a user could see go wrong that the recipe would miss
Give the file and line behind each claim. Mark a claim you could not check in source as unchecked. Skip internals no user sees.
```

Done when every feature has a report.

## 4. Triage

Sort each problem a report or a drive turns up into one of three:

- **Doc drift**: the App and source agree and the feature file says otherwise (a renamed control, a moved route, a changed end state). Edit the feature file.
- **Harness gap**: the recipe is right and the Verify skill cannot run it (launch, Ready signal, Doctor check, port, auth, helper script). Edit `SKILL.md`.
- **Product gap**: the App does not do what the feature promises, and source or docs say what it should do. File it under [Product gaps](#product-gaps).

## 5. Live pass

Run create's proof sequence, [SKILL.md](SKILL.md) step 4, its opening paragraph and items 1 to 4, driving every feature file serially, new and drift-edited ones included. What differs in upkeep:

- After a failed drive, triage the failure ([step 4](#4-triage)) before the fix and the one retry.
- A Doctor failure from skill drift (a stale port, a renamed launch entry, a moved credentials file) is fixed in the Verify skill and retried once; a second failure ends `blocked`.
- Item 3's drop applies only to a new or drift-edited feature file. An unchanged feature file that still fails stays in the map and is reported with the concrete prerequisite and the route tried, a product gap going to [Product gaps](#product-gaps).
- A harness fix is re-driven live before the report.
- Item 5, the Doctor against the stopped App, runs only when the fill wrote `SKILL.md` or the index had no `Synced:` line.

Done when every feature file is driven or dropped with its reason and nothing the run started is still running.

## 6. Outcome

- `clean`: no file in the two Verify skill folders changed, apart from the `Synced:` line.
- `changed`: a file in the two folders was added, edited or deleted, beyond the `Synced:` line.
- `blocked`: the live pass ended `blocked`, or no feature is left in the map.

The outcome describes the Verify skill, not the product: a product gap leaves it as it was. `clean` and `changed` set the index's `Synced: <sha>` line to the `HEAD` commit; `blocked` leaves the line as it was, absent staying absent. Uncommitted changes are read again by the next run, which is harmless.

## 7. Report

- outcome `clean`, `changed` or `blocked`, with the reason for `blocked`
- every file written, changed or deleted, uncommitted, for the user to review and commit
- features added, removed and repaired, and each one dropped with its prerequisite and the route tried
- product gaps, filed with their location or listed
- the evidence folder
- each other candidate App with its command, from [SKILL.md](SKILL.md) step 1

## Product gaps

Read `docs/agents/issue-tracker.md`. Without it, list each gap in the report and file nothing. With it, read the open Issues first, skip a gap already filed, and file each new one through that tracker with the `needs-triage` role, using its label string from `docs/agents/triage-labels.md`. On a local tracker the Issue is a file at `.scratch/verify-follow-ups/issues/<NN>-<slug>.md`, numbered from `01`, outside every effort folder so ship leaves it.

An Issue gives the feature, the steps taken, the result expected and the result observed, in words, under a `Needs you` field by [NEEDS-YOU.md](../NEEDS-YOU.md). It links no evidence file: evidence is ignored by git and replaced by the next run.
