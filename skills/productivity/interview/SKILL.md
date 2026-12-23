---
name: interview
description: Interview the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'interview' trigger phrases.
---

Inside a repo, start with the Orient step unless the invoking skill says to skip it: read [ORIENT.md](./ORIENT.md) and follow it before round 1.

When resuming a Feature group, open the reply with `Resuming <active group>. Next available group: <name or none>.` Then ask the saved pending round. The user may answer it or switch to the named group.

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round. A Feature group's round 1 is the exception: it asks only the items on the Opening's Uncertain line ([Opening](INTERVIEW-LOG.md#group-log)), and every other question waits as a held question for round 2.

For a [stakeholder audit](../../engineering/wayfinder/STAKEHOLDER-AUDIT.md#decision), settle who acts and what they can decide. Offer wording or visual choices inline in chat. Respect any reserved opening round.

## Question format

Write each question so the user can answer it without asking for context. One context line per question, in Simplified Technical English (short sentences, one idea each, active voice). Put glossary terms in **bold**, spelled as in `GLOSSARY.md`.

Use the default shape, about 4 lines. Word the question so "yes" accepts the recommendation:

```
❓ **Q1** - **<title>**
Why now: <one line: what makes this decision necessary>
<yes/no question>

➡️ Yes. <one-line reason>
```

Switch to lettered options only when there are three or more real choices, 5 to 6 lines. Each option says what it leads to. Mark the recommendation with ⭐, and "yes" takes it:

```
❓ **Q1** - **<title>**
Context: <one line>

a) <option> → <what it leads to> ⭐
b) <option> → <what it leads to>
c) <option> → <what it leads to>
```

Separate questions with `---`.

Ask a possible **Prerequisite** as a normal question in either shape, so the user decides it.

Accept shorthand answers: "1 yes 2a 3b", "yes to all". After the last question, end the round with one line that says so, for example: "Answer in shorthand: `1 yes 2a 3b` or `yes to all`."

Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Every drafted wording and the closing summary agrees with every earlier answer in the session. Before you put one to the user, check it against those answers, for example a rule sentence that quietly widens a scope an earlier answer limited. A clash is an open decision: raise it as a question in that same round, citing the earlier answer.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent to find it; don't ask the user for anything you could look up yourself. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now. A fact a short script settles is probed, not asked: run the smallest script in the effort folder and record `<script path>: <output>` in Facts found. The _decisions_ are the user's: put each to them and wait.

When a decision needs a quick throwaway to judge, suggest `/prototype`.

A question that needs a decision another Feature group has not settled is a **waiting question**. Record it, name the group it waits on and ask the rest of the frontier. For a multi-session decision or a linked Decision ticket, follow the log's [Wayfinder offer](INTERVIEW-LOG.md#wayfinder-offer).

## Interview log

Keep an Interview log unless the invoking skill says to write none. It holds the current state, so a new session can resume from the file alone. Read [INTERVIEW-LOG.md](./INTERVIEW-LOG.md) before round 1, or when given a log path to resume. The Orient step creates the log; outside a repo, create it at the start of round 1. It covers the format, when to save, and where deferred decisions and off-topic ideas go.

## Docs as you go

Skip this section when the invoking skill says to write no Context docs. Otherwise, load the `domain-modeling` skill. When an answer settles a decision that is hard to reverse, surprising without context and a real trade-off, write the ADR right then. When an answer resolves a term, add it to the glossary right then.

## Done

When no questions remain, summarize the settled choices and ask for confirmation in a separate round. A "yes to all" on the last design questions settles only those questions. Include any decision to skip the spec and build in the summary. With a log, [save the confirmation question](INTERVIEW-LOG.md#saving) before asking. Stop for the reply, including when another skill called this interview.

If the user corrects the summary, reopen the affected questions and confirm again after settling them. Only after the user confirms:

1. With a log, run `python <interview folder>/confirm.py <log> --confirm Q<n>` using the saved question number. [The script](confirm.py) closes the log only from that pending round. On failure, inspect the log and resume the outstanding round.
2. For each pick in the finished Feature group, replace its bucket tag with `[interviewed]` in the linked ideas file. An older `[picked, interviewed]` tag also means the interview finished. Keep the rest of each line and clear that group's open questions in the map.

Act on the result only after both steps.

When only waiting questions remain, ask the user to confirm everything else instead. After they confirm, set `Status:` to `waiting`, keep the waiting questions in the log and in the map's open questions, and leave the picks `picked`. Tell the user that `/to-spec` can draft the spec now, and that resuming this group once the upstream group settles finishes the interview. Make no discovery-pass offer on this path; it waits for the `done` close.

Hand off to spec after `interview-with-docs`, or after a direct `interview` when the user plans to write a spec from the saved log. Other callers resume their own workflow. At the spec handoff, offer one discovery pass when an answer or parked idea revealed a specific **unexplored need** that no pick or decision covers and the log has no `Discovery pass:` line:

1. Add `Discovery pass: <need>` under `Status:` and save the log.
2. Name the need in one line and offer one discovery pass with the command `/starterkit:brainstorm <log path> <need>` (Codex: `$starterkit:brainstorm` with the same arguments).
3. Also give the `to-spec` command with the log path, for passing on the offer.

Otherwise give only the `to-spec` command with the log path: `/starterkit:to-spec <log path>` (Codex: `$starterkit:to-spec`), and end the reply on it. When the user asks to review how the decisions work together, give `/starterkit:brainstorm <log path>` instead: it audits the finished log and leaves it untouched.
