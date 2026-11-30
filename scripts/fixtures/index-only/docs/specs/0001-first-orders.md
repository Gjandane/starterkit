Status: shipped

# First orders

## Problem Statement

The shop has no way to record what a customer wants to buy.

## Solution

Orders records a customer's lines of goods and totals them in whole cents.

## User Stories

1. As a customer, I want to place an order with several lines so that I can buy more than one thing at once.

## Implementation Decisions

- `placeOrder(id, customerId, lines)` rejects an empty order and totals the lines with `orderTotal`.

## Testing Decisions

Test through Orders' interface: the total and the empty-order check.

## Out of Scope

Stock levels and shipping.
