Status: building
Effort: .scratch/order-status/

# Order status changes

## Problem Statement

An order can only be placed. Staff need to cancel one and mark one shipped.

## Solution

Orders gains `cancelOrder` and `shipOrder`, each returning a copy of the order with its new status.

## Implementation Decisions

- Both functions live in `src/orders/index.js` and leave the input order unchanged.

## Testing Decisions

- `node --test`, one test per function.

## Out of Scope

Refunds and Billing changes.
