---
name: rundown
description: "Use when asked for the next ticket prompt, a fresh-session handoff for a planned ticket, or a refreshed effort checklist. Rebuilds from ticket status and effort records and prints the next step."
argument-hint: "[effort path, e.g. .scratch/<effort>]"
---

# Rundown

Turn the effort's tickets into `.scratch/<effort>/rundown.md`: a checklist of commands in run order, start to finish, that the user pastes one step or one wave at a time. Mechanical work. Tickets in, file out. Pick no tier, give no advice.

A refresh rebuilds the whole file. A handoff reads the existing file first. A box the user ticked by hand is overwritten.

## Process

### 1. Pick the effort

**Single-ticket handoff.** When asked for the next ticket prompt or to pass a planned ticket to a fresh session, use its complete Builder command from the current rundown. Check readiness against the ticket and blockers first. On a local tracker run `python <rundown folder>/handoff.py <ticket path>` from Workspace. Use its output verbatim as the prompt, with model, effort and workspace set outside the prompt. If missing or stale, rebuild from the effort first. On a real tracker copy the corresponding command block. Preserve any extra user limits alongside the command. Return the prompt and stop. Launch only when requested.

For a rebuild, choose the entry path from what the user asked this turn:

- **Requested.** The user asked for the rundown, by typing `/rundown` or in words. Take the effort path from the user. Without one, list the folders in `.scratch/`, leaving out every `*-follow-ups/` folder: one folder is the effort, several means ask which, none means tell the user to run `/interview-with-docs` first. Create or overwrite its `rundown.md`, including a hand-written file.
- **Guarded.** Every other load, including a chain after a ticket change, follows these guards in order. Ask nothing; on any failed guard, skip silently and return to the caller without writing a file or printing a next step.
  1. Take the changed ticket supplied by the caller. Read its `**Scratch:**` line as the effort's folder. With no pointer, a local ticket uses the effort folder containing its `issues/` folder; a real-tracker ticket is skipped. Use these exact pointers, never a search of issue text.
  2. Open only that effort's existing `rundown.md`. Its first line must be `# Rundown: <effort>` and the next line must start with `Harness:`. Leave a missing file or any other shape alone.
  3. Read the `Source:` line immediately below `Harness:`. It must name a readable issues folder on a local tracker or a parent issue or spec reference on a real tracker. Use that source for the tickets in step 2. A missing, ambiguous or unreadable source is a failed guard.

The guarded path updates only this file. Keep the refreshed file uncommitted. On a real tracker it stays local; post nothing.

### Continue after selection

For a requested rebuild or after every guard passes, read [Rebuild the checklist](REBUILD.md) and complete steps 2 to 5. Both paths produce the same header, Order block, boxes and next step from fresh records.

- For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#handoff), track agent checks and release approval separately. Keep optional design feedback off the critical path.
