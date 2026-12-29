---
name: autopilot-builder
description: "Build an effort's open Issues one at a time while you are away. Sets aside what needs you, waits out usage limits and alerts you once at the end. Claude Code only."
disable-model-invocation: true
argument-hint: "[effort path] [--once | status | stop-after <NN> | reply <NN> <words> | reply run <request-id> <words> | resume]"
---

# Autopilot builder

The **Autopilot** is a script that builds an effort while the user is away. It decides, builds and reports. Your part is to show the user what they approve, start the script, and alert them when it exits.

It needs Claude Code. In another harness, say so, name `builder-spec` as the skill to use there, and stop.

The script is `scripts/autopilot.py` in this skill's folder. Below, `autopilot` stands for that file by quoted absolute path, run with the first of `python3` or `python` that runs, from the project folder. The user sees only your messages, so "show" means copying a command's whole output, errors included, into one.

## 1. Pick the effort

The user's path is the effort: its folder or its `rundown.md`. Quote it in every command.

With no path, run `autopilot plan`, show its numbered list and end your turn. The path on the line whose number the user picks is the effort, and whatever they typed after the command still applies. When a path is wrong, the script prints the same list, so go on the same way. With an empty list, stop there.

## 2. Run what the user typed

| After the path | Command | How |
| --- | --- | --- |
| nothing | `autopilot run <effort>` | Get the go, then start it |
| `--once` | `autopilot run <effort> --once` | Get the go, then start it |
| `reply <NN> <words>` | `autopilot reply <effort> <NN> - < <file>` | See **Reply** |
| `reply run <request-id> <words>` | `autopilot reply <effort> run <request-id> - < <file>` | See **Reply** |
| `status` | `autopilot status <effort>` | Show the output and stop |
| `stop-after <NN>` | `autopilot stop-after <effort> <NN>` | Show the output and stop |
| `resume` | `autopilot resume <effort>` | Show the output and stop |

**Get the go.** Run `autopilot plan <effort>`. It can take minutes when a dependency looks obsolete, because a session then reads the repo for proof. When it exits 1, show why and stop. Its line "Its run's worktree" tells you whether the effort has a run:

- **No run yet.** Triage, then read the needs. Show the plan, then [the Grant](grant.md), word for word. Ask for the user's go and end your turn. Their go accepts the Grant.
- **It has a run.** Run `autopilot status <effort>` and show that instead. Unless it says "No run is active", a run is at work, so stop there. Stop too when it says that the effort has shipped, since nothing is left to build. Otherwise triage, then read the needs. Show what the triage found, each open question and what older Issues need from the user, then [the Grant](grant.md), word for word, since it may have changed after they accepted it. Ask for the go and end your turn. Their go accepts it as it is now. When the status shows a request of the run itself, show that too and ask for their decision with the go: until it is answered, a run starts no Issue and triages none.

**Triage.** An Issue that waits for triage is not built, and one with an open question is looked at again only when something new could settle it. When the plan has a line that begins "Not triaged yet", run `autopilot triage <effort>` as a background task whose exit brings you back to this chat. Tell the user which Issues one session is checking and that it takes several minutes, or longer when its checks are slow, then end your turn. When it exits, it has printed the new plan, which takes the place of the first. When that plan says that an answer to the run's request is stored, only the next `run` takes it up, so get the go and start it. The triage changes no Issue: the run writes the decisions on its own branch, under the Grant. When it exits 1, as at a usage limit, show why and stop. Without that line, there is nothing to triage.

The plan shows what each ready Issue's claims rest on, and under "Would set aside" the question of each one that is not ready. Tell the user that they can answer any of these now or leave them, since none holds up the rest.

- **They answer a question.** Add their words, exactly as typed, under `## Comments` at the end of the Issue file that the plan names, below a line with the date. When the plan says to commit it there, commit that file alone. Then triage again, as above. When they gave the go as well, start the run instead. Once no request of the run waits, it has that Issue reviewed first.
- **They want an Issue left alone.** Set its Status to `ready-for-human` in the file that this plan reads, which no run builds or reviews, or to `wontfix` when they reject it. The Statuses `needs-triage` and `needs-info` would have it reviewed again. Tell them which one you set, and show the new plan.

**Read the needs.** An older Issue can lack the field that says what it needs from the user. When the plan's last line begins "Not read yet", run `autopilot needs <effort>` with the longest time limit that the tool takes. One session reads all those Issues, and the command prints the new plan, which takes the place of the first. It changes no Issue: the run writes the findings on its own branch, under the Grant. When it exits 1, as at a usage limit, show why and stop. Without that line, there is nothing to read.

When the plan has the part "What older Issues need from you", say that the user can correct any reading along with their go, and that a doubt holds nothing up: the run works by the reading given.

When the user corrects a reading, write the Issue's whole field as it should now read to a new file in the temp folder: `none`, or a list in the form of [NEEDS-REVIEW.md](../NEEDS-REVIEW.md#the-saved-field) that keeps each need, doubt and dropped request they did not correct. Run `autopilot correct <effort> <NN> - < <file>` in Bash for each Issue they correct, then start the run if they also gave the go. Otherwise show the new plan and ask for it. A corrected field that asks something of the user sets its Issue aside, even when the need comes after the build. Tell them that this run neither builds that Issue nor asks its question.

**Reply.** `reply <NN>` answers one set-aside Issue whose session asked. The answer to a `needs-info` Issue goes into its file, as **Triage** says. `reply run <request-id>` answers the run itself, when new commits on its source branch conflict with its work and it cannot pick an Issue. When the user answers that conflict in their own words, without the command, use the ID of the request that this chat last showed them. When the status shows another ID by now, their words were about a conflict that has changed: show them the new request and ask. When an Issue has a question open too and their words do not say which one they answer, such as a bare "Yes", ask which they mean before you pass anything on.

`<file>` holds the user's words exactly as typed, spelling and line breaks included. Write it with your file-writing tool to a new file in the temp folder, outside the repo, so no shell reads the words. Then run `autopilot status <effort>`:

- **A run is at work**, unless it says "No run is active". The command stores the words for it. Run it in Bash and show the output.
- **No run is active.** The reply continues the run, so it can take as long as `run`. Get the go first, as for `run`. Skip that when the user accepted the Grant in this chat and `autopilot plan <effort>` prints no line that begins "Not triaged yet" or "Not read yet". Then start it, in Bash.

**Start it.** Run the command as a background task whose exit brings you back to this chat, with no `&` or time limit. Tell the user that this chat and the PC must stay on, that one alert comes when the script exits, and that `/starterkit:autopilot-builder <effort> status` shows progress. Then end your turn and leave the run's worktree to the script.

## 3. Alert once when the script exits

Read the task's whole output and its exit code. Two results belong to a run that is still at work: a reply that printed "Stored.", and exit code 1 while `autopilot status <effort>` exits 0 and does not say "No run is active". Pass on what the command printed and stop, since the alert comes from the chat that started the run.

Otherwise send one alert. Open with the line for its exit code, then give the script's report in full, from its first line "# Autopilot report" to the end. A fault before the run has begun prints none, so give what it said. Where the harness has push notifications, the first line also goes out as one.

| Exit code | First line |
| --- | --- |
| 0 | **Finished**: every Issue is closed, the run reached the stop the user asked for, or the effort has shipped on its source branch. Say which. |
| 3 | **Needs you**: the numbers of the Issues that wait for the user, what pauses the choice of the next Issue, with the request's ID where it has one, or the closed Issues that left something for them. The report's opening says which, and more than one can apply. |
| 1, any other, or a task that was stopped | **Fault**: what the script said went wrong. |

End the alert with what the user can type next. The report names the script's own commands, so give the typed form:

- To answer an Issue: `/starterkit:autopilot-builder <effort> reply <NN> <words>`, once per Issue whose session asked a question.
- To answer an Issue whose Status is `needs-info`: their answer, here in the chat. Add it to that Issue as step 2 says under **Triage**, once no run is active, and give them the last command below.
- To answer the run's own request: `/starterkit:autopilot-builder <effort> reply run <request-id> <words>`, or their decision in this chat in plain words.
- To answer an Issue whose dependency nothing proves met: their word that it may go. Then take that dependency out of `Blocked by` in the file that the report names, once no run is active, and give them the command below.
- To go on after a stop, a fault, a pause they have settled or an Issue they closed by hand in the run's worktree: `/starterkit:autopilot-builder <effort>`.

Done when the user has the one alert with the full report. Fixes, merges, pushes and `ship` wait for them.
