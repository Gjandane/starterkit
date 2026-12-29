---
name: interview
description: Interview the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'interview' trigger phrases.
---

Inside a repo, start with the Orient step unless the invoking skill says to skip it: read [ORIENT.md](./ORIENT.md) and follow it before round 1. An exception in the invoking skill changes only the part it names.

On every start and resume of a logged interview, read the project root `CONSTRAINTS.md` and follow [Project rules](PROJECT-RULES.md) before recommendations. Apply it immediately to each possible or confirmed limit, conflict and pending save, independently of Context docs. Respect chat-only and no-write exceptions.

In a logged interview, follow [Interactive trials](../TRIALS.md) before questions when an experience is unclear, trying an interaction could change the choice or an interactive trial exists. Check new feedback first on every turn and resume, including revisions, switches and skips. Preserve caller restrictions, including chat-only use.

When resuming a Feature group, open the reply with `Resuming <active group>. Next available group: <name or none>.` Ask the [saved round](INTERVIEW-LOG.md#resuming) from that group's log. The user may answer it or switch to the named group.

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**: a round is one message, then the user's reply. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Every other question waits until each decision it depends on has an answer. Each round asks one numbered question from the frontier, unless the user sets another [pace](#pace). For a Feature group, the [Opening](INTERVIEW-LOG.md#group-log) says which questions come next.

For a [stakeholder audit](../../engineering/wayfinder/STAKEHOLDER-AUDIT.md#decision), settle who acts and what they can decide. Offer wording or visual choices inline in chat. Respect any reserved opening round.

## Pace

- **Several at once.** When the user asks for several questions, ask them from the frontier in one round, at the count or pace they named. No answer to one of them may change the choices or the recommendation of another. Test the drafted batch before you send it: take each choice of each question as its answer, and read the other questions again. When a question would then need other choices or another recommendation, or have no point left, ask only one of the two now and the other in a later round. For example, the choice `no membership` leaves no point to `who renews a membership`. When fewer are ready, ask those alone. A request for a batch covers one round. A pace set for the rest of the interview holds until the user changes it.
- **Each reply.** Apply every clear answer once, including one to a question you have not asked yet. Settled decisions push the frontier outward, so recompute it before you choose the next question.
- **Partial reply.** It settles only what it covers. Ask the questions it left open again, together in the next round, each with the same number, letters and recommendation. After that round, go back to one question, or to the pace set for the rest.

## Question format

Write each question so the user can answer it without asking for context. Give it one line of context, in Simplified Technical English (short sentences, one idea each, active voice). Put glossary terms in **bold**, spelled as in `GLOSSARY.md`.

Every question with choices has this exact format, also when the only choices are to do something or leave it:

```
❓ **Q1** - **<title>**
<one line of context>

a) **<headline>**: <short plain explanation>
b) **<headline>**: <short plain explanation>

➡️ b. <one-line reason>
```

Keep each idea’s exact number and name inside its lettered choice and on its visual. The ➡️ line names the letter you recommend. Separate questions with `---`.

A simple choice, such as a wording, stays plain text. Keep ordinary question visuals disposable. Outside interactive trials, read [VISUALS.md](./VISUALS.md) and add a visual before you send a question when its choices differ in a way that is hard to picture from words, such as the order of steps, a structure or a layout. Read it also whenever the user asks for a visual, at any time and for any question, and before you use clickable choices.

A measurement, or a verdict on something the user saw or tried, is an open question: the title and context lines alone, with no choices and no suggested value. The decision that depends on it waits for the answer, then gets its own question.

Ask a possible **Prerequisite** as a normal question, so the user decides it.

End the round with one line on how to answer, fitted to the questions shown. For one question with choices: "Answer with a letter, `yes` for my pick, or your own words." For several: "Answer in shorthand: `1 yes 2a 3b` or `yes to all`. Your own words work too." "Yes" accepts the recommendation of the question it answers. "Yes to all" accepts only the recommendations on screen, so an open question stays open. Free text always counts, also when it matches no choice.

Every drafted wording and the closing summary agrees with every earlier answer in the session. Before you put one to the user, check it against those answers, for example a rule sentence that quietly widens a scope an earlier answer limited. A clash is an open decision: ask it as its own question first, citing the earlier answer, and hold the wording until it is settled.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent to find it; don't ask the user for anything you could look up yourself. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report. Go on with the rest of the frontier. A fact a short script settles is probed, not asked: run the smallest script in the effort folder and record `<script path>: <output>` in Facts found. The _decisions_ are the user's: put each to them and wait.

When a decision rests on something about the project you are unsure of, take one quick look first: one search, one read or one run. If that does not settle it, stop looking and ask, with choices or a small picture of what you think is there. This is the one case where you ask the user about a fact in the project.

Let the wording show how sure you are. A guess says "might" or "may". "Traditionally" is only for the standard way of doing something. State a plain fact only from the project's docs, a source you read in this session or finished research. A recommendation rests on its reason and needs no test to prove it better.

Outside interactive trials, suggest `prototype` when a quick throwaway would settle a decision.

A question that needs a decision another Feature group has not settled is a **waiting question**. Record it, name the group it waits on and go on with the rest of the frontier. For a multi-session decision or a linked Decision ticket, follow the log's [Wayfinder offer](INTERVIEW-LOG.md#wayfinder-offer).

## Interview log

Keep an Interview log unless the invoking skill says to write none. It holds the current state, so a new session can resume from the file alone. Read [INTERVIEW-LOG.md](./INTERVIEW-LOG.md) before round 1, or when given a log path to resume. The Orient step creates the log; outside a repo, create it at the start of round 1. It covers the format, when to save, and where deferred decisions and off-topic ideas go.

## Docs as you go

Skip this section when the invoking skill says to write no Context docs. Otherwise, load the `domain-modeling` skill. When an answer settles a decision that is hard to reverse, surprising without context and a real trade-off, write the ADR right then. When an answer resolves a term, show the exact glossary change and apply it only after separate approval.

## Done

When no questions remain, summarize the settled choices and ask for final confirmation in a separate round, as its only question at any pace: a) confirm, b) correct something. A "yes to all" on the last design questions settles only those questions. Include any decision to skip the spec and build in the summary. With a log, [save the confirmation question](INTERVIEW-LOG.md#saving) before asking. For linked decisions verify each source against the summary and run `python <interview folder>/confirm.py <log> --prepare` then. Keep the stamp on resume. If a source changed, reconcile and ask again. Stop for the reply, including when another skill called this interview.

If the user corrects the summary, the pending confirmation is void. Apply what the correction settles, reopen only the decisions it affects, and ask what it leaves open. Once those settle, ask for final confirmation again, on the new summary and in its own round. Only after the user confirms:

1. With a log, run `python <interview folder>/confirm.py <log> --confirm Q<n>` using the saved question number. [The script](confirm.py) closes the log only from that pending round. On failure, inspect the log and resume the outstanding round.
2. For each pick in the finished Feature group, replace its bucket tag with `[interviewed]` in the linked ideas file. An older `[picked, interviewed]` tag also means the interview finished. Keep the rest of each line and clear that group's open questions in the map.

Act on the result only after both steps.

When only waiting questions remain, ask the user to confirm everything else instead. After they confirm, set `Status:` to `waiting`, keep the waiting questions in the log and in the map's open questions, and leave the picks `picked`. Tell the user that `to-spec` can draft the spec now, and that resuming this group once the upstream group settles finishes the interview. Make no discovery-pass offer on this path; it waits for the `done` close.

Hand off to spec after `interview-with-docs`, or after a direct `interview` when the user plans to write a spec from the saved log. Other callers resume their own workflow.

For a requested review of the decisions together, give `/starterkit:brainstorm <log path> --audit` (Codex `$starterkit:brainstorm <log path> --audit`) and end the reply there. The [audit](../brainstorm/PRE-SPEC-PASS.md) leaves the log untouched unless the user picks a change for this goal. Only affected questions reopen.

Otherwise offer one discovery pass when an answer or parked idea revealed a specific **unexplored need** that no pick or decision covers and the log has no `Discovery pass:` line:

1. Add `Discovery pass: <need>` under `Status:` and save the log.
2. Name the need in one line and offer one discovery pass with the command `/starterkit:brainstorm <log path> <need>` (Codex: `$starterkit:brainstorm` with the same arguments).
3. Also give the `to-spec` command with the log path, for passing on the offer.

Otherwise give only the `to-spec` command with the log path: `/starterkit:to-spec <log path>` (Codex: `$starterkit:to-spec`), and end the reply on it.
