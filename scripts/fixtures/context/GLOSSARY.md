# Shop

A small shop where customers place orders and pay invoices for them.

## Language

**Customer**:
A person who places orders.
_Avoid_: client, buyer

**Order**:
A customer's request for one or more lines of goods, with its total in cents.
_Avoid_: purchase, basket

**Invoice**:
A numbered request for payment for one order.
_Avoid_: bill

**Invoice number**:
The `INV-` sequence that identifies an invoice. Never reused, even after a void.
