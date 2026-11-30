Status: shipped

# First release

## Problem Statement

The shop cannot record orders or bill for them.

## Solution

Orders records a customer's lines and totals them. Billing issues a numbered invoice for an order and can void it.

## User Stories

1. As a customer, I want to place an order with several lines so that I can buy more than one thing at once.
2. As a customer, I want an invoice with a number so that I can quote it when I pay.

## Implementation Decisions

- Orders: `placeOrder(id, customerId, lines)` rejects an empty order and totals the lines.
- Billing: `createInvoice(orderId, amountCents, issued)` numbers the invoice after every one issued; `voidInvoice` keeps the number.

## Testing Decisions

Test each context through its interface.

## Out of Scope

Payments and shipping.
