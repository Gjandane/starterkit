---
name: setup-verify
description: "Write or repair the Verify skill for one App in this repo: its Doctor, launch, drive rules, proof standards and a Feature map of features proven in the running App, for Claude Code and Codex. One App per run; changes left uncommitted."
disable-model-invocation: true
argument-hint: "[<app>]"
---

# Setup Verify

Write one **Verify skill** per **App** into the user's repo, so any session can prove a change in the running App by written rules. An App is one user-facing surface plus the services it needs, however many launch entries start it.

Output, and the only paths this skill writes:

- `.claude/skills/verify-<app>/SKILL.md`: the drive-time rules, from [VERIFY-SKILL.md](VERIFY-SKILL.md)
- `.claude/skills/verify-<app>/features/`: the Feature map, an index `README.md` and one file per feature shaped like [FEATURE-EXAMPLE.md](FEATURE-EXAMPLE.md)
- `.agents/skills/verify-<app>/SKILL.md`: the Codex stub
- evidence under `.scratch/`, product-gap Issues, and marked scaffolding that cleanup removes

It never creates a `.claude/launch.json` entry or a `run-<name>` skill, never edits product code, and commits nothing.

## Process

### 1. Find the App

Read only; start nothing: `.claude/launch.json`, every `run-*` skill, and the `dev` and `start` scripts of each package manifest. Treat each as a pointer to read, not a format to parse. Each one is a **launch entry**.

Group the entries into candidate Apps by source folder, the folder an entry runs its UI from: every entry with the same source folder is one App. A service-only entry joins the App whose UI it serves, or the only App when there is one. A service with no UI is its own App, with its own folder as source folder. Every entry belongs to exactly one App. With no entry at all, find how the App starts from the README or build files, and ask the user when nothing says.

An App's Verify skill is the `.claude/skills/verify-*/` folder whose `SKILL.md` names the App's source folder or one of its launch entries; in a one-App repo, a `verify-*` folder with no `SKILL.md` counts too. When two folders match one App, ask the user which is its Verify skill. An App with a Verify skill is named by its folder: `verify-foo` names it `foo`. Name each other App: the repo folder name in a one-App repo, the surface's folder name in a multi-App repo, kebab-cased.

Show the candidate list: each App's name and the launch entries, `run-*` skills and scripts it groups, each service-only entry marked as one. Then pick one App per run:

- An `<app>` argument that matches a candidate's name picks that App.
- With one App, pick it.
- With several Apps and no argument, or an argument that matches none, ask which App this run covers.

An unmatched argument becomes the picked App's name when that App has no Verify skill; otherwise say the argument went unused. State the name you will use, and keep the other Apps for the report.

When the App has a Verify skill, or `.claude/skills/verify-<app>/` exists, whole or half-written, this is upkeep, not create: load [UPKEEP.md](UPKEEP.md) and follow it instead of steps 2 to 5.

Done when every launch entry belongs to one candidate App, and this run's App, its name and whether it has a Verify skill are stated.

### 2. Explore the App

Read the repo for the App, read-only. Secrets bind this step before any Verify skill exists: find the secret paths by name alone (credential-like names that `.gitignore` excludes, seen in the file listing) and never open them.

- **Launch entries.** List the entries that start this App and ask the user which is the default. Exclude none by its name: names mislead, and the user's choice is the only filter. Other entries stay available for a feature that needs their fixture data.
- **Surface and harness.** Web UI, CLI or service, and the repo's own drive harness (Playwright, Cypress, scripts) if any.
- **Isolation.** Whether two instances can run side by side (ports, data folders, profiles), and how a drive gets its own.
- **Test credentials.** The seed, fixture or example config that holds them.
- **Shell.** The shell the repo's scripts already use.
- **Features.** 3 to 5 user-facing features to seed, from routes, commands, menus and docs.

Done when every bullet has an answer from the repo or the user.

### 3. Write

Write the Verify skill from [VERIFY-SKILL.md](VERIFY-SKILL.md), with no placeholder left, the Codex stub, the index without a `Synced:` line, and one feature file per seeded feature, each ending in a proof step.

### 4. Prove

Drive by the Verify skill you just wrote: its launch, Doctor, proof standards, isolation, scaffolding, secrets, evidence and cleanup rules bind this run. Evidence goes to `.scratch/verify-follow-ups/evidence/<app>/`, replacing what a previous run left there, with a `.gitignore` containing `*` inside.

1. **Launch** your own instance from the default entry. When the App does not start, stop: run cleanup, edit no product file, and end `blocked` with the failure.
2. **Doctor** before the first drive. It must pass on your instance.
3. **Drive** every seeded feature end to end, in order, capturing evidence. After a failed drive, run the Doctor, fix the recipe and retry once. A feature still failing loses its file and its index line; record the concrete prerequisite and the route tried. A product gap found on the way is filed the way upkeep files one ([UPKEEP.md](UPKEEP.md#product-gaps)).
4. **Cleanup** by the Verify skill, on every exit path, `blocked` included. Then confirm the evidence is still there and the Cleanup scans find no `verify-scaffolding: <app>` marker outside the Verify skill folder.
5. **Doctor against the stopped App.** It must fail. When it passes, fix the Doctor and run it against the stopped App once more; still passing ends `blocked`.
6. **Sync.** Only when at least one feature survived and the Doctor was seen failing, write `Synced: <sha>` in the index with the `HEAD` commit. With no surviving feature, keep the Verify skill with an empty Feature map and end `blocked`.

Done when every seeded feature is proven or dropped with its reason, nothing the run started is still running, and the outcome is `created` (synced) or `blocked`.

### 5. Report

- outcome: `created` or `blocked`, with the reason for `blocked`
- the App name and the entries it groups
- every file written or changed, uncommitted, for the user to review and commit
- each proven feature, and each dropped one with its prerequisite and route tried
- product gaps, filed or listed
- the evidence folder
- each other candidate App with its command: `/starterkit:setup-verify <app>` (Codex: `$starterkit:setup-verify <app>`)

Done when the report covers every item above, with `none` written for an empty one.
