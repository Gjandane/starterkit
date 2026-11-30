# Orders architecture

The Orders context: places **Orders** and totals their lines.

Kind of repo: single app, multi-context. ADRs in `src/orders/docs/adr/` (none yet), specs indexed in `docs/specs/README.md`, terms in `src/orders/GLOSSARY.md`.

Last updated: 0001 First release

## Shape

```
caller --> orders (placeOrder, orderTotal)
```

## Modules

### orders

- Does: places **Orders** and totals their lines.
- Lives in: `src/orders/`
- Interface: `src/orders/index.js` (`placeOrder`, `orderTotal`)
- Uses: none
- ADRs: none
- Specs: [0001 First release](../../docs/specs/0001-first-release.md)

## Flows

### Place an order

1. The caller passes a **Customer** id and lines to `placeOrder`, which rejects an empty order and totals the lines.

### Total an order

1. The caller passes an **Order**'s lines to `orderTotal`, which adds quantity times unit price in whole cents.

## Rules across modules

none yet
