# 01: Cancel an order

**What to build:** Add `cancelOrder(order)` to Orders, returning a copy of the order with status `cancelled`.

**Spec:** [0001 Order status changes](../../../docs/specs/0001-order-status.md)

**Blocked by:** none

**Status:** ready-for-agent

**Model tier:** light
**Effort:** low
**Where:** cli

- [ ] `cancelOrder` returns a copy with `status: 'cancelled'` and leaves the input unchanged.

**Verify:**

- `node --test test/cancel-order.test.js` passes, a new test file covering `cancelOrder`.
- `node --test` passes (the full suite).
