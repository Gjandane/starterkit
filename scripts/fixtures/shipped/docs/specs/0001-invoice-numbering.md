Status: shipped

# Invoice numbering

## Problem Statement

An order has no invoice, so a customer has nothing to pay against and nothing to quote when they do.

## Solution

Billing creates a numbered invoice for an order and can void it. Numbers run `INV-0001`, `INV-0002` and so on, and a voided invoice keeps its number.

## User Stories

1. As a customer, I want an invoice with a number so that I can quote it when I pay.
2. As a bookkeeper, I want a voided invoice to keep its number so that the sequence has no reused entries.

## Implementation Decisions

- `createInvoice(orderId, amountCents, issued)` numbers the invoice after every invoice in `issued`.
- `voidInvoice(invoice)` sets the status to `void` and keeps the number.
- Amounts are positive whole cents.

## Testing Decisions

Test through Billing's interface: the first number, the number after a void, and the amount check.

## Out of Scope

Sending invoices and taking payments.
