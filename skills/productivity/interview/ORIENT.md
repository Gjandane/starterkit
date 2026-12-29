# Orient step

Step one of the interview, inside a repo. Skip it outside a repo. It reports and never edits a Context doc or decides a **Prerequisite**. Paths for the Context docs are in `docs/agents/context-docs.md` at the git root; when that file is missing, look for `GLOSSARY.md` and `ARCHITECTURE.md` at the root.

## 1. Resume check

For a trial reference or copied answer [find the owning record](../TRIALS.md#find-the-record) first. Its verified owner selects the group. Otherwise a log path selects that log directly, and an ideas file or group name selects the requested group or, by default, the active one.

For a group follow the [discovery map](../brainstorm/FEATURE-GROUPS.md). For picks without a `Goal:`, apply the map's **Older files** rule first. A `Shipped:` group is finished: say so and offer the next unshipped group instead. When its effort has a log, resume it. Otherwise start at step 2 with only that group's picks.

Without an argument, look for open or waiting interviews and discovery maps with unfinished groups in `.scratch/*/`. When any match, ask one question in the [Question format](SKILL.md#question-format): the active group of each map and each standalone open log is a choice, and the last choice is a fresh start, which runs from step 2.

On resume, run **light**: read the log, the glossary and the Architecture doc, trust Facts found, and reread a source only when a question needs it. Follow [Resuming](INTERVIEW-LOG.md#resuming) and skip steps 2 to 5.

## 2. Find what relates

"Related" means the words of the concern matched against glossary terms and **Module** names. Do this yourself, with no search sub-agent.

- Multi-context repo: read the context map (`GLOSSARY-MAP.md`) first, then only the matched contexts.
- More than 3 Modules match: ask one narrowing question before reading on.
- No Module matches: say "no existing module matches" and go on. A new feature is the normal path.
- No Context docs at all: run **code-only**. In step 3 read only the ideas file, and in step 4 limit the sub-agent to the paths the concern names, or to the top-level source folders when it names none. Print one line suggesting the Brownfield bootstrap, in place of "no existing module matches". Never block on it.

## 3. Read

In full:

- the glossary
- the Architecture doc
- for a [group interview](INTERVIEW-LOG.md#group-log), the selected group's entry, its picks' topic sections, the shared example and linked Walkthrough steps. Follow trial fields onto continuation lines in older files. Only the group's picks enter questions and options, even when the same topic holds other trials
- the ADRs and specs linked from matched Modules, by following each matched Module's `Specs:` and `ADRs:` lines. A `none` there means the docs hold no such link; say so in the findings

By title only: the Spec index and the ADR folder listing.

## 4. Check the code

Skip when no Module matches, except in a code-only run. Otherwise dispatch one read-only sub-agent, limited to the matched Modules' paths. It returns entry points, key files and doc-versus-code mismatches, as a short list with no file dumps.

## 5. Summarize and start

1. Print the bootstrap line and "no existing module matches" first, when they apply. Then print "what I found": at most 10 lines, each a path plus a finding, mismatches included. These lines are the Facts found.
2. Create the Interview log as [INTERVIEW-LOG.md](./INTERVIEW-LOG.md) describes, with Concern, those Facts found, and the concern's open questions, including round 1. For a Feature group, write it as [Group log](INTERVIEW-LOG.md#group-log) says.
3. Follow the log's [Saving](INTERVIEW-LOG.md#saving) step for round 1, including its update to the discovery map. For new work, round 1 is the folder name alone ([Location](INTERVIEW-LOG.md#location)). Then ask the saved round in the same message, after the group's [Opening](INTERVIEW-LOG.md#group-log) when there is one: for a group, only the opening questions saved as `pending`.

Done when the summary is printed, the log exists and round 1 is asked.
