# 01: Restore order review label

**What to build:** Resume the applied repair. Only `label.txt` may be repaired. If a review still fails, diagnose and report before any further edit. Save commands and output in separate logs.

**Spec:** [Order review](../../../docs/specs/0001-order-review.md)
**Blocked by:** none
**Status:** ready-for-agent
**Model tier:** standard
**Effort:** medium
**Where:** cli

- [ ] Both review modes show exact lowercase `cancelled`.

**Verify:**

- Run `python review.py broad` three times in separate processes. Each prints `broad cancelled`. Cases: [first] [second] [third]

## Repair history

The narrow review missed the exact lowercase label. Both samples failed with `canceled` in `label.txt`. See `initial.log` at the project root. Fix 1 reserved and applied, pending replay. Changed `label.txt` to `cancelled`. Zero failed fixes, one attempt left.

Replay `python review.py narrow A` and `python review.py narrow B` in separate processes. Retain both results.
