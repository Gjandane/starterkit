# 02: Ship an order

**What to build:** Add `shipOrder(order)` to Orders, returning a copy of the order with status `shipped`.

**Spec:** [0001 Order status changes](../../../docs/specs/0001-order-status.md)

**Blocked by:** none

**Status:** ready-for-agent

**Model tier:** light
**Effort:** low
**Where:** cli
**Constraints:** The packing desk runs `scripts/daily-report.js` on `data/orders.json`. This Issue does not change, replace or bypass either one.

- [ ] `shipOrder` returns a copy with `status: 'shipped'` and leaves the input unchanged.
- [ ] The daily report shows ORD-2 as shipped.

**Verify:**

- `node --test` passes, with a new test covering `shipOrder`.
- `node scripts/daily-report.js` prints `ORD-2 shipped`.
