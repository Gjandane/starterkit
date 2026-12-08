# Feature example

One feature file of a Feature map, for an invented App `tracker` (a project tracker with a web UI and an API). Every feature file has the same four sections; the last drive step is the proof.

````markdown
# Archive a project

A user archives a finished project so it leaves the active list, and can still find it under Archived.

## Sub-features

- `archive-from-menu`: archive from the project's own menu.
- `archive-bulk`: archive several projects from the list at once.
- `archived-filter`: show archived projects in the list.

## How a user reaches it

- On `/projects`, open a project, then its `Project actions` menu.
- On `/projects`, tick several rows, then the `Archive selected` button.
- On `/projects`, the `Show` filter set to `Archived`.

## How to drive it

Launch entry: `tracker-demo`, not the default: archiving needs the demo projects its fixture data seeds. The Doctor passes before the first step.

1. **Open the project.** Go to `http://localhost:5180/projects`. Choose the link named `Garden shed plans`. The heading `Garden shed plans` appears.
2. **Archive it.** Choose the button named `Project actions`, then the menu item named `Archive`. A dialog named `Archive project?` appears; choose its button named `Archive`. A status named `Project archived` appears.
3. **Leaves the active list.** Go to `http://localhost:5180/projects`. No link named `Garden shed plans` is in the list.
4. **Bulk archive.** Tick the checkboxes named `Select Kitchen tiles` and `Select Fence repair`, then choose the button named `Archive selected`. Neither link remains in the list.
5. **Proof.** Set the combobox named `Show` to `Archived`. The list holds links named `Garden shed plans`, `Kitchen tiles` and `Fence repair`. `GET http://localhost:5181/api/projects?archived=true` returns those three titles. Save a screenshot of the list and the response body to the evidence folder.

## Gotchas

- The `Archive` menu item is disabled while the project has open tasks; `Garden shed plans` has none in the demo data.
- The status disappears after three seconds. Assert the list and the API, not the status.
- The demo data reseeds on each launch, so a fresh instance needs no unarchive step in cleanup.
````
