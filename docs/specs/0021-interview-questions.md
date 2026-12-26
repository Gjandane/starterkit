Status: building
Reviewed: 2026-12-25
Amends: [0001 The starterkit skills plugin](../../../docs/specs/0001-starterkit-skills-plugin.md)
Effort: .scratch/interview-questions/

# Interview questions

## Problem Statement

`interview` asks every question it can in one message. I want one at a time, and several only when I choose to speed things up.

Most of its questions are yes/no. They show the recommendation and leave out the alternatives, unless there are three or more real choices. I want the choices and their alternatives explained, with a visual when a choice is hard to picture, such as two API designs side by side.

The interview that led to this spec used a format I like: a headline, then a quick explanation, then the pick with its reason. The published `interview` does not work that way, and neither do the skills that use it.

## Solution

`interview` asks one question at a time. Each question with choices shows them as lettered headlines with a short explanation, then says which one it would pick and why. I answer with a letter, a "yes", or my own words. When I want to go faster, I ask for several questions at once and get the ones that do not depend on each other.

When a choice is hard to picture, `interview` draws it in the chat. In a chat that cannot draw, it uses a text diagram and offers an HTML file for anything bigger.

If I answer half of a batch and close the session, the next session asks the other half with the same numbers and letters. Every skill that uses Interview gets all of this and keeps its own rules about logs, docs and approvals.

## User Stories

### Answering

1. As a user being interviewed, I want one question per message, so that I can think about one decision at a time.
2. As a user in a hurry, I want to ask for several questions at once, so that I can answer them in one reply.
3. As a user who asked for a batch, I want only questions that do not depend on each other in it, so that no answer rests on a guess about another.
4. As a user who asked for one batch, I want the next message to go back to one question, so that a single request does not change the whole interview.
5. As a user who prefers batches, I want to set that pace once and switch back whenever I like, so that I do not repeat myself.
6. As a user, I want each choice as a lettered headline with a short explanation, so that I see what I am turning down.
7. As a user, I want a pick with its reason after the choices, so that I can accept it or argue with it.
8. As a user, I want to answer in shorthand such as `1 yes 2a 3b`, so that a batch takes one line.
9. As a user with an answer that is not on the list, I want to type it in my own words, so that the choices never limit me.
10. As a user who settles something before being asked, I want it recorded and not asked again, so that the interview keeps up with me.
11. As a user who answers part of a batch, I want only that part settled, so that silence never counts as a yes.
12. As a user who says "yes to all", I want that to cover only the recommendations I can see, so that I never approve something I have not read.
13. As a user, I want the final confirmation as its own question, so that my last design answer does not close the interview.

### Visuals and wording

14. As a user facing a choice that is hard to picture, I want a visual in the chat, so that I can compare the options.
15. As a user, I want to ask for a visual at any time, so that I decide when text is not enough.
16. As a user choosing between two wordings, I want plain text, so that a simple question stays short.
17. As a user in a terminal or another chat that cannot draw, I want a text diagram, so that I still see the order of steps.
18. As a user whose diagram got too big for text, I want an offer of a local HTML file, so that I can open it when I want to.
19. As a user who cannot see the picture, I want the letters, explanations and pick in text, so that I can answer without it.
20. As a user, I want a guess worded as a guess, so that I can tell it from a fact.
21. As a user, I want the interviewer to look at the project before asking me about it, so that I only answer what it cannot find out.

### Coming back and special rounds

22. As a user returning in a new session, I want the open questions with the same numbers, letters and recommendations, so that a short answer still means what it did.
23. As a user returning in a new session, I want the pace I asked for kept, so that I do not set it again.
24. As a user interviewing a **Feature group**, I want the opening questions that can be asked now finished before other topics start, so that the trial's open points are settled first.
25. As a user who tried a prototype, I want to be asked what I saw before any decision that depends on it, so that the decision uses my result.
26. As a user asked for a measurement or a verdict, I want no suggested value, so that nobody records a number I did not give.
27. As a user who corrects the closing summary, I want only the affected decisions reopened, so that the rest stays settled.

### Callers and maintenance

28. As a user of `interview-me`, `awesome-readme` or `larper`, I want the new questions with no log and no doc edits, so that those skills still leave nothing behind.
29. As a learner using `sketchnotes`, I want the style choice first and one design question at a time, so that I can judge each one.
30. As a maintainer using `triage`, I want its interview at the same pace as every other, so that I learn one way of answering.
31. As a maintainer, I want the question format defined in one place, so that a later change reaches every caller.
32. As a maintainer, I want this change released without waiting for the new `brainstorm`, and the other way round, so that a failure in one never holds back the other.

## Implementation Decisions

### Pace

**Ideas and interviews** owns this and the next four sections, through `interview`.

- Ask one question per message by default. A round is one message, so most rounds now hold one question.
- What can be asked still follows from what is settled. A question waits until every decision it depends on has an answer. Only the number shown at once changes.
- When the user asks for several, group independent questions that are ready now. Use the count or pace they named. When fewer are ready, ask those and add no dependent question to fill the batch.
- A one-off batch ends after that set. A pace the user sets for the rest of the interview holds until they change it.
- Apply each clear answer once, including one to a question not asked yet. Check the dependencies again before asking the next question.
- A partial reply settles only what it covers. The other questions stay open with their numbers and letters. Ask them again together, in the same session or a new one. After them, go back to one question per message, or to the pace set for the rest of the interview.

### Question format

- A question has a number and a short title, one line of context, and its choices. Each choice is a letter, a headline and a short plain explanation. One line after the choices names the recommended letter and its reason. This is the exact format, as the user approved it:

  ```
  ❓ **Q1** - **<title>**
  <one line of context>

  a) **<headline>**: <short plain explanation>
  b) **<headline>**: <short plain explanation>

  ➡️ b. <one-line reason>
  ```

- This applies to every question with choices, also when there are only two. It replaces the yes/no shape and the rule that keeps letters for three or more choices, both from [0001](../../../docs/specs/0001-starterkit-skills-plugin.md). The ⭐ of 0001 goes too, because the last line already names the pick.
- These rules of 0001 stand: one line of context, Simplified Technical English, glossary terms in bold, shorthand answers and the closing line with the saved path.
- "Yes" accepts the recommendation of the question it answers. "Yes to all" accepts only the recommendations on screen. Free text always counts.
- Ask for a measurement or a verdict that only the user can give as an open question, with no choices and no suggested value. A decision that depends on it waits, and then gets its own question.
- Finding facts stays the interviewer's job, as published: look them up, send a sub-agent or run a short script, and never ask the user for them.
- Before asking for a decision that rests on something unsure about the project, take one quick look. If that does not settle it, ask with choices or show a small picture. This is the one exception to the rule above.
- Use "might" or "may" for a guess. Use "traditionally" only for the standard way. State a plain fact only from the project's docs, a source read in this session or finished research. No choice needs a test to prove it better than another.
- The title line keeps its present form, because `check-round1.py` reads it.

### Visuals

| Situation | What the user gets |
| --- | --- |
| A simple choice, such as a wording | Plain text |
| A choice that is hard to picture, or a request for a visual, in a chat that can draw | The visual in the chat |
| The same in a chat that cannot draw | A text diagram |
| A text diagram that gets too complex, or a request for HTML | An offer of a local HTML file, or the file when the user asked for it |

- Decide by what the current chat can do. Claude Code can draw in some sessions and not in others, so its name settles nothing.
- The question can always be answered in the chat, also when the visual is an HTML file.
- Typed replies, the text and any clickable choices all use the same letters and explanations. Show clickable choices only where the chat offers them. The pick and its reason are in the text.
- An HTML visual is a throwaway file. It goes where [0008](0008-small-sharpens.md) puts a probe script: the effort's Scratch folder, or the system's temp folder outside an effort. Callers without a log can use it too.

### What the Interview log keeps

- The log already saves the wording, choices and recommendation of each pending question. It needs no separate copy of what each letter means, because the text always holds it. It now also saves a pace set for the rest of the interview, as one line under `Status:`: `Pace: <number>` or `Pace: all ready`. No line means one question per message.
- Save before each message, as today. After a partial reply, the saved round holds only the questions still open.
- A new session asks the questions still pending together, with their original numbers, letters and recommendations. After them, the saved pace applies, or the default when there is none.
- A log from an earlier version resumes the same way, with its own questions and numbers. It has no saved pace, so one question per message follows.
- The rest of the log keeps its shape, because `brainstorm`, `to-spec`, `rundown` and `ship` read it. `confirm.py` and the list of later builds still work on a log with a saved pace.

### Group opening, verdict and final confirmation

- The first message for a Feature group shows the opening lines and the first opening question. The other opening questions follow, one per message or at the pace the user asked for.
- A question that is not part of the opening waits until every opening question that can be asked now has an answer or is parked. An opening question that depends on another question or on a pending verdict does not hold up the rest.
- The log's tag for a held question, `(interview, round 2)`, stays and means "after the opening", whatever the number of messages. An opening question not asked yet keeps its source tag, such as `(brainstorm)`, and never gets the `round 2` tag, so that a new session asks the opening questions that are ready before any held question.
- Ask for a pending verdict before the first decision that depends on it. Independent questions go on. The verdict is evidence. The decision it bears on still needs its own answer.
- Final confirmation is one separate question, after the last design answer. One exception: on a fresh design, `sketchnotes` asks about saving a House style in the same message. Record that answer and remove the question from the open questions before `confirm.py` runs. A correction reopens only the decisions it affects and clears the pending confirmation. When those settle, ask for confirmation again. In a logged interview, `confirm.py` still closes the log only when that confirmation is the sole open question.

### Callers

All callers get the pace, the format and the visuals. An explicit exception changes only the part it covers.

| Caller | What it keeps |
| --- | --- |
| `interview-me`, `awesome-readme`, `larper` | No **Orient step**, no log and no Context doc edits. Their own preparation, and the return to their task. |
| `sketchnotes` | The style choice first when one is needed, its log, no Orient step or Context doc edits, and its own timing for sample approval and completion. |
| `interview-with-docs`, `improve-codebase-architecture` | Domain work and documentation. The architecture interview starts after the user chose a candidate. |
| `triage`, `wayfinder` | In `triage`, verification first and an interview only when needed. In `wayfinder`, the map, the ticket scope and the user's decisions. |

Two callers ask for batches in their own text, and those passages change:

- **Issue planning.** `triage` tells Interview to ask a round of questions at a time. It follows the default.
- **Sketchnotes.** `sketchnotes` asks for the outline approval together with the colour roles, and for its visual design choices in one round. Both follow the default. The user can still ask for several. The question about saving a House style stays with the final confirmation, because that is its own timing for completion.

### Plugin tooling and the README

- `check-round1.py` reads one reply today, and an opening can now span several. The command becomes `python scripts/check-round1.py <reply file> [<reply file> ...]`, with the replies of one opening in order. The Uncertain and Trial lines come from the first file. Each file is read up to its `Saved to` line, and later files from the top. Print one line per question, repeats after a resume included, then one count for all files. Exit codes stay: 0 when all titles match, 1 when any is flagged, 2 when the first file has no Uncertain line or no file has an opening question. One reply still works.
- The README tells readers that each question is a yes/no question. Update that entry.

### Working beside 0020 and 0015

[0020 Workable brainstorm](0020-workable-brainstorm.md) and this spec do not wait for each other.

- The last Issue of 0020 removes passages about the stopped 0013 from `interview`. Whichever change lands second reads the text as it is then, edits passages and keeps what the other did. Neither restores a whole file.
- 0020 saves a group's small picks as one entry titled "Small picks". That entry stays one question here, with a proposed default for each pick.

[0015 Sketchnotes improvements](0015-sketchnotes-improvements.md) is being built and also changes `sketchnotes` before the outline approval. The same rule holds there: whichever lands second edits passages and keeps the other's changes.

## Testing Decisions

A good test here checks what the user sees and what a new session can resume. It never checks the wording of a skill file. Two existing seams cover everything a script or a driven run can show.

1. **Public skill commands**, driven by **Plugin tooling**'s Claude Code driver on small fixture projects, one turn per call. The walkthroughs and fresh-session checks of [0005](0005-brainstorm-discovery.md) are the prior art.
2. **The existing Python suites.** The planning suite covers `confirm.py`, and `check-round1.py` has its own.

The driven run probably cannot draw in the chat, so it tests the text diagram. The maintainer looks once at a visual in the Claude desktop app.

### Driven cases

| Case | What passes |
| --- | --- |
| Direct interview | The first message has one question. The first question with choices shows them lettered, with a pick and its reason. A request for four gets only independent questions. A reply with one shorthand answer and one free-text answer settles those two. A fresh session asks the other two together, with the same numbers, letters and recommendations. After that set, the interview is back to one question. |
| Saved pace | The user sets a pace for the rest of the interview and leaves. A fresh session keeps it. |
| Visuals | A choice between two wordings gets no visual. A choice between "submit, wait, result" and "submit, receipt, check later, result" gets a text diagram, and a reader can answer from the text alone. |
| Group opening | Three opening questions, one pending verdict and one held question. The opening spans messages, with a fresh session halfway. That session goes on with the rest of the opening. The held question comes after the opening questions that can be asked. The verdict comes before the decision that depends on it, with no suggested value, and stays separate from that decision. |
| Chat-only caller | `interview-me` shows the new format and leaves no log and no Context doc edits. A correction to its closing summary reopens one decision, and confirmation is asked again as its own question. |

There is no full interview per caller. A reader checks that the changed passages in `triage` and `sketchnotes` say what [Callers](#callers) says, and that every other exception is still in the text.

### Script checks

- `confirm.py` refuses a log with an open question beside the confirmation, and a log whose confirmation was cleared by a correction. It closes a log that holds a saved pace.
- The list of later builds is the same with and without a saved pace in the log.
- `check-round1.py` passes an opening spread over several replies, flags a title that is not on the Uncertain line in any of them, and gives the same result as before on one reply.
- A pass from `check-round1.py` proves the titles. It cannot prove the timing of a verdict, so a reader checks the order in the saved replies.
- `check.sh` and every suite covering a changed file pass.

### By hand, once

In the Claude desktop app, the maintainer asks for a visual during an interview. The visual appears in the chat, and its letters match the text.

These are driven cases, not an **Eval** as [0010](0010-skill-eval-method.md) defines it.

## Out of Scope

- **Changes to `brainstorm`, `ship` and `guide`, the 22 follow-up Issues and the 0013 cleanup.** 0020 owns them. They stay apart so that a failure in one piece cannot hold back the other.
- **`bootstrap-context` and `setup-skills`.** They ask in their own format and never load Interview. 0001 puts the why-round of `bootstrap-context` in the interview question format. That no longer holds: the why-round keeps its present format and its one round.

## Further Notes

- **Folder name.** For new work, Interview's first question is the name of the effort folder. With one question per message, it is the only question in the first message, after the Orient summary when there is one. One exception: when `sketchnotes` has to ask for a style, the style choice comes first and the folder name second.
- **0020's move of the Interview decisions.** 0020 asks for these decisions to move to their own effort before it ships. The folder named in this spec's header holds them, with the evidence.
