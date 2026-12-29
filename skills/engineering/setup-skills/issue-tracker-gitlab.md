# Issue tracker: GitLab

Issues for this repo live as GitLab issues. Specs are files in `docs/specs/` (see `context-docs.md`); an issue only links to its spec. Use the [`glab`](https://gitlab.com/gitlab-org/cli) CLI for all operations.

## Conventions

- **Create an issue**: `glab issue create --title "..." --description "..."`. Use a heredoc for multi-line descriptions. Pass `--description -` to open an editor.
- **Read an issue**: `glab issue view <number> --comments`. Use `-F json` for machine-readable output.
- **List issues**: `glab issue list -O json` with appropriate `--label` filters.
- **Comment on an issue**: `glab issue note <number> --message "..."`. GitLab calls comments "notes".
- **Apply / remove labels**: `glab issue update <number> --label "..."` / `--unlabel "..."`. Multiple labels can be comma-separated or by repeating the flag.
- **Close**: `glab issue close <number>`. `glab issue close` does not accept a closing comment, so post the explanation first with `glab issue note <number> --message "..."`, then close.
- **Merge requests**: GitLab calls PRs "merge requests". Use `glab mr create`, `glab mr view`, `glab mr note`, etc., the same shape as `gh pr ...` with `mr` in place of `pr` and `note`/`--message` in place of `comment`/`--body`.

Infer the repo from `git remote -v`; `glab` does this automatically when run inside a clone.

## Merge requests as a triage surface

**MRs as a request surface: no.** _(Set to `yes` if this repo treats external merge requests as feature requests; `/triage` reads this flag.)_

When set to `yes`, MRs run through the same labels and states as issues, using the `glab mr` equivalents:

- **Read an MR**: `glab mr view <number> --comments` and `glab mr diff <number>` for the diff.
- **List external MRs for triage**: `glab mr list -F json`, then keep only MRs whose author is not a project member/owner (a contributor's MR, not a maintainer's in-flight work).
- **Comment / label / close**: `glab mr note`, `glab mr update --label`/`--unlabel`, `glab mr close`.

Unlike GitHub, GitLab numbers issues and MRs separately, so `#42` is unambiguous once you know which surface the maintainer means.

## Ticket template

A ticket body holds the sections below. A `**Scratch:**` line opens the body, above every section and outside `## Run`, followed by a `**Spec:**` line when the ticket comes from a spec, then the `**Needs you:**` field. A `## Run` section carries the Run metadata; no label does.

```markdown
**Scratch:** .scratch/<effort>/
**Spec:** `docs/specs/NNNN-<slug>.md`
**Needs you:** none, or a list with one item per need

## What to build

...

## Acceptance criteria

- [ ] ...

## Run

- Model tier: standard
- Where: cli
- Constraints: (optional)
- Prerequisite: yes (only when it applies)
- Verify: how to check the work
```

Model tier is `light`, `standard`, `heavy` or `exacting`; it sets the model and effort. Where is `desktop`, `cli` or `cloud`. No model names.

`Needs you` says what the work needs from the user, on every new ticket. Write `none` only after reading the criteria, Constraints and Verify steps. Otherwise list one item per need, such as `- **Input**, before the build: the footer's exact text. Independent judgment: no.` An item gives the kind (Input, Approval with a cap, Verdict or Act only the user can perform), when, any written condition, what to give or do, and whether the user must judge independently. A cap names its amount, unit and scope. End each Verify step a need affects with `(needs you: <what to do>)`, after any `Cases:` list and with nothing behind it. A missing field means that nobody has checked.

## When a skill says "publish to the issue tracker"

Create a GitLab issue.

## When a skill says "fetch the relevant ticket"

Run `glab issue view <number> --comments`.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a single issue with **child** issues as tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding the Notes / Decisions-so-far / Fog body, with `**Scratch:** .scratch/<effort>/` as the first line of its body, above `## Destination`. `glab issue create --label wayfinder:map`. (On GitLab tiers with native epics, an epic may hold the map instead; a labelled issue works everywhere.)
- **Child ticket**: an issue carrying `Part of #<map>` at the top of its description and labels `wayfinder:<type>` (`research`/`prototype`/`interview`/`task`). The description carries a `Model tier:` line under the type, with a `Scratch:` line and a `**Needs you:**` field beside it. Once claimed, the ticket is assigned to the driving dev.
- **Blocking**: GitLab's **native blocking link**, the canonical, UI-visible representation. Add it with the `/blocked_by #<n>` quick action, posted as a note (`glab issue note <child> --message "/blocked_by #<blocker>"`). Native blocking links are a Premium/Ultimate feature; on the free tier (or where unavailable) fall back to a `Blocked by: #<n>, #<n>` line at the top of the description. A ticket is unblocked when every blocker is closed.
- **Frontier query**: `glab issue list -O json` scoped to the map's children, drop any with an open blocker: a native `blocked_by` link to an open issue (`glab api projects/:id/issues/<child-iid>/links`), or an open issue in the `Blocked by` line, or an assignee; first in map order wins.
- **Claim**: `glab issue update <n> --assignee @me`, the session's first write.
- **Resolve**: `glab issue note <n> --message "<answer>"`, then `glab issue close <n>`, then append a context pointer (gist + link) to the map's Decisions-so-far.
