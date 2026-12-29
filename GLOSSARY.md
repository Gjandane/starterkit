# Starterkit

A collection of agent skills (slash commands and behaviors) loaded by Claude Code. Skills are organized into buckets and consumed by per-repo configuration emitted by `/setup-skills`.

## Language

**Issue tracker**:
The tool that hosts a repo's issues: GitHub Issues, Linear, a local `.scratch/` markdown convention, or similar. Skills like `to-tickets`, `to-spec`, and `triage` read from and write to it.
_Avoid_: backlog manager, backlog backend, issue host

**Issue**:
A single tracked unit of work inside an **Issue tracker**: a bug, task, spec, or slice produced by `to-tickets`.
_Avoid_: ticket (use only when quoting external systems that call them tickets, or for a **Decision ticket** or **Standalone interview ticket**, see below)

**Decision ticket**:
A `wayfinder` unit: a child **Issue** of a `wayfinder:map` holding a *question* whose resolution is a decision, not a slice of a build to execute. The **decision** qualifier is what keeps it distinct from an implementation ticket; `wayfinder` introduces the term, then uses "ticket".

**Standalone interview ticket**:
A brainstorm **Issue** for one postponed question or linked questions the user can settle together without a Wayfinder map.

**Hard constraint**:
An explicit user rule that applies to future brainstorms within its stated scope until the user changes it. It can cover a single screen or the whole project.

**Independent review**:
A separate review in which the reviewer gives a recommendation and a reason before seeing brainstorm's preferred answer or any earlier votes.

**Feature group**:
One or more brainstorm picks the user wants to plan together in one spec because they serve the same user outcome.

**Triage role**:
A canonical state-machine label applied to an **Issue** during triage (e.g. `needs-triage`, `ready-for-afk`). Each role maps to a real label string in the **Issue tracker** via `docs/agents/triage-labels.md`.

**Learning objective**:
What a learner should be able to explain or do after studying part of a topic.

**Mastery**:
For one **Learning objective**, the ability to explain the idea in your own words, apply it to an unfamiliar case and justify the result, all without notes. Retention measures how much of that ability lasts.

**House style**:
A learner's reusable drawing and lettering principles for sketchnotes. Each page has its own composition and drawings for the subject it explains.

**Look**:
How a sketchnote is drawn: its palette, lettering, ink, shadows, arrows and cue treatment. A page's layout is its structure, which is not part of the Look.

## Relationships

- An **Issue tracker** holds many **Issues**
- An **Issue** carries one **Triage role** at a time
- A **Decision ticket** is an **Issue** (a child of a `wayfinder:map`)
- In a sketchnote set, one **Issue** covers one **Learning objective**. The objective may span several pages.

## Flagged ambiguities

- "backlog" was previously used to mean both the *tool* hosting issues and the *body of work* inside it. Resolved: the tool is the **Issue tracker**; "backlog" is no longer used as a domain term.
- "backlog backend" / "backlog manager". Resolved: collapsed into **Issue tracker**.
