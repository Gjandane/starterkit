# Perf runs

Read before the first run when something got slow or has to get faster. Logs mislead here: measure.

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

1. **Limiter**: name what limits it (CPU, memory, disk, network, a lock, a wait), taken from a profiling run you do not report.
2. **Tuning**: was every side configured the way production runs it? Record the settings per side.
3. **Physical limit**: does the number beat a ceiling (bandwidth, core count, the share of the run the changed piece took)? Record the ceiling.
4. **Errors**: count failures and check the outputs are correct. Record both.
5. **Reproduction**: at least 5 alternating runs per side; record the median and the range.
6. **End to end**: report a micro result as a share of the path a user waits on.
7. **Timed region**: record the evidence that the work happened inside the timed region, not before it or after it.

## Report

Verdict first: faster, slower, no measurable difference, or inconclusive. Then the number with its unit, the run count, the range and the limiter. Inconclusive whenever the limiter is unnamed.
