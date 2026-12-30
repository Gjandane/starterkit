# Base failure

A **Base failure** is a Verify step for behaviour that existed before the change and fails the same way on the base without it. Compare existing behaviour before editing to fix it. Use the same comparison for an old test in a suite run outside Verify. A failure in new behaviour, including a test this change added or rewrote, goes straight to repair under the applicable Verify rules. When such a test is intermittent, first record its rate on the work by step 1: the base has no such test to compare.

Work in this run's own checkout, where the dependencies, build setup and local secrets already are. Run each command on its own from the checkout root and read its result before the next: a pop chained after a failed stash restores someone else's entry.

## 1. Record the failure

Run the failing step with the work in place and print each failing test's name together with its first assertion or error line, or a command's exit code and first error line. An earlier run filtered to names leaves that line out, so run it again.

A test that both failed and passed on the same code is **intermittent**. Do one round on it by name: 10 runs alone, then 40 runs with 8 at once. Record the failures of each as a rate, such as `3 of 10 alone, 22 of 40 at once`. When no run fails, do a second round with twice the runs.

Go on once the output holds each failure's name and first error line, and both rates for each intermittent test: step 5 compares the base against them.

## 2. Switch to the base

**`builder`.** The base is the current `HEAD`, before the Finish commit.

1. List changed paths with `git status --porcelain --untracked-files=all`. Select paths this run created, changed or deleted. On restart, include identifiable agent-written repair entries from earlier sessions as this run's edits. On every selected path, check staged, unstaged and untracked content against the edits this run owns. Stop before stashing if any selected path contains a user edit (including a staged instruction to continue), an unattributed entry or any other earlier edit. Name each affected file.
2. If the list is empty, rerun without stashing. Otherwise stash those paths alone: `git stash push --include-untracked -m "<tag unique to this run>" -- <paths>`. The user's other edits stay in place, staged or not. Go on once `git status` lists none of this run's paths.

**`builder-spec` implementer.** Commit the work, note the integration branch tip's commit, merge that commit and rerun the suite or step: this output replaces step 1's record. When it still fails, the base is that exact commit: `git checkout --detach <commit>`.

**Wave session.** Commit the work. The base is the start commit the launching session recorded: `git checkout --detach <commit>`.

## 3. Rerun the step

Rerun the failing step and record the same lines. For an intermittent failure, do the same rounds as in step 1. Rebuild first when the step reads a built artifact.

When the rerun reaches none of the step's checks (no tests ran, a setup error, a stale build), inspect the build, location and artifact, then rerun once more, still on the base.

## 4. Restore the work

Do this whatever the base showed, before deciding anything.

- **`builder`, when it stashed paths:** find the entry carrying this run's tag in `git stash list` and run `git stash pop <entry>`, without `--index`, so the user's staging stays as it is. When the pop fails, stop and name the stash entry, which still holds the work.
- **Implementer or wave session:** `git checkout <own branch>`.

Rebuild any artifact the base rerun replaced. Restored means this run's changes are back and everything else is as it was.

## 5. Decide

Take the first case that fits:

1. **No verdict.** The second rerun also reached no check, or an intermittent failure showed in no run on either side. Stop and report both outputs or rates. They support neither a fix nor a Base failure.
2. **The step passed on the base**, in every run when the failure is intermittent. Treat the failure as new.
3. **`builder` only: it failed, and the user's other edits could affect the step.** Stop and name those edits. Leave the failure unclassified and the code unchanged.
4. **It failed.** Match each failure against the base output:
   - **Test:** the test name and its first assertion or error line are both the same.
   - **Intermittent test:** the same, and over all its runs the work failed at most 10 percentage points more often than the base, such as 27 of 50 against 23 of 50. On a wider gap, repeat steps 1 to 4 once with twice the runs and compare those alone: a gap still over 10 points is new.
   - **Other command:** both runs exit nonzero with the same first error line.

   Ignore only values that vary between runs, such as timings, paths and generated IDs. A match is a Base failure: leave it unfixed. Treat every unmatched failure, including a different error in the same test, as new.

In Issue Verify, follow [Repairs](REPAIRS.md) before fixing and after each repair replay. Its pause overrides the loop below. Outside Issue Verify, the comparison and repairs add no count, including in the closing suite.

Repair new failures and rerun on the work until the step passes or only proven matches remain. A repaired intermittent failure passes when no run of a fresh round fails.

## 6. Mark

Report both runs for each proven match, even when a stop leaves new failures unresolved. Mark a step as a Base failure only when every remaining failure is a proven match. Beneath its Verify line, record `- "fails the same way on the base": "<failing lines with the work>" and "<failing lines on the base>" (<command>, base <commit>)`, with both sides' rates when it is intermittent. End the Verify line with `(base failure: <failing test names or first error line>)`. For closing suites outside Verify, the report alone carries the matches. The marked step counts as met, so the ticket resolves once every other requirement is met and every hook passes.

## 7. Follow up

- **`builder`, on a ticket with a `Follow-up of:` line:** each Base failure is one report line, with nothing to propose.
- **`builder` otherwise:** each Base failure is still a finding for Finish step 3, even when an open ticket already fixes its cause. When a user or a later ticket could run into it, read every other open ticket of the effort whole now, and every open one in `.scratch/build-follow-ups/issues/`. Write down which ones would fail while it lasts and what each is blocked by. A ticket that meets it only in an old test closes with a Base failure of its own, so leave that one out unless a hook would block its commit. A ticket that needs it fixed to show new behaviour would fail. Step 3 needs that list to add the evidence and propose the edit or the ticket.
- **Implementer or wave session:** report it as a follow-up candidate.

## Stops

Every stop leaves the ticket open, without Build notes, and its branch unmerged, even when the step produced output. `builder` commits nothing. Work an implementer or wave session already committed stays on its branch.

If the check cannot run here, restore the work if switched to the base and stop. Report which step needs which place and give the exact command if permission was refused.

Let every hook run. These two are stops, each reported with the hook's output and the exact commit command for the user to run:

- A hook blocks a commit or merge commit needed before the base rerun. The failure stays unclassified, since a Base failure needs output from the base.
- A proven Base failure makes a later pre-commit or pre-merge-commit hook fail.
