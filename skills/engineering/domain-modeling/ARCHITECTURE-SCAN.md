# Architecture Scan

How to draft an Architecture doc from code, in three steps: scan, flows, draft. A fourth section, Links, decides each Module's `Specs:` and `ADRs:` lines and checks an existing doc for missing ones. Both writers of the doc (`bootstrap-context`, and `ship` for a repo's first doc) draft by this procedure. The caller brings a confirmed Module list grouped into sections, any hints to check against the code, and the value for `Last updated:`. It decides where each report is kept.

Each sub-agent tier maps to a model and effort by the tier table in `docs/agents/model-tiers.md` at the git root. With no table, sub-agents inherit the current model and effort; say so once.

## 1. Scan

Dispatch one read-only sub-agent per section at tier `light`, with the Module brief below and the caller's hints for those Modules. Without sub-agents, scan the sections yourself one at a time. Done when every section has a report.

### Module brief

Read-only. Read only the paths of the Modules in your section. Return, per Module:

- the six fields of the Architecture doc's Module section, one line each, `none` written out: `Does`, `Lives in`, `Interface` (entry file and its main exports), `Uses` (other Modules), `ADRs` (existing ADRs that cover it, else `none`), `Specs` (`none`; Links fills it)
- external services it calls (APIs, databases, queues)
- candidate glossary terms: domain words that recur in names and types, each with one line on what it seems to mean
- unexplained decisions: choices the code makes that a reader would question, each with path and one line
- hint conflicts: each hint you were given about these Modules that the code contradicts, with path

No file dumps. At most 40 lines per Module.

## 2. Flows

From the reports, pick 2 to 5 candidate flows: the paths a request, job or call takes across Modules. Dispatch one read-only sub-agent at tier `standard` with the candidates and the Module list, to trace them. Without sub-agents, trace them yourself. The trace returns each flow as numbered steps naming Module and file, and any candidate it could not trace. A library with no runtime flow skips this step and drafts `## Public API` instead.

## 3. Draft

Write the Architecture doc in the [ARCHITECTURE-FORMAT.md](./ARCHITECTURE-FORMAT.md) shape, with the optional sections for the kind of repo:

- `## Shape` and `## Modules` from the reports, `## Flows` from the trace.
- Every `Specs:` and `ADRs:` line from Links, `Last updated:` from the caller.
- `## Rules across modules` holds only rules backed by an ADR or stated by the user, else `none yet`.
- Count the lines against the format's limit and group small Modules past it.

Done when every Module on the list has its six fields filled.

## 4. Links

Decides which specs and ADRs a Module's `Specs:` and `ADRs:` lines list. Read specs and ADRs by their text; read no Module code beyond its Interface file. Never link by topic alone.

A **spec link** is verified when all hold:

- the spec's `Status:` is `shipped`
- its text names the Module: the Module's name, its `Lives in` path, or an export from its Interface line
- when it names an export, that export is in the Interface file now

An **ADR link** applies when the ADR's text names the Module, its `Lives in` path or one of its exports. An ADR draft approved in the same run counts: link it by its destination path, the same way.

Write each link as the format says (number and title, path). A Module with none writes `none`.

**Link check**, for an existing Architecture doc: for each Module, compute the links above and compare them with its `Specs:` and `ADRs:` lines. Each link computed and absent is **missing**. Return the missing links as one line each: `<Module>, <field>, <target>`. Links already on the line stay, and the check removes nothing.
