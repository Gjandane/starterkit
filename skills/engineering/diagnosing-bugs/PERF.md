# Perf runs

Read before the first run when something got slow or has to get faster. For ordinary performance work start at [Phases](#phases-a-perf-run-keeps).

## Discovery

During `brainstorm`, use only offline copies with representative fictional data. Leave the app unchanged. For timing alone, keep the agreed settings throughout. Report the waits and output checks for the idea. Leave causal experiments, tuning and other benchmarks for separate permission. For diagnosis, reproduce the reported task on the named version. Keep controls on that version. Ask before testing another version unless supplied for comparison. Isolate the blocking stage before recommending any fix. Trace what prevents input and what releases it. A late notification alone cannot explain a freeze if typing works.

For Save, time from the same click to confirmed persistence and separately to the first accepted edit. Probe during the wait. Distinguish server duration, acknowledgement and actual input, including probe interval. Check the saved records independently of the next draft.

If blocked or unreproduced, report checks and gaps, withhold fixes and give the next confirming check. Tie tentative possibilities to evidence. Ask for a recording only when it would resolve a gap. Whenever suggesting a recording or shared log, even conditionally, tell the user to hide private details in the same sentence.

For a performance fix supplied within this investigation, automatically replay the [benchmark checklist](#benchmark-checklist) against the original. Alternate A, B, A, B on identical tasks, starting data and settings. Report medians and ranges for each wait, failure counts and the test setting. Compare every saved copy with all expected records and fields. Claim a gain only for repeated verified results exceeding baseline spread in that setting. Missing verification, errors or incorrect output make a speedup inconclusive. Stop here without tuning.

## Phases a perf run keeps

- Phase 1's loop becomes the **frozen harness**: one command, same input, same settings, run once for the **baseline**.
- A regression: bisect to the change that caused it, then Phase 5.
- A speed goal: run the hillclimb loop below.
- Phase 6's cleanup still applies.

## Before the first run

Write down two things, in the reply:

- **Decision**: the result that would change what you do ("under 200 ms ships it").
- **Noise floor**: the spread of the baseline across repeated runs.

Stop the run when the spread exceeds the effect: a difference inside the noise is not a result.

## Hillclimb loop

1. Harness frozen, baseline recorded.
2. One change per measurement.
3. Measure. Keep the change if it beats the noise floor and the quality gate (tests, output checks) still passes; otherwise revert it.
4. Repeat until the decision is met or every mantra below has been tried.

The quality gate is never relaxed to win the number.

## Perf mantras

Try in this order, cheapest win first:

1. Don't do it.
2. Do it once.
3. Do less.
4. Do it later.
5. Do it unseen.
6. Do it concurrently.
7. Do it cheaper.

## Benchmark checklist

Answer all seven before reporting a number. Record each answer.

1. **Limiter**: name what limits it (CPU, memory, disk, network, a lock, a wait) from a separate profiling run in ordinary performance work. In discovery use existing evidence or mark it unknown unless profiling is authorized.
2. **Tuning**: was every side configured the way production runs it? Record the settings per side.
3. **Physical limit**: does the number beat a ceiling (bandwidth, core count, the share of the run the changed piece took)? Record the ceiling.
4. **Errors**: count failures and check the outputs are correct. Record both.
5. **Reproduction**: at least 5 alternating runs per side; record the median and the range.
6. **End to end**: report a micro result as a share of the path a user waits on.
7. **Timed region**: record the evidence that the work happened inside the timed region, not before it or after it.

## Report

Verdict first: faster, slower, no measurable difference, or inconclusive. Then the number with its unit, the run count, the range and the limiter. Inconclusive whenever the limiter is unnamed.
