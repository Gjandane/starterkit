# Billing architecture

The Billing context: creates and voids numbered **Invoices**.

Kind of repo: single app, multi-context. ADRs in `src/billing/docs/adr/` (none yet), specs indexed in `docs/specs/README.md`, terms in `src/billing/GLOSSARY.md`.

Last updated: 0001 First release

## Shape

```
caller --> billing (createInvoice, voidInvoice)
```

## Modules

### billing

- Does: creates and voids numbered **Invoices**.
- Lives in: `src/billing/`
- Interface: `src/billing/index.js` (`createInvoice`, `voidInvoice`)
- Uses: none
- ADRs: none
- Specs: [0001 First release](../../docs/specs/0001-first-release.md)

## Flows

### Invoice an order

1. The caller passes an order's id and total to `createInvoice`, which returns the next **Invoice number**.

### Void an invoice

1. The caller passes an **Invoice** to `voidInvoice`, which marks it void and keeps its **Invoice number**.
2. The next `createInvoice` call counts the voided invoice, so the number moves on.

## Rules across modules

none yet
