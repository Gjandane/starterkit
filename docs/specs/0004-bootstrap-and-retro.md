Status: shipped

# Architecture docs and cross-session retrospectives

## Problem Statement

A developer starting the second feature in a repo can find that the first ship produced no Architecture doc. In an older repo, bootstrap can draft a map that omits shipped specs or resume from reports that predate a source change. Either leaves the next interview with an incomplete account of the module it will change.

A build can span several sessions. Today retro can review one session and rank improvements. If two sessions repeat a mistake and a third fixes it locally, the developer still has to assemble the evidence, determine what the fix covers and carry a reusable change into the next project.

## Solution

Use bootstrap to fill gaps in a repo's configured Context docs. Let ship create the first map and keep it accurate as interfaces and flows change. A fresh session should be able to start with a module name and find its code, specs and governing decisions.

Let the user run retro at the end of any session or select earlier builds from a fresh chat. For several builds, one orchestrator combines parallel reviews into a cited report. The user chooses which fixes to apply and where they belong. Verify a shared fix by exercising the original case in a fresh project.

## User Stories

1. As a developer shipping a first feature, I want to approve its map with the ship plan so the next feature interview can use it.
2. As a maintainer resuming bootstrap, I want it to detect local edits and files created during the pause so I can approve a current draft safely.
3. As a maintainer of several contexts, I want bootstrap to fill each actual gap so a missing Billing map leaves Orders intact.
4. As a developer working on Billing, I want guide and interview to find the spec and decision that explain its interface.
5. As a developer shipping a small change without an **Issue**, I want to identify its commit or diff so the next session sees the renamed export.
6. As a developer ending a session, I want to review it immediately so I can act on its findings before leaving.
7. As a developer returning later, I want to select an earlier build so I can review it after ship cleans Scratch.
8. As a build lead, I want to select several sessions and see which ones support each finding, where they disagree and what a later fix already covers.
9. As a maintainer accepting a fix, I want the agent to apply it at its source or leave a reproducible **Issue** with its owner.
10. As a developer starting another project, I want the updated workflow to catch the mistake without adding instructions to every session.

## Implementation Decisions

### Creating and maintaining the map

- **Setup and bootstrap.** Use the configured context layout for both routing and inventory. Check each context's map and glossary, the applicable decision records, and the shared Spec index. Rebuild a missing index from existing numbered specs. A reviewed outcome of zero qualifying ADRs counts as complete on rerun.
- **Bootstrap resume.** Check the evidence behind saved reports against current source, including uncommitted changes. Reuse unaffected reports. Rescan affected modules and refresh the drafts that use them. Approval applies to the draft the user saw. Recheck destinations before writing and create only missing files. Preserve a file that appeared during the pause or at write time.
- **Links and discovery.** In a new map, link each module to its verified specs and applicable ADRs, including decisions approved during bootstrap. For an existing map, report the specific missing links and offer reconciliation through ship. Guide and interview follow the affected module's links.
- **Ship.** On the first ship, offer to create the missing Architecture doc from working code in bootstrap's format. Include it in the existing ship approval. On later ships, use Build notes and inspect the affected diff wherever the notes and filenames leave a question. Update the affected interfaces, dependencies, flows and links. Accept a user-identified commit or diff for ticketless work with no Scratch folder.
- **Decision conflicts.** Preserve the historical ADR when the code contradicts it. If the user accepts the mismatch for follow-up, record the conflicting code and decision in the owning **Issue tracker** before effort cleanup.

### Reviewing sessions and applying fixes

- **Session selection.** With no argument, retro reviews the current session. A fresh session accepts one or several explicit references. The user can supply a Claude session ID, a Codex chat link or ID, or a transcript. Resolve ambiguous titles with the user. Review only the selected builds. Name unavailable sessions and leave their behavior unknown.
- **Evidence.** Use the session record to establish what the agent did. Commits and surviving tracker notes can corroborate an outcome after ship removes Scratch. For several sessions, one orchestrator assigns one read-only reviewer per available session in parallel. Each returns the observed action, consequence, source location and any fix it saw.
- **Report.** Rank findings by severity. Merge repeated observations into one finding and retain each citation. Verify the scope of any later fix. Credit a local repair and identify any remaining shared work. For conflicting accounts, cite both and name the evidence that would settle the disagreement.
- **Workflow entry points.** Guide explains all three modes. Builder offers an optional current-session retro. Builder-spec lists selectable build references. Rundown shows how to review those builds later. Ship preserves accepted pending findings in the owning tracker before cleanup. Other recommendations can stay in the report.
- **Ownership.** Retro proposes a destination. The user selects the fix to apply. Keep a repo-specific lesson local, place a reusable workflow change in the owning skill, and change a generated default in its setup template. For a mechanical mistake, wire a deterministic check into the relevant workflow.
- **Handoff and inheritance.** The agent applies the accepted fix at the selected source when available. Otherwise, record the evidence, destination and reproduction case in the owner's tracker outside the effort being cleaned. For a shared fix, load the updated plugin in a fresh project and exercise the case there. Keep the lesson out of always-loaded agent files.

## Testing Decisions

Drive the normal skill commands in fixture projects. The existing skill driver and small-app walkthrough provide prior art for running one turn at a time, resuming and checking what a fresh session can discover. Judge the resulting files, answers and cited evidence. These seven cases define acceptance.

1. **First ship through ticketless rename.** Ship Billing's first feature and approve its map. Ask a fresh interview for Billing's public export and shipped spec. Add a cross-module call through an **Issue** and ship it. Check the dependency and flow. Rename the export in place without an **Issue** or Scratch folder, identify its commit to ship, and check that another fresh interview returns the new name.
2. **Interrupted bootstrap.** Pause before approval, edit one module without committing and create the previously missing index. Resume. Check that the revised draft reflects the edit, unaffected reports are reused, approval is requested again and the live index stays byte-identical.
3. **Completion across contexts.** In a Billing and Orders fixture, remove only Billing's map. Bootstrap fills that gap and preserves Orders. In an index-only variant, check that all existing numbered specs appear in the rebuilt index. Decline all candidate ADRs and rerun. Setup and bootstrap recognize the reviewed outcome as complete.
4. **Discovery and reconciliation.** Give Billing a shipped spec and approve a new ADR that governs it. Ask guide and a fresh interview about Billing alone. Both find the module, spec and decision. Repeat with an existing map missing the links. Bootstrap identifies them and ship offers the exact repair for approval. Introduce a code contradiction and accept follow-up. The historical ADR survives and the tracker record links both sides.
5. **Current or one referenced session.** Run retro at the end of a build and check that its findings cite that session. Ship and clean Scratch. From a fresh chat, review the single earlier build using the supported host reference or a supplied transcript. Check the cited source. Give an ambiguous title and verify that the user chooses the build.
6. **Several selected sessions.** A and B repeat a mistake. C repairs it locally. From D select A, B and C. The parallel reviewers' evidence yields one finding citing A and B, crediting C and identifying the remaining shared fix. Repeat with B unavailable and with conflicting accounts. The report names the gap or disagreement and what conclusions the evidence supports.
7. **Inheritance and durable follow-up.** Accept a reusable mechanical fix and apply the check at its shared source. Load the updated plugin in a fresh project, reproduce the original mistake and verify the normal workflow catches it. Compare `AGENTS.md` and `CLAUDE.md` before and after to confirm the lesson added no prose. In the unavailable-source variant, ship the original effort and retrieve the accepted finding, evidence, destination and reproduction case from the owner's tracker after cleanup.

## Out of Scope

The interview parked no items.

## Further Notes

The bootstrap audit supplies a regression example for the resume case. A saved draft index was empty while the live index listed three shipped specs. The audit observed no overwrite.
