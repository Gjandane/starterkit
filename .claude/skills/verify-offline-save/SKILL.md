---
name: verify-offline-save
description: "Check, prove or demo a change in the running offline-save address book, including the local /slow and /fixed browser pages and their saved files. Use when a Verify step cites a feature here."
---

# Verify offline-save

Fieldbook lets a user edit fictional phone numbers in two offline address books. Follow these rules with the recipes in `features/`.

## Launch

- Source folder: `scripts/fixtures/offline-save` under improvement-starterkit. Run repo commands from improvement-starterkit.
- In Git Bash run `bash scripts/seed-fixture.sh offline-save "$(mktemp -d)"` twice. Record both printed folders. Use only these disposable projects outside the repo. Run `node --test` in each.
- Default: run `node server.js` in each seeded folder with PORT unset or zero. Record the process handles, PIDs and URLs. The equivalent package start script is the only other entry. Launch only named entries.
- Ready when both printed loopback URLs show 50 contacts and an enabled Phone field. Use the first project for edits and the second as an untouched control. Each server chooses its own port and owns separate data/slow and data/fixed folders.

## Doctor

Before driving and after any failed drive, check read-only. Stop until all checks pass.

- The recorded Node process is alive and owns the listener on the printed port. Compare its PID with the listener using psutil or Get-NetTCPConnection.
- Compare the seeded server.js, book.js, package.json and index.html byte for byte with source. GET both printed URLs and match each body to index.html.
- Append /contacts to each URL. Require HTTP 200 and all 50 records equal to the numbered files in that version's data folder.
- No authentication.

## Drive

Use Playwright with Chromium and a new browser context, then the available browser if needed. No bundled browser helper. Git Bash runs seed commands. Use the printed origins for all relative URLs. Drive controls by role and accessible name. Page scripts may only read state.

Before screenshots or frame checks, confirm `document.visibilityState` is visible. If hidden throughout, keep text evidence and mark the visual check unchecked.

## Proof standards

Use the real UI. Capture actions, results and disk effects. Check actual effects even in test mode. Follow only the written steps. If another action is necessary, correct the draft and replay it before indexing. Keep only proven recipes. Separate the server duration, browser acknowledgement and next accepted input. Report the simulated delay and observed timings separately.

## Isolation

Start fresh instances for each drive. Ask before using any existing instance. Keep the control unchanged. Both versions use the same 50 ms simulated cost per file.

## Secrets

No credentials or ignored credential paths identified. Use only fictional seed data. Never open credential files, environment files or real contacts.

## Scaffolding

Mark additions outside this folder and evidence with `verify-scaffolding: offline-save` in a comment or filename. Never change tracked product files during a drive.

## Evidence

For ticket work use `.scratch/effort-name/evidence/` under the ticket's actual effort. Otherwise replace only this app's previous evidence in `.scratch/verify-follow-ups/evidence/offline-save/`. Put a .gitignore containing only * in each evidence folder.

## Cleanup

On every exit close the disposable context to clear storage on both origins. Stop only recorded processes by handle and remove both disposable projects. Keep evidence and verify it exists. Run both scans from the plugin directory and remove marked scaffolding outside this skill. They skip ignored secrets.

```sh
git grep -l --untracked "verify-scaffolding: offline-save"
git ls-files -co --exclude-standard "*verify-scaffolding*"
```

## Feature map

[features/README.md](features/README.md) lists proven recipes. Only setup-verify writes this folder. Report stale recipes by name and request `/starterkit:setup-verify` or `$starterkit:setup-verify` in Codex.
