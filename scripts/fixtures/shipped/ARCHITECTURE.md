# Architecture

A small shop app: customers place **Orders** and Billing issues numbered **Invoices** for them.

Kind of repo: single app. ADRs in `docs/adr/`, specs indexed in `docs/specs/README.md`, terms in `GLOSSARY.md`.

Last updated: 0001 Invoice numbering

## Shape

```
caller --> orders  (placeOrder)
caller --> billing (createInvoice, voidInvoice)
```

## Modules

### billing

- Does: creates and voids numbered **Invoices**.
- Lives in: `src/billing/`
- Interface: `src/billing/index.js` (`createInvoice`, `voidInvoice`)
- Uses: none
- ADRs: [0001 Invoice numbers are never reused](docs/adr/0001-invoice-numbers-never-reused.md)
- Specs: [0001 Invoice numbering](docs/specs/0001-invoice-numbering.md)

### orders

- Does: places **Orders** and totals their lines.
- Lives in: `src/orders/`
- Interface: `src/orders/index.js` (`placeOrder`, `orderTotal`)
- Uses: none
- ADRs: none
- Specs: none

## Flows

### Bill an order

1. The caller places an **Order** with `placeOrder` in orders, which totals its lines.
2. The caller passes the order's id and total to `createInvoice` in billing, which returns the next **Invoice number**.

### Void an invoice

1. The caller passes an **Invoice** to `voidInvoice` in billing, which marks it void and keeps its **Invoice number**.
2. The next `createInvoice` call counts the voided invoice, so the number moves on.

## Rules across modules

none yet
