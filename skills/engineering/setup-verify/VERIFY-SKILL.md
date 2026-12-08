# Verify skill template

The three files `setup-verify` writes for one App. Replace every `<...>` with what the run found in this repo: real commands, URLs, paths and checks, no placeholder left. Keep the section headings; drop a bullet only where the template says it may be `none`.

## `.claude/skills/verify-<app>/SKILL.md`

The `description:` names the App and its surface and triggers on requests to check or prove something in the running App.

````markdown
---
name: verify-<app>
description: "Check or prove a change in the running <App>, <surface, e.g. the web UI at http://localhost:5173 and its API>. Use when asked to check, prove or demo something in the running app, or when a Verify step cites one of its feature files."
---

# Verify <App>

<One sentence: what the App is and which surface a user touches.> This file holds the rules for driving the running App; `features/` is the Feature map.

## Launch

- Source folder: `<the folder the App's UI runs from, or the service's folder for an App with no UI>`. `setup-verify` finds this skill by it.
- Default: <the `.claude/launch.json` entry `<name>`, the `run-<name>` skill, or the exact command, which then lives only here>.
- Other entries a feature file may name for its fixture data: <entries, or none>.
- A drive starts only entries this file or a feature file names.
- Ready when: <the signal that a user could start working in the App now>.
- Side by side: <yes, and how a drive gets its own port and data folder | no, and why>.

## Doctor

Read-only. Run it before the first drive and after any failed drive. It passes only when all of these hold:

- process up: <check>
- right build: <check against the source being proven>
- port owned by this run: <check>
- auth valid: <check, or none when the App has no auth>

A failing Doctor stops the drive until it passes.

## Drive

Drive order: <the repo's own harness and how to run it, or none>; then the harness's built-in browser for a web UI, a shell or PTY for a CLI, HTTP for a service.

Browser steps name the URL, the role and the accessible name, never coordinates or a harness command, so each harness drives them with its own browser.

A browser check that needs animation frames or a screenshot needs a visible page: first confirm `document.visibilityState` reads `visible`, since a hidden tab or pane slows or stops frames and a stalled animation then proves nothing. When it stays `hidden`, report that check unchecked, neither passed nor failed, and keep the step's state as text evidence.

Helper scripts: <path and invocation, or none>. A helper exists only for a step that needs more than one command, and runs in <the repo's shell>.

## Proof standards

- Drive the real user path, never an internal setter or a test-only route.
- Prove the action and the state it leaves.
- Check side effects beside what the screen shows: what landed on disk, in the database or in an outbox.
- Observe what a dry-run or test mode actually does; its name proves nothing.
- A recipe is proven only by a drive that takes its written steps and no other action; page script may read state, never act. When a step works only with an extra action, write the user path for it into the step and drive again.
- A recipe not yet proven is a draft. The Feature map holds only proven recipes.

## Isolation

A drive starts and uses its own instance. Drive the user's running instance only after asking them.

## Secrets

Never read: <the secret paths, credential-like names that `.gitignore` excludes>. Test credentials come from <the seed, fixture or example config>.

## Scaffolding

Anything a drive adds outside this folder and the evidence folder carries `verify-scaffolding: <app>`, in a comment or in its file name. Scaffolding adds files and lines; it never edits a tracked product file.

## Evidence

- A drive serving a ticket of an effort: `.scratch/<effort>/evidence/`.
- Every other drive: `.scratch/verify-follow-ups/evidence/<app>/`, replacing that App's previous evidence.

Whoever creates an evidence folder writes a `.gitignore` containing `*` inside it.

## Cleanup

Stop only the processes this run started, each by the ID or handle it recorded at launch. Clear the browser storage the drive wrote on every origin it opened (`localhost` and `127.0.0.1` are two origins). Remove every file and line marked `verify-scaffolding: <app>` outside this folder, found with `git grep -l --untracked "verify-scaffolding: <app>"` for lines and `git ls-files -co --exclude-standard "*verify-scaffolding*"` for file names: both skip git-ignored files, so the secret paths stay unread. Keep the evidence, and confirm it is still there afterwards.

## Feature map

[features/README.md](features/README.md) indexes one file per feature. Each file ends its drive with the proof step. Only `setup-verify` writes this folder: when a change makes a feature file wrong, say which one and tell the user to run `/starterkit:setup-verify` (Codex: `$starterkit:setup-verify`).
````

## `.claude/skills/verify-<app>/features/README.md`

````markdown
# <App> Feature map

Synced: <sha>

- [<Feature>](<feature>.md): <one line on what a user does with it>
````

## `.agents/skills/verify-<app>/SKILL.md`

The Codex stub: the same frontmatter as the Claude copy, then a pointer.

````markdown
---
<the same name and description as .claude/skills/verify-<app>/SKILL.md>
---

Read `.claude/skills/verify-<app>/SKILL.md` and follow it. The Feature map is in `.claude/skills/verify-<app>/features/`.
````
