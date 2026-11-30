Status: shipped
Amends: [0002 Invoice numbering](0002-invoice-numbering.md)

# Void invoices

## Problem Statement

An invoice raised in error cannot be cancelled.

## Solution

Billing voids an invoice. The voided invoice keeps its number, and the next invoice takes the following number.

## User Stories

1. As a bookkeeper, I want to void an invoice raised in error without freeing its number for reuse.

## Implementation Decisions

- `voidInvoice(invoice)` sets the status to `void` and keeps the number.

## Testing Decisions

Test through Billing's interface: the number after a void.

## Out of Scope

Refunds.
