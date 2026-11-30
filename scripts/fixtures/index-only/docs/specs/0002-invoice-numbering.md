Status: shipped

# Invoice numbering

## Problem Statement

An order has no invoice, so a customer has nothing to pay against.

## Solution

Billing creates an invoice for an order, numbered `INV-0001`, `INV-0002` and so on.

## User Stories

1. As a customer, I want an invoice with a number so that I can quote it when I pay.

## Implementation Decisions

- `createInvoice(orderId, amountCents, issued)` numbers the invoice after every invoice in `issued`.
- Amounts are positive whole cents.

## Testing Decisions

Test through Billing's interface: the first number and the amount check.

## Out of Scope

Voiding invoices.
