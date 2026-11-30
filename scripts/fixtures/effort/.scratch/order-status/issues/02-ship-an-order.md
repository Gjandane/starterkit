# 02: Ship an order

**What to build:** Add `shipOrder(order)` to Orders, returning a copy of the order with status `shipped`.

**Spec:** [0001 Order status changes](../../../docs/specs/0001-order-status.md)

**Blocked by:** none

**Status:** ready-for-agent

**Model tier:** light
**Effort:** low
**Where:** cli

- [ ] `shipOrder` returns a copy with `status: 'shipped'` and leaves the input unchanged.

**Verify:**

- `node --test` passes.
