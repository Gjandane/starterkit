# Check a reply before launch

1. Separate corrections, answers and Grant acceptance even in one message. Apply corrections first by the builder's correction step. Put only the revised request or reading in the field. Keep the user's words, values and approvals private. “Go” alone skips optional input and allows no spending or installation. Silence supplies nothing. Only Autopilot needs a Grant. Keep [installation approval](builder/PLAYWRIGHT.md#installation) separate from Issue answers.
2. Compare the user's own words and supplied files with **each** current request. Check every part, including timing, file readability and the required format. Respect a freeze or a later judgment. For a cap require explicit approval, maximum, unit and scope including retries. Treat one ceiling shared across Issues as one answer. Never infer missing details, approval, a higher limit or a verdict. For paid work follow [Paid operations](#paid-operations).
3. Store supplied answers by the commands below. Include every matching request ID, including repeated Verify pointers and related Issues, only where this answer satisfies the same need. Split a partially covered set. Keep skipped requests open. For incomplete input ask once for all missing details together. On the next reply compare the combined input again. Save what remains incomplete without asking again. A missing answer or file keeps that work and dependents waiting. Start independent work as soon as authorized. A “go” with a partial reply still accepts the Grant.
4. Recheck the resulting holds before launching or resuming. Give each implementer only its private record paths. A marker alone grants nothing. A later Desktop action allows independent work but holds completion and dependents. Only the user's report of that action on the tested checkout and revision can satisfy it. Keep that result separate from early answers, installation approval and unrelated replies. Keep words, files, limits and later replies out of tracked material, including evidence, logs, notes and commit messages. Copy only what the Issue expressly requires in its named deliverable.

## Store and retrieve

Use [autopilot.py](autopilot-builder/scripts/autopilot.py) by quoted absolute path with Python. Use the file tool to write the JSON list outside the checkout, then redirect it on standard input. Delete the temporary input after saving. Never embed user material in a shell command.

- **Autopilot** uses the IDs in `plan`. Run `autopilot.py answer <effort> - < <file>`. Check the updated plan. For `:triage` answers run triage again. This command starts no build and accepts no Grant.
- **Attended** uses `autopilot.py attended <ticket paths...>` for IDs, outstanding requests and saved paths before the first launch and on restart. Select only the open ready tickets of this spec, grouped by Effort. Save with `autopilot.py attended <same paths...> --save < <file>`. For a later decision outside the listed requests use `<ticket filename without .md>:reply`. It lifts no early hold. Commit marked Issues by path on the integration branch. On a real tracker, keep the same records in private run Scratch outside the checkout and post only the marker.

Each entry has `requests` (list of IDs), `words` (the user's exact relevant words) and optionally `files` (list of absolute paths). For a file alone use `"words":""`. Keep original files outside the checkout. Set `complete` to true only after the checks above. For a limit include `cap` with numeric `amount`, `unit` and `scope`. For incomplete input give `missing` instead of `complete`. Act on `Clarify` once. A refusal leaves the request open.

```json
[{"requests":["02-label:1","03-check:1"],"words":"Blue Finch, route N3","complete":true},
 {"requests":["02-label:2"],"words":"Five credits total including retries","complete":true,"cap":{"amount":5,"unit":"credits","scope":"02 including retries"}},
 {"requests":["05-mail:1"],"words":"Juniper","missing":"route code"}]
```

## Paid operations

Use the [private answer commands](#store-and-retrieve) for approvals. Only the starting chat may save a ceiling or increase one, on the user's explicit words naming the new total, unit and scope. Reuse exactly the same unit and scope for every covered Issue and retry, including after a restart. Save an increase against all matching open requests before resuming. Keep the same scope even when some Issues have closed. A retry, a new answer file or “go” adds nothing.

Before **each** paid call, including review fixes, check that the user's approval covers it and determine a guaranteed maximum including fees and automatic retries. Use [autopilot.py](autopilot-builder/scripts/autopilot.py) by absolute path from the Issue's worktree. Run `python "<script>" spend <ticket> <action> --attended < <file>` for `builder-spec`. Omit `--attended` for Autopilot. Use a private temporary JSON object with the approved `unit` and `scope` copied exactly. As with answers, keep it outside the checkout and delete it after use.

1. On restart or doubt, use `balance` to check charges, pending IDs and remaining allowance. Reconcile pending operations with the service first. A balance alone grants no start.
2. For `reserve` add a fresh `operation` ID and numeric `maximum`. This checks and reserves together. Start **once**, only on exit 0 with the matching reservation. Use the ID as the service's idempotency key where supported.
3. For `settle` use the same Issue and ID with numeric `charge` from the final receipt in place of `maximum`. Record zero only for confirmed zero cost. A timeout or missing receipt leaves the reservation outstanding. Check the returned totals. If the request has changed, settle the original operation anyway. A missing remaining amount requires current approval before a new start.

With no matching approval, no bound, insufficient allowance or any error, hold that operation. Ask for the missing bound or explicit scoped total through the builder's user decision path. Continue independent work that fits. If the shared store is unavailable, keep paid work on hold.
