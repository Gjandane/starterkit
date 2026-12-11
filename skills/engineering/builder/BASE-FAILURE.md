# Base failure

A **Base failure** is a Verify step for behaviour that existed before the change, which fails the same way on the base without the change. An old test in the closing suite counts as such a step. It is proven by rerunning the step on the base, before any code is changed to fix it. A failure in new behaviour, a test this change added or rewrote included, never qualifies: fix the change.

Work in this run's own checkout, where the dependencies, build setup and local secrets already are. Run each command on its own from the checkout root and read its result before the next: a pop chained after a failed stash restores someone else's entry.

## 1. Record the failure

Run the failing step with the work in place and print each failing test's name together with its first assertion or error line, or a command's exit code and first error line. An earlier run filtered to names leaves that line out, so run it again. Go on once both are in the output: step 5 compares the base against them.

## 2. Switch to the base

**`builder`.** The base is the current `HEAD`, before the Finish commit.

1. List the changed paths with `git status --porcelain --untracked-files=all` and pick out every path this run created, changed or deleted. Compare each one's difference from `HEAD` with the edits this run made. When a path also holds an edit this run did not make, stop before stashing and name each such file.
2. Stash those paths alone: `git stash push --include-untracked -m "<tag unique to this run>" -- <paths>`. The user's other edits stay in place, staged or not. Go on once `git status` lists none of this run's paths.

**`builder-spec` implementer.** Commit the work, note the integration branch tip's commit, merge that commit and rerun the suite or step: this output replaces step 1's record. When it still fails, the base is that exact commit: `git checkout --detach <commit>`.

**Wave session.** Commit the work. The base is the start commit the launching session recorded: `git checkout --detach <commit>`.

## 3. Rerun the step

Rerun the failing step and record the same lines. Rebuild first when the step reads a built artifact.

When the rerun reaches none of the step's checks (no tests ran, a setup error, a stale build), inspect the build, location and artifact, then rerun once more, still on the base.

## 4. Restore the work

Do this whatever the base showed, before deciding anything.

- **`builder`:** find the entry carrying this run's tag in `git stash list` and run `git stash pop <entry>`, without `--index`, so the user's staging stays as it is. When the pop fails, stop and name the stash entry, which still holds the work.
- **Implementer or wave session:** `git checkout <own branch>`.

Rebuild any artifact the base rerun replaced. Restored means this run's changes are back and everything else is as it was.

## 5. Decide

Take the first case that fits:

1. **The second rerun also reached no check.** Stop and report both base outputs. They support neither a fix nor a Base failure.
2. **The step passed on the base.** The change caused the failure: fix it.
3. **`builder` only: it failed, and the user's other edits could affect the step.** Stop and name those edits. Leave the failure unclassified and the code unchanged.
4. **It failed.** Match each failure against the base output:
   - **Test:** the test name and its first assertion or error line are both the same.
   - **Other command:** both runs exit nonzero with the same first error line.

   Ignore only values that vary between runs, such as timings, paths and generated IDs. A match is a Base failure: leave it unfixed. Anything else, a different error in the same test included, is new: fix it.

After a fix, rerun the step on the work until it passes or every failure left matches the base.

## 6. Mark

Beneath the step's Verify line on the ticket, record both runs: `- "fails the same way on the base": "<failing lines with the work>" and "<failing lines on the base>" (<command>, base <commit>)`. End the Verify line itself with `(base failure: <failing test names or first error line>)` and list each Base failure in the report. With no ticket, the report alone carries it. The marked step counts as met, so the ticket resolves once every other requirement is met and every hook passes.

## Stops

Every stop leaves the ticket open, without Build notes, and its branch unmerged, even when the step produced output. `builder` commits nothing. Work an implementer or wave session already committed stays on its branch.

Let every hook run. These two are stops, each reported with the hook's output and the exact commit command for the user to run:

- A hook blocks a commit or merge commit needed before the base rerun. The failure stays unclassified, since a Base failure needs output from the base.
- A proven Base failure makes a later pre-commit or pre-merge-commit hook fail.
