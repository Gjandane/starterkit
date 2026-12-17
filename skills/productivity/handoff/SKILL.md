---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

Write a handoff document summarising the current conversation so a fresh agent can continue the work. Save to the temporary directory of the user's OS (`$TMPDIR`, else `/tmp`; `%TEMP%` on Windows) - not the current workspace.

Include a "suggested skills" section in the document, naming which skills the next agent should load.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

For a [stakeholder audit](../../engineering/wayfinder/STAKEHOLDER-AUDIT.md#handoff), point the next session at the current decision record and report the verified stage, any stale files and the next unresolved check.

Record where the work sits: branch, HEAD, and the uncommitted files, with a warning that uncommitted files exist only in this checkout. Read git state; never commit or stage.

Mark each result as verified (a command or check was run and its output seen) or only claimed. End the document with a pickup line for the next agent: trust the trail, redo nothing finished, re-check claimed-only results on the artifact first.

Redact any sensitive information, such as API keys, passwords, or personally identifiable information.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
