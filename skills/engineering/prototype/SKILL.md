---
name: prototype
description: Compare wording or visuals in chat, or build a throwaway prototype to answer a design or behaviour question. Use when the user wants to sanity-check whether a state model or logic feels right, explore what a UI should look like, or check how a library, API or tool actually behaves.
---

# Prototype

For a wording or simple visual choice in any project, show two alternatives directly in chat. Keep the facts and limitations fixed. Ask "Which is clearer, A, B or neither?" Record the preference and stop here. The user should be able to choose without opening a file or answering a knowledge question.

For behavior or interaction questions, build throwaway code. The question decides the shape.

For a [stakeholder audit](../wayfinder/STAKEHOLDER-AUDIT.md#trial), show two short alternatives inline in chat when a design choice matters. Ask which is clearer. Agents check accuracy and navigation.

## Pick a branch

Identify which question is being answered, using the user's prompt, the surrounding code, or by asking if the user is around:

- **"Does this logic / state model feel right?"** → [LOGIC.md](LOGIC.md). Build a single shareable HTML file (free-play buttons plus tabbed guided walkthroughs) that pushes the state machine through cases that are hard to reason about on paper, and that a non-developer can drive.
- **"What should this look like?"** → [UI.md](UI.md). Generate several radically different UI variations on a single route, switchable via a URL search param and a floating bottom bar.
- **"Does this library, API or tool actually behave like this?"** → [PROBE.md](PROBE.md). Run the smallest script that exercises the behaviour and record what it prints.

The branches produce very different artifacts, so getting this wrong wastes the whole prototype. If the question is genuinely ambiguous and the user isn't reachable, default to whichever branch better matches the surrounding code (a backend module → logic; a page or component → UI; existing code whose behaviour is in doubt → probe) and state the assumption at the top of the prototype.

## Rules for every branch

1. **Throwaway from day one, and clearly marked as such.** Locate a design prototype close to where it will actually be used (next to the module or page it's prototyping for) so context is obvious, but name it so a casual reader can see it's a prototype, not production. A probe sits in the effort's Scratch folder, or in OS temp outside an effort.
2. **Trivial to run.** A UI prototype or a probe starts from one command: `pnpm <name>`, `python <path>`, `node <path>`, etc. A logic demo is a single HTML file the user double-clicks.
3. **No persistence by default.** State lives in memory. Persistence is the thing the prototype is _checking_, not something it should depend on. If the question explicitly involves a database, hit a scratch DB or a local file with a clear "PROTOTYPE, wipe me" name.
4. **Skip the polish.** No tests, no error handling beyond what makes the prototype _runnable_, no abstractions. The point is to learn something fast.
5. **Surface the state.** After every action (logic), on every variant switch (UI) or on every run (probe), print or render the full relevant state so the user can see what changed.
6. **Capture it when done.** A probe is captured as [PROBE.md](PROBE.md) describes. For logic and UI, fold any validated decision into the real code, then capture the prototype itself as a **primary source**: commit it to a throwaway branch, out of main, and leave a context pointer to that branch on the implementation issue. Capture the answer too (the verdict and the question it settled) in the issue or a commit. The main branch keeps only the validated decision. A brainstorm trial comes before any real code or Issue: keep the prototype at the link the trial saves and record the verdict on the pitch.
